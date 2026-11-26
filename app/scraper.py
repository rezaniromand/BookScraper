"""
scraper.py — دریافت صفحات از وب و استخراج کتاب‌ها.

وظایف:
  * دریافت صفحه با Requests (همراه با Timeout)
  * دنبال کردن صفحه‌بندی (لینک «next»)
  * مکث بین درخواست‌ها (رعایت اخلاق استخراج)
  * تبدیل خطاهای شبکه به یک خطای ساده و فارسی (ScraperError)

تحلیل HTML در ماژول parser.py انجام می‌شود، نه اینجا.
"""
import time
from dataclasses import dataclass, field

import requests

from app import parser

DEFAULT_BASE_URL = "https://books.toscrape.com/"
DEFAULT_TIMEOUT = 10  # ثانیه
DEFAULT_DELAY = 0.5  # ثانیه مکث بین درخواست‌ها
MAX_PAGES_LIMIT = 50  # سایت هدف ۵۰ صفحه فهرست دارد

HEADERS = {"User-Agent": "BookScraper-UniversityProject/1.0 (educational use)"}


class ScraperError(Exception):
    """خطای قابل‌نمایش به کاربر؛ متن آن فارسی و قابل‌فهم است."""


@dataclass
class ScrapeResult:
    books: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    pages_scraped: int = 0


def fetch_html(url, timeout=DEFAULT_TIMEOUT):
    """یک صفحه را می‌گیرد و متن HTML را برمی‌گرداند. در صورت مشکل ScraperError می‌دهد."""
    try:
        response = requests.get(url, timeout=timeout, headers=HEADERS)
    except requests.exceptions.Timeout:
        raise ScraperError("زمان انتظار برای پاسخ سایت تمام شد. چند دقیقه بعد دوباره تلاش کنید.")
    except requests.exceptions.ConnectionError:
        raise ScraperError("ارتباط با سایت برقرار نشد. اتصال اینترنت را بررسی کنید و دوباره تلاش کنید.")
    except requests.exceptions.RequestException:
        raise ScraperError("دریافت صفحه با خطا روبه‌رو شد. آدرس سایت را بررسی کنید.")

    if response.status_code == 404:
        raise ScraperError("صفحه موردنظر در سایت پیدا نشد (کد ۴۰۴).")
    if response.status_code != 200:
        raise ScraperError(f"سایت پاسخ نامعتبر داد (کد {response.status_code}).")

    # سایت هدف Encoding را اعلام نمی‌کند و Requests اشتباه حدس می‌زند (£ -> Â£)
    response.encoding = "utf-8"
    return response.text


def scrape_books(
    base_url=DEFAULT_BASE_URL,
    max_pages=1,
    delay=DEFAULT_DELAY,
    timeout=DEFAULT_TIMEOUT,
    fetch_details=True,
    fetch=fetch_html,
    on_page=None,
    on_progress=None,
):
    """
    کتاب‌ها را از صفحه اول تا max_pages صفحه استخراج می‌کند.

    fetch        : تابع دریافت صفحه (برای تست می‌توان تابع جعلی داد).
    on_page      : تابعی که بعد از هر صفحه با فهرست کتاب‌های همان صفحه صدا زده می‌شود
                   (برنامه از آن برای ذخیره‌سازی تدریجی در دیتابیس استفاده می‌کند).
    on_progress  : تابع (کسر پیشرفت بین ۰ و ۱، پیام فارسی).

    قواعد خطا:
      * اگر صفحه اول دریافت نشود یا کتابی نداشته باشد -> ScraperError
      * اگر صفحه‌های بعدی خراب باشند -> استخراج متوقف می‌شود، آنچه گرفته شده می‌ماند و هشدار ثبت می‌شود
      * اگر صفحه جزئیات یک کتاب خراب باشد -> فقط دسته‌بندی همان کتاب خالی می‌ماند
    """
    max_pages = max(1, min(int(max_pages), MAX_PAGES_LIMIT))
    result = ScrapeResult()
    seen_urls = set()
    url = base_url

    def report(fraction, message):
        if on_progress:
            on_progress(min(max(fraction, 0.0), 1.0), message)

    while url and result.pages_scraped < max_pages:
        page_number = result.pages_scraped + 1
        report(result.pages_scraped / max_pages, f"در حال دریافت صفحه {page_number} از {max_pages}")

        try:
            html = fetch(url, timeout)
        except ScraperError as error:
            if result.pages_scraped == 0:
                raise
            result.warnings.append(f"دریافت صفحه {page_number} ناموفق بود و استخراج متوقف شد: {error}")
            break

        page_books, page_warnings = parser.parse_listing_page(html, url)
        result.warnings.extend(page_warnings)

        if result.pages_scraped == 0 and not page_books:
            raise ScraperError(
                "در صفحه اول کتابی پیدا نشد. ممکن است ساختار HTML سایت تغییر کرده باشد."
            )

        # حذف کتاب‌های تکراری در همین اجرا
        page_books = [b for b in page_books if b["product_url"] not in seen_urls]
        seen_urls.update(b["product_url"] for b in page_books)

        if fetch_details:
            _add_categories(page_books, fetch, timeout, delay, result, report, result.pages_scraped, max_pages)

        if on_page:
            on_page(page_books)
        result.books.extend(page_books)
        result.pages_scraped += 1

        url = parser.parse_next_page_url(html, url)
        if url and result.pages_scraped < max_pages:
            time.sleep(delay)

    report(1.0, f"استخراج تمام شد: {len(result.books)} کتاب")
    return result


def _add_categories(books, fetch, timeout, delay, result, report, page_index, max_pages):
    """برای هر کتاب صفحه جزئیات را می‌خواند و دسته‌بندی را ثبت می‌کند."""
    for index, book in enumerate(books, start=1):
        time.sleep(delay)
        report(
            (page_index + index / max(len(books), 1)) / max_pages,
            f"صفحه {page_index + 1} از {max_pages}: کتاب {index} از {len(books)}",
        )
        try:
            book["category"] = parser.parse_category(fetch(book["product_url"], timeout))
        except ScraperError as error:
            result.warnings.append(f"دسته‌بندی «{book['title']}» دریافت نشد: {error}")
            continue
        if book["category"] is None:
            result.warnings.append(f"دسته‌بندی «{book['title']}» در صفحه جزئیات پیدا نشد.")
