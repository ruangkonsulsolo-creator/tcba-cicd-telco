import io

import pandas as pd

from telco_ingest import transform
from telco_ingest.sources import market


def _prices(load):
    return pd.concat([market.parse(load(f"yahoo_{k}.json"), k) for k in ["TLKM", "ISAT", "EXCL", "IHSG"]])


def test_ringkasan_harga(load):
    ring = transform.ringkasan_harga(_prices(load))
    assert set(ring["kode"]) == {"TLKM", "ISAT", "EXCL", "IHSG"}
    assert ring["close"].gt(0).all()
    assert ring["ret_21h_pct"].notna().all()


def test_excess_return_vs_ihsg(load):
    ring = transform.excess_return(transform.ringkasan_harga(_prices(load)))
    r = ring.set_index("kode")
    assert pd.isna(r.loc["IHSG", "excess_21h_vs_ihsg_pct"])
    exp = round(r.loc["TLKM", "ret_21h_pct"] - r.loc["IHSG", "ret_21h_pct"], 2)
    assert r.loc["TLKM", "excess_21h_vs_ihsg_pct"] == exp


def test_parquet_roundtrip(load):
    df = _prices(load)
    back = pd.read_parquet(io.BytesIO(transform.to_parquet_bytes(df)))
    assert len(back) == len(df)


def test_run_log_bertambah():
    a = transform.append_run_log(None, {"run_id": "1", "status": "ok"})
    b = transform.append_run_log(a, {"run_id": "2", "status": "ok"})
    assert len(pd.read_csv(io.BytesIO(b))) == 2
