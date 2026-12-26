import logic as L
import pandas as pd


def test_policy(tmp_path):
    L.build([], tmp_path)
    p = {k: v[0] for k, v in L.params.items()}
    m, t = L.decide(tmp_path, **p)
    a = t["Ledger"]
    assert (a.order % 6 == 0).all() and (a.order[a.order > 0] >= 12).all()
    assert a.groupby("sku").order.shift(3).fillna(0).eq(a.arrivals).all()
    assert (a.sold + a.lost == a.demand).all()
    assert t["Fixed"].opening.head(4).equals(a.opening.head(4))
    x = pd.read_parquet(tmp_path / "daily.parquet")
    x.iloc[-1] += 100
    x.to_parquet(tmp_path / "daily.parquet")
    assert L.decide(tmp_path, **p)[1]["Ledger"].order.equals(a.order)
