## Ringkasan Perubahan
- Skenario / Fitur yang diuji: `...`
- Run ID baru (bila ada): `benchmarks/YYYY-MM-DD_...`
- Terkait Issue: Closes #...

## Tabel Perbandingan Benchmark
<!-- Tempel hasil perintah: python scripts/compare_benchmarks.py -->

## Checklist Keamanan & Kualitas sebelum Merge
- [ ] Menggunakan folder run unik (tidak menimpa run lama / bukan nama statis seperti `latest`)
- [ ] `python scripts/validate_benchmarks.py` lulus tanpa error di lokal
- [ ] Staging dilakukan selektif (bukan `git add .` buta)
- [ ] Tidak ada file log mentah (`raw/`, `.log`), artefak berat, atau kredensial (`.env`, API key)
- [ ] Sudah direview minimal oleh 1 anggota tim
