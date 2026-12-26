import numpy as np
import pandas as pd
from retail import files as files
from retail import ingest
from retail import source as source

title = "STOCKIQ / Replenishment"
color = "#d4df78"
note = "The simulation pools retail sales across locations. Verify supplier terms and cash limits before changing order sizes."
params = dict(
    lead_days=(3, 1, 10),
    pack=(6, 1, 48),
    minimum=(12, 1, 100),
    safety_z=(1.65, 0, 3),
    cost_pct=(55, 5, 95),
    annual_carry_pct=(24, 0, 60),
    order_gbp=(3, 0, 30),
    start_days=(7, 0, 30),
)


def build(f, out):
    d, q = ingest(f, out)
    s = d.query("kind=='sale' and date>='2011-01-01' and date<'2011-12-01'").copy()
    train = s[s.date < "2011-10-01"]
    top = train.groupby("sku").invoice.nunique().nlargest(100).index
    days = pd.date_range("2011-01-01", "2011-11-30")
    a = (
        s.groupby([s.date.dt.normalize(), "sku"])
        .qty.sum()
        .unstack()
        .reindex(index=days, columns=top)
        .fillna(0)
    )
    a.to_parquet(out / "daily.parquet")
    train.groupby("sku").price.median().reindex(top).to_frame().to_parquet(
        out / "prices.parquet"
    )
    q.update(series=len(top), period="2011 · October validation · November replay")
    return q


def simulate(x, price, forecast, lead, pack, minimum, z, start):
    stock = start.copy()
    due = np.zeros((30 + lead, len(price)))
    ledger = []
    for i, (date, demand) in enumerate(x.iloc[-30:].iterrows()):
        y = demand.to_numpy()
        mu = forecast.loc[date].values
        sd = x.loc[x.index < date].tail(28).std().values
        target = np.ceil(mu * lead + z * sd * np.sqrt(lead))
        gap = target - stock - due[i:].sum(axis=0)
        order = np.where(gap > 0, np.ceil(np.maximum(gap, minimum) / pack) * pack, 0)
        due[i + lead] += order
        sold = np.minimum(stock + due[i], y)
        end = stock + due[i] - sold
        ledger.append(
            pd.DataFrame(
                dict(
                    day=str(date.date()),
                    sku=x.columns,
                    opening=stock,
                    arrivals=due[i],
                    order=order,
                    demand=y,
                    sold=sold,
                    lost=y - sold,
                    end=end,
                    pending=due[i + 1 :].sum(axis=0),
                    price=price,
                )
            )
        )
        stock = end
    return pd.concat(ledger, ignore_index=True)


def decide(
    out,
    lead_days,
    pack,
    minimum,
    safety_z,
    cost_pct,
    annual_carry_pct,
    order_gbp,
    start_days,
):
    x = pd.read_parquet(out / "daily.parquet")
    price = pd.read_parquet(out / "prices.parquet").price.values
    base = x.iloc[:-61].mean()
    fixed = x * 0 + base
    models = {
        "Week": x.shift(7),
        "Rolling": x.shift(1).rolling(28).mean(),
        "Fixed": fixed,
        "Weekday median": pd.concat(
            [x.shift(k) for k in (7, 14, 21, 28)], keys=[1, 2, 3, 4]
        )
        .groupby(level=1)
        .median(),
        "Smoothed": x.shift(1).ewm(span=14, adjust=False).mean(),
    }
    scores = []
    for k, f in models.items():
        e = f - x
        for stage, idx in [("validation", slice(-61, -30)), ("test", slice(-30, None))]:
            err = e.iloc[idx].values
            y = x.iloc[idx].values.sum()
            scores.append(
                [
                    k,
                    stage,
                    abs(err).mean(),
                    err.mean(),
                    abs(err).sum() / y if y else None,
                ]
            )
    score = pd.DataFrame(scores, columns=["model", "window", "MAE", "bias", "WAPE"])
    best = (
        score.query("window=='validation' and model in ['Week','Rolling']")
        .sort_values("MAE")
        .iloc[0]
        .model
    )
    winner = score.query("window=='validation'").sort_values("MAE").iloc[0].model
    results = []
    paths = {}
    for name, f, z in [
        ("Fixed", fixed, 1),
        ("Proposed", models[best], safety_z),
        ("Lean", models[best], 0.5),
        ("Buffer", models[best], 2.5),
        ("Challenger", models[winner], safety_z),
    ]:
        a = simulate(
            x,
            price,
            f,
            int(lead_days),
            int(pack),
            int(minimum),
            z,
            np.ceil(base.values * start_days),
        )
        assert (a.opening + a.arrivals == a.sold + a.end).all() and a.end.min() >= 0
        capital = (a.end * a.price).sum() * cost_pct / 100 / 30
        holding = capital * annual_carry_pct / 100 * 30 / 365
        orders = int((a.order > 0).sum())
        fill = 100 * a.sold.sum() / a.demand.sum() if a.demand.sum() else None
        results.append(
            dict(
                policy=name,
                forecast=(
                    winner
                    if name == "Challenger"
                    else ("Fixed" if name == "Fixed" else best)
                ),
                fill_pct=fill,
                capital=capital,
                holding=holding,
                orders=orders,
                labor_h=orders * 4 / 60,
                stockout_days=int((a.lost > 0).sum()),
                lost_margin=(a.lost * a.price).sum() * (1 - cost_pct / 100),
                contribution=(a.sold * a.price).sum() * (1 - cost_pct / 100)
                - holding
                - orders * order_gbp,
            )
        )
        paths[name] = a
    b, c = results[:2]
    plan = paths["Proposed"]
    # Simulate demand risk prior to observing each day. Calibrate only on October.
    residual = (
        (x - models[best])
        .iloc[-61:-30]
        .quantile(0.9, interpolation="higher")
        .clip(lower=0)
    )
    plan["forecast_units"] = models[best].iloc[-30:].values.ravel()
    plan["stress_units"] = plan.forecast_units + plan.sku.map(residual)
    plan["at_risk"] = plan.stress_units > (plan.opening + plan.arrivals)
    valid = c["fill_pct"] is not None and c["fill_pct"] >= b["fill_pct"]
    return {
        "Fixed fill %": round(b["fill_pct"] or 0, 2),
        "Proposed fill %": round(c["fill_pct"] or 0, 2),
        "Capital diff GBP": round(b["capital"] - c["capital"]),
        "Carry diff GBP": round(b["holding"] - c["holding"]),
        "Service gate": "Pass" if valid else "Hold",
    }, dict(
        Orders=plan[plan.order > 0].sort_values(["day", "sku"]),
        Frontier=pd.DataFrame(results),
        Ledger=plan,
        Fixed=paths["Fixed"],
        Errors=score,
    )
