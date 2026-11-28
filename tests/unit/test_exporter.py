"""تست‌های واحد ماژول exporter (خروجی CSV)."""
import csv
import io

from app.exporter import books_to_csv, csv_bytes


def parse(text):
    return list(csv.reader(io.StringIO(text)))


def test_header_and_rows(sample_books):
    """ردیف اول عنوان ستون‌هاست و هر کتاب یک ردیف دارد."""
    rows = parse(books_to_csv(sample_books))
    assert rows[0] == ["Title", "Price (GBP)", "Rating", "Availability", "Image URL", "Product URL", "Category"]
    assert len(rows) == 1 + len(sample_books)
    assert rows[1][:3] == ["A Light in the Attic", "51.77", "3"]


def test_empty_list_gives_header_only():
    """فهرست خالی فقط ردیف عنوان را تولید می‌کند."""
    assert len(parse(books_to_csv([]))) == 1


def test_none_category_is_empty_cell(sample_books):
    """دسته‌بندی خالی (None) به‌صورت سلول خالی نوشته می‌شود، نه متن None."""
    rows = parse(books_to_csv(sample_books))
    assert rows[5][6] == ""


def test_commas_and_quotes_are_escaped():
    """عنوان دارای ویرگول و گیومه با قالب CSV درست نوشته و دوباره درست خوانده می‌شود."""
    book = {"title": 'Hello, "World"', "price": 1.0, "rating": 1, "product_url": "u"}
    assert parse(books_to_csv([book]))[1][0] == 'Hello, "World"'


def test_formula_injection_is_neutralized():
    """متنی که با = یا + شروع شود در Excel فرمول اجرا نکند (یک ' در ابتدا اضافه می‌شود)."""
    book = {"title": "=HYPERLINK(\"http://evil\")", "price": 1.0, "rating": 1, "product_url": "u"}
    assert parse(books_to_csv([book]))[1][0].startswith("'=")


def test_csv_bytes_has_utf8_bom_for_excel(sample_books):
    """فایل دانلودی با BOM ساخته می‌شود تا Excel نماد £ را درست نشان دهد."""
    data = csv_bytes(sample_books)
    assert data.startswith(b"\xef\xbb\xbf")
    assert "Title" in data.decode("utf-8-sig")
