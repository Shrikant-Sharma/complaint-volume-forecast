# The library's built-in range, unit by unit

mlforecast's own 80% range over the same 156 origin weeks, 6 weeks ahead: 12 refit weeks and 144 weeks between refits. The point forecasts are the same as in step 1. Only the range differs.

## The plus-or-minus of the 80% range, at the first refit week and one week later

Nine units: the three smallest, three from the middle and the three largest. Counts of complaints, in the first weeks of the back-test.

| unit | forecast_at_the_refit | plus_or_minus_at_the_refit | forecast_a_week_later | plus_or_minus_a_week_later |
|---|---|---|---|---|
| VT | 8.9 | 4.6 | 7.7 | 68.5 |
| WY | 10.9 | 3.7 | 10.7 | 68.5 |
| SD | 6.9 | 5.8 | 8.1 | 68.5 |
| AR | 116.9 | 28.5 | 117.5 | 68.5 |
| WI | 181.9 | 40.2 | 175.8 | 68.5 |
| CT | 177.5 | 40.6 | 175.7 | 68.5 |
| CA | 2,804.4 | 351.4 | 2,919.2 | 68.5 |
| TX | 3,390.1 | 259.9 | 3,395.9 | 68.5 |
| FL | 3,787.3 | 359.3 | 3,838.9 | 68.5 |

At a refit week the 51 units have 51 different plus-or-minus values (the median over refit weeks). In a week between refits they have 1.

## How often the 80% range held, in percent

The last column is the range this add-on uses: each unit's own past misses, as ratios.

| units | library_at_refit_weeks | library_between_refits | library_all_weeks | add_on_all_weeks |
|---|---|---|---|---|
| small | 65.2 | 95.5 | 93.2 | 80.2 |
| medium | 66.2 | 77.5 | 76.6 | 77.7 |
| large | 59.8 | 38.8 | 40.4 | 72.9 |
| all units | 63.7 | 70.6 | 70.1 | 76.9 |
