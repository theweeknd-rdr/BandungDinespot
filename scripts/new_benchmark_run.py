#!/usr/bin/env python3
"""Helper aman untuk membuat direktori run benchmark baru yang unik.

Jaminan keamanan:
- Hanya membaca informasi Git secara read-only (rev-parse & status --porcelain).
- TIDAK PERNAH menjalankan git add, commit, push, fetch, pull, atau menghapus file.
- TIDAK PERNAH menimpa folder/file yang sudah ada (menggunakan exist_ok=False & mode='x').
- Kompatibel dengan Windows (Git Bash / PowerShell / CMD), Linux, dan macOS.
"""

from __future__ import annotations

import argparse
import csv
import ctypes
import datetime as dt
import getpass
import json
import os
import platform
import re
import secrets
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any


DEFAULT_METRIC_KEYS = [
    "latency_p50_ms",
    "latency_p95_ms",
    "throughput_req_per_sec",
    "accuracy_pct",
    "f1_macro",
    "peak_memory_mb",
    "error_rate_pct",
]


def slugify(text: str, max_len: int = 40) -> str:
    """Ubah teks menjadi slug aman [a-z0-9-] tanpa karakter path berbahaya."""
    cleaned = text.strip().lower()
    cleaned = re.sub(r"[^a-z0-9]+", "-", cleaned)
    cleaned = cleaned.strip("-")
    if not cleaned:
        raise ValueError(f"Nama tidak valid setelah sanitasi: {text!r}")
    return cleaned[:max_len].rstrip("-")


def parse_scalar(raw: str) -> str | int | float | bool | None:
    """Konversi nilai CLI KEY=VALUE ke tipe primitif JSON yang sesuai."""
    low = raw.strip().lower()
    if low == "null" or low == "none":
        return None
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return int(raw)
    except ValueError:
        pass
    try:
        return float(raw)
    except ValueError:
        return raw


def parse_kv_pairs(pairs: list[str], flag_name: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for item in pairs:
        if "=" not in item:
            raise ValueError(
                f"Format {flag_name} tidak valid ({item!r}). Gunakan format KEY=VALUE."
            )
        key, val = item.split("=", 1)
        key = key.strip()
        if not re.match(r"^[A-Za-z0-9_.-]+$", key):
            raise ValueError(
                f"Nama key {key!r} pada {flag_name} hanya boleh berisi huruf, angka, '_', '.', atau '-'."
            )
        result[key] = parse_scalar(val.strip())
    return result


def run_readonly_cmd(cmd: list[str], cwd: Path | None = None) -> str | None:
    """Jalankan perintah read-only dengan timeout singkat; kembalikan None bila gagal."""
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def get_git_info(target_dir: Path) -> dict[str, Any]:
    """Baca commit hash, branch, dan status dirty secara read-only."""
    commit_full = run_readonly_cmd(["git", "rev-parse", "HEAD"], cwd=target_dir)
    if not commit_full:
        return {
            "commit_hash": "nogit",
            "commit_short": "nogit",
            "branch": "nogit",
            "is_dirty": False,
        }

    commit_short = (
        run_readonly_cmd(["git", "rev-parse", "--short=7", "HEAD"], cwd=target_dir)
        or commit_full[:7]
    )
    branch = (
        run_readonly_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=target_dir)
        or "detached-head"
    )
    porcelain = run_readonly_cmd(["git", "status", "--porcelain"], cwd=target_dir)
    is_dirty = bool(porcelain)

    return {
        "commit_hash": commit_full,
        "commit_short": f"{commit_short}-dirty" if is_dirty else commit_short,
        "branch": branch,
        "is_dirty": is_dirty,
    }


def get_ram_gb() -> float | None:
    """Deteksi total RAM (GB) lintas platform menggunakan pustaka standar."""
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return round(stat.ullTotalPhys / (1024**3), 2)
    elif hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                return round((pages * page_size) / (1024**3), 2)
        except (ValueError, OSError):
            pass
    return None


def get_environment_info(gpu_override: str | None) -> dict[str, Any]:
    """Kumpulkan metadata perangkat keras dan sistem operasi."""
    try:
        username = getpass.getuser()
    except Exception:
        username = os.environ.get("USERNAME") or os.environ.get("USER") or "user"

    hostname = socket.gethostname() or "host"
    gpu_name = gpu_override
    if not gpu_name:
        detected_gpu = run_readonly_cmd(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"]
        )
        gpu_name = detected_gpu.splitlines()[0].strip() if detected_gpu else "CPU-only"

    return {
        "hostname": hostname,
        "username": username,
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "arch": platform.machine() or "unknown",
        "cpu_model": platform.processor() or "unknown",
        "cpu_cores_logical": os.cpu_count() or 1,
        "ram_total_gb": get_ram_gb(),
        "gpu": gpu_name,
        "runtime": f"Python {platform.python_version()}",
    }


def render_summary_md(meta: dict[str, Any]) -> str:
    env = meta["environment"]
    git = meta["git"]
    ram_str = f", RAM `{env['ram_total_gb']}` GB" if env.get("ram_total_gb") else ""

    lines = [
        f"# Ringkasan Benchmark: `{meta['scenario_name']}`",
        "",
        f"- **Run ID:** `{meta['run_id']}`",
        f"- **Waktu (UTC):** `{meta['created_at_utc']}`",
        f"- **Waktu (Lokal):** `{meta['created_at_local']}`",
        f"- **Commit / Branch:** `{git['commit_short']}` (`{git['branch']}`) — Dirty: `{str(git['is_dirty']).lower()}`",
        f"- **Mesin / Lingkungan:** `{env['username']}@{env['hostname']}` | `{env['os']}` (`{env['arch']}`, `{env['cpu_cores_logical']}` logical cores{ram_str})",
        f"- **GPU / Runtime:** `{env['gpu']}` | `{env['runtime']}`",
        f"- **Status Run:** `{meta['status']}`",
        "",
        "## 1. Parameter Pengujian",
        "",
        "| Parameter | Nilai |",
        "| :--- | :--- |",
    ]
    if meta["parameters"]:
        for k in sorted(meta["parameters"]):
            lines.append(f"| `{k}` | `{meta['parameters'][k]}` |")
    else:
        lines.append("| *(belum diisi)* | `-` |")

    lines.extend(
        [
            "",
            "## 2. Metrik Utama",
            "",
            "| Metrik | Nilai |",
            "| :--- | :--- |",
        ]
    )
    for k in sorted(meta["metrics"]):
        val = meta["metrics"][k]
        disp = "-" if val is None else val
        lines.append(f"| `{k}` | `{disp}` |")

    lines.extend(
        [
            "",
            "## 3. Catatan & Temuan",
            "",
            meta["notes"] or "*(Tambahkan analisis singkat hasil pengujian di sini.)*",
            "",
        ]
    )
    return "\n".join(lines)


def write_exclusive_text(path: Path, content: str) -> None:
    """Tulis file teks dengan mode eksklusif ('x') agar mustahil menimpa file lama."""
    with path.open("x", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Buat folder run benchmark baru yang unik dan aman (tanpa auto-commit/push)."
    )
    parser.add_argument(
        "-n",
        "--name",
        required=True,
        help="Nama skenario atau model (mis. 'indo-bert-v1' atau 'api-rekomendasi-c100').",
    )
    parser.add_argument(
        "--base-dir",
        default="benchmarks",
        help="Direktori induk penyimpanan benchmark (default: benchmarks).",
    )
    parser.add_argument(
        "-p",
        "--param",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Parameter pengujian, dapat diulang (mis. -p batch_size=32 -p seed=42).",
    )
    parser.add_argument(
        "-m",
        "--metric",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Metrik utama hasil uji, dapat diulang (mis. -m latency_p95_ms=42.5).",
    )
    parser.add_argument(
        "--status",
        choices=["initialized", "completed", "failed", "aborted"],
        default=None,
        help="Status run (default: 'completed' bila ada --metric, selain itu 'initialized').",
    )
    parser.add_argument(
        "--gpu",
        default=None,
        help="Nama GPU manual bila perlu (default: deteksi otomatis nvidia-smi / CPU-only).",
    )
    parser.add_argument(
        "--notes",
        default="",
        help="Catatan singkat tujuan atau konteks benchmark ini.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Tampilkan pratinjau path dan metadata tanpa membuat folder/file apa pun.",
    )

    args = parser.parse_args()

    try:
        scenario_slug = slugify(args.name, max_len=40)
        params = parse_kv_pairs(args.param, "--param")
        user_metrics = parse_kv_pairs(args.metric, "--metric")
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 2

    metrics: dict[str, Any] = {k: None for k in DEFAULT_METRIC_KEYS}
    metrics.update(user_metrics)

    status = args.status or ("completed" if user_metrics else "initialized")

    now_utc = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    now_local = now_utc.astimezone()

    base_dir = Path(args.base_dir).resolve()
    probe_dir = base_dir if base_dir.exists() else Path.cwd()

    git_info = get_git_info(probe_dir)
    env_info = get_environment_info(args.gpu)

    actor_slug = slugify(f"{env_info['username']}-{env_info['hostname']}", max_len=20)
    uid6 = secrets.token_hex(3)  # 6 karakter hex acak (16,7 juta kombinasi)
    date_part = now_utc.strftime("%Y-%m-%d")
    time_part = now_utc.strftime("%H%M%SZ")

    run_id = (
        f"{date_part}_{git_info['commit_short']}_{scenario_slug}_"
        f"{time_part}-{actor_slug}-{uid6}"
    )
    run_dir = base_dir / run_id

    # Pastikan run_dir benar-benar berada di bawah base_dir
    if base_dir not in run_dir.parents:
        print("[ERROR] Path target keluar dari base-dir. Dibatalkan.", file=sys.stderr)
        return 2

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

    if args.dry_run:
        print("=== [DRY-RUN] Tidak ada folder/file yang dibuat ===")
        print(f"Target folder : {run_dir}")
        print("Pratinjau metadata.json:")
        print(json.dumps(metadata, indent=2, ensure_ascii=False))
        return 0

    if run_dir.exists():
        print(
            f"[ERROR] Direktori run sudah ada: {run_dir}\n"
            "Dibatalkan agar tidak menimpa hasil yang sudah ada.",
            file=sys.stderr,
        )
        return 1

    try:
        base_dir.mkdir(parents=True, exist_ok=True)
        run_dir.mkdir(parents=False, exist_ok=False)
        (run_dir / "raw").mkdir(parents=False, exist_ok=False)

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
            row = {
                "run_id": run_id,
                "created_at_utc": metadata["created_at_utc"],
                "commit_short": git_info["commit_short"],
                "branch": git_info["branch"],
                "is_dirty": str(git_info["is_dirty"]).lower(),
                "scenario_name": scenario_slug,
                "status": status,
                **{k: ("" if metrics[k] is None else metrics[k]) for k in metric_cols},
            }
            writer.writerow(row)
    except FileExistsError as exc:
        print(
            f"[ERROR] Konflik file/folder terdeteksi ({exc}). Operasi dihentikan tanpa menimpa.",
            file=sys.stderr,
        )
        return 1

    print("[OK] Direktori benchmark baru berhasil dibuat secara aman!")
    print(f"  Run ID       : {run_id}")
    print(f"  Lokasi       : {run_dir}")
    print(f"  Folder lokal : {run_dir / 'raw'} (otomatis diabaikan .gitignore untuk log besar)")
    if git_info["is_dirty"]:
        print(
            "  [PERHATIAN] Working tree memiliki perubahan yang belum di-commit "
            "(ditandai '-dirty' pada commit_short)."
        )
    print("\nCatatan: Skrip ini TIDAK melakukan git add/commit/push otomatis.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
