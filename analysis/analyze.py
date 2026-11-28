#!/usr/bin/env python3
"""
See analysis/README.md for an overview of what happens here:
1. Identify regional sites (sites that don't respond to DNS requests from all regions)
2. For the remaining "global" sites, identify when they are resolvable in each region
3. Filter out global sites that are inconsistently available (e.g. bad infrastructure)
4. Of consistently available global sites, are there resolvers that consistently fail to
   return their DNS translations?

NOTE: Download `out/responses.jsonl.gz` or run aggregate.py before this file

Definitions:
  usable IP: a public IPv4 address: parses as IPv4 and is not private (10.*, 192.168.*, ...),
             loopback (127.*), unspecified (0.0.0.0), multicast, etc..
  outcome: what one query returned, exactly one of
             ip               at least one usable IP
             invalid_ip       only non-usable IPs (e.g. 127.0.0.1, 0.0.0.0, 10.x)
             nxdomain | refused | servfail | nodata (NOERROR, no records) | other_rcode
             timeout          no response in time
             transport_error  any other failed query (HTTP error, connection error, ...)
  slot: the 3-hour timeslot every run belongs to, the start of its run_id ("20261119T120000Z").
        Every region runs at the same UTC times, so one slot holds one run per region.
  resolver: a (region, resolver) pair, e.g. (hyderabad, cloudflare); 12 of them with 3 regions.
            It "answers" a site in a slot if either of its transports (Do53 or DoH) returned ip.
  accessible in a region: at least one resolver in that region answered.

Stage 0. Read the scrape data once and count everything the later stages need.
Stage 1. Remove regional sites. A site is regional if it is accessible in at
         least 90% of timeslots in some region and in less than 50% of slots in
         some other region. The remaining sites are the global sites.
         [ARTIFACT]: regional_sites.csv: domain, allowed_regions, blocked_regions
Stage 2. Identify DNS-resolvable sites, per region. A global site is resolvable
         in a region during a timeslot if at least two resolvers in that region
         answered it. (region, site) pairs resolvable in less than 75% of their
         timeslots have unreliable DNS and are dropped.
Stage 3. Find resolvers that consistently fail to resolve these sites. For every
         resolver and resolvable site in the resolver's region, its answer rate is
         (replied resolvable timeslots) / (requested resolvable timeslots).
         Flagged if that rate is below 10% (it failed more than 90% of the time).
         dominant_failure is the most common outcome of its queries in the resolvable slots where
         it did not answer.
         [ARTIFACT]:consistent_failures.csv: region, resolver, domain, runs_answered,
                                            runs_resolvable, dominant_failure, failures
"""

from __future__ import annotations

import argparse
import csv
import functools
import gzip
import ipaddress
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RESPONSES = ROOT / "analysis" / "out" / "responses.jsonl.gz"
DEFAULT_OUT_DIR = ROOT / "analysis" / "out"

REGION_ALLOWED_THRESHOLD = 0.9 # stage 1: accessible in at least this fraction of slots
REGION_BLOCKED_THRESHOLD = 0.5 # stage 1: accessible in less than this fraction of slots
MIN_RESOLVERS_ANSWERING = 2 # stage 2: resolvable in a slot if at least this many resolvers in the region answered
MIN_RESOLVABLE_FRACTION = 0.75 # stage 2: drop (region, site) pairs resolvable in less than this fraction of slots
RESOLVER_ANSWER_THRESHOLD = 0.1 # stage 3: flag a resolver answering less than this fraction

NEEDED_FIELDS = ["vantage", "run_id", "resolver", "transport", "domain", "ok"]
RCODE_OUTCOME = {"NXDOMAIN": "nxdomain", "REFUSED": "refused", "SERVFAIL": "servfail", "NOERROR": "nodata"}

@functools.cache
def is_usable_ip(text: str) -> bool:
    """
    True if `text` is a public IPv4 address (see "usable IP" above).
    Cache since we will query the same IPs millions of times
    """
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return False
    if address.version != 4:
        return False
    return address.is_global and not address.is_multicast and not address.is_reserved


def outcome_of(row: dict) -> str:
    """The outcome of one query (see 'outcome' above)."""
    if row["ok"] is not True:
        if row.get("error") == "timeout":
            return "timeout"
        return "transport_error"
    ips = row.get("ips") or []
    for ip in ips:
        if is_usable_ip(ip):
            return "ip"
    if ips:
        return "invalid_ip"
    return RCODE_OUTCOME.get(row.get("rcode"), "other_rcode")


def read_slots(path: Path):
    """Yield (slot, outcomes, n_duplicates) once per slot, where outcomes is
        {domain: {(region, resolver): [outcome of each transport]}}
    and n_duplicates counts the repeated rows that were skipped.

    aggregate.py writes each slot's rows next to each other. We check that as we go:
    once a slot's rows end, that slot must never show up again, and each region has only
    one run per slot.
    """
    finished_slots = set()
    current_slot = None
    outcomes = defaultdict(lambda: defaultdict(list))   # domain -> (region, resolver) -> [outcome per transport]
    run_of_region = {}
    seen = set()
    n_duplicates = 0
    with gzip.open(path, "rt") as f:
        for line_no, line in enumerate(f, start=1):
            row = json.loads(line)
            for field_name in NEEDED_FIELDS:
                if field_name not in row:
                    raise SystemExit(f"{path}:{line_no}: field '{field_name}' missing")
            run_id = row["run_id"]
            region = row["vantage"]
            slot = run_id.split("-")[0]

            # If we have progressed to the next timeslot, then go ahead and
            # yield the last run's outputs
            if slot != current_slot:
                if current_slot is not None:
                    yield current_slot, outcomes, n_duplicates
                    finished_slots.add(current_slot)
                if slot in finished_slots:
                    raise SystemExit(f"{path}:{line_no}: slot {slot} is split up; re-run aggregate.py")
                # Reset vars
                current_slot = slot
                outcomes = defaultdict(lambda: defaultdict(list))
                run_of_region = {}
                seen = set()
                n_duplicates = 0

            run_of_region.setdefault(region, run_id)
            
            query = (run_id, row["domain"], row["resolver"], row["transport"])
            if query in seen:
                n_duplicates += 1
                continue
            seen.add(query)

            outcomes[row["domain"]][(region, row["resolver"])].append(outcome_of(row))
    if current_slot is not None:
        yield current_slot, outcomes, n_duplicates

# ============================================================
# Stage 0: read the scrape data
# ============================================================

@dataclass
class Counts:
    """
    Every summary statistic needed for the 3 stages, calculated in 1 pass
    Generated once per execution, but keyed as tuples for per-region/per-resolver granularity

      stage 1: region_accessible / region_asked       -> is the site regional?
      stage 2: region_resolvable / region_asked       -> is the site resolvable in this region?
      stage 3: resolvable_answered / resolvable_asked -> does this resolver fail the site?
               failures                               -> how it failed (dominant_failure)
    """
    n_slots: int = 0
    n_duplicates: int = 0
    region_asked: Counter = field(default_factory=Counter)       # (region, domain) -> n. timeslots the region's run queried domain
    region_accessible: Counter = field(default_factory=Counter)  # (region, domain) -> n. of those where >=1 resolver returned a usable IP
    region_resolvable: Counter = field(default_factory=Counter)  # (region, domain) -> n. of those where >=2 resolvers returned a usable IP
    resolvable_asked: Counter = field(default_factory=Counter)   # (region, resolver, domain) -> n. resolvable timeslots the resolver was queried
    resolvable_answered: Counter = field(default_factory=Counter)  # (region, resolver, domain) -> n. of those where it returned a usable IP
    failures: defaultdict = field(default_factory=lambda: defaultdict(Counter))  # (region, resolver, domain) -> Counter of outcomes in resolvable timeslots it failed


def count_responses(path: Path) -> Counts:
    """One pass over the data (it big; don't read three times)."""
    counts = Counts()
    for _, outcomes, slot_duplicates in read_slots(path):
        counts.n_slots += 1
        counts.n_duplicates += slot_duplicates
        for domain, resolvers in outcomes.items():
            # (region, resolver) -> True if Do53 or DoH returned a usable IP
            resolver_answered = {}
            for (region, resolver), transport_outcomes in resolvers.items():
                resolver_answered[(region, resolver)] = "ip" in transport_outcomes

            # region -> how many of its resolvers answered (missing = 0)
            regions_asked = {region for region, _resolver in resolver_answered}
            n_answering = Counter()
            for (region, resolver), did_answer in resolver_answered.items():
                if did_answer:
                    n_answering[region] += 1

            # for stage 1
            for region in regions_asked:
                counts.region_asked[(region, domain)] += 1
                if n_answering[region] >= 1:
                    counts.region_accessible[(region, domain)] += 1

            # for stages 2 and 3
            for region in regions_asked:
                if n_answering[region] >= MIN_RESOLVERS_ANSWERING:
                    counts.region_resolvable[(region, domain)] += 1
            for (region, resolver), did_answer in resolver_answered.items():
                if n_answering[region] < MIN_RESOLVERS_ANSWERING:
                    continue
                key = (region, resolver, domain)
                counts.resolvable_asked[key] += 1
                if did_answer:
                    counts.resolvable_answered[key] += 1
                else:
                    counts.failures[key].update(resolvers[(region, resolver)])
    return counts


# ==== Stage 1: remove regional sites ================================================

def find_regional_sites(counts: Counts) -> list[list[str]]:
    """-> [domain, allowed_regions, blocked_regions] for every regional site."""
    p_accessible = defaultdict(dict)   # domain -> {region: fraction of slots accessible}
    for (region, domain), n_asked in counts.region_asked.items():
        p_accessible[domain][region] = counts.region_accessible[(region, domain)] / n_asked

    regional_sites = []
    for domain, rates in sorted(p_accessible.items()):
        allowed = sorted(region for region, rate in rates.items() if rate >= REGION_ALLOWED_THRESHOLD)
        blocked = sorted(region for region, rate in rates.items() if rate < REGION_BLOCKED_THRESHOLD)
        if allowed and blocked:
            regional_sites.append([domain, " ".join(allowed), " ".join(blocked)])
    return regional_sites


# ==== Stage 2: identify DNS-resolvable sites ========================================

def find_resolvable_sites(counts: Counts, global_sites: list[str]) -> list[tuple[str, str]]:
    """(region, site) pairs where a global site was resolvable (>= 2 resolvers in the region
    answered) in at least 75% of the region's slots."""
    is_global = set(global_sites)
    resolvable_sites = []
    for (region, domain), n_asked in counts.region_asked.items():
        if domain not in is_global:
            continue
        if counts.region_resolvable[(region, domain)] / n_asked >= MIN_RESOLVABLE_FRACTION:
            resolvable_sites.append((region, domain))
    return sorted(resolvable_sites)


# ==== Stage 3: find resolvers that consistently fail these sites ====================

def dominant(failures: Counter) -> str:
    """Most common outcome; ties broken alphabetically."""
    return sorted(failures.items(), key=lambda item: (-item[1], item[0]))[0][0]


def find_consistent_failures(counts: Counts, resolvable_sites: list[tuple[str, str]]) -> list[list]:
    """-> [region, resolver, domain, runs_answered, runs_resolvable, dominant_failure, failures]."""
    resolvable = set(resolvable_sites)
    consistent_failures = []
    for (region, resolver, domain), n_resolvable in counts.resolvable_asked.items():
        if (region, domain) not in resolvable:
            continue
        n_answered = counts.resolvable_answered[(region, resolver, domain)]
        if n_answered / n_resolvable >= RESOLVER_ANSWER_THRESHOLD:
            continue
        failure_counts = counts.failures[(region, resolver, domain)]
        failure_text = " ".join(f"{outcome}:{n}" for outcome, n in sorted(failure_counts.items()))
        consistent_failures.append([region, resolver, domain, n_answered, n_resolvable,
                                    dominant(failure_counts), failure_text])
        assert n_answered <= n_resolvable <= counts.region_resolvable[(region, domain)], (region, resolver, domain)
    return sorted(consistent_failures)


# ==== Run all stages ================================================================

def write_csv(path: Path, header: list[str], rows: list[list]) -> None:
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--responses", type=Path, default=DEFAULT_RESPONSES, help="output of aggregate.py")
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args()
    if not args.responses.is_file():
        raise SystemExit(f"{args.responses} not found; run analysis/aggregate.py first")

    # Stage 0
    counts = count_responses(args.responses)
    all_sites = sorted({domain for _region, domain in counts.region_asked})

    # Stage 1
    regional_sites = find_regional_sites(counts)
    regional_domains = {domain for domain, _allowed, _blocked in regional_sites}
    global_sites = [domain for domain in all_sites if domain not in regional_domains]

    # Stage 2
    resolvable_sites = find_resolvable_sites(counts, global_sites)

    # Stage 3
    consistent_failures = find_consistent_failures(counts, resolvable_sites)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.out_dir / "regional_sites.csv",
              ["domain", "allowed_regions", "blocked_regions"], regional_sites)
    write_csv(args.out_dir / "consistent_failures.csv",
              ["region", "resolver", "domain", "runs_answered", "runs_resolvable", "dominant_failure", "failures"],
              consistent_failures)

    regions = sorted({region for region, _domain in counts.region_asked})
    print(f"stage 0: {counts.n_slots} slots, {len(all_sites)} sites, {len(regions)} regions "
          f"({', '.join(regions)}); ignored {counts.n_duplicates} duplicate rows", file=sys.stderr)
    print(f"stage 1: {len(regional_sites)} regional sites -> regional_sites.csv; "
          f"{len(global_sites)} global sites", file=sys.stderr)
    blocked_per_region = Counter()
    for _domain, _allowed, blocked in regional_sites:
        blocked_per_region.update(blocked.split(" "))
    for region in regions:
        print(f"  blocked in {region:<10} {blocked_per_region[region]:>6} sites", file=sys.stderr)
    for region in regions:
        n = sum(1 for resolvable_region, _domain in resolvable_sites if resolvable_region == region)
        print(f"stage 2: {region:<10} {n:>6} resolvable sites; {len(global_sites) - n} dropped as resolvable "
              f"in < {MIN_RESOLVABLE_FRACTION:.0%} of slots", file=sys.stderr)
    print(f"stage 3: {len(consistent_failures)} (region, resolver, site) failures -> consistent_failures.csv",
          file=sys.stderr)
    per_resolver = Counter((region, resolver) for region, resolver, *_ in consistent_failures)
    for (region, resolver), n in sorted(per_resolver.items()):
        print(f"  {region:<10} {resolver:<12} {n:>6} sites answered < {RESOLVER_ANSWER_THRESHOLD:.0%}",
              file=sys.stderr)


if __name__ == "__main__":
    main()
