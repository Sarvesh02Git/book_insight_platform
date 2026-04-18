"""
Selenium scraper for https://books.toscrape.com

Usage (standalone from terminal):
    cd scraper
    python scraper.py --pages 5

Usage (called from Django view):
    from scraper.scraper import scrape_books
    scrape_books(max_pages=5)
"""

import os
import sys
import time
import logging
import argparse

# ── Make Django importable when running standalone ─────────────────────────────
_BACKEND = os.path.join(os.path.dirname(__file__), '..', 'backend')
sys.path.insert(0, os.path.abspath(_BACKEND))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'book_insight_platform.settings')

import django
django.setup()

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

from books.models import Book
from books import ai_service

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

BASE_URL = "https://books.toscrape.com"
RATING_MAP = {"One": 1.0, "Two": 2.0, "Three": 3.0, "Four": 4.0, "Five": 5.0}


def build_driver() -> webdriver.Chrome:
    """Build a headless Chrome driver, auto-downloading chromedriver if needed."""
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument(
        "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)


def scrape_detail_page(driver: webdriver.Chrome, url: str) -> dict:
    """Visit a single book detail page and extract all available fields."""
    driver.get(url)
    time.sleep(0.5)
    data = {"book_url": url}

    # Title
    try:
        data["title"] = driver.find_element(By.CSS_SELECTOR, "div.product_main h1").text.strip()
    except NoSuchElementException:
        data["title"] = "Unknown"

    # Price
    try:
        data["price"] = driver.find_element(By.CSS_SELECTOR, "p.price_color").text.strip()
    except NoSuchElementException:
        data["price"] = ""

    # Availability
    try:
        data["availability"] = driver.find_element(By.CSS_SELECTOR, "p.availability").text.strip()
    except NoSuchElementException:
        data["availability"] = "Unknown"

    # Star rating (word class → number)
    try:
        cls = driver.find_element(By.CSS_SELECTOR, "p.star-rating").get_attribute("class")
        word = cls.replace("star-rating", "").strip()
        data["rating"] = RATING_MAP.get(word, None)
    except NoSuchElementException:
        data["rating"] = None

    # Description
    try:
        data["description"] = driver.find_element(
            By.CSS_SELECTOR, "article.product_page > p"
        ).text.strip()
    except NoSuchElementException:
        data["description"] = ""

    # Cover image
    try:
        src = driver.find_element(By.CSS_SELECTOR, "div.item.active img").get_attribute("src")
        data["cover_image_url"] = src.replace("../../", BASE_URL + "/")
    except NoSuchElementException:
        data["cover_image_url"] = ""

    # Reviews count from product table
    try:
        rows = driver.find_elements(By.CSS_SELECTOR, "table.table-striped tr")
        for row in rows:
            header = row.find_element(By.TAG_NAME, "th").text.strip()
            value = row.find_element(By.TAG_NAME, "td").text.strip()
            if header == "Number of reviews":
                data["reviews_count"] = int(value) if value.isdigit() else 0
    except Exception:
        data["reviews_count"] = 0

    return data


def scrape_books(max_pages: int = 5, start_page: int = 1) -> int:
    """
    Scrape listing pages from books.toscrape.com.
    For each new book found: saves to MySQL + embeds in ChromaDB + generates AI insights.
    Returns count of new books added.
    """
    driver = build_driver()
    new_count = 0

    try:
        for page_num in range(start_page, start_page + max_pages):
            url = f"{BASE_URL}/catalogue/page-{page_num}.html"
            logger.info(f"── Page {page_num}: {url}")
            driver.get(url)
            time.sleep(1)

            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "article.product_pod"))
                )
            except TimeoutException:
                logger.warning("Timed out waiting for books — stopping.")
                break

            # Collect all book detail links on this listing page
            links = [
                a.get_attribute("href")
                for a in driver.find_elements(By.CSS_SELECTOR, "article.product_pod h3 a")
            ]
            logger.info(f"  Found {len(links)} books")

            for link in links:
                # Normalise relative URLs
                if "catalogue/" in link:
                    slug = link.split("catalogue/")[-1]
                    link = f"{BASE_URL}/catalogue/{slug}"

                # Skip duplicates already in DB
                if Book.objects.filter(book_url=link).exists():
                    logger.debug(f"  Skip (already saved): {link}")
                    continue

                try:
                    data = scrape_detail_page(driver, link)
                except Exception as e:
                    logger.error(f"  Detail scrape failed for {link}: {e}")
                    continue

                # Try to infer genre from the URL path
                genre = ""
                try:
                    parts = link.rstrip("/").split("/")
                    # URL pattern: .../catalogue/<slug>/<id>/index.html
                    # Category pages look like: .../books/mystery_3/index.html
                    for part in parts:
                        if "_" in part and not part.startswith("index"):
                            genre = part.rsplit("_", 1)[0].replace("-", " ").title()
                            break
                except Exception:
                    pass

                book = Book.objects.create(
                    title=data.get("title", "Unknown"),
                    author=data.get("author", ""),
                    rating=data.get("rating"),
                    reviews_count=data.get("reviews_count", 0),
                    description=data.get("description", ""),
                    book_url=data.get("book_url", ""),
                    cover_image_url=data.get("cover_image_url", ""),
                    genre=genre,
                    price=data.get("price", ""),
                    availability=data.get("availability", "Unknown"),
                )

                try:
                    ai_service.embed_book(book)
                    ai_service.generate_all_insights(book)
                except Exception as e:
                    logger.error(f"  AI processing failed for '{book.title}': {e}")

                new_count += 1
                logger.info(f"  [{new_count}] Saved: {book.title}")

            # Stop if there's no "next" page button
            try:
                driver.find_element(By.CSS_SELECTOR, "li.next")
            except NoSuchElementException:
                logger.info("No more pages.")
                break

    finally:
        driver.quit()

    logger.info(f"Done. Added {new_count} new books.")
    return new_count


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape books from books.toscrape.com")
    parser.add_argument("--pages", type=int, default=5, help="Number of pages to scrape")
    parser.add_argument("--start", type=int, default=1, help="Start page number")
    args = parser.parse_args()
    scrape_books(max_pages=args.pages, start_page=args.start)