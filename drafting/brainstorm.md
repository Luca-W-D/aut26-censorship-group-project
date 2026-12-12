The following content describes the structure of the paper that we're going to write.
We split up the sections by the final sections we will have of our paper. In order to
differentiate paper content from the prompt itself, please rely on the commands surrounded
by brackets, such as [START CONTENT].

[START CONTENT]

===
Metadata

Title:
 - PARALLAX: Publicly Accessible Resolvers against Longitudinal Location-Aware eXploration

Authors:
 - Riya Singh (riyas), Luke Jimenez (lukejimenez), Luca Dovichi (lucadovichi)

===

Abstract: Rubric requires an abstract
 - Problem: everyday users depend on DNS resolvers to reach any content, and the public resolvers users turned to as a trusted alternative to their ISP are now the subject of legal pressure to block content
 - Method: 3 AWS collection locations (Ohio, Hyderabad, Paris) × Cloudflare, Google, Quad9 + one local ISP each; 20,000 Tranco domains every 3 hours for 12 days; 39.76M queries
 - Finding: public resolvers refuse different domains depending on where the query comes from. Google, the resolver prior work most often uses as an uncensored control, refused 14 domains only from Paris, each with an Extended DNS Error citing a French court order
 - Takeaway: censorship measurement needs multiple collection locations; for users, the three public resolvers together resolved every site the local ISP blocked, and querying them in parallel costs about the same latency as the local ISP

===

Introduction: States the problem in the first page; explains why it matters with citations; names who can act on the results and what they could do
 - DNS is a core service supporting the internet, including the free exchange of information and also just everything because it is built into configuration files (so OS, hardware, vehicles, etc.). Whoever answers a DNS query decides what is reachable
 - Despite its importance, DNS has a naive design (assumes all parties are trustworthy; plain UDP). Some cryptographic defenses to secure communication and trust answers; however, the far majority of users are still dependent on DNS resolvers hosted by their ISP or large global organizations.
    - DoH/DoT encrypt the query in transit, but that defends the communication, not the answer: the resolver can still return a wrong address, or none
    - DNSSEC authenticates the answer, but adoption remains below 10%, and a resolver can still simply decline to respond
 - These resolvers, especially ISPs', are known to make errors, both unintentionally and intentionally. Include example from Brazil and then Indian ISPs
    - Brazil 2011: hijacked DNS servers resolved santander.com.br to a phishing site (careful wording: "hijacked DNS servers", not the ISP on purpose)
    - Indian ISPs block deliberately via DNS (NXDOMAIN or bogus IPs), among other methods
 - When blocks live in the ISP's resolver, users can route around them by switching resolvers (assuming no on-path manipulation): in Turkey in the 2010s, "8.8.8.8" was spray-painted on walls. This introduces the idea of alternative public resolvers, e.g. Google here
 - Most recently, European lawmakers have demanded that DNS resolvers modulate their responses to block access to sports streaming sites.
 - Contentious issue, starting with local ISPs and expanding to public resolvers, resulting in months long lawsuits
    - France: court imposed daily penalties on Quad9, which refused to alter its answers; Quad9 is withdrawing from France
    - OpenDNS already left France and Portugal; a Belgian order (under appeal) requires Cloudflare, Google, and Cisco to block domains by January 2027
 - If public resolvers block differently in different countries, both the users who rely on them and the researchers who use them as an uncensored baseline see a different internet depending on where they stand
 - In light of these developments, we designed and ran a measurement study to answer how international users' DNS experience varies depending on their location and choice of DNS resolvers
 - Combining existing research methods, we novelly combined multiple collection points with multiple DNS resolvers (prior work does one or the other) without assuming public resolvers are accurate. Ultimately, the publicly accessible dataset we produced reveals that previously trusted DNS resolvers vary their DNS responses, complicating existing collection methods. Researchers can address this issue by extending current software with multiple collection points.
 - Who can act: researchers (deploy Iris-style tooling from many regions); policymakers and courts (evidence of how blocking orders are actually carried out, resolver by resolver); users (a cheap defense)
 - We release our dataset (39.76M query records) and analysis code
 - Finally, our results also have optimistic findings for end-users. Although most DNS resolvers fail to translate some domain names, we find that it's feasible for users to query multiple simultaneously with no degredation, bypassing all censorship that we identified
    - Cloudflare, Google, and Quad9, even when they block sites, fail to translate different sets of sites; therefore, users can likely query multiple DNS resolvers to get around those that their local ISP blocks. Although this claim needs a caveat (*maybe we discuss in limitations), every site that a local ISP blocked was only blocked by at most 1 public resolver; this indicates that blocking is not ubiquitous, so querying multiple dns resolvers can get around their swiss-cheese style blocking (note that this needs a more formal, structured definition in the style of papers in this field)
    - Latencies similar to the local ISP's, so a client can query in parallel and take the first usable answer

Citations:
 - rfc8484: Hoffman & McManus, "DNS Queries over HTTPS (DoH)", RFC 8484, 2018
 - sattler2026dnssec: Sattler, "A data-driven analysis of DNSSEC self-deployment among ICANN-accredited registrars", 2026
 - zscalerbrazil: Sobrier, "Brazilian Bank Targeted by Phishing Site and DNS Poisoning", Zscaler, 2011
 - singh2020india: Singh, Grover, Bansal, "How India Censors the Web", WebSci 2020
 - feamsterfiltered: Feamster, "Filtered: How Corporations, Governments, and Algorithms Control What You See Online", 2026 (p. 38, Turkey graffiti)
 - cloudflarequad9france: Nemeroff & Smits, "Quad9's Withdrawal from France: A Canary in the Coal Mine", Cloudflare blog, Nov 2026
 - Pearce17: Pearce et al., "Global Measurement of DNS Manipulation" (Iris), USENIX Security 2017

===

Related Work:
 - Our work extends the well established field of DNS manipulation research.
 - (not to be written, this is context): the following attempt to organize existing research around common threads for purposes of informing how our methodology compares to/extends existing work

Theme 1: Local resolvers checked against a control
    - OONI -> identifies a broad range of failures including DNS, from volunteers [oonitanzania]. Its original DNS consistency test compared an ISP's answers against Google's resolver, "which we assume to not be tampered with" [ooni-dnspage, ooni-ts002]; that test is now obsolete, and the current test compares against OONI's own test helper instead [ooni-ts017]
    - ICLab -> records DNS answers from both the local resolver and a public resolver (e.g., 8.8.8.8), and compares them with the same queries repeated on a control node in a US academic network [iclab §III-D, §III-E, §IV-A]
 - These foundational papers study the most-researched case, where a local resolver manipulates responses.
 - How we differ: they trust a single control [ooni-dnspage; iclab §III-E]; we compare several resolvers against each other in each region to evaluate differences rather than 'correctness'.

Theme 2: Many resolvers from one location
 CDNs and other nuances of DNS manipulation were explicitly addressed by subsequent research by Scott et al (Satellite) who used graph-based analysis of domain-and-IP bipartite matchings to analyze anomalies. Scott et al queried roughly 280,000 open DNS resolvers from a single location [satellite §1, §5], similar to the Iris methodology developed by Pearce et al. in 2017. Satellite and Iris (6,020 resolvers in 151 countries [Pearce17 Table 1]) both classified DNS responses from globally distributed open resolvers, but Iris importantly defined and implemented ethical constraints on DNS measurement to protect the operators of the open resolvers it queries [Pearce17 §3.2], and avoided volunteers altogether [Pearce17 §1]. Iris also included far more robust DNS response logic, as they compared not only IP responses but also HTTP content, TLS certificates, and AS information [Pearce17 §3.5]. This allows for a more robust classification of DNS manipulation, though Iris itself notes an adversary could "inject incorrect IP addresses within the same AS as the targets" and evade it [Pearce17 §3.6]. It aims to avoid false positives by mapping rotating IPs to the same CDN network [Pearce17 §3.5.1], though ICLab estimated "83.8% of the DNS responses considered censored by Satellite-Iris may be false positives" because of its fallback to a single control resolver [iclab §VII]. Censored Planet adopted "a synthesis of Satellite and Iris" [censoredplanet-ccs20] and continues to collect data [censoredplanet-dashboard]
 - The gap: both ran from a single collection point (Satellite: "a single end-host" [satellite §1]; Iris: "We conduct
measurements and scans from IP addresses having a PTR record identifying __the machine__ as a “research scanner.”" [Pearce17 §3.6]). As one possible constraint, anycast routing (footnote: unlike a unicast IP that is specific to a machine, anycast IPs are shared across machines and inbound network traffic is routed to the closest instance) can constrain these collection points (especially for public resolvers like 8.8.8.8 [googlednsfaq] and 1.1.1.1 [cloudflare1111]). Second, since the resolver can see the source IP of the incoming request, it could augment its response depending on the location of the requester [Pearce17 §3.6]. Last, EDNS* Client Subnet could reveal the collection location to the authoritative nameservers, affecting resolver responses (of the resolvers we measure, only Google sends ECS [googleecs]; 1.1.1.1 and 9.9.9.9 do not [cloudflarefaq; quad9services]). A measurement from one location therefore sees one instance's policy.
 - How we differ: we borrow Iris's ethics framework (and hope to eventually apply its robust methodology that's better at catching other forms of anipulation), but we instead collect from multiple locations instead of one

Theme 3: Public resolvers from many locations (closest work)
 Other DNS measurement tools like the previously discussed OONI and RIPE Atlas are capable of collecting measurements from multiple locations. OONI though measures the probe's own network resolver against OONI's test helper, recording a lookup to a resolver like 8.8.8.8 only as an extension [ooni-ts017]. RIPE Atlas is the closest infrastructure match and could extend our study globally, but its DNS use is largely availability monitoring rather than the content returned (e.g., at least 85,538 DNS tests and pings powered the availability tracker Cloud Looking Glass on a single day [apnic-atlas2026; cloudlookingglass]); many probes are volunteer-hosted [ripeatlas] (which Iris's framework avoids), and a user can generate at most 100,000 results per day [ripeatlasudm], far below the volume of our collection. Prior multi-location work compares a local resolver against one public resolver [iclab §V-A], observes ISPs interfering with public resolvers on the path [anderson2014], or, in 2020, queried Cloudflare, Google, and Quad9's unfiltered resolver from five countries, stating without reported evidence that these resolvers "do not perform DNS manipulation" [jin2021 §4.3].
 - How we differ: we measure several public resolvers from the US, India, and France after courts began ordering public resolvers themselves to block, and we design our methodology to look for manipulation from all resolvers -- dropping the common assumption that public resolvers infallible (ISP + public resolvers) [cloudflarequad9france]

Where we fit:
 Our paper therefore designed a novel methodology to best address the specific question we had—in response to recent events—focusing on international collection points and high-traffic DNS resolvers.
 - Where we fit: a few international collection locations × high-traffic public resolvers + one local ISP resolver per region
 - DoH/DoT note: we collected both Do53 and DoH for the public resolvers, but encryption only protects queries in transit, not whether the resolver returns the right answer [rfc8484 §9]; every block we measure is the resolver's own decision, so DoH/DoT can't defend against it. A resolver counts as answering if either transport returns an address; per-transport data kept in the released dataset for future work (this can be condensed to a lot less)

\* the last two paragraphs will likely bleed together and need explicit transitions. For example, after organizing the research that collects data from multiple locations, we might want to note that 'some studies that collected data from multiple locations did query multiple resolvers.' However, this was not intended to audit the other resolvers, and these studies either attriuted DNS manipulation for alternate resolvers to on-path manipulation or assumed that the public resolvers returned the correct answer (any others were then incorrect). We instead... (continue w rest of last content about how we fit))

\* "an active adversary can still attempt to
evade our measurements. Upstream resolvers could use
EDNS Client Subnet [16] to only manipulate results for
certain target IP ranges, or ISP resolvers could choose
to manipulate only their own customers" -iris [Pearce17 §3.6]

Citations:
 - ooni: Filastò & Appelbaum, "OONI: Open Observatory of Network Interference", FOCI 2012 (project overview only; does not describe the DNS tests, so don't cite it for DNS claims)
 - cloudflarequad9france: (see Introduction citations) Nemeroff & Smits, "Quad9's Withdrawal from France: A Canary in the Coal Mine", Cloudflare blog, Nov 2026 ("Quad9 is not the first public DNS resolver to withdraw from a country following blocking orders"), https://blog.cloudflare.com/quad9-withdrawal-from-france/
 - ooni-ts002: OONI, "DNS Consistency" spec ts-002, v0.2.0, status: obsolete, https://github.com/ooni/spec/blob/master/nettests/ts-002-dns-consistency.md
 - ooni-ts017: OONI, "Web Connectivity" spec ts-017, 2024-02-14-001, status: current, https://github.com/ooni/spec/blob/master/nettests/ts-017-web-connectivity.md
 - ooni-dnspage: OONI, "DNS Consistency" test description, https://ooni.org/nettest/dns-consistency/
 - oonitanzania: OONI, "OONI Analysis on the Blocking of the X Social Media Platform in Tanzania", 2025, https://ooni.org/post/2025-tanzania-blocked-twitter/
 - iclab: Niaki et al., "ICLab: A Global, Longitudinal Internet Censorship Measurement Platform", IEEE S&P 2020, https://arxiv.org/abs/1907.04245
 - satellite: Scott, Anderson, Kohno, Krishnamurthy, "Satellite: Joint Analysis of CDNs and Network-Level Interference", USENIX ATC 2016, https://homes.cs.washington.edu/~arvind/papers/satellite.pdf
 - Pearce17: Pearce et al., "Global Measurement of DNS Manipulation" (Iris), USENIX Security 2017, https://www.usenix.org/system/files/conference/usenixsecurity17/sec17-pearce.pdf
 - censoredplanet-ccs20: Raman, Shenoy, Kohls, Ensafi, "Censored Planet: An Internet-wide, Longitudinal Censorship Observatory", ACM CCS 2020, https://dl.acm.org/doi/10.1145/3372297.3417883
 - censoredplanet-dashboard: Censored Planet Dashboard, https://dashboard.censoredplanet.org/ (accessed 2026-12-09)
 - anderson2014: Anderson, Winter, Roya, "Global Network Interference Detection over the RIPE Atlas Network", FOCI 2014, https://www.usenix.org/system/files/conference/foci14/foci14-anderson.pdf
 - apnic-atlas2026: Nosyk, "A day in the life of RIPE Atlas", APNIC Blog, Apr 8, 2026, https://blog.apnic.net/2026/04/08/a-day-in-the-life-of-ripe-atlas/
 - cloudlookingglass: Cloud Looking Glass, Cloudflare DNS status, https://cloudlooking.glass/status/cloudflare/dns-1d.html
 - ripeatlas: RIPE NCC, Probes API docs ("hosted by volunteers worldwide"), https://atlas.ripe.net/docs/apis/rest-api-reference/probes/
 - ripeatlasudm: RIPE NCC, "User-Defined Measurements", Quotas ("Up to 100,000 results can be generated per day"), https://atlas.ripe.net/docs/getting-started/user-defined-measurements.html
 - googlednsfaq: Google, "Public DNS FAQ" (anycast), https://developers.google.com/speed/public-dns/faq
 - cloudflare1111: Cloudflare, "Introducing DNS Resolver, 1.1.1.1", 2018 ("served by Cloudflare's Global Anycast Network"), https://blog.cloudflare.com/dns-resolver-1-1-1-1/
 - rfc8484: Hoffman & McManus, "DNS Queries over HTTPS (DoH)", RFC 8484, 2018, §9, https://www.rfc-editor.org/rfc/rfc8484
 - googleecs: Google, "ECS Guidelines" (Google Public DNS "auto-detect[s] ECS support in authoritative name servers"), https://developers.google.com/speed/public-dns/docs/ecs
 - cloudflarefaq: Cloudflare, "1.1.1.1 FAQ" ("Does 1.1.1.1 send EDNS Client Subnet header? No."), https://developers.cloudflare.com/1.1.1.1/faq/
 - jin2021: Jin, Hao, Wang, Cotton, "Understanding the Impact of Encrypted DNS on Internet Censorship", WWW 2021 (§4.3.1–4.3.2: queried 1.1.1.1, 8.8.8.8, 9.9.9.10 from China, Denmark, Iran, Portugal, US; asserts "those popular DoT/DoH resolvers do not perform DNS manipulation" with no method or data reported), https://shhaos.github.io/papers/www21-DoE.pdf
 - quad9services: Quad9, "Service Addresses and Features" (ECS only on 9.9.9.11; 9.9.9.9 is the recommended non-ECS service), https://quad9.net/service/service-addresses-and-features

===
Methodology
Draw from current methodology.tex (note our hypotheses have changed so those need to go away), and the source code in ./data-collection/ that was actually run (the paper content was updated after drafting it for an initial proposal because of additional learning and current events, assume this version is the one we want to write about), and ask any questions needed. Must answer:
> Measurement projects: what data, how it was collected (dates, vantage points, tools, sample sizes), how it was processed and filtered, and how it was analyzed, at a level a reader could reproduce.
Proceed with all steps through generating the aggregated dataset (pre-analysis)

 - Goal: measure the most blatant manipulation, does a resolver fail to return a usable IP? Iris's richer checks (TLS certificates, HTTP content) would find more, but need more time to validate technically and ethically; blatant failures give a lower bound that justifies follow-up work
 - Design: every (collection location, resolver) pair queries the same domains at the same UTC moments, so differences come from resolver and location, not timing
 - Collection locations: AWS EC2 Ohio (us-east-2; footnote: dataset labels it `chicago`), Hyderabad (ap-south-2), Paris (eu-west-3). Datacenter hosts avoid volunteers (see Ethics) and are reproducible
 - Resolvers:
    - Public, from every location, over Do53 and DoH: Cloudflare, Google, Quad9 (filtered provider that blocks domains on its threat list)
    - One local ISP per location, Do53 only (none offers DoH): CenturyLink/Lumen (Ohio), Vodafone Vi (Hyderabad), Orange (Paris); IPs from public documentation (see Ethics 4)
    - 12 (location, resolver) pairs; 21 (location, resolver, transport) streams
 - Domains: Tranco top 1M downloaded Nov 5, 2026; top 10,000 + 10,000 sampled uniformly from the rest (seed 2026), to capture less popular sites that may not use CDNs; fixed for the study
 - Schedule and volume: runs at 00:00, 03:00, ... UTC at all three locations (each 3-hour timeslot = one run per location); Nov 8 06:00 UTC to Nov 20 03:00 UTC (12 days); 284 runs (Ohio 95, Hyderabad 94, Paris 95), all complete, no missing rows; 140,000 queries per run, ~33.5 min each; 39,760,000 query records
 - Collector: Python, dnspython + httpx; A records only; Do53 over UDP with TCP retry if truncated; DoH reuses one HTTP/2 connection per resolver per run; 5 s timeout, no retries; ≤50 in flight per stream; 1 h run cap (never reached); leaky bucket (avoids spiky traffic) at 100 qps per public-resolver transport, 10 qps per ISP
 - Recorded per query: timestamp, resolver, transport, domain, rcode, IPs, CNAME chain, min TTL, latency, error
 - Aggregation: merge script combines per-run files (no data dropped) into one file grouped by timeslot and region, which we release
 - Outcomes, exactly one per query: ip (≥1 public IPv4) | invalid ip (loopback, private, unspecified, e.g. 127.0.0.1, 0.0.0.0) | NXDOMAIN | REFUSED | SERVFAIL | NODATA (NOERROR, no records) | misc rcode (FORMERR, NOTIMP) | timeout | transport error. A resolver "answers" a domain in a timeslot if either transport returned ip
 - Analysis stages (thresholds defined here; Results refers back):
    - Stage 1, regional sites: DNS-accessible in a region/timeslot if ≥1 of the region's resolvers answers; regional if accessible in ≥90% of timeslots in one region and <50% in another; set aside
    - Stage 2, unreliable DNS: resolvable if ≥2 of the region's 4 resolvers answer; drop (region, site) pairs resolvable in <75% of timeslots (flaky); for the rest, ignore timeslots where ≤1 resolver answered (brief unavailability)
    - Stage 3, resolver-enforced blocks: flag a resolver that returned an address in <10% of the timeslots where the site was resolvable; record its dominant failure
 - Thresholds barely matter (Appendix): Stage 1 "blocked" threshold from 15% to 80% gives 18–27 regional sites, all failing mostly with SERVFAIL/NODATA/mangled IP; Stage 3 from 10% to 20% adds only 4 flags (near-empty gap)
 - Latency: every Do53 response, rounded up to 0.1 ms; DoH excluded since the ISPs only offer Do53
 - Hand-coded the 210 flagged and regional domains into categories, from the domain name or Google search snippets, without visiting the sites

NOTE: we only need to mention once that we collect both D53 and DoH for public resolvers in order to defend against on-path manipulation, as we allow their responses to come from either transport method. Then we don't need to continue to discuss it in the methodology (unless it's crucial to some point, such as the upcoming — see results — latency discussion)

Citations:
 - lepochat2019tranco: Le Pochat et al., "Tranco: A Research-Oriented Top Sites Ranking Hardened Against Manipulation", NDSS 2019

===
Results

Q: How does an international user's DNS experience vary with their choice of DNS resolver and their location?

P1: We measured the most blatant form of DNS manipulation—habitual behavior of a DNS resolver refusing or failing to respond with a valid IP address. In future research, this measurement should be extended to include the metrics that Iris collects: whether the same HTTP content is returned, the AS of the IP, or PTR lookups. This would extend our experiment to identify more nuanced DNS manipulation, such as an ISP returning an blockpage via an IP hosted on their own network. Despite our own method's simplicity, it was able to identify instances of DNS manipulation and demonstrates the regional phenomena that we hope future research investigates.

P2: We analyzed two types of failure over the duration of the study: explicit DNS failure and mangled IP responses. Explicit DNS failure incldues reported errors, timeouts, and empty responses (NODATA). Mangled IP responses include loopback, private, or unspecified addresses. For each resolver, we identified when it failed to translate a domain name. We repeated this comparison across resolvers within a region and across regions to identify instances of a resolver habitually failing on some domaisn

[figure, DNS resolution dependencies: resolver_flow.png]

## Subsection: Sites that block regions themselves

P3: Before attributing failures to resolvers, we first needed to resolve any failures caused by their downstream services. Reference to the DNS figure in figures/image.png, calrifying that esolvers are dependent on authoritaive namesservers. Sites can refuse regions from acessing their sites. How we operationlized that calculation (Stage 1), and what we found
 - 25 regional sites; failures point to the site, not the resolver: 18 mostly SERVFAIL, 4 NODATA, 3 mangled IP; none mostly NXDOMAIN or REFUSED (the dominant failures in resolver-enforced blocking)

[figure, regionally restricted types: regional_blocked.png]

P4: High-level overviews of region-restricted sites that are likely refused by the site themselves. India has the most (19 sites unreachable only from India), including neighboring Pakistan's governemnt sites that block India traffic only (resolve from Ohio and Paris), and other foreign government sites such as Saudi Arabia's absher.sa. Other unavaialble sites include international businesses like a Romanian perfume company. Not all regional restrictions appear to be a blacklist though: three gambling sites were only available *within* India, suggesting a whitelist. Two sites are unreachable only from France (one government, one pornography). This is an interesting phenomena that requires additional collection points to truly validate, and could be further studied by other research.
 - Already matters for measurement: authoritative servers that restrict by the location of a public resolver can falsely present as resolver censorship

## Subsection: Resolver-enforced blocks

P5: Finally, we noted which resolvers within a region refused to provide domain translations for otherwise accessible sites (Stages 2–3: 248 (region, resolver, site) flags). Figure of resolver_enforced_blocks.png (Cloudflare has none; categories with <5 flags grouped as Other)

P6: Analysis of French + Indian ISP, common trends and patterns. What the block pattern looks like (NXDOMAIN). Each ISP blocks differently
 - Vodafone (Hyderabad): 114 flags, the most; 92 NXDOMAIN, 22 timeouts; 61 pornography plus internet infrastructure, user-hosted content, social media, news, piracy
 - Orange (Paris): 36 flags; 27 mangled IP (127.0.0.1), 4 timeouts, 4 transport errors, 1 SERVFAIL
 - CenturyLink (Ohio): 3 (2 timeouts, 1 SERVFAIL), broken infrastructure rather than blocking

P7: Analysis of Cloudflare and Quad9. Cloudflare is good across all, 0 flags in every region (though unable to resolve regional sites); Quad9 blocks many malicious sites, returning NXDOMAIN (Ohio 24, Hyderabad 28, Paris 23 flags; in Ohio 13 malicious, 6 pornography). Its refusal is consistent across regions, except in India where 4 internet infrastructure sites are unresolvable. These report a different error type (SERVFAIL), though, indicating that these may be infrastructure issues rather than intentional blocking. However, the end result is the same– Quad9's DNS experience varies for user in this region compared to others
 - Quad9 in Paris looks like Quad9 everywhere else, even though the French penalty ruling and Quad9's planned withdrawal came during our window

P8: Google, explicitly refusing domains in different regions. In France, this includes streaming services and Russian government websites.
 - Paris: 15 flags = 14 REFUSED (5 pornography, 4 news, 3 Russian government, 2 streaming) + 1 SERVFAIL (an Indian government site, not a legal block); Hyderabad: 3 REFUSED (2 gambling, 1 financial); Ohio: none
 - The Paris and Hyderabad sets are disjoint: none of Google's Paris flags is flagged in Hyderabad or Ohio, and vice versa
 - Confirmed, not just "consistent with": re-queried each Paris refusal from the Paris host with Extended DNS Errors enabled on Dec 5, 2026 (after collection); all 14 returned EDE 16 (Censored), "subject to a judicial injunction or other governmental blocking order for FR", linking a Lumen notice
 - The 14 fall under six Lumen notices (table); Lumen lists each as a court order without naming the law, so we say "French court orders" and don't attribute a specific law; some notices cite age-restriction laws and DNS-blocking orders against public resolvers
 - Cloudflare resolved all 14 from the same host during collection

[table, Google's Paris refusals by Lumen notice: Sports streaming (83330715, 49870129: fawanews.sc, yallalive.sx); Russian news (55617888, 80479058: 1tv.ru, ntv.ru, smotrim.ru, iz.ru, lenta.ru, rg.ru, ria.ru); Pornography (92306685, 81324536: fapello.com, hanime.tv, hqporner.com, ok.xxx, xgroovy.com)]


Can easily be implemented wiht Anycast routing by deploying machines with different answers in each location. Although Google doesn't publish a list of all of their 8.8.8.8 locations, it's likely that they serve traffic from at least their datacenters–if not also additional PoPs in each region [see figure ./drafting/figures/google-datacenter-locations]. The result is that their explicit blocking (response: 'refusal') varies per region. 

## Subsection: Latency

P9: We found that the time required for each of the public resolvers was similar, and as fast as or faster than the local ISP; see latency_cdf (appendix) and a median / p90 table
 - Hyderabad and Paris: all three public resolvers beat the ISP at the median; Ohio comparable (29–56 ms vs CenturyLink 44.5 ms)
 - Do53 only (the ISPs don't offer DoH); prior work indicates DoH can give even faster page loads than Do53

[table, Do53 latency median / p90 ms, ~1.9M responses per (region, resolver):
  Ohio: Cloudflare 38.5/321, Google 56.1/200, Quad9 29.0/185, CenturyLink 44.5/195
  Hyderabad: Cloudflare 99.0/574, Google 35.0/405, Quad9 86.5/393, Vodafone 155.4/520
  Paris: Cloudflare 22.7/177, Google 29.5/127, Quad9 21.4/165, Orange 68.2/188]

## Subsection: Implications for researchers and policymakers

P10: Describing the phenomena where a public resolver varies its responses depending on its users. This immediately poses a challenge for existing work which uses 8.8.8.8 as a baseline for comparison (see previous citations, re-reference here: OONI, ICLab, Singh et al.). Takeway that we should try to deploy software like iris in multiple regions across the globe (one location sees one anycast instance's policy).
 - Measurement tools should record Extended DNS Errors: they separate a legal block (EDE 16 + Lumen notice) from a broken nameserver, and gave us ground truth for every Google Paris refusal (our collector didn't record them)
 - Policymakers and courts: the same French orders appear at Google but not Cloudflare from the same host; how an order is carried out depends on the resolver, and EDE + Lumen make that visible

## Subsection: Implications for users

P11: It's also an issue for users: if technical issues or local policy can lead to arbitrary failures on resolvers that technical users turn to as reliable backups (src: conversation on https://lobste.rs/s/cozhtg/so_my_isp_was_hijacking_my_dns and related article https://www.karthihegde.dev/posts/dns_tampering that came out during our data collection). Also, important to note that the resolvers block patterns don't overlap (no (region, site) flagged by more than one public resolver; together they resolved every site the local ISP blocked). Seemingly, users could bypass this by sending a request to the three alternative resolvers. **though it's incorrect to guarantee this from our experiment, since we can't guarantee that our regionally-blocked sites (sites where theyre not accessible by any resolver in a region because of NS blocking) aren't actually just being blocked by every resolver in a region; however, that \*seems\* to be inconsist with the failure types we record for regional sites (all upstream errors, different than what each resolver shows when it does actually block). Further research could confirm
 - Why several, not one: any resolver can be ordered to block next (the Belgian order names Cloudflare), and each carries its own blocks (Google's French court orders, Quad9's threat list)

P12: Given the latency distributions, there's no different in user data experience for those who want alternative resolvers to query 3x instead of 1x if they send in parallel
 - Parallel queries, stop at the first usable address: wait about as long as the fastest resolver that answers; refusals come back quickly, so a blocking resolver adds little delay
 - Waiting for more than one answer adds robustness (compare answers, catch a wrong address, which we don't measure) at the cost of waiting for the slowest resolver (still not sequential though!)
 - Trade-offs: every lookup goes to three companies, privacy concerns; bypasses filtering some users chose on purpose (Quad9's threat list); "first answer wins" trusts the least honest resolver
 - A truly effective user alternative could integrate Iris's methodology: parallel DNS plus parallel HTTP and WHOIS checks against every response

Citations:
 - rfc8914: Kumari et al., "Extended DNS Errors", RFC 8914, 2020
 - lumen: Berkman Klein Center, Lumen Database, https://lumendatabase.org/
 - cloudflarequad9france: Nemeroff & Smits, Cloudflare blog, Nov 2026
 - googlelocations: Google, "Google Cloud locations", https://cloud.google.com/about/locations
 - hounsel2020doh: Hounsel et al., "Comparing the Effects of DNS, DoT, and DoH on Web Performance", WWW 2020
 - ooni, iclab, singh2020india (see above)
 - hegdedns: Hegde, "So my ISP was hijacking my DNS", Nov 3, 2026, https://karthihegde.dev/posts/dns_tampering
 - lobstersdns: Lobsters discussion, Nov 4, 2026, https://lobste.rs/s/cozhtg/so_my_isp_was_hijacking_my_dns

===
Ethics & Limitations

Iris's team identified a number of ethical considerations that should impact DNS collection; we built these considerations into our design.
1. Collection points: past research has relied on volunteer measurements; sending volunteer requests to blocked domains exposes them to danger, so we instead used datacenter hosts (see relevant limitation about datacenter differences)
2. Open resolvers: sending requests to open resolvers, which are often misconfigured home routers, can subject that resolvers' owners to danger. It can appear as if the owners themselves are trying to access restricted content. Therefore, our requests are limited to large, infrastructure resolvers (as they recommend)
3. Resolvers' availability: sending requests for tens of thousands of websites can easily overwhelm resolvers. Therefore, we implemented a leaky-bucket rate limit (intentionally not token-based to avoid spikey traffic). We also had a dramatically lower rate for ISPs, as we expect their infrastructure is less robust than the large public resolvers.
    - 100 qps per public-resolver transport vs published guidance (Google 1,500, Quad9 500, Cloudflare publishes none); 10 qps for ISPs
    - Authoritative nameservers: sites are in the top million, and each receives at most 21 queries per 3-hour timeslot (one per stream), assuming worst case of no caching
4. Using IPs of ISP's DNS resolvers that were publicly known via online documentation, forum posts, technical specifications, or explicit hostnames (e.g. 'dns.xfinity.com'); this indicates that they're publicly available. Although they may not be intended for non-customer access, we apply the principle of justice that Iris uses to justify its research. The principle "states that the beneficiaries of an experiment should be the same population that bears the risk of that experiment" (iris). Here, we argue that the DNS resolvers we query are currently implicated by contentious legislation, and our research can help inform the ongoing policy-making.
5. We never contacted the measured sites, and coded their categories without visiting them (protects the researchers at the cost of possibly less accurate manually-coded website types)

Limitations:
1. We decided not to implement the more robust DNS manipulation measurements recorded by Iris, such as AS/PTR record/HTTP retrieval, since these additional tools would require additional deployments, verification, and ethical considerations. Instead, we acknowledge that our study identifies only the subset of the most blatant form of DNS manipulation. Therefore, the primary results should be read as a PoC and a demonstration of a gap in existing data analysis that would benefit from additional follow-up research
2. The choice of collection points (AWS EC2 instances) is a solid ethical choice, but these instances are inherently unrepresentative of customers' experience who connect directly to the internet via their ISP. For research times with a larger budget or a longer timeframe, it could be more representative to find local host providers with stub AS's that rely on local ISPs for transit. This approach may better reveal the behavior of ISPs than our approach which accesses ISPs' DNS resolvers from outside their network. We also used only three collection locations, 12 days, and one ISP per country
3. Our sample size of 20,000 websites is a relatively small sample of all content that users access. Further, the course textbook cautions that a September 2025 leak of a Chinese censorship vendor's internal documentation found that Tranco (the domain list we use) and Citizen Lab (a common alternative) fail to include the far majority of censored domains. Once more robust list are standardized, our study can easily be repeated with the list integrated (since we designed a CLI for input sites). Regardless, our identified instances of DNS manipulation likely undercount the actual values, which is consistent with our intent to provide a PoC.
4. IPv4 only: we requested A records, not AAAA, but IPv6 now carries a significant share of traffic
5. Hand-coded categories: 210 domains coded from the domain name when clear, otherwise Google search snippets, without visiting (many are pornographic or flagged unsafe). Labels can be wrong, so we report categories rather than individual sites and treat per-category counts as approximate
6. Shared blocks: we measured only a handful of public resolvers, so it was hard to tell whether a site was regionally unavailable or whether every resolver in a region refused it (Stage 2 needs ≥2 of 4 answering; with none answering, Stage 1 calls it regional; but we're confident that regional sites actually are regional because of the response error's nature -- they signal downstream errors -- and that resolver's normal errors when blocking sites is different than what the regional sites report)

Citations:
 - Pearce17: Iris ethics framework and justice principle
 - googlednsisp: Google, "Google Public DNS for ISPs" (1,500 qps)
 - quad9forwarder: Quad9, "DNS Forwarder Best Practices" (500 qps)
 - cloudflareratelimit: Cloudflare Community, "1.1.1.1 Rate Limiting"
 - feamsterfiltered: Feamster, Filtered, 2026 (p. 199, vendor leak)

===
Summary (not an actual section in the paper; see project_writeup.md)
 - Where a user asks from changes what a public resolver answers
 - Over 12 days and 39.76M queries: Google refused 14 domains only from Paris, each with an EDE citing a French court order; ISPs blocked in their own distinct ways; some sites refused whole regions themselves
 - A single public resolver is not a location-independent baseline; measurement needs multiple collection locations and should record EDEs
 - For users: querying Cloudflare, Google, and Quad9 together resolved every site their local ISP blocked, at about the same latency

===
Appendix
A. Threshold sensitivity: sensitivity_stage1.png (regional sites at each "blocked" threshold, by dominant failure), sensitivity_stage3.png (histogram of answer rate per (region, resolver, site); bottom 10% = failures)

\* NOTE: the sensitivity stuff should be largely excluded except as cited in text. The only exception is a graph that shows the regional sites sensitivty since that is ineteresting

B. Latency distributions: latency_cdf.png, behind the latency table
C. Team roles: TODO, who did what (we'll come back!)
D. Reflection (rubric: something that didn't work, what surprised us, an LLM claim we checked)
 - Didn't work: original hypotheses about IP-address stability proved less interesting than the regional blocks we found after digging into Europe, so we pivoted to failures; a timing error in the collection script produced wrong latency numbers (fixed); in Hyderabad, a large worker pool ran the instance out of memory
 - Surprised: Google refused different domains in different regions; three gambling sites resolved only from India; Pakistani government sites blocked India but not the US or France
 - Claims checked: Google's Paris refusals (find_consistent_failures, analyze.py) were first framed as only "consistent with" French orders, then re-queried with dig from Paris: all 14 returned EDE 16 + Lumen notice. The AI suggested no two public resolvers share a failure from a one-off chat check; only used once analyze.py computed it (find_shared_public_flags): 0 (region, site) pairs
E. AI usage
 - Claude Code (Anthropic) for collection code, analysis, and drafting
 - Collection: from a technical spec, AI drafted the collector, EC2 setup script, rate-test script, and data explorer; we reviewed and caught issues (a scheduling comparison, per-domain HTTPS handshakes); we ran every collection command on EC2 ourselves after manual verification
 - Analysis: AI implemented aggregate.py, analyze.py, graph.py from stage definitions and thresholds we chose, plus the sensitivity sweeps; reviewed line by line; we hand-coded all site categories
 - Writing: AI turned our outline into a LaTeX draft and handled citations/layout; we revised every section; every number comes from analyze.py or graph.py; claims checked only in chat were dropped until code computed them

[END CONTENT]

Notes to drafter:
1. we only measure _PUBLIC_ (and ISP) dns resolvers, not 'open' resolvers; be careful to reference this correctly when drafting, as previous work used open and public resolvers (often interchangeably) but we don't use open ones.
2. We made a high level overview in a video that provides editorial direction. See drafting/Who gets to block the internet_.pdf
3. See the project requirements in drafting/project_writeup.md
4. The paper says "collection location" (not "vantage point") and "timeslot" (one 3-hour collection round); the dataset labels Ohio as `chicago`
5. Every number must come from analysis/analyze.py or analysis/graph.py output (analysis/out/)
6. This must be 6 pages at the end, if this is impossible then identify the issue and suggest paragraphs to cut. We have our own opinions but will consider what you propose, if necessary (try to not let it be; the first goal should be conciseness for space, not cutting).

Links to context:
 - Previous paper: paper.tex, sections/*.tex, paper.pdf
 - Bibliography: paper.bib
 - Previous scaffold: drafting/scaffold_old.md (please try and surface any major differences from the last scaffold and this scaffold)
 - Collection code: data-collection/
 - Analysis code and outputs: analysis/ (README.md, aggregate.py, analyze.py, graph.py, site_types.csv, out/)
 - Figures: analysis/out/*.png, drafting/figures/
 - Previous presentation (Slightly outdated): drafting/Who gets to block the internet_.pdf

[START OF TASK]
We're going to work through generating this paper one section at a time. Please start by reviewing the content. Before writing the entire response, I want you to scaffold the paper as a series of paragraphs in the form:

```
# Section: Methodology
P1: Analysis of region-restricted sites
 - Brief intro about the concept
 - India had X and Y

P2: ...
```

You should restructure our content as needed to have consitent ideas, minimize repetition through the paper (except for key points). If something is argued once, defer to adding references back to that argument than repeating it outright. You should aim to write in the same format and tone as existing, technical censorship research.

Ask any questions you have about the content if you have uncertainity or concerns.

[END OF TASK]
