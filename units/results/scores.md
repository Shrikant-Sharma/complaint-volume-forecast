# Many units: the back-test

51 units, 156 target weeks from 2023-11-06 to 2026-10-26, each forecast 6 weeks ahead. The range is the 80% range: it should hold the real count about 80 times in 100.

## All units together, 6 weeks ahead

| method | error_pct_of_volume | median_unit_error_pct | bias_pct | range_held_pct | median_range_width_pct |
|---|---|---|---|---|---|
| Last 4 weeks (baseline) | 10.7 | 12.9 | -7.1 | 87.5 | 53.1 |
| Count model for each unit alone | 12.6 | 15.6 | -5.7 | 74.0 | 48.6 |
| One LightGBM model for all units (mlforecast) | 10.6 | 13.3 | 0.4 | 76.9 | 45.9 |
| Hierarchical count model (PyMC) | 10.7 | 12.6 | -0.4 | 85.9 | 50.8 |

## The weekly total across all units

Each method's unit forecasts added up, against the real total. This is the number a plan for overall capacity would use.

| method | error_pct_of_total | bias_pct | weeks_forecast_too_low | of_weeks |
|---|---|---|---|---|
| Last 4 weeks (baseline) | 9.2 | -7.1 | 132 | 156 |
| Count model for each unit alone | 10.5 | -5.7 | 110 | 156 |
| One LightGBM model for all units (mlforecast) | 8.9 | 0.4 | 86 | 156 |
| Hierarchical count model (PyMC) | 7.8 | -0.4 | 87 | 156 |

## By unit size

Thirds of the units, by median weekly count over the back-test years.

| size | units | median_weekly_count | method | error_pct_of_volume | median_unit_error_pct | range_held_pct |
|---|---|---|---|---|---|---|
| small | 17 | 85.5 | Last 4 weeks (baseline) | 19.1 | 21.9 | 88.4 |
| small | 17 | 85.5 | Count model for each unit alone | 20.2 | 21.9 | 79.9 |
| small | 17 | 85.5 | One LightGBM model for all units (mlforecast) | 20.9 | 23.4 | 80.2 |
| small | 17 | 85.5 | Hierarchical count model (PyMC) | 18.4 | 21.5 | 86.5 |
| medium | 17 | 637.5 | Last 4 weeks (baseline) | 13.0 | 12.8 | 88.2 |
| medium | 17 | 637.5 | Count model for each unit alone | 15.2 | 15.3 | 74.5 |
| medium | 17 | 637.5 | One LightGBM model for all units (mlforecast) | 13.1 | 13.3 | 77.7 |
| medium | 17 | 637.5 | Hierarchical count model (PyMC) | 12.4 | 12.6 | 87.7 |
| large | 17 | 3,079.0 | Last 4 weeks (baseline) | 10.1 | 10.6 | 86.1 |
| large | 17 | 3,079.0 | Count model for each unit alone | 12.0 | 13.0 | 67.7 |
| large | 17 | 3,079.0 | One LightGBM model for all units (mlforecast) | 9.9 | 10.5 | 72.9 |
| large | 17 | 3,079.0 | Hierarchical count model (PyMC) | 10.3 | 10.5 | 83.6 |

## Against the baseline

The gap is the method's error minus the baseline's, in points of volume. Below zero is better than the baseline. The interval is a 95% interval from resampling 13-week blocks of weeks, with the fitted models held fixed. It does not cover the training draw: 03_seed_check.py does that.

| method | compared_on | gap_points | interval_low | interval_high | units_better_than_baseline | of |
|---|---|---|---|---|---|---|
| Count model for each unit alone | all units | 1.93 | -0.11 | 4.51 | 6 | 51 |
| Count model for each unit alone | small units | 1.13 | 0.03 | 1.93 | 5 | 17 |
| Count model for each unit alone | the weekly total | 1.35 | -1.09 | 4.46 |  |  |
| One LightGBM model for all units (mlforecast) | all units | -0.10 | -1.93 | 1.67 | 12 | 51 |
| One LightGBM model for all units (mlforecast) | small units | 1.80 | 0.49 | 3.22 | 1 | 17 |
| One LightGBM model for all units (mlforecast) | the weekly total | -0.28 | -2.59 | 1.88 |  |  |
| Hierarchical count model (PyMC) | all units | 0.06 | -1.73 | 1.77 | 34 | 51 |
| Hierarchical count model (PyMC) | small units | -0.70 | -1.47 | 0.05 | 15 | 17 |
| Hierarchical count model (PyMC) | the weekly total | -1.40 | -3.59 | 0.84 |  |  |

## What pooling did to the unit slopes, at the last refit

The slope is how strongly a unit's next count follows its own recent level. Fitted alone, each unit gets whatever its own weeks say. With partial pooling, a unit's slope is pulled towards the others, and more so when its own weeks are noisy.

| units | slope_spread_alone | slope_spread_pooled | lowest_alone | highest_alone | lowest_pooled | highest_pooled |
|---|---|---|---|---|---|---|
| all units | 0.043 | 0.017 | 0.765 | 1.005 | 0.907 | 0.986 |
| small units | 0.059 | 0.012 | 0.765 | 1.003 | 0.907 | 0.962 |
| large units | 0.022 | 0.014 | 0.912 | 0.981 | 0.922 | 0.968 |
