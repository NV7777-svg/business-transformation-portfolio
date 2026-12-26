# Procurement decision

Compare released hours against support and setup costs before committing engineering effort.

Current review relies on the historical or simulated baseline in the [case study](case_study.md). Proposed review follows this sequence.

Ordered events → Item variants → Control checks → Review groups

## Acceptance checks

1. The analyst can verify 1,595,923 input rows against accepted and rejected counts. A missing file leaves the last run active.
2. The procurement lead can investigate the baseline. Trace a frequent path through Transitions, then inspect Timeline. Flag a group for review.
3. The planner can challenge the assumptions. Change adoption to zero. Support expense remains.
4. A reviewer can identify exceptions. Tied events, repeat activities and uncertain completion stay out of routine routing.
5. An analyst can export matching Routing rows. A filter with no matches disables export.
6. An auditor can replay fixtures offline and match the decision file byte for byte.

Use on loopback only. Keep local audit files out of releases.
