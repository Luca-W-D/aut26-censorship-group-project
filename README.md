# PARALLAX

- **Video:** https://youtu.be/P7v9HrYjLk8
- **Paper:** `paper.pdf`
- **Dataset:** [`responses.jsonl.gz`](https://drive.google.com/file/d/1-UCNHm2dd9H-XWdaJ8iB078gBlLMbhT9/view?usp=sharing) (~2 GB, aggregated DNS responses)
- **Reproducing the figures:** see `analysis/README.md`

| Folder | What it is |
|---|---|
| `data-collection/` | The DNS collector that ran on each EC2 instance, its per-location resolver configs, and the 20k domain list. |
| `analysis/` | Aggregation, the three-stage analysis, the figures, and the hand-coded site categories. |
