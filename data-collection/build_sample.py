#!/usr/bin/env python3
"""Builds the fixed domain sample ONCE (on your laptop). domains.txt in this folder was
already built this way, copied from measurement/; don't regenerate it mid-study.

    python3 build_sample.py --tranco top-1m.csv --out domains.txt --seed 2026

Keeps Tranco ranks 1..--top ("top") and samples --random domains uniformly from the rest
("random"). Output: domain<TAB>bucket<TAB>rank.
"""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path


def load_tranco(path: Path) -> list[str]:
    """Accepts Tranco CSV ('rank,domain') or a plain txt (one domain per line)."""
    domains: list[str] = []
    with open(path, newline="") as f:
        if path.suffix == ".csv":
            for row in csv.reader(f):
                if len(row) >= 2:
                    domains.append(row[1].strip().lower())
        else:
            domains = [ln.strip().lower() for ln in f if ln.strip() and not ln.startswith("#")]
    return domains


def build_sample(tranco: list[str], top_n: int = 10_000, rand_n: int = 10_000,
                 seed: int = 2026) -> list[tuple[str, str, int]]:
    """Top-N plus a uniform random sample of the remainder. Returns (domain, bucket, rank)."""
    top = [(d, "top", i + 1) for i, d in enumerate(tranco[:top_n])]
    rest = list(enumerate(tranco[top_n:], start=top_n + 1))
    rng = random.Random(seed)
    sampled = [(d, "random", rank) for rank, d in rng.sample(rest, rand_n)]
    return top + sampled


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tranco", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("domains.txt"))
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--top", type=int, default=10_000, help="number of top-ranked domains")
    ap.add_argument("--random", type=int, default=10_000, help="number sampled from the remainder")
    a = ap.parse_args()
    rows = build_sample(load_tranco(a.tranco), top_n=a.top, rand_n=a.random, seed=a.seed)
    with open(a.out, "w") as f:
        for d, b, rank in rows:
            f.write(f"{d}\t{b}\t{rank}\n")
    print(f"wrote {len(rows)} domains to {a.out}")


if __name__ == "__main__":
    main()
