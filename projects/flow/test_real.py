import json
from pathlib import Path

import duckdb
import pytest


def test_archived_counts():
    if not Path("current.txt").exists():
        pytest.skip("No local run")
    a = Path(Path("current.txt").read_text())
    q = json.loads((a / "data_quality.json").read_text())
    if (
        q["sha256"].get("flow.zip")
        != "372b5a15c30f4a21b370db25b1912cc60ad1104d4198cfd34f8aecb2f4c2425a"
    ):
        pytest.skip("Different cohort")
    d = duckdb.connect()
    d.read_parquet(str(a / "cases.parquet")).create_view("cases")
    assert d.execute(
        "select count(*),sum(n),countif(decision='Propose routing'),countif(decision='Propose routing' and (ties>0 or repeats>0 or touches<>1)) from cases"
    ).fetchall()[0] == (251734, 1595826, 78191, 0)
    assert (
        d.read_parquet(str(a / "pairs.parquet"))
        .aggregate("sum(transitions)")
        .fetchall()[0][0]
        == 1595826 - 251734
    )
