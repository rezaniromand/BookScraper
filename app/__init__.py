"""بسته اصلی برنامه BookScraper — ساخت اپلیکیشن Flask."""
from pathlib import Path

from flask import Flask, render_template

from app import scraper
from app.database import BookDatabase
from app.scrape_job import ScrapeJob

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app(test_config=None):
    """
    اپلیکیشن را می‌سازد. test_config برای تست‌ها است و تنظیمات پیش‌فرض را عوض می‌کند
    (مثلاً مسیر دیتابیس موقت یا آدرس سایت جعلی).
    """
    app = Flask(__name__)
    app.config.update(
        DATABASE=str(BASE_DIR / "data" / "bookscraper.db"),
        SCRAPE_BASE_URL=scraper.DEFAULT_BASE_URL,
        SCRAPE_DELAY=scraper.DEFAULT_DELAY,
        SCRAPE_TIMEOUT=scraper.DEFAULT_TIMEOUT,
        SCRAPE_FETCH_DETAILS=True,
        BOOKS_PER_PAGE=12,
    )
    if test_config:
        app.config.update(test_config)

    database = BookDatabase(app.config["DATABASE"])
    database.init_db()
    app.extensions["book_db"] = database
    app.extensions["scrape_job"] = ScrapeJob()

    from app.routes import bp

    app.register_blueprint(bp)

    @app.errorhandler(404)
    def not_found(_error):
        return render_template(
            "error.html", code=404, message="صفحه‌ای که دنبالش بودید پیدا نشد."
        ), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template(
            "error.html", code=500, message="در برنامه خطایی رخ داد. دوباره تلاش کنید."
        ), 500

    return app
