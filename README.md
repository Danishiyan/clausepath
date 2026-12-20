# <Project name>

<One-line pitch: what it does, for whom.>

**Live demo:** <link> · **API docs:** <link>/docs
<!-- Free hosting? Add: "First load can take ~1 minute while the server wakes up." -->

<!-- Demo GIF or screenshot here -->

## Results
| What | Result |
|---|---|
| <headline metric> | <number vs baseline> |
| <second result> | |
| <honest limit> | |

## How it works
<!-- Architecture diagram (Mermaid or image) + 3–5 lines on the data flow. -->

## What I learned
- 
- 

## Run it locally
```bash
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install
python -m pytest
uvicorn src.api:app --reload
```

## Project structure
```
configs/   settings (YAML)
data/      downloaded data (not in Git)
docs/      PRD, rollback, model card, experiments
models/    trained models (not in Git)
src/       code
tests/     pytest tests
```

## Limitations and next steps
- 

## Licence
MIT
