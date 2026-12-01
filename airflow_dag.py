import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from src.cleaner import clean_companies
from src.loader import load_to_sqlite
from src.scraper import scrape_companies

default_args = {
    "owner": "kuanysh",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="yc_ai_startups_pipeline",
    default_args=default_args,
    description="Scrape Y Combinator startups, clean data, and load into SQLite3",
    schedule="@daily",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    tags=["yc", "ai", "selenium", "sqlite"],
) as dag:
    scrape_task = PythonOperator(
        task_id="scrape_yc_companies",
        python_callable=scrape_companies,
    )

    clean_task = PythonOperator(
        task_id="clean_yc_companies",
        python_callable=clean_companies,
    )

    load_task = PythonOperator(
        task_id="load_to_sqlite",
        python_callable=load_to_sqlite,
    )

    scrape_task >> clean_task >> load_task
