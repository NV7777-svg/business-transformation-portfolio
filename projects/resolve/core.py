import argparse
import hashlib
import json
import os
import time
import traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import logic as L
import pandas as pd


def digest(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(mode, source):
    start = time.time()
    out = Path("runs") / str(time.time_ns())
    out.mkdir(parents=True)
    try:
        files = [] if mode == "fixture" else [Path(source) / x for x in L.files]
        hashes = {x.name: digest(x) for x in files}
        q = L.build(files, out)
        assert q["raw"] == q["accepted"] + q["rejected"] and q["accepted"] > 0
        q.update(
            mode="SYNTHETIC DEMO" if not files else "Historical data",
            sha256=hashes,
            utc=pd.Timestamp.now("UTC").isoformat(),
            source=L.source,
        )
        (out / "data_quality.json").write_text(json.dumps(q, indent=2, default=str))
        pd.DataFrame(
            [(k, *v, "Illustrative", q["utc"]) for k, v in L.params.items()],
            columns=["parameter", "base", "min", "max", "status", "updated"],
        ).to_csv(out / "assumptions.csv", index=False)
        result = scenario(out, {})
        (out / "evaluation.json").write_text(json.dumps(result["metrics"], indent=2))
        for name, frame in result["tables"].items():
            pd.DataFrame(frame).to_csv(out / (name + ".csv"), index=False)
        pd.DataFrame(next(iter(result["tables"].values()))).to_parquet(
            out / "decision_mart.parquet"
        )
        (out / "brief.md").write_text(result["brief"], encoding="utf8")
        q["seconds"] = round(time.time() - start, 2)
        print(q, result["metrics"])
        (out / "data_quality.json").write_text(json.dumps(q, indent=2, default=str))
        Path("next.txt").write_text(str(out))
        os.replace("next.txt", "current.txt")
    except Exception:
        (out / "failure.log").write_text(traceback.format_exc())
        raise


def scenario(out, changes):
    p = {k: float(changes.get(k, v[0])) for k, v in L.params.items()}
    assert all(L.params[k][1] <= x <= L.params[k][2] for k, x in p.items())
    q = json.loads((out / "data_quality.json").read_text())
    m, t = L.decide(out, **p)

    def line(label, value):
        name = label.replace("_", " ").replace("pct", "%")
        if value is None:
            return f"- {name} — unavailable"
        if label in ("Capital diff GBP", "Carry diff GBP") and value < 0:
            name = (
                "Additional capital GBP"
                if label.startswith("Capital")
                else "Additional holding cost GBP"
            )
            value = -value
        text = (
            f"{value:,.2f}".rstrip("0").rstrip(".")
            if isinstance(value, (float, int))
            else str(value)
        )
        return f"- {name[0].upper() + name[1:]} — {text}"

    summary = "\n".join(
        [
            f"# {L.title}",
            "",
            f"{q['mode']} · {q['period']}",
            "",
            L.note,
            "",
            "## Results",
            "",
            *(line(k, v) for k, v in m.items()),
            "",
            "## Assumptions",
            "",
            *(line(k, v) for k, v in p.items()),
        ]
    )
    return dict(
        title=L.title,
        note=L.note,
        color=L.color,
        params=L.params,
        metrics=m,
        tables={
            k: json.loads(v.to_json(orient="records", double_precision=4))
            for k, v in t.items()
        },
        quality=q,
        brief=summary,
    )


class App(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/":
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(Path("index.html").read_bytes())

    def do_POST(self):
        if self.headers.get("Content-Type") != "application/json":
            return self.send_error(400)
        try:
            data = json.loads(
                self.rfile.read(min(8192, int(self.headers["Content-Length"])))
            )
            out = Path(Path("current.txt").read_text())
            if "review" in data:
                with open(out / "review.jsonl", "a") as f:
                    f.write(
                        json.dumps(
                            [time.time(), data["review"], "Hold for human review"]
                        )
                        + "\n"
                    )
                result = {"saved": True}
            else:
                result = scenario(out, data)
            payload = json.dumps(result, allow_nan=False).encode()
        except Exception:
            traceback.print_exc()
            return self.send_error(422)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("action", choices=["run-all", "serve"])
    a.add_argument("--mode", choices=["fixture", "real"], default="fixture")
    a.add_argument("--source", default="data")
    a.add_argument("--port", type=int, default=8765)
    args = a.parse_args()
    if args.action == "serve":
        HTTPServer(("127.0.0.1", args.port), App).serve_forever()
    else:
        run(args.mode, args.source)
