# Demand evidence and hypotheses (Week 1)

> **Status:** v0.4 · 31 Dec 2026. Desk research, published practitioner accounts (§2b) and a public example of PDPA preparation (§2c). **No interviews have been conducted by this project yet**; the hypotheses below are what real interviews must confirm or reject.

## 1. Hypotheses to test
| # | Hypothesis | Proposed answer in ClausePath |
|---|---|---|
| H1 | Developers are unsure **whether** a rule applies to their product and **in which role** | Deterministic rules engine; findings per role |
| H2 | Developers don't trust chatbot answers for legal questions | Every finding cites the exact provision, version and date; the LLM never decides |
| H3 | Legal text is hard to turn into engineering tasks | Plain-language checklist items, template-first |
| H4a | Sri Lankan teams launching abroad need to check **both** frameworks (EU AI Act and PDPA) for the same product | One assessment that covers both laws |
| H4b | They prefer a **side-by-side comparison** over two separate assessments | Comparison view (F-compare) |
| H5 | Small teams can't afford specialist advice for a first check | Free, open-source first-pass assessment (not legal advice) |
| H6 | Research takes days | Retrieval of the exact provision as evidence |

## 2. Evidence found (desk research)
| Hypothesis | Evidence | Strength |
|---|---|---|
| H1 | Startup research reported that much of the cost comes not from compliance itself but from not knowing what compliance will require (ITPro, 2026). A law-firm survey found many organisations unsure whether they are providers or deployers under the AI Act (Arthur Cox AI Survey, published Jul 2026). | ✅ Strong |
| H2 | ICSE 2026 study on developers' use of sources for privacy issues: developers struggle to meet legal requirements, and legal information in LLM answers can be incorrect yet still shape decisions (arXiv 2511.08059). | ✅ Strong |
| H3 | Same study; developer surveys on privacy-law compliance (arXiv 2512.14756) point to a need for help translating law into technical work. An ML engineering practitioner describes her EU AI Act work as translating legal requirements into engineering requirements (§2b, P1). | ✅ Strong |
| H4a | Market size: Sri Lanka's IT/BPM industry has 680+ companies, 700+ startups and ~175,000 professionals, and earns 45% of services exports (SLASSCOM, Jul 2026). Indirect, supply-side only: Sri Lankan-facing vendors now sell services for both laws (Xapi targets enterprises facing the PDPA and EU AI rules; consultancies sell ISO 42001 to Sri Lankan firms citing the EU AI Act). Shows the overlap is real for the market, **not** that developers want a tool. | 🟡 Some indirect evidence |
| H4b | Analogue only: law-firm and tracker tools make side-by-side comparison a core feature (DLA Piper and CMS let users compare 2–3 countries; regulations.ai publishes side-by-side comparisons), which shows **legal and compliance professionals** value the format. They compare laws in general, not one product's findings, and their users are not developers. | 🔴 Unproven for developers — top interview question |
| H5 | Startup surveys report high regulatory cost and launch delays for small firms (e.g. ACT (The App Association) SME survey, Feb 2026). But free tools already exist (see §3), so "free" is not a differentiator. | ✅ True, not unique |
| H6 | Weak: the main cost is uncertainty (H1), not search time. Retrieval is kept as *evidence for a decision*, not as the pitch. | ⚠️ Reframed |

## 2b. Published practitioner accounts (secondary sources)
These are public interviews and studies by other people. They were **not conducted by this project** and the participants have not seen ClausePath, so they support the hypotheses but do not validate the product.

| # | Source | What it says | Supports | Verified |
|---|---|---|---|---|
| P1 | GOTO Book Club interview with Dr. Larysa Visengeriyeva, author of *The AI Engineer's Guide to Surviving the EU AI Act* (gotopia.tech, episode 409, Nov 2025) | Researched the Act, broke it into parts and mapped them onto existing ML engineering practice (data quality, documentation, monitoring, governance); the hard part is turning legal requirements into engineering requirements | H3, H1 | ✅ Episode and book found |
| P2 | Subhashani, W.K.A.G. (2025), *Investigating the adaptation of privacy by design in software aimed at Sri Lankan end users*, MBA thesis, University of Moratuwa | Qualitative study of Sri Lankan software professionals: awareness of the PDPA, cost and technical complexity as barriers, a trade-off between privacy and performance | Sri Lankan context for the PDPA side; not H4 | ✅ In the UoM repository |

Not used until verified: a company page (Mobiz) reported to mention both laws (could not be opened), a 2025 startup-founder interview study titled "AI Governance: A Future-Me Problem?" (source not found yet), and forum posts (Reddit, Stack Overflow, Hacker News) without links.

**Product ideas these accounts suggest (to validate in real interviews):** a checklist of engineering tasks per finding (already F7), a report a team can share with a customer, and draft transparency-notice wording for Art. 50(1).

## 2c. Public example of PDPA preparation
| Date | Example | What it shows | What it does not show |
|---|---|---|---|
| 31 Dec 2026 | PickMe, a Sri Lankan ride and delivery app, told its users by SMS that it had updated its privacy notice in line with the PDPA. The notice covers automated ride matching and fares, and possible transfers of data outside Sri Lanka. | A large consumer app was working on the PDPA the day before Parts I and III start to apply (1 Jan 2027). Sending data abroad, which ClausePath already checks (s.26), comes up in a real local product. So do automated decisions, which it has no rule for yet. | That developers want a tool like ClausePath. It is one company, so no hypothesis rating changes. |

This is a note about public information, not an assessment of the company's compliance.

## 3. Existing tools (related work)
| Tool | Scope | Notes |
|---|---|---|
| Securiti Sri Lanka PDPA Assessment | Sri Lanka PDPA | Online readiness questionnaire (scope + core requirements) from a privacy-software vendor; PDPA only, no AI Act |
| EU AI Act Compliance Checker + AI Act Explorer (AI Act Service Desk, European Commission) | EU AI Act | Official; questionnaire; reviewers call decision support light |
| Legalithm (MIT) | EU AI Act (+ Cyber Resilience Act, Accessibility Act) | Offline rule corpus, risk tier, obligations with article numbers, Article 50 disclosure text, "asOf" dates, human-review flags, CI check. Closest EU competitor |
| eu-ai-act-compliance-kit, AIR Blackbox, EuConform, ai-act-check | EU AI Act | Risk-tier checklists, code scanners, model/bias evidence |

**Gap ClausePath targets:** none of these assess both laws or data-protection duties on the same product, treat "no commencement date yet" as its own answer, or publish an evaluation of their accuracy.

## 4. Decisions taken from this evidence (PRD v0.5)
| Decision | Because |
|---|---|
| Lead the pitch with cross-jurisdiction checks for developers launching abroad | H4a has indirect support and is the unique angle; EU-only and PDPA-only tools already exist |
| Build the comparison as a thin view over per-law findings, not a large feature | H4b is unproven; keep the cost low until interviews test it |
| Add "Related work and positioning" to the PRD | Honest comparison with Legalithm and the official checker |
| Downloadable checklist (Markdown/JSON) with official references | Practical output developers can keep in their repo or tracker |
| Risk screening → `REQUIRES_HUMAN_REVIEW`, never a risk tier | Users want a risk signal; a full classification is out of scope and risky to get wrong |
| No implementation-effort or cost estimates | Can't be made accurate; a wrong number damages trust |
| Drop "free" as a selling point | Free tools already exist |

## 5. Interview plan (real interviews, to do)
Full validation plan with survey, success criteria and outreach: `docs/research/h4-validation-plan.md`.

- 3–5 developers or founders, **Sri Lankan / Asian teams first**, who have shipped or plan to ship AI features to users abroad.
- 15 minutes, 5 questions: experience launching abroad · how they checked rules and what was hardest · reaction to the paper-assessment result · would they answer 10–12 questions / trust citations · is "not covered" acceptable.
- Test **H4a**: "Did you (or would you) have to check Sri Lankan and EU rules for the same product?"
- Test **H4b**: "Would you rather see both laws side by side, or one report per law?"
- Record objections; anonymise (role + country only) in `docs/research/developer-interviews.md`.

## Sources
- ITPro, "Startup founders lament 'regulatory friction' despite EU simplification efforts" (2026)
- Arthur Cox, "AI Survey 2025 – Navigating the EU AI Act" (Mondaq, 8 Jul 2026)
- "I need to learn better searching tactics for privacy policy laws." ICSE 2026 — arXiv:2511.08059
- "Examining Software Developers' Needs for Privacy Enforcing Techniques: A survey" — arXiv:2512.14756
- ACT (The App Association), SME AI regulation survey (Feb 2026)
- OECD.AI Catalogue of Tools: Legalithm; AI Act Service Desk (European Commission)
- GOTO Book Club, "The AI Engineer's Guide to Surviving the EU AI Act", Larysa Visengeriyeva and Barbara Lampl, episode 409 (Nov 2025) — https://gotopia.tech/episodes/409
- Subhashani, W.K.A.G. (2025), MBA thesis, University of Moratuwa — https://dl.lib.uom.lk/handle/123/25272
- Daily Mirror (Sri Lanka), "Xapi unveils new brand identity and strategic vision for global governance innovation" — https://www.dailymirror.lk/business/Xapi-unveils-new-brand-identity-and-strategic-vision-for-global-governance-innovation/215-330449
- Krish & Partners, "ISO 42001: A Strategic Passport for Businesses in Sri Lanka, Maldives, and Dubai" (LinkedIn article, Jan 2026)
- DLA Piper, Data Protection Laws of the World — https://dlapiperdataprotection.com/
- CMS, Data Law Navigator — https://cms.law/en/int/expert-guides/cms-expert-guide-to-data-protection-and-cyber-security-laws
- regulations.ai, Compare AI Regulations — https://regulations.ai/compare
- Daily FT, "SLASSCOM reflects on a year of creating opportunities" (15 Jul 2026)
- Securiti, "Sri Lanka Personal Data Protection Act (PDPA) Assessment" — https://securiti.ai/assessments/sri-lanka-personal-data-protection-act-pdpa-assessment/
- PickMe, Privacy Notice (read 31 Dec 2026; the page shows no effective date) — https://pickme.lk/privacy-policy/
