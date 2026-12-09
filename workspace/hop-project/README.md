# Apache Hop Project — GROUP A03 (`capstone-local`)

Proyek Apache Hop `2.19.0` untuk pipeline hybrid live-batch **GROUP A03** (TPID DKI Jakarta). Seluruh **32 pipeline (`.hpl`)** bersifat *single-flow linear* (1 target per file) dan diorkestrasi berurutan melalui **1 Master Workflow + 5 Sub-Workflow (`.hwf`)**.

## 1. Struktur Proyek & Koneksi

- **Project**: `capstone-local` | **Environment**: `docker-local` | **Run Config**: `local`
- **Koneksi RDBMS**:
  - `lab-postgres` — PostgreSQL 16 (`postgres:5432`, DB `labdata`, schema `raw`, `stg`, `dq`, `ops`, `curated`, `mart`, `semantic`)
  - `lab-mysql` — MySQL 8.4 (`mysql:3306`, DB `labsource`, sumber PIHPS `src_tradisional_*` & `src_modern_*`)
  - *(Semua kredensial dibaca otomatis dari environment variable Docker, tidak pernah hardcode password.)*

## 2. Arsitektur Workflow Modular

- **Master Workflow**: `workflows/wf_main_etl.hwf` (`Start -> Ensure Raw & Ops -> Init Snapshot & Run -> 5 Sub-Workflows -> Log Run Manifest -> Success`, serta cabang `Log Workflow Failure -> Abort Workflow`)
  1. `workflows/wf_00_ingest_live_weather.hwf` — Live REST API BMKG & Open-Meteo (`retry 3×`) + *Tier-1 Snapshot* (`ops.last_good_*`) + *Tier-2 Cold-Start CSV Fallback* (`SIMULATE_BMKG_FAIL`, `SIMULATE_OPENMETEO_FAIL`)
  2. `workflows/wf_01_ingest_raw_batch.hwf` — 13 pipeline batch, referensi CSV, & MySQL secara berurutan (`pipelines/raw/`)
  3. `workflows/wf_02_staging.hwf` — 5 pipeline staging & standarisasi secara berurutan (`pipelines/stg/`)
  4. `workflows/wf_03_dq_and_reconcile.hwf` — karantina, audit `DQ-01..07`, & rekonsiliasi `raw->stg` (`pipelines/dq/`)
  5. `workflows/wf_04_curated_mart.hwf` — 5 dimensi (`TableInput -> InsertUpdate`), 1 fakta (`TableInput -> TableOutput`), & rekonsiliasi `stg->curated` (`pipelines/curated/` + `pipelines/dq/`)

## 3. Cara Menjalankan

1. **Via Hop GUI (Workbench `https://localhost:3001/`)**: pastikan project `capstone-local` dan environment `docker-local` aktif, lalu buka dan jalankan `workflows/wf_main_etl.hwf`. *(Jangan jalankan `.hpl` satuan sebelum `wf_main_etl.hwf` pernah membuat tabel `raw.*` dan sebelum `seed-food` mengisi MySQL.)*
2. **Via CLI**:
   ```bash
   bash scripts/lab.sh hop-setup
   bash scripts/lab.sh seed-food
   bash scripts/lab.sh bootstrap-db
   bash scripts/lab.sh run-etl
   ```
3. **Via Apache Airflow (`orchestration` profile, `http://localhost:8086/`)**:
   - Aktifkan dengan `bash scripts/lab.sh up orchestration`.
   - DAG **`a03_food_supply_daily_etl`** terjadwal harian pukul `06:00 WIB` (`bootstrap_ddl >> run_hop_main_etl >> verify_mart_and_rbac`) dan memanggil `wf_main_etl.hwf` menggunakan `hop-run.sh`.
