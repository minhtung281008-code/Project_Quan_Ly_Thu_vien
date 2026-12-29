"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BookMarked,
  BookOpen,
  Calendar,
  Clock,
  Compass,
  Filter,
  Library,
  MapPin,
  RefreshCw,
  Search,
  User as UserIcon,
} from "lucide-react";
import { ApiError, getBooks, requestLoan } from "@/lib/api";
import { getShelfLocation } from "@/lib/shelfMap";
import type { BookRecord, BookSortField, SortOrder } from "@/types/library";
import { useAuth } from "@/components/providers/AuthProvider";
import { useToast } from "@/components/providers/ToastProvider";
import { Navbar } from "@/components/layout/Navbar";
import { Library3DModal } from "@/components/library/Library3DModal";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";

const COVER_ACCENTS = [
  "bg-[#6E2419]",
  "bg-[#234B6E]",
  "bg-[#1B5E4A]",
  "bg-[#5B4228]",
  "bg-[#3B3749]",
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
  const [allCategories, setAllCategories] = useState<string[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [fetchError, setFetchError] = useState<string | null>(null);

  const [searchText, setSearchText] = useState<string>("");
  const [selectedCategory, setSelectedCategory] = useState<string>("");
  const [onlyAvailable, setOnlyAvailable] = useState<boolean>(false);
  const [sortBy, setSortBy] = useState<BookSortField>("title");
  const [sortOrder, setSortOrder] = useState<SortOrder>("asc");

  const [selectedBook, setSelectedBook] = useState<BookRecord | null>(null);
  const [borrowing, setBorrowing] = useState<boolean>(false);
  const [simulatorOpen, setSimulatorOpen] = useState<boolean>(false);
  const [simulatorBook, setSimulatorBook] = useState<BookRecord | null>(null);

  const openSimulator = (book: BookRecord | null = null) => {
    setSimulatorBook(book);
    setSimulatorOpen(true);
  };

  const requestSeqRef = useRef<number>(0);

  const loadBooks = useCallback(async () => {
    const seq = ++requestSeqRef.current;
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
      if (seq !== requestSeqRef.current) return;
      setBooks(data);
      setAllCategories((prev) => {
        const merged = new Set(prev);
        let changed = false;
        for (const item of data) {
          if (item.category && !merged.has(item.category)) {
            merged.add(item.category);
            changed = true;
          }
        }
        return changed
          ? Array.from(merged).sort((a, b) => a.localeCompare(b, "vi"))
          : prev;
      });
    } catch (err) {
      if (seq !== requestSeqRef.current) return;
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải danh mục sách từ máy chủ.";
      setFetchError(msg);
    } finally {
      if (seq === requestSeqRef.current) {
        setLoading(false);
      }
    }
  }, [searchText, selectedCategory, onlyAvailable, sortBy, sortOrder]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadBooks();
    }, 220);
    return () => clearTimeout(timer);
  }, [loadBooks]);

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
    <div className="flex min-h-screen flex-col bg-[#FAF8F5]">
      <Navbar />

      <main className="flex-1">
        {/* Editorial Hero Section */}
        <section className="border-b border-[#E2D9CE] bg-[#F3EFE9]">
          <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 sm:py-16 lg:px-8 lg:py-20">
            <div className="grid items-center gap-10 lg:grid-cols-12">
              <div className="min-w-0 lg:col-span-7">
                <div className="inline-flex items-center gap-2 rounded-full border border-[#E2D9CE] bg-white px-3.5 py-1.5 text-xs font-semibold text-[#6E2419]">
                  <Library className="h-3.5 w-3.5" aria-hidden="true" />
                  Thư viện số LibraFlow
                </div>

                <h1 className="mt-5 font-headline text-3xl font-bold tracking-tight text-[#1E1916] sm:text-4xl lg:text-5xl lg:leading-[1.15]">
                  Khám phá kho tri thức và đặt mượn sách trực tuyến
                </h1>

                <p className="mt-4 max-w-2xl text-base leading-relaxed text-[#5C534C] sm:text-lg">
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
                      className="pointer-events-none absolute top-1/2 left-4 h-5 w-5 -translate-y-1/2 text-[#7A6F66]"
                      aria-hidden="true"
                    />
                    <input
                      id="hero-book-search"
                      type="search"
                      value={searchText}
                      onChange={(e) => setSearchText(e.target.value)}
                      placeholder="Tìm tên môn, mã môn (vd: PFP191, Python, Học máy)..."
                      className="min-h-[48px] w-full rounded-md border border-[#E2D9CE] bg-white pr-4 pl-12 text-sm text-[#1E1916] placeholder:text-[#7A6F66] transition-colors focus:border-[#6E2419] focus:outline-none"
                    />
                  </div>
                  <a
                    href="#catalog"
                    className="inline-flex min-h-[48px] cursor-pointer items-center justify-center gap-2 rounded-md bg-[#6E2419] px-6 text-sm font-semibold text-white transition-colors hover:bg-[#541A11]"
                  >
                    Khám phá kho sách
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </a>
                </div>
              </div>

              {/* Archival Summary Cards */}
              <div className="grid gap-4 sm:grid-cols-2 lg:col-span-5">
                <div className="glass-hero-card rounded-lg p-5">
                  <div className="flex h-10 w-10 items-center justify-center rounded-md bg-[#F3EFE9] text-[#6E2419]">
                    <Library className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <p className="mt-4 font-headline text-3xl font-bold tabular-nums text-[#1E1916]">
                    {books.length}
                  </p>
                  <p className="mt-0.5 text-sm font-semibold text-[#5C534C]">
                    Đầu sách đang hiển thị
                  </p>
                  <p className="mt-1 text-xs text-[#7A6F66]">
                    {totalAvailableCopies} bản sách sẵn sàng cho mượn
                  </p>
                </div>

                <div className="glass-hero-card rounded-lg p-5">
                  <div className="flex h-10 w-10 items-center justify-center rounded-md bg-[#E8EFF5] text-[#234B6E]">
                    <Clock className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <p className="mt-4 font-headline text-3xl font-bold tabular-nums text-[#1E1916]">
                    14 ngày
                  </p>
                  <p className="mt-0.5 text-sm font-semibold text-[#5C534C]">
                    Thời hạn mượn tiêu chuẩn
                  </p>
                  <p className="mt-1 text-xs text-[#7A6F66]">
                    Hỗ trợ gia hạn trực tuyến thêm +7 ngày
                  </p>
                </div>

                <div className="glass-hero-card rounded-lg p-5 sm:col-span-2">
                  <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                    <div className="flex items-center gap-3 min-w-0">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-[#F3EFE9] text-[#6E2419]">
                        <Compass className="h-5 w-5" aria-hidden="true" />
                      </div>
                      <div className="min-w-0">
                        <p className="text-sm font-bold text-[#1E1916]">
                          Không gian Thư viện FPT 3D
                        </p>
                        <p className="text-xs text-[#5C534C]">
                          Khám phá 3 tầng thư viện &amp; định vị kệ 43 môn Khoa học dữ liệu ứng dụng
                        </p>
                      </div>
                    </div>
                    <Button
                      variant="primary"
                      size="sm"
                      className="shrink-0"
                      onClick={() => openSimulator(null)}
                      icon={<Compass className="h-4 w-4" />}
                    >
                      Mở mô phỏng 3D
                    </Button>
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
              <h2 className="font-headline text-2xl font-bold tracking-tight text-[#1E1916] sm:text-3xl">
                Danh mục sách thư viện
              </h2>
              <p className="mt-1 text-sm text-[#5C534C]">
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
                    className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-[#7A6F66]"
                    aria-hidden="true"
                  />
                  <select
                    id="catalog-category"
                    value={selectedCategory}
                    onChange={(e) => setSelectedCategory(e.target.value)}
                    className="min-h-[42px] cursor-pointer rounded-md border border-[#E2D9CE] bg-white py-2 pr-8 pl-9 text-sm font-medium text-[#1E1916] focus:border-[#6E2419] focus:outline-none"
                  >
                    <option value="">Tất cả thể loại</option>
                    {allCategories.map((cat) => (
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
                  className="min-h-[42px] cursor-pointer rounded-md border border-[#E2D9CE] bg-white px-3.5 py-2 text-sm font-medium text-[#1E1916] focus:border-[#6E2419] focus:outline-none"
                >
                  <option value="title:asc">Tên sách (A → Z)</option>
                  <option value="title:desc">Tên sách (Z → A)</option>
                  <option value="year:desc">Năm xuất bản (Mới nhất)</option>
                  <option value="year:asc">Năm xuất bản (Cũ nhất)</option>
                  <option value="available:desc">Còn nhiều bản nhất</option>
                </select>
              </div>

              <label className="inline-flex min-h-[42px] cursor-pointer items-center gap-2 rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm font-medium text-[#1E1916] select-none hover:bg-[#F3EFE9]">
                <input
                  type="checkbox"
                  checked={onlyAvailable}
                  onChange={(e) => setOnlyAvailable(e.target.checked)}
                  className="h-4 w-4 cursor-pointer rounded border-[#E2D9CE] accent-[#6E2419]"
                />
                Chỉ sách còn bản
              </label>

              <Button
                variant="outline"
                size="md"
                onClick={() => openSimulator(null)}
                icon={<Compass className="h-4 w-4 text-[#6E2419]" />}
              >
                Bản đồ kệ 3D
              </Button>
            </div>
          </div>

          {/* Catalog Content */}
          <div className="mt-7">
            {loading ? (
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
                {Array.from({ length: 6 }).map((_, index) => (
                  <div
                    key={index}
                    className="h-64 animate-pulse rounded-lg border border-[#E2D9CE] bg-white p-5"
                  >
                    <div className="h-6 w-24 rounded-full bg-[#EAE3D9]" />
                    <div className="mt-4 h-6 w-3/4 rounded-md bg-[#EAE3D9]" />
                    <div className="mt-2 h-4 w-1/2 rounded-md bg-[#F3EFE9]" />
                    <div className="mt-10 h-10 w-full rounded-md bg-[#F3EFE9]" />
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
                      className="group flex flex-col justify-between rounded-lg border border-[#E2D9CE] bg-white p-5 transition-colors duration-150 hover:border-[#6E2419]/45"
                    >
                      <div>
                        <div className="flex items-start justify-between gap-3">
                          <div
                            className={`flex h-12 w-12 shrink-0 items-center justify-center rounded-md text-white ${getCoverAccent(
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
                          <div className="flex items-center gap-2 text-xs font-medium text-[#5C534C]">
                            <span className="rounded bg-[#F3EFE9] px-2 py-0.5 font-mono text-[#234B6E]">
                              {book.book_id}
                            </span>
                            <span aria-hidden="true">•</span>
                            <span className="truncate">{book.category}</span>
                          </div>
                          <h3 className="mt-2 line-clamp-2 text-lg font-bold text-[#1E1916] transition-colors group-hover:text-[#6E2419]">
                            {book.title}
                          </h3>
                        </div>

                        <div className="mt-3 space-y-1.5 text-sm text-[#5C534C]">
                          <p className="flex items-center gap-2">
                            <UserIcon className="h-4 w-4 shrink-0 text-[#7A6F66]" aria-hidden="true" />
                            <span className="truncate">{book.author}</span>
                          </p>
                          <p className="flex items-center gap-2">
                            <Calendar className="h-4 w-4 shrink-0 text-[#7A6F66]" aria-hidden="true" />
                            <span>Xuất bản năm {book.year}</span>
                          </p>
                        </div>
                      </div>

                      <div className="mt-5 border-t border-[#EAE3D9] pt-4">
                        <div className="mb-3 h-1.5 w-full overflow-hidden rounded-full bg-[#EAE3D9]">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${
                              isAvailable ? "bg-[#1B5E4A]" : "bg-[#B42318]"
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
      <footer className="border-t border-[#E2D9CE] bg-white">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 px-4 py-6 text-xs text-[#5C534C] sm:flex-row sm:px-6 lg:px-8">
          <p className="font-semibold text-[#1E1916]">
            Thư Viện Số LibraFlow — Trung tâm Học liệu
          </p>
          <p>Hạn mượn 14 ngày • Gia hạn +7 ngày • Phí trễ hạn 5.000đ/ngày</p>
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
            <div className="grid grid-cols-2 gap-3 rounded-lg border border-[#E2D9CE] bg-[#FAF8F5] p-4 text-sm">
              <div>
                <p className="text-xs font-medium text-[#5C534C]">Tác giả</p>
                <p className="mt-0.5 font-bold text-[#1E1916]">{selectedBook.author}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#5C534C]">Năm xuất bản</p>
                <p className="mt-0.5 font-bold text-[#1E1916]">{selectedBook.year}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#5C534C]">Thể loại</p>
                <p className="mt-0.5 font-bold text-[#1E1916]">{selectedBook.category}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#5C534C]">Tình trạng kho</p>
                <p className="mt-0.5 font-bold text-[#1E1916]">
                  {selectedBook.available} / {selectedBook.total} bản khả dụng
                </p>
              </div>
              <div className="col-span-2 border-t border-[#E2D9CE] pt-3">
                <p className="text-xs font-medium text-[#5C534C]">Vị trí kệ sách</p>
                <p className="mt-0.5 flex items-center gap-1.5 font-bold text-[#1E1916]">
                  <MapPin className="h-4 w-4 shrink-0 text-[#6E2419]" aria-hidden="true" />
                  <span>
                    {getShelfLocation(selectedBook.category).floor} ·{" "}
                    {getShelfLocation(selectedBook.category).shelf}
                  </span>
                </p>
              </div>
            </div>

            <div className="rounded-lg border border-[#E2D9CE] bg-[#E8EFF5]/70 p-4 text-xs leading-relaxed text-[#1D3F5C]">
              <p className="font-bold">Lưu ý khi đặt mượn:</p>
              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                <li>Yêu cầu đặt mượn sẽ ở trạng thái Chờ duyệt cho đến khi Thủ thư xác nhận.</li>
                <li>Thời hạn mượn tiêu chuẩn là 14 ngày, tối đa 3 phiếu đang mở cùng lúc.</li>
                <li>Có thể gia hạn thêm 7 ngày (1 lần) trước khi quá hạn.</li>
              </ul>
            </div>

            <div className="flex flex-col-reverse gap-2.5 sm:flex-row sm:justify-between">
              <Button
                variant="outline"
                onClick={() => {
                  const target = selectedBook;
                  setSelectedBook(null);
                  openSimulator(target);
                }}
                icon={<Compass className="h-4 w-4 text-[#6E2419]" />}
              >
                Định vị kệ 3D
              </Button>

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
          </div>
        ) : null}
      </Modal>

      <Library3DModal
        open={simulatorOpen}
        onClose={() => setSimulatorOpen(false)}
        book={simulatorBook}
        books={books}
      />
    </div>
  );
}
