# Field service decision

Review late work before accepting a simulated route.

Current review relies on the historical or simulated baseline in the [case study](case_study.md). Proposed review follows this sequence.

Request snapshot → Target age → Review rules → Crew itinerary

## Acceptance checks

1. The analyst can verify 180 input rows against accepted and rejected counts. A missing file leaves the last run active.
2. The field service lead can investigate the baseline. Compare Proposed with Baseline. Locate missing coordinates and flag a queue row.
3. The planner can challenge the assumptions. Reduce the shift to one hour and inspect capacity reviews.
4. A reviewer can identify exceptions. Flag suspected duplicates for human review. Do not delete related requests.
5. An analyst can export matching Queue rows. A filter with no matches disables export.
6. An auditor can replay fixtures offline and match the decision file byte for byte.

Use on loopback only. Keep local audit files out of releases.
