# tcba-cicd-telco

Pipeline ingestion data emiten telekomunikasi Indonesia (TLKM, ISAT, EXCL) dengan CI/CD GitHub Actions dan data store
Azure Blob Storage. Tema dan sumber datanya sama dengan final project TCBA Kelompok 7 (prediksi arah ROE emiten
telekomunikasi).

## Sumber data

| Sumber | Data | Modul |
|---|---|---|
| Yahoo Finance chart API | Harga harian TLKM.JK, ISAT.JK, EXCL.JK, ^JKSE (IHSG) | `sources/market.py` |
| Frankfurter (data ECB) | Kurs USD/IDR harian | `sources/fx.py` |
| Google News RSS | Judul berita TLKM, ISAT, EXCL + skor sentimen leksikon | `sources/news.py` |

## Alur

```
GitHub Actions (cron tiap 6 jam / setelah CI main sukses / manual)
  └─ python -m telco_ingest --target azure
       ├─ bronze/<sumber>/date=YYYY-MM-DD/*.json      respons API mentah
       ├─ silver/<dataset>/date=YYYY-MM-DD/*.parquet  data bersih (Parquet)
       └─ gold/latest.json, ringkasan_harga.csv, ringkasan_sentimen.csv, run_log.csv
            (Azure Storage account stcicdtelco…, container telco-data)
```

## Workflow

| File | Pemicu | Isi |
|---|---|---|
| `.github/workflows/ci.yml` | push ke semua branch, pull request ke main | lint (ruff) → test Python 3.11 & 3.12 → smoke test offline |
| `.github/workflows/ingest.yml` | `cron: "0 */6 * * *"`, setelah CI main sukses, manual | ingestion ke Azure Blob Storage |

Cron `0 */6 * * *` (UTC) = pukul 07.00, 13.00, 19.00, dan 01.00 WIB.

## Menjalankan lokal

```bash
pip install -e ".[dev]"
ruff check . && pytest
python -m telco_ingest --target local --offline     # data contoh, tanpa internet
python -m telco_ingest --target local               # data asli dari API
```

## Setup Azure (Cloud Shell)

```bash
bash scripts/setup_azure.sh    # buat storage account + container + GitHub Secret
bash scripts/lihat_hasil.sh    # lihat isi data store dan run_log.csv
```
