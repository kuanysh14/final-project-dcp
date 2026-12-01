import logging
import re
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
RAW_PATH = DATA_DIR / "raw_companies.json"
CLEAN_PATH = DATA_DIR / "clean_companies.csv"

logger = logging.getLogger(__name__)

AI_PATTERN = re.compile(
    r"\b(?:ai|a\.i\.|artificial intelligence|llm|llms|machine learning|deep learning|"
    r"generative ai|genai|gpt|ai[- ]powered|ai[- ]native|ai agents?|neural network|"
    r"computer vision|nlp|foundation model|voice ai|copilot)\b",
    re.IGNORECASE,
)

BATCH_PATTERN = re.compile(r"^([A-Za-z]+)\s+(\d{4})$")

COUNTRY_MAP = {
    "United States": "USA",
    "US": "USA",
    "United Kingdom": "UK",
    "U.K.": "UK",
}

COLUMNS = [
    "slug",
    "company_name",
    "batch",
    "batch_season",
    "batch_year",
    "location",
    "city",
    "country",
    "description",
    "primary_industry",
    "sub_sector",
    "is_ai",
    "company_url",
    "scraped_at_utc",
]


def normalize_text(series, default=""):
    return (
        series.fillna(default)
        .astype(str)
        .str.replace(r"\s+", " ", regex=True)
        .str.strip()
        .replace("", default)
    )


def parse_batch(batch_str):
    match = BATCH_PATTERN.match(batch_str)
    if not match:
        return None, None
    return match.group(1).title(), int(match.group(2))


def parse_location(loc_str):
    if not loc_str or loc_str == "Unknown":
        return "Unknown", "Unknown"
    parts = [p.strip() for p in loc_str.split(",") if p.strip()]
    if not parts:
        return "Unknown", "Unknown"
    city = parts[0]
    country = COUNTRY_MAP.get(parts[-1], parts[-1]) if len(parts) > 1 else parts[0]
    return city, country


def clean_companies(raw_path=RAW_PATH, clean_path=CLEAN_PATH):
    raw_path = Path(raw_path)
    clean_path = Path(clean_path)
    df = pd.read_json(raw_path, dtype=False)
    raw_count = len(df)

    df["slug"] = normalize_text(df["slug"])
    df["company_name"] = normalize_text(df["company_name"])
    df["location"] = normalize_text(df["location"], "Unknown")
    df["description"] = normalize_text(df["description"], "")
    df["batch"] = normalize_text(df["batch"])
    df["primary_industry"] = normalize_text(df["primary_industry"], "Other")
    df["sub_sector"] = normalize_text(df["sub_sector"], "General")
    df["company_url"] = normalize_text(df["company_url"])
    df["scraped_at_utc"] = normalize_text(df["scraped_at_utc"])

    before_dedup = len(df)
    df = df.drop_duplicates(subset=["slug"], keep="first").copy()
    duplicates_removed = before_dedup - len(df)

    parsed_batches = df["batch"].apply(parse_batch)
    df["batch_season"] = [b[0] for b in parsed_batches]
    df["batch_year"] = [b[1] for b in parsed_batches]

    valid_mask = (
        (df["slug"] != "")
        & (df["company_name"] != "")
        & df["batch_year"].notna()
    )
    invalid_removed = int((~valid_mask).sum())
    df = df.loc[valid_mask].copy()
    df["batch_year"] = df["batch_year"].astype(int)

    parsed_locs = df["location"].apply(parse_location)
    df["city"] = [loc[0] for loc in parsed_locs]
    df["country"] = [loc[1] for loc in parsed_locs]

    combined_text = (
        df["company_name"] + " "
        + df["description"] + " "
        + df["primary_industry"] + " "
        + df["sub_sector"]
    )
    df["is_ai"] = combined_text.str.contains(AI_PATTERN, regex=True).astype(int)

    df = df[COLUMNS].reset_index(drop=True)
    if len(df) < 200:
        raise ValueError(f"Expected at least 200 cleaned records, got {len(df)}")

    clean_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(clean_path, index=False)

    ai_count = int(df["is_ai"].sum())
    logger.info(
        "Cleaned %d raw -> %d records (duplicates=%d, invalid=%d, AI=%d, non-AI=%d)",
        raw_count,
        len(df),
        duplicates_removed,
        invalid_removed,
        ai_count,
        len(df) - ai_count,
    )
    return str(clean_path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    clean_companies()
