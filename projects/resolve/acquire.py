"""Refresh the entire bounded cohort so old status changes are retained."""

import json
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

fields = "unique_key created_date closed_date agency complaint_type descriptor status borough latitude longitude".split()


def fetch(url):
    for i in range(3):
        try:
            with urlopen(url, timeout=30) as r:
                return json.load(r)
        except HTTPError as e:
            if e.code not in [429, 502, 503] or i == 2:
                raise
            time.sleep(max(int(e.headers.get("Retry-After", 0)), 2**i))


def refresh(root):
    root.mkdir(exist_ok=True)
    meta = fetch("https://data.cityofnewyork.us/api/views/erm2-nwe9")
    if not set(fields) <= {x["fieldName"] for x in meta["columns"]}:
        raise ValueError("Schema drift")
    rows = {}
    for offset in range(0, 10500, 500):
        query = {
            "$select": ",".join(fields),
            "$where": "agency='DSNY' AND borough='MANHATTAN' AND created_date >= '2024-01-01T00:00:00' AND created_date < '2024-02-01T00:00:00'",
            "$order": "created_date,unique_key",
            "$limit": 500,
            "$offset": offset,
        }
        page = fetch(
            "https://data.cityofnewyork.us/resource/erm2-nwe9.json?" + urlencode(query)
        )
        for r in page:
            rows[r["unique_key"]] = r
        if len(rows) > 10000:
            raise ValueError("Row ceiling exceeded")
        if len(page) < 500:
            break
        time.sleep(1)
    if not rows:
        raise ValueError("Empty snapshot")
    payload = json.dumps(list(rows.values()))
    (root / f"{time.time_ns()}.json").write_text(payload)
    tmp = root / "requests.part"
    tmp.write_text(payload)
    tmp.replace(root / "requests.json")


if __name__ == "__main__":
    refresh(Path("data"))
