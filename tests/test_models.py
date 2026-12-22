from datetime import date

import pytest
from pydantic import ValidationError

from src.rules.models import Answer, Finding, Profile, ResultState, Role

TODAY = date(2026, 12, 22)
BASE = {
    "rule_id": "eu.art50_1.interaction_disclosure",
    "rule_version": "1",
    "jurisdiction": "EU",
    "provision": "AI Act Art. 50(1)",
    "source_id": "eu-aia",
    "role": Role.PROVIDER,
    "reason": "Interacts directly with people in the EU.",
}


def test_unanswered_fact_is_unknown_not_no():
    profile = Profile(facts={"is_ai_system": "yes"}, assessment_date=TODAY)
    assert profile.answer("is_ai_system") is Answer.YES
    assert profile.answer("interacts_with_people") is Answer.UNKNOWN


def test_profile_rejects_bad_answer_and_bad_fact_id():
    with pytest.raises(ValidationError):
        Profile(facts={"is_ai_system": "maybe"}, assessment_date=TODAY)
    with pytest.raises(ValidationError):
        Profile(facts={"Is AI?": "yes"}, assessment_date=TODAY)


def test_profile_is_read_only():
    profile = Profile(facts={}, assessment_date=TODAY)
    with pytest.raises(ValidationError):
        profile.confirmed = True


def test_applies_finding_is_valid():
    finding = Finding(**BASE, state=ResultState.APPLIES, applies_from=date(2026, 8, 2))
    assert finding.state == "APPLIES"


def test_insufficient_information_must_name_missing_facts():
    with pytest.raises(ValidationError):
        Finding(**BASE, state=ResultState.INSUFFICIENT_INFORMATION)
    ok = Finding(
        **BASE,
        state=ResultState.INSUFFICIENT_INFORMATION,
        missing_facts=("ai_obvious_to_user",),
    )
    assert ok.missing_facts == ("ai_obvious_to_user",)


def test_other_states_cannot_list_missing_facts():
    with pytest.raises(ValidationError):
        Finding(**BASE, state=ResultState.APPLIES, missing_facts=("x",))


def test_pending_commencement_only_on_not_covered_without_date():
    Finding(**BASE, state=ResultState.NOT_COVERED, pending_commencement=True)
    with pytest.raises(ValidationError):
        Finding(**BASE, state=ResultState.APPLIES, pending_commencement=True)
    with pytest.raises(ValidationError):
        Finding(
            **BASE,
            state=ResultState.NOT_COVERED,
            pending_commencement=True,
            applies_from=date(2027, 1, 1),
        )


def test_in_operation_needs_a_start_date():
    with pytest.raises(ValidationError):
        Finding(**BASE, state=ResultState.APPLIES, in_operation=True)
