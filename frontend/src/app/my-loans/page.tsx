"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  BookOpen,
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  Clock,
  LogIn,
  RefreshCw,
} from "lucide-react";
import { ApiError, getMyLoans, renewLoan } from "@/lib/api";
import {
  computeEstimatedFine,
  computeOverdueDays,
  formatDateVn,
  formatVnd,
  isLoanOverdue,
} from "@/lib/format";
import type { LoanFilterStatus, LoanRecord } from "@/types/library";
import { useAuth } from "@/components/providers/AuthProvider";
import { useToast } from "@/components/providers/ToastProvider";
import { Navbar } from "@/components/layout/Navbar";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";

const FILTER_TABS: Array<{ key: LoanFilterStatus; label: string }> = [
  { key: "all", label: "Tất cả" },
  { key: "pending", label: "Chờ duyệt" },
  { key: "active", label: "Đang mượn" },
  { key: "overdue", label: "Quá hạn" },
  { key: "returned", label: "Đã trả" },
];

export default function MyLoansPage() {
  const { user, loading: authLoading } = useAuth();
  const toast = useToast();

  const [loans, setLoans] = useState<LoanRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [activeTab, setActiveTab] = useState<LoanFilterStatus>("all");
  const [renewingId, setRenewingId] = useState<string | null>(null);

  const loadLoans = useCallback(async () => {
    if (!user || user.role !== "reader") {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const data = await getMyLoans();
      setLoans(data);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải danh sách phiếu mượn cá nhân.";
      toast.error("Lỗi tải dữ liệu", msg);
    } finally {
      setLoading(false);
    }
  }, [user, toast]);

  useEffect(() => {
    if (!authLoading) {
      void loadLoans();
    }
  }, [authLoading, loadLoans]);

  const stats = useMemo(() => {
    let active = 0;
    let pending = 0;
    let overdue = 0;
    let estimatedFine = 0;

    for (const loan of loans) {
      if (loan.status === "pending") pending += 1;
      if (loan.status === "active") {
        active += 1;
        if (isLoanOverdue(loan)) {
          overdue += 1;
          estimatedFine += computeEstimatedFine(loan);
        }
      }
    }

    return { active, pending, overdue, estimatedFine };
  }, [loans]);

  const filteredLoans = useMemo(() => {
    return loans.filter((loan) => {
      if (activeTab === "all") return true;
      if (activeTab === "overdue") return isLoanOverdue(loan);
      return loan.status === activeTab;
    });
  }, [loans, activeTab]);

  const handleRenew = async (loan: LoanRecord) => {
    setRenewingId(loan.loan_id);
    try {
      await renewLoan(loan.loan_id);
      toast.success(
        "Gia hạn thành công",
        `Phiếu ${loan.loan_id} đã được gia hạn thêm 7 ngày.`
      );
      await loadLoans();
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể gia hạn phiếu mượn này.";
      toast.error("Gia hạn thất bại", msg);
    } finally {
      setRenewingId(null);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#F8FAFC]">
      <Navbar />

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-2xl font-extrabold tracking-tight text-[#1E293B] sm:text-3xl">
              Phiếu mượn của tôi
            </h1>
            <p className="mt-1 text-sm text-[#475569]">
              Theo dõi trạng thái yêu cầu đặt mượn, hạn trả, tiền phạt dự kiến và gia hạn
              trực tuyến.
            </p>
          </div>
          <Link href="/">
            <Button variant="primary" icon={<BookOpen className="h-4 w-4" />}>
              Tra cứu & Đặt thêm sách
            </Button>
          </Link>
        </div>

        {authLoading ? (
          <div className="mt-8 h-48 animate-pulse rounded-2xl border border-[#E2E8F0] bg-white" />
        ) : !user ? (
          <div className="mt-8">
            <EmptyState
              icon={<LogIn className="h-6 w-6" />}
              title="Vui lòng đăng nhập tài khoản Bạn đọc"
              description="Bạn cần đăng nhập để xem lịch sử mượn trả và thực hiện gia hạn sách."
              action={
                <Link href="/login">
                  <Button variant="primary">Đi tới trang Đăng nhập</Button>
                </Link>
              }
            />
          </div>
        ) : user.role !== "reader" ? (
          <div className="mt-8">
            <EmptyState
              icon={<ClipboardList className="h-6 w-6" />}
              title="Bạn đang đăng nhập bằng tài khoản Thủ thư"
              description="Vui lòng truy cập Cổng Thủ thư để quản lý toàn bộ phiếu mượn trả trong hệ thống."
              action={
                <Link href="/admin/loans">
                  <Button variant="primary">Mở Quản lý Mượn / Trả</Button>
                </Link>
              }
            />
          </div>
        ) : (
          <>
            {/* Summary Strip */}
            <div className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#475569]">
                    Đang mượn
                  </p>
                  <BookOpen className="h-4 w-4 text-[#2563EB]" aria-hidden="true" />
                </div>
                <p className="mt-2 text-2xl font-extrabold text-[#1E293B]">
                  {stats.active} / 3
                </p>
                <p className="mt-1 text-xs text-[#475569]">Giới hạn tối đa 3 phiếu mở</p>
              </div>

              <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#475569]">
                    Chờ duyệt
                  </p>
                  <Clock className="h-4 w-4 text-amber-600" aria-hidden="true" />
                </div>
                <p className="mt-2 text-2xl font-extrabold text-[#1E293B]">
                  {stats.pending}
                </p>
                <p className="mt-1 text-xs text-[#475569]">Đang chờ thủ thư xác nhận</p>
              </div>

              <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#475569]">
                    Phiếu quá hạn
                  </p>
                  <AlertTriangle className="h-4 w-4 text-[#DC2626]" aria-hidden="true" />
                </div>
                <p className="mt-2 text-2xl font-extrabold text-[#DC2626]">
                  {stats.overdue}
                </p>
                <p className="mt-1 text-xs text-[#475569]">Cần hoàn trả sớm tại quầy</p>
              </div>

              <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5">
                <div className="flex items-center justify-between">
                  <p className="text-xs font-semibold uppercase tracking-wide text-[#475569]">
                    Phạt dự kiến
                  </p>
                  <CalendarClock className="h-4 w-4 text-[#EA580C]" aria-hidden="true" />
                </div>
                <p className="mt-2 text-2xl font-extrabold text-[#1E293B]">
                  {formatVnd(stats.estimatedFine)}
                </p>
                <p className="mt-1 text-xs text-[#475569]">Tính 5.000đ / ngày trễ hạn</p>
              </div>
            </div>

            {/* Filter Tabs */}
            <div className="mt-7 flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap gap-1.5 rounded-2xl bg-[#E9EFF8] p-1.5">
                {FILTER_TABS.map((tab) => (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setActiveTab(tab.key)}
                    className={`min-h-[38px] cursor-pointer rounded-xl px-3.5 py-1.5 text-xs font-bold transition-all ${
                      activeTab === tab.key
                        ? "bg-white text-[#2563EB] shadow-2xs"
                        : "text-[#475569] hover:text-[#1E293B]"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              <Button
                variant="outline"
                size="sm"
                onClick={() => void loadLoans()}
                icon={<RefreshCw className="h-3.5 w-3.5" />}
              >
                Làm mới
              </Button>
            </div>

            {/* Loan List */}
            <div className="mt-5">
              {loading ? (
                <div className="space-y-3">
                  {Array.from({ length: 3 }).map((_, idx) => (
                    <div
                      key={idx}
                      className="h-24 animate-pulse rounded-2xl border border-[#E2E8F0] bg-white"
                    />
                  ))}
                </div>
              ) : filteredLoans.length === 0 ? (
                <EmptyState
                  icon={<ClipboardList className="h-6 w-6" />}
                  title="Chưa có phiếu mượn nào trong mục này"
                  description="Hãy chọn một đầu sách yêu thích từ kho sách và gửi yêu cầu đặt mượn."
                />
              ) : (
                <div className="space-y-3.5">
                  {filteredLoans.map((loan) => {
                    const overdue = isLoanOverdue(loan);
                    const overdueDays = computeOverdueDays(loan);
                    const fine = computeEstimatedFine(loan);
                    const canRenew =
                      loan.status === "active" && !overdue && loan.renew_count < 1;

                    return (
                      <article
                        key={loan.loan_id}
                        className="flex flex-col justify-between gap-4 rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-2xs md:flex-row md:items-center"
                      >
                        <div className="space-y-2">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-bold text-[#1E293B]">
                              {loan.loan_id}
                            </span>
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
                            {loan.renew_count > 0 ? (
                              <Badge variant="default">
                                Đã gia hạn ({loan.renew_count}/1)
                              </Badge>
                            ) : null}
                          </div>

                          <h2 className="text-base font-bold text-[#1E293B]">
                            {loan.book_title ?? `Mã sách ${loan.book_id}`}{" "}
                            <span className="text-xs font-medium text-[#475569]">
                              ({loan.book_id})
                            </span>
                          </h2>

                          <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-[#475569]">
                            <span>Ngày mượn: {formatDateVn(loan.borrow_date)}</span>
                            <span>Hạn trả: {formatDateVn(loan.due_date)}</span>
                            {loan.return_date ? (
                              <span>Ngày trả: {formatDateVn(loan.return_date)}</span>
                            ) : null}
                            {fine > 0 ? (
                              <span className="font-bold text-[#DC2626]">
                                {loan.status === "returned"
                                  ? `Tiền phạt: ${formatVnd(fine)}`
                                  : `Phạt dự kiến: ${formatVnd(fine)}`}
                              </span>
                            ) : null}
                          </div>
                        </div>

                        <div className="flex shrink-0 items-center gap-2.5">
                          {canRenew ? (
                            <Button
                              variant="secondary"
                              size="md"
                              loading={renewingId === loan.loan_id}
                              onClick={() => void handleRenew(loan)}
                              icon={<CalendarClock className="h-4 w-4" />}
                            >
                              Gia hạn (+7 ngày)
                            </Button>
                          ) : null}
                        </div>
                      </article>
                    );
                  })}
                </div>
              )}
            </div>
          </>
        )}
      </main>
    </div>
  );
}
