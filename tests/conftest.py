"""تنظیمات مشترک تست‌ها: مسیر پروژه و خواندن فایل‌های HTML ثابت."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

FIXTURES = Path(__file__).resolve().parent / "fixtures"
BASE = "https://books.toscrape.com/"


@pytest.fixture
def fixture_html():
    """تابعی که محتوای یک فایل HTML ثابت را برمی‌گرداند: fixture_html('detail_page.html')."""
    def read(name):
        return (FIXTURES / name).read_text(encoding="utf-8")
    return read


@pytest.fixture
def sample_books():
    """فهرست کوچک کتاب برای تست جست‌وجو، فیلتر، مرتب‌سازی و CSV."""
    def book(title, price, rating, category, in_stock=True):
        return {
            "title": title, "price": price, "rating": rating, "category": category,
            "availability": "In stock" if in_stock else "Out of stock", "in_stock": in_stock,
            "image_url": "https://example.com/i.jpg",
            "product_url": f"https://example.com/{title.replace(' ', '-').lower()}",
        }
    return [
        book("A Light in the Attic", 51.77, 3, "Poetry"),
        book("Sharp Objects", 47.82, 4, "Mystery"),
        book("Soumission", 50.10, 1, "Fiction", in_stock=False),
        book("The Requiem Red", 22.65, 1, "Mystery"),
        book("Sapiens", 54.23, 5, None),
    ]
