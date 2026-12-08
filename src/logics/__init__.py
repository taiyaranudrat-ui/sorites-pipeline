"""Theories of vagueness.

Every logic module in this package shares one interface, so new theories
can be plugged into run_pipeline.py without changing anything else:

    THEORY = "name"                     # short label used in output files
    GIVES_UP = "..."                    # what the theory sacrifices (for the summary table)
    ESCAPE = "..."                      # how it blocks the paradox, in one line
    evaluate(chain) -> DataFrame        # chain from src.generate.build_chain
    summarize(results) -> str           # one-line verdict for the console

The returned table keeps the chain's columns (predicate, unit, step, value,
admissible_cutoff) and adds at least:

    truth   -- a number in [0, 1]: what this theory says about
               "the predicate applies at this step". NaN means a
               truth-value gap (neither true nor false).
    settled -- True where the theory gives a plain, knowable true/false
               verdict (no degree, no gap, no hidden fact)
    theory  -- the THEORY label
"""
