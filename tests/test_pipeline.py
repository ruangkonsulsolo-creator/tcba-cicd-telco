import io
import json
from datetime import UTC, datetime

import pandas as pd

from telco_ingest import cli, pipeline
from telco_ingest.storage import LocalStore


def test_run_offline_lengkap(tmp_path):
    store = LocalStore(tmp_path)
    h = pipeline.run(store, ["market", "fx"], offline=True, now=datetime(2026, 11, 20, 0, 0, tzinfo=UTC))
    assert h["status"] == "ok"
    files = store.list()
    assert any(f.startswith("bronze/yahoo/date=2026-11-20/") for f in files)
    assert any(f.startswith("silver/prices/") and f.endswith(".parquet") for f in files)
    assert any(f.startswith("silver/fx/") for f in files)
    gold = json.loads(store.get("gold/latest.json"))
    assert len(gold["harga"]) == 4 and gold["kurs"]["usd_idr"] > 0


def test_dua_run_log_dua_baris(tmp_path):
    store = LocalStore(tmp_path)
    pipeline.run(store, ["market", "fx"], offline=True, now=datetime(2026, 11, 20, 0, tzinfo=UTC))
    pipeline.run(store, ["market", "fx"], offline=True, now=datetime(2026, 11, 20, 6, tzinfo=UTC))
    log = pd.read_csv(io.BytesIO(store.get("gold/run_log.csv")))
    assert list(log["run_id"]) == ["20261120T000000Z", "20261120T060000Z"]


def test_satu_sumber_gagal_status_sebagian(tmp_path, monkeypatch):
    def boom():
        raise RuntimeError("API mati")

    orig = pipeline._offline_fetchers
    monkeypatch.setattr(pipeline, "_offline_fetchers", lambda: {**orig(), "fx": boom})
    h = pipeline.run(LocalStore(tmp_path), ["market", "fx"], offline=True)
    assert h["status"] == "sebagian"
    assert h["sumber"]["fx"]["status"] == "gagal"


def test_cli_menulis_step_summary(tmp_path, monkeypatch):
    summ = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summ))
    rc = cli.main(["--target", "local", "--local-dir", str(tmp_path / "out"), "--offline"])
    assert rc == 0
    assert "status **ok**" in summ.read_text()
