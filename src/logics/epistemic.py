"""Epistemicism: there IS a sharp cutoff; we just can't know where it is.

Truth stays fully classical: every sentence is plainly true or false. Somewhere
in the borderline zone sits one hidden cutoff k. "x_i is P" is true for
i <= k and false after. So exactly ONE tolerance instance is false (the one at
step k), and the paradox is blocked by an ordinary false premise.

Knowledge (a simple margin-for-error model, after Williamson): we only know
"x_i is P" if it would stay true wherever in the borderline zone the cutoff
turned out to be. Our evidence can't tell those candidates apart, so:

    known true   -- true for every candidate cutoff
    known false  -- false for every candidate cutoff
    unknown      -- depends on where the hidden cutoff is

The cost: the false tolerance instance always sits in the "unknown" zone,
so nothing we could observe singles it out. We give up knowledge of the
very fact that resolves the paradox.
"""

import random

import numpy as np

THEORY = "epistemic"
GIVES_UP = "knowledge"
ESCAPE = "one tolerance instance is plainly false, but we cannot know which"
SEED = 42  # fixed so the "hidden" cutoff is the same on every run


def hidden_cutoff(chain, seed=SEED):
    """Pick the secret last step where the predicate applies.

    The seed includes the predicate name so each word gets its own cutoff,
    but the result is reproducible.
    """
    candidates = chain.loc[chain["admissible_cutoff"], "step"].tolist()
    rng = random.Random(f"{seed}-{chain['predicate'].iloc[0]}")
    return rng.choice(candidates)


def evaluate(chain):
    k = hidden_cutoff(chain)
    candidates = chain.loc[chain["admissible_cutoff"], "step"]
    first, last = candidates.min(), candidates.max()

    results = chain.copy()
    step = results["step"]

    # Bivalent truth from the god's-eye view: 1 up to the cutoff, 0 after.
    results["truth"] = (step <= k).astype(float)

    # Tolerance instance i is false exactly when step i is the cutoff.
    # dtype=object lets the column hold True/False plus None for the last step,
    # which has no successor and so no tolerance instance.
    results["tolerance_true"] = (step != k).astype(object)
    results.loc[results.index[-1], "tolerance_true"] = None

    # What we can know: only what holds for every candidate cutoff.
    results["knowledge"] = np.select(
        [step <= first, step > last],
        ["known true", "known false"],
        default="unknown",
    )

    results["is_hidden_cutoff"] = step == k
    # Every sentence has a truth value, but only known ones count as settled for us.
    results["settled"] = results["knowledge"] != "unknown"
    results["theory"] = THEORY
    return results


def summarize(results):
    cut = results[results["is_hidden_cutoff"]].iloc[0]
    nxt = results.loc[cut.name + 1]
    false_instances = results[results["tolerance_true"] == False]  # noqa: E712
    knowable = (false_instances["knowledge"] != "unknown").sum()
    n_candidates = int(results["admissible_cutoff"].sum())
    return (
        f"hidden cutoff between {cut['value']} and {nxt['value']} {cut['unit']} | "
        f"false tolerance instances: {len(false_instances)} (knowable: {knowable}) | "
        f"{n_candidates} candidate cutoffs fit everything we can know"
    )
