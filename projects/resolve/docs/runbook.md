# Local run

From the project directory in Windows PowerShell with Python 3.12 installed

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe core.py run-all --mode fixture
.\.venv\Scripts\python.exe core.py serve
```

Open http://127.0.0.1:8765. The fixture is synthetic. Stop with Ctrl+C before changing runs.

## Historical inputs

The NYC API previously returned HTTP 403 but was accessed successfully on 2026-12-27. The loader downloads only the bounded DSNY Manhattan January 2024 cohort. Review [data terms](sources_and_licenses.md) before downloading. If the API denies access, stop and retain the previous successful snapshot.

```powershell
.\.venv\Scripts\python.exe acquire.py
.\.venv\Scripts\python.exe core.py run-all --mode real --source data
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe core.py serve
```

Check current.txt for the last good run. Failed imports leave failure.log in the new run folder. Search affects the table and CSV only. The brief covers the full scenario.
