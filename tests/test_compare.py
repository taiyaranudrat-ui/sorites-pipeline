import pandas as pd

from run_pipeline import LOGICS
from src.compare import summary_table


def test_summary_has_one_row_per_word_and_theory(real_chains):
    all_results = {}
    for logic in LOGICS:
        all_results[logic.THEORY] = pd.concat(
            [logic.evaluate(c) for c in real_chains.values()], ignore_index=True)

    summary = summary_table(all_results, LOGICS)
    assert len(summary) == len(real_chains) * len(LOGICS)
    assert not summary.duplicated(["predicate", "theory"]).any()
    assert summary["unsettled_share"].between(0, 1).all()
