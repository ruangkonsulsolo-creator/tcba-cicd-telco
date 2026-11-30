"""Command line: python -m telco_ingest --target azure|local [--offline] [--sources market,fx]."""

import argparse
import json
import os
import sys

from . import pipeline
from .storage import make_store

DEFAULT_SOURCES = "market,fx,news"


def summary_markdown(h: dict) -> str:
    lines = [
        f"### Ingestion {h['run_id']} — status **{h['status']}**",
        "",
        f"Data store: `{h['store']}` · {len(h['files'])} file · {h['durasi_detik']} detik",
        "",
        "| Sumber | Status | Baris |",
        "|---|---|---|",
    ]
    for k, v in h["sumber"].items():
        lines.append(f"| {k} | {v['status']} | {v.get('baris', v.get('error', ''))} |")
    lines += ["", "<details><summary>Daftar file</summary>", "", *[f"- `{f}`" for f in h["files"]], "", "</details>"]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="telco-ingest")
    ap.add_argument("--target", choices=["azure", "local"], default="local")
    ap.add_argument("--local-dir", default="output")
    ap.add_argument("--sources", default=os.getenv("INGEST_SOURCES", DEFAULT_SOURCES))
    ap.add_argument("--offline", action="store_true", help="pakai data contoh di tests/fixtures (tanpa internet)")
    a = ap.parse_args(argv)

    store = make_store(a.target, a.local_dir)
    h = pipeline.run(store, [s.strip() for s in a.sources.split(",") if s.strip()], offline=a.offline)
    print(json.dumps({k: v for k, v in h.items() if k != "files"}, indent=2, ensure_ascii=False))
    print(f"{len(h['files'])} file ditulis ke {h['store']}")
    step = os.getenv("GITHUB_STEP_SUMMARY")
    if step:
        with open(step, "a", encoding="utf-8") as f:
            f.write(summary_markdown(h) + "\n")
    return 1 if h["status"] == "gagal" else 0


if __name__ == "__main__":
    sys.exit(main())
