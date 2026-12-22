# H4 validation plan

> **Status:** v0.1 · 22 Dec 2026 · owner: project author. Desk research cannot prove what developers prefer; this plan collects first-hand evidence for H4a and H4b and says in advance what result changes the product.

## 1. What we are testing
| ID | Hypothesis | Today |
|---|---|---|
| H4a | Sri Lankan teams that ship AI features to users abroad need to check **both** the EU AI Act and the PDPA for the same product | 🟡 indirect (vendors sell for both laws) |
| H4b | They prefer a **side-by-side comparison** over one report per law | 🔴 unproven for developers |

## 2. Methods (cheapest first)
| # | Method | Target | Evidence type |
|---|---|---|---|
| M1 | 15-minute interviews (script in §4) | 3–5 developers, tech leads or founders in Sri Lanka who ship or plan to ship AI features abroad | First-hand, qualitative |
| M2 | Short online survey (§5), shared in developer and student communities | 15+ responses | First-hand, quantitative |
| M3 | Live demo: after an assessment, offer **"View by law"** and **"Compare both laws"**; count clicks only (no personal data, no IP storage) | First 50 assessments after the comparison view ships | Behaviour, not opinion |

## 3. Decision rules (written before collecting data)
| Result | Decision |
|---|---|
| ≥ 60% of M1+M2 respondents say they had to (or will have to) consider **both** laws | H4a ✅ → keep cross-jurisdiction as the lead pitch |
| < 30% | H4a ❌ → reposition: lead with "foreign LLM API data duties" (PDPA s.26 + EU Art. 50) instead of comparison |
| ≥ 50% prefer side-by-side **and** M3 comparison clicks ≥ 40% | H4b ✅ → invest in the comparison view (Week 5 UI) |
| Otherwise | H4b ❌ → keep comparison as a thin view; default UI = one report per law |
| Fewer than 3 interviews **and** fewer than 10 survey responses by Sun 17 Jan 2027 | Inconclusive → say so in the README; do not claim demand |

## 4. Interview script (15 minutes)
1. What AI features have you shipped or planned, and where are the users?
2. When you launched abroad, how did you find out which rules applied? What was hardest?
3. **H4a:** Did you (or will you) have to think about Sri Lankan *and* foreign rules for the same product? Which ones?
4. Show the paper-assessment result for the chatbot persona. What is useful, what is missing, what would you not trust?
5. **H4b:** Show two mock layouts: one report per law vs both laws side by side. Which would you use, and why?
6. Would you answer 10–12 yes/no/unknown questions to get this? Is "not covered" acceptable?

Record: role, company size, country of users (no names). Store anonymised notes in `docs/research/developer-interviews.md`.

## 5. Survey (5 questions, ~2 minutes)
1. Role: student / developer / tech lead / founder / other
2. Have you built or worked on a product with AI features used by people outside Sri Lanka? (yes / planned / no)
3. For that product, which rules did you need to consider? (tick all: EU AI Act · GDPR · Sri Lanka PDPA · US state laws · none · not sure)
4. If a tool checked your product against two countries' rules, how would you want the result? (one report per country / side by side / no preference)
5. What made (or would make) checking the rules hardest? (free text)

No names or emails required. Responses are summarised as counts in `demand-evidence.md`.

## 6. Where to recruit
- University communities: SLIIT AI and IT students with internship or startup experience, campus tech clubs
- Sri Lankan startup and developer communities (SLASSCOM startup programmes, local AI meetups, LinkedIn)
- Personal network: seniors and alumni working at exporting software companies

Outreach messages are drafted separately; the author sends them personally.

## 7. Reporting
Every result, including negative or inconclusive ones, goes into `demand-evidence.md` with the date and sample size. Results are never rounded up into claims of demand.
