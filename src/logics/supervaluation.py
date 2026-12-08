"""Supervaluation: a sentence is true only if true on EVERY reasonable sharpening.

A "sharpening" picks one exact cutoff k: the predicate applies at steps
0..k and fails from step k+1 on. The admissible sharpenings are the cutoffs
inside the borderline zone (chain column `admissible_cutoff`).

    supertrue   -- true on every admissible sharpening   (truth = 1)
    superfalse  -- false on every admissible sharpening  (truth = 0)
    neither     -- true on some, false on others         (truth = NaN, a gap)

How it escapes the paradox: on every sharpening, exactly one tolerance
instance fails (the one at its cutoff). So the tolerance premise "for every
n, if n is a heap then n-1 is a heap" is superfalse, and the argument has a
false premise.

The cost: "there is a step where the predicate stops applying" is supertrue
(true on every sharpening), yet for each particular step, "it stops HERE" is
not supertrue. A true existential with no true instance is something classical
truth does not allow.
"""

import numpy as np

THEORY = "supervaluation"
GIVES_UP = "classical truth"
ESCAPE = "the tolerance premise is superfalse (it fails on every sharpening)"


def evaluate(chain):
    cutoffs = chain.loc[chain["admissible_cutoff"], "step"].to_numpy()

    results = chain.copy()

    # On sharpening k, "x_i is P" is true iff i <= k.
    # share_true = fraction of admissible sharpenings that make step i true.
    # (Supervaluation itself only cares whether this is 1, 0, or in between;
    #  the fraction is kept because it is handy for charts.)
    results["share_true"] = [np.mean(cutoffs >= i) for i in results["step"]]

    results["status"] = np.select(
        [results["share_true"] == 1, results["share_true"] == 0],
        ["supertrue", "superfalse"],
        default="neither",
    )
    results["truth"] = results["status"].map(
        {"supertrue": 1.0, "superfalse": 0.0, "neither": np.nan}
    )

    # Tolerance instance i: "if x_i is P then x_{i+1} is P".
    # It is false only on the sharpening whose cutoff is exactly i,
    # so it is "neither" if i is an admissible cutoff, otherwise supertrue.
    # (The final step has no successor, hence no instance.)
    results["tolerance_status"] = np.where(
        results["admissible_cutoff"], "neither", "supertrue"
    )
    results.loc[results.index[-1], "tolerance_status"] = None

    # Truth-value gaps are exactly the unsettled sentences.
    results["settled"] = results["status"] != "neither"
    results["theory"] = THEORY
    return results


def summarize(results):
    s = results["status"].value_counts()
    t = results["tolerance_status"].value_counts()
    return (
        f"sentences: {s.get('supertrue', 0)} supertrue, {s.get('neither', 0)} neither, "
        f"{s.get('superfalse', 0)} superfalse | tolerance instances: "
        f"{t.get('supertrue', 0)} supertrue, {t.get('neither', 0)} neither, 0 superfalse "
        f"| universal tolerance premise: superfalse"
    )
