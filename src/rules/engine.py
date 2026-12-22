"""Deterministic rules engine: a confirmed profile in, one finding per rule out.

Rules are YAML data made of named lists of fact IDs. The engine reads them
in a fixed order, so the same profile always gives the same findings.
"""

from datetime import date
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

from src.config import PROJECT_ROOT
from src.rules.catalogue import FactCatalogue, check_profile
from src.rules.models import Answer, Finding, Profile, ResultState, Role

RULES_DIR = PROJECT_ROOT / "rules"


class Rule(BaseModel):
    """One legal duty, written as lists of fact IDs."""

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
    jurisdiction: str
    rules: list[Rule] = Field(min_length=1)


def load_rules(path: Path, catalogue: FactCatalogue) -> RuleSet:
    """Read a rule file and check that every fact ID it uses is in the catalogue."""
    with open(path, encoding="utf-8") as f:
        ruleset = RuleSet.model_validate(yaml.safe_load(f))
    ids = [r.id for r in ruleset.rules]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path.name}: duplicate rule IDs")
    for rule in ruleset.rules:
        unknown = sorted(rule.fact_ids() - catalogue.ids)
        if unknown:
            raise ValueError(f"{rule.id}: facts not in the catalogue: {unknown}")
    return ruleset


def evaluate(rule: Rule, profile: Profile, jurisdiction: str) -> Finding:
    """Apply one rule to one profile. Checks run in a fixed order; the first decisive one wins."""

    def answers(ids: list[str]) -> dict[str, Answer]:
        return {i: profile.answer(i) for i in ids}

    def finding(state: ResultState, reason: str, missing: tuple[str, ...] = ()) -> Finding:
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
        )

    required, scope = answers(rule.requires), answers(rule.scope_any)
    exceptions, review = answers(rule.exceptions), answers(rule.review_exceptions)

    # 1. A required condition is confirmed false.
    failed = [i for i, a in required.items() if a is Answer.NO]
    if failed:
        return finding(ResultState.DOES_NOT_APPLY, f"Condition not met: {', '.join(failed)}.")
    # 2. Scope: every territorial link is confirmed false.
    if scope and all(a is Answer.NO for a in scope.values()):
        return finding(ResultState.DOES_NOT_APPLY, "None of the scope conditions is met.")
    # 3. A clear exception is confirmed true.
    hit = [i for i, a in exceptions.items() if a is Answer.YES]
    if hit:
        return finding(ResultState.DOES_NOT_APPLY, f"Exception applies: {', '.join(hit)}.")
    # 4. A judgement-based exception is claimed: a person must check it.
    claimed = [i for i, a in review.items() if a is Answer.YES]
    if claimed:
        return finding(
            ResultState.REQUIRES_HUMAN_REVIEW,
            f"Exception claimed but needs human judgement: {', '.join(claimed)}.",
        )
    # 5. Anything still unknown blocks a conclusion: ask for it.
    missing = [i for i, a in required.items() if a is Answer.UNKNOWN]
    if scope and not any(a is Answer.YES for a in scope.values()):
        missing += [i for i, a in scope.items() if a is Answer.UNKNOWN]
    missing += [i for i, a in {**exceptions, **review}.items() if a is Answer.UNKNOWN]
    if missing:
        return finding(
            ResultState.INSUFFICIENT_INFORMATION,
            "More facts are needed before this can be decided.",
            tuple(missing),
        )
    # 6. Every condition is met and no exception applies.
    return finding(ResultState.APPLIES, f"All conditions are met for {rule.provision}.")


def assess(profile: Profile, ruleset: RuleSet, catalogue: FactCatalogue) -> list[Finding]:
    """Check the profile against the catalogue, then evaluate every rule in file order."""
    check_profile(profile, catalogue)
    return [evaluate(rule, profile, ruleset.jurisdiction) for rule in ruleset.rules]
