"""The legal-text corpus at run time: look up the exact passage behind a finding.

The corpus never decides a result. Rules decide; a passage only shows the law they rely on.
It is built by scripts/build_corpus.py and read here as plain JSON, so no PDF library is needed.
"""

import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from src.config import PROJECT_ROOT
from src.rules.engine import RuleSet
from src.rules.sources import SourceRegister

CORPUS_DIR = PROJECT_ROOT / "corpus"


class Passage(BaseModel):
    """One article paragraph or section, word for word, with where to check it."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    id: str
    source_id: str
    ref: str
    title: str = Field(min_length=1)
    text: str = Field(min_length=1)
    page: int = Field(ge=1)
    url: str
    amended_by: tuple[str, ...] = ()


def load_corpus(corpus_dir: Path = CORPUS_DIR) -> dict[str, Passage]:
    """Read every passage. Each one links to its page in the official PDF."""
    manifest = json.loads((corpus_dir / "manifest.json").read_text(encoding="utf-8"))
    urls = {s["id"]: s["url"] for s in manifest["sources"]}
    passages: dict[str, Passage] = {}
    with open(corpus_dir / "chunks.jsonl", encoding="utf-8") as f:
        for line in f:
            chunk = json.loads(line)
            url = f"{urls[chunk['source_id']]}#page={chunk['page']}"
            passage = Passage(**chunk, url=url)
            if passage.id in passages:
                raise ValueError(f"duplicate passage {passage.id}")
            passages[passage.id] = passage
    if len(passages) != manifest["total_chunks"]:
        raise ValueError("corpus does not match its manifest")
    return passages


def check_evidence(
    rulesets: list[RuleSet], corpus: dict[str, Passage], sources: SourceRegister
) -> None:
    """Fail at start-up if a rule cites a missing, foreign or outdated passage."""
    known_sources = sources.by_id()
    for ruleset in rulesets:
        for rule in ruleset.rules:
            if not rule.evidence:
                raise ValueError(f"{rule.id}: no evidence passage")
            for passage_id in rule.evidence:
                passage = corpus.get(passage_id)
                if passage is None:
                    raise ValueError(f"{rule.id}: passage {passage_id!r} not in the corpus")
                source = known_sources.get(passage.source_id)
                if source is None or source.jurisdiction != ruleset.jurisdiction:
                    raise ValueError(f"{rule.id}: {passage_id} is from another jurisdiction")
                # An amended section must never be shown without the text that changed it.
                hidden = [a for a in passage.amended_by if a not in rule.evidence]
                if hidden:
                    raise ValueError(f"{rule.id}: {passage_id} was amended; also cite {hidden}")
