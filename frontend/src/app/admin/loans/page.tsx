"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  ArrowLeftRight,
  CalendarClock,
  Check,
  CheckCircle2,
  Plus,
  RefreshCw,
  RotateCcw,
  X,
} from "lucide-react";
import {
  ApiError,
  approveLoan,
  createLoan,
  getBooks,
  getLoans,
  getMembers,
  rejectLoan,
  renewLoan,
  returnLoan,
} from "@/lib/api";
import {
  computeEstimatedFine,
  computeOverdueDays,
  formatDateVn,
  formatVnd,
  isLoanOverdue,
} from "@/lib/format";
import type {
  BookRecord,
  LoanFilterStatus,
  LoanRecord,
  MemberRecord,
} from "@/types/library";
import { useToast } from "@/components/providers/ToastProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";

const LOAN_TABS: Array<{ key: LoanFilterStatus; label: string }> = [
  { key: "all", label: "Tất cả" },
  { key: "pending", label: "Chờ duyệt" },
  { key: "active", label: "Đang mượn" },
  { key: "overdue", label: "Quá hạn" },
  { key: "returned", label: "Đã trả" },
];

export default function AdminLoansPage() {
  const toast = useToast();

  const [statusFilter, setStatusFilter] = useState<LoanFilterStatus>("all");
  const [loans, setLoans] = useState<LoanRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [busyLoanId, setBusyLoanId] = useState<string | null>(null);

  // Direct Borrow Modal
  const [createOpen, setCreateOpen] = useState<boolean>(false);
  const [availableBooks, setAvailableBooks] = useState<BookRecord[]>([]);
  const [activeMembers, setActiveMembers] = useState<MemberRecord[]>([]);
  const [selectedBookId, setSelectedBookId] = useState<string>("");
  const [selectedMemberId, setSelectedMemberId] = useState<string>("");
  const [creating, setCreating] = useState<boolean>(false);
  const [createError, setCreateError] = useState<string | null>(null);

  const loadLoans = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getLoans(statusFilter);
      setLoans(data);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải danh sách phiếu mượn.";
      toast.error("Lỗi tải dữ liệu", msg);
    } finally {
      setLoading(false);
    }
  }, [statusFilter, toast]);

  useEffect(() => {
    void loadLoans();
  }, [loadLoans]);

  const openDirectBorrowModal = async () => {
    setCreateError(null);
    setCreateOpen(true);
    try {
      const [booksData, membersData] = await Promise.all([
        getBooks({ only_available: true, deleted: false }),
        getMembers({ deleted: false }),
      ]);
      setAvailableBooks(booksData);
      setActiveMembers(membersData);
      setSelectedBookId(booksData[0]?.book_id ?? "");
      setSelectedMemberId(membersData[0]?.member_id ?? "");
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải danh sách sách / bạn đọc khả dụng.";
      setCreateError(msg);
    }
  };

  const handleDirectBorrow = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setCreateError(null);
    if (!selectedBookId || !selectedMemberId) {
      setCreateError("Vui lòng chọn đầu sách khả dụng và bạn đọc.");
      return;
    }

    setCreating(true);
    try {
      const created = await createLoan({
        book_id: selectedBookId,
        member_id: selectedMemberId,
      });
      toast.success(
        "Tạo phiếu mượn thành công",
        `Phiếu ${created.loan_id} đã được kích hoạt (hạn 14 ngày).`
      );
      setCreateOpen(false);
      await loadLoans();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể tạo phiếu mượn.";
      setCreateError(msg);
    } finally {
      setCreating(false);
    }
  };

  const runLoanAction = async (
    loanId: string,
    action: () => Promise<LoanRecord>,
    successTitle: string,
    buildDescription?: (updated: LoanRecord) => string
  ) => {
    setBusyLoanId(loanId);
    try {
      const updated = await action();
      toast.success(
        successTitle,
        buildDescription ? buildDescription(updated) : `Đã cập nhật phiếu ${loanId}.`
      );
      await loadLoans();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Thao tác không thành công.";
      toast.error("Lỗi xử lý phiếu mượn", msg);
    } finally {
      setBusyLoanId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#2E1417] sm:text-3xl">
            Quản lý Mượn / Trả sách
          </h1>
          <p className="mt-1 text-sm text-[#544340]">
            Duyệt yêu cầu đặt mượn, tạo phiếu trực tiếp, gia hạn (+7 ngày) và trả sách
            tính phạt tự động.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="outline"
            size="md"
            onClick={() => void loadLoans()}
            icon={<RefreshCw className="h-4 w-4" />}
          >
            Làm mới
          </Button>
          <Button
            variant="accent"
            size="md"
            onClick={() => void openDirectBorrowModal()}
            icon={<Plus className="h-4 w-4" />}
          >
            Tạo phiếu mượn trực tiếp
          </Button>
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex flex-wrap gap-1.5 rounded-2xl bg-[#FFF0F0] p-1.5 w-fit">
        {LOAN_TABS.map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => setStatusFilter(tab.key)}
            className={`min-h-[40px] cursor-pointer rounded-xl px-4 py-1.5 text-sm font-bold transition-all ${
              statusFilter === tab.key
                ? "bg-white text-[#5C1D13] shadow-2xs"
                : "text-[#544340] hover:text-[#2E1417]"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Loans Table */}
      {loading ? (
        <div className="h-64 animate-pulse rounded-2xl border border-[#DAC1BD] bg-white" />
      ) : loans.length === 0 ? (
        <EmptyState
          icon={<ArrowLeftRight className="h-6 w-6" />}
          title="Không có phiếu mượn nào trong danh mục này"
          description="Thử chuyển sang bộ lọc khác hoặc tạo phiếu mượn mới cho bạn đọc."
        />
      ) : (
        <div className="overflow-hidden rounded-2xl border border-[#DAC1BD] bg-white shadow-2xs">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-[#DAC1BD] text-left text-sm">
              <thead className="bg-[#FFF8F7] text-xs font-bold uppercase tracking-wider text-[#544340]">
                <tr>
                  <th className="px-4 py-3.5">Mã phiếu</th>
                  <th className="px-4 py-3.5">Sách</th>
                  <th className="px-4 py-3.5">Bạn đọc</th>
                  <th className="px-4 py-3.5">Ngày mượn / Hạn trả</th>
                  <th className="px-4 py-3.5">Trạng thái & Phạt</th>
                  <th className="px-4 py-3.5 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DAC1BD] bg-white">
                {loans.map((loan) => {
                  const overdue = isLoanOverdue(loan);
                  const overdueDays = computeOverdueDays(loan);
                  const fine = computeEstimatedFine(loan);
                  const isBusy = busyLoanId === loan.loan_id;
                  const canRenew =
                    loan.status === "active" && !overdue && loan.renew_count < 1;

                  return (
                    <tr
                      key={loan.loan_id}
                      className="transition-colors hover:bg-[#FFF0F0]/80"
                    >
                      <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs font-bold text-[#5C1D13]">
                        {loan.loan_id}
                      </td>
                      <td className="px-4 py-3.5">
                        <p className="font-bold text-[#2E1417]">
                          {loan.book_title ?? loan.book_id}
                        </p>
                        <p className="text-xs text-[#544340]">{loan.book_id}</p>
                      </td>
                      <td className="px-4 py-3.5">
                        <p className="font-semibold text-[#2E1417]">
                          {loan.member_name ?? loan.member_id}
                        </p>
                        <p className="text-xs text-[#544340]">{loan.member_id}</p>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-xs text-[#544340]">
                        <p>Mượn: {formatDateVn(loan.borrow_date)}</p>
                        <p className="mt-0.5 font-semibold text-[#2E1417]">
                          Hạn: {formatDateVn(loan.due_date)}
                        </p>
                        {loan.return_date ? (
                          <p className="mt-0.5 text-emerald-700">
                            Trả: {formatDateVn(loan.return_date)}
                          </p>
                        ) : null}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5">
                        <div className="flex flex-col items-start gap-1">
                          {loan.status === "pending" ? (
                            <Badge variant="warning">Chờ duyệt</Badge>
                          ) : loan.status === "returned" ? (
                            <Badge variant="success">
                              <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                              Đã trả
                            </Badge>
                          ) : loan.status === "rejected" ? (
                            <Badge variant="neutral">Từ chối</Badge>
                          ) : overdue ? (
                            <Badge variant="danger">
                              Quá hạn {overdueDays} ngày
                            </Badge>
                          ) : (
                            <Badge variant="primary">Đang mượn</Badge>
                          )}

                          {fine > 0 ? (
                            <span className="text-xs font-bold text-[#BA1A1A]">
                              Phạt: {formatVnd(fine)}
                            </span>
                          ) : null}
                        </div>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right">
                        <div className="inline-flex items-center gap-2">
                          {loan.status === "pending" ? (
                            <>
                              <Button
                                variant="primary"
                                size="sm"
                                loading={isBusy}
                                onClick={() =>
                                  void runLoanAction(
                                    loan.loan_id,
                                    () => approveLoan(loan.loan_id),
                                    "Đã duyệt phiếu mượn"
                                  )
                                }
                                icon={<Check className="h-3.5 w-3.5" />}
                              >
                                Duyệt
                              </Button>
                              <Button
                                variant="ghost"
                                size="sm"
                                loading={isBusy}
                                className="text-[#BA1A1A] hover:bg-red-50"
                                onClick={() =>
                                  void runLoanAction(
                                    loan.loan_id,
                                    () => rejectLoan(loan.loan_id),
                                    "Đã từ chối yêu cầu"
                                  )
                                }
                                icon={<X className="h-3.5 w-3.5" />}
                              >
                                Từ chối
                              </Button>
                            </>
                          ) : loan.status === "active" ? (
                            <>
                              {canRenew ? (
                                <Button
                                  variant="secondary"
                                  size="sm"
                                  loading={isBusy}
                                  onClick={() =>
                                    void runLoanAction(
                                      loan.loan_id,
                                      () => renewLoan(loan.loan_id),
                                      "Gia hạn thành công",
                                      (updated) =>
                                        `Hạn trả mới: ${formatDateVn(updated.due_date)}`
                                    )
                                  }
                                  icon={<CalendarClock className="h-3.5 w-3.5" />}
                                >
                                  Gia hạn
                                </Button>
                              ) : null}
                              <Button
                                variant="accent"
                                size="sm"
                                loading={isBusy}
                                onClick={() =>
                                  void runLoanAction(
                                    loan.loan_id,
                                    () => returnLoan(loan.loan_id),
                                    "Đã xác nhận trả sách",
                                    (updated) =>
                                      updated.fine > 0
                                        ? `Tiền phạt quá hạn: ${formatVnd(updated.fine)}`
                                        : "Trả đúng hạn, không phát sinh phạt."
                                  )
                                }
                                icon={<RotateCcw className="h-3.5 w-3.5" />}
                              >
                                Trả sách
                              </Button>
                            </>
                          ) : (
                            <span className="text-xs text-slate-400">Hoàn tất</span>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Direct Borrow Modal */}
      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Tạo phiếu mượn trực tiếp"
        description="Phiếu sẽ được kích hoạt ngay với thời hạn 14 ngày (tối đa 3 phiếu đang mở / bạn đọc)."
      >
        <form onSubmit={handleDirectBorrow} className="space-y-4">
          {createError ? (
            <div
              role="alert"
              className="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-800"
            >
              {createError}
            </div>
          ) : null}

          <div>
            <label htmlFor="loan-member-select" className="block text-sm font-semibold text-[#2E1417]">
              Chọn Bạn đọc
            </label>
            <select
              id="loan-member-select"
              required
              value={selectedMemberId}
              onChange={(e) => setSelectedMemberId(e.target.value)}
              className="mt-1.5 min-h-[44px] w-full cursor-pointer rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
            >
              {activeMembers.length === 0 ? (
                <option value="">Không có bạn đọc hoạt động</option>
              ) : (
                activeMembers.map((member) => (
                  <option key={member.member_id} value={member.member_id}>
                    {member.member_id} — {member.name} ({member.contact})
                  </option>
                ))
              )}
            </select>
          </div>

          <div>
            <label htmlFor="loan-book-select" className="block text-sm font-semibold text-[#2E1417]">
              Chọn Sách còn bản khả dụng
            </label>
            <select
              id="loan-book-select"
              required
              value={selectedBookId}
              onChange={(e) => setSelectedBookId(e.target.value)}
              className="mt-1.5 min-h-[44px] w-full cursor-pointer rounded-xl border border-[#CBD5E1] bg-white px-3.5 text-sm text-[#2E1417] focus:border-[#5C1D13] focus:outline-none"
            >
              {availableBooks.length === 0 ? (
                <option value="">Hiện không có sách khả dụng</option>
              ) : (
                availableBooks.map((book) => (
                  <option key={book.book_id} value={book.book_id}>
                    {book.book_id} — {book.title} (Còn {book.available}/{book.total})
                  </option>
                ))
              )}
            </select>
          </div>

          <div className="flex justify-end gap-2.5 pt-3">
            <Button variant="outline" onClick={() => setCreateOpen(false)}>
              Hủy
            </Button>
            <Button
              type="submit"
              variant="accent"
              loading={creating}
              disabled={!selectedBookId || !selectedMemberId}
            >
              Xác nhận tạo phiếu
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
