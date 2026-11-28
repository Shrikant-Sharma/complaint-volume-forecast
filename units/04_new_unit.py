"""Step 4. The new-unit test: what can be said about a unit that has only 12 weeks of history?

    python units/04_new_unit.py              (about 6 minutes)

Nine units, three of each size, are treated as new at every refit: all but their last 12 weeks are hidden from the
models, and their trend and year-ago inputs are set to zero, because a new unit has neither. With a 6-week horizon
that leaves three finished weeks to learn from. Then:

  the count model for the unit alone   cannot be fitted: seven coefficients, three rows
  last 4 weeks, own range              has three past misses to build a range from, so the range means nothing
  last 4 weeks, pooled range           the unit's own level, with the range of the other units' misses
  hierarchical, new unit               the unit's own level, with coefficients and spread borrowed from the others
"""
import os

import numpy as np
import pandas as pd

import methods
from runner import blocks
from unitlib import FEATURES, NAMES, RESULTS, load_weekly, md_table, score, settings, size_bands, write


def pick_units(band, per_band, seed):
    rng = np.random.default_rng(seed)
    return [u for b in ("small", "medium", "large") for u in sorted(rng.choice(band[band == b].index.to_numpy(), per_band, replace=False))]


def restrict(train, rows, new_units, r, weeks):
    """Hide all but the last `weeks` weeks of the new units, and zero the inputs a new unit cannot have."""
    first_origin = r - weeks + 1 + 3               # the level needs four weeks
    is_new = train["unit"].isin(new_units)
    train = train[~is_new | (train["origin"] >= first_origin)].copy()
    train.loc[train["unit"].isin(new_units), ["trend", "seasonal"]] = 0.0
    rows = rows[rows["unit"].isin(new_units)].copy()
    rows[["trend", "seasonal"]] = 0.0
    return train, rows


def main():
    s = settings()
    cfg = s["new_unit"]
    wide = load_weekly()
    h = s["horizons"][0]
    band, _ = size_bands(wide, s["backtest_weeks"])
    new_units = pick_units(band, cfg["units"] // 3, cfg["seed"])
    print("treated as new:", ", ".join(new_units))
    parts, kept = [], []
    sampler = {"divergences": 0, "largest_r_hat": 0.0, "smallest_ess": float("inf")}
    for i, (r, train, rows) in enumerate(blocks(wide, h, s)):
        cut, new_rows = restrict(train, rows, new_units, r, cfg["weeks_of_history"])
        kept.append(int(cut["unit"].isin(new_units).sum()) / len(new_units))
        others = cut[~cut["unit"].isin(new_units)]
        pooled = methods.forecast_baseline(others, new_rows, pooled=True)
        pooled["method"] = "last_4_weeks_pooled_range"
        draws = methods.fit_hierarchical(cut, wide.shape[1], s["hierarchical"])
        sampler = {"divergences": sampler["divergences"] + draws["divergences"],
                   "largest_r_hat": max(sampler["largest_r_hat"], draws["r_hat_max"]), "smallest_ess": min(sampler["smallest_ess"], draws["ess_min"])}
        hier = methods.forecast_hierarchical(draws, new_rows, seed=r)
        hier["method"] = "hierarchical_new_unit"
        for part in (pooled, hier):
            part["actual"] = new_rows["target"].to_numpy()
            parts.append(part)
        print(f"  refit {i + 1} at {wide.index[r].date()}")
    new = pd.concat(parts, ignore_index=True)
    new.to_csv(os.path.join(RESULTS, "new_unit_forecasts.csv"), index=False)

    stored = pd.read_csv(os.path.join(RESULTS, "forecasts.csv"))
    stored = stored[(stored["h"] == h) & stored["unit"].isin(new_units)]
    names = {"last_4_weeks_pooled_range": "Last 4 weeks, range pooled from the other units", "hierarchical_new_unit": "Hierarchical model, 12 weeks of the unit",
             "ref_base": "For reference, full history: " + NAMES["last_4_weeks"], "ref_hier": "For reference, full history: " + NAMES["hierarchical"]}
    rows = []
    for label, units in (("all nine", new_units), ("small", [u for u in new_units if band[u] == "small"]),
                         ("medium", [u for u in new_units if band[u] == "medium"]), ("large", [u for u in new_units if band[u] == "large"])):
        sets = [("last_4_weeks_pooled_range", new[new["method"] == "last_4_weeks_pooled_range"]),
                ("hierarchical_new_unit", new[new["method"] == "hierarchical_new_unit"]),
                ("ref_base", stored[stored["method"] == "last_4_weeks"]), ("ref_hier", stored[stored["method"] == "hierarchical"])]
        for key, f in sets:
            f = f[f["unit"].isin(units)]
            if len(f):
                sc = score(f)
                rows.append({"units": label, "method": names[key], "error_pct_of_volume": sc["error_pct_of_volume"],
                             "median_unit_error_pct": sc["median_unit_error_pct"], "bias_pct": sc["bias_pct"],
                             "range_held_pct": sc["range_held_pct"], "median_range_width_pct": sc["median_range_width_pct"]})
    table = pd.DataFrame(rows)
    table.to_csv(os.path.join(RESULTS, "new_unit.csv"), index=False)
    write("new_unit.md", [
        f"# The new-unit test, {h} weeks ahead",
        f"Treated as new at every refit: {', '.join(new_units)}. Each has {cfg['weeks_of_history']} weeks of history, which leaves "
        f"{np.mean(kept):.0f} finished weeks to learn from. A count model for the unit alone needs {len(FEATURES) + 1} coefficients "
        "and cannot be fitted on that. The two reference lines are the same units and weeks with their full history, from step 1.",
        md_table(table),
        f"The sampler over the {len(kept)} fits: {sampler['divergences']} divergences, largest R-hat {sampler['largest_r_hat']:.3f}, "
        f"smallest effective sample {sampler['smallest_ess']:.0f}."])


if __name__ == "__main__":
    main()
