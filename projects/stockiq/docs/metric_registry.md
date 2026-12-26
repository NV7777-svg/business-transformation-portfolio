# Stock and service measures

Orders holds positive proposed replenishment quantities by SKU and date. Use Ledger to include days without an order.

Fill rate = total units fulfilled ÷ total units requested. Carrying cost = average stock value × annual rate × 30 ÷ 365.

A lost sale is simulated when modeled stock runs out. Actual supplier lead times are unknown.

Use decision_mart.parquet as a single table called Orders. Example DAX for the current selection

Selected order = SUM('Orders'[order])
