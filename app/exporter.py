"""
exporter.py — تولید خروجی CSV از فهرست کتاب‌ها.

فایل با Encoding «utf-8-sig» ساخته می‌شود تا Excel نماد £ و حروف خاص را درست نمایش دهد.
"""
import csv
import io

# ترتیب ستون‌ها در فایل CSV: (نام فیلد، عنوان ستون)
COLUMNS = [
    ("title", "Title"),
    ("price", "Price (GBP)"),
    ("rating", "Rating"),
    ("availability", "Availability"),
    ("image_url", "Image URL"),
    ("product_url", "Product URL"),
    ("category", "Category"),
]


def _safe_cell(value):
    """
    مقدار None را خالی می‌کند. اگر متن با = + - @ شروع شود (احتمال اجرای فرمول در Excel)،
    یک ' جلوی آن می‌گذارد. اعداد دست‌نخورده می‌مانند.
    """
    if value is None:
        return ""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def books_to_csv(books):
    """فهرست کتاب‌ها را به متن CSV تبدیل می‌کند (ردیف اول: عنوان ستون‌ها)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow([header for _, header in COLUMNS])
    for book in books:
        writer.writerow([_safe_cell(book.get(field)) for field, _ in COLUMNS])
    return buffer.getvalue()


def csv_bytes(books):
    """همان CSV به‌صورت بایت (utf-8 با BOM) برای دانلود."""
    return books_to_csv(books).encode("utf-8-sig")
