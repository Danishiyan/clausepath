import pytest
from pydantic import ValidationError

from src.rules.sources import SourceRegister


def test_register_loads_with_official_urls(sources):
    by_id = sources.by_id()
    assert by_id["eu-aia"].type == "law"
    assert by_id["lk-pdpa"].url.host == "documents.gov.lk"


def test_every_rule_cites_a_registered_law(all_rules, sources):
    by_id = sources.by_id()
    for ruleset in all_rules:
        for rule in ruleset.rules:
            assert by_id[rule.source_id].type == "law"


def test_source_needs_a_valid_url():
    with pytest.raises(ValidationError):
        SourceRegister(
            version="1",
            sources=[
                {
                    "id": "eu-x",
                    "type": "law",
                    "title": "T",
                    "authority": "A",
                    "url": "not a url",
                    "jurisdiction": "EU",
                }
            ],
        )
