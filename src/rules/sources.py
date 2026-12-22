"""Source register: the official documents that rules are allowed to cite."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

from src.config import PROJECT_ROOT

SOURCES_PATH = PROJECT_ROOT / "rules" / "sources.yaml"
DECIDING_TYPES = {"law"}


class Source(BaseModel):
    """One official document, with where to find it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z]+(-[a-z0-9]+)+$")
    type: Literal["law", "amending", "commencement", "guidance"]
    title: str = Field(min_length=1)
    authority: str = Field(min_length=1)
    url: HttpUrl
    jurisdiction: Literal["EU", "LK"]


class SourceRegister(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str
    sources: list[Source] = Field(min_length=1)

    def by_id(self) -> dict[str, Source]:
        return {s.id: s for s in self.sources}


def load_sources(path: Path = SOURCES_PATH) -> SourceRegister:
    with open(path, encoding="utf-8") as f:
        register = SourceRegister.model_validate(yaml.safe_load(f))
    ids = [s.id for s in register.sources]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate source IDs")
    return register
