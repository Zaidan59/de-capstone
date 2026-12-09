# Operations Runbook, QA Evidence & Handover Guide (Group A03)

Covers Milestone Tasks: **A03-13** (Bootstrap Clean DB), **A03-23** (RBAC Tests), **A03-24** (Master Workflow & Airflow Scheduling), **A03-27** (Failure Recovery & Runbook), **A03-28** (Observability & SLO), **A03-29** (DQ Negative Tests), **A03-30** (Final Reconciliation), **A03-31/32** (Grafana Dashboard & 3 Acceptance Tests), **A03-33/34/35** (Clean-Room Demo, Handover & AI Disclosure).

---

## 1. End-to-End Execution, Bootstrap & Airflow Scheduling (`A03-13`, `A03-24`, `A03-33`)

### Clean Database Schema Bootstrap (`A03-13`)
All SQL DDL scripts are idempotent and tested against PostgreSQL 16 (`bash scripts/lab.sh bootstrap-db`):
```bash
psql -v ON_ERROR_STOP=1 -U labuser -d labdata -f sql/postgres-init/01-create.sql
psql -v ON_ERROR_STOP=1 -U labuser -d labdata -f sql/postgres-init/03-capstone-infra.sql
psql -v ON_ERROR_STOP=1 -U labuser -d labdata -f sql/04-stg-dq-ops-ddl.sql
psql -v ON_ERROR_STOP=1 -U labuser -d labdata -f sql/create_mart.sql
psql -v ON_ERROR_STOP=1 -U labuser -d labdata -f sql/semantic_views.sql
```

### Apache Hop Pipeline & Workflow Layout (`workspace/hop-project/`)
- `pipelines/raw/` (`15` single-flow ingestion pipelines for `SRC-01..13` + `pl_fallback_bmkg_csv.hpl` & `pl_fallback_openmeteo_csv.hpl`)
- `pipelines/stg/` (`pl_stg_food_prices_daily.hpl`, `pl_stg_dki_reference_prices.hpl`, `pl_stg_weather.hpl` [7d `RANGE` window], `pl_stg_fx_daily.hpl`, `pl_stg_hbkn_daily.hpl`)
- `pipelines/dq/` (`pl_dq_quarantine.hpl`, `pl_dq_quality_issues.hpl`, `pl_dq_reconcile_raw_stg.hpl`, `pl_dq_reconcile_stg_curated.hpl` — unified `run_id`, append-only quarantine, independent reconciliation)
- `pipelines/curated/` (`5` `pl_load_dim_*.hpl` via `TableInput -> InsertUpdate` + `pl_load_fact_food_supply.hpl` via `TableInput -> TableOutput`)
- `workflows/wf_main_etl.hwf` — clean-DB safe modular master workflow (`wf_00..04`: `Ensure Raw & Ops` -> `Init Snapshot & Run` -> `raw` -> `stg` -> `dq` -> `curated` -> `ops.run_manifest` & `ops.pipeline_watermarks` + `Abort` failure handler)

Run manually via helper script or Hop CLI:
```bash
bash scripts/lab.sh run-etl
```

### Scheduled Daily Orchestration with Apache Airflow (`up orchestration`)
- **DAG**: `modules/airflow/dags/a03_food_supply_daily_dag.py` (`dag_id: a03_food_supply_daily_etl`, `schedule: 0 6 * * *` WIB).
- **Tasks**: `bootstrap_ddl >> run_hop_main_etl >> verify_mart_and_rbac`.
- **Start & Test**:
  ```bash
  bash scripts/lab.sh up orchestration   # http://127.0.0.1:8086
  docker compose exec -T airflow airflow dags list-import-errors
  docker compose exec -T airflow airflow dags test a03_food_supply_daily_etl 2026-12-09
  ```

---

## 2. Failure Handling, Controlled Recovery & Runbook (`A03-27`)

### Resilience Mechanisms
1. **HTTP Retries**: Live API `Rest` transforms (`pl_ingest_bmkg.hpl`, `pl_ingest_openmeteo_live.hpl`) and Python `fetch_*.py` (`get_with_retry`) use `3x` retries (`2s` backoff, `15–20s` timeout).
2. **Pre-Run Snapshot & Cold-Start CSV Fallback**: `wf_main_etl.hwf` snapshots `raw.bmkg_forecast` and `raw.openmeteo_live` into `ops.last_good_*` before calling live APIs. If the API fails (`SIMULATE_BMKG_FAIL=Y` / `SIMULATE_OPENMETEO_FAIL=Y`), it restores from `ops.last_good_*` (`RECOVERED_FALLBACK`). If `ops.last_good_*` is empty (cold-start outage), it routes automatically to `pl_fallback_bmkg_csv.hpl` / `pl_fallback_openmeteo_csv.hpl` (`RECOVERED_CSV_FALLBACK`).

### Observed Controlled Outage & Recovery Tests (2026-12-09, `workspace/evidence/02_outage_recovery_test.txt`)
- **Snapshot fallback (`run_id = 9`, `SIMULATE_BMKG_FAIL=Y`)**: `01_ingest_bmkg_fallback` restored `121` rows (`RECOVERED_FALLBACK`, `fallback_used = TRUE`), completed `SUCCESS_WITH_FALLBACK` in **`7.88s`**.
- **Cold-start CSV fallback (`run_id = 10`, empty `raw`/`last_good`, `SIMULATE_BMKG_FAIL=Y` & `SIMULATE_OPENMETEO_FAIL=Y`)**: `pl_fallback_bmkg_csv.hpl` restored `120` rows and `pl_fallback_openmeteo_csv.hpl` restored `60` rows (`RECOVERED_CSV_FALLBACK`), completed `SUCCESS_WITH_FALLBACK` in **`4.57s`**.
- **Post-outage live recovery (`run_id = 11`)**: restored live APIs -> `SUCCESS` (`fallback_used = FALSE`) in **`11.38s`**.

### Operator Recovery Runbook
- **Symptom**: `ops.pipeline_runs.status = 'SUCCESS_WITH_FALLBACK'` or `ops.run_manifest.fallback_used = TRUE`.
- **Action**:
  1. Inspect `ops.run_manifest` (`error_message`, `completed_at`).
  2. Test external endpoint reachability from `workbench` or `airflow` (`curl -I https://api.bmkg.go.id/...`).
  3. Re-run `bash scripts/lab.sh run-etl` (or trigger `a03_food_supply_daily_etl` in Airflow) and verify `fallback_used = FALSE`.

---

## 3. Observability & SLI/SLO Summary (`A03-28`)
- **End-to-End Runtime SLI (`wf_main_etl` / Airflow DAG)**: `4.57s – 11.38s` (`run_id = 13` via Airflow: **`7.13s`**), well within `< 5 min` batch SLO.
- **Data Freshness**:
  - Live weather (`BMKG` & `Open-Meteo Live`): forecast horizon refreshed up to `2026-12-11` (`ops.pipeline_watermarks` updated across all `12` raw tables).
  - Historical food prices (`PIHPS BI` & `Open-Meteo Archive`): `2022-01-01..2026-02-12`; DKI monthly reference up to `202609`.
- **Reconciliation & Quality Gate**: `100%` (`6/6` independent layer checks `PASS`, `delta_rows = 0`, `measure_delta = 0.00`).

---

## 4. Verification Results (2026-12-09, `workspace/evidence/01..05_*.txt`)
1. **Mart Tests (`sql/mart_tests.sql`)**: **PASS** (`5` commodities, `9` corridors, `1,806` date/macro rows, `12` HET regulations, `13,626` fact rows, zero duplicate grains, zero unverified corridor leakage).
2. **RBAC Negative Tests (`sql/test_rbac_and_acceptance.sql`)**: **PASS** (`SET LOCAL ROLE tpid_analyst`: `2/2` allowed `SELECT` on `curated` & `semantic.v_kpi_*`; **`6/6` denied** on `INSERT` into `curated` and `SELECT` on `raw.*`, `stg.quarantine_records`, `ops.run_manifest`, `semantic.v_dq_reconciliation_latest`, `semantic.v_ops_run_slo`).
3. **DQ Negative Control (`03_dq_negative_test.txt`)**: **PASS** — injected `2099-01-01` negative price (`-500`), spike (`500000`), BMKG sentinel (`8888`/`9999`), `openmeteo_live` (`rain_sum_mm = -10`), and negative FX (`-1`); verified quarantine & `dq.quality_issues` capture (`DQ-02`, `DQ-03`, `DQ-04`, `DQ-07`), followed by clean removal & re-run.
4. **Independent Reconciliation (`run_id = 13`, `semantic.v_dq_reconciliation_latest`)**:
   - `raw.pihps_* (unpivoted) -> stg.food_prices_daily`: `55,576 -> 55,576` (`delta_rows = 0`, `measure_delta = 0.00` on `2,393,025,235.14`, `PASS`)
   - `raw.dki_harga_pokok_bulanan + raw.info_pangan_jkt -> stg.dki_reference_prices`: `4,758 -> 816` accepted (incl. `BERAS MUNCUL .I/I`) + `42` quarantined (`N/A`) + `3,900` filtered (`delta_rows = 0`, `PASS`)
   - `raw.openmeteo_* + raw.bmkg_forecast -> stg.weather_daily`: `9,102 -> 9,084` accepted + `18` independent date-overlap deduplicated (`delta_rows = 0`, `PASS`)
   - `raw.fx_usd_idr -> stg.fx_daily`: `1,250 -> 1,250` (`delta_rows = 0`, `measure_delta = 0.00` on `19,941,507.20`, `PASS`)
   - `raw.hbkn_calendar -> stg.hbkn_daily`: `147 -> 145` accepted + `2` independent same-date holiday deduplicated (`delta_rows = 0`, `PASS`)
   - `stg -> curated.fact_food_supply_daily`: `13,626 -> 13,626` (`delta_rows = 0`, `measure_delta = 0.00` on `564,573,246.08` independent `stg` sum, `PASS`)
5. **Grafana Dashboard & Airflow DAG (`04_mart_rbac_acceptance.txt`, `05_airflow_dag_test.txt`)**:
   - Grafana `13.2.4` (`http://127.0.0.1:3002/api/health` HTTP `200`, Panel 4 `pass_checks = 6`).
   - Airflow `3.1.2` (`http://127.0.0.1:8086` HTTP `200`, `0` DAG import errors, `airflow dags test a03_food_supply_daily_etl 2026-12-09` exit `0`).

---

## 5. AI Usage Disclosure (`A03-35`)
- **AI Assistance Scope**: AI tooling assisted with Hop XML pipeline/workflow scaffolding, Airflow DAG configuration, PostgreSQL Star Schema DDL, semantic KPI view definitions, Grafana dashboard JSON provisioning, SQL test scripts, and documentation synthesis.
- **Verification**: All pipeline runs, DQ rule counts, independent reconciliation numbers, RBAC denial tests (`6/6`), fallback outage/CSV tests, Grafana queries, and Airflow DAG tests were executed directly against the local Docker Compose runtime without fabricated metrics.
