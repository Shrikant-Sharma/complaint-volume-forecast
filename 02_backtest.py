"""Step 2. Back-test: stand at each of the last 156 usable weeks, forecast ahead, and keep the real count.

Each forecast uses only weeks up to its origin. Writes results/backtest_forecasts.csv (about 28,000 rows).
"""
import os
import time

import pandas as pd

from common import OTHER, RESULTS, settings
from forecast import forecast_table, load_weekly


def mature(wide, lag):
    """Drop the newest weeks: the CFPB publishes a complaint up to 15 days after it is received."""
    return wide.iloc[:len(wide) - lag]


def main():
    s = settings()
    wide = mature(load_weekly(), s["mature_lag_weeks"]).drop(columns=[OTHER], errors="ignore")
    weeks = wide.index
    horizons = s["horizons"]
    last = len(weeks) - 1
    origins = range(last - min(horizons) - s["backtest_weeks"] + 1, last - min(horizons) + 1)
    start = time.time()
    parts = []
    for origin in origins:
        usable = [h for h in horizons if origin + h <= last]
        part = forecast_table(wide, weeks[origin], usable, s["train_weeks"])
        parts.append(part)
    out = pd.concat(parts, ignore_index=True)
    actual = wide.stack().rename("actual").reset_index()
    actual.columns = ["target", "line", "actual"]
    actual["target"] = actual["target"].dt.date.astype(str)
    out = out.merge(actual, on=["target", "line"], how="left")
    os.makedirs(RESULTS, exist_ok=True)
    out.to_csv(os.path.join(RESULTS, "backtest_forecasts.csv"), index=False)
    nb = out[out.model == "negative_binomial"]
    fallback = nb.fit_status.eq("poisson_fallback").groupby(nb.h).agg(["sum", "size", "mean"])
    fallback.columns = ["fallbacks", "forecasts", "fallback_share"]
    fallback.to_csv(os.path.join(RESULTS, "fallback_by_horizon.csv"))
    print(f"origins {len(origins)}: {weeks[origins[0]].date()} to {weeks[origins[-1]].date()}; "
          f"rows {len(out):,}; seconds {time.time() - start:.0f}")


if __name__ == "__main__":
    main()
