#!/usr/bin/env python3
"""
DNS variability collector: a long-running service, one per location.

    python3 collector.py --location chicago                  # API on 0.0.0.0:60615
    python3 collector.py --location hyderabad --host 127.0.0.1 --port 9000

Schedule: the first run starts 30 s after launch (t0); run n starts at
t0 + n * 60 min. With --align, t0 is instead the next UTC clock boundary of the interval
(--interval-min 180 --align: runs at 00:00, 03:00, 06:00 ... UTC). Only one run happens at a time. A run that is still going when
its slot ends (the next run's start, or --timeout-min if shorter) is stopped, saved
with its unfinished resolvers marked "timed_out", and the next run starts.

Which resolvers are queried, over which transports (do53 / doh), and how fast comes
from locations/<location>.json. To add a location, add a file there.

Output, in --outdir (default: data/ next to this file):
    <location>_<run_id>.jsonl.gz    one JSON row per query (same row format as measurement/collect.py)
    <location>_<run_id>.json        run summary; written last, so it existing means the run was saved
    *.partial                       a run in progress, or one lost to a crash / kill (ignored)

HTTP API (JSON):
    GET /                  status page
    GET /runs              saved runs (newest first), the current run, and the schedule
    GET /runs/current      live progress of the current run (null between runs)
    GET /runs/<run_id>     one saved run's full summary
    GET /health

Deps: pip install dnspython 'httpx[http2]'     (Python >= 3.9)
"""

from __future__ import annotations

import argparse
import asyncio
import gzip
import json
import math
import os
import socket
import sys
import threading
import time
import traceback
import uuid
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import dns.asyncquery
import dns.exception
import dns.flags
import dns.message
import dns.rcode
import dns.rdatatype
import httpx

HERE = Path(__file__).resolve().parent
LOCATIONS_DIR = HERE / "locations"
STATUS_HTML = HERE / "status.html"

TRANSPORTS = ("do53", "doh")
TIMEOUT_S = 5.0            # per query; a timeout is recorded as a failure, not retried
MAX_INFLIGHT = 50          # concurrency per (resolver, transport)
RDTYPES = ("A",)           # add "AAAA" if we want v6 too (doubles query volume)
QPS_WINDOW_S = 10          # live QPS is measured over the last this-many seconds


def iso(t: Optional[float]) -> Optional[str]:
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds") if t is not None else None


def log(msg: str) -> None:
    print(f"[{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


# --------------------------------------------------------------------------- #
# Location config (locations/<name>.json)
# --------------------------------------------------------------------------- #

@dataclass(frozen=True)
class Resolver:
    name: str
    transports: tuple            # subset of TRANSPORTS, e.g. ("do53",) or ("do53", "doh")
    do53: Optional[str]          # IPv4 address for UDP/TCP port 53
    doh: Optional[str]           # DoH URL (RFC 8484)
    qps: float                   # rate cap per transport
    notes: str = ""

    def address(self, transport: str) -> Optional[str]:
        return self.do53 if transport == "do53" else self.doh


@dataclass(frozen=True)
class Location:
    name: str
    description: str
    resolvers: tuple


def available_locations() -> list[str]:
    return sorted(p.stem for p in LOCATIONS_DIR.glob("*.json"))


def load_location(name: str) -> Location:
    path = LOCATIONS_DIR / f"{name}.json"
    if not path.exists():
        raise SystemExit(f"unknown location {name!r} (have: {', '.join(available_locations()) or 'none'}); "
                         f"add {path}")
    cfg = json.loads(path.read_text())
    problems: list[str] = []
    if cfg.get("name", name) != name:
        problems.append(f"'name' is {cfg.get('name')!r} but the file is {path.name}")
    resolvers, seen = [], set()
    for i, r in enumerate(cfg.get("resolvers", [])):
        rname = r.get("name")
        where = f"resolver #{i + 1} ({rname or 'no name'})"
        transports = tuple(t for t in TRANSPORTS if t in r.get("transports", []))
        if not rname:
            problems.append(f"{where}: missing 'name'")
        elif rname in seen:
            problems.append(f"{where}: duplicate name")
        seen.add(rname)
        bad = [t for t in r.get("transports", []) if t not in TRANSPORTS]
        if bad or not transports:
            problems.append(f"{where}: 'transports' must be a non-empty subset of {list(TRANSPORTS)}")
        for t in transports:
            if not r.get(t):
                problems.append(f"{where}: transport {t!r} is enabled but {t!r} (address/URL) is empty")
        qps = r.get("qps")
        if not isinstance(qps, (int, float)) or qps <= 0:
            problems.append(f"{where}: 'qps' must be a positive number")
            qps = 1
        resolvers.append(Resolver(rname, transports, r.get("do53"), r.get("doh"), float(qps), r.get("notes", "")))
    if not resolvers:
        problems.append("no resolvers defined")
    if problems:
        raise SystemExit(f"bad location config {path}:\n  " + "\n  ".join(problems))
    return Location(name, cfg.get("description", ""), tuple(resolvers))


def load_domains(path: Path, limit: Optional[int] = None) -> list[tuple[str, str, int]]:
    """domains.txt: domain<TAB>bucket<TAB>rank (built once with build_sample.py)."""
    rows = []
    with open(path) as f:
        for ln in f:
            if ln.strip():
                d, b, r = ln.rstrip("\n").split("\t")
                rows.append((d, b, int(r)))
    return rows[:limit] if limit else rows


# --------------------------------------------------------------------------- #
# Rate limiting: leaky bucket, one per (resolver, transport)
# --------------------------------------------------------------------------- #

class LeakyBucket:
    """Releases at most `rate` requests/sec, evenly spaced (no bursts)."""

    def __init__(self, rate: float):
        self.interval = 1.0 / rate
        self.next_slot = time.monotonic()
        self.lock = asyncio.Lock()

    async def acquire(self) -> None:
        async with self.lock:
            now = time.monotonic()
            wait = self.next_slot - now
            self.next_slot = max(now, self.next_slot) + self.interval
        if wait > 0:
            await asyncio.sleep(wait)


# --------------------------------------------------------------------------- #
# Query functions -- each returns a result dict; never raises
# --------------------------------------------------------------------------- #

def parse_answer(resp: dns.message.Message, rdtype: str) -> dict:
    want = dns.rdatatype.from_text(rdtype)
    ips, cnames, ttls = [], [], []
    for rrset in resp.answer:
        if rrset.rdtype == want:
            ips.extend(r.to_text() for r in rrset)
            ttls.append(rrset.ttl)
        elif rrset.rdtype == dns.rdatatype.CNAME:
            cnames.extend(r.to_text() for r in rrset)
    return {
        "rcode": dns.rcode.to_text(resp.rcode()),
        "ips": sorted(ips),
        "n_ips": len(ips),
        "cnames": cnames,
        "ttl_min": min(ttls) if ttls else None,
        "truncated": bool(resp.flags & dns.flags.TC),
    }


async def query_do53(domain: str, rdtype: str, server: str) -> dict:
    q = dns.message.make_query(domain, rdtype)
    t0 = time.perf_counter()
    try:
        resp = await dns.asyncquery.udp(q, server, timeout=TIMEOUT_S)
        proto = "udp"
        if resp.flags & dns.flags.TC:                       # truncated -> retry over TCP
            resp = await dns.asyncquery.tcp(q, server, timeout=TIMEOUT_S)
            proto = "tcp"
        latency = (time.perf_counter() - t0) * 1000
        return {"ok": True, "latency_ms": latency, "proto": proto, **parse_answer(resp, rdtype)}
    except dns.exception.Timeout:
        return {"ok": False, "error": "timeout", "latency_ms": (time.perf_counter() - t0) * 1000}
    except Exception as e:  # noqa: BLE001 -- we want every failure mode recorded
        return {"ok": False, "error": f"{type(e).__name__}: {e}",
                "latency_ms": (time.perf_counter() - t0) * 1000}


async def query_doh(domain: str, rdtype: str, url: str, client: httpx.AsyncClient) -> dict:
    q = dns.message.make_query(domain, rdtype)
    q.id = 0                                                 # RFC 8484 sec 4.1 recommendation
    t0 = time.perf_counter()
    try:
        r = await client.post(url, content=q.to_wire(),
                              headers={"content-type": "application/dns-message",
                                       "accept": "application/dns-message"})
        latency = (time.perf_counter() - t0) * 1000
        if r.status_code != 200:
            return {"ok": False, "error": f"http_{r.status_code}", "latency_ms": latency}
        resp = dns.message.from_wire(r.content)
        return {"ok": True, "latency_ms": latency, "proto": r.http_version,
                **parse_answer(resp, rdtype)}
    except httpx.TimeoutException:
        return {"ok": False, "error": "timeout", "latency_ms": (time.perf_counter() - t0) * 1000}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "error": f"{type(e).__name__}: {e}",
                "latency_ms": (time.perf_counter() - t0) * 1000}


# --------------------------------------------------------------------------- #
# One run
# --------------------------------------------------------------------------- #

@dataclass
class Job:
    """One (resolver, transport) pair within a run. Created inside the event loop."""
    resolver: Resolver
    transport: str
    total: int                                  # queries this job will make
    client: Optional[httpx.AsyncClient] = None
    done: int = 0
    ok: int = 0
    failed: int = 0
    status: str = "pending"                     # pending | running | complete | timed_out | failed
    error: Optional[str] = None
    started_at: Optional[float] = None
    ended_at: Optional[float] = None
    samples: deque = field(default_factory=lambda: deque(maxlen=QPS_WINDOW_S + 1))  # (monotonic, done)

    def __post_init__(self) -> None:
        self.bucket = LeakyBucket(self.resolver.qps)


    @property
    def label(self) -> str:
        return f"{self.resolver.name}/{self.transport}"

    def summary(self) -> dict:
        dur = (self.ended_at - self.started_at) if self.started_at and self.ended_at else None
        d = {"resolver": self.resolver.name, "transport": self.transport,
             "address": self.resolver.address(self.transport), "qps_cap": self.resolver.qps,
             "status": self.status, "rows": self.done, "ok": self.ok, "failed": self.failed,
             "expected_rows": self.total, "missing_rows": self.total - self.done,
             "started_at": iso(self.started_at), "ended_at": iso(self.ended_at),
             "duration_s": round(dur, 1) if dur is not None else None,
             "avg_qps": round(self.done / dur, 2) if dur else None}
        if self.error:
            d["error"] = self.error
        return d

    def live(self, now: float, mono: float) -> dict:
        """summary() plus current QPS, rows remaining and time remaining."""
        d = self.summary()
        remaining = self.total - self.done
        qps = None
        if self.status == "running" and self.samples:
            t0, d0 = self.samples[0]
            if mono - t0 > 0.5:
                qps = (self.done - d0) / (mono - t0)
        if self.status == "running":
            eta = remaining / qps if qps else None
        elif self.status == "pending":
            eta = remaining / self.resolver.qps
        else:
            eta = 0.0
        d.update(qps=round(qps, 2) if qps is not None else None, rows_remaining=remaining,
                 eta_s=round(eta) if eta is not None else None,
                 eta_at=iso(now + eta) if eta is not None else None)
        return d


class Run:
    def __init__(self, location: Location, domains: list, outdir: Path, host: str,
                 number: int, scheduled_start: float, deadline: float):
        self.location, self.domains, self.host = location, domains, host
        self.number, self.scheduled_start, self.deadline = number, scheduled_start, deadline
        self.run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
        base = f"{location.name}_{self.run_id}"
        self.data_path = outdir / f"{base}.jsonl.gz"
        self.partial_path = outdir / f"{base}.jsonl.gz.partial"
        self.manifest_path = outdir / f"{base}.json"
        self.status = "pending"
        self.started_at: Optional[float] = None
        self.ended_at: Optional[float] = None
        self.meta = {"run_id": self.run_id, "vantage": location.name, "host": host}

        n = len(domains) * len(RDTYPES)
        self.jobs: list[Job] = []
        for r in location.resolvers:
            for t in r.transports:
                # DoH: one persistent HTTP/2 connection per resolver, like a browser would use.
                # The first query pays the TCP+TLS handshake; flag it in analysis.
                client = (httpx.AsyncClient(http2=True, timeout=TIMEOUT_S, limits=httpx.Limits(max_connections=4))
                          if t == "doh" else None)
                self.jobs.append(Job(r, t, n, client))

    async def execute(self) -> dict:
        """Runs until every job finishes or the deadline passes, then saves. Returns the summary."""
        self.started_at = time.time()
        self.status = "running"
        log(f"run #{self.number} {self.run_id} | {self.location.name} | {len(self.domains)} domains x "
            f"{len(RDTYPES)} rdtype(s) x {len(self.jobs)} jobs | deadline {iso(self.deadline)}")
        log(f"  jobs: {', '.join(f'{j.label}@{j.resolver.qps:g}qps' for j in self.jobs)}")

        with gzip.open(self.partial_path, "wt") as out:
            tasks = [asyncio.ensure_future(self._run_job(j, out)) for j in self.jobs]
            ticker = asyncio.ensure_future(self._ticker(out))
            try:
                _, pending = await asyncio.wait(tasks, timeout=max(0.0, self.deadline - time.time()))
                if pending:
                    log(f"  deadline reached; stopping {', '.join(j.label for j, t in zip(self.jobs, tasks) if t in pending)}")
                for t in pending:
                    t.cancel()
                await asyncio.gather(*pending, return_exceptions=True)
            finally:
                ticker.cancel()
                for t in tasks:
                    t.cancel()      # no-op for finished ones; matters if we're cancelled ourselves
                await asyncio.gather(ticker, *tasks, return_exceptions=True)

        now = time.time()
        for j, t in zip(self.jobs, tasks):
            if j.status == "complete":
                continue
            exc = t.exception() if t.done() and not t.cancelled() else None
            j.status, j.ended_at = ("failed" if exc else "timed_out"), now
            if exc:
                j.error = repr(exc)
                log(f"  {j.label} crashed: {j.error}")
        for j in self.jobs:
            if j.client:
                await j.client.aclose()

        self.ended_at = time.time()
        statuses = {j.status for j in self.jobs}
        self.status = "complete" if statuses == {"complete"} else ("timed_out" if "timed_out" in statuses else "failed")
        os.replace(self.partial_path, self.data_path)
        summary = self.summary()
        tmp = self.manifest_path.with_name(self.manifest_path.name + ".tmp")
        tmp.write_text(json.dumps(summary, indent=2))
        os.replace(tmp, self.manifest_path)
        log(f"SAVED {self.run_id} [{self.status}] in {self.ended_at - self.started_at:.0f}s | "
            f"{summary['ok']} ok, {summary['failed']} failed, {summary['missing_rows']} not queried | "
            f"{self.data_path.name} ({summary['data_bytes'] / 1e6:.1f} MB)")
        return summary

    async def _run_job(self, job: Job, out) -> None:
        job.status, job.started_at = "running", time.time()
        job.samples.append((time.monotonic(), 0))

        async def one(domain: str, bucket_name: str, rank: int, rdtype: str):
            await job.bucket.acquire()
            ts = datetime.now(timezone.utc).isoformat()
            if job.transport == "do53":
                res = await query_do53(domain, rdtype, job.resolver.do53)
            else:
                res = await query_doh(domain, rdtype, job.resolver.doh, job.client)
            row = {**self.meta, "ts": ts, "resolver": job.resolver.name, "transport": job.transport,
                   "domain": domain, "sample_bucket": bucket_name, "tranco_rank": rank,
                   "rdtype": rdtype, **res}
            out.write(json.dumps(row) + "\n")
            job.done += 1
            job.ok += 1 if res.get("ok") else 0
            job.failed += 0 if res.get("ok") else 1

        # A fixed pool of MAX_INFLIGHT workers pulling from one shared iterator. (Creating one
        # task per query up front -- domains x rdtypes x jobs, ~140k -- costs ~300 MB at run
        # start and got the Hyderabad box OOM-killed.) next() is synchronous, so sharing is safe.
        work = ((d, b, r, t) for d, b, r in self.domains for t in RDTYPES)

        async def worker():
            for item in work:
                await one(*item)

        await asyncio.gather(*(worker() for _ in range(MAX_INFLIGHT)))
        job.status, job.ended_at = "complete", time.time()
        dt = job.ended_at - job.started_at
        log(f"  done {job.label:<18} {job.ok}/{job.done} ok, {job.failed} failed in {dt:.0f}s "
            f"({job.done / dt if dt else 0:.0f} q/s)")

    async def _ticker(self, out) -> None:
        """Samples progress every second (for live QPS), flushes the file every 5 s so the
        partial JSONL is readable, and logs a progress line every 60 s."""
        last_flush = last_log = time.monotonic()
        while True:
            await asyncio.sleep(1)
            mono = time.monotonic()
            for j in self.jobs:
                if j.status == "running":
                    j.samples.append((mono, j.done))
            if mono - last_flush >= 5:
                out.flush()
                last_flush = mono
            if mono - last_log >= 60:
                last_log = mono
                s = self.summary(live=True)
                log(f"progress {s['rows']}/{s['expected_rows']} | {s['failed']} failed | ETA "
                    f"{s['eta_s'] if s['eta_s'] is not None else '?'}s | running: "
                    + ", ".join(f"{r['resolver']}/{r['transport']} {r['rows']}/{r['expected_rows']}"
                                for r in s["resolvers"] if r["status"] == "running"))

    def summary(self, live: bool = False) -> dict:
        now, mono = time.time(), time.monotonic()
        res = [j.live(now, mono) if live else j.summary() for j in self.jobs]
        d = {"run_id": self.run_id, "location": self.location.name, "host": self.host,
             "number": self.number, "status": self.status,
             "scheduled_start": iso(self.scheduled_start), "started_at": iso(self.started_at),
             "ended_at": iso(self.ended_at), "deadline": iso(self.deadline),
             "duration_s": round(self.ended_at - self.started_at, 1) if self.ended_at else None,
             "n_domains": len(self.domains), "rdtypes": list(RDTYPES),
             "rows": sum(j.done for j in self.jobs), "expected_rows": sum(j.total for j in self.jobs),
             "ok": sum(j.ok for j in self.jobs), "failed": sum(j.failed for j in self.jobs),
             "data_file": self.data_path.name, "manifest_file": self.manifest_path.name,
             "resolvers": res}
        d["missing_rows"] = d["expected_rows"] - d["rows"]
        if live:
            etas = [r["eta_s"] for r in res]
            eta = None if any(e is None for e in etas) else max(etas, default=0)
            d.update(elapsed_s=round(now - self.started_at) if self.started_at else None,
                     eta_s=eta, eta_at=iso(now + eta) if eta is not None else None,
                     deadline_in_s=round(self.deadline - now))
        else:
            d["data_bytes"] = self.data_path.stat().st_size if self.data_path.exists() else None
            d["config"] = {"description": self.location.description,
                           "resolvers": [asdict(r) for r in self.location.resolvers],
                           "timeout_s": TIMEOUT_S, "max_inflight": MAX_INFLIGHT}
        return d


# --------------------------------------------------------------------------- #
# Scheduler: one run at a time, run n at t0 + n * interval
# --------------------------------------------------------------------------- #

class Collector:
    def __init__(self, location: Location, domains: list, outdir: Path, interval_s: float,
                 first_delay_s: float, timeout_s: float, max_runs: Optional[int] = None,
                 align: bool = False):
        # Absolute, because the API reports it and the explorer scp's from it (a relative
        # remote path would be resolved against ~ by scp, not against our working dir).
        self.location, self.domains, self.outdir = location, domains, outdir.resolve()
        self.interval_s, self.timeout_s, self.max_runs = interval_s, timeout_s, max_runs
        self.host = socket.gethostname()
        self.t0 = time.time() + first_delay_s
        if align:   # first clock boundary of the interval, in UTC (e.g. 180 min -> 00:00, 03:00, ... UTC)
            self.t0 = math.ceil(self.t0 / interval_s) * interval_s
        self.next_run_at: float = self.t0
        self.current: Optional[Run] = None
        outdir.mkdir(parents=True, exist_ok=True)
        self.history: list[dict] = self._load_history()

    def _load_history(self) -> list[dict]:
        runs = []
        for p in self.outdir.glob("*.json"):
            try:
                m = json.loads(p.read_text())
            except (OSError, json.JSONDecodeError) as e:
                log(f"skipping unreadable run summary {p.name}: {e}")
                continue
            if (self.outdir / m.get("data_file", "")).is_file():
                runs.append(m)
        runs.sort(key=lambda m: m.get("started_at") or "", reverse=True)
        partials = list(self.outdir.glob("*.partial"))
        log(f"{len(runs)} saved run(s) in {self.outdir}"
            + (f"; ignoring {len(partials)} partial file(s) from interrupted runs" if partials else ""))
        return runs

    def slot(self, n: int) -> float:
        return self.t0 + n * self.interval_s

    async def loop(self) -> None:
        n = count = 0
        while self.max_runs is None or count < self.max_runs:
            now = time.time()
            while self.slot(n + 1) <= now:          # skip slots we've already missed
                n += 1
            start = self.slot(n)
            self.next_run_at = start
            if start > now:
                log(f"next run #{n} at {iso(start)}")
                await asyncio.sleep(start - now)
            self.next_run_at = self.slot(n + 1)
            deadline = min(start + self.timeout_s, self.slot(n + 1))
            run = Run(self.location, self.domains, self.outdir, self.host, n, start, deadline)
            self.current = run
            try:
                self.history.insert(0, await run.execute())
            except Exception:  # noqa: BLE001 -- keep the service alive; the next slot still runs
                log(f"run {run.run_id} failed to save:\n{traceback.format_exc()}")
            finally:
                self.current = None
            n += 1
            count += 1

    # ---- API payloads (called from the HTTP thread) ----------------------
    def state(self) -> dict:
        cur = self.current
        return {"location": self.location.name, "host": self.host, "data_dir": str(self.outdir),
                "schedule": {"t0": iso(self.t0), "interval_s": self.interval_s, "timeout_s": self.timeout_s,
                             "next_run_at": iso(self.next_run_at)},
                "current": cur.summary(live=True) if cur else None}

    def runs(self) -> dict:
        return {**self.state(),
                "runs": [{k: v for k, v in m.items() if k != "config"} for m in list(self.history)]}

    def run(self, run_id: str) -> Optional[dict]:
        return next((m for m in list(self.history) if m["run_id"] == run_id), None)


def make_handler(c: Collector):
    class H(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # quiet
            pass

        def send(self, code: int, body: bytes, ctype: str = "application/json") -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(body)

        def json(self, obj, code: int = 200) -> None:
            self.send(code, json.dumps(obj, indent=2).encode())

        def do_GET(self):
            path = urlparse(self.path).path.rstrip("/") or "/"
            try:
                if path == "/":
                    return self.send(200, STATUS_HTML.read_bytes(), "text/html; charset=utf-8")
                if path == "/health":
                    return self.json({"ok": True, "location": c.location.name, "running": c.current is not None})
                if path == "/runs":
                    return self.json(c.runs())
                if path == "/runs/current":
                    s = c.state()
                    return self.json({"current": s["current"], "next_run_at": s["schedule"]["next_run_at"]})
                if path.startswith("/runs/"):
                    m = c.run(path[len("/runs/"):])
                    return self.json(m) if m else self.json({"error": "no such run"}, 404)
                return self.json({"error": "not found"}, 404)
            except Exception as e:  # noqa: BLE001
                return self.json({"error": repr(e)}, 500)

    return H


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

async def amain(a, location: Location, domains: list) -> None:
    c = Collector(location, domains, a.outdir, a.interval_min * 60, a.first_delay_s, a.timeout_min * 60, a.max_runs, a.align)
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(c))
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    log(f"collector for {location.name} on {c.host} | API http://{a.host}:{a.port}/runs | "
        f"every {a.interval_min:g} min{' on the UTC clock' if a.align else ''}, timeout {a.timeout_min:g} min | "
        f"{len(domains)} domains | first run {iso(c.t0)}")
    try:
        await c.loop()
    finally:
        srv.shutdown()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--location", required=True, choices=available_locations(),
                    help="which locations/<name>.json to use")
    ap.add_argument("--host", default="0.0.0.0", help="API bind address (default: 0.0.0.0)")
    ap.add_argument("--port", type=int, default=60615, help="API port (default: 60615)")
    ap.add_argument("--interval-min", type=float, default=60, help="minutes between run starts (default: 60)")
    ap.add_argument("--first-delay-s", type=float, default=30, help="seconds before the first run (default: 30)")
    ap.add_argument("--align", action="store_true",
                    help="start runs on UTC clock boundaries of the interval instead of launch + delay "
                         "(with --interval-min 180: 00:00, 03:00, 06:00 ... UTC)")
    ap.add_argument("--timeout-min", type=float, default=60,
                    help="max minutes per run; a run never overlaps the next slot either (default: 60)")
    ap.add_argument("--domains", type=Path, default=HERE / "domains.txt")
    ap.add_argument("--outdir", type=Path, default=HERE / "data")
    ap.add_argument("--limit", type=int, help="only the first N domains (testing)")
    ap.add_argument("--only", nargs="+", metavar="RESOLVER", help="only these resolvers (testing)")
    ap.add_argument("-n", "--max-runs", type=int, help="exit after N runs (default: run forever)")
    a = ap.parse_args()

    location = load_location(a.location)
    if a.only:
        unknown = set(a.only) - {r.name for r in location.resolvers}
        if unknown:
            raise SystemExit(f"--only: {', '.join(sorted(unknown))} not in {a.location}.json")
        location = Location(location.name, location.description,
                            tuple(r for r in location.resolvers if r.name in a.only))
    domains = load_domains(a.domains, a.limit)
    try:
        asyncio.run(amain(a, location, domains))
    except KeyboardInterrupt:
        log("stopped (an in-progress run is left as a .partial file and ignored)")


if __name__ == "__main__":
    main()
