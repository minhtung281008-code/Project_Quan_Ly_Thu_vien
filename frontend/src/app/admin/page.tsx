"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  BookMarked,
  Clock,
  DatabaseBackup,
  Download,
  RefreshCw,
  Users,
  Wallet,
} from "lucide-react";
import { ApiError, downloadExportCsv, getStats, triggerSnapshot } from "@/lib/api";
import { formatVnd } from "@/lib/format";
import type { DashboardStats } from "@/types/library";
import { useToast } from "@/components/providers/ToastProvider";
import { DashboardCharts } from "@/components/charts/DashboardCharts";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";

export default function AdminDashboardPage() {
  const toast = useToast();

  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [exportingCsv, setExportingCsv] = useState<boolean>(false);
  const [snapshotting, setSnapshotting] = useState<boolean>(false);

  const loadStats = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const data = await getStats();
      setStats(data);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải dữ liệu thống kê tổng quan.";
      setErrorMsg(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadStats();
  }, [loadStats]);

  const handleExportCsv = async () => {
    setExportingCsv(true);
    try {
      await downloadExportCsv();
      toast.success(
        "Đã xuất báo cáo CSV",
        "Tệp báo cáo thư viện đã được tải xuống máy của bạn."
      );
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Xuất báo cáo CSV thất bại.";
      toast.error("Lỗi xuất CSV", msg);
    } finally {
      setExportingCsv(false);
    }
  };

  const handleSnapshot = async () => {
    setSnapshotting(true);
    try {
      const result = await triggerSnapshot();
      toast.success(
        "Đã xuất Snapshot (.txt / .dat)",
        result.message ??
          "Dữ liệu đã được đồng bộ ra data/books.txt và data/loans.dat."
      );
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể xuất snapshot dữ liệu.";
      toast.error("Lỗi sao lưu Snapshot", msg);
    } finally {
      setSnapshotting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#1E293B] sm:text-3xl">
            Tổng quan Thư viện
          </h1>
          <p className="mt-1 text-sm text-[#475569]">
            Theo dõi chỉ số vận hành, biểu đồ mượn trả và xuất báo cáo định kỳ.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Button
            variant="outline"
            size="md"
            loading={exportingCsv}
            onClick={() => void handleExportCsv()}
            icon={<Download className="h-4 w-4" />}
          >
            Xuất báo cáo CSV
          </Button>
          <Button
            variant="secondary"
            size="md"
            loading={snapshotting}
            onClick={() => void handleSnapshot()}
            icon={<DatabaseBackup className="h-4 w-4" />}
          >
            Snapshot .txt / .dat
          </Button>
          <Button
            variant="primary"
            size="md"
            onClick={() => void loadStats()}
            icon={<RefreshCw className="h-4 w-4" />}
          >
            Làm mới
          </Button>
        </div>
      </div>

      {loading ? (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {Array.from({ length: 4 }).map((_, idx) => (
              <div
                key={idx}
                className="h-36 animate-pulse rounded-2xl border border-[#E2E8F0] bg-white p-5"
              />
            ))}
          </div>
          <div className="h-80 animate-pulse rounded-2xl border border-[#E2E8F0] bg-white" />
        </div>
      ) : errorMsg || !stats ? (
        <EmptyState
          icon={<RefreshCw className="h-6 w-6" />}
          title="Chưa thể tải thống kê Dashboard"
          description={errorMsg ?? "Dữ liệu thống kê hiện chưa sẵn sàng."}
          action={
            <Button variant="primary" onClick={() => void loadStats()}>
              Thử tải lại
            </Button>
          }
        />
      ) : (
        <>
          {/* 4 KPI Cards */}
          <section
            aria-label="Chỉ số tổng quan"
            className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
          >
            <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-2xs transition-shadow hover:shadow-md">
              <div className="flex items-center justify-between">
                <p className="text-xs font-bold uppercase tracking-wide text-[#475569]">
                  Đầu sách & Bản khả dụng
                </p>
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 text-[#2563EB]">
                  <BookMarked className="h-5 w-5" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-extrabold text-[#1E293B]">
                {stats.total_books}
              </p>
              <p className="mt-1.5 text-xs font-medium text-[#475569]">
                Khả dụng{" "}
                <span className="font-bold text-emerald-700">
                  {stats.available_copies}
                </span>{" "}
                / {stats.total_copies} bản sách
              </p>
            </div>

            <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-2xs transition-shadow hover:shadow-md">
              <div className="flex items-center justify-between">
                <p className="text-xs font-bold uppercase tracking-wide text-[#475569]">
                  Bạn đọc hoạt động
                </p>
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-600">
                  <Users className="h-5 w-5" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-extrabold text-[#1E293B]">
                {stats.total_members}
              </p>
              <p className="mt-1.5 text-xs font-medium text-[#475569]">
                Hồ sơ bạn đọc đang hoạt động
              </p>
            </div>

            <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-2xs transition-shadow hover:shadow-md">
              <div className="flex items-center justify-between">
                <p className="text-xs font-bold uppercase tracking-wide text-[#475569]">
                  Đang mượn / Quá hạn
                </p>
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-50 text-amber-600">
                  <Clock className="h-5 w-5" aria-hidden="true" />
                </span>
              </div>
              <div className="mt-3 flex items-baseline gap-2">
                <p className="text-3xl font-extrabold text-[#1E293B]">
                  {stats.active_loans}
                </p>
                <span className="text-sm font-bold text-[#DC2626]">
                  ({stats.overdue_loans} quá hạn)
                </span>
              </div>
              <p className="mt-1.5 text-xs font-medium text-[#475569]">
                Có{" "}
                <span className="font-bold text-[#EA580C]">
                  {stats.pending_loans}
                </span>{" "}
                yêu cầu chờ duyệt
              </p>
            </div>

            <div className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-2xs transition-shadow hover:shadow-md">
              <div className="flex items-center justify-between">
                <p className="text-xs font-bold uppercase tracking-wide text-[#475569]">
                  Tiền phạt thu & Dự kiến
                </p>
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-50 text-[#EA580C]">
                  <Wallet className="h-5 w-5" aria-hidden="true" />
                </span>
              </div>
              <p className="mt-3 text-3xl font-extrabold text-[#1E293B]">
                {formatVnd(stats.collected_fine)}
              </p>
              <p className="mt-1.5 text-xs font-medium text-[#475569]">
                Dự kiến quá hạn:{" "}
                <span className="font-bold text-[#DC2626]">
                  {formatVnd(stats.estimated_fine)}
                </span>
              </p>
            </div>
          </section>

          {/* Pending / Overdue Action Banner */}
          {stats.pending_loans > 0 || stats.overdue_loans > 0 ? (
            <div className="flex flex-col justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50/75 px-5 py-4 sm:flex-row sm:items-center">
              <div className="flex items-start gap-3">
                <AlertTriangle
                  className="mt-0.5 h-5 w-5 shrink-0 text-amber-700"
                  aria-hidden="true"
                />
                <div className="text-sm text-amber-950">
                  <p className="font-bold">Cần xử lý ngay hôm nay</p>
                  <p className="text-xs text-amber-900">
                    Hiện có {stats.pending_loans} yêu cầu đặt mượn đang chờ duyệt và{" "}
                    {stats.overdue_loans} phiếu mượn đã quá hạn.
                  </p>
                </div>
              </div>
              <Link href="/admin/loans">
                <Button
                  variant="accent"
                  size="sm"
                  icon={<ArrowRight className="h-4 w-4" />}
                >
                  Xử lý phiếu mượn
                </Button>
              </Link>
            </div>
          ) : null}

          {/* Charts */}
          <DashboardCharts
            dailyTrends={stats.daily_trends ?? []}
            categories={stats.categories ?? []}
          />
        </>
      )}
    </div>
  );
}
