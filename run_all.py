"""Run every scripted step in order, with its time, and keep everything printed in results/run_log.txt.

    python run_all.py                     both parts side by side: every step that needs no key, account or decision
    python run_all.py --after-decision    the real weekly run at the service level now in settings.json, then the
                                          back-test, the scores, the staffing study and the rehearsal again, all on
                                          the counts that run fetched
    python run_all.py --part main         only the main project's steps
    python run_all.py --part units        only the many-units add-on's steps
    python run_all.py --reference-check   before the fetch, also run steps 02 to 04 on the counts as they are stored
                                          and keep those tables in results/reference_check/ (not in git)
    python run_all.py --no-fetch          no request to the CFPB: use the counts already stored

Each step runs with its own part's environment: .venv for the main project, units/.venv for the add-on.
A part stops at its first failure and shows the error. The other part goes on, because the two do not
depend on each other. The add-on's steps take longest, so they start first and run beside the main steps.
"""
import argparse
import datetime as dt
import os
import platform
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
LOG = os.path.join(RESULTS, "run_log.txt")
ME = os.path.basename(__file__)
WINDOWS = os.name == "nt"
PACKAGES = {"main": ["numpy", "pandas", "scipy", "statsmodels", "pytest", "boto3"],
            "units": ["numpy", "pandas", "scipy", "statsmodels", "scikit-learn", "lightgbm", "mlforecast", "pymc",
                      "pytensor", "arviz", "nutpie", "numba", "pytest"]}
_lock = threading.Lock()


def venv_python(*folder):
    tail = ("Scripts", "python.exe") if WINDOWS else ("bin", "python")
    return os.path.join(HERE, *folder, *tail)


PYTHON = {"main": venv_python(".venv"), "units": venv_python("units", ".venv")}


def say(text=""):
    """Print a line and keep it in the log."""
    with _lock:
        print(text, flush=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(text + "\n")


# ---------------------------------------------------------------- the steps

def main_steps(args):
    py = PYTHON["main"]
    steps = [("versions", [py, ME, "--versions", "main"]),
             ("step 1: tests of the main project (20 expected)", [py, "-m", "pytest", "-q", "-p", "no:cacheprovider"]),
             ("step A0: the old spike guard beside the new one, week by week", [py, ME, "--guard-check"])]
    if args.reference_check:
        steps += [("reference check: back-test on the counts as stored", [py, "02_backtest.py"]),
                  ("reference check: scores", [py, "03_score.py"]),
                  ("reference check: staffing study", [py, "04_staffing.py"]),
                  ("reference check: keep these tables", [py, ME, "--keep-reference-check"])]
    if not args.no_fetch:
        steps += [("step 2: fetch the newest 4 weeks", [py, "00_fetch_counts.py", "--weeks", "4"]),
                  ("step A0 again, on the counts just fetched", [py, ME, "--guard-check"])]
    steps += [("step 2: the newest weeks as stored", [py, ME, "--newest-weeks"]),
              ("step 4: back-test", [py, "02_backtest.py"]),
              ("step 4: scores", [py, "03_score.py"]),
              ("step 5: staffing study", [py, "04_staffing.py"])]
    return steps


def after_decision_steps(args):
    py = PYTHON["main"]
    weekly = [py, "05_weekly_run.py"] + (["--offline"] if args.no_fetch else [])
    # The real weekly run comes first, because it fetches the newest 12 weeks. Every table after it then rests on
    # the same counts: the ones stored when this run ends.
    return [("versions", [py, ME, "--versions", "main"]),
            ("step 7: the real weekly run, at the service level in settings.json", weekly),
            ("step 7: the weekly page", [py, ME, "--show", os.path.join("results", "latest.md")]),
            ("step 2 again: the newest weeks as stored", [py, ME, "--newest-weeks"]),
            ("step A0 again, on the counts just fetched", [py, ME, "--guard-check"]),
            ("step 6: back-test again, on the counts just fetched", [py, "02_backtest.py"]),
            ("step 6: scores again", [py, "03_score.py"]),
            ("step 6: staffing study again", [py, "04_staffing.py"]),
            ("step 7: rehearsal of the last 12 weekly runs", [py, "05_weekly_run.py", "--replay", "12"]),
            ("step 7: the rehearsal's page", [py, ME, "--show", os.path.join("results", "replay", "latest.md")])]


def units_steps(args):
    py = PYTHON["units"]
    return [("versions", [py, ME, "--versions", "units"]),
            ("step A1: tests of the add-on (28 expected)", [py, "-m", "pytest", "units/tests", "-q", "-p", "no:cacheprovider"]),
            ("step A2: back-test, four methods", [py, os.path.join("units", "01_backtest.py")]),
            ("step A2: scores", [py, os.path.join("units", "02_score.py")]),
            ("step A3: the library's own range", [py, os.path.join("units", "05_library_range.py")]),
            ("step A3: units with 12 weeks of history", [py, os.path.join("units", "04_new_unit.py")]),
            ("step A3: seed check", [py, os.path.join("units", "03_seed_check.py")]),
            ("step A3: my run beside the reference run", [py, os.path.join("units", "06_compare.py")])]


def run_part(part, steps, done):
    """The steps of one part, in order. Stops at the first failure. `done` collects (part, step, seconds, status)."""
    started_part = time.time()
    for name, command in steps:
        shown = " ".join(os.path.relpath(c, HERE) if os.path.isabs(c) else c for c in command)
        say(f"[{part}] START {name}: {shown}")
        started = time.time()
        env = dict(os.environ, PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
        try:
            process = subprocess.Popen(command, cwd=HERE, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                       text=True, encoding="utf-8", errors="replace")
            for line in process.stdout:
                say(f"[{part}]     {line.rstrip()}")
            code = process.wait()
        except OSError as error:                       # the environment's Python is not there
            say(f"[{part}]     {error}")
            code = -1
        seconds = time.time() - started
        if code != 0:
            done.append((part, name, seconds, f"FAILED, exit code {code}"))
            say(f"[{part}] FAILED {name} after {seconds:.0f} s. The steps after it in this part were not run.")
            return
        done.append((part, name, seconds, "ok"))
        say(f"[{part}] DONE {name}: {seconds:.0f} s")
    say(f"[{part}] ALL STEPS OF THIS PART DONE in {time.time() - started_part:.0f} s")


# ---------------------------------------------------------------- small helpers, each run inside a part's environment

def versions(part):
    from importlib import metadata
    print(f"Python {platform.python_version()} on {platform.system()} {platform.release()} ({platform.machine()}), "
          f"{os.cpu_count()} CPU threads")
    found = []
    for name in PACKAGES[part]:
        try:
            found.append(f"{name} {metadata.version(name)}")
        except metadata.PackageNotFoundError:
            found.append(f"{name} NOT INSTALLED")
    print(", ".join(found))


def old_guard(y, window=8, factor=3.0, patience=4):
    """The spike guard as the project came on November 23, 2026. Kept here only to compare it with the new one."""
    import numpy as np
    y = np.asarray(y, dtype=float)
    out = y.copy()
    run = 0
    for t in range(window, len(y)):
        usual = np.median(out[t - window:t])
        if y[t] > factor * max(usual, 1.0) and run < patience:
            out[t] = usual
            run += 1
        else:
            run = 0
    return out


def guard_check():
    """Step A0. The same history from both guards means no number of the main project can move."""
    import numpy as np
    import forecast as fc
    from common import OTHER, settings
    wide = fc.load_weekly().drop(columns=[OTHER], errors="ignore")
    wide = wide.iloc[:len(wide) - settings()["mature_lag_weeks"]]
    differing = 0
    for line in wide.columns:
        y = wide[line].to_numpy(dtype=float)
        old, new = old_guard(y), fc.clean_spikes(y)
        differ = np.flatnonzero(old != new)
        differing += len(differ)
        print(f"{line}: {len(y)} weeks, lowest count {y.min():,.0f}, taken out as spikes: {int((new != y).sum())}, "
              f"weeks where the two guards differ: {len(differ)}")
        for t in differ:
            print(f"    week of {wide.index[t].date()}: count {y[t]:,.0f}, old guard {old[t]:,.0f}, new guard {new[t]:,.0f}")
    if differing:
        print(f"RESULT: the two guards differ in {differing} weeks. Numbers of the main project can move.")
    else:
        print(f"RESULT: the old guard and the new one give the same history in all {len(wide)} weeks of all "
              f"{wide.shape[1]} lines, to the week of {wide.index[-1].date()}.")


def newest_weeks(n=6):
    import forecast as fc
    import pandas as pd
    from common import OTHER, RAW
    wide = fc.load_weekly().drop(columns=[OTHER], errors="ignore")
    raw = pd.read_csv(RAW)
    fetched = raw.groupby("week").fetched.max()
    print(f"{len(wide)} weeks stored, {wide.index[0].date()} to {wide.index[-1].date()}, {int(wide.to_numpy().sum()):,} complaints "
          f"in the {wide.shape[1]} lines")
    print("week        fetched      all lines  credit reporting")
    for week, row in wide.tail(n).iterrows():
        print(f"{week.date()}  {fetched[str(week.date())]}  {int(row.sum()):>10,}  {int(row['Credit reporting']):>16,}")


def keep_reference_check():
    out = os.path.join(RESULTS, "reference_check")
    os.makedirs(out, exist_ok=True)
    kept = []
    for name in sorted(os.listdir(RESULTS)):
        if name.endswith((".csv", ".md")) and os.path.isfile(os.path.join(RESULTS, name)):
            shutil.copy2(os.path.join(RESULTS, name), os.path.join(out, name))
            kept.append(name)
    print(f"kept {len(kept)} tables in results/reference_check: " + ", ".join(kept))


def show(path):
    with open(os.path.join(HERE, path), encoding="utf-8") as f:
        print(f.read())


# ---------------------------------------------------------------- the run

def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--part", choices=["main", "units", "both"], default="both")
    parser.add_argument("--after-decision", action="store_true")
    parser.add_argument("--reference-check", action="store_true")
    parser.add_argument("--no-fetch", action="store_true")
    parser.add_argument("--versions", choices=["main", "units"], help=argparse.SUPPRESS)
    parser.add_argument("--guard-check", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--newest-weeks", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--keep-reference-check", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--show", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.versions:
        return versions(args.versions)
    if args.guard_check:
        return guard_check()
    if args.newest_weeks:
        return newest_weeks()
    if args.keep_reference_check:
        return keep_reference_check()
    if args.show:
        return show(args.show)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    os.makedirs(RESULTS, exist_ok=True)
    if args.after_decision:
        parts = {"main": after_decision_steps(args)}
    else:
        parts = {}
        if args.part in ("units", "both"):                 # the long part starts first
            parts["units"] = units_steps(args)
        if args.part in ("main", "both"):
            parts["main"] = main_steps(args)
    missing = [part for part in parts if not os.path.exists(PYTHON[part])]
    if missing:
        for part in missing:
            folder, needs = (".venv", "requirements.txt") if part == "main" else ("units\\.venv", "units\\requirements.txt")
            print(f"No environment for the {part} part: {os.path.relpath(PYTHON[part], HERE)} is not there.\n"
                  f"    python -m venv {folder}\n    {folder}\\Scripts\\python -m pip install -r {needs}")
        return 2

    say("=" * 100)
    say(f"run_all.py started {dt.datetime.now().astimezone().isoformat(timespec='seconds')}: "
        + ("after the decision" if args.after_decision else "parts " + " and ".join(parts))
        + (", with the reference check" if args.reference_check and "main" in parts and not args.after_decision else "")
        + (", no fetch" if args.no_fetch else ""))
    started, done = time.time(), []
    threads = [threading.Thread(target=run_part, args=(part, steps, done)) for part, steps in parts.items()]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    say("-" * 100)
    say(f"{'part':<6} {'seconds':>8}  {'status':<22} step")
    for part in parts:
        for p, name, seconds, status in done:
            if p == part:
                say(f"{p:<6} {seconds:>8.0f}  {status:<22} {name}")
        not_run = [name for name, _ in parts[part]][len([d for d in done if d[0] == part]):]
        for name in not_run:
            say(f"{part:<6} {'':>8}  {'not run':<22} {name}")
    failed = [d for d in done if d[3] != "ok"]
    say(f"run_all.py ended after {time.time() - started:.0f} s: "
        + ("every step passed." if not failed else f"{len(failed)} step failed: " + "; ".join(f"[{d[0]}] {d[1]}" for d in failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
