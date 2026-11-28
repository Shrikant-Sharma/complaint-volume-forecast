"""Step 3. The seed check: retrain before a gain is quoted.

    python units/03_seed_check.py            every seed in settings.json (about 25 minutes)
    python units/03_seed_check.py --quick    two seeds for each method

Two of the four methods are trained with random draws: the LightGBM model samples rows and columns, and the
hierarchical model is fitted by a sampler. One run of each is one draw. So each is run again from other seeds,
as a full back-test, and its gap to the baseline is given as a range. The baseline and the per-unit count model
have no random draw: they give the same numbers every time.
"""
import argparse
import json
import os

import pandas as pd

from runner import backtest
from unitlib import BASE, NAMES, RESULTS, load_weekly, md_table, score, settings, size_bands, total_error, wape, write


def one_line(method, seed, mine, base, small, sampler):
    """Scores for one seed of one method, beside the baseline on the same rows."""
    gap = lambda a, b: (wape(a["actual"], a["mean"]) - wape(b["actual"], b["mean"])) * 100
    ms, bs = mine[mine["unit"].isin(small)], base[base["unit"].isin(small)]
    sc = score(mine)
    return {"method": NAMES[method], "seed": seed,
            "error_pct": wape(mine["actual"], mine["mean"]) * 100, "gap_points": gap(mine, base),
            "small_error_pct": wape(ms["actual"], ms["mean"]) * 100, "small_gap_points": gap(ms, bs),
            "total_error_pct": total_error(mine), "total_gap_points": total_error(mine) - total_error(base),
            "bias_pct": sc["bias_pct"], "range_held_pct": sc["range_held_pct"],
            "divergences": sampler.get("divergences"), "largest_r_hat": sampler.get("largest_r_hat"), "smallest_ess": sampler.get("smallest_ess")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true", help="two seeds for each method")
    args = parser.parse_args()
    s = settings()
    wide = load_weekly()
    h = s["horizons"][0]
    band, _ = size_bands(wide, s["backtest_weeks"])
    small = list(band[band == "small"].index)
    stored = pd.read_csv(os.path.join(RESULTS, "forecasts.csv"), parse_dates=["origin_week", "target_week"])
    stored = stored[stored["h"] == h]
    base = stored[stored["method"] == BASE].sort_values(["unit", "origin"])
    with open(os.path.join(RESULTS, "backtest_info.json"), encoding="utf-8") as f:
        stored_sampler = json.load(f).get(f"sampler_h{h}", {})
    rows = []
    for method, key in (("mlforecast", "mlforecast_seeds"), ("hierarchical", "hierarchical_seeds")):
        seeds = s["seed_check"][key][:2] if args.quick else s["seed_check"][key]
        for seed in seeds:
            if seed == s[method]["seed"] and method in set(stored["method"]):
                mine, sampler = stored[stored["method"] == method], stored_sampler      # the back-test's own run is this seed
            else:
                mine, _, sampler = backtest(wide, h, s, [method], seed=seed, log=lambda *_: None)
            mine = mine.sort_values(["unit", "origin"])
            assert (mine["origin"].to_numpy() == base["origin"].to_numpy()).all()
            rows.append(one_line(method, seed, mine, base, small, sampler if method == "hierarchical" else {}))
            print(f"  {method} seed {seed}: gap {rows[-1]['gap_points']:+.2f} points, small units {rows[-1]['small_gap_points']:+.2f}, "
                  f"weekly total {rows[-1]['total_gap_points']:+.2f}", flush=True)
    seeds = pd.DataFrame(rows)
    seeds.to_csv(os.path.join(RESULTS, "seed_check.csv"), index=False)
    summary = seeds.groupby("method", sort=False).agg(
        seeds=("seed", "count"), gap_lowest=("gap_points", "min"), gap_highest=("gap_points", "max"),
        small_gap_lowest=("small_gap_points", "min"), small_gap_highest=("small_gap_points", "max"),
        total_gap_lowest=("total_gap_points", "min"), total_gap_highest=("total_gap_points", "max"),
        bias_lowest=("bias_pct", "min"), bias_highest=("bias_pct", "max"),
        range_held_lowest=("range_held_pct", "min"), range_held_highest=("range_held_pct", "max")).reset_index()
    summary.to_csv(os.path.join(RESULTS, "seed_check_summary.csv"), index=False)
    write("seed_check.md", [
        f"# The seed check, {h} weeks ahead",
        "The gap is the method's error minus the baseline's, in points of volume. Below zero is better than the baseline. "
        "Every seed is a full back-test: every refit is trained again. Three gaps are shown: unit by unit over all units, "
        "unit by unit over the small units, and on the weekly total across units. For the hierarchical model the last three "
        "columns are the sampler's own checks over the 12 fits of that seed.",
        "## The range across seeds", md_table(summary, digits=2),
        "## Every seed", md_table(seeds, digits=2)])


if __name__ == "__main__":
    main()
