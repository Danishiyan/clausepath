# Paper assessment: EU + Sri Lanka (Week 1, research only)

> **What this is:** a by-hand assessment of ClausePath's main scenario, done before any code, to find out (1) what exactly the tool must decide, (2) which facts a defensible answer needs, and (3) how we will know an answer is correct.
> **Status:** draft v0.2 (EU part + Sri Lanka part, §8–§11) · assessment date 22 Dec 2026 · not legal advice.
> **Sources (to be checked word for word against the consolidated text on EUR-Lex before Week 2):** Regulation (EU) 2024/1689 (AI Act) as amended by Regulation (EU) 2026/1744 (Digital Omnibus on AI, in force 27 Jul 2026) · Commission Guidelines on Article 50 (C/2026/6005) · Commission Article 50 FAQ.

## 1. Scenario (persona #1)
> "We are a 6-person company in Colombo. We built a customer-support chatbot with an LLM. It answers questions from customers in Germany and France on our own website, under our brand. We may add Vietnam later. What must we do, and by when?"

## 2. Facts the assessment needed
Every row below became a question I had to answer before any rule could run. These are the inputs of the future questionnaire (F1).

| # | Fact | Value in this scenario | Why it matters |
|---|---|---|---|
| F-1 | Is the product an AI system (Art. 3(1))? | Yes (LLM-based chatbot) | Nothing in the AI Act applies otherwise |
| F-2 | Who developed it, and under whose name is it offered? | The Colombo company, own brand | Decides the **provider** role (Art. 3(3)) |
| F-3 | Who uses it, under whose authority? | The same company, on its own website | Decides the **deployer** role (Art. 3(4)); here the company holds **both** roles |
| F-4 | Is it placed on the EU market / put into service in the EU, or is its output used in the EU? | Yes: EU customers use it | Territorial scope (Art. 2(1)(a) and (c)), regardless of being based in Sri Lanka |
| F-5 | Does it interact **directly** with **natural persons**? | Yes: customers chat with it | Trigger for Art. 50(1) |
| F-6 | Would a reasonably well-informed, observant person find it **obvious** that it is AI? | Unknown: depends on design | The only general exception in Art. 50(1) |
| F-7 | Is it authorised by law for criminal-law purposes? | No | Second exception in Art. 50(1) |
| F-8 | Does it generate synthetic text/audio/image/video? | Yes (generates answers) | May trigger **Art. 50(2)** (marking) — outside v1 scope, see §5 |
| F-9 | Does it do emotion recognition or biometric categorisation? | No | Art. 50(3) not triggered |
| F-10 | Does it fall in a prohibited practice (Art. 5) or a high-risk area (Annex III)? | No (customer support) | Risk category; v1 only flags "not assessed" |
| F-11 | Launch date in the EU, and assessment date | Launch: Jan 2027 (assumed) · assessed 22 Dec 2026 | Compared with each provision's application date |
| F-12 | Do staff or others operate the system on the company's behalf? | Yes (support team) | Art. 4 AI literacy |

## 3. Findings (by hand)
| Finding | Role | Provision | Result state | Reason (facts → condition) | When |
|---|---|---|---|---|---|
| EU-1 Tell people they are talking to an AI | Provider | Art. 50(1) | `APPLIES` if F-6 = "not obvious"; `INSUFFICIENT_INFORMATION` while F-6 is unknown | F-1 yes, F-4 yes, F-5 yes, F-7 no → the only open condition is F-6 | Applies from 2 Aug 2026 (not changed by the Omnibus) → already applies on 22 Dec 2026 |
| EU-2 How the notice is given | Provider | Art. 50(5) | `APPLIES` whenever EU-1 applies | Notice must be clear and distinguishable, at the latest at the first interaction, and accessible | Same date as EU-1 |
| EU-3 AI literacy measures | Provider **and** deployer | Art. 4 (as revised by the Omnibus) | `APPLIES` | F-1 yes, F-12 yes. Revised Art. 4 = take measures to support staff AI literacy; it does not require a specific level per person | Art. 4 originally applied from 2 Feb 2025; wording revised 27 Jul 2026 → verify consolidated text |
| EU-4 Mark AI-generated output (machine-readable) | Provider | Art. 50(2) | `NOT_COVERED` in v1 | F-8 yes, but v1 does not model 50(2) or its exceptions | Original 2 Aug 2026; 2 Dec 2026 grace only for systems already on the market before 2 Aug 2026 |
| EU-5 High-risk / prohibited | — | Art. 5, Art. 6 + Annex III | `NOT_COVERED` (v1 only flags it) | Customer support is not obviously in Annex III, but v1 makes no risk classification | — |

**What the user would see:** "You must tell customers they are chatting with an AI, clearly, at the start of the chat (Art. 50(1) + 50(5)), unless that is already obvious. This applies now. Also take steps so your support staff understand the system (Art. 4). Not assessed: output marking (Art. 50(2)), risk category."

## 4. What the paper assessment taught me (changes to the PRD)
1. **One company, two roles.** The Colombo company is provider AND deployer. The engine must return findings per role, not one answer per product. (Already in PRD §14 edge cases — now confirmed by a real scenario.)
2. **"Obvious" is a judgement.** F-6 can't be computed from facts alone. Design: ask the user how the chat starts (named "AI assistant"? avatar? disclosure text?) and return `INSUFFICIENT_INFORMATION` until answered; if they claim "obvious", show the Commission guideline passage and mark `REQUIRES_HUMAN_REVIEW`.
3. **Art. 50(2) is a real gap.** Any LLM chatbot generates text, so users will expect the marking duty. v1 must say `NOT_COVERED` for it clearly, not stay silent. Candidate for v1.1.
4. **Dates are per provision.** Art. 50(1) and Art. 4 have different dates, and Art. 4 changed wording on 27 Jul 2026. Confirms the "four clocks" design.
5. **New source to add to the register:** Commission Guidelines on Article 50 (C/2026/6005) — official guidance, not law; store as `guidance`, never as the provision itself.

## 5. How we will know an answer is correct (first labels)
| Scenario | Expected EU-1 | Expected EU-3 | Why |
|---|---|---|---|
| S1 Colombo chatbot, EU customers, no AI notice | `APPLIES` | `APPLIES` | This document |
| S2 Same, chat opens with "You're chatting with our AI assistant" | `APPLIES` (duty met) — note: the duty still applies; the tool reports it as satisfied, not as "does not apply" | `APPLIES` | Exception is "obvious", not "we already told them" |
| S3 Same chatbot, only Sri Lankan customers, no EU use | `DOES_NOT_APPLY` (Art. 2 territorial condition fails) | `DOES_NOT_APPLY` | F-4 no |
| S4 Internal tool for staff only, no customer chat | `REQUIRES_HUMAN_REVIEW` (do staff count as "natural persons concerned"? yes they are natural persons → likely `APPLIES`; check guideline) | `APPLIES` | Edge case to verify in C/2026/6005 |
| S5 Description never says where customers are | `INSUFFICIENT_INFORMATION` (ask: "Will people in the EU use it?") | `INSUFFICIENT_INFORMATION` | F-4 unknown |

These five become the first rows of the labelled scenario set; each label must be checked against the provision text and one external check (PRD §9).

## 6. Open questions for the developer interviews (Week 1)
- How did you last check what rules apply before launching abroad?
- Would you trust a result more with the exact article quoted, or with a plain-language summary?
- Would you answer 10–12 questions to get a reliable result?
- Is "not covered" an acceptable answer, or would it stop you using the tool?

## 7. To verify before Week 2
- [x] Art. 50(1) and 50(5) conditions checked against the consolidated text (27 Jul 2026)
- [x] Revised Art. 4 wording (support the development of AI literacy; no guaranteed level) — replaced 27 Jul 2026
- [x] Art. 2(1)(a)/(c) checked (third-country providers and deployers; output used in the Union)
- [ ] S4 (staff-only tool) in the Commission Guidelines C/2026/6005
- [ ] Reuse licence for the Guidelines text

---

# Sri Lanka part (PDPA)

> **Sources (verify word for word on documents.gov.lk before Week 2):** Personal Data Protection Act, No. 9 of 2022, as amended by Act No. 22 of 2025 · Extraordinary Gazette No. 2498/16 (Order dated 13 Jul 2026, published 22 Jul 2026): Section 2, Section 3, Part I and Part III come into operation on **1 Jan 2027** · Part II (data-subject rights), Part IV and Part VII (penalties) have **no commencement date yet**.

## 8. Same scenario, new question
The Colombo company now asks: "Does Sri Lanka's own data law apply to us, even though our customers are in Germany and France?"

## 9. Extra facts the PDPA needs
| # | Fact | Value in this scenario | Why it matters |
|---|---|---|---|
| P-1 | Does the chatbot process **personal data** (names, emails, order numbers, chat text about a person)? | Yes (support chats about orders) | Nothing in the PDPA applies otherwise |
| P-2 | Where does the processing happen, and where is the company based? | Partly in Sri Lanka (team + code in Colombo); company domiciled in Sri Lanka | **s.2(1)(a)** processing wholly or partly in Sri Lanka, and **s.2(1)(b)(i)** controller domiciled in Sri Lanka → applies **even though the customers are in the EU** |
| P-3 | Who decides why and how the data is processed? | The Colombo company | It is the **controller** (Part III duties) |
| P-4 | Does anyone process the data **on its behalf** (e.g. the LLM API provider, the hosting company)? | Yes: an LLM API provider abroad + cloud hosting | Those are **processors**; a written arrangement is needed (Part III) |
| P-5 | Does personal data **leave Sri Lanka**? | Yes: chat text is sent to a foreign LLM API | Cross-border transfer rules (s.26 as amended) → facts about safeguards needed |
| P-6 | Lawful basis for processing (e.g. contract with the customer, consent) | Contract (support for an order) — to confirm | Part I lawful processing |
| P-7 | Assessment date vs operation date | Assessed 22 Dec 2026; operation 1 Jan 2027; launch Jan 2027 | Duties are **not yet in operation today**, but **are at launch** |

## 10. Findings (by hand)
| Finding | Role | Provision | Result state | Reason | When |
|---|---|---|---|---|---|
| LK-1 The PDPA applies to this processing | Controller | s.2(1)(a), s.2(1)(b)(i) | `APPLIES` from 1 Jan 2027 (not in operation on 22 Dec 2026) | P-1 yes, P-2 yes | 1 Jan 2027 |
| LK-2 Process lawfully, for a stated purpose, keep only what is needed, keep it accurate and secure | Controller | Part I (processing obligations) | `APPLIES` from 1 Jan 2027 | P-1, P-6 | 1 Jan 2027 |
| LK-3 Controller and processor duties (written arrangement with the LLM provider and host; breach handling; DPO / impact assessment where required) | Controller (+ processors) | Part III | `APPLIES` for the processor arrangement; `INSUFFICIENT_INFORMATION` for DPO / impact assessment (depends on scale and data types) | P-3, P-4 | 1 Jan 2027 |
| LK-4 Sending chat text to a foreign LLM API | Controller | s.26 (cross-border transfer, as amended) | `REQUIRES_HUMAN_REVIEW` | P-5 yes; depends on safeguards set by Authority directives | 1 Jan 2027 |
| LK-5 Customers' statutory rights (access, correction …) | — | Part II | `NOT_COVERED` (Part II has no commencement date yet — the tool must say "not yet in operation", not "does not apply") | — | Pending Gazette |
| LK-6 Administrative penalties | — | Part VII | `NOT_COVERED` (not yet in operation) | — | Pending Gazette |
| EU-6 EU data-protection law (GDPR) for EU customers' data | Controller | GDPR | `NOT_COVERED` (full GDPR is outside v1) | The customers are in the EU, so GDPR is very likely relevant — the tool must flag it, not stay silent | — |

**What the user would see:** "From 1 Jan 2027, Sri Lanka's PDPA applies to how you handle your customers' chat data, because the processing happens in Sri Lanka, even though the customers are in the EU. Main duties: lawful, limited, secure processing (Part I) and written terms with your LLM provider and host (Part III). Sending chats to a foreign LLM API needs review (s.26). Not assessed: EU GDPR. Not yet in operation: data-subject rights (Part II) and penalties (Part VII)."

## 11. What the Sri Lanka part taught me (more PRD changes)
1. **Location of processing, not of customers.** The PDPA reaches a Colombo company even when every customer is abroad. The questionnaire must ask *where processing happens* and *where the company is based*, not only *where users are*.
2. **"Not yet in operation" is its own message.** Part II and Part VII exist in the Act but have no start date. The tool must show "pending commencement" with the source, and **never** say "does not apply". Proposed: a `pending_commencement` flag on `NOT_COVERED` (decide in the rules schema, Week 2).
3. **The LLM provider is a processor and a cross-border transfer.** Every chatbot that calls a foreign LLM API triggers Part III + s.26. This is the most useful finding for real developers → a core rule, not an edge case.
4. **One scenario, two laws, different clocks.** On 22 Dec 2026 the EU duties already apply but the PDPA ones start in 10 days. A good demo of the "four clocks" design (assessment date vs operation date vs launch date).
5. **GDPR gap must be visible.** EU customers' personal data → GDPR is the obvious next question. v1 returns `NOT_COVERED` with a clear note.

## 12. Second set of labels
| Scenario | Expected | Why |
|---|---|---|
| S6 Colombo chatbot, EU customers, assessed 22 Dec 2026 | LK-1 `APPLIES` with start date 1 Jan 2027 ("not yet in operation") | Assessment date before operation date |
| S7 Same, assessed 5 Jan 2027 | LK-1 `APPLIES`, in operation | After 1 Jan 2027 |
| S8 Company in Singapore, processing only in Singapore, customers in Sri Lanka | LK-1 `APPLIES` if it offers goods/services to (s.2(1)(b)(iii)) or monitors (s.2(1)(b)(iv)) people in Sri Lanka; the Authority may set rules on targeting/monitoring (s.2(2)) | Extraterritorial reach |
| S9 Chatbot that stores no personal data (anonymous FAQ bot, no logs) | LK-1 `DOES_NOT_APPLY` (P-1 no) | No personal data |
| S10 User asks about data-subject access requests | LK-5 `NOT_COVERED` + pending commencement | Part II not in operation |

## 13. To verify before Week 2 (Sri Lanka)
- [x] s.2(1)(a) and (b)(i)–(iv) checked (four limbs, not five) — see `wording-verification.md`
- [x] Part I = s.4–12; Part III = s.20–26 (DPO = s.20); cross-border data flow = s.26 — individual sections cited when each rule is written
- [ ] s.26 cross-border transfer text as amended, and any Authority directive on safeguards
- [ ] Gazette 2498/16 text saved in the source register (date of Order 13 Jul 2026, published 22 Jul 2026)
- [ ] Copyright: official legislative texts are excluded under IP Act No. 36 of 2003 s.8(b) — confirm wording
