import hashlib
import io
import zipfile

import numpy as np
import pandas as pd

files = ["retail.zip"]
source = "D. Chen • UCI Online Retail II • CC BY 4.0 https://doi.org/10.24432/C5CG6D"


def ingest(f, out):
    if f:
        with zipfile.ZipFile(f[0]) as z:
            sheets = pd.read_excel(
                io.BytesIO(
                    z.read(next(x for x in z.namelist() if x.endswith(".xlsx")))
                ),
                engine="calamine",
                sheet_name=None,
            )
        assert len(sheets) == 2
        d = pd.concat(sheets, names=["sheet", "line"]).reset_index()
    else:
        d = pd.DataFrame(
            [
                (
                    str(i),
                    str(10000 + j),
                    "Sample",
                    1 if i % 11 else -1,
                    t,
                    4,
                    None if i % 7 == 0 else i % 31,
                    "UK",
                )
                for i, t in enumerate(pd.date_range("2009-12-01", "2011-12-09"))
                for j in range(4)
                if i % (j + 2) != 1
            ],
            columns=[
                "Invoice",
                "StockCode",
                "Description",
                "Quantity",
                "InvoiceDate",
                "Price",
                "Customer ID",
                "Country",
            ],
        )
    d = d.rename(
        columns={
            "Invoice": "invoice",
            "StockCode": "sku",
            "Quantity": "qty",
            "InvoiceDate": "date",
            "Price": "price",
            "Customer ID": "buyer",
            "Country": "country",
        }
    )
    d["Description"] = d["Description"].astype("string")
    d.sku = d.sku.astype(str)
    d.invoice = d.invoice.astype(str)
    d.buyer = d.buyer.map(
        {
            x: hashlib.sha256(str(x).encode()).hexdigest()[:16]
            for x in d.buyer.dropna().unique()
        }
    )
    d["duplicate_like"] = d.duplicated(
        ["invoice", "sku", "qty", "date", "price", "buyer", "country"]
    )
    bad = (
        d[["date", "price", "qty", "country"]].isna().any(axis=1)
        | d.invoice.isin(["nan", ""])
        | d.sku.isin(["nan", ""])
    )
    d[bad].to_parquet(out / "rejects.parquet")
    raw = len(d)
    d = d[~bad].copy()
    d["kind"] = np.select(
        [
            ~d.sku.str.match(r"^\d{5}[A-Za-z]*$"),
            d.price <= 0,
            (d.qty < 0) | d.invoice.str.startswith("C"),
            d.qty > 0,
        ],
        ["other", "invalid price", "return", "sale"],
        "adjustment",
    )
    d["gbp"] = np.select(
        [d.kind == "sale", d.kind == "return"],
        [d.price * d.qty, -abs(d.price * d.qty)],
        0,
    )
    d.to_parquet(out / "lines.parquet")
    return d, dict(
        raw=raw,
        accepted=len(d),
        rejected=int(bad.sum()),
        period=str(d.date.min().date()) + " – " + str(d.date.max().date()),
        duplicate_like=int(d.duplicate_like.sum()),
        missing_buyer=int(d.buyer.isna().sum()),
    )
