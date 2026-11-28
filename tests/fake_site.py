"""
fake_site.py — سایت جعلی محلی برای تست‌ها.

ساختار HTML را مثل books.toscrape.com می‌سازد (صفحه اول با پیشوند catalogue/،
صفحه‌های بعدی داخل /catalogue/، صفحه جزئیات با Breadcrumb برای دسته‌بندی)
تا تست‌ها به اینترنت وابسته نباشند. این «داده آزمایشی کنترل‌شده» است، نه داده‌ی برنامه.
"""
import threading
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

def _make_cover_png(width=120, height=180):
    """یک جلد ساده سبز (PNG) می‌سازد تا در عکس‌های تست دیده شود؛ بدون کتابخانه اضافه."""
    import struct
    import zlib

    rows = b""
    for y in range(height):
        edge = y < 6 or y >= height - 6
        row = b"\x00"  # فیلتر ردیف
        for x in range(width):
            spine = x < 14
            color = (18, 51, 44) if (edge or spine) else (38, 112, 95)
            row += bytes(color)
        rows += row

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


PNG_BYTES = _make_cover_png()

BASE_TITLES = [
    "A Light in the Attic", "Tipping the Velvet", "Soumission", "Sharp Objects",
    "Sapiens: A Brief History of Humankind", "The Requiem Red",
    "The Dirty Little Secrets of Getting Your Dream Job", "The Coming Woman",
    "The Boys in the Boat", "The Black Maria", "Starving Hearts", "Shakespeare's Sonnets",
    "Set Me Free", "Scott Pilgrim's Precious Little Life", "Rip it Up and Start Again",
    "Our Band Could Be Your Life", "Olio", "Libertarianism for Beginners",
    "It's Only the Himalayas", "Mesaerion: The Best Science Fiction Stories",
]
CATEGORIES = ["Poetry", "Fiction", "Mystery"]
RATING_WORDS = ["One", "Two", "Three", "Four", "Five"]


def make_books(total):
    """فهرست کتاب‌های آزمایشی با داده‌های قطعی (هر بار یکسان)."""
    books = []
    for i in range(total):
        title = BASE_TITLES[i] if i < len(BASE_TITLES) else f"Imaginary Volume {i + 1}"
        books.append({
            "slug": f"book-{i + 1}",
            "title": title,
            "price": round(10 + ((i * 37) % 4000) / 100, 2),
            "rating": i % 5 + 1,
            "category": CATEGORIES[i % len(CATEGORIES)],
            "in_stock": i % 10 != 9,
        })
    return books


def _pod(book, prefix, media_prefix):
    href = f"{prefix}{book['slug']}/index.html"
    stock = "In stock" if book["in_stock"] else "Out of stock"
    title = escape(book["title"], quote=True)
    return f"""<li><article class="product_pod">
<div class="image_container"><a href="{href}"><img src="{media_prefix}media/cover.png" alt="{title}" class="thumbnail"></a></div>
<p class="star-rating {RATING_WORDS[book['rating'] - 1]}"><i class="icon-star"></i></p>
<h3><a href="{href}" title="{title}">{title}</a></h3>
<div class="product_price"><p class="price_color">£{book['price']:.2f}</p>
<p class="instock availability"><i class="icon-ok"></i> {stock}</p></div>
</article></li>"""


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # بی‌صدا
        pass

    def _send(self, status, body, content_type="text/html"):
        # مثل سایت واقعی Encoding اعلام نمی‌شود (برنامه باید خودش UTF-8 را تشخیص بدهد)
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        site = self.server.site
        site.hits.append(self.path)
        path = self.path.split("?")[0]

        if site.fail_with:
            return self._send(site.fail_with, "error")
        if path.endswith("/media/cover.png"):
            return self._send(200, PNG_BYTES, "image/png")
        if path in ("/", "/index.html"):
            return self._send(200, site.listing_html(1))
        if path.startswith("/catalogue/page-") and path.endswith(".html"):
            number = path[len("/catalogue/page-"):-len(".html")]
            if number.isdigit() and 1 <= int(number) <= site.page_count:
                return self._send(200, site.listing_html(int(number)))
        if path.startswith("/catalogue/book-") and path.endswith("/index.html"):
            slug = path.split("/")[2]
            for book in site.books:
                if book["slug"] == slug:
                    return self._send(200, site.detail_html(book))
        self._send(404, "not found")


class FakeBookSite:
    def __init__(self, total_books=45, per_page=20):
        self.books = make_books(total_books)
        self.per_page = per_page
        self.page_count = max(1, -(-total_books // per_page))
        self.hits = []
        self.fail_with = None  # مثلاً 503 تا همه درخواست‌ها خطا بدهند
        self._server = None
        self.base_url = None

    # ----- ساخت HTML -----
    def listing_html(self, number):
        first = (number - 1) * self.per_page
        subset = self.books[first:first + self.per_page]
        prefix, media = ("catalogue/", "") if number == 1 else ("", "../")
        pods = "\n".join(_pod(b, prefix, media) for b in subset)
        nxt = ""
        if number < self.page_count:
            href = "catalogue/page-2.html" if number == 1 else f"page-{number + 1}.html"
            nxt = f'<li class="next"><a href="{href}">next</a></li>'
        return (f'<html><head><meta charset="utf-8"><title>Fake books</title></head><body>'
                f'<ol class="row">{pods}</ol><ul class="pager">{nxt}</ul></body></html>')

    def detail_html(self, book):
        return f"""<html><head><meta charset="utf-8"><title>{escape(book['title'])}</title></head><body>
<ul class="breadcrumb"><li><a href="../../index.html">Home</a></li>
<li><a href="../category/books_1/index.html">Books</a></li>
<li><a href="../category/books/{book['category'].lower()}_1/index.html">{book['category']}</a></li>
<li class="active">{escape(book['title'])}</li></ul>
<h1>{escape(book['title'])}</h1></body></html>"""

    # ----- کنترل سرور -----
    def start(self):
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.site = self
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        self.base_url = f"http://127.0.0.1:{self._server.server_address[1]}/"
        return self.base_url

    def stop(self):
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
