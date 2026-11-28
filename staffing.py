"""The staffing step. Two small optimizations, both solved with HiGHS through SciPy.

plan():     before the week, choose whole agents for each team and generalists, at the lowest cost
            that covers the planned minutes for every product line.
recourse(): once the real counts are in, use the agents already planned, plus overtime up to a cap,
            to leave as few minutes unhandled as possible.

Handling minutes, costs and teams are assumptions in settings.json. They are not data.
"""
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, linprog, milp


def _layout(s):
    teams = list(s["teams"])
    lines = [line for team in teams for line in s["teams"][team]]
    team_of = {line: team for team in teams for line in s["teams"][team]}
    return teams, lines, team_of


def demand_minutes(counts, s):
    """counts: {line: complaints}. Returns {line: minutes of handling}."""
    return {line: float(counts[line]) * s["minutes_per_complaint"][line] for line in counts}


def plan(minutes, s):
    """Whole agents for each team and generalists, at the lowest cost that covers `minutes`.

    Variables: agents for each team (whole numbers), generalists (whole number),
    then for each line the minutes its own team gives it and the minutes generalists give it.
    """
    teams, lines, team_of = _layout(s)
    cap = s["productive_minutes_per_agent_week"]
    nt, nl = len(teams), len(lines)
    n = nt + 1 + 2 * nl
    cost = np.zeros(n)
    cost[:nt] = s["cost_per_agent_week"]
    cost[nt] = s["generalist_cost_per_agent_week"]
    rows, lower, upper = [], [], []
    for i, team in enumerate(teams):                       # a team cannot give more minutes than it has
        row = np.zeros(n)
        row[i] = -cap
        for j, line in enumerate(lines):
            if team_of[line] == team:
                row[nt + 1 + j] = 1
        rows.append(row), lower.append(-np.inf), upper.append(0)
    row = np.zeros(n)                                      # nor can the generalists
    row[nt] = -cap
    row[nt + 1 + nl:] = 1
    rows.append(row), lower.append(-np.inf), upper.append(0)
    for j, line in enumerate(lines):                       # every line's minutes are covered
        row = np.zeros(n)
        row[nt + 1 + j] = 1
        row[nt + 1 + nl + j] = s["generalist_speed"]
        rows.append(row), lower.append(minutes[line]), upper.append(np.inf)
    integrality = np.zeros(n)
    integrality[:nt + 1] = 1
    solved = milp(cost, constraints=LinearConstraint(np.array(rows), lower, upper), integrality=integrality,
                  bounds=Bounds(0, np.inf))
    if not solved.success:
        raise RuntimeError(solved.message)
    agents = {team: int(round(solved.x[i])) for i, team in enumerate(teams)}
    generalists = int(round(solved.x[nt]))
    return {"agents": agents, "generalists": generalists, "cost": float(solved.fun),
            "minutes_needed": float(sum(minutes.values()))}


def recourse(staff, minutes, s):
    """With the planned staff fixed and the real minutes known: least unhandled minutes, then least overtime."""
    teams, lines, team_of = _layout(s)
    cap = s["productive_minutes_per_agent_week"]
    overtime_rate = s["overtime_cost_multiple"] * s["cost_per_agent_week"] / cap      # cost of one overtime minute
    nt, nl = len(teams), len(lines)
    # variables: overtime minutes by team, team minutes by line, generalist minutes by line, unhandled minutes by line
    n = nt + 3 * nl
    cost = np.zeros(n)
    cost[:nt] = overtime_rate
    cost[nt + 2 * nl:] = 1000 * overtime_rate              # an unhandled minute is far worse than an overtime minute
    a_ub, b_ub = [], []
    for i, team in enumerate(teams):
        row = np.zeros(n)
        row[i] = -1
        for j, line in enumerate(lines):
            if team_of[line] == team:
                row[nt + j] = 1
        a_ub.append(row), b_ub.append(cap * staff["agents"][team])
    row = np.zeros(n)
    row[nt + nl:nt + 2 * nl] = 1
    a_ub.append(row), b_ub.append(cap * staff["generalists"])
    for j, line in enumerate(lines):
        row = np.zeros(n)
        row[nt + j] = -1
        row[nt + nl + j] = -s["generalist_speed"]
        row[nt + 2 * nl + j] = -1
        a_ub.append(row), b_ub.append(-minutes[line])
    bounds = [(0, s["overtime_share_max"] * cap * staff["agents"][team]) for team in teams] + [(0, None)] * (3 * nl)
    solved = linprog(cost, A_ub=np.array(a_ub), b_ub=b_ub, bounds=bounds, method="highs")
    if not solved.success:
        raise RuntimeError(solved.message)
    overtime = float(solved.x[:nt].sum())
    unhandled = float(solved.x[nt + 2 * nl:].sum())
    return {"overtime_minutes": overtime, "overtime_cost": overtime * overtime_rate,
            "unhandled_minutes": unhandled, "minutes_needed": float(sum(minutes.values()))}
