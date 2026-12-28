"""Offline checks on made-up counts. No download needed: this is what GitHub runs on every push."""
import datetime as dt
import importlib
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common  # noqa: E402
import forecast as fc  # noqa: E402
import staffing  # noqa: E402

weekly_run = importlib.import_module("05_weekly_run")
WEEKS = pd.date_range("2018-01-01", periods=330, freq="7D")


def made_up(seed=1, n=330, base=800.0, alpha=0.0):
    """A growing weekly series with a yearly wave."""
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    mu = base * np.exp(0.004 * t + 0.15 * np.sin(2 * np.pi * t / 52.18))
    if alpha:
        return rng.negative_binomial(1 / alpha, 1 / (1 + alpha * mu)).astype(float)
    return rng.poisson(mu).astype(float)


def raw_file(path, n=330):
    names = {"Credit reporting": "Credit reporting or other personal consumer reports", "Debt collection": "Debt collection",
             "Credit card or prepaid card": "Credit card", "Checking or savings account": "Checking or savings account",
             "Mortgage": "Mortgage", "Money transfer or virtual currency": "Money transfer, virtual currency, or money service",
             "Vehicle loan or lease": "Vehicle loan or lease", "Personal or payday loan": "Payday loan, title loan, or personal loan",
             "Student loan": "Student loan"}
    rows = []
    for k, (line, product) in enumerate(names.items()):
        y = made_up(seed=k, n=n, base=300 + 200 * k, alpha=0.01)
        rows += [{"week": w.date().isoformat(), "product": product, "count": int(v), "fetched": "2024-01-01"}
                 for w, v in zip(WEEKS[:n], y)]
    pd.DataFrame(rows).to_csv(path, index=False)


def test_product_names_map_to_one_line_each():
    names = [n for group in common.LINES.values() for n in group]
    assert len(names) == len(set(names))
    assert common.LINE_OF["Credit card"] == common.LINE_OF["Prepaid card"] == "Credit card or prepaid card"


def test_renamed_products_are_added_into_one_line(tmp_path):
    path = tmp_path / "raw.csv"
    pd.DataFrame([{"week": "2024-01-01", "product": "Credit card", "count": 10, "fetched": "x"},
                  {"week": "2024-01-01", "product": "Prepaid card", "count": 3, "fetched": "x"},
                  {"week": "2024-01-08", "product": "Mortgage", "count": 1, "fetched": "x"},
                  {"week": "2024-01-15", "product": "Credit card or prepaid card", "count": 7, "fetched": "x"}]).to_csv(path, index=False)
    wide = fc.load_weekly(path)
    assert list(wide["Credit card or prepaid card"]) == [13, 0, 7]        # only this product is missing


def test_monday():
    assert common.monday(dt.date(2026, 11, 26)) == dt.date(2026, 11, 23)
    assert common.monday(dt.date(2026, 11, 23)) == dt.date(2026, 11, 23)


def test_holiday_weeks():
    assert fc.holiday_flags("2026-11-23") == (1.0, 0.0, 0.0)      # Thanksgiving is November 26, 2026
    assert fc.holiday_flags("2026-12-21") == (0.0, 1.0, 0.0)      # December 25
    assert fc.holiday_flags("2026-12-28") == (0.0, 1.0, 0.0)      # January 1
    assert fc.holiday_flags("2026-06-29") == (0.0, 0.0, 1.0)      # July 4
    assert fc.holiday_flags("2026-03-02") == (0.0, 0.0, 0.0)


def test_a_forecast_does_not_read_later_weeks():
    y = made_up()
    origin, h = 250, 6
    before = fc.forecast_one(y, WEEKS, origin, h)
    changed = y.copy()
    changed[origin + 1:] = 99999
    after = fc.forecast_one(changed, WEEKS, origin, h)
    for model in fc.MODELS:
        assert before[model][0] == after[model][0]
        assert np.array_equal(before[model][1], after[model][1])


def test_spike_cleaning_removes_one_spike_and_reads_only_earlier_weeks():
    y = np.full(40, 100.0)
    y[20] = 5000
    cleaned = fc.clean_spikes(y)
    assert cleaned[20] == 100 and cleaned.max() == 100
    later = y.copy()
    later[30:] = 7
    assert np.array_equal(fc.clean_spikes(later)[:30], cleaned[:30])


def test_spike_cleaning_accepts_a_lasting_new_level():
    y = np.concatenate([np.full(20, 100.0), np.full(20, 1000.0)])
    cleaned = fc.clean_spikes(y)
    assert list(cleaned[20:24]) == [100.0] * 4       # four weeks of doubt
    assert cleaned[24] == 1000.0                     # then the new level is taken as real


def test_spike_cleaning_keeps_a_new_level_once_it_is_accepted():
    # The same check as test_clean_spikes_accepts_a_new_level in units/tests/test_units.py: one guard for the repository.
    y = np.r_[np.full(20, 100.0), np.full(20, 900.0)]
    cleaned = fc.clean_spikes(y, patience=4)
    assert (cleaned[20:24] == 100.0).all()           # four weeks are held back
    assert (cleaned[24:] == 900.0).all()             # then the new level is taken as real, and stays
    back = np.r_[y, np.full(10, 100.0), [900.0], np.full(10, 100.0)]
    again = fc.clean_spikes(back, patience=4)
    assert again[50] == 100.0                        # a later one-off week is still taken out


def test_poisson_counts_give_almost_no_extra_spread_and_a_close_forecast():
    y = made_up(seed=3)
    out = fc.forecast_one(y, WEEKS, 300, 4)
    truth = 800 * np.exp(0.004 * 304 + 0.15 * np.sin(2 * np.pi * 304 / 52.18))
    assert abs(out["poisson"][0] / truth - 1) < 0.08
    assert out["negative_binomial"][2]["alpha"] < 0.003


def test_extra_spread_is_measured_and_widens_the_range():
    y = made_up(seed=4, alpha=0.04)
    out = fc.forecast_one(y, WEEKS, 300, 4)
    alpha = out["negative_binomial"][2]["alpha"]
    assert 0.02 < alpha < 0.08
    p, n = out["poisson"][1], out["negative_binomial"][1]
    assert (n[-1] - n[0]) > 3 * (p[-1] - p[0])


def test_quantiles_never_decrease():
    y = made_up(seed=5, alpha=0.02)
    for model, (_, quantiles, _) in fc.forecast_one(y, WEEKS, 280, 6).items():
        assert np.all(np.diff(quantiles) >= 0), model


def test_guard_keeps_a_count_model_sane_after_a_spike():
    y = made_up(seed=6, base=400)
    y[299] = 40000
    guarded = fc.forecast_one(y, WEEKS, 300, 6)["negative_binomial"][0]
    assert guarded < 3 * np.median(y[280:299])
    raw_baseline = fc.forecast_one(y, WEEKS, 300, 6)["last_4_weeks"][0]
    assert raw_baseline > 5 * guarded                 # the baseline is not cleaned: it repeats the spike


def test_pinball_loss():
    assert list(fc.pinball([10, 10], [8, 13], 0.8)) == pytest.approx([1.6, 0.6])


def test_a_range_from_past_misses_uses_only_counts_already_known():
    own_change = importlib.import_module("06_nb_range_from_past_errors")
    rng = np.random.default_rng(2)
    point = np.full(80, 100.0)
    actual = rng.poisson(120, 80).astype(float)
    h = 6
    got = own_change.range_from_past_misses(point, actual, h, [0.5, 0.8], misses=20)
    assert np.isnan(got[:20 + h - 1]).all() and not np.isnan(got[20 + h - 1:]).any()      # no range before 20 known misses
    assert (got[:, 0] <= got[:, 1])[20 + h - 1:].all()
    assert got[60, 0] == pytest.approx(101 * np.median((actual[35:55] + 1) / 101) - 1)       # origins 35 to 54: known at 60
    later = actual.copy()
    later[55:] = 9999                                                                         # counts not yet known at origin 60
    assert np.array_equal(own_change.range_from_past_misses(point, later, h, [0.5, 0.8], misses=20)[60], got[60])


SETTINGS = {"teams": {"A": ["x", "y"], "B": ["z"]}, "minutes_per_complaint": {"x": 10, "y": 20, "z": 30},
            "productive_minutes_per_agent_week": 1800, "cost_per_agent_week": 1400, "generalist_speed": 0.8,
            "generalist_cost_per_agent_week": 1500, "overtime_share_max": 0.10, "overtime_cost_multiple": 1.5}


def test_plan_on_a_case_worked_by_hand():
    # Team A needs 3,700 minutes: two agents give 3,600, so a third is cheaper than a generalist. Team B needs 1,800: one.
    got = staffing.plan({"x": 1700, "y": 2000, "z": 1800}, SETTINGS)
    assert got["agents"] == {"A": 3, "B": 1} and got["generalists"] == 0
    assert got["cost"] == pytest.approx(4 * 1400)


def test_plan_uses_one_generalist_to_fill_two_small_gaps():
    # Each team is 500 minutes short of a whole agent's worth. One generalist (1,440 useful minutes) covers both: 1,500 < 2,800.
    got = staffing.plan({"x": 2300, "y": 0, "z": 2300}, SETTINGS)
    assert got["agents"] == {"A": 1, "B": 1} and got["generalists"] == 1
    assert got["cost"] == pytest.approx(2 * 1400 + 1500)


def test_plan_covers_the_minutes_it_was_given():
    minutes = staffing.demand_minutes({"x": 950, "y": 410, "z": 133}, SETTINGS)
    got = staffing.plan(minutes, SETTINGS)
    left = staffing.recourse(got, minutes, SETTINGS)
    assert left["unhandled_minutes"] == pytest.approx(0, abs=1e-6)
    assert left["overtime_minutes"] == pytest.approx(0, abs=1e-6)


def test_recourse_uses_overtime_first_and_leaves_the_rest_unhandled():
    staff = {"agents": {"A": 2, "B": 1}, "generalists": 0}
    a_little_more = staffing.recourse(staff, {"x": 3700, "y": 0, "z": 1000}, SETTINGS)
    assert a_little_more["overtime_minutes"] == pytest.approx(100)
    assert a_little_more["overtime_cost"] == pytest.approx(100 * 1.5 * 1400 / 1800)
    assert a_little_more["unhandled_minutes"] == pytest.approx(0, abs=1e-6)
    far_more = staffing.recourse(staff, {"x": 6000, "y": 0, "z": 1000}, SETTINGS)
    assert far_more["overtime_minutes"] == pytest.approx(360)            # the 10% cap for team A
    assert far_more["unhandled_minutes"] == pytest.approx(6000 - 3600 - 360)


def test_trusted_weeks_leave_out_the_newest(tmp_path):
    path = tmp_path / "raw.csv"
    raw_file(path)
    wide = fc.load_weekly(path)
    today = (WEEKS[-1] + pd.Timedelta(days=7)).date()             # the Monday after the last stored week
    kept = weekly_run.trusted(wide, today, 3)
    assert kept.index[-1] == WEEKS[-4]


def test_weekly_run_logs_then_scores_and_does_not_log_an_origin_twice(tmp_path):
    raw, log, snaps = tmp_path / "raw.csv", tmp_path / "log.csv", tmp_path / "snaps.csv"
    raw_file(raw)
    first_day = (WEEKS[322] + pd.Timedelta(days=7)).date()        # as if weeks after 322 had not happened yet
    early = pd.read_csv(raw)
    early[early.week <= WEEKS[322].date().isoformat()].to_csv(tmp_path / "early.csv", index=False)
    one = weekly_run.run(first_day, log, snaps, tmp_path, tmp_path / "early.csv")
    logged = pd.read_csv(log)
    assert one["scored"] == 0 and logged.actual.isna().all()
    n_rows = len(logged)
    assert n_rows == 9 * 5 * 4                                    # lines x horizons x methods
    weekly_run.run(first_day, log, snaps, tmp_path, tmp_path / "early.csv")
    assert len(pd.read_csv(log)) == n_rows                        # the same origin is replaced, not added again

    later_day = (WEEKS[-1] + pd.Timedelta(days=7)).date()
    two = weekly_run.run(later_day, log, snaps, tmp_path, raw)
    logged = pd.read_csv(log)
    first_origin = logged[logged.made_on == first_day.isoformat()]
    # Seven more weeks are trusted by then: horizons 1, 2, 4 and 6 are scored, 8 is not.
    assert two["scored"] == 9 * 4 * 4
    assert first_origin[first_origin.h == 8].actual.isna().all()
    wide = fc.load_weekly(raw)
    row = first_origin[(first_origin.h == 2) & (first_origin.line == "Mortgage")].iloc[0]
    assert row.actual == wide["Mortgage"].loc[pd.Timestamp(row.target)]
    assert os.path.exists(tmp_path / "latest.md") and pd.read_csv(snaps).seen_on.nunique() == 2


class FakeEC2:
    """A stand-in for the EC2 client: it records the calls and plays an instance that runs and powers off."""

    def __init__(self):
        self.calls, self.polls = [], 0

    def run_instances(self, **kwargs):
        self.calls.append(("run_instances", kwargs))
        return {"Instances": [{"InstanceId": "i-test"}]}

    def describe_instances(self, **kwargs):
        if "Filters" in kwargs:
            return {"Reservations": []}
        self.polls += 1
        return {"Reservations": [{"Instances": [{"State": {"Name": "running" if self.polls < 3 else "shutting-down"}}]}]}

    def get_console_output(self, **kwargs):
        return {"Output": "boot\n=== LATEST ===\n# Weekly run\n=== WEEKLY RUN END ===\n" if self.polls >= 2 else ""}

    def terminate_instances(self, **kwargs):
        self.calls.append(("terminate_instances", kwargs))


class FakeSSM:
    def get_parameter(self, Name):
        return {"Parameter": {"Value": "ami-test"}}


def test_ec2_run_launches_to_terminate_and_always_terminates(monkeypatch, capsys):
    sys.path.insert(0, os.path.join(common.HERE, "aws"))
    ec2_run = importlib.import_module("run_once_on_ec2")
    monkeypatch.setattr(sys, "argv", ["run_once_on_ec2.py", "--repo", "https://github.com/example/repo"])
    fake = FakeEC2()
    done = ec2_run.main(fake, FakeSSM(), wait=lambda seconds: None)
    launch = dict(fake.calls)["run_instances"]
    assert launch["InstanceInitiatedShutdownBehavior"] == "terminate"
    assert launch["MaxCount"] == 1 and launch["ImageId"] == "ami-test"
    assert "https://github.com/example/repo" in launch["UserData"] and "__REPO_URL__" not in launch["UserData"]
    assert "KeyName" not in launch and "SecurityGroupIds" not in launch
    assert ("terminate_instances", {"InstanceIds": ["i-test"]}) in fake.calls
    assert done == {"instance": "i-test", "ok": True, "left": []}
    assert "# Weekly run" in capsys.readouterr().out
