# MARGIN

Both sheets from Daqing Chen (2012), [UCI Online Retail II](https://doi.org/10.24432/C5CG6D), [CC BY 4.0](https://archive.ics.uci.edu/dataset/502/online+retail+ii), aggregated and pseudonymized. Keep retail.zip intact.



Invoice lines → signed merchandise bridge → acquisition cohorts and invoice pairs → win-back economics. Five digits with optional letters is a product heuristic. Retain duplicate-like lines. Purchases count once per invoice for basket presence. The sheets can overlap, so totals describe supplied rows. 243,007 missing buyer IDs still contribute eligible sales. Net £19,382,460 across Dec 2009–Dec 2011.



At September 1, 2011, a 90-day inactivity flag identified future 90-day nonpurchase with 71.86% precision and 79.48% recall among 5,224 buyers. Use the interpretable rule as a benchmark, not an uplift model. The 85099B → 22386 pair sustained lift of 6.75 in the later window.



Randomize the 849 buyers last active 90–179 days ago into offer and control before evaluating incremental contribution. Model 70% reach, four percentage points incremental response, £480.37 pre-cut net per purchase invoice, 35% contribution, £1 per contact and £500 fixed. Potential contribution £2,902 excludes cross-sell and credits.

[Decision screen](../1400.png) · [Assumptions](../artifacts/assumptions.csv)
