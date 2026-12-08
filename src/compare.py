"""Compare the theories: one summary row per (predicate, theory)."""

import pandas as pd


def summary_table(all_results, logics):
    """Build the word x theory summary table.

    all_results: {theory name: combined results DataFrame}
    logics:      the logic modules, used for their GIVES_UP / ESCAPE text
    """
    rows = []
    for logic in logics:
        results = all_results[logic.THEORY]
        for name, r in results.groupby("predicate", sort=False):
            last = r.iloc[-1]
            rows.append({
                "predicate": name,
                "theory": logic.THEORY,
                "steps": len(r) - 1,
                # Truth of the absurd conclusion (NaN would mean a gap).
                "conclusion_truth": last["truth"],
                # Share of the chain with no plain, knowable verdict.
                # This is where each theory "puts" the vagueness.
                "unsettled_share": round(1 - r["settled"].mean(), 4),
                "escape": logic.ESCAPE,
                "gives_up": logic.GIVES_UP,
            })
    return pd.DataFrame(rows)
