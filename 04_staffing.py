"""Step 4. What each service level would have cost, and what it would have left unhandled.

For every back-test week, six weeks ahead: plan whole agents to the forecast level for that service
level, then meet the real counts with those agents and capped overtime. Handling minutes, costs and
teams are assumptions in settings.json. Writes results/staffing.md and results/staffing_by_level.csv.
"""
import os

import pandas as pd

from common import RESULTS, settings
from staffing import demand_minutes, plan, recourse

LEVELS = [0.50, 0.80, 0.90, 0.95]
NAMES = {"last_4_weeks": "Last 4 weeks, range from its past errors", "negative_binomial": "Negative binomial"}


def md(frame):
    head = "| " + " | ".join(str(c) for c in frame.columns) + " |\n|" + "---|" * len(frame.columns)
    body = "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False))
    return head + "\n" + body


def without_worst(x):
    share = x.unhandled_minutes / x.minutes_needed
    rest = x.drop(index=share.idxmax())
    if not rest.minutes_needed.sum():
        return float("nan")
    return round(100 * rest.unhandled_minutes.sum() / rest.minutes_needed.sum(), 2)


def main():
    s = settings()
    d = pd.read_csv(os.path.join(RESULTS, "backtest_forecasts.csv"))
    d = d[(d.h == s["plan_horizon"]) & d.model.isin(NAMES)]
    rows = []
    for target, week in d.groupby("target"):
        actual = demand_minutes(week[week.model == "last_4_weeks"].set_index("line").actual.to_dict(), s)
        known = plan(actual, s)
        for model in NAMES:
            m = week[week.model == model].set_index("line")
            for level in LEVELS:
                staff = plan(demand_minutes(m[f"q{int(level * 100):02d}"].to_dict(), s), s)
                met = recourse(staff, actual, s)
                rows.append({"target": target, "model": model, "service_level": level,
                             "agents": sum(staff["agents"].values()) + staff["generalists"],
                             "generalists": staff["generalists"], "staff_cost": staff["cost"],
                             "overtime_cost": met["overtime_cost"], "unhandled_minutes": met["unhandled_minutes"],
                             "minutes_needed": met["minutes_needed"], "cost_if_known": known["cost"]})
    r = pd.DataFrame(rows)
    r.to_csv(os.path.join(RESULTS, "staffing_by_week.csv"), index=False)
    g = r.groupby(["model", "service_level"]).apply(lambda x: pd.Series({
        "agents_a_week": round(x.agents.mean()),
        "cost_a_week": round((x.staff_cost + x.overtime_cost).mean()),
        "cost_over_known_pct": round(100 * ((x.staff_cost + x.overtime_cost).sum() / x.cost_if_known.sum() - 1), 1),
        "weeks_fully_handled_pct": round(100 * (x.unhandled_minutes < 1).mean(), 1),
        "weeks_needing_overtime_pct": round(100 * (x.overtime_cost > 0.01).mean(), 1),
        "unhandled_pct_of_minutes": round(100 * x.unhandled_minutes.sum() / x.minutes_needed.sum(), 2),
        "worst_week_unhandled_pct": round(100 * (x.unhandled_minutes / x.minutes_needed).max(), 1),
        "unhandled_pct_without_worst_week": without_worst(x),
    }), include_groups=False).reset_index()
    for col in ("agents_a_week", "cost_a_week"):
        g[col] = g[col].astype(int)
    g["model"] = g.model.map(NAMES)
    g.to_csv(os.path.join(RESULTS, "staffing_by_level.csv"), index=False)
    text = [f"# Staffing: what each service level would have cost, {r.target.nunique()} weeks, planned {s['plan_horizon']} weeks ahead",
            "Assumptions, not data: handling minutes for each line, 1,800 productive minutes an agent a week, "
            f"${s['cost_per_agent_week']:,} an agent a week, overtime up to {int(100 * s['overtime_share_max'])}% at "
            f"{s['overtime_cost_multiple']} times the cost. The volume is every complaint the CFPB received, as if one team handled them all.",
            md(g),
            f"Cost if every week's count had been known in advance: ${round(r.cost_if_known.mean()):,} a week."]
    with open(os.path.join(RESULTS, "staffing.md"), "w", encoding="utf-8") as f:
        f.write("\n\n".join(text) + "\n")
    print("\n\n".join(text))


if __name__ == "__main__":
    main()
