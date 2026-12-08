"""Download world poverty headcounts from the World Bank (run by hand, not by the pipeline).

    python -m src.fetch_worldbank          # 2024 distribution, $0.50-$50 (~3 minutes)
    python -m src.fetch_worldbank years    # borderline edges for every year (seconds)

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
YEARS_PATH = Path("data") / "world_poverty_by_year.csv"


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


def main_by_year():
    """Headcounts at the two borderline edges for every year the API has.

    One request per line covers all years (year=all), so this is quick.
    """
    with open("config/predicates.yaml") as f:
        lo, hi = sorted(yaml.safe_load(f)["poor"]["borderline"])
    frames = []
    for line in (lo, hi):
        url = (f"{API}?country=WLD&year=all&povline={line}"
               f"&group_by=wb&ppp_version={PPP_VERSION}")
        frames.append(pd.read_json(url)[
            ["reporting_year", "poverty_line", "headcount", "reporting_pop", "estimate_type"]])
    data = pd.concat(frames).rename(columns={
        "reporting_year": "year", "headcount": "share_below", "reporting_pop": "population"})
    data.sort_values(["year", "poverty_line"]).to_csv(YEARS_PATH, index=False)
    print(f"saved {YEARS_PATH} ({data['year'].nunique()} years)")


if __name__ == "__main__":
    # sys.argv holds the command-line words: ["...fetch_worldbank.py", "years"]
    import sys

    if sys.argv[1:] == ["years"]:
        main_by_year()
    else:
        main()
