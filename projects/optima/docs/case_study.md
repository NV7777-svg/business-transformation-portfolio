# OPTIMA

NYC TLC Yellow January–March 2024 → pickup zones 161 and 162 → hourly occupied minutes → shift counts. Download taxi_zone_lookup.csv and the three monthly Parquet files from [TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page). Of 790,286 in-scope trips, 784,299 passed. Local clock, omit March 10 and crossing trips. Duration capped by exclusion at 180 minutes.

Train through Feb 25. Select weekday-hour median or mean by MAE through March 9. CP-SAT minimizes identical four-hour shifts subject to capped forecast needs, two people minimum, 80% productive time and four minutes buffer. Fixed benchmark staffs to peak median continuously. The simulation uses fulfilled trips and excludes overtime and individual rosters.

Reject the 10% reserve proposal. March 11–31 paid hours fell from 207,144 to 91,380 but coverage fell from 98.38% to 94.31%. A post-hoc 50% reserve sensitivity reached 99.62% at 122,772 hours. Validate on fresh months before acting. The fixed peak benchmark exaggerates room for improvement.

[Decision screen](../1400.png) · [Assumptions](../artifacts/assumptions.csv)
