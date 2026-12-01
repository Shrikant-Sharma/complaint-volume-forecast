"""The page and the README picture show what the weekly run kept, and nothing else."""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "page"))
import view  # noqa: E402


def test_the_planned_week_is_the_weekly_runs_own():
    s, frame = view.settings(), view.log()
    ahead = view.plan_week(frame, s["staffing_model"], s)
    assert len(ahead) == 9 and (ahead.h == s["plan_horizon"]).all() and (ahead.low <= ahead["mean"]).all() and (ahead["mean"] <= ahead.high).all()
    latest = open(os.path.join(HERE, "results", "latest.md"), encoding="utf-8").read()
    for line, row in ahead.iterrows():                       # the same numbers the run wrote in results/latest.md
        assert f"| {line} | {round(row['mean'])} | {round(row.low)} | {round(row.high)} | {round(row.level)} |" in latest


def test_the_staff_is_the_weekly_runs_own():
    s, frame = view.settings(), view.log()
    people = view.staff(frame, s["staffing_model"], s)
    latest = open(os.path.join(HERE, "results", "latest.md"), encoding="utf-8").read()
    for team, agents in people["agents"].items():
        assert f"| {team} | {agents} |" in latest
    assert f"${people['cost']:,.0f}" in latest


def test_history_stops_at_the_last_trusted_week():
    s, frame, wide = view.settings(), view.log(), view.weekly()
    origin = view.newest(frame, s["staffing_model"]).origin.max()
    past = view.history(wide, "Mortgage", origin, weeks=30)
    assert len(past) == 30 and past.week.max() == origin and wide.index.max() > origin


def test_only_forecasts_whose_count_arrived_are_scored():
    s, frame = view.settings(), view.log()
    rows = view.scored(frame, s["staffing_model"])
    assert rows.actual.notna().all() and len(rows) == int((frame.actual.notna() & (frame.model == s["staffing_model"])).sum())
    board = view.scoreboard(frame, s["staffing_model"])
    assert board["Forecasts scored"].sum() == len(rows)
    assert view.scoreboard(frame[frame.actual.isna()], s["staffing_model"]).empty


def test_the_readme_picture_is_drawn(tmp_path):
    spec = importlib.util.spec_from_file_location("chart", os.path.join(HERE, "07_readme_chart.py"))
    chart = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(chart)
    out = chart.draw(str(tmp_path / "forecast.png"))
    assert os.path.getsize(out) > 20000 and open(out, "rb").read(4) == b"\x89PNG"
