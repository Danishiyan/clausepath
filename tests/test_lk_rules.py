from datetime import date

from src.rules.engine import assess
from src.rules.models import Profile, ResultState

TODAY = date(2026, 12, 22)

# Persona #1, Sri Lanka side: Colombo company, chat text sent to a foreign LLM API.
PERSONA = {
    "processes_personal_data": "yes",
    "decides_purpose_and_means": "yes",
    "processing_in_sri_lanka": "yes",
    "domiciled_in_sri_lanka": "yes",
    "uses_processors": "yes",
    "data_leaves_sri_lanka": "yes",
}


def run(lk, catalogue, when=TODAY, **changes):
    profile = Profile(facts={**PERSONA, **changes}, assessment_date=when)
    return {f.rule_id: f for f in assess(profile, [lk], catalogue)}


def test_duties_apply_from_2027_but_not_yet_today(lk, catalogue):
    f = run(lk, catalogue)["lk.part1.processing_obligations"]
    assert f.state is ResultState.APPLIES
    assert f.applies_from == date(2027, 1, 1)
    assert f.in_operation is False


def test_duties_are_in_operation_at_launch(lk, catalogue):
    f = run(lk, catalogue, when=date(2027, 1, 15))["lk.part1.processing_obligations"]
    assert f.in_operation is True


def test_processor_arrangement_applies(lk, catalogue):
    assert run(lk, catalogue)["lk.part3.processor_arrangement"].state is ResultState.APPLIES


def test_foreign_llm_api_transfer_goes_to_human_review(lk, catalogue):
    f = run(lk, catalogue)["lk.s26.cross_border"]
    assert f.state is ResultState.REQUIRES_HUMAN_REVIEW
    assert "s.26" in f.reason


def test_part2_and_part7_are_pending_commencement(lk, catalogue):
    findings = run(lk, catalogue)
    for rule_id in ("lk.part2.data_subject_rights", "lk.part7.penalties"):
        f = findings[rule_id]
        assert f.state is ResultState.NOT_COVERED
        assert f.pending_commencement and f.applies_from is None and f.in_operation is None


def test_foreign_company_targeting_sri_lanka_is_in_scope(lk, catalogue):
    f = run(
        lk,
        catalogue,
        processing_in_sri_lanka="no",
        domiciled_in_sri_lanka="no",
        incorporated_in_sri_lanka="no",
        offers_to_people_in_sri_lanka="yes",
    )["lk.part1.processing_obligations"]
    assert f.state is ResultState.APPLIES


def test_no_sri_lanka_link_does_not_apply(lk, catalogue):
    f = run(
        lk,
        catalogue,
        processing_in_sri_lanka="no",
        domiciled_in_sri_lanka="no",
        incorporated_in_sri_lanka="no",
        offers_to_people_in_sri_lanka="no",
        monitors_people_in_sri_lanka="no",
    )["lk.part1.processing_obligations"]
    assert f.state is ResultState.DOES_NOT_APPLY


def test_no_personal_data_means_no_pdpa_findings_apply(lk, catalogue):
    findings = run(lk, catalogue, processes_personal_data="no")
    assert "lk.part2.data_subject_rights" not in findings
    assert all(f.state is ResultState.DOES_NOT_APPLY for f in findings.values())
