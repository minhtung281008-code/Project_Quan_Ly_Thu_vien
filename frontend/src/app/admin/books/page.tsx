"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import {
  BookMarked,
  Edit3,
  Filter,
  Plus,
  Search,
  Trash2,
} from "lucide-react";
import {
  ApiError,
  createBook,
  deleteBook,
  getBooks,
  updateBook,
} from "@/lib/api";
import type { BookRecord, BookSortField, SortOrder } from "@/types/library";
import { useToast } from "@/components/providers/ToastProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";

interface BookFormState {
  book_id: string;
  title: string;
  author: string;
  category: string;
  year: string;
  total: string;
}

const INITIAL_FORM: BookFormState = {
  book_id: "",
  title: "",
  author: "",
  category: "",
  year: String(new Date().getFullYear()),
  total: "1",
};

export default function AdminBooksPage() {
  const toast = useToast();

  const [books, setBooks] = useState<BookRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [searchText, setSearchText] = useState<string>("");
  const [categoryFilter, setCategoryFilter] = useState<string>("");
  const [onlyAvailable, setOnlyAvailable] = useState<boolean>(false);
  const [sortBy, setSortBy] = useState<BookSortField>("book_id");
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc");

  // Modal state
  const [formOpen, setFormOpen] = useState<boolean>(false);
  const [editingBook, setEditingBook] = useState<BookRecord | null>(null);
  const [form, setForm] = useState<BookFormState>(INITIAL_FORM);
  const [saving, setSaving] = useState<boolean>(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [deletingBook, setDeletingBook] = useState<BookRecord | null>(null);
  const [deleting, setDeleting] = useState<boolean>(false);

  const loadBooks = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getBooks({
        q: searchText.trim() || undefined,
        category: categoryFilter || undefined,
        only_available: onlyAvailable || undefined,
        sort_by: sortBy,
        order: sortOrder,
        deleted: false,
      });
      setBooks(data);
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể tải danh sách sách.";
      toast.error("Lỗi tải dữ liệu", msg);
    } finally {
      setLoading(false);
    }
  }, [searchText, categoryFilter, onlyAvailable, sortBy, sortOrder, toast]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadBooks();
    }, 220);
    return () => clearTimeout(timer);
  }, [loadBooks]);

  const categories = useMemo(() => {
    const set = new Set<string>();
    books.forEach((b) => {
      if (b.category) set.add(b.category);
    });
    return Array.from(set).sort((a, b) => a.localeCompare(b, "vi"));
  }, [books]);

  const openCreateModal = () => {
    setEditingBook(null);
    setForm(INITIAL_FORM);
    setFormError(null);
    setFormOpen(true);
  };

  const openEditModal = (book: BookRecord) => {
    setEditingBook(book);
    setForm({
      book_id: book.book_id,
      title: book.title,
      author: book.author,
      category: book.category,
      year: String(book.year),
      total: String(book.total),
    });
    setFormError(null);
    setFormOpen(true);
  };

  const handleSave = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);

    const yearNum = Number.parseInt(form.year, 10);
    const totalNum = Number.parseInt(form.total, 10);

    if (
      !form.book_id.trim() ||
      !form.title.trim() ||
      !form.author.trim() ||
      !form.category.trim()
    ) {
      setFormError("Vui lòng điền đầy đủ Mã sách, Tên sách, Tác giả và Thể loại.");
      return;
    }

    if (Number.isNaN(yearNum) || yearNum < 1000 || yearNum > 2100) {
      setFormError("Năm xuất bản không hợp lệ.");
      return;
    }

    if (Number.isNaN(totalNum) || totalNum < 1) {
      setFormError("Tổng số bản phải lớn hơn hoặc bằng 1.");
      return;
    }

    setSaving(true);
    try {
      if (editingBook) {
        await updateBook(editingBook.book_id, {
          title: form.title.trim(),
          author: form.author.trim(),
          category: form.category.trim(),
          year: yearNum,
          total: totalNum,
        });
        toast.success("Cập nhật sách thành công", `Đã lưu thay đổi cho ${editingBook.book_id}.`);
      } else {
        await createBook({
          book_id: form.book_id.trim().toUpperCase(),
          title: form.title.trim(),
          author: form.author.trim(),
          category: form.category.trim(),
          year: yearNum,
          total: totalNum,
        });
        toast.success("Thêm sách thành công", `Đã thêm đầu sách ${form.title.trim()}.`);
      }
      setFormOpen(false);
      await loadBooks();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể lưu thông tin sách.";
      setFormError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deletingBook) return;
    setDeleting(true);
    try {
      await deleteBook(deletingBook.book_id);
      toast.success(
        "Đã chuyển vào Thùng rác",
        `Đầu sách ${deletingBook.book_id} có thể được khôi phục lại bất cứ lúc nào.`
      );
      setDeletingBook(null);
      await loadBooks();
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể xóa mềm đầu sách này.";
      toast.error("Xóa mềm thất bại", msg);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#2E1417] sm:text-3xl">
            Quản lý Sách
          </h1>
          <p className="mt-1 text-sm text-[#544340]">
            Thêm mới, cập nhật tồn kho, tìm kiếm, sắp xếp và xóa mềm đầu sách.
          </p>
        </div>
        <Button
          variant="primary"
          size="md"
          onClick={openCreateModal}
          icon={<Plus className="h-4 w-4" />}
        >
          Thêm sách mới
        </Button>
      </div>

      {/* Filter Bar */}
      <div className="rounded-2xl border border-[#DAC1BD] bg-white p-4 shadow-2xs">
        <div className="grid gap-3 md:grid-cols-12">
          <div className="relative md:col-span-5">
            <label htmlFor="admin-books-search" className="sr-only">
              Tìm kiếm sách
            </label>
            <Search
              className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#544340]"
              aria-hidden="true"
            />
            <input
              id="admin-books-search"
              type="search"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder="Tìm theo mã sách, tên sách, tác giả..."
              className="min-h-[42px] w-full rounded-xl border border-[#CBD5E1] bg-white py-2 pr-4 pl-10 text-sm text-[#2E1417] placeholder:text-slate-400 focus:border-[#5C1D13] focus:outline-none"
            />
          </div>

          <div className="relative md:col-span-3">
            <label htmlFor="admin-books-category" className="sr-only">
              Lọc thể loại
            </label>
            <Filter
              className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-[#544340]"
              aria-hidden="true"
            />
            <select
              id="admin-books-category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="min-h-[42px] w-full cursor-pointer rounded-xl border border-[#CBD5E1] bg-white py-2 pr-8 pl-9 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
            >
              <option value="">Tất cả thể loại</option>
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label htmlFor="admin-books-sort" className="sr-only">
              Sắp xếp
            </label>
            <select
              id="admin-books-sort"
              value={`${sortBy}:${sortOrder}`}
              onChange={(e) => {
                const [field, ord] = e.target.value.split(":") as [
                  BookSortField,
                  SortOrder,
                ];
                setSortBy(field);
                setSortOrder(ord);
              }}
              className="min-h-[42px] w-full cursor-pointer rounded-xl border border-[#CBD5E1] bg-white px-3 py-2 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
            >
              <option value="book_id:asc">Mã (A → Z)</option>
              <option value="title:asc">Tên (A → Z)</option>
              <option value="year:desc">Năm (Mới nhất)</option>
              <option value="available:desc">Khả dụng (Cao)</option>
            </select>
          </div>

          <label className="flex min-h-[42px] cursor-pointer items-center justify-center gap-2 rounded-xl border border-[#CBD5E1] bg-[#FFF0F0] px-3 text-xs font-semibold text-[#2E1417] select-none md:col-span-2">
            <input
              type="checkbox"
              checked={onlyAvailable}
              onChange={(e) => setOnlyAvailable(e.target.checked)}
              className="h-4 w-4 cursor-pointer rounded border-slate-300 text-[#5C1D13]"
            />
            Còn bản
          </label>
        </div>
      </div>

      {/* Table */}
      {loading ? (
        <div className="h-64 animate-pulse rounded-2xl border border-[#DAC1BD] bg-white" />
      ) : books.length === 0 ? (
        <EmptyState
          icon={<BookMarked className="h-6 w-6" />}
          title="Chưa có đầu sách nào"
          description="Thử xóa bộ lọc hiện tại hoặc nhấn 'Thêm sách mới' để bổ sung kho sách."
          action={
            <Button variant="primary" onClick={openCreateModal}>
              Thêm sách mới
            </Button>
          }
        />
      ) : (
        <div className="overflow-hidden rounded-2xl border border-[#DAC1BD] bg-white shadow-2xs">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-[#DAC1BD] text-left text-sm">
              <thead className="bg-[#FFF8F7] text-xs font-bold uppercase tracking-wider text-[#544340]">
                <tr>
                  <th className="px-4 py-3.5">Mã sách</th>
                  <th className="px-4 py-3.5">Tên sách & Tác giả</th>
                  <th className="px-4 py-3.5">Thể loại</th>
                  <th className="px-4 py-3.5">Năm XB</th>
                  <th className="px-4 py-3.5">Khả dụng</th>
                  <th className="px-4 py-3.5 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DAC1BD] bg-white">
                {books.map((book) => (
                  <tr
                    key={book.book_id}
                    className="transition-colors hover:bg-[#FFF0F0]/80"
                  >
                    <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs font-bold text-[#5C1D13]">
                      {book.book_id}
                    </td>
                    <td className="px-4 py-3.5">
                      <p className="font-bold text-[#2E1417]">{book.title}</p>
                      <p className="text-xs text-[#544340]">{book.author}</p>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-[#544340]">
                      {book.category}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-[#544340]">
                      {book.year}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5">
                      <Badge variant={book.available > 0 ? "success" : "danger"}>
                        {book.available} / {book.total} bản
                      </Badge>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => openEditModal(book)}
                          icon={<Edit3 className="h-3.5 w-3.5" />}
                        >
                          Sửa
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setDeletingBook(book)}
                          className="text-[#BA1A1A] hover:bg-red-50 hover:text-[#B91C1C]"
                          icon={<Trash2 className="h-3.5 w-3.5" />}
                        >
                          Xóa
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add / Edit Book Modal */}
      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={editingBook ? `Chỉnh sửa sách ${editingBook.book_id}` : "Thêm đầu sách mới"}
        description="Điền đầy đủ thông tin biên mục cho kho sách thư viện."
      >
        <form onSubmit={handleSave} className="space-y-4">
          {formError ? (
            <div
              role="alert"
              className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-800"
            >
              {formError}
            </div>
          ) : null}

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="book-id" className="block text-sm font-semibold text-[#2E1417]">
                Mã sách
              </label>
              <input
                id="book-id"
                type="text"
                required
                disabled={Boolean(editingBook)}
                value={form.book_id}
                onChange={(e) => setForm((prev) => ({ ...prev, book_id: e.target.value }))}
                placeholder="VD: B005"
                className="mt-1.5 min-h-[42px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] disabled:bg-[#FFE9E9] disabled:text-slate-500 focus:border-[#5C1D13] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="book-category" className="block text-sm font-semibold text-[#2E1417]">
                Thể loại
              </label>
              <input
                id="book-category"
                type="text"
                required
                value={form.category}
                onChange={(e) => setForm((prev) => ({ ...prev, category: e.target.value }))}
                placeholder="VD: Công nghệ thông tin"
                className="mt-1.5 min-h-[42px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label htmlFor="book-title" className="block text-sm font-semibold text-[#2E1417]">
              Tên sách
            </label>
            <input
              id="book-title"
              type="text"
              required
              value={form.title}
              onChange={(e) => setForm((prev) => ({ ...prev, title: e.target.value }))}
              placeholder="Nhập tên đầu sách"
              className="mt-1.5 min-h-[42px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="book-author" className="block text-sm font-semibold text-[#2E1417]">
              Tác giả
            </label>
            <input
              id="book-author"
              type="text"
              required
              value={form.author}
              onChange={(e) => setForm((prev) => ({ ...prev, author: e.target.value }))}
              placeholder="Nhập tên tác giả"
              className="mt-1.5 min-h-[42px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="book-year" className="block text-sm font-semibold text-[#2E1417]">
                Năm xuất bản
              </label>
              <input
                id="book-year"
                type="number"
                min={1000}
                max={2100}
                required
                value={form.year}
                onChange={(e) => setForm((prev) => ({ ...prev, year: e.target.value }))}
                className="mt-1.5 min-h-[42px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
              />
            </div>
            <div>
              <label htmlFor="book-total" className="block text-sm font-semibold text-[#2E1417]">
                Tổng số bản
              </label>
              <input
                id="book-total"
                type="number"
                min={1}
                required
                value={form.total}
                onChange={(e) => setForm((prev) => ({ ...prev, total: e.target.value }))}
                className="mt-1.5 min-h-[42px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
              />
            </div>
          </div>

          <div className="flex justify-end gap-2.5 pt-3">
            <Button variant="outline" onClick={() => setFormOpen(false)}>
              Hủy
            </Button>
            <Button type="submit" variant="primary" loading={saving}>
              {editingBook ? "Lưu thay đổi" : "Thêm sách"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Soft Delete Confirmation Modal */}
      <Modal
        open={Boolean(deletingBook)}
        onClose={() => setDeletingBook(null)}
        title="Xác nhận xóa mềm đầu sách"
        description="Sách sẽ được chuyển vào Thùng rác và có thể khôi phục sau. Hệ thống sẽ chặn xóa nếu sách đang có phiếu mượn chưa trả."
      >
        {deletingBook ? (
          <div className="space-y-4">
            <div className="rounded-xl border border-[#DAC1BD] bg-[#FFF8F7] p-4 text-sm">
              <p className="font-bold text-[#2E1417]">{deletingBook.title}</p>
              <p className="mt-1 text-xs text-[#544340]">
                Mã sách: {deletingBook.book_id} • Tác giả: {deletingBook.author}
              </p>
            </div>
            <div className="flex justify-end gap-2.5">
              <Button variant="outline" onClick={() => setDeletingBook(null)}>
                Hủy
              </Button>
              <Button
                variant="destructive"
                loading={deleting}
                onClick={() => void handleConfirmDelete()}
              >
                Chuyển vào Thùng rác
              </Button>
            </div>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
