#!/usr/bin/env bash
# Helper Bash aman untuk membuat direktori run benchmark baru (kompatibel Git Bash Windows).
# Jaminan keamanan:
# - set -o noclobber mencegah operator '>' menimpa file yang sudah ada.
# - mkdir tanpa '-p' pada folder run menjamin gagal aman bila folder sudah ada.
# - TIDAK PERNAH menjalankan git add, commit, push, fetch, pull, atau menghapus file.

set -euo pipefail
set -o noclobber

usage() {
  cat <<'EOF'
Penggunaan:
  bash scripts/new_benchmark_run.sh --name <nama-skenario> [--base-dir benchmarks] [--notes "catatan"] [--dry-run]

Contoh:
  bash scripts/new_benchmark_run.sh --name "indo-bert-v1" --notes "Uji baseline sentimen"
EOF
}

SCENARIO_RAW=""
BASE_DIR="benchmarks"
NOTES=""
DRY_RUN="false"

while [[ $# -gt 0 ]]; do
  case "$1" in
    -n|--name)
      SCENARIO_RAW="${2:-}"
      shift 2
      ;;
    --base-dir)
      BASE_DIR="${2:-}"
      shift 2
      ;;
    --notes)
      NOTES="${2:-}"
      shift 2
      ;;
    --dry-run)
      DRY_RUN="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "[ERROR] Argumen tidak dikenal: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -z "$SCENARIO_RAW" ]]; then
  echo "[ERROR] Argumen --name wajib diisi." >&2
  usage >&2
  exit 2
fi

slugify() {
  local input="$1"
  local max_len="${2:-40}"
  local out
  out="$(printf '%s' "$input" | tr '[:upper:]' '[:lower:]' | sed -E 's/[^a-z0-9]+/-/g; s/^-+//; s/-+$//' | cut -c1-"$max_len" | sed -E 's/-+$//')"
  printf '%s' "$out"
}

json_escape() {
  printf '%s' "$1" | sed -e 's/\\/\\\\/g' -e 's/"/\\"/g'
}

SCENARIO_SLUG="$(slugify "$SCENARIO_RAW" 40)"
if [[ -z "$SCENARIO_SLUG" ]]; then
  echo "[ERROR] Nama skenario tidak valid setelah sanitasi: $SCENARIO_RAW" >&2
  exit 2
fi

DATE_UTC="$(date -u +%Y-%m-%d)"
TIME_UTC="$(date -u +%H%M%SZ)"
ISO_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
ISO_LOCAL="$(date +%Y-%m-%dT%H:%M:%S%z)"

if git rev-parse HEAD >/dev/null 2>&1; then
  COMMIT_FULL="$(git rev-parse HEAD)"
  COMMIT_SHORT="$(git rev-parse --short=7 HEAD)"
  BRANCH_NAME="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo 'detached-head')"
  if [[ -n "$(git status --porcelain 2>/dev/null)" ]]; then
    IS_DIRTY="true"
    COMMIT_SHORT="${COMMIT_SHORT}-dirty"
  else
    IS_DIRTY="false"
  fi
else
  COMMIT_FULL="nogit"
  COMMIT_SHORT="nogit"
  BRANCH_NAME="nogit"
  IS_DIRTY="false"
fi

RAW_USER="${USERNAME:-${USER:-user}}"
RAW_HOST="$(hostname 2>/dev/null || echo 'host')"
ACTOR_SLUG="$(slugify "${RAW_USER}-${RAW_HOST}" 20)"
[[ -z "$ACTOR_SLUG" ]] && ACTOR_SLUG="local-host"

if [[ -r /dev/urandom ]]; then
  UID6="$(od -An -N3 -tx1 /dev/urandom | tr -d ' \n')"
else
  UID6="$(printf '%06x' $(( (RANDOM * 32768 + RANDOM + $$) % 16777216 )))"
fi

RUN_ID="${DATE_UTC}_${COMMIT_SHORT}_${SCENARIO_SLUG}_${TIME_UTC}-${ACTOR_SLUG}-${UID6}"
RUN_DIR="${BASE_DIR%/}/${RUN_ID}"

OS_NAME="$(uname -srm 2>/dev/null || echo 'unknown-os')"
ARCH_NAME="$(uname -m 2>/dev/null || echo 'unknown-arch')"
CPU_CORES="${NUMBER_OF_PROCESSORS:-$(nproc 2>/dev/null || echo 1)}"

NOTES_ESCAPED="$(json_escape "$NOTES")"
OS_ESCAPED="$(json_escape "$OS_NAME")"
USER_ESCAPED="$(json_escape "$RAW_USER")"
HOST_ESCAPED="$(json_escape "$RAW_HOST")"

if [[ "$DRY_RUN" == "true" ]]; then
  echo "=== [DRY-RUN] Tidak ada folder/file yang dibuat ==="
  echo "Target folder : $RUN_DIR"
  echo "Run ID        : $RUN_ID"
  exit 0
fi

if [[ -e "$RUN_DIR" ]]; then
  echo "[ERROR] Direktori sudah ada: $RUN_DIR. Dibatalkan demi keamanan." >&2
  exit 1
fi

mkdir -p "$BASE_DIR"
# mkdir tanpa -p pada RUN_DIR bersifat atomik: gagal jika sudah ada
mkdir "$RUN_DIR"
mkdir "$RUN_DIR/raw"

cat <<EOF > "$RUN_DIR/metadata.json"
{
  "schema_version": "1.0",
  "run_id": "${RUN_ID}",
  "scenario_name": "${SCENARIO_SLUG}",
  "created_at_utc": "${ISO_UTC}",
  "created_at_local": "${ISO_LOCAL}",
  "status": "initialized",
  "git": {
    "commit_hash": "${COMMIT_FULL}",
    "commit_short": "${COMMIT_SHORT}",
    "branch": "${BRANCH_NAME}",
    "is_dirty": ${IS_DIRTY}
  },
  "environment": {
    "hostname": "${HOST_ESCAPED}",
    "username": "${USER_ESCAPED}",
    "os": "${OS_ESCAPED}",
    "arch": "${ARCH_NAME}",
    "cpu_model": "unknown",
    "cpu_cores_logical": ${CPU_CORES},
    "ram_total_gb": null,
    "gpu": "CPU-only",
    "runtime": "Bash ${BASH_VERSION}"
  },
  "parameters": {},
  "metrics": {
    "latency_p50_ms": null,
    "latency_p95_ms": null,
    "throughput_req_per_sec": null,
    "accuracy_pct": null,
    "f1_macro": null,
    "peak_memory_mb": null,
    "error_rate_pct": null
  },
  "notes": "${NOTES_ESCAPED}"
}
EOF

cat <<EOF > "$RUN_DIR/summary.md"
# Ringkasan Benchmark: \`${SCENARIO_SLUG}\`

- **Run ID:** \`${RUN_ID}\`
- **Waktu (UTC):** \`${ISO_UTC}\`
- **Waktu (Lokal):** \`${ISO_LOCAL}\`
- **Commit / Branch:** \`${COMMIT_SHORT}\` (\`${BRANCH_NAME}\`) — Dirty: \`${IS_DIRTY}\`
- **Mesin / Lingkungan:** \`${RAW_USER}@${RAW_HOST}\` | \`${OS_NAME}\` (\`${ARCH_NAME}\`, \`${CPU_CORES}\` logical cores)
- **Status Run:** \`initialized\`

## 1. Parameter Pengujian

| Parameter | Nilai |
| :--- | :--- |
| *(isi parameter)* | \`-\` |

## 2. Metrik Utama

| Metrik | Nilai |
| :--- | :--- |
| \`latency_p50_ms\` | \`-\` |
| \`latency_p95_ms\` | \`-\` |
| \`throughput_req_per_sec\` | \`-\` |
| \`accuracy_pct\` | \`-\` |
| \`f1_macro\` | \`-\` |
| \`peak_memory_mb\` | \`-\` |
| \`error_rate_pct\` | \`-\` |

## 3. Catatan & Temuan

${NOTES:-*(Tambahkan analisis singkat hasil pengujian di sini.)*}
EOF

cat <<'EOF' > "$RUN_DIR/config.snapshot.json"
{}
EOF

cat <<EOF > "$RUN_DIR/metrics.csv"
run_id,created_at_utc,commit_short,branch,is_dirty,scenario_name,status,accuracy_pct,error_rate_pct,f1_macro,latency_p50_ms,latency_p95_ms,peak_memory_mb,throughput_req_per_sec
${RUN_ID},${ISO_UTC},${COMMIT_SHORT},${BRANCH_NAME},${IS_DIRTY},${SCENARIO_SLUG},initialized,,,,,,,
EOF

echo "[OK] Direktori benchmark baru berhasil dibuat secara aman!"
echo "  Run ID       : $RUN_ID"
echo "  Lokasi       : $RUN_DIR"
echo "  Folder lokal : $RUN_DIR/raw (otomatis diabaikan .gitignore)"
echo "Catatan: Skrip ini TIDAK melakukan git add/commit/push otomatis."
