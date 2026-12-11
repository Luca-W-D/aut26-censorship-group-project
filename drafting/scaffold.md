# PARALLAX: paper scaffold (v2)

Conventions: "collection location" (never "vantage point"), "timeslot" = one 3-hour round, "public resolver"
(never "open resolver" for what we measure; "open resolver" only when describing Iris/Satellite).
Ohio is labeled `chicago` in the dataset (footnote once, §3.2). `[key]` = BibTeX key.
Numbers checked 2026-12-09 against `analysis/out/*.csv`. Numbers exclude three misconfigured sites (see below).
`→ §x` = argued in §x; refer back, don't repeat.

Top-level sections follow project_writeup.md: Abstract, Introduction, Related Work, Methodology, Results,
Ethics and Limitations, then appendices (team roles, reflection, AI usage). No Discussion or Conclusion section.

Page budget (two-column ACM, ~950 words/page with savetrees); references may run past page 6:
Intro 0.75 · Related 0.8 · Method 0.9 · Results 2.2 (incl. implications, 2 figs + 2 tables) · Ethics/Limits 0.6
→ ~5.3 pages of body + figures. Tight but feasible without cutting ideas; see "Space" at the end.

Excluded sites: the three domains coded Misconfigured (stluke.com.ph, armstrongtoolsupply.com, bybanking.com) are
dropped after Stage 1 via EXCLUDED_DOMAINS in analyze.py. Mentioned once, briefly, in §3.6. All counts below exclude them.

---

# Abstract
A1: One paragraph
 - Problem: users depend on DNS resolvers to reach any content; the public resolvers they turned to as a trusted alternative to their ISP are now under legal pressure to block
 - Method: 3 AWS collection locations (Ohio, Hyderabad, Paris) × Cloudflare, Google, Quad9 + one local ISP each; 20,000 Tranco domains every 3 hours for 12 days; 39.76M queries
 - Finding: public resolvers refuse different domains depending on where the query comes from. Google, the resolver prior work most often uses as an uncensored control, refused 14 domains only from Paris, each with an Extended DNS Error citing a French legal blocking order
 - Takeaway: censorship measurement needs multiple collection locations; for users, no site the local ISP blocked was blocked by more than one public resolver, and querying all three in parallel costs about the same latency as the local ISP

---

# 1 Introduction
P1: Whoever answers a DNS query decides what is reachable
 - DNS underlies all web access, and is also built into configuration of OSes, hardware, vehicles
 - Designed assuming trustworthy parties, plaintext UDP
 - DoH [rfc8484 §9] and DoT [rfc7858 §8] protect the query in transit, not the answer: the resolver can still return a wrong address, or none [rfc8484 §10]
 - DNSSEC authenticates the answer, but deployment is thin: even among ICANN-accredited registrars, only 9.46% of their own domains are signed [sattler2026dnssec]; and a resolver can still decline to respond
 - So most users depend entirely on their ISP's resolver or a large public one
 - (This is the only place the "encryption doesn't help" argument is made; §2.4 and §3 refer back)

P2: Resolvers get it wrong, by accident and on purpose; switching resolvers is the classic workaround
 - Brazil 2011: hijacked DNS servers resolved santander.com.br to a phishing site [zscalerbrazil]
 - Indian ISPs block deliberately, some via DNS (Airtel with NXDOMAIN; ACT, BSNL, and MTNL with a fixed incorrect IP), others via HTTP or SNI filtering [singh2020india §5.1, Table 2]
 - When the block lives in the ISP's resolver, users route around it by switching to a public one: in Turkey in 2014, the addresses of Google's and OpenDNS's resolvers were graffitied across the country [feamsterfiltered, p. 38; anderson2014 §4.1]. The public resolver became the trusted alternative to the ISP, enough that in March 2014 Türk Telekom rerouted traffic for Google's resolver to its own server, which returned false answers [anderson2014 §4.1]

P3: This source of truth is now under pressure
 - European rights holders and courts now demand that public resolvers block sports-streaming sites (in France, on behalf of beIN [quad9aurevoir])
 - France: on Oct 21, 2026 a court imposed daily penalties on Quad9, which refused to block and is withdrawing from France [quad9aurevoir]; OpenDNS already left France, Portugal, and (temporarily) Belgium; a Belgian order (under appeal) would penalize Cloudflare, Google, and Cisco if they do not block by early January 2027 [cloudflarequad9france]
 - If public resolvers block differently in different countries, both their users and the researchers who use them as an uncensored baseline see a different internet depending on where they stand

P4: Research question, approach, contributions
 - RQ: how does an international user's DNS experience vary with their location and choice of resolver?
 - Approach: multiple collection locations × multiple resolvers (prior work does one or the other, → §2), without assuming any resolver is correct
 - Contributions (bulleted, compact):
   1. A 12-day, 39.76M-query dataset from three countries, released with analysis code
   2. Evidence that a public resolver's answers depend on the collection location: Google refused 14 domains only from Paris, each citing a French legal blocking order (§4.4) which informs future research
   3. A per-resolver picture of how blocking is carried out: NXDOMAIN, sinkhole, REFUSED (§4.2–4.4)
   4. For users: no ISP-blocked site was blocked by more than one public resolver, and parallel queries cost about one ISP lookup (§4.5, §4.7)

P5: Who can act (one sentence each; details → §4.6–4.7)
 - Researchers: run Iris-style tooling from many locations, record Extended DNS Errors
 - Policymakers and courts: evidence of how an order is carried out, resolver by resolver
 - Users: query several public resolvers in parallel

---

# 2 Related Work
P0 (one sentence): We extend DNS manipulation measurement; we organize prior work by how many resolvers and how many locations it measures from, since our contribution is combining the two.

## 2.1 Local resolvers checked against a control
P1:
 - OONI detects many kinds of interference, including DNS, from volunteer probes [oonitanzania]. Its older DNS consistency test compared the ISP's answers against Google's resolver, "which we assume to not be tampered with" [ooni-dnspage, ooni-ts002]; that test is now obsolete, and the current test compares against answers from OONI's own test helper [ooni-ts017]
 - ICLab records answers from both the local resolver and a public resolver, and compares them with the same queries from a control node in a US academic network, supplemented by OONI's control data [iclab §III-D, §III-E, §IV-A]
 - Both target the most-studied case, a local resolver manipulating answers
 - How we differ: they judge answers against a control (a trusted resolver, or a control location); we compare several resolvers against each other in each region, looking for differences rather than "correctness"

## 2.2 Many resolvers from one location
P2: Satellite and Iris
 - Satellite queried millions of open resolvers from "a single end-host" [satellite §1], clustering a domain–IP bipartite graph to separate CDNs from interference [satellite §2.4]
 - Iris queried 6,020 open resolvers in 151 countries and territories [Pearce17 §4.1, Table 1], and contributed (i) an ethics framework, based on the Belmont and Menlo reports, that restricts queries to infrastructure resolvers so individual users are not implicated [Pearce17 §3.2, §3.3] (we adopt it, → §5.1), in a design that needs no volunteers [Pearce17 §1]; and (ii) richer checks (HTTP content, TLS certificates, AS, PTR) [Pearce17 §3.4–3.5]
 - Iris's checks are designed to separate normal CDN and geographic variation from manipulation [Pearce17 §3.5.1], though Iris notes some geographically specific deployments still defeated them [Pearce17 §4.3]. We leave these checks to future work (→ §3.1)
 - Iris excluded NXDOMAIN responses and filtered out error responses (mostly timeouts and SERVFAIL) [Pearce17 §4.3], which are exactly the failures we measure
 - Censored Planet adopted "a synthesis of Satellite and Iris" [censoredplanet-ccs20 §2], operated it longitudinally, and still collects [censoredplanet-dashboard]; its 2021 Satellite-v2 added detection of "timeouts, NXDOMAIN, SERVFAIL" [censoredplanet-docs]

P3: The gap: one location sees one policy
 - Neither varied where queries came from: Satellite ran from "a single end-host" [satellite §1], and Censored Planet's Satellite/Iris queried "from a measurement machine at the University of Michigan" [censoredplanet-docs]
 - Three reasons the location matters, all relevant to public resolvers:
   1. Anycast (footnote: an anycast address is shared by many machines; traffic goes to the nearest one) means 8.8.8.8 and 1.1.1.1 are different machines in different places [googlednsfaq, cloudflare1111]; Satellite itself notes that 8.8.8.8 "provides a US-centric view of the world" from its host [satellite §2.2]
   2. The resolver sees the source IP and can tailor its answer; Iris itself names this evasion [Pearce17 §3.6] (quote: "ISP resolvers could choose to manipulate only their own customers")
   3. EDNS Client Subnet exposes the client's subnet to authoritative servers [Pearce17 §3.6]; of ours, only Google sends it, to authoritative servers that support it [googleecs; cloudflarefaq; quad9faq]
 - How we differ: we keep Iris's ethics but collect from several locations (we leave its richer checks to future work, → §3.1)
 - (The mechanism paragraph in §4.4 and §4.6 refer back here rather than re-explaining anycast/ECS)

## 2.3 Public resolvers from many locations
P4: Multi-location platforms answer different questions
 - OONI measures the probe's own resolver; a lookup to a well-known public resolver (e.g., 8.8.8.8) is only an extension [ooni-ts017]
 - RIPE Atlas is the closest infrastructure match, but (i) much of its use is availability monitoring: on one sampled day, at least 85,538 DNS and ping measurements powered a single cloud-status tracker [apnic-atlas2026; cloudlookingglass], (ii) probes are volunteer-hosted [ripeatlas], and RIPE asks users not to "probe sensitive resources (for example, censored domains) that would put probe owners at risk" [apnic-atlas2026], and (iii) by default a user can generate at most 100,000 results/day [ripeatlasudm], far below our ~3.3M/day
 - Transition: some multi-location studies did query several resolvers, but none compared public resolvers against each other across locations. ICLab judged a local and one public resolver against its control, and found public-resolver censorship only for a few sites in Russia, Bulgaria, and Iran [iclab §V-A]; Anderson et al. compared answers across countries and attributed interference with public resolvers to ISPs on the path [anderson2014 §3.4, §4.1]; and a 2021 study queried Cloudflare, Google, and Quad9's unfiltered resolver over DoT/DoH from five countries while asserting, without reporting how this was checked, that they "do not perform DNS manipulation" [jin2021 §4.3.1–4.3.2]

## 2.4 Where we fit
P5: How our methodology is different
 - A few international collection locations × high-traffic public resolvers + one local ISP per location, after courts began ordering the public resolvers themselves to block [cloudflarequad9france]
 - We drop the assumption that any resolver, public or ISP, is correct
 - (DoH note removed from here: the "encryption protects transit, not the answer" point is made once in §1 P1; the transport rule is stated once in §3.2)
 - Existing methods and datasets cannot answer our research question: single-location studies see one instance of each resolver (§2.2), and multi-location studies judge public resolvers against a control or assume them correct, rather than comparing them with each other across locations (§2.3). Answering it requires observing the same resolvers from several countries at the same time, which motivates a new collection rather than reanalysis of existing data

---

# 3 Methodology
## 3.1 Scope and design
P1:
 - Goal: measure the most blatant manipulation: does a resolver fail to return a usable IP?
 - Why not Iris's richer checks (TLS, HTTP content, AS, PTR [Pearce17 §3.4–3.5]): they need more time to validate technically and ethically. Blatant failures give a lower bound that justifies follow-up (this is the single statement of scope; §4 and §5.2 L1 refer back)
 - Design: every (collection location, resolver) pair queries the same domains at the same UTC moments, so differences come from resolver and location, not timing
 - Repetition: every query repeats every 3 hours for 12 days (95 timeslots), a short-term version of the longitudinal measurement Iris names as its next step ("our next step is to operationalize such measurements to facilitate longitudinal analysis" [Pearce17 §6]) and Censored Planet operationalized [censoredplanet-ccs20]; Iris's own collection spanned 2 days [Pearce17 §4.3]. Stages 2–3 (§3.6) score a resolver by the fraction of timeslots it answers, not by a single lookup, so a one-off DNS change cannot produce a flag

## 3.2 Collection locations and resolvers
P2:
 - AWS EC2 in Ohio (us-east-2; footnote: labeled `chicago` in the dataset), Hyderabad (ap-south-2), Paris (eu-west-3). Datacenter hosts avoid volunteers (→ §5.1) and are reproducible
 - Public resolvers from every location over Do53 and DoH: Cloudflare 1.1.1.1, Google 8.8.8.8, Quad9 9.9.9.9 (Quad9's default, malware-blocking service, which blocks domains on its threat-intelligence list [quad9services])
 - One local ISP per location, Do53 only (none offers DoH): CenturyLink/Lumen 205.171.3.65 (Ohio), Vodafone Vi 182.19.95.34 (Hyderabad), Orange 80.15.0.122 (Paris); addresses from public documentation (→ §5.1 E4)
 - 12 (location, resolver) pairs; 21 (location, resolver, transport) streams
 - Transport rule, stated once: we query public resolvers over both transports so an on-path interferer on one cannot masquerade as the resolver; a resolver *answers* a domain in a timeslot if either transport returned a usable IP. Per-transport records are kept in the released dataset. After this, transports are only mentioned again for latency (§4.5)

## 3.3 Domains and schedule
P3:
 - Tranco top-1M [lepochat2019tranco], list K9YYW generated Nov 5, 2026 [tranco-k9yyw]: ranks 1–10,000 + 10,000 sampled uniformly from the rest (seed 2026), to include less popular sites that may not use CDNs; fixed for the study
 - Runs at 00:00, 03:00, … UTC at all three locations (one run per location per timeslot); Nov 8 06:00 UTC – Nov 20 03:00 UTC (12 days)
 - 284 runs (Ohio 95, Hyderabad 94, Paris 95), all complete, no missing rows; 140,000 queries per run, ~33.5 min each; 39,760,000 query records

## 3.4 Collector
P4:
 - Python, dnspython + httpx; A records only
 - Do53 over UDP, retried over TCP if truncated; DoH reuses one HTTP/2 connection per resolver per run
 - 5 s timeout, no retries; ≤50 queries in flight per stream; 1 h run cap (never reached)
 - Leaky-bucket rate limit (smooth, not bursty): 100 qps per public-resolver transport, 10 qps per ISP (justified → §5.1 E3)
 - Recorded per query: timestamp, resolver, transport, domain, rcode, IPs, CNAME chain, min TTL, latency, error
 - aggregate.py merges the per-run files (nothing dropped) into one file grouped by timeslot and location; this is the released dataset

## 3.5 Outcome classification
P5:
 - Each query gets exactly one outcome: ip (≥1 public IPv4) | mangled IP (loopback, private, unspecified, reserved/multicast, e.g. 127.0.0.1, 0.0.0.0) | NXDOMAIN | REFUSED | SERVFAIL | NODATA (NOERROR, no A record) | other rcode (FORMERR, NOTIMP) | timeout | transport error
 - Two families used in §4: *explicit failures* (error rcodes, timeouts, NODATA) and *mangled IPs*. (Moved here from Results P2 to avoid defining them twice)

## 3.6 Analysis stages
P6: (thresholds defined only here; §4 refers back by stage number)
 - Stage 1, regional sites: a site is DNS-accessible in a region in a timeslot if ≥1 of the region's resolvers answers. Regional if accessible in ≥90% of timeslots in one region and <50% in another; set aside (§4.1)
 - Stage 2, unreliable DNS: resolvable in a region/timeslot if ≥2 of its 4 resolvers answer. Drop (region, site) pairs resolvable in <75% of timeslots (flaky); for the rest, ignore timeslots where ≤1 resolver answered (brief outages)
 - Stage 3, resolver-enforced blocks: flag a resolver that answered in <10% of the timeslots where the site was resolvable; record its dominant failure. (We ignore three sites with clearly misconfigured DNS.)
 - Robustness (one sentence each): a Stage 1 "blocked" threshold anywhere from 15% to 80% gives 18–27 regional sites, all dominated by SERVFAIL/NODATA/mangled IP (Fig. A1). Stage 3: 241 triples answer <10% of the time and only 3 answer 10–20%, so the cutoff sits in a near-empty gap
 - [figure? analysis/pipeline.png — recommend cut for space; the stage list is already concise]

P7: Latency and site categories
 - Latency: every Do53 response (rounded up to 0.1 ms); DoH excluded because the ISPs only offer Do53
 - We hand-coded the 198 flagged or regional domains from the domain name, else Google search snippets, without visiting the sites (→ §5.1 E5, §5.2 L5)
   (site_types.csv has 201 rows: these 198 + the 3 excluded sites, kept with their Misconfigured label)

---

# 4 Results
P0 (2–3 sentences, replaces old Results P1/P2): We compare resolvers within each region and across regions, using the stages in §3.6. Despite measuring only blatant failures (→ §3.1), we find deliberate blocking at ISPs and at public resolvers, and regional differences at both.

## 4.1 Sites that block regions themselves (Stage 1)
P1: Separate the site's own geo-blocking first
 - Resolvers depend on authoritative nameservers (Fig. 1, resolver_flow.png), so a site can refuse a whole region and look like a resolver failure
 - 25 regional sites (Fig. 2). Their failures point upstream: 18 mostly SERVFAIL, 4 NODATA, 3 mangled IP; none mostly NXDOMAIN or REFUSED, the codes resolvers use when they block (§4.2–4.4)

P2: What they are
 - Hyderabad: 19 sites unreachable only from India (Government 8, Intl. business 6, Education 2, Gambling 1, Infra 1, Social 1), incl. Pakistani government sites (punjab.gov.pk, punjabpolice.gov.pk) that resolve from Ohio and Paris, and other foreign government sites such as Saudi Arabia's absher.sa; also international businesses (a Romanian perfume company)
 - Not all are blocklists: 3 gambling sites resolve only from India (an allowlist)
 - Paris: 2 sites unreachable only from France (1 government, 1 pornography)
 - One more: patria.org.ve (Venezuelan government) resolves only from Ohio (blocked from Hyderabad and Paris); 19 + 2 + 3 + 1 = 25
 - Implication (one sentence): an authoritative server that restricts by the public resolver's location can masquerade as resolver censorship; confirming these needs more locations

[Fig. 1: resolver_flow.png — single column, small; candidate cut]
[Fig. 2: regional_blocked.png — single column]

## 4.2 ISP blocks (Stages 2–3)
P3: Overview of flags + ISPs
 - 241 (region, resolver, site) flags (Fig. 3, resolver_enforced_blocks.png; categories with <5 flags grouped as Other)
 - Each ISP blocks in its own way:
   - Vodafone (Hyderabad): 114 flags, the most; 92 NXDOMAIN, 22 timeouts; 61 pornography, plus internet infrastructure 13, user-hosted content 11, social media 9, news 4, piracy 4. Singh et al. found Vodafone blocking over HTTP only, not DNS [singh2020india §5.1, Table 2], so DNS blocking here is new since their study
   - Orange (Paris): 35 flags; 27 mangled IP (127.0.0.1), 4 transport errors, 3 timeouts, 1 SERVFAIL
   - CenturyLink (Ohio): 2 (1 timeout, 1 SERVFAIL): broken infrastructure, not blocking
 - Forward pointer: 12 of Orange's flags are the same domains Google refuses in Paris (Table 1, §4.4)

[Fig. 3: resolver_enforced_blocks.png — full width; it is the main figure]

## 4.3 Cloudflare and Quad9
P4:
 - Cloudflare: 0 flags in every region (it fails only on the regional sites, which §4.1 attributes to the sites)
 - Quad9: mostly the same threat-list NXDOMAINs everywhere: Ohio 23, Hyderabad 27, Paris 22 flags; 21 domains are flagged in all three regions, always NXDOMAIN (in Ohio: 13 malicious, 6 pornography; the categories are our labels for the domains, not Quad9's reason, since Quad9 says it blocks only security threats [quad9services])
 - Exception: 4 sites (incl. rr.com, twc.com) fail only from Hyderabad, with SERVFAIL, not NXDOMAIN: likely infrastructure trouble, not policy; but Quad9 users in India still reach fewer sites
 - Quad9 in Paris looks like Quad9 everywhere else: during our window it was still serving France under the October 21 ruling, which it said it would not obey, ahead of its November 24 withdrawal [quad9aurevoir] (§1)
 - [optional figure: drafting/figures/quad9_consistent_vs_local.png — recommend replacing with the two sentences above]

## 4.4 Google: refusals that depend on location
P5: The numbers
 - Paris: 15 flags = 14 REFUSED (5 pornography, 4 news, 3 Russian government, 2 streaming) + 1 SERVFAIL (gst.gov.in, an Indian government site, not a legal block)
 - Hyderabad: 3 REFUSED (1x-bet.mobi, stake.com, polymarket.com: 2 gambling, 1 financial)
 - Ohio: none
 - The Paris and Hyderabad sets are disjoint: no Paris flag is flagged from Hyderabad or Ohio, and vice versa
 - Cloudflare resolved all 14 Paris refusals from the same host

P6: Confirmed, not just "consistent with"
 - On Dec 5, 2026 (after collection) we re-queried each Paris refusal from the Paris host with Extended DNS Errors: all 14 returned EDE code 16, "Censored", a block "due to an external requirement imposed by an entity other than the operator" [rfc8914 §4.17], with Google's explanatory text "subject to a judicial injunction or other governmental blocking order for FR" and a link to a Lumen notice [lumen]. Google's FAQ says it blocks only for security or where "legally required to block a specific domain or domains" [googlednsfaq]
 - The 14 fall under six Lumen notices (Table 1). [TODO: verify each notice's type/date in a browser; the pages block automated access. Until then say "French legal blocking orders", and "court orders" only if every notice is typed Court Order]
 - Same orders, three outcomes: Orange sinkholes 12 of the 14 to 127.0.0.1, Google refuses, Cloudflare answers (merges drafting/figures/same_orders_three_outcomes.png into Table 1 instead of a separate figure)

[Table 1: Google's Paris refusals by Lumen notice, with an Orange column
 | Category | Lumen notices | Domains | Orange |
 | Sports streaming | 83330715, 49870129 | fawanews.sc, yallalive.sx | answered |
 | Russian news & government | 55617888, 80479058 | 1tv.ru, ntv.ru, smotrim.ru, iz.ru, lenta.ru, rg.ru, ria.ru | 127.0.0.1 (all 7) |
 | Pornography | 92306685, 81324536 | fapello.com, hanime.tv, hqporner.com, ok.xxx, xgroovy.com | 127.0.0.1 (all 5) |
 Cloudflare answered all 14.]

P7: Likely mechanism (short; theory → §2.2 P3)
 - Anycast makes per-location policy cheap: each instance can carry its own blocklist. Google says 8.8.8.8 is announced from "nearly all of the Core data centers and Edge Points of Presence" in its network, and its published list of Public DNS locations includes Paris, Mumbai, Delhi, and Columbus, Ohio [googlednsfaq]
 - [figure: google-datacenter-locations.png — recommend cut; the citation carries the point]

## 4.5 Latency
P8: Public resolvers are as fast as, or faster than, the local ISP (Table 2; CDFs in Fig. B1)
 - Hyderabad and Paris: all three public resolvers beat the ISP at the median; Ohio comparable (29–56 ms vs CenturyLink 44.5 ms)
 - Do53 only (the ISPs have no DoH). Hounsel et al., also from AWS EC2 (incl. Ohio), likewise found Cloudflare and Google Do53 faster than the local recursor in page loads [hounsel2020doh §4.2]; DoT/DoH queries are individually slower but can give similar page loads, and faster ones in emulated lossy 4G [hounsel2020doh §4.3]

[Table 2: Do53 latency, median / p90 ms, ~1.9M responses per (region, resolver)
  Ohio: Cloudflare 38.5/320.8, Google 56.1/199.9, Quad9 29.0/184.8, CenturyLink 44.5/194.8
  Hyderabad: Cloudflare 99.0/573.6, Google 35.0/405.4, Quad9 86.5/393.3, Vodafone 155.4/519.6
  Paris: Cloudflare 22.7/176.5, Google 29.5/127.3, Quad9 21.4/164.6, Orange 68.2/188.3]

## 4.6 Implications for researchers and policymakers
P1:
 - A public resolver is not a location-independent baseline: Google's Paris answers carry French legal blocking orders (§4.4). This affects work that used Google's resolver as a control (OONI's older test [ooni-dnspage, ooni-ts002]; Singh et al. counted Google's DoH resolver among five control networks [singh2020india §4.1.2]; Iris used both Google Public DNS servers among its 4 controls [Pearce17 §4.1]) or a control node in one US academic network (ICLab, in its published analysis [iclab §III-E]) (→ §2.1)
 - One collection location sees one anycast instance's policy (→ §2.2); deploy Iris-style tooling from many locations
 - Record Extended DNS Errors: they separate a legal block (EDE 16 + Lumen notice) from a broken nameserver, and gave us an operator-supplied explanation for every Google Paris refusal, which we cross-checked against Lumen (EDEs are unauthenticated and "should be treated only as diagnostic information" [rfc8914 §6]); our collector didn't record them
 - Policymakers and courts: the same French orders appear at Google and Orange but not Cloudflare, from the same host, in three different forms (Table 1). How an order is carried out depends on the resolver, and EDE + Lumen make that visible

## 4.7 Implications for users
P2: Query several public resolvers
 - Even the "reliable backup" can be subverted in transit: days before our collection began, a user reported their ISP intercepting plaintext DNS sent to Google and Cloudflare and returning its own address, which only DoH avoided [hegdedns, lobstersdns] (this is why we query public resolvers over both transports, §3.2)
 - Public resolvers fail on different sites: no (region, site) was flagged by more than one public resolver (find_shared_public_flags), and for every site an ISP blocked, at least two public resolvers answered in the timeslots we scored
 - Caveat in one clause, full argument → §5.2 L6: the pipeline cannot see a block shared by most of a region's resolvers
 - Why several and not just one: any resolver can be ordered to block next (the Belgian order names Cloudflare, §1), and each carries its own blocks (Google's French orders, Quad9's threat list)

P3: Cost and trade-offs
 - Parallel queries, stop at the first usable address: the client waits about as long as the fastest resolver that answers (Table 2); refusals return quickly, so a blocking resolver adds little delay
 - Waiting for several answers lets a client compare them and catch a wrong address (which we don't measure), at the cost of waiting for the slowest resolver (still not sequential)
 - Trade-offs: every lookup goes to three companies (privacy); it bypasses filtering some users chose (Quad9's threat list); "first answer wins" trusts the least honest resolver
 - A stronger client would add Iris's checks (→ §3.1): parallel DNS plus HTTP/TLS checks on each answer

P4: Closing (2–3 sentences, ends Results; no Conclusion section)
 - Where a user asks from changes what a public resolver answers: Google's French blocking orders are visible only from Paris
 - So measurement needs multiple collection locations and should record EDEs; for users, querying Cloudflare, Google, and Quad9 together reached every site the local ISP blocked, at about one ISP lookup's latency

---

# 5 Ethics and Limitations
## 5.1 Ethics
P0: We built Iris's ethical considerations [Pearce17] into the design
 - E1 Collection locations: datacenter hosts, not volunteers, so no person in a censored region sends queries for blocked domains (our reasoning; Iris avoided volunteers for scale [Pearce17 §1]; bias trade-off → §5.2 L2)
 - E2 Resolvers: only large public and ISP infrastructure resolvers, never open resolvers (often DNS forwarders in home routers whose owners could appear to request restricted content [Pearce17 §1, §3.3])
 - E3 Load: leaky bucket at 100 qps per public-resolver transport, vs. published figures: Google's default limit of 1,500 qps per client IP [googlednsisp]; Quad9 asks to be contacted above 500 qps from one egress IP [quad9forwarder]; Cloudflare gives no number but says scanning traffic from one IP may be rate limited [cloudflarenetops]. 10 qps for ISPs, whose infrastructure we expect is less robust. Authoritative servers: top-1M sites, each receiving at most 21 queries per timeslot (one per stream) even with no caching
 - E4 ISP resolver addresses come from public documentation, forums, specs, or explicit hostnames, so they are publicly known, though perhaps not intended for non-customers. Justice principle, as Iris states it following the Belmont and Menlo reports: "the beneficiaries of an experiment should be the same population that bears the risk of that experiment" [Pearce17 §3.2]; these resolvers are the ones the blocking orders target, and our results can inform that policy
 - E5 We never contacted the measured sites, and coded categories without visiting them (protects researchers; costs some label accuracy, → §5.2 L5)

## 5.2 Limitations
 - L1 Lower bound: only blatant failures (→ §3.1); a blockpage hosted on an ISP's own network passes our check. Treat counts as a lower bound and the study as a proof of concept
 - L2 Representativeness: AWS hosts are not residential customers; ISP resolvers are queried from outside their networks. Querying at 100 qps from one IP per location is the kind of traffic Cloudflare says it may rate limit [cloudflarenetops]; Cloudflare had 0 flags, so this did not produce false blocks. A larger study could use local hosting providers in stub ASes that transit through local ISPs. Also only 3 locations, 12 days, one ISP per country
 - L3 Domain list: 20,000 Tranco domains; a 2025 censorship-vendor leak showed Tranco and Citizen Lab lists miss most censored domains [feamsterfiltered, p. 199], so we likely undercount. The domain list is a command-line input, so the study can be rerun with a better list
 - L4 IPv4 only (A records), though IPv6 carries a significant share of traffic
 - L5 Hand-coded categories (198 domains, → §3.6 P7): labels can be wrong, so we report categories rather than sites and treat per-category counts as approximate
 - L6 Shared blocks: with ≤1 of a region's 4 resolvers answering, Stage 2 drops the timeslot and Stage 1 may call the site regional, so a block shared by most of a region's resolvers is invisible. We argue the regional sites are genuinely regional because their failures are upstream errors (SERVFAIL/NODATA), unlike the NXDOMAIN/REFUSED/sinkhole each resolver uses when it does block (§4.1); further research could confirm

---

# Appendix
A. Threshold sensitivity: Fig. A1 sensitivity_stage1.png only (regional sites at each "blocked" threshold, by dominant failure). Stage 3 histogram dropped; its numbers are in §3.6
B. Latency distributions: Fig. B1 latency_cdf.png
C. Team roles: TODO
D. Reflection
 - Didn't work: original IP-stability hypotheses (H1–H3) were less interesting than the regional blocks we found after the European court cases, so we pivoted to failures; a timing bug in the collector produced wrong latencies (fixed); in Hyderabad a large worker pool ran the instance out of memory
 - Surprised: Google refused different domains in different regions; three gambling sites resolved only from India; Pakistani government sites blocked India but not the US or France
 - Claims checked: (1) Google's Paris refusals (find_consistent_failures) were first framed as only "consistent with" French orders; re-queried with dig from Paris, all 14 returned EDE 16 + a Lumen notice. (2) The AI suggested no two public resolvers share a failure from a one-off chat check; used only once analyze.py computed it (find_shared_public_flags): 0 pairs. (3) Optionally one from drafting/claims_checked.md (e.g. Jin et al. asserting rather than showing, or OONI's obsolete Google control)
E. AI usage
 - Claude Code (Anthropic) for collection code, analysis, and drafting
 - Collection: from our spec, AI drafted the collector, EC2 setup, rate-test script, and data explorer; we reviewed and caught issues (a scheduling comparison, per-domain HTTPS handshakes); we ran every collection command on EC2 ourselves after manual verification
 - Analysis: AI implemented aggregate.py, analyze.py, graph.py from stage definitions and thresholds we chose, plus the sensitivity sweeps; reviewed line by line; we hand-coded all site categories
 - Writing: AI turned our outline into a LaTeX draft and handled citations/layout; we revised every section; every number comes from analyze.py or graph.py, except the post-collection EDE re-query; claims checked only in chat were dropped until code computed them

---

# Space: if we run over 6 pages (in order of least loss)
1. Cut Fig. 1 (resolver_flow) → one sentence in §4.1 P1
2. Cut google-datacenter-locations figure (already proposed) and pipeline.png (already proposed)
3. Drop the Cloud Looking Glass example from §2
4. Fold Table 2 into two sentences (keep medians only) since Fig. B1 has the distributions
5. Use run-in paragraph headings instead of subsection headings in §5 (saves heading space only)
