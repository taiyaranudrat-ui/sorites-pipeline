"""Sensitivity experiments: does the picture change under other assumptions?

Each function takes the configs and returns one tidy table. They reuse the
same chain builder and logic modules as the main pipeline, nothing new.
"""

import pandas as pd

from src.compare import summary_table
from src.generate import borderline_range, build_chain


def _run_theories(chains, logics):
    """Evaluate every chain under every theory -> {theory: combined results}."""
    return {
        logic.THEORY: pd.concat([logic.evaluate(c) for c in chains.values()],
                                ignore_index=True)
        for logic in logics
    }


def _scaled_borderline(spec, factor):
    """The borderline zone stretched by `factor` around its center,
    clipped so it stays strictly inside the chain's clear ends."""
    lo, hi = borderline_range(spec)
    center, half = (lo + hi) / 2, (hi - lo) / 2 * factor
    inner_lo = min(spec["start"], spec["end"]) + spec["step"]
    inner_hi = max(spec["start"], spec["end"]) - spec["step"]
    return [max(center - half, inner_lo), min(center + half, inner_hi)]


def borderline_width(config, logics, factors, dist=None):
    """How much of each chain is unsettled as the borderline zone widens."""
    from src.realdata import zone_table  # only needed when dist is given

    rows = []
    for factor in factors:
        chains = {}
        for name, spec in config.items():
            spec = {**spec, "borderline": _scaled_borderline(spec, factor)}
            chains[name] = build_chain(name, spec)
        summary = summary_table(_run_theories(chains, logics), logics)
        summary["borderline_scale"] = factor
        lo, hi = chains["poor"].loc[chains["poor"]["admissible_cutoff"], "value"].agg(["min", "max"])
        summary["zone"] = None
        for name, chain in chains.items():
            z = chain.loc[chain["admissible_cutoff"], "value"]
            summary.loc[summary["predicate"] == name, "zone"] = f"{z.min():g}-{z.max():g}"
        if dist is not None:
            summary["poor_borderline_people"] = zone_table(dist, lo, hi)["people"].iloc[1]
        rows.append(summary)
    cols = ["borderline_scale", "predicate", "zone", "theory", "unsettled_share"]
    if dist is not None:
        cols.append("poor_borderline_people")
    return pd.concat(rows, ignore_index=True)[cols]


def step_size(config, logics, step_sizes):
    """How the slicing of the chain changes each theory's verdicts."""
    rows = []
    for name, steps in step_sizes.items():
        for step in steps:
            chain = build_chain(name, {**config[name], "step": step})
            results = _run_theories({name: chain}, logics)
            summary = summary_table(results, logics)
            summary["step_size"] = step
            summary["tolerance_truth"] = results["fuzzy"]["tolerance_truth"].iloc[0]
            rows.append(summary)
    cols = ["predicate", "step_size", "steps", "theory", "tolerance_truth",
            "conclusion_truth", "unsettled_share"]
    return pd.concat(rows, ignore_index=True)[cols]


def extra_words(words, logics):
    """The four theories on words that the main pipeline doesn't use."""
    chains = {name: build_chain(name, spec) for name, spec in words.items()}
    summary = summary_table(_run_theories(chains, logics), logics)
    return summary[["predicate", "theory", "steps", "conclusion_truth", "unsettled_share"]]


def borderline_over_time(by_year, lo, hi):
    """People clearly poor / borderline / not poor in each year (actual estimates only)."""
    d = by_year[by_year["estimate_type"] == "actual"]
    wide = d.pivot(index="year", columns="poverty_line", values="share_below")
    pop = d.groupby("year")["population"].first()
    out = pd.DataFrame({
        "clearly_poor": wide[lo] * pop,
        "borderline": (wide[hi] - wide[lo]) * pop,
        "not_poor": (1 - wide[hi]) * pop,
    }).round().astype(int)
    out["borderline_share"] = (wide[hi] - wide[lo]).round(4)
    return out.reset_index()
