"""
سه سناریوی End-to-End (مستقل از هم) با Playwright.

هر سناریو دقیقاً مراحل تعریف‌شده در پروژه را از دید کاربر اجرا می‌کند.
"""
import re

import pytest
from playwright.sync_api import expect

from tests.e2e.conftest import free_closed_port

pytestmark = pytest.mark.e2e


def price_of(text):
    return float(re.search(r"\d+\.\d+", text).group())


# ============================================================
# سناریوی ۱: استخراج موفق اطلاعات کتاب‌ها
# ============================================================
def test_scenario_1_successful_scrape(live_app, page, screenshot, record_property):
    """سناریوی ۱: کاربر استخراج را شروع می‌کند؛ کتاب‌ها دریافت، در SQLite ذخیره و در صفحه نمایش داده می‌شوند."""
    # ۱. کاربر وارد وب‌اپلیکیشن می‌شود (هنوز کتابی ذخیره نشده است)
    page.goto(live_app.url)
    expect(page.get_by_test_id("stat-total")).to_have_text("0")
    expect(page.get_by_test_id("scrape-badge")).to_have_text("آماده")

    # ۲. روی دکمه استخراج اطلاعات کلیک می‌کند (۲ صفحه = ۴۰ کتاب)
    page.get_by_test_id("pages-select").select_option("2")
    page.get_by_test_id("scrape-button").click()

    # ۳. برنامه اطلاعات را دریافت می‌کند
    expect(page.get_by_test_id("scrape-success")).to_be_visible()
    expect(page.get_by_test_id("scrape-success")).to_contain_text("40 کتاب ذخیره شد")
    expect(page.get_by_test_id("scrape-badge")).to_have_text("انجام شد")
    expect(page.get_by_test_id("stat-total")).to_have_text("40")
    screenshot("e2e-1-dashboard-after-scrape")

    # ۴. اطلاعات در پایگاه داده ذخیره شده است (بررسی مستقیم SQLite)
    saved = live_app.db.get_all_books()
    assert [b["title"] for b in saved] == [b["title"] for b in live_app.site.books[:40]]
    assert {b["category"] for b in saved} == {"Poetry", "Fiction", "Mystery"}
    hits = live_app.site.hits
    listing_hits = [h for h in hits if re.fullmatch(r"/|/catalogue/page-\d+\.html", h)]
    detail_hits = [h for h in hits if re.fullmatch(r"/catalogue/book-\d+/index\.html", h)]
    assert len(listing_hits) == 2  # دقیقاً ۲ صفحه فهرست (صفحه‌بندی دنبال شد)
    assert len(detail_hits) == 40  # برای هر کتاب یک صفحه جزئیات (دسته‌بندی)

    # ۵. کتاب‌ها در صفحه نمایش داده می‌شوند
    page.get_by_test_id("view-books-link").click()
    expect(page).to_have_url(re.compile(r"/books$"))
    expect(page.get_by_test_id("results-count")).to_have_text("40 کتاب پیدا شد")
    cards = page.get_by_test_id("book-card")
    expect(cards).to_have_count(12)  # صفحه اول از ۴ صفحه ۱۲تایی
    expect(cards.first.get_by_test_id("book-title")).to_have_text("A Light in the Attic")
    expect(cards.first.get_by_test_id("book-price")).to_have_text("£10.00")
    screenshot("e2e-1-books-list")

    record_property("نتیجه", f"{len(saved)} کتاب ذخیره و نمایش داده شد؛ {len(listing_hits)} صفحه فهرست و "
                    f"{len(detail_hits)} صفحه جزئیات از سایت جعلی درخواست شد")


# ============================================================
# سناریوی ۲: جست‌وجو، فیلتر و مرتب‌سازی
# ============================================================
def test_scenario_2_search_filter_sort(seeded_app, page, screenshot, record_property):
    """سناریوی ۲: جست‌وجوی نام، انتخاب دسته‌بندی و مرتب‌سازی قیمت؛ فقط نتایج منطبق نمایش داده می‌شوند."""
    # نتیجه مورد انتظار با منطق مستقل از برنامه (حلقه ساده پایتون روی داده‌های سایت جعلی) محاسبه می‌شود
    expected = sorted(
        (b for b in seeded_app.site.books[:40] if "the" in b["title"].lower() and b["category"] == "Poetry"),
        key=lambda b: b["price"], reverse=True,
    )
    assert len(expected) >= 3, "داده آزمایشی باید حداقل ۳ نتیجه منطبق بدهد"

    # ۱. کاربر وارد فهرست کتاب‌ها می‌شود
    page.goto(seeded_app.url + "/books")
    expect(page.get_by_test_id("results-count")).to_have_text("40 کتاب پیدا شد")

    # ۲. نام یک کتاب (بخشی از عنوان) را جست‌وجو می‌کند — با حروف بزرگ و کوچک مخلوط
    page.get_by_test_id("search-input").fill("ThE")
    # ۳. دسته‌بندی موردنظر را انتخاب می‌کند
    page.get_by_test_id("category-select").select_option("Poetry")
    # ۴. نتایج را بر اساس قیمت (گران به ارزان) مرتب می‌کند
    page.get_by_test_id("sort-select").select_option("price_desc")
    page.get_by_test_id("apply-filters").click()

    # نتیجه: فقط کتاب‌های منطبق، به ترتیب قیمت نزولی
    expect(page.get_by_test_id("results-count")).to_have_text(f"{len(expected)} کتاب پیدا شد")
    cards = page.get_by_test_id("book-card")
    expect(cards).to_have_count(len(expected))
    titles = [t.strip() for t in page.get_by_test_id("book-title").all_inner_texts()]
    prices = [price_of(p) for p in page.get_by_test_id("book-price").all_inner_texts()]
    categories = [c.strip() for c in page.get_by_test_id("book-category").all_inner_texts()]

    assert titles == [b["title"] for b in expected]
    assert prices == [b["price"] for b in expected]
    assert prices == sorted(prices, reverse=True)
    assert set(categories) == {"Poetry"}
    assert all("the" in t.lower() for t in titles)
    # کتابی که شرط را ندارد نمایش داده نمی‌شود (دسته‌بندی دیگر / بدون کلمه the)
    assert "Soumission" not in titles and "Sharp Objects" not in titles
    # انتخاب‌ها بعد از اعمال در فرم حفظ شده‌اند
    expect(page.get_by_test_id("search-input")).to_have_value("ThE")
    expect(page.get_by_test_id("category-select")).to_have_value("Poetry")
    screenshot("e2e-2-search-filter-sort")

    # پاک کردن فیلترها دوباره همه کتاب‌ها را نشان می‌دهد
    page.get_by_test_id("clear-filters").click()
    expect(page.get_by_test_id("results-count")).to_have_text("40 کتاب پیدا شد")

    record_property("نتیجه", f"{len(expected)} نتیجه منطبق از ۴۰ کتاب: "
                    + " | ".join(f"{t} (£{p:.2f})" for t, p in zip(titles, prices)))


# ============================================================
# سناریوی ۳: مدیریت خطای ارتباط با سایت هدف
# ============================================================
def test_scenario_3_connection_error_is_handled(seeded_app, page, screenshot, record_property):
    """سناریوی ۳: ارتباط با سایت هدف خطا می‌دهد؛ برنامه Crash نمی‌کند، پیام مناسب می‌دهد و داده قبلی در دسترس می‌ماند."""
    # پیش‌شرط: ۴۰ کتاب از قبل ذخیره شده است
    page.goto(seeded_app.url)
    expect(page.get_by_test_id("stat-total")).to_have_text("40")

    # ۱ و ۲. کاربر درخواست استخراج می‌دهد، ولی ارتباط با سایت هدف قطع است
    # (آدرس سایت هدف به پورتی بسته تغییر می‌کند = Connection refused واقعی)
    seeded_app.app.config["SCRAPE_BASE_URL"] = f"http://127.0.0.1:{free_closed_port()}/"
    page.get_by_test_id("scrape-button").click()

    # ۳ و ۴. برنامه خطا را مدیریت می‌کند و پیام فارسی مناسب نشان می‌دهد
    error = page.get_by_test_id("scrape-error")
    expect(error).to_be_visible()
    expect(error).to_contain_text("ارتباط با سایت برقرار نشد")
    expect(page.get_by_test_id("scrape-badge")).to_have_text("ناموفق")
    expect(page.get_by_test_id("scrape-button")).to_be_enabled()  # کاربر می‌تواند دوباره تلاش کند
    expect(page.get_by_test_id("scrape-success")).to_be_hidden()
    screenshot("e2e-3-connection-error")

    # ۵. اطلاعات قبلی همچنان قابل استفاده‌اند
    expect(page.get_by_test_id("stat-total")).to_have_text("40")
    page.goto(seeded_app.url + "/books")
    expect(page.get_by_test_id("results-count")).to_have_text("40 کتاب پیدا شد")
    expect(page.get_by_test_id("book-card")).to_have_count(12)
    page.get_by_test_id("book-card").first.click()
    expect(page.get_by_test_id("detail-title")).to_have_text("A Light in the Attic")
    assert len(seeded_app.db.get_all_books()) == 40  # دیتابیس دست‌نخورده

    # برنامه Crash نکرده است: صفحه اصلی هنوز پاسخ می‌دهد
    assert page.request.get(seeded_app.url + "/").status == 200

    # حالت دوم خطا: سایت هدف بالاست ولی خطای سرور (۵۰۳) برمی‌گرداند
    seeded_app.app.config["SCRAPE_BASE_URL"] = seeded_app.site.base_url
    seeded_app.site.fail_with = 503
    page.goto(seeded_app.url)
    page.get_by_test_id("scrape-button").click()
    expect(page.get_by_test_id("scrape-error")).to_contain_text("کد 503")
    expect(page.get_by_test_id("stat-total")).to_have_text("40")

    record_property("نتیجه", "خطای اتصال و خطای ۵۰۳ هر دو با پیام فارسی نمایش داده شدند؛ "
                    "۴۰ کتاب قبلی دست‌نخورده ماند و برنامه Crash نکرد")
