import type { Metadata } from "next";
import {
  Be_Vietnam_Pro,
  Gentium_Book_Plus,
  JetBrains_Mono,
} from "next/font/google";
import { AuthProvider } from "@/components/providers/AuthProvider";
import { ToastProvider } from "@/components/providers/ToastProvider";
import "./globals.css";

const headlineFont = Gentium_Book_Plus({
  weight: ["400", "700"],
  subsets: ["latin", "vietnamese"],
  variable: "--font-headline",
  display: "swap",
});

const bodyFont = Be_Vietnam_Pro({
  weight: ["400", "500", "600", "700"],
  subsets: ["latin", "vietnamese"],
  variable: "--font-body",
  display: "swap",
});

const monoFont = JetBrains_Mono({
  weight: ["400", "500"],
  subsets: ["latin", "vietnamese"],
  variable: "--font-code",
  display: "swap",
});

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
    <html
      lang="vi"
      className={`${headlineFont.variable} ${bodyFont.variable} ${monoFont.variable}`}
    >
      <body className="min-h-screen bg-[#FAF8F5] text-[#1E1916] antialiased selection:bg-[#EAE3D9] selection:text-[#6E2419]">
        <ToastProvider>
          <AuthProvider>{children}</AuthProvider>
        </ToastProvider>
      </body>
    </html>
  );
}
