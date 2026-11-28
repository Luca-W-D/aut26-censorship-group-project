#!/usr/bin/env python3
"""
Combine every finished run in data-explorer/data/<region>/ into one file: analysis/out/responses.jsonl.gz

In order to maintain information on the region and run_id, each row includes `vantage` and `run_id` fields.

The outputs are written in groups around when they were collected. Each collector kicked off a run at 00:00Z + 3 hours * n;
thus, we write them in those groups. This allows us to perform grouped analysis, comparing what sites were available at
what times.
"""

from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / "data-explorer" / "data"
DEFAULT_OUT = ROOT / "analysis" / "out" / "responses.jsonl.gz"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA, help="the directory " + \
                    "containing downloaded DNS collector  runs; should have one folder " + \
                    "for each region")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args()

    # The data explorer uses some temp folders like ".incoming" for transfers;
    # omit those folders, since they aren't real regions
    region_dirs = sorted(p for p in args.data.iterdir() if p.is_dir() and not p.name.startswith("."))
    if not region_dirs:
        raise SystemExit(f"no region folders in {args.data}")

    # Make an output file, including parent directories if needed
    args.out.parent.mkdir(parents=True, exist_ok=True)
    # Create a tmp out file with the targeted name + tmp to avoid half files in case of failure
    tmp = args.out.with_name(args.out.name + ".tmp")
    n_runs = 0
    n_rows = 0
    # Iterate over the summary .json files that include metadata on the runs &
    # their output files, and collect (slot, region, run_id, data file) for each run
    runs = []
    for region_dir in region_dirs:
        for summary_path in region_dir.glob("*.json"):
            summary = json.loads(summary_path.read_text())
            data_path = region_dir / summary["data_file"] # data_file has e.g. "chicago_20261108T0600Z-5420a2.jsonl.gz"
            if not data_path.is_file():
                print(f"skipping {summary_path.name}: {data_path.name} not found", file=sys.stderr)
                continue
            slot = summary["run_id"].split("-")[0]
            runs.append((slot, region_dir.name, summary["run_id"], data_path))
    runs.sort()   # by slot, then region

    with gzip.open(tmp, "wt", compresslevel=3) as out:
        for slot, region, run_id, data_path in runs:
            run_rows = 0
            # Copy over the rows from the data file to the aggregated output
            with gzip.open(data_path, "rt") as f:
                for line in f:
                    if line.strip():
                        out.write(line if line.endswith("\n") else line + "\n")
                        run_rows += 1
            print(f"  {region:<10} {run_id}  {run_rows:>7} rows", file=sys.stderr)
            n_runs += 1
            n_rows += run_rows
    tmp.replace(args.out)
    print(f"{n_runs} runs, {n_rows} rows -> {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
