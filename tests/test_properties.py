"""Property-based tests: claims that must hold for EVERY Sorites chain.

Instead of a few hand-picked examples, Hypothesis generates hundreds of
random chains (any direction, length, step size and borderline zone) and
checks each claim on all of them. If one fails, it shrinks the input to
the simplest failing case and reports it.
"""

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from sympy import And, Implies, Not, symbols
from sympy.logic.inference import satisfiable

from src.generate import build_chain
from src.logics import classical, epistemic, fuzzy, supervaluation

pytestmark = pytest.mark.property


@st.composite
def chain_specs(draw):
    """A random but valid predicate config.

    We draw the NUMBER of steps first and build `end` from it, so the step
    always divides the range (exactly what a real config must satisfy).
    """
    n_steps = draw(st.integers(min_value=3, max_value=300))  # 3+ so the zone fits inside
    step = draw(st.sampled_from([0.1, 0.25, 0.5, 1, 2, 5]))
    start = draw(st.integers(min_value=0, max_value=1000))
    direction = draw(st.sampled_from([1, -1]))  # up like "poor", down like "heap"
    end = round(start + direction * n_steps * step, 6)
    # Borderline zone: two distinct interior steps, in either order.
    i, j = draw(st.lists(st.integers(1, n_steps - 1), min_size=2, max_size=2, unique=True))
    lo, hi = (round(start + direction * k * step, 6) for k in (i, j))
    return {"unit": "u", "start": start, "end": end, "step": step, "borderline": [lo, hi]}


def chains():
    return chain_specs().map(lambda spec: build_chain("random", spec))


# ---------- generate ----------

@given(chain_specs())
def test_chain_goes_from_start_to_end(spec):
    chain = build_chain("random", spec)
    assert chain["value"].iloc[0] == spec["start"]
    assert chain["value"].iloc[-1] == pytest.approx(spec["end"])
    # Steps are evenly spaced, with no float drift piling up.
    assert np.allclose(np.abs(np.diff(chain["value"])), spec["step"])


@given(chains())
def test_borderline_is_one_unbroken_stretch(chain):
    steps = chain.loc[chain["admissible_cutoff"], "step"]
    assert len(steps) >= 2
    assert (np.diff(steps) == 1).all()


# ---------- classical ----------

@given(st.integers(min_value=1, max_value=12))
def test_classical_valid_for_any_length(n):
    assert classical.is_sorites_valid(n)


@settings(max_examples=50)
@given(st.integers(min_value=2, max_value=10), st.data())
def test_dropping_any_tolerance_premise_breaks_validity(n, data):
    # Every single tolerance premise is needed: remove any one and the
    # absurd conclusion no longer follows.
    drop = data.draw(st.integers(0, n - 1))
    P = symbols(f"P0:{n + 1}")
    tolerance = [Implies(P[i], P[i + 1]) for i in range(n) if i != drop]
    assert satisfiable(And(P[0], *tolerance, Not(P[n]))) is not False


# ---------- fuzzy ----------

@given(chains())
def test_fuzzy_drains_linearly_from_1_to_0(chain):
    truth = fuzzy.evaluate(chain)["truth"]
    n = len(chain) - 1
    assert truth.is_monotonic_decreasing
    assert np.allclose(truth, 1 - np.arange(n + 1) / n)
    assert truth.iloc[-1] == 0.0


# ---------- supervaluation ----------

@given(chains())
def test_supervaluation_gap_is_borderline_minus_one(chain):
    # The gap holds every admissible cutoff except the first one
    # (the first is still true on every sharpening).
    results = supervaluation.evaluate(chain)
    n_gap = (results["status"] == "neither").sum()
    assert n_gap == chain["admissible_cutoff"].sum() - 1


@given(chains())
def test_every_sharpening_falsifies_tolerance(chain):
    for k in chain.loc[chain["admissible_cutoff"], "step"]:
        truth = (chain["step"] <= k).to_numpy()
        failures = truth[:-1] & ~truth[1:]  # P(i) true but P(i+1) false
        assert failures.sum() == 1  # exactly one, right at the cutoff


# ---------- epistemic ----------

@given(chains())
def test_epistemic_single_unknowable_false_instance(chain):
    results = epistemic.evaluate(chain)
    false_rows = results[results["tolerance_true"] == False]  # noqa: E712
    assert len(false_rows) == 1
    assert false_rows["knowledge"].iloc[0] == "unknown"
    assert false_rows["admissible_cutoff"].iloc[0]


@given(chains())
def test_epistemic_and_supervaluation_agree_on_settledness(chain):
    ep = epistemic.evaluate(chain)["settled"]
    sv = supervaluation.evaluate(chain)["settled"]
    assert (ep == sv).all()
