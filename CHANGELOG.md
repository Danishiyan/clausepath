# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]
### Added
- "Search the law" web page (`/search`): results with the full text, amendments and links to the official PDF. Questions are sent with POST, so they are not in links or the access log, and they are not saved.
- Search by meaning in `POST /v1/search` (default), with a small embedding model that runs inside the app. On 30 unseen questions it finds a right passage in the top five for 53%, against 30% for keywords. `method: "keyword"` keeps BM25.
- `POST /v1/search`: keyword search over the law texts with BM25 written from scratch, and an evaluation on 40 labelled questions (`evaluation/`, `scripts/evaluate_search.py`).
- The exact law under every finding: `evidence` and `passages` in `POST /v1/assess`, and "Show the law" on the web result page, with links to the page in the official PDF. Start-up fails if a rule cites a missing passage or an amended section without its amendment.
- Rules engine with five result states, per-role findings and timing (in operation / pending commencement).
- Fact catalogue (questionnaire), source register and first EU AI Act and Sri Lanka PDPA rules.
- `GET /v1/facts` and `POST /v1/assess` (confirmed answers only).
- Engineering tasks by lifecycle stage on every duty, returned only when a duty applies or needs review.
- Web form for non-developers (`/` and `/check`): yes / no / not sure questions, findings with tasks and sources, one-law and side-by-side views, shareable result links, no text boxes and no JavaScript. Same service code as `POST /v1/assess`.
- Legal-text corpus (`corpus/`): 714 passages from the EU AI Act and Sri Lanka PDPA + 2025 amendment, built from hash-pinned official PDFs by `scripts/build_corpus.py`, with amendment links and reuse notes.
- Help text with real examples (LLM APIs, cloud hosts) for the questions most often misread.
- Project skeleton: config, logging, API with /health, /ready and /version, tests, CI, Docker.

### Fixed
- Corpus: section headings and footnote numbers at the end of 28 AI Act passages were removed.
- Corpus: the last word of two AI Act article titles was stored as a separate passage (716 → 714 passages).
- PDPA s.26 rule (version 2) now follows the section as replaced by Act No. 22 of 2025.
- Corpus text: words split by the PDF layout, margin notes inside sentences and the printer's imprint.
- PDPA source URL now points to the Data Protection Authority copy (the old link returns 404).
- Docker image now includes `rules/`; project name in config.
