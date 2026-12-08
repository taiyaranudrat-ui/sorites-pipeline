"""Regression (snapshot) tests: key results must not change by accident.

The numbers are compared to saved copies in tests/snapshots/. If you change
something ON PURPOSE (a new borderline zone, say), refresh the snapshots:

    UPDATE_SNAPSHOTS=1 python -m pytest -m snapshot

then look at the snapshot diff in git before committing it.
"""

import os
from pathlib import Path

import pandas as pd
import pytest

from run_pipeline import LOGICS
from src.compare import summary_table
from src.generate import borderline_range, load_config
from src.realdata import load_distribution, people_by_theory, zone_table
from tests.conftest import CONFIG

pytestmark = pytest.mark.snapshot
SNAPSHOTS = Path(__file__).parent / "snapshots"


def check_snapshot(df, name):
    path = SNAPSHOTS / name
    if os.environ.get("UPDATE_SNAPSHOTS") or not path.exists():
        df.to_csv(path, index=False)
        pytest.skip(f"snapshot {name} written; rerun to compare")
    expected = pd.read_csv(path)
    # Round-trip through CSV so both sides have the same types.
    actual = pd.read_csv(pd.io.common.StringIO(df.to_csv(index=False)))
    pd.testing.assert_frame_equal(actual, expected, check_exact=False, rtol=1e-9)


@pytest.fixture(scope="module")
def all_results(real_chains):
    return {
        logic.THEORY: pd.concat([logic.evaluate(c) for c in real_chains.values()],
                                ignore_index=True)
        for logic in LOGICS
    }


def test_summary_snapshot(all_results):
    summary = summary_table(all_results, LOGICS)
    check_snapshot(summary, "summary.csv")


def test_epistemic_cutoffs_snapshot(all_results):
    ep = all_results["epistemic"]
    cutoffs = ep[ep["is_hidden_cutoff"]][["predicate", "step", "value"]]
    check_snapshot(cutoffs, "epistemic_cutoffs.csv")


@pytest.fixture(scope="module")
def dist():
    d = load_distribution()
    if d is None:
        pytest.skip("World Bank data not downloaded")
    return d


def test_poor_zones_snapshot(dist):
    lo, hi = borderline_range(load_config(CONFIG)["poor"])
    check_snapshot(zone_table(dist, lo, hi), "poor_zones.csv")


def test_poor_people_snapshot(dist, all_results):
    check_snapshot(people_by_theory(dist, all_results), "poor_people_by_theory.csv")
