"""Step 5. A check on a library: mlforecast's built-in range, unit by unit.

    python units/05_library_range.py         (about a minute)

mlforecast can give every forecast a range (conformal intervals). When a model is fitted it replays the weeks
before, keeps each unit's misses, and builds that unit's range from them. This back-test refits every 13 weeks.
In the 12 weeks between two refits, the library's cross-validation does not reuse those misses. It measures new
ones and pools them over all units, in counts. A unit with 20 complaints a week and a unit with 14,000 then get
the same plus-or-minus. That is why the add-on builds the range itself (methods.ranges_from_past_misses).

This step runs the back-test once with the built-in range and sets it beside the add-on's own, which it reads
from results/forecasts.csv. Run step 1 first.
"""
import os
import warnings

import numpy as np
import pandas as pd

import methods
from unitlib import RESULTS, load_weekly, md_table, settings, size_bands, write

BUILT_IN_WINDOWS = 10      # how many past windows the library replays for its misses


def built_in(wide, h, s):
    """The back-test with the library's own range. One row for each unit and origin."""
    from mlforecast.utils import PredictionIntervals

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)       # the library warns when its pooled band sits to one side
        cv = methods.make_mlforecast(s["mlforecast"]).cross_validation(
            methods.long_frame(wide), n_windows=s["backtest_weeks"], h=h, step_size=1, refit=s["refit_every_weeks"],
            input_size=s["mlforecast"]["input_weeks"],
            prediction_intervals=PredictionIntervals(n_windows=BUILT_IN_WINDOWS, h=h), level=[80])
    cv = cv[cv["ds"] == cv["cutoff"] + pd.to_timedelta(7 * h, unit="D")]
    week_index = {w: i for i, w in enumerate(wide.index)}
    out = pd.DataFrame({"unit": cv["unique_id"].to_numpy(), "origin": cv["cutoff"].map(week_index).to_numpy(),
                        "mean": cv["point"].to_numpy(), "low": cv["point-lo-80"].to_numpy(), "high": cv["point-hi-80"].to_numpy()})
    out["actual"] = wide.to_numpy(dtype=float)[out["origin"].to_numpy() + h, [wide.columns.get_loc(u) for u in out["unit"]]]
    out["refit_week"] = (out["origin"] - out["origin"].min()) % s["refit_every_weeks"] == 0
    out["plus_or_minus"] = (out["high"] - out["low"]) / 2
    out["held"] = (out["actual"] >= out["low"]) & (out["actual"] <= out["high"])
    return out


def main():
    s = settings()
    wide = load_weekly()
    h = s["horizons"][0]
    band, median = size_bands(wide, s["backtest_weeks"])
    lib = built_in(wide, h, s)
    lib["band"] = lib["unit"].map(band)
    own = pd.read_csv(os.path.join(RESULTS, "forecasts.csv"))
    own = own[(own["method"] == "mlforecast") & (own["h"] == h)].copy()
    own["band"] = own["unit"].map(band)
    own["held"] = (own["actual"] >= own["q10"]) & (own["actual"] <= own["q90"])
    assert np.allclose(lib.sort_values(["origin", "unit"])["mean"].clip(lower=0), own.sort_values(["origin", "unit"])["mean"]), \
        "the point forecasts should be the same: only the range differs"

    first = int(lib["origin"].min())
    order = median.sort_values().index
    shown = list(order[:3]) + list(order[len(order) // 2 - 1:len(order) // 2 + 2]) + list(order[-3:])
    at_refit, after = lib[lib["origin"] == first].set_index("unit"), lib[lib["origin"] == first + 1].set_index("unit")
    widths = pd.DataFrame([{"unit": u,
                            "forecast_at_the_refit": at_refit.loc[u, "mean"], "plus_or_minus_at_the_refit": at_refit.loc[u, "plus_or_minus"],
                            "forecast_a_week_later": after.loc[u, "mean"], "plus_or_minus_a_week_later": after.loc[u, "plus_or_minus"]}
                           for u in shown])
    distinct = lib.groupby(["origin", "refit_week"])["plus_or_minus"].agg(lambda x: x.round(3).nunique()).reset_index()
    rows = []
    for label, sub in (("small", "small"), ("medium", "medium"), ("large", "large"), ("all units", None)):
        pick = (lambda f: f if sub is None else f[f["band"] == sub])
        rows.append({"units": label,
                     "library_at_refit_weeks": pick(lib[lib["refit_week"]])["held"].mean() * 100,
                     "library_between_refits": pick(lib[~lib["refit_week"]])["held"].mean() * 100,
                     "library_all_weeks": pick(lib)["held"].mean() * 100,
                     "add_on_all_weeks": pick(own)["held"].mean() * 100})
    held = pd.DataFrame(rows)
    widths.to_csv(os.path.join(RESULTS, "library_range_widths.csv"), index=False)
    held.to_csv(os.path.join(RESULTS, "library_range_held.csv"), index=False)
    n_refit, n_between = int(lib["refit_week"].sum() // wide.shape[1]), int((~lib["refit_week"]).sum() // wide.shape[1])
    write("library_range.md", [
        "# The library's built-in range, unit by unit",
        f"mlforecast's own 80% range over the same {lib['origin'].nunique()} origin weeks, {h} weeks ahead: {n_refit} refit weeks "
        f"and {n_between} weeks between refits. The point forecasts are the same as in step 1. Only the range differs.",
        "## The plus-or-minus of the 80% range, at the first refit week and one week later",
        "Nine units: the three smallest, three from the middle and the three largest. Counts of complaints, in the first weeks of the back-test.",
        md_table(widths),
        f"At a refit week the {wide.shape[1]} units have {int(distinct[distinct['refit_week']]['plus_or_minus'].median())} different "
        f"plus-or-minus values (the median over refit weeks). In a week between refits they have "
        f"{int(distinct[~distinct['refit_week']]['plus_or_minus'].median())}.",
        "## How often the 80% range held, in percent",
        "The last column is the range this add-on uses: each unit's own past misses, as ratios.",
        md_table(held)])


if __name__ == "__main__":
    main()
