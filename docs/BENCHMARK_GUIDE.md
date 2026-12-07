# Template Repositori Benchmark Aman & Terstandar

Template ini dirancang untuk mencatat dan membandingkan hasil benchmark (model AI/ML, API backend, query database, maupun pengujian beban) secara rapi, ringan, dan **bebas bentrok antar-anggota tim** sesuai alur kolaborasi GitHub (*feature branch* -> *Pull Request* -> *review* -> *merge*).

---

## 1. Struktur Folder Template

```text
Template_Repo_Benchmark/
├── .gitattributes                     # Menjaga line-ending LF agar skrip .sh & YAML aman di Windows
├── .gitignore                         # Mengabaikan log mentah/cache/build & melindungi metadata hasil
├── .github/
│   ├── pull_request_template.md       # Template checklist review PR benchmark
│   └── workflows/
│       └── benchmark-ci.yml           # GitHub Actions: validasi otomatis & tabel komparasi di PR
├── README.md                          # Panduan lengkap penggunaan, automasi, verifikasi, & SOP push
├── benchmarks/
│   ├── README.md                      # Aturan penamaan folder run & fungsi tiap file
│   ├── schema/
│   │   └── metadata.schema.json       # Skema JSON standar metadata benchmark
│   ├── templates/
│   │   ├── metadata.template.json     # Template dasar metadata.json
│   │   └── summary.template.md        # Template dasar ringkasan Markdown
│   └── 2026-12-06_0000000_contoh-baseline_000000Z-sample-a1b2c3/
│       ├── config.snapshot.json       # Salinan parameter saat pengujian
│       ├── metadata.json              # Metadata utama terstruktur
│       ├── metrics.csv                # Ringkasan metrik 1 baris (mudah diolah ke tabel/grafik)
│       └── summary.md                 # Ringkasan tabel yang langsung terbaca di GitHub
└── scripts/
    ├── compare_benchmarks.py          # Pembanding lintas-run (read-only) ke tabel Markdown
    ├── new_benchmark_run.py           # Generator folder run manual via Python 3
    ├── new_benchmark_run.sh           # Generator folder run manual via Git Bash
    ├── pre-commit.sample.sh           # Contoh Git pre-commit hook lokal (opsional)
    ├── run_and_record.py              # Automasi eksekusi perintah uji + hitung latensi + simpan metadata
    └── validate_benchmarks.py         # Validator otomatis struktur, skema JSON, & batas ukuran file
```

---

## 2. Pola Penamaan Unik (Anti-Timpa & Anti-Konflik Tim)

Setiap run dibuat di dalam folder unik dengan format:

```text
benchmarks/YYYY-MM-DD_<commit-short>_<nama-run>_<HHMMSS>Z-<actor>-<uid6>/
```

Contoh nyata:
`benchmarks/2026-12-06_a1b2c3d_indo-bert-v1_182530Z-ammar-laptop-9f4c2a/`

Mengapa format ini aman untuk kerja tim?
- **Tanggal & Jam UTC (`YYYY-MM-DD` + `<HHMMSS>Z`)**: Urut kronologis dan bebas selisih zona waktu antar-anggota.
- **Versi Kode (`<commit-short>`)**: Mengikat hasil ke commit spesifik. Jika ada file kode yang belum di-commit, otomatis diberi label `-dirty` (mis. `a1b2c3d-dirty`) agar eksperimen kotor tidak dikira hasil kode bersih.
- **Identitas Mesin (`<actor>`)**: Menggabungkan user dan hostname sehingga pengujian serentak oleh anggota tim berbeda tidak berbenturan.
- **ID Acak 6-Hex (`<uid6>`) + Pembuatan Atomik**: Menjamin 16,7 juta kombinasi acak per detik sekaligus menolak menimpa (`exist_ok=False` / `set -o noclobber`) bila folder sudah ada.

---

## 3. Cara Menjalankan Helper dari Git Bash di Windows

### A. Cek Python di Git Bash Windows
Di Windows, buka **Git Bash** pada folder repositori, lalu cek perintah Python yang aktif:

```bash
# Cek salah satu yang menampilkan Python 3.x (bukan Microsoft Store stub kosong):
python --version
# atau gunakan Python Launcher bawaan Windows:
py -3 --version
```

> **Tips Git Bash Windows:** Gunakan `python scripts/...` atau `py -3 scripts/...` untuk menjalankan skrip non-interaktif. Jangan menjalankan mode interaktif `python` tanpa argumen di Git Bash tanpa `winpty python`.

### B. Pratinjau Aman (`--dry-run`) Tanpa Membuat File
```bash
python scripts/new_benchmark_run.py --name "indo-bert-v1" --dry-run
```

### C. Membuat Direktori Run Baru dengan Python
```bash
python scripts/new_benchmark_run.py \
  --name "indo-bert-v1" \
  --param dataset="ulasan-5k" \
  --param batch_size=32 \
  --param seed=42 \
  --metric latency_p50_ms=24.8 \
  --metric latency_p95_ms=41.2 \
  --metric f1_macro=0.914 \
  --notes "Pengujian model IndoBERT setelah tuning batch size"
```
*(Jika menggunakan launcher Windows, ganti `python` di atas menjadi `py -3`.)*

### D. Alternatif Murni Git Bash (`new_benchmark_run.sh`)
```bash
bash scripts/new_benchmark_run.sh \
  --name "api-rekomendasi-c100" \
  --notes "Uji beban 100 request paralel"
```

### E. Opsional: Mendaftarkan Git Alias Lokal (Hanya Saat Anda Siap di Repo Tujuan)
Jika ingin memanggil helper cukup dengan `git bench-new`, jalankan perintah ini **hanya di dalam repo tujuan yang sudah Anda pastikan benar**:
```bash
git config --local alias.bench-new '!python scripts/new_benchmark_run.py'
# Cara pakai setelah didaftarkan:
git bench-new --name "skenario-uji" --dry-run
```

### F. Membandingkan Seluruh Hasil Benchmark ke Tabel Markdown
```bash
python scripts/compare_benchmarks.py
# Atau filter skenario tertentu:
python scripts/compare_benchmarks.py --filter "indo-bert"
```

---

## 4. Cara Menggabungkan `.gitignore` ke Proyek yang Sudah Ada (Tanpa Menimpa)

Jika proyek Tubes Anda sudah memiliki file `.gitignore` (misalnya bawaan Laravel, Node.js, Flutter, atau Python), **JANGAN** menyalin langsung atau memakai tanda `>` tunggal karena akan menghapus aturan lama seperti `.env`, `vendor/`, dan `node_modules/`.

Gunakan langkah aman berikut di **Git Bash**:

```bash
# 1. Periksa dulu isi .gitignore proyek saat ini (pastikan tidak ada aturan global '*.json' atau '*.csv' tanpa pengecualian)
cat .gitignore

# 2. Buat cadangan sementara di luar tracking sebelum menggabungkan (opsional)
cp -i .gitignore .gitignore.bak

# 3. Pastikan ada baris kosong di akhir .gitignore, lalu tambahkan (APPEND memakai >>, BUKAN >)
printf '\n' >> .gitignore
cat /c/Kuliah/Semester_5/Proyek_Inovasi_Sistem_Informasi_Kota_Cerdas_II/Proyek_Kode/Template_Repo_Benchmark/.gitignore >> .gitignore

# 4. Tinjau perubahan baris demi baris dengan git diff
git diff .gitignore

# 5. Hapus file cadangan .gitignore.bak sebelum staging agar tidak ikut masuk repo
rm -i .gitignore.bak
```

> **Catatan Penting Aturan Negasi (`!`) di Git:** Git tidak dapat menyertakan kembali (`!`) sebuah file jika folder induknya sudah diabaikan penuh (misalnya `benchmarks/`). Oleh karena itu, pastikan tidak ada baris `benchmarks/` atau `benchmarks/*` tanpa pengecualian di bagian atas `.gitignore` lama Anda.

---

## 5. Panduan Verifikasi & SOP Aman Sebelum Commit dan Push

### Tahap 1 — Verifikasi Struktur Folder & Metadata
```bash
# 1. Pastikan folder run memakai ID unik (bukan nama statis seperti benchmarks/latest)
ls -la benchmarks/

# 2. Validasi sintaks JSON pada metadata.json agar tidak korup
python -m json.tool benchmarks/<RUN_ID>/metadata.json > /dev/null && echo "JSON Valid!"

# 3. Cek tabel perbandingan
python scripts/compare_benchmarks.py
```

### Tahap 2 — Verifikasi Aturan `.gitignore`
```bash
# Harus TERABAIKAN (menampilkan baris aturan .gitignore yang cocok):
git check-ignore -v "benchmarks/<RUN_ID>/raw/debug.log"
git check-ignore -v ".env"

# Harus TIDAK TERABAIKAN (tidak mengeluarkan output / exit code 1):
git check-ignore -v "benchmarks/<RUN_ID>/metadata.json" || echo "Aman: metadata.json tidak terabaikan"
git check-ignore -v "benchmarks/<RUN_ID>/summary.md"    || echo "Aman: summary.md tidak terabaikan"
git check-ignore -v "benchmarks/<RUN_ID>/metrics.csv"   || echo "Aman: metrics.csv tidak terabaikan"
```

### Tahap 3 — Cek Repo, Branch, & Staging Selektif (Tanpa `git add .`)
```bash
# 1. Pastikan remote URL dan branch aktif benar (gunakan feature/bench-... bukan langsung main!)
git remote -v
git status -sb
git branch -vv

# 2. Stage HANYA file ringkasan benchmark yang diperlukan (JANGAN git add .)
git add \
  "benchmarks/<RUN_ID>/metadata.json" \
  "benchmarks/<RUN_ID>/summary.md" \
  "benchmarks/<RUN_ID>/metrics.csv" \
  "benchmarks/<RUN_ID>/config.snapshot.json"

# 3. Audit daftar file, ukuran perubahan, isi diff, dan potensi kebocoran rahasia
git diff --cached --stat
git diff --cached
git diff --cached -i -G'password|secret|api_key|token' --name-only
```

### Tahap 4 — Sinkronisasi Aman, Commit Jelas, Push, & Verifikasi Remote
```bash
# 1. Ambil info terbaru dari remote tanpa mengubah working tree lokal
git fetch origin

# 2. Cek apakah branch lokal tertinggal atau bercabang (diverged) terhadap upstream
#    Jika ada konflik, perubahan lokal kotor, atau branch tujuan meragukan -> BERHENTI & konfirmasi tim!
git status -uno

# 3. Buat commit dengan pesan terstruktur (memuat nama skenario, tanggal, & metrik inti)
git commit -m "bench: catat hasil <nama-skenario> [YYYY-MM-DD | p95=XXms, f1=0.XXX]"

# 4. Push ke branch fitur (JANGAN PERNAH menggunakan --force / -f)
git push -u origin <nama-branch-fitur>

# 5. Verifikasi commit sudah tercatat di remote & working tree lokal bersih
git rev-parse HEAD
git ls-remote origin "refs/heads/<nama-branch-fitur>"
git status
```
Setelah terverifikasi di GitHub, buka **Pull Request (PR)** dari branch fitur ke `main`/`develop` dan lampirkan tabel keluaran `python scripts/compare_benchmarks.py` pada deskripsi PR untuk direview rekan tim/dosen.

---

## 6. Tiga Lapis Automasi Aman (Lokal & GitHub Actions)

Seluruh automasi ini tetap mematuhi prinsip keselamatan: **tidak pernah melakukan auto-commit, auto-push, atau force-push tanpa kendali Anda**.

### Lapis 1 — Automasi Eksekusi & Pencatatan Lokal (`scripts/run_and_record.py`)
Daripada menghitung rata-rata waktu secara manual, jalankan skrip/perintah pengujian Anda melalui `run_and_record.py`. Skrip ini otomatis melakukan *warmup*, mengulang perintah $N$ kali, menyimpan `stdout`/`stderr` mentah ke `raw/` (yang di-ignore Git), menghitung `p50`, `p95`, `mean`, `throughput`, dan `error_rate_pct`, lalu menulis semua file ringkasannya:

```bash
# Pratinjau dulu tanpa menjalankan perintah (--dry-run)
python scripts/run_and_record.py --name "uji-inferensi" --repeat 5 --warmup 1 --dry-run -- python skrip_uji.py

# Eksekusi sesungguhnya
python scripts/run_and_record.py \
  --name "uji-inferensi" \
  --repeat 5 \
  --warmup 1 \
  --param batch_size=32 \
  --notes "Otomatis ukur p50 & p95" \
  -- python skrip_uji.py
```

### Lapis 2 — Automasi Penjaga Pra-Commit Lokal (`validate_benchmarks.py` & `pre-commit.sample.sh`)
- **Validasi sekali klik di Git Bash:**
  ```bash
  python scripts/validate_benchmarks.py
  ```
- **Aktifkan Pre-Commit Hook Lokal (Opsional, jalankan hanya di repo tujuan):**
  ```bash
  cp scripts/pre-commit.sample.sh .git/hooks/pre-commit
  chmod +x .git/hooks/pre-commit
  ```
  Saat aktif, Git otomatis **membatalkan commit** bila Anda tidak sengaja commit langsung ke `main`, men-stage file `.env`/`.log`/`raw/`, men-stage file > 2 MB, atau menulis `metadata.json` yang tidak valid.

### Lapis 3 — Automasi CI di GitHub (`.github/workflows/benchmark-ci.yml`)
Begitu folder `.github/` disalin ke repositori proyek di GitHub, setiap ada **Pull Request** atau **push** yang menyentuh `benchmarks/`:
1. GitHub Actions otomatis memeriksa struktur folder dan menjalankan `validate_benchmarks.py --strict-ci`.
2. GitHub Actions otomatis mencetak **tabel perbandingan seluruh hasil benchmark** langsung pada halaman **Summary** workflow di Pull Request tersebut menggunakan `compare_benchmarks.py` (dengan izin *read-only* `contents: read` yang aman).
