"""BM25 search: the formula, the API, and a floor under its measured quality."""

import math

import pytest
import yaml
from fastapi.testclient import TestClient

from scripts.evaluate_search import QUESTIONS, bm25, first_right_rank, load_questions, measure
from src import api
from src.corpus import Passage, load_corpus
from src.search import SearchIndex, stem, tokenize

client = TestClient(api.app)


def passage(id_: str, text: str) -> Passage:
    return Passage(id=id_, source_id="eu-aia", ref="x", title="T", text=text, page=1, url="u")


def small_index(*texts: str, **settings) -> SearchIndex:
    passages = {f"p{n}": passage(f"p{n}", t) for n, t in enumerate(texts, start=1)}
    return SearchIndex(passages, title_weight=0, **settings)


def ids(index: SearchIndex, question: str) -> list[str]:
    return [h.passage.id for h in index.search(question)]


def test_score_matches_a_hand_calculation():
    # 2 passages of 2 words each, so the length factor is exactly 1.
    index = small_index("robot robot", "robot consent")
    idf_consent = math.log(1 + (2 - 1 + 0.5) / (1 + 0.5))  # in 1 of 2 passages
    assert index.score(["consent"], "p2") == pytest.approx(idf_consent * 1 * 2.2 / (1 + 1.2))


def test_rare_words_count_more_than_common_ones():
    index = small_index("data record", "data breach", "data consent")
    assert ids(index, "data breach")[0] == "p2"


def test_short_passages_beat_long_ones_with_the_same_match():
    index = small_index("consent " + "other words here " * 20, "consent form")
    assert ids(index, "consent") == ["p2", "p1"]


def test_words_are_matched_across_common_endings():
    assert stem("processing") == stem("processed") == stem("processes")
    assert stem("encryption") == stem("encrypted")
    assert tokenize("Do I have to encrypt it?") == ["encrypt"]


def test_no_shared_word_means_no_result():
    assert ids(small_index("consent form"), "zebra") == []


def test_every_label_points_to_a_real_passage():
    questions = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    corpus = load_corpus()
    assert len({q["id"] for q in questions}) == len(questions) == 40
    assert all(r in corpus for q in questions for r in q["relevant"])


def test_first_right_rank():
    assert first_right_rank(["a", "b"], ["b"]) == 2
    assert first_right_rank(["a"], ["b"]) is None


@pytest.mark.parametrize(("split", "floor"), [("dev", 0.50), ("test", 0.65)])
def test_search_quality_does_not_drop(split, floor):
    """The scores in the README. A change that lowers them must be a deliberate choice."""
    result = measure(bm25(SearchIndex(load_corpus())), load_questions(split))
    assert result["hit@5"] >= floor


def test_api_finds_the_breach_section():
    body = {"question": "personal data breach notification", "jurisdiction": "LK"}
    results = client.post("/v1/search", json=body).json()["results"]
    assert results[0]["passage"]["id"] == "lk-pdpa:s23"
    assert {r["passage"]["source_id"] for r in results} <= {"lk-pdpa", "lk-pdpa-amd-2025"}


def test_an_amended_section_comes_with_its_amendment():
    results = client.post("/v1/search", json={"question": "adequacy decision third country"}).json()
    s26 = next(r for r in results["results"] if r["passage"]["id"] == "lk-pdpa:s26")
    assert [a["id"] for a in s26["amendments"]] == ["lk-pdpa-amd-2025:s10"]


@pytest.mark.parametrize(
    "body", [{"question": "a"}, {"question": "x" * 201}, {"question": "consent", "limit": 50}, {}]
)
def test_bad_searches_are_refused(body):
    assert client.post("/v1/search", json=body).status_code == 422
