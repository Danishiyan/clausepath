from datetime import date

import pytest

from src.rules.catalogue import UnknownFactError, load_facts
from src.rules.engine import RULES_DIR, Rule, assess, evaluate, load_rules
from src.rules.models import Profile, ResultState

TODAY = date(2026, 12, 22)
ART50 = "eu.art50_1.interaction_disclosure"

# Persona #1 from the paper assessment: Colombo chatbot, customers in Germany and France.
PERSONA = {
    "is_ai_system": "yes",
    "offered_under_own_name": "yes",
    "used_under_own_authority": "yes",
    "established_in_eu": "no",
    "placed_on_eu_market": "yes",
    "output_used_in_eu": "yes",
    "interacts_directly_with_people": "yes",
    "authorised_for_criminal_law": "no",
    "staff_operate_system": "yes",
}


@pytest.fixture(scope="module")
def catalogue():
    return load_facts()


@pytest.fixture(scope="module")
def eu(catalogue):
    return load_rules(RULES_DIR / "eu.yaml", catalogue)


def run(eu, catalogue, **changes):
    profile = Profile(facts={**PERSONA, **changes}, assessment_date=TODAY)
    return {f.rule_id: f for f in assess(profile, eu, catalogue)}


def test_obvious_unknown_asks_for_it(eu, catalogue):
    f = run(eu, catalogue)[ART50]
    assert f.state is ResultState.INSUFFICIENT_INFORMATION
    assert f.missing_facts == ("ai_obvious_to_user",)


def test_not_obvious_means_disclosure_applies(eu, catalogue):
    f = run(eu, catalogue, ai_obvious_to_user="no")[ART50]
    assert f.state is ResultState.APPLIES
    assert f.applies_from == date(2026, 8, 2)


def test_obvious_claim_goes_to_human_review(eu, catalogue):
    f = run(eu, catalogue, ai_obvious_to_user="yes")[ART50]
    assert f.state is ResultState.REQUIRES_HUMAN_REVIEW


def test_criminal_law_exception(eu, catalogue):
    f = run(eu, catalogue, authorised_for_criminal_law="yes")[ART50]
    assert f.state is ResultState.DOES_NOT_APPLY
    assert "authorised_for_criminal_law" in f.reason


def test_not_an_ai_system_does_not_apply(eu, catalogue):
    findings = run(eu, catalogue, is_ai_system="no")
    assert all(f.state is ResultState.DOES_NOT_APPLY for f in findings.values())


def test_no_eu_link_does_not_apply(eu, catalogue):
    f = run(eu, catalogue, placed_on_eu_market="no", output_used_in_eu="no")[ART50]
    assert f.state is ResultState.DOES_NOT_APPLY


def test_one_company_two_roles_for_ai_literacy(eu, catalogue):
    findings = run(eu, catalogue)
    provider = findings["eu.art4.ai_literacy.provider"]
    deployer = findings["eu.art4.ai_literacy.deployer"]
    assert (provider.role, provider.state) == ("provider", ResultState.APPLIES)
    assert (deployer.role, deployer.state) == ("deployer", ResultState.APPLIES)


def test_a_no_wins_over_an_unknown(eu, catalogue):
    profile = Profile(facts={"is_ai_system": "no"}, assessment_date=TODAY)
    f = evaluate(eu.rules[0], profile, "EU")
    assert f.state is ResultState.DOES_NOT_APPLY


def test_same_profile_same_findings(eu, catalogue):
    assert run(eu, catalogue) == run(eu, catalogue)


def test_profile_with_unknown_fact_is_rejected(eu, catalogue):
    profile = Profile(facts={"is_ai_sytem": "yes"}, assessment_date=TODAY)
    with pytest.raises(UnknownFactError):
        assess(profile, eu, catalogue)


def test_rule_using_unknown_fact_is_rejected(tmp_path, catalogue):
    bad = tmp_path / "bad.yaml"
    bad.write_text(
        "version: '1'\njurisdiction: EU\nrules:\n"
        "  - {id: eu.x, version: '1', title: T, provision: P, source_id: s,"
        " requires: [is_ai_sytem]}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="is_ai_sytem"):
        load_rules(bad, catalogue)


def test_rule_ids_must_be_dotted():
    with pytest.raises(ValueError):
        Rule(id="Art50", version="1", title="T", provision="P", source_id="s", requires=["a"])
