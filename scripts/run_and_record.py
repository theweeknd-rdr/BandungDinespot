#!/usr/bin/env python3
"""Runner otomatis untuk mengeksekusi perintah benchmark, mengukur waktu, dan mencatat hasil.

Fitur:
- Membuat folder run unik secara otomatis (anti-timpa).
- Menjalankan iterasi warmup (opsional) dan N iterasi pengukuran (--repeat).
- Menyimpan log stdout/stderr mentah ke benchmarks/<RUN_ID>/raw/ (otomatis di-ignore Git).
- Menghitung otomatis latency_p50_ms, latency_p95_ms, latency_mean_ms, throughput, & error_rate_pct.
- Mencatat hasil ke metadata.json, summary.md, metrics.csv, dan config.snapshot.json.
- TIDAK melakukan git add/commit/push otomatis demi keamanan; hanya menampilkan saran perintah staging.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import math
import secrets
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Impor fungsi utilitas dari new_benchmark_run.py pada folder yang sama
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from new_benchmark_run import (  # noqa: E402
    get_environment_info,
    get_git_info,
    parse_kv_pairs,
    render_summary_md,
    slugify,
    write_exclusive_text,
)


def percentile(sorted_values: list[float], pct: float) -> float:
    """Hitung persentil dengan interpolasi linier pada list yang sudah terurut."""
    if not sorted_values:
        return 0.0
    if len(sorted_values) == 1:
        return sorted_values[0]
    k = (len(sorted_values) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_values[int(k)]
    return sorted_values[f] * (c - k) + sorted_values[c] * (k - f)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Jalankan perintah benchmark N kali, ukur latensi/error otomatis, "
            "dan simpan ringkasannya ke folder run unik."
        )
    )
    parser.add_argument(
        "-n",
        "--name",
        required=True,
        help="Nama skenario atau model (mis. 'api-rekomendasi' atau 'indo-bert-infer').",
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=5,
        help="Jumlah iterasi pengukuran (default: 5).",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=1,
        help="Jumlah iterasi pemanasan sebelum diukur (default: 1).",
    )
    parser.add_argument(
        "--timeout-sec",
        type=float,
        default=300.0,
        help="Batas waktu maksimum per iterasi dalam detik (default: 300).",
    )
    parser.add_argument(
        "--base-dir",
        default="benchmarks",
        help="Direktori induk benchmark (default: benchmarks).",
    )
    parser.add_argument(
        "-p",
        "--param",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Parameter tambahan untuk dicatat di metadata (mis. -p batch_size=32).",
    )
    parser.add_argument(
        "--notes",
        default="",
        help="Catatan singkat tujuan pengujian.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Tampilkan pratinjau eksekusi tanpa menjalankan perintah atau membuat file.",
    )
    parser.add_argument(
        "command",
        nargs=argparse.REMAINDER,
        help="Perintah yang diuji setelah tanda '--', mis.: -- python uji_model.py",
    )

    args = parser.parse_args()

    cmd = list(args.command)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        print(
            "[ERROR] Sertakan perintah yang ingin di-benchmark setelah '--'.\n"
            "Contoh: python scripts/run_and_record.py -n uji-cepat --repeat 3 -- python -V",
            file=sys.stderr,
        )
        return 2
    if args.repeat < 1 or args.warmup < 0:
        print("[ERROR] --repeat minimal 1 dan --warmup minimal 0.", file=sys.stderr)
        return 2

    try:
        scenario_slug = slugify(args.name, max_len=40)
        params = parse_kv_pairs(args.param, "--param")
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    params.setdefault("command", " ".join(cmd))
    params.setdefault("repeat", args.repeat)
    params.setdefault("warmup", args.warmup)

    now_utc = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    now_local = now_utc.astimezone()
    base_dir = Path(args.base_dir).resolve()
    probe_dir = base_dir if base_dir.exists() else Path.cwd()

    git_info = get_git_info(probe_dir)
    env_info = get_environment_info(None)
    actor_slug = slugify(f"{env_info['username']}-{env_info['hostname']}", max_len=20)
    uid6 = secrets.token_hex(3)

    run_id = (
        f"{now_utc.strftime('%Y-%m-%d')}_{git_info['commit_short']}_{scenario_slug}_"
        f"{now_utc.strftime('%H%M%SZ')}-{actor_slug}-{uid6}"
    )
    run_dir = base_dir / run_id
    raw_dir = run_dir / "raw"

    if args.dry_run:
        print("=== [DRY-RUN] Tidak ada perintah yang dieksekusi & tidak ada file dibuat ===")
        print(f"Target folder : {run_dir}")
        print(f"Perintah uji  : {cmd}")
        print(f"Warmup / Uji  : {args.warmup}x warmup, {args.repeat}x iterasi diukur")
        return 0

    if run_dir.exists():
        print(f"[ERROR] Folder sudah ada: {run_dir}. Dibatalkan.", file=sys.stderr)
        return 1

    base_dir.mkdir(parents=True, exist_ok=True)
    run_dir.mkdir(parents=False, exist_ok=False)
    raw_dir.mkdir(parents=False, exist_ok=False)

    print(f"[INFO] Memulai benchmark '{scenario_slug}' -> {run_id}")
    for w in range(1, args.warmup + 1):
        print(f"  - Warmup {w}/{args.warmup} ...")
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=args.timeout_sec, check=False
        )
        write_exclusive_text(
            raw_dir / f"warmup_{w}.log",
            f"exit_code={proc.returncode}\n--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}\n",
        )

    durations_ms: list[float] = []
    failures = 0
    suite_start = time.perf_counter()

    for i in range(1, args.repeat + 1):
        t0 = time.perf_counter()
        try:
            proc = subprocess.run(
                cmd, capture_output=True, text=True, timeout=args.timeout_sec, check=False
            )
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            rc = proc.returncode
            out_txt, err_txt = proc.stdout, proc.stderr
        except subprocess.TimeoutExpired as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            rc = -1
            out_txt = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            err_txt = f"TIMEOUT setelah {args.timeout_sec} detik"

        write_exclusive_text(
            raw_dir / f"iter_{i:03d}.log",
            f"iteration={i}\nexit_code={rc}\nelapsed_ms={elapsed_ms:.3f}\n"
            f"--- STDOUT ---\n{out_txt}\n--- STDERR ---\n{err_txt}\n",
        )

        if rc == 0:
            durations_ms.append(elapsed_ms)
            print(f"  - Iterasi {i}/{args.repeat}: OK ({elapsed_ms:.2f} ms)")
        else:
            failures += 1
            print(f"  - Iterasi {i}/{args.repeat}: GAGAL exit={rc} ({elapsed_ms:.2f} ms)")

    total_wall_sec = max(time.perf_counter() - suite_start, 1e-9)
    sorted_ms = sorted(durations_ms)
    error_rate = round((failures / args.repeat) * 100.0, 2)

    if sorted_ms:
        metrics: dict[str, Any] = {
            "latency_p50_ms": round(percentile(sorted_ms, 50), 3),
            "latency_p95_ms": round(percentile(sorted_ms, 95), 3),
            "latency_mean_ms": round(statistics.fmean(sorted_ms), 3),
            "latency_min_ms": round(sorted_ms[0], 3),
            "latency_max_ms": round(sorted_ms[-1], 3),
            "throughput_req_per_sec": round(len(sorted_ms) / total_wall_sec, 3),
            "accuracy_pct": None,
            "f1_macro": None,
            "peak_memory_mb": None,
            "error_rate_pct": error_rate,
        }
        status = "completed" if failures == 0 else "failed"
    else:
        metrics = {
            "latency_p50_ms": None,
            "latency_p95_ms": None,
            "latency_mean_ms": None,
            "latency_min_ms": None,
            "latency_max_ms": None,
            "throughput_req_per_sec": 0.0,
            "accuracy_pct": None,
            "f1_macro": None,
            "peak_memory_mb": None,
            "error_rate_pct": 100.0,
        }
        status = "failed"

    metadata: dict[str, Any] = {
        "schema_version": "1.0",
        "run_id": run_id,
        "scenario_name": scenario_slug,
        "created_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "created_at_local": now_local.isoformat(),
        "status": status,
        "git": git_info,
        "environment": env_info,
        "parameters": params,
        "metrics": metrics,
        "notes": args.notes.strip(),
    }

    write_exclusive_text(
        run_dir / "metadata.json",
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
    )
    write_exclusive_text(run_dir / "summary.md", render_summary_md(metadata))
    write_exclusive_text(
        run_dir / "config.snapshot.json",
        json.dumps(params, indent=2, ensure_ascii=False) + "\n",
    )

    metric_cols = sorted(metrics.keys())
    csv_cols = [
        "run_id",
        "created_at_utc",
        "commit_short",
        "branch",
        "is_dirty",
        "scenario_name",
        "status",
        *metric_cols,
    ]
    with (run_dir / "metrics.csv").open("x", encoding="utf-8", newline="\n") as cf:
        writer = csv.DictWriter(cf, fieldnames=csv_cols, lineterminator="\n")
        writer.writeheader()
        writer.writerow(
            {
                "run_id": run_id,
                "created_at_utc": metadata["created_at_utc"],
                "commit_short": git_info["commit_short"],
                "branch": git_info["branch"],
                "is_dirty": str(git_info["is_dirty"]).lower(),
                "scenario_name": scenario_slug,
                "status": status,
                **{k: ("" if metrics[k] is None else metrics[k]) for k in metric_cols},
            }
        )

    rel_run = f"{args.base_dir.rstrip('/')}/{run_id}"
    print("\n[OK] Benchmark selesai & metadata tercatat otomatis!")
    print(f"  p50 / p95    : {metrics['latency_p50_ms']} ms / {metrics['latency_p95_ms']} ms")
    print(f"  Error rate   : {metrics['error_rate_pct']}%")
    print(f"  Log mentah   : {raw_dir} (diabaikan .gitignore)")
    print("\nSaran staging selektif (jalankan manual setelah ditinjau):")
    print(
        f'  git add "{rel_run}/metadata.json" "{rel_run}/summary.md" '
        f'"{rel_run}/metrics.csv" "{rel_run}/config.snapshot.json"'
    )
    return 0 if status == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
