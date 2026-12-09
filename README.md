# Capstone Project Data Engineering — GROUP A03

> **Pembangunan Governed Data Mart Multi-Sumber dan Pipeline Hybrid Live-Batch untuk Pemantauan Volatilitas Harga Pangan, Anomali Iklim Sentra Pemasok, dan Peringatan Dini Intervensi Pasar DKI Jakarta**  
> Mata Kuliah: Data Engineering (S1 Sistem Informasi) — Edisi 2026

---

## 👥 Tim Penyusun (GROUP A03)

| NIM | Nama |
| :--- | :--- |
| **2410512043** | Muhammad Zaidan |
| **2410512060** | Fia Dwi Agustina |
| **2410512074** | Fadjar Malik Fadhilah |
| **2410512075** | Muhammad Ghalib Rafiqi |
| **2410512087** | Imam Hermawan Putra |

---

## 🚀 Panduan Mulai Cepat (Linux & Windows)

Project ini menggunakan profil **Mandatory Core** (`postgres`, `mysql`, `workbench`, `cloudbeaver`) agar ringan di laptop RAM 8–16 GB, ditambah profil opsional **`observability`** (Grafana 13.2.4) dan **`orchestration`** (Apache Airflow 3.1.2). Ikuti langkah berikut secara berurutan setelah `git clone` di komputer masing-masing.

### 1. Prasyarat Sistem
- **Windows**: Docker Desktop (backend **WSL2** aktif), PowerShell 5.1+ atau Git Bash. *(Disarankan clone di path lokal seperti `C:\Projects\de-capstone`, hindari folder sync OneDrive.)*
- **Linux**: Docker Engine + Docker Compose Plugin.
- **RAM**: minimal 8–16 GB disarankan, serta internet stabil pada build pertama & saat menjalankan pipeline Live REST API.

### 2. Clone Repository
```bash
git clone https://github.com/Zaidan59/de-capstone.git
cd de-capstone
```
*(File `.gitattributes` otomatis menjaga line-ending `LF` untuk seluruh script Linux agar aman saat di-clone dari Windows.)*

### 3. Inisialisasi Environment (`.env`)
Generate file `.env` lokal dengan password acak:
- **Linux / macOS / Git Bash**:
  ```bash
  bash scripts/lab.sh init
  # Opsional (Linux): sesuaikan PUID dan PGID di .env agar sama dengan `id -u` / `id -g`
  ```
- **Windows PowerShell**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 init
  ```

> [!IMPORTANT]
> File `.env` bersifat lokal/privat dan **tidak boleh di-commit** ke Git. Mengubah atau membuat ulang `.env` (misalnya saat *clone* ulang di PC yang sama) setelah volume Docker pertama kali terbuat tidak otomatis mengubah password user di dalam volume `pg_data`/`mysql_data`—dan dapat memicu error `Access denied` / `password authentication failed`. Jika ingin reset bersih volume DB agar sinkron dengan `.env` baru:
> ```bash
> docker compose down
> docker volume rm de-capstone-lab_mysql_data de-capstone-lab_pg_data
> ```

### 4. Nyalakan Layanan Inti (`up core`)
Membangun dan menjalankan PostgreSQL 16, MySQL 8.4, CloudBeaver, serta Webtop Workbench (XFCE + VSCodium + Apache Hop 2.19 + MySQL JDBC driver + Python + Java 21):
- **Linux / macOS / Git Bash**:
  ```bash
  bash scripts/lab.sh up core
  ```
- **Windows PowerShell**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 up core
  ```

### 5. Verifikasi, Setup Apache Hop & Muat Data Sumber
Tunggu beberapa detik setelah `up core` selesai hingga container `workbench` siap, lalu jalankan secara berurutan:

- **Linux / macOS / Git Bash**:
  ```bash
  bash scripts/lab.sh preflight     # Cek koneksi baseline (expected: 60 PostgreSQL, 3 MySQL)
  bash scripts/lab.sh hop-setup     # Registrasi Hop (capstone-local + docker-local) & verifikasi proyek
  bash scripts/lab.sh seed-food     # Muat 17 tabel harga pangan ke MySQL labsource
  bash scripts/lab.sh bootstrap-db  # Terapkan DDL RBAC, Staging, DQ, Curated Mart, & Semantic Views (idempoten)
  bash scripts/lab.sh run-etl       # Jalankan master workflow end-to-end (wf_main_etl.hwf)
  bash scripts/lab.sh test          # Verifikasi integritas mart, RBAC negative tests (6/6), & 3 acceptance tests TPID

  # Nyalakan Grafana Dashboard (http://localhost:3002):
  bash scripts/lab.sh up observability

  # Opsional: nyalakan Apache Airflow Scheduler (http://localhost:8086, DAG: a03_food_supply_daily_etl):
  bash scripts/lab.sh up orchestration

  # Opsional: segarkan file snapshot CSV API di workspace/data/ sesuai sumbernya:
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_openmeteo_weather.py
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_bmkg_forecast.py
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_fx_usd_idr.py
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_hbkn_holidays.py
  ```

- **Windows PowerShell**:
  ```powershell
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 preflight
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 hop-setup
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 seed-food
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 bootstrap-db
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 run-etl
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 test

  # Nyalakan Grafana Dashboard (http://localhost:3002):
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 up observability

  # Opsional: nyalakan Apache Airflow Scheduler (http://localhost:8086, DAG: a03_food_supply_daily_etl):
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\lab.ps1 up orchestration

  # Opsional: segarkan snapshot CSV API (Open-Meteo, BMKG, USD/IDR, HBKN):
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_openmeteo_weather.py
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_bmkg_forecast.py
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_fx_usd_idr.py
  docker compose exec -T -u abc workbench python /config/workspace/python/fetch_hbkn_holidays.py
  ```

> [!WARNING]
> **Penyebab Umum Pipeline `.hpl` Gagal di Hop GUI:**
> 1. **Langsung Run `.hpl` sebelum master workflow pernah jalan** — tabel `raw.*` dan `ops.pipeline_watermarks` di PostgreSQL dibuat otomatis oleh action `Ensure Raw & Ops` di dalam `wf_main_etl.hwf`, bukan oleh `.hpl` satuan (`relation "raw.xxx" does not exist`).
> 2. **Belum menjalankan `seed-food`** — `pl_ingest_pihps_mysql.hpl` membaca tabel `src_tradisional_*` & `src_modern_*` di MySQL `labsource` yang dibuat oleh `seed-food`.
> 3. **Baru `git pull` tanpa rebuild & re-setup** — setelah `git pull` update repo, wajib jalankan ulang `up core` → `hop-setup` → `seed-food` → `bootstrap-db` agar container `workbench` dan environment Hop (`capstone-local` + `docker-local`) ter-update.
> 4. **Tidak ada koneksi internet** — `pl_ingest_bmkg.hpl` & `pl_ingest_openmeteo_live.hpl` memanggil Live REST API secara langsung; bila dijalankan lewat `wf_main_etl.hwf`, kegagalan API setelah 3× retry otomatis beralih ke snapshot `ops.last_good_*` atau fallback CSV lokal (`pl_fallback_bmkg_csv.hpl` & `pl_fallback_openmeteo_csv.hpl`).

> **Catatan volume PostgreSQL lama**: Pada clone baru, `sql/postgres-init/01-create.sql`, `02-demo.sql`, dan `03-capstone-infra.sql` (schema `curated` & role RBAC `etl_writer`/`tpid_analyst`) berjalan otomatis saat volume PostgreSQL dibuat pertama kali. Jika meng-update repo dengan volume `pg_data` lama, jalankan sekali:
> ```bash
> docker compose exec -T postgres psql -U labuser -d labdata < sql/postgres-init/03-capstone-infra.sql
> ```

---

## ⚙️ Daftar Pipeline & Workflow Apache Hop (`workspace/hop-project/`)

Seluruh **32 pipeline `.hpl`** bersifat **single-flow linear** (1 target = 1 alur, tanpa jalur paralel dalam satu kanvas) dan dipisahkan ke subfolder per layer (`pipelines/raw/`, `pipelines/stg/`, `pipelines/dq/`, `pipelines/curated/`), lalu diorkestrasi secara modular dan berurutan lewat **1 Master Workflow + 5 Sub-Workflow**:

- Master workflow end-to-end **[`workflows/wf_main_etl.hwf`](workspace/hop-project/workflows/wf_main_etl.hwf)** aman dijalankan di *clean DB* (`Ensure Raw & Ops`), melacak `run_id` tunggal di `ops.pipeline_runs` & `ops.run_manifest`, memicu 5 sub-workflow berurutan, memperbarui `ops.pipeline_watermarks` (12 tabel `raw.*`), serta mencatat `FAILED` + `Abort` jika terjadi kegagalan:
  1. [`workflows/wf_00_ingest_live_weather.hwf`](workspace/hop-project/workflows/wf_00_ingest_live_weather.hwf) — Ingest Live API BMKG & Open-Meteo beserta *snapshot* + *cold-start CSV fallback* otomatis (mendukung parameter simulasi `SIMULATE_BMKG_FAIL` & `SIMULATE_OPENMETEO_FAIL`).
  2. [`workflows/wf_01_ingest_raw_batch.hwf`](workspace/hop-project/workflows/wf_01_ingest_raw_batch.hwf) — Ingest berurutan 13 pipeline batch, referensi CSV, & MySQL ke `raw.*`.
  3. [`workflows/wf_02_staging.hwf`](workspace/hop-project/workflows/wf_02_staging.hwf) — Pembersihan & standardisasi berurutan ke 5 tabel `stg.*`.
  4. [`workflows/wf_03_dq_and_reconcile.hwf`](workspace/hop-project/workflows/wf_03_dq_and_reconcile.hwf) — Eksekusi karantina (`stg.quarantine_records`), ringkasan `DQ-01..07` (`dq.quality_issues`), & rekonsiliasi independen `raw→stg` (`dq.reconciliation_log`).
  5. [`workflows/wf_04_curated_mart.hwf`](workspace/hop-project/workflows/wf_04_curated_mart.hwf) — Upsert visual 5 dimensi (`InsertUpdate`), muat `fact_food_supply_daily` (`TableOutput`), & rekonsiliasi independen `stg→curated`.

### Layer Raw (`pipelines/raw/` — 17 Pipeline)
| File Pipeline | Sumber (`SRC`) | Cara Ambil | Tabel Target PostgreSQL |
| :--- | :--- | :--- | :--- |
| `raw/pl_ingest_bmkg.hpl` | `SRC-08` | Live REST API BMKG (`retry 3×`) + `JsonInput` | `raw.bmkg_forecast` |
| `raw/pl_fallback_bmkg_csv.hpl` | `SRC-08` *(Fallback)* | `CSVInput` (`bmkg_station_ref.csv`) saat *cold-start outage* | `raw.bmkg_forecast` |
| `raw/pl_ingest_openmeteo_live.hpl` | `SRC-05..07` *(Live)* | Live REST API Open-Meteo (`retry 3×`) + `JsonInput` | `raw.openmeteo_live` |
| `raw/pl_fallback_openmeteo_csv.hpl` | `SRC-05..07` *(Fallback)* | `CSVInput` (`weather/openmeteo_live_latest.csv`) saat *cold-start outage* | `raw.openmeteo_live` |
| `raw/pl_ingest_ref_bbm.hpl` | `SRC-10` | `CSVInput` (`ref_bbm_esdm.csv`) | `raw.ref_bbm_esdm` |
| `raw/pl_ingest_ref_het.hpl` | `SRC-11` | `CSVInput` (`ref_bapanas_het.csv`) | `raw.ref_bapanas_het` |
| `raw/pl_ingest_ref_corridor.hpl` | `SRC-12` | `CSVInput` (`ref_supply_corridor.csv`) | `raw.ref_supply_corridor` |
| `raw/pl_ingest_openmeteo_archive.hpl` | `SRC-05..07` *(Arsip)* | `TextFileInput2` pada 6 CSV `cuaca *.csv` (skip 3 baris metadata) | `raw.openmeteo_archive` |
| `raw/pl_ingest_fx.hpl` | `SRC-09` | `CSVInput` (`bi_jisdor_daily.csv`) | `raw.fx_usd_idr` |
| `raw/pl_ingest_hbkn.hpl` | `SRC-13` | `CSVInput` (`ref_hbkn_calendar.csv`) | `raw.hbkn_calendar` |
| `raw/pl_ingest_info_pangan_jkt.hpl` | `SRC-04` *(Tahunan)* | `ExcelInput` (`info_pangan_jkt.xlsx`, sheet `Data`) | `raw.info_pangan_jkt` |
| `raw/pl_ingest_dki_komponen.hpl` | `SRC-04` *(Bulanan)* | `ExcelInput` (`data-harga-bahan-pokok-di-provinsi-dki-jakarta-komponen-data.xlsx`) | `raw.dki_harga_pokok_bulanan` |
| `raw/pl_ingest_pihps_mysql.hpl` | `SRC-01 & 02` | JDBC `lab-mysql` (`10` tabel `src_tradisional_*` & `src_modern_*`) | `raw.pihps_market_prices` |
| `raw/pl_ingest_pihps_produsen_beras.hpl`<br>`raw/pl_ingest_pihps_produsen_cabai_merah.hpl`<br>`raw/pl_ingest_pihps_produsen_cabai_rawit.hpl`<br>`raw/pl_ingest_pihps_produsen_bawang_merah.hpl` | `SRC-03` | `4` pipeline CSV tunggal berurutan (`beras` truncate, lainnya append) *(CSV `bawang_putih` hanya punya Kalut & NTB)* | `raw.pihps_produsen_prices` |

### Layer Staging, DQ & Curated (`pipelines/stg/`, `pipelines/dq/`, `pipelines/curated/` — 15 Pipeline)
| File Pipeline | Layer | Fungsi Utama | Tabel Target PostgreSQL |
| :--- | :--- | :--- | :--- |
| `stg/pl_stg_food_prices_daily.hpl` | Staging | Unpivot PIHPS, standarisasi komoditas/provinsi, hitung `daily_change_pct` | `stg.food_prices_daily` |
| `stg/pl_stg_dki_reference_prices.hpl` | Staging | Pembersihan referensi DKI & InfoPangan (termasuk `BERAS MUNCUL .I/I`) | `stg.dki_reference_prices` |
| `stg/pl_stg_weather.hpl` | Staging | Gabung `openmeteo_archive` + `live` + agregat harian `bmkg` (filter `8888`/`9999`), hitung `rain_7d_mm` (`RANGE 6 days`) | `stg.weather_daily` |
| `stg/pl_stg_fx_daily.hpl` | Staging | Deduplikasi kurs FX USD/IDR harian | `stg.fx_daily` |
| `stg/pl_stg_hbkn_daily.hpl` | Staging | Deduplikasi & klasifikasi kalender HBKN | `stg.hbkn_daily` |
| `dq/pl_dq_quarantine.hpl` | DQ | Karantina *append-only* per `run_id` untuk pelanggaran `DQ-01..07` | `stg.quarantine_records` |
| `dq/pl_dq_quality_issues.hpl` | DQ | Ringkasan audit 7 aturan `DQ-01..07` per `run_id` | `dq.quality_issues` |
| `dq/pl_dq_reconcile_raw_stg.hpl` | DQ | Rekonsiliasi independen 5 jalur `raw→stg` (`delta_rows`, `measure_delta`) | `dq.reconciliation_log` |
| `curated/pl_load_dim_commodity.hpl`<br>`curated/pl_load_dim_region_corridor.hpl`<br>`curated/pl_load_dim_date_hbkn.hpl`<br>`curated/pl_load_dim_regulation_het.hpl`<br>`curated/pl_load_dim_macro_logistics.hpl` | Curated | `TableInput -> InsertUpdate` idempoten 5 dimensi (`is_pre_hbkn_7d`, SCD2 HET/BBM, & FX forward-fill LOCF) | `curated.dim_*` (5 tabel) |
| `curated/pl_load_fact_food_supply.hpl` | Curated | `TableInput -> TableOutput` memuat fact harian (`MA14`, margin ketat `active_for_join`, risk index, early alert) | `curated.fact_food_supply_daily` |
| `dq/pl_dq_reconcile_stg_curated.hpl` | DQ | Rekonsiliasi independen `stg→curated` (`delta_rows = 0`, `measure_delta = 0.00`) | `dq.reconciliation_log` |

### Penjadwalan Harian Apache Airflow (`modules/airflow/dags/`)
- **[`a03_food_supply_daily_dag.py`](modules/airflow/dags/a03_food_supply_daily_dag.py)** (`dag_id: a03_food_supply_daily_etl`, jadwal harian `0 6 * * *` WIB): menjalankan `bootstrap_ddl >> run_hop_main_etl >> verify_mart_and_rbac`.
- **Login UI (`http://localhost:8086/`)**: Airflow 3.1.2 `standalone` membuat password admin acak di dalam container (bukan dari `.env`). Cek password-nya dengan:
  ```bash
  docker compose exec -T airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
  ```
  Setelah masuk UI, buka tab **DAGs** → pilih **`a03_food_supply_daily_etl`** → klik **Trigger (▶)** untuk run manual atau geser toggle **Unpause** agar berjalan otomatis tiap pukul `06:00 WIB`.
- Uji cepat DAG lewat CLI dari host setelah menjalankan `bash scripts/lab.sh up orchestration`:
  ```bash
  docker compose exec -T airflow airflow dags test a03_food_supply_daily_etl 2026-12-09
  ```

---

## 🖥️ Akses Aplikasi & Koneksi Database

Semua port hanya di-bind ke `127.0.0.1`:

| Aplikasi / Service | Profil | URL / Port Host (`127.0.0.1`) | Kredensial & Keterangan |
| :--- | :--- | :--- | :--- |
| **Workbench Desktop** | `core` | [https://localhost:3001/](https://localhost:3001/) (`3001`) | Desktop browser XFCE (Apache Hop GUI, VSCodium, Terminal).<br>• **User**: `student` (`WEBTOP_USER` di `.env`) \| **Password**: `WEBTOP_PASSWORD` di `.env`<br>*(Terima peringatan browser self-signed SSL untuk localhost; pastikan di Hop GUI aktif `capstone-local` dan `docker-local`.)* |
| **CloudBeaver (SQL Client)** | `core` | [http://localhost:8978/](http://localhost:8978/) (`8978`) | SQL client web. Setup user admin saat pertama kali dibuka.<br>*(Data Mart tersedia di schema `curated.*`, `mart.*` [view alias], dan `semantic.v_kpi_*`.)* |
| **Grafana Dashboard** | `observability` *(opsional)* | [http://localhost:3002/](http://localhost:3002/) (`3002`) | Jalankan dulu `bash scripts/lab.sh up observability`.<br>• **User**: `admin` \| **Password**: nilai hex 48-karakter `GRAFANA_ADMIN_PASSWORD` di `.env` *(bukan `admin` atau `WEBTOP_PASSWORD`)*<br>• Dashboard KPI & DataOps sudah ter-provision otomatis (`Group A03 - TPID DKI Jakarta`). |
| **Apache Airflow** | `orchestration` *(opsional)* | [http://localhost:8086/](http://localhost:8086/) (`8086`) | Jalankan dulu `bash scripts/lab.sh up orchestration`.<br>• **Login**: cek password acak hasil `standalone` di dalam container via:<br>  `docker compose exec -T airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated`<br>• DAG terjadwal harian `06:00 WIB`: `a03_food_supply_daily_etl` (`bootstrap_ddl` → `run_hop_main_etl` → `verify_mart_and_rbac`). |
| **PostgreSQL** (`labdata`) | `core` | `127.0.0.1:55432` (`55432`) | User: `labuser`, Password: `POSTGRES_PASSWORD` di `.env` (internal Docker: `postgres:5432`) |
| **MySQL** (`labsource`) | `core` | `127.0.0.1:53306` (`53306`) | User: `labmysql`, Password: `MYSQL_APP_PASSWORD` di `.env` (internal Docker: `mysql:3306`) |

*Port profil opsional lain pada [`compose.yaml`](compose.yaml) (lihat daftar lengkap di [`docs/SERVICE_MATRIX.md`](docs/SERVICE_MATRIX.md)):* `Kafka` (`29092`), `Flink UI` (`8081`), `MinIO API/Console` (`9000`/`9001`), `Superset` (`8088`), `Keycloak` (`8090`), `OpenMetadata` (`8585`).

> [!TIP]
> **Setting Koneksi di CloudBeaver (`http://localhost:8978/`):**
> Karena CloudBeaver berjalan di dalam Docker network `labnet`, **jangan gunakan `localhost`**:
> - **PostgreSQL**: Host `postgres` | Port `5432` | DB `labdata` | User `labuser` | Password `POSTGRES_PASSWORD` (`.env`)
> - **MySQL**: Host `mysql` | Port `3306` | DB `labsource` | User `labmysql` | Password `MYSQL_APP_PASSWORD` (`.env`, bukan `MYSQL_ROOT_PASSWORD`)
>   - Di tab **Driver Properties**, atur **`allowPublicKeyRetrieval` = `TRUE`** dan **`useSSL` = `FALSE`** agar tidak terkena error `Public Key Retrieval is not allowed` pada MySQL 8.4.

> [!NOTE]
> **Troubleshooting Login Grafana (`too many consecutive incorrect login attempts`):**
> Jika akun `admin` terblokir sementara akibat salah memasukkan password beberapa kali, tunggu ±5 menit atau reset volume `grafana_data` secara aman (datasource & 10 panel dashboard otomatis di-provision ulang):
> ```bash
> docker compose stop grafana && docker compose rm -f grafana
> docker volume rm de-capstone-lab_grafana_data
> bash scripts/lab.sh up observability
> ```

---

## 📁 Struktur Direktori

```text
de-capstone/
├── compose.yaml                    # Konfigurasi Docker Compose (core + profil observability Grafana & orchestration Airflow)
├── config/grafana/provisioning/    # Auto-provision datasource PostgreSQL & dashboard KPI Grafana
├── README.md                       # Panduan setup, pipeline, & alur kerja tim
├── SECURITY_AND_LIFECYCLE.md        # Klasifikasi data, cek secret, RBAC, & retensi (A03-26)
├── docker/                         # Dockerfile (workbench & airflow + MySQL JDBC + psql + HOP_AUDIT_FOLDER)
├── docs/                           # Proposal, Laporan Akhir terisi, rancangan mart, Evidence Workbook XLSX (EV-01..10), & panduan lab
├── modules/airflow/dags/           # DAG Airflow harian (a03_food_supply_daily_dag.py @ 06:00 WIB)
├── scripts/
│   ├── lab.sh                      # Helper script untuk Linux / macOS / Git Bash
│   └── lab.ps1                     # Helper script untuk Windows PowerShell
├── sql/
│   ├── mysql-init/01-source.sql    # DDL/seed starter MySQL labsource
│   ├── postgres-init/              # DDL/seed starter PostgreSQL + 03-capstone-infra.sql (curated & RBAC)
│   ├── 04-stg-dq-ops-ddl.sql       # DDL stg.*, stg.quarantine_records, dq.reconciliation_log, ops.run_manifest
│   ├── create_mart.sql             # DDL Star Schema curated.* (5 dim + 1 fact) & alias VIEW mart.*
│   ├── semantic_views.sql          # Views 3 KPI TPID, v_dki_reference_comparison, & v_dq_reconciliation_latest/_history + v_ops_run_slo
│   ├── mart_tests.sql              # Automated SQL mart assertions
│   └── test_rbac_and_acceptance.sql# Uji negatif RBAC tpid_analyst (6/6 denials) & 3 consumer acceptance tests
└── workspace/                      # Bind-mount ke /config/workspace di dalam Workbench
    ├── architecture/               # Kontrak desain, grain, mapping, lineage & runbook QA (DESIGN_* & RUNBOOK_*)
    ├── data/                       # 13 sumber data + SNAPSHOT_MANIFEST.md
    ├── evidence/                   # Log bukti pengujian lokal 01..05_*.txt (gitignored)
    ├── hop-project/                # Proyek Apache Hop 2.19 (pipelines/{raw,stg,dq,curated}, workflows)
    ├── java/                       # Smoke check Java 21 (SalesCheck.java)
    └── python/                     # Script loader & fetcher per sumber (load_food_to_mysql.py, fetch_*.py dengan retry)
```

---

## 🌿 Aturan Kerja Kelompok (Git Workflow)

1. **Tarik update terbaru sebelum bekerja**:
   ```bash
   git pull origin main
   ```
2. **Buat branch baru untuk setiap fitur/tugas**:
   ```bash
   git checkout -b feat/<nama-fitur>
   ```
3. **Commit dan push ke branch masing-masing** *(pastikan `.env` tidak pernah ikut ter-commit)*:
   ```bash
   git add .
   git commit -m "feat: implement data cleaning for garut weather"
   git push -u origin feat/<nama-fitur>
   ```
4. **Buka Pull Request (PR)** ke branch `main` di GitHub dan pastikan tidak ada conflict sebelum merge.

---

## 🛠️ Perintah Harian (Linux vs PowerShell)

| Tugas | Linux / Git Bash | Windows PowerShell |
| :--- | :--- | :--- |
| Cek status kontainer | `bash scripts/lab.sh status` | `.\scripts\lab.ps1 status` |
| Lihat log layanan | `bash scripts/lab.sh logs workbench` | `.\scripts\lab.ps1 logs workbench` |
| Masuk shell workbench | `bash scripts/lab.sh shell` | `.\scripts\lab.ps1 shell` |
| Registrasi ulang Hop | `bash scripts/lab.sh hop-setup` | `.\scripts\lab.ps1 hop-setup` |
| Bootstrap DDL & RBAC | `bash scripts/lab.sh bootstrap-db` | `.\scripts\lab.ps1 bootstrap-db` |
| Jalankan ETL end-to-end | `bash scripts/lab.sh run-etl` | `.\scripts\lab.ps1 run-etl` |
| Uji Mart, RBAC & KPI | `bash scripts/lab.sh test` | `.\scripts\lab.ps1 test` |
| Nyalakan / matikan Airflow | `bash scripts/lab.sh up orchestration` / `stop orchestration` | `.\scripts\lab.ps1 up orchestration` / `stop orchestration` |
| Backup PostgreSQL | `bash scripts/lab.sh backup` | `.\scripts\lab.ps1 backup` |
| Matikan layanan core | `bash scripts/lab.sh stop core` | `.\scripts\lab.ps1 stop core` |

> [!CAUTION]
> Jangan menjalankan `destroy` kecuali benar-benar ingin menghapus semua container **dan seluruh volume database**. Selalu jalankan `backup` terlebih dahulu.

Untuk inventaris versi sumber data (`D03`) lihat [SNAPSHOT_MANIFEST.md](workspace/data/SNAPSHOT_MANIFEST.md), panduan klasifikasi data & RBAC (`A03-26`) di [SECURITY_AND_LIFECYCLE.md](SECURITY_AND_LIFECYCLE.md), desain kontrak & lineage di [DESIGN_CONTRACT_LINEAGE_A03.md](workspace/architecture/DESIGN_CONTRACT_LINEAGE_A03.md), serta runbook & hasil uji QA di [RUNBOOK_AND_QA_A03.md](workspace/architecture/RUNBOOK_AND_QA_A03.md).
