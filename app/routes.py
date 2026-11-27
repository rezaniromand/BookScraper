"""routes.py — مسیرهای وب‌اپلیکیشن و ارتباط بین ماژول‌ها."""
from flask import Blueprint, Response, abort, current_app, jsonify, render_template, request

from app.exporter import csv_bytes
from app.scraper import MAX_PAGES_LIMIT
from app.search_filter import SORT_CHOICES, apply_query, paginate

bp = Blueprint("main", __name__)

# گزینه‌های تعداد صفحه در فرم استخراج: (تعداد صفحه، برچسب)
PAGE_CHOICES = [
    (1, "۱ صفحه (۲۰ کتاب)"),
    (2, "۲ صفحه (۴۰ کتاب)"),
    (3, "۳ صفحه (۶۰ کتاب)"),
    (5, "۵ صفحه (۱۰۰ کتاب)"),
    (50, "همه صفحات (۱۰۰۰ کتاب، چند دقیقه طول می‌کشد)"),
]


def _db():
    return current_app.extensions["book_db"]


def _job():
    return current_app.extensions["scrape_job"]


def _read_filters():
    """پارامترهای جست‌وجو و فیلتر را از آدرس می‌خواند و پاک‌سازی می‌کند."""
    try:
        rating = int(request.args.get("rating", 0))
    except ValueError:
        rating = 0
    sort = request.args.get("sort", "")
    return {
        "q": request.args.get("q", "").strip()[:100],
        "category": request.args.get("category", "").strip(),
        "rating": min(max(rating, 0), 5),
        "sort": sort if sort in SORT_CHOICES else "",
    }


def _filtered_books(filters):
    return apply_query(
        _db().get_all_books(), filters["q"], filters["category"], filters["rating"], filters["sort"]
    )


@bp.route("/")
def index():
    return render_template("index.html", stats=_db().get_stats(), page_choices=PAGE_CHOICES)


@bp.route("/books")
def books():
    filters = _read_filters()
    page = paginate(_filtered_books(filters), request.args.get("page", 1), current_app.config["BOOKS_PER_PAGE"])
    return render_template(
        "books.html",
        page=page,
        filters=filters,
        categories=_db().get_categories(),
        sort_choices=SORT_CHOICES,
        total_saved=_db().get_stats()["total"],
    )


@bp.route("/books/<int:book_id>")
def book_detail(book_id):
    book = _db().get_book(book_id)
    if book is None:
        abort(404)
    return render_template("book_detail.html", book=book)


@bp.route("/export.csv")
def export_csv():
    """CSV از همان نتایجی که با فیلترهای فعلی در فهرست دیده می‌شود."""
    data = csv_bytes(_filtered_books(_read_filters()))
    return Response(
        data,
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=books.csv"},
    )


@bp.post("/api/scrape")
def start_scrape():
    # فقط JSON پذیرفته می‌شود؛ فرم‌های سایت‌های دیگر نمی‌توانند استخراج را راه بیندازند
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="درخواست نامعتبر است."), 400
    try:
        pages = int(data.get("pages", 1))
    except (TypeError, ValueError):
        return jsonify(error="تعداد صفحات باید عدد باشد."), 400
    if not 1 <= pages <= MAX_PAGES_LIMIT:
        return jsonify(error=f"تعداد صفحات باید بین ۱ و {MAX_PAGES_LIMIT} باشد."), 400

    options = {
        "base_url": current_app.config["SCRAPE_BASE_URL"],
        "max_pages": pages,
        "delay": current_app.config["SCRAPE_DELAY"],
        "timeout": current_app.config["SCRAPE_TIMEOUT"],
        "fetch_details": current_app.config["SCRAPE_FETCH_DETAILS"],
    }
    if not _job().start(_db(), options):
        return jsonify(error="یک استخراج در حال اجراست. تا پایان آن صبر کنید."), 409
    return jsonify(started=True), 202


@bp.get("/api/scrape/status")
def scrape_status():
    status = _job().status()
    status["stats"] = _db().get_stats()
    return jsonify(status)
