# RESOLVE

**Published demonstration uses synthetic data.** Historical replay was validated locally on 2026-12-27 against the [NYC 311 source](https://www.nyc.gov/opendata/news/all-news/311-Service-Requests-Updates); see [historical validation](evaluation.md#historical-source-replay). No actual dispatch efficiency or savings have been measured. Confirm NYC terms before redistributing.

January 2024 DSNY Manhattan → latest unique key → modeled age targets → coarse duplicate review → two simulated crews. The loader refreshes the entire month, storing each extract so older records can change. Closure after February 1 remains open in the replay. Missing closure is censored. Missed collections have a modeled 24-hour target and other requests 48 hours. Mature open breaches count against service. Closure time includes waiting.

Two crews start near Midtown. Each has one skill and six hours. Compare oldest and nearest within breach priority, 18 km/h straight-line travel, 35 minutes per job, no return leg. On 180 synthetic requests, 46 remained open and routes fit 14 vs 17 visits. These results describe the synthetic queue. Six manual minutes less two review at 60% adoption yields 7.2 illustrative hours. Review unassigned work before extending routes.

[Decision screen](../1400.png) · [Assumptions](../artifacts/assumptions.csv)
