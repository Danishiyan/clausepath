from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from src import api
from src.web import EXAMPLE, STATE_LABELS

client = TestClient(api.app)


def check(answers: dict, **extra) -> str:
    return "/check?" + urlencode({**answers, "confirm": "yes", **extra})


def test_form_shows_every_question_and_security_headers(catalogue):
    response = client.get("/")
    assert response.status_code == 200
    for fact in catalogue.facts:
        assert f'name="{fact.id}"' in response.text
    assert "default-src 'none'" in response.headers["content-security-policy"]
    assert response.headers["x-content-type-options"] == "nosniff"


def test_form_defaults_every_question_to_not_sure():
    page = client.get("/").text
    assert page.count('value="unknown"\n               checked') == page.count('value="unknown"')


def test_example_result_shows_findings_tasks_and_sources():
    page = client.get(check(EXAMPLE)).text
    assert "Tell people they are interacting with an AI system" in page
    assert "Needs a human review" in page
    assert "Draw a data-flow map" in page
    assert (
        "https://www.dpa.gov.lk/acts/Data%20Protection%20Act%20SL%20-%20English%20(2).pdf" in page
    )
    assert "not legal advice" in page


def test_web_and_api_give_the_same_states():
    api_body = client.post("/v1/assess", json={"facts": EXAMPLE, "confirmed": True}).json()
    page = client.get(check(EXAMPLE)).text
    for finding in api_body["findings"]:
        label = STATE_LABELS[finding["state"]]
        assert label in page
    shown = sum(
        page.count(f'class="pill s-{s.value.lower()}">{label}<')
        for s, label in STATE_LABELS.items()
    )
    assert shown == len(api_body["findings"])


def test_unconfirmed_answers_go_back_to_the_form():
    response = client.get("/check?" + urlencode(EXAMPLE))
    assert response.status_code == 422
    assert "tick the confirmation box" in response.text
    assert 'value="yes"\n               checked' in response.text


def test_invalid_answer_is_refused():
    response = client.get("/check?is_ai_system=maybe&confirm=yes")
    assert response.status_code == 400
    assert "is_ai_system" in response.text


def test_unrelated_link_parameters_are_ignored():
    assert client.get("/check?utm_source=linkedin&confirm=yes").status_code == 200


def test_missing_answers_link_back_to_their_questions():
    page = client.get(check({"is_ai_system": "yes"})).text
    assert "more answers to decide this" in page
    assert "#interacts_directly_with_people" in page


def test_edit_link_keeps_the_answers():
    response = client.get("/?is_ai_system=no")
    assert response.status_code == 200
    assert 'name="is_ai_system" value="no"\n               checked' in response.text


@pytest.mark.parametrize("view", ["law", "compare"])
def test_both_views_show_both_laws(view):
    page = client.get(check(EXAMPLE, view=view)).text
    assert "EU AI Act" in page and "Sri Lanka PDPA" in page
    assert ('class="grid"' in page) is (view == "compare")


def test_web_pages_are_not_in_the_api_schema():
    paths = client.get("/openapi.json").json()["paths"]
    assert "/" not in paths and "/check" not in paths
    assert "/v1/assess" in paths
