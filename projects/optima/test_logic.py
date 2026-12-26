import logic as L
import pytest


def test_schedule(tmp_path):
    q = L.build([], tmp_path)
    assert q["rejected"] == 24
    p = {k: v[0] for k, v in L.params.items()}
    m, t = L.decide(tmp_path, **p)
    assert m["plan USD"] == m["plan hours"] * 28
    assert t["Shifts"].plan.min() >= 2 and len(t["Forecast"]) == 504
    with pytest.raises(ValueError):
        L.decide(tmp_path, **{**p, "max_staff": 1})
