# Dispatch desk validation

SYNTHETIC DEMO · January 2024 · local clock

180 input rows = 180 accepted + 0 excluded. Build time 0.17 seconds.

No address-level routing. A duplicate flag never removes a request.

[Results and assumptions](../artifacts/brief.md) · [Checksums](../artifacts/data_quality.json)

## Historical source replay

Verified December 27, 2026 using the official NYC 311 API, January 1–31, 2024, DSNY and Manhattan only. The successful acquisition returned 3,931 unique scoped requests; all 3,931 passed validation. This is a retrospective replay with an as-of date of February 1, 2024, not a contemporaneous extract.

- SHA-256 of the local `requests.json` snapshot: `e8d594eec6585a0ffd4bc9f7a54bffd871710cf78c21c77f75ebe364ad4ac56f`.
- 731 requests were open at the simulated cutoff; 59.7% of evaluable requests were within modeled 24/48-hour targets.
- Under the default assumptions (two hypothetical crews, six-hour shifts, 35 minutes per stop, 18 km/h), age-first routing modeled 12 stops and proximity routing modeled 18. These are simulated, not observed field outcomes.
- The 45.6 modeled released hours and $547 potential benefit are scenario estimates, not measured realized savings.

Source data and row-level outputs remain local, not part of this release. The published demo, screenshots and walkthrough still use the synthetic fixture. Refreshing the historical month may produce different results as source records are corrected.
