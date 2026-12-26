# Invoice routing measures

Routing groups purchase order items by decision and process category.

Released hours = eligible receipts × adoption × (manual minutes − review minutes) ÷ 60.

Elapsed time includes waiting. Model active minutes separately. Tied events stay in control review.

Use decision_mart.parquet as a single table called Routing. Example DAX for the current selection

Selected items = SUM('Routing'[items])
