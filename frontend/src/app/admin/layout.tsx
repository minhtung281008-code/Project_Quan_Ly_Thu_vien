"use client";

import React from "react";
import Link from "next/link";
import { ShieldAlert } from "lucide-react";
import { useAuth } from "@/components/providers/AuthProvider";
import { AdminSidebar } from "@/components/layout/AdminSidebar";
import { Button } from "@/components/ui/Button";

export default function AdminLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] p-6">
        <div className="w-full max-w-md space-y-4 rounded-2xl border border-[#E2E8F0] bg-white p-8 shadow-sm">
          <div className="h-6 w-1/2 animate-pulse rounded-lg bg-slate-200" />
          <div className="h-4 w-3/4 animate-pulse rounded-lg bg-slate-100" />
          <div className="h-11 w-full animate-pulse rounded-xl bg-slate-100" />
        </div>
      </div>
    );
  }

  if (!user || user.role !== "librarian") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] p-4">
        <div className="w-full max-w-md rounded-3xl border border-[#E2E8F0] bg-white p-8 text-center shadow-lg">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-red-50 text-[#DC2626]">
            <ShieldAlert className="h-7 w-7" aria-hidden="true" />
          </div>
          <h1 className="mt-5 text-xl font-extrabold text-[#1E293B]">
            Khu vực dành riêng cho Thủ thư
          </h1>
          <p className="mt-2 text-sm text-[#475569]">
            {user
              ? "Tài khoản Bạn đọc hiện tại không có quyền truy cập bảng điều khiển quản trị."
              : "Vui lòng đăng nhập bằng tài khoản Thủ thư để quản lý kho sách, bạn đọc và phiếu mượn."}
          </p>
          <div className="mt-6 flex flex-col gap-2.5 sm:flex-row sm:justify-center">
            <Link href="/login">
              <Button variant="primary" className="w-full sm:w-auto">
                Đăng nhập Thủ thư
              </Button>
            </Link>
            <Link href="/">
              <Button variant="outline" className="w-full sm:w-auto">
                Về Cổng Bạn đọc
              </Button>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F8FAFC]">
      <AdminSidebar />
      <div className="lg:pl-68">
        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          {children}
        </main>
      </div>
    </div>
  );
}
