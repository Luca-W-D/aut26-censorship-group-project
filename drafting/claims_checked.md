# Claims we checked

Claims from our drafts that we checked against primary sources, for the Reflection / AI-verification section.

## 1. Iris detecting a wrong IP within the same network

- **Claim (brainstorm.md, Related Work):** Iris's checks mean "subtle forms of blocking such as returning a slightly different IP (even within the same network) can be identified."
- **Source checked:** Pearce et al., "Global Measurement of DNS Manipulation" (Iris), USENIX Security 2017, §3.6 Limitations, "Evasion": https://www.usenix.org/system/files/conference/usenixsecurity17/sec17-pearce.pdf
- **What it says:** "An adversary could also exploit our consistency metrics and inject incorrect IP addresses within the same AS as the targets."
- **Outcome:** The claim was wrong. Iris says the opposite: a wrong address in the same AS passes its consistency checks. We rewrote the sentence to state Iris's own limitation.

## 2. OONI using Google as its uncensored control

- **Claim (brainstorm.md, Related Work):** OONI relies on Google's resolver, "which we assume not to be tampered with", to compare against an ISP. It was cited to the 2012 OONI paper (Filastò & Appelbaum, FOCI 2012).
- **Sources checked:**
  - OONI spec ts-002, "DNS Consistency": https://github.com/ooni/spec/blob/master/nettests/ts-002-dns-consistency.md
  - OONI spec ts-017, "Web Connectivity": https://github.com/ooni/spec/blob/master/nettests/ts-017-web-connectivity.md
  - The 2012 FOCI paper: https://www.usenix.org/system/files/conference/foci12/foci12-final12.pdf
- **What they say:**
  - ts-002 is marked "_status_: obsolete". Its example output uses `"control_resolver": "8.8.8.8:53"`.
  - ts-017 is marked "_status_: current". It compares the probe's resolver against OONI's own test helper. An extra lookup to a well-known resolver such as 8.8.8.8 is an extension whose results "MUST NOT set the `classic` tag".
  - The 2012 paper describes OONI's experiment/control design in general. It never mentions Google, a reverse lookup, or the DNS consistency algorithm.
- **Outcome:** The claim was outdated, and it was cited to the wrong source. We now say the Google control applied to OONI's original, now-obsolete test, and that the current test uses OONI's test helper. We cite the specs instead of the 2012 paper.

## 3. OONI's reverse lookup missing CDN overlap

- **Claim (brainstorm.md, Related Work):** "OONI attempts a reverse lookup to differentiate these cases, but does not account for overlapping records caused by shared CDN domains."
- **Source checked:** OONI spec ts-002, Notes section (link above).
- **What it says:** "This means of seeding out false positive, though, is also not that effective since in some circumstances also the PTR record will point to a different domain name."
- **Outcome:** The reverse lookup is real, but nothing in OONI's documentation mentions shared CDN overlap. We first replaced the CDN wording with OONI's own admission, then cut the sentence when reorganizing Related Work, since our method doesn't address that problem.

## 4. ICLab's baseline and the "assumes" quote

- **Claim (brainstorm.md, Related Work):** ICLab "assumes that 'censorship is being performed by the local DNS recursive resolver'", and compares the ISP resolver and Google, "the latter to catch on-path manipulation", against its control node.
- **Source checked:** Niaki et al., "ICLab: A Global, Longitudinal Internet Censorship Measurement Platform", IEEE S&P 2020: https://arxiv.org/abs/1907.04245
- **What it says:**
  - §III-D: each measurement records DNS "using both a local resolver and a public DNS resolver".
  - §III-E: "We repeat all the measurements performed by our vantage points on a control node located in an academic network in the USA."
  - §IV-A: ICLab "compares them with responses to matching DNS queries from our control node".
  - §V-A: the quoted sentence describes cells of Fig. 5: "the other cells in the left-hand column count cases where censorship is being performed by the local DNS recursive resolver". It is not an assumption. The same section also reports "censorship by public DNS utilities only for a few sites from Russia, Bulgaria, and Iran".
  - We found no statement that Google is queried "to catch on-path manipulation".
- **Outcome:** The quote was misread, and the on-path rationale was unsupported. ICLab does not assume public resolvers are uncensored. It explicitly counts cases where only the public resolver censors (Fig. 5). What it trusts is its control location, "where there is not anticipated to be censorship" (§III-E), a US academic network. We rewrote the line to describe what ICLab actually records and compares.

## 5. Jin et al. "confirming" that popular public resolvers don't manipulate DNS

- **Claim (our own draft of brainstorm.md, Related Work):** Jin et al. "found no manipulation by Cloudflare, Google, or Quad9's unfiltered resolver from five countries."
- **Source checked:** Jin, Hao, Wang, Cotton, "Understanding the Impact of Encrypted DNS on Internet Censorship", WWW 2021: https://shhaos.github.io/papers/www21-DoE.pdf
- **What it says:**
  - §4.3.1: "We confirm that there is no DNS manipulation occurred in these popular resolvers" (1.1.1.1, 8.8.8.8, 9.9.9.10; Table 7).
  - §4.3.2 builds the circumvention test on that premise: "As those popular DoT/DoH resolvers do not perform DNS manipulation, we expect to obtain the authentic IP addresses."
  - Nowhere does the paper report how this was confirmed: no method, data, table, or vantage point.
  - The same paper hedges against it. §2.1 says "a resolver itself may have a list of undesired domains", and footnote 4 says Quad9's 9.9.9.9 resolvers "do enable some censorship policies". §3.4.1 finds that "69.7% of the DoT resolvers… manipulate DNS responses for at least one domain" among the 3,813 it measured. The paper does not break this down by provider for Cloudflare, Google, or Quad9.
  - Its vantage points were in China, Denmark, Iran, Portugal, and the US. Of these, only the US overlaps with ours (Ohio, Hyderabad, Paris).
- **Outcome:** We had credited Jin et al. with a finding, but the paper only asserts it, without reported evidence. We rewrote the sentence to say exactly that. Whether these resolvers manipulate answers, and where, is what our measurement tests. We do not claim Jin et al. were wrong for their own countries: in the US, the one country we share, we also saw no Google blocking.
