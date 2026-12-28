"""The forecasting methods: two baselines and two count models, each with a range.

Every method forecasts the count for one product line, h weeks after the origin week,
using only weeks up to and including the origin.
"""
import datetime as dt
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from common import LINE_OF, OTHER, RAW

QUANTILES = [0.05, 0.10, 0.25, 0.50, 0.75, 0.80, 0.90, 0.95]
MODELS = ["last_4_weeks", "seasonal", "poisson", "negative_binomial"]
FEATURES = ["const", "log_level", "trend", "seasonal", "thanksgiving", "year_end", "july_4"]


def load_weekly(path=RAW):
    """Weeks down, product lines across, every week present."""
    raw = pd.read_csv(path, parse_dates=["week"])
    raw["line"] = raw["product"].map(LINE_OF).fillna(OTHER)
    wide = raw.pivot_table(index="week", columns="line", values="count", aggfunc="sum")
    weeks = pd.date_range(wide.index.min(), wide.index.max(), freq="7D")
    missing = weeks.difference(wide.index)
    if len(missing):
        raise ValueError(f"Missing source week: {missing[0].date()}")
    return wide.reindex(weeks).fillna(0).astype(int)


def holiday_flags(week):
    """Flags for the Monday-to-Sunday week starting on `week`."""
    start = pd.Timestamp(week).date()
    days = [start + dt.timedelta(days=i) for i in range(7)]
    november = [d for d in (dt.date(start.year, 11, 1) + dt.timedelta(days=i) for i in range(30)) if d.weekday() == 3]
    thanksgiving = november[3]
    return (float(thanksgiving in days),
            float(any((d.month, d.day) in ((12, 25), (1, 1)) for d in days)),
            float(any((d.month, d.day) == (7, 4) for d in days)))


def feature_row(y, weeks, origin, h):
    """Inputs for the forecast of week origin + h. `y` is one line's counts, `origin` an index into it."""
    level = y[origin - 3:origin + 1].mean()
    earlier = y[origin - 16:origin - 12].mean()
    year_ago_target = y[origin + h - 52]
    year_ago_level = y[origin - 52 - 3:origin - 52 + 1].mean()
    thanksgiving, year_end, july_4 = holiday_flags(weeks[origin] + pd.Timedelta(days=7 * h))
    return [1.0, np.log(level + 1), np.log((level + 1) / (earlier + 1)),
            np.log((year_ago_target + 1) / (year_ago_level + 1)), thanksgiving, year_end, july_4]


def clean_spikes(y, window=8, factor=3.0, patience=4, floor=10.0):
    """A copy of y with one-off spikes replaced by the median of the weeks before.

    A week counts as a spike when it is more than `factor` times the usual week: the median of the previous
    `window` cleaned weeks, counted as at least `floor`. So nothing under factor * floor (30 complaints) is ever
    a spike: on counts that small, three times the usual week is ordinary noise or ordinary growth.
    It uses only earlier weeks, so it can be applied at any origin. After `patience` spike weeks in a row the new
    level is accepted as real: the weeks that follow are kept as they are.

    This is the same function as clean_spikes in units/unitlib.py: one guard for the whole repository.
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


def first_usable_origin():
    return 52 + 3     # a year of history and four weeks for the level


def training_set(y, weeks, origin, h, train_weeks):
    """Past origins whose target week is already known at `origin`."""
    last = origin - h
    first = max(first_usable_origin(), last - train_weeks + 1)
    idx = np.arange(first, last + 1)
    x = np.array([feature_row(y, weeks, s, h) for s in idx])
    return x, y[idx + h].astype(float)


def nb_quantiles(mu, alpha):
    if alpha < 1e-8:
        return stats.poisson.ppf(QUANTILES, mu)
    n = 1.0 / alpha
    return stats.nbinom.ppf(QUANTILES, n, n / (n + mu))


def fit_count_models(x, target):
    """Poisson first. Its Pearson residuals give the spread for the negative binomial, which is then fitted."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        poisson = sm.GLM(target, x, family=sm.families.Poisson()).fit()
        mu = poisson.fittedvalues
        if not poisson.converged or not np.isfinite(poisson.params).all() or not np.all(np.isfinite(mu) & (mu > 0)):
            raise ValueError("Unusable Poisson fit")
        dof = max(len(target) - x.shape[1], 1)
        # variance = mu + alpha * mu^2, so alpha is the mean of ((y - mu)^2 - mu) / mu^2
        alpha = float(max(np.sum(((target - mu) ** 2 - mu) / mu ** 2) / dof, 0.0))
        if not np.isfinite(alpha):
            raise ValueError("Unusable dispersion")
        if alpha < 1e-8:
            return poisson, poisson, 0.0, "poisson_limit"
        try:
            negbin = sm.GLM(target, x, family=sm.families.NegativeBinomial(alpha=alpha)).fit(start_params=poisson.params)
            mu = negbin.fittedvalues
            if not negbin.converged or not np.isfinite(negbin.params).all() or not np.all(np.isfinite(mu) & (mu > 0)):
                raise ValueError("Unusable negative binomial fit")
        except (ValueError, np.linalg.LinAlgError, FloatingPointError, OverflowError):
            return poisson, poisson, alpha, "poisson_fallback"
        alpha = float(max(np.sum(((target - mu) ** 2 - mu) / mu ** 2) / dof, 1e-8))
    return poisson, negbin, alpha, "fitted"


def forecast_one(y, weeks, origin, h, train_weeks=156, guard=True):
    """Every method's forecast for week origin + h. Returns {model: (mean, quantiles, extra)}.

    guard: the count models are fitted on history with one-off spikes taken out, and their inputs are
    held inside the range seen in training. Without it, one spike week bends a log-linear model so far
    that it forecasts numbers no week has ever reached. The baselines always use the raw counts.
    """
    y = np.asarray(y, dtype=float)
    x, target = training_set(y, weeks, origin, h, train_weeks)
    now = np.array(feature_row(y, weeks, origin, h))
    baseline_x, baseline_target, baseline_now = x, target, now
    if guard:                                            # the count models learn from history with spikes taken out
        cleaned = np.concatenate([clean_spikes(y[:origin + 1]), y[origin + 1:]])
        x, target = training_set(cleaned, weeks, origin, h, train_weeks)
        now = np.array(feature_row(cleaned, weeks, origin, h))
    guarded = np.clip(now, x.min(axis=0), x.max(axis=0)) if guard else now
    guarded[4:] = now[4:]                                # holiday flags are never clipped
    out = {}

    # Baselines. Their range comes from how far off the same rule was on the training weeks.
    level_then = np.exp(baseline_x[:, 1])              # level + 1 at each past origin
    level_now = np.exp(baseline_now[1])
    for name, past, point in (
            ("last_4_weeks", level_then - 1, level_now - 1),
            ("seasonal", (level_then - 1) * np.exp(baseline_x[:, 3]), (level_now - 1) * np.exp(baseline_now[3]))):
        ratio = (baseline_target + 1) / (np.maximum(past, 0) + 1)
        out[name] = (max(point, 0.0), np.maximum((point + 1) * np.quantile(ratio, QUANTILES) - 1, 0), {})

    poisson, negbin, alpha, status = fit_count_models(x, target)
    mu_p = float(np.exp(guarded @ poisson.params))
    mu_n = float(np.exp(guarded @ negbin.params))
    out["poisson"] = (mu_p, stats.poisson.ppf(QUANTILES, mu_p), {})
    out["negative_binomial"] = (mu_n, nb_quantiles(mu_n, alpha),
                                {"alpha": alpha, "fit_status": status, "coefficients": dict(zip(FEATURES, negbin.params))})
    return out


def forecast_table(wide, origin_week, horizons, train_weeks=156, lines=None, guard=True):
    """Forecast rows for every line, horizon and model from one origin week."""
    weeks = wide.index
    origin = weeks.get_loc(pd.Timestamp(origin_week))
    rows = []
    for line in (lines or list(wide.columns)):
        y = wide[line].to_numpy()
        for h in horizons:
            for model, (mean, quantiles, extra) in forecast_one(y, weeks, origin, h, train_weeks, guard).items():
                row = {"origin": weeks[origin].date().isoformat(),
                       "target": (weeks[origin] + pd.Timedelta(days=7 * h)).date().isoformat(),
                       "line": line, "h": h, "model": model, "mean": round(mean, 1)}
                row.update({f"q{int(q * 100):02d}": round(float(v), 1) for q, v in zip(QUANTILES, quantiles)})
                if model == "negative_binomial":
                    row["fit_status"] = extra["fit_status"]
                    row["alpha"] = round(extra["alpha"], 5)
                rows.append(row)
    return pd.DataFrame(rows)


def pinball(actual, forecast, q):
    diff = np.asarray(actual, dtype=float) - np.asarray(forecast, dtype=float)
    return np.where(diff >= 0, q * diff, (q - 1) * diff)
