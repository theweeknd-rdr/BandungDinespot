# Ringkasan Benchmark: `<scenario_name>`

- **Run ID:** `<run_id>`
- **Waktu (UTC):** `<created_at_utc>`
- **Waktu (Lokal):** `<created_at_local>`
- **Commit / Branch:** `<commit_short>` (`<branch>`) — Dirty: `<is_dirty>`
- **Mesin / Lingkungan:** `<username>@<hostname>` | `<os>` (`<arch>`, `<cpu_cores_logical>` logical cores)
- **Status Run:** `<status>`

## 1. Parameter Pengujian

| Parameter | Nilai |
| :--- | :--- |
| `dataset` | `...` |
| `sample_size` | `...` |
| `batch_size` | `...` |
| `seed` | `42` |

## 2. Metrik Utama

| Metrik | Nilai | Keterangan |
| :--- | :--- | :--- |
| `latency_p50_ms` | `-` | Median waktu respons (ms) |
| `latency_p95_ms` | `-` | Persentil ke-95 waktu respons (ms) |
| `throughput_req_per_sec` | `-` | Jumlah request/data per detik |
| `accuracy_pct` | `-` | Akurasi model (%) |
| `f1_macro` | `-` | Skor Macro-F1 (0.0 - 1.0) |
| `peak_memory_mb` | `-` | Puncak pemakaian RAM (MB) |

## 3. Catatan & Temuan

- Tujuan pengujian: ...
- Anomali / observasi: ...
- File log mentah disimpan lokal di `./raw/` (tidak di-commit ke Git).
