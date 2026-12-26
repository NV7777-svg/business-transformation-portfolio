import json

import logic as L
import pandas as pd


def test_ledger(tmp_path):
    q = L.build([], tmp_path)
    (tmp_path / "data_quality.json").write_text(json.dumps(q))
    a = pd.read_parquet(tmp_path / "lines.parquet")
    assert a.buyer.isna().sum() == q["missing_buyer"] > 0
    assert a.query("kind=='return'").gbp.max() < 0
    p = {k: v[0] for k, v in L.params.items()}
    p["response_pct"] = 0
    m, t = L.decide(tmp_path, **p)
    assert m["Contribution GBP"] <= -500 and m["Net GBP"] == a.gbp.sum()
    assert t["Cohort"].retained_pct.max() == 100
    assert t["Baskets"].support.between(0, 1).all()
