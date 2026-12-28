import importlib

import pandas as pd
import pytest

from test_forecast import WEEKS, raw_file


def test_first_issue_survives_delay(tmp_path):
    run = importlib.import_module("05_weekly_run").run
    raw, log = tmp_path / "raw.csv", tmp_path / "log.csv"
    raw_file(raw)
    day = (WEEKS[-1] + pd.Timedelta(days=28)).date()
    run(day, log, None, tmp_path, raw)
    run(day + pd.Timedelta(days=1), log, None, tmp_path, raw)
    assert set(pd.read_csv(log).made_on) == {day.isoformat()}
    assert (tmp_path / "log_revisions.csv").exists()
    with pytest.raises(ValueError, match="Stale"):
        run(day + pd.Timedelta(days=7), log, None, tmp_path, raw)
