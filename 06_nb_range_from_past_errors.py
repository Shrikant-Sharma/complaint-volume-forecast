"""Step 6. One change, measured: give the negative binomial model a range from its own past errors.

    python 06_nb_range_from_past_errors.py

The staffing step plans on the baseline because its 80% level held as promised and the model's did not.
The baseline's range comes from its own past errors. The model's range comes from its count distribution,
which knows nothing about the model running low while volume grows. So this step gives the model the same
kind of range the baseline has, and asks whether its level then holds.

It reads results/backtest_forecasts.csv and refits nothing. Standing at an origin week, the real count is
known for the forecasts made at least h weeks earlier. The last 52 of those misses, as ratios
(actual + 1) / (forecast + 1), give the quantiles that scale the new forecast. An origin with fewer than 52
known misses is not scored, so all three ranges are compared on the same, later weeks.
Writes results/own_change.md and results/own_change.csv.
"""
import os

import numpy as np
import pandas as pd

from common import RESULTS, settings
from forecast import pinball

LEVELS = [0.50, 0.80, 0.90, 0.95]
MISSES = 52


def range_from_past_misses(point, actual, h, q, misses=MISSES):
    """For each origin in order: the forecast scaled by a quantile of its own earlier, already known misses.

    point[i] is the forecast made at origin i for week i + h, and actual[i] the real count of that week.
    At origin i the real count is known for origins up to i - h. Origins with fewer than `misses` of those get NaN.
    """
    point, actual = np.asarray(point, dtype=float), np.asarray(actual, dtype=float)
    ratio = (actual + 1) / (point + 1)
    out = np.full((len(point), len(q)), np.nan)
    for i in range(misses + h - 1, len(point)):
        known = ratio[i - h - misses + 1:i - h + 1]
        out[i] = np.maximum((point[i] + 1) * np.quantile(known, q) - 1, 0.0)
    return out


def md(frame):
    head = "| " + " | ".join(str(c) for c in frame.columns) + " |\n|" + "---|" * len(frame.columns)
    body = "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False))
    return head + "\n" + body


def main():
    s = settings()
    d = pd.read_csv(os.path.join(RESULTS, "backtest_forecasts.csv")).sort_values(["line", "h", "origin"])
    quantiles = sorted({0.10, *LEVELS})                             # the 80% range needs the 10% and 90% levels
    cols = [f"q{int(q * 100):02d}" for q in quantiles]
    nb = d[d.model == "negative_binomial"].copy()
    base = d[d.model == "last_4_weeks"].set_index(["line", "h", "origin"])
    parts = []
    for (line, h), x in nb.groupby(["line", "h"], sort=False):
        new = range_from_past_misses(x["mean"], x.actual, h, quantiles)
        part = x[["line", "h", "origin", "actual", "mean"] + cols].copy()
        for j, c in enumerate(cols):
            part["new_" + c] = new[:, j]
        parts.append(part)
    t = pd.concat(parts).dropna(subset=["new_q80"])
    b = base.loc[pd.MultiIndex.from_frame(t[["line", "h", "origin"]]), cols]
    for c in cols:
        t["base_" + c] = b[c].to_numpy()

    rows = []
    for h, x in t.groupby("h"):
        for name, prefix in (("Last 4 weeks, range from its past errors", "base_"),
                             ("Negative binomial, its own count distribution", ""),
                             ("Negative binomial, range from its past errors", "new_")):
            row = {"weeks_ahead": h, "range": name, "forecasts": len(x),
                   "range_80_held_pct": round(100 * ((x.actual >= x[prefix + "q10"]) & (x.actual <= x[prefix + "q90"])).mean(), 1)}
            for level in LEVELS:
                c = prefix + f"q{int(level * 100):02d}"
                row[f"level_{int(level * 100)}_held_pct"] = round(100 * (x.actual <= x[c]).mean(), 1)
            row["pinball_80_pct_of_volume"] = round(100 * pinball(x.actual, x[prefix + "q80"], 0.80).sum() / x.actual.sum(), 2)
            rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RESULTS, "own_change.csv"), index=False)
    plan = out[out.weeks_ahead == s["plan_horizon"]].drop(columns="weeks_ahead")
    text = ["# One change, measured: a range for the negative binomial model from its own past errors",
            f"Each range is scored on the same forecasts: the origin weeks that have {MISSES} known misses behind them, "
            f"{t.origin.min()} to {t.origin.max()}. A level should hold about as often as its name says. "
            "Pinball loss at the 80% level is a percent of volume, and lower is better.",
            f"## {s['plan_horizon']} weeks ahead, all product lines together", md(plan),
            "## Every number of weeks ahead", md(out)]
    with open(os.path.join(RESULTS, "own_change.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(text) + "\n")
    print("\n\n".join(text[:4]))


if __name__ == "__main__":
    main()
