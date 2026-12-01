# Run summary: my run beside the reference run

My run: November 27, 2026, on my own machine. Windows 11, 16 CPU threads, Python 3.13.13.
The reference run: the build of November 23, 2026 (main project) and November 25, 2026 (add-on), on Linux with 2 CPU cores.

| Part | Packages in my run |
|---|---|
| Main project | numpy 2.4.4, pandas 2.3.3, scipy 1.17.1, statsmodels 0.14.6, pytest 9.2.0, boto3 1.44.9 |
| Add-on | numpy 2.4.4, pandas 2.3.3, scipy 1.18.1, statsmodels 0.14.6, scikit-learn 1.8.0, lightgbm 4.7.0, mlforecast 1.1.0, pymc 6.4.0, pytensor 3.3.8, arviz 1.3.0, nutpie 0.16.11, numba 0.68.0, pytest 9.2.0 |

Tests: 20 passed (main project) and 28 passed (add-on). Every step of `run_all.py` passed. The log is `results/run_log.txt`.

## Bottom line

| Question | Answer |
|---|---|
| Does my machine give the reference numbers on the same counts? | Yes. 452,545 of 452,564 table cells were identical, and every score and every staffing number was the same |
| What were the 19 cells? | 17 stored forecasts differ by 0.1, and the 2 unguarded spike forecasts differ from the 13th digit on |
| Why? | Windows and Linux differ in the last bit of exp and log. A baseline forecast is a mean of four counts, so it can end in .25 or .75, and a value on a rounding edge falls the other way. No random draw is involved |
| Did the new spike guard (step A0) move anything? | No. The old guard and the new one give the same history in all 461 weeks of all 9 lines, on the shipped counts and on my counts |
| Why do my final numbers differ from the reference? | The counts changed. I fetched the newest 12 weeks on November 27, and the CFPB had revised them |
| How many quoted numbers moved? | Main project: 88 of 232. Add-on: 19 of 271, all from the sampler's random draws |
| Do the findings change? | No. One count changes: the baseline has the lower median error on 6 of 9 lines, not 7 |

## What the fetch changed

The add-on was not fetched again: it ran on the counts stored with it on November 25.
In the main project 132 stored rows changed, in the 12 newest weeks. All products together:

| Week of | Stored November 23 | Fetched November 27 | Change |
|---|---|---|---|
| 2026-08-31 | 146,104 | 146,056 | -48 (-0.03%) |
| 2026-09-07 | 146,947 | 146,936 | -11 (-0.01%) |
| 2026-09-14 | 156,355 | 156,418 | +63 (+0.04%) |
| 2026-09-21 | 150,934 | 150,849 | -85 (-0.06%) |
| 2026-09-28 | 152,751 | 152,473 | -278 (-0.18%) |
| 2026-10-05 | 166,094 | 164,019 | -2,075 (-1.25%) |
| 2026-10-12 | 173,518 | 173,732 | +214 (+0.12%) |
| 2026-10-19 | 181,633 | 177,382 | -4,251 (-2.34%) |
| 2026-10-26 | 180,935 | 181,229 | +294 (+0.16%) |
| 2026-11-02 | 183,591 | 184,337 | +746 (+0.41%) |
| 2026-11-09 | 153,920 | 176,490 | +22,570 (+14.66%) |
| 2026-11-16 | 103,784 | 142,743 | +38,959 (+37.54%) |

Two things to say plainly. The two newest weeks grew by 15% and 38% in four days, which is why they are not used. And older weeks are not final either: the week of October 19 fell by 2.3%, because the largest line, credit reporting, was revised down by 4,463 complaints. A count can fall as well as grow.

The back-test, the scores, the staffing study and the rehearsal were all run after that fetch, so every number below rests on the same counts.

## Main project: every quoted number

Numbers compared: 232: same 144, different 88

The two unguarded spike forecasts differ because of the math library. Every other difference comes from the counts.

### Every method by weeks ahead

| Number | Reference | Mine | |
|---|---|---|---|
| 1 weeks ahead, Last 4 weeks: 80% range held, % | 82.5 | 82.5 | same |
| 1 weeks ahead, Negative binomial: 80% range held, % | 87.8 | 87.7 | different |
| 1 weeks ahead, Poisson: 80% range held, % | 34.8 | 34.6 | different |
| 1 weeks ahead, Seasonal baseline: 80% range held, % | 81.9 | 81.9 | same |
| 2 weeks ahead, Last 4 weeks: 80% range held, % | 81.4 | 81.2 | different |
| 2 weeks ahead, Negative binomial: 80% range held, % | 86.2 | 86.1 | different |
| 2 weeks ahead, Poisson: 80% range held, % | 31 | 30.7 | different |
| 2 weeks ahead, Seasonal baseline: 80% range held, % | 79.9 | 79.8 | different |
| 4 weeks ahead, Last 4 weeks: 80% range held, % | 82.3 | 82.1 | different |
| 4 weeks ahead, Negative binomial: 80% range held, % | 82.6 | 82.5 | different |
| 4 weeks ahead, Poisson: 80% range held, % | 25.3 | 25 | different |
| 4 weeks ahead, Seasonal baseline: 80% range held, % | 79.7 | 79.7 | same |
| 6 weeks ahead, Last 4 weeks: 80% range held, % | 83 | 82.9 | different |
| 6 weeks ahead, Negative binomial: 80% range held, % | 80.4 | 80.3 | different |
| 6 weeks ahead, Poisson: 80% range held, % | 23.8 | 23.3 | different |
| 6 weeks ahead, Seasonal baseline: 80% range held, % | 80.1 | 80.1 | same |
| 8 weeks ahead, Last 4 weeks: 80% range held, % | 83.4 | 83.3 | different |
| 8 weeks ahead, Negative binomial: 80% range held, % | 78.4 | 78.2 | different |
| 8 weeks ahead, Poisson: 80% range held, % | 21.8 | 21.6 | different |
| 8 weeks ahead, Seasonal baseline: 80% range held, % | 79.3 | 79.2 | different |

### Four methods, six weeks ahead

| Number | Reference | Mine | |
|---|---|---|---|
| Last 4 weeks: 80% level held, % of weeks | 81.5 | 81.1 | different |
| Last 4 weeks: 80% range held, % of weeks | 83 | 82.9 | different |
| Last 4 weeks: bias, % | -7.1 | -7.1 | same |
| Last 4 weeks: error, % of volume | 10.1 | 10.1 | same |
| Negative binomial: 80% level held, % of weeks | 72.6 | 72.4 | different |
| Negative binomial: 80% range held, % of weeks | 80.4 | 80.3 | different |
| Negative binomial: bias, % | -3.7 | -3.6 | different |
| Negative binomial: error, % of volume | 9.2 | 9.2 | same |
| Poisson: 80% level held, % of weeks | 48 | 47.5 | different |
| Poisson: 80% range held, % of weeks | 23.8 | 23.3 | different |
| Poisson: bias, % | -4 | -4 | same |
| Poisson: error, % of volume | 9 | 9 | same |
| Seasonal baseline: 80% level held, % of weeks | 82.1 | 82 | different |
| Seasonal baseline: 80% range held, % of weeks | 80.1 | 80.1 | same |
| Seasonal baseline: bias, % | 3.2 | 3.3 | different |
| Seasonal baseline: error, % of volume | 12.2 | 12.2 | same |

### Line by line, six weeks ahead

| Number | Reference | Mine | |
|---|---|---|---|
| Checking or savings account: last 4 weeks, median error % | 7.1 | 7.2 | different |
| Checking or savings account: lowest of the four | Last 4 weeks | Last 4 weeks | same |
| Checking or savings account: negative binomial, median error % | 7.3 | 7.3 | same |
| Checking or savings account: usual week | 1,300 | 1,300 | same |
| Credit card or prepaid card: last 4 weeks, median error % | 10.1 | 10.1 | same |
| Credit card or prepaid card: lowest of the four | Poisson | Poisson | same |
| Credit card or prepaid card: negative binomial, median error % | 7.7 | 7.7 | same |
| Credit card or prepaid card: usual week | 1,784 | 1,784 | same |
| Credit reporting: last 4 weeks, median error % | 8.9 | 8.9 | same |
| Credit reporting: lowest of the four | Poisson | Poisson | same |
| Credit reporting: negative binomial, median error % | 8.3 | 8.3 | same |
| Credit reporting: usual week | 84,360 | 84,360 | same |
| Debt collection: last 4 weeks, median error % | 10.7 | 10.7 | same |
| Debt collection: lowest of the four | Last 4 weeks | Last 4 weeks | same |
| Debt collection: negative binomial, median error % | 11.4 | 11.3 | different |
| Debt collection: usual week | 4,923 | 4,923 | same |
| Lines where the last 4 weeks beat the negative binomial | 7 | 6 | different |
| Lines where the last 4 weeks is lowest of the four | 7 | 6 | different |
| Money transfer or virtual currency: last 4 weeks, median error % | 9.4 | 9.7 | different |
| Money transfer or virtual currency: lowest of the four | Last 4 weeks | Last 4 weeks | same |
| Money transfer or virtual currency: negative binomial, median error % | 12.5 | 12.8 | different |
| Money transfer or virtual currency: usual week | 597 | 597 | same |
| Mortgage: last 4 weeks, median error % | 8.7 | 8.8 | different |
| Mortgage: lowest of the four | Last 4 weeks | Last 4 weeks | same |
| Mortgage: negative binomial, median error % | 9.6 | 9.6 | same |
| Mortgage: usual week | 469 | 469 | same |
| Personal or payday loan: last 4 weeks, median error % | 9.9 | 11 | different |
| Personal or payday loan: lowest of the four | Last 4 weeks | Negative binomial | different |
| Personal or payday loan: negative binomial, median error % | 10 | 10.1 | different |
| Personal or payday loan: usual week | 248 | 248 | same |
| Student loan: last 4 weeks, median error % | 17 | 17 | same |
| Student loan: lowest of the four | Last 4 weeks | Last 4 weeks | same |
| Student loan: negative binomial, median error % | 18.7 | 18.7 | same |
| Student loan: usual week | 337 | 337 | same |
| Vehicle loan or lease: last 4 weeks, median error % | 9.7 | 9.7 | same |
| Vehicle loan or lease: lowest of the four | Last 4 weeks | Last 4 weeks | same |
| Vehicle loan or lease: negative binomial, median error % | 12.4 | 12.4 | same |
| Vehicle loan or lease: usual week | 380 | 380 | same |

### Negative binomial against the last 4 weeks

| Number | Reference | Mine | |
|---|---|---|---|
| 1 weeks ahead: gap in points | -0.49 | -0.5 | different |
| 1 weeks ahead: interval, high | 0.32 | 0.32 | same |
| 1 weeks ahead: interval, low | -1.69 | -1.69 | same |
| 1 weeks ahead: last 4 weeks, error % | 6.3 | 6.3 | same |
| 1 weeks ahead: negative binomial, error % | 5.8 | 5.8 | same |
| 2 weeks ahead: gap in points | -0.92 | -0.92 | same |
| 2 weeks ahead: interval, high | 0.4 | 0.4 | same |
| 2 weeks ahead: interval, low | -2.7 | -2.7 | same |
| 2 weeks ahead: last 4 weeks, error % | 7.5 | 7.5 | same |
| 2 weeks ahead: negative binomial, error % | 6.6 | 6.6 | same |
| 4 weeks ahead: gap in points | -1.15 | -1.15 | same |
| 4 weeks ahead: interval, high | 0.62 | 0.62 | same |
| 4 weeks ahead: interval, low | -2.88 | -2.87 | different |
| 4 weeks ahead: last 4 weeks, error % | 8.8 | 8.8 | same |
| 4 weeks ahead: negative binomial, error % | 7.7 | 7.7 | same |
| 6 weeks ahead: gap in points | -0.9 | -0.89 | different |
| 6 weeks ahead: interval, high | 0.99 | 1 | different |
| 6 weeks ahead: interval, low | -2.3 | -2.3 | same |
| 6 weeks ahead: last 4 weeks, error % | 10.1 | 10.1 | same |
| 6 weeks ahead: negative binomial, error % | 9.2 | 9.2 | same |
| 8 weeks ahead: gap in points | -1.05 | -1.04 | different |
| 8 weeks ahead: interval, high | 1.15 | 1.16 | different |
| 8 weeks ahead: interval, low | -2.94 | -2.94 | same |
| 8 weeks ahead: last 4 weeks, error % | 11.7 | 11.7 | same |
| 8 weeks ahead: negative binomial, error % | 10.7 | 10.6 | different |

### Range by line, six weeks ahead

| Number | Reference | Mine | |
|---|---|---|---|
| Checking or savings account: Last 4 weeks, 80% range held, % | 83 | 83 | same |
| Checking or savings account: Negative binomial, 80% range held, % | 87 | 87 | same |
| Checking or savings account: Poisson, 80% range held, % | 29 | 29 | same |
| Credit card or prepaid card: Last 4 weeks, 80% range held, % | 81 | 81 | same |
| Credit card or prepaid card: Negative binomial, 80% range held, % | 79 | 78 | different |
| Credit card or prepaid card: Poisson, 80% range held, % | 21 | 21 | same |
| Credit reporting: Last 4 weeks, 80% range held, % | 82 | 83 | different |
| Credit reporting: Negative binomial, 80% range held, % | 78 | 78 | same |
| Credit reporting: Poisson, 80% range held, % | 3 | 2 | different |
| Debt collection: Last 4 weeks, 80% range held, % | 73 | 73 | same |
| Debt collection: Negative binomial, 80% range held, % | 74 | 74 | same |
| Debt collection: Poisson, 80% range held, % | 9 | 8 | different |
| Money transfer or virtual currency: Last 4 weeks, 80% range held, % | 78 | 78 | same |
| Money transfer or virtual currency: Negative binomial, 80% range held, % | 73 | 73 | same |
| Money transfer or virtual currency: Poisson, 80% range held, % | 26 | 26 | same |
| Mortgage: Last 4 weeks, 80% range held, % | 87 | 87 | same |
| Mortgage: Negative binomial, 80% range held, % | 84 | 84 | same |
| Mortgage: Poisson, 80% range held, % | 28 | 27 | different |
| Personal or payday loan: Last 4 weeks, 80% range held, % | 86 | 85 | different |
| Personal or payday loan: Negative binomial, 80% range held, % | 78 | 77 | different |
| Personal or payday loan: Poisson, 80% range held, % | 40 | 40 | same |
| Student loan: Last 4 weeks, 80% range held, % | 85 | 85 | same |
| Student loan: Negative binomial, 80% range held, % | 85 | 85 | same |
| Student loan: Poisson, 80% range held, % | 23 | 22 | different |
| Vehicle loan or lease: Last 4 weeks, 80% range held, % | 90 | 90 | same |
| Vehicle loan or lease: Negative binomial, 80% range held, % | 86 | 86 | same |
| Vehicle loan or lease: Poisson, 80% range held, % | 36 | 35 | different |

### Staffing

| Number | Reference | Mine | |
|---|---|---|---|
| Baseline, the 50% level: agents a week | 427 | 427 | same |
| Baseline, the 50% level: cost a week, $ | 621,538 | 621,581 | different |
| Baseline, the 50% level: cost over perfect foresight, % | 4.2 | 4.2 | same |
| Baseline, the 50% level: minutes unhandled without the worst week, % | 1.33 | 1.32 | different |
| Baseline, the 50% level: minutes unhandled, % | 2.39 | 2.38 | different |
| Baseline, the 50% level: weeks fully handled, % | 67.5 | 66.9 | different |
| Baseline, the 50% level: weeks needing overtime, % | 77.5 | 77.5 | same |
| Baseline, the 50% level: worst week, minutes unhandled, % | 65.1 | 65.1 | same |
| Baseline, the 80% level: agents a week | 477 | 477 | same |
| Baseline, the 80% level: cost a week, $ | 672,633 | 672,472 | different |
| Baseline, the 80% level: cost over perfect foresight, % | 12.8 | 12.7 | different |
| Baseline, the 80% level: minutes unhandled without the worst week, % | 0.55 | 0.55 | same |
| Baseline, the 80% level: minutes unhandled, % | 1.54 | 1.54 | same |
| Baseline, the 80% level: weeks fully handled, % | 90.1 | 90.1 | same |
| Baseline, the 80% level: weeks needing overtime, % | 21.9 | 21.9 | same |
| Baseline, the 80% level: worst week, minutes unhandled, % | 60.5 | 60.5 | same |
| Baseline, the 90% level: agents a week | 507 | 507 | same |
| Baseline, the 90% level: cost a week, $ | 713,311 | 713,314 | different |
| Baseline, the 90% level: cost over perfect foresight, % | 19.6 | 19.6 | same |
| Baseline, the 90% level: minutes unhandled without the worst week, % | 0.43 | 0.43 | same |
| Baseline, the 90% level: minutes unhandled, % | 1.41 | 1.41 | same |
| Baseline, the 90% level: weeks fully handled, % | 94.7 | 94.7 | same |
| Baseline, the 90% level: weeks needing overtime, % | 13.2 | 13.9 | different |
| Baseline, the 90% level: worst week, minutes unhandled, % | 59.3 | 59.3 | same |
| Baseline, the 95% level: agents a week | 543 | 543 | same |
| Baseline, the 95% level: cost a week, $ | 761,169 | 761,159 | different |
| Baseline, the 95% level: cost over perfect foresight, % | 27.6 | 27.6 | same |
| Baseline, the 95% level: minutes unhandled without the worst week, % | 0.35 | 0.35 | same |
| Baseline, the 95% level: minutes unhandled, % | 1.32 | 1.32 | same |
| Baseline, the 95% level: weeks fully handled, % | 97.4 | 97.4 | same |
| Baseline, the 95% level: weeks needing overtime, % | 6.6 | 6.6 | same |
| Baseline, the 95% level: worst week, minutes unhandled, % | 58.9 | 58.9 | same |
| Cost a week if every count were known, $ | 596,541 | 596,467 | different |
| Negative binomial, the 50% level: agents a week | 405 | 405 | same |
| Negative binomial, the 50% level: cost a week, $ | 599,880 | 599,890 | different |
| Negative binomial, the 50% level: cost over perfect foresight, % | 0.6 | 0.6 | same |
| Negative binomial, the 50% level: minutes unhandled without the worst week, % | 2.4 | 2.39 | different |
| Negative binomial, the 50% level: minutes unhandled, % | 3.48 | 3.46 | different |
| Negative binomial, the 50% level: weeks fully handled, % | 45.7 | 45 | different |
| Negative binomial, the 50% level: weeks needing overtime, % | 93.4 | 93.4 | same |
| Negative binomial, the 50% level: worst week, minutes unhandled, % | 66.9 | 66.9 | same |
| Negative binomial, the 80% level: agents a week | 449 | 449 | same |
| Negative binomial, the 80% level: cost a week, $ | 638,569 | 638,437 | different |
| Negative binomial, the 80% level: cost over perfect foresight, % | 7 | 7 | same |
| Negative binomial, the 80% level: minutes unhandled without the worst week, % | 1.03 | 1.03 | same |
| Negative binomial, the 80% level: minutes unhandled, % | 2.06 | 2.06 | same |
| Negative binomial, the 80% level: weeks fully handled, % | 79.5 | 79.5 | same |
| Negative binomial, the 80% level: weeks needing overtime, % | 40.4 | 40.4 | same |
| Negative binomial, the 80% level: worst week, minutes unhandled, % | 62.9 | 62.9 | same |
| Negative binomial, the 90% level: agents a week | 474 | 474 | same |
| Negative binomial, the 90% level: cost a week, $ | 669,041 | 668,897 | different |
| Negative binomial, the 90% level: cost over perfect foresight, % | 12.2 | 12.1 | different |
| Negative binomial, the 90% level: minutes unhandled without the worst week, % | 0.71 | 0.71 | same |
| Negative binomial, the 90% level: minutes unhandled, % | 1.71 | 1.71 | same |
| Negative binomial, the 90% level: weeks fully handled, % | 88.1 | 88.1 | same |
| Negative binomial, the 90% level: weeks needing overtime, % | 25.8 | 25.8 | same |
| Negative binomial, the 90% level: worst week, minutes unhandled, % | 60.7 | 60.7 | same |
| Negative binomial, the 95% level: agents a week | 495 | 495 | same |
| Negative binomial, the 95% level: cost a week, $ | 696,855 | 696,855 | same |
| Negative binomial, the 95% level: cost over perfect foresight, % | 16.8 | 16.8 | same |
| Negative binomial, the 95% level: minutes unhandled without the worst week, % | 0.53 | 0.53 | same |
| Negative binomial, the 95% level: minutes unhandled, % | 1.51 | 1.51 | same |
| Negative binomial, the 95% level: weeks fully handled, % | 90.1 | 90.1 | same |
| Negative binomial, the 95% level: weeks needing overtime, % | 17.2 | 17.2 | same |
| Negative binomial, the 95% level: worst week, minutes unhandled, % | 59.3 | 59.3 | same |
| Weeks in the study | 151 | 151 | same |

### The back-test

| Number | Reference | Mine | |
|---|---|---|---|
| First origin week | 2023-10-30 | 2023-10-30 | same |
| Forecasts | 27,504 | 27,504 | same |
| Last origin week | 2026-10-19 | 2026-10-19 | same |
| Origin weeks | 156 | 156 | same |

### The other levels, six weeks ahead

| Number | Reference | Mine | |
|---|---|---|---|
| Last 4 weeks: 50% level held, % of weeks | 45.8 | 45.6 | different |
| Last 4 weeks: 90% level held, % of weeks | 91.5 | 91.4 | different |
| Last 4 weeks: 95% level held, % of weeks | 95.8 | 95.8 | same |
| Negative binomial: 50% level held, % of weeks | 38.6 | 38.6 | same |
| Negative binomial: 90% level held, % of weeks | 84.5 | 84.3 | different |
| Negative binomial: 95% level held, % of weeks | 89.8 | 89.9 | different |

### The rehearsal of 12 weekly runs

| Number | Reference | Mine | |
|---|---|---|---|
| 1 weeks ahead: 80% range held, % | 91.7 | 90.7 | different |
| 1 weeks ahead: error, % | 4.7 | 4.6 | different |
| 1 weeks ahead: forecasts scored | 108 | 108 | same |
| 1 weeks ahead: level held, % | 84.3 | 83.3 | different |
| 2 weeks ahead: 80% range held, % | 92.9 | 90.9 | different |
| 2 weeks ahead: error, % | 6.2 | 5.9 | different |
| 2 weeks ahead: forecasts scored | 99 | 99 | same |
| 2 weeks ahead: level held, % | 80.8 | 80.8 | same |
| 4 weeks ahead: 80% range held, % | 93.8 | 91.4 | different |
| 4 weeks ahead: error, % | 8.3 | 7.9 | different |
| 4 weeks ahead: forecasts scored | 81 | 81 | same |
| 4 weeks ahead: level held, % | 86.4 | 81.5 | different |
| 6 weeks ahead: 80% range held, % | 93.7 | 90.5 | different |
| 6 weeks ahead: error, % | 10.2 | 9.7 | different |
| 6 weeks ahead: forecasts scored | 63 | 63 | same |
| 6 weeks ahead: level held, % | 81 | 73 | different |
| 8 weeks ahead: 80% range held, % | 95.6 | 93.3 | different |
| 8 weeks ahead: error, % | 12.7 | 12.1 | different |
| 8 weeks ahead: forecasts scored | 45 | 45 | same |
| 8 weeks ahead: level held, % | 82.2 | 73.3 | different |

### The spike week

| Number | Reference | Mine | |
|---|---|---|---|
| Count in the spike week | 36,320 | 36,320 | same |
| Guard off, 1 weeks ahead: forecast | 3,826,013,625,151,488,000 | 3,826,013,625,151,216,128 | different |
| Guard off, 1 weeks ahead: real count | 10,271 | 10,271 | same |
| Guard off, 6 weeks ahead: forecast | 2,675,581,302,493,528 | 2,675,581,302,493,434 | different |
| Guard off, 6 weeks ahead: real count | 965 | 965 | same |
| Guard on, 1 weeks ahead: forecast | 365 | 365 | same |
| Guard on, 1 weeks ahead: real count | 10,271 | 10,271 | same |
| Guard on, 6 weeks ahead: forecast | 334 | 334 | same |
| Guard on, 6 weeks ahead: real count | 965 | 965 | same |
| Median of the eight weeks before | 373 | 373 | same |


## The add-on: my run beside its reference

From `units/results/compare.md`. A number counts as the same when it differs by 0.05 or less.

| Table | Numbers | Same | Moved, random draw | Moved, no random draw |
|---|---|---|---|---|
| scores_overall_h6.csv | 20 | 18 | 2 | 0 |
| scores_total_h6.csv | 16 | 16 | 0 | 0 |
| scores_by_size_h6.csv | 60 | 58 | 2 | 0 |
| scores_gap_h6.csv | 39 | 39 | 0 | 0 |
| pooling_h6.csv | 18 | 18 | 0 | 0 |
| new_unit.csv | 80 | 66 | 14 | 0 |
| seed_check_summary.csv | 22 | 21 | 1 | 0 |
| library_range_held.csv | 16 | 16 | 0 | 0 |
| All | 271 | 252 | 19 | 0 |

- The baseline and the count model for each unit alone have no random draw. Every one of their numbers is the same.
- The LightGBM model came out the same on Windows as on Linux, in every number.
- All 19 moved numbers belong to the hierarchical model, and all are how often a range held or how wide it was. The largest move is 0.64 points. The sampler drew other draws on my machine. No error, bias or gap moved.
- The sampler in my back-test: 12 fits, 0 divergences, largest R-hat 1.02, smallest effective sample 227 of 1,600.
- The seed check on my machine: the hierarchical model's gaps moved by 0.01 points at most over three seeds, and the LightGBM model's by 0.1 to 0.2 over five.

## Times on my machine

| Step | Seconds |
|---|---|
| Main back-test | 228 to 296, with the add-on running beside it |
| Add-on back-test, four methods | 568 |
| Add-on, library range | 97 |
| Add-on, units with 12 weeks of history | 430 |
| Add-on, seed check | 1,469 |

## What each step up in service level costs

Worked out from `results/staffing_by_week.csv` for the service-level decision in DECISIONS.md. The baseline's plan, six weeks ahead, over 151 weeks. The cost for each minute rescued leaves out the worst week, the spike, which no level covers.

| Step up | Extra cost a week | Weeks left short, of 151 | Weeks needing overtime | Minutes a week no longer unhandled, without the worst week | For each minute it rescues |
|---|---|---|---|---|---|
| 50% to 80% | $50,891 | 50 to 15 | 117 to 33 | 5,832 | $8.70 |
| 80% to 90% | $40,842 | 15 to 8 | 33 to 21 | 914 | $44.70 |
| 90% to 95% | $47,846 | 8 to 4 | 21 to 10 | 581 | $82.40 |

From 80% to 95% in one step: $88,688 a week more, and the weeks left short go from 15 to 4.
