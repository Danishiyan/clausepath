"""ClausePath API: health checks plus the questionnaire and assessment endpoints."""

import logging
from datetime import date
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from src.config import load_config
from src.log import setup_logging
from src.rules.catalogue import Fact, FactCatalogue, UnknownFactError, load_facts
from src.rules.engine import RuleSet, assess, load_all_rules
from src.rules.models import Answer, Finding, Profile
from src.rules.sources import SourceRegister, load_sources

setup_logging()
logger = logging.getLogger(__name__)
CONFIG = load_config()

DISCLAIMER = (
    "ClausePath gives structured information, not legal advice. It covers selected "
    "provisions of the EU AI Act and Sri Lanka's PDPA; check results with a qualified person."
)

app = FastAPI(title=CONFIG["project"]["name"], version=CONFIG["project"]["version"])


@lru_cache
def knowledge() -> tuple[FactCatalogue, SourceRegister, list[RuleSet]]:
    """Load and cross-check the fact catalogue, source register and rules once."""
    catalogue, sources = load_facts(), load_sources()
    return catalogue, sources, load_all_rules(catalogue, sources)


class AssessRequest(BaseModel):
    """Answers the user has reviewed. Unanswered facts count as unknown."""

    model_config = ConfigDict(extra="forbid")

    facts: dict[str, Answer]
    confirmed: bool
    assessment_date: date | None = None


class Versions(BaseModel):
    catalogue: str
    sources: str
    rules: dict[str, str]


class AssessResponse(BaseModel):
    assessment_date: date
    findings: list[Finding]
    versions: Versions
    disclaimer: str


def check_ready() -> list[str]:
    """Return a list of problems that stop the service from serving (empty = ready)."""
    try:
        knowledge()
    except Exception as exc:  # any load or validation error means "not ready"
        return [f"rules failed to load: {exc}"]
    return []


@app.get("/health")
def health() -> dict:
    """Liveness: the process is running."""
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict:
    """Readiness: rules, facts and sources are loaded and consistent; 503 if not."""
    problems = check_ready()
    if problems:
        logger.warning("Not ready: %s", problems)
        raise HTTPException(status_code=503, detail=problems)
    return {"status": "ready"}


@app.get("/version")
def version() -> dict:
    """The running version, so a deploy can be checked against the release."""
    return {"name": CONFIG["project"]["name"], "version": CONFIG["project"]["version"]}


@app.get("/v1/facts")
def facts() -> list[Fact]:
    """The questionnaire: every question the assessment can use."""
    return knowledge()[0].facts


@app.post("/v1/assess")
def assess_profile(request: AssessRequest) -> AssessResponse:
    """Evaluate confirmed answers against every supported rule. Works without an LLM."""
    if not request.confirmed:
        raise HTTPException(
            status_code=422, detail="Review and confirm your answers before assessment."
        )
    catalogue, sources, rulesets = knowledge()
    profile = Profile(
        facts=request.facts,
        assessment_date=request.assessment_date or date.today(),
        confirmed=True,
    )
    try:
        findings = assess(profile, rulesets, catalogue)
    except UnknownFactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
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
