CREATE TABLE IF NOT EXISTS yc_startups (
    slug TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    batch TEXT NOT NULL,
    batch_season TEXT NOT NULL,
    batch_year INTEGER NOT NULL,
    location TEXT NOT NULL,
    city TEXT NOT NULL,
    country TEXT NOT NULL,
    description TEXT NOT NULL,
    primary_industry TEXT NOT NULL,
    sub_sector TEXT NOT NULL,
    is_ai INTEGER NOT NULL,
    company_url TEXT NOT NULL,
    scraped_at_utc TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_yc_batch_ai ON yc_startups (batch_year, is_ai);
