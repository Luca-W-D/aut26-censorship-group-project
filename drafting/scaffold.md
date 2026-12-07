# PARALLAX: paper scaffold

Numbers marked ✓ were checked on 2026-12-05 against `data-explorer/data/*/*.json` (run summaries) or
`analysis/out/*.csv`. `[key]` = BibTeX key in `paper.bib`.
Naming: the US vantage point is **Ohio** everywhere in the paper (the dataset labels it `chicago`, so say so once in a footnote).

---

# Section: Abstract
A1: One-paragraph summary
 - Problem: To access any content on the internet, eveyrday users depend DNS resolvers. These DNS resolvers, including previously trusted public DNS resolvers, are increasingly the subject of legal pressure to block certain content.
 - Method: 3 AWS vantage points (Ohio, Hyderabad, Paris) × 3 public resolvers + 1 local ISP each, 20k Tranco domains, every 3 h for 12 days, 39.76M queries
 - Finding: public resolvers, including Google (often the "trusted" control), refuse different domains depending on where the query comes from
 - Takeaway: censorship measurement needs multiple vantage points; the three public resolvers together resolved every site the local ISP blocked, and querying them in parallel costs about the same latency

---

# Section 1: Introduction
P1: DNS is foundational to the modern internet but naively designed
 - Translates names for browsing; also built into OS, hardware, and vehicle configuration
 - Whoever answers the query decides what is reachable
 - Originally designed as plaintext UDP packets; current cryptographic defenses can secure communication: DoH, DoT.
 - Those defenses though only secure the communciation; DNSSEc secures the actual content, but adoption is still below 10% as of 6/25 (src: https://www.sciencedirect.com/journal/international-journal-of-information-management-data-insights), and resolves can merely choose not to respond)
 - Therefore, most traffic is still dependent on the responses of ISP/3rd-party DNS resolvers

P3: Resolvers get it wrong, by accident and on purpose
 - Accident/attack: Brazil 2011: hijacked DNS servers resolved santander.com.br to a phishing site [zscalerbrazil] (careful wording: the post says "hijacked DNS servers" / a "poisoned BR nameserver"; it doesn't say the ISP did it on purpose)
 - On purpose: Indian ISPs block via DNS (NXDOMAIN, bogus IPs), HTTP, and SNI; blocklists differ across ISPs, and only 27.6% of blocked sites are blocked by all six [singh2020india]
 - Transition via example of Turkey in 2010s: "8.8.8.8" spray-painted on walls [feamsterfiltered, p. 38]. Shows that the choice of resolver matters, since users could bypass by changing resolvers!

P4: The pressure now reaches public resolvers
 - Copyright and sports-streaming blocking orders moved from ISPs to public resolvers
 - France: court imposed daily penalties on Quad9, which announced in Oct 2026 that it would withdraw from France; OpenDNS previously left France and Portugal; a Belgian order requires Cloudflare, Google, and Cisco to block by Jan 2027 (under appeal); a French court declined penalties against Cloudflare [cloudflarequad9france]
 - Litigation has run for months

P5: Research question and contribution
 - RQ: how does an international user's DNS experience vary with their choice of resolver and their location?
 - Contribution: combine multiple vantage points with multiple public resolvers; prior work does one or the other
 - Headline: "trusted" public resolvers vary by region → breaks the single-baseline assumption
 - Who can act: researchers (deploy Iris-style tooling from many regions); policymakers and courts (evidence of how blocking orders actually get carried out); users (P6)
 - Released dataset (responses.jsonl.gz, 39.76M rows ✓) and code

P6: Good news for users
 - Together, Cloudflare / Google / Quad9 resolved every site the local ISP blocked
 - Their latencies are similar, and a client can send the queries in parallel and take the first usable answer, so the workaround costs little extra time

---

# Section 2: Related Work
P1: Comparing local resolvers to a control
 - OONI [ooni]: volunteers; compares the ISP resolver against Google as the control (dns-consistency test)
 - ICLab [iclab]: compares ISP & Googles (the latter because of on-path manipulation) against a central control compares against its own control node
 - Shared weakness: hard to 'compare' DNS responses, as manipulation looks like geo/CDN load balancing; OONI's reverse lookup misses shared-CDN overlap

P2: These early studies were improved by future researchers, especially through two papers that measured many resolvers from one vantage point
 - Satellite [satellite]: bipartite domain–IP graph to handle CDNs; open resolvers queried from one location
 - Iris [Pearce17]: also one measurement location against many remote open DNS resolvers ("vantage points"); builds a robust ethics frameworks (explicitly explains why their volunteer-less architecture protects end users; also the open resolver selection process protect open-resolver operators) and richer checks (HTTP content, TLS certs, AS) that catch subtle in-network blockpages while avoiding CDN false positives
 - The methodologies of Satellite and Iris are still in use through Censored Planet, now named Satellite-v2 (https://docs.censoredplanet.org/dns.html) [censoredplanet]

P3: Why one vantage point isn't enough
 - Anycast (footnote: definition): 8.8.8.8 / 1.1.1.1 serve each vantage point from a different instance
 - The resolver sees the source IP and can tailor its answer
 - EDNS Client Subnet passes the client subnet to authoritative servers (Iris quote, footnote)
 - Multi-location platforms answer different questions: OONI (local vs. public only), RIPE Atlas [ripeatlas] (availability, not content; footnote: CloudLooking.Glass)
 - Gap: little overlap between "many resolvers" studies and "many locations" studies

P4: Where we fit
 - A few international vantage points × high-traffic public resolvers (not open resolvers) + one local ISP each
 - DoH/DoT note (short, possibly a footnote): encryption protects the DNS packets in transit, not whether the resolver returns the right answer. Every block we measure is the resolver's own decision, so DoH/DoT can't defend against it. (Our DoH queries saw the same blocks as Do53, since a resolver "answers" if either transport returns an IP). We still collected this data, though, for DoH and D53 for all non-ISP resolvers since future research may want to use our dataset

---

# Section 3: Methodology
P1: Overview
 - Goal: measure the most blatant manipulation: does a resolver fail to return a usable IP?
 - Why: the more robust methods of manipulation detection by Iris would identify more failure points. However, we would need more time to properly verify the ethics and implementations of those other collection methods (TLS certificates + port 80). Instead, we focused on the most blatant examples to establish a lower bound and justify follow-up rsearch.
 - Design: same domains at the same UTC moments for every (vantage point, resolver) pair

P2: Vantage points
 - AWS EC2: Ohio (us-east-2), Hyderabad (ap-south-2), Paris (eu-west-3)
 - Why datacenter hosts: ethics (no volunteers), reproducibility; footnote on the `chicago` label

P3: Resolvers, domains, and schedule
 - Resolvers:
   - Public, from every vantage point, over Do53 and DoH: Cloudflare 1.1.1.1, Google 8.8.8.8, Quad9 9.9.9.9 (filtered service)
   - One local ISP per vantage point, Do53 only (no DoH endpoint): CenturyLink/Lumen 205.171.3.65 (Ohio), Vodafone Vi 182.19.95.34 (Hyderabad), Orange 80.15.0.122 (Paris)
   - ISP IPs come from public documentation (link to Ethics E4)
   - 12 (vantage point, resolver) pairs; 21 (vantage point, resolver, transport) streams
 - Domain sample:
   - Tranco top-1M [lepochat2019tranco] downloaded 2026-11-05; ranks 1–10,000 + 10,000 sampled uniformly from the rest (seed 2026)
   - Fixed for the whole study; the random half covers non-CDN and self-hosted sites
 - Schedule, dates, volume:
   - Runs at 00:00, 03:00, … UTC at all three vantage points → each 3-hour timeslot has one run per vantage point
   - 2026-11-08 06:00Z → 2026-11-20 03:00Z (12 days) ✓
   - 284 runs (Ohio 95, Hyderabad 94, Paris 95) ✓; all complete, 0 missing rows ✓
   - 140,000 queries per run; 39,760,000 query records ✓; each run took ~33.5 min ✓

P4: Collector
 - Python, dnspython, httpx; A records only
 - Do53 over UDP, retried over TCP if truncated; DoH reuses one HTTP/2 connection per resolver per run
 - 5 s timeout, no retries; ≤50 in-flight queries per stream; 1 h run cap (never hit)
 - Leaky bucket: 100 QPS per public-resolver transport, 10 QPS for ISPs
 - Record per query: timestamp, resolver, transport, domain, rcode, IPs, CNAME chain, min TTL, latency, error
 - aggregate.py merges per-run files into one file, grouped by timeslot then vantage point
 - responses.jsonl.gz released (Google Drive); the per-run files are combined into it with no data dropped, so we publish the one file

P5: Outcome classification
 - Each query → exactly one outcome: ip (≥1 public IPv4) | invalid_ip (loopback, private, 0.0.0.0 …) | nxdomain | refused | servfail | nodata | other_rcode | timeout | transport_error
 - A resolver "answers" a domain in a timeslot if either transport returned ip (footnote: to control for on-path attacks, since we want to control against ISP intervention against resolvers)

P6: Filtering and analysis stages (thresholds defined here only; Results refers back)
 - Stage 1 (regional sites): accessible = ≥1 resolver in the region answers. Regional if accessible in ≥90% of timeslots in one region and <50% in another. Not included in later stages (code check: `analyze.py:398-399` ✓)
 - Stage 2 (unreliable DNS): a site is resolvable in a region during a timeslot if ≥2 of the region's 4 resolvers answer it
   - 2a, completely filter out flaky sites: drop (region, site) pairs resolvable in <75% of the region's timeslots
   - 2b, filter out brief inconsistencies for the remaining sites: ignore their timeslots where ≤1 of the region's resolvers answered, so Stage 3 only scores a resolver over timeslots where the site was resolvable
 - Stage 3 (resolver-enforced blocks): flag a resolver answering <10% of the timeslots where the site was resolvable; record its most common failure ("dominant failure")
 - Threshold sensitivity: results barely move with the thresholds. Stage 1 finds the same 25 regional sites for any blocked threshold from 47% to 68%; in Stage 3, 248 resolvers answer <10% of the time (the flags) and only 4 answer 10–20%, so the 10% cutoff sits in a near-empty gap ✓ (figures in Appendix A)
 - Latency: every Do53 response, rounded up to 0.1 ms; DoH excluded from the comparison because the ISPs only offer Do53
 - Hand-coding of flagged domains into categories (site_types.csv, 210 domains ✓): from the domain name, else Google search snippets; never visited the sites

[figure: REPO_ROOT/analysis/pipeline.png]

---

# Section 4: Results
P1: Scope
 - We measure only the most blatant failure (no usable IP); future work: Iris-style HTTP/AS/PTR checks to catch blockpages on an ISP's own network
 - Even so, it finds real manipulation and regional patterns
 - Two types of error: explicit responses (error rcodes, timeouts, nodata), and mangled IPs Mangled IP: invalid_ip (loopback / private / unspecified)
 - Compared within a region (resolver vs. resolver) and across regions

[figure: resolver_flow.png, DNS resolution dependencies]

P3: Separating the site's own geo-blocking (Stage 1)
 - Recursive resolvers depend on authoritative nameservers, so a site can refuse a whole region itself
 - 25 regional sites ✓ (see §3 for the thresholds)

[figure: regional_blocked.png]

P4: What regional sites look like
 - Hyderabad sees the most: 19 sites unreachable only from India ✓ (Government 8, Intl. Business 6, Education 2, Gambling 1, Infra 1, Social 1)
 - Pakistani government sites resolve from Ohio/Paris but not India; other foreign government sites, e.g. Saudi absher.sa
 - International businesses, e.g. a Romanian perfume company
 - Allowlist: 3 gambling sites resolve only from India ✓
 - Paris: 3 sites unreachable only from France ✓ (Government 2, Pornography 1)
 - Confirming these needs more vantage points. Authoritative server georestrictions based on the location of a public resolver may affect DNS studies' measurements

P5: Resolver-enforced blocks (Stages 2–3)
 - 248 (region, resolver, site) flags ✓

[figure: resolver_enforced_blocks.png]

P6: ISPs
 - Vodafone (Hyderabad): 114 ✓, the most; 92 NXDOMAIN, 22 timeout ✓; 61 pornography, plus infra, user-hosted content, social, news, piracy
 - Orange (Paris): 36 ✓; 27 mangled IP (127.0.0.1) ✓, 4 timeout, 4 transport_error, 1 servfail
 - CenturyLink (Ohio): 3 ✓, all timeouts → broken infrastructure, not blocking
 - Pattern: each ISP blocks differently, but Paris and India have a clear pattern (footnote: You can actually hit some DNS resolvers for extended DNS error codes, and – at least Google – Google will respond with the relevant Lumen database takedown request. You can then see what other domains were taken down for that same requests)

P7: Cloudflare and Quad9
 - Cloudflare: 0 flags in every region ✓ (can't resolve the regional sites, which Stage 1 attributes to the sites themselves)
 - Quad9: the same threat-list NXDOMAINs everywhere (13 malicious, 6 porn, …): Ohio 24, Hyderabad 28, Paris 23 ✓
 - Quad9 in Paris looks like Quad9 everywhere else, even though the French penalty ruling and Quad9's planned withdrawal came during or just before our window [cloudflarequad9france]
  - India only: 4 internet-infrastructure sites return SERVFAIL only from Hyderabad ✓. The different error type points to infrastructure trouble – not intentional manipulation – but the result is the same: Quad9 users in India have access to fewer sites than Quad9 users in France.
 

P8: Google
 - REFUSED that varies by region: Paris 15 flags ✓ = 14 REFUSED (5 pornography, 4 news, 3 government [Russian: iz.ru, rg.ru, ria.ru], 2 streaming) + 1 SERVFAIL (gst.gov.in, an Indian government site; not a legal block); Hyderabad 3 REFUSED (2 gambling, 1 financial) ✓; Ohio none
 - Confirmed, not just "consistent with": Google labels every Paris refusal as a French legal order
   - Re-queried manually from Paris box on 2026-12-05 (after collection), `dig +noall +comments` for lumen records
   - All 14 flagged REFUSED domains return Extended DNS Error 16 (Censored) [rfc8914]: "subject to a judicial injunction or other governmental blocking order for FR", each with a Lumen notice [lumen]
   - Cloudflare answered every one of them from the same box (NOERROR)
 - Legal pressure varies by region: the 14 domains fall under 6 Lumen notices, grouped by content
   - Lumen lists each notice as a court order without naming the law, so we report them as French court orders and don't attribute them to a specific law

[table: Google's Paris refusals by Lumen notice]

| Category | Lumen notice | Example sites |
|---|---|---|
| Sports streaming | [83330715](https://lumendatabase.org/notices/83330715), [49870129](https://lumendatabase.org/notices/49870129) | `fawanews.sc`, `yallalive.sx` |
| Russian news | [55617888](https://lumendatabase.org/notices/55617888), [80479058](https://lumendatabase.org/notices/80479058) | `1tv.ru`, `ntv.ru`, `smotrim.ru`, `iz.ru`, `lenta.ru`, `rg.ru`, `ria.ru` |
| Pornography | [92306685](https://lumendatabase.org/notices/92306685), [81324536](https://lumendatabase.org/notices/81324536) | `fapello.com`, `hanime.tv`, `hqporner.com`, `ok.xxx`, `xgroovy.com` |
 - Hyderabad: 3 REFUSED (1x-bet.mobi, stake.com, polymarket.com) all resolve from Paris
 - Possible Mechanism: anycast lets each location give different answers; datacenter/PoP map

[figure: google-datacenter-locations.png; caption cites [googlelocations]]

P9: Latency: public resolvers are as fast as, or faster than, the local ISP
 - Do53 only (the ISPs have no DoH, so every resolver is on the same transport); ~1.9M Do53 responses per (region, resolver) ✓. Median / p90 in ms ✓:
   - Ohio: Quad9 29.0/184.8, Cloudflare 38.5/320.8, CenturyLink 44.5/194.8, Google 56.1/199.9
   - Hyderabad: Google 35.0/405.4, Quad9 86.5/393.3, Cloudflare 99.0/573.6, Vodafone 155.4/519.6
   - Paris: Quad9 21.4/164.6, Cloudflare 22.7/176.5, Google 29.5/127.3, Orange 68.2/188.3
 - In Hyderabad and Paris, all three public resolvers beat the local ISP at the median; in Ohio they're comparable (29–56 ms vs. CenturyLink's 44.5 ms)
 - The public resolvers' medians are within ~2× of each other in Ohio and Paris and ~3× in Hyderabad (35 vs. 99 ms)

[figure: latency_cdf.png]

P10: Implications for researchers and policymakers
 - Undercuts using 8.8.8.8 (or Google DoH) as the uncensored control: OONI [ooni], ICLab [iclab], Singh et al. [singh2020india]. Google's Paris answers carry French legal orders
 - Run Iris-like tooling from many regions: one vantage point sees one anycast instance's policy
 - Ask for EDE: Extended DNS Errors [rfc8914] separate a legal block (EDE 16 + Lumen notice) from a broken nameserver, and gave us ground truth for every Google refusal in Paris. Measurement tools should record them (our collector didn't)
 - Policymakers and courts: the same French orders show up at Google but not at Cloudflare from the same box, so how an order is carried out depends on the resolver, and EDE + Lumen make that visible

P11: Implications for users: query the public resolvers together
 - The "reliable backup" can fail too: a user found their ISP hijacking DNS, posted during our collection window [hegdedns, lobstersdns]
 - The 3 public resolvers together resolved every site the local ISP blocked: an ISP-flagged site was only scored in timeslots where ≥2 of the region's 4 resolvers answered (Stage 2, `MIN_RESOLVERS_ANSWERING` in analyze.py), so whenever the ISP failed, ≥2 public resolvers answered
   - "Blocked" = the ISP's Stage 3 flags (Vodafone 114, Orange 36, CenturyLink 3 ✓, §4 P6); CenturyLink's 3 are timeouts (broken infrastructure), so say "blocked or failed" if they're included
 - Public resolvers fail on different sites: no (region, site) was flagged by more than one public resolver ✓ (analyze.py, `find_shared_public_flags`)
 - Why several, not just one: any one resolver can be ordered to block next (the Belgian order names Cloudflare), and each carries its own blocks (Google: French legal orders; Quad9: threat list)
 - Cost: a client sends the queries in parallel and likely exits on the first usable IP, so it pays close to the fastest resolver that answers (§4 P9); refusals come back fast, so a blocking resolver adds little delay. Hounsel et al. found DoH/DoT can give *faster* page loads than Do53 [hounsel2020doh] → parallel encrypted queries could even be a speedup
 - Waiting for more than one answer adds robustness: the client can compare resolvers' answers and catch one that returns a wrong IP (which we don't measure), at the cost of waiting for the slower ones
 - Caveats: parallel queries send every lookup to three companies (privacy), bypass filtering some users chose on purpose (Quad9's threat list), and a "first answer wins" client trusts the least honest resolver

---

# Section 5: Ethics
E-intro: We adopted Iris's framework [Pearce17]
E1: Datacenter vantage points, not volunteers (removes risk to users in censored regions)
E2: Public infrastructure resolvers only, never open resolvers (home routers)
E3: Leaky bucket (smooth, not bursty): 100 QPS vs. published guidance (Google 1,500 [googlednsisp], Quad9 500 [quad9forwarder], Cloudflare none [cloudflareratelimit]); 10 QPS for ISPs; ~2 QPS average per transport
E4: ISP IPs from public documentation, forums, hostnames; justice principle: the resolvers we query are the ones these blocking orders target, and our results can inform that policy
 - Never contacted the sites; categories coded without visiting them

# Section 6: Limitations
L1: Only blatant failures, so the counts are a lower bound; treat the study as a proof of concept
L2: AWS ≠ residential users; ISP resolvers queried from outside their networks (relevant to the Vodafone contrast); future: local hosts with stub ASes
L3: 20k Tranco domains; 2025 censorship-vendor leak shows Tranco / Citizen Lab lists miss most censored domains [feamsterfiltered, p. 199] → undercount; rerunning with another domain list is just a command-line flag
L4 (maybe): 3 vantage points, 12 days, one ISP per country
L5: IPv4, when IPv6 recently reached 50% of traffic in some domains (src: Borja Sotomayor's networking course)
L6: Site categories are hand-coded (site_types.csv, 210 domains): from the domain name alone when it was clear, otherwise from Google search snippets; we didn't visit the sites (many are pornographic or flagged as unsafe). Domain names can mislead, so labels can be misannotated; we report categories, not individual sites, and treat per-category counts as approximate
L7: The pipeline can't see a block when at most one of the region's four resolvers answers: Stage 2 needs ≥2 answering, and with none answering Stage 1 calls the site regional. So two public resolvers sharing a block is only detectable if the third public resolver and the ISP both answer; e.g. Google + Quad9 + Orange all blocking a site in Paris would be invisible. So the §4 P11 claim covers the ISP blocks we identified, not blocks shared by most of a region's resolvers

---

# Section 7: Conclusion (short)

# Appendix A: Threshold sensitivity
[figure: sensitivity_stage1.png, sensitivity_stage3.png]

# Section: Team roles

# Appendix: Reflection & AI usage (rubric item, 10 pts)
 - (a) didn't work: original H1–H3 (IP stability) weren't as interesting as the regional blocks after digging into the Europe situation; timing-script error → fixed latency numbers; Hyderabad OOM when spawning many worker pool
 - (b) surprise: Google's per-region REFUSED; India-only gambling allowlist; Pakistan's government websites blocking requests from India but not the US or France.
 - (c) claims checked against data / a running system:
   - Google's Paris refusals: Stage 3 flagged them (`find_consistent_failures`, analyze.py:311-328 → consistent_failures.csv); the AI first framed them as "consistent with" French blocking orders, so we re-queried each from the Paris box (`dig +noall +comments`) and all 14 returned EDE 16 citing a French court order and a Lumen notice
   - "No two public resolvers share a failure": the AI suggested it from a one-off check in chat; we didn't use it until analyze.py computed it (`find_shared_public_flags`, analyze.py:331-337, logged in main): 0 (region, site) pairs
 - AI-usage appendix: prompts + how we checked the output
