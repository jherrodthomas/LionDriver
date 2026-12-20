# Safety-assurance pain points for off-road machine makers adding autonomy (ag, mining, construction, yard/warehouse)

Research date: 20 December 2026. Many sources here are secondary (consultancy blogs, search-result summaries). Where a fact came only from a search-engine summary and not from a page I fetched, it says "(search summary)". Treat those as leads to check, not as verified.

## 1. EU Machinery Regulation (EU) 2023/1230: dates, autonomy and AI requirements, third-party assessment, standards, readiness

### Takeaway
The Regulation applies from **20 January 2027** and repeals Directive 2006/42/EC. It is the first EU machinery law with explicit rules for autonomous mobile machinery and for safety functions that use machine learning. A **notified body is mandatory** for ML-based safety components and for the ML safety systems embedded in machinery, even when standards are applied in full. Days before the deadline, **no harmonised standards are cited under the new Regulation**, and industry has said in writing that it is not ready. That gap is the core of the pain.

### Cited Findings
- **Application date and notified bodies:**
  - The Regulation applies from **20 January 2027**. A corrigendum in OJ L 169 (4 July 2023) moved the date from 14 January 2027.
  - The notified-body provisions (Arts 26–42) have applied since 20 January 2024.
  - Member States had to notify their penalty rules by 20 October 2026.
  - Source: [firstgiven.com (formerly particula.tech) blog](https://firstgiven.com/blog/machinery-regulation-ml-safety-component-notified-body). CEMA states the same 20 January 2027 date: [CEMA joint position, 19 Jan 2026](https://www.cema-agri.org/images/publications/News/2026-01-19-Joint_industry_Position_on_cybersecurity_provisions_in_the_Machinery_Regulation.pdf).
- **Annex I Part A (third party always required):**
  - Item 5 covers safety components "with fully or partially self-evolving behaviour using machine learning approaches ensuring safety functions" that are placed on the market on their own.
  - Item 6 covers machinery that embeds such systems, in respect of those systems only.
  - Art 25(2) allows only three routes: module B+C, module H or module G. Every route involves a notified body.
  - Source: [firstgiven.com](https://firstgiven.com/blog/machinery-regulation-ml-safety-component-notified-body).
  - Recital 55 limits third-party software assessment to "systems with a fully or partially self-evolving behaviour using machine learning approaches ensuring safety functions" ([EUR-Lex 2023/1230](https://eur-lex.europa.eu/eli/reg/2023/1230/oj/eng)).
  - Inference from Recital 55: classical deterministic perception or safety software does not trigger Part A. Neural-network obstacle detection used as a safety function very likely does.
- **The Regulation's text on self-evolving control systems (section 1.2.1), per [EUR-Lex](https://eur-lex.europa.eu/eli/reg/2023/1230/oj/eng):**
  - These systems "shall not cause the machinery or related product to perform actions beyond its defined task and movement space."
  - Data on the safety-related decision-making process must be recorded and kept for **one year**, and the recording must be enabled "for software based safety systems ensuring safety function."
  - Tracing logs of interventions and safety-software uploads must be kept for **five years**.
  - Changes to settings or rules, including during the learning phase, must be prevented where they could cause hazards.
- **Autonomous mobile machinery (section 3):**
  - Definition, 3.1.1: in autonomous mode, safety functions are ensured "without permanent interaction of an operator."
  - Supervisor function, 3.2.4: the supervisor may remotely stop, start or move the machine to a safe position, but "only when the supervisor can see directly or indirectly" the machine's area. If supervision is not active, the machine "shall not be able to operate."
  - Control system, 3.3: the control system must perform the safety functions itself.
  - Operating zone, 3.3.3: the machine needs an enclosed zone with peripheral protection, or obstacle detection, or both, as the risk assessment requires.
  - Instructions, 3.6.3.3: the instructions must specify the travel areas, working areas and danger zones.
  - Source: [EUR-Lex 2023/1230](https://eur-lex.europa.eu/eli/reg/2023/1230/oj/eng). I took the section numbers from a fetched model summary of the full text; check them against the Official Journal.
- **Harmonised standards status:**
  - The only machinery harmonised standards in force are those listed in Implementing Decision (EU) 2023/1586, consolidated to 15 May 2026. They support the old Directive, not the Regulation.
  - Searching that list for "machine learning", "artificial intelligence", "neural" and "self-evolving" returns nothing ([firstgiven.com](https://firstgiven.com/blog/machinery-regulation-ml-safety-component-notified-body)).
  - A CE-marking guide says that "as of November 2026, no harmonised standard has been cited in the OJ under the new Regulation" ([ce-copilot.de](https://www.ce-copilot.de/en/guides/eu-machinery-regulation-2027); search summary).
  - EN 50742, the standard on protection against corruption, is still a draft and is not harmonised ([albertoscarpa.com](https://albertoscarpa.com/guide/en/machinery-regulation/); search summary).
- **Industry readiness, in CEMA's own words (verified from the PDF):**
  - CEMA and its co-signatories asked the Commission to postpone EHSR 1.1.9 (protection against corruption) and 1.2.1(f) (control-system safety and data logging) to **11 December 2027**, in line with the Cyber Resilience Act.
  - Their reason: "future harmonised standards are not expected to be published until late 2026. This leaves manufacturers with insufficient time."
  - They warn of "different interpretations and expectations among economic operators – as well as Market Surveillance Authorities and Notified Bodies," and cite "scarce cyber skills in the job market."
  - Cost estimates in the same paper:
    - Compliance costs reach "more than €1 million per platform architecture": €20k standards mapping, €30k training, €20k gap analysis, €60k risk analysis and €1.2m for six full-time staff over two years.
    - A machine configuration often contains "more than 100" products with digital elements.
    - Some manufacturers estimate €5 million in extra costs from duplicated safety and cybersecurity requirements across up to 30 machine ranges.
  - Source: [CEMA joint position, 19 Jan 2026](https://www.cema-agri.org/images/publications/News/2026-01-19-Joint_industry_Position_on_cybersecurity_provisions_in_the_Machinery_Regulation.pdf).
  - One secondary source says the postponement was **not granted** ([search summary of ce-copilot / aglatech14](https://www.aglatech14.com/en/eu-machinery-regulation-2027-updates/)). I did not confirm this from a primary source.
- **TÜV SÜD** published "The Biggest Challenges in Implementing the Machinery Regulation" in July 2026 ([TÜV SÜD press release](https://www.tuvsud.com/en/newsroom/press-releases/2026/july/the-biggest-challenges-in-implementing-the-machinery-regulation)). The fetch returned 403, so I could not read its content.
- **Notified body capacity:** secondary sources say capacity is limited and demand will rise sharply near the deadline ([oemupdate](https://www.oemupdate.com/news/eu-machinery-regulation-2027-brings-new-compliance-challenges-for-manufacturers/); search summary). Art 25(5) requires fees to take SMEs into account ([firstgiven.com](https://firstgiven.com/blog/machinery-regulation-ml-safety-component-notified-body)).
- **Interplay with the AI Act:**
  - A single secondary source says the Digital Omnibus, **Regulation (EU) 2026/1744 of 27 July 2026**, moved machinery from Section A to Section B of AI Act Annex I.
  - Under that account, only AI Act Art 6(1), Art 60a and Arts 102–112 apply directly to machinery. AI rules would reach machinery through delegated acts under Machinery Regulation Art 8, applying by **2 August 2028**.
  - An interim clause would let manufacturers use AI Act harmonised standards (Arts 40/41) to presume conformity.
  - Per the same source, the Omnibus left Art 25, Annex I, Annex III and the 20 January 2027 date unchanged.
  - Source: [firstgiven.com](https://firstgiven.com/blog/machinery-regulation-ml-safety-component-notified-body). **Verify on EUR-Lex**: I did not see the Omnibus text.

### Inferences
- For any EU-market autonomous machine whose obstacle detection relies on a trained network as a safety function, the maker needs a notified-body examination with no harmonised standard to lean on. Notified bodies will then judge the safety argument against the EHSRs directly. That favours makers who arrive with a well-structured safety case and evidence package, which is the product being considered.
- Off-road makers face three compliance waves in about 19 months: the Machinery Regulation (Jan 2027), the CRA (Dec 2027) and AI Act-derived requirements (Aug 2028). Bundling Machinery Regulation, CRA and AI evidence into one argument directly answers CEMA's "double compliance cycle" complaint.
- CEMA's own cost breakdown suggests mid-sized OEMs spend €1m+ per platform, mostly on internal staff. A focused external service or tool priced well below one full-time employee has an obvious anchor.

### Gaps
- I could not read the TÜV SÜD July 2026 challenges release (403).
- I have no primary confirmation of the Digital Omnibus 2026/1744 details, or of whether the cybersecurity postponement was refused.
- I have no data on notified-body waiting times or fees for Part A items 5/6.
- I found no VDMA or AEM statement specific to autonomy.

## 2. Standards landscape and its burden

### Takeaway
Each segment has its own autonomy standard: ISO 18497 (ag, rewritten 2024 into four parts), ISO 17757 (mining and earth-moving), and ISO 3691-4 / B56.5 (driverless trucks). Each relies on a separate functional-safety standard: ISO 25119, ISO 13849 or ISO 19014. None gives an accepted method for assuring ML perception. Makers end up mixing machinery, automotive (ISO 26262, SOTIF, PAS 8800, UL 4600) and robotics standards.

### Cited Findings
- **ISO 18497:2024 (agriculture):**
  - Part 1, design principles and vocabulary, and Part 2, obstacle protection systems, were published July 2024 and replace ISO 18497:2018.
  - Both exclude forestry and public-road operation.
  - Part 2 does not apply to machines made before its publication.
  - Source: [ISO 18497-1](https://www.iso.org/standard/82684.html) and [ISO 18497-2](https://www.iso.org/standard/82686.html).
  - The series also has Part 3, autonomous operating zones, and Part 4, verification methods and validation principles ([iTeh SIST EN ISO 18497-4:2024](https://standards.iteh.ai/catalog/standards/sist/e9cbe8d5-80ef-484d-b669-5d00af98d927/sist-en-iso-18497-4-2024?reviews=true); search summary).
  - A machine-specific type-C standard takes precedence where it differs ([SMC-TS-015 summary](https://siliconmeetscode.com/iso-18497-summary.pdf); search summary).
- **ISO 25119:** the ag functional-safety standard, which uses Agricultural Performance Levels (AgPL). TÜV SÜD sells ISO 25119 assessments ([TÜV SÜD](https://www.tuvsud.com/en/industries/automotive/iso-25119-functional-safety-assessments)). A practitioner summary says obstacle detection should be treated as a safety function, with redundant or diverse sensors, analysed under ISO 25119 or ISO 13849 ([SMC-TS-015](https://siliconmeetscode.com/iso-18497-summary.pdf); search summary).
- **ISO 17757:2019 (earth-moving and mining autonomy):**
  - Sets safety criteria for autonomous and semi-autonomous machines, covering hardware, software and infrastructure over the life cycle.
  - Reviewed and confirmed in 2024 ([ISO 17757](https://www.iso.org/standard/76126.html); [ISO news](https://www.iso.org/news/ref2244.html)).
  - Leaves general machine safety to ISO 20474 / ISO 19296 and remote control to ISO 15817.
  - Requires a safe state if one positioning means fails or degrades ([BSI](https://knowledge.bsigroup.com/products/earth-moving-machinery-and-mining-autonomous-and-semi-autonomous-machine-system-safety); search summary).
- **ISO 3691-4 (driverless industrial trucks):** covers AGVs, AMRs, tuggers and carts ([iTeh prEN ISO 3691-4](https://standards.iteh.ai/catalog/standards/cen/1039dab0-fe0d-49f7-9cf6-31e8f9b7dbb9/pren-iso-3691-4)). A revision (prEN) is in progress. Example certification: TÜV Rheinland certified FARobot's SMR AMRs to EN ISO 3691-4:2020 in July 2023, described as Taiwan's first ([Foxconn](https://www.foxconn.com/en-us/press-center/events/industry-events/1092)).
- **Automotive standards creeping in:** off-highway safety job postings, e.g. Torc's "Functional Safety & Safety Architecture (Unstructured Environments)", ask for ISO 26262, ISO 21448 SOTIF, ISO/PAS 8800 and UL 4600 ([Dice/Torc](https://www.dice.com/job-detail/0946e85b-4a9b-4baf-a540-e2951fc0d982); search summary).

### Inferences
- A typical autonomous tractor or yard-truck project must map and trace at least four or five standards: a type-C machine standard, ISO 18497 / 17757 / 3691-4, ISO 25119 / 13849 / 19014, IEC 62443 or the CRA, and an ML-assurance reference such as PAS 8800 or UL 4600.
- Cross-standard traceability is tedious, ripe for automation and hard to staff. That is a natural wedge for AI-assisted safety-case tooling.

### Gaps
- I did not retrieve details on ISO 21815 (collision awareness for earth-moving), ISO/TS 5083, ISO 19014, or the ANSI/ITSDF B56.5 revision status.
- The ISO 18497-3/-4 publication dates are not confirmed from ISO directly.

## 3. Named companies: Autoware or ROS 2 use, how they handle certification, costs, delays

### Takeaway
The few public certifications are TÜV assessments against the old Machinery Directive and ISO 13849 (Fernride), self-reported ISO 26262 ASIL D claims (SafeAI), and ISO 3691-4 AMR certificates. I found no off-road autonomy company publicly certified on Autoware. Autoware use in off-road settings is at research or pilot stage. The ag-autonomy startup segment is consolidating under financial stress.

### Cited Findings
- **Fernride (yard and terminal tractors):**
  - Described as the first company to receive TÜV SÜD certification for an autonomous terminal tractor under the Machinery Directive 2006/42/EC, in July 2025.
  - The certification covers vehicle, sensors, computers and software.
  - TÜV SÜD reviewed the hazard and risk analysis, the ISO 13849 functional safety concept, the validation strategy and IEC 62443 cybersecurity.
  - After approval from the Estonian Transport Administration, driverless operations began at HHLA TK Estonia on Terberg base tractors.
  - Sources: [TÜV SÜD press release](https://www.tuvsud.com/en/newsroom/press-releases/2025/july/tuev-sued-assesses-safety-and-cybersecurity-concept); [tech.eu](https://tech.eu/2025/07/10/certified-safe-proven-real-fernride-becomes-first-to-achieve-tuv-sud-approval-for-autonomous-terminal-tractors/); [Fernride](https://fernride.com/news/fernride-tuev-sued-evaluation-safety-security-concept) (search summary).
- **Pronto / SafeAI (mining and construction retrofit):**
  - Pronto completed its acquisition of SafeAI in July 2025.
  - It cites SafeAI's "safety framework that has been ASIL D-certified." This is the company's own claim; the assessor is not named in the results.
  - Source: [Pronto](https://pronto.ai/pronto-acquires-safeai-expanding-leadership-in-off-road-autonomy/) (search summary).
- **Monarch Tractor:**
  - Cal/OSHA granted Monarch an experimental variance in August 2021, running to August 2026.
  - Monarch's Petition 596 to amend Title 8 §3441(b), which in effect requires an operator on self-propelled ag equipment, was **denied 4–3 in June 2022**. AEM's earlier Petition 571 was denied in 2019.
  - An August 2024 Cal/OSHA memo requested an advisory committee and "rescinds its opposition" to autonomous vehicles in agriculture.
  - Sources: [Cal/OSHA Petition 596](https://dir.ca.gov/oshsb/petition-596.html); [Precision Farming Dealer](https://www.precisionfarmingdealer.com/articles/5132-monarch-tractors-petition-for-updated-autonomous-tractor-regulations-denied); [Cal/OSHA AC memo](https://dir.ca.gov/oshsb/documents/CalOSHA-Memo-Request-for-Advisory-Committee-AC-2.pdf).
  - Monarch presented "How do we deploy autonomy safely" to the advisory committee in August 2025 ([Monarch deck](https://www.dir.ca.gov/oshsb/documents/Presentation-Monarch-Tractor-How-do-we-deploy-autonomy-safely-AC-3.pdf)).
  - Monarch then collapsed. In April 2026 its core technology went to a "large global equipment manufacturer," reported as **Caterpillar** through USPTO assignment filings ([TechCrunch, 15 Apr 2026](https://techcrunch.com/2026/04/15/monarch-tractors-collapse-ends-in-with-an-acquisition-by-caterpillar/); [Equipment World](https://www.equipmentworld.com/business/mergers-acquisitions/article/15822489/monarch-tractor-bought-by-caterpillar)).
  - A dealer alleged the tractors were "unable to operate autonomously," which Monarch denied (same sources).
- **Bluewhite:** reportedly acquired by Elbit FUSE on 27 May 2026 ([search summary, newmarketpitch / JBI report](https://newmarketpitch.com/blogs/news/agritech-who-is-ahead-autonomous-tractors)). This is weakly sourced. I found no functional-safety certification.
- **Autoware off-road:**
  - An arXiv paper (Oct 2026) describes integrating Autoware into a construction dump truck and analysing gaps for off-road use: rough terrain, dust, changing geometry ([arXiv 2610.04187](https://arxiv.org/pdf/2610.04187); search summary).
  - The Autoware Foundation has started an off-road pilot covering mining and other domains (search summary of the same results).
  - Autoware has no functional-safety pre-certification ([Autoware/eSOL page](https://autoware.org/accelerating-autoware-mass-production-your-path-to-autonomous-driving-with-emcos/)).
  - Vanilla ROS 2 is not safety-certified. Paid routes are Apex.OS (Apex.AI's ISO 26262 work) and eSOL's eMCOS ([Apex.AI deck](https://openadx.eclipse.org/resources/Apex.AI_How-Apex.AI-Certified-ROS-2-According-to-ISO-26262-ASIL-D_(AWF-TSC-April-2021).pdf); [ROS Discourse](https://discourse.openrobotics.org/t/how-to-enable-ros-to-pass-the-safety-certification-of-the-automotive-industry/27819)).

### Inferences
- Fernride's route sets a template other EU retrofitters will copy: an ISO 13849 safety concept, IEC 62443, a validation strategy and a TÜV assessment. After January 2027, the same work must be done against the new Regulation, and with notified-body involvement if ML perception is a safety function.
- Monarch's history shows the non-technical pain. Regulatory acceptance in the US (Cal/OSHA) hinged on a credible safety argument, and failing to make it cost years. A safety case that regulators and site owners can read is a sales enabler, not only a compliance cost.
- Consolidation into Caterpillar and Elbit suggests buyers may increasingly be large OEMs integrating acquired stacks. They need gap assessments of inherited autonomy code, which is a services opportunity.

### Gaps
- I found no public info on safety certification by John Deere, CNH/Raven, AGCO, Sabanto, Built Robotics, Outrider, ISEE, Gideon, Komatsu, Epiroc or Sandvik.
- I found no public cost or timeline numbers for TÜV autonomy assessments.
- I found no company that publicly states it ships Autoware in off-road production.

## 4. Evidence of pain: skills shortage, cost, delays, demands from site owners, insurers and regulators (OSHA/MSHA)

### Takeaway
The pain is real but mostly documented through industry association papers, regulatory fights and job postings, not surveys. The clearest quantified evidence is CEMA's €1m+ per platform and its warning about a skills shortage. In the US, the burden is regulatory uncertainty: Cal/OSHA's operator rule, and MSHA's non-prescriptive written-program rule that leaves the safety argument to the operator.

### Cited Findings
- **Skills shortage and cost (EU):** "scarce cyber skills in the job market" makes double compliance "unmanageable." Postponement is needed for "recruitment or training of experts, especially for SMEs." The cost figures (€1m+ per platform, €5m in some cases) are in section 1. Source: [CEMA, Jan 2026](https://www.cema-agri.org/images/publications/News/2026-01-19-Joint_industry_Position_on_cybersecurity_provisions_in_the_Machinery_Regulation.pdf).
- **Demand for FuSa plus ML skills:**
  - Torc's off-highway safety postings ask for ISO 26262, SOTIF, PAS 8800 and UL 4600 with ML safety practices.
  - SafeAI and Applied Intuition are also hiring safety engineers.
  - Sources: [Torc posting](https://www.dice.com/job-detail/0946e85b-4a9b-4baf-a540-e2951fc0d982); [SafeAI Lever](https://jobs.lever.co/safeai/7c699037-204d-4457-97f2-e992693eb364) (search summary).
  - A recruiter article says ISO 26262 functional safety managers are particularly scarce ([Kitalent](https://kitalent.com/articles/ann-arbor-av-mobility-talent)). The article contains unsourced statistics, so weight it low.
- **California (ag):** §3441(b) has blocked fully driverless tractors. Petitions were denied in 2019 and 2022. An advisory committee process ran from 2024 to 2025. The Monarch variance expired in August 2026. Sources: [Cal/OSHA Petition 596](https://dir.ca.gov/oshsb/petition-596.html); [The Robot Report](https://www.therobotreport.com/calif-ongoing-ban-autonomous-tractors-major-setback/). I found no confirmed 2026 rule change.
- **MSHA (mining):**
  - The final rule of 20 December 2023 requires written safety programs for surface mobile equipment.
  - It is enforced through inspections, with no prior approval and no "universal mandates," so each operator tailors its own program.
  - Sources: [MSHA final rule](https://www.msha.gov/final-rule-safety-program-surface-mobile-equipment); [Fisher Phillips](https://www.fisherphillips.com/en/news-insights/msha-surface-mobile-powered-haulage-equipment.html).
  - NIOSH's 2020 roadmap said it was "unclear how well these systems will work" in autonomous haulage ([NIOSH, 2020](https://archive.cdc.gov/www_cdc_gov/niosh/mining/strategicplan/HaulTruckRoadmap2020.html)).
- **Simulation to cut time:** TÜV SÜD and Accenture say simulated robot safety checks could start production up to 30% sooner ([MarketScale](https://www.marketscale.com/industries/industrial-iot/tv-sd-says-simulated-robot-safety-checks-could-start-production-up-to-30-sooner)). This points to demand for faster evidence generation.

### Inferences
- In the US, without a federal autonomy standard for ag or mining, the customer of the safety argument is often the **site owner, mine operator or insurer**, not a regulator. MSHA's "tailor your own program" rule pushes the safety argument onto the mine operator, who will ask the vendor for it. That creates demand for vendor safety cases written for non-specialist readers.
- The shortage is most acute at the intersection of machinery FuSa (ISO 25119 / 13849) and ML perception assurance (PAS 8800 / UL 4600). Few people have both, which supports a specialist one-person offering backed by AI tooling.

### Gaps
- I found no survey data quantifying FuSa hiring shortfalls in off-highway.
- I found no evidence on insurer requirements for autonomous ag or mining machines; I found no reliable source.
- I found no federal OSHA rule specific to autonomous ag equipment.

## 5. What they do today, and signals of willingness to pay

### Takeaway
Today, makers buy TÜV/SGS/DEKRA assessments and in-house or consultant FuSa labour, and some license certified middleware (Apex.OS, eMCOS). Willingness to pay is signalled by CEMA's €1m+ per platform spend, by TÜV-certified startups using certification in marketing, and by paid ROS 2 safety middleware. I found no direct public price points for safety-case tooling in this segment.

### Cited Findings
- **Fernride** turned TÜV SÜD certification into a market differentiator, headlined "certified safe, proven real" ([tech.eu](https://tech.eu/2025/07/10/certified-safe-proven-real-fernride-becomes-first-to-achieve-tuv-sud-approval-for-autonomous-terminal-tractors/)).
- **Pronto** marketed SafeAI's ASIL D framework as an acquisition rationale ([Pronto](https://pronto.ai/pronto-acquires-safeai-expanding-leadership-in-off-road-autonomy/)).
- **Commercial certified middleware exists** for ROS 2 / Autoware stacks: Apex.AI and eSOL ([Autoware/eSOL](https://autoware.org/accelerating-autoware-mass-production-your-path-to-autonomous-driving-with-emcos/); [Apex.AI](https://openadx.eclipse.org/resources/Apex.AI_How-Apex.AI-Certified-ROS-2-According-to-ISO-26262-ASIL-D_(AWF-TSC-April-2021).pdf)).
- **Internal spend:** CEMA members' cost line items (€20k–€60k per analysis activity, €1.2m for staff) give price anchors ([CEMA](https://www.cema-agri.org/images/publications/News/2026-01-19-Joint_industry_Position_on_cybersecurity_provisions_in_the_Machinery_Regulation.pdf)).

### Inferences
- Plausible early buyers:
  - EU retrofitters and startups heading into Annex I Part A examinations from 2027, in yard logistics, ag robotics and construction retrofit.
  - Large OEMs absorbing acquired autonomy stacks, such as Caterpillar with Monarch and Elbit with Bluewhite.
  - US vendors selling to mine operators who need MSHA written-program support.
- Fixed-scope packages priced against CEMA's line items look credible: a €20k standards-mapping or gap analysis, or a €60k risk analysis. So does pre-assessment readiness before the notified-body examination.

### Gaps
- I found no public pricing for TÜV or notified-body autonomy assessments, or for safety-case tools (e.g. NASA AdvoCATE, Adelard ASCE, Ansys medini) in off-road.
- I found no direct customer quotes on willingness to pay.
