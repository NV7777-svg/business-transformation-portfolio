import json
from urllib.error import HTTPError

import logic as L
import pytest

import acquire as A


def test_routes(tmp_path):
    rows = L.fixture()
    rows[2].update(
        {
            k: rows[1][k]
            for k in ["complaint_type", "latitude", "longitude", "created_date"]
        }
    )
    path = tmp_path / "source.json"
    path.write_text(json.dumps(rows))
    q = L.build([path], tmp_path)
    assert q["accepted"] == 180
    m, t = L.decide(tmp_path, **{k: v[0] for k, v in L.params.items()})
    assert "Duplicate check" in t["Queue"].reason.values
    assert t["Proposed"].finish_min.max() <= 360
    assert not t["Proposed"].request.isin(["0", "2"]).any()
    assert m["Open"] == 46


def test_retry(monkeypatch):
    calls = []

    def fail(*args, **kwargs):
        calls.append(1)
        raise HTTPError("test", 429, "rate", {}, None)

    monkeypatch.setattr(A, "urlopen", fail)
    monkeypatch.setattr(A.time, "sleep", lambda x: None)
    with pytest.raises(HTTPError):
        A.fetch("test")
    assert len(calls) == 3


def test_refresh(tmp_path, monkeypatch):
    rows = L.fixture()

    def mock(url):
        return (
            {"columns": [{"fieldName": x} for x in A.fields]}
            if "views" in url
            else rows
        )

    monkeypatch.setattr(A, "fetch", mock)
    A.refresh(tmp_path)
    rows[1]["status"] = "Closed"
    A.refresh(tmp_path)
    a = json.loads((tmp_path / "requests.json").read_text())
    assert len(a) == 180 and a[1]["status"] == "Closed"

def test_scope_validation(tmp_path):
    rows = L.fixture()
    rows[0]["agency"] = "DOT"
    rows[1]["borough"] = "QUEENS"
    source = tmp_path / "source.json"
    source.write_text(json.dumps(rows))
    quality = L.build([source], tmp_path)
    assert quality["raw"] == 180
    assert quality["accepted"] == 178 and quality["rejected"] == 2
