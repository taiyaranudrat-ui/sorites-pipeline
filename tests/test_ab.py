"""A/B comparison: identical configs change nothing; differences are found."""

import pytest

import run_ab
from run_pipeline import LOGICS
from src import ab
from src.generate import load_config
from tests.conftest import CONFIG


@pytest.fixture(scope="module")
def config():
    return load_config(CONFIG)


def test_identical_configs_change_nothing(config):
    results = ab.run_config(config, LOGICS)
    comparison = ab.compare_summaries(results, results, LOGICS)
    assert ab.config_changes(config, config).empty
    assert (comparison["unsettled_change"] == 0).all()
    assert (comparison["note"] == "").all()


def test_new_word_is_flagged_only_in_b(config):
    config_b = {**config, "old": {"unit": "years", "start": 95, "end": 20, "step": 1,
                                  "borderline": [55, 75]}}
    changes = ab.config_changes(config, config_b)
    assert changes.iloc[0].to_dict() == {"word": "old", "setting": "(whole word)",
                                         "A": "-", "B": "present"}
    comparison = ab.compare_summaries(ab.run_config(config, LOGICS),
                                      ab.run_config(config_b, LOGICS), LOGICS)
    assert set(comparison.loc[comparison["predicate"] == "old", "note"]) == {"only in B"}


def test_narrower_borderline_shrinks_unsettled_share(config):
    config_b = {**config, "tall": {**config["tall"], "borderline": [175, 180]}}
    comparison = ab.compare_summaries(ab.run_config(config, LOGICS),
                                      ab.run_config(config_b, LOGICS), LOGICS)
    row = comparison[(comparison["predicate"] == "tall")
                     & (comparison["theory"] == "supervaluation")].iloc[0]
    assert row["unsettled_change"] < 0


@pytest.mark.e2e
def test_run_ab_writes_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(run_ab, "OUT_DIR", tmp_path)
    run_ab.main()
    for name in ["ab_config_changes.csv", "ab_summary.csv", "ab_cutoffs.csv", "ab_unsettled.png"]:
        assert (tmp_path / name).exists(), f"missing {name}"
