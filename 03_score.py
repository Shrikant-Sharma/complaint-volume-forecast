"""Step 3. Score the back-test: accuracy, bias, and whether each method's range holds what it promises.

Reads results/backtest_forecasts.csv. Writes results/scores.md and the tables behind it.
"""
import os

import numpy as np
import pandas as pd

from common import OTHER, RESULTS, settings
from forecast import MODELS, forecast_table, load_weekly, pinball

NAMES = {"last_4_weeks": "Last 4 weeks", "seasonal": "Seasonal baseline", "poisson": "Poisson",
         "negative_binomial": "Negative binomial"}


def md(frame):
    head = "| " + " | ".join(str(c) for c in frame.columns) + " |\n|" + "---|" * len(frame.columns)
    body = "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False))
    return head + "\n" + body


def summary(x, low, high):
    return pd.Series({
        "wape_pct": 100 * x.abs_error.sum() / x.actual.sum(),
        "median_error_pct": 100 * (x.abs_error / x.actual.clip(lower=1)).median(),
        "bias_pct": 100 * (x["mean"] - x.actual).sum() / x.actual.sum(),
        "inside_range_pct": 100 * ((x.actual >= x[low]) & (x.actual <= x[high])).mean(),
        "range_width_pct": 100 * ((x[high] - x[low]) / x["mean"].clip(lower=1)).median(),
        "forecasts": len(x)})


def block_bootstrap_gap(x, a, b, block=13, draws=2000, seed=7):
    """Interval for WAPE(a) minus WAPE(b), resampling 13-week blocks of origin weeks."""
    wide_err = x.pivot_table(index="origin", columns="model", values="abs_error", aggfunc="sum")
    actual = x[x.model == a].groupby("origin").actual.sum()
    ea, eb, act = wide_err[a].to_numpy(), wide_err[b].to_numpy(), actual.to_numpy()
    rng = np.random.default_rng(seed)
    n = len(act)
    gaps = []
    for _ in range(draws):
        starts = rng.integers(0, n - block + 1, size=int(np.ceil(n / block)))
        idx = np.concatenate([np.arange(st, st + block) for st in starts])[:n]
        gaps.append(100 * (ea[idx].sum() - eb[idx].sum()) / act[idx].sum())
    point = 100 * (ea.sum() - eb.sum()) / act.sum()
    return point, float(np.quantile(gaps, 0.025)), float(np.quantile(gaps, 0.975))


def main():
    s = settings()
    low, high = (f"q{int(q * 100):02d}" for q in s["range"])
    promised = round(100 * (s["range"][1] - s["range"][0]))
    plan_h = s["plan_horizon"]
    d = pd.read_csv(os.path.join(RESULTS, "backtest_forecasts.csv"))
    d["abs_error"] = (d["mean"] - d.actual).abs()

    by_h = (d.groupby(["h", "model"])[d.columns.tolist()].apply(summary, low, high).reset_index())
    by_h["model"] = by_h.model.map(NAMES)
    by_h = by_h.round(1)
    by_h["forecasts"] = by_h.forecasts.astype(int)
    by_h.to_csv(os.path.join(RESULTS, "score_by_horizon.csv"), index=False)

    x = d[d.h == plan_h]
    by_line = x.groupby(["line", "model"])[x.columns.tolist()].apply(summary, low, high).reset_index()
    med = by_line.pivot(index="line", columns="model", values="median_error_pct")[MODELS].round(1)
    med["best"] = med.idxmin(axis=1).map(NAMES)
    med["weekly_count"] = x[x.model == "poisson"].groupby("line").actual.median().round(0).astype(int)
    med = med.sort_values("weekly_count", ascending=False).reset_index().rename(columns=NAMES)
    med.to_csv(os.path.join(RESULTS, "score_by_line.csv"), index=False)
    inside = by_line.pivot(index="line", columns="model", values="inside_range_pct")[MODELS].round(0).astype(int)
    inside = inside.loc[med.line].reset_index().rename(columns=NAMES)
    inside.to_csv(os.path.join(RESULTS, "range_by_line.csv"), index=False)

    rows = []
    for q in (0.50, 0.80, 0.90, 0.95):
        col = f"q{int(q * 100):02d}"
        row = {"service_level": q}
        for model in MODELS:
            m = x[x.model == model]
            row[NAMES[model]] = round(100 * pinball(m.actual, m[col], q).sum() / m.actual.sum(), 2)
            row[NAMES[model] + ": weeks at or under"] = round(100 * (m.actual <= m[col]).mean(), 1)
        rows.append(row)
    quant = pd.DataFrame(rows)
    quant.to_csv(os.path.join(RESULTS, "score_quantiles.csv"), index=False)

    gaps = []
    for h in sorted(d.h.unique()):
        point, lo, hi = block_bootstrap_gap(d[d.h == h], "negative_binomial", "last_4_weeks")
        gaps.append({"h": h, "wape_gap_points": round(point, 2), "low": round(lo, 2), "high": round(hi, 2)})
    gaps = pd.DataFrame(gaps)
    gaps.to_csv(os.path.join(RESULTS, "score_gap.csv"), index=False)

    # What one spike week does to a count model that is not guarded.
    wide = load_weekly().drop(columns=[OTHER], errors="ignore")
    wide = wide.iloc[:len(wide) - s["mature_lag_weeks"]]
    line = "Money transfer or virtual currency"
    spike_week = wide[line].idxmax()
    study = []
    for guard in (False, True):
        t = forecast_table(wide, spike_week, [1, plan_h], s["train_weeks"], lines=[line], guard=guard)
        t = t[t.model == "negative_binomial"]
        for r in t.itertuples():
            study.append({"guard": "on" if guard else "off", "h": r.h, "forecast": f"{r.mean:,.0f}",
                          "actual": int(wide[line].loc[pd.Timestamp(r.target)])})
    study = pd.DataFrame(study)
    study.to_csv(os.path.join(RESULTS, "spike_study.csv"), index=False)
    before = int(wide[line].loc[:spike_week].iloc[-9:-1].median())

    text = [
        f"# Back-test scores: {d.origin.nunique()} origin weeks, {d.origin.min()} to {d.origin.max()}",
        "## By weeks ahead, all product lines together",
        "WAPE is total error over total volume, so the largest line dominates it. The promised range is "
        f"{promised}%.",
        md(by_h),
        f"## Negative binomial against the last-4-weeks baseline: WAPE gap in points, with a 95% interval",
        "Negative is better for the model. The interval resamples 13-week blocks of origin weeks.",
        md(gaps),
        f"## By product line, {plan_h} weeks ahead: median error in percent",
        md(med),
        f"## By product line, {plan_h} weeks ahead: share of weeks inside the {promised}% range",
        md(inside),
        f"## The level each service level plans to, {plan_h} weeks ahead",
        "Pinball loss as a percent of volume (lower is better), and how often the real count came in at or under the level.",
        md(quant),
        f"## One spike week: {line}, week of {spike_week.date()}",
        f"The count that week was {int(wide[line].max()):,}. The median of the eight weeks before was {before:,}. "
        "Forecasts made the week of the spike, negative binomial:",
        md(study),
    ]
    with open(os.path.join(RESULTS, "scores.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(text) + "\n")
    print("\n\n".join(text[1:9]))


if __name__ == "__main__":
    main()
