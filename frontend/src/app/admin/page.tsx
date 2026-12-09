"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  BookmarkCheck,
  BookOpen,
  Clock,
  DatabaseBackup,
  Download,
  Inbox,
  Mail,
  RefreshCw,
  Send,
  Undo2,
} from "lucide-react";
import {
  ApiError,
  approveLoan,
  downloadExportCsv,
  getLoans,
  getStats,
  returnLoan,
  sendAllOverdueReminders,
  sendLoanReminder,
  triggerSnapshot,
} from "@/lib/api";
import { formatDateVn, formatVnd } from "@/lib/format";
import type { DashboardStats, LoanRecord } from "@/types/library";
import { useToast } from "@/components/providers/ToastProvider";
import { DashboardCharts } from "@/components/charts/DashboardCharts";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";

type QuickFilter = "all" | "active" | "overdue" | "returned";

export default function AdminDashboardPage() {
  const toast = useToast();

  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loans, setLoans] = useState<LoanRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [filter, setFilter] = useState<QuickFilter>("all");
  const [busyLoanId, setBusyLoanId] = useState<string | null>(null);
  const [remindingLoanId, setRemindingLoanId] = useState<string | null>(null);
  const [remindingAll, setRemindingAll] = useState<boolean>(false);
  const [exportingCsv, setExportingCsv] = useState<boolean>(false);
  const [snapshotting, setSnapshotting] = useState<boolean>(false);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const [statsData, loansData] = await Promise.all([
        getStats(),
        getLoans("all"),
      ]);
      setStats(statsData);
      setLoans(loansData);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải dữ liệu bảng điều khiển tổng quan.";
      setErrorMsg(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const isOverdue = (l: LoanRecord): boolean =>
    l.status === "active" && (l.overdue_days ?? 0) > 0;

  const filteredLoans = useMemo(() => {
    const base = loans.filter((l) => l.status !== "rejected");
    if (filter === "all") return base.slice(0, 8);
    if (filter === "overdue") return base.filter(isOverdue).slice(0, 8);
    return base.filter((l) => l.status === filter).slice(0, 8);
  }, [loans, filter]);

  const overdueLoans = useMemo(
    () => loans.filter(isOverdue).slice(0, 4),
    [loans]
  );

  const pendingLoans = useMemo(
    () => loans.filter((l) => l.status === "pending").slice(0, 4),
    [loans]
  );

  const handleQuickReturn = async (loanId: string) => {
    setBusyLoanId(loanId);
    try {
      const res = await returnLoan(loanId);
      const fineNote =
        res.fine > 0 ? ` Phí quá hạn: ${formatVnd(res.fine)}.` : "";
      toast.success("Đã ghi nhận trả sách", `Phiếu ${loanId} đã hoàn tất.${fineNote}`);
      await loadAll();
    } catch (err) {
      toast.error(
        "Không thể trả sách",
        err instanceof ApiError ? err.detail : "Vui lòng thử lại."
      );
    } finally {
      setBusyLoanId(null);
    }
  };

  const handleQuickApprove = async (loanId: string) => {
    setBusyLoanId(loanId);
    try {
      await approveLoan(loanId);
      toast.success("Đã duyệt & giao sách", `Phiếu ${loanId} đã chuyển sang Đang mượn.`);
      await loadAll();
    } catch (err) {
      toast.error(
        "Không thể duyệt phiếu",
        err instanceof ApiError ? err.detail : "Vui lòng thử lại."
      );
    } finally {
      setBusyLoanId(null);
    }
  };

  const handleQuickRemind = async (loanId: string) => {
    setRemindingLoanId(loanId);
    try {
      const res = await sendLoanReminder(loanId);
      toast.success(
        res.delivery === "smtp" ? "Đã gửi email nhắc quá hạn" : "Đã ghi nhận nhắc quá hạn",
        res.message
      );
      await loadAll();
    } catch (err) {
      toast.error(
        "Không thể gửi email nhắc hạn",
        err instanceof ApiError ? err.detail : "Vui lòng thử lại."
      );
    } finally {
      setRemindingLoanId(null);
    }
  };

  const handleBulkRemind = async () => {
    setRemindingAll(true);
    try {
      const res = await sendAllOverdueReminders();
      if (res.sent_count > 0) {
        toast.success(
          `Đã nhắc ${res.sent_count}/${res.total_overdue} phiếu quá hạn`,
          res.skipped_count > 0
            ? `${res.message} (${res.skipped_count} phiếu bỏ qua do chưa có email).`
            : res.message
        );
      } else {
        toast.info("Không có email nào được gửi", res.message);
      }
      await loadAll();
    } catch (err) {
      toast.error(
        "Lỗi gửi nhắc hàng loạt",
        err instanceof ApiError ? err.detail : "Vui lòng thử lại."
      );
    } finally {
      setRemindingAll(false);
    }
  };

  const handleExportCsv = async () => {
    setExportingCsv(true);
    try {
      await downloadExportCsv();
      toast.success("Đã xuất báo cáo ngày", "Tệp CSV đã được tải xuống.");
    } catch (err) {
      toast.error(
        "Lỗi xuất báo cáo",
        err instanceof ApiError ? err.detail : "Không thể tải CSV."
      );
    } finally {
      setExportingCsv(false);
    }
  };

  const handleSnapshot = async () => {
    setSnapshotting(true);
    try {
      const res = await triggerSnapshot();
      toast.success(
        "Đã sao lưu Snapshot",
        res.message ?? "Đã xuất data/books.txt và data/loans.dat."
      );
    } catch (err) {
      toast.error(
        "Lỗi sao lưu",
        err instanceof ApiError ? err.detail : "Không thể xuất snapshot."
      );
    } finally {
      setSnapshotting(false);
    }
  };

  const todayLabel = new Intl.DateTimeFormat("vi-VN", {
    weekday: "long",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
  }).format(new Date());

  return (
    <div className="space-y-6">
      {/* Stitch Editorial Hero Header */}
      <section className="grid grid-cols-1 overflow-hidden rounded-md border border-[#DAC1BD] bg-[#FFF0F0] lg:grid-cols-12">
        <div className="flex flex-col justify-between gap-4 p-6 lg:col-span-8">
          <div className="flex flex-col gap-1">
            <h1 className="font-display text-[28px] font-bold leading-tight text-[#2E1417] lg:text-[40px] lg:leading-[48px]">
              Bảng điều khiển tổng quan
            </h1>
            <p className="text-sm text-[#544340]">
              {todayLabel} · Kho lưu hành trung tâm · Trung tâm Học liệu
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              loading={exportingCsv}
              onClick={() => void handleExportCsv()}
              icon={<Download className="h-4 w-4 text-[#544340]" />}
            >
              Xuất báo cáo ngày
            </Button>
            <Button
              variant="secondary"
              loading={snapshotting}
              onClick={() => void handleSnapshot()}
              icon={<DatabaseBackup className="h-4 w-4" />}
            >
              Snapshot .txt / .dat
            </Button>
            <Button
              variant="ghost"
              onClick={() => void loadAll()}
              aria-label="Làm mới dữ liệu"
              icon={<RefreshCw className="h-4 w-4" />}
            />
          </div>
        </div>

        <div className="h-40 min-h-[140px] border-t border-[#DAC1BD] lg:col-span-4 lg:h-auto lg:border-l lg:border-t-0">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src="https://lh3.googleusercontent.com/aida/ALJJyrAfyHzDsnL46Cm9etIbRXmwmPuj_KSmmPEXqpGtKMlb-5gp4OzsIsqUevY0D_e6b6JA3XMxWm1ZOm5X0B6lMuMfRCIr9KKMSVzrzgPpY71JuyQS0ktqTIpJjotGQt5pXwBs6avYlkJbzfjsw88imOEW_Cg6jaCBUVjKfYPjWj8l30PbKqNufsACJDQZauAzdOV4LLQgHAYyLgXZBy_B-ztu2Y6cZmSnZpZ02xXxRY3AWZa10uOBLbIJQ4-T6TCWUw"
            alt="Những cuốn sách xếp ngay ngắn trên bàn đọc thư viện"
            className="h-full w-full object-cover"
          />
        </div>
      </section>

      {errorMsg ? (
        <EmptyState
          icon={<Clock className="h-6 w-6" />}
          title="Không thể tải dữ liệu tổng quan"
          description={errorMsg}
          action={
            <Button variant="primary" onClick={() => void loadAll()}>
              Thử lại
            </Button>
          }
        />
      ) : loading || !stats ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div
              key={i}
              className="h-28 animate-pulse rounded-md border border-[#DAC1BD] bg-white p-5"
            />
          ))}
        </div>
      ) : (
        <>
          {/* 4 Stitch KPI Cards */}
          <section
            aria-label="Chỉ số vận hành trong ngày"
            className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
          >
            <article className="flex flex-col justify-between gap-3 rounded-md border border-[#DAC1BD] bg-white p-5">
              <header className="flex items-center justify-between gap-2">
                <h2 className="font-sans text-sm font-medium text-[#544340]">
                  Đang được mượn
                </h2>
                <BookOpen className="h-5 w-5 text-[#37608F]" aria-hidden="true" />
              </header>
              <div className="flex items-baseline justify-between gap-2">
                <span className="font-headline text-[28px] font-bold tabular-nums text-[#2E1417]">
                  {stats.active_loans.toLocaleString("vi-VN")}
                </span>
                <span className="text-xs font-medium tabular-nums text-[#1F6E4A]">
                  {stats.available_copies}/{stats.total_copies} bản sẵn sàng
                </span>
              </div>
            </article>

            <article className="flex flex-col justify-between gap-3 rounded-md border border-[#DAC1BD] bg-white p-5">
              <header className="flex items-center justify-between gap-2">
                <h2 className="font-sans text-sm font-medium text-[#544340]">
                  Tổng đầu sách &amp; Độc giả
                </h2>
                <Undo2 className="h-5 w-5 text-[#003A32]" aria-hidden="true" />
              </header>
              <div className="flex items-baseline justify-between gap-2">
                <span className="font-headline text-[28px] font-bold tabular-nums text-[#2E1417]">
                  {stats.total_books.toLocaleString("vi-VN")}
                </span>
                <span className="text-xs font-medium tabular-nums text-[#544340]">
                  {stats.total_members} thẻ độc giả
                </span>
              </div>
            </article>

            <article className="flex flex-col justify-between gap-3 rounded-md border border-[#DAC1BD] bg-white p-5">
              <header className="flex items-center justify-between gap-2">
                <h2 className="font-sans text-sm font-medium text-[#544340]">
                  Quá hạn cần nhắc
                </h2>
                <Clock className="h-5 w-5 text-[#BA1A1A]" aria-hidden="true" />
              </header>
              <div className="flex items-baseline justify-between gap-2">
                <span className="font-headline text-[28px] font-bold tabular-nums text-[#BA1A1A]">
                  {stats.overdue_loans.toLocaleString("vi-VN")}
                </span>
                <span className="text-xs font-medium tabular-nums text-[#BA1A1A]">
                  Phạt: {formatVnd((stats.estimated_fine ?? 0) + (stats.collected_fine ?? 0))}
                </span>
              </div>
            </article>

            <article className="flex flex-col justify-between gap-3 rounded-md border border-[#DAC1BD] bg-white p-5">
              <header className="flex items-center justify-between gap-2">
                <h2 className="font-sans text-sm font-medium text-[#544340]">
                  Đặt trước chờ nhận
                </h2>
                <BookmarkCheck className="h-5 w-5 text-[#5C1D13]" aria-hidden="true" />
              </header>
              <div className="flex items-baseline justify-between gap-2">
                <span className="font-headline text-[28px] font-bold tabular-nums text-[#2E1417]">
                  {stats.pending_loans.toLocaleString("vi-VN")}
                </span>
                <span className="text-xs font-medium text-[#544340]">
                  Chờ duyệt tại quầy
                </span>
              </div>
            </article>
          </section>

          {/* Stitch Asymmetric 8 / 4 Workspace */}
          <section className="grid grid-cols-1 items-start gap-6 xl:grid-cols-12">
            {/* Left 8 Cols: Recent Circulation Table */}
            <div className="flex min-w-0 flex-col gap-4 xl:col-span-8">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-headline text-[22px] font-bold text-[#2E1417]">
                  Hoạt động mượn trả gần đây
                </h2>

                <div
                  className="flex flex-wrap items-center gap-1.5"
                  role="tablist"
                  aria-label="Lọc theo trạng thái"
                >
                  {(
                    [
                      { key: "all", label: "Tất cả" },
                      { key: "active", label: "Đang mượn" },
                      { key: "overdue", label: "Quá hạn" },
                      { key: "returned", label: "Đã trả" },
                    ] as const
                  ).map((chip) => (
                    <button
                      key={chip.key}
                      type="button"
                      onClick={() => setFilter(chip.key)}
                      className={`cursor-pointer rounded-full px-3 py-1.5 text-xs font-medium transition-colors duration-100 ${
                        filter === chip.key
                          ? "bg-[#5C1D13] text-white"
                          : "border border-[#DAC1BD] bg-white text-[#544340] hover:bg-[#FFF0F0]"
                      }`}
                    >
                      {chip.label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="overflow-hidden rounded-md border border-[#DAC1BD] bg-white">
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[680px] border-collapse text-left">
                    <thead className="border-b border-[#DAC1BD] bg-[#FFF0F0]">
                      <tr>
                        <th className="px-4 py-3.5 text-xs font-medium uppercase tracking-wider text-[#544340]">
                          Đầu sách
                        </th>
                        <th className="px-4 py-3.5 text-xs font-medium uppercase tracking-wider text-[#544340]">
                          Độc giả
                        </th>
                        <th className="px-4 py-3.5 text-xs font-medium uppercase tracking-wider text-[#544340]">
                          Hạn trả
                        </th>
                        <th className="px-4 py-3.5 text-xs font-medium uppercase tracking-wider text-[#544340]">
                          Trạng thái
                        </th>
                        <th className="px-4 py-3.5 text-right text-xs font-medium uppercase tracking-wider text-[#544340]">
                          Thao tác
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#DAC1BD]">
                      {filteredLoans.length === 0 ? (
                        <tr>
                          <td
                            colSpan={5}
                            className="px-4 py-10 text-center text-sm text-[#544340]"
                          >
                            Chưa có giao dịch nào phù hợp bộ lọc.
                          </td>
                        </tr>
                      ) : (
                        filteredLoans.map((loan) => (
                          <tr
                            key={loan.loan_id}
                            className="transition-colors duration-100 hover:bg-[#FFF0F0]"
                          >
                            <td className="px-4 py-3.5">
                              <div className="text-[15px] font-medium text-[#2E1417]">
                                {loan.book_title ?? loan.book_id}
                              </div>
                              <div className="font-mono text-xs tabular-nums text-[#544340]">
                                {loan.book_id} · {loan.loan_id}
                              </div>
                            </td>
                            <td className="px-4 py-3.5">
                              <div className="text-sm text-[#2E1417]">
                                {loan.member_name ?? loan.member_id}
                              </div>
                              <div className="font-mono text-xs tabular-nums text-[#544340]">
                                {loan.member_id}
                              </div>
                            </td>
                            <td
                              className={`font-mono px-4 py-3.5 text-[13px] tabular-nums ${
                                isOverdue(loan)
                                  ? "text-[#BA1A1A]"
                                  : "text-[#2E1417]"
                              }`}
                            >
                              {formatDateVn(loan.due_date)}
                            </td>
                            <td className="px-4 py-3.5">
                              {isOverdue(loan) ? (
                                <Badge variant="danger">
                                  Quá hạn {loan.overdue_days ?? 0} ngày
                                </Badge>
                              ) : loan.status === "returned" ? (
                                <Badge variant="success">Đã trả</Badge>
                              ) : loan.status === "pending" ? (
                                <Badge variant="warning">Chờ duyệt</Badge>
                              ) : (
                                <Badge variant="primary">Đang mượn</Badge>
                              )}
                            </td>
                            <td className="px-4 py-3.5 text-right">
                              {loan.status === "active" ? (
                                <button
                                  type="button"
                                  disabled={busyLoanId === loan.loan_id}
                                  onClick={() => void handleQuickReturn(loan.loan_id)}
                                  className="cursor-pointer rounded-md border border-[#DAC1BD] bg-white px-3 py-1.5 text-xs font-medium text-[#2E1417] transition-colors hover:bg-[#FFE9E9] disabled:opacity-50"
                                >
                                  Trả sách
                                </button>
                              ) : loan.status === "pending" ? (
                                <button
                                  type="button"
                                  disabled={busyLoanId === loan.loan_id}
                                  onClick={() => void handleQuickApprove(loan.loan_id)}
                                  className="cursor-pointer rounded-md bg-[#FFF0F0] px-3 py-1.5 text-xs font-medium text-[#5C1D13] transition-colors hover:bg-[#FFE9E9] disabled:opacity-50"
                                >
                                  Duyệt giao
                                </button>
                              ) : (
                                <Link
                                  href="/admin/loans"
                                  className="rounded-md px-3 py-1.5 text-xs font-medium text-[#37608F] hover:bg-[#FFF0F0]"
                                >
                                  Xem phiếu
                                </Link>
                              )}
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            {/* Right 4 Cols: Alerts & Pickup Queue */}
            <div className="flex flex-col gap-6 xl:col-span-4">
              {/* Card 1: Overdue Reminders */}
              <article className="flex flex-col gap-4 rounded-md border border-[#DAC1BD] bg-white p-6">
                <header className="flex items-center justify-between gap-2">
                  <div>
                    <h2 className="font-sans text-lg font-bold text-[#2E1417]">
                      Cần gửi nhắc hạn
                    </h2>
                    <p className="text-sm text-[#544340]">
                      Phiếu quá hạn ưu tiên liên hệ
                    </p>
                  </div>
                  <Mail className="h-5 w-5 text-[#BA1A1A]" aria-hidden="true" />
                </header>

                {overdueLoans.length === 0 ? (
                  <p className="rounded-md bg-[#FFF8F7] px-3 py-4 text-center text-xs text-[#544340]">
                    Hiện không có phiếu mượn quá hạn.
                  </p>
                ) : (
                  <ul className="divide-y divide-[#DAC1BD]">
                    {overdueLoans.map((item) => (
                      <li
                        key={item.loan_id}
                        className="flex items-center justify-between gap-3 py-3"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-1.5">
                            <span className="truncate text-[15px] font-medium text-[#2E1417]">
                              {item.member_name ?? item.member_id}
                            </span>
                            {item.last_reminded_at ? (
                              <span className="shrink-0 rounded bg-[#D3F4E2] px-1.5 py-0.5 text-[10px] font-medium text-[#0B3B24]">
                                Đã nhắc
                              </span>
                            ) : null}
                          </div>
                          <div className="truncate text-xs text-[#544340]">
                            {item.book_title ?? item.book_id} · Quá{" "}
                            {item.overdue_days ?? 0} ngày
                          </div>
                          {item.member_email ? (
                            <div className="font-mono truncate text-[11px] text-[#87726F]">
                              {item.member_email}
                            </div>
                          ) : null}
                        </div>
                        <button
                          type="button"
                          disabled={remindingLoanId === item.loan_id}
                          onClick={() => void handleQuickRemind(item.loan_id)}
                          className="inline-flex shrink-0 cursor-pointer items-center gap-1 rounded-md border border-[#DAC1BD] bg-white px-2.5 py-1 text-xs font-medium text-[#5C1D13] transition-colors hover:bg-[#FFF0F0] disabled:opacity-50"
                        >
                          <Send className="h-3 w-3" aria-hidden="true" />
                          {remindingLoanId === item.loan_id ? "Đang gửi..." : "Gửi nhắc"}
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                <footer className="flex items-center justify-between gap-2 border-t border-[#DAC1BD] pt-3">
                  <Link
                    href="/admin/loans"
                    className="rounded-md px-2 py-1.5 text-xs font-medium text-[#37608F] hover:bg-[#FFF0F0]"
                  >
                    Xem tất cả
                  </Link>
                  <button
                    type="button"
                    disabled={remindingAll || stats.overdue_loans === 0}
                    onClick={() => void handleBulkRemind()}
                    className="inline-flex cursor-pointer items-center gap-1.5 rounded-md bg-[#5C1D13] px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-[#793327] disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                    {remindingAll
                      ? "Đang gửi..."
                      : `Gửi nhắc tất cả (${stats.overdue_loans})`}
                  </button>
                </footer>
              </article>

              {/* Card 2: Counter Pickup Queue */}
              <article className="flex flex-col gap-4 rounded-md border border-[#DAC1BD] bg-white p-6">
                <header className="flex items-center justify-between gap-2">
                  <div>
                    <h2 className="font-sans text-lg font-bold text-[#2E1417]">
                      Đặt trước chờ nhận
                    </h2>
                    <p className="text-sm text-[#544340]">
                      Yêu cầu đặt mượn từ Cổng độc giả
                    </p>
                  </div>
                  <Inbox className="h-5 w-5 text-[#37608F]" aria-hidden="true" />
                </header>

                {pendingLoans.length === 0 ? (
                  <p className="rounded-md bg-[#FFF8F7] px-3 py-4 text-center text-xs text-[#544340]">
                    Không có yêu cầu đặt trước nào đang chờ duyệt.
                  </p>
                ) : (
                  <ul className="divide-y divide-[#DAC1BD]">
                    {pendingLoans.map((item) => (
                      <li
                        key={item.loan_id}
                        className="flex items-center justify-between gap-3 py-3"
                      >
                        <div className="min-w-0">
                          <div className="truncate text-[15px] font-medium text-[#2E1417]">
                            {item.book_title ?? item.book_id}
                          </div>
                          <div className="font-mono truncate text-xs tabular-nums text-[#544340]">
                            {item.member_id} · {item.loan_id}
                          </div>
                        </div>
                        <button
                          type="button"
                          disabled={busyLoanId === item.loan_id}
                          onClick={() => void handleQuickApprove(item.loan_id)}
                          className="shrink-0 cursor-pointer rounded-md bg-[#FFF0F0] px-2.5 py-1 text-xs font-medium text-[#5C1D13] hover:bg-[#FFE9E9]"
                        >
                          Giao sách
                        </button>
                      </li>
                    ))}
                  </ul>
                )}

                <footer className="flex justify-end border-t border-[#DAC1BD] pt-3">
                  <Link
                    href="/admin/loans"
                    className="rounded-md px-3 py-1.5 text-sm font-medium text-[#37608F] hover:bg-[#FFF0F0]"
                  >
                    Xem toàn bộ ({stats.pending_loans})
                  </Link>
                </footer>
              </article>
            </div>
          </section>

          {/* Recharts Analytics */}
          <DashboardCharts
            dailyTrends={stats.daily_trends ?? []}
            categories={stats.categories ?? []}
          />
        </>
      )}
    </div>
  );
}
