import json
import logging
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait

URL = "https://www.ycombinator.com/companies"
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "data"
RAW_PATH = DATA_DIR / "raw_companies.json"

logger = logging.getLogger(__name__)

EXTRACT_SCRIPT = """
return Array.from(document.querySelectorAll('a[class*="_company_"]')).map(card => {
    const href = card.getAttribute('href') || '';
    const nameEl = card.querySelector('span[class*="_coName_"]');
    const locEl = card.querySelector('span[class*="_coLocation_"]');
    const descEl = card.querySelector('div.text-sm');
    const pills = Array.from(card.querySelectorAll('span.pill')).map(p => p.textContent.trim());
    return {
        slug: href.replace(/^\\/companies\\//, '').replace(/\\/$/, ''),
        company_name: nameEl ? nameEl.textContent.trim() : '',
        location: locEl ? locEl.textContent.trim() : '',
        description: descEl ? descEl.textContent.trim() : '',
        batch: pills[0] || '',
        primary_industry: pills[1] || '',
        sub_sector: pills[2] || '',
        company_url: href ? 'https://www.ycombinator.com' + href : ''
    };
});
"""


def build_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    if not shutil.which("google-chrome"):
        chromium = shutil.which("chromium") or shutil.which("chromium-browser")
        if chromium:
            options.binary_location = chromium
    return webdriver.Chrome(options=options)


def scroll_and_collect(driver, target_count=200, max_scrolls=12):
    WebDriverWait(driver, 20).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, 'a[class*="_company_"]'))
    )
    prev_count = 0
    stagnant = 0
    for _ in range(max_scrolls):
        cards = driver.find_elements(By.CSS_SELECTOR, 'a[class*="_company_"]')
        count = len(cards)
        if count >= target_count:
            break
        if count == prev_count:
            stagnant += 1
            if stagnant >= 2:
                break
        else:
            stagnant = 0
        prev_count = count
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(1.5)

    records = driver.execute_script(EXTRACT_SCRIPT)
    scraped_at = datetime.now(timezone.utc).isoformat()
    for row in records:
        row["scraped_at_utc"] = scraped_at
    return records[:target_count]


def scrape_companies(target_per_view=200, output_path=RAW_PATH):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    driver = build_driver()
    try:
        logger.info("Opening %s", URL)
        driver.get(URL)
        default_records = scroll_and_collect(driver, target_count=target_per_view)
        logger.info("Collected %d records from Default view", len(default_records))

        driver.execute_script("window.scrollTo(0, 0);")
        select_el = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "select"))
        )
        Select(select_el).select_by_visible_text("Launch Date")
        time.sleep(2.5)
        launch_records = scroll_and_collect(driver, target_count=target_per_view)
        logger.info("Collected %d records from Launch Date view", len(launch_records))
    finally:
        driver.quit()

    combined = default_records + launch_records
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(combined, f, ensure_ascii=False, indent=2)
    logger.info("Saved %d raw records to %s", len(combined), output_path)
    return str(output_path)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    scrape_companies()
