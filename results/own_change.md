# One change, measured: a range for the negative binomial model from its own past errors

Each range is scored on the same forecasts: the origin weeks that have 52 known misses behind them, 2024-10-28 to 2026-10-19. A level should hold about as often as its name says. Pinball loss at the 80% level is a percent of volume, and lower is better.

## 6 weeks ahead, all product lines together

| range | forecasts | range_80_held_pct | level_50_held_pct | level_80_held_pct | level_90_held_pct | level_95_held_pct | pinball_80_pct_of_volume |
|---|---|---|---|---|---|---|---|
| Last 4 weeks, range from its past errors | 846 | 82.3 | 47.4 | 82.2 | 91.7 | 96.2 | 3.41 |
| Negative binomial, its own count distribution | 846 | 82.6 | 40.7 | 76.5 | 86.9 | 92.1 | 3.11 |
| Negative binomial, range from its past errors | 846 | 72.8 | 53.2 | 78.7 | 88.2 | 93.5 | 3.6 |

## Every number of weeks ahead

| weeks_ahead | range | forecasts | range_80_held_pct | level_50_held_pct | level_80_held_pct | level_90_held_pct | level_95_held_pct | pinball_80_pct_of_volume |
|---|---|---|---|---|---|---|---|---|
| 1 | Last 4 weeks, range from its past errors | 936 | 81.0 | 51.4 | 80.1 | 90.4 | 95.7 | 2.56 |
| 1 | Negative binomial, its own count distribution | 936 | 87.6 | 44.3 | 82.8 | 90.8 | 93.9 | 2.72 |
| 1 | Negative binomial, range from its past errors | 936 | 78.6 | 48.9 | 78.4 | 89.1 | 93.9 | 2.68 |
| 2 | Last 4 weeks, range from its past errors | 918 | 79.4 | 49.1 | 81.0 | 90.7 | 95.5 | 3.02 |
| 2 | Negative binomial, its own count distribution | 918 | 86.6 | 42.4 | 81.4 | 90.0 | 93.0 | 2.96 |
| 2 | Negative binomial, range from its past errors | 918 | 75.9 | 49.1 | 79.7 | 88.7 | 93.8 | 3.0 |
| 4 | Last 4 weeks, range from its past errors | 882 | 80.7 | 47.6 | 82.7 | 91.2 | 96.1 | 3.38 |
| 4 | Negative binomial, its own count distribution | 882 | 83.9 | 41.0 | 78.3 | 87.4 | 92.2 | 3.12 |
| 4 | Negative binomial, range from its past errors | 882 | 74.0 | 50.5 | 78.3 | 87.3 | 93.4 | 3.47 |
| 6 | Last 4 weeks, range from its past errors | 846 | 82.3 | 47.4 | 82.2 | 91.7 | 96.2 | 3.41 |
| 6 | Negative binomial, its own count distribution | 846 | 82.6 | 40.7 | 76.5 | 86.9 | 92.1 | 3.11 |
| 6 | Negative binomial, range from its past errors | 846 | 72.8 | 53.2 | 78.7 | 88.2 | 93.5 | 3.6 |
| 8 | Last 4 weeks, range from its past errors | 810 | 84.4 | 49.9 | 85.2 | 94.2 | 97.9 | 3.4 |
| 8 | Negative binomial, its own count distribution | 810 | 83.2 | 40.5 | 77.4 | 87.3 | 93.5 | 2.62 |
| 8 | Negative binomial, range from its past errors | 810 | 74.0 | 56.2 | 79.0 | 91.4 | 94.8 | 3.89 |
