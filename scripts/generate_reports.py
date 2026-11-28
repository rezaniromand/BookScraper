"""
تولید خودکار گزارش‌ها از نتایج واقعی.

اجرا از ریشه پروژه:
    python scripts/generate_reports.py

کارها:
  ۱. تست‌های واحد و E2E را اجرا می‌کند و خروجی JUnit XML می‌گیرد.
  ۲. docs/test-report.md را از آن نتایج می‌سازد.
  ۳. در docs/work-report.md بین نشانگرهای <!-- X:START --> و <!-- X:END --> جدول‌ها را به‌روز می‌کند
     (تاریخچه Git، گزارش Unit Test، گزارش E2E).
هیچ عددی دستی نوشته نمی‌شود؛ همه از اجرای واقعی یا Git گرفته می‌شوند.
"""
import ast
import platform
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import OrderedDict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
DOCS = ROOT / "docs"

# ---- موضوع‌های الزامی تست واحد (طبق صورت پروژه) -> الگوی نام تست‌ها ----
REQUIRED_TOPICS = [
    ("۱. استخراج صحیح عنوان کتاب", [r"test_title_", r"test_long_title_"]),
    ("۲. استخراج و تبدیل صحیح قیمت", [r"test_parse_price_", r"test_listing_prices_"]),
    ("۳. تبدیل رتبه‌های متنی به امتیاز عددی", [r"test_rating_", r"test_listing_ratings_"]),
    ("۴. استخراج وضعیت موجودی", [r"test_parse_availability", r"test_listing_availability"]),
    ("۵. مدیریت اطلاعات ناقص", [r"test_incomplete_", r"test_missing_optional_", r"test_garbage_html_"]),
    ("۶. اعتبارسنجی اطلاعات کتاب", [r"test_validate_book_", r"test_javascript_links_", r"test_non_http_image_"]),
    ("۷. عملکرد تابع جست‌وجو", [r"test_search_"]),
    ("۸. عملکرد فیلتر و مرتب‌سازی", [r"test_filter_", r"test_sort_", r"test_apply_query_", r"test_paginate_"]),
    ("۹. ذخیره و بازیابی از SQLite", [r"^tests\.unit\.test_database::"]),
    ("۱۰. مدیریت خطاهای درخواست وب", [
        r"test_connection_error_", r"test_timeout_", r"test_other_request_errors_", r"test_http_error_status_",
        r"test_request_uses_timeout_", r"test_response_decoded_", r"test_first_page_failure_",
        r"test_later_page_failure_", r"test_empty_first_page_", r"test_detail_failure_",
    ]),
]

# ---- توضیح فارسی هر Commit (کلید: عنوان دقیق Commit) ----
DESCRIPTIONS = {
    "chore: add gitignore and data folder": "ساخت .gitignore و پوشه data (دیتابیس محلی در Git ثبت نمی‌شود).",
    "docs: add project requirements": "نیازمندی‌های عملکردی و غیرعملکردی، محدوده و معیارهای پذیرش.",
    "docs: add project plan": "معماری ماژولار، مدل داده، تصمیم‌های طراحی و برنامه Branchها.",
    "design: create application prototype": "۴ صفحه Prototype فارسی RTL، استایل‌شیت اشتراکی، فونت محلی و docs/prototype.md.",
    "feat: add html parser for book data": "توابع خالص پردازش HTML: عنوان، قیمت، امتیاز، موجودی، دسته‌بندی، اعتبارسنجی.",
    "feat: implement book scraper with pagination and error handling": "دریافت صفحات با Timeout، مکث بین درخواست‌ها، دنبال کردن next و تبدیل خطاها به پیام فارسی.",
    "feat: integrate sqlite database": "جدول books، ذخیره بدون تکرار (Upsert)، آمار و دسته‌بندی‌ها.",
    "feat: add book search": "جست‌وجوی بدون حساسیت به حروف و چندکلمه‌ای روی عنوان.",
    "feat: add category filtering, sorting and pagination": "فیلتر دسته‌بندی و امتیاز، مرتب‌سازی قیمت و صفحه‌بندی نتایج.",
    "feat: add csv export": "خروجی CSV با BOM برای Excel و جلوگیری از Formula Injection.",
    "feat: add flask web app with background scrape job": "مسیرهای Flask، استخراج در Thread پس‌زمینه و API وضعیت.",
    "feat: add persian rtl user interface": "قالب‌های HTML، پنل وضعیت زنده و مدیریت خطا در رابط کاربری.",
    "fix: accept only http(s) links from scraped pages": "جلوگیری از لینک‌های javascript: و data: در داده استخراج‌شده (یافته‌شده در بازبینی قالب‌ها).",
    "fix: align ltr values to the right in stats and detail facts": "تراز مقدارهای چپ‌به‌راست (قیمت، تاریخ) که در عکس برنامه به چپ چسبیده بودند.",
    "test: add pytest config and static html fixtures": "pytest.ini، داده‌های مشترک و فایل‌های HTML ثابت با ساختار سایت هدف.",
    "test: add unit tests for parser and scraper": "تست Parser، قیمت، امتیاز، موجودی، اعتبارسنجی، صفحه‌بندی و خطاهای وب (Mock).",
    "test: add unit tests for database, search, filter and export": "تست SQLite، جست‌وجو، فیلتر، مرتب‌سازی، صفحه‌بندی و CSV.",
    "test: add unit tests for web routes and scrape job": "تست مسیرهای Flask، امنیت پایه (XSS) و Thread استخراج.",
    "test: add e2e infrastructure with local fake book site": "سایت جعلی محلی با ساختار HTML سایت اصلی و فیکسچرهای Playwright.",
    "test: add e2e scenarios": "سه سناریوی E2E مستقل همراه با عکس واقعی از هر سناریو.",
    "test: count e2e requests precisely and silence junit warning": "شمارش دقیق درخواست‌های سناریوی ۱ (۲ صفحه فهرست، ۴۰ صفحه جزئیات) و رفع هشدار فرمت JUnit.",
    "docs: add readme with setup, run and test instructions": "راهنمای نصب، اجرا، تست و ساختار پروژه.",
    "chore: add report generator script": "اسکریپت تولید گزارش‌ها از اجرای واقعی تست‌ها و تاریخچه Git.",
}


def run(cmd):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)


# ======================== اجرای تست‌ها ========================
def run_pytest(target, xml_name):
    REPORTS.mkdir(exist_ok=True)
    xml_path = REPORTS / xml_name
    proc = run([sys.executable, "-m", "pytest", target, "-q", "-p", "no:cacheprovider", f"--junitxml={xml_path}"])
    summary = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    return xml_path, summary


def docstrings(py_file):
    tree = ast.parse(Path(py_file).read_text(encoding="utf-8"))
    return {
        node.name: (ast.get_docstring(node) or "").splitlines()[0] if ast.get_docstring(node) else ""
        for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)
    }


def read_junit(xml_path):
    """خروجی: لیست نتیجه هر تست (نام، ماژول، وضعیت، پیام، زمان، ویژگی‌ها)."""
    results = []
    for case in ET.parse(xml_path).getroot().iter("testcase"):
        status, message = "Pass", ""
        for tag, label in (("failure", "Fail"), ("error", "Fail"), ("skipped", "Skip")):
            node = case.find(tag)
            if node is not None:
                status, message = label, (node.get("message") or "").splitlines()[0][:150]
        props = {p.get("name"): p.get("value") for p in case.iter("property")}
        results.append({
            "module": case.get("classname"), "name": case.get("name"), "status": status,
            "message": message, "time": float(case.get("time", 0)), "props": props,
        })
    return results


def group_functions(results):
    """تست‌های پارامتری را زیر یک تابع جمع می‌کند."""
    groups = OrderedDict()
    for r in results:
        key = (r["module"], r["name"].split("[")[0])
        groups.setdefault(key, []).append(r)
    return groups


# ======================== جدول‌ها ========================
def unit_table(results):
    groups = group_functions(results)
    docs_cache = {}
    lines = ["| # | فایل | نام تست | هدف تست | حالت‌ها | نتیجه واقعی | وضعیت |", "|---|---|---|---|---|---|---|"]
    for i, ((module, func), cases) in enumerate(groups.items(), start=1):
        file_name = module.split(".")[-1] + ".py"
        path = ROOT / "tests" / "unit" / file_name
        docs_cache.setdefault(path, docstrings(path))
        purpose = docs_cache[path].get(func, "").replace("|", "\\|")
        failed = [c for c in cases if c["status"] != "Pass"]
        status = "Pass" if not failed else "Fail"
        actual = (f"همه {len(cases)} حالت اجرا و موفق شد" if not failed
                  else f"{len(failed)} از {len(cases)} حالت ناموفق: {failed[0]['message']}")
        lines.append(f"| {i} | `{file_name}` | `{func}` | {purpose} | {len(cases)} | {actual} | **{status}** |")
    return "\n".join(lines)


def topic_table(results):
    groups = group_functions(results)
    lines = ["| موضوع الزامی | تعداد تابع تست | تعداد حالت اجراشده | Pass | Fail |", "|---|---|---|---|---|"]
    for title, patterns in REQUIRED_TOPICS:
        # الگوهای بدون ^ فقط با «نام تابع» (بعد از ::) مقایسه می‌شوند، نه با نام فایل
        funcs = [k for k in groups
                 if any(re.search(p if p.startswith("^") else "::" + p, f"{k[0]}::{k[1]}") for p in patterns)]
        cases = [c for k in funcs for c in groups[k]]
        passed = sum(c["status"] == "Pass" for c in cases)
        lines.append(f"| {title} | {len(funcs)} | {len(cases)} | {passed} | {len(cases) - passed} |")
    return "\n".join(lines)


def e2e_table(results):
    docs = docstrings(ROOT / "tests" / "e2e" / "test_scenarios.py")
    lines = ["| سناریو | هدف | نتیجه واقعی (ثبت‌شده هنگام اجرا) | زمان | وضعیت |", "|---|---|---|---|---|"]
    for r in results:
        purpose = docs.get(r["name"], "").replace("|", "\\|")
        actual = r["props"].get("نتیجه", r["message"] or "—").replace("|", "\\|")
        lines.append(f"| `{r['name']}` | {purpose} | {actual} | {r['time']:.1f} ثانیه | **{r['status']}** |")
    return "\n".join(lines)


def history_table():
    """جدول Commitها (بدون Merge) به‌همراه Branch هر کدام از روی تاریخچه واقعی Git."""
    branch_of = {}
    merges = run(["git", "log", "--merges", "--first-parent", "--reverse", "--format=%H%x09%s"]).stdout.strip().splitlines()
    for line in merges:
        sha, subject = line.split("\t", 1)
        name = re.search(r"Merge branch '([^']+)'", subject)
        if not name:
            continue
        for commit in run(["git", "rev-list", "--no-merges", f"{sha}^1..{sha}^2"]).stdout.split():
            branch_of[commit] = name.group(1)
    current_branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip()
    log = run(["git", "log", "--reverse", "--no-merges", "--date=format:%Y-%m-%d %H:%M",
               "--format=%H%x09%h%x09%ad%x09%s"]).stdout.strip().splitlines()
    lines = ["| # | Commit | تاریخ | Branch | پیام Commit | توضیحات |", "|---|---|---|---|---|---|"]
    for i, line in enumerate(log, start=1):
        full, short, date, subject = line.split("\t", 3)
        branch = branch_of.get(full)
        if branch is None:
            # Commit مستقیم روی main؛ یا هنوز ادغام‌نشده روی Branch فعلی
            on_main = run(["git", "merge-base", "--is-ancestor", full, "main"]).returncode == 0
            branch = "main" if on_main else current_branch
        lines.append(f"| {i} | `{short}` | {date} | `{branch}` | `{subject}` | {DESCRIPTIONS.get(subject, '—')} |")
    merges_count = len(merges)
    lines.append("")
    lines.append(f"> علاوه بر {len(log)} Commit بالا، {merges_count} Merge Commit (ادغام Branchها با `main`) در تاریخچه وجود دارد که در جدول نیامده‌اند. "
                 "Commitهای نهایی که همین گزارش‌ها را ثبت کرده‌اند طبیعتاً در جدولی که خودشان می‌سازند دیده نمی‌شوند؛ برای فهرست کامل `git log --oneline --graph` را اجرا کنید.")
    return "\n".join(lines)


# ======================== ساخت فایل‌ها ========================
def replace_block(text, name, content):
    pattern = re.compile(rf"(<!-- {name}:START -->).*?(<!-- {name}:END -->)", re.S)
    if not pattern.search(text):
        raise SystemExit(f"نشانگر {name} در work-report.md پیدا نشد")
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text)


def environment():
    chromium = run([sys.executable, "-c",
                    "from playwright.sync_api import sync_playwright as s\n"
                    "with s() as p:\n b=p.chromium.launch(); print(b.version); b.close()"]).stdout.strip() or "نامشخص"
    pw = run([sys.executable, "-c", "import playwright, importlib.metadata as m; print(m.version('playwright'))"]).stdout.strip()
    return (f"- زمان اجرا: {datetime.now():%Y-%m-%d %H:%M:%S}\n"
            f"- سیستم‌عامل: {platform.platform()}\n"
            f"- Python: {platform.python_version()} | Pytest: {sys.modules.get('pytest').__version__ if 'pytest' in sys.modules else ''}"
            f" | Playwright: {pw} | Chromium: {chromium}")


def main():
    import pytest  # برای نمایش نسخه
    sys.modules["pytest"] = pytest
    unit_xml, unit_summary = run_pytest("tests/unit", "unit.xml")
    e2e_xml, e2e_summary = run_pytest("tests/e2e", "e2e.xml")
    unit, e2e = read_junit(unit_xml), read_junit(e2e_xml)

    unit_pass = sum(r["status"] == "Pass" for r in unit)
    e2e_pass = sum(r["status"] == "Pass" for r in e2e)
    print("Unit:", unit_summary)
    print("E2E :", e2e_summary)

    topics, unit_tbl, e2e_tbl, hist = topic_table(unit), unit_table(unit), e2e_table(e2e), history_table()

    test_report = f"""# گزارش تست‌ها — BookScraper

> این فایل **به‌صورت خودکار** توسط `scripts/generate_reports.py` از نتیجه اجرای واقعی تست‌ها ساخته شده است.
> برای به‌روزرسانی: `python scripts/generate_reports.py`

## ۱. محیط اجرا

{environment()}

## ۲. خلاصه

| نوع تست | تعداد حالت اجراشده | Pass | Fail | خروجی Pytest |
|---|---|---|---|---|
| Unit Test (Pytest) | {len(unit)} | {unit_pass} | {len(unit) - unit_pass} | `{unit_summary}` |
| E2E (Playwright) | {len(e2e)} | {e2e_pass} | {len(e2e) - e2e_pass} | `{e2e_summary}` |

تست‌های واحد بدون اینترنت و با HTML ثابت اجرا می‌شوند. سناریوهای E2E با مرورگر واقعی Chromium، برنامه واقعی و یک سایت جعلی محلی اجرا می‌شوند.

## ۳. پوشش موضوع‌های الزامی تست واحد

{topics}

## ۴. جزئیات تست‌های واحد

هر ردیف یک تابع تست است؛ تست‌های پارامتری (چند ورودی) زیر یک ردیف جمع شده‌اند.

{unit_tbl}

## ۵. سناریوهای E2E

{e2e_tbl}

عکس‌های گرفته‌شده در حین اجرای سناریوها: `docs/screenshots/e2e-*.png`
"""
    (DOCS / "test-report.md").write_text(test_report, encoding="utf-8")

    work = DOCS / "work-report.md"
    text = work.read_text(encoding="utf-8")
    text = replace_block(text, "HISTORY", hist)
    text = replace_block(text, "TOPICS", topics)
    text = replace_block(text, "UNIT", unit_tbl)
    text = replace_block(text, "E2E", e2e_tbl)
    text = replace_block(text, "SUMMARY", f"- Unit Test: **{unit_pass} از {len(unit)}** حالت موفق (`{unit_summary}`)\n"
                                           f"- E2E: **{e2e_pass} از {len(e2e)}** سناریو موفق (`{e2e_summary}`)\n"
                                           f"- {environment().splitlines()[0].strip('- ')}")
    work.write_text(text, encoding="utf-8")
    sys.exit(0 if unit_pass == len(unit) and e2e_pass == len(e2e) else 1)


if __name__ == "__main__":
    main()
