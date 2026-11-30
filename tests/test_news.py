from datetime import UTC, datetime

import pandas as pd

from telco_ingest import pipeline
from telco_ingest.sources import news
from telco_ingest.storage import LocalStore


def test_skor_sentimen_arah():
    assert news.skor_sentimen("Laba Telkom naik, rekor baru") > 0
    assert news.skor_sentimen("Saham anjlok, perusahaan rugi") < 0
    assert news.skor_sentimen("Telkom mengadakan rapat umum") == 0.0
    assert -1 <= news.skor_sentimen("naik turun naik") <= 1


def test_parse_rss(load):
    xml = (pipeline.FIXTURES / "google_news_TLKM.xml").read_text()
    df = news.parse(xml, "TLKM")
    assert len(df) == 4
    assert {"kode", "waktu_terbit", "judul", "sumber", "sentimen"} <= set(df.columns)
    assert df["waktu_terbit"].notna().all()


def test_ringkasan_sentimen():
    df = pd.DataFrame(
        {
            "kode": ["TLKM", "TLKM", "ISAT"],
            "waktu_terbit": pd.to_datetime(["2026-11-24", "2026-11-25", "2026-11-25"], utc=True),
            "sentimen": [1.0, -1.0, 0.5],
        }
    )
    r = news.ringkasan(df).set_index("kode")
    assert r.loc["TLKM", "jumlah_berita_7h"] == 2
    assert r.loc["TLKM", "porsi_negatif_7h"] == 0.5


def test_pipeline_dengan_berita(tmp_path):
    store = LocalStore(tmp_path)
    h = pipeline.run(store, ["market", "fx", "news"], offline=True, now=datetime(2026, 11, 25, tzinfo=UTC))
    assert h["sumber"]["news"]["status"] == "ok"
    files = store.list()
    assert any(f.startswith("bronze/google_news/") for f in files)
    assert any(f.startswith("silver/news_scored/") for f in files)
    assert "gold/ringkasan_sentimen.csv" in files
