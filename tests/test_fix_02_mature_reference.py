import importlib

import pandas as pd


def test_unfinished_cohort_excluded():
    growth = importlib.import_module("05_weekly_run").growth_table
    rows = [("2026-11-09", "2026-11-02", 40), ("2026-11-30", "2026-11-02", 100),
            ("2026-11-30", "2026-11-23", 20)]
    s = pd.DataFrame(rows, columns=["seen_on", "week", "count"])
    assert growth(s).iloc[0].tolist() == [0, 40, 1]
    s.loc[1, "count"] = 0
    assert growth(s) is None
