"""Fuzzy logic (Łukasiewicz): truth comes in degrees between 0 and 1.

Each tolerance premise "if step i applies, then step i+1 applies" is
*almost* true: we give it truth 1 - 1/N, where N is the number of steps.

Łukasiewicz modus ponens only guarantees a lower bound on the conclusion:

    truth(B) >= max(0, truth(A) + truth(A -> B) - 1)

Each step therefore loses 1/N of guaranteed truth. After all N steps the
guarantee has drained from 1 to 0, so the absurd conclusion is no longer
forced. The cost: modus ponens no longer preserves full truth, i.e. we give
up classical validity.
"""

THEORY = "fuzzy"
GIVES_UP = "classical validity"
ESCAPE = "each tolerance step is only nearly true, so guaranteed truth leaks away"


def evaluate(chain):
    """Guaranteed (lower-bound) truth of every sentence in the chain."""
    n_steps = len(chain) - 1
    # Near-perfect tolerance: each tiny step is "almost" truth-preserving.
    step_truth = 1 - 1 / n_steps

    truth = 1.0          # base premise is fully true
    bounds = [truth]
    for _ in range(n_steps):
        # Łukasiewicz modus ponens: the guarantee can only shrink.
        truth = max(0.0, truth + step_truth - 1)
        bounds.append(truth)

    results = chain.copy()
    # Round away float noise (e.g. 1e-16 instead of 0) for readable CSVs.
    results["truth"] = [round(b, 12) for b in bounds]
    results["tolerance_truth"] = step_truth
    # Only full truth (1) or full falsity (0) counts as a plain verdict.
    results["settled"] = results["truth"].isin([0.0, 1.0])
    results["theory"] = THEORY
    return results


def summarize(results):
    last = results.iloc[-1]
    return (f"each tolerance step has truth {results['tolerance_truth'].iloc[0]:.6f}; "
            f"guaranteed truth of conclusion = {last['truth']}")
