"""End-to-end tests: run the real pipeline, exactly as `python run_pipeline.py` does,
but write its output into a temporary folder so results/ is untouched."""

import pandas as pd
import pytest

import run_pipeline
from src.generate import load_config

pytestmark = pytest.mark.e2e

EXPECTED = [
    "classical.csv", "fuzzy.csv", "supervaluation.csv", "epistemic.csv",
    "summary.csv", "theories_side_by_side.png", "unsettled_heatmap.png",
    "poor_zones.csv", "poor_people_by_theory.csv",
    "poor_distribution.png", "poor_verdicts_by_theory.png",
]


def test_pipeline_writes_every_output(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_pipeline, "RESULTS_DIR", tmp_path)
    run_pipeline.main()

    for name in EXPECTED:
        path = tmp_path / name
        assert path.exists() and path.stat().st_size > 0, f"missing {name}"

    # Every theory reports on every word (counted from the config, so adding
    # a word or a theory doesn't break this test).
    summary = pd.read_csv(tmp_path / "summary.csv")
    n_words = len(load_config())
    assert len(summary) == n_words * len(run_pipeline.LOGICS)

    out = capsys.readouterr().out
    for logic in run_pipeline.LOGICS:
        assert f"=== {logic.THEORY} ===" in out


def test_pipeline_skips_real_data_when_missing(tmp_path, monkeypatch, capsys):
    # Pretend the World Bank file was never downloaded.
    monkeypatch.setattr(run_pipeline, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(run_pipeline, "load_distribution", lambda: None)
    run_pipeline.main()

    assert "Skipping" in capsys.readouterr().out
    assert (tmp_path / "summary.csv").exists()
    assert not (tmp_path / "poor_zones.csv").exists()


def test_experiments_write_every_output(tmp_path, monkeypatch):
    import run_experiments

    monkeypatch.setattr(run_experiments, "OUT_DIR", tmp_path)
    run_experiments.main()
    for name in ["borderline_width.csv", "borderline_width.png", "step_size.csv",
                 "extra_words.csv", "extra_words_heatmap.png"]:
        assert (tmp_path / name).exists(), f"missing {name}"

    # A claim from the experiments: fuzzy's conclusion is 0 at EVERY step size.
    steps = pd.read_csv(tmp_path / "step_size.csv")
    assert (steps.loc[steps["theory"] == "fuzzy", "conclusion_truth"] == 0).all()
