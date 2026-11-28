# Back-test scores: 156 origin weeks, 2023-10-30 to 2026-10-19

## By weeks ahead, all product lines together

WAPE is total error over total volume, so the largest line dominates it. The promised range is 80%.

| h | model | wape_pct | median_error_pct | bias_pct | inside_range_pct | range_width_pct | forecasts |
|---|---|---|---|---|---|---|---|
| 1 | Last 4 weeks | 6.3 | 6.8 | -2.6 | 82.5 | 28.1 | 1404 |
| 1 | Negative binomial | 5.8 | 6.5 | -1.1 | 87.7 | 33.1 | 1404 |
| 1 | Poisson | 5.6 | 6.5 | -1.2 | 34.6 | 9.8 | 1404 |
| 1 | Seasonal baseline | 7.3 | 8.5 | 1.1 | 81.9 | 39.9 | 1404 |
| 2 | Last 4 weeks | 7.5 | 7.5 | -3.5 | 81.2 | 31.5 | 1395 |
| 2 | Negative binomial | 6.6 | 7.4 | -1.6 | 86.1 | 35.1 | 1395 |
| 2 | Poisson | 6.5 | 7.5 | -1.7 | 30.7 | 9.8 | 1395 |
| 2 | Seasonal baseline | 8.8 | 9.5 | 1.5 | 79.8 | 46.1 | 1395 |
| 4 | Last 4 weeks | 8.8 | 9.2 | -5.4 | 82.1 | 37.6 | 1377 |
| 4 | Negative binomial | 7.7 | 8.9 | -2.6 | 82.5 | 38.8 | 1377 |
| 4 | Poisson | 7.7 | 9.1 | -2.8 | 25.0 | 9.8 | 1377 |
| 4 | Seasonal baseline | 10.9 | 11.3 | 2.4 | 79.7 | 51.5 | 1377 |
| 6 | Last 4 weeks | 10.1 | 9.7 | -7.1 | 82.9 | 40.6 | 1359 |
| 6 | Negative binomial | 9.2 | 10.1 | -3.6 | 80.3 | 41.7 | 1359 |
| 6 | Poisson | 9.0 | 10.2 | -4.0 | 23.3 | 9.7 | 1359 |
| 6 | Seasonal baseline | 12.2 | 13.3 | 3.3 | 80.1 | 56.9 | 1359 |
| 8 | Last 4 weeks | 11.7 | 11.3 | -8.8 | 83.3 | 44.3 | 1341 |
| 8 | Negative binomial | 10.6 | 11.3 | -4.6 | 78.2 | 41.1 | 1341 |
| 8 | Poisson | 10.5 | 11.1 | -5.2 | 21.6 | 9.7 | 1341 |
| 8 | Seasonal baseline | 13.2 | 14.6 | 4.2 | 79.2 | 61.8 | 1341 |

## Negative binomial against the last-4-weeks baseline: WAPE gap in points, with a 95% interval

Negative is better for the model. The interval resamples 13-week blocks of origin weeks.

| h | wape_gap_points | low | high |
|---|---|---|---|
| 1 | -0.5 | -1.69 | 0.32 |
| 2 | -0.92 | -2.7 | 0.4 |
| 4 | -1.15 | -2.87 | 0.62 |
| 6 | -0.89 | -2.3 | 1.0 |
| 8 | -1.04 | -2.94 | 1.16 |

## By product line, 6 weeks ahead: median error in percent

| line | Last 4 weeks | Seasonal baseline | Poisson | Negative binomial | best | weekly_count |
|---|---|---|---|---|---|---|
| Credit reporting | 8.9 | 8.2 | 8.0 | 8.3 | Poisson | 84360 |
| Debt collection | 10.7 | 15.8 | 11.8 | 11.3 | Last 4 weeks | 4923 |
| Credit card or prepaid card | 10.1 | 13.0 | 7.6 | 7.7 | Poisson | 1784 |
| Checking or savings account | 7.2 | 12.1 | 7.6 | 7.3 | Last 4 weeks | 1300 |
| Money transfer or virtual currency | 9.7 | 15.4 | 12.6 | 12.8 | Last 4 weeks | 597 |
| Mortgage | 8.8 | 10.1 | 9.7 | 9.6 | Last 4 weeks | 469 |
| Vehicle loan or lease | 9.7 | 16.7 | 12.8 | 12.4 | Last 4 weeks | 380 |
| Student loan | 17.0 | 23.7 | 20.0 | 18.7 | Last 4 weeks | 337 |
| Personal or payday loan | 11.0 | 12.6 | 10.4 | 10.1 | Negative binomial | 248 |

## By product line, 6 weeks ahead: share of weeks inside the 80% range

| line | Last 4 weeks | Seasonal baseline | Poisson | Negative binomial |
|---|---|---|---|---|
| Credit reporting | 83 | 95 | 2 | 78 |
| Debt collection | 73 | 73 | 8 | 74 |
| Credit card or prepaid card | 81 | 76 | 21 | 78 |
| Checking or savings account | 83 | 74 | 29 | 87 |
| Money transfer or virtual currency | 78 | 74 | 26 | 73 |
| Mortgage | 87 | 84 | 27 | 84 |
| Vehicle loan or lease | 90 | 79 | 35 | 86 |
| Student loan | 85 | 80 | 22 | 85 |
| Personal or payday loan | 85 | 86 | 40 | 77 |

## The level each service level plans to, 6 weeks ahead

Pinball loss as a percent of volume (lower is better), and how often the real count came in at or under the level.

| service_level | Last 4 weeks | Last 4 weeks: weeks at or under | Seasonal baseline | Seasonal baseline: weeks at or under | Poisson | Poisson: weeks at or under | Negative binomial | Negative binomial: weeks at or under |
|---|---|---|---|---|---|---|---|---|
| 0.5 | 4.28 | 45.6 | 6.58 | 49.9 | 4.5 | 40.0 | 4.64 | 38.6 |
| 0.8 | 3.34 | 81.1 | 5.09 | 82.0 | 5.52 | 47.5 | 3.42 | 72.4 |
| 0.9 | 2.5 | 91.4 | 3.67 | 91.0 | 5.76 | 51.1 | 2.51 | 84.3 |
| 0.95 | 1.8 | 95.8 | 2.57 | 94.7 | 5.83 | 54.7 | 1.82 | 89.9 |

## One spike week: Money transfer or virtual currency, week of 2025-01-13

The count that week was 36,320. The median of the eight weeks before was 373. Forecasts made the week of the spike, negative binomial:

| guard | h | forecast | actual |
|---|---|---|---|
| off | 1 | 3,826,013,625,151,216,128 | 10271 |
| off | 6 | 2,675,581,302,493,434 | 965 |
| on | 1 | 365 | 10271 |
| on | 6 | 334 | 965 |
