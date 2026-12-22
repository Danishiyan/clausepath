from datetime import date

import pytest

from src.rules.catalogue import UnknownFactError
from src.rules.engine import Rule, assess, evaluate, load_rules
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


def run(eu, catalogue, when=TODAY, **changes):
    profile = Profile(facts={**PERSONA, **changes}, assessment_date=when)
    return {f.rule_id: f for f in assess(profile, [eu], catalogue)}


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


def test_missing_basic_facts_are_asked_before_human_review(eu, catalogue):
    profile = Profile(facts={"ai_obvious_to_user": "yes"}, assessment_date=TODAY)
    f = evaluate(eu.rules[0], profile, "EU")
    assert f.state is ResultState.INSUFFICIENT_INFORMATION
    assert "is_ai_system" in f.missing_facts


def test_criminal_law_exception(eu, catalogue):
    f = run(eu, catalogue, authorised_for_criminal_law="yes")[ART50]
    assert f.state is ResultState.DOES_NOT_APPLY
    assert "crime" in f.reason


def test_not_an_ai_system_does_not_apply(eu, catalogue):
    findings = run(eu, catalogue, is_ai_system="no")
    assert findings and all(f.state is ResultState.DOES_NOT_APPLY for f in findings.values())


def test_reasons_use_plain_questions_not_fact_ids(eu, catalogue):
    f = run(eu, catalogue, is_ai_system="no")[ART50]
    assert "Is the product an AI system" in f.reason
    assert "is_ai_system" not in f.reason


def test_no_eu_link_does_not_apply(eu, catalogue):
    f = run(eu, catalogue, placed_on_eu_market="no", output_used_in_eu="no")[ART50]
    assert f.state is ResultState.DOES_NOT_APPLY


def test_one_company_two_roles_for_ai_literacy(eu, catalogue):
    findings = run(eu, catalogue)
    provider = findings["eu.art4.ai_literacy.provider"]
    deployer = findings["eu.art4.ai_literacy.deployer"]
    assert (provider.role, provider.state) == ("provider", ResultState.APPLIES)
    assert (deployer.role, deployer.state) == ("deployer", ResultState.APPLIES)


@pytest.mark.parametrize("obvious", ["yes", "no", "unknown"])
def test_art50_5_always_matches_art50_1(eu, catalogue, obvious):
    findings = run(eu, catalogue, ai_obvious_to_user=obvious)
    assert findings["eu.art50_5.notice_manner"].state == findings[ART50].state


def test_timing_in_operation_depends_on_assessment_date(eu, catalogue):
    before = run(eu, catalogue, when=date(2026, 8, 1), ai_obvious_to_user="no")[ART50]
    after = run(eu, catalogue, when=date(2026, 8, 2), ai_obvious_to_user="no")[ART50]
    assert before.in_operation is False
    assert after.in_operation is True


def test_a_no_wins_over_an_unknown(eu):
    profile = Profile(facts={"is_ai_system": "no"}, assessment_date=TODAY)
    assert evaluate(eu.rules[0], profile, "EU").state is ResultState.DOES_NOT_APPLY


def test_same_profile_same_findings(eu, catalogue):
    assert run(eu, catalogue) == run(eu, catalogue)


def test_profile_with_unknown_fact_is_rejected(eu, catalogue):
    profile = Profile(facts={"is_ai_sytem": "yes"}, assessment_date=TODAY)
    with pytest.raises(UnknownFactError):
        assess(profile, [eu], catalogue)


def test_flag_says_nothing_until_triggered(eu, catalogue):
    assert "eu.art50_2.output_marking" not in run(eu, catalogue)
    f = run(eu, catalogue, generates_synthetic_content="yes")["eu.art50_2.output_marking"]
    assert f.state is ResultState.NOT_COVERED


def test_emotion_recognition_is_flagged_not_covered(eu, catalogue):
    f = run(eu, catalogue, emotion_or_biometric_categorisation="yes")
    assert f["eu.art50_3.emotion_biometric_notice"].state is ResultState.NOT_COVERED


def test_risk_signal_goes_to_human_review_never_a_tier(eu, catalogue):
    f = run(eu, catalogue, risk_signal="yes")["eu.risk.screening"]
    assert f.state is ResultState.REQUIRES_HUMAN_REVIEW
    assert "eu.risk.screening" not in run(eu, catalogue, risk_signal="no")


# --- Checks on the rule data itself -------------------------------------------------


def test_every_fact_is_used_by_at_least_one_rule(catalogue, all_rules):
    used = set().union(*(r.fact_ids() for rs in all_rules for r in rs.rules))
    assert catalogue.ids - used == set()


def _write_rule(tmp_path, body):
    path = tmp_path / "bad.yaml"
    path.write_text(f"version: '1'\njurisdiction: EU\nrules:\n  - {body}\n", encoding="utf-8")
    return path


def test_rule_using_unknown_fact_is_rejected(tmp_path, catalogue, sources):
    bad = _write_rule(
        tmp_path,
        "{id: eu.x, version: '1', title: T, provision: P, source_id: eu-aia,"
        " requires: [is_ai_sytem]}",
    )
    with pytest.raises(ValueError, match="is_ai_sytem"):
        load_rules(bad, catalogue, sources)


def test_rule_citing_unknown_source_is_rejected(tmp_path, catalogue, sources):
    bad = _write_rule(
        tmp_path,
        "{id: eu.x, version: '1', title: T, provision: P, source_id: eu-blog,"
        " requires: [is_ai_system]}",
    )
    with pytest.raises(ValueError, match="not in the register"):
        load_rules(bad, catalogue, sources)


def test_guidance_cannot_decide_a_result(tmp_path, catalogue, sources):
    bad = _write_rule(
        tmp_path,
        "{id: eu.x, version: '1', title: T, provision: P, source_id: eu-guide-50,"
        " requires: [is_ai_system]}",
    )
    with pytest.raises(ValueError, match="cannot decide"):
        load_rules(bad, catalogue, sources)


def test_rule_ids_must_be_dotted():
    with pytest.raises(ValueError):
        Rule(id="Art50", version="1", title="T", provision="P", source_id="s", requires=["a"])


def test_flag_without_note_is_rejected():
    with pytest.raises(ValueError, match="flag needs"):
        Rule(
            id="eu.x",
            version="1",
            title="T",
            provision="P",
            source_id="s",
            requires=["a"],
            kind="flag",
            flag_state="NOT_COVERED",
        )


def test_pending_commencement_needs_not_covered_flag_without_date():
    with pytest.raises(ValueError, match="pending commencement"):
        Rule(
            id="lk.x",
            version="1",
            title="T",
            provision="P",
            source_id="s",
            requires=["a"],
            kind="flag",
            flag_state="NOT_COVERED",
            note="n",
            pending_commencement=True,
            applies_from=date(2027, 1, 1),
        )
