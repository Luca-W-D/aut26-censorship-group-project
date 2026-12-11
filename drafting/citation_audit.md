# Citation audit of scaffold.md (2026-12-10)

Every citation in `scaffold.md` was checked against the full primary source: the PDF or web page, read in context, not a search snippet. Every quote below was then re-checked word for word against the saved text. Verified BibTeX for every key is now in `paper.bib` (below the pre-audit entries).

Verdicts: **OK** = supported as written. **FIX** = supported, but the wording or pinpoint needs a change. **WRONG** = the source says something different. **UNCHECKED** = we could not read the source.

## Needs a person (can't be checked by us from here)

1. **The six Lumen notices (Table 1).**
   - Lumen sits behind a JavaScript bot check, so no notice page could be read.
   - Someone needs to open each one in a browser and save it as a PDF:
     - https://lumendatabase.org/notices/83330715
     - https://lumendatabase.org/notices/49870129
     - https://lumendatabase.org/notices/55617888
     - https://lumendatabase.org/notices/80479058
     - https://lumendatabase.org/notices/92306685
     - https://lumendatabase.org/notices/81324536
   - For each, record the type, date, sender, recipient, country and listed domains.
   - Until then, "Lumen lists each as a court order without naming the law" is unverified. brainstorm.md also says some notices cite age-restriction laws, which partly conflicts with it.
2. **The Dec 5 `dig` output is not saved anywhere in the repo, on any branch.**
   - The EDE 16 text and the domain-to-notice mapping rest on it.
   - Whoever ran it should commit the raw output (e.g. `analysis/ede_requery_2026-12-05.txt`).
3. ***Filtered* (Feamster), p. 38 and p. 199.**
   - This is our professor's textbook manuscript, so it stays cited. It is not online, so only the page numbers need checking.
   - Someone with the manuscript has to confirm both pages.
   - p. 38 is now co-cited with Anderson et al. §4.1, which independently reports the graffiti: "the addresses of alternative services offered by Google and OpenDNS reportedly graffitied across the the country" (sic), March 2014.
   - Fallback for p. 199 (the vendor leak): none found.
4. **Sattler 2026, full text.**
   - ScienceDirect blocks automated access.
   - The abstract and the author's RIPE Labs summary were read, and they are enough for the fix below.

---

## §1 Introduction

| Claim | Verdict | Fix |
|---|---|---|
| DoH/DoT protect the query, not the answer [rfc8484] | FIX | Cite [rfc8484 §9]. §9 says HTTPS "does not provide the response integrity of DNS data provided by DNSSEC" and "a DoH server can give a client invalid data". For "or none", cite §10: a server "can reply ... with an HTTP error". DoT needs [rfc7858 §8], or drop "DoT". |
| DNSSEC adoption is below 10% [sattler2026dnssec] | **WRONG** | 9.46% is the share of *registrars' own domains* that are signed: "Only 9.46 percent of registrar domains have DNSSEC enabled". The author's summary says ccTLDs like .nl and .se passed 50%, and .com is about 5%. Resolved: replaced with Cloudflare Radar, where at most about 5% of 1.1.1.1 queries for .com were DNSSEC-secured in the week of Dec 4-11, 2026 [cloudflare-radar-dns-query-volume-for-com-domains]. |
| Brazil 2011, hijacked DNS servers, santander.com.br [zscalerbrazil] | OK | Verbatim: "The hijacked DNS servers were resolving santander.com.br to 200.252.58.134 (phishing site)". The post (Jul 18, 2011) doesn't say whose servers they were, so don't add that. |
| Indian ISPs block via DNS (NXDOMAIN, bogus IPs) [singh2020india] | FIX | Add the pinpoint [§5.1, Table 2]. DNS censorship was found at ACT, Airtel, BSNL and MTNL. Only Airtel returns NXDOMAIN; the other three return a fixed incorrect IP. **Vodafone shows no DNS blocking (HTTP only)**, so our 92 Vodafone NXDOMAINs are a change since 2019–20, worth one sentence in §4.2. |
| Turkey: "8.8.8.8" spray-painted [feamsterfiltered p. 38] | UNCHECKED | See "Needs a person" #3. Anderson §4.1 can carry it. |
| Turkish ISPs then intercepted Google's resolver "to restore the block" [anderson2014] | FIX | The paper says **Türk Telekom**, in **March 2014**, "had begun to reroute traffic destined for Google to a local DNS server serving false answers" (§4.1). Use: "...enough that in March 2014 Türk Telekom rerouted traffic for Google's resolver to its own server, which returned false answers [anderson2014 §4.1]". Drop "to restore the block": by then Twitter was blocked by IP, and the hijack hit YouTube and Tor. |
| France: Quad9 penalties, refused, withdrawing; OpenDNS left France and Portugal; Belgian order names Cloudflare, Google, Cisco, Jan 2027 [cloudflarequad9france] | FIX | Supported (post by Nemeroff & Smits, Nov 17, 2026). Add Belgium: "France, Portugal, and Belgium (temporarily)". The Belgian order "would impose substantial penalties if ... [they] do not begin blocking ... by early January 2027". Write "would penalize", not "requires". For "refused", cite Quad9's own post [quad9aurevoir]: "Quad9 will not block the domains in question". Quad9's post also names beIN, which covers the uncited "sports-streaming" sentence. |

## §2 Related Work

| Claim | Verdict | Fix |
|---|---|---|
| OONI detects many kinds of interference, from volunteer probes [oonitanzania] | OK | "Each month, volunteers run OONI Probe in around 170 countries". |
| OONI's *original* DNS test used Google, "which we assume to not be tampered with" [ooni-dnspage, ooni-ts002] | FIX | The quote is verbatim (ooni-dnspage). No source says the test was the "original" one: say "older (now obsolete)". The spec says "_status_: obsolete". |
| Current OONI test compares against "a DNS query OONI runs from its own network" [ooni-ts017] | **WRONG** (unsupported) | ts-017 only says the probe queries "the Web Connectivity test helper (TH) ... such that we can have control information". It never says where the helper is hosted. Use: "compares against answers from OONI's own test helper". |
| OONI's lookup to 8.8.8.8 is only an extension [ooni-ts017] (§2.3) | FIX | Extension E003 uses "a well-known endpoint (e.g., `8.8.8.8:53`)", and its results "MUST NOT set the `classic` tag". Say "a well-known public resolver (e.g., 8.8.8.8)". |
| ICLab: local plus public resolver, compared with a US academic control node [iclab §III-D, §III-E, §IV-A] | FIX | Supported verbatim. But §IV-A also compares with "control nodes OONI operates", and ICLab later "deployed three more control nodes in Europe, Asia and the USA". Soften "they trust a single control" to "a single control location in its published analysis". |
| ICLab "compared a local resolver against one public resolver" / these studies weren't auditing public resolvers [iclab §V-A] (§2.3) | **PARTIAL** | ICLab *does* count public-resolver censorship: "We observe censorship by public DNS utilities only for a few sites from Russia, Bulgaria, and Iran." The differentiator that holds: no one compared public resolvers *against each other* and *across locations*. |
| Iris: 6,020 open resolvers, 151 countries [Pearce17 Table 1] | OK | "6,020 in 151 countries" (§4.1, Table 1). The countries count includes dependent territories. |
| Iris ethics framework, avoids volunteers [Pearce17 §1, §3.2] | FIX | The ethics framework is §3.2 (Belmont/Menlo), applied in §3.3 (PTR-based infrastructure resolvers only). **Iris avoids volunteers for scale, not ethics** (§1: "without requiring the participation of individual users"). Don't credit Iris with the ethics reason in §5.1 E1; that reasoning is ours. |
| Iris checks: HTTP content, TLS, AS (and PTR in §3.1) [Pearce17 §3.5] | OK | Cite [Pearce17 §3.4–3.5]. PTR is the "PTRs for CDNs" metric in §3.5.1. |
| Iris's checks are "much more rigorous" than OONI/ICLab, "who cite their own inability to account for these cases" | **WRONG** | ICLab has explicit CDN/load-balancer heuristics and says Satellite-Iris's fallback is "inadequate to rule out normal variation" (§VII-B). Iris itself admits some geographic deployments beat its checks (§4.3). Iris never mentions round-robin. Use: "Iris's checks are designed to separate normal CDN and geographic variation from manipulation [Pearce17 §3.5.1], though Iris notes some geographically specific deployments still defeated them [Pearce17 §4.3]. We leave these checks to future work." |
| Satellite: ~280,000 open resolvers, one host, bipartite graphs [satellite §1, §5] | FIX | **280,000 is Huang et al.'s 2008 list**, mentioned in Satellite's related work (§5). Satellite itself found about 7 million recursive resolvers and sent each domain to roughly 150,000 of them (§2.2, §3.2). "A single end-host" is §1. The bipartite method is §2.4. Use: "Satellite queried millions of open resolvers from 'a single end-host' [satellite §1], clustering a domain–IP bipartite graph to separate CDNs from interference [satellite §2.4]". |
| Censored Planet: "a synthesis of Satellite and Iris" [censoredplanet-ccs20] | OK | Add the pinpoint §2. |
| Censored Planet still collects [censoredplanet-dashboard] | OK | Live. The data API shows Satellite (DNS) records on Nov 8, 11, 15 and 18, all inside our window. |
| Both Satellite and Iris ran from one collection point [satellite §1; Pearce17 §3.6] | FIX | True for Satellite. **Iris never states a location**, and §3.6 doesn't support it. The "research scanner" quote is from §3.3 and is about opt-out, with "IP addresses" in the plural. Option 1: cite Censored Planet's docs for Satellite/Iris, "From a measurement machine at the University of Michigan" [censoredplanet-docs]. Option 2: say "neither varied the location from which queries were sent". |
| Anycast: 8.8.8.8 and 1.1.1.1 are different machines in different places [googlednsfaq, cloudflare1111] | OK | Google: "Anycast routing directs your queries to the closest Google Public DNS server". Cloudflare: "DNS resolver, 1.1.1.1, is served by Cloudflare's Global Anycast Network". The blog title is "...1.1.1.1 (not a joke)". Bonus: Satellite §2.2 itself says "the 8.8.8.8 resolver ... provides a US-centric view of the world". |
| Iris: "ISP resolvers could choose to manipulate only their own customers" [Pearce17 §3.6] | OK | Verbatim, and the same sentence mentions ECS, so reason 3 can cite it too. |
| ECS: only Google sends it [googleecs; cloudflarefaq; quad9services] | FIX | Google sends ECS only to authoritative servers it has detected as supporting it. Cloudflare: "Does 1.1.1.1 send EDNS Client Subnet header? No." Quad9's services page only implies it for 9.9.9.9; the FAQ says it outright ("we do not transmit that data in our default service"). Cite [quad9services; quad9faq]. |
| RIPE Atlas DNS is "mostly availability monitoring" (≥85,538 in a day) [apnic-atlas2026; cloudlookingglass] | FIX | 85,538 is a count of *measurements*, DNS and ping combined, on one day (Nov 1, 2025), out of about 183.8K user-defined measurements. "Mostly" is unsupported. Use: "much of it is availability monitoring: on one sampled day, at least 85,538 DNS and ping measurements powered a single cloud-status tracker [apnic-atlas2026]". Stronger point from the same post: "Respect volunteers. Do not probe sensitive resources (for example, censored domains) that would put probe owners at risk." |
| Probes are volunteer-hosted [ripeatlas] | OK | "hosted by volunteers worldwide". |
| At most 100,000 results/day [ripeatlasudm] | FIX | Verbatim, but it is a *default* quota. RIPE invites larger studies by email. Say "by default". |
| Jin et al.: "in 2020", five countries, Cloudflare/Google/Quad9 unfiltered, "do not perform DNS manipulation" [jin2021 §4.3] | FIX | The countries, resolvers (9.9.9.10) and quote are correct. The quote is from §4.3.2, and the claim itself is in §4.3.1 ("We confirm that there is no DNS manipulation occurred"), still with no method or data. **The §4 measurements are undated.** Say "a 2021 study", cite §4.3.1–4.3.2, and add that the queries were over DoT/DoH. |

## §3 Methodology

| Claim | Verdict | Fix |
|---|---|---|
| §3.1 Repetition bullet (added today): our 12-day design is "the repeated measurement Iris names as its next step" [Pearce17 §6] | FIX (**my own edit overstated this**) | The quote is verbatim (§6 is titled "Summary"). But Iris means ongoing, multi-year operation, which Censored Planet then built. Iris's own collection was 2 days. Use: "Every query repeats every 3 hours for 12 days (95 timeslots), a short-term version of the longitudinal measurement Iris names as its next step [Pearce17 §6] and Censored Planet operationalized [censoredplanet-ccs20]. Stages 2–3 score a resolver by the fraction of timeslots it answers, so a one-off DNS change cannot produce a flag." |
| Quad9 9.9.9.9 is the filtered service with a threat list [quad9services] | OK | "Recommended: Malware Blocking, DNSSEC Validation". Quad9 also says it "does not block content", so make clear in §4.3 that "pornography" is *our* label for those domains, not Quad9's reason. |
| Tranco top-1M, downloaded Nov 5, 2026 [lepochat2019tranco] | FIX | **Our sample is Tranco list K9YYW** (generated Nov 5, 2026). Rebuilding from it with `build_sample.py --seed 2026` reproduces `domains.txt` byte for byte. Cite the list ID [tranco-k9yyw], as the Tranco paper asks (§VI.B.3), and add it to `data-collection/README.md`. |

## §4 Results

| Claim | Verdict | Fix |
|---|---|---|
| §4.3 French ruling and Quad9's withdrawal "came during our window" [cloudflarequad9france] | **WRONG** | Ruling Oct 21, announcement Oct 22, withdrawal Nov 24, 2026 [quad9aurevoir]. The window was Nov 8–20. Use: "during our window Quad9 was still serving France under the October 21 ruling, which it said it would not obey, ahead of its November 24 withdrawal [quad9aurevoir]". |
| EDE 16 "Censored" [rfc8914] | FIX | Cite §4.17: "on a blocklist due to an external requirement imposed by an entity other than the operator". Make clear that "subject to a judicial injunction or other governmental blocking order for FR" is *Google's* EXTRA-TEXT. Google's text says "or other governmental blocking order", so write "French legal blocking orders" unless the Lumen notices all say "Court Order". |
| §4.6 EDEs gave us "ground truth" | FIX | RFC 8914 §6: "EDE content should be treated only as diagnostic information". Say "an operator-supplied explanation we cross-checked against Lumen". |
| §4.4 "Google does not publish where 8.8.8.8 is served from, but likely from at least its cloud regions" [googlelocations] | **WRONG** | The Google Public DNS FAQ says the anycast sites "include nearly all of the Core data centers and Edge Points of Presence". It also publishes a weekly list of outbound locations, including Paris (lbg), Mumbai (bom), Delhi (del) and Columbus, Ohio (cmh); no Hyderabad. googlelocations never mentions Public DNS: drop it. Bonus quote, same FAQ: Google blocks only where "we are legally required to block a specific domain or domains", which supports our reading of the Paris refusals. |
| DoH/DoT can give faster page loads than Do53 [hounsel2020doh] | FIX | That holds only in emulated lossy 4G; Do53 wins on 3G, and individual DoH/DoT queries were slower. Use: "DoT and DoH queries are individually slower but can give similar page loads, and faster ones in emulated lossy 4G [hounsel2020doh §4.3]". Bonus: their §4.2 found "Cloudflare Do53 and Google Do53 perform faster than the local Do53 recursor", from AWS EC2 (incl. Ohio), the same setup as ours. |
| §4.6 Singh et al. used 8.8.8.8 as a control [singh2020india] | **WRONG** | They used "5 censorship-free control networks": Tor exits in the US, Canada and Australia, plus Google's and Cloudflare's **DoH** servers (§4.1.2). Use: "Singh et al. counted Google's DoH resolver among five control networks [singh2020india §4.1.2]". |
| §4.6 ICLab used a single control location | FIX | "a control node in one US academic network in its published analysis [iclab §III-E]". |
| §4.7 a user found their ISP hijacking DNS "during our collection window" [hegdedns, lobstersdns] | **WRONG** | The blog is dated Nov 3, 2026, and the thread ran Nov 4–7; our window starts Nov 8. Also, the public resolver didn't tamper: the ISP intercepted plaintext DNS sent to Google and Cloudflare, and only Cloudflare's DoH got around it. No ISP or country is named. Use: "days before our collection began, a user reported their ISP intercepting plaintext DNS sent to Google and Cloudflare and returning its own address, which only DoH avoided [hegdedns]". This supports our both-transports rule (§3.2) better than it supports §4.7. |

## §5 Ethics and Limitations

| Claim | Verdict | Fix |
|---|---|---|
| E2 open resolvers are often home routers whose owners could be implicated (no cite) | OK, **add cite** | [Pearce17 §1, §3.3]: "most of these are not actual resolvers but instead DNS forwarders in home routers". |
| E3 Google 1,500 qps [googlednsisp] | FIX | This is Google's *default rate limit per client IP address* ("less than 1500 QPS"), not guidance. |
| E3 Quad9 500 qps [quad9forwarder] | FIX | Not a limit: Quad9 asks to be contacted above "500 queries per second from a single egress IP address". |
| E3 Cloudflare publishes none [cloudflareratelimit] | **WRONG** | The cited source is a 2018 forum post by a user who can't be confirmed as staff. Cloudflare's official docs do have a rate-limit statement, with no number: "security scanning use-cases or proxied traffic may be rate limited". Cite [cloudflarenetops]: "Cloudflare gives no number, but says scanning traffic from one IP may be rate limited". This is relevant to us (100 qps from one IP), so consider a line in Limitations. |
| E4 justice principle quote [Pearce17] | FIX | Quote the full sentence and give the pinpoint: "The principle of justice states that the beneficiaries of an experiment should be the same population that bears the risk of that experiment" [Pearce17 §3.2]. Iris draws it from the Belmont/Menlo reports. |
| L3 vendor leak, Tranco/Citizen Lab miss censored domains [feamsterfiltered p. 199] | UNCHECKED | See "Needs a person" #3. |

## Worth adding (found while reading)

- **Iris excluded NXDOMAIN, timeouts and SERVFAIL** (§4.3). Those are exactly the failures we measure, which is a clean "how we differ" point. Censored Planet's Satellite-v2 (2021) did add detection of "timeouts, NXDOMAIN, SERVFAIL" [censoredplanet-docs], so acknowledge it.
- **Iris itself used Google Public DNS as 2 of its 4 control resolvers** (§4.1). Relevant if §4.6 criticizes work that trusted 8.8.8.8.
- **Anderson et al. §3.4 compares answers across countries without trusting one source**, close to our approach. Worth a clause in §2.3.

## Uncited claims still in the scaffold

- §1 P1: DNS is built into OSes, hardware and vehicles.
- §5.2 L4: IPv6 carries a significant share of traffic.
- §4.7 P3: refusals return quickly. This is our own data; check that analyze.py computes it, or cut it.
