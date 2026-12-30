# ClausePath

[![CI](https://github.com/Danishiyan/clausepath/actions/workflows/ci.yml/badge.svg)](https://github.com/Danishiyan/clausepath/actions/workflows/ci.yml)
[![Live demo](https://img.shields.io/badge/live%20demo-clausepath.onrender.com-46E3B7)](https://clausepath.onrender.com/)

**Cross-jurisdiction AI and data-protection checks for developers launching AI products abroad, starting with Sri Lankan teams serving EU customers.**

Describe your AI product once. ClausePath checks it against the **EU AI Act** and **Sri Lanka's Personal Data Protection Act (PDPA)** and returns findings you can verify: each one names the rule, the role it applies to, the provision, the exact text of the law, the official source and the date it applies from. When the facts are not enough, it says so and asks for the missing ones instead of guessing.

![ClausePath result page showing EU AI Act and Sri Lanka PDPA findings side by side, each with its provision, start date and engineering tasks](docs/images/result-side-by-side.png)

*Example result: a Colombo support chatbot for customers in the EU, checked against both laws on 30 Dec 2026.*

> **Status:** in development, and **live at [clausepath.onrender.com](https://clausepath.onrender.com/)**: answer the questions in your browser (or [see an example result](https://clausepath.onrender.com/check?is_ai_system=yes&offered_under_own_name=yes&used_under_own_authority=yes&established_in_eu=no&placed_on_eu_market=yes&output_used_in_eu=yes&interacts_directly_with_people=yes&ai_obvious_to_user=no&authorised_for_criminal_law=no&generates_synthetic_content=yes&emotion_or_biometric_categorisation=no&risk_signal=no&staff_operate_system=yes&processes_personal_data=yes&processing_in_sri_lanka=yes&domiciled_in_sri_lanka=yes&incorporated_in_sri_lanka=yes&offers_to_people_in_sri_lanka=no&monitors_people_in_sri_lanka=no&decides_purpose_and_means=yes&uses_processors=yes&data_leaves_sri_lanka=yes&confirm=yes)), or call the API documented at [/docs](https://clausepath.onrender.com/docs). See the [PRD](docs/PRD.md) for the full plan.
>
> The free server sleeps when idle, so the first request after a break can take about a minute.
>
> ClausePath gives structured information, not legal advice.

## Why

A small team in Colombo that builds an LLM chatbot for customers in Germany falls under two laws at once: the EU AI Act, because the chatbot's output is used in the EU, and Sri Lanka's PDPA, because the data is processed in Sri Lanka and sent to a foreign LLM API. Existing tools check the EU AI Act on its own. General-purpose chatbots answer legal questions fluently but without reliable citations. ClausePath is built for the overlap and is honest about what it does not cover.

## Five honest answers

Every rule returns exactly one of these. A missing answer is treated as **unknown**, never as **no**.

| State | Meaning |
|---|---|
| `APPLIES` | All conditions are met |
| `DOES_NOT_APPLY` | A confirmed fact rules it out (the failed condition is named) |
| `INSUFFICIENT_INFORMATION` | A required fact is unknown: the missing questions are listed |
| `REQUIRES_HUMAN_REVIEW` | A judgement or an unresolved point a person must check |
| `NOT_COVERED` | Outside what ClausePath assesses: no claim is made about the law |

Each finding also says whether the provision is **in operation** on the assessment date, or is **pending commencement** (part of the law but with no start date yet).

## What it checks today

| Jurisdiction | Provision | Result types |
|---|---|---|
| EU AI Act | Art. 50(1) tell people they are interacting with an AI · Art. 50(5) how and when · Art. 4 AI literacy (provider and deployer) | Full assessment |
| EU AI Act | Art. 50(2) output marking · Art. 50(3) emotion recognition | `NOT_COVERED` flag when relevant |
| EU AI Act | Art. 5 / Annex III risk signals | `REQUIRES_HUMAN_REVIEW`, never a risk tier |
| Sri Lanka PDPA | s.2 scope · Part I processing obligations · Part III controller and processor duties (from 1 Jan 2027) | Full assessment |
| Sri Lanka PDPA | s.26 personal data sent abroad (for example to a foreign LLM API) | `REQUIRES_HUMAN_REVIEW` |
| Sri Lanka PDPA | Part II rights · Part VII penalties | `NOT_COVERED`, pending commencement |

## How it works

```mermaid
flowchart LR
    Q[Questionnaire<br/>rules/facts.yaml] --> P[Confirmed profile<br/>yes / no / unknown]
    P --> E[Deterministic rules engine<br/>rules/eu.yaml · rules/lk.yaml]
    S[Source register<br/>rules/sources.yaml] --> E
    C[Legal-text corpus<br/>corpus/ · 714 passages] -->|shown as evidence,<br/>never decides| F
    E --> F[Findings<br/>state · role · provision · source · dates · tasks]
    F --> A[REST API /v1/assess]
    F --> W[Web form / and /check]
```

- **Rules are data, not code.** Each rule is a list of fact IDs in YAML (`requires`, `scope_any`, `exceptions`, `review_exceptions`), loaded with `yaml.safe_load`. Nothing in a rule file is executed.
- **Fixed evaluation order:** a confirmed "no" → a clear exception → missing basic facts → a judgement exception (human review) → result. The same profile always gives the same findings.
- **Checked at load time:** every fact a rule uses must exist in the questionnaire, every rule must cite an official **law** in the source register (guidance can explain a result but never decide it), and every question must be used by at least one rule.
- **From finding to work items:** when a duty applies or needs review, the finding lists engineering tasks by lifecycle stage (design → build → deploy → monitor), stored in the same rule file. Tasks are practical guidance; they never change a result.
- **The law behind every finding:** each rule names the passages it relies on, and the finding shows their exact text with a link to the page in the official PDF. The service refuses to start if a rule cites a missing passage, or an amended section without the text that amended it. How the texts are built and their reuse terms: [corpus/README.md](corpus/README.md).
- **Search the law:** `POST /v1/search` finds passages by meaning with a small embedding model ([src/semantic.py](src/semantic.py)), or by keyword with BM25 written from scratch ([src/search.py](src/search.py)). It helps a person find text and never decides a result. An amended section always comes with its amendments.
- **No LLM decides anything.** An optional LLM will later turn a plain-language description into proposed answers, which the user confirms before assessment.

## Example

```bash
curl -X POST http://localhost:8000/v1/assess \
  -H 'Content-Type: application/json' \
  -d '{"facts": {"is_ai_system": "yes", "offered_under_own_name": "yes",
                 "placed_on_eu_market": "yes", "interacts_directly_with_people": "yes",
                 "authorised_for_criminal_law": "no",
                 "processes_personal_data": "yes", "decides_purpose_and_means": "yes",
                 "domiciled_in_sri_lanka": "yes", "uses_processors": "yes",
                 "data_leaves_sri_lanka": "yes"},
       "confirmed": true, "assessment_date": "2026-12-22"}'
```

Result (summarised):

| Rule | State | In operation on 22 Dec 2026 |
|---|---|---|
| AI Act Art. 50(1) | `INSUFFICIENT_INFORMATION`: asks whether it is obvious the user is dealing with an AI | yes |
| PDPA Part I | `APPLIES` | no, from 1 Jan 2027 |
| PDPA s.26 | `REQUIRES_HUMAN_REVIEW` | no, from 1 Jan 2027 |
| PDPA Part II | `NOT_COVERED` | pending commencement |

Each `APPLIES` or `REQUIRES_HUMAN_REVIEW` finding also carries its tasks. For PDPA s.26 above:

```json
"tasks": [
  {"stage": "design", "text": "Draw a data-flow map showing which personal data fields leave Sri Lanka and to which country."},
  {"stage": "design", "text": "Write down which s.26 route you rely on (the Authority's instruments under s.26(2), or a named exception in s.26(3)) and why."},
  {"stage": "build",  "text": "Remove or mask personal data (names, phone numbers, ID numbers) before sending prompts to a foreign API where the feature allows it."},
  {"stage": "deploy", "text": "Record each provider's processing region and terms, and give them to the person reviewing s.26."}
]
```

Findings also list their `evidence` (passage IDs), and the response sends each passage once under `passages`. Shortened here:

```json
"evidence": ["lk-pdpa-amd-2025:s10", "lk-pdpa:s2"]

"passages": {
  "lk-pdpa-amd-2025:s10": {
    "ref": "s.10",
    "title": "Replacement of section 26 of the principal enactment",
    "text": "Section 26 of the principal enactment is hereby repealed and the following section is substituted therefor …",
    "page": 9
  }
}
```

## How good is the search?

70 questions in everyday words ("Can a user take back their consent?"), each labelled with the passages that answer it. The first 40 were used for development. The last 30 were written before the search by meaning existed, and it was scored on them once, after every choice was fixed.

| 30 unseen questions, 714 passages | hit@1 | hit@5 | MRR |
|---|---|---|---|
| Baseline: count matching words | 0.10 | 0.23 | 0.15 |
| Keyword search (BM25, written from scratch) | 0.10 | 0.30 | 0.19 |
| **Search by meaning (embeddings)** | **0.20** | **0.53** | **0.36** |

hit@5 is the share of questions with a right passage in the first five results. MRR averages 1/rank of the first right passage.

- **Why meaning helps:** people write "hackers"; the law writes "unauthorised third parties". Keywords can't connect the two, embeddings can.
- **What did not work:**
  - A hand-made dictionary of everyday to legal words raised BM25's hit@5 from 0.50 to 0.80 on 20 development questions and added nothing on 20 others. It was removed.
  - Combining BM25 with embeddings (reciprocal rank fusion) scored lower than embeddings alone on the 40 development questions (hit@5 0.75 against 0.80), so the app uses embeddings alone.
- **Read the numbers with care:** almost half of the unseen questions still have no right passage in the top five. On the 40 development questions the score was 0.80, so tuning scores were far too optimistic. The set is small, and the same author wrote the questions, the labels and the search.

How it runs: a 34 MB model ([bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5), MIT) works inside the app on the CPU, so questions are never sent to another service. Passage vectors are computed in advance. If the model is missing, the API falls back to keywords and says so in `method`.

Reproduce it with `python scripts/download_model.py`, then `python -m scripts.evaluate_search --split final --misses`.

## API

| Route | Purpose |
|---|---|
| `GET /` | Web form: the questionnaire as yes / no / not sure choices |
| `GET /check?…&confirm=yes` | Web result page, one law at a time or both side by side (`view=compare`); the answers are in the link, so a result can be shared |
| `GET /search` | Web page to search the law in everyday words |
| `GET /v1/facts` | The questionnaire |
| `POST /v1/assess` | Assess **confirmed** answers (unconfirmed answers and unknown questions are refused with 422) |
| `POST /v1/search` | Find passages of the law: `{"question": "...", "jurisdiction": "LK", "method": "meaning"}` (only the question is required; `method` can be `keyword`) |
| `GET /health` · `GET /ready` · `GET /version` | Liveness, readiness (rules loaded and consistent), version |

Interactive docs at `/docs` when the server is running.

## Run it locally

```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/download_model.py # embedding model for the search (34 MB, once)
python -m pytest                 # tests
uvicorn src.api:app --reload     # web form at http://localhost:8000, API docs at /docs
```

With Docker:

```bash
docker build -t clausepath .
docker run -p 8000:8000 clausepath
```

## Quality

- Tests for every result state, tasks shown only when a duty is on the user, both roles of one company, timing, every rule file, the source register and the law text behind each rule; CI runs lint, tests and a Docker smoke test on every pull request.
- `main` is protected: changes go through pull requests with passing checks.

## Limitations

- Covers selected provisions only (see the table above). No risk classification, no GDPR assessment.
- "Obvious that it is an AI" (Art. 50(1)) is a judgement, so a "yes" goes to human review.
- PDPA s.26: the current text is shown, but which transfer route fits is left to a person.
- The corpus holds articles and sections only, not the AI Act's recitals and annexes or the PDPA's schedules. PDPA sections keep their 2022 wording and are shown with the 2025 text that amended them.
- The search misses the right passage for many questions (see the scores above).
- Not legal advice.

## Documentation

- [Product requirements](docs/PRD.md)
- [Paper assessment of the main scenario](docs/research/paper-assessment.md)
- [Provision wording check](docs/research/wording-verification.md)
- [Source register](docs/research/source-register.md)

## Licence

See [LICENSE](LICENSE).
