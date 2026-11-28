"""Step 2. Score the back-test: error, bias, how often the range held, by unit size, and against the baseline.

    python units/02_score.py

Reads results/forecasts.csv and writes results/scores.md, with the tables as CSV files beside it.
"""
import os

import pandas as pd

from unitlib import (BASE, METHODS, NAMES, RESULTS, gap_interval, load_weekly, md_table, score, settings, size_bands,
                     units_beating_baseline, write)

def main():
    s = settings()
    f = pd.read_csv(os.path.join(RESULTS, "forecasts.csv"), parse_dates=["origin_week", "target_week"])
    wide = load_weekly()
    band, median = size_bands(wide, s["backtest_weeks"])
    f["band"] = f["unit"].map(band)
    present = [m for m in METHODS if m in set(f["method"])]
    parts = ["# Many units: the back-test"]
    for h in sorted(f["h"].unique()):
        fh = f[f["h"] == h]
        n_weeks = fh["target_week"].nunique()
        parts.append(f"{fh['unit'].nunique()} units, {n_weeks} target weeks from {fh['target_week'].min().date()} to "
                     f"{fh['target_week'].max().date()}, each forecast {h} weeks ahead. "
                     f"The range is the 80% range: it should hold the real count about 80 times in 100.")

        overall = pd.DataFrame([{"method": NAMES[m], **score(fh[fh["method"] == m])} for m in present])
        overall.to_csv(os.path.join(RESULTS, f"scores_overall_h{h}.csv"), index=False)
        parts += [f"## All units together, {h} weeks ahead", md_table(overall)]

        rows = []
        for m in present:
            g = fh[fh["method"] == m]
            total = g.groupby("target_week")[["mean", "actual"]].sum()
            rows.append({"method": NAMES[m], "error_pct_of_total": (total["mean"] - total["actual"]).abs().sum() / total["actual"].sum() * 100,
                         "bias_pct": (total["mean"] - total["actual"]).sum() / total["actual"].sum() * 100,
                         "weeks_forecast_too_low": int((total["mean"] < total["actual"]).sum()), "of_weeks": len(total)})
        totals = pd.DataFrame(rows)
        totals.to_csv(os.path.join(RESULTS, f"scores_total_h{h}.csv"), index=False)
        parts += ["## The weekly total across all units",
                  "Each method's unit forecasts added up, against the real total. This is the number a plan for overall capacity would use.",
                  md_table(totals)]

        rows = []
        for b in ("small", "medium", "large"):
            units = band[band == b].index
            for m in present:
                g = fh[(fh["method"] == m) & (fh["band"] == b)]
                sc = score(g)
                rows.append({"size": b, "units": len(units), "median_weekly_count": float(median[units].median()), "method": NAMES[m],
                             "error_pct_of_volume": sc["error_pct_of_volume"], "median_unit_error_pct": sc["median_unit_error_pct"],
                             "range_held_pct": sc["range_held_pct"]})
        by_band = pd.DataFrame(rows)
        by_band.to_csv(os.path.join(RESULTS, f"scores_by_size_h{h}.csv"), index=False)
        parts += ["## By unit size", "Thirds of the units, by median weekly count over the back-test years.", md_table(by_band)]

        rows = []
        for m in present:
            if m == BASE:
                continue
            for label, units in (("all units", None), ("small units", list(band[band == "small"].index))):
                gap, low, high = gap_interval(fh, m, units)
                sub = fh if units is None else fh[fh["unit"].isin(units)]
                rows.append({"method": NAMES[m], "compared_on": label, "gap_points": gap, "interval_low": low, "interval_high": high,
                             "units_better_than_baseline": str(units_beating_baseline(sub, m)), "of": str(sub["unit"].nunique())})
            gap, low, high = gap_interval(fh, m, total=True)
            rows.append({"method": NAMES[m], "compared_on": "the weekly total", "gap_points": gap, "interval_low": low, "interval_high": high,
                         "units_better_than_baseline": "", "of": ""})
        gaps = pd.DataFrame(rows)
        gaps.to_csv(os.path.join(RESULTS, f"scores_gap_h{h}.csv"), index=False)
        parts += ["## Against the baseline",
                  "The gap is the method's error minus the baseline's, in points of volume. Below zero is better than the baseline. "
                  "The interval is a 95% interval from resampling 13-week blocks of weeks, with the fitted models held fixed. "
                  "It does not cover the training draw: 03_seed_check.py does that.", md_table(gaps, digits=2)]

        path = os.path.join(RESULTS, f"coefficients_last_refit_h{h}.csv")
        if os.path.exists(path):
            c = pd.read_csv(path)
            rows = []
            for label, sub in (("all units", c), ("small units", c[c["band"] == "small"]), ("large units", c[c["band"] == "large"])):
                rows.append({"units": label, "slope_spread_alone": sub["slope_alone"].std(), "slope_spread_pooled": sub["slope_pooled"].std(),
                             "lowest_alone": sub["slope_alone"].min(), "highest_alone": sub["slope_alone"].max(),
                             "lowest_pooled": sub["slope_pooled"].min(), "highest_pooled": sub["slope_pooled"].max()})
            pooling = pd.DataFrame(rows)
            pooling.to_csv(os.path.join(RESULTS, f"pooling_h{h}.csv"), index=False)
            parts += ["## What pooling did to the unit slopes, at the last refit",
                      "The slope is how strongly a unit's next count follows its own recent level. Fitted alone, each unit gets whatever "
                      "its own weeks say. With partial pooling, a unit's slope is pulled towards the others, and more so when its own weeks are noisy.",
                      md_table(pooling, digits=3)]
    write("scores.md", parts)


if __name__ == "__main__":
    main()
