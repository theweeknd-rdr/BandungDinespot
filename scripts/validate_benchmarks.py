#!/usr/bin/env python3
"""Validator otomatis untuk memeriksa struktur, metadata, dan kebersihan folder benchmarks.

Dapat dijalankan dari:
1. Git Bash lokal secara manual
2. Git pre-commit hook lokal (sebelum git commit)
3. GitHub Actions CI (saat Pull Request / push)

Skrip ini bersifat READ-ONLY: tidak mengubah atau menghapus file apa pun.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

RUN_ID_PATTERN = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}_[a-z0-9-]+_[a-z0-9-]+_[0-9]{6}Z-[a-z0-9-]+-[a-f0-9]{6}$"
)
RESERVED_DIRS = {"schema", "templates"}
LOCAL_IGNORED_SUBDIRS = {"raw", "tmp", "cache", "checkpoints"}
FORBIDDEN_EXTENSIONS = {
    ".log",
    ".out",
    ".err",
    ".env",
    ".pem",
    ".key",
    ".secret",
    ".pt",
    ".pth",
    ".onnx",
    ".ckpt",
    ".safetensors",
    ".pkl",
    ".joblib",
    ".parquet",
    ".zip",
    ".tar",
    ".gz",
    ".7z",
    ".sql",
    ".sqlite",
    ".db",
}
REQUIRED_TOP_KEYS = {
    "schema_version",
    "run_id",
    "scenario_name",
    "created_at_utc",
    "created_at_local",
    "status",
    "git",
    "environment",
    "parameters",
    "metrics",
    "notes",
}
REQUIRED_GIT_KEYS = {"commit_hash", "commit_short", "branch", "is_dirty"}
REQUIRED_ENV_KEYS = {"hostname", "username", "os", "arch", "cpu_cores_logical", "runtime"}


def validate_run_dir(
    run_dir: Path, max_size_bytes: int, strict_ci: bool
) -> list[str]:
    errors: list[str] = []
    name = run_dir.name

    if not RUN_ID_PATTERN.match(name):
        errors.append(
            f"[{name}] Nama folder tidak sesuai pola standar unik "
            "'YYYY-MM-DD_<commit>_<skenario>_<HHMMSS>Z-<actor>-<uid6>'. "
            "Jangan memakai nama statis seperti 'latest' atau 'final'."
        )

    for req_file in ("metadata.json", "summary.md", "metrics.csv"):
        if not (run_dir / req_file).is_file():
            errors.append(f"[{name}] File wajib tidak ditemukan: {req_file}")

    meta_path = run_dir / "metadata.json"
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if not isinstance(meta, dict):
                errors.append(f"[{name}] metadata.json harus berupa objek JSON.")
            else:
                missing = REQUIRED_TOP_KEYS - set(meta.keys())
                if missing:
                    errors.append(
                        f"[{name}] metadata.json kekurangan field wajib: {sorted(missing)}"
                    )
                if meta.get("run_id") != name:
                    errors.append(
                        f"[{name}] Field 'run_id' ({meta.get('run_id')!r}) tidak cocok dengan nama folder."
                    )
                git_obj = meta.get("git")
                if not isinstance(git_obj, dict) or (REQUIRED_GIT_KEYS - set(git_obj.keys())):
                    errors.append(
                        f"[{name}] Blok 'git' pada metadata.json tidak lengkap."
                    )
                env_obj = meta.get("environment")
                if not isinstance(env_obj, dict) or (REQUIRED_ENV_KEYS - set(env_obj.keys())):
                    errors.append(
                        f"[{name}] Blok 'environment' pada metadata.json tidak lengkap."
                    )
        except json.JSONDecodeError as exc:
            errors.append(f"[{name}] metadata.json bukan JSON yang valid: {exc}")

    for item in run_dir.rglob("*"):
        rel_parts = item.relative_to(run_dir).parts
        if rel_parts and rel_parts[0] in LOCAL_IGNORED_SUBDIRS:
            if strict_ci and item.is_file():
                errors.append(
                    f"[{name}] File mentah '{item.relative_to(run_dir)}' tidak boleh masuk ke repositori/CI."
                )
            continue

        if item.is_file():
            size = item.stat().st_size
            if size > max_size_bytes:
                kb = round(size / 1024, 1)
                errors.append(
                    f"[{name}] File '{item.relative_to(run_dir)}' terlalu besar ({kb} KB > batas {max_size_bytes // 1024} KB)."
                )
            ext = item.suffix.lower()
            if ext in FORBIDDEN_EXTENSIONS or item.name.startswith(".env"):
                errors.append(
                    f"[{name}] File terlarang/mentah '{item.relative_to(run_dir)}' berada di luar folder raw/."
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validasi otomatis struktur, metadata, dan batas ukuran file benchmark."
    )
    parser.add_argument(
        "--base-dir",
        default="benchmarks",
        help="Direktori induk benchmark (default: benchmarks).",
    )
    parser.add_argument(
        "--max-size-kb",
        type=int,
        default=2048,
        help="Batas ukuran maksimum per file ringkasan dalam KB (default: 2048 KB).",
    )
    parser.add_argument(
        "--strict-ci",
        action="store_true",
        help="Mode ketat untuk CI: tolak jika ada file apa pun di dalam subfolder raw/.",
    )
    args = parser.parse_args()

    base_dir = Path(args.base_dir)
    if not base_dir.is_dir():
        print(f"[GAGAL] Direktori benchmark tidak ditemukan: {base_dir}", file=sys.stderr)
        return 1

    all_errors: list[str] = []
    checked_runs = 0
    max_bytes = args.max_size_kb * 1024

    for child in sorted(base_dir.iterdir()):
        if child.is_file():
            if child.name not in {"README.md", ".gitkeep"}:
                all_errors.append(
                    f"File asing di level root '{base_dir}': {child.name} (simpan di dalam folder run unik)."
                )
            continue
        if child.name in RESERVED_DIRS:
            continue

        checked_runs += 1
        all_errors.extend(validate_run_dir(child, max_bytes, args.strict_ci))

    if all_errors:
        print(f"[GAGAL] Ditemukan {len(all_errors)} pelanggaran validasi benchmark:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"[OK] Validasi lulus! {checked_runs} folder run diperiksa dan semuanya valid & bersih.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
