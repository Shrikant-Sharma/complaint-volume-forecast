"""Offline checks for the many-units add-on. No network. Run from the repository root or from units/:

    python -m pytest units/tests -q

They are collected only where the add-on's packages are installed (see conftest.py).
"""
import datetime as dt
import importlib.util
import io
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest

UNITS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, UNITS_DIR)

import methods  # noqa: E402
import runner  # noqa: E402
import unitlib  # noqa: E402
from unitlib import FEATURES, QUANTILES  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name[:-3].replace("0", "step"), os.path.join(UNITS_DIR, name))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def toy_wide(n_weeks=150, sizes=(20, 60, 200, 600, 2000, 6000), seed=0):
    """Made-up units of very different sizes, each drifting slowly."""
    rng = np.random.default_rng(seed)
    weeks = pd.date_range("2020-01-06", periods=n_weeks, freq="7D")
    data = {}
    for i, size in enumerate(sizes):
        level = size * np.exp(np.cumsum(rng.normal(0.002, 0.02, n_weeks)))
        data[f"U{i}"] = rng.poisson(level)
    return pd.DataFrame(data, index=weeks)


SETTINGS = {"backtest_weeks": 26, "train_weeks": 52, "refit_every_weeks": 13}


# ------------------------------------------------------------------ the calendar and the guard

def test_holiday_flags():
    assert unitlib.holiday_flags("2025-11-24") == (1.0, 0.0, 0.0)     # Thanksgiving is Thursday, November 27, 2025
    assert unitlib.holiday_flags("2025-12-22") == (0.0, 1.0, 0.0)     # December 25
    assert unitlib.holiday_flags("2025-12-29") == (0.0, 1.0, 0.0)     # January 1
    assert unitlib.holiday_flags("2025-06-30") == (0.0, 0.0, 1.0)     # July 4
    assert unitlib.holiday_flags("2025-03-03") == (0.0, 0.0, 0.0)


def test_clean_spikes_takes_out_a_one_off_week():
    y = np.full(40, 100.0)
    y[20] = 900.0
    cleaned = unitlib.clean_spikes(y)
    assert cleaned[20] == 100.0 and (np.delete(cleaned, 20) == 100.0).all()


def test_clean_spikes_accepts_a_new_level():
    y = np.r_[np.full(20, 100.0), np.full(20, 900.0)]
    cleaned = unitlib.clean_spikes(y, patience=4)
    assert (cleaned[20:24] == 100.0).all()          # four weeks are held back
    assert (cleaned[24:] == 900.0).all()            # then the new level is taken as real, and stays
    back = np.r_[y, np.full(10, 100.0), [900.0], np.full(10, 100.0)]
    again = unitlib.clean_spikes(back, patience=4)
    assert again[50] == 100.0                       # a later one-off week is still taken out


def test_clean_spikes_leaves_small_counts_alone():
    y = np.r_[np.full(20, 2.0), [9.0, 13.0, 29.0], np.full(10, 2.0), [31.0], np.full(5, 2.0)]
    cleaned = unitlib.clean_spikes(y)
    assert (cleaned[:33] == y[:33]).all()           # 9, 13 and 29 against a usual 2: under 30 nothing is a spike
    assert cleaned[33] == 2.0                       # 31 is over three times the floor of 10, so it is one
    big = np.r_[np.full(20, 400.0), [1300.0], np.full(5, 400.0)]
    assert unitlib.clean_spikes(big)[20] == 400.0 and (unitlib.clean_spikes(big, floor=1.0) == unitlib.clean_spikes(big)).all()


def test_clean_spikes_uses_only_earlier_weeks():
    rng = np.random.default_rng(1)
    y = rng.poisson(50, 80).astype(float)
    y[30] = 800
    assert (unitlib.clean_spikes(y)[:50] == unitlib.clean_spikes(y[:50])).all()


# ------------------------------------------------------------------ features

def test_feature_row_uses_no_week_after_the_origin():
    wide = toy_wide()
    y = wide["U3"].to_numpy(dtype=float)
    changed = y.copy()
    changed[101:] = 999999
    assert unitlib.feature_row(y, wide.index, 100, 6) == unitlib.feature_row(changed, wide.index, 100, 6)


def test_feature_table_targets_and_shape():
    wide = toy_wide()
    h = 6
    table = unitlib.feature_table(wide, h, guard=False)
    assert len(table) == wide.shape[1] * (len(wide) - unitlib.FIRST_ORIGIN)
    row = table[(table["unit"] == "U2") & (table["origin"] == 80)].iloc[0]
    assert row["target"] == wide["U2"].iloc[86]
    assert row["raw_level"] == wide["U2"].iloc[77:81].mean()
    assert np.isclose(row["log_level"], np.log(wide["U2"].iloc[77:81].mean() + 1))
    newest = table[table["origin"] > len(wide) - 1 - h]
    assert newest["target"].isna().all() and table[table["origin"] <= len(wide) - 1 - h]["target"].notna().all()


def test_the_models_learn_from_the_cleaned_target_and_are_scored_on_the_raw_one():
    wide = toy_wide()
    wide.iloc[90, 1] = 50000                      # a freak week in a small unit
    table = unitlib.feature_table(wide, 6)
    row = table[(table["unit"] == "U1") & (table["origin"] == 84)].iloc[0]
    assert row["target"] == 50000 and row["target_clean"] < 500


def test_load_weekly_drops_territories_fills_gaps_and_holds_back_new_weeks(tmp_path):
    rows = [("2026-01-05", "CA", 10), ("2026-01-05", "PR", 99), ("2026-01-19", "CA", 30), ("2026-01-19", "VT", 3), ("2026-01-26", "CA", 40)]
    path = tmp_path / "raw.csv"
    pd.DataFrame(rows, columns=["week", "state", "count"]).to_csv(path, index=False)
    wide = unitlib.load_weekly(str(path), mature_lag_weeks=1)
    assert list(wide.index.strftime("%Y-%m-%d")) == ["2026-01-05", "2026-01-12", "2026-01-19"]     # the newest week is held back
    assert list(wide["CA"]) == [10, 0, 30] and list(wide["VT"]) == [0, 0, 3]                       # a missing week is a zero
    assert "PR" not in wide.columns and wide.shape[1] == 51


def test_size_bands_are_thirds():
    wide = toy_wide()
    band, median = unitlib.size_bands(wide, 52)
    assert list(band) == ["small", "small", "medium", "medium", "large", "large"]
    assert median["U0"] < median["U5"]


# ------------------------------------------------------------------ the baseline and the count model for one unit

def test_baseline_is_the_level_and_its_range_comes_from_past_misses():
    wide = toy_wide()
    table = unitlib.feature_table(wide, 6, guard=False)
    train, rows = table[table["origin"] <= 100], table[table["origin"] == 120]
    out = methods.forecast_baseline(train, rows)
    assert np.allclose(out["mean"], rows["raw_level"])
    q = out[methods.QCOLS].to_numpy()
    assert (np.diff(q, axis=1) >= 0).all()
    exact = train.copy()
    exact["target"] = exact["raw_level"]            # a unit that never misses gets a range of zero width
    assert np.allclose(methods.forecast_baseline(exact, rows)[methods.QCOLS].to_numpy(), rows["raw_level"].to_numpy()[:, None])


def test_pooled_range_is_the_same_ratio_for_every_unit():
    wide = toy_wide()
    table = unitlib.feature_table(wide, 6, guard=False)
    train, rows = table[table["origin"] <= 100], table[table["origin"] == 120]
    out = methods.forecast_baseline(train, rows, pooled=True)
    ratio = (out["q90"] + 1) / (rows["raw_level"].to_numpy() + 1)
    assert np.allclose(ratio, ratio.iloc[0])


def test_nb_quantiles():
    mu = np.array([5.0, 50.0, 500.0])
    from scipy import stats
    assert np.allclose(methods.nb_quantiles(mu, 0.0), stats.poisson.ppf(QUANTILES, mu[:, None]))
    wide_range = methods.nb_quantiles(mu, 0.2)
    assert (np.diff(wide_range, axis=1) >= 0).all()
    assert (wide_range[:, -1] - wide_range[:, 0] > methods.nb_quantiles(mu, 0.0)[:, -1] - methods.nb_quantiles(mu, 0.0)[:, 0]).all()
    rng = np.random.default_rng(0)
    n = 1 / 0.2
    draws = rng.negative_binomial(n, n / (n + 200.0), 20000)
    low, high = methods.nb_quantiles([200.0], 0.2)[0][[1, 5]]
    assert 0.78 < ((draws >= low) & (draws <= high)).mean() < 0.84


def test_count_model_for_one_unit_recovers_a_known_slope():
    rng = np.random.default_rng(0)
    log_level = rng.uniform(4, 7, 400)
    x = np.column_stack([np.ones(400), log_level])
    target = rng.poisson(np.exp(0.3 + 0.9 * log_level))
    params, alpha = methods.fit_unit_glm(x, target)
    assert abs(params[1] - 0.9) < 0.02 and alpha < 0.01


def test_per_unit_forecast_runs_on_every_unit():
    wide = toy_wide()
    table = unitlib.feature_table(wide, 6)
    out = methods.forecast_per_unit(table[table["origin"].between(60, 110)], table[table["origin"] == 125])
    assert len(out) == wide.shape[1] and (out["mean"] > 0).all()
    assert (np.diff(out[methods.QCOLS].to_numpy(), axis=1) >= 0).all()


# ------------------------------------------------------------------ the back-test loop

def test_origins_to_score():
    assert runner.origins_to_score(100, 6, 5) == [89, 90, 91, 92, 93]


def test_no_training_row_sees_a_week_after_the_refit():
    wide = toy_wide()
    h = 6
    seen = []
    for r, train, rows in runner.blocks(wide, h, SETTINGS):
        assert (train["origin"] + h <= r).all()                               # every training target is already known at the refit
        assert train["origin"].max() == r - h and train["origin"].nunique() <= SETTINGS["train_weeks"]
        assert rows["origin"].min() == r and rows["origin"].max() < r + SETTINGS["refit_every_weeks"]
        assert train["target"].notna().all()
        seen += sorted(rows["origin"].unique())
    assert seen == runner.origins_to_score(len(wide), h, SETTINGS["backtest_weeks"])


def test_backtest_of_the_two_quick_methods():
    wide = toy_wide()
    out, coefficients, sampler = runner.backtest(wide, 6, SETTINGS, ["last_4_weeks", "per_unit_glm"], log=lambda *_: None)
    assert len(out) == 2 * wide.shape[1] * SETTINGS["backtest_weeks"]
    assert out["actual"].notna().all() and coefficients is None and sampler["fits"] == 0
    one = out[(out["unit"] == "U4") & (out["method"] == "last_4_weeks")].iloc[0]
    assert one["actual"] == wide["U4"].iloc[int(one["origin"]) + 6]
    assert (out["target_week"] - out["origin_week"]).dt.days.eq(42).all()


# ------------------------------------------------------------------ scores

def hand_forecasts():
    weeks = pd.to_datetime(["2026-01-05", "2026-01-12"])
    rows = []
    for method, means in (("last_4_weeks", [100, 100, 10, 10]), ("hierarchical", [110, 90, 10, 14])):
        for (unit, week, actual), mean in zip([("A", weeks[0], 110), ("A", weeks[1], 90), ("B", weeks[0], 10), ("B", weeks[1], 20)], means):
            rows.append({"unit": unit, "target_week": week, "method": method, "mean": mean, "actual": actual,
                         "q10": mean - 5, "q90": mean + 5})
    return pd.DataFrame(rows)


def test_score_by_hand():
    f = hand_forecasts()
    base = unitlib.score(f[f["method"] == "last_4_weeks"])
    assert np.isclose(base["error_pct_of_volume"], (10 + 10 + 0 + 10) / 230 * 100)
    assert np.isclose(base["bias_pct"], (-10 + 10 + 0 - 10) / 230 * 100)
    assert np.isclose(base["median_unit_error_pct"], np.median([20 / 200 * 100, 10 / 30 * 100]))
    assert np.isclose(base["range_held_pct"], 25.0)                     # only unit B's first week is inside 5 to 15
    assert np.isclose(unitlib.wape([110, 90], [100, 100]), 0.1)


def test_gap_and_units_better_than_the_baseline():
    f = hand_forecasts()
    gap, low, high = unitlib.gap_interval(f, "hierarchical", draws=200, block=1)
    assert np.isclose(gap, (6 - 30) / 230 * 100) and low <= gap <= high
    assert unitlib.units_beating_baseline(f, "hierarchical") == 2
    same = f.copy()
    same.loc[same["method"] == "hierarchical", "mean"] = same.loc[same["method"] == "last_4_weeks", "mean"].to_numpy()
    assert unitlib.gap_interval(same, "hierarchical", draws=50, block=1) == (0.0, 0.0, 0.0)


def test_md_table():
    text = unitlib.md_table(pd.DataFrame({"a": ["x"], "b": [1234.567], "c": [7]}))
    assert text.splitlines() == ["| a | b | c |", "|---|---|---|", "| x | 1,234.6 | 7 |"]


# ------------------------------------------------------------------ the fetch and the new-unit test

def test_a_week_is_asked_for_as_monday_to_sunday(monkeypatch):
    fetch = load("00_fetch_states.py")
    asked = []

    def fake_urlopen(url, timeout=None):
        asked.append(url)
        return io.BytesIO(json.dumps({"aggregations": {"state": {"state": {"buckets": [{"key": "TX", "doc_count": 7}]}}}}).encode())

    monkeypatch.setattr(fetch.urllib.request, "urlopen", fake_urlopen)
    assert fetch.week_counts(dt.date(2026, 10, 5)) == {"TX": 7}
    assert "date_received_min=2026-10-05" in asked[0] and "date_received_max=2026-10-11" in asked[0]   # the service counts both end dates
    assert "size=0" in asked[0]


def test_last_complete_monday():
    fetch = load("00_fetch_states.py")
    assert fetch.last_complete_monday(dt.date(2026, 11, 25)) == dt.date(2026, 11, 16)      # a Wednesday
    assert fetch.last_complete_monday(dt.date(2026, 11, 23)) == dt.date(2026, 11, 16)      # a Monday: its own week has only begun
    assert fetch.FIRST_WEEK.weekday() == 0


def test_a_new_unit_keeps_three_finished_weeks_and_loses_trend_and_season():
    new_unit = load("04_new_unit.py")
    wide = toy_wide()
    h = 6
    for r, train, rows in runner.blocks(wide, h, SETTINGS):
        cut, new_rows = new_unit.restrict(train, rows, ["U0", "U5"], r, 12)
        mine = cut[cut["unit"] == "U0"]
        assert sorted(mine["origin"]) == [r - 8, r - 7, r - 6]
        assert (mine[["trend", "seasonal"]] == 0).all().all() and (new_rows[["trend", "seasonal"]] == 0).all().all()
        assert len(cut[cut["unit"] == "U2"]) == len(train[train["unit"] == "U2"])
        assert set(new_rows["unit"]) == {"U0", "U5"}
    band = pd.Series(["small"] * 4 + ["medium"] * 4 + ["large"] * 4, index=list("abcdefghijkl"))
    picked = new_unit.pick_units(band, 2, 7)
    assert picked == new_unit.pick_units(band, 2, 7) and [band[u] for u in picked] == ["small", "small", "medium", "medium", "large", "large"]


def test_compare_marks_what_moved_and_whether_it_could():
    compare = load("06_compare.py")
    reference = pd.DataFrame({"method": ["Last 4 weeks (baseline)", "Hierarchical count model (PyMC)"], "error": [10.7, 10.6], "held": [87.5, 85.0]})
    mine = pd.DataFrame({"method": ["Last 4 weeks (baseline)", "Hierarchical count model (PyMC)"], "error": [10.72, 10.9], "held": [86.0, 85.01]})
    lines = compare.compare_tables(reference, mine, 0.05, "scores_overall_h6.csv").set_index(["row", "column"])["verdict"]
    assert lines["Last 4 weeks (baseline)", "error"] == "same" and lines["Last 4 weeks (baseline)", "held"] == "moved, no random draw"
    assert lines["Hierarchical count model (PyMC)", "error"] == "moved, random draw" and lines["Hierarchical count model (PyMC)", "held"] == "same"
    pooled = compare.compare_tables(pd.DataFrame({"units": ["all units"], "slope_spread_alone": [0.043], "slope_spread_pooled": [0.016]}),
                                    pd.DataFrame({"units": ["all units"], "slope_spread_alone": [0.050], "slope_spread_pooled": [0.020]}), 0.002, "pooling_h6.csv")
    assert list(pooled["verdict"]) == ["moved, no random draw", "moved, random draw"]
    gone = compare.compare_tables(reference, mine.iloc[:1], 0.05, "scores_overall_h6.csv")
    assert (gone[gone["row"].str.startswith("Hier")]["verdict"] == "missing").all()


# ------------------------------------------------------------------ the two trained methods, on small made-up data

def test_mlforecast_backtest_lines_up_with_the_other_methods():
    pytest.importorskip("lightgbm")
    pytest.importorskip("mlforecast")
    wide = toy_wide(n_weeks=170)
    cfg = {"lags": [1, 2, 4], "input_weeks": 120, "range_weeks": 8, "n_estimators": 20, "learning_rate": 0.1, "num_leaves": 7,
           "subsample": 0.8, "colsample_bytree": 0.8, "seed": 0}
    h, n = 3, 6
    out = methods.backtest_mlforecast(wide, h, n, 3, cfg)
    assert sorted(out["origin"].unique()) == runner.origins_to_score(len(wide), h, n)
    assert len(out) == n * wide.shape[1] and (out["mean"] >= 0).all()
    q = out[methods.QCOLS].to_numpy()
    assert np.isfinite(q).all() and (np.diff(q, axis=1) >= -1e-9).all()
    again = methods.backtest_mlforecast(wide, h, n, 3, cfg)
    assert np.allclose(out["mean"], again["mean"])                    # the same seed gives the same forecast
    actual = np.array([wide[u].iloc[o + h] for u, o in zip(out["unit"], out["origin"])])
    assert unitlib.wape(actual, out["mean"]) < 0.25
    # the range belongs to the unit: the largest unit is 300 times the smallest, and so is its range, give or take
    width = (out["q90"] - out["q10"]).groupby(out["unit"]).median()
    assert width["U5"] > 20 * width["U0"]


def test_a_range_from_past_misses_uses_only_counts_already_known():
    rng = np.random.default_rng(0)
    point = rng.uniform(50, 150, size=(40, 3))
    actual = point * rng.uniform(0.7, 1.4, size=(40, 3))
    h, weeks = 3, 10
    out = methods.ranges_from_past_misses(point, actual, h, weeks)
    assert np.isnan(out[:weeks + h - 1]).all() and np.isfinite(out[weeks + h - 1:]).all()
    p = 25
    later = actual.copy()
    later[p - h + 1:] *= 50                                        # every count not yet known at origin p
    assert np.allclose(methods.ranges_from_past_misses(point, later, h, weeks)[p], out[p])
    earlier = actual.copy()
    earlier[p - h] *= 50                                           # the newest count that is known at origin p
    assert not np.allclose(methods.ranges_from_past_misses(point, earlier, h, weeks)[p], out[p])
    # by hand: every past count was 1.2 times its forecast, so every quantile of the new range is 1.2 times the new forecast
    flat = methods.ranges_from_past_misses(point, 1.2 * (point + 1) - 1, h, weeks)
    assert np.allclose(flat[p], (1.2 * (point[p] + 1) - 1)[:, None])
    assert methods.range_run_in(6, 13, 52) == 65 and methods.range_run_in(3, 3, 8) == 12


def test_hierarchical_model_recovers_what_the_units_share():
    pytest.importorskip("pymc")
    rng = np.random.default_rng(0)
    n_units, n_rows = 12, 80
    rows = []
    for u in range(n_units):
        size = np.exp(rng.uniform(3, 8))
        spread = 0.02 * np.exp(rng.normal(0, 0.7))                    # every unit has its own spread, as the real units do
        level = size * np.exp(np.cumsum(rng.normal(0, 0.05, n_rows)))
        centre = np.log(level + 1).mean()
        mu = np.exp(centre + 0.05 + 0.9 * (np.log(level + 1) - centre))
        n = 1 / spread
        y = rng.negative_binomial(n, n / (n + mu))
        for t in range(n_rows):
            rows.append([f"U{u}", u, t, pd.Timestamp("2024-01-01") + pd.to_timedelta(7 * t, unit="D"), level[t], np.log(level[t] + 1), 0.0, 0.0, 0.0, 0.0, 0.0, y[t], y[t]])
    train = pd.DataFrame(rows, columns=["unit", "u", "origin", "origin_week", "raw_level"] + FEATURES + ["target", "target_clean"])
    draws = methods.fit_hierarchical(train, n_units, {"chains": 2, "tune": 300, "draws": 300, "seed": 0})
    assert abs(draws["b_mean"].mean() - 0.9) < 0.1 and abs(draws["a_mean"].mean() - 0.05) < 0.1
    assert draws["a"].shape == (600, n_units) and draws["log_spread"].shape == (600, n_units)
    assert draws["divergences"] <= 3 and draws["r_hat_max"] < 1.1 and draws["ess_min"] > 50      # the chains agree
    out = methods.forecast_hierarchical(draws, train.iloc[:40])
    assert (np.diff(out[methods.QCOLS].to_numpy(), axis=1) >= 0).all()
    assert unitlib.wape(train["target"].iloc[:40], out["mean"]) < 0.25
