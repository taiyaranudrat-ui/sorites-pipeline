"""Shared test fixtures: chains that every test file can use."""

from pathlib import Path

import pytest

from src.generate import build_all_chains, build_chain, load_config

CONFIG = Path(__file__).parent.parent / "config" / "predicates.yaml"


@pytest.fixture
def small_chain():
    """A tiny 20-step chain: quick to check by hand."""
    spec = {"unit": "grains", "start": 20, "end": 0, "step": 1, "borderline": [5, 10]}
    return build_chain("tiny heap", spec)


@pytest.fixture(scope="session")
def real_chains():
    """The chains from the real config (built once for the whole test run)."""
    return build_all_chains(load_config(CONFIG))
