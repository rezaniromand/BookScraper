"""
بررسی دستی روی سایت واقعی (نیاز به اینترنت).

اجرا از ریشه پروژه:
    python scripts/check_real_site.py

فقط صفحه اول فهرست و جزئیات اولین کتاب را می‌گیرد (۲ درخواست) و نتیجه را چاپ می‌کند.
اگر خروجی درست بود، پردازشگر با ساختار واقعی سایت سازگار است.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import parser  # noqa: E402
from app.scraper import DEFAULT_BASE_URL, ScraperError, fetch_html  # noqa: E402


def main():
    try:
        html = fetch_html(DEFAULT_BASE_URL)
        books, warnings = parser.parse_listing_page(html, DEFAULT_BASE_URL)
        print(f"تعداد کتاب‌های صفحه اول: {len(books)} (هشدار: {len(warnings)})")
        for book in books[:3]:
            print(" -", book["title"], "|", book["price"], "|", book["rating"], "|", book["availability"])
        print("صفحه بعد:", parser.parse_next_page_url(html, DEFAULT_BASE_URL))
        if books:
            detail = fetch_html(books[0]["product_url"])
            print("دسته‌بندی اولین کتاب:", parser.parse_category(detail))
    except ScraperError as error:
        print("خطا:", error)
        sys.exit(1)


if __name__ == "__main__":
    main()
