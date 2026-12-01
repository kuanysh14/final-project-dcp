import logging
import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
SRC_DIR = PROJECT_DIR / "src"
CLEAN_PATH = DATA_DIR / "clean_companies.csv"
DB_PATH = DATA_DIR / "output.db"
SCHEMA_PATH = SRC_DIR / "schema.sql"

logger = logging.getLogger(__name__)

INSERT_SQL = """
INSERT OR REPLACE INTO yc_startups (
    slug, company_name, batch, batch_season, batch_year,
    location, city, country, description, primary_industry,
    sub_sector, is_ai, company_url, scraped_at_utc
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def load_to_sqlite(clean_path=CLEAN_PATH, db_path=DB_PATH, schema_path=SCHEMA_PATH):
    clean_path = Path(clean_path)
    db_path = Path(db_path)
    schema_path = Path(schema_path)

    df = pd.read_csv(clean_path, keep_default_na=False)
    df["batch_year"] = df["batch_year"].astype(int)
    df["is_ai"] = df["is_ai"].astype(int)

    rows = [
        (
            r.slug, r.company_name, r.batch, r.batch_season, int(r.batch_year),
            r.location, r.city, r.country, r.description, r.primary_industry,
            r.sub_sector, int(r.is_ai), r.company_url, r.scraped_at_utc,
        )
        for r in df.itertuples(index=False)
    ]

    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = schema_path.read_text(encoding="utf-8")

    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_sql)
        conn.execute("DELETE FROM yc_startups")
        conn.executemany(INSERT_SQL, rows)
        conn.commit()
        total, ai_total, min_yr, max_yr = conn.execute(
            "SELECT COUNT(*), SUM(is_ai), MIN(batch_year), MAX(batch_year) FROM yc_startups"
        ).fetchone()

    logger.info(
        "Loaded %d rows into %s (AI=%d, non-AI=%d, batches=%d-%d)",
        total, db_path, ai_total, total - ai_total, min_yr, max_yr,
    )
    return int(total)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    load_to_sqlite()
