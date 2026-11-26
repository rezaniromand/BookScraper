"""
database.py — ذخیره و بازیابی کتاب‌ها با SQLite.

از کتابخانه استاندارد sqlite3 استفاده شده (بدون ORM) تا کد ساده و قابل‌توضیح بماند.
هر متد اتصال جدید باز می‌کند؛ بنابراین هم Thread استخراج و هم درخواست‌های وب می‌توانند
بدون مشکل از آن استفاده کنند.
"""
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT    NOT NULL,
    price        REAL    NOT NULL,
    rating       INTEGER NOT NULL DEFAULT 0,
    availability TEXT    NOT NULL DEFAULT 'Unknown',
    in_stock     INTEGER NOT NULL DEFAULT 0,
    image_url    TEXT    NOT NULL DEFAULT '',
    product_url  TEXT    NOT NULL UNIQUE,
    category     TEXT,
    scraped_at   TEXT    NOT NULL
);
"""

# اگر product_url تکراری باشد، به‌جای ساخت ردیف جدید، ردیف قبلی به‌روزرسانی می‌شود.
# اگر دسته‌بندی جدید خالی بود (مثلاً صفحه جزئیات دریافت نشد)، دسته‌بندی قبلی حفظ می‌شود.
UPSERT = """
INSERT INTO books (title, price, rating, availability, in_stock, image_url, product_url, category, scraped_at)
VALUES (:title, :price, :rating, :availability, :in_stock, :image_url, :product_url, :category, :scraped_at)
ON CONFLICT(product_url) DO UPDATE SET
    title        = excluded.title,
    price        = excluded.price,
    rating       = excluded.rating,
    availability = excluded.availability,
    in_stock     = excluded.in_stock,
    image_url    = excluded.image_url,
    category     = COALESCE(excluded.category, books.category),
    scraped_at   = excluded.scraped_at
"""


class BookDatabase:
    def __init__(self, db_path):
        self.db_path = str(db_path)

    def _connect(self):
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    @staticmethod
    def _to_dict(row):
        book = dict(row)
        book["in_stock"] = bool(book["in_stock"])
        return book

    def init_db(self):
        """پوشه و جدول را در صورت نبودن می‌سازد (اجرای چندباره مشکلی ندارد)."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection, connection:
            connection.execute(SCHEMA)

    def save_books(self, books):
        """
        فهرست کتاب‌ها را ذخیره می‌کند. خروجی: (تعداد جدید، تعداد به‌روزرسانی‌شده).
        کتاب تکراری (با product_url یکسان) دوباره اضافه نمی‌شود.
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        inserted = updated = 0
        with closing(self._connect()) as connection, connection:
            for book in books:
                exists = connection.execute(
                    "SELECT 1 FROM books WHERE product_url = ?", (book["product_url"],)
                ).fetchone()
                connection.execute(
                    UPSERT,
                    {
                        "title": book["title"],
                        "price": book["price"],
                        "rating": book.get("rating", 0),
                        "availability": book.get("availability", "Unknown"),
                        "in_stock": int(bool(book.get("in_stock", False))),
                        "image_url": book.get("image_url", ""),
                        "product_url": book["product_url"],
                        "category": book.get("category"),
                        "scraped_at": now,
                    },
                )
                if exists:
                    updated += 1
                else:
                    inserted += 1
        return inserted, updated

    def get_all_books(self):
        with closing(self._connect()) as connection:
            rows = connection.execute("SELECT * FROM books ORDER BY id").fetchall()
        return [self._to_dict(row) for row in rows]

    def get_book(self, book_id):
        with closing(self._connect()) as connection:
            row = connection.execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
        return self._to_dict(row) if row else None

    def get_categories(self):
        """فهرست دسته‌بندی‌های موجود (مرتب‌شده، بدون مقدار خالی)."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT DISTINCT category FROM books WHERE category IS NOT NULL AND category != '' ORDER BY category"
            ).fetchall()
        return [row["category"] for row in rows]

    def get_stats(self):
        """آمار داشبورد: تعداد کتاب، تعداد دسته‌بندی، میانگین قیمت، زمان آخرین استخراج."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT COUNT(*) AS total, AVG(price) AS avg_price, MAX(scraped_at) AS last_scraped FROM books"
            ).fetchone()
        return {
            "total": row["total"],
            "categories": len(self.get_categories()),
            "avg_price": round(row["avg_price"], 2) if row["avg_price"] is not None else None,
            "last_scraped": row["last_scraped"],
        }
