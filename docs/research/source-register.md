# Source register (Week 1 draft)

> Every legal text or guidance document ClausePath may use as evidence. Nothing is ingested, quoted or cited unless it is in this register with status ✅.
> **Status:** draft v0.2 · 22 Dec 2026 · becomes `data/sources.yaml` in Week 2 (the scheduled freshness check reads that file).

## Fields
| Field | Meaning |
|---|---|
| `id` | Stable ID used in rules and citations (never reused) |
| `type` | `law` (binding text) · `amending` (changes a law) · `commencement` (sets start dates) · `guidance` (official, not binding) · `secondary` (never cited as evidence) |
| `authority` | Who published it |
| `url` | Official URL only (no mirrors) |
| `version` | Publication / consolidation date we use |
| `dates` | Entry into force · application dates (the "four clocks") |
| `reuse` | Licence / copyright status for storing and quoting |
| `status` | ✅ verified · 🟡 URL or detail still to verify · ⛔ do not use |

## v1 core: EU
| id | type | Document | authority | url | version / dates | reuse | status |
|---|---|---|---|---|---|---|---|
| `eu-aia` | law | Regulation (EU) 2024/1689 (AI Act) — **consolidated text as at 27 Jul 2026** (incl. the Omnibus) | EU (EUR-Lex) | https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng/pdf | Art. 4 from 2 Feb 2025 (replaced 27 Jul 2026) · Art. 50 from 2 Aug 2026 | © European Union, https://eur-lex.europa.eu — reuse allowed provided the source is acknowledged (EUR-Lex legal notice). Only the Official Journal is authentic. | ✅ version · ✅ reuse |
| `eu-omnibus` | amending | Regulation (EU) 2026/1744 (Digital Omnibus on AI) | EU (EUR-Lex) | http://data.europa.eu/eli/reg/2026/1744/oj | OJ 24 Jul 2026 · in force 27 Jul 2026 · Art. 50(2) grace to 2 Dec 2026 for systems on the market before 2 Aug 2026 | as above | ✅ |
| `eu-guide-50` | guidance | Commission Guidelines on transparency obligations under Article 50 (C/2026/6005) | European Commission | https://eur-lex.europa.eu/eli/C/2026/6005 | 2026 | as above — confirm | 🟡 reuse to confirm |
| `eu-faq-50` | guidance | Commission FAQ: transparency obligations under Article 50 | European Commission (Digital Strategy) | https://digital-strategy.ec.europa.eu/en/faqs/transparency-obligations-under-article-50-ai-act | page date to record | Commission website reuse policy — confirm | 🟡 |
| `eu-checker` | secondary | EU AI Act Compliance Checker (beta) / AI Act Service Desk | European Commission | https://ai-act-service-desk.ec.europa.eu/ | — | link only | ✅ link only (comparison, not evidence) |

## v1 core: Sri Lanka
| id | type | Document | authority | url | version / dates | reuse | status |
|---|---|---|---|---|---|---|---|
| `lk-pdpa` | law | Personal Data Protection Act, No. 9 of 2022 | Govt of Sri Lanka (Dept. of Govt Printing) | https://www.dpa.gov.lk/acts/Data%20Protection%20Act%20SL%20-%20English%20(2).pdf (the documents.gov.lk copy returned 404 on 22 Dec 2026) | certified 19 Mar 2022 | No copyright protection for "any official text of a legislative, administrative or legal nature": IP Act No. 36 of 2003 s.8(b) (wording checked on WIPO Lex) | ✅ URL · ✅ reuse |
| `lk-pdpa-amd-2025` | amending | Personal Data Protection (Amendment) Act, No. 22 of 2025 | Data Protection Authority of Sri Lanka | https://dpa.gov.lk/acts/22-2025_E_251104_201549.pdf | certified 30 Oct 2025 | as above | ✅ URL |
| `lk-gazette-2498-16` | commencement | Extraordinary Gazette No. 2498/16 — s.2, s.3, Part I, Part III in operation from 1 Jan 2027 | President / Minister of Digital Economy | https://documents.gov.lk/view/egz/2026/7/2498-16_E.pdf | Order 13 Jul 2026 · published 22 Jul 2026 · operation 1 Jan 2027 | as above | ✅ |
| `lk-ip-act` | law (for reuse only) | Intellectual Property Act, No. 36 of 2003 (s.8(b)) | Govt of Sri Lanka | official URL to record | — | as above | 🟡 |

## Gated / later
| id | type | Document | status | Note |
|---|---|---|---|---|
| `vn-ai-law` | law | Vietnam AI Law No. 134/2025 (in force 1 Mar 2026) — transparency article (expected Art. 11) | 🟡 | Week 4 gate: official English text, reuse terms, article number |
| `vn-decree-142` | law | Decree 142/2026 (in force 1 May 2026) | 🟡 | Same gate |
| `kr-ai-basic-act` | law | Korea AI Basic Act (KLRI English translation) | ⛔ for v1 | KLRI terms restrict redistribution — v1.1 only with permission |
| `cn-*` | law | China AI rules | ⛔ for v1 | No official English; China Law Translate is non-commercial → link only |
| `asean-defa` | treaty | ASEAN DEFA (signed 14 Nov 2026) | watch only | Duties for governments, not builders |

## Secondary sources (never cited as provisions)
Law-firm notes, news and unofficial article sites (e.g. artificialintelligenceact.eu) are used only to **find** official sources and dates; every fact they give is checked against an official source above before it reaches a rule.

## Rules for this register
1. Official URL only; record the version/consolidation date used.
2. Store the four clocks separately: publication · entry into force · application date · our retrieval date.
3. `guidance` can support an explanation but never decide `APPLIES` on its own.
4. A failed fetch, an error page or a sudden drop in article count is a **failed check**, not "no change".
5. Any new source = a PR that adds a row here first.

## To finish this week
- [x] AI Act consolidated version (27 Jul 2026) and Omnibus ELI recorded
- [x] Confirm reuse terms for EUR-Lex legal texts (corpus uses only the AI Act)
- [ ] Confirm reuse terms for the Commission guidelines/FAQ
- [x] Confirm IP Act s.8(b) wording
- [ ] Record the IP Act's official URL
- [ ] Vietnam: official English source + reuse terms (needed before the Week 4 gate)
