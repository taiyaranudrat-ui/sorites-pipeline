"""Real-data stage, tested on a small made-up distribution (no internet needed)."""

import pandas as pd
import pytest

from run_pipeline import LOGICS
from src.realdata import people_by_theory, share_below, zone_table


@pytest.fixture
def toy_dist():
    # 1,000 people: 10% below $1, 40% below $3, 70% below $8.3, 100% below $50.
    return pd.DataFrame({
        "poverty_line": [0.5, 1.0, 3.0, 8.3, 50.0],
        "share_below": [0.0, 0.1, 0.4, 0.7, 1.0],
        "population": 1000,
    })


def test_share_below_interpolates(toy_dist):
    assert share_below(toy_dist, 3.0) == pytest.approx(0.4)
    assert share_below(toy_dist, 2.0) == pytest.approx(0.25)  # halfway from $1 to $3


def test_zones_cover_everyone(toy_dist):
    zones = zone_table(toy_dist, 3.0, 8.3)
    assert zones["share"].tolist() == pytest.approx([0.4, 0.3, 0.3])
    assert zones["people"].sum() == 1000


def test_people_by_theory(toy_dist, real_chains):
    all_results = {logic.THEORY: logic.evaluate(real_chains["poor"]) for logic in LOGICS}
    people = people_by_theory(toy_dist, all_results).set_index("theory")

    # Everyone is counted exactly once under every theory.
    assert ((people["poor"] + people["unsettled"] + people["not_poor"]) == 1000).all()
    # Classical: the chain forces everyone up to $50 to be "poor".
    assert people.loc["classical", "poor"] == 1000
    # Supervaluation and epistemicism: unsettled = exactly the borderline zone.
    for theory in ["supervaluation", "epistemic"]:
        assert people.loc[theory, "unsettled"] == 300
