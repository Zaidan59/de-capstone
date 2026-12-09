"""Group A03 Scheduled Daily ETL DAG: Airflow -> Apache Hop CLI -> SQL Verification."""

from datetime import datetime, timedelta
from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

PSQL_BASE = (
    'PGPASSWORD="$LAB_DB_PASSWORD" psql -v ON_ERROR_STOP=1 '
    '-h "${LAB_DB_HOST:-postgres}" -p "${LAB_DB_PORT:-5432}" '
    '-U "${LAB_DB_USER:-labuser}" -d "${LAB_DB_NAME:-labdata}"'
)

BOOTSTRAP_DDL_CMD = (
    f'{PSQL_BASE} -f /opt/lab/sql/04-stg-dq-ops-ddl.sql && '
    f'{PSQL_BASE} -f /opt/lab/sql/create_mart.sql && '
    f'{PSQL_BASE} -f /opt/lab/sql/semantic_views.sql'
)

RUN_HOP_MAIN_ETL_CMD = (
    'cd /opt/hop && ./hop-run.sh -j capstone-local -e docker-local '
    '-r local -f /opt/lab/workspace/hop-project/workflows/wf_main_etl.hwf'
)

VERIFY_MART_AND_RBAC_CMD = (
    f'{PSQL_BASE} -f /opt/lab/sql/mart_tests.sql && '
    f'{PSQL_BASE} -f /opt/lab/sql/test_rbac_and_acceptance.sql'
)

with DAG(
    dag_id='a03_food_supply_daily_etl',
    description='Daily 06:00 WIB orchestration of Group A03 Food Supply & Climate Risk Data Mart',
    start_date=datetime(2026, 11, 1),
    schedule='0 6 * * *',
    catchup=False,
    max_active_runs=1,
    default_args={'retries': 1, 'retry_delay': timedelta(minutes=2)},
    tags=['capstone', 'group-a03', 'apache-hop', 'tpid'],
) as dag:
    bootstrap_ddl = BashOperator(
        task_id='bootstrap_ddl',
        bash_command=BOOTSTRAP_DDL_CMD,
    )
    run_hop_main_etl = BashOperator(
        task_id='run_hop_main_etl',
        bash_command=RUN_HOP_MAIN_ETL_CMD,
    )
    verify_mart_and_rbac = BashOperator(
        task_id='verify_mart_and_rbac',
        bash_command=VERIFY_MART_AND_RBAC_CMD,
    )

    bootstrap_ddl >> run_hop_main_etl >> verify_mart_and_rbac
