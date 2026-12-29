"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Bell, Plus, Search, ShieldAlert } from "lucide-react";
import { getStats } from "@/lib/api";
import { useAuth } from "@/components/providers/AuthProvider";
import { AdminSidebar } from "@/components/layout/AdminSidebar";
import { Button } from "@/components/ui/Button";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const searchInputRef = useRef<HTMLInputElement | null>(null);
  const [quickSearch, setQuickSearch] = useState("");
  const [alertCount, setAlertCount] = useState(0);

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
        searchInputRef.current?.select();
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, []);

  useEffect(() => {
    if (!user || user.role !== "librarian") return;
    let cancelled = false;
    void getStats()
      .then((stats) => {
        if (!cancelled) {
          setAlertCount((stats.pending_loans || 0) + (stats.overdue_loans || 0));
        }
      })
      .catch(() => {
        // Keep badge hidden if stats fetch fails
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FAF8F5] p-6">
        <div className="w-full max-w-md space-y-4 rounded-lg border border-[#E2D9CE] bg-white p-8">
          <div className="h-6 w-1/2 animate-pulse rounded bg-[#EAE3D9]" />
          <div className="h-4 w-3/4 animate-pulse rounded bg-[#F3EFE9]" />
          <div className="h-11 w-full animate-pulse rounded bg-[#F3EFE9]" />
        </div>
      </div>
    );
  }

  if (!user || user.role !== "librarian") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FAF8F5] p-4">
        <div className="w-full max-w-md rounded-lg border border-[#E2D9CE] bg-white p-8 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-lg bg-[#FDECEB] text-[#B42318]">
            <ShieldAlert className="h-7 w-7" aria-hidden="true" />
          </div>
          <h1 className="font-headline mt-5 text-2xl font-bold text-[#1E1916]">
            Khu vực dành riêng cho Thủ thư
          </h1>
          <p className="mt-2 text-sm text-[#5C534C]">
            {user
              ? "Tài khoản Độc giả hiện tại không có quyền truy cập bảng điều khiển quản trị."
              : "Vui lòng đăng nhập bằng tài khoản Thủ thư để quản lý kho sách, độc giả và phiếu mượn."}
          </p>
          <div className="mt-6 flex flex-col gap-2.5 sm:flex-row sm:justify-center">
            <Link href="/login">
              <Button variant="primary" className="w-full sm:w-auto">
                Đăng nhập Thủ thư
              </Button>
            </Link>
            <Link href="/">
              <Button variant="outline" className="w-full sm:w-auto">
                Về Cổng độc giả
              </Button>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = quickSearch.trim();
    if (!q) {
      router.push("/admin/books");
      return;
    }
    if (/^DG\d*$/i.test(q)) {
      router.push(`/admin/members?q=${encodeURIComponent(q)}`);
      return;
    }
    router.push(`/admin/books?q=${encodeURIComponent(q)}`);
  };

  return (
    <div className="min-h-screen bg-[#FAF8F5]">
      <AdminSidebar />
      <div className="flex min-h-screen flex-col lg:pl-64">
        {/* Sticky Top Bar */}
        <header className="sticky top-0 z-20 hidden border-b border-[#E2D9CE] bg-[#FAF8F5] px-8 py-3.5 lg:flex lg:items-center lg:justify-between lg:gap-4">
          <form
            role="search"
            onSubmit={handleGlobalSearch}
            className="relative flex w-full max-w-xl items-center rounded-md border border-[#E2D9CE] bg-white transition-colors focus-within:border-[#6E2419]"
          >
            <Search
              className="pointer-events-none ml-3.5 h-4 w-4 text-[#7A6F66]"
              aria-hidden="true"
            />
            <input
              ref={searchInputRef}
              type="search"
              value={quickSearch}
              onChange={(e) => setQuickSearch(e.target.value)}
              aria-label="Tìm tên sách, mã sách hoặc mã độc giả"
              placeholder="Tìm tên sách, mã sách (VD: AIL303m) hoặc mã thẻ (VD: DG001)..."
              className="w-full border-0 bg-transparent py-2.5 pl-2.5 pr-12 text-sm text-[#1E1916] placeholder:text-[#7A6F66] focus:outline-none"
            />
            <span className="font-mono absolute right-2.5 rounded px-1.5 py-0.5 text-xs text-[#7A6F66]">
              Ctrl+K
            </span>
          </form>

          <div className="flex items-center gap-2.5">
            <Link
              href="/admin/loans"
              aria-label={
                alertCount > 0
                  ? `Có ${alertCount} phiếu chờ duyệt hoặc quá hạn`
                  : "Xem phiếu mượn"
              }
              className="relative inline-flex h-10 w-10 items-center justify-center rounded-md border border-[#E2D9CE] bg-white text-[#1E1916] transition-colors hover:bg-[#F3EFE9]"
            >
              <Bell className="h-4 w-4" aria-hidden="true" />
              {alertCount > 0 ? (
                <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-[#6E2419]" />
              ) : null}
            </Link>
            <Link href="/admin/loans">
              <Button variant="primary" icon={<Plus className="h-4 w-4" />}>
                Ghi nhận mượn sách
              </Button>
            </Link>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}
