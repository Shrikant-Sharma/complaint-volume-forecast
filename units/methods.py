"""The four forecasting methods of the many-units add-on. Each gives a point forecast and a range.

last_4_weeks   the unit's mean of the last four weeks. Its range comes from the unit's own past misses.
per_unit_glm   a negative binomial regression for each unit on its own: no pooling.
mlforecast     one LightGBM model for all units, built with mlforecast: lags, rolling means, the calendar.
hierarchical   one Bayesian count model in PyMC. Every unit has its own coefficients, drawn from a shared
               distribution, so a small unit borrows from the whole: partial pooling.

All four forecast week origin + h from weeks up to and including the origin.
"""
import os
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from unitlib import FEATURES, QUANTILES, clean_spikes

QCOLS = [f"q{int(q * 100):02d}" for q in QUANTILES]
CLIPPED = ["log_level", "trend", "seasonal"]          # held inside the range seen in training; holiday flags never are


def _frame(rows, mean, quantiles, method):
    out = rows[["unit", "origin", "origin_week"]].copy()
    out["method"] = method
    out["mean"] = np.asarray(mean, dtype=float)
    for j, c in enumerate(QCOLS):
        out[c] = np.maximum(np.asarray(quantiles)[:, j], 0.0)
    return out


# ---------------------------------------------------------------- baseline

def ratio_quantiles(train):
    """For each unit: quantiles of (actual + 1) / (level + 1) on its training rows."""
    ratio = (train["target"] + 1) / (train["raw_level"] + 1)
    return ratio.groupby(train["unit"]).quantile(QUANTILES).unstack()


def forecast_baseline(train, rows, pooled=False):
    """The mean of the last four weeks. pooled=True takes the range from all units together."""
    if pooled:
        q = np.quantile((train["target"] + 1) / (train["raw_level"] + 1), QUANTILES)
        ratios = np.tile(q, (len(rows), 1))
    else:
        ratios = ratio_quantiles(train).reindex(rows["unit"]).to_numpy()
    level = rows["raw_level"].to_numpy()
    return _frame(rows, level, (level[:, None] + 1) * ratios - 1, "last_4_weeks")


# ---------------------------------------------------------------- one count model per unit

def nb_quantiles(mu, alpha):
    """Quantiles of a negative binomial with variance mu + alpha * mu^2. alpha near 0 is a Poisson."""
    mu = np.asarray(mu, dtype=float)[:, None]
    if alpha < 1e-8:
        return stats.poisson.ppf(QUANTILES, mu)
    n = 1.0 / alpha
    return stats.nbinom.ppf(QUANTILES, n, n / (n + mu))


def fit_unit_glm(x, target):
    """Poisson first. Its Pearson residuals give the spread for the negative binomial, which is then fitted."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        poisson = sm.GLM(target, x, family=sm.families.Poisson()).fit()
        mu = poisson.fittedvalues
        dof = max(len(target) - x.shape[1], 1)
        alpha = float(max(np.sum(((target - mu) ** 2 - mu) / mu ** 2) / dof, 0.0))
        if alpha < 1e-8:
            return poisson.params, 0.0
        try:
            negbin = sm.GLM(target, x, family=sm.families.NegativeBinomial(alpha=alpha)).fit(start_params=poisson.params)
        except ValueError:          # the fit did not settle: keep the Poisson mean and the measured spread
            return poisson.params, alpha
        mu = negbin.fittedvalues
        alpha = float(max(np.sum(((target - mu) ** 2 - mu) / mu ** 2) / dof, 1e-8))
    return negbin.params, alpha


def forecast_per_unit(train, rows):
    """No pooling: every unit learns only from its own weeks."""
    parts = []
    for unit, new in rows.groupby("unit", sort=False):
        past = train[train["unit"] == unit]
        x = np.column_stack([np.ones(len(past)), past[FEATURES].to_numpy()])
        params, alpha = fit_unit_glm(x, past["target_clean"].to_numpy())
        now = new[FEATURES].copy()
        for c in CLIPPED:
            now[c] = now[c].clip(past[c].min(), past[c].max())
        mu = np.exp(np.column_stack([np.ones(len(now)), now.to_numpy()]) @ np.asarray(params))
        parts.append(_frame(new, mu, nb_quantiles(mu, alpha), "per_unit_glm"))
    return pd.concat(parts)


# ---------------------------------------------------------------- one model for all units, with mlforecast

def long_frame(wide, guard=True):
    """The table mlforecast wants: one row for each unit and week."""
    data = wide.apply(lambda col: clean_spikes(col.to_numpy())) if guard else wide
    long = data.stack().rename("y").reset_index()
    long.columns = ["ds", "unique_id", "y"]
    return long[["unique_id", "ds", "y"]].astype({"y": float})


def make_mlforecast(cfg, seed=None):
    import lightgbm as lgb
    from mlforecast import MLForecast
    from mlforecast.lag_transforms import RollingMean
    from mlforecast.target_transforms import Differences, GlobalSklearnTransformer, LocalStandardScaler
    from sklearn.preprocessing import FunctionTransformer

    seed = cfg["seed"] if seed is None else seed
    model = lgb.LGBMRegressor(n_estimators=cfg["n_estimators"], learning_rate=cfg["learning_rate"], num_leaves=cfg["num_leaves"],
                              subsample=cfg["subsample"], subsample_freq=1, colsample_bytree=cfg["colsample_bytree"],
                              random_state=seed, n_jobs=2, verbose=-1)
    return MLForecast(
        models={"point": model}, freq="7D", lags=cfg["lags"],
        lag_transforms={1: [RollingMean(window_size=4), RollingMean(window_size=13)]},
        date_features=["week", "month"],
        # Trees cannot forecast a value above what they have seen, and these counts keep reaching new highs.
        # So the model learns week-to-week changes of the log count, each unit's changes scaled by its own spread.
        target_transforms=[GlobalSklearnTransformer(FunctionTransformer(np.log1p, np.expm1)), Differences([1]), LocalStandardScaler()])


def ranges_from_past_misses(point, actual_ahead, h, weeks):
    """A range for each forecast, from the same unit's earlier misses.

    point[p, u]         the forecast made at origin p for week p + h
    actual_ahead[p, u]  the real count of week p + h
    Standing at origin p, the real count is known for the forecasts made at origins up to p - h. The last `weeks`
    of those give the ratios (actual + 1) / (forecast + 1), and their quantiles scale the new forecast.
    Returns quantiles[p, u, q]. Origins without `weeks` known misses get NaN.
    """
    point, actual_ahead = np.asarray(point, dtype=float), np.asarray(actual_ahead, dtype=float)
    ratio = (actual_ahead + 1) / (point + 1)
    out = np.full(point.shape + (len(QUANTILES),), np.nan)
    for p in range(weeks + h - 1, len(point)):
        known = ratio[p - h - weeks + 1:p - h + 1]
        out[p] = np.maximum((point[p] + 1) * np.quantile(known, QUANTILES, axis=0) - 1, 0.0).T
    return out


def range_run_in(h, refit_every, weeks):
    """Origins to forecast before the first scored one, so that every scored origin has `weeks` known misses.
    Rounded up to whole refit blocks, so the refits fall on the same weeks as for the other methods."""
    return -(-(weeks + h - 1) // refit_every) * refit_every


def backtest_mlforecast(wide, h, n_origins, refit_every, cfg, seed=None, guard=True):
    """Forecasts for the last n_origins origins whose target week is known, refitted every refit_every origins.

    The model forecasts one week at a time and feeds each forecast back in, h times. Its range comes from its own
    past misses, unit by unit (ranges_from_past_misses), so the back-test starts a run-in earlier than it is scored.
    mlforecast's built-in intervals are not used here: between refits its cross-validation pools the misses of all
    units into one band in absolute counts. See DECISIONS.md, lesson 3, and 05_library_range.py.
    """
    long = long_frame(wide, guard)
    run_in = range_run_in(h, refit_every, cfg["range_weeks"])
    cv = make_mlforecast(cfg, seed).cross_validation(
        long, n_windows=n_origins + run_in, h=h, step_size=1, refit=refit_every, input_size=cfg["input_weeks"])
    cv = cv[cv["ds"] == cv["cutoff"] + pd.to_timedelta(7 * h, unit="D")]                 # keep the forecast h weeks ahead
    point = cv.pivot(index="cutoff", columns="unique_id", values="point").reindex(columns=wide.columns).clip(lower=0.0)
    week_index = {w: i for i, w in enumerate(wide.index)}
    origins = np.array([week_index[w] for w in point.index])
    assert len(origins) == n_origins + run_in and (np.diff(origins) == 1).all()
    actual_ahead = wide.to_numpy(dtype=float)[origins + h]                                # raw counts: the guard is not applied
    quantiles = ranges_from_past_misses(point.to_numpy(), actual_ahead, h, cfg["range_weeks"])
    parts = []
    for p in range(run_in, len(origins)):
        part = pd.DataFrame({"unit": wide.columns, "origin": origins[p], "origin_week": point.index[p], "method": "mlforecast",
                             "mean": point.to_numpy()[p]})
        for j, c in enumerate(QCOLS):
            part[c] = quantiles[p, :, j]
        parts.append(part)
    return pd.concat(parts, ignore_index=True)


# ---------------------------------------------------------------- the hierarchical model, in PyMC

SHARED = ["trend", "seasonal", "thanksgiving", "year_end", "july_4"]


def fit_hierarchical(train, n_units, cfg, seed=None):
    """Partial pooling. Returns the posterior draws as plain arrays, and each unit's centre.

    For unit s:   log(mean) = centre_s + a_s + b_s * (log_level - centre_s) + shared effects
    a_s and b_s come from distributions shared by all units, so a unit with little or noisy history is pulled
    towards the others. The spread of the counts is also the unit's own, drawn from a shared distribution.

    a_s and b_s are written as "shared mean + shared spread * a standard normal draw" (non-centred), because the
    units differ little and that form samples well then. The spread is written directly (centred), because every
    unit's own weeks say a lot about its spread, and that form samples well then. If the units all had the same
    spread, the centred form would sample badly, and the count of divergences would show it.
    """
    import pymc as pm

    seed = cfg["seed"] if seed is None else seed
    u = train["u"].to_numpy()
    centre = np.zeros(n_units)
    centre_seen = train.groupby("u")["log_level"].mean()
    centre[centre_seen.index.to_numpy()] = centre_seen.to_numpy()
    x = train["log_level"].to_numpy() - centre[u]
    shared = train[SHARED].to_numpy()
    y = np.round(train["target_clean"].to_numpy()).astype("int64")
    with pm.Model():
        a_mean = pm.Normal("a_mean", 0.0, 0.5)
        a_sd = pm.HalfNormal("a_sd", 0.3)
        b_mean = pm.Normal("b_mean", 1.0, 0.5)
        b_sd = pm.HalfNormal("b_sd", 0.3)
        a = pm.Deterministic("a", a_mean + a_sd * pm.Normal("a_raw", 0.0, 1.0, shape=n_units))
        b = pm.Deterministic("b", b_mean + b_sd * pm.Normal("b_raw", 0.0, 1.0, shape=n_units))
        beta = pm.Normal("beta", 0.0, 0.5, shape=len(SHARED))
        s_mean = pm.Normal("s_mean", -3.0, 2.0)                    # log of the spread: variance = mean + spread * mean^2
        s_sd = pm.HalfNormal("s_sd", 1.0)
        log_spread = pm.Normal("log_spread", s_mean, s_sd, shape=n_units)
        mu = pm.math.exp(centre[u] + a[u] + b[u] * x + pm.math.dot(shared, beta))
        pm.NegativeBinomial("y", mu=mu, alpha=pm.math.exp(-log_spread[u]), observed=y)
        kwargs = dict(draws=cfg["draws"], tune=cfg["tune"], chains=cfg["chains"], cores=min(cfg["chains"], os.cpu_count() or 1),
                      random_seed=seed, progressbar=False)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            use_nutpie = cfg.get("sampler", "nutpie") == "nutpie"
            if use_nutpie:
                try:
                    import nutpie  # noqa: F401  the faster sampler, and it needs no C compiler
                except ImportError:
                    use_nutpie = False
            # "sampler": "pymc" in settings.json switches to PyMC's own sampler: slower, and a way out if nutpie fails on a machine
            idata = pm.sample(nuts_sampler="nutpie" if use_nutpie else "pymc", **kwargs)
    post = idata.posterior if hasattr(idata, "posterior") else idata["posterior"]
    draws = {name: np.asarray(post[name]).reshape((-1,) + np.asarray(post[name]).shape[2:])
             for name in ("a", "b", "beta", "log_spread", "a_mean", "a_sd", "b_mean", "b_sd", "s_mean", "s_sd")}
    stats_ = idata.sample_stats if hasattr(idata, "sample_stats") else idata["sample_stats"]
    draws["divergences"] = int(np.asarray(stats_["diverging"]).sum()) if "diverging" in stats_ else 0
    draws["r_hat_max"], draws["ess_min"] = sampler_checks(post)
    draws["centre"] = centre
    draws["x_range"] = {c: (float(train[c].min()), float(train[c].max())) for c in CLIPPED}
    return draws


def sampler_checks(post):
    """The largest R-hat and the smallest effective sample size over every parameter of the fit.

    R-hat compares the chains with each other: near 1.00 means they agree. The effective sample size is how many
    independent draws the correlated draws are worth.
    """
    import arviz as az

    data = post.to_dataset() if hasattr(post, "to_dataset") else post          # arviz 1.x hands back a tree of datasets
    r_hat, ess = az.rhat(data), az.ess(data)
    return (max(float(np.asarray(r_hat[name]).max()) for name in data.data_vars),
            min(float(np.asarray(ess[name]).min()) for name in data.data_vars))


def forecast_hierarchical(draws, rows, seed=0):
    """Posterior predictive mean and quantiles for each row: every draw of the coefficients, then a count."""
    rng = np.random.default_rng(seed)
    now = rows[FEATURES].copy()
    for c in CLIPPED:
        now[c] = now[c].clip(*draws["x_range"][c])
    u = rows["u"].to_numpy()
    x = now["log_level"].to_numpy() - draws["centre"][u]
    eta = (draws["centre"][u][None, :] + draws["a"][:, u] + draws["b"][:, u] * x[None, :]
           + draws["beta"] @ now[SHARED].to_numpy().T)                       # draws by rows
    mu = np.exp(eta)
    n = np.exp(-draws["log_spread"][:, u])                                   # numpy's n: variance = mu + mu^2 / n
    counts = rng.negative_binomial(n, n / (n + mu))
    return _frame(rows, mu.mean(axis=0), np.quantile(counts, QUANTILES, axis=0).T, "hierarchical")
