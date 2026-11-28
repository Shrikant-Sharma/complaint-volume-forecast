# The seed check, 6 weeks ahead

The gap is the method's error minus the baseline's, in points of volume. Below zero is better than the baseline. Every seed is a full back-test: every refit is trained again. Three gaps are shown: unit by unit over all units, unit by unit over the small units, and on the weekly total across units. For the hierarchical model the last three columns are the sampler's own checks over the 12 fits of that seed.

## The range across seeds

| method | seeds | gap_lowest | gap_highest | small_gap_lowest | small_gap_highest | total_gap_lowest | total_gap_highest | bias_lowest | bias_highest | range_held_lowest | range_held_highest |
|---|---|---|---|---|---|---|---|---|---|---|---|
| One LightGBM model for all units (mlforecast) | 5 | -0.22 | -0.10 | 1.76 | 1.95 | -0.38 | -0.26 | 0.26 | 0.42 | 76.51 | 77.15 |
| Hierarchical count model (PyMC) | 3 | 0.06 | 0.06 | -0.70 | -0.70 | -1.39 | -1.39 | -0.36 | -0.35 | 85.75 | 85.88 |

## Every seed

| method | seed | error_pct | gap_points | small_error_pct | small_gap_points | total_error_pct | total_gap_points | bias_pct | range_held_pct | divergences | largest_r_hat | smallest_ess |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| One LightGBM model for all units (mlforecast) | 0 | 10.58 | -0.10 | 20.86 | 1.80 | 8.88 | -0.28 | 0.40 | 76.91 |  |  |  |
| One LightGBM model for all units (mlforecast) | 1 | 10.52 | -0.16 | 21.02 | 1.95 | 8.78 | -0.37 | 0.26 | 76.51 |  |  |  |
| One LightGBM model for all units (mlforecast) | 2 | 10.58 | -0.10 | 20.97 | 1.90 | 8.89 | -0.26 | 0.32 | 77.15 |  |  |  |
| One LightGBM model for all units (mlforecast) | 3 | 10.51 | -0.16 | 20.92 | 1.86 | 8.80 | -0.35 | 0.42 | 77.12 |  |  |  |
| One LightGBM model for all units (mlforecast) | 4 | 10.46 | -0.22 | 20.82 | 1.76 | 8.77 | -0.38 | 0.33 | 76.87 |  |  |  |
| Hierarchical count model (PyMC) | 0 | 10.74 | 0.06 | 18.36 | -0.70 | 7.76 | -1.39 | -0.35 | 85.88 | 0.00 | 1.02 | 226.00 |
| Hierarchical count model (PyMC) | 1 | 10.74 | 0.06 | 18.36 | -0.70 | 7.76 | -1.39 | -0.35 | 85.76 | 0.00 | 1.02 | 257.00 |
| Hierarchical count model (PyMC) | 2 | 10.74 | 0.06 | 18.36 | -0.70 | 7.76 | -1.39 | -0.36 | 85.75 | 0.00 | 1.02 | 221.00 |
