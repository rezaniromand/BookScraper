"""تست‌های واحد ماژول parser (با HTML ثابت، بدون اینترنت)."""
import pytest

from app import parser
from tests.conftest import BASE


# ---------- ۱. عنوان کتاب ----------
def test_title_uses_full_title_attribute(fixture_html):
    """عنوان کامل از ویژگی title خوانده می‌شود، نه متن کوتاه‌شده لینک ('A Light in the ...')."""
    books, _ = parser.parse_listing_page(fixture_html("listing_page.html"), BASE)
    assert [b["title"] for b in books] == ["A Light in the Attic", "Tipping the Velvet", "Soumission"]


def test_long_title_not_truncated_on_inner_page(fixture_html):
    """عنوان طولانی (Sapiens: A Brief History of Humankind) کامل ذخیره می‌شود."""
    books, _ = parser.parse_listing_page(fixture_html("listing_page_2.html"), BASE + "catalogue/page-2.html")
    assert books[1]["title"] == "Sapiens: A Brief History of Humankind"


# ---------- ۲. قیمت ----------
@pytest.mark.parametrize("text, expected", [
    ("£51.77", 51.77),
    ("£1,051.77", 1051.77),
    ("Â£22.65", 22.65),  # مشکل Encoding سایت
    ("  £5.50 ", 5.5),
    ("£10", 10.0),
])
def test_parse_price_valid(text, expected):
    """قیمت متنی (با نماد پوند، کاما یا Encoding خراب) به عدد درست تبدیل می‌شود."""
    assert parser.parse_price(text) == expected


@pytest.mark.parametrize("text", ["", None, "free", "£"])
def test_parse_price_invalid_returns_none(text):
    """متن بدون عدد به‌جای خطا None برمی‌گرداند."""
    assert parser.parse_price(text) is None


def test_listing_prices_are_numbers(fixture_html):
    """قیمت‌های صفحه فهرست به عدد اعشاری تبدیل شده‌اند."""
    books, _ = parser.parse_listing_page(fixture_html("listing_page.html"), BASE)
    assert [b["price"] for b in books] == [51.77, 53.74, 50.10]


# ---------- ۳. رتبه ----------
@pytest.mark.parametrize("word, number", [
    ("One", 1), ("Two", 2), ("Three", 3), ("Four", 4), ("Five", 5),
    ("three", 3), (" FIVE ", 5),
])
def test_rating_words_to_numbers(word, number):
    """رتبه‌های متنی One تا Five (با هر حالت حروف) به عدد ۱ تا ۵ تبدیل می‌شوند."""
    assert parser.rating_to_number(word) == number


@pytest.mark.parametrize("value", ["", None, "Six", "abc", "0"])
def test_rating_unknown_is_zero(value):
    """رتبه نامعتبر یا خالی برابر ۰ (بدون امتیاز) است و خطا نمی‌دهد."""
    assert parser.rating_to_number(value) == 0


def test_listing_ratings_from_css_class(fixture_html):
    """امتیاز از کلاس CSS مثل star-rating Three در HTML خوانده می‌شود."""
    books, _ = parser.parse_listing_page(fixture_html("listing_page.html"), BASE)
    assert [b["rating"] for b in books] == [3, 1, 1]


# ---------- ۴. موجودی ----------
@pytest.mark.parametrize("text, expected", [
    ("In stock", ("In stock", True)),
    ("\n   In stock (22 available)\n ", ("In stock (22 available)", True)),
    ("Out of stock", ("Out of stock", False)),
    ("", ("Unknown", False)),
    (None, ("Unknown", False)),
])
def test_parse_availability(text, expected):
    """متن موجودی تمیز می‌شود و وضعیت «موجود بودن» درست تشخیص داده می‌شود."""
    assert parser.parse_availability(text) == expected


def test_listing_availability(fixture_html):
    """وضعیت موجودی کتاب‌های صفحه فهرست (موجود و ناموجود) درست خوانده می‌شود."""
    books, _ = parser.parse_listing_page(fixture_html("listing_page.html"), BASE)
    assert [b["in_stock"] for b in books] == [True, True, False]
    assert books[2]["availability"] == "Out of stock"


# ---------- لینک‌ها و تصاویر ----------
def test_urls_are_absolute_on_home_page(fixture_html):
    """لینک کتاب و تصویر در صفحه اصلی (با پیشوند catalogue/) به آدرس کامل تبدیل می‌شود."""
    books, _ = parser.parse_listing_page(fixture_html("listing_page.html"), BASE)
    assert books[0]["product_url"] == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"
    assert books[0]["image_url"].startswith("https://books.toscrape.com/media/cache/")


def test_urls_are_absolute_on_inner_page(fixture_html):
    """لینک نسبی صفحه‌های داخلی (../media/...) نسبت به آدرس همان صفحه درست کامل می‌شود."""
    books, _ = parser.parse_listing_page(fixture_html("listing_page_2.html"), BASE + "catalogue/page-2.html")
    assert books[0]["product_url"] == "https://books.toscrape.com/catalogue/sharp-objects_997/index.html"
    assert books[0]["image_url"] == "https://books.toscrape.com/media/cache/32/51/3251cf3a3412f53f339e42cac2134093.jpg"


# ---------- صفحه‌بندی و دسته‌بندی ----------
def test_next_page_url(fixture_html):
    """لینک «next» صفحه فهرست به آدرس کامل صفحه بعد تبدیل می‌شود."""
    assert parser.parse_next_page_url(fixture_html("listing_page.html"), BASE) == BASE + "catalogue/page-2.html"
    assert parser.parse_next_page_url(
        fixture_html("listing_page_2.html"), BASE + "catalogue/page-2.html"
    ) == BASE + "catalogue/page-3.html"


def test_next_page_missing_on_last_page(fixture_html):
    """در آخرین صفحه (بدون لینک next) مقدار None برمی‌گردد."""
    assert parser.parse_next_page_url(fixture_html("listing_last_page.html"), BASE + "catalogue/page-3.html") is None


def test_category_from_breadcrumb(fixture_html):
    """دسته‌بندی از مسیر Home > Books > Poetry در صفحه جزئیات خوانده می‌شود."""
    assert parser.parse_category(fixture_html("detail_page.html")) == "Poetry"


def test_category_missing_returns_none(fixture_html):
    """اگر مسیر دسته‌بندی در صفحه نباشد، None برمی‌گردد (بدون خطا)."""
    assert parser.parse_category(fixture_html("detail_page_no_category.html")) is None


# ---------- ۵. اطلاعات ناقص ----------
def test_incomplete_books_do_not_stop_parsing(fixture_html):
    """کتاب بدون عنوان یا قیمت رد می‌شود و هشدار می‌دهد، ولی بقیه کتاب‌ها پردازش می‌شوند."""
    books, warnings = parser.parse_listing_page(fixture_html("listing_incomplete.html"), BASE)
    assert [b["title"] for b in books] == ["Minimal Book", "Good Book"]
    assert len(warnings) == 2
    assert any("Book Without Price" in w and "قیمت" in w for w in warnings)


def test_missing_optional_fields_get_defaults(fixture_html):
    """فیلدهای غیراجباری (امتیاز، موجودی، تصویر) مقدار پیش‌فرض می‌گیرند."""
    books, _ = parser.parse_listing_page(fixture_html("listing_incomplete.html"), BASE)
    minimal = books[0]
    assert (minimal["rating"], minimal["availability"], minimal["in_stock"], minimal["image_url"]) == (0, "Unknown", False, "")
    assert minimal["category"] is None


@pytest.mark.parametrize("html", ["", "   ", "<html></html>", "not html at all <<<", "<article class='product_pod'></article>"])
def test_garbage_html_does_not_crash(html):
    """HTML خالی، خراب یا بدون کتاب باعث خطا نمی‌شود و فهرست خالی برمی‌گرداند."""
    books, _ = parser.parse_listing_page(html, BASE)
    assert books == []
    assert parser.parse_next_page_url(html, BASE) is None
    assert parser.parse_category(html) is None


# ---------- ۶. اعتبارسنجی ----------
def _valid_book(**changes):
    book = {"title": "T", "price": 1.0, "rating": 3, "product_url": "https://x.org/b"}
    book.update(changes)
    return book


def test_validate_book_accepts_valid_book():
    """کتاب کامل و درست بدون مشکل تأیید می‌شود."""
    assert parser.validate_book(_valid_book()) == []


@pytest.mark.parametrize("changes, expected_word", [
    ({"title": ""}, "عنوان"),
    ({"title": "   "}, "عنوان"),
    ({"product_url": ""}, "لینک"),
    ({"price": None}, "قیمت"),
    ({"price": -1}, "قیمت"),
    ({"price": "12"}, "قیمت"),
    ({"rating": 6}, "امتیاز"),
    ({"rating": "3"}, "امتیاز"),
])
def test_validate_book_reports_problems(changes, expected_word):
    """کتاب با عنوان خالی، قیمت یا امتیاز نامعتبر رد می‌شود و دلیل آن گزارش می‌شود."""
    problems = parser.validate_book(_valid_book(**changes))
    assert problems and any(expected_word in p for p in problems)


def test_javascript_links_are_rejected():
    """لینک خطرناک (javascript:) به‌عنوان آدرس کتاب پذیرفته نمی‌شود."""
    html = '<article class="product_pod"><h3><a href="javascript:alert(1)" title="Evil">Evil</a></h3><p class="price_color">£1.00</p></article>'
    books, warnings = parser.parse_listing_page(html, BASE)
    assert books == [] and "نامعتبر" in warnings[0]


def test_non_http_image_is_dropped():
    """آدرس تصویر غیر http (مثل data:) حذف می‌شود تا در رابط کاربری تصویر جایگزین بیاید."""
    html = ('<article class="product_pod"><h3><a href="a/index.html" title="A">A</a></h3>'
            '<img src="data:text/html,x"><p class="price_color">£1.00</p></article>')
    books, _ = parser.parse_listing_page(html, BASE)
    assert books[0]["image_url"] == ""
