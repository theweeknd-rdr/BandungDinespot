#!/usr/bin/env bash
# Contoh Git pre-commit hook lokal (OPSIONAL).
# File ini TIDAK aktif otomatis. Jika ingin mengaktifkannya di repo tujuan nanti:
#   cp scripts/pre-commit.sample.sh .git/hooks/pre-commit
#   chmod +x .git/hooks/pre-commit

set -euo pipefail

# 1. Cegah commit langsung ke branch main / master (sesuai aturan workflow SIKC 2)
CURRENT_BRANCH="$(git symbolic-ref --short HEAD 2>/dev/null || echo 'detached')"
if [[ "$CURRENT_BRANCH" == "main" || "$CURRENT_BRANCH" == "master" ]]; then
  echo "[DITOLAK PRE-COMMIT] Jangan commit langsung ke branch '$CURRENT_BRANCH'." >&2
  echo "Buat branch fitur terlebih dahulu: git checkout -b feature/bench-nama-uji" >&2
  exit 1
fi

# 2. Cek apakah ada file terlarang (.env, .log, raw/) yang tidak sengaja ikut ter-stage
FORBIDDEN_STAGED="$(git diff --cached --name-only --diff-filter=ACM | grep -E '(^|/)\.env($|\.)|\.log$|^benchmarks/.*/raw/' || true)"
if [[ -n "$FORBIDDEN_STAGED" ]]; then
  echo "[DITOLAK PRE-COMMIT] File rahasia atau log mentah terdeteksi di staging area:" >&2
  echo "$FORBIDDEN_STAGED" >&2
  echo "Keluarkan dari staging dengan: git restore --staged <nama-file>" >&2
  exit 1
fi

# 3. Cek ukuran file yang di-stage (tolak jika > 2 MB / 2097152 byte)
MAX_BYTES=2097152
while IFS= read -r file; do
  [[ -z "$file" || ! -f "$file" ]] && continue
  size="$(wc -c < "$file" | tr -d ' ')"
  if [[ "$size" -gt "$MAX_BYTES" ]]; then
    echo "[DITOLAK PRE-COMMIT] File '$file' berukuran ${size} byte (> 2 MB)." >&2
    exit 1
  fi
done < <(git diff --cached --name-only --diff-filter=ACM)

# 4. Jalankan validator skema benchmark bila ada perubahan di folder benchmarks/
if git diff --cached --name-only | grep -q '^benchmarks/'; then
  if command -v python >/dev/null 2>&1 && python -c "import sys" >/dev/null 2>&1; then
    python scripts/validate_benchmarks.py
  elif command -v py >/dev/null 2>&1; then
    py -3 scripts/validate_benchmarks.py
  else
    echo "[PERINGATAN] Python tidak ditemukan untuk menjalankan validate_benchmarks.py." >&2
  fi
fi

echo "[OK PRE-COMMIT] Pemeriksaan cabang, keamanan file, ukuran, & metadata benchmark lulus."
