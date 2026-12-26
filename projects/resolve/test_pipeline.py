import json
from pathlib import Path

import pytest

import core


def test_replay(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    core.run("fixture", "missing")
    current = Path("current.txt")
    a = Path(current.read_text())
    core.run("fixture", "missing")
    b = Path(current.read_text())
    assert json.loads((a / "evaluation.json").read_text()) == json.loads(
        (b / "evaluation.json").read_text()
    )
    assert (a / "decision_mart.parquet").read_bytes() == (
        b / "decision_mart.parquet"
    ).read_bytes()
    with pytest.raises(FileNotFoundError):
        core.run("real", "missing")
    assert Path(current.read_text()) == b
