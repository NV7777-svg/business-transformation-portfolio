# Win-back campaign measures

Segments contains one row per recency band. Buyer IDs are excluded from the output.

Contribution = reached buyers × incremental response × historical net order value × margin − contact and fixed costs.

The 90-day label measures inactivity. Purchase response remains an assumption.

Use decision_mart.parquet as a single table called Segments. Example DAX for the current selection

Selected buyers = SUM('Segments'[buyers])
