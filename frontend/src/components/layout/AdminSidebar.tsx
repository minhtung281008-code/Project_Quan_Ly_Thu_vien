"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  ArrowLeftRight,
  BookMarked,
  BookOpen,
  ExternalLink,
  Globe,
  LayoutDashboard,
  LogOut,
  Menu,
  Presentation,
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
  { href: "/admin/loans", label: "Mượn & trả sách", icon: ArrowLeftRight },
  { href: "/admin/books", label: "Danh mục sách", icon: BookMarked },
  { href: "/admin/members", label: "Độc giả", icon: Users },
  { href: "/admin/trash", label: "Thùng rác", icon: Trash2 },
  { href: "/demo", label: "Demo 5 phút", icon: Presentation },
];

function getInitials(name?: string | null): string {
  if (!name) return "TT";
  const parts = name.trim().split(/\s+/).filter(Boolean);
  const first = parts[0] ?? "";
  const last = parts[parts.length - 1] ?? "";
  if (parts.length <= 1) return (first.slice(0, 2) || "TT").toUpperCase();
  return `${first.charAt(0)}${last.charAt(0)}`.toUpperCase();
}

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
    <nav aria-label="Điều hướng chính" className="flex flex-1 flex-col gap-1">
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
            aria-current={active ? "page" : undefined}
            className={`flex min-h-[42px] cursor-pointer items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium transition-colors duration-100 ${
              active
                ? "bg-[#6E2419] text-white"
                : "text-[#1E1916] hover:bg-[#EAE3D9]"
            }`}
          >
            <Icon
              className={`h-5 w-5 shrink-0 ${active ? "text-white" : "text-[#5C534C]"}`}
              aria-hidden="true"
            />
            <span>{item.label}</span>
          </Link>
        );
      })}
    </nav>
  );

  return (
    <>
      {/* Mobile Top Bar */}
      <div className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-[#E2D9CE] bg-[#FAF8F5] px-4 lg:hidden">
        <Link href="/admin" className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-md bg-[#6E2419] text-white">
            <BookOpen className="h-4 w-4" aria-hidden="true" />
          </span>
          <div className="leading-tight">
            <span className="font-headline block text-lg font-bold text-[#1E1916]">
              Thư Viện Số
            </span>
          </div>
        </Link>
        <button
          type="button"
          onClick={() => setMobileOpen(true)}
          aria-label="Mở menu điều hướng"
          className="inline-flex h-10 w-10 cursor-pointer items-center justify-center rounded-md border border-[#E2D9CE] bg-white text-[#1E1916]"
        >
          <Menu className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      {/* Desktop Persistent Left Sidebar */}
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-64 lg:flex-col lg:justify-between lg:border-r lg:border-[#E2D9CE] lg:bg-[#F3EFE9]">
        <div className="flex flex-col gap-8 p-6">
          {/* Brand Mark */}
          <Link href="/admin" className="flex items-center gap-3">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-md bg-[#6E2419] text-white">
              <BookOpen className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="flex flex-col">
              <span className="font-headline text-[22px] font-bold leading-tight text-[#1E1916]">
                Thư Viện Số
              </span>
              <span className="text-xs font-medium text-[#5C534C]">
                Trung tâm Học liệu
              </span>
            </div>
          </Link>

          {renderLinks()}
        </div>

        {/* Bottom Role Switcher & Librarian Profile */}
        <div className="flex flex-col gap-4 border-t border-[#E2D9CE] p-4">
          <Link
            href="/"
            className="flex items-center justify-between rounded-md border border-[#E2D9CE] bg-white px-3 py-2 text-xs font-medium text-[#234B6E] transition-colors hover:bg-[#EAE3D9]"
          >
            <span className="flex items-center gap-2">
              <Globe className="h-4 w-4" aria-hidden="true" />
              <span>Mở Cổng độc giả</span>
            </span>
            <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>

          <div className="flex items-center justify-between gap-2 px-1">
            <div className="flex min-w-0 items-center gap-3">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[#6E2419] text-xs font-medium text-[#F3E7E4]">
                {getInitials(user?.full_name)}
              </div>
              <div className="flex min-w-0 flex-col">
                <span className="truncate text-sm font-medium text-[#1E1916]">
                  {user?.full_name ?? "Thủ thư"}
                </span>
                <span className="truncate text-xs text-[#5C534C]">
                  Thủ thư · @{user?.username ?? "admin"}
                </span>
              </div>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              title="Đăng xuất"
              aria-label="Đăng xuất"
              className="inline-flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-md border border-[#E2D9CE] bg-white text-[#B42318] transition-colors hover:bg-[#FDECEB]"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Slide-Over Sidebar */}
      {mobileOpen ? (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-[#1E1916]/40 backdrop-blur-xs"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col justify-between bg-[#F3EFE9] shadow-2xl">
            <div className="p-5">
              <div className="mb-6 flex items-center justify-between border-b border-[#E2D9CE] pb-4">
                <span className="font-headline text-xl font-bold text-[#1E1916]">
                  Thư Viện Số
                </span>
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  aria-label="Đóng thanh điều hướng"
                  className="inline-flex h-9 w-9 cursor-pointer items-center justify-center rounded-md border border-[#E2D9CE] bg-white text-[#1E1916]"
                >
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </div>
              {renderLinks(() => setMobileOpen(false))}
            </div>
            <div className="space-y-3 border-t border-[#E2D9CE] p-4">
              <Link
                href="/"
                onClick={() => setMobileOpen(false)}
                className="flex items-center justify-between rounded-md border border-[#E2D9CE] bg-white px-3 py-2 text-xs font-medium text-[#234B6E]"
              >
                <span className="flex items-center gap-2">
                  <Globe className="h-4 w-4" aria-hidden="true" />
                  Mở Cổng độc giả
                </span>
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="flex min-h-[40px] w-full cursor-pointer items-center justify-center gap-2 rounded-md border border-[#E2D9CE] bg-white text-xs font-medium text-[#B42318] transition-colors hover:bg-[#FDECEB]"
              >
                <LogOut className="h-4 w-4" aria-hidden="true" />
                Đăng xuất
              </button>
            </div>
          </aside>
        </div>
      ) : null}
    </>
  );
}
