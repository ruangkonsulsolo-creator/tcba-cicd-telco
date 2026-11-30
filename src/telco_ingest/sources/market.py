"""Harga harian saham TLKM, ISAT, EXCL dan IHSG dari Yahoo Finance (chart API)."""

import pandas as pd

from .. import http
from ..config import PRICE_RANGE, TICKERS, YAHOO_URL


def fetch_raw(symbol: str, rng: str = PRICE_RANGE) -> dict:
    err: Exception | None = None
    for host in ("query1", "query2"):  # host cadangan kalau satu dibatasi (429)
        try:
            url = YAHOO_URL.replace("query1", host).format(symbol=symbol)
            return http.get(url, params={"range": rng, "interval": "1d"}).json()
        except Exception as e:
            err = e
    raise RuntimeError(f"Yahoo tidak bisa diakses untuk {symbol}: {err}")


def parse(raw: dict, kode: str) -> pd.DataFrame:
    """Ubah JSON chart Yahoo menjadi tabel harian yang rapi."""
    result = (raw.get("chart") or {}).get("result") or []
    if not result:
        raise ValueError(f"Respons Yahoo untuk {kode} kosong")
    res = result[0]
    ts = res.get("timestamp") or []
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame(
        {
            "tanggal": pd.to_datetime(ts, unit="s", utc=True).tz_convert("Asia/Jakarta").date,
            "kode": kode,
            "open": q.get("open"),
            "high": q.get("high"),
            "low": q.get("low"),
            "close": q.get("close"),
            "volume": q.get("volume"),
        }
    )
    df = df.dropna(subset=["close"]).drop_duplicates(subset=["tanggal"], keep="last")
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    df["volume"] = df["volume"].fillna(0).astype("int64")
    return df.reset_index(drop=True)


def fetch_all() -> dict[str, dict]:
    """Kembalikan {kode: raw_json} untuk semua ticker."""
    return {kode: fetch_raw(sym) for kode, sym in TICKERS.items()}
