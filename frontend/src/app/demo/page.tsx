"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  CheckCircle2,
  Circle,
  Clock,
  ExternalLink,
  Pause,
  Play,
  Presentation,
  RotateCcw,
  ShieldAlert,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { useAuth } from "@/components/providers/AuthProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";

interface DemoStep {
  id: string;
  timeRange: string;
  speaker: "Tùng (BE Core & Sách)" | "Khiêm (BE Auth & Độc giả)" | "Minh (BE Mượn/Trả & Báo cáo)";
  title: string;
  route: string;
  routeLabel: string;
  highlights: string[];
}

const DEMO_STEPS: DemoStep[] = [
  {
    id: "step-1",
    timeRange: "0:00 – 0:45",
    speaker: "Tùng (BE Core & Sách)",
    title: "Giới thiệu kiến trúc & Cổng tra cứu Độc giả",
    route: "/",
    routeLabel: "Mở Cổng Độc giả (/)",
    highlights: [
      "Giới thiệu mô hình tách biệt Frontend Next.js + Backend FastAPI + SQLite (đồng bộ .txt / .dat).",
      "Tìm kiếm sách theo từ khóa, lọc theo thể loại, chỉ xem sách còn bản khả dụng và sắp xếp theo năm xuất bản.",
    ],
  },
  {
    id: "step-2",
    timeRange: "0:45 – 1:35",
    speaker: "Khiêm (BE Auth & Độc giả)",
    title: "Đăng ký OTP qua Gmail, Đăng nhập & Đặt mượn",
    route: "/login",
    routeLabel: "Mở trang Đăng nhập (/login)",
    highlights: [
      "Trình bày luồng đăng ký Độc giả 2 bước có xác thực mã OTP 6 chữ số gửi qua Gmail SMTP.",
      "Đăng nhập bằng tên đăng nhập hoặc Gmail (hỗ trợ cả mật khẩu lẫn mã OTP một lần).",
      "Chọn 1 đầu sách ở Cổng Độc giả → bấm Đặt mượn (trạng thái Chờ duyệt) → xem tại /my-loans.",
    ],
  },
  {
    id: "step-3",
    timeRange: "1:35 – 2:30",
    speaker: "Tùng (BE Core & Sách)",
    title: "Quản lý Danh mục Sách, Xóa mềm & Thùng rác",
    route: "/admin/books",
    routeLabel: "Mở Danh mục Sách (/admin/books)",
    highlights: [
      "Đăng nhập tài khoản Thủ thư để mở Bảng điều khiển quản trị.",
      "Thêm đầu sách mới (minh họa kiểm tra trùng mã book_id trả lỗi 400).",
      "Xóa mềm sách chưa có phiếu mượn → vào Thùng rác (/admin/trash) → Khôi phục nguyên vẹn.",
      "Thử xóa mềm sách đang có phiếu mượn active → hệ thống chặn để bảo toàn dữ liệu.",
    ],
  },
  {
    id: "step-4",
    timeRange: "2:30 – 3:15",
    speaker: "Khiêm (BE Auth & Độc giả)",
    title: "Quản lý Hồ sơ Độc giả & Lịch sử mượn",
    route: "/admin/members",
    routeLabel: "Mở Quản lý Độc giả (/admin/members)",
    highlights: [
      "Xem danh sách thẻ độc giả, thêm/sửa thông tin độc giả mới.",
      "Mở ngăn kéo lịch sử mượn trả chi tiết của từng độc giả và cơ chế xóa mềm / khôi phục thẻ.",
    ],
  },
  {
    id: "step-5",
    timeRange: "3:15 – 4:15",
    speaker: "Minh (BE Mượn/Trả & Báo cáo)",
    title: "Duyệt phiếu, Gia hạn & Quyền Thủ thư Chấm dứt hạn / Trả sớm",
    route: "/admin/loans",
    routeLabel: "Mở Mượn & Trả (/admin/loans)",
    highlights: [
      "Duyệt yêu cầu đặt mượn từ Độc giả → sách tự động trừ 1 bản khả dụng, hạn 14 ngày.",
      "Bấm Gia hạn (+7 ngày, giới hạn tối đa 1 lần khi chưa quá hạn).",
      "Bấm Chấm dứt / Trả sớm: chọn ngày trả trước hạn → hệ thống hiển thị 'Trả sớm X ngày · 0 đ phạt', đóng phiếu và hoàn +1 bản về kho ngay.",
      "Minh họa trường hợp trả quá hạn → tự động tính phạt 5.000 đ / ngày trễ.",
    ],
  },
  {
    id: "step-6",
    timeRange: "4:15 – 5:00",
    speaker: "Minh (BE Mượn/Trả & Báo cáo)",
    title: "Tổng quan Biểu đồ, Xuất CSV & Snapshot .txt / .dat",
    route: "/admin",
    routeLabel: "Mở Tổng quan (/admin)",
    highlights: [
      "Trình bày 4 thẻ KPI, bảng Hoạt động mượn trả gần đây, danh sách Quá hạn & Chờ nhận.",
      "Bấm 'Gửi nhắc' (đơn lẻ) hoặc 'Gửi nhắc tất cả' để gửi email nhắc trả sách quá hạn qua Gmail kèm số ngày trễ & phí phạt tạm tính.",
      "Xem biểu đồ xu hướng mượn/trả và phân bố thể loại (Recharts).",
      "Bấm Xuất báo cáo ngày (CSV tiếng Việt mở bằng Excel) và Snapshot .txt / .dat.",
    ],
  },
];

const QA_ITEMS = [
  {
    q: "Vì sao dùng cả SQLite và file .txt / .dat?",
    a: "SQLite đảm bảo quan hệ khóa ngoại (PRAGMA foreign_keys), truy vấn nhanh và giao dịch an toàn cho web; nút Snapshot xuất đồng bộ books.txt (UTF-8) và loans.dat (pickle cục bộ) đáp ứng yêu cầu lưu trữ tệp của môn học.",
  },
  {
    q: "Nếu độc giả muốn trả sách trước hạn thì xử lý thế nào?",
    a: "Thủ thư vào Mượn & Trả → bấm 'Chấm dứt / Trả sớm', chọn ngày trả thực tế (không được nhỏ hơn ngày mượn). Hệ thống tự tính số ngày trả sớm, miễn phí phạt (0 đ), gắn nhãn 'Trả sớm' và cộng lại +1 bản khả dụng vào kho ngay lập tức.",
  },
  {
    q: "Bảo mật đăng nhập và phân quyền được thiết kế ra sao?",
    a: "Mật khẩu băm bằng PBKDF2-SHA256 (600.000 vòng + salt ngẫu nhiên), session cookie HttpOnly ký HMAC-SHA256, tách rõ quyền librarian (403 nếu reader truy cập) và đăng ký bắt buộc xác thực mã OTP 6 chữ số qua Gmail.",
  },
];

const TOTAL_SECONDS = 5 * 60;

export default function DemoGuidePage() {
  const { user, loading } = useAuth();
  const [secondsLeft, setSecondsLeft] = useState<number>(TOTAL_SECONDS);
  const [running, setRunning] = useState<boolean>(false);
  const [doneIds, setDoneIds] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (!running || secondsLeft <= 0) return;
    const id = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          setRunning(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(id);
  }, [running, secondsLeft]);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#FAF8F5]">
        <Navbar />
        <main className="mx-auto flex max-w-5xl items-center justify-center px-4 py-16 sm:px-6 lg:px-8">
          <div className="w-full max-w-md space-y-4 rounded-lg border border-[#E2D9CE] bg-white p-8">
            <div className="h-6 w-1/2 animate-pulse rounded bg-[#EAE3D9]" />
            <div className="h-4 w-3/4 animate-pulse rounded bg-[#F3EFE9]" />
            <div className="h-11 w-full animate-pulse rounded bg-[#F3EFE9]" />
          </div>
        </main>
      </div>
    );
  }

  if (!user || user.role !== "librarian") {
    return (
      <div className="min-h-screen bg-[#FAF8F5]">
        <Navbar />
        <main className="mx-auto flex max-w-5xl items-center justify-center px-4 py-16 sm:px-6 lg:px-8">
          <div className="w-full max-w-md rounded-lg border border-[#E2D9CE] bg-white p-8 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-lg bg-[#FDECEB] text-[#B42318]">
              <ShieldAlert className="h-7 w-7" aria-hidden="true" />
            </div>
            <h1 className="font-headline mt-5 text-2xl font-bold text-[#1E1916]">
              Chỉ dành cho Quản trị viên &amp; Thủ thư
            </h1>
            <p className="mt-2 text-sm text-[#5C534C]">
              {user
                ? "Tài khoản Độc giả không có quyền xem trang Demo 5 phút. Khu vực này chỉ dành cho tài khoản admin và nhân viên thư viện."
                : "Trang Demo 5 phút chỉ dành cho admin và nhân viên thư viện. Vui lòng đăng nhập bằng tài khoản Thủ thư để tiếp tục."}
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
        </main>
      </div>
    );
  }

  const toggleDone = (stepId: string) => {
    setDoneIds((prev) => ({ ...prev, [stepId]: !prev[stepId] }));
  };

  const completedCount = Object.values(doneIds).filter(Boolean).length;
  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const secs = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div className="min-h-screen bg-[#FAF8F5]">
      <Navbar />
      <main className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
        {/* Header + Live 5:00 Timer */}
        <section className="flex flex-col justify-between gap-5 rounded-lg border border-[#E2D9CE] bg-[#F3EFE9] p-6 sm:flex-row sm:items-center">
          <div>
            <div className="inline-flex items-center gap-2 text-xs font-medium text-[#6E2419]">
              <Presentation className="h-4 w-4" aria-hidden="true" />
              Kịch bản thuyết trình nhóm 3 thành viên
            </div>
            <h1 className="font-display mt-1 text-3xl font-bold text-[#1E1916]">
              Hướng dẫn Demo 5 phút — Thư Viện Số
            </h1>
            <p className="mt-1 text-sm text-[#5C534C]">
              Tiến độ trình bày:{" "}
              <strong className="font-mono text-[#6E2419]">
                {completedCount}/{DEMO_STEPS.length}
              </strong>{" "}
              chặng hoàn thành. Nhấn từng bước để đánh dấu và mở nhanh màn hình tương ứng.
            </p>
          </div>

          <div className="flex flex-col items-start gap-2.5 rounded-lg border border-[#E2D9CE] bg-white px-5 py-4 sm:items-end">
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-[#6E2419]" aria-hidden="true" />
              <span
                className={`font-mono text-2xl font-bold tabular-nums ${
                  secondsLeft <= 30 ? "text-[#B42318]" : "text-[#1E1916]"
                }`}
              >
                {mins}:{secs}
              </span>
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="primary"
                size="sm"
                onClick={() => setRunning((r) => !r)}
                icon={
                  running ? (
                    <Pause className="h-3.5 w-3.5" />
                  ) : (
                    <Play className="h-3.5 w-3.5" />
                  )
                }
              >
                {running ? "Tạm dừng" : "Bắt đầu"}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  setRunning(false);
                  setSecondsLeft(TOTAL_SECONDS);
                  setDoneIds({});
                }}
                icon={<RotateCcw className="h-3.5 w-3.5" />}
              >
                Đặt lại
              </Button>
            </div>
          </div>
        </section>

        {/* 6 Timed Steps */}
        <section className="space-y-4" aria-label="Các chặng demo">
          {DEMO_STEPS.map((step, index) => {
            const checked = Boolean(doneIds[step.id]);
            return (
              <article
                key={step.id}
                className={`rounded-lg border p-5 transition-colors ${
                  checked
                    ? "border-[#1B5E4A]/35 bg-[#E6F2EE]/45"
                    : "border-[#E2D9CE] bg-white"
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <button
                      type="button"
                      onClick={() => toggleDone(step.id)}
                      aria-label={`Đánh dấu bước ${index + 1}`}
                      className="mt-0.5 cursor-pointer text-[#6E2419]"
                    >
                      {checked ? (
                        <CheckCircle2 className="h-5 w-5 text-[#1B5E4A]" />
                      ) : (
                        <Circle className="h-5 w-5 text-[#7A6F66]" />
                      )}
                    </button>
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono rounded bg-[#F3EFE9] px-2 py-0.5 text-xs font-medium text-[#6E2419]">
                          {step.timeRange}
                        </span>
                        <Badge variant="default">{step.speaker}</Badge>
                      </div>
                      <h2 className="font-headline mt-2 text-xl font-bold text-[#1E1916]">
                        Bước {index + 1}: {step.title}
                      </h2>
                    </div>
                  </div>

                  <Link href={step.route} target="_blank" rel="noopener noreferrer">
                    <Button
                      variant="outline"
                      size="sm"
                      icon={<ExternalLink className="h-3.5 w-3.5" />}
                    >
                      {step.routeLabel}
                    </Button>
                  </Link>
                </div>

                <ul className="mt-3 list-disc space-y-1.5 pl-12 text-sm text-[#5C534C]">
                  {step.highlights.map((line) => (
                    <li key={line}>{line}</li>
                  ))}
                </ul>
              </article>
            );
          })}
        </section>

        {/* Q&A Cheat Sheet */}
        <section className="rounded-lg border border-[#E2D9CE] bg-white p-6">
          <h2 className="font-headline text-xl font-bold text-[#1E1916]">
            Gợi ý trả lời nhanh khi Giảng viên hỏi đáp (Q&amp;A)
          </h2>
          <div className="mt-4 divide-y divide-[#E2D9CE]">
            {QA_ITEMS.map((item) => (
              <div key={item.q} className="py-3.5 first:pt-0 last:pb-0">
                <p className="text-sm font-bold text-[#6E2419]">{item.q}</p>
                <p className="mt-1 text-sm text-[#5C534C]">{item.a}</p>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
