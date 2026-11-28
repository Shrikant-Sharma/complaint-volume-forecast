"""Shared pieces of the many-units add-on: paths, settings, the data, the features and the scores.

A "unit" is a state. The add-on forecasts the weekly complaint count of each of 51 units,
which differ in size by a factor of several hundred.
"""
import datetime as dt
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RESULTS = os.environ.get("UNITS_RESULTS", os.path.join(HERE, "results"))
RAW = os.path.join(DATA, "state_weekly_raw.csv")

# The 50 states and the District of Columbia. Territories and military codes are left out.
UNITS = ["AK", "AL", "AR", "AZ", "CA", "CO", "CT", "DC", "DE", "FL", "GA", "HI", "IA", "ID", "IL", "IN", "KS", "KY",
         "LA", "MA", "MD", "ME", "MI", "MN", "MO", "MS", "MT", "NC", "ND", "NE", "NH", "NJ", "NM", "NV", "NY", "OH",
         "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VA", "VT", "WA", "WI", "WV", "WY"]

QUANTILES = [0.05, 0.10, 0.25, 0.50, 0.75, 0.90, 0.95]
FEATURES = ["log_level", "trend", "seasonal", "thanksgiving", "year_end", "july_4"]
METHODS = ["last_4_weeks", "per_unit_glm", "mlforecast", "hierarchical"]


def settings():
    with open(os.path.join(HERE, "settings.json"), encoding="utf-8") as f:
        return json.load(f)


def load_weekly(path=RAW, mature_lag_weeks=None):
    """Weeks down, units across, every week present. The newest weeks are dropped: their counts still grow."""
    raw = pd.read_csv(path, parse_dates=["week"])
    wide = raw[raw["state"].isin(UNITS)].pivot_table(index="week", columns="state", values="count", aggfunc="sum")
    weeks = pd.date_range(wide.index.min(), wide.index.max(), freq="7D")
    wide = wide.reindex(weeks).reindex(columns=UNITS).fillna(0).astype(int)
    lag = settings()["mature_lag_weeks"] if mature_lag_weeks is None else mature_lag_weeks
    return wide.iloc[:len(wide) - lag] if lag else wide


def holiday_flags(week):
    """Flags for the Monday-to-Sunday week starting on `week`."""
    start = pd.Timestamp(week).date()
    days = [start + dt.timedelta(days=i) for i in range(7)]
    thursdays = [d for d in (dt.date(start.year, 11, 1) + dt.timedelta(days=i) for i in range(30)) if d.weekday() == 3]
    return (float(thursdays[3] in days),
            float(any((d.month, d.day) in ((12, 25), (1, 1)) for d in days)),
            float(any((d.month, d.day) == (7, 4) for d in days)))


def clean_spikes(y, window=8, factor=3.0, patience=4, floor=10.0):
    """A copy of y with one-off spikes replaced by the median of the weeks before.

    A week counts as a spike when it is more than `factor` times the usual week: the median of the previous
    `window` cleaned weeks, counted as at least `floor`. So nothing under factor * floor (30 complaints) is ever
    a spike: on counts that small, three times the usual week is ordinary noise or ordinary growth.
    It uses only earlier weeks, so it can be applied at any origin. After `patience` spike weeks in a row the new
    level is accepted as real: the weeks that follow are kept as they are.
    """
    y = np.asarray(y, dtype=float)
    out = y.copy()
    run = 0
    for t in range(window, len(y)):
        usual = np.median(out[t - window:t])
        if y[t] > factor * max(usual, floor):
            if run < patience:
                out[t] = usual
                run += 1
            # else: the level has held for `patience` weeks, so it is real. Keep the week, and keep counting it as high
            # until the median has caught up. Resetting the count here would hold a real new level back for good.
        else:
            run = 0
    return out


FIRST_ORIGIN = 52 + 3     # a year of history and four weeks for the level


def feature_row(y, weeks, origin, h):
    """Inputs for the forecast of week origin + h, from weeks up to and including the origin."""
    level = y[origin - 3:origin + 1].mean()
    earlier = y[origin - 16:origin - 12].mean()
    year_ago_target = y[origin + h - 52]
    year_ago_level = y[origin - 52 - 3:origin - 52 + 1].mean()
    thanksgiving, year_end, july_4 = holiday_flags(weeks[origin].date() + dt.timedelta(days=7 * h))
    return [np.log(level + 1), np.log((level + 1) / (earlier + 1)),
            np.log((year_ago_target + 1) / (year_ago_level + 1)), thanksgiving, year_end, july_4]


def feature_table(wide, h, first=None, last=None, guard=True):
    """One row for every unit and origin: the features, and the target where it is already known.

    guard: features are built on history with one-off spikes taken out. `target` is always the raw count, and it is
    what every forecast is scored against. `target_clean` is the same week with one-off spikes taken out: the count
    models learn from it, so that one freak week does not bend them.
    """
    weeks = wide.index
    first = FIRST_ORIGIN if first is None else max(first, FIRST_ORIGIN)
    last = len(weeks) - 1 if last is None else last
    rows = []
    for u, unit in enumerate(wide.columns):
        raw = wide[unit].to_numpy(dtype=float)
        y = clean_spikes(raw) if guard else raw
        for t in range(first, last + 1):
            known = t + h < len(raw)
            rows.append([unit, u, t, weeks[t], raw[t - 3:t + 1].mean()] + feature_row(y, weeks, t, h)
                        + [raw[t + h] if known else np.nan, y[t + h] if known else np.nan])
    return pd.DataFrame(rows, columns=["unit", "u", "origin", "origin_week", "raw_level"] + FEATURES + ["target", "target_clean"])


def size_bands(wide, weeks_back=156):
    """Small, medium and large units, by median weekly count over the back-test years. Thirds."""
    med = wide.iloc[-weeks_back:].median().sort_values()
    n = len(med)
    band = pd.Series("medium", index=med.index)
    band.iloc[:n // 3] = "small"
    band.iloc[n - n // 3:] = "large"
    return band.reindex(wide.columns), med.reindex(wide.columns)


def pinball(actual, forecast, q):
    diff = np.asarray(actual, dtype=float) - np.asarray(forecast, dtype=float)
    return np.where(diff >= 0, q * diff, (q - 1) * diff)


def wape(actual, forecast):
    actual, forecast = np.asarray(actual, dtype=float), np.asarray(forecast, dtype=float)
    return float(np.abs(actual - forecast).sum() / max(actual.sum(), 1.0))


def md_table(df, digits=1):
    """A data frame as a Markdown table."""
    def cell(v):
        if v is None:
            return ""
        if isinstance(v, (float, np.floating)):
            return "" if np.isnan(v) else f"{v:,.{digits}f}"
        if isinstance(v, (int, np.integer)):
            return f"{v:,}"
        return str(v)
    head = "| " + " | ".join(str(c) for c in df.columns) + " |"
    rule = "|" + "---|" * len(df.columns)
    return "\n".join([head, rule] + ["| " + " | ".join(cell(v) for v in row) + " |" for row in df.itertuples(index=False)])


def write(name, parts):
    os.makedirs(RESULTS, exist_ok=True)
    path = os.path.join(RESULTS, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(parts) + "\n")
    print("wrote", os.path.relpath(path, HERE))


# ---------------------------------------------------------------- scores

BASE = "last_4_weeks"
NAMES = {"last_4_weeks": "Last 4 weeks (baseline)", "per_unit_glm": "Count model for each unit alone",
         "mlforecast": "One LightGBM model for all units (mlforecast)", "hierarchical": "Hierarchical count model (PyMC)"}


def score(f):
    """One line of scores for a set of forecasts."""
    err = f["mean"] - f["actual"]
    unit_wape = (err.abs().groupby(f["unit"]).sum() / f["actual"].groupby(f["unit"]).sum().clip(lower=1)) * 100
    held = (f["actual"] >= f["q10"]) & (f["actual"] <= f["q90"])
    width = (f["q90"] - f["q10"]) / f["actual"].clip(lower=1)
    return {"error_pct_of_volume": err.abs().sum() / max(f["actual"].sum(), 1) * 100,
            "median_unit_error_pct": unit_wape.median(),
            "bias_pct": err.sum() / max(f["actual"].sum(), 1) * 100,
            "range_held_pct": held.mean() * 100,
            "median_range_width_pct": width.median() * 100}


def total_error(f):
    """Error of the weekly total: the unit forecasts are added up first, then compared with the real total. In percent."""
    total = f.groupby("target_week")[["mean", "actual"]].sum()
    return float((total["mean"] - total["actual"]).abs().sum() / total["actual"].sum() * 100)


def gap_interval(f, method, units=None, draws=2000, block=13, seed=0, total=False, level=0.95):
    """Error of `method` minus error of the baseline, with a 95% interval from resampling blocks of weeks.

    total=True compares the errors of the weekly total across units instead of the unit by unit errors.
    """
    f = f if units is None else f[f["unit"].isin(units)]
    weeks = np.sort(f["target_week"].unique())
    table = {}
    for m in (method, BASE):
        g = f[f["method"] == m]
        miss = g["mean"] - g["actual"]
        weekly = miss.groupby(g["target_week"]).sum().abs() if total else miss.abs().groupby(g["target_week"]).sum()
        table[m] = (weekly.reindex(weeks).to_numpy(), g["actual"].groupby(g["target_week"]).sum().reindex(weeks).to_numpy())
    gap = lambda idx: (table[method][0][idx].sum() / table[method][1][idx].sum()
                       - table[BASE][0][idx].sum() / table[BASE][1][idx].sum()) * 100
    rng = np.random.default_rng(seed)
    starts = np.arange(0, len(weeks), block)
    samples = []
    for _ in range(draws):
        pick = rng.choice(starts, size=len(starts), replace=True)
        samples.append(gap(np.concatenate([np.arange(s, min(s + block, len(weeks))) for s in pick])))
    return gap(np.arange(len(weeks))), float(np.quantile(samples, (1 - level) / 2)), float(np.quantile(samples, 1 - (1 - level) / 2))


def units_beating_baseline(f, method):
    def unit_error(m):
        g = f[f["method"] == m]
        return (g["mean"] - g["actual"]).abs().groupby(g["unit"]).sum() / g["actual"].groupby(g["unit"]).sum().clip(lower=1)
    return int((unit_error(method) < unit_error(BASE)).sum())
