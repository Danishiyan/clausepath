"""Minimal API: liveness, readiness and version. Add the project's endpoints here."""

import logging

from fastapi import FastAPI, HTTPException

from src.config import load_config
from src.log import setup_logging

setup_logging()
logger = logging.getLogger(__name__)
CONFIG = load_config()

app = FastAPI(title=CONFIG["project"]["name"], version=CONFIG["project"]["version"])


def check_ready() -> list[str]:
    """Return a list of problems that stop the service from serving (empty = ready).

    Replace this with real checks: model files load, data is present, settings are valid.
    """
    problems = []
    if not CONFIG["paths"]["models"].exists():
        problems.append("models folder is missing")
    return problems


@app.get("/health")
def health() -> dict:
    """Liveness: the process is running."""
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict:
    """Readiness: everything the service needs is loaded; 503 if not."""
    problems = check_ready()
    if problems:
        logger.warning("Not ready: %s", problems)
        raise HTTPException(status_code=503, detail=problems)
    return {"status": "ready"}


@app.get("/version")
def version() -> dict:
    """The running version, so a deploy can be checked against the release."""
    return {"name": CONFIG["project"]["name"], "version": CONFIG["project"]["version"]}
