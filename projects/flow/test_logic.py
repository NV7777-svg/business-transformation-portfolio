import logic as L
import pandas as pd


def test_controls(tmp_path):
    q = L.build([], tmp_path)
    a = pd.read_parquet(tmp_path / "cases.parquet").set_index("id")
    assert q["raw"] == a.n.sum() == 20
    assert a.loc["0", "ties"] and a.loc["1", "repeats"] == 1
    assert a.loc["2", "decision"].startswith("Open")
    assert list(a.index[a.decision == "Propose routing"]) == ["4"]
    assert pd.read_parquet(tmp_path / "pairs.parquet").transitions.sum() == 15
    p = {k: v[0] for k, v in L.params.items()}
    p["adoption_pct"] = 0
    m, _ = L.decide(tmp_path, **p)
    assert m["Released hours"] == 0 and m["Net EUR / year"] == -3000
    p.update(adoption_pct=100, review_min=60)
    assert L.decide(tmp_path, **p)[0]["Released hours"] < 0
