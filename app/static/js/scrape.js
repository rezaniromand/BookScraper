/*
  scrape.js — دکمه «شروع استخراج» و پنل وضعیت.
  ۱) فرم را با fetch به سرور می‌فرستد؛ ۲) تا پایان کار هر ۰٫۷ ثانیه وضعیت را می‌پرسد؛
  ۳) پنل را با پیام فارسی به‌روز می‌کند.
  متن‌ها با textContent نوشته می‌شوند، نه innerHTML، تا هیچ متنی از سایت هدف به‌عنوان HTML اجرا نشود.
*/
(function () {
  "use strict";

  var form = document.getElementById("scrape-form");
  if (!form) return;

  var el = {
    select: document.getElementById("pages"),
    button: document.getElementById("scrape-button"),
    badge: document.getElementById("scrape-badge"),
    progress: document.getElementById("scrape-progress"),
    message: document.getElementById("scrape-message"),
    success: document.getElementById("scrape-success"),
    warnings: document.getElementById("scrape-warnings"),
    error: document.getElementById("scrape-error"),
  };
  var urls = {
    start: form.dataset.startUrl,
    status: form.dataset.statusUrl,
    books: form.dataset.booksUrl,
  };
  var BADGES = { idle: "آماده", running: "در حال استخراج", success: "انجام شد", error: "ناموفق" };
  var POLL_MS = 700;
  var timer = null;

  function show(node, visible) { node.hidden = !visible; }

  function showError(text) {
    el.error.textContent = text;
    show(el.error, true);
  }

  function updateStats(stats) {
    if (!stats) return;
    document.getElementById("stat-total").textContent = stats.total;
    document.getElementById("stat-categories").textContent = stats.categories;
    document.getElementById("stat-avg").textContent =
      stats.avg_price === null ? "—" : "£" + stats.avg_price.toFixed(2);
    document.getElementById("stat-last").textContent = stats.last_scraped || "—";
  }

  function booksLink() {
    var a = document.createElement("a");
    a.href = urls.books;
    a.textContent = "مشاهده کتاب‌ها";
    a.setAttribute("data-testid", "view-books-link");
    return a;
  }

  function render(status) {
    var state = status.state;
    el.badge.textContent = BADGES[state] || "";
    el.badge.className = "badge" + (state === "idle" ? "" : " badge--" + state);
    el.button.disabled = state === "running";

    var percent = Math.round((status.progress || 0) * 100);
    show(el.progress, state === "running");
    el.progress.firstElementChild.style.width = percent + "%";
    el.progress.setAttribute("aria-valuenow", percent);
    el.message.textContent = state === "running" ? status.message : "";

    show(el.success, false);
    show(el.warnings, false);
    show(el.error, false);

    if (state === "success") {
      var total = status.new_count + status.updated_count;
      el.success.textContent =
        total + " کتاب ذخیره شد (" + status.new_count + " جدید، " + status.updated_count + " به‌روزرسانی). ";
      el.success.appendChild(booksLink());
      show(el.success, true);

      if (status.warnings.length) {
        el.warnings.textContent = status.warnings.length + " هشدار:";
        var list = document.createElement("ul");
        status.warnings.slice(0, 5).forEach(function (text) {
          var li = document.createElement("li");
          li.textContent = text;
          list.appendChild(li);
        });
        el.warnings.appendChild(list);
        show(el.warnings, true);
      }
    } else if (state === "error") {
      el.error.textContent = status.error + " ";
      if (status.stats && status.stats.total > 0) {
        el.error.appendChild(document.createTextNode("کتاب‌های ذخیره‌شده قبلی همچنان در دسترس هستند. "));
        el.error.appendChild(booksLink());
      }
      show(el.error, true);
    }
    updateStats(status.stats);
  }

  function poll() {
    clearTimeout(timer);
    fetch(urls.status)
      .then(function (response) { return response.json(); })
      .then(function (status) {
        render(status);
        if (status.state === "running") timer = setTimeout(poll, POLL_MS);
      })
      .catch(function () {
        el.button.disabled = false;
        showError("ارتباط با برنامه برقرار نشد. مطمئن شوید برنامه هنوز در حال اجراست.");
      });
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    el.button.disabled = true;
    show(el.error, false);
    fetch(urls.start, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pages: Number(el.select.value) }),
    })
      .then(function (response) {
        return response.json().then(function (data) { return { status: response.status, data: data }; });
      })
      .then(function (result) {
        if (result.status === 202) { poll(); return; }          // شروع شد
        showError(result.data.error || "شروع استخراج ممکن نشد.");
        if (result.status === 409) poll();                      // استخراج دیگری در حال اجراست: پیگیری‌اش کن
        else el.button.disabled = false;
      })
      .catch(function () {
        el.button.disabled = false;
        showError("ارتباط با برنامه برقرار نشد. مطمئن شوید برنامه هنوز در حال اجراست.");
      });
  });

  poll(); // هنگام باز شدن صفحه، آخرین وضعیت را نشان بده
})();
