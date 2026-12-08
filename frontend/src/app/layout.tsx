import type { Metadata } from "next";
import { AuthProvider } from "@/components/providers/AuthProvider";
import { ToastProvider } from "@/components/providers/ToastProvider";
import "./globals.css";

const APP_NAME = process.env.NEXT_PUBLIC_APP_NAME ?? "Thư Viện Số";

export const metadata: Metadata = {
  title: `${APP_NAME} — Trung tâm Học liệu`,
  description:
    "Hệ thống quản lý thư viện số, tra cứu kho học liệu, đặt mượn trực tuyến và điều hành lưu hành dành cho Độc giả và Thủ thư.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="vi">
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
        <link
          href="https://fonts.googleapis.com/css2?family=Gentium+Book+Plus:wght@400;700&family=Spline+Sans+Mono:wght@400;500&family=Ubuntu:wght@400;500;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-screen bg-[#FFF8F7] text-[#2E1417] antialiased selection:bg-[#FFE1E2] selection:text-[#5C1D13]">
        <ToastProvider>
          <AuthProvider>{children}</AuthProvider>
        </ToastProvider>
      </body>
    </html>
  );
}
