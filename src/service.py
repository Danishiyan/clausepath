"""Assessment service shared by the JSON API and the web form.

Both doors call `run_assessment`, so a result in the browser is always the same
as the result from `POST /v1/assess` for the same answers.
"""

from datetime import date
from functools import lru_cache

from pydantic import BaseModel

from src.rules.catalogue import FactCatalogue, load_facts
from src.rules.engine import RuleSet, assess, load_all_rules
from src.rules.models import Answer, Finding, Profile
from src.rules.sources import SourceRegister, load_sources

DISCLAIMER = (
    "ClausePath gives structured information, not legal advice. It covers selected "
    "provisions of the EU AI Act and Sri Lanka's PDPA; check results with a qualified person."
)


@lru_cache
def knowledge() -> tuple[FactCatalogue, SourceRegister, list[RuleSet]]:
    """Load and cross-check the fact catalogue, source register and rules once."""
    catalogue, sources = load_facts(), load_sources()
    return catalogue, sources, load_all_rules(catalogue, sources)


class Versions(BaseModel):
    catalogue: str
    sources: str
    rules: dict[str, str]


class AssessResponse(BaseModel):
    assessment_date: date
    findings: list[Finding]
    versions: Versions
    disclaimer: str


def run_assessment(facts: dict[str, Answer], assessment_date: date | None = None) -> AssessResponse:
    """Assess confirmed answers. Raises UnknownFactError for a fact ID not in the catalogue."""
    catalogue, sources, rulesets = knowledge()
    profile = Profile(
        facts=facts,
        assessment_date=assessment_date or date.today(),
        confirmed=True,
    )
    findings = assess(profile, rulesets, catalogue)
    return AssessResponse(
        assessment_date=profile.assessment_date,
        findings=findings,
        versions=Versions(
            catalogue=catalogue.version,
            sources=sources.version,
            rules={rs.jurisdiction: rs.version for rs in rulesets},
        ),
        disclaimer=DISCLAIMER,
    )
