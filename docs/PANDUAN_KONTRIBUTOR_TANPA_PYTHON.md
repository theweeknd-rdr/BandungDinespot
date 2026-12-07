# Panduan Kontributor (Fork + Branch, Tanpa Python)

Hanya butuh **Git for Windows (Git Bash)** dan akun GitHub. Python tidak diperlukan.

## 0. Sekali saja
```bash
git config --global user.name "Nama Anda"
git config --global user.email "email-github-anda@contoh.com"
```

## 1. Fork dan clone
1. Buka https://github.com/theweeknd-rdr/BandungDinespot lalu klik **Fork**.
2. Di Git Bash:
```bash
git clone https://github.com/<USERNAME_ANDA>/BandungDinespot.git
cd BandungDinespot
git remote add upstream https://github.com/theweeknd-rdr/BandungDinespot.git
git fetch upstream
```

## 2. Buat branch kerja sendiri
```bash
git checkout -b bench/<nama-anda>-<topik> upstream/feature/setup-benchmark
```

## 3. Buat folder run (skrip Bash)
```bash
# pratinjau dulu (tidak membuat apa pun)
bash scripts/new_benchmark_run.sh --name "<nama-skenario>" --dry-run

# buat sungguhan
bash scripts/new_benchmark_run.sh --name "<nama-skenario>" --notes "tujuan pengujian"
```
Catat `Run ID` yang tercetak. Lalu buka tiga file di folder itu dengan editor teks dan isi hasil uji:
- `metadata.json` (bagian `parameters` dan `metrics`; jangan ubah `run_id`)
- `summary.md`
- `metrics.csv`

Log mentah taruh di `raw/` (otomatis tidak ikut Git).

## 4. Periksa sebelum commit
```bash
git status --short
git check-ignore -v benchmarks/<RUN_ID>/raw/apa-saja.log
```
Baris kedua harus menampilkan aturan `.gitignore`. File `metadata.json`, `summary.md`, `metrics.csv` tidak boleh terabaikan.

## 5. Stage selektif, commit, push ke fork Anda
```bash
git add benchmarks/<RUN_ID>/metadata.json benchmarks/<RUN_ID>/summary.md benchmarks/<RUN_ID>/metrics.csv benchmarks/<RUN_ID>/config.snapshot.json
git diff --cached --stat
git commit -m "bench: <nama-skenario> [YYYY-MM-DD | p95=..ms]"
git push -u origin bench/<nama-anda>-<topik>
```
Jangan pakai `git add .` dan jangan pakai `--force`.

## 6. Pull Request
Di halaman fork Anda klik **Compare & pull request**.
- base repository: `theweeknd-rdr/BandungDinespot`
- base branch: `docs/contributing` (atau `main` jika sudah ada). CI hanya jalan untuk PR ke branch ini.
- Isi checklist PR. Jika Actions menunggu, minta pemilik repo klik **Approve and run workflows**.

## 7. Sinkron setelah PR di-merge
```bash
git fetch upstream
git checkout feature/setup-benchmark
git merge --ff-only upstream/feature/setup-benchmark
git push origin feature/setup-benchmark
```
