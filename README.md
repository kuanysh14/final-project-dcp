# The Rise of AI Startups in Y Combinator

An end-to-end data engineering pipeline that scrapes Y Combinator's JavaScript-rendered startup directory using **Selenium**, cleans and classifies startups (**AI vs. non-AI**) using **Pandas**, stores the structured dataset in **SQLite3**, and orchestrates the daily workflow with **Apache Airflow**.

**Repository:** https://github.com/kuanysh14/final-project-dcp

## 1. Website Description

- **Website:** Y Combinator Startup Directory (`https://www.ycombinator.com/companies`)
- **Why it is dynamic:** The company directory is rendered client-side via React and Algolia search. Fetching the page without JavaScript returns 0 startup cards; startup listings load only after JavaScript executes and additional batches appear dynamically via **infinite scroll** and the **Sort by (`Default` / `Launch Date`)** dropdown.
- **Extracted fields per startup:** `company_name`, `slug`, `batch` (season & year), `location` (`city` & `country`), `description` (one-line pitch), `primary_industry`, `sub_sector`, `is_ai` (`1` = AI-focused, `0` = non-AI), `company_url`, and `scraped_at_utc`.

## 2. Project Structure

```text
final-project-dcp/
├── README.md
├── requirements.txt
├── requirements-airflow.txt
├── airflow_dag.py
├── run_airflow.sh
├── Dockerfile
├── docker-compose.yml
├── .devcontainer/
│   └── devcontainer.json
├── src/
│   ├── __init__.py
│   ├── schema.sql
│   ├── scraper.py
│   ├── cleaner.py
│   └── loader.py
└── data/
    ├── raw_companies.json
    ├── clean_companies.csv
    └── output.db
```

## 3. How to Run Scraping & Pipeline Manually

Install Python dependencies (requires Google Chrome / Chromium installed):

```bash
pip install -r requirements.txt
```

Run the three pipeline stages sequentially from the repository root:

```bash
python -m src.scraper
python -m src.cleaner
python -m src.loader
```

- `src/scraper.py` launches headless Chrome via Selenium, scrolls both the **Default** and **Launch Date** views, and saves 400 raw startup cards to `data/raw_companies.json`.
- `src/cleaner.py` deduplicates by `slug`, normalizes text, parses `batch_season`/`batch_year` and `city`/`country`, classifies AI startups (`is_ai`), and writes `data/clean_companies.csv`.
- `src/loader.py` applies `src/schema.sql` and loads the cleaned records into `data/output.db` (`yc_startups` table).

## 4. How to Run Apache Airflow

Apache Airflow runs on Linux (WSL2, Docker, or GitHub Codespaces). The DAG (`airflow_dag.py`) is scheduled `@daily` (once every 24 hours) with `retries=2` and chains:

`scrape_yc_companies >> clean_yc_companies >> load_to_sqlite`

### Option A: GitHub Codespaces (Recommended on Windows)
1. Open the repository on GitHub (`https://github.com/kuanysh14/final-project-dcp`) -> **Code** -> **Codespaces** -> **Create codespace on main**.
2. Once the container finishes setting up Python, Chromium, Selenium, and Airflow, run:
   ```bash
   bash run_airflow.sh
   ```
   This initializes Airflow, links `airflow_dag.py`, executes `airflow dags test yc_ai_startups_pipeline 2026-12-01`, and stores task logs under `airflow_home/logs/`.
3. To launch the Airflow Web UI on port `8080`, run:
   ```bash
   AIRFLOW_HOME="$(pwd)/airflow_home" AIRFLOW__CORE__LOAD_EXAMPLES=False PYTHONPATH="$(pwd)" airflow standalone
   ```

### Option B: Docker
```bash
docker compose up --build
```
Open `http://localhost:8080` and trigger `yc_ai_startups_pipeline`.

## 5. Expected Output

Running the pipeline produces `data/output.db` containing the `yc_startups` table (`400` rows, `14` columns):

```sql
SELECT COUNT(*) AS total_startups,
       SUM(is_ai) AS ai_startups,
       COUNT(*) - SUM(is_ai) AS non_ai_startups,
       MIN(batch_year) AS min_year,
       MAX(batch_year) AS max_year
FROM yc_startups;
```

- **Total startups:** 400 (`102` AI startups, `298` non-AI startups across batches `2005`–`2027`).
- **AI growth across eras:** AI share jumps from **8.0%** (`16 / 201`) in pre-2023 cohorts to **43.2%** (`86 / 199`) in 2023+ cohorts.
- **Top AI hub:** San Francisco accounts for **81 / 102** (`79.4%`) of AI startups in the sample.
