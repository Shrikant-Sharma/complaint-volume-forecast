"""The picture at the top of the README: the largest line's trusted counts, and the newest forecast with its range.

    python 07_readme_chart.py        writes results/forecast.png

It reads only what the weekly run keeps (data/weekly_raw.csv, data/forecast_log.csv), so the weekly run redraws it every Monday.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "page"))
import view  # noqa: E402

INK, BLUE, MUTED = "#1f2937", "#2563eb", "#6b7280"
OUT = os.path.join(view.ROOT, "results", "forecast.png")


def draw(out=OUT, log_path=view.LOG, raw_path=view.RAW):
    s = view.settings()
    model = s["staffing_model"]
    frame, wide = view.log(log_path), view.weekly(raw_path)
    last = view.newest(frame, model)
    origin = last.origin.max()
    line = view.plan_week(frame, model, s)["mean"].idxmax()            # the largest line carries most of the volume
    past, mine = view.history(wide, line, origin, weeks=52), last[last.line == line]
    came = view.scored(frame, model)
    came = came[came.line == line]

    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=160)
    ax.fill_between(mine.target, mine.low, mine.high, color=BLUE, alpha=0.18, linewidth=0, label="Range from its past errors")
    ax.plot(past.week, past.complaints, color=INK, linewidth=2, label="Counts trusted so far")
    ax.plot(mine.target, mine["mean"], "o", color=BLUE, markersize=8, markeredgecolor="white", markeredgewidth=2, label="Forecast")
    if len(came):
        ax.plot(came.target, came.actual, "D", color=INK, markersize=7, markeredgecolor="white", markeredgewidth=2, label="Real count, once it arrived")
    end = mine.iloc[-1]
    ax.annotate(f"{end['mean']:,.0f}", (end.target, end["mean"]), xytext=(8, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.set_title(f"{line}: weekly complaints, and the forecast made on {last.made_on.max()}", loc="left", fontsize=11, color=INK, pad=12)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    ax.grid(axis="y", color="#e5e7eb", linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#d1d5db")
    ax.tick_params(colors=MUTED, labelsize=9, length=0)
    ax.margins(x=0.02)
    ax.set_xlim(right=mine.target.max() + (mine.target.max() - past.week.min()) * 0.07)
    ax.legend(frameon=False, fontsize=9, loc="lower right", labelcolor=INK, ncols=2)
    fig.tight_layout()
    fig.savefig(out, metadata={"Software": None})
    plt.close(fig)
    return out


if __name__ == "__main__":
    print("wrote", os.path.relpath(draw(), view.ROOT))
