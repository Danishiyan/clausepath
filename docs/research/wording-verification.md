# Provision wording check (Week 1)

> **Status:** v0.1 · checked 22 Dec 2026 against official sources. Purpose: every Week 2 rule must point at the right paragraph with the right conditions. Full provision text is ingested from the official sources in Week 3; this file records **what each rule may rely on**.

## EU AI Act — consolidated text
**Source:** Regulation (EU) 2024/1689, consolidated version **as at 27 Jul 2026** (includes the Digital Omnibus on AI) — `https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng/pdf`. Amending act: Regulation (EU) 2026/1744, OJ L 24.7.2026, ELI `http://data.europa.eu/eli/reg/2026/1744/oj`, in force 27 Jul 2026.

| Provision | Verified conditions (paraphrased; key phrases quoted) | Rule ID (planned) | Paper-assessment change |
|---|---|---|---|
| Art. 2(1)(a) | Applies to providers placing on the market or putting into service AI systems in the Union, "irrespective of whether those providers are established or located within the Union or in a third country" | `eu.scope.provider_market` | ✅ as assessed |
| Art. 2(1)(c) | Applies to providers **and deployers** established or located in a third country where the **output** of the AI system is used in the Union | `eu.scope.third_country_output` | ✅ as assessed (deployer limb also covers the Colombo company in its deployer role) |
| Art. 50(1) | Providers must design/develop AI systems **intended to interact directly with natural persons** so that those persons are informed they are interacting with an AI system, unless this is obvious from the point of view of a reasonably well-informed, observant and circumspect natural person, taking into account the circumstances and context of use; separate exception for systems authorised by law for criminal-law purposes | `eu.art50_1.interaction_disclosure` | ✅ as assessed. Note: Commission guidance says AI agents are covered too |
| Art. 50(5) | The information under paras 1–4 must be given "in a clear and distinguishable manner at the latest at the time of the first interaction or exposure", and meet accessibility requirements | `eu.art50_5.manner_timing` | ✅ as assessed |
| Art. 4 (as replaced by 2026/1744) | Providers and deployers must take measures to **support the development** of AI literacy of their staff and other persons dealing with the operation and use of AI systems on their behalf, considering their knowledge, experience, education, training and the context of use; the obligation does not require guaranteeing any specific level of AI literacy of any individual | `eu.art4.ai_literacy` | ✅ wording confirmed. Dates: duty since 2 Feb 2025; replaced wording since 27 Jul 2026 |
| Art. 50 dates | Article 50 applies from 2 Aug 2026; Omnibus grace to 2 Dec 2026 only for Art. 50(2) marking of systems already on the market before 2 Aug 2026 | — | ✅ |

**Guidance (supports explanations, never decides a result):** Commission Guidelines on Article 50 (C/2026/6005) — sections 3.1 (interactive systems), 3.2.1 (exception for obvious interaction), 7 (horizontal requirements under Art. 50(5)). Open question S4 (staff-only internal tool) to be read in §3.1.1 before the rule is written.

## Sri Lanka PDPA
**Sources:** Personal Data Protection Act, No. 9 of 2022 (`documents.gov.lk/view/acts/2022/3/09-2022_E.pdf`) · Amendment Act No. 22 of 2025 · Gazette Extraordinary No. 2498/16 (s.2, s.3, Part I, Part III in operation from 1 Jan 2027).

| Provision | Verified structure | Rule ID (planned) | Paper-assessment change |
|---|---|---|---|
| s.2(1)(a) | Processing that takes place wholly or partly within Sri Lanka | `lk.scope.processing_in_lk` | ✅ |
| s.2(1)(b) | Processing by a controller or processor that **(i)** is domiciled or ordinarily resident in Sri Lanka; **(ii)** is incorporated or established under Sri Lankan written law; **(iii)** offers goods or services to data subjects in Sri Lanka (specific targeting); **(iv)** specifically monitors the behaviour of data subjects in Sri Lanka | `lk.scope.controller_links` | ⚠️ **Correction:** (b) has **four** limbs (i)–(iv), not five. Scenario S8 (Singapore company targeting Sri Lankans) relies on (b)(iii)/(iv) |
| s.2(2) | The Authority may make rules on when specific targeting / monitoring occurs | — | Add as a "may change" note on S8 |
| Part I | Sections **4–12**, "Processing of personal data" (starts with s.4, compliance with data protection obligations) | `lk.part1.*` | Cite the section range now; individual sections when each rule is written |
| Part III | Sections **20–26**, "Controllers and processors" (starts with s.20, Data Protection Officer) | `lk.part3.*` | Cite the range; DPO = s.20 |
| s.26 | Cross-border data flow (as amended by Act No. 22 of 2025) | `lk.s26.cross_border` | ✅ section number confirmed; amended text still to be read before the rule |

## Corrections to make in other docs
1. `paper-assessment.md` §13: replace "s.2(1)(a), (b)(i)–(v)" with "(b)(i)–(iv)"; S8: name limbs (b)(iii)/(iv); add Part I = s.4–12, Part III = s.20–26, DPO = s.20, cross-border = s.26.
2. `source-register.md`: `eu-aia` consolidated version date = 27 Jul 2026 (URL above); `eu-omnibus` ELI recorded → both ✅.

## Still open (not blocking Week 2)
- Exact amended text of PDPA s.26 (Act No. 22 of 2025) and any Authority directive on transfer safeguards.
- Commission Guidelines §3.1.1 on internal/staff-only systems (S4).
- Vietnam (gated, Week 4): official English text, reuse terms, transparency article number.
