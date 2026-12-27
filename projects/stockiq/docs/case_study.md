# STOCKIQ

Daqing Chen (2012), [UCI Online Retail II](https://doi.org/10.24432/C5CG6D), [CC BY 4.0](https://archive.ics.uci.edu/dataset/502/online+retail+ii). The simulation uses positive merchandise sales across the catalog as a proxy for demand.

January–September 2011 invoice frequency → 100 SKUs → October rolling MAE selection between weekly lag and trailing 28-day mean → November lost-sales replay. Fixed daily mean versus selected forecast. Before sales each day, replenish inventory position to lead demand plus z times trailing 28-day deviation times square root of lead. Arrivals available on day t+3. Both start with seven days of historical mean. Cost is 55% of historical median price. Four labor minutes are descriptive, £3 per order is the only order charge.

Fill rose from 68.90% to 87.39% with 714 instead of 1,816 orders. Average capital increased £32,054 and carrying cost rose £632 at 24% annually. Before a pilot, check whether the cash budget can support the higher stock level during the holiday season.

[Decision screen](../1400.png) · [Assumptions](../artifacts/assumptions.csv)
