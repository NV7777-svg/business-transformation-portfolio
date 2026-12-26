import duckdb
import numpy as np
import pandas as pd
from ortools.sat.python import cp_model

title = "OPTIMA / Shift coverage"
color = "#79d3fa"
source = "NYC TLC https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"
files = ["taxi_zone_lookup.csv"] + [
    f"yellow_tripdata_2024-0{i}.parquet" for i in range(1, 4)
]
note = "Fulfilled pickups represent demand in two zones. Verify residual gaps before reducing staff. Modeled costs exclude overtime."
params = dict(
    hourly_usd=(28, 1, 100),
    utilization_pct=(80, 40, 95),
    buffer_min=(4, 0, 20),
    max_staff=(300, 1, 500),
    minimum=(2, 0, 20),
    reserve_pct=(10, 0, 60),
)


def build(f, out):
    d = duckdb.connect()
    if f:
        d.read_parquet(
            [str(x) for x in f[1:]], filename=True, file_row_number=True
        ).create_view("trips")
        d.read_csv(str(f[0])).create_view("zones")
        d.execute(
            """create table scope as select filename,file_row_number,tpep_pickup_datetime as t,tpep_dropoff_datetime as finish,PULocationID as z,DOLocationID,trip_distance,Zone,epoch(finish-t)/60 duration from trips left join zones on LocationID=PULocationID where PULocationID in (161,162)"""
        )
    else:
        d.execute(
            """create table scope as select t,t+interval 15 minute as finish,15 duration,161 z,'Test' as Zone from generate_series(timestamp '2024-01-01',timestamp '2024-03-31 23:00',interval 1 hour) s(t)"""
        )
    d.execute(
        """create table good as select * from scope where duration>0 and duration<=180 and t>='2024-01-01' and t<'2024-04-01' and (finish<'2024-03-10' or t>='2024-03-11') and Zone is not null"""
    )
    d.table("good").to_parquet(str(out / "trips.parquet"))
    d.sql("select * from scope except all select * from good").to_parquet(
        str(out / "rejects.parquet")
    )
    raw, n, minutes = d.sql(
        "select (select count(*) from scope),count(*),sum(duration) from good"
    ).fetchall()[0]
    h = d.sql(
        """select Zone,h,countif(t>=h) jobs,sum(epoch(least(finish,h+interval 1 hour)-greatest(t,h))/60) busy from good,unnest(generate_series(date_trunc('hour',t),date_trunc('hour',finish-interval 1 microsecond),interval 1 hour)) s(h) group by all"""
    ).df()
    assert h.jobs.sum() == n and abs(h.busy.sum() - minutes) < 0.01
    idx = pd.date_range("2024-01-01", "2024-04-01", freq="h", inclusive="left")
    idx = idx[idx.date != pd.Timestamp("2024-03-10").date()]
    a = (
        h.set_index(["Zone", "h"])
        .reindex(
            pd.MultiIndex.from_product(
                [sorted(h.Zone.unique()), idx], names=["zone", "hour"]
            ),
            fill_value=0,
        )
        .reset_index()
    )
    a["slot"] = a.hour.dt.dayofweek * 24 + a.hour.dt.hour
    a["block"] = a.hour.dt.hour // 4
    train = a[a.hour < "2024-02-26"]
    a = a.join(
        train.groupby("zone")
        .apply(lambda x: x.busy.sum() / max(x.jobs.sum(), 1), include_groups=False)
        .rename("service"),
        on="zone",
    )
    for col, method in [("base", "median"), ("mean", "mean")]:
        a = a.join(
            train.groupby(["zone", "slot"]).jobs.agg(method).rename(col),
            on=["zone", "slot"],
        )
    v = a[(a.hour >= "2024-02-26") & (a.hour < "2024-03-11")]
    best = min(["base", "mean"], key=lambda k: (v.jobs - v[k]).abs().mean())
    a["forecast"] = a[best]
    a["fixed"] = a.groupby("zone").base.transform("max")
    a.to_parquet(out / "hours.parquet")
    return dict(
        raw=raw,
        accepted=n,
        rejected=raw - n,
        period="Jan–Mar 2024 · test Mar 11–31",
        champion=best,
        reason="Two pickup zones only. Invalid duration, window, DST day or zone excluded",
    )


def decide(
    out, hourly_usd, utilization_pct, buffer_min, max_staff, minimum, reserve_pct
):
    history = pd.read_parquet(out / "hours.parquet")
    a = history.query("hour >= '2024-03-11'").copy()
    cap = utilization_pct * 0.6
    a["load"] = a.busy + buffer_min * a.jobs
    a["required"] = (
        np.ceil(a.forecast * (a.service + buffer_min) * (1 + reserve_pct / 100) / cap)
        .clip(lower=int(minimum))
        .astype(int)
    )
    a["fixed"] = np.ceil(a.fixed * (a.service + buffer_min) / cap).clip(
        int(minimum), int(max_staff)
    )
    a["day"] = a.hour.dt.date.astype(str)
    model = cp_model.CpModel()
    groups = ["zone", "day", "block"]
    need = a.groupby(groups).required.max()
    if minimum > max_staff:
        raise ValueError("Minimum exceeds available staff")
    variables = [
        model.new_int_var(int(min(x, max_staff)), int(max_staff), str(i))
        for i, x in enumerate(need)
    ]
    model.minimize(sum(variables))
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    status = solver.solve(model)
    assert status == cp_model.OPTIMAL
    a = a.join(
        pd.Series([solver.value(x) for x in variables], index=need.index, name="plan"),
        on=groups,
    )
    metrics = {}
    for k in ["fixed", "plan"]:
        a[k + "_gap"] = (a.load - a[k] * cap).clip(lower=0)
        metrics[k + " hours"] = int(a[k].sum())
        metrics[k + " USD"] = round(a[k].sum() * hourly_usd)
        metrics[k + " coverage %"] = (
            round(100 * (1 - a[k + "_gap"].sum() / a.load.sum()), 2)
            if a.load.sum()
            else None
        )
    metrics["Peak gap min"] = round(a.plan_gap.max())
    a["missing"] = (a.required - a.plan).clip(lower=0)
    a["hour"] = a.hour.astype(str)
    errors = []
    for zone, g in a.groupby("zone"):
        for k in ["base", "mean", "forecast"]:
            err = g[k] - g.jobs
            errors.append(
                [
                    zone,
                    k,
                    err.abs().mean(),
                    err.mean(),
                    err.abs().sum() / g.jobs.sum() if g.jobs.sum() else None,
                ]
            )
    return metrics, dict(
        Shifts=a.groupby(groups, as_index=False).agg(
            plan=("plan", "max"),
            fixed=("fixed", "max"),
            missing=("missing", "max"),
            gap_min=("plan_gap", "sum"),
        ),
        Forecast=a,
        Benchmark=benchmark(history),
        Errors=pd.DataFrame(errors, columns=["zone", "model", "MAE", "bias", "WAPE"]),
        Exceptions=a.nlargest(50, "plan_gap"),
    )


def benchmark(history):
    """Fit a recency-weighted weekly profile and calibrate errors before holdout."""
    records = []
    for zone, frame in history.groupby("zone"):
        train = frame[frame.hour < "2024-02-26"]
        v = frame[(frame.hour >= "2024-02-26") & (frame.hour < "2024-03-11")]
        test = frame[frame.hour >= "2024-03-11"]
        weighted = train.groupby("slot").jobs.apply(
            lambda s: np.average(s, weights=0.8 ** np.arange(len(s) - 1, -1, -1))
        )
        for name, profile in [
            ("Median", train.groupby("slot").jobs.median()),
            ("Mean", train.groupby("slot").jobs.mean()),
            ("Recent weeks", weighted),
        ]:
            cal = (v.jobs - v.slot.map(profile)).abs()
            radius = cal.quantile(0.90, interpolation="higher")
            err = test.slot.map(profile) - test.jobs
            records.append(
                dict(
                    zone=zone,
                    model=name,
                    validation_MAE=cal.mean(),
                    test_MAE=err.abs().mean(),
                    bias=err.mean(),
                    WAPE=err.abs().sum() / test.jobs.sum() if test.jobs.sum() else None,
                    band_jobs=radius,
                    coverage_pct=100 * (err.abs() <= radius).mean(),
                )
            )
    return pd.DataFrame(records)
