"""Step 6. My run beside the reference run, number by number.

    python units/06_compare.py

Reads the tables in results/ (my run) and in reference/ (the run the add-on shipped with) and writes
results/compare.md: every number that moved, and whether it could.

Two of the four methods have no random draw: the baseline and the count model for each unit alone. Their numbers
should be the same on any machine. The LightGBM model and the hierarchical model are trained with random draws,
and the same seed can give other draws on another machine. Their numbers may move a little: the seed check in
step 3 shows by how much a new draw moves them.
"""
import json
import os

import pandas as pd

from unitlib import HERE, RESULTS, md_table, write

REFERENCE = os.path.join(HERE, "reference")
TABLES = {"scores_overall_h6.csv": 0.05, "scores_total_h6.csv": 0.05, "scores_by_size_h6.csv": 0.05, "scores_gap_h6.csv": 0.05,
          "pooling_h6.csv": 0.002, "new_unit.csv": 0.05, "seed_check_summary.csv": 0.05, "library_range_held.csv": 0.05}
DRAWN_ROWS = ("LightGBM", "ierarchical")              # a row with one of these names comes from a random draw
DRAWN_COLUMNS = ("pooled", "library", "add_on")       # and so does a column with one of these


def compare_tables(reference, mine, tolerance, name=""):
    """One line for every number of two tables with the same rows and columns. Rows are matched by their text columns."""
    keys = [c for c in reference.columns if reference[c].dtype == object]
    numbers = [c for c in reference.columns if c not in keys]
    both = reference.merge(mine, on=keys, how="outer", suffixes=("_reference", "_mine"), indicator=True) if keys else \
        reference.add_suffix("_reference").join(mine.add_suffix("_mine")).assign(_merge="both")
    lines = []
    for _, row in both.iterrows():
        label = ", ".join(str(row[k]) for k in keys)
        for c in numbers:
            ref, new = row.get(f"{c}_reference"), row.get(f"{c}_mine")
            if pd.isna(ref) and pd.isna(new):
                continue
            missing = row["_merge"] != "both" or pd.isna(ref) or pd.isna(new)
            drawn = (name.startswith("seed_check") or any(word in label for word in DRAWN_ROWS)
                     or any(word in c for word in DRAWN_COLUMNS))
            lines.append({"table": name, "row": label, "column": c, "reference": ref, "mine": new,
                          "difference": None if missing else float(new) - float(ref),
                          "verdict": "missing" if missing else "same" if abs(float(new) - float(ref)) <= tolerance
                          else "moved, random draw" if drawn else "moved, no random draw"})
    return pd.DataFrame(lines, columns=["table", "row", "column", "reference", "mine", "difference", "verdict"])


def run_line(folder, label):
    path = os.path.join(folder, "backtest_info.json")
    if not os.path.exists(path):
        return f"{label}: no backtest_info.json."
    with open(path, encoding="utf-8") as f:
        info = json.load(f)
    versions = ", ".join(f"{k} {v}" for k, v in info.get("versions", {}).items() if v)
    return (f"{label}: run on {info.get('run_date', 'an unrecorded date')}, Python {info.get('python')}, {info.get('cpu_threads', '?')} CPU threads, "
            f"{info.get('machine')}. Weeks to {info.get('last_week')}. The back-test took {info.get('minutes')} minutes. {versions}.")


def main():
    parts, counts = [], []
    for name, tolerance in TABLES.items():
        ref_path, my_path = os.path.join(REFERENCE, name), os.path.join(RESULTS, name)
        if not (os.path.exists(ref_path) and os.path.exists(my_path)):
            counts.append({"table": name, "numbers": 0, "same": 0, "moved_random_draw": 0, "moved_no_random_draw": 0, "missing": 0,
                           "note": "not in both folders"})
            continue
        lines = compare_tables(pd.read_csv(ref_path), pd.read_csv(my_path), tolerance, name)
        parts.append(lines)
        verdicts = lines["verdict"].value_counts()
        counts.append({"table": name, "numbers": len(lines), "same": int(verdicts.get("same", 0)),
                       "moved_random_draw": int(verdicts.get("moved, random draw", 0)),
                       "moved_no_random_draw": int(verdicts.get("moved, no random draw", 0)), "missing": int(verdicts.get("missing", 0)), "note": ""})
    summary = pd.DataFrame(counts)
    every = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["table", "row", "column", "reference", "mine", "difference", "verdict"])
    every.to_csv(os.path.join(RESULTS, "compare.csv"), index=False)
    moved = every[every["verdict"] != "same"]
    out = ["# My run beside the reference run", run_line(RESULTS, "My run"), run_line(REFERENCE, "The reference run"),
           "A number counts as the same when it differs by 0.05 or less (0.002 for the slopes in the pooling table). "
           "\"Moved, no random draw\" should not happen with the same data and versions: find the cause before going on. "
           "\"Moved, random draw\" can happen on another machine: set it beside the seed check's range in seed_check.md. "
           "If the data was fetched again, every number can move, because the counts have grown.",
           md_table(summary)]
    out += ["## Every number that is not the same", md_table(moved, digits=2) if len(moved) else "None. Every number is the same."]
    write("compare.md", out)
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
