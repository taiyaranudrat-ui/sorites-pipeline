"""Download world poverty headcounts from the World Bank (run by hand, not by the pipeline).

    python -m src.fetch_worldbank

Source: the World Bank's Poverty and Inequality Platform (PIP) API.
For a given poverty line in USD per person per day (2021 PPP dollars), the
"headcount" is the share of the world's population living below it. Asking
for many lines gives us the world's income distribution as a cumulative
curve: share of people below $x a day, for each x.

The result is saved to data/, and the pipeline reads that file. So the
pipeline (and GitHub Actions) never needs the internet, and the numbers
don't silently change when the World Bank revises its estimates.
"""

from pathlib import Path

import pandas as pd
import yaml

YEAR = 2024          # latest year with "actual" (not nowcast) estimates as of Dec 2026
PPP_VERSION = 2021   # prices in 2021 purchasing-power-parity dollars
API = "https://api.worldbank.org/pip/v1/pip-grp"
OUT_PATH = Path("data") / f"world_poverty_{YEAR}.csv"


def poverty_lines():
    """Which daily-income lines to ask about.

    Every $0.50 from $0.50 to $50 (the range of the "poor" chain), plus the
    exact ends of the borderline zone from the config. The API only takes one
    line per request, so we stay coarse; values in between get interpolated.
    """
    with open("config/predicates.yaml") as f:
        poor = yaml.safe_load(f)["poor"]
    lines = {round(0.5 * i, 2) for i in range(1, 101)}  # 0.5, 1.0, ..., 50.0
    lines.update(poor["borderline"])
    return sorted(lines)


def fetch_headcount(line, year=YEAR):
    """Ask the API for the world's headcount below one poverty line."""
    url = (f"{API}?country=WLD&year={year}&povline={line}"
           f"&group_by=wb&ppp_version={PPP_VERSION}")
    row = pd.read_json(url).iloc[0]
    return {
        "poverty_line": line,
        "share_below": row["headcount"],
        "population": row["reporting_pop"],
        "year": row["reporting_year"],
        "estimate_type": row["estimate_type"],
    }


def main():
    lines = poverty_lines()
    rows = []
    for i, line in enumerate(lines, start=1):
        print(f"[{i}/{len(lines)}] ${line:.2f}/day", end="\r")
        rows.append(fetch_headcount(line))

    data = pd.DataFrame(rows)
    data["people_below"] = (data["share_below"] * data["population"]).round().astype(int)
    OUT_PATH.parent.mkdir(exist_ok=True)
    data.to_csv(OUT_PATH, index=False)
    print(f"\nsaved {OUT_PATH} ({len(data)} poverty lines)")


if __name__ == "__main__":
    main()
