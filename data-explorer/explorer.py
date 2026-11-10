#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.8"
# dependencies = []
# ///
"""Local data explorer for the DNS collectors (standard library only).

    python3 explorer.py                  # serves http://127.0.0.1:8050 and opens the Sync page
    python3 explorer.py --no-browser --port 8051

Pages:
  Sync     asks every collector in remotes.json (GET <api>/runs) which saved runs it has,
           lists the ones not downloaded yet, and on "Download" copies just those with scp
           (ssh alias from remotes.json). A collector that doesn't answer is shown as
           unreachable; everything else keeps working.
  Explore  pick a location and a run. The server loads that run into memory (the last
           --cache runs stay loaded) and sends the browser one filtered page at a time.
  Export   pick locations / runs; their .jsonl.gz files (plus .json summaries) are copied
           to exports/<timestamp>/<location>/.

Local layout (same file names as on the collector):
    data/<location>/<location>_<run_id>.jsonl.gz
    data/<location>/<location>_<run_id>.json          run summary; its presence = downloaded
"""
from __future__ import annotations

import argparse
import gzip
import ipaddress
import json
import os
import shutil
import subprocess
import sys
import threading
import urllib.error
import urllib.request
import webbrowser
from collections import Counter, OrderedDict, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
HTML = HERE / "explorer.html"
API_TIMEOUT_S = 4

# Only these fields are kept per row, to save memory.
KEEP = ("ts", "ok", "rcode", "error", "ips", "n_ips", "cnames", "ttl_min",
        "latency_ms", "proto", "truncated")


def ip_key(ip: str):
    """Numeric sort key (the collector sorts IP strings lexicographically, so '...100' < '...99')."""
    try:
        a = ipaddress.ip_address(ip)
        return (a.version, int(a))
    except ValueError:
        return (99, 0)


def lowest_ip(ips: list) -> Optional[str]:
    return min(ips, key=ip_key) if ips else None


def compact_run(m: dict) -> dict:
    """The parts of a run summary the UI lists."""
    out = {k: m.get(k) for k in ("run_id", "location", "status", "started_at", "ended_at", "duration_s",
                                 "rows", "expected_rows", "failed", "missing_rows", "data_bytes",
                                 "data_file", "manifest_file", "n_domains")}
    out["resolvers"] = [{k: r.get(k) for k in ("resolver", "transport", "status", "rows", "failed", "expected_rows")}
                        for r in m.get("resolvers", [])]
    return out


# --------------------------------------------------------------------------- #
# Local runs on disk
# --------------------------------------------------------------------------- #

class Catalog:
    def __init__(self, root: Path):
        self.root = root
        self.runs: dict[str, dict] = {}       # "location|run_id" -> summary (+ _data, _manifest, _bytes)
        self.lock = threading.Lock()

    def scan(self) -> dict:
        runs = {}
        for p in self.root.glob("*/*.json"):
            try:
                m = json.loads(p.read_text())
                data = p.parent / m["data_file"]
                if not data.is_file():
                    continue
            except (OSError, ValueError, KeyError):
                continue
            m.update(_data=str(data), _manifest=str(p), _bytes=data.stat().st_size)
            runs[f"{m['location']}|{m['run_id']}"] = m
        with self.lock:
            self.runs = runs
        return runs

    def get(self, key: str) -> Optional[dict]:
        return self.runs.get(key)

    def has(self, location: str, run_id: str, nbytes) -> bool:
        m = self.runs.get(f"{location}|{run_id}")
        return bool(m) and (nbytes is None or m["_bytes"] == nbytes)

    def by_location(self) -> dict:
        out = defaultdict(list)
        for key, m in self.runs.items():
            out[m["location"]].append({"key": key, **compact_run(m), "data_bytes": m["_bytes"]})
        for runs in out.values():
            runs.sort(key=lambda r: r.get("started_at") or "", reverse=True)
        return dict(sorted(out.items()))


# --------------------------------------------------------------------------- #
# Runs loaded into memory (LRU)
# --------------------------------------------------------------------------- #

class RunData:
    def __init__(self, key: str, path: str):
        self.key = key
        self.rows: dict[str, dict[str, dict]] = defaultdict(dict)   # domain -> "resolver/transport" -> row
        self.domain_info: dict[str, tuple] = {}                      # domain -> (rank, bucket)
        self.combos: set[str] = set()
        self.n = 0
        with gzip.open(path, "rt") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue
                c = f"{r['resolver']}/{r['transport']}"
                self.combos.add(c)
                row = {k: r[k] for k in KEEP if k in r}
                if row.get("ips"):
                    row["ips"] = sorted(row["ips"], key=ip_key)
                self.rows[r["domain"]][c] = row
                self.domain_info.setdefault(r["domain"], (r.get("tranco_rank") or 0, r.get("sample_bucket", "")))
                self.n += 1

    def sorted_combos(self) -> list:
        return sorted(self.combos, key=lambda c: (c.split("/")[1], c.split("/")[0]))   # do53 first

    def info(self) -> dict:
        return {"run": self.key, "rows": self.n, "domains": len(self.rows), "combos": self.sorted_combos(),
                "resolvers": sorted({c.split("/")[0] for c in self.combos}),
                "transports": sorted({c.split("/")[1] for c in self.combos}),
                "buckets": sorted({b for _, b in self.domain_info.values() if b})}


class Cache:
    def __init__(self, catalog: Catalog, size: int):
        self.catalog, self.size = catalog, size
        self.items: OrderedDict[str, RunData] = OrderedDict()
        self.lock = threading.Lock()
        self.loading: dict[str, threading.Lock] = {}

    def get(self, key: str) -> RunData:
        with self.lock:
            if key in self.items:
                self.items.move_to_end(key)
                return self.items[key]
            klock = self.loading.setdefault(key, threading.Lock())
        with klock:                                   # one load per run, even with parallel requests
            with self.lock:
                if key in self.items:
                    return self.items[key]
            m = self.catalog.get(key)
            if not m:
                raise KeyError(f"no such run: {key}")
            print(f"loading {key} ...", flush=True)
            rd = RunData(key, m["_data"])
            with self.lock:
                self.items[key] = rd
                while len(self.items) > self.size:
                    old, _ = self.items.popitem(last=False)
                    print(f"unloaded {old}", flush=True)
                self.loading.pop(key, None)
            return rd

    def loaded(self) -> list:
        with self.lock:
            return list(self.items.values())


# --------------------------------------------------------------------------- #
# Explore queries (same logic as measurement/viewer.py, per run)
# --------------------------------------------------------------------------- #

def cell(row: Optional[dict]) -> Optional[dict]:
    if row is None:
        return None
    if not row.get("ok"):
        return {"ok": False, "status": row.get("error", "error")}
    ips = row.get("ips") or []
    return {"ok": True, "status": row.get("rcode"), "lowest": lowest_ip(ips),
            "n": row.get("n_ips", len(ips)), "cname": bool(row.get("cnames"))}


def outcome(c: Optional[dict]) -> Optional[str]:
    """What a cell 'says', for comparing resolvers: error, rcode, or ANSWER."""
    if c is None:
        return None
    return c["status"] if not c["ok"] or c["status"] != "NOERROR" or c["n"] == 0 else "ANSWER"


def table(rd: RunData, q: dict) -> dict:
    combos = [c for c in q.get("combos", "").split(",") if c in rd.combos] if "combos" in q else rd.sorted_combos()
    search = q.get("q", "").strip().lower()
    bucket, mode, sort = q.get("bucket", ""), q.get("mode", "all"), q.get("sort", "rank")
    offset, limit = int(q.get("offset", 0)), min(int(q.get("limit", 100)), 1000)

    rows = []
    summary = {c: Counter() for c in combos}
    for domain, per in rd.rows.items():
        rank, b = rd.domain_info.get(domain, (0, ""))
        if (bucket and b != bucket) or (search and search not in domain):
            continue
        cells = {c: cell(per.get(c)) for c in combos}
        present = [v for v in cells.values() if v is not None]
        outcomes = {outcome(v) for v in present}
        answered = [v for v in present if outcome(v) == "ANSWER"]
        lowests = {v["lowest"] for v in answered}
        counts = {v["n"] for v in answered}
        flags = {"outcome": len(outcomes) > 1, "lowest": len(lowests) > 1, "n": len(counts) > 1,
                 "fail": any(not v["ok"] for v in present), "nonanswer": any(o != "ANSWER" for o in outcomes)}
        flags["any"] = flags["outcome"] or flags["lowest"] or flags["n"]
        if mode != "all" and not flags.get(mode, False):
            continue
        for c, v in cells.items():
            if v is not None:
                summary[c][outcome(v)] += 1
        rows.append({"domain": domain, "rank": rank, "bucket": b, "cells": cells, "flags": flags,
                     "_nlow": len(lowests), "_nn": len(counts)})

    if sort == "domain":
        rows.sort(key=lambda r: r["domain"])
    elif sort == "spread":
        rows.sort(key=lambda r: (-r["_nlow"] - r["_nn"], r["rank"]))
    else:
        rows.sort(key=lambda r: r["rank"])
    page = rows[offset:offset + limit]
    for r in page:
        r.pop("_nlow"), r.pop("_nn")
    return {"run": rd.key, "combos": combos, "total": len(rows), "offset": offset, "rows": page,
            "summary": {c: dict(v) for c, v in summary.items()}}


def domain_history(catalog: Catalog, cache: Cache, d: str, location: str) -> dict:
    """One domain across the runs of `location` that are currently loaded in memory."""
    rank, bucket = 0, ""
    runs = []
    loaded = [rd for rd in cache.loaded() if rd.key.split("|")[0] == location]
    for rd in loaded:
        per = rd.rows.get(d)
        m = catalog.get(rd.key) or {}
        if per:
            rank, bucket = rd.domain_info.get(d, (0, ""))
            runs.append({"run": rd.key, "run_id": m.get("run_id"), "location": location,
                         "started_at": m.get("started_at") or "",
                         "rows": {c: per[c] for c in rd.sorted_combos() if c in per}})
    runs.sort(key=lambda r: r["started_at"])
    return {"domain": d, "rank": rank, "bucket": bucket, "runs": runs,
            "loaded_runs": len(loaded), "location_runs": sum(1 for m in catalog.runs.values() if m["location"] == location)}


# --------------------------------------------------------------------------- #
# Collectors: status, delta, download
# --------------------------------------------------------------------------- #

def load_remotes(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def describe(e: Exception) -> str:
    if isinstance(e, urllib.error.URLError) and not isinstance(e, urllib.error.HTTPError):
        e = e.reason if isinstance(e.reason, Exception) else e
    if isinstance(e, TimeoutError) or "timed out" in str(e):
        return f"no response within {API_TIMEOUT_S}s (port closed / security group?)"
    if isinstance(e, ConnectionRefusedError):
        return "connection refused (collector not running?)"
    if type(e).__name__ == "gaierror":
        return "unknown host (check the 'api' address in remotes.json)"
    return f"{type(e).__name__}: {e}"


def remote_status(name: str, cfg: dict, catalog: Catalog) -> dict:
    out = {"location": name, "ssh": cfg.get("ssh"), "api": cfg.get("api"), "reachable": False}
    try:
        with urllib.request.urlopen(cfg["api"].rstrip("/") + "/runs", timeout=API_TIMEOUT_S) as r:
            d = json.loads(r.read())
    except Exception as e:  # noqa: BLE001 -- any failure just means "unreachable"
        out["error"] = describe(e)
        return out
    runs = d.get("runs", [])
    new = [compact_run(m) for m in runs
           if not catalog.has(m.get("location", name), m["run_id"], m.get("data_bytes"))]
    cur = d.get("current")
    out.update(reachable=True, host=d.get("host"), data_dir=d.get("data_dir"),
               reported_location=d.get("location"), schedule=d.get("schedule"),
               current={**compact_run(cur), "eta_s": cur.get("eta_s"), "deadline": cur.get("deadline")} if cur else None,
               remote_runs=len(runs), new_runs=new, new_bytes=sum(r.get("data_bytes") or 0 for r in new))
    if d.get("location") != name:
        out["warning"] = f"collector says it is {d.get('location')!r}, not {name!r}"
    return out


def all_remote_status(remotes: dict, catalog: Catalog) -> list:
    if not remotes:
        return []
    with ThreadPoolExecutor(len(remotes)) as ex:
        return list(ex.map(lambda kv: remote_status(kv[0], kv[1], catalog), remotes.items()))


SYNC_LOCK = threading.Lock()


def sync(name: str, run_ids: list, remotes: dict, catalog: Catalog) -> dict:
    cfg = remotes.get(name)
    if not cfg:
        return {"ok": False, "message": f"unknown remote {name}"}
    if not cfg.get("ssh"):
        return {"ok": False, "message": f"no 'ssh' alias for {name} in remotes.json"}
    with SYNC_LOCK:
        st = remote_status(name, cfg, catalog)            # fresh list, in case things changed
        if not st["reachable"]:
            return {"ok": False, "message": f"{name} unreachable: {st['error']}"}
        wanted = [r for r in st["new_runs"] if r["run_id"] in set(run_ids)]
        if not wanted:
            return {"ok": True, "downloaded": 0, "bytes": 0, "failed": [], "message": "nothing new"}
        srcs = [f"{cfg['ssh']}:{st['data_dir']}/{f}" for r in wanted for f in (r["data_file"], r["manifest_file"])]
        groups = defaultdict(list)
        for r in wanted:
            groups[r["location"] or name].append(r)
        incoming = catalog.root / ".incoming"
        incoming.mkdir(parents=True, exist_ok=True)
        cmd = ["scp", "-q", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", *srcs, str(incoming) + "/"]
        print(f"sync {name}: {len(wanted)} run(s) via scp from {cfg['ssh']}", flush=True)
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=6 * 3600)
            err = p.stderr.strip() if p.returncode else ""
        except (OSError, subprocess.TimeoutExpired) as e:
            err = str(e)
        ok, failed, nbytes = [], [], 0
        for loc, rs in groups.items():
            dest = catalog.root / loc
            dest.mkdir(parents=True, exist_ok=True)
            for r in rs:
                data, man = incoming / r["data_file"], incoming / r["manifest_file"]
                if data.is_file() and man.is_file() and data.stat().st_size == r["data_bytes"]:
                    os.replace(data, dest / r["data_file"])       # data first, summary last
                    os.replace(man, dest / r["manifest_file"])
                    ok.append(r["run_id"])
                    nbytes += r["data_bytes"]
                else:
                    failed.append(r["run_id"])
                    for f in (data, man):
                        f.unlink(missing_ok=True)
        catalog.scan()
    msg = f"downloaded {len(ok)} run(s)" + (f", {len(failed)} failed" if failed else "") + (f": {err}" if err else "")
    print(f"sync {name}: {msg}", flush=True)
    return {"ok": not failed and not err, "downloaded": len(ok), "bytes": nbytes, "failed": failed, "message": msg}


def export(keys: list, catalog: Catalog) -> dict:
    dest = HERE / "exports" / datetime.now().strftime("%Y%m%d-%H%M%S")
    n, nbytes, missing = 0, 0, []
    for k in keys:
        m = catalog.get(k)
        if not m:
            missing.append(k)
            continue
        d = dest / m["location"]
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy2(m["_data"], d)
        shutil.copy2(m["_manifest"], d)
        n += 1
        nbytes += m["_bytes"]
    if n and sys.platform == "darwin":
        subprocess.Popen(["open", str(dest)])
    return {"path": str(dest) if n else None, "runs": n, "bytes": nbytes, "missing": missing}


# --------------------------------------------------------------------------- #
# HTTP
# --------------------------------------------------------------------------- #

def make_handler(catalog: Catalog, cache: Cache, remotes_path: Path):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quiet
            pass

        def send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def reply(self, fn) -> None:
            try:
                self.send(200, json.dumps(fn()).encode())
            except KeyError as e:
                self.send(404, json.dumps({"error": str(e)}).encode())
            except Exception as e:  # noqa: BLE001 -- surface errors in the UI instead of a dead socket
                self.send(500, json.dumps({"error": repr(e)}).encode())

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[-1] for k, v in parse_qs(u.query, keep_blank_values=True).items()}
            if u.path == "/":
                return self.send(200, HTML.read_bytes(), "text/html; charset=utf-8")
            routes = {
                "/api/meta": lambda: (catalog.scan(), {
                    "locations": catalog.by_location(),
                    "remotes": list(load_remotes(remotes_path)),
                    "loaded": [rd.key for rd in cache.loaded()]})[1],
                "/api/remotes": lambda: all_remote_status(load_remotes(remotes_path), catalog),
                "/api/run": lambda: cache.get(q.get("run", "")).info(),
                "/api/table": lambda: table(cache.get(q.get("run", "")), q),
                "/api/domain": lambda: domain_history(catalog, cache, q.get("d", ""), q.get("location", "")),
            }
            if u.path not in routes:
                return self.send(404, b'{"error": "not found"}')
            self.reply(routes[u.path])

        def do_POST(self):
            u = urlparse(self.path)
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            if u.path == "/api/sync":
                return self.reply(lambda: sync(body.get("location", ""), body.get("run_ids", []),
                                               load_remotes(remotes_path), catalog))
            if u.path == "/api/export":
                return self.reply(lambda: export(body.get("runs", []), catalog))
            self.send(404, b'{"error": "not found"}')

    return H


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8050)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--data", type=Path, default=HERE / "data", help="local data folder (default: data/)")
    ap.add_argument("--remotes", type=Path, default=HERE / "remotes.json")
    ap.add_argument("--cache", type=int, default=3, help="runs kept in memory (default: 3)")
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()

    a.data.mkdir(parents=True, exist_ok=True)
    catalog = Catalog(a.data)
    runs = catalog.scan()
    print(f"{len(runs)} local run(s) in {a.data}; collectors: {', '.join(load_remotes(a.remotes)) or 'none'}")
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(catalog, Cache(catalog, a.cache), a.remotes))
    srv.daemon_threads = True
    url = f"http://{a.host}:{a.port}/#sync"
    print(f"serving on {url}  (Ctrl-C to stop)")
    if not a.no_browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
