# BookScraper

**BookScraper – Web-Based Book Information Extraction System**
پروژه درس «توسعه نرم‌افزار» (کارشناسی کامپیوتر)

یک وب‌اپلیکیشن فارسی (RTL) که اطلاعات کتاب‌ها را از سایت تمرینی <https://books.toscrape.com/> استخراج می‌کند،
در SQLite ذخیره می‌کند و با کارت‌های گرافیکی، جست‌وجو، فیلتر، مرتب‌سازی و خروجی CSV نمایش می‌دهد.

## قابلیت‌ها

- استخراج چندصفحه‌ای (تا ۵۰ صفحه) با Timeout و مکث بین درخواست‌ها؛ اجرا در پس‌زمینه با نوار پیشرفت زنده
- اطلاعات هر کتاب: عنوان، قیمت، امتیاز، موجودی، تصویر، لینک، دسته‌بندی
- ذخیره در SQLite بدون تکرار؛ مشاهده اطلاعات ذخیره‌شده بدون اینترنت و بدون استخراج مجدد
- جست‌وجوی نام، فیلتر دسته‌بندی و امتیاز، مرتب‌سازی قیمت، صفحه‌بندی نتایج، صفحه جزئیات
- خروجی CSV از نتایج فیلترشده (سازگار با Excel)
- پیام خطای فارسی برای قطع اینترنت، Timeout، خطای سرور، تغییر ساختار HTML و مشکل دیتابیس
- رابط راست‌چین، واکنش‌گرا، بدون وابستگی به CDN (CSS و فونت Vazirmatn محلی)

## پیش‌نیازها

- Python 3.10 یا بالاتر
- Git (برای مشاهده تاریخچه)
- اینترنت فقط برای نصب بسته‌ها و برای استخراج واقعی از سایت

## نصب

از داخل پوشه `BookScraper`:

**Windows (PowerShell):**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

فقط برای اجرای تست‌های E2E، مرورگر Playwright را هم نصب کنید (یک‌بار):
```bash
python -m playwright install chromium
```

## اجرای برنامه

```bash
python run.py
```

سپس <http://127.0.0.1:5000> را در مرورگر باز کنید:

1. در **داشبورد** تعداد صفحات را انتخاب و «شروع استخراج» را بزنید (هر صفحه ۲۰ کتاب؛ ۲ صفحه حدود نیم دقیقه طول می‌کشد چون بین درخواست‌ها مکث می‌شود).
2. در **کتاب‌ها** جست‌وجو، فیلتر و مرتب‌سازی کنید و با «دریافت CSV» خروجی بگیرید.

پایگاه داده در `data/bookscraper.db` ساخته می‌شود. برای پاک کردن همه داده‌ها، برنامه را ببندید و این فایل را حذف کنید.

### بررسی اتصال به سایت واقعی

```bash
python scripts/check_real_site.py
```
فقط ۲ درخواست می‌فرستد و نتیجه پردازش صفحه اول را چاپ می‌کند. اگر خروجی منطقی بود، Parser با سایت واقعی سازگار است.

## اجرای تست‌ها

```bash
python -m pytest tests/unit        # تست‌های واحد (بدون اینترنت، حدود ۱ ثانیه)
python -m pytest tests/e2e         # سه سناریوی E2E با Playwright (بدون اینترنت، حدود ۱۰ ثانیه)
python -m pytest                   # همه
python scripts/generate_reports.py # اجرای همه تست‌ها و به‌روزرسانی docs/test-report.md و docs/work-report.md
```

تست‌ها هرگز به اینترنت وصل نمی‌شوند: تست‌های واحد از HTML ثابت (`tests/fixtures/`) و تست‌های E2E از یک سایت جعلی محلی (`tests/fake_site.py`) استفاده می‌کنند.

## ساختار پروژه

```
BookScraper/
├── app/
│   ├── __init__.py        # ساخت اپلیکیشن Flask (create_app)
│   ├── parser.py          # تبدیل HTML به داده؛ اعتبارسنجی (توابع خالص)
│   ├── scraper.py         # دریافت صفحات، صفحه‌بندی، خطاها
│   ├── database.py        # SQLite
│   ├── search_filter.py   # جست‌وجو، فیلتر، مرتب‌سازی، صفحه‌بندی
│   ├── exporter.py        # CSV
│   ├── scrape_job.py      # استخراج در Thread پس‌زمینه و وضعیت آن
│   ├── routes.py          # مسیرهای وب
│   ├── templates/         # قالب‌های HTML (Jinja)
│   └── static/            # CSS، JavaScript، فونت
├── prototype/             # نمونه اولیه HTML ثابت (فایل‌ها را مستقیم در مرورگر باز کنید)
├── tests/
│   ├── unit/              # تست‌های واحد (Pytest)
│   ├── e2e/               # سه سناریوی Playwright
│   ├── fixtures/          # HTML ثابت
│   └── fake_site.py       # سایت جعلی محلی برای E2E
├── scripts/               # check_real_site.py و generate_reports.py
├── docs/                  # مستندات و گزارش‌ها
├── data/                  # دیتابیس محلی (در Git ثبت نمی‌شود)
├── run.py
└── requirements.txt
```

## مستندات

| فایل | محتوا |
|---|---|
| `docs/requirements.md` | نیازمندی‌ها |
| `docs/project-plan.md` | معماری و برنامه |
| `docs/prototype.md` | طراحی رابط و Prototype |
| `docs/work-report.md` | گزارش کار کامل (نسخه‌ها، ریسک‌ها، چالش‌ها، تست‌ها) |
| `docs/test-report.md` | گزارش تفصیلی تست‌ها |

## نکات

- **اخلاق استخراج:** برنامه بین درخواست‌ها مکث می‌کند، درخواست موازی نمی‌فرستد و هویت خود را در `User-Agent` اعلام می‌کند. فقط برای سایت تمرینی ساخته شده است.
- **تصاویر آفلاین:** تصویر جلد از خود سایت بارگذاری می‌شود. بدون اینترنت، به‌جای تصویر، حرف اول عنوان نمایش داده می‌شود.
- **GitHub Desktop:** از منوی *File ← Add local repository* پوشه `BookScraper` را انتخاب کنید تا Branchها و Commitها دیده شوند. تا وقتی خودتان Publish یا Push نکنید، چیزی به اینترنت ارسال نمی‌شود.
- **لایسنس فونت:** فونت Vazirmatn تحت SIL Open Font License است (`app/static/fonts/OFL-LICENSE.txt`).
