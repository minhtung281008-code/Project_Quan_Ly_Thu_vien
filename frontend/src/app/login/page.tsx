"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  BookOpen,
  Info,
  KeyRound,
  Lock,
  Mail,
  MailCheck,
  ShieldCheck,
  User,
  UserPlus,
} from "lucide-react";
import {
  ApiError,
  requestLoginOtp,
  requestRegisterOtp,
} from "@/lib/api";
import { useAuth } from "@/components/providers/AuthProvider";
import { useToast } from "@/components/providers/ToastProvider";
import { Button } from "@/components/ui/Button";
import type { AuthUser, OtpSentResponse } from "@/types/library";

type AuthTab = "login" | "register";
type LoginMethod = "password" | "otp";
type FlowStep = "form" | "code";

const INPUT_CLASS =
  "min-h-[44px] w-full rounded-md border border-[#E2D9CE] bg-white py-2.5 text-sm text-[#1E1916] placeholder:text-[#7A6F66] transition-colors focus:border-[#6E2419] focus:outline-none";

const GMAIL_HINT = "ten.ban@gmail.com";

interface FieldProps {
  id: string;
  label: string;
  type?: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  autoComplete?: string;
  icon?: React.ReactNode;
  inputMode?: "text" | "email" | "numeric";
}

function Field({
  id,
  label,
  type = "text",
  value,
  onChange,
  placeholder,
  autoComplete,
  icon,
  inputMode,
}: FieldProps) {
  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-[#1E1916]">
        {label}
      </label>
      <div className="relative mt-1.5">
        {icon ? (
          <span
            className="pointer-events-none absolute top-1/2 left-3.5 -translate-y-1/2 text-[#5C534C]"
            aria-hidden="true"
          >
            {icon}
          </span>
        ) : null}
        <input
          id={id}
          name={id}
          type={type}
          inputMode={inputMode}
          autoComplete={autoComplete}
          required
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className={`${INPUT_CLASS} ${icon ? "pr-4 pl-10" : "px-3.5"}`}
        />
      </div>
    </div>
  );
}

interface OtpStepProps {
  email: string;
  info: OtpSentResponse;
  submitting: boolean;
  confirmLabel: string;
  onConfirm: (code: string) => Promise<void>;
  onResend: () => Promise<void>;
  onBack: () => void;
}

function OtpStep({
  email,
  info,
  submitting,
  confirmLabel,
  onConfirm,
  onResend,
  onBack,
}: OtpStepProps) {
  const [code, setCode] = useState("");
  const [cooldown, setCooldown] = useState(info.resend_after);
  const [resending, setResending] = useState(false);

  useEffect(() => {
    setCooldown(info.resend_after);
  }, [info]);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = window.setTimeout(() => setCooldown((c) => c - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [cooldown]);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    await onConfirm(code);
  };

  const handleResend = async () => {
    setResending(true);
    try {
      await onResend();
      setCode("");
    } finally {
      setResending(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="mt-6 space-y-5" noValidate>
      <div className="flex items-start gap-3 rounded-md border border-[#E2D9CE] bg-[#F3EFE9] p-4">
        <MailCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#6E2419]" aria-hidden="true" />
        <div className="text-sm text-[#1E1916]">
          <p className="font-medium">Kiểm tra hộp thư của bạn</p>
          <p className="mt-0.5 text-[#5C534C]">
            Mã gồm 6 chữ số đã được gửi tới <strong>{email}</strong>. Mã có hiệu lực{" "}
            {Math.round(info.expires_in / 60)} phút.
          </p>
        </div>
      </div>

      {info.delivery === "console" ? (
        <div
          role="note"
          className="flex items-start gap-2.5 rounded-md border border-[#8A5A10]/25 bg-[#FBF1DE] px-4 py-3 text-xs text-[#5C3B07]"
        >
          <Info className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            Máy chủ chưa cấu hình SMTP Gmail nên email chưa được gửi thật. Ở môi trường phát
            triển, mã OTP được in ra console của Backend.
          </span>
        </div>
      ) : null}

      <div>
        <label htmlFor="otp-code" className="block text-sm font-medium text-[#1E1916]">
          Mã OTP
        </label>
        <div className="relative mt-1.5">
          <KeyRound
            className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#5C534C]"
            aria-hidden="true"
          />
          <input
            id="otp-code"
            name="otp"
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={6}
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
            placeholder="••••••"
            className={`${INPUT_CLASS} font-mono pr-4 pl-10 text-lg tracking-[0.5em]`}
          />
        </div>
      </div>

      <Button
        type="submit"
        variant="primary"
        size="lg"
        loading={submitting}
        disabled={code.length !== 6}
        className="w-full"
      >
        {confirmLabel}
      </Button>

      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[#5C534C]">
        <button
          type="button"
          onClick={onBack}
          className="cursor-pointer font-medium text-[#234B6E] hover:underline"
        >
          Đổi thông tin / email
        </button>
        <button
          type="button"
          disabled={cooldown > 0 || resending}
          onClick={() => void handleResend()}
          className="cursor-pointer font-medium text-[#6E2419] hover:underline disabled:cursor-not-allowed disabled:text-[#7A6F66] disabled:no-underline"
        >
          {cooldown > 0 ? `Gửi lại mã sau ${cooldown}s` : "Gửi lại mã OTP"}
        </button>
      </div>
    </form>
  );
}

function redirectFor(user: AuthUser): string {
  return user.role === "librarian" ? "/admin" : "/";
}

export default function LoginPage() {
  const router = useRouter();
  const { login, verifyLoginOtp, verifyRegisterOtp } = useAuth();
  const toast = useToast();

  const [activeTab, setActiveTab] = useState<AuthTab>("login");
  const [loginMethod, setLoginMethod] = useState<LoginMethod>("password");
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Password login
  const [loginUsername, setLoginUsername] = useState("");
  const [loginPassword, setLoginPassword] = useState("");

  // OTP login
  const [otpLoginEmail, setOtpLoginEmail] = useState("");
  const [otpLoginStep, setOtpLoginStep] = useState<FlowStep>("form");
  const [otpLoginInfo, setOtpLoginInfo] = useState<OtpSentResponse | null>(null);

  // Registration
  const [regUsername, setRegUsername] = useState("");
  const [regPassword, setRegPassword] = useState("");
  const [regFullName, setRegFullName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regStep, setRegStep] = useState<FlowStep>("form");
  const [regInfo, setRegInfo] = useState<OtpSentResponse | null>(null);

  const fail = useCallback((err: unknown, fallback: string) => {
    setErrorMessage(err instanceof ApiError ? err.detail : fallback);
  }, []);

  const switchTab = (tab: AuthTab) => {
    setActiveTab(tab);
    setErrorMessage(null);
  };

  const finishLogin = (user: AuthUser, title: string) => {
    toast.success(title, `Chào mừng ${user.full_name} đến với Thư Viện Số.`);
    router.push(redirectFor(user));
  };

  const handlePasswordLogin = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    if (!loginUsername.trim() || !loginPassword) {
      setErrorMessage("Vui lòng nhập tên đăng nhập (hoặc Gmail) và mật khẩu.");
      return;
    }
    setSubmitting(true);
    try {
      const user = await login({ username: loginUsername.trim(), password: loginPassword });
      finishLogin(user, "Đăng nhập thành công");
    } catch (err) {
      fail(err, "Đăng nhập thất bại. Vui lòng kiểm tra lại thông tin.");
    } finally {
      setSubmitting(false);
    }
  };

  const sendLoginOtp = async (): Promise<void> => {
    const info = await requestLoginOtp(otpLoginEmail.trim());
    setOtpLoginInfo(info);
    setOtpLoginStep("code");
    toast.info("Đã gửi mã OTP", info.message);
  };

  const handleLoginOtpRequest = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    if (!otpLoginEmail.trim()) {
      setErrorMessage("Vui lòng nhập địa chỉ Gmail đã đăng ký.");
      return;
    }
    setSubmitting(true);
    try {
      await sendLoginOtp();
    } catch (err) {
      fail(err, "Không thể gửi mã OTP. Vui lòng thử lại.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleLoginOtpConfirm = async (code: string) => {
    setErrorMessage(null);
    setSubmitting(true);
    try {
      const user = await verifyLoginOtp({ email: otpLoginEmail.trim(), otp: code });
      finishLogin(user, "Đăng nhập bằng OTP thành công");
    } catch (err) {
      fail(err, "Xác thực OTP thất bại.");
    } finally {
      setSubmitting(false);
    }
  };

  const sendRegisterOtp = async (): Promise<void> => {
    const info = await requestRegisterOtp({
      username: regUsername.trim(),
      password: regPassword,
      full_name: regFullName.trim(),
      email: regEmail.trim(),
    });
    setRegInfo(info);
    setRegStep("code");
    toast.info("Đã gửi mã OTP", info.message);
  };

  const handleRegisterRequest = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setErrorMessage(null);
    if (!regUsername.trim() || !regPassword || !regFullName.trim() || !regEmail.trim()) {
      setErrorMessage("Vui lòng điền đầy đủ tất cả các trường thông tin.");
      return;
    }
    if (regPassword.length < 6) {
      setErrorMessage("Mật khẩu phải có ít nhất 6 ký tự.");
      return;
    }
    setSubmitting(true);
    try {
      await sendRegisterOtp();
    } catch (err) {
      fail(err, "Không thể gửi mã OTP. Vui lòng thử lại.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegisterConfirm = async (code: string) => {
    setErrorMessage(null);
    setSubmitting(true);
    try {
      const user = await verifyRegisterOtp({ email: regEmail.trim(), otp: code });
      finishLogin(user, "Đăng ký tài khoản thành công");
    } catch (err) {
      fail(err, "Xác thực OTP thất bại.");
    } finally {
      setSubmitting(false);
    }
  };

  const tabClass = (tab: AuthTab) =>
    `min-h-[44px] cursor-pointer rounded-md px-4 py-2 text-sm font-medium transition-colors duration-100 ${
      activeTab === tab
        ? "bg-white text-[#6E2419] shadow-xs"
        : "text-[#5C534C] hover:text-[#1E1916]"
    }`;

  const methodClass = (method: LoginMethod) =>
    `min-h-[38px] cursor-pointer rounded-md px-3 py-1.5 text-xs font-medium transition-colors duration-100 ${
      loginMethod === method
        ? "bg-[#6E2419] text-white"
        : "border border-[#E2D9CE] bg-white text-[#5C534C] hover:bg-[#F3EFE9]"
    }`;

  return (
    <div className="min-h-screen bg-[#FAF8F5] px-4 py-8 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-5xl">
        <div className="mb-8 flex items-center justify-between">
          <Link
            href="/"
            className="inline-flex min-h-[44px] cursor-pointer items-center gap-2 rounded-md px-3 text-sm font-medium text-[#5C534C] transition-colors hover:bg-[#EAE3D9] hover:text-[#1E1916]"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Quay lại kho sách
          </Link>
        </div>

        <div className="grid items-stretch gap-8 lg:grid-cols-12">
          {/* Left editorial panel */}
          <section className="flex flex-col justify-between rounded-lg bg-[#6E2419] p-8 text-white lg:col-span-5">
            <div>
              <div className="inline-flex h-12 w-12 items-center justify-center rounded-md bg-white/15">
                <BookOpen className="h-6 w-6 text-white" aria-hidden="true" />
              </div>
              <h1 className="font-display mt-6 text-3xl font-bold leading-tight">
                Thư Viện Số — Cổng tri thức
              </h1>
              <p className="mt-3 text-sm leading-relaxed text-[#F3E7E4]">
                Đăng nhập để đặt mượn sách trực tuyến, theo dõi hạn trả và gia hạn nhanh chóng,
                hoặc truy cập bảng điều khiển dành cho Thủ thư.
              </p>
            </div>

            <div className="mt-8 space-y-4 rounded-md bg-white/10 p-5">
              <div className="flex items-start gap-3">
                <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#F3E7E4]" aria-hidden="true" />
                <div>
                  <p className="text-sm font-medium text-white">Xác thực OTP qua Gmail</p>
                  <p className="mt-0.5 text-xs text-[#F3E7E4]">
                    Mỗi tài khoản Bạn đọc mới phải xác nhận email bằng mã gồm 6 chữ số.
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <UserPlus className="mt-0.5 h-5 w-5 shrink-0 text-[#F3E7E4]" aria-hidden="true" />
                <div>
                  <p className="text-sm font-medium text-white">Đăng nhập linh hoạt</p>
                  <p className="mt-0.5 text-xs text-[#F3E7E4]">
                    Dùng tên đăng nhập hoặc Gmail, kèm mật khẩu hoặc mã OTP một lần.
                  </p>
                </div>
              </div>
            </div>
          </section>

          {/* Right auth card */}
          <section className="rounded-lg border border-[#E2D9CE] bg-white p-6 sm:p-8 lg:col-span-7">
            <div
              role="tablist"
              aria-label="Chọn chế độ xác thực"
              className="grid grid-cols-2 gap-1.5 rounded-md bg-[#F3EFE9] p-1.5"
            >
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === "login"}
                onClick={() => switchTab("login")}
                className={tabClass("login")}
              >
                Đăng nhập
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === "register"}
                onClick={() => switchTab("register")}
                className={tabClass("register")}
              >
                Đăng ký Bạn đọc
              </button>
            </div>

            {errorMessage ? (
              <div
                role="alert"
                className="mt-5 flex items-start gap-2.5 rounded-md border border-[#B42318]/25 bg-[#FDECEB] px-4 py-3 text-sm text-[#B42318]"
              >
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{errorMessage}</span>
              </div>
            ) : null}

            {activeTab === "login" ? (
              <>
                <div
                  role="group"
                  aria-label="Phương thức đăng nhập"
                  className="mt-5 flex flex-wrap gap-2"
                >
                  <button
                    type="button"
                    onClick={() => {
                      setLoginMethod("password");
                      setErrorMessage(null);
                    }}
                    className={methodClass("password")}
                  >
                    Mật khẩu
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setLoginMethod("otp");
                      setErrorMessage(null);
                    }}
                    className={methodClass("otp")}
                  >
                    Mã OTP qua Gmail
                  </button>
                </div>

                {loginMethod === "password" ? (
                  <form onSubmit={handlePasswordLogin} className="mt-5 space-y-5" noValidate>
                    <Field
                      id="login-username"
                      label="Tên đăng nhập hoặc Gmail"
                      value={loginUsername}
                      onChange={setLoginUsername}
                      placeholder={`Tên tài khoản hoặc ${GMAIL_HINT}`}
                      autoComplete="username"
                      icon={<User className="h-4 w-4" />}
                    />
                    <Field
                      id="login-password"
                      label="Mật khẩu"
                      type="password"
                      value={loginPassword}
                      onChange={setLoginPassword}
                      placeholder="Nhập mật khẩu"
                      autoComplete="current-password"
                      icon={<Lock className="h-4 w-4" />}
                    />
                    <Button
                      type="submit"
                      variant="primary"
                      size="lg"
                      loading={submitting}
                      className="w-full"
                    >
                      Đăng nhập vào hệ thống
                    </Button>
                  </form>
                ) : otpLoginStep === "form" || !otpLoginInfo ? (
                  <form onSubmit={handleLoginOtpRequest} className="mt-5 space-y-5" noValidate>
                    <Field
                      id="otp-login-email"
                      label="Gmail đã đăng ký"
                      type="email"
                      inputMode="email"
                      value={otpLoginEmail}
                      onChange={setOtpLoginEmail}
                      placeholder={GMAIL_HINT}
                      autoComplete="email"
                      icon={<Mail className="h-4 w-4" />}
                    />
                    <Button
                      type="submit"
                      variant="primary"
                      size="lg"
                      loading={submitting}
                      className="w-full"
                    >
                      Gửi mã OTP tới Gmail
                    </Button>
                  </form>
                ) : (
                  <OtpStep
                    email={otpLoginEmail.trim()}
                    info={otpLoginInfo}
                    submitting={submitting}
                    confirmLabel="Xác nhận & đăng nhập"
                    onConfirm={handleLoginOtpConfirm}
                    onResend={async () => {
                      setErrorMessage(null);
                      try {
                        await sendLoginOtp();
                      } catch (err) {
                        fail(err, "Không thể gửi lại mã OTP.");
                      }
                    }}
                    onBack={() => {
                      setOtpLoginStep("form");
                      setErrorMessage(null);
                    }}
                  />
                )}

                <p className="mt-5 text-center text-xs text-[#5C534C]">
                  Chưa có tài khoản Bạn đọc?{" "}
                  <button
                    type="button"
                    onClick={() => switchTab("register")}
                    className="cursor-pointer font-medium text-[#6E2419] hover:underline"
                  >
                    Đăng ký ngay
                  </button>
                </p>
              </>
            ) : regStep === "form" || !regInfo ? (
              <form onSubmit={handleRegisterRequest} className="mt-6 space-y-4" noValidate>
                <div className="grid gap-4 sm:grid-cols-2">
                  <Field
                    id="reg-fullname"
                    label="Họ và tên"
                    value={regFullName}
                    onChange={setRegFullName}
                    placeholder="Nguyễn Văn A"
                    autoComplete="name"
                  />
                  <Field
                    id="reg-username"
                    label="Tên đăng nhập"
                    value={regUsername}
                    onChange={setRegUsername}
                    placeholder="nguyenvana"
                    autoComplete="username"
                  />
                </div>
                <Field
                  id="reg-email"
                  label="Gmail (nhận mã OTP xác thực)"
                  type="email"
                  inputMode="email"
                  value={regEmail}
                  onChange={setRegEmail}
                  placeholder={GMAIL_HINT}
                  autoComplete="email"
                  icon={<Mail className="h-4 w-4" />}
                />
                <Field
                  id="reg-password"
                  label="Mật khẩu"
                  type="password"
                  value={regPassword}
                  onChange={setRegPassword}
                  placeholder="Tối thiểu 6 ký tự"
                  autoComplete="new-password"
                  icon={<Lock className="h-4 w-4" />}
                />
                <Button
                  type="submit"
                  variant="primary"
                  size="lg"
                  loading={submitting}
                  className="w-full"
                >
                  Gửi mã xác thực tới Gmail
                </Button>
              </form>
            ) : (
              <OtpStep
                email={regEmail.trim()}
                info={regInfo}
                submitting={submitting}
                confirmLabel="Xác nhận & tạo tài khoản"
                onConfirm={handleRegisterConfirm}
                onResend={async () => {
                  setErrorMessage(null);
                  try {
                    await sendRegisterOtp();
                  } catch (err) {
                    fail(err, "Không thể gửi lại mã OTP.");
                  }
                }}
                onBack={() => {
                  setRegStep("form");
                  setErrorMessage(null);
                }}
              />
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
