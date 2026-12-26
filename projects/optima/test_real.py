from pathlib import Path

import pandas as pd
import pytest


def test_forecast():
    if not Path("current.txt").exists():
        pytest.skip("Run pipeline first")
    a = pd.read_parquet(Path(Path("current.txt").read_text()) / "hours.parquet")
    train = a.query("hour<'2024-02-26'")
    assert a.groupby("zone").size().eq(2160).all()
    for col, method in [("mean", "mean"), ("base", "median")]:
        expected = train.groupby(["zone", "slot"]).jobs.agg(method)
        assert (
            a.join(expected.rename("expected"), on=["zone", "slot"])[col]
            .eq(a.join(expected.rename("expected"), on=["zone", "slot"]).expected)
            .all()
        )
    assert a.hour.dt.strftime("%m-%d").ne("03-10").all()
