"""Orkestrasi satu run ingestion: ambil → simpan Bronze → bersihkan ke Silver → ringkas ke Gold."""

import json
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from . import transform
from .sources import fx, market, news

FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures"


def _offline_fetchers() -> dict[str, Callable]:
    """Sumber palsu dari file contoh, untuk smoke test tanpa internet."""

    def load(name):
        return json.loads((FIXTURES / name).read_text())

    return {
        "market": lambda: {k: load(f"yahoo_{k}.json") for k in ["TLKM", "ISAT", "EXCL", "IHSG"]},
        "fx": lambda: load("frankfurter.json"),
        "news": lambda: {k: (FIXTURES / f"google_news_{k}.xml").read_text() for k in ["TLKM", "ISAT", "EXCL"]},
    }


def _online_fetchers() -> dict[str, Callable]:
    return {"market": market.fetch_all, "fx": fx.fetch_raw, "news": news.fetch_all}


def run(store, sources: list[str], offline: bool = False, now: datetime | None = None) -> dict:
    now = now or datetime.now(UTC)
    run_id = now.strftime("%Y%m%dT%H%M%SZ")
    day = now.strftime("%Y-%m-%d")
    fetchers = _offline_fetchers() if offline else _online_fetchers()
    t0 = time.time()
    hasil = {
        "run_id": run_id,
        "waktu_utc": now.isoformat(timespec="seconds"),
        "store": store.kind,
        "sumber": {},
        "files": [],
    }
    gold: dict = {"run_id": run_id, "dibuat_utc": now.isoformat(timespec="seconds")}

    def put(path, data):
        hasil["files"].append(store.put(path, data))

    # ---------------- market ----------------
    if "market" in sources:
        try:
            raws = fetchers["market"]()
            frames = []
            for kode, raw in raws.items():
                put(f"bronze/yahoo/date={day}/{kode}_{run_id}.json", transform.to_json_bytes(raw))
                frames.append(market.parse(raw, kode))
            prices = pd.concat(frames, ignore_index=True)
            put(f"silver/prices/date={day}/{run_id}.parquet", transform.to_parquet_bytes(prices))
            ring = transform.excess_return(transform.ringkasan_harga(prices))
            put("gold/ringkasan_harga.csv", ring.to_csv(index=False).encode())
            put(f"gold/history/ringkasan_harga_{run_id}.csv", ring.to_csv(index=False).encode())
            gold["harga"] = ring.to_dict(orient="records")
            hasil["sumber"]["market"] = {"status": "ok", "baris": len(prices)}
        except Exception as e:
            hasil["sumber"]["market"] = {"status": "gagal", "error": str(e)[:300]}

    # ---------------- fx ----------------
    if "fx" in sources:
        try:
            raw = fetchers["fx"]()
            put(f"bronze/frankfurter/date={day}/usd_idr_{run_id}.json", transform.to_json_bytes(raw))
            kurs = fx.parse(raw)
            put(f"silver/fx/date={day}/{run_id}.parquet", transform.to_parquet_bytes(kurs))
            gold["kurs"] = transform.ringkasan_fx(kurs)
            hasil["sumber"]["fx"] = {"status": "ok", "baris": len(kurs)}
        except Exception as e:
            hasil["sumber"]["fx"] = {"status": "gagal", "error": str(e)[:300]}

    _extra_sources(store, sources, fetchers, day, run_id, hasil, gold, put)

    # ---------------- gold + log ----------------
    put("gold/latest.json", transform.to_json_bytes(gold))
    ok = [k for k, v in hasil["sumber"].items() if v["status"] == "ok"]
    hasil["status"] = "ok" if len(ok) == len(hasil["sumber"]) else ("sebagian" if ok else "gagal")
    hasil["durasi_detik"] = round(time.time() - t0, 2)
    log_row = {
        "run_id": run_id,
        "waktu_utc": hasil["waktu_utc"],
        "status": hasil["status"],
        "sumber_ok": "+".join(ok),
        "jumlah_file": len(hasil["files"]) + 1,
        "durasi_detik": hasil["durasi_detik"],
        "pemicu": _trigger(),
    }
    put("gold/run_log.csv", transform.append_run_log(store.get("gold/run_log.csv"), log_row))
    return hasil


def _extra_sources(store, sources, fetchers, day, run_id, hasil, gold, put):
    """Sumber ke-3: berita emiten (Google News RSS) + skor sentimen."""
    if "news" not in sources:
        return
    try:
        raws = fetchers["news"]()
        frames = []
        for kode, xml_text in raws.items():
            put(f"bronze/google_news/date={day}/{kode}_{run_id}.xml", xml_text.encode("utf-8"))
            frames.append(news.parse(xml_text, kode))
        berita = pd.concat(frames, ignore_index=True)
        put(f"silver/news_scored/date={day}/{run_id}.parquet", transform.to_parquet_bytes(berita))
        ring = news.ringkasan(berita)
        put("gold/ringkasan_sentimen.csv", ring.to_csv(index=False).encode())
        gold["sentimen"] = ring.to_dict(orient="records")
        hasil["sumber"]["news"] = {"status": "ok", "baris": len(berita)}
    except Exception as e:
        hasil["sumber"]["news"] = {"status": "gagal", "error": str(e)[:300]}


def _trigger() -> str:
    import os

    return os.getenv("GITHUB_EVENT_NAME", "manual")
