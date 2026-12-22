from datetime import date

import pytest
from pydantic import ValidationError

from src.rules.catalogue import FactCatalogue, UnknownFactError, check_profile, load_facts
from src.rules.models import Profile

TODAY = date(2026, 12, 22)


@pytest.fixture(scope="module")
def catalogue():
    return load_facts()


def test_real_catalogue_loads(catalogue):
    assert catalogue.version == "1"
    assert {"is_ai_system", "ai_obvious_to_user", "data_leaves_sri_lanka"} <= catalogue.ids


def test_every_fact_has_a_jurisdiction_and_a_legal_test(catalogue):
    for fact in catalogue.facts:
        assert fact.jurisdictions and fact.feeds


def test_profile_with_known_facts_passes(catalogue):
    profile = Profile(facts={"is_ai_system": "yes"}, assessment_date=TODAY)
    check_profile(profile, catalogue)


def test_typo_in_fact_id_is_rejected(catalogue):
    profile = Profile(facts={"is_ai_sytem": "yes"}, assessment_date=TODAY)
    with pytest.raises(UnknownFactError, match="is_ai_sytem"):
        check_profile(profile, catalogue)


def _fact(fact_id, jurisdictions=("EU",)):
    return {"id": fact_id, "question": "Q?", "jurisdictions": list(jurisdictions), "feeds": "X"}


def test_duplicate_fact_ids_are_rejected():
    with pytest.raises(ValidationError, match="duplicate"):
        FactCatalogue(version="1", facts=[_fact("a"), _fact("a")])


def test_unknown_jurisdiction_is_rejected():
    with pytest.raises(ValidationError, match="unknown jurisdictions"):
        FactCatalogue(version="1", facts=[_fact("a", ["VN"])])
