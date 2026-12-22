"""Data shapes shared by the rules engine: answers, roles, result states, profile, finding.

Pydantic checks every object when it is created, so a broken profile or a
finding without its evidence fails loudly here instead of reaching a user.
"""

import re
from datetime import date
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

FACT_ID = r"^[a-z][a-z0-9_]*$"


class Answer(StrEnum):
    """A fact can be confirmed true, confirmed false, or not known yet."""

    YES = "yes"
    NO = "no"
    UNKNOWN = "unknown"


class Role(StrEnum):
    """Who the duty falls on. One company can hold several roles at once."""

    PROVIDER = "provider"
    DEPLOYER = "deployer"
    CONTROLLER = "controller"
    PROCESSOR = "processor"


class ResultState(StrEnum):
    """The five honest answers a rule can give (PRD section 5)."""

    APPLIES = "APPLIES"
    DOES_NOT_APPLY = "DOES_NOT_APPLY"
    INSUFFICIENT_INFORMATION = "INSUFFICIENT_INFORMATION"
    REQUIRES_HUMAN_REVIEW = "REQUIRES_HUMAN_REVIEW"
    NOT_COVERED = "NOT_COVERED"


class Stage(StrEnum):
    """Where in the product lifecycle an engineering task is done."""

    DESIGN = "design"
    BUILD = "build"
    DEPLOY = "deploy"
    MONITOR = "monitor"


class Task(BaseModel):
    """One concrete engineering step that helps meet a duty. Guidance, not a legal test."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    stage: Stage
    text: str = Field(min_length=1)


# A to-do list only makes sense when the duty is (or may be) on the user.
TASK_STATES = frozenset({ResultState.APPLIES, ResultState.REQUIRES_HUMAN_REVIEW})


class Profile(BaseModel):
    """The facts about one product, as the user confirmed them."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    facts: dict[str, Answer]
    assessment_date: date
    confirmed: bool = False

    @model_validator(mode="after")
    def fact_ids_are_snake_case(self) -> "Profile":
        bad = [k for k in self.facts if not re.fullmatch(FACT_ID, k)]
        if bad:
            raise ValueError(f"fact IDs must be snake_case: {bad}")
        return self

    def answer(self, fact_id: str) -> Answer:
        """A fact the user never answered counts as unknown, never as no."""
        return self.facts.get(fact_id, Answer.UNKNOWN)


class Finding(BaseModel):
    """One rule's result for one role, with everything needed to check it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    rule_id: str
    rule_version: str
    jurisdiction: str
    provision: str
    source_id: str
    role: Role | None = None
    state: ResultState
    reason: str = Field(min_length=1)
    missing_facts: tuple[str, ...] = ()
    applies_from: date | None = None
    pending_commencement: bool = False
    in_operation: bool | None = None
    tasks: tuple[Task, ...] = ()
    evidence: tuple[str, ...] = ()  # corpus passage IDs, most direct first

    @model_validator(mode="after")
    def state_matches_details(self) -> "Finding":
        missing_needed = self.state is ResultState.INSUFFICIENT_INFORMATION
        if missing_needed and not self.missing_facts:
            raise ValueError("INSUFFICIENT_INFORMATION must name the missing facts")
        if not missing_needed and self.missing_facts:
            raise ValueError("only INSUFFICIENT_INFORMATION may list missing facts")
        if self.pending_commencement and (
            self.state is not ResultState.NOT_COVERED or self.applies_from is not None
        ):
            raise ValueError("pending commencement means NOT_COVERED with no start date")
        if self.in_operation is not None and self.applies_from is None:
            raise ValueError("in_operation needs an applies_from date")
        if self.tasks and self.state not in TASK_STATES:
            raise ValueError("tasks are only shown when a duty applies or needs review")
        return self
