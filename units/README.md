# Many units: a forecast for each of 51 units

Part of the Complaint Volume Forecast. The main project forecasts nine product lines. This part asks a different question of the same public data: **when there are many units of very different sizes, how should each one be forecast?**

A unit here is a state: the 50 states and the District of Columbia. The smallest gets about 18 complaints a week and the largest about 14,000. Wherever many sites, stores or regions each need a forecast, the problem has this shape: most units are small and noisy, a few are large, and new ones arrive with almost no history.

## Status

The numbers below are from my own run of November 27, 2026, on my own machine: Windows 11, 16 CPU threads, Python 3.13.13, on the counts stored with the add-on on November 25. It was built on November 25, 2026 with Claude as the coding assistant, on Linux with 2 CPU cores. Nothing here needs a key, an account or money. It is not in use anywhere: it is a back-test on public counts.

My run beside the build's run is in `results/compare.md`: 252 of 271 numbers are the same. The baseline, the count model for each unit alone and the LightGBM model came out the same in every number. The 19 that moved all belong to the hierarchical model, and all are how often a range held or how wide it was, by 0.64 points at most: the sampler drew other draws on my machine. No error, bias or gap moved.

My decision: the hierarchical model for every unit. The reasons are in DECISIONS.md.

## What it found

Six weeks ahead, 51 units, 156 weeks, 31,824 forecasts.

1. **No method beat the four-week mean on error by a margin that holds up.** The hierarchical model's error was 10.7% of volume against 10.7%, and the LightGBM model's 10.6%. Both gaps have intervals that span zero.
2. **What the two models that learn across units removed is the bias.** The four-week mean ran 7.1% low, because volume kept growing: its total was too low in 132 of 156 weeks. The hierarchical model ran 0.4% low and the LightGBM model 0.4% high.
3. **Fitting each unit alone was the worst of the four.** Error 12.6%, better than the baseline on 6 of 51 units, and its 80% range held 74.0% of the time. Seven numbers from one unit's own weeks is too much to ask of a small unit.
4. **On the small units the hierarchical model was better on 15 of 17, and the LightGBM model on 1 of 17.** The hierarchical model's gap there is -0.70 points with an interval from -1.47 to +0.05. It reaches zero, so it is not proven. The LightGBM model's gap is +1.80 points (+0.49 to +3.22): worse, and that one holds up.
5. **The ranges.** An 80% range held 87.5% of the time for the baseline, 85.9% for the hierarchical model with a narrower range, 76.9% for the LightGBM model and 74.0% for each unit alone.
6. **A unit with 12 weeks of history can be forecast with a range that holds.** With the hierarchical model its error matched the four-week mean's (10.1% against 10.2%) without the bias (-0.6% against -7.2%), and its range was a quarter narrower and held 83.3%. On the three small units neither range held as promised: 73.3% and 75.4%.
7. **The library's own range failed in a way an average hides.** Between refits mlforecast gave every unit the same plus-or-minus. It held 95.5% of the time on small units and 38.8% on large ones.
8. **The results do not hang on one draw.** Refitted from other seeds through the whole back-test, the hierarchical model's gaps to the baseline moved by 0.01 points at most over three seeds, and the LightGBM model's by 0.1 to 0.2 points over five.

**Four methods, all units**

| Method | Error, % of volume | Median unit error | Bias | 80% range held | Width of the range |
|---|---|---|---|---|---|
| Last 4 weeks (baseline) | 10.7% | 12.9% | -7.1% | 87.5% | 53.1% |
| Count model for each unit alone | 12.6% | 15.6% | -5.7% | 74.0% | 48.6% |
| One LightGBM model for all units | 10.6% | 13.3% | +0.4% | 76.9% | 45.9% |
| Hierarchical count model | 10.7% | 12.6% | -0.4% | 85.9% | 50.8% |

Error is the sum of the misses as a percent of the volume. The median unit error treats every unit alike. Bias is the forecast minus the real count, as a percent of volume. The range is the 80% range: it should hold the real count about 80 times in 100. Its width is the median width as a percent of the real count.

**The weekly total across units**

Each method's unit forecasts added up, against the real total.

| Method | Error of the total | Bias | Weeks forecast too low, of 156 |
|---|---|---|---|
| Last 4 weeks (baseline) | 9.2% | -7.1% | 132 |
| Count model for each unit alone | 10.5% | -5.7% | 110 |
| One LightGBM model for all units | 8.9% | +0.4% | 86 |
| Hierarchical count model | 7.8% | -0.4% | 87 |

**By unit size**

Thirds of the units by their usual week: 17 small units (the middle one has a usual week of about 86 complaints), 17 medium (about 640) and 17 large (about 3,100).

| Method | Small: error | Small: range held | Medium: error | Medium: range held | Large: error | Large: range held |
|---|---|---|---|---|---|---|
| Last 4 weeks (baseline) | 19.1% | 88.4% | 13.0% | 88.2% | 10.1% | 86.1% |
| Count model for each unit alone | 20.2% | 79.9% | 15.2% | 74.5% | 12.0% | 67.7% |
| One LightGBM model for all units | 20.9% | 80.2% | 13.1% | 77.7% | 9.9% | 72.9% |
| Hierarchical count model | 18.4% | 86.5% | 12.4% | 87.7% | 10.3% | 83.6% |

**Against the baseline**

The gap is the method's error minus the baseline's, in points of volume. Below zero is better. The interval is a 95% interval from resampling 13-week blocks of weeks.

| Method | All units: gap (95% interval) | Units better | Small units: gap (95% interval) | Units better | Weekly total: gap (95% interval) |
|---|---|---|---|---|---|
| Count model for each unit alone | +1.93 (-0.11 to +4.51) | 6 of 51 | +1.13 (+0.03 to +1.93) | 5 of 17 | +1.35 (-1.09 to +4.46) |
| One LightGBM model for all units | -0.10 (-1.93 to +1.67) | 12 of 51 | +1.80 (+0.49 to +3.22) | 1 of 17 | -0.28 (-2.59 to +1.88) |
| Hierarchical count model | +0.06 (-1.73 to +1.78) | 34 of 51 | -0.70 (-1.47 to +0.05) | 15 of 17 | -1.39 (-3.59 to +0.85) |

**The seed check**

The LightGBM model and the hierarchical model are trained with random draws, so each was run again through the whole back-test from other seeds. Lowest to highest:

| Method | Seeds | Gap, all units | Gap, small units | Gap, weekly total | Bias | 80% range held |
|---|---|---|---|---|---|---|
| One LightGBM model for all units | 5 | -0.22 to -0.10 | +1.76 to +1.95 | -0.38 to -0.26 | +0.3% to +0.4% | 76.5% to 77.1% |
| Hierarchical count model | 3 | +0.06 to +0.06 | -0.70 to -0.69 | -1.40 to -1.39 | -0.4% to -0.4% | 85.7% to 85.9% |

**What pooling did to the unit slopes**

The slope is how strongly a unit's next count follows its own recent level, at the last refit.

| Units | Spread of the slopes, each unit alone | Spread, pooled | Lowest to highest, alone | Lowest to highest, pooled |
|---|---|---|---|---|
| all units | 0.043 | 0.017 | 0.765 to 1.005 | 0.906 to 0.986 |
| small units | 0.059 | 0.013 | 0.765 to 1.003 | 0.906 to 0.963 |
| large units | 0.022 | 0.014 | 0.912 to 0.981 | 0.922 to 0.968 |

**Units with 12 weeks of history**

Nine units, three of each size, were treated as new at every refit: NM, OR, VT, DC, NV, TN, GA, PA and TX. With a six-week lead that leaves three finished weeks to learn from. A count model for the unit alone has seven coefficients and cannot be fitted on that.

| Units | Method | Error | Median unit error | Bias | 80% range held | Width of the range |
|---|---|---|---|---|---|---|
| all nine | Last 4 weeks, range pooled from the other units | 10.2% | 11.6% | -7.2% | 88.3% | 64.1% |
| all nine | Hierarchical model, 12 weeks of the unit | 10.1% | 11.8% | -0.6% | 83.3% | 49.3% |
| all nine | For reference, full history: Last 4 weeks (baseline) | 10.2% | 11.6% | -7.2% | 88.0% | 49.8% |
| all nine | For reference, full history: Hierarchical count model (PyMC) | 10.2% | 11.2% | -2.5% | 85.3% | 48.2% |
| small | Last 4 weeks, range pooled from the other units | 16.5% | 17.2% | -6.2% | 73.3% | 65.1% |
| small | Hierarchical model, 12 weeks of the unit | 17.2% | 17.2% | +5.4% | 75.4% | 65.3% |
| small | For reference, full history: Last 4 weeks (baseline) | 16.5% | 17.2% | -6.2% | 85.0% | 76.6% |
| small | For reference, full history: Hierarchical count model (PyMC) | 15.3% | 16.3% | -0.1% | 84.2% | 66.7% |
| medium | Last 4 weeks, range pooled from the other units | 10.9% | 11.6% | -6.0% | 94.0% | 64.5% |
| medium | Hierarchical model, 12 weeks of the unit | 11.8% | 11.8% | +5.1% | 88.5% | 49.2% |
| medium | For reference, full history: Last 4 weeks (baseline) | 10.9% | 11.6% | -6.0% | 91.2% | 49.5% |
| medium | For reference, full history: Hierarchical count model (PyMC) | 10.4% | 11.2% | +1.2% | 91.0% | 48.9% |
| large | Last 4 weeks, range pooled from the other units | 10.0% | 10.0% | -7.3% | 97.6% | 63.4% |
| large | Hierarchical model, 12 weeks of the unit | 9.8% | 10.2% | -1.4% | 85.9% | 41.5% |
| large | For reference, full history: Last 4 weeks (baseline) | 10.0% | 10.0% | -7.3% | 87.6% | 33.7% |
| large | For reference, full history: Hierarchical count model (PyMC) | 10.1% | 9.5% | -2.9% | 80.6% | 35.3% |

**The library's own range**

mlforecast's built-in 80% range on the same weeks, beside the range this add-on builds. How often each held:

| Units | Library's range, refit weeks | Library's range, weeks between | Library's range, all weeks | The add-on's range |
|---|---|---|---|---|
| small | 65.2% | 95.5% | 93.2% | 80.2% |
| medium | 66.2% | 77.5% | 76.6% | 77.7% |
| large | 59.8% | 38.8% | 40.4% | 72.9% |
| all units | 63.7% | 70.6% | 70.1% | 76.9% |

The plus-or-minus of the library's range at the first refit week and one week later, in complaints:

| Unit | Forecast at the refit | Plus or minus | Forecast a week later | Plus or minus |
|---|---|---|---|---|
| VT | 9 | 4.6 | 8 | 68.5 |
| WY | 11 | 3.7 | 11 | 68.5 |
| SD | 7 | 5.8 | 8 | 68.5 |
| AR | 117 | 28.5 | 118 | 68.5 |
| WI | 182 | 40.2 | 176 | 68.5 |
| CT | 177 | 40.6 | 176 | 68.5 |
| CA | 2,804 | 351.4 | 2,919 | 68.5 |
| TX | 3,390 | 259.9 | 3,396 | 68.5 |
| FL | 3,787 | 359.3 | 3,839 | 68.5 |

**The sampler**

The hierarchical model is fitted 12 times in the back-test, each with four chains of 400 kept draws. Over those fits: 0 divergences, a largest R-hat of 1.020 over every parameter, and a smallest effective sample size of 227 out of 1,600 draws. In the new-unit test: 0 divergences, 1.030 and 150. In the two other seeds of the seed check: 0 divergences, 1.03 and 139. R-hat compares the chains with each other, and near 1.00 they agree. For a forecast this is enough, and the seed check shows it. For reporting a parameter itself the chains should be longer.

## How it works

| Step | File | What it gives |
|---|---|---|
| 0 | `00_fetch_states.py` | Weekly counts for every state from January 2018, one request a week. Stored in `data/`, so this step is only for newer weeks |
| 1 | `01_backtest.py` | Four methods on the same 156 weeks, six weeks ahead: 31,824 forecasts |
| 2 | `02_score.py` | Error, bias, how often each range held, the weekly total, the split by size, the gaps with intervals, and the pooling table |
| 3 | `03_seed_check.py` | The LightGBM model from five seeds and the hierarchical model from three, each a full back-test |
| 4 | `04_new_unit.py` | Nine units treated as new, with 12 weeks of history |
| 5 | `05_library_range.py` | mlforecast's built-in range, unit by unit, beside the add-on's |
| 6 | `06_compare.py` | My run beside the reference run in `reference/`, number by number |
| | `methods.py` | The four methods |
| | `runner.py`, `unitlib.py` | The back-test loop. The data, the features, the spike guard and the scores |
| | `tests/test_units.py` | 28 offline checks, run by `.github/workflows/units.yml` on every change to `units/`. They are collected only where the add-on's packages are installed, so the main project's test count stays what it was |
| | `DECISIONS.md` | The open decision, the built-in choices and four lessons |

## The four methods

**Last 4 weeks (the baseline).** The unit's mean of its last four weeks. Its range comes from the unit's own past misses over the training weeks.

**A count model for each unit alone (statistical, no pooling).** A negative binomial regression for each unit on its own level, its trend, the year-ago move and three holiday weeks. That is seven numbers for each of 51 units, and nothing is shared.

**One LightGBM model for all units (machine learning, built with mlforecast).** One gradient-boosted tree model learns from all units at once, from lags, rolling means and the calendar. It learns week-to-week changes of the log count, each unit's changes scaled by its own spread, and it forecasts one week at a time, six times. Its range comes from its own last 52 known misses on that unit.

**A hierarchical count model (statistical, Bayesian, in PyMC).** One negative binomial model for all units. Every unit has its own level, its own slope and its own spread, and each of those is drawn from a distribution the units share. A unit with little or noisy history is pulled towards the others. A unit with a long, steady history keeps its own numbers. That is partial pooling. Trend, the year-ago move and the holiday weeks are shared by all units. It is fitted by sampling, with four chains, and it forecasts from the draws, so its range comes with it.

All four forecast week t + 6 from weeks up to t. The models are refitted every 13 weeks on the 156 weeks before. They learn from history with one-off spikes taken out, and every method is scored on the real counts.

## Run it

In PowerShell, from the repository's root. The add-on has its own packages, so it has its own environment inside `units/`, and the main project's `.venv` stays as it is. `units/.gitignore` keeps that environment out of git. Python 3.12 or 3.13.

```powershell
python -m venv units\.venv
units\.venv\Scripts\Activate.ps1
pip install -r units/requirements.txt
python -m pytest units/tests -q
python units/01_backtest.py
python units/02_score.py
python units/05_library_range.py
python units/04_new_unit.py
python units/03_seed_check.py
python units/06_compare.py
```

| Command | On the build's machine, 2 cores | Writes |
|---|---|---|
| `pytest` | 10 seconds, 28 passed | |
| `01_backtest.py` | about 8 minutes | `results/forecasts.csv`, `backtest_info.json`, the unit slopes of the last refit |
| `02_score.py` | a second | `results/scores.md` and its tables as CSV |
| `05_library_range.py` | 50 seconds | `results/library_range.md` |
| `04_new_unit.py` | about 7 minutes | `results/new_unit.md` |
| `03_seed_check.py` | about 15 minutes | `results/seed_check.md`. `--quick` runs two seeds for each model |
| `06_compare.py` | a second | `results/compare.md` |

- PyMC prints a warning that g++ is not available on a machine with no C compiler. That is expected. The sampler used here, nutpie, compiles the model another way. If nutpie fails on a machine, `"sampler": "pymc"` in `settings.json` switches to PyMC's own sampler, which is slower.
- `python units/01_backtest.py --methods last_4_weeks per_unit_glm mlforecast` runs the three quick methods in under a minute.
- `python units/00_fetch_states.py --weeks 6` adds the newest weeks to the stored counts. After a fetch every number moves a little, because the CFPB keeps publishing.

## Reading the result on another machine

`06_compare.py` sets every number of a run beside the reference run.

- The baseline and the count model for each unit alone have no random draw. Their numbers should be the same anywhere, given the same data and versions.
- The LightGBM model and the hierarchical model are trained with random draws. The same seed can give other draws on another machine, so their numbers may move a little. The seed check shows how much a new draw moves them: between seeds the hierarchical model's gaps moved by 0.01 points at most and the LightGBM model's by 0.1 to 0.2. A number that moves by more than that is worth a look.
- The sampler's checks to look at after every run are in `backtest_info.json` and at the foot of `new_unit.md`: divergences, the largest R-hat and the smallest effective sample size.

## Limits

- States are not sites and complaints are not enrollment. This is the shape of the problem, on public counts.
- No method clearly beat the four-week mean on error. The gains are in the bias, in the small units and in new units.
- One lead time, six weeks. Nothing here speaks for one or two weeks ahead.
- 51 units. The small group is 17 units, so its numbers rest on few units.
- The interval on a gap comes from 12 blocks of 13 weeks. It is rough.
- Trend, the year-ago move and the holiday weeks are shared by all units. A unit with its own calendar is not served.
- Nothing outside a unit's own counts and the calendar goes in: no population, no events.
- In the new-unit test the spike guard still sees a new unit's earlier weeks. The models do not.
- The largest R-hat was 1.03 and the smallest effective sample size 139, over all 48 fits. That is enough for a forecast, and too little for quoting a parameter to three digits.
- It is not in use and no schedule runs it. The main project's weekly run does not include it.
- An independent project on public data, presented on its own, and never described as work done for an employer.

## Data

Weekly counts by state from the CFPB's public Consumer Complaint Database, read through its public search API with one request a week. Only counts are read: no complaint text and no personal data. The stored file has 464 weeks from January 1, 2018. The newest three are held back because they are not complete yet, which leaves 461 weeks and 17.9 million complaints in the 51 units. Twelve codes that are not states or the District (territories and military mail) are left out: 81,398 complaints, 0.4%.
