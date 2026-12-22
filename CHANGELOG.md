# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]
### Added
- Rules engine with five result states, per-role findings and timing (in operation / pending commencement).
- Fact catalogue (questionnaire), source register and first EU AI Act and Sri Lanka PDPA rules.
- `GET /v1/facts` and `POST /v1/assess` (confirmed answers only).
- Engineering tasks by lifecycle stage on every duty, returned only when a duty applies or needs review.
- Web form for non-developers (`/` and `/check`): yes / no / not sure questions, findings with tasks and sources, one-law and side-by-side views, shareable result links, no text boxes and no JavaScript. Same service code as `POST /v1/assess`.
- Legal-text corpus (`corpus/`): 716 passages from the EU AI Act and Sri Lanka PDPA + 2025 amendment, built reproducibly from pinned official PDFs by `scripts/build_corpus.py`, with amendment links and reuse notes.
- Help text with real examples (LLM APIs, cloud hosts) for the questions most often misread.
- Project skeleton: config, logging, API with /health, /ready and /version, tests, CI, Docker.

### Fixed
- PDPA source URL now points to the Data Protection Authority copy (the old link returns 404).
- Docker image now includes `rules/`; project name in config.
