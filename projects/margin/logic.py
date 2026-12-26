from datetime import timedelta

import numpy as np
import pandas as pd
from retail import files as files
from retail import ingest
from retail import source as source

title = "MARGIN / Retention economics"
color = "#bcb0ff"
note = "The contribution estimate covers retention only. Compare the offer with a randomized control group. Product pairings do not establish incremental sales."
params = dict(
    response_pct=(4, 0, 30),
    reachable_pct=(70, 0, 100),
    margin_pct=(35, 0, 100),
    contact_gbp=(1, 0, 10),
    fixed_gbp=(500, 0, 5000),
    preventable_pct=(5, 0, 50),
)


def build(f, out):
    d, q = ingest(f, out)
    risk_benchmark(d).to_parquet(out / "Risk.parquet")
    d["month"] = d.date.dt.strftime("%Y-%m")
    bridge = (
        d.groupby(["month", "country", "kind"])
        .agg(lines=("qty", "size"), GBP=("gbp", "sum"))
        .reset_index()
    )
    assert bridge.lines.sum() == len(d) and np.isclose(bridge.GBP.sum(), d.gbp.sum())
    bridge.to_parquet(out / "Bridge.parquet")
    s = d[d.kind == "sale"].copy()
    s["first"] = s.groupby("buyer").month.transform("min")
    c = s.groupby(["first", "month"]).buyer.nunique().reset_index(name="buyers")
    c["initial"] = c.groupby("first").buyers.transform("first")
    c["retained_pct"] = 100 * c.buyers / c.initial
    c.to_parquet(out / "Cohort.parquet")
    cutoff = pd.Timestamp("2011-09-01")
    train = s[s.date < cutoff]
    future = s[(s.date >= cutoff) & (s.date < cutoff + timedelta(days=90))]
    a = train.groupby("buyer").agg(
        last=("date", "max"), orders=("invoice", "nunique"), spend=("gbp", "sum")
    )
    a["recency"] = (cutoff - a["last"]).dt.days
    a["inactive"] = ~a.index.isin(future.buyer)
    a["segment"] = pd.cut(
        a.recency,
        [-1, 29, 89, 179, 9999],
        labels=["Recent", "Warm", "Win back", "Dormant"],
    )
    b = (
        a.groupby("segment", observed=True)
        .agg(
            buyers=("orders", "size"),
            orders=("orders", "sum"),
            gross=("spend", "sum"),
            inactive_rate=("inactive", "mean"),
        )
        .reset_index()
        .sort_values("gross", ascending=False)
    )
    b.to_parquet(out / "Segments.parquet")
    top = train.sku.value_counts().head(60).index

    def basket(x):
        m = (
            pd.crosstab(x.invoice, x.sku.where(x.sku.isin(top)))
            .reindex(columns=top, fill_value=0)
            .gt(0)
            .astype(float)
        )
        n = x.invoice.nunique()
        counts = m.T @ m
        freq = m.sum()
        rows = [
            (
                i,
                j,
                counts.loc[i, j] / n,
                counts.loc[i, j] / freq[i],
                counts.loc[i, j] * n / freq[i] / freq[j],
            )
            for i in top
            for j in top
            if i != j and freq[i] * freq[j] > 0
        ]
        return pd.DataFrame(
            rows, columns=["sku", "pair", "support", "confidence", "lift"]
        )

    rules = (
        basket(train)
        .query("support>=0.001 and lift>1")
        .merge(basket(future), on=["sku", "pair"], how="left", suffixes=["", "_later"])
    )
    rules.nlargest(50, "support").to_parquet(out / "Baskets.parquet")
    q["net_order"] = float(d[d.date < cutoff].gbp.sum() / train.invoice.nunique())
    pred = a.recency.ge(90)
    hit = (pred & a.inactive).sum()
    q.update(
        known_buyers=len(a),
        precision=float(hit / max(1, pred.sum())),
        recall=float(hit / max(1, a.inactive.sum())),
        base_rate=float(a.inactive.mean()),
    )
    return q


def decide(
    out,
    response_pct,
    reachable_pct,
    margin_pct,
    contact_gbp,
    fixed_gbp,
    preventable_pct,
):
    import json

    t = {
        k: pd.read_parquet(out / (k + ".parquet"))
        for k in ["Segments", "Baskets", "Cohort", "Bridge", "Risk"]
    }
    b = t["Bridge"]
    net = b.GBP.sum()
    credits = -b[b.kind == "return"].GBP.sum()
    n = t["Segments"].query("segment=='Win back'").buyers.sum() * reachable_pct / 100
    value = json.loads((out / "data_quality.json").read_text())["net_order"]
    revenue = n * value * response_pct / 100
    cost = n * contact_gbp + fixed_gbp
    t["Campaign"] = pd.DataFrame(
        [
            dict(
                increment_pct=x,
                net_GBP=n * value * x / 100,
                contribution_GBP=n * value * x / 100 * margin_pct / 100 - cost,
            )
            for x in [response_pct / 2, response_pct, 1.5 * response_pct]
        ]
    )
    return {
        "Gross GBP": round(net + credits),
        "Credits GBP": -round(credits),
        "Net GBP": round(net),
        "Modeled sales GBP": round(revenue),
        "Contribution GBP": round(revenue * margin_pct / 100 - cost),
        "Credit exposure GBP": round(credits * preventable_pct / 100),
    }, t


def risk_benchmark(d):
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import (
        average_precision_score,
        brier_score_loss,
        precision_score,
        recall_score,
    )
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    d = d[d.buyer.notna()]

    def snapshot(day):
        today = pd.Timestamp(day)
        before = d[d.date < today]
        buys = before[before.kind == "sale"]
        x = buys.groupby("buyer").agg(
            last=("date", "max"),
            orders=("invoice", "nunique"),
            gross=("gbp", "sum"),
            range_sku=("sku", "nunique"),
        )
        x["recency"] = (today - x.pop("last")).dt.days
        x["returns"] = (
            before[before.kind == "return"]
            .groupby("buyer")
            .invoice.nunique()
            .reindex(x.index, fill_value=0)
        )
        future = d[
            (d.kind == "sale")
            & (d.date >= today)
            & (d.date < today + timedelta(days=90))
        ]
        return x, (~x.index.isin(future.buyer)).astype(int)

    train, y = snapshot("2011-06-01")
    test, label = snapshot("2011-09-01")
    if len(set(y)) < 2 or len(set(label)) < 2:
        return pd.DataFrame(
            [dict(model="Insufficient class variation", buyers=len(test))]
        )
    fit = make_pipeline(
        StandardScaler(), LogisticRegression(max_iter=500, random_state=42)
    ).fit(np.log1p(train), y)
    rows = []
    for name, prob in [
        ("90-day rule", (test.recency >= 90).values.astype(float)),
        ("Logistic", fit.predict_proba(np.log1p(test))[:, 1]),
    ]:
        selected = prob >= 0.5
        top = np.argsort(-prob, kind="stable")[: int(np.ceil(len(test) * 0.10))]
        rows.append(
            dict(
                model=name,
                buyers=len(test),
                precision=precision_score(label, selected, zero_division=0),
                recall=recall_score(label, selected, zero_division=0),
                average_precision=average_precision_score(label, prob),
                Brier=brier_score_loss(label, prob),
                top_decile_lift=(
                    label[top].mean() / label.mean() if name == "Logistic" else None
                ),
            )
        )
    return pd.DataFrame(rows)
