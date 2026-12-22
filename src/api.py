"""ClausePath API: health checks, the questionnaire and assessment endpoints, and the web form."""

import logging
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from src.config import load_config
from src.log import setup_logging
from src.rules.catalogue import Fact, UnknownFactError
from src.rules.models import Answer
from src.service import (
    QUESTION_LENGTH,
    AssessResponse,
    SearchMethod,
    SearchResponse,
    knowledge,
    run_assessment,
    search_law,
    semantic_index,
)
from src.web import router as web_router

setup_logging()
logger = logging.getLogger(__name__)
CONFIG = load_config()

app = FastAPI(title=CONFIG["project"]["name"], version=CONFIG["project"]["version"])
app.include_router(web_router)


class AssessRequest(BaseModel):
    """Answers the user has reviewed. Unanswered facts count as unknown."""

    model_config = ConfigDict(extra="forbid")

    facts: dict[str, Answer]
    confirmed: bool
    assessment_date: date | None = None


class SearchRequest(BaseModel):
    """A question about the law. Please don't include personal data."""

    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=QUESTION_LENGTH[0], max_length=QUESTION_LENGTH[1])
    jurisdiction: Literal["EU", "LK"] | None = None
    limit: int = Field(default=5, ge=1, le=10)
    method: SearchMethod = "meaning"


def check_ready() -> list[str]:
    """Return a list of problems that stop the service from serving (empty = ready)."""
    try:
        knowledge()
        semantic_index()  # also loads the model, so the first search is not slow
    except Exception as exc:  # any load or validation error means "not ready"
        return [f"rules or search failed to load: {exc}"]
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
    try:
        return run_assessment(request.facts, request.assessment_date)
    except UnknownFactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/search")
def search(request: SearchRequest) -> SearchResponse:
    """Find passages of the law. The question stays on this server and out of its access log."""
    return search_law(request.question, request.jurisdiction, request.limit, request.method)
