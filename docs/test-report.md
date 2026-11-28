# گزارش تست‌ها — BookScraper

> این فایل **به‌صورت خودکار** توسط `scripts/generate_reports.py` از نتیجه اجرای واقعی تست‌ها ساخته شده است.
> برای به‌روزرسانی: `python scripts/generate_reports.py`

## ۱. محیط اجرا

- زمان اجرا: 2026-11-28 12:05:43
- سیستم‌عامل: Linux-6.18.44-fc-v880-x86_64-with-glibc2.39
- Python: 3.12.3 | Pytest: 9.2.0 | Playwright: 1.63.0 | Chromium: 157.0.8103.78

## ۲. خلاصه

| نوع تست | تعداد حالت اجراشده | Pass | Fail | خروجی Pytest |
|---|---|---|---|---|
| Unit Test (Pytest) | 161 | 161 | 0 | `161 passed in 1.16s` |
| E2E (Playwright) | 3 | 3 | 0 | `3 passed in 5.78s` |

تست‌های واحد بدون اینترنت و با HTML ثابت اجرا می‌شوند. سناریوهای E2E با مرورگر واقعی Chromium، برنامه واقعی و یک سایت جعلی محلی اجرا می‌شوند.

## ۳. پوشش موضوع‌های الزامی تست واحد

| موضوع الزامی | تعداد تابع تست | تعداد حالت اجراشده | Pass | Fail |
|---|---|---|---|---|
| ۱. استخراج صحیح عنوان کتاب | 2 | 2 | 2 | 0 |
| ۲. استخراج و تبدیل صحیح قیمت | 3 | 10 | 10 | 0 |
| ۳. تبدیل رتبه‌های متنی به امتیاز عددی | 3 | 13 | 13 | 0 |
| ۴. استخراج وضعیت موجودی | 2 | 6 | 6 | 0 |
| ۵. مدیریت اطلاعات ناقص | 4 | 8 | 8 | 0 |
| ۶. اعتبارسنجی اطلاعات کتاب | 4 | 11 | 11 | 0 |
| ۷. عملکرد تابع جست‌وجو | 6 | 10 | 10 | 0 |
| ۸. عملکرد فیلتر و مرتب‌سازی | 13 | 25 | 25 | 0 |
| ۹. ذخیره و بازیابی از SQLite | 11 | 11 | 11 | 0 |
| ۱۰. مدیریت خطاهای درخواست وب | 10 | 12 | 12 | 0 |

## ۴. جزئیات تست‌های واحد

هر ردیف یک تابع تست است؛ تست‌های پارامتری (چند ورودی) زیر یک ردیف جمع شده‌اند.

| # | فایل | نام تست | هدف تست | حالت‌ها | نتیجه واقعی | وضعیت |
|---|---|---|---|---|---|---|
| 1 | `test_database.py` | `test_init_creates_folder_and_table` | init_db پوشه و جدول books را می‌سازد و اجرای دوباره آن مشکلی ندارد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 2 | `test_database.py` | `test_save_and_read_back_all_fields` | کتاب ذخیره‌شده با همه فیلدها (و نوع درست) بازیابی می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 3 | `test_database.py` | `test_duplicate_product_url_updates_instead_of_duplicating` | ذخیره دوباره همان کتاب (همان لینک) ردیف جدید نمی‌سازد؛ فقط قیمت و ... به‌روز می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 4 | `test_database.py` | `test_update_keeps_old_category_when_new_is_empty` | اگر در استخراج دوم دسته‌بندی دریافت نشد (None)، دسته‌بندی قبلی پاک نمی‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 5 | `test_database.py` | `test_get_book_by_id_and_missing` | get_book کتاب را با شناسه برمی‌گرداند و برای شناسه ناموجود None می‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 6 | `test_database.py` | `test_categories_are_distinct_sorted_and_without_empty` | فهرست دسته‌بندی‌ها یکتا، مرتب و بدون مقدار خالی است. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 7 | `test_database.py` | `test_stats` | آمار داشبورد (تعداد کتاب، دسته‌بندی، میانگین قیمت، آخرین زمان) درست محاسبه می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 8 | `test_database.py` | `test_stats_on_empty_database` | دیتابیس خالی آمار صفر می‌دهد و خطا نمی‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 9 | `test_database.py` | `test_data_persists_for_offline_viewing` | داده‌ها در فایل می‌مانند؛ با یک شیء جدید (مثل اجرای دوباره برنامه) هنوز خوانده می‌شوند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 10 | `test_database.py` | `test_sql_injection_text_is_stored_literally` | متن مخرب در عنوان (مثل '; DROP TABLE books;--) فقط به‌عنوان متن ذخیره می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 11 | `test_database.py` | `test_missing_optional_fields_use_defaults` | کتاب فقط با فیلدهای اجباری هم ذخیره می‌شود و بقیه مقدار پیش‌فرض می‌گیرند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 12 | `test_exporter.py` | `test_header_and_rows` | ردیف اول عنوان ستون‌هاست و هر کتاب یک ردیف دارد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 13 | `test_exporter.py` | `test_empty_list_gives_header_only` | فهرست خالی فقط ردیف عنوان را تولید می‌کند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 14 | `test_exporter.py` | `test_none_category_is_empty_cell` | دسته‌بندی خالی (None) به‌صورت سلول خالی نوشته می‌شود، نه متن None. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 15 | `test_exporter.py` | `test_commas_and_quotes_are_escaped` | عنوان دارای ویرگول و گیومه با قالب CSV درست نوشته و دوباره درست خوانده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 16 | `test_exporter.py` | `test_formula_injection_is_neutralized` | متنی که با = یا + شروع شود در Excel فرمول اجرا نکند (یک ' در ابتدا اضافه می‌شود). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 17 | `test_exporter.py` | `test_csv_bytes_has_utf8_bom_for_excel` | فایل دانلودی با BOM ساخته می‌شود تا Excel نماد £ را درست نشان دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 18 | `test_parser.py` | `test_title_uses_full_title_attribute` | عنوان کامل از ویژگی title خوانده می‌شود، نه متن کوتاه‌شده لینک ('A Light in the ...'). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 19 | `test_parser.py` | `test_long_title_not_truncated_on_inner_page` | عنوان طولانی (Sapiens: A Brief History of Humankind) کامل ذخیره می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 20 | `test_parser.py` | `test_parse_price_valid` | قیمت متنی (با نماد پوند، کاما یا Encoding خراب) به عدد درست تبدیل می‌شود. | 5 | همه 5 حالت اجرا و موفق شد | **Pass** |
| 21 | `test_parser.py` | `test_parse_price_invalid_returns_none` | متن بدون عدد به‌جای خطا None برمی‌گرداند. | 4 | همه 4 حالت اجرا و موفق شد | **Pass** |
| 22 | `test_parser.py` | `test_listing_prices_are_numbers` | قیمت‌های صفحه فهرست به عدد اعشاری تبدیل شده‌اند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 23 | `test_parser.py` | `test_rating_words_to_numbers` | رتبه‌های متنی One تا Five (با هر حالت حروف) به عدد ۱ تا ۵ تبدیل می‌شوند. | 7 | همه 7 حالت اجرا و موفق شد | **Pass** |
| 24 | `test_parser.py` | `test_rating_unknown_is_zero` | رتبه نامعتبر یا خالی برابر ۰ (بدون امتیاز) است و خطا نمی‌دهد. | 5 | همه 5 حالت اجرا و موفق شد | **Pass** |
| 25 | `test_parser.py` | `test_listing_ratings_from_css_class` | امتیاز از کلاس CSS مثل star-rating Three در HTML خوانده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 26 | `test_parser.py` | `test_parse_availability` | متن موجودی تمیز می‌شود و وضعیت «موجود بودن» درست تشخیص داده می‌شود. | 5 | همه 5 حالت اجرا و موفق شد | **Pass** |
| 27 | `test_parser.py` | `test_listing_availability` | وضعیت موجودی کتاب‌های صفحه فهرست (موجود و ناموجود) درست خوانده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 28 | `test_parser.py` | `test_urls_are_absolute_on_home_page` | لینک کتاب و تصویر در صفحه اصلی (با پیشوند catalogue/) به آدرس کامل تبدیل می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 29 | `test_parser.py` | `test_urls_are_absolute_on_inner_page` | لینک نسبی صفحه‌های داخلی (../media/...) نسبت به آدرس همان صفحه درست کامل می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 30 | `test_parser.py` | `test_next_page_url` | لینک «next» صفحه فهرست به آدرس کامل صفحه بعد تبدیل می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 31 | `test_parser.py` | `test_next_page_missing_on_last_page` | در آخرین صفحه (بدون لینک next) مقدار None برمی‌گردد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 32 | `test_parser.py` | `test_category_from_breadcrumb` | دسته‌بندی از مسیر Home > Books > Poetry در صفحه جزئیات خوانده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 33 | `test_parser.py` | `test_category_missing_returns_none` | اگر مسیر دسته‌بندی در صفحه نباشد، None برمی‌گردد (بدون خطا). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 34 | `test_parser.py` | `test_incomplete_books_do_not_stop_parsing` | کتاب بدون عنوان یا قیمت رد می‌شود و هشدار می‌دهد، ولی بقیه کتاب‌ها پردازش می‌شوند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 35 | `test_parser.py` | `test_missing_optional_fields_get_defaults` | فیلدهای غیراجباری (امتیاز، موجودی، تصویر) مقدار پیش‌فرض می‌گیرند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 36 | `test_parser.py` | `test_garbage_html_does_not_crash` | HTML خالی، خراب یا بدون کتاب باعث خطا نمی‌شود و فهرست خالی برمی‌گرداند. | 5 | همه 5 حالت اجرا و موفق شد | **Pass** |
| 37 | `test_parser.py` | `test_validate_book_accepts_valid_book` | کتاب کامل و درست بدون مشکل تأیید می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 38 | `test_parser.py` | `test_validate_book_reports_problems` | کتاب با عنوان خالی، قیمت یا امتیاز نامعتبر رد می‌شود و دلیل آن گزارش می‌شود. | 8 | همه 8 حالت اجرا و موفق شد | **Pass** |
| 39 | `test_parser.py` | `test_javascript_links_are_rejected` | لینک خطرناک (javascript:) به‌عنوان آدرس کتاب پذیرفته نمی‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 40 | `test_parser.py` | `test_non_http_image_is_dropped` | آدرس تصویر غیر http (مثل data:) حذف می‌شود تا در رابط کاربری تصویر جایگزین بیاید. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 41 | `test_routes.py` | `test_dashboard_loads` | داشبورد باز می‌شود و فرم استخراج دارد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 42 | `test_routes.py` | `test_books_page_empty_state` | وقتی هنوز کتابی ذخیره نشده، پیام راهنما نمایش داده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 43 | `test_routes.py` | `test_books_page_lists_saved_books_offline` | اطلاعات ذخیره‌شده بدون استخراج مجدد و بدون اینترنت نمایش داده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 44 | `test_routes.py` | `test_books_page_search_filter_sort` | پارامترهای آدرس (جست‌وجو، دسته‌بندی، مرتب‌سازی) در صفحه فهرست اعمال می‌شوند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 45 | `test_routes.py` | `test_books_page_no_results` | جست‌وجوی بی‌نتیجه، پیام «نتیجه‌ای پیدا نشد» می‌دهد (نه خطا). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 46 | `test_routes.py` | `test_bad_query_parameters_do_not_crash` | پارامترهای نامعتبر یا مخرب در آدرس باعث خطای ۵۰۰ نمی‌شوند. | 8 | همه 8 حالت اجرا و موفق شد | **Pass** |
| 47 | `test_routes.py` | `test_pagination_links` | با بیش از ۱۲ کتاب، صفحه‌بندی ظاهر می‌شود و صفحه دوم باقی‌مانده را نشان می‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 48 | `test_routes.py` | `test_book_detail_and_404` | صفحه جزئیات کتاب موجود باز می‌شود و برای شناسه ناموجود ۴۰۴ فارسی می‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 49 | `test_routes.py` | `test_html_in_titles_is_escaped` | عنوان حاوی <script> در صفحه Escape می‌شود (جلوگیری از XSS). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 50 | `test_routes.py` | `test_export_csv_respects_filters` | خروجی CSV فقط نتایج فیلترشده را دارد و به‌صورت فایل دانلودی ارسال می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 51 | `test_routes.py` | `test_scrape_api_rejects_bad_pages` | تعداد صفحه نامعتبر با کد ۴۰۰ و پیام فارسی رد می‌شود. | 5 | همه 5 حالت اجرا و موفق شد | **Pass** |
| 52 | `test_routes.py` | `test_scrape_api_requires_json` | درخواست غیر JSON (مثلاً فرم سایت دیگر) پذیرفته نمی‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 53 | `test_routes.py` | `test_scrape_api_starts_job_and_reports_status` | درخواست معتبر استخراج را شروع می‌کند (کد ۲۰۲) و وضعیت و آمار از API خوانده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 54 | `test_routes.py` | `test_scrape_api_conflict_while_running` | درخواست استخراج هنگام اجرای استخراج دیگر، کد ۴۰۹ می‌گیرد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 55 | `test_scrape_job.py` | `test_initial_state_is_idle` | وضعیت اولیه «آماده» (idle) است. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 56 | `test_scrape_job.py` | `test_successful_job_saves_books_and_reports_counts` | استخراج موفق: کتاب‌ها ذخیره می‌شوند و تعداد جدید/به‌روز در وضعیت ثبت می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 57 | `test_scrape_job.py` | `test_second_run_counts_updates` | اجرای دوباره همان کتاب‌ها، آن‌ها را «به‌روزرسانی» می‌شمارد، نه «جدید». | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 58 | `test_scrape_job.py` | `test_scraper_error_sets_error_state_and_keeps_old_data` | خطای اتصال: وضعیت «error» با پیام فارسی می‌شود و داده‌های قبلی دست‌نخورده می‌مانند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 59 | `test_scrape_job.py` | `test_unexpected_exception_does_not_crash_thread` | هر خطای پیش‌بینی‌نشده به پیام عمومی تبدیل می‌شود و Thread بی‌صدا نمی‌میرد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 60 | `test_scrape_job.py` | `test_database_error_gives_storage_message` | خطای SQLite هنگام ذخیره‌سازی پیام مخصوص «مشکل ذخیره‌سازی» می‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 61 | `test_scrape_job.py` | `test_cannot_start_two_jobs_at_once` | تا وقتی یک استخراج در حال اجراست، استخراج دوم شروع نمی‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 62 | `test_scrape_job.py` | `test_status_returns_a_copy` | تغییر دادن وضعیت برگردانده‌شده، وضعیت داخلی را خراب نمی‌کند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 63 | `test_scraper.py` | `test_connection_error_becomes_friendly_message` | قطع اینترنت (ConnectionError) به پیام فارسی قابل‌فهم تبدیل می‌شود، نه Crash. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 64 | `test_scraper.py` | `test_timeout_becomes_friendly_message` | Timeout درخواست به پیام «زمان انتظار تمام شد» تبدیل می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 65 | `test_scraper.py` | `test_other_request_errors_are_wrapped` | هر خطای دیگر Requests (مثل آدرس نامعتبر) هم به ScraperError تبدیل می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 66 | `test_scraper.py` | `test_http_error_status_codes` | کد وضعیت غیر ۲۰۰ (۴۰۴، ۵۰۰، ۵۰۳) به پیام خطای مناسب تبدیل می‌شود. | 3 | همه 3 حالت اجرا و موفق شد | **Pass** |
| 67 | `test_scraper.py` | `test_request_uses_timeout_and_user_agent` | درخواست همیشه با Timeout و User-Agent مشخص ارسال می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 68 | `test_scraper.py` | `test_response_decoded_as_utf8` | متن پاسخ با UTF-8 خوانده می‌شود تا £ به صورت Â£ خراب نشود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 69 | `test_scraper.py` | `test_follows_pagination_through_all_pages` | لینک next دنبال می‌شود و کتاب‌های هر ۳ صفحه (۳+۲+۱) جمع می‌شوند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 70 | `test_scraper.py` | `test_respects_max_pages` | تعداد صفحات از max_pages بیشتر نمی‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 71 | `test_scraper.py` | `test_duplicate_books_are_skipped` | کتابی که دوباره در صفحه بعدی بیاید (لینک یکسان) تکرار نمی‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 72 | `test_scraper.py` | `test_categories_come_from_detail_pages` | دسته‌بندی هر کتاب از صفحه جزئیاتش پر می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 73 | `test_scraper.py` | `test_detail_failure_only_leaves_category_empty` | خطا در صفحه جزئیات یک کتاب، فقط دسته‌بندی همان کتاب را خالی می‌گذارد و هشدار ثبت می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 74 | `test_scraper.py` | `test_detail_pages_skipped_when_disabled` | با fetch_details=False هیچ صفحه جزئیاتی درخواست نمی‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 75 | `test_scraper.py` | `test_first_page_failure_raises` | اگر صفحه اول دریافت نشود، ScraperError می‌آید (چیزی برای نمایش نیست). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 76 | `test_scraper.py` | `test_later_page_failure_keeps_earlier_books` | اگر صفحه ۲ خراب باشد، کتاب‌های صفحه ۱ حفظ می‌شوند و فقط هشدار ثبت می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 77 | `test_scraper.py` | `test_empty_first_page_means_structure_changed` | صفحه اول بدون هیچ کتابی یعنی ساختار سایت عوض شده؛ پیام مناسب داده می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 78 | `test_scraper.py` | `test_on_page_called_once_per_page` | تابع ذخیره‌سازی بعد از هر صفحه صدا زده می‌شود (ذخیره تدریجی). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 79 | `test_scraper.py` | `test_progress_reaches_one` | گزارش پیشرفت همیشه بین ۰ و ۱ است و در پایان به ۱ می‌رسد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 80 | `test_scraper.py` | `test_delay_between_requests` | بین درخواست‌ها مکث گذاشته می‌شود (رعایت اخلاق استخراج). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 81 | `test_scraper.py` | `test_max_pages_is_clamped` | مقدار نامعتبر max_pages (صفر یا منفی) به ۱ اصلاح می‌شود. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 82 | `test_search_filter.py` | `test_search_is_case_insensitive_and_partial` | جست‌وجو به حروف بزرگ/کوچک و فاصله‌های اضافه حساس نیست و بخشی از عنوان کافی است. | 5 | همه 5 حالت اجرا و موفق شد | **Pass** |
| 83 | `test_search_filter.py` | `test_search_multiple_words_any_order` | چند کلمه در هر ترتیبی پیدا می‌شوند، به شرط آنکه همه در عنوان باشند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 84 | `test_search_filter.py` | `test_search_empty_query_returns_everything` | جست‌وجوی خالی (یا None) همه کتاب‌ها را برمی‌گرداند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 85 | `test_search_filter.py` | `test_search_no_match` | وقتی چیزی پیدا نشود فهرست خالی برمی‌گردد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 86 | `test_search_filter.py` | `test_search_matches_title_only` | جست‌وجو فقط روی عنوان است، نه دسته‌بندی ('Poetry' عنوان هیچ کتابی نیست). | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 87 | `test_search_filter.py` | `test_search_does_not_modify_input` | توابع جست‌وجو فهرست ورودی را تغییر نمی‌دهند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 88 | `test_search_filter.py` | `test_filter_by_category` | فیلتر دسته‌بندی فقط کتاب‌های همان دسته را نگه می‌دارد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 89 | `test_search_filter.py` | `test_filter_unknown_category_returns_empty` | دسته‌بندی ناموجود نتیجه خالی می‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 90 | `test_search_filter.py` | `test_filter_by_min_rating` | فیلتر حداقل امتیاز، کتاب‌های با امتیاز برابر یا بیشتر را نگه می‌دارد. | 5 | همه 5 حالت اجرا و موفق شد | **Pass** |
| 91 | `test_search_filter.py` | `test_filter_category_and_rating_together` | فیلتر دسته‌بندی و امتیاز با هم (AND) اعمال می‌شوند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 92 | `test_search_filter.py` | `test_filter_without_conditions_returns_all` | بدون شرط فیلتر، همه کتاب‌ها برمی‌گردند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 93 | `test_search_filter.py` | `test_sort_price_ascending` | مرتب‌سازی قیمت از ارزان به گران. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 94 | `test_search_filter.py` | `test_sort_price_descending` | مرتب‌سازی قیمت از گران به ارزان. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 95 | `test_search_filter.py` | `test_sort_unknown_keeps_original_order` | مقدار مرتب‌سازی نامعتبر، ترتیب اصلی را حفظ می‌کند. | 4 | همه 4 حالت اجرا و موفق شد | **Pass** |
| 96 | `test_search_filter.py` | `test_sort_is_stable_and_does_not_modify_input` | کتاب‌های هم‌قیمت ترتیب قبلی را نگه می‌دارند و فهرست ورودی تغییر نمی‌کند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 97 | `test_search_filter.py` | `test_apply_query_combines_everything` | جست‌وجو + فیلتر + مرتب‌سازی با هم درست کار می‌کنند. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 98 | `test_search_filter.py` | `test_paginate_first_and_last_page` | صفحه‌بندی: صفحه اول کامل و آخرین صفحه باقی‌مانده را می‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |
| 99 | `test_search_filter.py` | `test_paginate_invalid_page_is_corrected` | شماره صفحه نامعتبر به نزدیک‌ترین صفحه معتبر اصلاح می‌شود (بدون خطا). | 6 | همه 6 حالت اجرا و موفق شد | **Pass** |
| 100 | `test_search_filter.py` | `test_paginate_empty_list` | فهرست خالی یک صفحه خالی (نه صفر صفحه) می‌دهد. | 1 | همه 1 حالت اجرا و موفق شد | **Pass** |

## ۵. سناریوهای E2E

| سناریو | هدف | نتیجه واقعی (ثبت‌شده هنگام اجرا) | زمان | وضعیت |
|---|---|---|---|---|
| `test_scenario_1_successful_scrape` | سناریوی ۱: کاربر استخراج را شروع می‌کند؛ کتاب‌ها دریافت، در SQLite ذخیره و در صفحه نمایش داده می‌شوند. | 40 کتاب ذخیره و نمایش داده شد؛ 2 صفحه فهرست و 40 صفحه جزئیات از سایت جعلی درخواست شد | 2.5 ثانیه | **Pass** |
| `test_scenario_2_search_filter_sort` | سناریوی ۲: جست‌وجوی نام، انتخاب دسته‌بندی و مرتب‌سازی قیمت؛ فقط نتایج منطبق نمایش داده می‌شوند. | 4 نتیجه منطبق از ۴۰ کتاب: It's Only the Himalayas (£16.66) \| The Black Maria (£13.33) \| The Dirty Little Secrets of Getting Your Dream Job (£12.22) \| A Light in the Attic (£10.00) | 1.2 ثانیه | **Pass** |
| `test_scenario_3_connection_error_is_handled` | سناریوی ۳: ارتباط با سایت هدف خطا می‌دهد؛ برنامه Crash نمی‌کند، پیام مناسب می‌دهد و داده قبلی در دسترس می‌ماند. | خطای اتصال و خطای ۵۰۳ هر دو با پیام فارسی نمایش داده شدند؛ ۴۰ کتاب قبلی دست‌نخورده ماند و برنامه Crash نکرد | 2.0 ثانیه | **Pass** |

عکس‌های گرفته‌شده در حین اجرای سناریوها: `docs/screenshots/e2e-*.png`
