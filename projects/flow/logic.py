import io
import shutil
import zipfile
from datetime import timedelta

import duckdb
import pandas as pd

title = "FLOW / Invoice review"
color = "#ff845e"
files = ["flow.zip"]
source = "B.F. van Dongen, BPI Challenge 2019 • https://icpmconference.org/wp-content/uploads/BPIChallenge2019CSV.zip"
note = "The model assumes one historical cohort per year. Confirm handling time in a supervised pilot. Every approval remains with the reviewer."
params = dict(
    adoption_pct=(65, 0, 100),
    touch_min=(6, 0, 60),
    review_min=(2, 0, 60),
    eur_hour=(40, 0, 200),
    realization_pct=(50, 0, 100),
    support_eur=(3000, 0, 100000),
    setup_eur=(12000, 0, 100000),
)


def build(f, out):
    db = duckdb.connect()
    if f:
        with zipfile.ZipFile(f[0]) as z, z.open("BPI_Challenge_2019.csv") as b, open(
            out / "stage.csv", "w", encoding="utf8"
        ) as dest:
            shutil.copyfileobj(io.TextIOWrapper(b, encoding="latin1"), dest, 1048576)
        db.execute(
            """create table raw as select row_number() over() seq,"eventID" eid,"case concept:name" id,"case Item Category" category,"case Document Type" doc,"event concept:name" activity,"event User" actor,try_strptime("event time:timestamp",'%d-%m-%Y %H:%M:%S.%f') ts from read_csv(?,header=true,all_varchar=true)""",
            [str(out / "stage.csv")],
        )
        (out / "stage.csv").unlink()
    else:
        rows = [
            (
                i,
                i,
                str(j),
                "3-way match",
                "Standard PO",
                a,
                "user_1" if j != 3 else "batch_1",
                pd.Timestamp("2018-01-01") + timedelta(days=k if j else k // 2),
            )
            for j in range(5)
            for k, a in enumerate(
                [
                    "Create Purchase Order Item",
                    "Record Goods Receipt",
                    "Record Invoice Receipt",
                    "Clear Invoice",
                ][: 3 if j == 2 else 4]
                + (["Record Invoice Receipt"] if j == 1 else [])
            )
            for i in [10 * j + k]
        ]
        df = pd.DataFrame(
            rows, columns="seq eid id category doc activity actor ts".split()
        )
        db.from_df(df).create("raw")
    db.execute(PathSQL)
    for n in ["events", "cases", "rejects", "pairs", "variants"]:
        db.table(n).to_parquet(str(out / (n + ".parquet")))
    n, r, c, tot = db.execute(
        "select (select count(*) from raw),(select count(*) from rejects),count(*),sum(n) from cases"
    ).fetchone()
    return dict(
        raw=n,
        rejected=r,
        accepted=tot,
        cases=c,
        period="2017–2019 event window",
        reason="Outside window or incomplete event key",
    )


PathSQL = """
create table rejects as select * from raw where ts is null or year(ts) not between 2017 and 2019 or id is null or activity is null;
create table events as select *,case when starts_with(actor,'user_') then 'user proxy' when starts_with(actor,'batch') then 'batch' else 'unknown' end kind,
lag(activity) over w prior,epoch(ts-lag(ts) over w)/3600 gap_hours
from raw anti join rejects using(seq) window w as(partition by id order by ts,seq);
create table cases as with groupset as (select id,any_value(category) category,count(*) n,count(*)-count(distinct activity) repeats,
epoch(max(ts)-min(ts))/86400 as days,string_agg(activity,' > ' order by ts,seq) as path,
countif(activity='Record Invoice Receipt' and kind='user proxy') touches,
bool_and(doc='Standard PO') standard,countif(gap_hours=0) ties
from events group by id)
select *,case when not contains(path,'Clear Invoice') then 'Open / uncertain'
when repeats>0 then 'Check repeats'
when ties=0 and standard and touches=1 and path in ('Create Purchase Order Item > Record Goods Receipt > Record Invoice Receipt > Clear Invoice','Create Purchase Order Item > Record Goods Receipt > Vendor creates invoice > Record Invoice Receipt > Clear Invoice','Create Purchase Order Item > Vendor creates invoice > Record Goods Receipt > Record Invoice Receipt > Clear Invoice') and id not in (select id from rejects where id is not null) then 'Propose routing'
else 'Control review' end decision from groupset;
create table pairs as select category,prior,activity,count(*) transitions,count(distinct id) cases,median(gap_hours) median_h,quantile_cont(gap_hours,.9) p90_h from events where prior is not null group by all order by transitions desc,category,prior,activity;
create table variants as select category,path,count(*) cases,median(days) median_days,quantile_cont(days,.9) p90_days from cases group by all order by cases desc,path,category;
"""


def decide(
    out,
    adoption_pct,
    touch_min,
    review_min,
    eur_hour,
    realization_pct,
    support_eur,
    setup_eur,
):
    d = duckdb.connect()
    for name in ["cases", "events", "pairs", "variants"]:
        d.read_parquet(str(out / (name + ".parquet"))).create_view(name)
    sql = lambda s: d.sql(s).df()
    queue = sql(
        "select decision,category,count(*) items,sum(touches) user_receipts,median(days) median_days,quantile_cont(days,.9) p90_days from cases group by all order by items desc,category,decision"
    )
    n = int(queue.loc[queue.decision == "Propose routing", "items"].sum())
    rate = adoption_pct / 100 * (touch_min - review_min) / 60
    h = n * rate
    unit = rate * eur_hour * realization_pct / 100
    net = n * unit - support_eur
    return {
        "Eligible receipts": n,
        "Baseline hours": round(n * touch_min / 60, 1),
        "Released hours": round(h, 1),
        "Net EUR / year": round(net),
        "Payback months": round(12 * setup_eur / net, 1) if net > 0 else "—",
        "Break-even items": int(-(-support_eur // unit)) if unit > 0 else "—",
        "Year one ROI %": (
            round(100 * (net - setup_eur) / (setup_eur + support_eur), 1)
            if setup_eur + support_eur
            else "—"
        ),
    }, dict(
        Routing=queue,
        Variants=sql("select * from variants limit 50"),
        Transitions=sql("select * from pairs limit 100"),
        Timeline=sql(
            "select id,ts,activity,kind,gap_hours from events semi join (select id from cases order by id limit 50) using(id) order by id,ts,seq"
        ),
        Resources=sql(
            "select kind,count(*) events from events group by kind order by kind"
        ),
    )
