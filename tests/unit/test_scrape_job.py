"""تست‌های واحد ScrapeJob: اجرای استخراج در پس‌زمینه و وضعیت آن (استخراج واقعی Mock شده)."""
import sqlite3
import threading
import time

import pytest

from app.database import BookDatabase
from app.scrape_job import ScrapeJob
from app.scraper import ScrapeResult, ScraperError


@pytest.fixture
def db(tmp_path):
    database = BookDatabase(tmp_path / "job.db")
    database.init_db()
    return database


def _book(n):
    return {"title": f"Book {n}", "price": float(n), "rating": 3, "product_url": f"https://x.org/{n}", "category": "Fiction"}


def wait_until_done(job, timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        status = job.status()
        if status["state"] != "running":
            return status
        time.sleep(0.01)
    raise AssertionError("استخراج در زمان مجاز تمام نشد")


def test_initial_state_is_idle():
    """وضعیت اولیه «آماده» (idle) است."""
    assert ScrapeJob().status()["state"] == "idle"


def test_successful_job_saves_books_and_reports_counts(monkeypatch, db):
    """استخراج موفق: کتاب‌ها ذخیره می‌شوند و تعداد جدید/به‌روز در وضعیت ثبت می‌شود."""
    def fake_scrape(**options):
        options["on_progress"](0.5, "نیمه‌کاره")
        options["on_page"]([_book(1), _book(2)])
        return ScrapeResult(books=[_book(1), _book(2)], warnings=["هشدار نمونه"], pages_scraped=1)

    monkeypatch.setattr("app.scrape_job.scrape_books", fake_scrape)
    job = ScrapeJob()
    assert job.start(db, {}) is True
    status = wait_until_done(job)
    assert status["state"] == "success"
    assert (status["new_count"], status["updated_count"]) == (2, 0)
    assert status["warnings"] == ["هشدار نمونه"] and status["progress"] == 1.0
    assert len(db.get_all_books()) == 2


def test_second_run_counts_updates(monkeypatch, db):
    """اجرای دوباره همان کتاب‌ها، آن‌ها را «به‌روزرسانی» می‌شمارد، نه «جدید»."""
    def fake_scrape(**options):
        options["on_page"]([_book(1)])
        return ScrapeResult(books=[_book(1)], pages_scraped=1)

    monkeypatch.setattr("app.scrape_job.scrape_books", fake_scrape)
    job = ScrapeJob()
    job.start(db, {})
    wait_until_done(job)
    job.start(db, {})
    status = wait_until_done(job)
    assert (status["new_count"], status["updated_count"]) == (0, 1)
    assert len(db.get_all_books()) == 1


def test_scraper_error_sets_error_state_and_keeps_old_data(monkeypatch, db):
    """خطای اتصال: وضعیت «error» با پیام فارسی می‌شود و داده‌های قبلی دست‌نخورده می‌مانند."""
    db.save_books([_book(1)])

    def failing(**options):
        raise ScraperError("ارتباط با سایت برقرار نشد.")

    monkeypatch.setattr("app.scrape_job.scrape_books", failing)
    job = ScrapeJob()
    job.start(db, {})
    status = wait_until_done(job)
    assert status["state"] == "error" and "ارتباط با سایت" in status["error"]
    assert [b["title"] for b in db.get_all_books()] == ["Book 1"]


def test_unexpected_exception_does_not_crash_thread(monkeypatch, db):
    """هر خطای پیش‌بینی‌نشده به پیام عمومی تبدیل می‌شود و Thread بی‌صدا نمی‌میرد."""
    def broken(**options):
        raise RuntimeError("boom")

    monkeypatch.setattr("app.scrape_job.scrape_books", broken)
    job = ScrapeJob()
    job.start(db, {})
    status = wait_until_done(job)
    assert status["state"] == "error" and "پیش‌بینی‌نشده" in status["error"]


def test_database_error_gives_storage_message(monkeypatch, db):
    """خطای SQLite هنگام ذخیره‌سازی پیام مخصوص «مشکل ذخیره‌سازی» می‌دهد."""
    def db_failure(**options):
        raise sqlite3.OperationalError("disk full")

    monkeypatch.setattr("app.scrape_job.scrape_books", db_failure)
    job = ScrapeJob()
    job.start(db, {})
    assert "ذخیره‌سازی" in wait_until_done(job)["error"]


def test_cannot_start_two_jobs_at_once(monkeypatch, db):
    """تا وقتی یک استخراج در حال اجراست، استخراج دوم شروع نمی‌شود."""
    release = threading.Event()

    def slow(**options):
        release.wait(timeout=5)
        return ScrapeResult()

    monkeypatch.setattr("app.scrape_job.scrape_books", slow)
    job = ScrapeJob()
    assert job.start(db, {}) is True
    assert job.status()["state"] == "running"
    assert job.start(db, {}) is False
    release.set()
    assert wait_until_done(job)["state"] == "success"
    assert job.start(db, {}) is True  # بعد از پایان دوباره ممکن است
    wait_until_done(job)


def test_status_returns_a_copy():
    """تغییر دادن وضعیت برگردانده‌شده، وضعیت داخلی را خراب نمی‌کند."""
    job = ScrapeJob()
    job.status()["state"] = "hacked"
    assert job.status()["state"] == "idle"
