"""Classical logic: the Sorites argument is valid, so the absurd conclusion follows.

We check validity with a SAT solver: an argument is valid exactly when
"all premises true AND conclusion false" is impossible (unsatisfiable).

We only check a small chain (SMALL_N steps). That is enough because
every Sorites chain has the same shape no matter how long it is; going from
N to N+1 steps just adds one more modus ponens (a proof by induction).
Running SAT on 10,000 variables would prove nothing new.
"""

from sympy import And, Implies, Not, symbols
from sympy.logic.inference import satisfiable

THEORY = "classical"
GIVES_UP = "nothing (so it must accept the absurd conclusion)"
ESCAPE = "it doesn't: every premise is true and the argument is valid"
SMALL_N = 10


def is_sorites_valid(n=SMALL_N):
    """Return True if the n-step Sorites argument is classically valid."""
    # P[i] means "the predicate applies at step i" (step 0 = clearly applies).
    P = symbols(f"P0:{n + 1}")

    base = P[0]                                            # e.g. 10000 grains is a heap
    tolerance = [Implies(P[i], P[i + 1]) for i in range(n)]  # if step i, then step i+1
    conclusion = P[n]                                      # e.g. 0 grains is a heap

    # Look for a counterexample: premises true but conclusion false.
    # satisfiable() returns False when no such assignment exists.
    counterexample = satisfiable(And(base, *tolerance, Not(conclusion)))
    return counterexample is False


def evaluate(chain):
    """Classical verdict on every sentence in the chain.

    Since the argument is valid and we accept the premises, classical logic
    forces EVERY step to be true (truth = 1.0), including the absurd last one.
    """
    n = min(SMALL_N, len(chain) - 1)
    valid = is_sorites_valid(n)

    results = chain.copy()
    # If the argument were somehow invalid, nothing past the base premise
    # would be forced, so we'd mark the rest as unknown (NaN).
    results["truth"] = 1.0 if valid else float("nan")
    results.loc[0, "truth"] = 1.0  # the base premise is accepted either way
    results["valid"] = valid
    # Classical logic gives a plain verdict everywhere.
    results["settled"] = True
    results["theory"] = THEORY
    return results


def summarize(results):
    last = results.iloc[-1]
    return (f"valid={bool(last['valid'])}; conclusion "
            f"'{last['value']} {last['unit']}' forced true (truth={last['truth']})")
