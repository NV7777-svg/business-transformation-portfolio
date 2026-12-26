"""Fetch official archives locally. Existing snapshots are never overwritten."""

import hashlib
import time
import zipfile
from pathlib import Path
from urllib.request import urlopen

import logic

root = Path("data")
root.mkdir(exist_ok=True)
for name in logic.files:
    dest = root / name
    if dest.exists():
        print("Already present", name)
        continue
    if name == "flow.zip":
        url = "https://icpmconference.org/wp-content/uploads/BPIChallenge2019CSV.zip"
    elif name == "retail.zip":
        url = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
    else:
        url = (
            "https://d37ci6vzurychx.cloudfront.net/"
            + ("misc/" if name.endswith("csv") else "trip-data/")
            + name
        )
    tmp = dest.with_suffix(".part")
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response, tmp.open("wb") as w:
                while block := response.read(1024 * 1024):
                    if w.tell() + len(block) > 200_000_000:
                        raise ValueError("Input exceeds size budget")
                    w.write(block)
            if name.endswith(".zip"):
                with zipfile.ZipFile(tmp) as z:
                    if z.testzip():
                        raise ValueError("Checksum failure")
            elif name.endswith(".parquet"):
                import pyarrow.parquet as pq

                pq.read_metadata(tmp)
            elif b"LocationID" not in tmp.read_bytes()[:200]:
                raise ValueError("Unexpected zone schema")
            tmp.rename(dest)
            break
        except (OSError, ValueError, zipfile.BadZipFile):
            if attempt == 2:
                raise
            time.sleep(2**attempt)
    with dest.open("rb") as f:
        print(name, hashlib.file_digest(f, "sha256").hexdigest())
