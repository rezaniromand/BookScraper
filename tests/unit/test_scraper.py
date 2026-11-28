"""تست‌های واحد ماژول scraper (درخواست‌های وب با Mock؛ بدون اینترنت)."""
import pytest
import requests

from app import scraper
from app.scraper import ScraperError, fetch_html, scrape_books
from tests.conftest import BASE


# ---------- ۱۰. مدیریت خطای درخواست وب ----------
def _response(status=200, content=b"ok", encoding="ISO-8859-1"):
    response = requests.Response()
    response.status_code = status
    response._content = content
    response.encoding = encoding  # رفتار Requests وقتی سایت charset اعلام نکند
    return response


def _patch_get(monkeypatch, behavior):
    """requests.get را جایگزین می‌کند؛ behavior می‌تواند پاسخ یا خطا باشد. آرگومان‌ها ثبت می‌شوند."""
    calls = []

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        if isinstance(behavior, Exception):
            raise behavior
        return behavior

    monkeypatch.setattr("app.scraper.requests.get", fake_get)
    return calls


def test_connection_error_becomes_friendly_message(monkeypatch):
    """قطع اینترنت (ConnectionError) به پیام فارسی قابل‌فهم تبدیل می‌شود، نه Crash."""
    _patch_get(monkeypatch, requests.exceptions.ConnectionError("down"))
    with pytest.raises(ScraperError, match="ارتباط با سایت برقرار نشد"):
        fetch_html("http://x.test/")


def test_timeout_becomes_friendly_message(monkeypatch):
    """Timeout درخواست به پیام «زمان انتظار تمام شد» تبدیل می‌شود."""
    _patch_get(monkeypatch, requests.exceptions.Timeout())
    with pytest.raises(ScraperError, match="زمان انتظار"):
        fetch_html("http://x.test/")


def test_other_request_errors_are_wrapped(monkeypatch):
    """هر خطای دیگر Requests (مثل آدرس نامعتبر) هم به ScraperError تبدیل می‌شود."""
    _patch_get(monkeypatch, requests.exceptions.MissingSchema("bad url"))
    with pytest.raises(ScraperError, match="دریافت صفحه"):
        fetch_html("not-a-url")


@pytest.mark.parametrize("status, message", [(500, "کد 500"), (503, "کد 503"), (404, "۴۰۴")])
def test_http_error_status_codes(monkeypatch, status, message):
    """کد وضعیت غیر ۲۰۰ (۴۰۴، ۵۰۰، ۵۰۳) به پیام خطای مناسب تبدیل می‌شود."""
    _patch_get(monkeypatch, _response(status))
    with pytest.raises(ScraperError, match=message):
        fetch_html("http://x.test/")


def test_request_uses_timeout_and_user_agent(monkeypatch):
    """درخواست همیشه با Timeout و User-Agent مشخص ارسال می‌شود."""
    calls = _patch_get(monkeypatch, _response())
    fetch_html("http://x.test/", timeout=7)
    _, kwargs = calls[0]
    assert kwargs["timeout"] == 7
    assert "BookScraper" in kwargs["headers"]["User-Agent"]


def test_response_decoded_as_utf8(monkeypatch):
    """متن پاسخ با UTF-8 خوانده می‌شود تا £ به صورت Â£ خراب نشود."""
    _patch_get(monkeypatch, _response(content="£51.77".encode("utf-8")))
    assert fetch_html("http://x.test/") == "£51.77"


# ---------- صفحه‌بندی ----------
@pytest.fixture
def site(fixture_html):
    """سایت جعلی در حافظه: آدرس -> HTML. صفحه جزئیات فقط برای کتاب اول وجود دارد."""
    return {
        BASE: fixture_html("listing_page.html"),
        BASE + "catalogue/page-2.html": fixture_html("listing_page_2.html"),
        BASE + "catalogue/page-3.html": fixture_html("listing_last_page.html"),
        BASE + "catalogue/a-light-in-the-attic_1000/index.html": fixture_html("detail_page.html"),
    }


def make_fetch(pages, calls=None):
    def fetch(url, timeout):
        if calls is not None:
            calls.append(url)
        if url in pages:
            return pages[url]
        raise ScraperError(f"در دسترس نیست: {url}")
    return fetch


@pytest.fixture(autouse=True)
def no_real_sleep(monkeypatch):
    """مکث واقعی را حذف می‌کند، ولی مقدارهای مکث را برای بررسی ثبت می‌کند."""
    sleeps = []
    monkeypatch.setattr("app.scraper.time.sleep", sleeps.append)
    return sleeps


def test_follows_pagination_through_all_pages(site):
    """لینک next دنبال می‌شود و کتاب‌های هر ۳ صفحه (۳+۲+۱) جمع می‌شوند."""
    result = scrape_books(BASE, max_pages=10, fetch=make_fetch(site), fetch_details=False)
    assert result.pages_scraped == 3
    assert len(result.books) == 6


def test_respects_max_pages(site):
    """تعداد صفحات از max_pages بیشتر نمی‌شود."""
    result = scrape_books(BASE, max_pages=2, fetch=make_fetch(site), fetch_details=False)
    assert result.pages_scraped == 2 and len(result.books) == 5


def test_duplicate_books_are_skipped(site):
    """کتابی که دوباره در صفحه بعدی بیاید (لینک یکسان) تکرار نمی‌شود."""
    site[BASE + "catalogue/page-3.html"] = site[BASE + "catalogue/page-2.html"]  # همان کتاب‌های صفحه ۲
    result = scrape_books(BASE, max_pages=3, fetch=make_fetch(site), fetch_details=False)
    assert len(result.books) == 5
    assert len({b["product_url"] for b in result.books}) == 5


def test_categories_come_from_detail_pages(site):
    """دسته‌بندی هر کتاب از صفحه جزئیاتش پر می‌شود."""
    result = scrape_books(BASE, max_pages=1, fetch=make_fetch(site))
    assert result.books[0]["category"] == "Poetry"


def test_detail_failure_only_leaves_category_empty(site):
    """خطا در صفحه جزئیات یک کتاب، فقط دسته‌بندی همان کتاب را خالی می‌گذارد و هشدار ثبت می‌شود."""
    result = scrape_books(BASE, max_pages=1, fetch=make_fetch(site))
    assert len(result.books) == 3
    assert result.books[1]["category"] is None
    assert any("Tipping the Velvet" in w for w in result.warnings)


def test_detail_pages_skipped_when_disabled(site):
    """با fetch_details=False هیچ صفحه جزئیاتی درخواست نمی‌شود."""
    calls = []
    scrape_books(BASE, max_pages=1, fetch=make_fetch(site, calls), fetch_details=False)
    assert calls == [BASE]


def test_first_page_failure_raises(site):
    """اگر صفحه اول دریافت نشود، ScraperError می‌آید (چیزی برای نمایش نیست)."""
    with pytest.raises(ScraperError):
        scrape_books("https://nowhere.test/", fetch=make_fetch(site))


def test_later_page_failure_keeps_earlier_books(site):
    """اگر صفحه ۲ خراب باشد، کتاب‌های صفحه ۱ حفظ می‌شوند و فقط هشدار ثبت می‌شود."""
    del site[BASE + "catalogue/page-2.html"]
    result = scrape_books(BASE, max_pages=5, fetch=make_fetch(site), fetch_details=False)
    assert len(result.books) == 3 and result.pages_scraped == 1
    assert any("صفحه 2" in w for w in result.warnings)


def test_empty_first_page_means_structure_changed():
    """صفحه اول بدون هیچ کتابی یعنی ساختار سایت عوض شده؛ پیام مناسب داده می‌شود."""
    with pytest.raises(ScraperError, match="ساختار"):
        scrape_books(BASE, fetch=make_fetch({BASE: "<html><body>redesigned</body></html>"}))


def test_on_page_called_once_per_page(site):
    """تابع ذخیره‌سازی بعد از هر صفحه صدا زده می‌شود (ذخیره تدریجی)."""
    pages = []
    scrape_books(BASE, max_pages=3, fetch=make_fetch(site), fetch_details=False, on_page=lambda b: pages.append(len(b)))
    assert pages == [3, 2, 1]


def test_progress_reaches_one(site):
    """گزارش پیشرفت همیشه بین ۰ و ۱ است و در پایان به ۱ می‌رسد."""
    values = []
    scrape_books(BASE, max_pages=2, fetch=make_fetch(site), on_progress=lambda f, m: values.append(f))
    assert all(0 <= v <= 1 for v in values) and values[-1] == 1.0


def test_delay_between_requests(site, no_real_sleep):
    """بین درخواست‌ها مکث گذاشته می‌شود (رعایت اخلاق استخراج)."""
    scrape_books(BASE, max_pages=2, delay=0.5, fetch=make_fetch(site), fetch_details=True)
    assert no_real_sleep and set(no_real_sleep) == {0.5}
    assert len(no_real_sleep) >= 3 + 2  # حداقل یک مکث برای هر کتاب فهرست و بین دو صفحه


def test_max_pages_is_clamped(site):
    """مقدار نامعتبر max_pages (صفر یا منفی) به ۱ اصلاح می‌شود."""
    result = scrape_books(BASE, max_pages=0, fetch=make_fetch(site), fetch_details=False)
    assert result.pages_scraped == 1
    assert scraper.MAX_PAGES_LIMIT == 50
