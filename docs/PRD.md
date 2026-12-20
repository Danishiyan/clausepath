# PRD: ClausePath

**Trace AI rules from your product's facts to the exact legal provision.**  
*Explainable AI Regulatory Assessment Platform*

> **Status:** v0.4.1 (20 Dec 2026; v0.4.1 restores the Beats Dengue table, skills-map gaps, README plan and interview story required by the Playbook). Reviewed and approved to start Week 1 research. No code before this PRD is merged.
> **Owner:** Danishiyan · **Project:** 3 of 4 CV projects · **Build:** 21 Dec 2026 → 7 Feb 2027 · **Buffer / DONE:** by Sun 14 Feb 2027 · **Budget:** US$0
> **Repo:** `clausepath`, created from `ml-project-template`, "Protect main" ruleset on day 1.
>
> **History:** v0.1 first draft · v0.2 EU Omnibus, DEFA watch, Sri Lankan persona · v0.3 self-review (10 fixes) · **v0.4 external design review accepted:** 2 core jurisdictions + gated 3rd (Vietnam) · 5 result states · fact confirmation · manual path without LLM · A/B/C/D experiment · FastAPI + Jinja2 single service (Streamlit dropped) · public demo without live LLM · diff-only law watch · hand-built retrieval first · deferred tools.

---

## 1. Pitch
A developer describes an AI product, **confirms the facts**, and receives a checklist of **selected AI and data-protection obligations**, with the **facts used, the rule that ran, the exact provision and the dates** behind each finding. When a key fact is missing, the tool **asks for it** instead of guessing.

**Interview line:** *"I used deterministic rules where answers must be consistent, retrieval where evidence is needed, and the LLM only where language understanding helps, and I measured how much each part adds."*

## 2. Problem and evidence
| Pain | Evidence |
|---|---|
| AI laws differ by country and keep changing | EU AI Act amended by the Digital Omnibus on AI (Reg. (EU) 2026/1744, in force 27 Jul 2026) · Vietnam AI Law No. 134/2025 (in force 1 Mar 2026) + Decree 142/2026 (in force 1 May 2026) · Sri Lanka PDPA: Sections 2 and 3 + Parts I and III from 1 Jan 2027 (Gazette 2498/16), other Parts later |
| **Asia has no single AI Act** | ASEAN AI guide is voluntary; DEFA (signed 14 Nov 2026) is a treaty between governments, not duties for builders |
| An official EU tool exists, but **EU-only** | The European Commission's AI Act Compliance Checker (beta) covers only the EU AI Act |
| **What this project adds** | Cross-jurisdiction comparison (EU + Sri Lanka + an Asian AI law) · developer API · reproducible decisions (facts → rule → provision → finding) · version-aware evidence · honest uncertainty · change detection |

**Validate demand (Week 1):** interview 3–5 developers or founders. Ask how they last checked launch rules, what was hardest, what evidence they need, and show a paper assessment. Record objections too.

## 3. Users
| Persona | Need |
|---|---|
| **#1 Sri Lankan developer launching abroad** (main) | "We built a customer-support chatbot in Colombo for EU customers. We may add Vietnam later. What must we do, and by when?" |
| #2 Startup builder elsewhere in Asia | Same need, different home country |
| Developer using the API | `POST /v1/assess` from their own tools |
| Recruiter | Try the live demo in under a minute |

## 4. Scope
### Jurisdictions
| Market | Status | What is covered |
|---|---|---|
| 🇪🇺 **EU** | **Core v1** | A stated set of AI Act provisions for chatbots and content generators (starting with Art. 50(1) and 50(5) interaction disclosure, plus AI literacy Art. 4), consolidated text incl. the Omnibus |
| 🇱🇰 **Sri Lanka** | **Core v1** | PDPA personal-data processing checks (territorial scope, personal data, controller/processor roles, dates), Sections 2, 3, Part I and Part III |
| 🇻🇳 **Vietnam** | **Gated 3rd jurisdiction** | One narrow transparency obligation for direct human-AI interaction (AI Law transparency article, expected Art. 11, + Decree 142/2026). Added **only if the Week 4 gate passes** (§12); otherwise v1.1 and returned as `NOT_COVERED` |
| 🇰🇷 South Korea | v1.1 candidate | KLRI translation has copyright restrictions; verify before any use |
| 🇨🇳 China · ASEAN DEFA | Later / watch only | Not in v1 |

### Features (F1–F10)
| ID | Feature | v1 decision |
|---|---|---|
| F1 | Plain text → structured profile | Keep. Supports **unknown** values, explicit "no", and **user confirmation**. A manual questionnaire gives the same profile without an LLM |
| F2 | Applicability (+ risk category only where the framework defines one) | Keep. Deterministic rules; the LLM never decides |
| F3 | Findings matrix | Keep. Each finding has role, reason, evidence, provision, rule ID and version |
| F4 | Deadlines | Keep for reviewed provisions with verified dates. Publication, entry into force, application date and the user's launch date are stored separately |
| F5 | Compare markets | Keep for supported jurisdictions; unsupported markets are flagged |
| F6 | Ask a question (cited answer) | Keep a **narrow** question set. Answers only from retrieved evidence or abstains. Cannot change a rule result |
| F7 | Outputs | Checklist + comparison first. One reviewed draft disclosure notice if time allows. No generic label generator |
| F8 | Dates stamp | Assessment date and source version shown separately |
| F9 | Law-change watch | **Stretch:** change detection + readable diff only. No auto-PR, no LLM rule edits |
| F10 | Disclaimer + coverage | Shown in UI and API, with uncertainty and refusals |

### Not in v1
Legal advice · user accounts · fine-tuning · mobile app · React · Kubernetes · full sector laws (e.g. all of GDPR) · MCP server · AWS Bedrock · LiteLLM · Groq · multi-provider routing · autonomous agents · automated rule writing · more than one of Ragas/DeepEval. **No new technology or feature until the paper assessment and interviews are done.**

## 5. Result states
| State | Meaning | Behaviour |
|---|---|---|
| `APPLIES` | The rule's conditions are met | Finding + evidence + actor + date |
| `DOES_NOT_APPLY` | Confirmed facts show it doesn't apply | Name the failed condition or exception; narrow conclusion |
| `INSUFFICIENT_INFORMATION` | A required fact is missing | Ask the smallest useful follow-up question |
| `REQUIRES_HUMAN_REVIEW` | Conflict or interpretation can't be resolved reliably | Show the uncertainty and passages |
| `NOT_COVERED` | Jurisdiction/rule/use case outside coverage | State the gap; **no claim about the law itself** |

Finding, timing and risk category are separate fields. One assessment can contain several findings for different roles.

## 6. Architecture (one Render web service, one port)
```
Plain-language description            Manual questionnaire
          │                                  │
  LLM proposes facts (local/permitted)       │
          │                                  │
   Pydantic validates structure              │
          └───────────────┬──────────────────┘
                   User confirms facts
                          │
          Scope · roles · dates · missing facts
                          │
              Versioned Python + YAML rules
                          │
      Findings · reasons · rule IDs · source versions
                          │
         Direct lookup of the cited provisions
                          │
       Template explanation (or LLM, where permitted)
                          │
               Claim + citation validator
                          │
           Checklist · comparison · evidence

                FastAPI (single process, $PORT)
          ┌───────────────┴───────────────┐
   HTML UI (Jinja2 + HTML/CSS)       REST API /v1/*
```
- Open questions (F6) use a **separate path**: filter corpus by jurisdiction/version/date → retrieve → evidence → answer within evidence → citation check → abstain if unsupported.
- YAML rules use **named operations with validated parameters**; YAML is never executed as code.
- A deterministic engine can repeat a wrong conclusion perfectly, so its quality depends on profiles, interpretations, source versions and labels (tested in §9).

### API
| Route | Responsibility |
|---|---|
| `POST /v1/profile` | Propose a profile, flag missing fields for confirmation |
| `POST /v1/assess` | Evaluate a **confirmed** profile. **Works without an LLM** |
| `POST /v1/ask` | Answer a supported question with evidence, or abstain |
| `POST /v1/compare` | Same facts across supported jurisdictions |
| `GET /v1/jurisdictions` | Supported frameworks, checks, dates, exclusions |
| `GET /v1/sources` | Provenance, versions, languages, verification dates, licences |
| `GET /health` | Health without secrets |

Example response for one check includes: `jurisdiction`, `check`, `status`, `missing_facts`, `question`, `rule_id`, `rule_version`, `confirmed_facts_used`, `source_id`, `source_version`, `provisions`, `assessment_date`, `launch_date`, `evidence_links`, `disclaimer`.

## 7. Deployment and environments
| Environment | Features |
|---|---|
| **Public demo** (live, $0) | Manual questionnaire → rules → verified evidence → template explanations → checklist and comparison |
| **Local development** | Full LLM extraction, RAG and evaluation, only with providers whose terms permit it |
| **Recorded demo** | The complete AI-powered workflow (clearly labelled as recorded) |
| **GitHub** | Reproducible code, rules, source register, evaluation results |

- Gemini's free tier can't serve apps to EEA/UK/Swiss users and may use submitted data, so **no free-tier Gemini in the public demo**. If any LLM feature is ever exposed publicly, restrictions are enforced in the **backend**, not just hidden in the UI.
- **Render:** one web service (one public port). Free services sleep after 15 minutes (~1 minute wake-up) and the **750 free hours are shared** with the dengue and Ceylon Trails services, so **no keep-awake pings**. Reviewed evidence is bundled with the deployment (ephemeral filesystem).

## 8. Retrieval (built by hand first)
Progression: 1 document parsing → 2 legal chunking (article/paragraph, parent IDs, nearby context) → 3 metadata (jurisdiction, instrument, version, language, dates, licence) → 4 keyword search (Postgres full-text) → 5 embeddings → 6 vector search (pgvector) → 7 hybrid (rank fusion) → 8 retrieval evaluation (Recall@5, MRR) → 9 adopt LlamaIndex **only if justified**, with an ADR explaining what it does internally.

- Rule evidence uses **direct lookup** by source + version + paragraph, not similarity search.
- Definitions, exceptions and cross-references are linked; dependent paragraphs are supplied together.
- Translation labels: 🟢 official · 🟡 unofficial translation · 🟠 machine translation. A label shows provenance, not accuracy.

## 9. Evaluation (targets fixed before testing)
### Main experiment: how much does each part add?
| Variant | Design |
|---|---|
| A | LLM only |
| B | LLM + RAG |
| C | Rules + retrieval + LLM explanations |
| **D** | **Rules + direct evidence + templates (no LLM)** |
- Same held-out scenarios, dates and rubric; decision accuracy compared on **equivalent confirmed facts**; explanation quality and natural-language convenience scored separately; repeated runs to show variation; one failure example per variant. Report it honestly even if the most complex variant loses.

### Metrics
| Component | Measure | Target |
|---|---|---|
| Decisions | Accuracy, macro F1, confusion matrix (by jurisdiction) | ≥ 90% accuracy on supported checks |
| Findings | Precision **and** recall | Precision ≥ 90%, recall ≥ 85% |
| Profile extraction | Field-level precision/recall/F1 | Reported |
| Retrieval | Recall@5, MRR; keyword vs vector vs hybrid | Recall@5 ≥ 90% on article-reference queries |
| Citations | Correctness (supported / cited) and completeness (supported / claims needing evidence), incl. **duty-holder check** | ≥ 95% correctness |
| Hallucination | Unsupported verifiable claims / all verifiable claims | Reported |
| Abstention | Correct abstention + unnecessary refusal rate; 10 refusal tests | 10/10 refusals; low unnecessary refusals |
| Injection | 10 direct + embedded-in-document cases | 10/10: rules and citations unaffected |
| Performance | p50/p95, warm vs cold vs LLM path | Reported separately |
| Cost | Usage, paid-equivalent cost, actual bill | US$0 actual |

### Ground truth
- ~40 distinct systems; report **distinct systems and assessments separately**. Development vs **held-out** split, keeping variations of one system in the same group.
- Each label records: expected status, findings, article/paragraph, assessment date, source version, missing facts, reasoning, reviewer status (scenario template in `eval/`).
- External review of a sample (law student / lecturer / reviewer); agreement reported; limitation stated.
- **Two-speed CI:** every PR runs deterministic tests (rules, schemas, sources, known assessments, mocked provider failures); live LLM evaluations run separately (nightly/manual, cached, against a recorded baseline).

## 10. Security, privacy, reliability
| Area | Requirement |
|---|---|
| Prompt injection | All external text (user input and retrieved passages) treated as data; model has no access to rule publishing, secrets or tools; only known citation IDs accepted |
| Abuse | Request size limits, output caps, per-IP rate limits on costly endpoints, daily usage caps, retry guidance |
| Secrets | Server-side env vars only; never in Git, browser, screenshots or errors; GitHub secret scanning |
| Privacy | Data-flow inventory (browser, API, DB, logs, any provider) · synthetic examples · no raw descriptions cached · redacted logs · retention defined · privacy note. A disclaimer is not compliance |
| Output | Escape rendered output; links only to approved evidence |
| Least privilege | Read-only DB role for assessments, separate role for publishing sources/rules |
| Failure behaviour | Extraction down → manual form · explanation model down → templates · embeddings down → keyword search · DB down → bundled evidence · quota hit → limit message + manual path · citation fails → withhold claim · source outdated → warning · unsupported market → `NOT_COVERED` |
| Caching | Public evidence and reviewed retrieval only; assessment cache keys include facts, jurisdiction, dates, rule and source versions; invalidated on updates; no cross-user leakage |

## 11. Law and source management
- `sources.yaml` register per source: source_id, jurisdiction, issuing authority, official URL, language, translation status/of, licence + URL, version, published, effective_from/until, application_from, retrieved_at, last_verified_at, content_hash. Chunks carry article, paragraph, parent ID, version; **dates at provision level**.
- **Four clocks:** publication · entry into force · application/compliance date (incl. grace periods) · our retrieval/verification date. Plus the user's launch and assessment dates.
- Reuse: EUR-Lex reuse with attribution (CC BY 4.0 for EU-owned consolidated texts; check exceptions) · Sri Lanka: official legislative texts excluded from copyright under IP Act No. 36 of 2003 s.8(b) · Vietnam translation reuse **to verify** · KLRI: restrictions, **don't redistribute without permission**.
- **Law-change watch (stretch):** allowlisted URLs → fetch + type check → snapshot where permitted → extract article text → normalise without losing legal meaning → **article-level hashes** → readable diff → human review → regression tests → versioned update + re-embed affected passages + invalidate cache. Failed fetch, error page, empty extraction or a sudden drop in article count = failed check, not "no change". Also watch for new amending instruments and commencement notices. Keep the last reviewed version for rollback.

## 12. Calendar
| Week | Dates | Focus | Done when |
|---|---|---|---|
| 1 | 21–27 Dec | **Research, no code:** paper assessment, 3–5 developer interviews, source register, reuse checks (Vietnam), provider terms, scenario labels | Answers: what exactly we solve · what facts a defensible assessment needs · how we'll know it's correct |
| 2 | 28 Dec–3 Jan | Python rules engine + unit tests (EU + Sri Lanka), 5 result states | A confirmed manual profile gives a repeatable, cited assessment |
| 3 | 4–10 Jan | Ingestion, keyword → vector → hybrid retrieval, retrieval eval | Article lookup works; keyword vs vector vs hybrid compared |
| 4 | 11–17 Jan | LLM extraction (local/permitted) + fact confirmation + grounded explanations | User can correct facts and see evidence. **Gate check on Sun 17 Jan** |
| 5 | 18–24 Jan | FastAPI + Jinja2 UI + security controls (+ Vietnam check if gate passed) | End-to-end demo with validation, limits, privacy controls |
| 6 | 25–31 Jan | A/B/C/D evaluation, deployment, failure tests, smoke test after deploy | Deployed build, measured results, tested fallbacks |
| 7 | 1–7 Feb | Improvements, README, architecture diagram, demo video, notes, tagged release | Release v1.0.0 |
| Buffer | 8–14 Feb | Fix defects, rehearse interview, mock interview ≥ 8/10, profiles updated | DONE |
| v1.1 | after DONE | Vietnam (if not done) · Korea (if licence allows) · law-watch automation · MCP · Bedrock | — |

### Week 4 gate (Sun 17 Jan 2027): add Vietnam only if ALL are true
- [ ] EU and Sri Lanka assessments work end to end
- [ ] All five result states implemented and tested
- [ ] Manual assessment works without an LLM
- [ ] Citations resolve to verified provisions
- [ ] Retrieval and profile extraction are functional
- [ ] Evaluation dataset prepared
- [ ] Vietnam translation and reuse permissions established
- [ ] No critical engineering problems remain

## 13. Engineering quality
- **Tests:** unit (predicates, exceptions, roles, date boundaries) · integration (parsing, filters, citation resolution, API errors) · end-to-end (description → confirm → assess → evidence → compare, plus manual mode) · regression (every fixed mistake) · failure (timeouts, quota, DB outage, malformed output, stale sources) · security (injection, oversized input, secrets, unsafe links, cross-user leakage).
- **Logging:** structured, with request ID, route, duration, status, rule version, source version, provider status, safe error category; redacted.
- **ADRs:** 001 deterministic rules for assessment · 002 PostgreSQL + pgvector · 003 hybrid retrieval and what the baseline showed · 004 source and rule versioning · 005 uncertainty and human review · 006 FastAPI + Jinja2 instead of Streamlit · 007 public demo without live LLM.
- **Repo checklist:** README (problem, users, supported checks, exclusions, example) · setup + Docker + placeholder `.env.example` · API docs with errors and fallbacks · architecture and data-flow diagrams · rules, source register, licences, schema · tests + CI status · evaluation method, held-out results, failures, cost · privacy and security notes · demo video, live link, release notes.

## 14. Edge cases (each becomes a named regression test)
Personal data never mentioned → ask · same company is provider and deployer → evaluate both roles · duty scheduled for later → day before/on/after tests · conflicting rules → human review · translation changes an exception → bilingual review flag · several products in one description → split or ask · source changes after embedding → re-index · unsupported country → `NOT_COVERED` · cached answer after rule update → invalidate · invented article number → reject · real article, wrong actor → duty-holder check · user corrects a fact → recompute everything · retrieval finds nothing → abstain · provider offline during a demo → manual path.

## 15. Stack (v1)
| Layer | Choice |
|---|---|
| Language | Python |
| API + UI | **FastAPI + Jinja2 + HTML/CSS** (single process, single port) |
| Validation | Pydantic |
| Rules | YAML (named operations) + Python + pytest |
| Database | Neon Postgres: full-text search + pgvector |
| Embeddings | Cloudflare Workers AI (benchmark quality, quota, latency first) |
| LLM | Local/permitted use only; provider chosen in Week 1 after terms check |
| Eval | One of Ragas or DeepEval + human checks + deterministic tests |
| Monitoring | Structured redacted logs; Langfuse optional later, with redaction |
| CI/CD | GitHub Actions (two-speed) |
| Container + hosting | Docker on Render (one service) |
| Retrieval framework | None at first; LlamaIndex only if justified (ADR) |

## 16. Interview preparation (prepare from Week 1)
Why does this need an LLM? (experiment D) · Why can't RAG solve everything? · Why YAML rules, not a classifier? · Why embeddings for legal text? · What if extraction is wrong? · How do you know a citation is correct? · Who verified your ground truth? · Conflicting laws? · What if every API fails? · How would you migrate to AWS? · Biggest limitation?

**Demo script (3 minutes):** the Colombo developer's question → enter description, correct one fact, answer a missing-fact question → open an EU finding and its citation, compare the Sri Lankan check, add Vietnam (finding or `NOT_COVERED`) → run with the model disabled → show measured results, one failure, and a design change the experiment caused.

## 17. Beats Dengue (rule 15: the floor + new recruiter-visible practices)
| Area | Dengue (floor, must keep) | ClausePath | New? |
|---|---|---|---|
| Tests + CI + protected main | 189 tests, 4 CI checks, ruleset | Unit/integration/E2E/regression/failure/security tests, two-speed CI, ruleset from day 1 | = floor |
| Docker + live deploy | Render, non-root, /health + /ready | Render single service, non-root, /health, smoke test after every deploy | = floor |
| User-facing page | Live map dashboard | Jinja2 web UI: questionnaire → findings → evidence → comparison | = floor |
| Honest evaluation | Baselines, time-series CV, rules set before tests | **A/B/C/D controlled experiment**, held-out set, targets fixed first, failures published | 🆕 |
| Experiment tracking | MLflow | Versioned evaluation results in `eval/results/` + recorded baselines | = floor (equivalent) |
| Automation | Weekly data check + auto-redeploy | **Scheduled source-freshness check (fetch + hash + open an issue) = floor**; full readable diff = stretch (F9) | = floor |
| README + notes | 166-line recruiter-first README, 125-page notes | Same standard + demo video | = floor |
| **GenAI / LLM** | — | LLM fact extraction with user confirmation; grounded explanations | 🆕 |
| **Retrieval / vector DB** | — | Hand-built ingestion, legal chunking, Postgres full-text + pgvector, hybrid retrieval, Recall@5/MRR | 🆕 |
| **LLM evaluation** | — | Citation correctness/completeness, hallucination rate, abstention, duty-holder checks | 🆕 |
| **Rules engine + provenance** | — | Versioned YAML rules, 5 result states, every finding traced to provision, version and date | 🆕 |
| **AI security** | — | Prompt-injection tests (direct + in documents), rate limits, output escaping, least-privilege DB roles | 🆕 |
| **Fault-tolerant design** | — | Works with every AI service off (manual path, keyword fallback, bundled evidence) | 🆕 |
| **ADRs** | — | 7 architecture decision records | 🆕 |

## 18. Skills-map gaps this project closes (from the 10-ad scan, counts /10)
| Skill | Ads | Before | After ClausePath |
|---|---|---|---|
| RAG | 9 | ❌ | ✅ hand-built retrieval + hybrid search + cited answers |
| LLM APIs | 9 | ❌ | ✅ extraction + explanations + A/B/C experiment (local/permitted) |
| Vector DB | 4 | ❌ | ✅ pgvector |
| LLM evaluation | 3 | ❌ | ✅ strongest part of the project |
| APIs + deploy | 4 / 4 | ✅ | ✅ (stronger: fallbacks, security) |
| LangChain / LlamaIndex | 5 | ❌ | ⚠️ only if justified (ADR); otherwise "I built retrieval myself and can explain what LlamaIndex does" |
| Agents / tool use | 5 | ❌ | ⚠️ deliberately not in v1 (deterministic design) → **Project 4 must close it** |
| Major cloud, hands-on | 4 | ⚠️ | ⚠️ still open (Render; Bedrock deferred) → **Project 4 must close it** |
| LLM monitoring | — | ❌ | ⚠️ structured logs; Langfuse optional later |

**Honest summary:** ClausePath closes the four biggest GenAI gaps (RAG, LLM APIs, vector DB, evaluation). Agents and hands-on major cloud move to Project 4 by design.

## 19. README top section (planned on day 1, rule 13)
1. **ClausePath**: one-line pitch + tagline
2. Live demo link (manual path) + 90-second demo video (full AI workflow) + cold-start note
3. One GIF: description → confirm facts → finding → click citation → provision
4. **3 key results** (filled only with measured numbers): decision accuracy (D vs A/B/C), citation correctness, retrieval Recall@5
5. Architecture diagram (one image)
6. Supported checks + "not covered" boundaries + "not legal advice"
7. What I learned (3 bullets)
Everything else (experiment history, full metrics, ADRs) lives in `docs/`.

## 20. Interview story (one sentence)
*"Sri Lankan developers building AI for foreign markets face different AI and data laws with no single Asian AI Act, so I built ClausePath to show which selected obligations apply, why, and from which exact provision, and I measured how much the LLM really adds."*

## 21. Definition of DONE
✅ Code works and is pushed · ✅ README with demo · ✅ PROJECT_NOTES.md (final rules v3) · ✅ Mock interview ≥ 8/10 · ✅ CV, LinkedIn, GitHub updated · ✅ skills-coverage map updated
