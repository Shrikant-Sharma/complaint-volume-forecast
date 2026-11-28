# The new-unit test, 6 weeks ahead

Treated as new at every refit: NM, OR, VT, DC, NV, TN, GA, PA, TX. Each has 12 weeks of history, which leaves 3 finished weeks to learn from. A count model for the unit alone needs 7 coefficients and cannot be fitted on that. The two reference lines are the same units and weeks with their full history, from step 1.

| units | method | error_pct_of_volume | median_unit_error_pct | bias_pct | range_held_pct | median_range_width_pct |
|---|---|---|---|---|---|---|
| all nine | Last 4 weeks, range pooled from the other units | 10.2 | 11.6 | -7.2 | 88.3 | 64.1 |
| all nine | Hierarchical model, 12 weeks of the unit | 10.1 | 11.8 | -0.6 | 83.3 | 49.5 |
| all nine | For reference, full history: Last 4 weeks (baseline) | 10.2 | 11.6 | -7.2 | 88.0 | 49.8 |
| all nine | For reference, full history: Hierarchical count model (PyMC) | 10.2 | 11.2 | -2.5 | 85.0 | 48.2 |
| small | Last 4 weeks, range pooled from the other units | 16.5 | 17.2 | -6.2 | 73.3 | 65.1 |
| small | Hierarchical model, 12 weeks of the unit | 17.2 | 17.2 | 5.4 | 75.0 | 65.5 |
| small | For reference, full history: Last 4 weeks (baseline) | 16.5 | 17.2 | -6.2 | 85.0 | 76.6 |
| small | For reference, full history: Hierarchical count model (PyMC) | 15.3 | 16.3 | -0.1 | 83.8 | 66.8 |
| medium | Last 4 weeks, range pooled from the other units | 10.9 | 11.6 | -6.0 | 94.0 | 64.5 |
| medium | Hierarchical model, 12 weeks of the unit | 11.8 | 11.8 | 5.1 | 89.1 | 49.3 |
| medium | For reference, full history: Last 4 weeks (baseline) | 10.9 | 11.6 | -6.0 | 91.2 | 49.5 |
| medium | For reference, full history: Hierarchical count model (PyMC) | 10.4 | 11.2 | 1.2 | 90.8 | 48.6 |
| large | Last 4 weeks, range pooled from the other units | 10.0 | 10.0 | -7.3 | 97.6 | 63.4 |
| large | Hierarchical model, 12 weeks of the unit | 9.8 | 10.2 | -1.4 | 85.9 | 42.0 |
| large | For reference, full history: Last 4 weeks (baseline) | 10.0 | 10.0 | -7.3 | 87.6 | 33.7 |
| large | For reference, full history: Hierarchical count model (PyMC) | 10.1 | 9.5 | -2.9 | 80.3 | 35.3 |

The sampler over the 12 fits: 0 divergences, largest R-hat 1.020, smallest effective sample 206.
