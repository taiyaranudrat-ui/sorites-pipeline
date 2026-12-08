"""A/B comparison: run every theory on two configs and line the results up.

Useful for "what changes if...?" questions: a different borderline zone,
a new word, a finer step. Nothing is written to results/ except results/ab/.
"""

import pandas as pd

from src.compare import summary_table
from src.generate import borderline_range, build_all_chains
from src.realdata import zone_table


def run_config(config, logics):
    """Every theory on every word of one config -> {theory: results table}."""
    chains = build_all_chains(config)
    return {
        logic.THEORY: pd.concat([logic.evaluate(c) for c in chains.values()],
                                ignore_index=True)
        for logic in logics
    }


def config_changes(config_a, config_b):
    """One row per setting that differs between A and B (or exists in only one)."""
    rows = []
    for word in dict.fromkeys([*config_a, *config_b]):  # keeps order, no repeats
        a, b = config_a.get(word), config_b.get(word)
        if a is None or b is None:
            rows.append({"word": word, "setting": "(whole word)",
                         "A": "-" if a is None else "present",
                         "B": "-" if b is None else "present"})
            continue
        for key in dict.fromkeys([*a, *b]):
            if a.get(key) != b.get(key):
                rows.append({"word": word, "setting": key,
                             "A": str(a.get(key, "-")), "B": str(b.get(key, "-"))})
    return pd.DataFrame(rows, columns=["word", "setting", "A", "B"])


def compare_summaries(results_a, results_b, logics):
    """Word x theory table with A, B and the change in each key number."""
    a = summary_table(results_a, logics)
    b = summary_table(results_b, logics)
    keys = ["predicate", "theory"]
    cols = ["unsettled_share", "conclusion_truth"]
    merged = a[keys + cols].merge(b[keys + cols], on=keys, how="outer",
                                  suffixes=("_A", "_B"), indicator=True)
    merged["unsettled_change"] = (merged["unsettled_share_B"]
                                  - merged["unsettled_share_A"]).round(4)
    merged["note"] = merged["_merge"].map(
        {"left_only": "only in A", "right_only": "only in B", "both": ""})

    # merge() sorts alphabetically; put rows back in config order (A's words
    # first, then any new in B) and the usual theory order.
    word_order = list(dict.fromkeys([*a["predicate"], *b["predicate"]]))
    theory_order = [logic.THEORY for logic in logics]
    merged["_w"] = merged["predicate"].map(word_order.index)
    merged["_t"] = merged["theory"].map(theory_order.index)
    merged = merged.sort_values(["_w", "_t"]).reset_index(drop=True)
    return merged.drop(columns=["_merge", "_w", "_t"])


def compare_cutoffs(results_a, results_b):
    """Epistemicism's hidden cutoff for each word under A and under B."""
    def cutoffs(results):
        ep = results["epistemic"]
        return ep[ep["is_hidden_cutoff"]].set_index("predicate")["value"]

    both = pd.concat({"cutoff_A": cutoffs(results_a), "cutoff_B": cutoffs(results_b)}, axis=1)
    return both.reset_index()


def compare_poor(config_a, config_b, dist):
    """World Bank people per zone for 'poor' under A and B (if both have 'poor')."""
    if dist is None or "poor" not in config_a or "poor" not in config_b:
        return None
    za = zone_table(dist, *borderline_range(config_a["poor"]))
    zb = zone_table(dist, *borderline_range(config_b["poor"]))
    out = pd.DataFrame({
        "zone": ["clearly poor", "borderline", "clearly not poor"],
        "people_A": za["people"], "people_B": zb["people"],
    })
    out["change"] = out["people_B"] - out["people_A"]
    return out
