"""تست‌های واحد ماژول search_filter: جست‌وجو، فیلتر، مرتب‌سازی و صفحه‌بندی."""
import copy

import pytest

from app.search_filter import apply_query, filter_books, paginate, search_books, sort_books


def titles(books):
    return [b["title"] for b in books]


# ---------- ۷. جست‌وجو ----------
@pytest.mark.parametrize("query", ["attic", "ATTIC", "Attic", "  attic  ", "light"])
def test_search_is_case_insensitive_and_partial(sample_books, query):
    """جست‌وجو به حروف بزرگ/کوچک و فاصله‌های اضافه حساس نیست و بخشی از عنوان کافی است."""
    assert titles(search_books(sample_books, query)) == ["A Light in the Attic"]


def test_search_multiple_words_any_order(sample_books):
    """چند کلمه در هر ترتیبی پیدا می‌شوند، به شرط آنکه همه در عنوان باشند."""
    assert titles(search_books(sample_books, "attic light")) == ["A Light in the Attic"]
    assert search_books(sample_books, "attic sharp") == []


def test_search_empty_query_returns_everything(sample_books):
    """جست‌وجوی خالی (یا None) همه کتاب‌ها را برمی‌گرداند."""
    assert len(search_books(sample_books, "")) == 5
    assert len(search_books(sample_books, None)) == 5
    assert len(search_books(sample_books, "   ")) == 5


def test_search_no_match(sample_books):
    """وقتی چیزی پیدا نشود فهرست خالی برمی‌گردد."""
    assert search_books(sample_books, "zzzz") == []


def test_search_matches_title_only(sample_books):
    """جست‌وجو فقط روی عنوان است، نه دسته‌بندی ('Poetry' عنوان هیچ کتابی نیست)."""
    assert search_books(sample_books, "poetry") == []


def test_search_does_not_modify_input(sample_books):
    """توابع جست‌وجو فهرست ورودی را تغییر نمی‌دهند."""
    before = copy.deepcopy(sample_books)
    search_books(sample_books, "sharp")
    assert sample_books == before


# ---------- ۸. فیلتر ----------
def test_filter_by_category(sample_books):
    """فیلتر دسته‌بندی فقط کتاب‌های همان دسته را نگه می‌دارد."""
    assert titles(filter_books(sample_books, category="Mystery")) == ["Sharp Objects", "The Requiem Red"]


def test_filter_unknown_category_returns_empty(sample_books):
    """دسته‌بندی ناموجود نتیجه خالی می‌دهد."""
    assert filter_books(sample_books, category="Nope") == []


@pytest.mark.parametrize("minimum, expected", [
    (0, 5), (1, 5), (3, 3), (4, 2), (5, 1),
])
def test_filter_by_min_rating(sample_books, minimum, expected):
    """فیلتر حداقل امتیاز، کتاب‌های با امتیاز برابر یا بیشتر را نگه می‌دارد."""
    assert len(filter_books(sample_books, min_rating=minimum)) == expected


def test_filter_category_and_rating_together(sample_books):
    """فیلتر دسته‌بندی و امتیاز با هم (AND) اعمال می‌شوند."""
    assert titles(filter_books(sample_books, category="Mystery", min_rating=4)) == ["Sharp Objects"]


def test_filter_without_conditions_returns_all(sample_books):
    """بدون شرط فیلتر، همه کتاب‌ها برمی‌گردند."""
    assert len(filter_books(sample_books)) == 5
    assert len(filter_books(sample_books, category="", min_rating=0)) == 5


# ---------- مرتب‌سازی ----------
def test_sort_price_ascending(sample_books):
    """مرتب‌سازی قیمت از ارزان به گران."""
    assert [b["price"] for b in sort_books(sample_books, "price_asc")] == [22.65, 47.82, 50.10, 51.77, 54.23]


def test_sort_price_descending(sample_books):
    """مرتب‌سازی قیمت از گران به ارزان."""
    assert [b["price"] for b in sort_books(sample_books, "price_desc")] == [54.23, 51.77, 50.10, 47.82, 22.65]


@pytest.mark.parametrize("value", ["", None, "title", "random"])
def test_sort_unknown_keeps_original_order(sample_books, value):
    """مقدار مرتب‌سازی نامعتبر، ترتیب اصلی را حفظ می‌کند."""
    assert titles(sort_books(sample_books, value)) == titles(sample_books)


def test_sort_is_stable_and_does_not_modify_input(sample_books):
    """کتاب‌های هم‌قیمت ترتیب قبلی را نگه می‌دارند و فهرست ورودی تغییر نمی‌کند."""
    books = [{"title": "b", "price": 5.0}, {"title": "a", "price": 5.0}, {"title": "c", "price": 1.0}]
    assert titles(sort_books(books, "price_asc")) == ["c", "b", "a"]
    assert titles(books) == ["b", "a", "c"]


def test_apply_query_combines_everything(sample_books):
    """جست‌وجو + فیلتر + مرتب‌سازی با هم درست کار می‌کنند."""
    result = apply_query(sample_books, q="e", category="Mystery", min_rating=1, sort="price_desc")
    assert titles(result) == ["Sharp Objects", "The Requiem Red"]
    assert apply_query(sample_books, q="s", category="Fiction", sort="price_asc")[0]["title"] == "Soumission"


# ---------- صفحه‌بندی ----------
def test_paginate_first_and_last_page():
    """صفحه‌بندی: صفحه اول کامل و آخرین صفحه باقی‌مانده را می‌دهد."""
    first = paginate(list(range(25)), 1, 12)
    last = paginate(list(range(25)), 3, 12)
    assert (len(first["items"]), first["pages"], first["total"]) == (12, 3, 25)
    assert last["items"] == [24]


@pytest.mark.parametrize("page, expected", [(0, 1), (-5, 1), (999, 3), ("abc", 1), (None, 1), ("2", 2)])
def test_paginate_invalid_page_is_corrected(page, expected):
    """شماره صفحه نامعتبر به نزدیک‌ترین صفحه معتبر اصلاح می‌شود (بدون خطا)."""
    assert paginate(list(range(25)), page, 12)["page"] == expected


def test_paginate_empty_list():
    """فهرست خالی یک صفحه خالی (نه صفر صفحه) می‌دهد."""
    assert paginate([], 1, 12) == {"items": [], "page": 1, "pages": 1, "total": 0}
