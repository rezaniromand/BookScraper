"""
search_filter.py — جست‌وجو، فیلتر، مرتب‌سازی و صفحه‌بندی فهرست کتاب‌ها.

همه توابع «خالص» هستند: فهرست کتاب (دیکشنری‌ها) می‌گیرند و فهرست جدید برمی‌گردانند؛
به دیتابیس یا وب دسترسی ندارند و ورودی را تغییر نمی‌دهند.
"""


def search_books(books, query):
    """
    کتاب‌هایی را برمی‌گرداند که عنوانشان شامل query باشد.
    جست‌وجو بدون حساسیت به حروف بزرگ و کوچک است و فاصله‌های اضافه را نادیده می‌گیرد.
    اگر query خالی باشد، همه کتاب‌ها برمی‌گردند.
    """
    words = str(query or "").casefold().split()
    if not words:
        return list(books)
    # همه کلمه‌ها باید در عنوان باشند (ترتیب مهم نیست)
    return [b for b in books if all(w in b["title"].casefold() for w in words)]


# گزینه‌های مرتب‌سازی: مقدار فرم -> برچسب فارسی
SORT_CHOICES = {
    "": "پیش‌فرض",
    "price_asc": "قیمت: ارزان به گران",
    "price_desc": "قیمت: گران به ارزان",
}


def filter_books(books, category=None, min_rating=0):
    """
    فیلتر بر اساس دسته‌بندی (برابری کامل) و حداقل امتیاز.
    category خالی یا None یعنی «همه دسته‌ها»؛ min_rating برابر ۰ یعنی «همه امتیازها».
    """
    result = list(books)
    if category:
        result = [b for b in result if b.get("category") == category]
    if min_rating:
        result = [b for b in result if b.get("rating", 0) >= min_rating]
    return result


def sort_books(books, sort=""):
    """
    مرتب‌سازی بر اساس قیمت ('price_asc' یا 'price_desc').
    مقدار ناشناخته یعنی ترتیب اصلی حفظ شود. مرتب‌سازی پایدار است
    (کتاب‌های هم‌قیمت ترتیب قبلی خود را نگه می‌دارند).
    """
    if sort == "price_asc":
        return sorted(books, key=lambda b: b["price"])
    if sort == "price_desc":
        return sorted(books, key=lambda b: b["price"], reverse=True)
    return list(books)


def apply_query(books, q="", category=None, min_rating=0, sort=""):
    """جست‌وجو، فیلتر و مرتب‌سازی را پشت‌سرهم اعمال می‌کند."""
    result = search_books(books, q)
    result = filter_books(result, category, min_rating)
    return sort_books(result, sort)


def paginate(items, page=1, per_page=12):
    """
    یک صفحه از فهرست را جدا می‌کند.
    شماره صفحه نامعتبر به نزدیک‌ترین صفحه معتبر اصلاح می‌شود.
    خروجی: {"items", "page", "pages", "total"}
    """
    items = list(items)
    total = len(items)
    pages = max(1, -(-total // per_page))  # تقسیم با گرد کردن به بالا
    try:
        page = int(page)
    except (TypeError, ValueError):
        page = 1
    page = min(max(page, 1), pages)
    start = (page - 1) * per_page
    return {"items": items[start:start + per_page], "page": page, "pages": pages, "total": total}
