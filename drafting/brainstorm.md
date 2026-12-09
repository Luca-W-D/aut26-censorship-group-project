The following content describes the structure of the paper that we're going to write.

[START CONTENT]

PARALLAX: Publicly Accessible Resolvers against Longitudinal Location-Aware eXploration

Introduction: States the problem in the first page; explains why it matters with citations; names who can act on the results and what they could do
 - DNS is a core service supporting the internet, including the free exchange of information and also just everything because it is built into configuration files (so OS, hardware, vehicles, etc.)
 - Despite its importance, DNS has a naive design. Some cryptographic defenses to secure communication and trust answers; however, the far majority of users are still dependent on third party DNS resolvers hosted by their ISP or large global organizations.
 - These resolvers, especially ISPs', are known to make errors, both unintentionally and intentionally. Include example from Brazil and then Indian ISPs
 - Most recently, European lawmakers have demanded that DNS resolvers modulate their responses to block access to sports streaming sites.
 - Contentious issue, starting with local ISPs and expanding to public resolvers, resulting in months long lawsuits
 - In light of these developments, we designed and ran a measurement study to answer how international users' DNS experience varies depending on their choice of DNS resolvers.
 - Combining existing research methods, we novelly combined multiple collection points with multiple DNS resolvers. Ultimately, the publicly accessible dataset we produced reveals that previously trusted DNS resolvers vary their DNS responses, complicating existing collection methods. Researchers can address this issue by extending current software with multiple collection points.
 - Finally, our results also have optimistic findings for end-users. Although most DNS resolvers fail to translate some domain names, we find that it's feasible for users to query multiple simultaneously with no degredation, bypassing all censorship that we identified

===

Related Work:
 - Our work extends the well established field of DNS manipulation research.
 - Group one: papers that compare DNS responses from local resolvers/ISPs to 'trusted'/'known' baselines
    - OONI -> identify a broad range of failrues including DNS, from a number of volunteers. They rely on on Google (which we assume not to be tampered with) to compare against an ISP https://ooni.org/nettest/dns-consistency/
     - ICLab -> also assumes that "censorship is being performed by the local DNS recursive resolver" (paper: https://arxiv.org/pdf/1907.04245, ", ICLab records the DNS responses for each measurement, and compares them with responses to matching DNS queries from our control node")
 - These foundational papers expose the most common, researched form of DNS manipulation where a local resolver augments responses. Both, however, struggle to differentiate actual DNS manipulation from normal geographic variation or load balancing. OONI attempts a reverse lookup to differentiate these cases, but does not account for overlapping records caused by shared CDN domains.
 
 CDNs and other nuances of DNS manipulation were explicitly addressed by subsequent research by Scott et al (Satellite) who used graph-based analysis of domain-and-ip bipartiate matchings to analyze anomalies. Scott et al queried a large list of open DNS resolvers from a single location, similar to the Iris methodology developed by Pearce et al. in 2017. Satellite and Iris both classified the DNS responses from thousands of globally distributed open resolvers, but Iris importatnly defined and implemented ethical constraints on DNS measurement to protect the open resolvers that are queried and the volunteer infrastructure used in other platforms. Iris also included far more robust DNS response logic, as they compared not only IP responses but also HTTP content, TLS certificates, and AS information. This allows for a much more accurate identifiation of DNS manipulation, as subtle forms of blocking such as returning a slightly different IP (even wthin the same network) can be identified. Yet, it avoids false positives by mapping rotating IPs to the same CDN network. Given the robustnes of these methods, Iris continues to be deployed by ongoing data collection strategies such as Censored Planet

The latter papers measured datasets of DNS responses across a range of DNS resolvers, close to the research question we want to study. However, both sophisticated collection methods ran from a single collection point. As one possible constraint, anycast routing(footnote: unlike a unicast IP that is specific to a machine, anycast IPs are shared across machines and inbound network traffic is routed to the closest instance) can constrain these collection points (especially for public resolvers like 8.8.8.8 and 1.1.1.1). Second, since the open DNS resolver can see the source IP of the incoming request, it could augment its response depending on the location of the requester. Last, EDNS** Client Subnet could reveal the collection location to the authoritative nameservers, affecting reslver responses. Other DNS measurement tools like the previously discussed OONI and RIPE Atlas are capable of collecting measurements from multiple locations.\* OONI though is designed only to measure local DNS resolvers against a public resolver, and RIPE Atlas seems to most recently be used to check DNS availability by region instead of the actual content returned. Therefore, there seems to be little overlap between papers that measure a range of resolvers and those that collect data from multiple locations.

Our paper therefore designed a novel methodology to best address the specific question we had, focusing on international collection points and high-traffic DNS resolvers.

\*  - RIPE Atlas -> closest infrastructure match, and a valuable extension of our PoC to gloal data could use this infrastructure. However, we did not see evidence of anyone running a comparable longitudinal study where the same set of resolvers are tracked over a large number of user-visited sites; instead, existing runs by organizations such as CloudLooking.Glass seem to only care about whether the DNS is resolvable, as they query against infrastructure domains


\** "scale, an active adversary can still attempt to
evade our measurements. Upstream resolvers could use
EDNS Client Subnet [16] to only manipulate results for
certain target IP ranges, or ISP resolvers could choose
to manipulate only their own customer" -iris

===
Methodology
Draw from current methodology.tex (note our hypotheses have changed so those need to go away), and the source code in ./data-collection/ that was actually run (it was updated after the paper because of additional learning, assume this version is the one we want to write about), and ask any questions needed. Must answer:
> Measurement projects: what data, how it was collected (dates, vantage points, tools, sample sizes), how it was processed and filtered, and how it was analyzed, at a level a reader could reproduce.
Proceed with all steps through generating the aggregated dataset (pre-analysis)

===
Results

See analysis.md for details

Q: How does the geographic source of a DNS request affect its response across resolvers?

P1: We measured the most blatant form of DNS manipulation—habitual behavior of a DNS resolver refusing or failing to respond with a valid IP address. In future research, this measurement should be extended to include the metrics that Iris collects: whether the same HTTP content is returned, the AS of the IP, or PTR lookups. This would extend our experiment to identify more nuanced DNS manipulation, such as an ISP returning an blockpage via an IP hosted on their own network. Despite our own method's simplicity, it was able to identify instances of DNS manipulation and demonstrates the regional phenomena that we hope future research investigates.

P2: We analyzed two types of failure over the duration of the study: explicit DNS failure and mangled IP responses. Explicit DNS failure incldues reported errors, timeouts, and empty responses. Mangled IP responses include [things like loopback]. For each resolver, we identified when it failed to translate a domain name. We repeated this comparison across resolvers within a region and across regions to identify instances of a resolver habitually failing on some domaisn

[figure, DNS resolution dependencies]

P3: Before attributing failures to resolvers, we first needed to resolve any failures attributable to their downstream services. Reference to the DNS figure in figures/image.png, calrifying that esolvers are dependent on authoritaive namesservers. Sites can refuse regions from acessing their sites. How we operationlized that calculation, and what we found

[figure, regionally restricted types]

P4: High-level overviews of region-restricted sites that are likely refused by the site themselves. India has the most, including neighboring Pakistan's governemnt sites that block India traffic only. Other unavaialble sites include international businesses like [domain name, maybe the Turkish clothing maker]. Not all regional restrictions appear to be a blacklist though: three Indian gambling sites were only available *within* India, suggesting a whitelist. This is an interesting phenomena that requires additional collection points to truly validate, but could be included in other research.

P5: Finally, we noted which resolvers within a region refused to provide domain translations for otherwise accessible sites. [Description of how we evaluated this]. Figure of resolver_enforced_blocks.png

P6: Analysis of French + Indian ISP, common trends and patterns. What the block pattern looks like (NXDOMAIN) Despite operating under different regulatory frameworks, Vodafone and Orange consistently blocked six of the same domains, although the mechanisms through which they did so differed. Vodafone returned NXDOMAIN responses, whereas Orange returned loopback addresses (127.0.0.1). Interestingly, this overlap contrasts with the behavior of Google’s public resolver, whose region-specific refusal lists exhibited no overlap across our collection points. Thus, we establish that the identity of the resolver alone is not necessarily a reliable predictor of which domains it will block. A further point of analysis may be examining to what extent the similarities in ISP blocking patterns are attributable to common content materials, such as copyright-infringing material, rather than similarities in national regulatory frameworks.

P7: Analysis of Cloudflare and Quad9. Cloudflare is good across all (though unable to resolve regional sites); Quad9 blocks many malicious sites, returning NXDOMAIN. Its refusal is consistent across regions, except in India where {n (please fetch number during drafting)} internet infrastructure sites are unresolvable. These report a different error type, though, indicating that these may be infrastructure issues rather than intentional blocking. However, the end result is the same– Quad9's DNS experience varies for user in this region compared to others

[quad9_consistent_vs_local.png]
Quad9 consistently failed to resolve the same 22 domains across all three regions, returning NXDOMAIN in 12,218 of 12,220 failed queries, suggesting the enforcement of a geographically uniform blocklist. In contrast, SERVFAIL was the dominant failure for all nine geographically inconsistent flags, accounting for 79% of failed queries, with the remainder consisting of timeouts and transport errors. This distinction suggests that combining DNS response codes with geographic consistency may help differentiate intentional blocking from regional infrastructure failures.

P8: Google, explicitly refusing domains in different regions. Can easily be implemented wiht Anycast routing by deploying machines with different answers in each location. Although Google doesn't publish a list of all of their 8.8.8.8 locations, it's likely that they serve traffic from at least their datacenters–if not also additional PoPs in each region [see figure ./drafting/figures/google-datacenter-locations]. The result is that their explicit blocking (response: 'refusal') varies per region. In France, this includes streaming services and Russian government websites.

Additionally, Google's blocking behavior in France was not unique to the public resolver. As illustrated in [same_orders_three_outcomes.png], the French ISP, Orange, consistently failed to return valid IP addresses for 12 of the same 14 domains that Google explicitly refused to resolve. Interestingly, despite the overlap in the domains blocked by the two resolvers, the mechanisms through which they blocked these domains differed: Google returned explicit refusals, whereas Orange returned mangled IP addresses, Cloudflare, unsurprisingly, resolved all 12 domains from the same collection point. This overlap also shows why a single control is not enough. Comparing Orange against Google would find the two in agreement on all 12 domains, and the blocks would read as unreachable sites rather than censorship. Only a third resolver reveals them. Bottom line is - two unrelated operators, a US public resolver and a French ISP, independently blocked the same 12 domains. That makes the court orders the common cause. It also strengthens the EDE evidence.

TRANSITION PARAGRAPH BETWEEN P8 and P9 (challenging the reliability of public resolvers as a trusted baseline) - Perhaps more strikingly, we identified instances in which Google’s public resolver was more restrictive than local ISP resolvers. In Paris, Google consistently refused to resolve two sports-streaming domains (fawanews.sc and yallalive.sx) that were not flagged for Orange, while in Hyderabad, three domains associated with online betting and prediction markets (polymarket.com, stake.com, and 1x-bet.mobi) exhibited the same pattern between Google and Vodafone. These findings challenge the very premise of turning to public DNS resolvers as a means of circumventing ISP-level censorship. Given that our collection points operated outside the respective ISP networks, however, further research should investigate whether ISPs selectively enforce restrictions on their own customers.

P9: Describing the phenomena where a public resolver varies its responses depending on its users. This immediately poses a challenge for existing work which uses 8888 as a baseline for comparison (see previous citations, re-reference here). It's also an issue for users: if technical issues or local policy can lead to arbitrary failures on resolvers that technical users turn to as reliable backups (src: conversation on https://lobste.rs/s/cozhtg/so_my_isp_was_hijacking_my_dns and related article https://www.karthihegde.dev/posts/dns_tampering that came out during our data collection). 

P10: Takeway that we should try to deploy software like iris in multiple regions across the globe - multiple vantage points and providers. Also, important to note that the resolvers block patterns don't overlap. Users could bypass this by sending a request to the three alternative resolvers. We found that the time required for each of the public resolvers was similar; therefore, no different in user data experience for those who want alternative resolvers to query 3x instead of 1x. see latency_cdf

===
Ethics & Limitations

Iris's team identified a number of ethical considerations that should impact DNS collection; we built these considerations into our design.
1. Collection points: past research has relied on volunteer measurements; sending volunteer requests to blocked domains exposes them to danger, so we instead used datacenter hosts
2. Open resolvers: sending requests to open resolvers, which are often misconfigured home routers, can subject that resolvers' owners to danger. It can appear as if the owners themselves are trying to access restricted content. Therefore, our requests are limited to large, infrastructure resolvers
3. Resolvers' availability: sending requests for tens of thousands of websites can easily overwhelm resolvers. Therefore, we implemented a leaky-bucket rate limit (intentionally not token-based to avoid spikey traffic). We also had a dramatically lower rate for ISPs, as we expect their infrastructure is less robust than the large public resolvers.
4. Using IPs of ISP's DNS resolvers that were publicly known via online documentation, forum posts, technical specifications, or explicit hostnames (e.g. 'dns.xfinity.com'); this indicates that they're publicly available. Although they may not be intended for non-customer access, we apply the principle of justice that Iris uses to justify its research. The principle "states that the beneficiaries of an experiment should be the same population that bears the risk of that experiment" (iris). Here, we argue that the DNS resolvers we query are currently implicated by contentious legislation, and our research can help inform the ongoing policy-making.

Limitations:
1. We decided not to implement the more robust DNS manipulation measurements recorded by Iris, such as AS/PTR record/HTTP retrieval, since these additional tools would require additional deployments, verification, and ethical considerations. Instead, we acknowledge that our study identifies only the subset of the most blatant form of DNS manipulation. Therefore, the primary results should be read as a PoC and a demonstration of a gap in existing data analysis that would benefit from additional follow-up research
2. The choice of collection points (AWS EC2 instances) is a solid ethical choice, but these instances are inherently unrepresentative of customers' experience who connect directly to the internet via their ISP. For research times with a larger budget or a longer timeframe, it could be more representative to find local host providers with stub AS's that rely on local ISPs for transit. This approach may better revaeal the behavior of ISPs than our approach which accesses ISPs' DNS resolvers from outside their network
3. Our sample size of 20,000 websites is a relatively small sample of all content that users are in. Further, the course textbook cautions that a September 2025 leak of a Chinese censorship vendor's internal documentation found that Tranco (the domain list we use) and Citizen Lab (a common alternative) fail to include the far majority of censored domains. Our study could be easily repeated (with a different command line argument in the collection software) when more robust lists are standardized. Regardless, our identified instances of DNS manipulation likely undercount the actual values.

[END CONTENT]

Notes to drafter:
1. we only measure PUBLIC dns resolvers, not 'open' resolvers; be careful to reference this correctly when drafting, as previous work used open and public resolvers but we don't use open ones
2. We made a high level overview in a video that provides editorial direction. See drafting/Who gets to block the internet_.pdf
3. See the project requirements in drafting/project_writeup.md

[START OF TASK]
We're going to work through generating this paper one section at a time. Please start by reviewing the content. Before writing the entire response, I want you to scaffold the paper as a series of paragraphs in the form:

```
# Section: Methodology
P4: Analysis of region-restricted sites
 - Brief intro about the concept
 - India had X and Y
```

Ask any questions you have about the content if you have uncertainity or concerns.

[END OF TASK]
