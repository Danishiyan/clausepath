"""Every finding shows the exact law behind it, and never an outdated text on its own."""

import pytest
from fastapi.testclient import TestClient

from src import api
from src.corpus import check_evidence, load_corpus
from src.web import EXAMPLE, passage_view

client = TestClient(api.app)


@pytest.fixture(scope="module")
def corpus():
    return load_corpus()


def assess(facts: dict) -> dict:
    return client.post("/v1/assess", json={"facts": facts, "confirmed": True}).json()


def with_evidence(ruleset, evidence: list[str]):
    """The same rule set, but its first rule cites other passages."""
    first = ruleset.rules[0].model_copy(update={"evidence": evidence})
    return ruleset.model_copy(update={"rules": [first, *ruleset.rules[1:]]})


def test_every_rule_has_valid_evidence(all_rules, corpus, sources):
    check_evidence(all_rules, corpus, sources)


@pytest.mark.parametrize(
    ("evidence", "message"),
    [
        ([], "no evidence passage"),
        (["lk-pdpa:s999"], "not in the corpus"),
        (["eu-aia:art50(1)"], "another jurisdiction"),
        (["lk-pdpa:s26"], "was amended; also cite"),
    ],
)
def test_bad_evidence_stops_the_service(lk, corpus, sources, evidence, message):
    with pytest.raises(ValueError, match=message):
        check_evidence([with_evidence(lk, evidence)], corpus, sources)


def test_api_sends_each_cited_passage_once():
    body = assess(EXAMPLE)
    cited = {i for f in body["findings"] for i in f["evidence"]}
    assert all(f["evidence"] for f in body["findings"])
    assert set(body["passages"]) == cited
    art50 = body["passages"]["eu-aia:art50(1)"]
    assert art50["text"].startswith("Providers shall ensure that AI systems intended to interact")
    assert art50["url"].endswith("/eng/pdf#page=59")


def test_cross_border_finding_shows_the_current_section():
    body = assess(EXAMPLE)
    finding = next(f for f in body["findings"] if f["rule_id"] == "lk.s26.cross_border")
    first = body["passages"][finding["evidence"][0]]
    assert first["source_id"] == "lk-pdpa-amd-2025"
    assert "engage in cross-border data flows, only where" in first["text"]
    assert "lk-pdpa:s26" not in finding["evidence"]  # the replaced 2022 wording


def test_layout_only_adds_line_breaks(corpus):
    for passage in corpus.values():
        assert passage_view(passage)["text"].replace("\n", " ") == passage.text


def test_web_page_shows_the_law_under_each_finding():
    page = client.get("/check", params={**EXAMPLE, "confirm": "yes"}).text
    assert page.count('<details class="law">') == len(assess(EXAMPLE)["findings"])
    assert "Providers shall ensure that AI systems intended to interact directly" in page
    assert "2022 wording" in page  # s.20 and s.12 are shown with their amendments
    assert "© European Union" in page
