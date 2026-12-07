# Kumpulan Syntax Lengkap: Benchmark + Alur Kolaborasi GitHub

Semua perintah untuk **Git Bash (Windows)**. Ganti teks `<...>` dengan nilai Anda.
Repo: https://github.com/theweeknd-rdr/BandungDinespot

> Aturan keselamatan: jangan `git add .` buta, jangan `--force`, jangan commit langsung ke branch utama, dan jangan push sebelum cek repo/branch tujuan.

---

## A. Persiapan

```bash
git --version
git config --global user.name  "Nama Anda"
git config --global user.email "email-github@contoh.com"

# Python bersifat OPSIONAL (hanya untuk run_and_record.py / validator lokal)
python --version      # atau: py -3 --version
```

## B. Membuat folder run benchmark

Format nama: `benchmarks/YYYY-MM-DD_<commit>_<nama-run>_<HHMMSS>Z-<actor>-<uid6>/`

### B1. Tanpa Python (skrip Bash)
```bash
bash scripts/new_benchmark_run.sh --name "<nama-skenario>" --dry-run      # pratinjau
bash scripts/new_benchmark_run.sh --name "<nama-skenario>" --notes "<tujuan>"
```
Lalu isi `parameters` dan `metrics` secara manual di `metadata.json`, `summary.md`, `metrics.csv`.

### B2. Dengan Python (pratinjau, input manual)
```bash
python scripts/new_benchmark_run.py --name "<nama-skenario>" --dry-run
python scripts/new_benchmark_run.py --name "<nama-skenario>" \
  --param dataset="<dataset>" --param batch_size=32 --param seed=42 \
  --metric latency_p95_ms=41.2 --metric f1_macro=0.914 \
  --notes "<tujuan>"
```

### B3. Dengan Python (otomatis mengukur waktu)
```bash
python scripts/run_and_record.py --name "<nama-skenario>" --repeat 5 --warmup 1 --dry-run -- <perintah-uji>
python scripts/run_and_record.py --name "<nama-skenario>" --repeat 5 --warmup 1 \
  --param batch_size=32 --notes "<tujuan>" -- <perintah-uji>
```

### B4. Git alias (opsional, hanya di repo tujuan)
```bash
git config --local alias.bench-new '!python scripts/new_benchmark_run.py'
git bench-new --name "<nama-skenario>" --dry-run
```
> Jangan membuat folder run 100% manual dengan `mkdir`/`cp` template: CI akan gagal karena `metrics.csv` tidak ada dan `run_id` di `metadata.json` tidak sama dengan nama folder.

## C. Verifikasi sebelum commit

```bash
ls -la benchmarks/
git status --short

# Harus TERABAIAN (menampilkan aturan):
git check-ignore -v benchmarks/<RUN_ID>/raw/apa-saja.log
git check-ignore -v .env

# Harus TIDAK terabaikan (tidak ada output, atau pesan 'aman'):
git check-ignore -v benchmarks/<RUN_ID>/metadata.json || echo "aman"
git check-ignore -v benchmarks/<RUN_ID>/summary.md    || echo "aman"
git check-ignore -v benchmarks/<RUN_ID>/metrics.csv   || echo "aman"

# Dengan Python (opsional):
python -m json.tool benchmarks/<RUN_ID>/metadata.json > /dev/null && echo "JSON valid"
python scripts/validate_benchmarks.py --strict-ci
python scripts/compare_benchmarks.py
python scripts/compare_benchmarks.py --filter "<kata-kunci>"
```

## D. Menggabungkan `.gitignore` tanpa menimpa

```bash
cat .gitignore                       # tinjau dulu
printf '\n' >> .gitignore            # APPEND (>>), jangan pakai >
cat <path-template>/.gitignore >> .gitignore
git diff .gitignore                  # tinjau hasil
```
Pastikan tidak ada baris `benchmarks/` atau `benchmarks/*` penuh di `.gitignore` lama (aturan `!` tidak bisa menyelamatkan folder induk yang sudah diabaikan).

## E. Pemilik repo: menambah teman

### E1. Sebagai Collaborator (web)
Settings → Collaborators → Add people → role **Write** → teman klik **Accept invitation**.
Disarankan: Settings → Branches → Add ruleset untuk branch utama (wajib PR + status check lulus).

### E2. Tanpa Collaborator (fork, seperti proyek open source)
Teman klik **Fork**, lalu ikuti bagian F.

## F. Alur kontributor (fork + branch manual)

```bash
git clone https://github.com/<USERNAME_TEMAN>/BandungDinespot.git
cd BandungDinespot
git remote add upstream https://github.com/theweeknd-rdr/BandungDinespot.git
git remote -v
git fetch upstream
git checkout -b bench/<nama>-<topik> upstream/feature/setup-benchmark
```
Kerjakan bagian B dan C, lalu:
```bash
git add benchmarks/<RUN_ID>/metadata.json benchmarks/<RUN_ID>/summary.md \
        benchmarks/<RUN_ID>/metrics.csv   benchmarks/<RUN_ID>/config.snapshot.json
git diff --cached --stat
git diff --cached -i -G'password|secret|api_key|token' --name-only
git commit -m "bench: <nama-skenario> [YYYY-MM-DD | p95=..ms]"
git push -u origin bench/<nama>-<topik>
```
Buka Pull Request di web:
- base repository: `theweeknd-rdr/BandungDinespot`
- base branch: `docs/contributing` (atau `main` jika sudah ada). CI hanya jalan untuk PR ke `main`, `develop`, `develop/main`, `docs/contributing`.
- Jika workflow menunggu: pemilik klik **Approve and run workflows**.

Sinkron setelah PR di-merge:
```bash
git fetch upstream
git checkout feature/setup-benchmark
git merge --ff-only upstream/feature/setup-benchmark
git push origin feature/setup-benchmark
```

## G. SOP push (pemilik / collaborator)

```bash
# 1. Pastikan repo dan branch benar
git remote -v
git branch -vv
git status -sb

# 2. Stage selektif lalu audit
git add <file-1> <file-2>
git diff --cached --stat
git diff --cached

# 3. Cek remote tanpa mengubah working tree
git fetch origin
git status -uno

# 4. Commit lalu push (tanpa --force)
git commit -m "<pesan>"
git push -u origin <nama-branch>

# 5. Verifikasi remote dan lokal
git rev-parse HEAD
git ls-remote origin refs/heads/<nama-branch>
git status
```
Berhenti dan tanya tim jika ada konflik, branch diverged, perubahan lokal yang belum diamankan, atau upstream tidak jelas.

## H. Pre-commit hook (opsional)
```bash
cp scripts/pre-commit.sample.sh .git/hooks/pre-commit
chmod +x .git/hooks/pre-commit
```
Menolak commit langsung ke `main`/`master`, file `.env`/`.log`/`raw/` yang ter-stage, file lebih dari 2 MB, dan `metadata.json` tidak valid.

## I. Masalah umum

| Gejala | Penyebab dan solusi |
| :--- | :--- |
| `src refspec ... does not match any` | Nama branch salah ketik. Cek `git branch -vv`, lalu ketik ulang nama lengkapnya. |
| Prompt berubah jadi `>` | Tanda kutip belum ditutup. Tekan `Ctrl+C`, lalu ulangi tanpa tanda kutip. |
| `! [rejected] (fetch first)` | Remote punya commit baru. `git pull --rebase origin <branch>` lalu push lagi. Jangan `--force`. |
| `python` membuka Microsoft Store | Pakai `py -3`, atau instal Python dan centang *Add to PATH*. |
| `$'\r': command not found` pada `.sh` | Line ending CRLF. File sudah dijaga `.gitattributes` (`*.sh eol=lf`). |
| CI tidak jalan di PR | Base branch bukan salah satu branch pemicu. Ganti base ke `docs/contributing` atau `main`. |
