"""Shared fixtures: load the real catalogue, source register and rule files once."""

import pytest

from src.rules.catalogue import load_facts
from src.rules.engine import RULES_DIR, load_all_rules, load_rules
from src.rules.sources import load_sources


@pytest.fixture(scope="session")
def catalogue():
    return load_facts()


@pytest.fixture(scope="session")
def sources():
    return load_sources()


@pytest.fixture(scope="session")
def eu(catalogue, sources):
    return load_rules(RULES_DIR / "eu.yaml", catalogue, sources)


@pytest.fixture(scope="session")
def lk(catalogue, sources):
    return load_rules(RULES_DIR / "lk.yaml", catalogue, sources)


@pytest.fixture(scope="session")
def all_rules(catalogue, sources):
    return load_all_rules(catalogue, sources)
