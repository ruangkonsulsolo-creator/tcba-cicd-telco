"""Kurs USD/IDR harian dari Frankfurter (data European Central Bank)."""

from datetime import date, timedelta

import pandas as pd

from .. import http
from ..config import FRANKFURTER_URLS, FX_DAYS


def fetch_raw(days: int = FX_DAYS, today: date | None = None) -> dict:
    start = (today or date.today()) - timedelta(days=days)
    err: Exception | None = None
    for url in FRANKFURTER_URLS:
        try:
            return http.get(url.format(start=start.isoformat()), params={"from": "USD", "to": "IDR"}).json()
        except Exception as e:  # coba URL cadangan
            err = e
    raise RuntimeError(f"Frankfurter tidak bisa diakses: {err}")


def parse(raw: dict) -> pd.DataFrame:
    rates = raw.get("rates") or {}
    if not rates:
        raise ValueError("Respons Frankfurter kosong")
    df = pd.DataFrame([{"tanggal": d, "usd_idr": v["IDR"]} for d, v in rates.items() if "IDR" in v])
    df["tanggal"] = pd.to_datetime(df["tanggal"])
    return df.sort_values("tanggal").reset_index(drop=True)
