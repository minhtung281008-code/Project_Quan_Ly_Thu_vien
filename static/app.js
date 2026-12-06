const state = {
  user: null,
  activeTab: "books",
  loanFilter: "all",
  editingBookId: null,
  books: [],
};

const el = (id) => document.getElementById(id);

function formatVnd(amount) {
  return `${Number(amount || 0).toLocaleString("vi-VN")} đ`;
}

function showToast(message, isError = false) {
  const container = el("toast-container");
  const node = document.createElement("div");
  node.className = `toast${isError ? " error" : ""}`;
  node.textContent = message;
  container.appendChild(node);
  setTimeout(() => node.remove(), 3200);
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (response.status === 401 && !path.startsWith("/api/auth/login")) {
    setLoggedOut();
    throw new Error("Phiên đăng nhập đã hết hạn.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const msg =
      typeof data.detail === "string"
        ? data.detail
        : Array.isArray(data.detail)
          ? data.detail.map((d) => d.msg).join("; ")
          : "Đã xảy ra lỗi.";
    throw new Error(msg);
  }
  return data;
}

function setLoggedIn(user) {
  state.user = user;
  el("login-view").hidden = true;
  el("app-view").hidden = false;
  el("current-user").textContent = user.full_name || user.username;
  refreshAll();
}

function setLoggedOut() {
  state.user = null;
  el("app-view").hidden = true;
  el("login-view").hidden = false;
}

async function refreshAll() {
  await Promise.all([loadStats(), loadBooks(), loadLoans(), loadTrash()]);
}

async function loadStats() {
  const stats = await api("/api/stats");
  el("kpi-titles").textContent = stats.total_titles;
  el("kpi-copies").textContent = `${stats.available_copies} / ${stats.total_copies} bản khả dụng`;
  el("kpi-active-loans").textContent = stats.active_loans;
  el("kpi-overdue-loans").textContent = `${stats.overdue_loans} phiếu quá hạn`;
  el("kpi-collected-fines").textContent = formatVnd(stats.collected_fines);
  el("kpi-pending-fines").textContent = `Dự kiến: ${formatVnd(stats.pending_fines)}`;
  el("kpi-deleted").textContent = stats.deleted_titles;
}

async function loadBooks() {
  const q = encodeURIComponent(el("book-search").value.trim());
  const sortBy = encodeURIComponent(el("book-sort-by").value);
  const order = encodeURIComponent(el("book-sort-order").value);
  const books = await api(`/api/books?q=${q}&sort_by=${sortBy}&order=${order}&deleted=false`);
  state.books = books;
  const tbody = el("books-tbody");
  tbody.innerHTML = "";

  if (!books.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-cell">Không tìm thấy sách phù hợp.</td></tr>';
    return;
  }

  for (const b of books) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${escapeHtml(b.book_id)}</strong></td>
      <td>${escapeHtml(b.title)}</td>
      <td>${escapeHtml(b.author)}</td>
      <td>${escapeHtml(b.category)}</td>
      <td>${b.year}</td>
      <td>${b.available} / ${b.total}</td>
      <td class="actions-col">
        <div class="row-actions">
          <button type="button" class="btn btn-ghost btn-sm" data-edit-book="${escapeHtml(b.book_id)}">Sửa</button>
          <button type="button" class="btn btn-danger btn-sm" data-delete-book="${escapeHtml(b.book_id)}">Xóa</button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  }
}

async function loadTrash() {
  const books = await api("/api/books?deleted=true");
  const tbody = el("trash-tbody");
  tbody.innerHTML = "";

  if (!books.length) {
    tbody.innerHTML = '<tr><td colspan="7" class="empty-cell">Thùng rác đang trống.</td></tr>';
    return;
  }

  for (const b of books) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${escapeHtml(b.book_id)}</strong></td>
      <td>${escapeHtml(b.title)}</td>
      <td>${escapeHtml(b.author)}</td>
      <td>${escapeHtml(b.category)}</td>
      <td>${b.year}</td>
      <td>${b.total}</td>
      <td class="actions-col">
        <button type="button" class="btn btn-primary btn-sm" data-restore-book="${escapeHtml(b.book_id)}">Khôi phục</button>
      </td>
    `;
    tbody.appendChild(tr);
  }
}

async function loadLoans() {
  const loans = await api(`/api/loans?loan_status=${encodeURIComponent(state.loanFilter)}`);
  const tbody = el("loans-tbody");
  tbody.innerHTML = "";

  if (!loans.length) {
    tbody.innerHTML = '<tr><td colspan="8" class="empty-cell">Chưa có phiếu mượn nào trong mục này.</td></tr>';
    return;
  }

  const badgeMap = {
    active: '<span class="badge badge-active">Đang mượn</span>',
    overdue: '<span class="badge badge-overdue">Quá hạn</span>',
    returned: '<span class="badge badge-returned">Đã trả</span>',
  };

  for (const l of loans) {
    const tr = document.createElement("tr");
    const actionHtml =
      l.status === "returned"
        ? `Đã trả (${escapeHtml(l.return_date)})`
        : `<button type="button" class="btn btn-primary btn-sm" data-return-loan="${escapeHtml(l.loan_id)}">Trả sách</button>`;

    tr.innerHTML = `
      <td><strong>${escapeHtml(l.loan_id)}</strong></td>
      <td>${escapeHtml(l.book_id)} — ${escapeHtml(l.book_title)}</td>
      <td>${escapeHtml(l.reader_name)}</td>
      <td>${escapeHtml(l.borrow_date)}</td>
      <td>${escapeHtml(l.due_date)}</td>
      <td>${badgeMap[l.status] || ""}</td>
      <td>${formatVnd(l.estimated_fine)}</td>
      <td class="actions-col">${actionHtml}</td>
    `;
    tbody.appendChild(tr);
  }
}

function escapeHtml(text) {
  return String(text ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function switchTab(tab) {
  state.activeTab = tab;
  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.tab === tab);
  });
  el("tab-books").hidden = tab !== "books";
  el("tab-loans").hidden = tab !== "loans";
  el("tab-trash").hidden = tab !== "trash";
}

function openBookModal(book = null) {
  const errEl = el("book-form-error");
  errEl.hidden = true;
  state.editingBookId = book ? book.book_id : null;
  el("book-modal-title").textContent = book ? `Cập nhật sách ${book.book_id}` : "Thêm sách mới";
  el("book-id").value = book ? book.book_id : "";
  el("book-id").disabled = Boolean(book);
  el("book-title").value = book ? book.title : "";
  el("book-author").value = book ? book.author : "";
  el("book-category").value = book ? book.category : "";
  el("book-year").value = book ? book.year : 2024;
  el("book-total").value = book ? book.total : 1;
  el("book-modal").showModal();
}

async function openBorrowModal() {
  el("borrow-form-error").hidden = true;
  const activeBooks = await api("/api/books?deleted=false");
  const available = activeBooks.filter((b) => b.available > 0);
  const select = el("borrow-book-id");
  select.innerHTML = "";
  if (!available.length) {
    select.innerHTML = '<option value="">Không còn sách khả dụng</option>';
  } else {
    for (const b of available) {
      const opt = document.createElement("option");
      opt.value = b.book_id;
      opt.textContent = `${b.book_id} — ${b.title} (còn ${b.available})`;
      select.appendChild(opt);
    }
  }
  el("borrow-reader").value = "";
  el("borrow-date").value = new Date().toISOString().slice(0, 10);
  el("borrow-modal").showModal();
}

function wireEvents() {
  el("login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = el("login-error");
    errEl.hidden = true;
    try {
      const user = await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          username: el("login-username").value,
          password: el("login-password").value,
        }),
      });
      el("login-password").value = "";
      setLoggedIn(user);
      showToast("Đăng nhập thành công.");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    }
  });

  el("logout-btn").addEventListener("click", async () => {
    await api("/api/auth/logout", { method: "POST" });
    setLoggedOut();
    showToast("Đã đăng xuất.");
  });

  document.querySelectorAll(".nav-tab").forEach((btn) => {
    btn.addEventListener("click", () => switchTab(btn.dataset.tab));
  });

  document.querySelectorAll("[data-close-modal]").forEach((btn) => {
    btn.addEventListener("click", () => el(btn.dataset.closeModal).close());
  });

  el("open-add-book-btn").addEventListener("click", () => openBookModal(null));
  el("open-borrow-btn").addEventListener("click", () => openBorrowModal());

  el("book-search").addEventListener("input", () => loadBooks().catch(() => {}));
  el("book-sort-by").addEventListener("change", () => loadBooks().catch(() => {}));
  el("book-sort-order").addEventListener("change", () => loadBooks().catch(() => {}));

  el("book-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = el("book-form-error");
    errEl.hidden = true;
    const body = {
      title: el("book-title").value,
      author: el("book-author").value,
      category: el("book-category").value,
      year: Number(el("book-year").value),
      total: Number(el("book-total").value),
    };
    try {
      if (state.editingBookId) {
        await api(`/api/books/${encodeURIComponent(state.editingBookId)}`, {
          method: "PUT",
          body: JSON.stringify(body),
        });
        showToast("Đã cập nhật thông tin sách.");
      } else {
        await api("/api/books", {
          method: "POST",
          body: JSON.stringify({ book_id: el("book-id").value, ...body }),
        });
        showToast("Đã thêm sách mới.");
      }
      el("book-modal").close();
      await refreshAll();
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    }
  });

  el("borrow-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errEl = el("borrow-form-error");
    errEl.hidden = true;
    try {
      await api("/api/loans", {
        method: "POST",
        body: JSON.stringify({
          book_id: el("borrow-book-id").value,
          reader_name: el("borrow-reader").value,
          borrow_date: el("borrow-date").value || null,
        }),
      });
      el("borrow-modal").close();
      await refreshAll();
      showToast("Đã tạo phiếu mượn mới.");
    } catch (err) {
      errEl.textContent = err.message;
      errEl.hidden = false;
    }
  });

  el("books-tbody").addEventListener("click", async (e) => {
    const editBtn = e.target.closest("[data-edit-book]");
    if (editBtn) {
      const book = state.books.find((b) => b.book_id === editBtn.dataset.editBook);
      if (book) openBookModal(book);
      return;
    }
    const delBtn = e.target.closest("[data-delete-book]");
    if (delBtn) {
      try {
        await api(`/api/books/${encodeURIComponent(delBtn.dataset.deleteBook)}`, {
          method: "DELETE",
        });
        await refreshAll();
        showToast("Đã chuyển sách vào thùng rác.");
      } catch (err) {
        showToast(err.message, true);
      }
    }
  });

  el("trash-tbody").addEventListener("click", async (e) => {
    const restoreBtn = e.target.closest("[data-restore-book]");
    if (!restoreBtn) return;
    try {
      await api(`/api/books/${encodeURIComponent(restoreBtn.dataset.restoreBook)}/restore`, {
        method: "POST",
      });
      await refreshAll();
      showToast("Đã khôi phục sách.");
    } catch (err) {
      showToast(err.message, true);
    }
  });

  document.querySelectorAll("[data-loan-filter]").forEach((pill) => {
    pill.addEventListener("click", () => {
      state.loanFilter = pill.dataset.loanFilter;
      document.querySelectorAll("[data-loan-filter]").forEach((p) => {
        p.classList.toggle("active", p === pill);
      });
      loadLoans().catch((err) => showToast(err.message, true));
    });
  });

  el("loans-tbody").addEventListener("click", async (e) => {
    const retBtn = e.target.closest("[data-return-loan]");
    if (!retBtn) return;
    try {
      const updated = await api(
        `/api/loans/${encodeURIComponent(retBtn.dataset.returnLoan)}/return`,
        { method: "POST", body: JSON.stringify({}) }
      );
      await refreshAll();
      const fineNote = updated.fine > 0 ? ` Phí quá hạn: ${formatVnd(updated.fine)}.` : "";
      showToast(`Đã trả sách thành công.${fineNote}`);
    } catch (err) {
      showToast(err.message, true);
    }
  });
}

(async function bootstrap() {
  wireEvents();
  try {
    const user = await api("/api/auth/me");
    setLoggedIn(user);
  } catch {
    setLoggedOut();
  }
})();
