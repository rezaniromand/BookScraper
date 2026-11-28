"""تست‌های واحد لایه وب (Flask test client). هیچ درخواست اینترنتی ارسال نمی‌شود."""
import csv
import io

import pytest

from app import create_app
from app.scraper import ScrapeResult


@pytest.fixture
def app(tmp_path):
    return create_app({"DATABASE": str(tmp_path / "web.db"), "TESTING": True, "SCRAPE_DELAY": 0})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def seeded(app, sample_books):
    app.extensions["book_db"].save_books(sample_books)
    return app


@pytest.fixture
def no_network(monkeypatch):
    """هر تلاش برای اتصال به اینترنت، تست را رد می‌کند."""
    def forbidden(*args, **kwargs):
        raise AssertionError("نباید هنگام مشاهده اطلاعات به اینترنت وصل شد")
    monkeypatch.setattr("app.scraper.requests.get", forbidden)


# ---------- صفحه‌ها ----------
def test_dashboard_loads(client):
    """داشبورد باز می‌شود و فرم استخراج دارد."""
    response = client.get("/")
    assert response.status_code == 200
    text = response.get_data(as_text=True)
    assert 'dir="rtl"' in text and 'data-testid="scrape-button"' in text


def test_books_page_empty_state(client):
    """وقتی هنوز کتابی ذخیره نشده، پیام راهنما نمایش داده می‌شود."""
    text = client.get("/books").get_data(as_text=True)
    assert "هنوز کتابی ذخیره نشده" in text


def test_books_page_lists_saved_books_offline(seeded, client, no_network):
    """اطلاعات ذخیره‌شده بدون استخراج مجدد و بدون اینترنت نمایش داده می‌شود."""
    text = client.get("/books").get_data(as_text=True)
    assert text.count('data-testid="book-card"') == 5
    assert "A Light in the Attic" in text and "5 کتاب پیدا شد" in text


def test_books_page_search_filter_sort(seeded, client):
    """پارامترهای آدرس (جست‌وجو، دسته‌بندی، مرتب‌سازی) در صفحه فهرست اعمال می‌شوند."""
    text = client.get("/books?category=Mystery&sort=price_asc").get_data(as_text=True)
    assert text.count('data-testid="book-card"') == 2
    assert text.index("The Requiem Red") < text.index("Sharp Objects")  # £22.65 قبل از £47.82
    assert "A Light in the Attic" not in text


def test_books_page_no_results(seeded, client):
    """جست‌وجوی بی‌نتیجه، پیام «نتیجه‌ای پیدا نشد» می‌دهد (نه خطا)."""
    text = client.get("/books?q=zzzz").get_data(as_text=True)
    assert "نتیجه‌ای پیدا نشد" in text


@pytest.mark.parametrize("query", ["rating=abc", "rating=99", "rating=-3", "sort=<script>", "page=abc", "page=-1", "page=9999", "q=" + "a" * 500])
def test_bad_query_parameters_do_not_crash(seeded, client, query):
    """پارامترهای نامعتبر یا مخرب در آدرس باعث خطای ۵۰۰ نمی‌شوند."""
    assert client.get("/books?" + query).status_code == 200


def test_pagination_links(app, client):
    """با بیش از ۱۲ کتاب، صفحه‌بندی ظاهر می‌شود و صفحه دوم باقی‌مانده را نشان می‌دهد."""
    app.extensions["book_db"].save_books(
        [{"title": f"Book {i}", "price": float(i), "rating": 1, "product_url": f"https://x.org/{i}"} for i in range(15)]
    )
    first = client.get("/books").get_data(as_text=True)
    second = client.get("/books?page=2").get_data(as_text=True)
    assert 'data-testid="pagination"' in first and first.count('data-testid="book-card"') == 12
    assert second.count('data-testid="book-card"') == 3


def test_book_detail_and_404(seeded, client):
    """صفحه جزئیات کتاب موجود باز می‌شود و برای شناسه ناموجود ۴۰۴ فارسی می‌دهد."""
    assert "A Light in the Attic" in client.get("/books/1").get_data(as_text=True)
    missing = client.get("/books/9999")
    assert missing.status_code == 404 and "پیدا نشد" in missing.get_data(as_text=True)
    assert client.get("/books/abc").status_code == 404


def test_html_in_titles_is_escaped(app, client):
    """عنوان حاوی <script> در صفحه Escape می‌شود (جلوگیری از XSS)."""
    app.extensions["book_db"].save_books(
        [{"title": "<script>alert(1)</script>", "price": 1.0, "product_url": "https://x.org/xss"}]
    )
    text = client.get("/books").get_data(as_text=True)
    assert "<script>alert(1)</script>" not in text and "&lt;script&gt;" in text


# ---------- CSV ----------
def test_export_csv_respects_filters(seeded, client):
    """خروجی CSV فقط نتایج فیلترشده را دارد و به‌صورت فایل دانلودی ارسال می‌شود."""
    response = client.get("/export.csv?category=Mystery")
    assert response.headers["Content-Type"].startswith("text/csv")
    assert "attachment" in response.headers["Content-Disposition"]
    rows = list(csv.reader(io.StringIO(response.get_data().decode("utf-8-sig"))))
    assert len(rows) == 3 and {r[0] for r in rows[1:]} == {"Sharp Objects", "The Requiem Red"}


# ---------- API استخراج ----------
@pytest.mark.parametrize("payload", [{"pages": 0}, {"pages": 51}, {"pages": -2}, {"pages": "x"}, {"pages": None}])
def test_scrape_api_rejects_bad_pages(client, payload):
    """تعداد صفحه نامعتبر با کد ۴۰۰ و پیام فارسی رد می‌شود."""
    response = client.post("/api/scrape", json=payload)
    assert response.status_code == 400 and response.get_json()["error"]


def test_scrape_api_requires_json(client):
    """درخواست غیر JSON (مثلاً فرم سایت دیگر) پذیرفته نمی‌شود."""
    assert client.post("/api/scrape", data={"pages": "1"}).status_code == 400
    assert client.post("/api/scrape", data="not json", content_type="application/json").status_code == 400


def test_scrape_api_starts_job_and_reports_status(monkeypatch, app, client):
    """درخواست معتبر استخراج را شروع می‌کند (کد ۲۰۲) و وضعیت و آمار از API خوانده می‌شود."""
    def fake_scrape(**options):
        options["on_page"]([{"title": "T", "price": 2.0, "product_url": "https://x.org/t", "category": "Fiction"}])
        return ScrapeResult(pages_scraped=options["max_pages"])

    monkeypatch.setattr("app.scrape_job.scrape_books", fake_scrape)
    assert client.post("/api/scrape", json={"pages": 2}).status_code == 202
    import time
    for _ in range(100):
        status = client.get("/api/scrape/status").get_json()
        if status["state"] != "running":
            break
        time.sleep(0.01)
    assert status["state"] == "success" and status["stats"]["total"] == 1


def test_scrape_api_conflict_while_running(monkeypatch, client):
    """درخواست استخراج هنگام اجرای استخراج دیگر، کد ۴۰۹ می‌گیرد."""
    import threading
    release = threading.Event()
    monkeypatch.setattr("app.scrape_job.scrape_books", lambda **o: (release.wait(5), ScrapeResult())[1])
    assert client.post("/api/scrape", json={"pages": 1}).status_code == 202
    assert client.post("/api/scrape", json={"pages": 1}).status_code == 409
    release.set()
