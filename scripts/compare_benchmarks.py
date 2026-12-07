#!/usr/bin/env python3
"""Skrip read-only untuk membandingkan metadata hasil benchmark lintas run.

Menghasilkan tabel Markdown di terminal agar mudah disalin ke laporan atau deskripsi PR.
Tidak mengubah file apa pun dan tidak memanggil perintah Git.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


KEY_METRICS = [
    "latency_p50_ms",
    "latency_p95_ms",
    "throughput_req_per_sec",
    "accuracy_pct",
    "f1_macro",
    "peak_memory_mb",
]


def fmt_val(val: Any) -> str:
    if val is None or val == "":
        return "-"
    return str(val)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bandingkan metadata.json seluruh run di folder benchmarks secara read-only."
    )
    parser.add_argument(
        "--base-dir",
        default="benchmarks",
        help="Direktori induk benchmark (default: benchmarks).",
    )
    parser.add_argument(
        "--filter",
        default="",
        help="Filter nama skenario atau commit (opsional).",
    )
    args = parser.parse_args()

    base_dir = Path(args.base_dir)
    if not base_dir.is_dir():
        print(f"[ERROR] Direktori tidak ditemukan: {base_dir}", file=sys.stderr)
        return 1

    records: list[dict[str, Any]] = []
    for meta_path in sorted(base_dir.glob("*/metadata.json")):
        try:
            data = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[PERINGATAN] Gagal membaca {meta_path}: {exc}", file=sys.stderr)
            continue

        keyword = args.filter.strip().lower()
        haystack = f"{data.get('run_id', '')} {data.get('scenario_name', '')}".lower()
        if keyword and keyword not in haystack:
            continue
        records.append(data)

    if not records:
        print("Belum ada data metadata.json yang cocok untuk dibandingkan.")
        return 0

    records.sort(key=lambda r: r.get("created_at_utc", ""))

    headers = [
        "Tanggal (UTC)",
        "Commit",
        "Skenario",
        "Mesin",
        "Status",
        "p50 (ms)",
        "p95 (ms)",
        "Req/s",
        "Acc (%)",
        "F1",
        "RAM Peak (MB)",
    ]
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join([":---"] * 5 + ["---:"] * 6) + " |")

    for rec in records:
        git = rec.get("git", {})
        env = rec.get("environment", {})
        met = rec.get("metrics", {})
        row = [
            fmt_val(rec.get("created_at_utc")),
            f"`{fmt_val(git.get('commit_short'))}`",
            f"`{fmt_val(rec.get('scenario_name'))}`",
            fmt_val(env.get("hostname")),
            fmt_val(rec.get("status")),
            *[fmt_val(met.get(k)) for k in KEY_METRICS],
        ]
        print("| " + " | ".join(row) + " |")

    return 0


if __name__ == "__main__":
    sys.exit(main())
