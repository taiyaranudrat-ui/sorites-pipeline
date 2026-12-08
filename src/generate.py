"""Build Sorites chains from the predicate config.

A chain is a table with one row per step of the paradox:

    step  value   meaning
    0     10000   "10000 grains is a heap"   (base premise: clearly true)
    1      9999   "9999 grains is a heap"
    ...
    10000     0   "0 grains is a heap"        (the absurd conclusion)

The tolerance premise links each row to the next one:
"if step i applies, then step i+1 applies".

The column `admissible_cutoff` marks the borderline zone: True where it is
reasonable to say "this is the last step where the predicate applies".
"""

import pandas as pd
import yaml


def load_config(path="config/predicates.yaml"):
    """Read the YAML config into a plain dict: {name: {unit, start, end, step, ...}}."""
    with open(path) as f:
        return yaml.safe_load(f)


def borderline_range(spec):
    """Return (low, high) of the borderline zone, in the predicate's units."""
    if "borderline" in spec:
        a, b = spec["borderline"]
    else:
        # Default: the middle third of the chain.
        third = (spec["end"] - spec["start"]) / 3
        a, b = spec["start"] + third, spec["end"] - third
    # min/max so the order in the config doesn't matter.
    return min(a, b), max(a, b)


def build_chain(name, spec):
    """Turn one predicate's config into a chain table (a pandas DataFrame)."""
    start, end, step = spec["start"], spec["end"], spec["step"]

    if step <= 0:
        raise ValueError(f"{name}: step must be positive (direction comes from start/end)")

    # Walk from the clearly-true end toward the clearly-false end,
    # whichever way that is: down for heap/tall, up for poor.
    direction = 1 if end > start else -1

    # Count steps as an integer, then compute each value as start + i*step.
    # Repeatedly adding 0.1 would accumulate floating-point error
    # (0.1 + 0.1 + 0.1 != 0.3 in binary floats), so we avoid that.
    n_steps = round(abs(end - start) / step)
    if abs(n_steps * step - abs(end - start)) > 1e-9:
        raise ValueError(f"{name}: step {step} does not evenly divide the range {start}..{end}")

    # Rounding cleans up tiny float noise like 0.30000000000000004.
    values = [round(start + direction * i * step, 6) for i in range(n_steps + 1)]

    chain = pd.DataFrame({
        "predicate": name,
        "unit": spec["unit"],
        "step": range(n_steps + 1),
        "value": values,
    })

    # Mark the steps where a reasonable cutoff could fall.
    # The small 1e-9 slack stops float noise from excluding an endpoint.
    low, high = borderline_range(spec)
    chain["admissible_cutoff"] = chain["value"].between(low - 1e-9, high + 1e-9)
    if not chain["admissible_cutoff"].any():
        raise ValueError(f"{name}: borderline {low}..{high} contains no chain values")

    return chain


def build_all_chains(config):
    """Build a chain for every predicate in the config. Returns {name: DataFrame}."""
    return {name: build_chain(name, spec) for name, spec in config.items()}
