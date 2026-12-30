"""Check the answer key for fact extraction. A wrong key would make every later score wrong."""

import pytest
import yaml

from src.config import PROJECT_ROOT
from src.rules.catalogue import load_facts

CASES = yaml.safe_load(
    (PROJECT_ROOT / "evaluation" / "extraction_cases.yaml").read_text(encoding="utf-8")
)["cases"]
FACT_IDS = load_facts().ids

each_case = pytest.mark.parametrize("case", CASES, ids=lambda case: case["id"])


def label(case, fact_id):
    if fact_id in case["facts_yes"]:
        return "yes"
    return "no" if fact_id in case["facts_no"] else "unknown"


def test_case_ids_are_unique():
    ids = [case["id"] for case in CASES]
    assert len(ids) == len(set(ids))


@each_case
def test_case_has_a_description_and_a_known_split(case):
    assert case["description"].strip()
    assert case["split"] in {"dev", "test"}


@each_case
def test_every_label_is_a_real_fact(case):
    used = {*case["facts_yes"], *case["facts_no"], *case["first_labels"]}
    assert used <= FACT_IDS, f"not in rules/facts.yaml: {sorted(used - FACT_IDS)}"


@each_case
def test_no_fact_is_labelled_twice(case):
    labelled = case["facts_yes"] + case["facts_no"]
    assert len(labelled) == len(set(labelled))


@each_case
def test_first_labels_only_lists_labels_that_changed(case):
    for fact_id, first in case["first_labels"].items():
        assert first in {"yes", "no", "unknown"}
        assert first != label(case, fact_id), f"{fact_id} did not change"
