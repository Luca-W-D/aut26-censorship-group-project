# Analysis

## Data

The raw scraping data is split across dozens of files, one generated for each region every 3 hours.
We publish the aggregated dataset, `responses.jsonl.gz` (~2 GB), on [Google Drive](https://drive.google.com/file/d/1-UCNHm2dd9H-XWdaJ8iB078gBlLMbhT9/view?usp=sharing)
Download it at `analysis/out/responses.jsonl.gz` and skip `aggregate.py`.

```bash
python3 analysis/analyze.py
uv run analysis/graph.py
```

`aggregate.py` rebuilds that file from the raw per-run data (`data-explorer/data/<region>/`), which is not published.

## Pipeline

![Analysis pipeline as a series of scripts, output artifacts, and what each step performs (see below)](./pipeline.png)

- **aggregate.py**: consolidates the dozens of scraping files into `out/responses.jsonl.gz`
  - NOTE: you can download `responses.jsonl.gz` and skip this step.
- **analyze.py**
  - Classifies a website as "resolvable" if either DNS or DoH returns a public IPv4
  - Stage 1, remove sites that block specific regions (they are ≥90% accessible in one region but <50% in another)
  - Stage 2, filter out unreliable DNS. A site is resolvable in a region during a time slot if ≥2 of the region's resolvers answer it
    - 2a, completely filter out flaky sites: drop (region, site) pairs resolvable in <75% of the region's time slots
    - 2b, filter out brief inconsistencies for the remaining sites: ignore the time slots where ≤1 of the region's resolvers answered, so stage 3 only scores resolvers over resolvable time slots
  - Stage 3, find which resolvers fail to return responses for these websites (they answer <10% of the time) and record the dominant failure that they report
- **graph.py**: generate human-readable charts of regional websites (stage 1) and resolver-blocked sites (stage 3)

## Hand-Coding

Rather than reporting individual websites' domains, we report data over website categories. We used a rudimental qualitative coding pipeline to determine website categories. When possible, we discerned their content via the domain alone. If the website's domain didn't immediately reveal its purpose, we searched on Google. If the Google search had top-level results suggesting malicious content or unsafe results, we annotated the websites as such. Otherwise, we relied on the Google provided snippets to infer the type of content. We did not directly visit the sites–although that could remove some ambiguity–due to the pornographic/unsafe nature of the websites (these sites are, after all, banned in some countries).

## Outputs (`out/`)

- `regional_sites.csv`: domain, allowed/blocked regions
- `consistent_failures.csv`: region, resolver, domain, dominant failure
- `latency.csv`: region, resolver, transport, latency_ms (rounded up to 0.1 ms), count of responses
- `stage1_sensitivity.csv`: domain, lowest region, its accessibility, dominant failure there (every site that is regional at some stage 1 threshold)
- `stage3_answer_rates.csv`: (region, resolver, site) triples per 10% band of answer rate
- `regional_blocked.png`, `resolver_enforced_blocks.png`, `latency_cdf.png`
- `sensitivity_stage1.png`, `sensitivity_stage3.png`: how the stage 1 and stage 3 thresholds cut the data
- `latency_isp.png`, `latency_regions.png`

## Results

- **R1. Sites geo-restrict**: Many international government sites are inaccessible from India; there are India-only gambling websites; Europe has some one-off restrictions (possibly due to GDPR)
- **R2. ISPs block, each differently.** Vodafone: NXDOMAIN + consistent timeouts. Orange: `127.0.0.1` sinkhole.
- **R3. Public resolvers fail too.** Google: REFUSED, varies by region (Paris: Russian media, porn, piracy; Hyderabad: gambling). Quad9: threat-list NXDOMAIN + SERVFAIL on hosting sites from Hyderabad that are otherwise accessible.

## Caveats

- Lower bound: misses subtley incorrect DNS responses (public block pages/wrong translations)
- Some flags seem more like broken infra than intentional behavior
- ISP resolvers queried from AWS, not as customers
