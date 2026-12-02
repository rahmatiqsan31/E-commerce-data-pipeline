# E-Commerce Data Pipeline (Olist)

Pipeline data end-to-end untuk data transaksi e-commerce: ingest ke PostgreSQL, transformasi dengan dbt menjadi **star schema**, dijalankan berurutan dengan **Prefect**, dan divisualisasikan dengan **Power BI**.

Proyek ini dibuat untuk mempraktikkan alur kerja data engineering dari awal sampai akhir: data mentah, data bersih, data siap analisis, pengujian kualitas data, dan orkestrasi.

![Dashboard](docs/dashboard.png)

## Arsitektur

```mermaid
flowchart LR
    A["CSV Olist (Kaggle)"] --> B["Python: ingest per hari"]
    B --> C[("PostgreSQL<br/>schema raw")]
    C --> D["dbt: staging (9 view)"]
    D --> E["dbt: marts (star schema)"]
    E --> F["Power BI Dashboard"]
    G["Prefect flow"] -.-> B
    G -.-> D
    G -.-> E
```

## Tech stack

Python 3.11, PostgreSQL 17, dbt-core 1.12 (adapter postgres), Prefect 3, Power BI Desktop, Git.

## Layer data

| Layer | Isi |
|---|---|
| `raw` | 9 tabel mentah apa adanya (semua kolom bertipe teks) plus kolom `_ingested_at` |
| `staging` | 9 view: cast tipe data (teks menjadi tanggal dan angka), rename kolom |
| `marts` | Star schema: `fct_order_items` dan 4 dimensi (`dim_customers`, `dim_products`, `dim_sellers`, `dim_date`) |

![Star schema](docs/model_view.png)

## Keputusan teknis

- **Layer raw menyimpan semua kolom sebagai teks.** Layer mentah harus menerima data apa adanya tanpa gagal karena data kotor. Pembersihan dan cast tipe dilakukan di staging.
- **Ingest idempotent.** Data dimuat per hari dengan pola hapus baris hari itu lalu insert ulang, sehingga pipeline aman dijalankan berulang tanpa membuat data ganda. Diuji dengan menjalankan load yang sama dua kali (jumlah baris tidak berubah), dan backfill penuh menghasilkan jumlah yang sama dengan load awal (99.441 order dan 112.650 item).
- **Star schema.** Satu tabel fakta di tingkat item pesanan, dikelilingi dimensi pelanggan, produk, penjual, dan tanggal.
- **Data quality gate.** 22 tes dbt (`unique`, `not_null`, `relationships`). Jika `dbt test` gagal, flow Prefect ditandai gagal.
- **Orkestrasi dengan Prefect.** Tiga langkah berurutan: ingest, `dbt run`, `dbt test`. Langkah ingest punya retry 2 kali.

## Definisi metrik

- **Total Omzet** = jumlah `price + freight_value` (harga barang ditambah ongkos kirim), dalam **Real Brasil (BRL)**.
- **Persen Telat** = porsi item yang sudah terkirim dengan tanggal terima lebih lambat dari estimasi. Dihitung **per item**, bukan per order.
- **Jumlah Order** = jumlah `order_id` unik di tabel fakta, yaitu order yang memiliki item.

## Hasil dan temuan

- Total omzet **15,84 juta BRL** dari **98.666 order** yang memiliki item. Total order di data mentah 99.441. Selisih 775 order tidak memiliki item (603 `unavailable`, 164 `canceled`, 5 `created`, 2 `invoiced`, 1 `shipped`).
- Omzet bulanan naik sepanjang 2017 dan bertahan di kisaran 1 juta BRL lebih per bulan sejak akhir 2017.
- Kategori dengan omzet tertinggi: `health_beauty`, `watches_gifts`, `bed_bath_table`.
- Persentase item telat secara keseluruhan **7,91%**.
- Persen telat per bulan tidak naik terus: 0,9% (Okt 2016), 5,6% (Mar 2017), 8,2% (Des 2017), lalu melonjak ke 15,7% (Feb 2018) dan puncak **20,5% (Mar 2018)**, sebelum turun ke 4,8% (Apr 2018) dan 1,3% (Jun 2018). Penyebab lonjakan tidak diselidiki di proyek ini.
- Persen telat tertinggi per state pelanggan: AL 24,1%, MA 20,4%, SE 16,3%. Ketiganya bervolume kecil (375 sampai 800 item). RJ memiliki 13,0% dari 14.146 item, sehingga jumlah item telatnya jauh lebih besar secara absolut (kira-kira 1.800 item, dihitung dari persentase yang dibulatkan, dibanding sekitar 100 item di AL).

## Cara menjalankan

Kebutuhan: Python 3.11, PostgreSQL, Git. Contoh perintah untuk PowerShell di Windows.

```powershell
# 1. Clone dan siapkan environment
git clone https://github.com/rahmatiqsan31/E-commerce-data-pipeline.git
cd E-commerce-data-pipeline
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Download dataset (Brazilian E-Commerce by Olist, Kaggle)
#    lalu taruh semua file CSV di folder data\raw\

# 3. Konfigurasi koneksi database
Copy-Item .env.example .env       # isi PG_PASSWORD di file .env

# 4. Buat database
psql -U postgres -c "CREATE DATABASE ecommerce_dw;"

# 5. Muat data mentah, lalu muat ulang tabel transaksi per hari (idempotent)
python ingest/load_raw.py
python ingest/load_incremental.py --start 2016-01-01 --end 2018-12-31

# 6. Konfigurasi dbt (file ini berisi password, jangan di-commit)
mkdir $HOME\.dbt
Copy-Item ecommerce_dbt\profiles.yml.example $HOME\.dbt\profiles.yml

# 7. Jalankan seluruh pipeline lewat Prefect (ingest, dbt run, dbt test)
python flows/daily_pipeline.py
```

Menjalankan dbt secara manual:

```powershell
cd ecommerce_dbt
dbt run
dbt test
```

## Struktur repo

```
.
├── ingest/
│   ├── load_raw.py            # muat 9 tabel mentah (full refresh)
│   └── load_incremental.py    # muat per hari, idempotent, mendukung backfill
├── ecommerce_dbt/
│   ├── models/staging/        # 9 model staging + tes
│   ├── models/marts/          # star schema + tes
│   └── profiles.yml.example
├── flows/
│   └── daily_pipeline.py      # flow Prefect
├── docs/                      # screenshot dashboard dan model
├── .env.example
├── requirements.txt
└── README.md
```

## Keterbatasan dan rencana

- Dataset bersifat statis; aliran data harian disimulasikan dengan memecah order berdasarkan tanggal pembelian.
- Berjalan di PostgreSQL lokal, belum di cloud warehouse.
- Persen telat hanya menghitung item yang sudah terkirim. Item yang belum terkirim berkisar 1,0 sampai 2,4% per bulan pada Feb sampai Agu 2018, terlalu kecil untuk menjelaskan penurunan dari 20,5% ke 4,8%.
- Bulan dengan sampel sangat kecil (2016-09, 2016-12, 2018-09) dikeluarkan dari grafik tren. Tidak ada transaksi tercatat pada Nov 2016.
- Rencana: migrasi ke cloud warehouse (BigQuery), orkestrasi dengan Airflow, dan penjadwalan harian otomatis.

## Sumber data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) di Kaggle. Data tidak disertakan di repo ini; periksa lisensi dan ketentuan di halaman dataset sebelum memakainya.

Dibuat oleh [@rahmatiqsan31](https://github.com/rahmatiqsan31).
