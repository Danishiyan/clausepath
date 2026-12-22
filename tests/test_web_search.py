"""The "Search the law" page."""

import logging

import pytest
from fastapi.testclient import TestClient

from src import api, service, web

client = TestClient(api.app)


def search(question: str, **form):
    return client.post("/search", data={"question": question, **form})


def test_page_shows_the_form_and_is_linked_from_the_home_page():
    page = client.get("/search")
    assert page.status_code == 200
    assert 'method="post" action="/search"' in page.text
    assert "default-src 'none'" in page.headers["content-security-policy"]
    assert 'href="/search"' in client.get("/").text


def test_results_show_the_law_and_keep_the_question():
    page = search("personal data breach notification", jurisdiction="LK").text
    assert "PDPA s.23" in page
    assert 'value="personal data breach notification"' in page
    assert '<option value="LK" selected>' in page
    assert "EU AI Act Art." not in page
    assert "not an answer" in page


def test_an_amended_section_is_shown_with_its_amendment(monkeypatch):
    monkeypatch.setattr(service, "semantic_index", lambda: None)
    page = search("adequacy decision third country", jurisdiction="LK").text
    assert "Changed by the 2025 amendment" in page
    assert "engage in cross-border data flows, only where" in page
    assert "match words only" in page  # says when search by meaning is off


@pytest.mark.parametrize("question", ["", "ab", "   ", "x" * 201])
def test_bad_questions_are_explained(question):
    response = search(question)
    assert response.status_code == 422
    assert "3 to 200 characters" in response.text


def test_unknown_law_and_oversized_forms_are_refused():
    assert search("consent", jurisdiction="FR").status_code == 422
    assert search("x" * (web.MAX_FORM_BYTES + 1)).status_code == 413


def test_html_in_a_question_is_escaped():
    page = search('"><script>alert(1)</script>').text
    assert "<script>" not in page
    assert "&lt;script&gt;" in page


def test_the_question_is_never_logged(caplog):
    with caplog.at_level(logging.DEBUG):
        search("zebra consent question")
    assert "zebra" not in caplog.text
