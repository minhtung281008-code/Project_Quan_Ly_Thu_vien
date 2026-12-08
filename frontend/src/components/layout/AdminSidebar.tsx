"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ArrowLeftRight,
  BookMarked,
  BookOpen,
  ExternalLink,
  LayoutDashboard,
  LogOut,
  Menu,
  Trash2,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/components/providers/AuthProvider";
import { useToast } from "@/components/providers/ToastProvider";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const ADMIN_NAV_ITEMS: NavItem[] = [
  { href: "/admin", label: "Tổng quan", icon: LayoutDashboard },
  { href: "/admin/books", label: "Quản lý Sách", icon: BookMarked },
  { href: "/admin/members", label: "Quản lý Bạn đọc", icon: Users },
  { href: "/admin/loans", label: "Mượn / Trả sách", icon: ArrowLeftRight },
  { href: "/admin/trash", label: "Thùng rác", icon: Trash2 },
];

export function AdminSidebar() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const toast = useToast();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    toast.info("Đã đăng xuất", "Phiên làm việc Thủ thư đã kết thúc.");
    router.push("/login");
  };

  const renderLinks = (onNavigate?: () => void) => (
    <nav aria-label="Điều hướng quản trị" className="flex flex-1 flex-col gap-1.5">
      {ADMIN_NAV_ITEMS.map((item) => {
        const Icon = item.icon;
        const active =
          item.href === "/admin"
            ? pathname === "/admin"
            : pathname.startsWith(item.href);

        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onNavigate}
            className={`flex min-h-[44px] cursor-pointer items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-semibold transition-all duration-150 ${
              active
                ? "bg-[#2563EB] text-white shadow-sm shadow-blue-600/25"
                : "text-[#475569] hover:bg-[#E9EFF8] hover:text-[#1E293B]"
            }`}
          >
            <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Mobile Top Bar */}
      <div className="glass-surface sticky top-0 z-30 flex h-16 items-center justify-between border-b border-[#E2E8F0] px-4 lg:hidden">
        <Link href="/admin" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#2563EB] text-white">
            <BookOpen className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="text-base font-extrabold text-[#1E293B]">
            LibraFlow Admin
          </span>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          aria-label="Mở thanh điều hướng"
          className="inline-flex h-11 w-11 cursor-pointer items-center justify-center rounded-xl border border-[#E2E8F0] bg-white text-[#1E293B]"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      {/* Desktop Sidebar */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-68 lg:flex-col lg:border-r lg:border-[#E2E8F0] lg:bg-white">
        <div className="flex h-18 items-center gap-3 border-b border-[#E2E8F0] px-5">
          <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#2563EB] text-white shadow-sm shadow-blue-600/25">
            <BookOpen className="h-5 w-5" aria-hidden="true" />
          </span>
          <div className="leading-tight">
            <p className="text-base font-extrabold tracking-tight text-[#1E293B]">
              LibraFlow
            </p>
            <p className="text-xs font-medium text-[#475569]">Cổng Thủ thư</p>
          </div>
        </div>

        <div className="flex flex-1 flex-col justify-between overflow-y-auto px-4 py-5">
          {renderLinks()}

          <div className="mt-6 space-y-2 border-t border-[#E2E8F0] pt-4">
            <Link
              href="/"
              className="flex min-h-[42px] cursor-pointer items-center gap-2.5 rounded-xl px-3.5 py-2 text-sm font-semibold text-[#475569] transition-colors hover:bg-slate-100 hover:text-[#1E293B]"
            >
              <ExternalLink className="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>Xem Cổng Bạn đọc</span>
            </Link>

            <div className="rounded-xl border border-[#E2E8F0] bg-[#F8FAFC] p-3">
              <p className="truncate text-sm font-bold text-[#1E293B]">
                {user?.full_name ?? "Thủ thư"}
              </p>
              <p className="truncate text-xs text-[#475569]">
                @{user?.username ?? "librarian"}
              </p>
              <button
                type="button"
                onClick={handleLogout}
                className="mt-3 flex min-h-[38px] w-full cursor-pointer items-center justify-center gap-2 rounded-lg border border-[#E2E8F0] bg-white px-3 text-xs font-semibold text-[#DC2626] transition-colors hover:bg-red-50"
              >
                <LogOut className="h-3.5 w-3.5" aria-hidden="true" />
                Đăng xuất
              </button>
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile Slide-Over Sidebar */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-slate-900/45 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col bg-white shadow-2xl">
            <div className="flex h-16 items-center justify-between border-b border-[#E2E8F0] px-5">
              <span className="text-base font-extrabold text-[#1E293B]">
                LibraFlow Admin
              </span>
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Đóng thanh điều hướng"
                className="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-xl text-[#475569] hover:bg-slate-100"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
            <div className="flex flex-1 flex-col justify-between overflow-y-auto px-4 py-5">
              {renderLinks(() => setMobileOpen(false))}
              <div className="mt-6 space-y-2 border-t border-[#E2E8F0] pt-4">
                <Link
                  href="/"
                  onClick={() => setMobileOpen(false)}
                  className="flex min-h-[44px] items-center gap-2.5 rounded-xl px-3.5 py-2 text-sm font-semibold text-[#475569] hover:bg-slate-100"
                >
                  <ExternalLink className="h-4 w-4" aria-hidden="true" />
                  Xem Cổng Bạn đọc
                </Link>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="flex min-h-[44px] w-full cursor-pointer items-center justify-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3 text-sm font-semibold text-[#DC2626]"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                  Đăng xuất
                </button>
              </div>
            </div>
          </aside>
        </div>
      ) : null}
    </>
  );
}
