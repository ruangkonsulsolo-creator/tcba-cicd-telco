"""Konfigurasi sumber data. Sama dengan sumber yang dipakai final project."""

import os

# Saham emiten telekomunikasi + IHSG (Yahoo Finance)
TICKERS = {
    "TLKM": "TLKM.JK",
    "ISAT": "ISAT.JK",
    "EXCL": "EXCL.JK",
    "IHSG": "^JKSE",
}
EMITEN = ["TLKM", "ISAT", "EXCL"]

# Rentang data yang diambil per run
PRICE_RANGE = os.getenv("PRICE_RANGE", "3mo")
FX_DAYS = int(os.getenv("FX_DAYS", "90"))

YAHOO_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
FRANKFURTER_URLS = [
    "https://api.frankfurter.dev/v1/{start}..",
    "https://api.frankfurter.app/{start}..",
]

HTTP_TIMEOUT = 30
USER_AGENT = "Mozilla/5.0 (compatible; telco-ingest/1.0; +https://github.com)"

# Data store
CONTAINER = os.getenv("AZURE_CONTAINER", "telco-data")
CONN_ENV = "AZURE_STORAGE_CONNECTION_STRING"
