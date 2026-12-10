# SPESIFIKASI FINAL DATA MART PRODUKSI: GOVERNED STAR SCHEMA & SEMANTIC LAYER (`ADR-02`)
**Proyek Capstone Data Engineering — Group A03**  
**Versi:** 2.0 (Final Production Implementation — Synchronized with `sql/create_mart.sql` & `sql/semantic_views.sql`)  
**Status Dokumen:** Aktif di Produksi (`curated.*`, `mart.*`, `semantic.*`) & Terverifikasi pada `RUN-13` (`2026-12-09`)

---

## 1. Latar Belakang Konsolidasi Arsitektur (`ADR-02`: Galaxy Schema → Star Schema)

Pada tahap perancangan konseptual awal ([01_dokumentasi_grain.md](01_dokumentasi_grain.md) s.d. [04_erd_draft.md](04_erd_draft.md) dan [DraftERD_Project03.drawio.png](DraftERD_Project03.drawio.png)), Data Mart dirancang menggunakan pola *Fact Constellation (Galaxy Schema)* berisi **12 tabel** (7 dimensi, 1 *bridge table*, dan 4 tabel fakta terpisah).

Melalui evaluasi rekayasa (**Architecture Decision Record `ADR-02`**), model fisik yang diimplementasikan di PostgreSQL 16 ([create_mart.sql](../../sql/create_mart.sql)) dikonsolidasikan menjadi **Governed Star Schema 6 Tabel (5 Tabel Dimensi + 1 Tabel Fakta Terpusat)** yang dilengkapi **Alias View `mart.*`** dan **7 View Semantik `semantic.*`** ([semantic_views.sql](../../sql/semantic_views.sql)).

### Matriks Pemetaan Konsolidasi (`12 Tabel Konseptual` → `6 Tabel Fisik + Semantic Views`)

| Tabel pada Rancangan Konseptual (`01..04`) | Lokasi Implementasi Fisik Final (`create_mart.sql` / `stg.*`) | Alasan Teknis Konsolidasi (`ADR-02`) |
| :--- | :--- | :--- |
| `dim_date_hbkn` | **`curated.dim_date_hbkn`** *(ditambah `is_pre_hbkn_7d`)* | Dipertahankan & diperkaya flag H-7 s.d. H-1 menjelang HBKN untuk pemicu KPI-03. |
| `dim_commodity` *(10 komoditas)* | **`curated.dim_commodity`** *(5 komoditas strategis)* | Difokuskan ketat pada 5 komoditas strategis sesuai ruang lingkup kontrak TPID (`DQ-05`). |
| `dim_region` + `dim_region_corridor` + `bridge_supply_corridor` | **`curated.dim_region_corridor`** *(9 baris `COR-01..09`)* | Menyatukan koordinat sentra, status verifikasi `OBSERVED_FDP`, dan flag tata kelola `active_for_join` ke dalam satu dimensi koridor sehingga menghilangkan *multi-hop bridge join*. |
| `dim_regulation_het` | **`curated.dim_regulation_het`** *(12 baris SCD Type-2)* | Dipertahankan utuh dengan pelacakan versi regulasi `valid_from` s.d. `valid_to`. |
| `dim_macro_logistics` + `fact_macro_logistics_daily` | **`curated.dim_macro_logistics`** *(1.806 baris harian)* | Mem-pivot tarif SCD Type-2 `Biosolar` & `Pertalite` bersama kurs `USD/IDR` (*forward-filled / LOCF*) per `date_sk` agar 1 tanggal tepat memiliki 1 baris makro (`1:1` dengan kalender, bebas *fan-out*). |
| `dim_market_tier` + `fact_food_price_daily` | **`stg.food_prices_daily`** → di-pivot ke **`curated.fact_food_supply_daily`** | Tingkat pasar (`tradisional`, `modern`, `produsen`) di-unpivot di staging (`55.576` baris), lalu dipasangkan langsung sebagai kolom metrik berdampingan di tabel fakta utama agar perhitungan margin dan gap HET tidak memerlukan *self-join*. |
| `fact_weather_daily` | **`stg.weather_daily`** → **`curated.fact_food_supply_daily`** | Metrik cuaca harian sentra, hujan kumulatif 7 hari (`RANGE 6 days`), dan hujan DKI disematkan langsung ke grain koridor harian untuk perhitungan langsung KPI-02 & KPI-03. |
| `fact_food_supply_daily` | **`curated.fact_food_supply_daily`** + **`semantic.v_kpi_*`** | Menjadi satu-satunya *Single Source of Truth* tabel fakta (`13.626` baris), dengan proteksi anti-*double-counting* di tingkat `semantic.v_kpi_early_intervention_alert`. |

---

## 2. Spesifikasi Grain Final (Tabel Fakta & Semantic Views)

### 2.1. Grain Tabel Fakta Inti (`curated.fact_food_supply_daily`)
- **Deklarasi Grain:**  
  *Satu baris merepresentasikan kondisi harga eceran konsumen DKI Jakarta (pasar tradisional & modern), kepatuhan regulasi HET/HAP, harga produsen & rasio margin pada koridor pemasok terverifikasi, serta metrik cuaca ekstrem sentra dan indeks risiko logistik pada **satu tanggal aktif, satu komoditas strategis, dan satu koridor pasokan**.*
- **Composite Primary Key:** `(date_sk, commodity_sk, region_corridor_sk)`
- **Volume Terverifikasi (`RUN-13`):** **`13.626` baris** (`1.514` tanggal aktif harga/cuaca × `9` koridor pasok `COR-01..09`), dengan **`0` duplikasi grain** (teruji otomatis di [mart_tests.sql](../../sql/mart_tests.sql)).

### 2.2. Grain Terkelola pada Layer Konsumsi (`semantic.*`)
Karena 1 komoditas dapat memiliki lebih dari 1 koridor pemasok di tabel fakta, konsumen analitik (`tpid_analyst` & dashboard Grafana) mengakses data melalui **Semantic Views** dengan grain yang telah dikunci:

| Nama View Semantik | Grain Baris (`1 Baris per ...`) | Filter / Agregasi Tata Kelola | Jumlah Baris (`RUN-13`) | Hak Akses `tpid_analyst` |
| :--- | :--- | :--- | :---: | :---: |
| `semantic.v_kpi_margin_ratio` | `full_date × corridor_id` | Filter ketat `active_for_join = TRUE` (`COR-01..04`) | `5.972` | `SELECT` (Allowed) |
| `semantic.v_kpi_weather_logistics_risk` | `full_date × corridor_id` | Filter `region_key IS NOT NULL` (`COR-01..08`) | `12.112` | `SELECT` (Allowed) |
| `semantic.v_kpi_early_intervention_alert` | **`full_date × commodity_code`** | `GROUP BY full_date, commodity_code` (`MAX` harga DKI, `BOOL_OR` cuaca/alert) — **mencegah double-counting harga DKI** | `7.570` | `SELECT` (Allowed) |
| `semantic.v_dki_reference_comparison` | `period_key (YYYYMM) × wilayah × raw_commodity` | Validasi silang harga bulanan Pemprov DKI vs rata-rata bulanan PIHPS DKI | `798` | `SELECT` (Allowed) |
| `semantic.v_dq_reconciliation_latest` | `layer_pair × source_table` (batch terakhir) | Ringkasan `6/6` pemeriksaan rekonsiliasi independen terbaru | `6` | **Ditolak (`REVOKE`)** |
| `semantic.v_dq_reconciliation_history` | `reconcile_id` (historis seluruh run) | Riwayat lengkap rekonsiliasi lintas `run_id` | Historis | **Ditolak (`REVOKE`)** |
| `semantic.v_ops_run_slo` | `manifest_id` (per step orkestrasi) | Telemetri durasi `duration_ms`, status, & `fallback_used` | Historis | **Ditolak (`REVOKE`)** |

---

## 3. Spesifikasi Final Business Key, Surrogate Key & SCD Type-2

| Tabel Dimensi (`curated.*`) | Surrogate Key (`PK`) | Business / Natural Key (`UK`) | Strategi Perubahan Data | Jumlah Baris (`RUN-13`) | Pipeline Pemuat Apache Hop |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`dim_commodity`** | `commodity_sk` (`serial`) | `commodity_code` (`beras`, `cabai_rawit_merah`, `cabai_merah_keriting`, `bawang_merah`, `bawang_putih`) | *Idempotent Upsert* (`InsertUpdate`, SCD Type-1) | `5` | `curated/pl_load_dim_commodity.hpl` |
| **`dim_region_corridor`** | `region_corridor_sk` (`serial`) | `corridor_id` (`COR-01` s.d. `COR-09`) | *Idempotent Upsert* + kunci tata kelola `active_for_join` | `9` | `curated/pl_load_dim_region_corridor.hpl` |
| **`dim_date_hbkn`** | `date_sk` (`integer` `YYYYMMDD`) | `full_date` (`2022-01-01` s.d. `2026-12-11`) | Kalender penuh + konsolidasi hari libur ganda + window `is_pre_hbkn_7d` | `1.806` | `curated/pl_load_dim_date_hbkn.hpl` |
| **`dim_regulation_het`** | `regulation_sk` (`serial`) | `reg_id` (`REG-01` s.d. `REG-12`) | **SCD Type-2** (`valid_from`, `valid_to`, `is_current`) untuk melacak perubahan Permendag/Perbadan/Kepka Bapanas | `12` | `curated/pl_load_dim_regulation_het.hpl` |
| **`dim_macro_logistics`** | `macro_sk` (`integer` `YYYYMMDD`) | `full_date` (`2022-01-01` s.d. `2026-12-11`) | **Hybrid SCD Type-2 BBM + LOCF FX**: pivot tarif `Biosolar`/`Pertalite` aktif per tanggal + *Last Observation Carried Forward* kurs USD/IDR untuk hari libur/akhir pekan | `1.806` | `curated/pl_load_dim_macro_logistics.hpl` |

---

## 4. Desain Join Produksi, Aturan Tata Kelola & Mitigasi Fan-Out

Implementasi di [pl_load_fact_food_supply.hpl](../../workspace/hop-project/pipelines/curated/pl_load_fact_food_supply.hpl) menerapkan **5 mekanisme pengaman join** agar bebas dari *fan-out*, *silent data loss*, maupun fabrikasi data:

1. **Pencegahan Fan-Out SCD Type-2 Regulasi HET (`dim_regulation_het`):**
   - Komoditas `beras` memiliki dua varian mutu di tabel regulasi (`Medium` dan `Premium`). Agar tidak menggandakan baris fakta beras menjadi 2×, join dikunci ke baseline TPID Zona 1 (`Medium`):
     ```sql
     JOIN curated.dim_regulation_het reg
       ON reg.commodity_code = c.commodity_code
      AND d.full_date BETWEEN reg.valid_from AND reg.valid_to
      AND (c.commodity_code <> 'beras' OR reg.varian_mutu = 'Medium')
     ```
2. **Pencegahan Fan-Out BBM & Data Loss Kurs Akhir Pekan (`dim_macro_logistics`):**
   - Dua jenis BBM (`Biosolar` & `Pertalite`) telah di-pivot menjadi dua kolom dalam satu baris tanggal yang sama, dan kekosongan kurs `USD/IDR` di hari Sabtu/Minggu diisi dengan kurs penutupan terakhir (`WHERE f.rate_date <= bd.full_date ORDER BY f.rate_date DESC LIMIT 1`), sehingga join ke fakta bersifat **`1:1` eksak** (`ON m.macro_sk = d.date_sk`).
3. **Isolasi Ketat Koridor Belum Terverifikasi (`active_for_join`):**
   - Hanya `COR-01..04` (`OBSERVED_FDP`, cabai Garut & Magelang) yang bernilai `active_for_join = TRUE`.
   - Join ke harga produsen sentra dikunci dengan syarat `ON rc.active_for_join = TRUE ...`, sehingga untuk `COR-05..09` (`PROPOSED_UNVERIFIED` / `NOT_VERIFIED`), kolom `corridor_produsen_price_rp` dan `supply_chain_margin_ratio` dijamin bernilai **`NULL`** (diverifikasi oleh Test #3 di `mart_tests.sql`).
4. **Penanganan Hari Pasar Tutup pada Moving Average 14 Hari (`MA14`):**
   - Pasar tradisional tutup pada akhir pekan/hari libur. `jkt_tradisional_ma14_rp` dihitung pada CTE `jkt_prices` sebelum di-join ke kalender penuh menggunakan `ROWS BETWEEN 13 PRECEDING AND CURRENT ROW` di atas hari observasi pasar nyata, tanpa mengarang angka harga sintetis di hari libur.
5. **Pencegahan Double-Counting Harga Konsumen DKI Lintas Koridor:**
   - Pada `semantic.v_kpi_early_intervention_alert`, baris multi-koridor diringkas kembali ke grain `(full_date, commodity_code)` menggunakan `MAX(jkt_tradisional_price_rp)` dan `BOOL_OR(supplier_is_extreme_weather)`.

---

## 5. Visualisasi Entity Relationship Diagram (ERD) Final

![Final ERD Star Schema Group A03](FinalERD_StarSchema_A03.png)

*(File sumber diagram yang dapat diedit tersedia di [FinalERD_StarSchema_A03.drawio](FinalERD_StarSchema_A03.drawio).)*

### Diagram Mermaid Star Schema Produksi (`curated.*`)

```mermaid
erDiagram
    dim_date_hbkn ||--o{ fact_food_supply_daily : "date_sk (1:M)"
    dim_commodity ||--o{ fact_food_supply_daily : "commodity_sk (1:M)"
    dim_region_corridor ||--o{ fact_food_supply_daily : "region_corridor_sk (1:M)"
    dim_regulation_het ||--o{ fact_food_supply_daily : "regulation_sk (SCD2 1:M)"
    dim_macro_logistics ||--o{ fact_food_supply_daily : "macro_sk (1:M)"

    dim_date_hbkn {
        integer date_sk PK "YYYYMMDD"
        date full_date UK
        integer year_num
        integer month_num
        integer day_num
        integer day_of_week
        boolean is_weekend
        boolean is_holiday
        text holiday_names
        text hbkn_category
        boolean is_hbkn_major
        boolean is_pre_hbkn_7d
    }

    dim_commodity {
        serial commodity_sk PK
        text commodity_code UK
        text commodity_name
        text unit
        boolean is_strategic
        timestamptz updated_at
    }

    dim_region_corridor {
        serial region_corridor_sk PK
        text corridor_id UK "COR-01..09"
        text region_key
        text region_name
        text province_code
        text province_name
        text commodity_code
        text pasar_tujuan
        text corridor_type
        text verification_status
        boolean active_for_join "TRUE only COR-01..04"
        numeric latitude_ref
        numeric longitude_ref
        text notes
        timestamptz updated_at
    }

    dim_regulation_het {
        serial regulation_sk PK
        text reg_id UK "REG-01..12"
        text commodity_code
        text varian_mutu
        text jenis_batas
        numeric batas_bawah_rp
        numeric batas_atas_rp
        text dasar_regulasi
        date valid_from
        date valid_to
        boolean is_current
    }

    dim_macro_logistics {
        integer macro_sk PK "YYYYMMDD"
        date full_date UK
        numeric usd_idr_rate "LOCF filled"
        numeric biosolar_rp_per_liter "SCD2"
        numeric pertalite_rp_per_liter "SCD2"
        text bbm_regulasi
        timestamptz updated_at
    }

    fact_food_supply_daily {
        integer date_sk PK,FK
        integer commodity_sk PK,FK
        integer region_corridor_sk PK,FK
        integer regulation_sk FK
        integer macro_sk FK
        date full_date
        numeric jkt_tradisional_price_rp
        numeric jkt_modern_price_rp
        numeric jkt_tradisional_ma14_rp
        numeric jkt_price_dev_ma14_pct
        numeric corridor_produsen_price_rp
        numeric het_batas_atas_rp
        numeric het_compliance_gap_rp
        boolean is_above_het
        numeric supply_chain_margin_ratio
        numeric supplier_temp_max_c
        numeric supplier_rain_mm
        numeric supplier_rain_7d_mm
        numeric supplier_wind_max_kmh
        boolean supplier_is_extreme_weather
        numeric jkt_rain_mm
        numeric weather_logistics_risk_index
        boolean early_intervention_alert_flag
        text alert_level
        timestamptz loaded_at
    }
```

---

## 6. Rujukan DDL, Alias Skema `mart.*`, dan Kontrol RBAC

- **DDL Fisik Utama:** [sql/create_mart.sql](../../sql/create_mart.sql) (membuat 6 tabel `curated.*`, 3 composite B-Tree index pada tabel fakta, serta 6 read-only alias `VIEW` di skema `mart.*` tanpa duplikasi penyimpanan).
- **DDL Semantic Layer:** [sql/semantic_views.sql](../../sql/semantic_views.sql) (membuat 4 consumer KPI/reference views dan 3 internal governance/SLO views).
- **Penegakan RBAC Least-Privilege:**
  - `etl_writer`: Akses baca/tulis penuh untuk proses ETL Apache Hop.
  - `tpid_analyst`: Hanya diizinkan `SELECT` pada `curated.*`, `mart.*`, dan 4 view konsumen di `semantic.*` (teruji menolak `6/6` percobaan akses ilegal pada [sql/test_rbac_and_acceptance.sql](../../sql/test_rbac_and_acceptance.sql)).
