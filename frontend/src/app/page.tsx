"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookMarked,
  BookOpen,
  Calendar,
  CheckCircle2,
  Clock,
  Filter,
  Library,
  RefreshCw,
  Search,
  Sparkles,
  User as UserIcon,
} from "lucide-react";
import { ApiError, getBooks, requestLoan } from "@/lib/api";
import type { BookRecord, BookSortField, SortOrder } from "@/types/library";
import { useAuth } from "@/components/providers/AuthProvider";
import { useToast } from "@/components/providers/ToastProvider";
import { Navbar } from "@/components/layout/Navbar";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";

const COVER_ACCENTS = [
  "from-blue-600 to-indigo-700",
  "from-sky-600 to-blue-700",
  "from-teal-600 to-emerald-700",
  "from-orange-500 to-amber-600",
  "from-slate-700 to-slate-900",
];

function getCoverAccent(bookId: string): string {
  let sum = 0;
  for (let i = 0; i < bookId.length; i += 1) {
    sum += bookId.charCodeAt(i);
  }
  return COVER_ACCENTS[sum % COVER_ACCENTS.length] ?? COVER_ACCENTS[0]!;
}

export default function ReaderPortalPage() {
  const { user } = useAuth();
  const toast = useToast();

  const [books, setBooks] = useState<BookRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const [searchText, setSearchText] = useState<string>("");
  const [selectedCategory, setSelectedCategory] = useState<string>("");
  const [onlyAvailable, setOnlyAvailable] = useState<boolean>(false);
  const [sortBy, setSortBy] = useState<BookSortField>("title");
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc");

  const [selectedBook, setSelectedBook] = useState<BookRecord | null>(null);
  const [borrowing, setBorrowing] = useState<boolean>(false);

  const loadBooks = useCallback(async () => {
    setLoading(true);
    setFetchError(null);
    try {
      const data = await getBooks({
        q: searchText.trim() || undefined,
        category: selectedCategory || undefined,
        only_available: onlyAvailable || undefined,
        sort_by: sortBy,
        order: sortOrder,
        deleted: false,
      });
      setBooks(data);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải danh mục sách từ máy chủ.";
      setFetchError(msg);
    } finally {
      setLoading(false);
    }
  }, [searchText, selectedCategory, onlyAvailable, sortBy, sortOrder]);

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

  const totalAvailableCopies = useMemo(
    () => books.reduce((acc, item) => acc + item.available, 0),
    [books]
  );

  const handleRequestBorrow = async (book: BookRecord) => {
    setBorrowing(true);
    try {
      await requestLoan({ book_id: book.book_id });
      toast.success(
        "Đã gửi yêu cầu đặt mượn",
        `Cuốn "${book.title}" đang chờ thủ thư phê duyệt.`
      );
      setSelectedBook(null);
      await loadBooks();
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể gửi yêu cầu đặt mượn lúc này.";
      toast.error("Đặt mượn không thành công", msg);
    } finally {
      setBorrowing(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#FFF8F7]">
      <Navbar />

      <main className="flex-1">
        {/* Editorial Hero Section */}
        <section className="relative overflow-hidden border-b border-[#DAC1BD] bg-gradient-to-br from-[#EFF6FF] via-white to-[#FFF7ED]">
          <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 sm:py-16 lg:px-8 lg:py-20">
            <div className="grid items-center gap-10 lg:grid-cols-12">
              <div className="lg:col-span-7">
                <div className="inline-flex items-center gap-2 rounded-full border border-[#DAC1BD] bg-white/90 px-3.5 py-1.5 text-xs font-bold text-[#5C1D13] shadow-2xs">
                  <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                  Thư viện số LibraFlow V2
                </div>

                <h1 className="mt-5 text-3xl font-extrabold tracking-tight text-[#2E1417] sm:text-4xl lg:text-5xl lg:leading-[1.15]">
                  Khám phá kho tri thức &{" "}
                  <span className="text-[#5C1D13]">đặt mượn sách</span> chỉ trong vài giây
                </h1>

                <p className="mt-4 max-w-2xl text-base leading-relaxed text-[#544340] sm:text-lg">
                  Tra cứu đầu sách theo thời gian thực, kiểm tra số bản khả dụng, gửi
                  yêu cầu đặt mượn trực tuyến và theo dõi hạn trả minh bạch.
                </p>

                {/* Primary Hero Search */}
                <div className="mt-7 flex flex-col gap-3 sm:flex-row">
                  <div className="relative flex-1">
                    <label htmlFor="hero-book-search" className="sr-only">
                      Tìm kiếm sách theo tên, tác giả, mã sách hoặc thể loại
                    </label>
                    <Search
                      className="pointer-events-none absolute top-1/2 left-4 h-5 w-5 -translate-y-1/2 text-[#544340]"
                      aria-hidden="true"
                    />
                    <input
                      id="hero-book-search"
                      type="search"
                      value={searchText}
                      onChange={(e) => setSearchText(e.target.value)}
                      placeholder="Tìm tên sách, tác giả, mã sách (vd: Python, B001)..."
                      className="min-h-[52px] w-full rounded-2xl border border-[#CBD5E1] bg-white pr-4 pl-12 text-sm text-[#2E1417] shadow-sm placeholder:text-slate-400 transition-colors focus:border-[#5C1D13] focus:outline-none"
                    />
                  </div>
                  <a
                    href="#catalog"
                    className="inline-flex min-h-[52px] cursor-pointer items-center justify-center gap-2 rounded-2xl bg-[#5C1D13] px-6 text-sm font-bold text-white shadow-sm shadow-orange-600/20 transition-colors hover:bg-[#793327]"
                  >
                    Khám phá kho sách
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </a>
                </div>
              </div>

              {/* Glassmorphic Feature Highlights */}
              <div className="grid gap-4 sm:grid-cols-2 lg:col-span-5">
                <div className="glass-hero-card rounded-2xl p-5">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-100 text-[#5C1D13]">
                    <Library className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <p className="mt-4 text-2xl font-extrabold text-[#2E1417]">
                    {books.length}
                  </p>
                  <p className="mt-0.5 text-sm font-semibold text-[#544340]">
                    Đầu sách đang hiển thị
                  </p>
                  <p className="mt-1 text-xs text-[#544340]">
                    {totalAvailableCopies} bản sách sẵn sàng cho mượn
                  </p>
                </div>

                <div className="glass-hero-card rounded-2xl p-5">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-100 text-[#5C1D13]">
                    <Clock className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <p className="mt-4 text-2xl font-extrabold text-[#2E1417]">14 ngày</p>
                  <p className="mt-0.5 text-sm font-semibold text-[#544340]">
                    Thời hạn mượn tiêu chuẩn
                  </p>
                  <p className="mt-1 text-xs text-[#544340]">
                    Hỗ trợ gia hạn trực tuyến thêm +7 ngày
                  </p>
                </div>

                <div className="glass-hero-card rounded-2xl p-5 sm:col-span-2">
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-emerald-100 text-emerald-700">
                        <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
                      </div>
                      <div>
                        <p className="text-sm font-bold text-[#2E1417]">
                          Quy trình mượn trả minh bạch
                        </p>
                        <p className="text-xs text-[#544340]">
                          Tối đa 3 phiếu đang mở / bạn đọc • Phí quá hạn 5.000đ / ngày
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Live Catalog Section */}
        <section id="catalog" className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
            <div>
              <h2 className="text-2xl font-extrabold tracking-tight text-[#2E1417]">
                Danh mục sách thư viện
              </h2>
              <p className="mt-1 text-sm text-[#544340]">
                Lọc theo thể loại, tình trạng còn bản hoặc sắp xếp theo nhu cầu của bạn.
              </p>
            </div>

            {/* Filters & Sort Controls */}
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="flex items-center gap-2">
                <label htmlFor="catalog-category" className="sr-only">
                  Lọc theo thể loại
                </label>
                <div className="relative">
                  <Filter
                    className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-[#544340]"
                    aria-hidden="true"
                  />
                  <select
                    id="catalog-category"
                    value={selectedCategory}
                    onChange={(e) => setSelectedCategory(e.target.value)}
                    className="min-h-[42px] cursor-pointer rounded-xl border border-[#CBD5E1] bg-white py-2 pr-8 pl-9 text-sm font-medium text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
                  >
                    <option value="">Tất cả thể loại</option>
                    {categories.map((cat) => (
                      <option key={cat} value={cat}>
                        {cat}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label htmlFor="catalog-sort" className="sr-only">
                  Sắp xếp danh sách
                </label>
                <select
                  id="catalog-sort"
                  value={`${sortBy}:${sortOrder}`}
                  onChange={(e) => {
                    const [field, ord] = e.target.value.split(":") as [
                      BookSortField,
                      SortOrder,
                    ];
                    setSortBy(field);
                    setSortOrder(ord);
                  }}
                  className="min-h-[42px] cursor-pointer rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2 text-sm font-medium text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
                >
                  <option value="title:asc">Tên sách (A → Z)</option>
                  <option value="title:desc">Tên sách (Z → A)</option>
                  <option value="year:desc">Năm xuất bản (Mới nhất)</option>
                  <option value="year:asc">Năm xuất bản (Cũ nhất)</option>
                  <option value="available:desc">Còn nhiều bản nhất</option>
                </select>
              </div>

              <label className="inline-flex min-h-[42px] cursor-pointer items-center gap-2 rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm font-semibold text-[#2E1417] select-none hover:bg-[#FFF0F0]">
                <input
                  type="checkbox"
                  checked={onlyAvailable}
                  onChange={(e) => setOnlyAvailable(e.target.checked)}
                  className="h-4 w-4 cursor-pointer rounded border-slate-300 text-[#5C1D13] focus:ring-[#5C1D13]"
                />
                Chỉ sách còn bản
              </label>
            </div>
          </div>

          {/* Catalog Content */}
          <div className="mt-7">
            {loading ? (
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                {Array.from({ length: 6 }).map((_, index) => (
                  <div
                    key={index}
                    className="h-64 animate-pulse rounded-2xl border border-[#DAC1BD] bg-white p-5"
                  >
                    <div className="h-6 w-24 rounded-full bg-slate-200" />
                    <div className="mt-4 h-6 w-3/4 rounded-lg bg-slate-200" />
                    <div className="mt-2 h-4 w-1/2 rounded-lg bg-[#FFE9E9]" />
                    <div className="mt-10 h-10 w-full rounded-xl bg-[#FFE9E9]" />
                  </div>
                ))}
              </div>
            ) : fetchError ? (
              <EmptyState
                icon={<RefreshCw className="h-6 w-6" />}
                title="Không thể tải kho sách"
                description={fetchError}
                action={
                  <Button variant="primary" onClick={() => void loadBooks()}>
                    Thử tải lại
                  </Button>
                }
              />
            ) : books.length === 0 ? (
              <EmptyState
                icon={<BookOpen className="h-6 w-6" />}
                title="Không tìm thấy đầu sách phù hợp"
                description="Thử thay đổi từ khóa tìm kiếm, chọn lại thể loại hoặc tắt bộ lọc chỉ sách còn bản."
                action={
                  <Button
                    variant="outline"
                    onClick={() => {
                      setSearchText("");
                      setSelectedCategory("");
                      setOnlyAvailable(false);
                    }}
                  >
                    Đặt lại bộ lọc
                  </Button>
                }
              />
            ) : (
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                {books.map((book) => {
                  const isAvailable = book.available > 0;
                  const ratio =
                    book.total > 0
                      ? Math.min(100, Math.round((book.available / book.total) * 100))
                      : 0;

                  return (
                    <article
                      key={book.book_id}
                      className="group flex flex-col justify-between rounded-2xl border border-[#DAC1BD] bg-white p-5 shadow-2xs transition-all duration-200 hover:-translate-y-0.5 hover:border-[#DAC1BD] hover:shadow-md"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-3">
                          <div
                            className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br text-white shadow-xs ${getCoverAccent(
                              book.book_id
                            )}`}
                            aria-hidden="true"
                          >
                            <BookMarked className="h-6 w-6" />
                          </div>
                          <Badge variant={isAvailable ? "success" : "danger"}>
                            {isAvailable
                              ? `Còn ${book.available}/${book.total} bản`
                              : "Tạm hết bản"}
                          </Badge>
                        </div>

                        <div className="mt-4">
                          <div className="flex items-center gap-2 text-xs font-semibold text-[#544340]">
                            <span className="rounded-md bg-[#FFF0F0] px-2 py-0.5 font-mono text-[#1E3A8A]">
                              {book.book_id}
                            </span>
                            <span>•</span>
                            <span className="truncate">{book.category}</span>
                          </div>
                          <h3 className="mt-2 line-clamp-2 text-lg font-bold text-[#2E1417] group-hover:text-[#5C1D13] transition-colors">
                            {book.title}
                          </h3>
                        </div>

                        <div className="mt-3 space-y-1.5 text-sm text-[#544340]">
                          <p className="flex items-center gap-2">
                            <UserIcon className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                            <span className="truncate">{book.author}</span>
                          </p>
                          <p className="flex items-center gap-2">
                            <Calendar className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
                            <span>Xuất bản năm {book.year}</span>
                          </p>
                        </div>
                      </div>

                      <div className="mt-5 pt-4 border-t border-slate-100">
                        <div className="mb-3 h-1.5 w-full overflow-hidden rounded-full bg-[#FFE9E9]">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${
                              isAvailable ? "bg-emerald-500" : "bg-red-400"
                            }`}
                            style={{ width: `${ratio}%` }}
                          />
                        </div>
                        <Button
                          variant={isAvailable ? "primary" : "outline"}
                          size="md"
                          className="w-full"
                          onClick={() => setSelectedBook(book)}
                        >
                          {isAvailable ? "Xem chi tiết & Đặt mượn" : "Xem chi tiết sách"}
                        </Button>
                      </div>
                    </article>
                  );
                })}
              </div>
            )}
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-[#DAC1BD] bg-white">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-4 py-6 text-xs text-[#544340] sm:flex-row sm:px-6 lg:px-8">
          <p className="font-semibold text-[#2E1417]">
            LibraFlow V2 — Hệ thống Quản lý Thư viện Hiện đại
          </p>
          <p>Hạn mượn 14 ngày • Gia hạn +7 ngày • Phí trễ hạn 5.000đ / ngày</p>
        </div>
      </footer>

      {/* Book Detail & Borrow Request Modal */}
      <Modal
        open={Boolean(selectedBook)}
        onClose={() => setSelectedBook(null)}
        title={selectedBook?.title ?? "Chi tiết sách"}
        description={
          selectedBook
            ? `Mã sách ${selectedBook.book_id} • ${selectedBook.category}`
            : undefined
        }
      >
        {selectedBook ? (
          <div className="space-y-5">
            <div className="grid grid-cols-2 gap-3 rounded-xl border border-[#DAC1BD] bg-[#FFF8F7] p-4 text-sm">
              <div>
                <p className="text-xs font-medium text-[#544340]">Tác giả</p>
                <p className="mt-0.5 font-bold text-[#2E1417]">{selectedBook.author}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#544340]">Năm xuất bản</p>
                <p className="mt-0.5 font-bold text-[#2E1417]">{selectedBook.year}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#544340]">Thể loại</p>
                <p className="mt-0.5 font-bold text-[#2E1417]">{selectedBook.category}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#544340]">Tình trạng kho</p>
                <p className="mt-0.5 font-bold text-[#2E1417]">
                  {selectedBook.available} / {selectedBook.total} bản khả dụng
                </p>
              </div>
            </div>

            <div className="rounded-xl border border-blue-100 bg-[#FFF0F0]/70 p-4 text-xs leading-relaxed text-[#1E3A8A]">
              <p className="font-bold">Lưu ý khi đặt mượn:</p>
              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                <li>Yêu cầu đặt mượn sẽ ở trạng thái Chờ duyệt cho đến khi Thủ thư xác nhận.</li>
                <li>Thời hạn mượn tiêu chuẩn là 14 ngày, tối đa 3 phiếu đang mở cùng lúc.</li>
                <li>Có thể gia hạn thêm 7 ngày (1 lần) trước khi quá hạn.</li>
              </ul>
            </div>

            <div className="flex flex-col-reverse gap-2.5 sm:flex-row sm:justify-end">
              <Button variant="outline" onClick={() => setSelectedBook(null)}>
                Đóng
              </Button>

              {!user ? (
                <Link href="/login">
                  <Button variant="primary" className="w-full sm:w-auto">
                    Đăng nhập để đặt mượn
                  </Button>
                </Link>
              ) : user.role === "librarian" ? (
                <Link href="/admin/loans">
                  <Button variant="primary" className="w-full sm:w-auto">
                    Tạo phiếu tại Cổng Thủ thư
                  </Button>
                </Link>
              ) : (
                <Button
                  variant="accent"
                  disabled={selectedBook.available <= 0}
                  loading={borrowing}
                  onClick={() => void handleRequestBorrow(selectedBook)}
                >
                  {selectedBook.available > 0
                    ? "Gửi yêu cầu đặt mượn"
                    : "Sách hiện tạm hết bản"}
                </Button>
              )}
            </div>
          </div>
        ) : null}
      </Modal>
    </div>
  );
}
