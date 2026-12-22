"""Fact catalogue: the list of questions a profile is allowed to answer.

The catalogue lives in rules/facts.yaml. Loading it checks its shape, and
`check_profile` stops a typo such as `is_ai_sytem` from silently becoming
"unknown" inside the rules engine.
"""

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.config import PROJECT_ROOT
from src.rules.models import FACT_ID, Profile

FACTS_PATH = PROJECT_ROOT / "rules" / "facts.yaml"
JURISDICTIONS = {"EU", "LK"}


class Fact(BaseModel):
    """One question the user can answer with yes, no or unknown."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=FACT_ID)
    question: str = Field(min_length=1)
    help: str | None = None
    jurisdictions: list[str] = Field(min_length=1)
    feeds: str = Field(min_length=1)

    @model_validator(mode="after")
    def known_jurisdictions(self) -> "Fact":
        unknown = set(self.jurisdictions) - JURISDICTIONS
        if unknown:
            raise ValueError(f"{self.id}: unknown jurisdictions {sorted(unknown)}")
        return self


class FactCatalogue(BaseModel):
    """All facts, with a version so findings can say which catalogue they used."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str
    facts: list[Fact] = Field(min_length=1)

    @model_validator(mode="after")
    def ids_are_unique(self) -> "FactCatalogue":
        ids = [f.id for f in self.facts]
        duplicates = sorted({i for i in ids if ids.count(i) > 1})
        if duplicates:
            raise ValueError(f"duplicate fact IDs: {duplicates}")
        return self

    @property
    def ids(self) -> set[str]:
        return {f.id for f in self.facts}


class UnknownFactError(ValueError):
    """A profile used a fact ID that is not in the catalogue."""


def load_facts(path: Path = FACTS_PATH) -> FactCatalogue:
    """Read and validate the fact catalogue. YAML is parsed with safe_load (no code runs)."""
    with open(path, encoding="utf-8") as f:
        return FactCatalogue.model_validate(yaml.safe_load(f))


def check_profile(profile: Profile, catalogue: FactCatalogue) -> None:
    """Raise UnknownFactError if the profile answers a question the catalogue doesn't have."""
    unknown = sorted(set(profile.facts) - catalogue.ids)
    if unknown:
        raise UnknownFactError(f"unknown fact IDs: {unknown}")
