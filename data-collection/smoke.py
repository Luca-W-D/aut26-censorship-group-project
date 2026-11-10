#!/usr/bin/env python3
"""Smoke test for one location: resolves a few domains against every resolver and
transport in locations/<location>.json and prints a table. Nothing is written to disk.
Uses the same query code as collector.py, so if this works the runs will too.

    python3 smoke.py --location chicago
    python3 smoke.py --location hyderabad tiktok.com bbc.co.uk
"""
from __future__ import annotations

import argparse
import asyncio

import httpx

from collector import TIMEOUT_S, available_locations, load_location, query_do53, query_doh

DEFAULT_DOMAINS = ["google.com", "wikipedia.org", "example.com"]


async def smoke(location: str, domains: list[str]) -> int:
    loc = load_location(location)
    print(f"{loc.name}: {loc.description}\n")
    print(f"{'resolver':<12} {'transport':<9} {'domain':<20} {'ms':>7}  result")
    print("-" * 90)
    failures = 0
    async with httpx.AsyncClient(http2=True, timeout=TIMEOUT_S) as client:
        for r in loc.resolvers:
            for t in r.transports:
                for d in domains:
                    res = await (query_do53(d, "A", r.do53) if t == "do53" else query_doh(d, "A", r.doh, client))
                    failures += not res["ok"]
                    out = (f"{res['rcode']} {res['n_ips']} IPs {' '.join(res['ips'][:3])}"
                           if res["ok"] else f"FAIL {res['error']}")
                    print(f"{r.name:<12} {t:<9} {d:<20} {res['latency_ms']:>7.1f}  {out}")
    print(f"\n{'OK' if not failures else f'{failures} FAILED'}")
    return failures


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--location", required=True, choices=available_locations())
    ap.add_argument("domains", nargs="*", default=DEFAULT_DOMAINS)
    a = ap.parse_args()
    raise SystemExit(1 if asyncio.run(smoke(a.location, a.domains)) else 0)


if __name__ == "__main__":
    main()
