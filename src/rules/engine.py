"""Deterministic rules engine: a confirmed profile in, one finding per rule out.

Rules are YAML data made of named lists of fact IDs. The engine reads them
in a fixed order, so the same profile always gives the same findings.
"""

from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from src.config import PROJECT_ROOT
from src.rules.catalogue import FactCatalogue, check_profile
from src.rules.models import TASK_STATES, Answer, Finding, Profile, ResultState, Role, Task
from src.rules.sources import DECIDING_TYPES, SourceRegister

RULES_DIR = PROJECT_ROOT / "rules"
RULE_FILES = ("eu.yaml", "lk.yaml")


class Rule(BaseModel):
    """One legal duty or one coverage flag, written as lists of fact IDs.

    kind "duty": the full check in `evaluate`.
    kind "flag": if every `requires` fact is yes, report `flag_state` with `note`;
    otherwise say nothing. Used for gaps (NOT_COVERED) and screening (human review).
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z]+(\.[a-z0-9_]+)+$")
    version: str
    title: str
    provision: str
    source_id: str
    role: Role | None = None
    applies_from: date | None = None
    requires: list[str] = Field(min_length=1)
    scope_any: list[str] = []
    exceptions: list[str] = []
    review_exceptions: list[str] = []
    kind: Literal["duty", "flag"] = "duty"
    when_met: Literal[ResultState.APPLIES, ResultState.REQUIRES_HUMAN_REVIEW] = ResultState.APPLIES
    flag_state: Literal[ResultState.NOT_COVERED, ResultState.REQUIRES_HUMAN_REVIEW] | None = None
    note: str | None = None
    pending_commencement: bool = False
    tasks: list[Task] = []
    evidence: list[str] = []  # corpus passage IDs, checked by src/corpus.py

    @model_validator(mode="after")
    def kind_matches_fields(self) -> "Rule":
        if self.kind == "flag" and (self.flag_state is None or not self.note):
            raise ValueError(f"{self.id}: a flag needs flag_state and note")
        if self.kind == "duty" and self.flag_state is not None:
            raise ValueError(f"{self.id}: only a flag has flag_state")
        if self.when_met is ResultState.REQUIRES_HUMAN_REVIEW and not self.note:
            raise ValueError(f"{self.id}: explain in note why it needs human review")
        if self.pending_commencement and (
            self.flag_state is not ResultState.NOT_COVERED or self.applies_from is not None
        ):
            raise ValueError(f"{self.id}: pending commencement = NOT_COVERED flag, no date")
        if self.kind == "flag" and self.tasks:
            raise ValueError(f"{self.id}: a flag reports a gap, so it has no tasks")
        return self

    def fact_ids(self) -> set[str]:
        return {
            *self.requires,
            *self.scope_any,
            *self.exceptions,
            *self.review_exceptions,
        }


class RuleSet(BaseModel):
    """All rules for one jurisdiction."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    version: str
    jurisdiction: Literal["EU", "LK"]
    rules: list[Rule] = Field(min_length=1)


def load_rules(path: Path, catalogue: FactCatalogue, sources: SourceRegister) -> RuleSet:
    """Read a rule file and check every fact ID and source ID it uses."""
    with open(path, encoding="utf-8") as f:
        ruleset = RuleSet.model_validate(yaml.safe_load(f))
    ids = [r.id for r in ruleset.rules]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path.name}: duplicate rule IDs")
    known_sources = sources.by_id()
    for rule in ruleset.rules:
        unknown = sorted(rule.fact_ids() - catalogue.ids)
        if unknown:
            raise ValueError(f"{rule.id}: facts not in the catalogue: {unknown}")
        source = known_sources.get(rule.source_id)
        if source is None:
            raise ValueError(f"{rule.id}: source {rule.source_id!r} not in the register")
        if source.type not in DECIDING_TYPES:
            raise ValueError(f"{rule.id}: a {source.type} source cannot decide a result")
        if source.jurisdiction != ruleset.jurisdiction:
            raise ValueError(f"{rule.id}: source is from another jurisdiction")
    return ruleset


def load_all_rules(
    catalogue: FactCatalogue, sources: SourceRegister, rules_dir: Path = RULES_DIR
) -> list[RuleSet]:
    """Load every supported jurisdiction's rule file."""
    return [load_rules(rules_dir / name, catalogue, sources) for name in RULE_FILES]


def evaluate(
    rule: Rule,
    profile: Profile,
    jurisdiction: str,
    questions: dict[str, str] | None = None,
) -> Finding | None:
    """Apply one rule to one profile. Checks run in a fixed order; the first decisive one wins.

    `questions` maps fact IDs to their plain-language question, so reasons read well.
    Returns None only for a flag whose trigger facts are not all yes.
    """
    questions = questions or {}

    def plain(ids: list[str]) -> str:
        return "; ".join(f'"{questions.get(i, i)}"' for i in ids)

    def answers(ids: list[str]) -> dict[str, Answer]:
        return {i: profile.answer(i) for i in ids}

    def finding(state: ResultState, reason: str, missing: tuple[str, ...] = ()) -> Finding:
        in_operation = None
        if rule.applies_from is not None:
            in_operation = profile.assessment_date >= rule.applies_from
        return Finding(
            rule_id=rule.id,
            rule_version=rule.version,
            jurisdiction=jurisdiction,
            provision=rule.provision,
            source_id=rule.source_id,
            role=rule.role,
            state=state,
            reason=reason,
            missing_facts=missing,
            applies_from=rule.applies_from,
            pending_commencement=rule.pending_commencement,
            in_operation=in_operation,
            tasks=tuple(rule.tasks) if state in TASK_STATES else (),
            evidence=tuple(rule.evidence),
        )

    if rule.kind == "flag":
        if all(profile.answer(i) is Answer.YES for i in rule.requires):
            return finding(rule.flag_state, rule.note)
        return None

    required, scope = answers(rule.requires), answers(rule.scope_any)
    exceptions, review = answers(rule.exceptions), answers(rule.review_exceptions)
    unknown_exceptions = [i for i, a in {**exceptions, **review}.items() if a is Answer.UNKNOWN]

    # 1. A required condition is confirmed false.
    failed = [i for i, a in required.items() if a is Answer.NO]
    if failed:
        return finding(ResultState.DOES_NOT_APPLY, f"You answered no to {plain(failed)}.")
    # 2. Scope: every territorial link is confirmed false.
    if scope and all(a is Answer.NO for a in scope.values()):
        return finding(ResultState.DOES_NOT_APPLY, "None of the territorial links applies.")
    # 3. A clear exception is confirmed true.
    hit = [i for i, a in exceptions.items() if a is Answer.YES]
    if hit:
        return finding(ResultState.DOES_NOT_APPLY, f"An exception applies: {plain(hit)}.")
    # 4. Basic facts still unknown: ask for them first (with any open exception questions).
    missing = [i for i, a in required.items() if a is Answer.UNKNOWN]
    if scope and not any(a is Answer.YES for a in scope.values()):
        missing += [i for i, a in scope.items() if a is Answer.UNKNOWN]
    if missing:
        missing += unknown_exceptions
        return finding(
            ResultState.INSUFFICIENT_INFORMATION,
            f"Please answer: {plain(missing)}.",
            tuple(missing),
        )
    # 5. A judgement-based exception is claimed: a person must check it.
    claimed = [i for i, a in review.items() if a is Answer.YES]
    if claimed:
        return finding(
            ResultState.REQUIRES_HUMAN_REVIEW,
            f"You claimed an exception that needs human judgement: {plain(claimed)}.",
        )
    # 6. Only exception questions are still open.
    if unknown_exceptions:
        return finding(
            ResultState.INSUFFICIENT_INFORMATION,
            f"Please answer: {plain(unknown_exceptions)}.",
            tuple(unknown_exceptions),
        )
    # 7. Every condition is met and no exception applies.
    if rule.when_met is ResultState.REQUIRES_HUMAN_REVIEW:
        return finding(ResultState.REQUIRES_HUMAN_REVIEW, rule.note)
    return finding(ResultState.APPLIES, f"All conditions are met for {rule.provision}.")


def assess(profile: Profile, rulesets: list[RuleSet], catalogue: FactCatalogue) -> list[Finding]:
    """Check the profile against the catalogue, then evaluate every rule in file order."""
    check_profile(profile, catalogue)
    questions = {f.id: f.question for f in catalogue.facts}
    findings = []
    for ruleset in rulesets:
        for rule in ruleset.rules:
            result = evaluate(rule, profile, ruleset.jurisdiction, questions)
            if result is not None:
                findings.append(result)
    return findings
