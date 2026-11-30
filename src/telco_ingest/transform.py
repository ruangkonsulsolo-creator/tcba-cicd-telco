"""Bronze → Silver (Parquet) → Gold (ringkasan)."""

import io
import json

import pandas as pd


def to_parquet_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    return buf.getvalue()


def to_json_bytes(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")


def ringkasan_harga(prices: pd.DataFrame) -> pd.DataFrame:
    """Gold: harga terakhir, return 1 hari, 5 hari, dan ~1 bulan (21 hari bursa) per kode."""
    rows = []
    for kode, g in prices.sort_values("tanggal").groupby("kode"):
        c = g["close"].reset_index(drop=True)

        def ret(n, c=c):
            return round((c.iloc[-1] / c.iloc[-1 - n] - 1) * 100, 2) if len(c) > n else None

        rows.append(
            {
                "kode": kode,
                "tanggal_terakhir": g["tanggal"].max().date().isoformat(),
                "close": round(float(c.iloc[-1]), 2),
                "ret_1h_pct": ret(1),
                "ret_5h_pct": ret(5),
                "ret_21h_pct": ret(21),
                "volatilitas_21h_pct": round(float(c.pct_change().tail(21).std() * 100), 2) if len(c) > 2 else None,
            }
        )
    return pd.DataFrame(rows)


def excess_return(ring: pd.DataFrame) -> pd.DataFrame:
    """Tambahkan return relatif terhadap IHSG (konsep excess return di final project)."""
    ring = ring.copy()
    if "IHSG" in set(ring["kode"]):
        ihsg = ring.set_index("kode").loc["IHSG", "ret_21h_pct"]
        ring["excess_21h_vs_ihsg_pct"] = [
            None if (k == "IHSG" or r is None or ihsg is None) else round(r - ihsg, 2)
            for k, r in zip(ring["kode"], ring["ret_21h_pct"], strict=True)
        ]
    return ring


def ringkasan_fx(fx: pd.DataFrame) -> dict:
    fx = fx.sort_values("tanggal")
    last = fx.iloc[-1]
    first = fx.iloc[0]
    return {
        "tanggal_terakhir": last["tanggal"].date().isoformat(),
        "usd_idr": float(last["usd_idr"]),
        "perubahan_periode_pct": round((last["usd_idr"] / first["usd_idr"] - 1) * 100, 2),
    }


def append_run_log(old_csv: bytes | None, row: dict) -> bytes:
    new = pd.DataFrame([row])
    if old_csv:
        old = pd.read_csv(io.BytesIO(old_csv))
        new = pd.concat([old, new], ignore_index=True)
    return new.to_csv(index=False).encode("utf-8")
