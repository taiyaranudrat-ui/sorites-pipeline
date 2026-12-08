"""Run the whole Sorites pipeline with one command:

    python run_pipeline.py

Current stages: config -> generate -> evaluate (classical, fuzzy,
supervaluation, epistemic) -> compare -> visualize -> real data (World Bank).
"""

from pathlib import Path

import pandas as pd

from src.generate import build_all_chains, load_config
from src.logics import classical, epistemic, fuzzy, supervaluation
from src.compare import summary_table
from src.generate import borderline_range
from src.realdata import load_distribution, people_by_theory, zone_table
from src.visualize import (plot_poor_distribution, plot_poor_verdicts,
                           plot_side_by_side, plot_unsettled_heatmap)

# Each module follows the interface described in src/logics/__init__.py.
LOGICS = [classical, fuzzy, supervaluation, epistemic]

RESULTS_DIR = Path("results")


def main():
    RESULTS_DIR.mkdir(exist_ok=True)

    config = load_config()
    chains = build_all_chains(config)

    all_results = {}  # theory name -> combined results table
    for logic in LOGICS:
        print(f"\n=== {logic.THEORY} ===")
        tables = []
        for name, chain in chains.items():
            result = logic.evaluate(chain)
            tables.append(result)

            print(f"{name:>6}: {logic.summarize(result)}")

        # One CSV per theory, with every predicate stacked together.
        combined = pd.concat(tables, ignore_index=True)
        out_path = RESULTS_DIR / f"{logic.THEORY}.csv"
        combined.to_csv(out_path, index=False)
        print(f"saved {out_path}")
        all_results[logic.THEORY] = combined

    print("\n=== compare ===")
    summary = summary_table(all_results, LOGICS)
    print(summary[["predicate", "theory", "conclusion_truth", "unsettled_share", "gives_up"]]
          .to_string(index=False))
    summary.to_csv(RESULTS_DIR / "summary.csv", index=False)
    print(f"saved {RESULTS_DIR / 'summary.csv'}")

    print("\n=== charts ===")
    for filename, draw in [
        ("theories_side_by_side.png", lambda p: plot_side_by_side(all_results, LOGICS, p)),
        ("unsettled_heatmap.png", lambda p: plot_unsettled_heatmap(summary, p)),
    ]:
        draw(RESULTS_DIR / filename)
        print(f"saved {RESULTS_DIR / filename}")

    print("\n=== real data: \"poor\" (World Bank) ===")
    dist = load_distribution()
    if dist is None:
        # The pipeline stays offline: download once with the fetch script.
        print("no World Bank data found; run `python -m src.fetch_worldbank` first. Skipping.")
        return
    lo, hi = borderline_range(config["poor"])
    zones = zone_table(dist, lo, hi)
    people = people_by_theory(dist, all_results)
    print(zones.to_string(index=False))
    print(people.to_string(index=False))
    zones.to_csv(RESULTS_DIR / "poor_zones.csv", index=False)
    people.to_csv(RESULTS_DIR / "poor_people_by_theory.csv", index=False)
    plot_poor_distribution(dist, zones, lo, hi, RESULTS_DIR / "poor_distribution.png")
    plot_poor_verdicts(people, RESULTS_DIR / "poor_verdicts_by_theory.png")
    print("saved poor_zones.csv, poor_people_by_theory.csv, poor_distribution.png, "
          "poor_verdicts_by_theory.png")


if __name__ == "__main__":
    main()
