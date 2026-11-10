# DNS collector (runs on each EC2 instance)

The whole folder is self-contained: `scp -r data-collection <host>:~/` and go.

| File | What it is |
|---|---|
| `collector.py` | Long-running service: scheduled runs + HTTP API (`/runs`, `/runs/current`, status page at `/`) |
| `locations/<name>.json` | Which resolvers each location queries, over which transports, at what QPS |
| `domains.txt` | The fixed 20k sample (10k top + 10k random Tranco). `domains_test.txt` = 10 + 10 for testing |
| `smoke.py` | Resolves 3 domains against every resolver of a location and prints a table |
| `setup.sh` | Amazon Linux 2023 setup: deps, UTC, iptables rule for the API port, smoke test |
| `build_sample.py` | How `domains.txt` was built (don't regenerate mid-study) |

## Locations

| Location | ssh alias | Public resolvers (Do53 + DoH, 100 QPS) | Local ISP resolver (Do53 only, 10 QPS) |
|---|---|---|---|
| `chicago` | `ohio` | Cloudflare, Google, Quad9 | CenturyLink / Lumen, US (`205.171.3.65`) |
| `hyderabad` | `hyderabad` | Cloudflare, Google, Quad9 | Vodafone (Vi), India (`182.19.95.34`) |
| `paris` | `paris` | Cloudflare, Google, Quad9 | Orange, France (`80.15.0.122`): **not yet rate-tested** |

## Running it

From `paper-skeleton/` on your laptop, copy the folder over (only code is overwritten; `data/` on the box is kept),
then on the box run setup once and start the collector in tmux. Check the smoke-test lines for the ISP resolver.

**Chicago** (`ohio`, 18.216.70.18)
```bash
scp -r data-collection ohio:~/
ssh ohio
cd ~/data-collection && bash setup.sh chicago
tmux new -s collector 'python3 collector.py --location chicago --port 60615 --interval-min 180 --align 2>&1 | tee -a logs/collector.log'
```

**Hyderabad** (`hyderabad`, 98.130.84.121)
```bash
scp -r data-collection hyderabad:~/
ssh hyderabad
cd ~/data-collection && bash setup.sh hyderabad
tmux new -s collector 'python3 collector.py --location hyderabad --port 60615 --interval-min 180 --align 2>&1 | tee -a logs/collector.log'
```

**Paris** (`paris`, 15.237.109.76)
```bash
scp -r data-collection paris:~/
ssh paris
cd ~/data-collection && bash setup.sh paris     # check the Orange lines in the smoke test
tmux new -s collector 'python3 collector.py --location paris --port 60615 --interval-min 180 --align 2>&1 | tee -a logs/collector.log'
```

Detach with `Ctrl-b d`, reattach with `tmux attach -t collector`. The first log line prints the first run's time (UTC).
Each instance's security group must allow inbound TCP 60615 for the explorer to reach it.

Quick test instead of the real schedule (20 domains, 2 runs, 2 min apart, kept out of `data/`):
```bash
python3 collector.py --location <location> --domains domains_test.txt --interval-min 2 -n 2 --outdir data_test
```

**Schedule.** Run *n* starts at `t0 + n × --interval-min` (default 60), where `t0` is launch + `--first-delay-s` (30).
With `--align`, `t0` is the next UTC clock boundary of the interval instead: the study uses `--interval-min 180 --align`,
so runs happen at 00:00, 03:00, 06:00 … UTC at every location. One run at a time: a run still going when its slot ends (or after
`--timeout-min`, default 60) is stopped and saved with its unfinished resolvers marked `timed_out`. A full run takes
about 35 min (the ISP resolver at 10 QPS is the long pole). If the process is killed mid-run, that run is lost
(left as a `.partial` file and ignored).

**Output** in `data/`: `<location>_<run_id>.jsonl.gz` (one row per query, same format as `measurement/collect.py`)
and `<location>_<run_id>.json` (run summary, written last). Saved runs are reloaded on restart.
Pull them to your laptop with `../data-explorer/explorer.py` (Sync tab).

## Adding a location

1. Copy `locations/chicago.json` to `locations/<name>.json`, set `"name"`, and list its resolvers.
   Each resolver has `"transports": ["do53"]` or `["do53", "doh"]` (with a `"doh"` URL), a `"do53"` IP, and `"qps"`.
2. Add it to `../data-explorer/remotes.json` (ssh alias + `http://<public IP>:60615`).
3. Open TCP 60615 in the instance's security group.
