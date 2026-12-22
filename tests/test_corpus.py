"""The legal-text corpus that evidence and search will use.

The corpus is built by scripts/build_corpus.py from pinned official PDFs. These tests read
only the committed files, so they need no network and no PDF library.
"""

import json
import re
from pathlib import Path

import pytest
import yaml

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
