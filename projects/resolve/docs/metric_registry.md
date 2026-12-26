# Dispatch desk measures

Queue has one row per open synthetic request at the replay cutoff.

Service adherence = requests closed within target ÷ requests with mature or closed outcomes.

No address-level routing. A duplicate flag never removes a request.

Use decision_mart.parquet as a single table called Queue. Example DAX for the current selection

Mean queue age = AVERAGE(Queue[age_h])
