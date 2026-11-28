# Many units: decisions

One decision was open and I made it on November 27, 2026, with my own run. Twelve choices are built in, each with what it costs. Four lessons came out of the build. My one change of my own is in the main project's DECISIONS.md.

## The decision: which method goes into use, and for which units

**Where it stands.** Four methods forecast every unit six weeks ahead. The numbers are in README.md and in results/scores.md.

| Option | What it gains | What it costs |
|---|---|---|
| A. The last four weeks for every unit | Nothing to fit, anyone can check it by hand, and its range held | It ran 7.1% low in total, its range is the widest, and a new unit has no range of its own |
| B. The hierarchical model for every unit | The same error as A, almost no bias, a narrower range that held, and a range for a unit with 12 weeks of history | A sampler, about 40 seconds a fit on two cores, checks to read after every fit, and a model that takes longer to explain |
| C. By size: the hierarchical model for small and new units, the last four weeks for the rest | The model is used where it helped most | Two methods to run and explain, and a rule for when a unit changes group |
| D. The LightGBM model for every unit | The lowest error on the large units and almost no bias | The highest error on the small units, and a range that held less often than promised |

**Questions to answer first.**

- What is the forecast used for: a plan for each unit, or one total? The total is where the bias shows.
- How often do new units arrive, and does anyone need a range for them in their first weeks?
- Who keeps it running, and can they read a sampler's checks?

**My decision: B, the hierarchical model for every unit.** I asked the chat I ran this in for its recommendation, said "you pick", and kept the pick. These are the reasons I accept.

- What the forecast is for. A plan needs the total as well as each unit, and the total is where the bias shows. The four-week mean ran 7.1% low and its total was too low in 132 of 156 weeks. The hierarchical model ran 0.4% low, and its error on the weekly total was 7.8% against 9.2%.
- On error, unit by unit, it is a tie: 10.7% each, with an interval on the gap that spans zero. I do not claim a gain there.
- Its 80% range held 85.9% of the time at a narrower width, and it still gave a range that held 83.3% for a unit with 12 weeks of history.
- Why not C. The gain on small units is 15 of 17 units and 0.7 points, and its interval reaches zero. Two methods and a rule for moving a unit between them is a lot to run for a gain that is not proven.
- Why not D. The LightGBM model was worse than the baseline on 16 of 17 small units, and that one holds up.

The cost. A sampler, about 45 seconds a fit on my machine, and three checks to read after every fit.

What I would watch. Divergences, R-hat and the effective sample size at every fit. The bias of the weekly total. How often the range holds on the small units. If the sampler's checks fail, the four-week mean is the fallback, and I would say that its total runs low.

## One change of my own

My change was made in the main project, not here: see DECISIONS.md there. These three candidates stay open, each a change to settings.json and one or two steps run again:

1. `range_weeks` from 52 to 104 for the LightGBM model. Does its 80% range hold closer to 80%? The smallest of the three: step 1 with `--methods last_4_weeks mlforecast` takes under a minute.
2. `draws` from 400 to 800 for the hierarchical model. Do the scores move by more than the seed check's range? If not, the shorter run was enough.
3. `weeks_of_history` from 12 to 26 in the new-unit test. How fast does a new unit stop needing the others?

## The choices that are built in

| # | Choice | Why | What it costs |
|---|---|---|---|
| 1 | A unit is a state: 50 states and the District of Columbia | Public counts, 51 units, sizes from about 18 to about 14,000 a week | 12 other codes (territories and military mail) are left out: 81,398 complaints, 0.4% |
| 2 | One lead time: six weeks ahead | Four methods on the same weeks stay easy to compare | Nothing is said here about one or two weeks ahead. `horizons` in settings.json takes more |
| 3 | The newest three weeks are held back | The CFPB publishes a complaint up to 15 days after it arrives, so the newest weeks are not complete | Three weeks of lead |
| 4 | 156 origin weeks, every model refitted every 13 weeks on the 156 weeks before | The same schedule for every method, and three years to score | A model can be up to 12 weeks old when it forecasts |
| 5 | The models learn from history with one-off spikes taken out. Every method is scored on the real counts | One freak week should not bend a model, and a score on cleaned counts would flatter it | A real jump is doubted for four weeks |
| 6 | Nothing under 30 complaints is a spike | On small counts, three times the usual week is ordinary noise or ordinary growth | A real one-off jump in a very small unit stays in its history |
| 7 | The baseline stays on raw counts | It is the yardstick, and it should need no rule of mine | A spike week sits in its level for four weeks |
| 8 | Each method's range comes from where it honestly can: past misses for the baseline and the LightGBM model, the model's own count distribution for the two count models | A range should be checked, not assumed | The two ranges from past misses need a run-in before the first scored week |
| 9 | Error is a percent of volume, with the median unit error beside it and a split by size | Percent of volume is ruled by the largest units, and this add-on is about the small ones | Three numbers to read where one would be simpler |
| 10 | A gain is quoted with an interval from blocks of weeks, and as a range over seeds | Neighbouring weeks move together, and a trained model is one draw | The interval rests on 12 blocks of 13 weeks, so it is rough |
| 11 | In the hierarchical model the level and the slope are each unit's own, drawn from shared distributions. Trend, the year-ago move and the holiday weeks are shared by all units. Each unit has its own spread | The units differ most in size and in how noisy they are | A unit with its own seasonal pattern is not served |
| 12 | Four chains of 400 warm-up and 400 kept draws, with nutpie. Divergences, R-hat and the effective sample size are recorded at every fit | Four chains are the usual minimum for R-hat, and nutpie needs no C compiler | The largest R-hat over all parameters was 1.02. For reporting a parameter itself I would run longer |

The priors of the hierarchical model, all on the log scale:

| Part | Prior | In words |
|---|---|---|
| Shared level offset | Normal(0, 0.5) | Next week is near the recent level |
| How much units differ in level | HalfNormal(0.3) | Probably not much |
| Shared slope on the unit's own level | Normal(1, 0.5) | A unit that is high stays roughly as high |
| How much units differ in slope | HalfNormal(0.3) | Probably not much |
| Trend, year-ago move, three holiday weeks | Normal(0, 0.5) each | Small effects, either way |
| Shared log of the spread | Normal(-3, 2) | Wide: the data decide |
| How much units differ in spread | HalfNormal(1) | Units may differ a lot in how noisy they are |

## Four lessons from the build

**1. A tree model cannot forecast above what it has seen.** The first LightGBM model learned the counts themselves. These counts keep reaching new highs, and a tree can only answer with values it saw in training. In that development run its error was 15.7% of volume and its 80% range held 54% of the time. No step in this folder reproduces that run. The fix is in `make_mlforecast`: the model learns week-to-week changes of the log count, each unit's changes scaled by its own spread, and forecasts one week at a time.

**2. The spike guard had two faults, and both showed only on small units.** First, it reset its count when it accepted a week. A level that stayed high was then held back for four weeks, accepted for one, and held back again, for good. Second, it called anything over three times the usual week a spike, and on a unit with 2 complaints a week that is 7. Over the 51 units the first version replaced 139 weeks. With the count fixed it replaced 108, and most of those were small counts: half were weeks of 18 complaints or fewer. With a floor of 30 it replaces 35, each a week of more than 30 complaints: 174 against a usual 33, for example. Two tests hold this: `test_clean_spikes_accepts_a_new_level` and `test_clean_spikes_leaves_small_counts_alone`. The main project's guard had the first fault too. On its nine product lines the old guard and this one give the same history in every week, because no line had five spike weeks in a row and no line is small.

**3. A library's range has to be checked unit by unit.** mlforecast can give each forecast a range from the unit's own past misses. In a back-test that refits every 13 weeks, the library's cross-validation does that only in the refit weeks. In the weeks between, it measures new misses and pools them over all units, in counts. At the first refit week a unit forecast at 9 complaints got plus or minus 4.6 and a unit forecast at 3,787 got plus or minus 359. One week later both got plus or minus 68.5. Over the back-test that range held 70.1% on average, which looks only a little short. By size it held 93.2% on small units and 40.4% on large ones. I found it by looking at the range unit by unit, not at the average. `05_library_range.py` reproduces it. The add-on now builds the range itself, from each unit's own past misses as ratios (`ranges_from_past_misses`), and uses only counts already known at each week.

**4. How a model is written decides how well it samples.** The spread of each unit was first written as "shared mean plus shared spread times a standard draw". With 156 weeks for every unit, the data say a lot about each unit's spread, and in that form the two shared spread parameters were worth about 70 and 80 independent draws out of 800. Written directly, they were worth about 1,000. The level and the slope stay in the first form, because there the units differ little. That comparison was made during the build, at the last refit with two chains. No step here reproduces it. What every run does record is the divergences, the largest R-hat and the smallest effective sample size of every fit.
