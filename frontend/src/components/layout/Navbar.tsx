"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BookOpen,
  ClipboardList,
  LayoutDashboard,
  LogIn,
  LogOut,
  Menu,
  Presentation,
  UserCircle2,
  X,
} from "lucide-react";
import { useAuth } from "@/components/providers/AuthProvider";
import { useToast } from "@/components/providers/ToastProvider";
import { Button } from "@/components/ui/Button";

export function Navbar() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const toast = useToast();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    toast.info("Đã đăng xuất", "Hẹn gặp lại bạn tại LibraFlow.");
    setMobileOpen(false);
    router.push("/");
  };

  const navLinks = [
    { href: "/", label: "Tra cứu sách", icon: BookOpen, visible: true },
    {
      href: "/my-loans",
      label: "Phiếu mượn của tôi",
      icon: ClipboardList,
      visible: user?.role === "reader",
    },
    {
      href: "/admin",
      label: "Cổng Thủ thư",
      icon: LayoutDashboard,
      visible: user?.role === "librarian",
    },
    {
      href: "/demo",
      label: "Demo 5 phút",
      icon: Presentation,
      visible: user?.role === "librarian",
    },
  ].filter((item) => item.visible);

  return (
    <header className="glass-surface sticky top-0 z-40 border-b border-[#E2D9CE]">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="flex items-center gap-2.5 rounded-md py-1 pr-2 transition-opacity hover:opacity-90"
        >
          <span className="flex h-10 w-10 items-center justify-center rounded-md bg-[#6E2419] text-white">
            <BookOpen className="h-5 w-5" aria-hidden="true" />
          </span>
          <div className="leading-tight">
            <span className="font-headline block text-xl font-bold tracking-tight text-[#1E1916]">
              Thư Viện Số
            </span>
            <span className="block text-[11px] font-medium text-[#5C534C]">
              Trung tâm Học liệu
            </span>
          </div>
        </Link>

        {/* Desktop Nav */}
        <nav aria-label="Điều hướng chính" className="hidden items-center gap-1.5 md:flex">
          {navLinks.map((item) => {
            const Icon = item.icon;
            const isActive =
              item.href === "/"
                ? pathname === "/"
                : pathname.startsWith(item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`inline-flex min-h-[40px] cursor-pointer items-center gap-2 rounded-md px-3.5 py-2 text-sm font-medium transition-colors ${
                  isActive
                    ? "bg-[#6E2419] text-white"
                    : "text-[#5C534C] hover:bg-[#EAE3D9] hover:text-[#1E1916]"
                }`}
              >
                <Icon className="h-4 w-4" aria-hidden="true" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        {/* Desktop User Controls */}
        <div className="hidden items-center gap-3 md:flex">
          {user ? (
            <>
              <div className="flex items-center gap-2.5 rounded-md border border-[#E2D9CE] bg-white px-3 py-1.5">
                <UserCircle2 className="h-5 w-5 text-[#6E2419]" aria-hidden="true" />
                <div className="text-left leading-tight">
                  <p className="text-xs font-bold text-[#1E1916]">{user.full_name}</p>
                  <p className="text-[11px] font-medium text-[#5C534C]">
                    {user.role === "librarian" ? "Thủ thư" : `Bạn đọc ${user.member_id ?? ""}`}
                  </p>
                </div>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={handleLogout}
                icon={<LogOut className="h-4 w-4" />}
              >
                Đăng xuất
              </Button>
            </>
          ) : (
            <Link href="/login">
              <Button variant="primary" size="md" icon={<LogIn className="h-4 w-4" />}>
                Đăng nhập
              </Button>
            </Link>
          )}
        </div>

        {/* Mobile Menu Toggle */}
        <button
          type="button"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label={mobileOpen ? "Đóng menu" : "Mở menu"}
          aria-expanded={mobileOpen}
          className="inline-flex h-11 w-11 cursor-pointer items-center justify-center rounded-md border border-[#E2D9CE] bg-white text-[#1E1916] transition-colors hover:bg-[#F3EFE9] md:hidden"
        >
          {mobileOpen ? (
            <X className="h-5 w-5" aria-hidden="true" />
          ) : (
            <Menu className="h-5 w-5" aria-hidden="true" />
          )}
        </button>
      </div>

      {/* Mobile Dropdown */}
      {mobileOpen ? (
        <div className="border-t border-[#E2D9CE] bg-white px-4 py-4 md:hidden">
          <nav aria-label="Điều hướng di động" className="flex flex-col gap-1.5">
            {navLinks.map((item) => {
              const Icon = item.icon;
              const isActive =
                item.href === "/"
                  ? pathname === "/"
                  : pathname.startsWith(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`flex min-h-[44px] items-center gap-3 rounded-md px-3.5 py-2.5 text-sm font-semibold ${
                    isActive
                      ? "bg-[#6E2419] text-white"
                      : "text-[#5C534C] hover:bg-[#EAE3D9] hover:text-[#1E1916]"
                  }`}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="mt-4 border-t border-[#E2D9CE] pt-4">
            {user ? (
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate text-sm font-bold text-[#1E1916]">
                    {user.full_name}
                  </p>
                  <p className="text-xs text-[#5C534C]">
                    {user.role === "librarian" ? "Thủ thư" : `Bạn đọc ${user.member_id ?? ""}`}
                  </p>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleLogout}
                  icon={<LogOut className="h-4 w-4" />}
                >
                  Đăng xuất
                </Button>
              </div>
            ) : (
              <Link href="/login" onClick={() => setMobileOpen(false)} className="block">
                <Button
                  variant="primary"
                  size="md"
                  className="w-full"
                  icon={<LogIn className="h-4 w-4" />}
                >
                  Đăng nhập / Đăng ký
                </Button>
              </Link>
            )}
          </div>
        </div>
      ) : null}
    </header>
  );
}
