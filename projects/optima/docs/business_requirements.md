# Operations decision

Compare paid hours and uncovered work before approving any capacity change.

Current review relies on the historical or simulated baseline in the [case study](case_study.md). Proposed review follows this sequence.

Zone trips → Busy minutes → Calendar forecasts → Four-hour shifts

## Acceptance checks

1. The analyst can verify 790,286 input rows against accepted and rejected counts. A missing file leaves the last run active.
2. The operations lead can investigate the baseline. Inspect Midtown by hour, then select Exceptions and identify the largest residual gap.
3. The planner can challenge the assumptions. Raise reserve to 50% and compare coverage with the peak benchmark.
4. A reviewer can identify exceptions. Cap counts at available staff. Reject a minimum that exceeds the cap.
5. An analyst can export matching Shifts rows. A filter with no matches disables export.
6. An auditor can replay fixtures offline and match the decision file byte for byte.

Use on loopback only. Keep local audit files out of releases.
