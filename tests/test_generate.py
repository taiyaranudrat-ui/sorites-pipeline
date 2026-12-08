import pytest

from src.generate import build_chain


def test_chain_runs_downward():
    chain = build_chain("heap", {"unit": "grains", "start": 5, "end": 0, "step": 1})
    assert chain["value"].tolist() == [5, 4, 3, 2, 1, 0]


def test_chain_runs_upward():
    # "poor": the clearly-true end is the LOW number.
    chain = build_chain("poor", {"unit": "USD", "start": 0.5, "end": 1.0, "step": 0.1})
    assert chain["value"].tolist() == [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]


def test_no_float_drift(real_chains):
    # 0.5 + 25 steps of 0.1 must be exactly 3.0, not 2.9999999999999996.
    poor = real_chains["poor"]
    assert 3.0 in poor["value"].tolist()
    assert poor["value"].iloc[-1] == 50.0


def test_step_must_divide_range():
    with pytest.raises(ValueError):
        build_chain("bad", {"unit": "x", "start": 0, "end": 1, "step": 0.3})


def test_borderline_marks_admissible_cutoffs(small_chain):
    admissible = small_chain.loc[small_chain["admissible_cutoff"], "value"]
    assert admissible.tolist() == [10, 9, 8, 7, 6, 5]


def test_default_borderline_is_middle_third():
    chain = build_chain("x", {"unit": "x", "start": 0, "end": 30, "step": 1})
    admissible = chain.loc[chain["admissible_cutoff"], "value"]
    assert (admissible.min(), admissible.max()) == (10, 20)
