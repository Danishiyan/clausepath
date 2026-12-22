from fastapi.testclient import TestClient

from src import api

client = TestClient(api.app)

PERSONA = {
    "is_ai_system": "yes",
    "offered_under_own_name": "yes",
    "placed_on_eu_market": "yes",
    "interacts_directly_with_people": "yes",
    "authorised_for_criminal_law": "no",
    "ai_obvious_to_user": "no",
}


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_loads_the_real_rules():
    assert client.get("/ready").json() == {"status": "ready"}


def test_ready_returns_503_with_problems(monkeypatch):
    monkeypatch.setattr(api, "check_ready", lambda: ["rules failed to load"])
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["detail"] == ["rules failed to load"]


def test_version_matches_config():
    body = client.get("/version").json()
    assert body == {"name": "clausepath", "version": api.CONFIG["project"]["version"]}


def test_facts_lists_the_questionnaire():
    facts = client.get("/v1/facts").json()
    assert {"is_ai_system", "data_leaves_sri_lanka"} <= {f["id"] for f in facts}


def test_assess_returns_cited_findings():
    body = client.post(
        "/v1/assess",
        json={"facts": PERSONA, "confirmed": True, "assessment_date": "2026-12-22"},
    ).json()
    art50 = next(f for f in body["findings"] if f["rule_id"] == "eu.art50_1.interaction_disclosure")
    assert art50["state"] == "APPLIES"
    assert art50["provision"] == "AI Act Art. 50(1)"
    assert art50["in_operation"] is True
    assert body["versions"]["rules"] == {"EU": "2", "LK": "2"}
    assert "not legal advice" in body["disclaimer"]


def test_unconfirmed_answers_are_refused():
    response = client.post("/v1/assess", json={"facts": PERSONA, "confirmed": False})
    assert response.status_code == 422
    assert "confirm" in response.json()["detail"]


def test_unknown_fact_is_refused():
    response = client.post("/v1/assess", json={"facts": {"is_ai_sytem": "yes"}, "confirmed": True})
    assert response.status_code == 422
    assert "is_ai_sytem" in response.json()["detail"]


def test_invalid_answer_is_refused():
    response = client.post(
        "/v1/assess", json={"facts": {"is_ai_system": "maybe"}, "confirmed": True}
    )
    assert response.status_code == 422
