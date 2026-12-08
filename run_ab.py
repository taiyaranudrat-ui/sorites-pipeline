"""A/B comparison of two configs:

    python run_ab.py                                   # predicates.yaml vs variants/strict.yaml
    python run_ab.py config/predicates.yaml my_b.yaml  # any two configs

Writes tables and a chart to results/ab/. Your main results are untouched.
"""

import sys
from pathlib import Path

from run_pipeline import LOGICS
from src import ab
from src.generate import load_config
from src.realdata import load_distribution
from src.visualize import plot_ab

OUT_DIR = Path("results") / "ab"
DEFAULT_A = "config/predicates.yaml"
DEFAULT_B = "config/variants/strict.yaml"


def main(path_a=DEFAULT_A, path_b=DEFAULT_B):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    label_a, label_b = Path(path_a).stem, Path(path_b).stem  # file names without .yaml
    config_a, config_b = load_config(path_a), load_config(path_b)
    print(f"A = {path_a}\nB = {path_b}")

    print("\n=== what's different in the configs ===")
    changes = ab.config_changes(config_a, config_b)
    print(changes.to_string(index=False) if len(changes) else "(nothing: A and B are identical)")

    results_a = ab.run_config(config_a, LOGICS)
    results_b = ab.run_config(config_b, LOGICS)

    print("\n=== share of chain unsettled ===")
    comparison = ab.compare_summaries(results_a, results_b, LOGICS)
    print(comparison[["predicate", "theory", "unsettled_share_A", "unsettled_share_B",
                      "unsettled_change", "note"]].to_string(index=False))

    print("\n=== epistemicism's hidden cutoff ===")
    cutoffs = ab.compare_cutoffs(results_a, results_b)
    print(cutoffs.to_string(index=False))

    poor = ab.compare_poor(config_a, config_b, load_distribution())
    if poor is not None:
        print("\n=== 'poor': people per zone (World Bank) ===")
        print(poor.to_string(index=False))
        poor.to_csv(OUT_DIR / "ab_poor.csv", index=False)

    changes.to_csv(OUT_DIR / "ab_config_changes.csv", index=False)
    comparison.to_csv(OUT_DIR / "ab_summary.csv", index=False)
    cutoffs.to_csv(OUT_DIR / "ab_cutoffs.csv", index=False)
    plot_ab(comparison, label_a, label_b, OUT_DIR / "ab_unsettled.png")
    print(f"\nsaved everything to {OUT_DIR}/")


if __name__ == "__main__":
    # sys.argv[1:] are the words typed after the script name, if any.
    main(*sys.argv[1:3])
