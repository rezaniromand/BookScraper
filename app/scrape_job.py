"""
scrape_job.py — اجرای استخراج در پس‌زمینه و نگهداری وضعیت آن.

چرا Thread؟ استخراج چند ده درخواست دارد و ممکن است چند ثانیه یا چند دقیقه طول بکشد.
اگر داخل خود درخواست وب اجرا شود صفحه «هنگ» می‌کند و نمی‌توان پیشرفت را نشان داد.
بنابراین استخراج در یک Thread جدا اجرا می‌شود و مرورگر هر ثانیه وضعیت را می‌پرسد.
"""
import copy
import logging
import sqlite3
import threading
from datetime import datetime

from app.scraper import ScraperError, scrape_books

logger = logging.getLogger(__name__)


def _new_state(state="idle"):
    return {
        "state": state,  # idle | running | success | error
        "progress": 0.0,  # بین ۰ و ۱
        "message": "",
        "error": None,
        "warnings": [],
        "new_count": 0,
        "updated_count": 0,
        "started_at": None,
        "finished_at": None,
    }


class ScrapeJob:
    def __init__(self):
        self._lock = threading.Lock()
        self._state = _new_state()

    def status(self):
        """کپی امن از وضعیت فعلی (برای ارسال به مرورگر)."""
        with self._lock:
            return copy.deepcopy(self._state)

    def start(self, database, options):
        """
        استخراج را در یک Thread شروع می‌کند.
        اگر استخراج دیگری در حال اجرا باشد False برمی‌گرداند.
        """
        with self._lock:
            if self._state["state"] == "running":
                return False
            self._state = _new_state("running")
            self._state["started_at"] = datetime.now().isoformat(timespec="seconds")
        threading.Thread(target=self._run, args=(database, options), daemon=True).start()
        return True

    # ----- متدهای داخلی (در Thread اجرا می‌شوند) -----
    def _update(self, **changes):
        with self._lock:
            self._state.update(changes)

    def _run(self, database, options):
        def save_page(books):
            new, updated = database.save_books(books)
            with self._lock:
                self._state["new_count"] += new
                self._state["updated_count"] += updated

        def report_progress(fraction, message):
            self._update(progress=fraction, message=message)

        try:
            result = scrape_books(**options, on_page=save_page, on_progress=report_progress)
        except ScraperError as error:
            self._finish("error", error=str(error))
        except sqlite3.Error:
            logger.exception("خطای دیتابیس هنگام ذخیره‌سازی")
            self._finish("error", error="ذخیره‌سازی اطلاعات در پایگاه داده با خطا روبه‌رو شد.")
        except Exception:  # هر خطای پیش‌بینی‌نشده نباید Thread را بی‌صدا بکشد
            logger.exception("خطای پیش‌بینی‌نشده در استخراج")
            self._finish("error", error="خطای پیش‌بینی‌نشده‌ای رخ داد. دوباره تلاش کنید.")
        else:
            self._finish("success", warnings=result.warnings, progress=1.0)

    def _finish(self, state, **extra):
        self._update(state=state, finished_at=datetime.now().isoformat(timespec="seconds"), **extra)
