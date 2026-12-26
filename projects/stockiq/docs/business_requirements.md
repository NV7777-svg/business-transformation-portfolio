# Supply chain decision

Check whether fewer orders justify the additional working capital.

Current review relies on the historical or simulated baseline in the [case study](case_study.md). Proposed review follows this sequence.

Daily units → Rolling demand → Inventory position → Pack-rounded orders

## Acceptance checks

1. The analyst can verify 1,067,371 input rows against accepted and rejected counts. A missing file leaves the last run active.
2. The supply chain lead can investigate the baseline. Inspect Policy comparison and follow an SKU through Stock ledger from order to arrival.
3. The planner can challenge the assumptions. Lower the safety factor and compare cash committed at each fill rate.
4. A reviewer can identify exceptions. Reject a capital reduction if fill declines. Retain pending orders at the cutoff.
5. An analyst can export matching Orders rows. A filter with no matches disables export.
6. An auditor can replay fixtures offline and match the decision file byte for byte.

Use on loopback only. Keep local audit files out of releases.
