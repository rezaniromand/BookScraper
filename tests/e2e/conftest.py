"""
زیرساخت تست‌های End-to-End.

هر تست یک «برنامه واقعی BookScraper» (با دیتابیس موقت) و یک «سایت جعلی محلی» می‌گیرد
و آن‌ها را با مرورگر واقعی Chromium (Playwright) آزمایش می‌کند.
هیچ درخواستی به اینترنت ارسال نمی‌شود، پس نتیجه تست به وضعیت شبکه وابسته نیست.
"""
import logging
import socket
import threading
from dataclasses import dataclass
from pathlib import Path

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import create_app
from app.scraper import scrape_books
from tests.fake_site import FakeBookSite

SCREENSHOT_DIR = Path(__file__).resolve().parents[2] / "docs" / "screenshots"


@dataclass
class LiveApp:
    url: str
    app: object
    site: FakeBookSite

    @property
    def db(self):
        return self.app.extensions["book_db"]


def free_closed_port():
    """پورتی را برمی‌گرداند که هیچ سرویسی روی آن گوش نمی‌دهد (شبیه‌سازی قطع ارتباط)."""
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


@pytest.fixture
def fake_site():
    site = FakeBookSite(total_books=45)
    site.start()
    yield site
    site.stop()


@pytest.fixture
def live_app(tmp_path, fake_site):
    """برنامه واقعی روی یک پورت تصادفی؛ آدرس سایت هدف آن، سایت جعلی محلی است."""
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    app = create_app({
        "DATABASE": str(tmp_path / "e2e.db"),
        "SCRAPE_BASE_URL": fake_site.base_url,
        "SCRAPE_DELAY": 0,
        "SCRAPE_TIMEOUT": 3,
    })
    server = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield LiveApp(f"http://127.0.0.1:{server.server_port}", app, fake_site)
    server.shutdown()


@pytest.fixture
def seeded_app(live_app):
    """پیش‌شرط سناریوها: ۴۰ کتاب از سایت جعلی (۲ صفحه) با خود Scraper برنامه در دیتابیس ذخیره شده است."""
    scrape_books(live_app.site.base_url, max_pages=2, delay=0, on_page=live_app.db.save_books)
    live_app.site.hits.clear()
    return live_app


def launch_browser(playwright):
    """
    ابتدا Google Chrome نصب‌شده روی سیستم را اجرا می‌کند (channel="chrome")؛ نیازی به دانلود مرورگر نیست.
    اگر Chrome نصب نبود، به Chromium همراه Playwright (python -m playwright install chromium) برمی‌گردد.
    """
    try:
        return playwright.chromium.launch(channel="chrome")
    except PlaywrightError as chrome_error:
        try:
            return playwright.chromium.launch()
        except PlaywrightError as chromium_error:
            raise RuntimeError(
                "هیچ مرورگری برای E2E پیدا نشد. Google Chrome را نصب کنید یا "
                "'python -m playwright install chromium' را اجرا کنید.\n"
                f"Chrome: {str(chrome_error).splitlines()[0]}\n"
                f"Chromium: {str(chromium_error).splitlines()[0]}"
            ) from chromium_error


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        chromium = launch_browser(playwright)
        yield chromium
        chromium.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(locale="fa-IR", viewport={"width": 1280, "height": 900})
    page = context.new_page()
    page.set_default_timeout(15000)
    yield page
    context.close()


@pytest.fixture
def screenshot(page):
    """تابعی که از وضعیت فعلی صفحه عکس می‌گیرد و در docs/screenshots ذخیره می‌کند."""
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)

    def take(name):
        page.screenshot(path=str(SCREENSHOT_DIR / f"{name}.png"))
    return take
