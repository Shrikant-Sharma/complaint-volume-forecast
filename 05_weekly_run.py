"""Step 5. The weekly run: fetch, score what can now be scored, forecast, plan.

    python 05_weekly_run.py                 the real run, for this week
    python 05_weekly_run.py --offline       no fetch: use the counts already stored
    python 05_weekly_run.py --replay 12     rehearse the last 12 weekly runs on stored counts, into results/replay/

Each run:
  1. fetches the last 12 weeks again and stores them, with a snapshot of what each week looked like today
  2. fills in the real count for every logged forecast whose week is now old enough to trust
  3. forecasts each product line from the last trusted week, and logs it
  4. plans staff for the week `plan_horizon` weeks after that, at the service level in settings.json
"""
import argparse
import datetime as dt
import os
import subprocess
import sys

import pandas as pd

from common import DATA, HERE, OTHER, RESULTS, monday, settings
from forecast import forecast_table, load_weekly
from staffing import demand_minutes, plan

LOG_COLUMNS = ["made_on", "origin", "target", "line", "h", "model", "mean", "low", "high", "level",
               "service_level", "actual", "scored_on"]


def md(frame):
    head = "| " + " | ".join(str(c) for c in frame.columns) + " |\n|" + "---|" * len(frame.columns)
    body = "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False))
    return head + "\n" + body


def trusted(wide, today, lag):
    """Weeks that ended at least `lag` full weeks before this week began."""
    last_complete = pd.Timestamp(monday(today) - dt.timedelta(days=7))
    return wide.loc[:last_complete - pd.Timedelta(days=7 * lag)]


def snapshot(wide, today, path, keep=12):
    """Append what the newest weeks look like today, so later runs can measure how much they grow."""
    last_complete = pd.Timestamp(monday(today) - dt.timedelta(days=7))
    recent = wide.loc[:last_complete].iloc[-keep:]
    rows = recent.stack().rename("count").reset_index()
    rows.columns = ["week", "line", "count"]
    rows.insert(0, "seen_on", today.isoformat())
    rows["week"] = rows.week.dt.date.astype(str)
    old = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=rows.columns)
    out = pd.concat([old[old.seen_on != today.isoformat()], rows], ignore_index=True)
    out.to_csv(path, index=False)
    return out


def growth_table(snaps, reference_age=3):
    """Compare each cohort with its observed count at a common age."""
    s = snaps.groupby(["seen_on", "week"])["count"].sum().reset_index()
    s["age_weeks"] = ((pd.to_datetime(s.seen_on) - pd.to_datetime(s.week)).dt.days - 7) // 7
    s = s.sort_values("seen_on").drop_duplicates(["week", "age_weeks"], keep="last")
    ref = s[(s.age_weeks == reference_age) & (s["count"] > 0)].set_index("week")["count"]
    s = s[s.age_weeks < reference_age].join(ref.rename("mature"), on="week", how="inner")
    if s.empty:
        return None
    s["share_pct"] = 100 * s["count"] / s.mature
    return s.groupby("age_weeks").share_pct.agg(["mean", "count"]).round(1).reset_index()


def run(today, log_path, snapshot_path=None, out_dir=RESULTS, raw_path=None):
    s = settings()
    wide_all = (load_weekly(raw_path) if raw_path else load_weekly()).drop(columns=[OTHER], errors="ignore")
    snaps = snapshot(wide_all, today, snapshot_path) if snapshot_path else None
    wide = trusted(wide_all, today, s["mature_lag_weeks"])
    expected = monday(today) - dt.timedelta(weeks=1 + s["mature_lag_weeks"])
    if wide.empty or wide.index[-1].date() != expected:
        raise ValueError(f"Stale source: expected trusted week {expected}")
    origin = wide.index[-1]
    low, high = (f"q{int(q * 100):02d}" for q in s["range"])
    level = f"q{int(s['service_level'] * 100):02d}"

    log = pd.read_csv(log_path) if os.path.exists(log_path) else pd.DataFrame(columns=LOG_COLUMNS)
    log = log.astype({"actual": "float64", "scored_on": "object", "target": "object", "line": "object"})
    # 2. score
    actual = wide.stack().rename("now").reset_index()
    actual.columns = ["target", "line", "now"]
    actual["target"] = actual.target.dt.date.astype(str)
    log = log.merge(actual, on=["target", "line"], how="left")
    newly = log.actual.isna() & log.now.notna()
    log.loc[newly, "actual"] = log.loc[newly, "now"]
    log.loc[newly, "scored_on"] = today.isoformat()
    log = log.drop(columns="now")
    # 3. forecast
    table = forecast_table(wide, origin, s["horizons"], s["train_weeks"])
    new = pd.DataFrame({"made_on": today.isoformat(), "origin": table.origin, "target": table.target,
                        "line": table.line, "h": table.h, "model": table.model, "mean": table["mean"],
                        "low": table[low], "high": table[high], "level": table[level],
                        "service_level": s["service_level"], "actual": float("nan"), "scored_on": None})
    new["fit_status"] = table.fit_status
    new = new.astype({"scored_on": "object"})
    if (log.origin == origin.date().isoformat()).any():
        revisions = os.path.splitext(log_path)[0] + "_revisions.csv"
        new.to_csv(revisions, mode="a", header=not os.path.exists(revisions), index=False)
    else:
        log = pd.concat([log, new], ignore_index=True) if len(log) else new
    log.to_csv(log_path, index=False)
    # 4. plan
    model = s["staffing_model"]
    ahead = table[(table.h == s["plan_horizon"]) & (table.model == model)].set_index("line")
    staff = plan(demand_minutes(ahead[level].to_dict(), s), s)

    scored = log[log.actual.notna() & (log.model == model)].copy()
    board = None
    if len(scored):
        scored["abs_error"] = (scored["mean"] - scored.actual).abs()
        board = scored.groupby("h").apply(lambda x: pd.Series({
            "forecasts_scored": len(x),
            "wape_pct": round(100 * x.abs_error.sum() / x.actual.sum(), 1),
            "inside_range_pct": round(100 * ((x.actual >= x.low) & (x.actual <= x.high)).mean(), 1),
            "at_or_under_level_pct": round(100 * (x.actual <= x.level).mean(), 1)}), include_groups=False).reset_index()
        board["forecasts_scored"] = board.forecasts_scored.astype(int)

    show = ahead.reset_index()[["line", "mean", low, high, level]].round(0).astype({"mean": int, low: int, high: int, level: int})
    show.columns = ["line", "forecast", "low", "high", f"plan to ({int(100 * s['service_level'])}%)"]
    plan_week = ahead.target.iloc[0]
    text = [f"# Weekly run of {today.isoformat()}",
            f"Counts trusted through the week of {origin.date()}: newer weeks are still filling in. "
            f"Forecast method for staffing: {model}. {int(newly.sum())} logged forecasts were scored in this run.",
            f"## Forecast for the week of {plan_week}, {s['plan_horizon']} weeks after the last trusted week",
            md(show),
            "## Staff for that week",
            md(pd.DataFrame([{"team": t, "agents": n} for t, n in staff["agents"].items()]
                            + [{"team": "Generalists", "agents": staff["generalists"]},
                               {"team": "Cost for the week", "agents": f"${staff['cost']:,.0f}"}])),
            "## Scoreboard: logged forecasts whose real count has arrived",
            md(board) if board is not None else "None yet. A forecast is scored once its week is old enough to trust."]
    growth = growth_table(snaps, s["mature_lag_weeks"]) if snaps is not None else None
    if growth is not None:
        text += [f"## Share of the count at age {s['mature_lag_weeks']} weeks, by age in weeks", md(growth)]
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "latest.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(text) + "\n")
    return {"origin": origin.date().isoformat(), "scored": int(newly.sum()), "staff": staff, "plan_week": plan_week}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--replay", type=int, default=0)
    parser.add_argument("--today", default="")
    args = parser.parse_args()
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    if args.replay:
        # A rehearsal on stored counts. It shows the scoring working. It is not a record of real runs:
        # each rehearsed run sees today's version of the old weeks, not what was published at the time.
        out = os.path.join(RESULTS, "replay")
        os.makedirs(out, exist_ok=True)
        log_path = os.path.join(out, "forecast_log.csv")
        if os.path.exists(log_path):
            os.remove(log_path)
        for back in range(args.replay, -1, -1):
            day = monday(today) - dt.timedelta(days=7 * back)
            done = run(day, log_path, None, out)
            print(f"rehearsed {day}: origin {done['origin']}, scored {done['scored']}")
        return
    if not args.offline:
        subprocess.run([sys.executable, os.path.join(HERE, "00_fetch_counts.py"), "--weeks", "12",
                        "--today", today.isoformat()], check=True)
    done = run(today, os.path.join(DATA, "forecast_log.csv"), os.path.join(DATA, "snapshots.csv"))
    print(f"run of {today}: origin {done['origin']}, scored {done['scored']}, plan week {done['plan_week']}, "
          f"agents {sum(done['staff']['agents'].values()) + done['staff']['generalists']}")
    print("wrote results/latest.md")


if __name__ == "__main__":
    main()
