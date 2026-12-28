from importlib import import_module

import pandas as pd


def test_worst_week_by_share(tmp_path, monkeypatch):
    step = import_module("04_staffing")
    monkeypatch.setattr(step, "RESULTS", tmp_path)
    monkeypatch.setattr(step, "demand_minutes", lambda counts, settings: counts["Mortgage"])
    monkeypatch.setattr(step, "plan", lambda *_: {"agents": {}, "generalists": 1, "cost": 1})
    monkeypatch.setattr(step, "recourse", lambda staff, n, settings: {
        "unhandled_minutes": 6 if n == 10 else 10, "minutes_needed": n, "overtime_cost": 0})
    rows = [dict(target=k, model=m, h=6, line="Mortgage", actual=n, q50=1, q80=1, q90=1, q95=1)
            for k, n in enumerate([10, 100]) for m in step.NAMES]
    pd.DataFrame(rows).to_csv(tmp_path / "backtest_forecasts.csv", index=False)
    step.main()
    result = pd.read_csv(tmp_path / "staffing_by_level.csv")
    assert result.worst_week_unhandled_pct.eq(60).all()
    assert result.unhandled_pct_without_worst_week.eq(10).all()
