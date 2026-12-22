"""ClausePath API: health checks, the questionnaire and assessment endpoints, and the web form."""

import logging
from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

from src.config import load_config
from src.log import setup_logging
from src.rules.catalogue import Fact, UnknownFactError
from src.rules.models import Answer
from src.service import AssessResponse, knowledge, run_assessment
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
    try:
        return run_assessment(request.facts, request.assessment_date)
    except UnknownFactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
