"""Judul berita emiten dari Google News RSS + skor sentimen leksikon bahasa Indonesia.

Skor per judul = (jumlah kata positif - jumlah kata negatif) / jumlah kata bersentimen, rentang -1..1.
"""

import re
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

import pandas as pd

from .. import http
from ..config import NEWS_QUERIES, NEWS_URL

POSITIF = {
    "naik",
    "melonjak",
    "menguat",
    "tumbuh",
    "pertumbuhan",
    "laba",
    "untung",
    "rekor",
    "positif",
    "ekspansi",
    "meningkat",
    "kenaikan",
    "lonjakan",
    "surplus",
    "dividen",
    "investasi",
    "kerja sama",
    "kerjasama",
    "berhasil",
    "unggul",
    "akuisisi",
    "efisiensi",
    "optimistis",
    "optimis",
    "bullish",
    "tertinggi",
    "melesat",
    "rebound",
    "membaik",
    "solid",
    "cuan",
    "profit",
    "buyback",
    "inovasi",
    "peluncuran",
    "meluncurkan",
}
NEGATIF = {
    "turun",
    "anjlok",
    "melemah",
    "rugi",
    "kerugian",
    "merosot",
    "negatif",
    "penurunan",
    "jatuh",
    "terkoreksi",
    "koreksi",
    "gangguan",
    "denda",
    "sanksi",
    "gugatan",
    "pailit",
    "phk",
    "utang",
    "beban",
    "tertekan",
    "pesimistis",
    "bearish",
    "terendah",
    "ambles",
    "longsor",
    "boncos",
    "defisit",
    "krisis",
    "masalah",
    "kebocoran",
    "peretasan",
    "diretas",
    "down",
    "lesu",
    "susut",
    "menyusut",
    "tekanan",
}


def skor_sentimen(teks: str) -> float:
    t = teks.lower()
    kata = re.findall(r"[a-z]+", t)
    pos = sum(1 for k in kata if k in POSITIF) + sum(1 for f in ("kerja sama",) if f in t)
    neg = sum(1 for k in kata if k in NEGATIF)
    return 0.0 if pos + neg == 0 else round((pos - neg) / (pos + neg), 3)


def fetch_raw(kode: str) -> str:
    return http.get(NEWS_URL, params={"q": NEWS_QUERIES[kode], "hl": "id", "gl": "ID", "ceid": "ID:id"}).text


def parse(xml_text: str, kode: str) -> pd.DataFrame:
    root = ET.fromstring(xml_text)
    rows = []
    for it in root.iter("item"):
        judul = (it.findtext("title") or "").strip()
        if not judul:
            continue
        sumber = it.findtext("source") or ""
        tgl = it.findtext("pubDate")
        try:
            waktu = parsedate_to_datetime(tgl).astimezone(tz=None) if tgl else None
        except (TypeError, ValueError):
            waktu = None
        rows.append(
            {
                "kode": kode,
                "waktu_terbit": pd.Timestamp(waktu).tz_convert("UTC") if waktu else pd.NaT,
                "judul": judul,
                "sumber": sumber,
                "tautan": it.findtext("link") or "",
                "sentimen": skor_sentimen(judul),
            }
        )
    df = pd.DataFrame(rows, columns=["kode", "waktu_terbit", "judul", "sumber", "tautan", "sentimen"])
    return df.drop_duplicates(subset=["judul"]).reset_index(drop=True)


def ringkasan(df: pd.DataFrame, hari: int = 7) -> pd.DataFrame:
    """Gold: rata-rata sentimen dan jumlah berita 7 hari terakhir per emiten."""
    if df.empty:
        return pd.DataFrame(columns=["kode", "jumlah_berita_7h", "sentimen_rata2_7h", "porsi_negatif_7h"])
    batas = df["waktu_terbit"].max() - pd.Timedelta(days=hari)
    d = df[df["waktu_terbit"] >= batas]
    g = d.groupby("kode")["sentimen"]
    out = pd.DataFrame(
        {
            "jumlah_berita_7h": g.size(),
            "sentimen_rata2_7h": g.mean().round(3),
            "porsi_negatif_7h": g.apply(lambda s: round(float((s < 0).mean()), 3)),
        }
    ).reset_index()
    return out


def fetch_all() -> dict[str, str]:
    return {kode: fetch_raw(kode) for kode in NEWS_QUERIES}
