"""Real-data stage: how many actual people fall in each theory's verdicts on "poor"?

Uses the World Bank file saved by src/fetch_worldbank.py. That file gives
the share of the world living below $x a day for a grid of x values. Between
grid points we interpolate linearly (np.interp). The borderline edges ($3.00
and $8.30) are fetched exactly, so the borderline numbers involve no
interpolation.
"""

from pathlib import Path

import numpy as np
import pandas as pd

DATA_PATH = Path("data") / "world_poverty_2024.csv"


def load_distribution(path=DATA_PATH):
    """The saved World Bank data, or None if it hasn't been downloaded yet."""
    if not Path(path).exists():
        return None
    return pd.read_csv(path).sort_values("poverty_line")


def share_below(dist, income):
    """Share of the world living on less than `income` USD a day."""
    return float(np.interp(income, dist["poverty_line"], dist["share_below"]))


def zone_table(dist, lo, hi):
    """Clearly poor / borderline / clearly not poor, in people.

    `lo` and `hi` are the edges of the borderline zone (from the config).
    """
    population = int(dist["population"].iloc[0])
    below_lo, below_hi = share_below(dist, lo), share_below(dist, hi)
    shares = {
        f"clearly poor (< ${lo:.2f})": below_lo,
        f"borderline (${lo:.2f}-${hi:.2f})": below_hi - below_lo,
        f"clearly not poor (> ${hi:.2f})": 1 - below_hi,
    }
    return pd.DataFrame({
        "zone": list(shares),
        "share": [round(s, 4) for s in shares.values()],
        "people": [round(s * population) for s in shares.values()],
    })


def people_by_theory(dist, all_results):
    """For each theory: how many people get a 'poor', 'unsettled' or 'not poor' verdict.

    The chain only covers $0.50-$50. Anyone outside it counts with the
    nearest end (below $0.50: poor; above $50: not poor), since every theory
    gets the clear cases right.
    """
    population = int(dist["population"].iloc[0])
    rows = []
    for theory, results in all_results.items():
        r = results[results["predicate"] == "poor"]
        settled_poor = r[r["settled"] & (r["truth"] == 1.0)]
        unsettled = r[~r["settled"]]

        # Incomes run upward along the "poor" chain, so each verdict covers a
        # band of incomes: poor up to the last settled-poor step, then the
        # unsettled band, then not poor.
        poor_edge = settled_poor["value"].max()
        unsettled_edge = unsettled["value"].max() if len(unsettled) else poor_edge
        poor_share = share_below(dist, poor_edge)
        unsettled_share = share_below(dist, unsettled_edge) - poor_share

        rows.append({
            "theory": theory,
            "poor": round(poor_share * population),
            "unsettled": round(unsettled_share * population),
            "not_poor": round((1 - poor_share - unsettled_share) * population),
            "unsettled_share": round(unsettled_share, 4),
        })
    return pd.DataFrame(rows)
