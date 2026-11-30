"""Data store: Azure Blob Storage (produksi) atau folder lokal (uji/smoke test).

Struktur di container `telco-data` mengikuti arsitektur Medallion final project:
  bronze/<sumber>/date=YYYY-MM-DD/<run_id>.json      data mentah apa adanya
  silver/<dataset>/date=YYYY-MM-DD/<run_id>.parquet  data bersih (Parquet)
  gold/...                                           ringkasan siap pakai + run_log.csv
"""

import io
import os
from pathlib import Path

from .config import CONN_ENV, CONTAINER


class LocalStore:
    def __init__(self, root: str | Path):
        self.root = Path(root)
        self.kind = f"local:{self.root}"

    def put(self, path: str, data: bytes, overwrite: bool = True) -> str:
        p = self.root / path
        if p.exists() and not overwrite:
            raise FileExistsError(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        return path

    def get(self, path: str) -> bytes | None:
        p = self.root / path
        return p.read_bytes() if p.exists() else None

    def list(self, prefix: str = "") -> list[str]:
        base = self.root
        if not base.exists():
            return []
        return sorted(
            str(p.relative_to(base))
            for p in base.rglob("*")
            if p.is_file() and str(p.relative_to(base)).startswith(prefix)
        )


class AzureBlobStore:
    def __init__(self, conn_str: str, container: str = CONTAINER):
        from azure.storage.blob import BlobServiceClient

        svc = BlobServiceClient.from_connection_string(conn_str)
        self.cc = svc.get_container_client(container)
        if not self.cc.exists():
            self.cc.create_container()
        self.kind = f"azure:{svc.account_name}/{container}"

    def put(self, path: str, data: bytes, overwrite: bool = True) -> str:
        self.cc.upload_blob(path, io.BytesIO(data), overwrite=overwrite)
        return path

    def get(self, path: str) -> bytes | None:
        b = self.cc.get_blob_client(path)
        return b.download_blob().readall() if b.exists() else None

    def list(self, prefix: str = "") -> list[str]:
        return sorted(b.name for b in self.cc.list_blobs(name_starts_with=prefix))


def make_store(target: str, local_dir: str = "output"):
    if target == "azure":
        conn = os.getenv(CONN_ENV)
        if not conn:
            raise SystemExit(f"{CONN_ENV} belum di-set (GitHub Secret / environment variable).")
        return AzureBlobStore(conn)
    return LocalStore(local_dir)
