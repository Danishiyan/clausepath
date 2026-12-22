from datetime import date

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src import api
from src.rules.engine import Rule, assess
from src.rules.models import Finding, Profile, ResultState, Stage

TODAY = date(2026, 12, 22)

# Persona #1, both laws: Colombo chatbot for EU customers, chat text sent to a foreign LLM API.
PERSONA = {
    "is_ai_system": "yes",
    "offered_under_own_name": "yes",
    "placed_on_eu_market": "yes",
    "interacts_directly_with_people": "yes",
    "authorised_for_criminal_law": "no",
    "ai_obvious_to_user": "no",
    "processes_personal_data": "yes",
    "decides_purpose_and_means": "yes",
    "processing_in_sri_lanka": "yes",
    "uses_processors": "yes",
    "data_leaves_sri_lanka": "yes",
}


def run(all_rules, catalogue, **changes):
    profile = Profile(facts={**PERSONA, **changes}, assessment_date=TODAY)
    return {f.rule_id: f for f in assess(profile, all_rules, catalogue)}


def test_every_duty_has_tasks_and_no_flag_does(all_rules):
    for ruleset in all_rules:
        for rule in ruleset.rules:
            if rule.kind == "duty":
                assert rule.tasks, f"{rule.id} has no engineering tasks"
            else:
                assert not rule.tasks, f"{rule.id} is a flag but has tasks"


def test_applies_finding_carries_tasks_in_file_order(all_rules, catalogue):
    f = run(all_rules, catalogue)["eu.art50_1.interaction_disclosure"]
    assert f.state is ResultState.APPLIES
    assert [t.stage for t in f.tasks] == [
        Stage.DESIGN,
        Stage.BUILD,
        Stage.DEPLOY,
        Stage.MONITOR,
    ]


def test_human_review_finding_carries_tasks(all_rules, catalogue):
    f = run(all_rules, catalogue)["lk.s26.cross_border"]
    assert f.state is ResultState.REQUIRES_HUMAN_REVIEW
    assert any("data-flow map" in t.text for t in f.tasks)


@pytest.mark.parametrize(
    ("changes", "state"),
    [
        ({"ai_obvious_to_user": "unknown"}, ResultState.INSUFFICIENT_INFORMATION),
        ({"interacts_directly_with_people": "no"}, ResultState.DOES_NOT_APPLY),
    ],
)
def test_no_tasks_when_the_duty_is_not_on_the_user(all_rules, catalogue, changes, state):
    f = run(all_rules, catalogue, **changes)["eu.art50_1.interaction_disclosure"]
    assert f.state is state
    assert f.tasks == ()


def test_finding_refuses_tasks_on_does_not_apply(all_rules, catalogue):
    f = run(all_rules, catalogue)["eu.art50_1.interaction_disclosure"]
    with pytest.raises(ValidationError, match="tasks are only shown"):
        Finding(**{**f.model_dump(), "state": ResultState.DOES_NOT_APPLY})


def test_rule_refuses_tasks_on_a_flag():
    with pytest.raises(ValidationError, match="no tasks"):
        Rule(
            id="eu.test.flag",
            version="1",
            title="T",
            provision="P",
            source_id="eu-aia",
            requires=["is_ai_system"],
            kind="flag",
            flag_state=ResultState.NOT_COVERED,
            note="gap",
            tasks=[{"stage": "build", "text": "do something"}],
        )


def test_api_returns_tasks():
    client = TestClient(api.app)
    body = client.post("/v1/assess", json={"facts": PERSONA, "confirmed": True}).json()
    by_id = {f["rule_id"]: f for f in body["findings"]}
    tasks = by_id["eu.art50_1.interaction_disclosure"]["tasks"]
    assert tasks[0] == {"stage": "design", "text": tasks[0]["text"]}


@pytest.mark.parametrize("fact_id", ["is_ai_system", "uses_processors", "data_leaves_sri_lanka"])
def test_confusing_facts_have_help_with_examples(catalogue, fact_id):
    fact = next(f for f in catalogue.facts if f.id == fact_id)
    assert fact.help and "LLM API" in fact.help
