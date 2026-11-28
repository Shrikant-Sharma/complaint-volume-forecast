# Decisions

Decided on November 27, 2026, with my own run. The numbers are from that run.

## Decided

### 1. The service level the staffing step plans to

Where it is set: `service_level` in `settings.json`. It was 0.80 as a placeholder. It is 0.80 now by decision. The choices the forecasts carry are 0.50, 0.75, 0.80, 0.90 and 0.95.

What the results say, planning six weeks ahead over 151 weeks (`results/staffing.md`):

| Plan to | Cost a week | Over perfect foresight | Weeks fully handled | Minutes unhandled | Without the worst week |
|---|---|---|---|---|---|
| 50% | $621,581 | 4.2% | 66.9% | 2.38% | 1.32% |
| 80% | $672,472 | 12.7% | 90.1% | 1.54% | 0.55% |
| 90% | $713,314 | 19.6% | 94.7% | 1.41% | 0.43% |
| 95% | $761,159 | 27.6% | 97.4% | 1.32% | 0.35% |

Questions to answer in writing:

- What does an unhandled complaint cost? A late reply has a deadline behind it. Put a number or a rule on it, even a rough one.
- Going from 80% to 95% costs about $88,700 a week more and handles 7 more weeks in 100. Is that worth it?
- No level covers the spike week. Does that change the level, or does it call for a different plan for spikes?
- The level is applied to each line on its own. Should the big line and the small lines share one level?

Then change `settings.json`, run `python 04_staffing.py` and `python 05_weekly_run.py --offline`, and write below: where it started, the options, the choice, the reason, and the result.

**My decision: plan to the 80% level.**

Where it started. The level was a placeholder at 80%. I asked the chat I ran this project in for its recommendation, said "you pick", and kept the pick. The reasons below are the ones I accept.

The options. Four levels, priced over 151 weeks. I looked at what each step up costs for every minute it keeps from going unhandled, leaving out the worst week:

| Step up | Extra cost a week | Weeks left short, of 151 | Weeks needing overtime | For each minute it rescues |
|---|---|---|---|---|
| 50% to 80% | $50,891 | 50 to 15 | 117 to 33 | $8.70 |
| 80% to 90% | $40,842 | 15 to 8 | 33 to 21 | $44.70 |
| 90% to 95% | $47,846 | 8 to 4 | 21 to 10 | $82.40 |

In the assumptions a staffed minute costs $0.78 and an overtime minute $1.17.

The choice and the reason.

- What an unhandled complaint costs. My rule: a week's slip is late work, not a missed deadline. The CFPB gives a company 15 calendar days for its response, and up to 60 for a final one ([the CFPB's page on the company's role](https://consumerfinance.gov/compliance/consumer-complaint-program/company-process)). So I will pay about $9 to keep a minute from slipping a week, which is about $52 for a credit reporting complaint. I will not pay $45 or $82 a minute. The study does not carry unhandled work into the next week, so this rule is my judgment and not a result.
- Is 80% to 95% worth it? No. It costs about $88,700 a week more to take the weeks left short from 15 to 4.
- The spike. It does not change the level. Under every level 58.9% to 65.1% of that week's minutes went unhandled. Five of the 15 short weeks at 80% are the spike week and the four weeks after it. A spike needs its own plan: a surge pool or a queue rule, which this project does not build.
- One level for every line. Kept. A higher level for the small lines only would be cheap and is the next thing I would test.

The result. Cost 12.7% over perfect foresight, 90.1% of weeks fully handled, 1.54% of minutes unhandled and 0.55% without the worst week. The baseline's 80% level held in 81.1% of back-test weeks, so the level means what it says. The weekly run of November 27, 2026 planned 840 agents for the week of December 7 at this level.

### 2. One change of your own

**My change: a range for the negative binomial model from its own past errors.** The code is `06_nb_range_from_past_errors.py`, and the tables are in `results/own_change.md`.

Where it started. The baseline plans the staff because its 80% level held and the model's did not. But the two ranges are not built the same way: the baseline's comes from its own past errors, the model's from its count distribution. So I gave the model the baseline's kind of range and scored all three on the same forecasts: the 846 six-week forecasts that have 52 known misses behind them.

What I expected. The pick and the prediction were the chat's, at my word, written before it ran: the model's 80% level would hold 79% to 84% of weeks, and its loss at that level would come out a little under the baseline's.

The result. Both halves of the prediction were wrong.

| Range, six weeks ahead | 50% level held | 80% level held | 80% range held | Pinball loss at 80%, % of volume |
|---|---|---|---|---|
| Last 4 weeks, range from its past errors | 47.4% | 82.2% | 82.3% | 3.41 |
| Negative binomial, its own count distribution | 40.7% | 76.5% | 82.6% | 3.11 |
| Negative binomial, range from its past errors | 53.2% | 78.7% | 72.8% | 3.60 |

What it means. Past errors fixed the model's centre: its 50% level went from 40.7% to 53.2%. They did not fix its upper side: 78.7% is still under 80%, the two-sided range fell to 72.8%, and the loss got worse. Fifty-two recent misses are too few to say how far a growing line can jump. So the change is not adopted, and the built-in choice stands: the baseline plans the staff. One thing to say with care: on these later weeks the model's own range has the lowest loss, 3.11 against 3.41, while its level holds less often than promised.

## Built in

| Decision | Options | Choice | Why | Cost |
|---|---|---|---|---|
| Which method plans staff | The count model, or the baseline | The baseline, with a range from its own past errors | Its levels held as promised (81.1% at the 80% level against 72.4%), and the model's gain in error has an interval that spans zero | The simpler method wins, which has to be said plainly |
| Which weeks to trust | Every week, or only older ones | Only weeks at least three weeks old | The two newest weeks are far from complete, and a model fed them would forecast a collapse | Every forecast starts three weeks back |
| The range for a count model | Poisson, or negative binomial | Both are shown. Poisson's range held 24% of weeks for a promise of 80% | Complaint counts vary far more than a Poisson allows | None |
| A spike in the history | Leave it, or take it out | Taken out of the count models' history, using only earlier weeks to spot it | One spike week sent the next forecast to 3.8 quintillion | A real, lasting jump is doubted for four weeks before it is accepted. On November 27, 2026 the guard was replaced by the add-on's version (`units/unitlib.py`), which keeps a new level once it is accepted and never calls a count under 30 a spike. On my counts the old guard and the new one give the same history in all 461 weeks of all nine lines, so no number moved |
| Inputs outside what the model has seen | Extrapolate, or hold at the edge | Held at the edge of the fitted range | A log-linear model is not to be trusted outside it | It will lag a true break |
| Baselines and spikes | Clean them too, or leave them | Left on raw counts | A baseline should be what anyone would do without a model | The baseline repeats a spike for four weeks |
| How to compare methods | One total, or several views | Total error, median error by line, and an interval on the gap from 13-week blocks | One line is 89% of volume and would decide everything | A longer table |
| One model, or one for each line and lead time | Shared, or separate | Separate | The lines differ by more than 500 times in size and behave differently | 45 small models |
| Staff as whole people | Fractions, or whole agents | Whole agents, with generalists and capped overtime | A plan in fractions cannot be staffed | An integer program, though a small one |
| What the weekly run keeps | The latest forecast, or all of them | Every forecast, with the real count filled in later, and a snapshot of the newest weeks | A forecast that is never scored cannot be trusted, and snapshots measure how late the data is | Three small files that grow |
