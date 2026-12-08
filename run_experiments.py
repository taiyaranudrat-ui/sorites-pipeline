"""Sensitivity experiments for the Sorites pipeline:

    python run_experiments.py

Reads config/experiments.yaml and writes tables and charts to
results/experiments/. Run run_pipeline.py first if you change the main config.
"""

from pathlib import Path

import pandas as pd
import yaml

from run_pipeline import LOGICS
from src import experiments
from src.generate import borderline_range, load_config
from src.realdata import load_distribution
from src.visualize import plot_borderline_width, plot_poor_over_time, plot_unsettled_heatmap

OUT_DIR = Path("results") / "experiments"
YEARS_PATH = Path("data") / "world_poverty_by_year.csv"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    config = load_config()
    with open("config/experiments.yaml") as f:
        exp = yaml.safe_load(f)

    print("=== 1. borderline width ===")
    width = experiments.borderline_width(config, LOGICS, exp["borderline_scale"],
                                         dist=load_distribution())
    print(width[width["theory"] == "supervaluation"].to_string(index=False))
    width.to_csv(OUT_DIR / "borderline_width.csv", index=False)
    plot_borderline_width(width, OUT_DIR / "borderline_width.png")

    print("\n=== 2. step size ===")
    steps = experiments.step_size(config, LOGICS, exp["step_sizes"])
    show = steps[steps["theory"].isin(["fuzzy", "supervaluation"])]
    print(show.to_string(index=False))
    steps.to_csv(OUT_DIR / "step_size.csv", index=False)

    print("\n=== 3. extra words ===")
    extra = experiments.extra_words(exp["extra_words"], LOGICS)
    print(extra.to_string(index=False))
    extra.to_csv(OUT_DIR / "extra_words.csv", index=False)
    plot_unsettled_heatmap(extra, OUT_DIR / "extra_words_heatmap.png")

    print("\n=== 4. borderline 'poor' over time ===")
    if not YEARS_PATH.exists():
        print("no yearly data; run `python -m src.fetch_worldbank years` first. Skipping.")
    else:
        lo, hi = borderline_range(config["poor"])
        over_time = experiments.borderline_over_time(pd.read_csv(YEARS_PATH), lo, hi)
        print(over_time.iloc[[0, -1]].to_string(index=False))
        over_time.to_csv(OUT_DIR / "poor_over_time.csv", index=False)
        plot_poor_over_time(over_time, lo, hi, OUT_DIR / "poor_over_time.png")

    print(f"\nsaved everything to {OUT_DIR}/")


if __name__ == "__main__":
    main()
