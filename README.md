# Complaint Volume Forecast

Time series forecasting of weekly consumer complaint volume by product line, each forecast with a range, a staffing plan built from it, and a weekly run that scores every forecast once the real count is in.

**Result, November 27, 2026:** six weeks ahead a count model's error was 9.2% of volume against 10.1% for a four-week mean, and the interval on that gap spans zero, so the simple method plans the staff.

**My decision:** plan staff to the 80% service level. Why, in [DECISIONS.md](DECISIONS.md).

![The largest line's weekly complaints and the newest forecast with its range](results/forecast.png)

**Live page:** [complaint-volume-forecast.streamlit.app](https://complaint-volume-forecast.streamlit.app/) shows this week's forecast, how the logged forecasts scored, and the staff planned from it. It is free hosting that sleeps when idle and can take about a minute to wake.

The data is the CFPB's public Consumer Complaint Database (CC0): 18.5 million complaints received from January 2018 to mid-November 2026, read as weekly counts for nine product lines. Only counts are read. No complaint text and no personal data.

**Size.** 461 weeks for each of 9 product lines, and 27,504 back-test forecasts scored against the real counts. One full pass of the main part ran in 309 seconds on my laptop. The many-units add-on covers 51 units, the states, and ran in 2,587 seconds, most of it the hierarchical model refitted over three seeds.

## Status

Every number on this page is from my own run of November 27, 2026, on my own machine: Windows 11, Python 3.13.13, with the counts as I fetched them that day. The project was built on November 23, 2026 with Claude as the coding assistant, and `results/RUN_SUMMARY.md` sets my run beside that build, number by number. On the build's counts my machine gave the build's scores and staffing numbers exactly. The picture at the top and the live page were added on December 1, 2026. They read the files the weekly run keeps and add no number. My final numbers differ a little because the CFPB had revised the newest 12 weeks. `python run_all.py` runs every step in order and keeps a log in `results/run_log.txt`.

## What it found

| Question | Answer |
|---|---|
| Does a count model beat a simple baseline? | Not by a margin that holds up. Six weeks ahead, the negative binomial model's error is 9.2% of volume against 10.1% for the mean of the last four weeks. The gap is 0.9 points with an interval of -2.3 to +1.0. By median error the baseline is best on 6 of 9 lines |
| Can the ranges be trusted? | It depends on the method. For a range promised to hold 80% of weeks: Poisson held 23%, the negative binomial 80%, and the baseline with a range from its own past errors 83% |
| Which method plans staff? | The baseline with its past-error range. Its 80% level held in 81.1% of weeks. The negative binomial's 80% level held in 72.4%, because volume keeps growing and the model runs low |
| What does a service level cost? | Planning to the 80% level: 12.7% more than if every count were known, with 90% of weeks fully handled. The 95% level: 27.6% more, 97% of weeks |
| What does no service level cover? | A spike. In the week of January 13, 2025 one line received 36,320 complaints against a usual 373. Every plan left about 60% of that week's minutes unhandled |
| What breaks a count model? | The same spike. Unguarded, the model's next forecast was 3.8 quintillion complaints. Two guards fix it: spikes are taken out of the model's history, and its inputs are held inside the range it was fitted on |
| Is the newest data usable? | No. The CFPB publishes a complaint up to 15 days after it is received, so the two newest weeks are far from complete: between November 23 and November 27, 2026 they grew by 15% and 38%. The forecast starts from the last week that is at least three weeks old |
| Is an older week final? | No. In the same four days a week that was five weeks old fell by 2.3%, because the largest line was revised down by 4,463 complaints. A count can fall as well as grow |
| Does a range from its own past errors rescue the model? | No. It fixed the model's centre and not its upper side: the 80% level held 78.7% of weeks, against 82.2% for the baseline on the same forecasts. See DECISIONS.md |

## How it is built

| Step | File | What it does |
|---|---|---|
| 0 | `00_fetch_counts.py` | One small request a week to the CFPB's public API: counts by product. The counts are stored in `data/weekly_raw.csv` |
| 1 | `forecast.py` | Four methods for one line and one week ahead: the mean of the last four weeks, a seasonal baseline, a Poisson model and a negative binomial model, each with a range |
| 2 | `02_backtest.py` | Stands at each of 156 past weeks and forecasts 1, 2, 4, 6 and 8 weeks ahead with every method: 27,504 forecasts, each using only earlier weeks |
| 3 | `03_score.py` | Error, bias, how often each range held, an interval on the gap between model and baseline, and the spike study |
| 4 | `staffing.py`, `04_staffing.py` | A staffing plan as an optimization, and what each service level would have cost and left unhandled over 151 weeks |
| 5 | `05_weekly_run.py` | The weekly run: fetch, score, forecast, plan. It keeps a log of every forecast and fills in the real count later |
| 6 | `06_nb_range_from_past_errors.py` | My own change, measured: a range for the negative binomial model from its own past errors, beside the two ranges above |
| 7 | `07_readme_chart.py` | The picture at the top of this page, redrawn by the weekly run every Monday |
| | `page/app.py` | A one-page view of the files the weekly run keeps. It fits no model |
| | `run_all.py` | Every scripted step in order, with times, into `results/run_log.txt` |
| | `.github/workflows/weekly.yml` | The weekly run on a schedule, every Monday |
| | `aws/run_once_on_ec2.py` | The weekly run once on a small EC2 instance that terminates itself |

## Run it

```
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
python 02_backtest.py
python 03_score.py
python 04_staffing.py
python 05_weekly_run.py --replay 12
python 05_weekly_run.py
python 06_nb_range_from_past_errors.py
python 07_readme_chart.py
```

The live page, on your own machine:

```
pip install -r page/requirements.txt
streamlit run page/app.py
```

Or all of it at once, after both environments are set up: `python run_all.py`, then `python run_all.py --after-decision`.

The counts are in the repository, so nothing needs downloading to start. The 26 tests take seconds and use made-up counts. The back-test takes about five minutes on my machine. `python 00_fetch_counts.py` fetches every week again: about 460 small requests.

## The methods

- **Last 4 weeks.** The mean of the last four trusted weeks. Its range is the spread of the same rule's past errors over the last three years.
- **Seasonal baseline.** The same level, moved by what the same week did a year ago.
- **Poisson.** A regression on the log of the level, the 13-week trend, the year-ago move and three holiday weeks. Its range assumes the spread equals the mean.
- **Negative binomial.** The same regression with the extra spread measured from the data.

The count models are fitted separately for each line and each number of weeks ahead, on three years of history.

## The staffing step

Before the week, an optimizer chooses whole agents for three teams and a pool of generalists, at the lowest cost that covers the handling minutes at the chosen service level. Generalists can take any line, cost more and work at 80% of a specialist's speed. Once the real counts are in, a second optimization uses those agents and overtime up to 10% to leave as few minutes unhandled as possible.

Handling minutes, costs, teams and productive minutes are assumptions in `settings.json`. They are not data. The volume is every complaint the CFPB received, as if one team handled them all, so the head counts show the method and are not a real operation's numbers.

| Plan to | Agents a week | Cost over perfect foresight | Weeks fully handled | Weeks needing overtime |
|---|---|---|---|---|
| The 50% level | 427 | 4.2% | 66.9% | 77.5% |
| The 80% level | 477 | 12.7% | 90.1% | 21.9% |
| The 90% level | 507 | 19.6% | 94.7% | 13.9% |
| The 95% level | 543 | 27.6% | 97.4% | 6.6% |

Planned six weeks ahead with the baseline's range, over 151 weeks.

I plan to the 80% level. The step from 50% to 80% cuts the weeks left short from 50 to 15. Each step above 80% costs $44.70 and then $82.40 for every minute it keeps from going unhandled, against $0.78 for a staffed minute, and no level covers the spike week. The reasons are in DECISIONS.md.

## The weekly run

Each run fetches the last 12 weeks again, stores a snapshot of how they look that day, fills in the real count for every logged forecast whose week is now at least three weeks old, forecasts from the last trusted week, and writes `results/latest.md` with the plan for the week six weeks on.

My first real run was on November 27, 2026. It logged 180 forecasts and scored none, because none was old enough, and it planned 840 agents for the week of December 7. The build had made one run on November 23 from the same last trusted week, so my run replaced its 180 logged forecasts. The first snapshot in `data/snapshots.csv` is the build's, and the second is mine.

On November 28, 2026 the same job ran on GitHub, started by hand, and committed the counts, the snapshot, the forecast log and the latest page. The same day it ran once on a small EC2 instance, which printed the week's report and ended itself. That run changes nothing in the repository.

The first run on the Monday schedule, due November 30, 2026, started about 14 hours late and committed at 04:39 UTC on December 1. It scored the first logged forecasts: the one-week-ahead forecasts made from the week of October 26, nine for each method. For the four-week mean the error was 6.0% of volume, all 9 ranges held, and the 80% level held in 8 of 9.

`python 05_weekly_run.py --replay 12` rehearses the last 12 runs on stored counts to show the scoring working: 63 forecasts six weeks ahead, 9.7% error, and the 80% level holding 73.0% of the time. That is a rehearsal, not a record: it sees today's version of the old weeks.

## Limits

- The count model did not clearly beat the baseline. That is the finding, not a failure to hide.
- The largest line, credit reporting, grew from 1,816 complaints a week to 168,484. Every method runs low while volume grows.
- Total error is dominated by that one line, so results are also shown line by line.
- The spike guard takes a one-off spike out of the model's history. It cannot forecast a spike, and nothing here does.
- Three weeks is not a final count. Between November 23 and November 27, 2026 weeks five to twelve weeks old were revised, one of them down by 2.3%. The snapshots will measure this after a few scheduled runs.
- The rehearsal's 80% level held 73.0% of the time six weeks ahead, on 63 forecasts. That is under its promise, on few forecasts.
- Staffing inputs are assumptions. The plan covers each line at its own level, which is not the same as a level for the whole operation.
- The weekly job runs on GitHub every Monday. Its first scheduled run started about 14 hours late, and GitHub can delay a scheduled run when it is busy. So far it has scored 9 forecasts a method, all one week ahead: too few to judge the method by. It has run once on EC2, on November 28, 2026, on an instance that ended itself.
- An independent project on public data.

## What I learned

- A simple method can win, and saying so is the result. The model's error was lower by 0.9 points, and the interval on that gap spans zero.
- A range has to be counted, not assumed. Poisson promised 80% and held 23%.
- The side of the range matters. The model's two-sided range held 80%, and its upper level, the side staffing uses, held 72%.
- My own change failed its prediction. A range from past errors fixed the model's centre and not its upper side, so I did not adopt it.
- Public counts keep moving, up and down, for weeks. A forecast of them has to say which day's counts it used.
- The same code gave the same scores on Windows and Linux. Seventeen stored forecasts of 27,504 differ by 0.1, where a value sat on a rounding edge.

## The many-units add-on

`units/` asks a different question of the same public data: with 51 units of very different sizes, the states, how should each one be forecast? It sets four methods side by side in one back-test, among them a hierarchical Bayesian count model in PyMC and one LightGBM model across units built with mlforecast. It has its own packages, its own environment and its own tests. Start at [units/README.md](units/README.md).
