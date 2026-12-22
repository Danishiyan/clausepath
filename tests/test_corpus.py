"""The legal-text corpus that evidence and search will use.

The corpus is built by scripts/build_corpus.py from pinned official PDFs. These tests read
only the committed files, so they need no network and no PDF library.
"""

import hashlib
import json
import re
from pathlib import Path

import pytest
import yaml

from scripts import build_corpus

CORPUS = Path(__file__).resolve().parents[1] / "corpus"
SOURCES = Path(__file__).resolve().parents[1] / "rules" / "sources.yaml"


@pytest.fixture(scope="module")
def chunks() -> dict[str, dict]:
    lines = (CORPUS / "chunks.jsonl").read_text(encoding="utf-8").splitlines()
    loaded = [json.loads(line) for line in lines]
    by_id = {c["id"]: c for c in loaded}
    assert len(by_id) == len(loaded), "chunk ids must be unique"
    return by_id


@pytest.fixture(scope="module")
def manifest() -> dict:
    return json.loads((CORPUS / "manifest.json").read_text(encoding="utf-8"))


# Every passage the current rules point to must exist in the corpus.
REQUIRED = [
    "eu-aia:art2(1)",
    "eu-aia:art3(1)",
    "eu-aia:art4(1)",
    "eu-aia:art50(1)",
    "eu-aia:art50(5)",
    "lk-pdpa:s2",
    "lk-pdpa:s10",
    "lk-pdpa:s20",
    "lk-pdpa:s26",
]


@pytest.mark.parametrize("chunk_id", REQUIRED)
def test_passages_the_rules_need_exist(chunks, chunk_id):
    chunk = chunks[chunk_id]
    assert chunk["title"]
    assert len(chunk["text"]) > 40


def test_manifest_matches_the_chunks(chunks, manifest):
    assert manifest["total_chunks"] == len(chunks)
    for source in manifest["sources"]:
        assert re.fullmatch(r"[0-9a-f]{64}", source["sha256"])
        count = sum(c["source_id"] == source["id"] for c in chunks.values())
        assert count == source["chunks"]


def test_every_corpus_source_is_in_the_source_register(manifest):
    register = {s["id"] for s in yaml.safe_load(SOURCES.read_text(encoding="utf-8"))["sources"]}
    for source in manifest["sources"]:
        assert source["id"] in register


def test_text_is_clean(chunks):
    """No page furniture from the PDFs leaks into the passages."""
    for chunk in chunks.values():
        text = chunk["text"]
        assert "02024R1689" not in text, chunk["id"]  # EUR-Lex running header
        assert "▼" not in text and "►" not in text, chunk["id"]  # consolidation markers
        assert "\u00ad" not in text, chunk["id"]  # soft hyphen
        assert not re.search(r"\d+ Personal Data Protection(?: \(Amendment\))? Act, No", text), (
            chunk["id"]
        )


def test_words_are_not_broken_by_the_pdf_layout(chunks):
    text = chunks["lk-pdpa-amd-2025:s10"]["text"]
    assert "“Cross-border data flow 26. (1) A controller or processor may engage" in text
    for chunk in chunks.values():
        assert not re.search(r"\w(?:fi|fl) [a-z]|\b(?:fi|fl) [a-z]", chunk["text"]), chunk["id"]
        assert "purchased at" not in chunk["text"], chunk["id"]  # printer's imprint


def test_every_pdpa_section_is_present_in_order(chunks):
    numbers = [int(c["number"]) for c in chunks.values() if c["source_id"] == "lk-pdpa"]
    assert numbers == list(range(1, 58))


def test_amendments_are_linked_both_ways(chunks):
    # Act No. 22 of 2025, s.10 replaces PDPA s.26 (cross-border data flow).
    assert chunks["lk-pdpa:s26"]["amended_by"] == ["lk-pdpa-amd-2025:s10"]
    assert chunks["lk-pdpa-amd-2025:s10"]["amends"] == ["26"]
    for chunk in chunks.values():
        for other in chunk["amended_by"]:
            assert chunk["number"] in chunks[other]["amends"]


class FakeResponse:
    def __init__(self, status: int, data: bytes):
        self.status = status
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return self.data


@pytest.fixture
def fake_site(monkeypatch, tmp_path):
    """Point the build script at a temporary cache and a fake website."""
    monkeypatch.setattr(build_corpus, "CACHE", tmp_path)

    def serve(status: int, data: bytes) -> Path:
        monkeypatch.setattr(
            build_corpus.urllib.request, "urlopen", lambda *a, **k: FakeResponse(status, data)
        )
        return tmp_path

    return serve


def make_source(data: bytes) -> build_corpus.Source:
    sha256 = hashlib.sha256(data).hexdigest()
    return build_corpus.Source("demo", "https://example.org/a.pdf", sha256, "v1", "lk_sections")


@pytest.mark.parametrize(("status", "body"), [(202, b""), (200, b""), (200, b"<html>check</html>")])
def test_a_blocked_download_is_explained_and_never_cached(fake_site, status, body):
    cache = fake_site(status, body)
    with pytest.raises(SystemExit, match="did not send a PDF"):
        build_corpus.fetch(make_source(b"%PDF-real"))
    assert list(cache.iterdir()) == []


def test_a_changed_pdf_is_rejected_and_never_cached(fake_site):
    cache = fake_site(200, b"%PDF-new")
    with pytest.raises(SystemExit, match="does not match the pinned value"):
        build_corpus.fetch(make_source(b"%PDF-old"))
    assert list(cache.iterdir()) == []


def test_an_empty_cached_file_is_replaced(fake_site):
    cache = fake_site(200, b"%PDF-real")
    (cache / "demo.pdf").write_bytes(b"")
    assert build_corpus.fetch(make_source(b"%PDF-real")).read_bytes() == b"%PDF-real"
