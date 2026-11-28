# My run beside the reference run

My run: run on 2026-11-27, Python 3.13.13, 16 CPU threads, Windows-11-10.0.26320-SP0. Weeks to 2026-10-26. The back-test took 9.4 minutes. numpy 2.4.4, pandas 2.3.3, scipy 1.18.1, statsmodels 0.14.6, lightgbm 4.7.0, mlforecast 1.1.0, pymc 6.4.0, pytensor 3.3.8, nutpie 0.16.11, arviz 1.3.0.

The reference run: run on 2026-11-25 (US Eastern; 2026-11-26 UTC), Python 3.13.18, 2 CPU threads, Linux-6.18.44-fc-v880-x86_64-with-glibc2.39. Weeks to 2026-10-26. The back-test took 7.9 minutes. numpy 2.4.4, pandas 2.3.3, scipy 1.18.1, statsmodels 0.14.6, lightgbm 4.7.0, mlforecast 1.1.0, pymc 6.4.0, pytensor 3.3.8, nutpie 0.16.11, arviz 1.3.0.

A number counts as the same when it differs by 0.05 or less (0.002 for the slopes in the pooling table). "Moved, no random draw" should not happen with the same data and versions: find the cause before going on. "Moved, random draw" can happen on another machine: set it beside the seed check's range in seed_check.md. If the data was fetched again, every number can move, because the counts have grown.

| table | numbers | same | moved_random_draw | moved_no_random_draw | missing | note |
|---|---|---|---|---|---|---|
| scores_overall_h6.csv | 20 | 18 | 2 | 0 | 0 |  |
| scores_total_h6.csv | 16 | 16 | 0 | 0 | 0 |  |
| scores_by_size_h6.csv | 60 | 58 | 2 | 0 | 0 |  |
| scores_gap_h6.csv | 39 | 39 | 0 | 0 | 0 |  |
| pooling_h6.csv | 18 | 18 | 0 | 0 | 0 |  |
| new_unit.csv | 80 | 66 | 14 | 0 | 0 |  |
| seed_check_summary.csv | 22 | 21 | 1 | 0 | 0 |  |
| library_range_held.csv | 16 | 16 | 0 | 0 | 0 |  |

## Every number that is not the same

| table | row | column | reference | mine | difference | verdict |
|---|---|---|---|---|---|---|
| scores_overall_h6.csv | Hierarchical count model (PyMC) | range_held_pct | 85.88 | 85.94 | 0.05 | moved, random draw |
| scores_overall_h6.csv | Hierarchical count model (PyMC) | median_range_width_pct | 50.66 | 50.83 | 0.17 | moved, random draw |
| scores_by_size_h6.csv | medium, Hierarchical count model (PyMC) | range_held_pct | 87.56 | 87.75 | 0.19 | moved, random draw |
| scores_by_size_h6.csv | small, Hierarchical count model (PyMC) | range_held_pct | 86.58 | 86.50 | -0.08 | moved, random draw |
| new_unit.csv | all nine, For reference, full history: Hierarchical count model (PyMC) | range_held_pct | 84.97 | 85.26 | 0.28 | moved, random draw |
| new_unit.csv | all nine, Hierarchical model, 12 weeks of the unit | range_held_pct | 83.33 | 83.26 | -0.07 | moved, random draw |
| new_unit.csv | all nine, Hierarchical model, 12 weeks of the unit | median_range_width_pct | 49.50 | 49.26 | -0.25 | moved, random draw |
| new_unit.csv | large, For reference, full history: Hierarchical count model (PyMC) | range_held_pct | 80.34 | 80.56 | 0.21 | moved, random draw |
| new_unit.csv | large, For reference, full history: Hierarchical count model (PyMC) | median_range_width_pct | 35.29 | 35.34 | 0.06 | moved, random draw |
| new_unit.csv | large, Hierarchical model, 12 weeks of the unit | median_range_width_pct | 42.02 | 41.45 | -0.57 | moved, random draw |
| new_unit.csv | medium, For reference, full history: Hierarchical count model (PyMC) | range_held_pct | 90.81 | 91.03 | 0.21 | moved, random draw |
| new_unit.csv | medium, For reference, full history: Hierarchical count model (PyMC) | median_range_width_pct | 48.63 | 48.87 | 0.25 | moved, random draw |
| new_unit.csv | medium, Hierarchical model, 12 weeks of the unit | range_held_pct | 89.10 | 88.46 | -0.64 | moved, random draw |
| new_unit.csv | medium, Hierarchical model, 12 weeks of the unit | median_range_width_pct | 49.26 | 49.16 | -0.10 | moved, random draw |
| new_unit.csv | small, For reference, full history: Hierarchical count model (PyMC) | range_held_pct | 83.76 | 84.19 | 0.43 | moved, random draw |
| new_unit.csv | small, For reference, full history: Hierarchical count model (PyMC) | median_range_width_pct | 66.77 | 66.67 | -0.10 | moved, random draw |
| new_unit.csv | small, Hierarchical model, 12 weeks of the unit | range_held_pct | 75.00 | 75.43 | 0.43 | moved, random draw |
| new_unit.csv | small, Hierarchical model, 12 weeks of the unit | median_range_width_pct | 65.51 | 65.33 | -0.18 | moved, random draw |
| seed_check_summary.csv | Hierarchical count model (PyMC) | range_held_highest | 85.88 | 85.94 | 0.05 | moved, random draw |
