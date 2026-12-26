# Shift coverage measures

Shifts contains one row per zone, day and four-hour block. Block zero starts at midnight.

Coverage = 1 − uncovered workload minutes ÷ total workload minutes.

A fixed peak benchmark overstates typical paid hours. Trips reveal no unmet demand.

Use decision_mart.parquet as a single table called Shifts. Example DAX for the current selection

Selected plan = SUM('Shifts'[plan])
