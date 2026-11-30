# DM Financial & Risk Intelligence Dashboard

Aplikasi **Business Intelligence (BI) & Reporting Dashboard** berbasis **Python** dan **Streamlit** untuk mengotomatisasi pembersihan data (*ETL / Data Cleansing*), mengevaluasi beban kerugian transaksi, memantau kinerja admin layanan, serta memproyeksikan arus keuntungan dan kerugian operasional tahun 2026.

---

## Latar Belakang & Tujuan

Pengolahan data komplain dan kendala transaksi pasca-penjualan secara manual rentan terhadap kesalahan perhitungan nominal ganda (*double counting*) akibat satu nomor transaksi yang memiliki beberapa tiket kendala sekaligus, serta sulit digunakan untuk memantau tren lintas bulan.

Dashboard ini dibangun untuk:
1. **Mengotomatisasi Proses ETL (*Extract, Transform, Load*):** Mengubah data transaksi mentah (`.xlsx`) menjadi data terstruktur siap analisis tanpa perlu pengolahan manual berulang.
2. **Mengidentifikasi Akar Kerugian Terbesar:** Memetakan kategori kendala yang paling membebani keuangan perusahaan menggunakan pendekatan klasifikasi risiko dan analisis Pareto.
3. **Memantau Beban Kerja Operasional:** Mengevaluasi volume penanganan tiket serta rasio penyelesaian oleh masing-masing Admin Service.
4. **Proyeksi Arus Keuntungan & Kerugian 2026:** Menyediakan simulasi berbasis data aktual kuartal pertama (Januari–Maret 2026) untuk memproyeksikan kinerja keuangan hingga bulan berjalan (November 2026).

---

## Fitur Utama

1. **Automated ETL & Data Cleansing Pipeline**
   - Validasi struktur kolom wajib pada file Excel mentah (`.xlsx`) secara otomatis.
   - Penghapusan baris duplikat identik (*exact duplicates*) dan baris kosong/sampah.
   - Ekstraksi tanggal transaksi otomatis dari pola kode `SELL-YYYY-MMDD-XXXX` serta imputasi tanggal logis pada periode aktif Q1 2026 untuk kode non-`SELL` (`ML#`, `TAKE-`, `CSR-`, dll.).
   - Deduplikasi tingkat transaksi unik (*transaction-level deduplication*) dengan prioritas tingkat kerugian tertinggi agar nilai nominal Rupiah akurat.
2. **Pemisahan Arus Keuntungan vs. Beban Kerugian**
   - Klasifikasi otomatis 19 jenis kendala menjadi **3 Tier Dampak Finansial**:
     - **Tier 1 — Kerugian Langsung (*Direct Loss*):** *Data Hilang, Hackback, Claim Garansi, Beda Spesifikasi, Admin Bermasalah, Refund*.
     - **Tier 2 — Risiko & Eskalasi (*High Risk*):** *Kontak GM, Akun Nabrak, Third Party, Trick, Amankan Akun, Bayar 2 Bulan*.
     - **Tier 3 — Teknis Ringan / Terselamatkan (*Profit Base*):** *Ganti Email, Login Zimbra, Login Moonton, Ganti Password Zimbra, Zimbra Internal / Localhost, Masalah Lain, Gmail Non*.
   - Pemisahan kartu KPI antara **Omzet Terselamatkan (Profit Base)** dan **Kerugian Langsung (Direct Loss)**.
3. **Proyeksi Keuangan 2026 (Q1 Aktual s.d. November 2026)**
   - Simulasi interaktif menggunakan *slider* **Parameter Margin Keuntungan Bersih** dan **Parameter Perbaikan Operasional Bulanan**.
   - Menggunakan metode *Weighted Moving Average* (pembobotan 50% Maret, 30% Februari, 20% Januari) dari data aktual 3 bulan awal untuk memproyeksikan kinerja kuartal kedua (April–Juni 2026) hingga bulan berjalan (Juli–November 2026).
4. **Analisis Akar Masalah (Pareto) & Evaluasi Admin**
   - Pemeringkatan sumber kerugian terbesar perusahaan beserta rata-rata nilai kerugian per transaksi.
   - Grafik distribusi beban kerja tiket pada Top 15 Admin Service berdasarkan kategori dampak.
5. **Penyimpanan Terstruktur (SQLite)**
   - Data hasil olahan disimpan secara lokal ke dalam database relasional `dm_reporting.db` sehingga dashboard dapat diakses secara instan tanpa mengulang proses *cleaning*.

---

## Struktur Proyek

```text
dashboard-dm/
├── app.py                # Kode utama aplikasi Streamlit & pipeline ETL
├── requirements.txt      # Daftar pustaka (library) Python yang dibutuhkan
├── dm_reporting.db       # Database SQLite lokal (otomatis dibuat saat upload data)
├── .gitignore            # Daftar file yang diabaikan oleh Git
└── README.md             # Dokumentasi proyek
```

---

## Teknologi yang Digunakan

- **Bahasa Pemrograman:** Python 3.10+
- **Framework Web & Dashboard:** Streamlit
- **Pengolahan & Analisis Data:** Pandas, NumPy, OpenPyXL
- **Visualisasi Interaktif:** Plotly
- **Basis Data Lokal:** SQLite3

---

## Cara Menjalankan di Lokal

### 1. Clone Repositori
```bash
git clone https://github.com/NaufalMS29/nama-repositori-anda.git
cd nama-repositori-anda
```
*(Sesuaikan `nama-repositori-anda` dengan nama repositori GitHub Anda).*

### 2. Instalasi Dependensi
Pastikan Python 3.10 atau versi lebih baru sudah terpasang di sistem Anda, lalu jalankan perintah berikut untuk menginstal seluruh pustaka yang diperlukan:
```bash
pip install -r requirements.txt
```

### 3. Jalankan Aplikasi Dashboard
```bash
streamlit run app.py
```
Setelah perintah dijalankan, server lokal akan aktif dan membuka dashboard secara otomatis di browser pada alamat **`http://localhost:8501`**.

---

## Panduan Penggunaan Aplikasi

1. **Unggah & Bersihkan Data Mentah:**
   - Buka halaman **Upload & ETL Data Mentah** melalui menu navigasi di bilah kiri (*sidebar*).
   - Unggah file Excel mentah (`.xlsx`) yang memuat kolom `Nomor Transaksi`, `Harga Jual`, `Jenis Masalah`, dan `Admin Service Proses`.
   - Klik tombol **Proses & Simpan ke Database**. Sistem akan menampilkan ringkasan statistik pembersihan data dan menyimpannya ke `dm_reporting.db`.
2. **Eksplorasi Executive Dashboard:**
   - Pindah ke halaman **Executive Dashboard** di bilah kiri.
   - Gunakan filter **Periode Bulan Aktual** dan **Kategori Dampak Finansial** di *sidebar* untuk menyaring data historis.
   - Atur *slider* simulasi pada tab **Proyeksi Keuntungan & Kerugian 2026** untuk melihat dampak perubahan margin keuntungan maupun efisiensi operasional terhadap proyeksi keuangan hingga November 2026.
   - Buka tab **Analisis Akar Kerugian (Pareto)**, **Kinerja & Beban Kerja Admin**, dan **Audit Data Bersih & Tanggal** untuk meninjau rincian operasional secara menyeluruh.