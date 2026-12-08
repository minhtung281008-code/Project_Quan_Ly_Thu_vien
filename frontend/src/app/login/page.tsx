"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  BookOpen,
  Lock,
  Mail,
  ShieldCheck,
  User,
  UserPlus,
} from "lucide-react";
import { ApiError } from "@/lib/api";
import { useAuth } from "@/components/providers/AuthProvider";
import { useToast } from "@/components/providers/ToastProvider";
import { Button } from "@/components/ui/Button";

type AuthTab = "login" | "register";

export default function LoginPage() {
  const router = useRouter();
  const { login, register } = useAuth();
  const toast = useToast();

  const [activeTab, setActiveTab] = useState<AuthTab>("login");
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Login fields
  const [loginUsername, setLoginUsername] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // Register fields
  const [regUsername, setRegUsername] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regFullName, setRegFullName] = useState("");
  const [regContact, setRegContact] = useState("");

  const handleLoginSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    if (!loginUsername.trim() || !loginPassword) {
      setErrorMessage("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.");
      return;
    }

    setSubmitting(true);
    try {
      const user = await login({
        username: loginUsername.trim(),
        password: loginPassword,
      });
      toast.success("Đăng nhập thành công", `Chào mừng ${user.full_name} trở lại.`);
      if (user.role === "librarian") {
        router.push("/admin");
      } else {
        router.push("/");
      }
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Đăng nhập thất bại. Vui lòng kiểm tra lại thông tin.";
      setErrorMessage(msg);
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegisterSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);

    if (
      !regUsername.trim() ||
      !regPassword ||
      !regFullName.trim() ||
      !regContact.trim()
    ) {
      setErrorMessage("Vui lòng điền đầy đủ tất cả các trường thông tin.");
      return;
    }

    if (regPassword.length < 6) {
      setErrorMessage("Mật khẩu phải có ít nhất 6 ký tự.");
      return;
    }

    setSubmitting(true);
    try {
      const user = await register({
        username: regUsername.trim(),
        password: regPassword,
        full_name: regFullName.trim(),
        contact: regContact.trim(),
      });
      toast.success(
        "Đăng ký tài khoản thành công",
        `Chào mừng ${user.full_name} đến với LibraFlow.`
      );
      router.push("/");
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tạo tài khoản. Vui lòng thử lại.";
      setErrorMessage(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#F8FAFC] via-[#EFF6FF] to-[#F8FAFC] px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-5xl">
        <div className="mb-8 flex items-center justify-between">
          <Link
            href="/"
            className="inline-flex min-h-[44px] cursor-pointer items-center gap-2 rounded-xl px-3 text-sm font-semibold text-[#475569] transition-colors hover:bg-white/80 hover:text-[#1E293B]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Quay lại kho sách
          </Link>
        </div>

        <div className="grid items-stretch gap-8 lg:grid-cols-12">
          {/* Left editorial panel */}
          <section className="flex flex-col justify-between rounded-3xl bg-[#2563EB] p-8 text-white shadow-xl shadow-blue-900/15 lg:col-span-5">
            <div>
              <div className="inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-white/15 backdrop-blur-xs">
                <BookOpen className="h-6 w-6 text-white" aria-hidden="true" />
              </div>
              <h1 className="mt-6 text-2xl font-extrabold tracking-tight sm:text-3xl">
                LibraFlow — Cổng tri thức số
              </h1>
              <p className="mt-3 text-sm leading-relaxed text-blue-100">
                Đăng nhập để đặt mượn sách trực tuyến, theo dõi hạn trả và gia hạn
                nhanh chóng, hoặc truy cập bảng điều khiển dành cho Thủ thư.
              </p>
            </div>

            <div className="mt-8 space-y-4 rounded-2xl bg-white/10 p-5 backdrop-blur-xs">
              <div className="flex items-start gap-3">
                <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-blue-100" aria-hidden="true" />
                <div>
                  <p className="text-sm font-bold text-white">Phân quyền rõ ràng</p>
                  <p className="mt-0.5 text-xs text-blue-100">
                    Tài khoản Bạn đọc tự động liên kết hồ sơ mượn trả cá nhân.
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <UserPlus className="mt-0.5 h-5 w-5 shrink-0 text-blue-100" aria-hidden="true" />
                <div>
                  <p className="text-sm font-bold text-white">Đăng ký nhanh chóng</p>
                  <p className="mt-0.5 text-xs text-blue-100">
                    Bạn đọc mới có thể tạo tài khoản ngay và gửi yêu cầu đặt mượn trong
                    vài giây.
                  </p>
                </div>
              </div>
            </div>
          </section>

          {/* Right auth card */}
          <section className="rounded-3xl border border-[#E2E8F0] bg-white p-6 shadow-xl shadow-slate-900/5 sm:p-8 lg:col-span-7">
            <div
              role="tablist"
              aria-label="Chọn chế độ xác thực"
              className="grid grid-cols-2 gap-1.5 rounded-2xl bg-[#E9EFF8] p-1.5"
            >
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === "login"}
                onClick={() => {
                  setActiveTab("login");
                  setErrorMessage(null);
                }}
                className={`min-h-[44px] cursor-pointer rounded-xl px-4 py-2 text-sm font-bold transition-all duration-150 ${
                  activeTab === "login"
                    ? "bg-white text-[#2563EB] shadow-xs"
                    : "text-[#475569] hover:text-[#1E293B]"
                }`}
              >
                Đăng nhập
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === "register"}
                onClick={() => {
                  setActiveTab("register");
                  setErrorMessage(null);
                }}
                className={`min-h-[44px] cursor-pointer rounded-xl px-4 py-2 text-sm font-bold transition-all duration-150 ${
                  activeTab === "register"
                    ? "bg-white text-[#2563EB] shadow-xs"
                    : "text-[#475569] hover:text-[#1E293B]"
                }`}
              >
                Đăng ký Bạn đọc
              </button>
            </div>

            {errorMessage ? (
              <div
                role="alert"
                className="mt-5 flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-800"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" aria-hidden="true" />
                <span>{errorMessage}</span>
              </div>
            ) : null}

            {activeTab === "login" ? (
              <form onSubmit={handleLoginSubmit} className="mt-6 space-y-5" noValidate>
                <div>
                  <label
                    htmlFor="login-username"
                    className="block text-sm font-semibold text-[#1E293B]"
                  >
                    Tên đăng nhập
                  </label>
                  <div className="relative mt-1.5">
                    <User
                      className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#475569]"
                      aria-hidden="true"
                    />
                    <input
                      id="login-username"
                      name="username"
                      type="text"
                      autoComplete="username"
                      required
                      value={loginUsername}
                      onChange={(e) => setLoginUsername(e.target.value)}
                      placeholder="Nhập tên tài khoản"
                      className="min-h-[44px] w-full rounded-xl border border-[#CBD5E1] bg-white py-2.5 pr-4 pl-10 text-sm text-[#1E293B] placeholder:text-slate-400 transition-colors focus:border-[#2563EB] focus:outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="login-password"
                    className="block text-sm font-semibold text-[#1E293B]"
                  >
                    Mật khẩu
                  </label>
                  <div className="relative mt-1.5">
                    <Lock
                      className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#475569]"
                      aria-hidden="true"
                    />
                    <input
                      id="login-password"
                      name="password"
                      type="password"
                      autoComplete="current-password"
                      required
                      value={loginPassword}
                      onChange={(e) => setLoginPassword(e.target.value)}
                      placeholder="Nhập mật khẩu"
                      className="min-h-[44px] w-full rounded-xl border border-[#CBD5E1] bg-white py-2.5 pr-4 pl-10 text-sm text-[#1E293B] placeholder:text-slate-400 transition-colors focus:border-[#2563EB] focus:outline-none"
                    />
                  </div>
                </div>

                <Button
                  type="submit"
                  variant="primary"
                  size="lg"
                  loading={submitting}
                  className="w-full"
                >
                  Đăng nhập vào hệ thống
                </Button>

                <p className="text-center text-xs text-[#475569]">
                  Chưa có tài khoản Bạn đọc?{" "}
                  <button
                    type="button"
                    onClick={() => {
                      setActiveTab("register");
                      setErrorMessage(null);
                    }}
                    className="cursor-pointer font-bold text-[#2563EB] hover:underline"
                  >
                    Đăng ký ngay
                  </button>
                </p>
              </form>
            ) : (
              <form onSubmit={handleRegisterSubmit} className="mt-6 space-y-4" noValidate>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="reg-fullname"
                      className="block text-sm font-semibold text-[#1E293B]"
                    >
                      Họ và tên
                    </label>
                    <input
                      id="reg-fullname"
                      name="full_name"
                      type="text"
                      autoComplete="name"
                      required
                      value={regFullName}
                      onChange={(e) => setRegFullName(e.target.value)}
                      placeholder="Nguyễn Văn A"
                      className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm text-[#1E293B] placeholder:text-slate-400 focus:border-[#2563EB] focus:outline-none"
                    />
                  </div>

                  <div>
                    <label
                      htmlFor="reg-username"
                      className="block text-sm font-semibold text-[#1E293B]"
                    >
                      Tên đăng nhập
                    </label>
                    <input
                      id="reg-username"
                      name="username"
                      type="text"
                      autoComplete="username"
                      required
                      value={regUsername}
                      onChange={(e) => setRegUsername(e.target.value)}
                      placeholder="nguyenvana"
                      className="mt-1.5 min-h-[44px] w-full rounded-xl border border-[#CBD5E1] bg-white px-3.5 py-2.5 text-sm text-[#1E293B] placeholder:text-slate-400 focus:border-[#2563EB] focus:outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="reg-contact"
                    className="block text-sm font-semibold text-[#1E293B]"
                  >
                    Email hoặc Số điện thoại liên hệ
                  </label>
                  <div className="relative mt-1.5">
                    <Mail
                      className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#475569]"
                      aria-hidden="true"
                    />
                    <input
                      id="reg-contact"
                      name="contact"
                      type="text"
                      autoComplete="email"
                      required
                      value={regContact}
                      onChange={(e) => setRegContact(e.target.value)}
                      placeholder="ban.doc@example.com"
                      className="min-h-[44px] w-full rounded-xl border border-[#CBD5E1] bg-white py-2.5 pr-4 pl-10 text-sm text-[#1E293B] placeholder:text-slate-400 focus:border-[#2563EB] focus:outline-none"
                    />
                  </div>
                </div>

                <div>
                  <label
                    htmlFor="reg-password"
                    className="block text-sm font-semibold text-[#1E293B]"
                  >
                    Mật khẩu
                  </label>
                  <div className="relative mt-1.5">
                    <Lock
                      className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#475569]"
                      aria-hidden="true"
                    />
                    <input
                      id="reg-password"
                      name="password"
                      type="password"
                      autoComplete="new-password"
                      required
                      value={regPassword}
                      onChange={(e) => setRegPassword(e.target.value)}
                      placeholder="Tối thiểu 6 ký tự"
                      className="min-h-[44px] w-full rounded-xl border border-[#CBD5E1] bg-white py-2.5 pr-4 pl-10 text-sm text-[#1E293B] placeholder:text-slate-400 focus:border-[#2563EB] focus:outline-none"
                    />
                  </div>
                </div>

                <Button
                  type="submit"
                  variant="accent"
                  size="lg"
                  loading={submitting}
                  className="w-full"
                >
                  Tạo tài khoản Bạn đọc
                </Button>
              </form>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
