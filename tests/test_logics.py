"""Checks that every logic module behaves as its theory says it should."""

import numpy as np
import pytest
from sympy import And, Implies, Not, symbols
from sympy.logic.inference import satisfiable

from run_pipeline import LOGICS
from src.logics import classical, epistemic, fuzzy, supervaluation


# ---------- shared interface: true for every theory ----------

@pytest.mark.parametrize("logic", LOGICS, ids=lambda m: m.THEORY)
def test_interface(logic, small_chain):
    for attr in ["THEORY", "GIVES_UP", "ESCAPE", "evaluate", "summarize"]:
        assert hasattr(logic, attr), f"{logic.THEORY} is missing {attr}"

    results = logic.evaluate(small_chain)
    assert len(results) == len(small_chain)
    assert {"truth", "settled", "theory"} <= set(results.columns)
    # Truth is a degree in [0, 1], or NaN for a truth-value gap.
    truth = results["truth"].dropna()
    assert ((truth >= 0) & (truth <= 1)).all()
    assert isinstance(logic.summarize(results), str)


@pytest.mark.parametrize("logic", LOGICS, ids=lambda m: m.THEORY)
def test_base_premise_is_true(logic, real_chains):
    # Every theory agrees the clear case (e.g. 10,000 grains) is a heap.
    for chain in real_chains.values():
        assert logic.evaluate(chain)["truth"].iloc[0] == 1.0


# ---------- classical ----------

@pytest.mark.parametrize("n", [1, 2, 5, 10, 20])
def test_classical_always_finds_sorites_valid(n):
    assert classical.is_sorites_valid(n)


def test_sat_check_can_detect_invalid_argument():
    # Guard against a checker that says "valid" no matter what:
    # remove one tolerance premise and a counterexample must exist.
    P = symbols("P0:4")
    premises = [P[0], Implies(P[0], P[1]), Implies(P[2], P[3])]  # P1 -> P2 missing
    assert satisfiable(And(*premises, Not(P[3]))) is not False


def test_classical_forces_absurd_conclusion(real_chains):
    for chain in real_chains.values():
        assert classical.evaluate(chain)["truth"].iloc[-1] == 1.0


# ---------- fuzzy ----------

def test_fuzzy_truth_is_non_increasing(real_chains):
    for chain in real_chains.values():
        truth = fuzzy.evaluate(chain)["truth"]
        assert truth.is_monotonic_decreasing  # pandas: "never goes up"


def test_fuzzy_matches_closed_form(small_chain):
    # After k steps of size 1/N the guaranteed truth is 1 - k/N.
    results = fuzzy.evaluate(small_chain)
    n = len(small_chain) - 1
    expected = 1 - results["step"] / n
    assert np.allclose(results["truth"], expected)


def test_fuzzy_conclusion_drains_to_zero(real_chains):
    for chain in real_chains.values():
        assert fuzzy.evaluate(chain)["truth"].iloc[-1] == 0.0


# ---------- supervaluation ----------

def test_supervaluation_statuses_are_in_order(small_chain):
    # Walking down the chain: supertrue, then neither, then superfalse. Never back.
    order = {"supertrue": 0, "neither": 1, "superfalse": 2}
    ranks = supervaluation.evaluate(small_chain)["status"].map(order)
    assert ranks.is_monotonic_increasing


def test_no_tolerance_instance_is_superfalse(real_chains):
    # Each instance fails on at most ONE sharpening, so none is false on all of them...
    for chain in real_chains.values():
        statuses = supervaluation.evaluate(chain)["tolerance_status"].dropna()
        assert "superfalse" not in set(statuses)


def test_universal_tolerance_premise_is_superfalse(small_chain):
    # ...yet on EVERY sharpening, some instance fails, so the universal premise
    # "every step is tolerant" is false on all of them.
    for k in small_chain.loc[small_chain["admissible_cutoff"], "step"]:
        truth_on_k = small_chain["step"] <= k
        instance_holds = [not truth_on_k[i] or truth_on_k[i + 1]
                          for i in range(len(small_chain) - 1)]
        assert not all(instance_holds)


# ---------- epistemic ----------

def test_epistemic_truth_is_bivalent(real_chains):
    for chain in real_chains.values():
        assert set(epistemic.evaluate(chain)["truth"]) == {0.0, 1.0}


def test_exactly_one_false_tolerance_instance(real_chains):
    for chain in real_chains.values():
        results = epistemic.evaluate(chain)
        assert (results["tolerance_true"] == False).sum() == 1  # noqa: E712


def test_false_instance_is_unknowable(real_chains):
    for chain in real_chains.values():
        results = epistemic.evaluate(chain)
        false_row = results[results["tolerance_true"] == False]  # noqa: E712
        assert false_row["knowledge"].iloc[0] == "unknown"


def test_hidden_cutoff_is_reproducible(small_chain):
    assert epistemic.hidden_cutoff(small_chain) == epistemic.hidden_cutoff(small_chain)


# ---------- the two theories agree on what is settled ----------

def test_epistemic_and_supervaluation_settle_the_same_sentences(real_chains):
    # A claim made in the paper: they differ on truth, not on what is settled.
    for chain in real_chains.values():
        ep = epistemic.evaluate(chain)["settled"]
        sv = supervaluation.evaluate(chain)["settled"]
        assert (ep == sv).all()
