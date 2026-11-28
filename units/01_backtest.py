"""Step 1. The four methods, back-tested on the same weeks.

    python units/01_backtest.py                      all four methods (about 10 minutes)
    python units/01_backtest.py --methods last_4_weeks per_unit_glm     only the two quick ones

Standing at each of the last 156 origin weeks, every method forecasts the count of every unit h weeks ahead,
using only weeks up to the origin. The models are refitted every 13 weeks, all on the same schedule.
"""
import argparse
import datetime as dt
import json
import os
import platform
import time

import pandas as pd

from runner import backtest
from unitlib import METHODS, RESULTS, load_weekly, settings


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--methods", nargs="+", default=METHODS, choices=METHODS)
    args = parser.parse_args()
    s = settings()
    wide = load_weekly()
    os.makedirs(RESULTS, exist_ok=True)
    print(f"{wide.shape[1]} units, {len(wide)} weeks, {wide.index[0].date()} to {wide.index[-1].date()}")
    start, parts, info = time.time(), [], {}
    for h in s["horizons"]:
        out, coefficients, sampler = backtest(wide, h, s, args.methods)
        parts.append(out)
        info[f"sampler_h{h}"] = sampler
        if coefficients is not None:
            coefficients.to_csv(os.path.join(RESULTS, f"coefficients_last_refit_h{h}.csv"), index=False)
    forecasts = pd.concat(parts, ignore_index=True)
    forecasts.to_csv(os.path.join(RESULTS, "forecasts.csv"), index=False)
    versions = {}
    for name in ("numpy", "pandas", "scipy", "statsmodels", "lightgbm", "mlforecast", "pymc", "pytensor", "nutpie", "arviz"):
        try:
            versions[name] = __import__(name).__version__
        except Exception:           # a method that was not asked for may not be installed
            versions[name] = None
    info.update({"methods": args.methods, "units": int(wide.shape[1]), "weeks": int(len(wide)),
                 "first_week": str(wide.index[0].date()), "last_week": str(wide.index[-1].date()),
                 "rows": int(len(forecasts)), "minutes": round((time.time() - start) / 60, 1), "run_date": dt.date.today().isoformat(),
                 "python": platform.python_version(), "machine": platform.platform(), "cpu_threads": os.cpu_count(),
                 "versions": versions})
    with open(os.path.join(RESULTS, "backtest_info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    print(f"{len(forecasts):,} forecasts in {info['minutes']} minutes -> results/forecasts.csv")


if __name__ == "__main__":
    main()
