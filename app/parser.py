"""
parser.py — تبدیل HTML سایت به داده‌های استاندارد کتاب.

این ماژول فقط «توابع خالص» دارد: ورودی HTML (متن)، خروجی داده.
هیچ ارتباط اینترنتی یا دیتابیسی ندارد؛ برای همین با HTML ثابت به‌راحتی تست می‌شود.
"""
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

# سایت امتیاز را به‌صورت کلاس CSS مثل «star-rating Three» نشان می‌دهد
RATING_WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}

UNKNOWN_AVAILABILITY = "Unknown"


def is_http_url(url):
    """فقط آدرس‌های http و https مجاز هستند (جلوی لینک‌هایی مثل javascript: را می‌گیرد)."""
    return str(url or "").strip().lower().startswith(("http://", "https://"))


def rating_to_number(text):
    """رتبه متنی را به عدد ۰ تا ۵ تبدیل می‌کند ('Three' -> 3). مقدار نامعتبر -> 0."""
    if not text:
        return 0
    return RATING_WORDS.get(str(text).strip().lower(), 0)


def parse_price(text):
    """
    قیمت متنی را به عدد تبدیل می‌کند ('£51.77' -> 51.77).
    اگر Encoding سایت اشتباه خوانده شده باشد ('Â£51.77') هم کار می‌کند.
    اگر عددی پیدا نشود None برمی‌گرداند.
    """
    if not text:
        return None
    match = re.search(r"\d[\d,]*(?:\.\d+)?", str(text))
    if not match:
        return None
    return float(match.group().replace(",", ""))


def parse_availability(text):
    """
    متن موجودی را تمیز می‌کند و (متن، موجود_هست) برمی‌گرداند.
    'In stock (22 available)' -> ('In stock (22 available)', True)
    """
    cleaned = " ".join(str(text or "").split())
    if not cleaned:
        return UNKNOWN_AVAILABILITY, False
    return cleaned, cleaned.lower().startswith("in stock")


def validate_book(book):
    """
    اعتبارسنجی یک کتاب. فهرست مشکلات را برمی‌گرداند (فهرست خالی = معتبر).
    عنوان، لینک و قیمت اجباری هستند؛ بقیه فیلدها مقدار پیش‌فرض دارند.
    """
    problems = []
    if not str(book.get("title") or "").strip():
        problems.append("عنوان وجود ندارد")
    product_url = str(book.get("product_url") or "").strip()
    if not product_url:
        problems.append("لینک کتاب وجود ندارد")
    elif not is_http_url(product_url):
        problems.append("لینک کتاب نامعتبر است")
    price = book.get("price")
    if not isinstance(price, (int, float)) or isinstance(price, bool) or price < 0:
        problems.append("قیمت نامعتبر است")
    rating = book.get("rating")
    if not isinstance(rating, int) or not 0 <= rating <= 5:
        problems.append("امتیاز نامعتبر است")
    return problems


def _parse_pod(pod, page_url):
    """یک کارت کتاب (article.product_pod) را به دیکشنری تبدیل می‌کند."""
    link = pod.select_one("h3 a")
    title = ""
    href = ""
    if link is not None:
        # ویژگی title عنوان کامل را دارد؛ متن لینک ممکن است با «...» کوتاه شده باشد
        title = (link.get("title") or link.get_text(strip=True) or "").strip()
        href = link.get("href") or ""

    rating_tag = pod.select_one("p.star-rating")
    rating_word = ""
    if rating_tag is not None:
        words = [c for c in rating_tag.get("class", []) if c != "star-rating"]
        rating_word = words[0] if words else ""

    price_tag = pod.select_one(".price_color")
    availability_tag = pod.select_one(".availability")
    availability, in_stock = parse_availability(
        availability_tag.get_text(" ", strip=True) if availability_tag else ""
    )

    image = pod.select_one("img")
    image_src = image.get("src") if image is not None else ""
    image_url = urljoin(page_url, image_src) if image_src else ""
    if not is_http_url(image_url):
        image_url = ""

    return {
        "title": title,
        "price": parse_price(price_tag.get_text(strip=True) if price_tag else ""),
        "rating": rating_to_number(rating_word),
        "availability": availability,
        "in_stock": in_stock,
        "image_url": image_url,
        "product_url": urljoin(page_url, href) if href else "",
        "category": None,
    }


def parse_listing_page(html, page_url):
    """
    یک صفحه فهرست کتاب‌ها را پردازش می‌کند.
    خروجی: (فهرست کتاب‌های معتبر، فهرست هشدارها).
    کتاب ناقص رد می‌شود و فقط یک هشدار ثبت می‌کند؛ برنامه متوقف نمی‌شود.
    """
    soup = BeautifulSoup(html, "html.parser")
    books, warnings = [], []
    for number, pod in enumerate(soup.select("article.product_pod"), start=1):
        book = _parse_pod(pod, page_url)
        problems = validate_book(book)
        if problems:
            name = book["title"] or f"کتاب شماره {number} صفحه"
            warnings.append(f"«{name}» ذخیره نشد: " + "، ".join(problems))
            continue
        books.append(book)
    return books, warnings


def parse_next_page_url(html, page_url):
    """آدرس کامل صفحه بعد (لینک «next») را برمی‌گرداند؛ در آخرین صفحه None."""
    soup = BeautifulSoup(html, "html.parser")
    link = soup.select_one("li.next a[href]")
    if link is None:
        return None
    return urljoin(page_url, link["href"])


def parse_category(html):
    """
    دسته‌بندی کتاب را از مسیر صفحه (Breadcrumb) صفحه جزئیات می‌خواند:
    Home > Books > Poetry > عنوان کتاب   ->   'Poetry'
    اگر پیدا نشود None.
    """
    soup = BeautifulSoup(html, "html.parser")
    links = soup.select("ul.breadcrumb li a")
    if len(links) < 3:
        return None
    return links[2].get_text(strip=True) or None
