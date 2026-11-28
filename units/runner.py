"""The back-test loop, shared by steps 1, 3 and 4."""
import time

import numpy as np
import pandas as pd

import methods
from unitlib import FEATURES, METHODS, feature_table, size_bands


def origins_to_score(n_weeks, h, n_origins):
    """The last n_origins origins whose target week is already known."""
    last = n_weeks - 1 - h
    return list(range(last - n_origins + 1, last + 1))


def blocks(wide, h, s):
    """For each refit: the training rows, and the rows to forecast until the next refit."""
    table = feature_table(wide, h)
    origins = origins_to_score(len(wide), h, s["backtest_weeks"])
    every = s["refit_every_weeks"]
    for r in origins[::every]:
        train = table[(table["origin"] <= r - h) & (table["origin"] > r - h - s["train_weeks"])]
        rows = table[(table["origin"] >= r) & (table["origin"] < r + every) & (table["origin"] <= origins[-1])]
        yield r, train, rows


def backtest(wide, h, s, which=METHODS, seed=None, log=print):
    parts, coefficients = [], None
    sampler = {"fits": 0, "divergences": 0, "largest_r_hat": None, "smallest_ess": None}
    refits = list(blocks(wide, h, s))
    for i, (r, train, rows) in enumerate(refits):
        note = ""
        if "last_4_weeks" in which:
            parts.append(methods.forecast_baseline(train, rows))
        if "per_unit_glm" in which:
            parts.append(methods.forecast_per_unit(train, rows))
        if "hierarchical" in which:
            started = time.time()
            draws = methods.fit_hierarchical(train, wide.shape[1], s["hierarchical"], seed)
            sampler["fits"] += 1
            sampler["divergences"] += draws["divergences"]
            sampler["largest_r_hat"] = round(max(sampler["largest_r_hat"] or 0.0, draws["r_hat_max"]), 3)
            sampler["smallest_ess"] = round(min(sampler["smallest_ess"] or np.inf, draws["ess_min"]))
            note = (f", hierarchical fit {time.time() - started:.0f} s, {draws['divergences']} divergences, "
                    f"largest R-hat {draws['r_hat_max']:.3f}, smallest effective sample {draws['ess_min']:.0f}")
            parts.append(methods.forecast_hierarchical(draws, rows, seed=r))
            if i == len(refits) - 1:
                coefficients = last_refit_coefficients(wide, train, draws)
        log(f"  h={h}: refit {i + 1} of {len(refits)} at {wide.index[r].date()}{note}")
    if "mlforecast" in which:
        parts.append(methods.backtest_mlforecast(wide, h, s["backtest_weeks"], s["refit_every_weeks"], s["mlforecast"], seed))
        log(f"  h={h}: mlforecast done")
    out = pd.concat(parts, ignore_index=True)
    table = feature_table(wide, h, first=out["origin"].min(), last=out["origin"].max())
    actual = table.set_index(["unit", "origin"])["target"]
    out["actual"] = actual.reindex(pd.MultiIndex.from_frame(out[["unit", "origin"]])).to_numpy()
    out["target_week"] = out["origin_week"] + pd.to_timedelta(7 * h, unit="D")
    out["h"] = h
    return out, coefficients, sampler


def last_refit_coefficients(wide, train, draws):
    """Each unit's slope on its own level: fitted alone, and fitted with partial pooling. For the pooling table."""
    rows = []
    band, median = size_bands(wide)
    for u, unit in enumerate(wide.columns):
        past = train[train["unit"] == unit]
        x = np.column_stack([np.ones(len(past)), past[FEATURES].to_numpy()])
        params, alpha = methods.fit_unit_glm(x, past["target_clean"].to_numpy())
        rows.append({"unit": unit, "band": band[unit], "median_weekly_count": float(median[unit]),
                     "slope_alone": float(np.asarray(params)[1]), "spread_alone": alpha,
                     "slope_pooled": float(draws["b"][:, u].mean()), "spread_pooled": float(np.exp(draws["log_spread"][:, u]).mean())})
    return pd.DataFrame(rows)
