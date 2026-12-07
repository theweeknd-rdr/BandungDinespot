# Direktori Penyimpanan Hasil Benchmark (`benchmarks/`)

Folder ini menyimpan riwayat hasil pengujian performa/akurasi model dan sistem secara terstruktur, ringan, dan bebas bentrok (*collision-free*) untuk kerja tim.

## Format Penamaan Direktori Run

Setiap eksekusi benchmark **wajib** memiliki satu folder baru yang unik dengan pola:

```text
benchmarks/YYYY-MM-DD_<commit-short>_<nama-run>_<HHMMSS>Z-<actor>-<uid6>/
```

### Penjelasan Komponen Nama Folder
1. `YYYY-MM-DD`: Tanggal eksekusi dalam UTC agar urutan folder selalu kronologis.
2. `<commit-short>`: 7 karakter awal SHA commit Git yang diuji (ditambah akhiran `-dirty` bila masih ada perubahan kode lokal yang belum di-commit, atau `nogit` bila dijalankan di luar repo Git).
3. `<nama-run>`: Slug nama skenario atau model huruf kecil (`a-z`, `0-9`, `-`), misalnya `indo-bert-v1` atau `api-rekomendasi-c100`.
4. `<HHMMSS>Z`: Jam-menit-detik dalam UTC agar run di hari yang sama tidak tertukar lintas zona waktu.
5. `<actor>`: Gabungan singkat `<user>-<host>` (mis. `ammar-laptop01`) agar run dari anggota tim atau perangkat berbeda mudah dibedakan.
6. `<uid6>`: 6 karakter heksadesimal acak (`16.777.216` kemungkinan) untuk menjamin **tidak ada tabrakan path** meskipun dua proses dibuat pada detik yang persis sama.

> **Larangan:** Jangan pernah menggunakan nama folder statis seperti `benchmarks/latest/`, `benchmarks/hasil/`, atau `benchmarks/final/` karena akan menimpa hasil run sebelumnya dan memicu konflik saat *merge Pull Request*.

## Isi Standar di Dalam Setiap Folder Run

| Nama File / Folder | Di-commit ke Git? | Fungsi |
| :--- | :---: | :--- |
| `metadata.json` | **Ya** | Metadata lengkap terstruktur (timestamp, commit, hardware, parameter, metrik) untuk komparasi otomatis. |
| `summary.md` | **Ya** | Ringkasan tabel Markdown yang langsung terbaca rapi di halaman GitHub oleh dosen/rekan tim. |
| `metrics.csv` | **Ya** | Satu baris ringkasan metrik tabular agar mudah diimpor ke Excel/Pandas. |
| `config.snapshot.json` | **Ya** | Salinan konfigurasi parameter pada saat pengujian dijalankan. |
| `raw/` | **Tidak (Diabaikan `.gitignore`)** | Tempat menyimpan log mentah berukuran besar (`.log`, `.jsonl`), dump prediksi, cache, atau checkpoint model di komputer lokal saja. |
