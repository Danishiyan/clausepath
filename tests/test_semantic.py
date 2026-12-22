"""Search by meaning: the stored vectors, the fallback, and its measured quality.

Tests marked `needs_model` run only when scripts/download_model.py has been run (CI runs it).
"""

import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from scripts.download_model import FILES, REVISION
from scripts.evaluate_search import bm25, by_meaning, load_questions, measure
from src import api, service
from src.corpus import CORPUS_DIR, load_corpus
from src.search import SearchIndex
from src.semantic import (
    MODEL_FILE,
    WINDOW,
    Embedder,
    SemanticIndex,
    corpus_fingerprint,
    model_available,
    windows,
)

client = TestClient(api.app)
needs_model = pytest.mark.skipif(not model_available(), reason="embedding model not downloaded")


@pytest.fixture(scope="module")
def corpus():
    return load_corpus()


@pytest.fixture(scope="module")
def index(corpus):
    return SemanticIndex(corpus, Embedder())


def test_vectors_belong_to_this_corpus_and_model(corpus):
    about = json.loads((CORPUS_DIR / "vectors.json").read_text(encoding="utf-8"))
    vectors = np.load(CORPUS_DIR / "vectors.npy")
    assert about["corpus_sha256"] == corpus_fingerprint()
    assert about["model_revision"] == REVISION
    assert about["model_sha256"] == FILES[MODEL_FILE][1]
    assert vectors.shape == (len(windows(corpus)[0]), about["dimensions"])
    assert np.allclose(np.linalg.norm(vectors.astype(np.float32), axis=1), 1, atol=0.01)


def test_windows_cover_every_word_of_every_passage(corpus):
    texts, owners = windows(corpus)
    assert set(owners) == set(corpus)
    longest = max(corpus.values(), key=lambda p: len(p.text))
    pieces = [t for t, o in zip(texts, owners, strict=True) if o == longest.id]
    assert len(pieces) > 1
    assert set(longest.text.split()) <= set(" ".join(pieces).split())
    assert all(len(t.split()) <= WINDOW + len(longest.title.split()) for t in pieces)


def test_old_vectors_are_refused(corpus, tmp_path):
    (tmp_path / "chunks.jsonl").write_text("changed", encoding="utf-8")
    (tmp_path / "vectors.json").write_text('{"corpus_sha256": "old"}', encoding="utf-8")
    with pytest.raises(ValueError, match="older than the corpus"):
        SemanticIndex(corpus, embedder=None, corpus_dir=tmp_path)


def test_without_the_model_search_falls_back_to_keywords(monkeypatch):
    monkeypatch.setattr(service, "semantic_index", lambda: None)
    body = client.post("/v1/search", json={"question": "personal data breach"}).json()
    assert body["method"] == "keyword"
    assert body["results"][0]["passage"]["id"] == "lk-pdpa:s23"


def test_keyword_search_can_be_chosen():
    body = {"question": "personal data breach", "method": "keyword"}
    assert client.post("/v1/search", json=body).json()["method"] == "keyword"


@needs_model
def test_meaning_finds_what_keywords_miss(corpus, index):
    question = "Which uses of AI are forbidden?"  # the law says "prohibited"
    assert "eu-aia:art5(1)" in by_meaning(index)(question)[:5]
    assert "eu-aia:art5(1)" not in bm25(SearchIndex(corpus))(question)[:5]


@needs_model
def test_jurisdiction_filter(index):
    hits = index.search("fines", 10, {"lk-pdpa"})
    assert len(hits) == 10
    assert {h.passage.source_id for h in hits} == {"lk-pdpa"}


@needs_model
def test_api_uses_meaning_by_default():
    body = client.post("/v1/search", json={"question": "Which uses of AI are forbidden?"}).json()
    assert body["method"] == "meaning"


@needs_model
def test_quality_beats_keyword_search_on_unseen_questions(corpus, index):
    """The README scores are 0.53 and 0.30. The floor leaves room for processor rounding."""
    questions = load_questions("final")
    meaning = measure(by_meaning(index), questions)
    keyword = measure(bm25(SearchIndex(corpus)), questions)
    assert meaning["hit@5"] >= 0.45
    assert meaning["hit@5"] > keyword["hit@5"]
