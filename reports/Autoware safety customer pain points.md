# Sell permit-ready safety cases, not certificates

*Research report, 20 December 2026. Built from four research notes (Autoware adopters, gatekeepers and transit, off-road machinery, competitors and economics). Each note ran about 16 to 17 searches, so coverage is broad but not exhaustive.*

**Short answer:** the best buyers are small makers of autonomous machines and low-speed vehicles who must hand a regulator, a notified body or a site owner a safety argument they cannot write themselves. Start with two groups. The first is EU off-road and yard machine makers: the EU Machinery Regulation applies in **31 days (20 January 2027)**, a notified body is mandatory when machine learning does a safety job, and no harmonised standard exists yet to lean on. The second is Autoware-based shuttle, campus and port integrators chasing permits in Japan, California and the EU. Their pain is the same everywhere. Nobody tells them what evidence is enough, the paperwork is built from scratch, and approval slips by months. Even TIER IV, the best-funded Autoware company, ran **about a year late** on one Level 4 project and called paperwork the hardest part. No vendor sells a maintained safety package for Autoware's application layer, so the "Red Hat for Autoware safety" gap is real but narrow. Certified pieces already exist underneath it (Apex.OS, eSOL eMCOS, NVIDIA DRIVE OS). The weak points are money and proof. **I found no public price, budget or willingness-to-pay figure for this exact service.** Cities and transit agencies are the worst segment: their pilots are shrinking and none of them asked for a formal safety case. Treat this report as a map of where to run customer interviews, not as proof of demand.

**How to read the labels.** Plain statements with a link are sourced facts. **"(search summary)"** means the fact came from a search-engine snippet, not a page that was read, so check it before quoting. **"Inference:"** marks my reasoning. **"(vendor claim)"** or **"(secondary)"** marks a source with an interest or a weak pedigree.

## Two segments score high; transit agencies score lowest

The ranking weighs four things: how hard the deadline is, how much the buyer hurts, whether they can pay, and whether a one-person firm can reach them.

| Rank | Segment | Why they buy now | Can they pay? | Fit for you |
|---|---|---|---|---|
| 1 | **EU off-road and yard machine makers** (ag, construction, mining, terminal tractors) | Machinery Regulation from 20 Jan 2027; notified body mandatory for ML safety functions; no harmonised standards | Yes. They already spend €1m+ per platform | Good. ISO 25119 and 13849 are adjacent to your ISO 26262 work, not the same |
| 2 | **Autoware low-speed startups and integrators** (AuveTech, ADASTEC, Leo Drive, PIX Moving, eve autonomy) | Permit files for Japan, California's low-speed track, EU small-series approval | Small, often grant-funded | Best technical fit. Same stack, same ODD-scoped SOTIF work |
| 3 | **Integrators, Tier-2s and OEMs absorbing bought stacks** (Caterpillar with Monarch, Elbit with Bluewhite) | Gap assessment of inherited autonomy code; Japan may extend recall duty to software makers | Yes | Medium. Long enterprise sales cycles |
| 4 | **University spin-offs** | Moving from research code to a first pilot with no process artefacts | Little cash | Good as a funnel or open-core users, poor as payers |
| 5 | **Cities and transit agencies** | Little. Pilots are ending and none asked for a safety case | Budgets are being cut | Poor. Procurement-bound and lumpy |

### Off-road makers face a hard legal deadline with no standard to lean on

The EU Machinery Regulation (EU) 2023/1230 applies from **20 January 2027** and replaces the 2006 Directive. It is the first EU machinery law with explicit rules for autonomous mobile machines. Annex I Part A items 5 and 6 cover safety components and systems "with fully or partially self-evolving behaviour using machine learning approaches ensuring safety functions", and **every conformity route for them involves a notified body**, even when standards are applied in full ([EUR-Lex 2023/1230](https://eur-lex.europa.eu/eli/reg/2023/1230/oj/eng); [firstgiven.com](https://firstgiven.com/blog/machinery-regulation-ml-safety-component-notified-body)). The text also asks for things a safety case must show. Self-evolving systems must not act beyond their defined task and movement space. Safety decision data must be kept for **one year**, and intervention and software-upload logs for **five years**. An autonomous machine must not run unless supervision is active ([EUR-Lex](https://eur-lex.europa.eu/eli/reg/2023/1230/oj/eng)). The section numbers came from a model summary of the full text, so check them against the Official Journal.

The gap is the absence of standards. A CE-marking guide says that as of November 2026 no harmonised standard had been cited under the new Regulation ([ce-copilot.de](https://www.ce-copilot.de/en/guides/eu-machinery-regulation-2027), search summary). The only harmonised list still in force supports the old Directive, and it contains nothing on machine learning ([firstgiven.com](https://firstgiven.com/blog/machinery-regulation-ml-safety-component-notified-body)).

Industry has put its pain in writing. CEMA, the European agricultural machinery association, and its co-signatories (a verified primary PDF) put compliance at **"more than €1 million per platform architecture"**. Their line items are **€20k** for standards mapping, **€30k** for training, **€20k** for gap analysis, **€60k** for risk analysis and **€1.2m** for six staff over two years. They cite "scarce cyber skills in the job market" and warn of "different interpretations" between makers, market surveillance authorities and notified bodies ([CEMA, 19 Jan 2026](https://www.cema-agri.org/images/publications/News/2026-01-19-Joint_industry_Position_on_cybersecurity_provisions_in_the_Machinery_Regulation.pdf)). Their requested delay to December 2027 was reportedly refused (secondary, unconfirmed: [aglatech14](https://www.aglatech14.com/en/eu-machinery-regulation-2027-updates/)).

Fernride shows the route others will copy. In July 2025, TÜV SÜD assessed its autonomous terminal tractor under the old Directive, reviewing the hazard and risk analysis, the ISO 13849 safety concept, the validation strategy and IEC 62443 cybersecurity ([TÜV SÜD](https://www.tuvsud.com/en/newsroom/press-releases/2025/july/tuev-sued-assesses-safety-and-cybersecurity-concept)). Fernride then marketed the result as "certified safe, proven real" ([tech.eu](https://tech.eu/2025/07/10/certified-safe-proven-real-fernride-becomes-first-to-achieve-tuv-sud-approval-for-autonomous-terminal-tractors/)).

*Inference:* a maker that arrives at the notified body with a well-structured argument and evidence package will move faster. CEMA's own line items give a ready price anchor for fixed-scope work.

Two cautions apply. Autoware in off-road use is still at research and pilot stage, for example an October 2026 paper on fitting it to a dump truck ([arXiv 2610.04187](https://arxiv.org/pdf/2610.04187), search summary). And the standards here are different from yours: ISO 18497 for agriculture, ISO 17757 for earth-moving and mining, ISO 3691-4 for driverless trucks, and ISO 25119 or ISO 13849 for functional safety ([ISO 18497-1](https://www.iso.org/standard/82684.html); [ISO 17757](https://www.iso.org/standard/76126.html)). Your toolkit transfers in method, not in clause-by-clause mapping.

### Autoware startups feel the pain most directly but pay least

The best primary evidence comes from TIER IV's own engineers. On a Level 4 logistics project they wrote that there was no clear guide to certification, and that the third-party evaluation meant building everything "from scratch", with paperwork the hardest part. The Japan Automobile Research Institute (JARI), the third-party evaluator, has a schedule crowded by OEMs, "delaying the process and pushing up costs". Unplanned night testing was needed for evidence, and the project ran **about a year over plan** ([TIER IV, Jan 2024](https://tier4.co.jp/en/updates/people/20240109)). TIER IV puts a Level 4 service at **3 to 4 years** to deploy ([TIER IV, Mar 2024](https://tier4.co.jp/en/updates/other/20240329), search summary). Its first assurance case was described as "a first attempt" ([ResearchGate case study](https://www.researchgate.net/publication/383865585_A_Case_Study_of_Continuous_Assurance_Argument_for_Level_4_Automated_Driving)).

*Inference:* if TIER IV, with Toyota backing and government funding, struggled this much, the long tail will struggle more. That tail includes AuveTech, ADASTEC, Leo Drive, PIX Moving and the 25 university Centers of Excellence ([Autoware members](https://autoware.org/about/members/)). I found no small adopter saying so in public, which is a gap to fill in interviews.

The platform itself carries no safety credential. A vendor page on autoware.org says Autoware "does not have pre-certification for functional safety for mass production or regulatory compliance for regular road use" ([autoware.org / eSOL](https://autoware.org/accelerating-autoware-mass-production-your-path-to-autonomous-driving-with-emcos/), search summary; vendor content). The Foundation's own safety working group aims only at **TRL-6**, still short of production ([autoware.org work groups](https://autoware.org/join-a-work-group/)). Independent work also found gaps. A JAIST study found Autoware does not consistently meet the JAMA "careful driver" bar ([JAIST, May 2025](https://www.jaist.ac.jp/english/whatsnew/press/2025/05/26-1.html)).

## Regulators, not investors, demand the evidence

| Who asks | What they ask for | Strength of evidence |
|---|---|---|
| **California DMV** (rules operative from 1 Jul 2026) | A "comprehensive description" of the safety case, possibly reviewed by third-party experts; a published first-responder plan; **10k + 10k miles for low-speed vehicles** | Sourced, law-firm summary ([Sidley](https://environmentalhealthsafetybrief.sidley.com/2026/05/08/california-finalizes-a-new-regulatory-regime-for-testing-and-deploying-autonomous-vehicles/)) |
| **Japan** (transport ministry MLIT, regional bureaus, JARI, prefectural police) | Vehicle certification plus a route permit; AuveTech's approval needed 64 test cases | Sourced ([Lexology](https://www.lexology.com/library/detail.aspx?g=fa274056-aa09-4dec-ba86-7752757f9a51); [Estonia.ee](https://estonia.ee/estonian-auve-tech-achieves-autonomous-milestone-in-japan/)) |
| **Japan, coming** | Recall duty extended to software and AI developers; standard Level 4 certification from about Dec 2026 | Search summary of a Nikkei report ([roic.ai](https://www.roic.ai/news/japan-to-extend-autonomous-vehicle-recalls-to-ai-developers-nikkei-reports-11-30-2026)) |
| **EU notified bodies and Germany's KBA** | Machinery Regulation Part A exams; Level 4 small-series type approval under 2022/1426 | Sourced ([KBA](https://www.kba.de/EN/Themen_en/Typgenehmigung_en/Autonomes_automatisiertes_Fahren_en/EU_Typgenehmigung_en/eu_typgenehmigung_node_en.html)) |
| **UK** | Authorisation against a Statement of Safety Principles: at least as safe as careful, competent human drivers. To be laid before Parliament in 2027; full regime H2 2027 | Sourced ([GOV.UK](https://www.gov.uk/government/consultations/automated-vehicles-statement-of-safety-principles/automated-vehicles-statement-of-safety-principles-consultation)) |
| **US federal (NHTSA)** | Exemption petitions and crash reports; **no safety-case mandate** | Sourced ([Federal Register](https://www.federalregister.gov/documents/2026/07/31/2026-15483/av-framework-updates-and-request-for-comments-on-interim-guidance)) |
| **Site owners and mine operators** | MSHA makes each mine write its own safety program, with no prior approval | Sourced ([MSHA](https://www.msha.gov/final-rule-safety-program-surface-mobile-equipment)). That it then pushes demand onto vendors is inference |
| **OEM partners** (Toyota, Isuzu) | ISO 26262 safety case before production | Standard requirement. Its pull on TIER IV's partners is inference |
| **Insurers** | Thin evidence. State floors of $1–2M; Edge Case set up an insurance agency tying cover terms to UL 4600 safety cases | Secondary or company claim ([RecordingLaw](https://www.recordinglaw.com/us-laws/self-driving-car-laws/self-driving-car-insurance/); [Edge Case](https://edgecaseresearch.medium.com/how-were-encouraging-safer-autonomy-through-insurance-496a27e1c27f)) |
| **Investors** | **No evidence found** | Gap |

Two shifts favour you. California's low-speed track is the most direct regulatory demand for this exact product. Japan's move to make software makers liable for recalls lands directly on Autoware integrators who are not OEMs.

*Inference:* the US federal retreat moves the burden of proof to states, insurers and fleet buyers. Sell the safety case as a commercial credential ("what the DMV, the insurer and the site owner want"), not as federal compliance.

### Transit agencies kept asking for nothing, and their pilots are ending

US shuttle pilots ended over money, ridership and vendor fragility, not rejected safety cases. Jacksonville's NAVI, about $65M, pauses on 1 January 2027 amid a $39M budget gap ([Jacksonville Today](https://jaxtoday.org/2026/09/17/jta-layoffs-bus-service-skyway-navi/)). Its autonomy was at risk once its software subcontractor Oxa left passenger transport ([Action News Jax](https://www.actionnewsjax.com/news/local/software-issue-could-put-brakes-self-driving-function-navi-shuttles-half-year/4FIE3DN5CRFB7BXD5YKC5EWW5A/), search summary). Both North Carolina pilots concluded the technology "is not mature" for transit ([NCDOT](https://www.ncdot.gov/divisions/integrated-mobility/innovation/cassi/Documents/cassi-ncdot-cary-final-report.pdf), search summary). The UK's CAVForth bus ended in February 2025 for low patronage ([Route One](https://www.route-one.net/news/cavforth-autonomous-bus-service-to-end-due-to-low-patronage/)). Vendors leaned on NHTSA's Voluntary Safety Self-Assessment, which is a self-disclosure, not an assessment ([Intel Capital / Beep](https://www.intelcapital.com/beep-launches-navi-the-nations-first-fully-autonomous-public-transit-system/), search summary). I found no agency hiring an independent safety assessor.

*Inference:* if you serve agencies at all, sell vendor due diligence and software-continuity clauses, not ISO 26262.

## Buyers hire scarce engineers today; nobody publishes prices

Today's options are in-house hires, TÜV-style assessments, and certified middleware under the stack. None of these is priced in public, so willingness to pay rests on anchors.

| Anchor | Figure | Source quality |
|---|---|---|
| US AV functional-safety engineer | **$146k–$205k** base plus equity | Job posting ([Applied Intuition](https://jobs.anitab.org/companies/applied-intuition/jobs/59270202-adas-functional-safety-engineer)) |
| Generic US functional-safety engineer | about $71k–$156k | Aggregator ([Payscale](https://www.payscale.com/research/US/Job=Functional_Safety_Engineer/Salary)) |
| UK ISO 26262 contract day rate | £425–£625, on only 3 ads in six months | Thin sample ([ITJobsWatch](https://www.itjobswatch.co.uk/contracts/uk/iso26262.do)) |
| ISO 26262 process set-up | more than 5,000 hours | Vendor case study ([iVT](https://www.ivtinternational.com/?p=17734)) |
| EU off-road compliance per platform | €1m+; gap analysis €20k; risk analysis €60k | Industry association ([CEMA](https://www.cema-agri.org/images/publications/News/2026-01-19-Joint_industry_Position_on_cybersecurity_provisions_in_the_Machinery_Regulation.pdf)) |
| Skills shortage, non-road makers | 83% say engineers with specialist FuSa experience are lacking | Self-selected survey ([Automotive IQ](https://www.automotive-iq.com/software/articles/functional-safety-for-non-road-vehicles-survey-res)) |

*Inference:* at $150–$200 an hour, 5,000 hours is about **$0.75M–$1M** for process set-up alone. That figure is my arithmetic, not a sourced price.

Fraunhofer IVI says ISO 26262 brings "sharply rising costs for documentation and processes, especially for SMEs" ([Fraunhofer IVI](https://www.ivi.fraunhofer.de/en/research-fields/vehicle-and-propulsion-technologies/vehicle-technologies/certified-control-units.html)). Long-tail Autoware projects often run on government money, such as Japan's METI-funded pilots ([METI](https://www.meti.go.jp/english/press/2025/0226_002.html)).

*Inference:* fixed-price packs priced under one engineer's salary fit these buyers better than open-ended consulting.

## Competitors own the layers above and below, not the middle

| Player | What they sell | Threat to you |
|---|---|---|
| TÜV SÜD, Rheinland, NORD; DNV; UL Solutions | Assessment, certification and readiness pre-assessments ([TÜV SÜD](https://www.tuvsud.com/en/industries/mobility-and-automotive/automotive-and-oem/iso-26262-functional-safety); [DNV](https://www.dnv.com/services/functional-safety-certification-readiness-in-automotive/)) | Low. They must stay independent, so they are partners and referral sources |
| Edge Case | Independent UL 4600 safety-case assessment for May Mobility and Torc ([Automotive World](https://www.automotiveworld.com/news/edge-case-completes-may-mobility-safety-case-assessment/)) | Low to medium. It serves well-funded players |
| Apex.AI, eSOL, NVIDIA, Red Hat | Certified OS and middleware under Autoware; Apex.OS is ASIL D via TÜV NORD ([TechCrunch](https://techcrunch.com/2021/12/14/mobility-software-startup-apex-ai-lands-supplier-giants-continental-zf-as-investors)) | Low. A different layer, and their assumptions of use become your inputs |
| Mechatnom; Deepen AI with WMG | Proposed Autoware gap analysis; an open certification framework ([autoware.org](https://autoware.org/mechatnom-joins-the-autoware-foundation/), search summary) | **Medium.** Free community work could cover your core content |
| TIER IV | Says it will share its Level 4 process and design with partners ([PR Newswire](https://prnewswire.com/news-releases/tier-iv-certified-in-level-4-autonomous-driving-sharing-its-design-and-process-with-partners-301961890.html)) | **High** in Japan. The likeliest competitor or partner |
| Saphira AI (YC S24) | "Vanta for hardware": AI-generated safety reports, pitched against "slow safety consultants" ([YC](https://www.ycombinator.com/launches/LUZ-saphira-vanta-for-hardware)) | **High in spirit.** Same pitch, venture funded, robotics-led today |
| Ansys/Synopsys medini | HARA, FMEA, FMEDA and FTA tooling, now with a copilot ([Ansys](https://www.ansys.com/products/systems/ansys-medini-analyze)) | Medium. A tool, not a safety case |

*Inference:* the open middle is a maintained, Autoware-specific safety pack. It would hold a hazard log, assumptions of use, a SOTIF triggering-condition catalogue and a UL 4600 claim tree, sold as a subscription with readiness reviews before a TÜV or Edge Case assessment. Your LionDriver toolkit already holds this structure for openpilot: HARA, FMEA and FMEDA records, a GSN safety case and a decision register. It would need porting to Autoware's architecture and to machinery standards. I did not check how much of it carries over. Size that effort before you sell anything.

### AI drafting is allowed in practice but unproven before assessors

Academic work finds LLM-drafted hazard goals "generally well-structured and useful for brainstorming", but needing expert refinement ([arXiv 2403.16289](https://arxiv.org/html/2403.16289v1)). ISO/PAS 8800:2024 explicitly gives no guidance for software tools that use AI ([ISO](https://www.iso.org/standard/83303.html); [ANSI preview](https://webstore.ansi.org/preview-pages/ISO/preview_ISO+PAS+8800-2024.pdf)). I found no published assessor position on accepting AI-drafted HARA or FMEA.

*Inference:* the defensible model is "AI drafts, a qualified human reviews and signs". If AI errors could go unnoticed, ISO 26262-8 tool qualification would likely rate the tool highly, so keep independent human review on every output. Sell speed and price, but sign as the accountable engineer.

## Risks that could sink a one-person firm

The biggest risk is **unproven demand**. Not one source shows a small Autoware or off-road maker paying for this service, so the interviews below are the next step, not a formality.

Second, **customers die**. Monarch Tractor collapsed and was sold to Caterpillar in April 2026 ([TechCrunch](https://techcrunch.com/2026/04/15/monarch-tractors-collapse-ends-in-with-an-acquisition-by-caterpillar/)). Jacksonville's NAVI and CAVForth ended. Fixed-price, paid-upfront packs limit exposure.

Third, **free or funded competition**. TIER IV, Mechatnom's community gap analysis or Saphira moving into AV could each take your core offer.

Fourth, **standards mismatch**. Off-road buyers need ISO 25119, 13849 and 17757 fluency, plus EU notified-body practice, none of which is in your openpilot toolkit.

Fifth, **liability and independence**. You cannot write a customer's safety case and also assess it. Signing evidence carries professional risk, so get professional indemnity insurance before the first contract.

Sixth, **language**. Japan is the most active Autoware approval market, and you would need Japanese-language help or a partner there.

Last, **regulatory timing**. UK and possible US federal safety-case mandates arrive in 2027 or later, so do not build a plan on them.

## Twelve questions to test the pain in interviews

| # | Ask | What it tests |
|---|---|---|
| 1 | Who last asked you for safety evidence, and what exactly did they ask for? | The real gatekeeper |
| 2 | Which permit, approval or contract is blocked until you have it? | Urgency and the trigger to buy |
| 3 | How long did your last approval take against plan, and why? | Delay pain (TIER IV's was a year) |
| 4 | Who writes your HARA and safety case today: staff, consultant, nobody? | The current alternative |
| 5 | What did that cost in money or engineer-months? | Willingness to pay anchor |
| 6 | Which standards do you map to, and which do you find unclear? | Scope; where "no clear guide" bites |
| 7 | Does any safety function use ML perception? Have you planned a notified body? | EU Part A exposure |
| 8 | What did your insurer ask for, and what did cover cost? | Insurer demand, a gap in this research |
| 9 | Has an investor or customer asked about safety cases in due diligence? | Investor demand, a gap in this research |
| 10 | If a ready Autoware hazard log and claim tree existed, what would you pay, and as a subscription or one-off? | Product shape and price |
| 11 | Would you accept AI-drafted analyses signed by a qualified engineer? Would your assessor? | Acceptance of the AI model |
| 12 | Who signs off on buying this, and from what budget (grant, R&D, compliance)? | Buyer and sales cycle |

## Conclusion

The demand is driven by deadlines more than by standards. Customers do not want "ISO 26262"; they want a specific permit, exam or site contract unblocked. So the product should be named after the gate it opens ("EU Machinery Regulation notified-body readiness pack", "California low-speed safety-case description", "Japan Level 4 evidence file"), with the standards mapping underneath. The Red Hat analogy holds only partly. Red Hat sells a certified base, and that layer under Autoware is already taken. What is open is closer to "Red Hat's consulting arm": a maintained argument and evidence template that each adopter now rebuilds from scratch.

The off-road deadline 31 days away is the strongest signal in this research, but your sharpest technical edge is on the Autoware road side. A sensible sequence is to run 10 to 15 interviews across those two segments in January, then let paid pilots decide which one gets the productised pack. Until a buyer names a price, every revenue figure here is an anchor, not a forecast.
