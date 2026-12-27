# Business transformation studies
Each folder under projects runs independently on Windows with Python 3.12. [Open all five interactive demos](https://nv7777-svg.github.io/business-transformation-portfolio/) in your browser. Each study includes a narrated walkthrough and an executive brief. See SOURCES.md for data limitations. Each study models a decision using historical or synthetic data.

## Local run
From a project folder in PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe core.py run-all --mode fixture
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe core.py serve
```

Open http://127.0.0.1:8765 and stop with Ctrl+C. Use one server at a time or specify --port. Each fixture is synthetic. After downloading the named files to data, substitute the following before serving.

```powershell
.\.venv\Scripts\python.exe core.py run-all --mode real --source data
.\.venv\Scripts\python.exe qa.py
```

The optional QA command uses visible Google Chrome on port 8765 with the server stopped. It writes screenshots of the current run. Never distribute a run directory or a browser capture containing private information.

## Audit trail
current.txt identifies the last successful runs directory. Each build writes a new snapshot. data_quality.json contains source hashes and row counts. evaluation.json holds default estimates. assumptions.csv contains numeric limits. decision_mart.parquet and named CSV tables hold dashboard outputs. brief.md is a local preview. Inspect failure.log on errors. Retry after fixing inputs. No scheduler is installed. Use the same named files and verify checksums to replay a snapshot.

The UI filters one table at a time. Summary figures cover the entire analyzed population. CSV exports include all matching rows of the selected view, across all 50-row pages. Changes to assumptions do not overwrite the default run. Flag for review appends a local review request, never executes an operational action.

## BI import
Use Get Data → Parquet on decision_mart.parquet. Import other tables independently at their stated grain. Never join rollups to each other on nonunique labels. Add a calendar using CALENDARAUTO() only when a typed date is present and relate its unique date to a date-only fact key. Verify totals against evaluation.json before sharing.

## Studies
- [FLOW](projects/flow/README.md) · invoice review
- [OPTIMA](projects/optima/README.md) · shift coverage
- [MARGIN](projects/margin/README.md) · retention economics
- [STOCKIQ](projects/stockiq/README.md) · replenishment
- [RESOLVE](projects/resolve/README.md) · synthetic dispatch

Run `python acquire.py` to fetch the historical inputs. RESOLVE uses synthetic requests because the NYC endpoint returned HTTP 403.


## Continuous verification

[![Five-study fixture validation](https://github.com/NV7777-svg/business-transformation-portfolio/actions/workflows/fixture-validation.yml/badge.svg)](https://github.com/NV7777-svg/business-transformation-portfolio/actions/workflows/fixture-validation.yml)

GitHub Actions runs each study independently on Python 3.12 with its pinned dependencies, executes the unit and pipeline tests, builds the synthetic fixture through the CLI and validates row conservation, mode, assumption bounds, finite metrics and readable Parquet output. Each matrix job retains a JUnit report and synthetic validation summary for 14 days. Historical-source regression tests skip when the exact source snapshot is absent; green CI therefore verifies the synthetic fixture, not historical inputs or operational savings. No real source data or user reviews are uploaded.

To repeat the output checks locally, run `python ../../tools/validate_fixture.py` from a study directory after the fixture build.
