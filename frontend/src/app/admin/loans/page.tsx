"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import {
  ArrowLeftRight,
  CalendarClock,
  Check,
  CheckCircle2,
  Mail,
  Plus,
  RefreshCw,
  RotateCcw,
  Send,
  X,
} from "lucide-react";
import {
  ApiError,
  approveLoan,
  createLoan,
  getBooks,
  getLoans,
  getMembers,
  getStats,
  rejectLoan,
  renewLoan,
  returnLoan,
  sendAllOverdueReminders,
  sendLoanReminder,
} from "@/lib/api";
import {
  computeEstimatedFine,
  computeOverdueDays,
  formatDateVn,
  formatVnd,
  getLocalTodayIso,
  isLoanOverdue,
  parseLocalDate,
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

const VALID_LOAN_STATUS_FILTERS = new Set<LoanFilterStatus>([
  "all",
  "pending",
  "active",
  "overdue",
  "returned",
]);

function AdminLoansContent() {
  const toast = useToast();
  const router = useRouter();
  const searchParams = useSearchParams();
  const rawStatus = searchParams.get("status");
  const initialStatus: LoanFilterStatus =
    rawStatus && VALID_LOAN_STATUS_FILTERS.has(rawStatus as LoanFilterStatus)
      ? (rawStatus as LoanFilterStatus)
      : "all";

  const [statusFilter, setStatusFilter] = useState<LoanFilterStatus>(initialStatus);
  const [loans, setLoans] = useState<LoanRecord[]>([]);
  const [totalPendingCount, setTotalPendingCount] = useState<number>(0);
  const [totalOverdueCount, setTotalOverdueCount] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [busyLoanId, setBusyLoanId] = useState<string | null>(null);

  // Direct Borrow Modal
  const [createOpen, setCreateOpen] = useState<boolean>(false);
  const [availableBooks, setAvailableBooks] = useState<BookRecord[]>([]);
  const [activeMembers, setActiveMembers] = useState<MemberRecord[]>([]);
  const [selectedBookId, setSelectedBookId] = useState<string>("");
  const [selectedMemberId, setSelectedMemberId] = useState<string>("");
  const [borrowDate, setBorrowDate] = useState<string>(() => getLocalTodayIso());
  const [creating, setCreating] = useState<boolean>(false);
  const [createError, setCreateError] = useState<string | null>(null);

  // Early Termination / Return Modal
  const [returnTarget, setReturnTarget] = useState<LoanRecord | null>(null);
  const [returnDate, setReturnDate] = useState<string>(() => getLocalTodayIso());
  const [returning, setReturning] = useState<boolean>(false);
  const [returnError, setReturnError] = useState<string | null>(null);

  // Overdue Email Reminder Modal (single loan or bulk when target is "ALL")
  const [remindTarget, setRemindTarget] = useState<LoanRecord | "ALL" | null>(null);
  const [remindNote, setRemindNote] = useState<string>("");
  const [sendingReminder, setSendingReminder] = useState<boolean>(false);
  const [remindError, setRemindError] = useState<string | null>(null);

  const loadLoans = useCallback(async () => {
    setLoading(true);
    try {
      const [data, statsData] = await Promise.all([
        getLoans(statusFilter),
        getStats().catch(() => null),
      ]);
      setLoans(data);
      if (statsData) {
        setTotalPendingCount(statsData.pending_loans);
        setTotalOverdueCount(statsData.overdue_loans);
      } else {
        setTotalPendingCount(data.filter((l) => l.status === "pending").length);
        setTotalOverdueCount(data.filter((l) => isLoanOverdue(l)).length);
      }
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

  const notifyLoansChanged = () => {
    window.dispatchEvent(new Event("libraflow:loans-changed"));
  };

  useEffect(() => {
    void loadLoans();
  }, [loadLoans]);

  useEffect(() => {
    const paramStatus = searchParams.get("status");
    if (paramStatus && VALID_LOAN_STATUS_FILTERS.has(paramStatus as LoanFilterStatus)) {
      setStatusFilter(paramStatus as LoanFilterStatus);
    }
  }, [searchParams]);

  const openDirectBorrowModal = useCallback(async () => {
    setCreateError(null);
    setBorrowDate(getLocalTodayIso());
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
  }, []);

  useEffect(() => {
    if (searchParams.get("new") === "1") {
      void openDirectBorrowModal();
      const statusParam = searchParams.get("status");
      router.replace(
        statusParam && VALID_LOAN_STATUS_FILTERS.has(statusParam as LoanFilterStatus)
          ? `/admin/loans?status=${encodeURIComponent(statusParam)}`
          : "/admin/loans"
      );
    }
  }, [searchParams, openDirectBorrowModal, router]);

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
        borrow_date: borrowDate || undefined,
      });
      toast.success(
        "Tạo phiếu mượn thành công",
        `Phiếu ${created.loan_id} đã được kích hoạt (hạn trả ${formatDateVn(created.due_date)}).`
      );
      setCreateOpen(false);
      await loadLoans();
      notifyLoansChanged();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể tạo phiếu mượn.";
      setCreateError(msg);
    } finally {
      setCreating(false);
    }
  };

  const openReturnModal = (loan: LoanRecord) => {
    setReturnError(null);
    setReturnTarget(loan);
    const todayIso = getLocalTodayIso();
    setReturnDate(todayIso < loan.borrow_date ? loan.borrow_date : todayIso);
  };

  const openRemindModal = (target: LoanRecord | "ALL") => {
    setRemindError(null);
    setRemindNote("");
    setRemindTarget(target);
  };

  const handleConfirmReminder = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!remindTarget) return;
    setRemindError(null);
    setSendingReminder(true);
    try {
      if (remindTarget === "ALL") {
        const res = await sendAllOverdueReminders(remindNote);
        if (res.sent_count > 0) {
          toast.success(
            `Đã gửi nhắc ${res.sent_count}/${res.total_overdue} phiếu quá hạn`,
            res.skipped_count > 0
              ? `${res.message} (${res.skipped_count} phiếu bỏ qua do chưa có email).`
              : res.message
          );
        } else {
          toast.info("Không có email nào được gửi", res.message);
        }
      } else {
        const res = await sendLoanReminder(remindTarget.loan_id, remindNote);
        toast.success(
          res.delivery === "smtp" ? "Đã gửi email nhắc quá hạn" : "Đã ghi nhận nhắc quá hạn",
          res.message
        );
      }
      setRemindTarget(null);
      await loadLoans();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể gửi email nhắc quá hạn.";
      setRemindError(msg);
    } finally {
      setSendingReminder(false);
    }
  };

  const overdueCount = totalOverdueCount;

  const computeReturnPreview = (loan: LoanRecord, rDateIso: string) => {
    const dueDt = parseLocalDate(loan.due_date);
    const retDt = parseLocalDate(rDateIso);
    const diffDays = dueDt && retDt ? Math.round((retDt.getTime() - dueDt.getTime()) / 86_400_000) : 0;
    if (diffDays < 0) {
      return { kind: "early" as const, days: Math.abs(diffDays), fine: 0 };
    }
    if (diffDays === 0) {
      return { kind: "ontime" as const, days: 0, fine: 0 };
    }
    return { kind: "overdue" as const, days: diffDays, fine: diffDays * 5000 };
  };

  const handleConfirmReturn = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!returnTarget) return;
    setReturnError(null);
    setReturning(true);
    try {
      const updated = await returnLoan(returnTarget.loan_id, returnDate || undefined);
      const isEarly =
        updated.return_date !== null && updated.return_date < updated.due_date;
      toast.success(
        isEarly ? "Đã chấm dứt hạn mượn sớm" : "Đã xác nhận trả sách",
        updated.fine > 0
          ? `Phiếu ${updated.loan_id} hoàn tất. Phí quá hạn: ${formatVnd(updated.fine)}.`
          : isEarly
            ? `Phiếu ${updated.loan_id} đã chấm dứt sớm, hoàn trả bản sách về kho (0 đ phạt).`
            : `Phiếu ${updated.loan_id} trả đúng hạn, không phát sinh phạt.`
      );
      setReturnTarget(null);
      await loadLoans();
      notifyLoansChanged();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể chấm dứt hạn / trả sách.";
      setReturnError(msg);
    } finally {
      setReturning(false);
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
      notifyLoansChanged();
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
          <h1 className="font-headline text-3xl font-bold tracking-tight text-[#1E1916]">
            Quản lý Mượn / Trả sách
          </h1>
          <p className="mt-1 text-sm text-[#5C534C]">
            Duyệt yêu cầu đặt mượn, tạo phiếu trực tiếp, gia hạn (+7 ngày) hoặc chấm dứt
            hạn mượn sớm / trả sách tính phạt tự động.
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
          {overdueCount > 0 ? (
            <Button
              variant="secondary"
              size="md"
              onClick={() => openRemindModal("ALL")}
              icon={<Mail className="h-4 w-4" />}
            >
              Gửi email nhắc quá hạn ({overdueCount})
            </Button>
          ) : null}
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
      <div className="flex w-fit flex-wrap gap-1.5 rounded-md bg-[#F3EFE9] p-1">
        {LOAN_TABS.map((tab) => {
          const badgeCount =
            tab.key === "pending"
              ? totalPendingCount
              : tab.key === "overdue"
                ? totalOverdueCount
                : 0;
          return (
            <button
              key={tab.key}
              type="button"
              onClick={() => setStatusFilter(tab.key)}
              className={`inline-flex min-h-[40px] cursor-pointer items-center gap-1.5 rounded-md px-4 py-1.5 text-sm font-semibold transition-colors ${
                statusFilter === tab.key
                  ? "bg-white text-[#6E2419] shadow-xs"
                  : "text-[#5C534C] hover:text-[#1E1916]"
              }`}
            >
              <span>{tab.label}</span>
              {badgeCount > 0 ? (
                <span
                  className={`rounded-full px-1.5 py-0.5 text-[11px] font-bold leading-none ${
                    tab.key === "overdue"
                      ? "bg-[#FDECEB] text-[#B42318]"
                      : "bg-[#6E2419] text-white"
                  }`}
                >
                  {badgeCount}
                </span>
              ) : null}
            </button>
          );
        })}
      </div>

      {/* Loans Table */}
      {loading ? (
        <div className="h-64 animate-pulse rounded-lg border border-[#E2D9CE] bg-white" />
      ) : loans.length === 0 ? (
        <EmptyState
          icon={<ArrowLeftRight className="h-6 w-6" />}
          title="Không có phiếu mượn nào trong danh mục này"
          description="Thử chuyển sang bộ lọc khác hoặc tạo phiếu mượn mới cho bạn đọc."
        />
      ) : (
        <div className="overflow-hidden rounded-lg border border-[#E2D9CE] bg-white">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-[#E2D9CE] text-left text-sm">
              <thead className="bg-[#F3EFE9] text-xs font-semibold text-[#5C534C]">
                <tr>
                  <th className="px-4 py-3.5">Mã phiếu</th>
                  <th className="px-4 py-3.5">Sách</th>
                  <th className="px-4 py-3.5">Bạn đọc</th>
                  <th className="px-4 py-3.5">Ngày mượn / Hạn trả</th>
                  <th className="px-4 py-3.5">Trạng thái & Phạt</th>
                  <th className="px-4 py-3.5 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2D9CE] bg-white">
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
                      className="transition-colors hover:bg-[#FAF8F5]"
                    >
                      <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs font-medium text-[#6E2419]">
                        {loan.loan_id}
                      </td>
                      <td className="px-4 py-3.5">
                        <p className="font-bold text-[#1E1916]">
                          {loan.book_title ?? loan.book_id}
                        </p>
                        <p className="text-xs text-[#5C534C]">{loan.book_id}</p>
                      </td>
                      <td className="px-4 py-3.5">
                        <p className="font-semibold text-[#1E1916]">
                          {loan.member_name ?? loan.member_id}
                        </p>
                        <p className="text-xs text-[#5C534C]">
                          {loan.member_id}
                          {loan.member_email ? ` · ${loan.member_email}` : ""}
                        </p>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-xs text-[#5C534C]">
                        <p>Mượn: {formatDateVn(loan.borrow_date)}</p>
                        <p className="mt-0.5 font-semibold text-[#1E1916]">
                          Hạn: {formatDateVn(loan.due_date)}
                        </p>
                        {loan.return_date ? (
                          <p className="mt-0.5 text-[#1B5E4A]">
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
                              {loan.return_date && loan.return_date < loan.due_date
                                ? "Trả sớm"
                                : "Đã trả"}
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
                            <span className="text-xs font-bold text-[#B42318]">
                              Phạt: {formatVnd(fine)}
                            </span>
                          ) : null}

                          {loan.last_reminded_at ? (
                            <span className="text-[11px] font-medium text-[#1B5E4A]">
                              Đã nhắc: {formatDateVn(loan.last_reminded_at.slice(0, 10))}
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
                                className="text-[#B42318] hover:bg-[#FDECEB]"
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
                              {overdue ? (
                                <Button
                                  variant="outline"
                                  size="sm"
                                  loading={isBusy}
                                  onClick={() => openRemindModal(loan)}
                                  icon={<Send className="h-3.5 w-3.5" />}
                                >
                                  Gửi nhắc
                                </Button>
                              ) : null}
                              <Button
                                variant="accent"
                                size="sm"
                                loading={isBusy}
                                onClick={() => openReturnModal(loan)}
                                icon={<RotateCcw className="h-3.5 w-3.5" />}
                              >
                                {overdue ? "Trả sách" : "Chấm dứt / Trả sớm"}
                              </Button>
                            </>
                          ) : (
                            <span className="text-xs text-[#7A6F66]">Hoàn tất</span>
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
              className="rounded-md border border-[#B42318]/25 bg-[#FDECEB] px-3.5 py-2.5 text-xs font-medium text-[#B42318]"
            >
              {createError}
            </div>
          ) : null}

          <div>
            <label htmlFor="loan-member-select" className="block text-sm font-semibold text-[#1E1916]">
              Chọn Bạn đọc
            </label>
            <select
              id="loan-member-select"
              required
              value={selectedMemberId}
              onChange={(e) => setSelectedMemberId(e.target.value)}
              className="mt-1.5 min-h-[44px] w-full cursor-pointer rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm text-[#1E1916] focus:border-[#6E2419] focus:outline-none"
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
            <label htmlFor="loan-book-select" className="block text-sm font-semibold text-[#1E1916]">
              Chọn Sách còn bản khả dụng
            </label>
            <select
              id="loan-book-select"
              required
              value={selectedBookId}
              onChange={(e) => setSelectedBookId(e.target.value)}
              className="mt-1.5 min-h-[44px] w-full cursor-pointer rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm text-[#1E1916] focus:border-[#6E2419] focus:outline-none"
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

          <div>
            <label htmlFor="loan-borrow-date" className="block text-sm font-semibold text-[#1E1916]">
              Ngày mượn (mặc định hôm nay)
            </label>
            <input
              id="loan-borrow-date"
              type="date"
              value={borrowDate}
              onChange={(e) => setBorrowDate(e.target.value)}
              className="mt-1.5 min-h-[44px] w-full rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm text-[#1E1916] focus:border-[#6E2419] focus:outline-none"
            />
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

      {/* Early Termination / Return Loan Modal */}
      <Modal
        open={returnTarget !== null}
        onClose={() => setReturnTarget(null)}
        title="Chấm dứt hạn mượn / Ghi nhận trả sách"
        description="Thủ thư có quyền kết thúc sớm hạn mượn bất kỳ lúc nào khi độc giả mang sách đến trả; bản sách được hoàn lại kho ngay lập tức."
      >
        {returnTarget ? (
          <form onSubmit={handleConfirmReturn} className="space-y-4">
            {returnError ? (
              <div
                role="alert"
                className="rounded-md border border-[#B42318]/25 bg-[#FDECEB] px-3.5 py-2.5 text-xs font-medium text-[#B42318]"
              >
                {returnError}
              </div>
            ) : null}

            <div className="space-y-1.5 rounded-lg border border-[#E2D9CE] bg-[#FAF8F5] p-3.5 text-xs">
              <p className="text-sm font-bold text-[#1E1916]">
                {returnTarget.book_title ?? returnTarget.book_id}{" "}
                <span className="font-mono text-xs font-normal text-[#5C534C]">
                  ({returnTarget.loan_id})
                </span>
              </p>
              <p className="text-[#5C534C]">
                Độc giả: <strong className="text-[#1E1916]">{returnTarget.member_name ?? returnTarget.member_id}</strong>
              </p>
              <p className="font-mono text-[#5C534C]">
                Ngày mượn: {formatDateVn(returnTarget.borrow_date)} · Hạn trả gốc:{" "}
                <strong className="text-[#1E1916]">{formatDateVn(returnTarget.due_date)}</strong>
              </p>
            </div>

            <div>
              <label htmlFor="return-date-input" className="block text-sm font-semibold text-[#1E1916]">
                Ngày chấm dứt / trả thực tế
              </label>
              <input
                id="return-date-input"
                type="date"
                min={returnTarget.borrow_date}
                required
                value={returnDate}
                onChange={(e) => setReturnDate(e.target.value)}
                className="mt-1.5 min-h-[44px] w-full rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm text-[#1E1916] focus:border-[#6E2419] focus:outline-none"
              />
            </div>

            {(() => {
              const preview = computeReturnPreview(returnTarget, returnDate);
              if (preview.kind === "early") {
                return (
                  <div className="rounded-md bg-[#E6F2EE] px-3.5 py-2.5 text-xs font-medium text-[#1B5E4A]">
                    Trả sớm trước hạn <strong>{preview.days} ngày</strong> · Phí phạt:{" "}
                    <strong>0 đ</strong> · Cộng lại +1 bản khả dụng vào kho.
                  </div>
                );
              }
              if (preview.kind === "ontime") {
                return (
                  <div className="rounded-md bg-[#E6F2EE] px-3.5 py-2.5 text-xs font-medium text-[#1B5E4A]">
                    Trả đúng hạn · Phí phạt: <strong>0 đ</strong> · Cộng lại +1 bản khả dụng vào kho.
                  </div>
                );
              }
              return (
                <div className="rounded-md bg-[#FDECEB] px-3.5 py-2.5 text-xs font-medium text-[#B42318]">
                  Quá hạn <strong>{preview.days} ngày</strong> · Phí phạt tự động:{" "}
                  <strong>{formatVnd(preview.fine)}</strong> (5.000 đ / ngày).
                </div>
              );
            })()}

            <div className="flex justify-end gap-2.5 pt-2">
              <Button variant="outline" onClick={() => setReturnTarget(null)}>
                Hủy
              </Button>
              <Button type="submit" variant="primary" loading={returning}>
                Xác nhận chấm dứt &amp; trả sách
              </Button>
            </div>
          </form>
        ) : null}
      </Modal>

      {/* Overdue Email Reminder Modal */}
      <Modal
        open={remindTarget !== null}
        onClose={() => setRemindTarget(null)}
        title={
          remindTarget === "ALL"
            ? `Gửi email nhắc quá hạn hàng loạt (${overdueCount} phiếu)`
            : "Gửi email nhắc trả sách quá hạn"
        }
        description="Hệ thống sẽ gửi thư nhắc kèm số ngày trễ và tiền phạt tạm tính tới email độc giả (qua Gmail SMTP hoặc ghi nhận mô phỏng nếu chưa cấu hình SMTP)."
      >
        {remindTarget ? (
          <form onSubmit={handleConfirmReminder} className="space-y-4">
            {remindError ? (
              <div
                role="alert"
                className="rounded-md border border-[#B42318]/25 bg-[#FDECEB] px-3.5 py-2.5 text-xs font-medium text-[#B42318]"
              >
                {remindError}
              </div>
            ) : null}

            {remindTarget === "ALL" ? (
              <div className="rounded-lg border border-[#E2D9CE] bg-[#FAF8F5] p-3.5 text-xs text-[#5C534C]">
                Sẽ gửi email nhắc hạn tới toàn bộ{" "}
                <strong className="text-[#1E1916]">{overdueCount} phiếu đang quá hạn</strong>{" "}
                có địa chỉ email hợp lệ. Các độc giả chỉ có số điện thoại sẽ được tự động bỏ qua và báo cáo lại.
              </div>
            ) : (
              <div className="space-y-1.5 rounded-lg border border-[#E2D9CE] bg-[#FAF8F5] p-3.5 text-xs">
                <p className="text-sm font-bold text-[#1E1916]">
                  {remindTarget.book_title ?? remindTarget.book_id}{" "}
                  <span className="font-mono text-xs font-normal text-[#5C534C]">
                    ({remindTarget.loan_id})
                  </span>
                </p>
                <p className="text-[#5C534C]">
                  Độc giả:{" "}
                  <strong className="text-[#1E1916]">
                    {remindTarget.member_name ?? remindTarget.member_id}
                  </strong>
                </p>
                <p className="font-mono text-[#5C534C]">
                  Email nhận:{" "}
                  <strong className="text-[#1E1916]">
                    {remindTarget.member_email ?? "Chưa có địa chỉ email"}
                  </strong>
                </p>
                <p className="font-semibold text-[#B42318]">
                  Quá hạn {computeOverdueDays(remindTarget)} ngày · Phạt tạm tính:{" "}
                  {formatVnd(computeEstimatedFine(remindTarget))}
                </p>
              </div>
            )}

            <div>
              <label htmlFor="remind-note-input" className="block text-sm font-semibold text-[#1E1916]">
                Lời nhắn bổ sung từ thủ thư (tùy chọn)
              </label>
              <textarea
                id="remind-note-input"
                rows={3}
                maxLength={500}
                value={remindNote}
                onChange={(e) => setRemindNote(e.target.value)}
                placeholder="Ví dụ: Vui lòng mang sách đến Quầy Tầng 1 trước 17:00 thứ Sáu để hoàn tất trả sách..."
                className="mt-1.5 w-full rounded-md border border-[#E2D9CE] bg-white p-3 text-sm text-[#1E1916] placeholder:text-[#7A6F66] focus:border-[#6E2419] focus:outline-none"
              />
            </div>

            <div className="flex justify-end gap-2.5 pt-2">
              <Button variant="outline" onClick={() => setRemindTarget(null)}>
                Hủy
              </Button>
              <Button
                type="submit"
                variant="primary"
                loading={sendingReminder}
                disabled={remindTarget !== "ALL" && !remindTarget.member_email}
                icon={<Send className="h-3.5 w-3.5" />}
              >
                {remindTarget === "ALL" ? "Gửi nhắc tất cả" : "Gửi email nhắc"}
              </Button>
            </div>
          </form>
        ) : null}
      </Modal>
    </div>
  );
}

export default function AdminLoansPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <div className="h-12 w-64 animate-pulse rounded-md bg-[#EAE3D9]" />
          <div className="h-64 animate-pulse rounded-lg border border-[#E2D9CE] bg-white" />
        </div>
      }
    >
      <AdminLoansContent />
    </Suspense>
  );
}
