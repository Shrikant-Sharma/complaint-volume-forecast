# Staffing: what each service level would have cost, 151 weeks, planned 6 weeks ahead

Assumptions, not data: handling minutes for each line, 1,800 productive minutes an agent a week, $1,400 an agent a week, overtime up to 10% at 1.5 times the cost. The volume is every complaint the CFPB received, as if one team handled them all.

| model | service_level | agents_a_week | cost_a_week | cost_over_known_pct | weeks_fully_handled_pct | weeks_needing_overtime_pct | unhandled_pct_of_minutes | worst_week_unhandled_pct | unhandled_pct_without_worst_week |
|---|---|---|---|---|---|---|---|---|---|
| Last 4 weeks, range from its past errors | 0.5 | 427 | 621581 | 4.2 | 66.9 | 77.5 | 2.38 | 65.1 | 1.32 |
| Last 4 weeks, range from its past errors | 0.8 | 477 | 672472 | 12.7 | 90.1 | 21.9 | 1.54 | 60.5 | 0.55 |
| Last 4 weeks, range from its past errors | 0.9 | 507 | 713314 | 19.6 | 94.7 | 13.9 | 1.41 | 59.3 | 0.43 |
| Last 4 weeks, range from its past errors | 0.95 | 543 | 761159 | 27.6 | 97.4 | 6.6 | 1.32 | 58.9 | 0.35 |
| Negative binomial | 0.5 | 405 | 599890 | 0.6 | 45.0 | 93.4 | 3.46 | 66.9 | 2.39 |
| Negative binomial | 0.8 | 449 | 638437 | 7.0 | 79.5 | 40.4 | 2.06 | 62.9 | 1.03 |
| Negative binomial | 0.9 | 474 | 668897 | 12.1 | 88.1 | 25.8 | 1.71 | 60.7 | 0.71 |
| Negative binomial | 0.95 | 495 | 696855 | 16.8 | 90.1 | 17.2 | 1.51 | 59.3 | 0.53 |

Cost if every week's count had been known in advance: $596,467 a week.
