import pandas as pd
import pytest

from telco_ingest import http
from telco_ingest.sources import fx, market


def test_parse_yahoo_rapi(load):
    df = market.parse(load("yahoo_TLKM.json"), "TLKM")
    assert list(df.columns) == ["tanggal", "kode", "open", "high", "low", "close", "volume"]
    assert df["close"].notna().all()  # hari dengan close kosong dibuang
    assert df["tanggal"].is_monotonic_increasing
    assert (df["kode"] == "TLKM").all()
    assert df["volume"].dtype == "int64"


def test_parse_yahoo_kosong_error():
    with pytest.raises(ValueError):
        market.parse({"chart": {"result": []}}, "TLKM")


def test_parse_frankfurter(load):
    df = fx.parse(load("frankfurter.json"))
    assert {"tanggal", "usd_idr"} <= set(df.columns)
    assert df["usd_idr"].between(10_000, 25_000).all()
    assert pd.api.types.is_datetime64_any_dtype(df["tanggal"])


def test_http_retry_lalu_berhasil(monkeypatch):
    calls = {"n": 0}

    class R:
        def __init__(self, code):
            self.status_code = code

        def raise_for_status(self):
            pass

    def fake_get(*a, **k):
        calls["n"] += 1
        return R(429 if calls["n"] < 2 else 200)

    monkeypatch.setattr(http.requests, "get", fake_get)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    assert http.get("https://contoh").status_code == 200
    assert calls["n"] == 2


def test_http_menyerah_setelah_retry(monkeypatch):
    class R:
        status_code = 503

    monkeypatch.setattr(http.requests, "get", lambda *a, **k: R())
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError):
        http.get("https://contoh", retries=2)
