"""What the page and the README chart show, read from the files the weekly run keeps. Nothing here fits a model.

The weekly run (05_weekly_run.py) writes data/weekly_raw.csv and data/forecast_log.csv. This module only reads them, so the
page and the picture can never show a number the run did not produce.
"""
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from common import LINE_OF, OTHER  # noqa: E402

LOG = os.path.join(ROOT, "data", "forecast_log.csv")
RAW = os.path.join(ROOT, "data", "weekly_raw.csv")
NAMES = {"last_4_weeks": "Mean of the last four weeks", "seasonal": "Seasonal baseline", "poisson": "Poisson",
         "negative_binomial": "Negative binomial"}


def settings(root=ROOT):
    with open(os.path.join(root, "settings.json"), encoding="utf-8") as f:
        return json.load(f)


def weekly(path=RAW):
    """Weeks down, the nine product lines across, as the CFPB's counts stood at the last fetch."""
    raw = pd.read_csv(path, parse_dates=["week"])
    raw["line"] = raw["product"].map(LINE_OF).fillna(OTHER)
    wide = raw.pivot_table(index="week", columns="line", values="count", aggfunc="sum")
    weeks = pd.date_range(wide.index.min(), wide.index.max(), freq="7D")
    return wide.reindex(weeks).fillna(0).astype(int).drop(columns=[OTHER], errors="ignore")


def log(path=LOG):
    return pd.read_csv(path, parse_dates=["origin", "target"])


def newest(frame, model):
    """The forecasts of the latest weekly run, for one method: every line and every week ahead."""
    last = frame[frame.made_on == frame.made_on.max()]
    return last[last.model == model].sort_values(["line", "h"]).reset_index(drop=True)


def history(wide, line, origin, weeks=78):
    """The trusted counts of one line: up to `origin`, the last week old enough to be complete."""
    series = wide.loc[:pd.Timestamp(origin), line].tail(weeks)
    return pd.DataFrame({"week": series.index, "complaints": series.values})


def plan_week(frame, model, s):
    """One row a line for the week the staff is planned for."""
    rows = newest(frame, model)
    return rows[rows.h == s["plan_horizon"]].set_index("line")


def scored(frame, model):
    """Every logged forecast of one method whose real count has since arrived."""
    out = frame[frame.actual.notna() & (frame.model == model)].copy()
    out["error_pct"] = 100 * (out["mean"] - out.actual) / out.actual
    out["inside_range"] = (out.actual >= out.low) & (out.actual <= out.high)
    return out


def scoreboard(frame, model):
    """By weeks ahead: how many were scored, the error as a share of volume, and how often the range held."""
    rows = scored(frame, model)
    if rows.empty:
        return pd.DataFrame(columns=["Weeks ahead", "Forecasts scored", "Error, % of volume", "Range held, %"])
    out = []
    for h, x in rows.groupby("h"):
        out.append({"Weeks ahead": int(h), "Forecasts scored": len(x),
                    "Error, % of volume": round(100 * (x["mean"] - x.actual).abs().sum() / x.actual.sum(), 1),
                    "Range held, %": round(100 * x.inside_range.mean(), 1)})
    return pd.DataFrame(out)


def staff(frame, model, s):
    """The staffing plan for the planned week, from the same optimizer the weekly run uses."""
    from staffing import demand_minutes, plan
    ahead = plan_week(frame, model, s)
    return plan(demand_minutes(ahead["level"].to_dict(), s), s)
