import json
import math
from datetime import timedelta

import numpy as np
import pandas as pd

title = "RESOLVE / Dispatch desk"
color = "#61dec0"
source = "NYC Open Data https://www.nyc.gov/opendata/news/all-news/311-Service-Requests-Updates"
files = ["requests.json"]
note = "Crews, service targets and travel speeds are illustrative. Check possible duplicates individually before assigning work."
params = dict(
    speed_kmh=(18, 5, 40),
    shift_hours=(6, 1, 10),
    job_min=(35, 10, 90),
    adoption_pct=(60, 0, 100),
    review_min=(2, 0, 8),
    hour_usd=(30, 0, 100),
    realization_pct=(40, 0, 100),
)
cut = pd.Timestamp("2024-02-01")


def fixture():
    return [
        dict(
            unique_key=str(i),
            created_date=str(cut - timedelta(hours=2 * (i // 2) + 1)),
            closed_date=(
                None if i < 46 else str(cut - timedelta(hours=2 * (i // 2) - i % 40))
            ),
            complaint_type=["Dirty Conditions", "Missed Collection", "Illegal Dumping"][
                i % 3
            ],
            descriptor="Street",
            borough="MANHATTAN",
            agency="DSNY",
            status="Open" if i < 46 else "Closed",
            latitude=40.72 + (i * 7 % 17) / 200 if i else None,
            longitude=-74 + (i % 10) / 200,
        )
        for i in range(180)
    ]


def build(f, out):
    a = pd.DataFrame(json.loads(f[0].read_text()) if f else fixture())
    if not {
        "unique_key",
        "created_date",
        "complaint_type",
        "status",
        "agency",
        "borough",
    } <= set(a):
        raise ValueError("Schema drift")
    for k in ["latitude", "longitude", "closed_date", "descriptor"]:
        if k not in a:
            a[k] = None
    for k in ["created_date", "closed_date"]:
        a[k] = pd.to_datetime(a[k], errors="coerce", format="mixed")
    bad = (
        ~a.agency.eq("DSNY")
        | ~a.borough.eq("MANHATTAN")
        | a.unique_key.isna()
        | a.unique_key.duplicated(keep="last")
        | a.complaint_type.isna()
        | ~a.created_date.between("2024-01-01", cut, inclusive="left")
        | (a.closed_date < a.created_date)
    )
    a[bad].to_parquet(out / "rejects.parquet")
    d = a[~bad].copy()
    for k in ["latitude", "longitude"]:
        d[k] = pd.to_numeric(d[k], errors="coerce").round(2)
    d["located"] = d.latitude.between(40.68, 40.89) & d.longitude.between(-74.05, -73.9)
    d["open"] = d.closed_date.isna() | (d.closed_date > cut)
    d["age_h"] = (
        d.closed_date.where(~d.open, cut) - d.created_date
    ).dt.total_seconds() / 3600
    d["target"] = np.where(d.complaint_type.str.contains("Missed"), 24, 48)
    d["known"] = ~d.open | (d.age_h > d.target)
    d["breach"] = d.age_h > d.target
    d["skill"] = np.where(
        d.complaint_type.str.contains("Missed"), "Collection", "Street"
    )
    d = d.sort_values(["created_date", "unique_key"])
    keys = ["complaint_type", "latitude", "longitude", "descriptor"]
    d["possible_duplicate"] = (
        d.groupby(keys).created_date.diff().dt.total_seconds().le(7200)
    )
    d["reason"] = np.select(
        [
            ~d.located,
            d.possible_duplicate,
            ~d.complaint_type.str.contains("Missed|Dirty|Illegal Dumping"),
        ],
        ["Location review", "Duplicate check", "Skill review"],
        "Routine",
    )
    d.to_parquet(out / "requests.parquet")
    return dict(
        raw=len(a),
        accepted=len(d),
        rejected=int(bad.sum()),
        period="January 2024 · local clock",
        reason="Outside site scope, invalid key, duplicate ID, invalid date or category",
    )


def km(p, q):
    a, b, c, d = map(math.radians, [*p, *q])
    return 12742 * math.asin(
        math.sqrt(
            math.sin((c - a) / 2) ** 2
            + math.cos(a) * math.cos(c) * math.sin((d - b) / 2) ** 2
        )
    )


def route(a, speed, shift, service, near):
    records = []
    for skill, g in a.groupby("skill"):
        pos = (40.75, -73.99)
        elapsed = 0
        jobs = list(g.itertuples())
        while jobs:

            def distance(j):
                return km(pos, (j.latitude, j.longitude))

            j = min(
                jobs,
                key=lambda x: (
                    not x.breach,
                    distance(x) if near else -x.age_h,
                    x.unique_key,
                ),
            )
            leg = distance(j)
            elapsed += leg * 60 / speed + service
            if elapsed > shift * 60:
                break
            records.append([skill, j.unique_key, leg, elapsed, j.breach])
            pos = (j.latitude, j.longitude)
            jobs.remove(j)
    return pd.DataFrame(
        records, columns=["crew", "request", "km", "finish_min", "overdue"]
    )


def decide(
    out,
    speed_kmh,
    shift_hours,
    job_min,
    adoption_pct,
    review_min,
    hour_usd,
    realization_pct,
):
    d = pd.read_parquet(out / "requests.parquet")
    a = d[d.open].sort_values(["breach", "age_h"], ascending=False).copy()
    g = a[a.reason == "Routine"].head(50)
    old, new = [route(g, speed_kmh, shift_hours, job_min, k) for k in [False, True]]
    a["action"] = np.where(
        a.unique_key.isin(new.request),
        "Proposed visit",
        np.where(a.reason == "Routine", "Capacity review", a.reason),
    )
    a["zone"] = a.latitude.astype(str) + " / " + a.longitude.astype(str)
    h = (d.reason == "Routine").sum() * (6 - review_min) * adoption_pct / 6000
    return {
        "Open": len(a),
        "Within target %": (
            round(100 * (~d[d.known].breach).mean(), 1) if d.known.any() else None
        ),
        "Age-first stops": len(old),
        "Nearest stops": len(new),
        "Released hours": round(h, 1),
        "Potential USD": round(h * hour_usd * realization_pct / 100),
    }, dict(
        Queue=a[
            [
                "unique_key",
                "complaint_type",
                "zone",
                "age_h",
                "target",
                "skill",
                "reason",
                "action",
            ]
        ],
        Proposed=new,
        Baseline=old,
        Targets=d.groupby("complaint_type")
        .agg(
            intake=("unique_key", "size"),
            known=("known", "sum"),
            late=("breach", "sum"),
            backlog=("open", "sum"),
        )
        .reset_index(),
    )
