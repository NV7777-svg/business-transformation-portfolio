"""Offline validation of each study's CLI-produced synthetic fixture artifacts.

Run from a study directory after core.py run-all --mode fixture.
Only synthetic evidence is copied to ci-results; no historical rows are uploaded.
"""
import json
import math
from pathlib import Path
import pandas as pd


def main():
    study = Path.cwd().name
    run = Path(Path("current.txt").read_text().strip())
    assert run.resolve().is_relative_to(Path("runs").resolve())
    quality = json.loads((run / "data_quality.json").read_text())
    assert quality["mode"] == "SYNTHETIC DEMO"
    assert quality["sha256"] == {}
    assert quality["accepted"] > 0
    assert quality["raw"] == quality["accepted"] + quality["rejected"]
    evaluation = json.loads((run / "evaluation.json").read_text())
    assert evaluation
    assert all(math.isfinite(v) for v in evaluation.values() if isinstance(v, (int, float)))
    assumptions = pd.read_csv(run / "assumptions.csv")
    assert not assumptions.empty
    assert assumptions["parameter"].is_unique
    assert ((assumptions["min"] <= assumptions["base"]) & (assumptions["base"] <= assumptions["max"])).all()
    mart = pd.read_parquet(run / "decision_mart.parquet")
    assert len(mart.columns) > 0 and len(mart) > 0
    assert "SYNTHETIC DEMO" in (run / "brief.md").read_text(encoding="utf8")
    output = Path("ci-results")
    output.mkdir(exist_ok=True)
    report = {
        "study": study,
        "mode": quality["mode"],
        "quality": quality,
        "metrics": evaluation,
        "decision_mart_rows": len(mart),
        "decision_mart_columns": list(mart.columns),
        "assumptions": len(assumptions),
        "status": "pass",
    }
    (output / "validation.json").write_text(json.dumps(report, indent=2))
    print(f"{study}: fixture validation passed ({quality['accepted']} accepted, {len(mart)} decision rows)")


if __name__ == "__main__":
    main()
