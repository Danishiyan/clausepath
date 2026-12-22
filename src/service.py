"""Assessment service shared by the JSON API and the web form.

Both doors call `run_assessment`, so a result in the browser is always the same
as the result from `POST /v1/assess` for the same answers.
"""

from datetime import date
from functools import lru_cache
from typing import Literal, NamedTuple

from pydantic import BaseModel

from src.corpus import Passage, check_evidence, load_corpus
from src.rules.catalogue import FactCatalogue, load_facts
from src.rules.engine import RuleSet, assess, load_all_rules
from src.rules.models import Answer, Finding, Profile
from src.rules.sources import SourceRegister, load_sources
from src.search import SearchIndex
from src.semantic import Embedder, SemanticIndex, model_available

DISCLAIMER = (
    "ClausePath gives structured information, not legal advice. It covers selected "
    "provisions of the EU AI Act and Sri Lanka's PDPA; check results with a qualified person."
)


class Knowledge(NamedTuple):
    catalogue: FactCatalogue
    sources: SourceRegister
    rulesets: list[RuleSet]
    corpus: dict[str, Passage]


@lru_cache
def knowledge() -> Knowledge:
    """Load and cross-check the questions, source register, rules and legal texts once."""
    catalogue, sources = load_facts(), load_sources()
    rulesets, corpus = load_all_rules(catalogue, sources), load_corpus()
    check_evidence(rulesets, corpus, sources)
    return Knowledge(catalogue, sources, rulesets, corpus)


class Versions(BaseModel):
    catalogue: str
    sources: str
    rules: dict[str, str]


class AssessResponse(BaseModel):
    assessment_date: date
    findings: list[Finding]
    passages: dict[str, Passage]  # the law behind the findings; each passage is sent once
    versions: Versions
    disclaimer: str


def run_assessment(facts: dict[str, Answer], assessment_date: date | None = None) -> AssessResponse:
    """Assess confirmed answers. Raises UnknownFactError for a fact ID not in the catalogue."""
    catalogue, sources, rulesets, corpus = knowledge()
    profile = Profile(
        facts=facts,
        assessment_date=assessment_date or date.today(),
        confirmed=True,
    )
    findings = assess(profile, rulesets, catalogue)
    return AssessResponse(
        assessment_date=profile.assessment_date,
        findings=findings,
        passages={i: corpus[i] for f in findings for i in f.evidence},
        versions=Versions(
            catalogue=catalogue.version,
            sources=sources.version,
            rules={rs.jurisdiction: rs.version for rs in rulesets},
        ),
        disclaimer=DISCLAIMER,
    )


class LawResult(BaseModel):
    score: float
    passage: Passage
    amendments: list[Passage]  # the texts that changed this passage; read them together


QUESTION_LENGTH = (3, 200)  # characters, for the API and the web page
SearchMethod = Literal["meaning", "keyword"]


class SearchResponse(BaseModel):
    method: SearchMethod  # what was really used; scores of the two methods can't be compared
    results: list[LawResult]
    disclaimer: str


@lru_cache
def search_index() -> SearchIndex:
    return SearchIndex(knowledge().corpus)


@lru_cache
def semantic_index() -> SemanticIndex | None:
    """The meaning-based index, or None when the model has not been downloaded."""
    return SemanticIndex(knowledge().corpus, Embedder()) if model_available() else None


def search_law(
    question: str,
    jurisdiction: str | None = None,
    limit: int = 5,
    method: SearchMethod = "meaning",
) -> SearchResponse:
    """Find passages of the law. An amended section always comes with its amendments."""
    known = knowledge()
    source_ids = None
    if jurisdiction is not None:
        source_ids = {s.id for s in known.sources.sources if s.jurisdiction == jurisdiction}
    by_meaning = semantic_index() if method == "meaning" else None
    index = by_meaning or search_index()
    hits = index.search(question, limit, source_ids)
    return SearchResponse(
        method="meaning" if by_meaning else "keyword",
        results=[
            LawResult(
                score=h.score,
                passage=h.passage,
                amendments=[known.corpus[i] for i in h.passage.amended_by],
            )
            for h in hits
        ],
        disclaimer=DISCLAIMER,
    )
