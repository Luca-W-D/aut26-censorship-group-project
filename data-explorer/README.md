# DNS data explorer (runs on your laptop)

```bash
python3 explorer.py          # or: uv run explorer.py   -> opens http://127.0.0.1:8050/#sync
```

Standard library only. Three tabs:

- **Sync**: calls `GET <api>/runs` on every collector in `remotes.json` and lists the saved runs you
  don't have locally yet. Nothing is copied until you press **Download**, which runs `scp` with the ssh
  alias for just those files. A collector that doesn't answer shows as unreachable; the other tabs keep working.
- **Explore**: pick a location and a run. The server loads that run into memory (the last `--cache 3`
  runs stay loaded) and the page shows the per-domain × resolver table. Clicking a domain shows it
  across the runs of that location that are currently loaded.
- **Export**: tick locations / runs (with select-all) to copy the raw `.jsonl.gz` files (plus `.json`
  summaries) into `exports/<timestamp>/<location>/`.

`remotes.json` maps each location to an ssh alias (from `~/.ssh/config`, used by scp) and its collector API URL.
To reach a collector before its port is open in the security group, tunnel it and point `api` at the tunnel:
`ssh -N -L 60615:localhost:60615 ohio`, then set `"api": "http://127.0.0.1:60615"`.

Downloaded data lives in `data/<location>/` with the same file names as on the collector.
