"""تست‌های واحد ماژول database (SQLite موقت در پوشه tmp هر تست)."""
import sqlite3

import pytest

from app.database import BookDatabase


@pytest.fixture
def db(tmp_path):
    database = BookDatabase(tmp_path / "test.db")
    database.init_db()
    return database


def _book(**changes):
    book = {
        "title": "A Light in the Attic", "price": 51.77, "rating": 3, "availability": "In stock",
        "in_stock": True, "image_url": "https://x.org/i.jpg", "product_url": "https://x.org/a", "category": "Poetry",
    }
    book.update(changes)
    return book


# ---------- ۹. ذخیره و بازیابی ----------
def test_init_creates_folder_and_table(tmp_path):
    """init_db پوشه و جدول books را می‌سازد و اجرای دوباره آن مشکلی ندارد."""
    path = tmp_path / "nested" / "dir" / "books.db"
    database = BookDatabase(path)
    database.init_db()
    database.init_db()
    with sqlite3.connect(path) as connection:
        tables = [r[0] for r in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    assert "books" in tables


def test_save_and_read_back_all_fields(db):
    """کتاب ذخیره‌شده با همه فیلدها (و نوع درست) بازیابی می‌شود."""
    assert db.save_books([_book()]) == (1, 0)
    saved = db.get_all_books()[0]
    assert saved["title"] == "A Light in the Attic"
    assert saved["price"] == 51.77 and saved["rating"] == 3
    assert saved["in_stock"] is True
    assert saved["category"] == "Poetry" and saved["scraped_at"]


def test_duplicate_product_url_updates_instead_of_duplicating(db):
    """ذخیره دوباره همان کتاب (همان لینک) ردیف جدید نمی‌سازد؛ فقط قیمت و ... به‌روز می‌شود."""
    db.save_books([_book(price=10.0)])
    assert db.save_books([_book(price=12.5)]) == (0, 1)
    books = db.get_all_books()
    assert len(books) == 1 and books[0]["price"] == 12.5


def test_update_keeps_old_category_when_new_is_empty(db):
    """اگر در استخراج دوم دسته‌بندی دریافت نشد (None)، دسته‌بندی قبلی پاک نمی‌شود."""
    db.save_books([_book(category="Poetry")])
    db.save_books([_book(category=None)])
    assert db.get_all_books()[0]["category"] == "Poetry"


def test_get_book_by_id_and_missing(db):
    """get_book کتاب را با شناسه برمی‌گرداند و برای شناسه ناموجود None می‌دهد."""
    db.save_books([_book()])
    assert db.get_book(1)["title"] == "A Light in the Attic"
    assert db.get_book(999) is None


def test_categories_are_distinct_sorted_and_without_empty(db):
    """فهرست دسته‌بندی‌ها یکتا، مرتب و بدون مقدار خالی است."""
    db.save_books([
        _book(product_url="u1", category="Mystery"), _book(product_url="u2", category="Fiction"),
        _book(product_url="u3", category="Mystery"), _book(product_url="u4", category=None),
    ])
    assert db.get_categories() == ["Fiction", "Mystery"]


def test_stats(db):
    """آمار داشبورد (تعداد کتاب، دسته‌بندی، میانگین قیمت، آخرین زمان) درست محاسبه می‌شود."""
    db.save_books([_book(product_url="u1", price=10.0), _book(product_url="u2", price=20.0, category="Fiction")])
    stats = db.get_stats()
    assert (stats["total"], stats["categories"], stats["avg_price"]) == (2, 2, 15.0)
    assert stats["last_scraped"]


def test_stats_on_empty_database(db):
    """دیتابیس خالی آمار صفر می‌دهد و خطا نمی‌دهد."""
    assert db.get_stats() == {"total": 0, "categories": 0, "avg_price": None, "last_scraped": None}
    assert db.get_all_books() == []


def test_data_persists_for_offline_viewing(tmp_path):
    """داده‌ها در فایل می‌مانند؛ با یک شیء جدید (مثل اجرای دوباره برنامه) هنوز خوانده می‌شوند."""
    path = tmp_path / "persist.db"
    first = BookDatabase(path)
    first.init_db()
    first.save_books([_book()])
    second = BookDatabase(path)
    assert [b["title"] for b in second.get_all_books()] == ["A Light in the Attic"]


def test_sql_injection_text_is_stored_literally(db):
    """متن مخرب در عنوان (مثل '; DROP TABLE books;--) فقط به‌عنوان متن ذخیره می‌شود."""
    evil = "x'); DROP TABLE books;--"
    db.save_books([_book(title=evil)])
    assert db.get_all_books()[0]["title"] == evil


def test_missing_optional_fields_use_defaults(db):
    """کتاب فقط با فیلدهای اجباری هم ذخیره می‌شود و بقیه مقدار پیش‌فرض می‌گیرند."""
    db.save_books([{"title": "Min", "price": 1.0, "product_url": "u"}])
    saved = db.get_all_books()[0]
    assert (saved["rating"], saved["availability"], saved["in_stock"], saved["image_url"], saved["category"]) == (0, "Unknown", False, "", None)
