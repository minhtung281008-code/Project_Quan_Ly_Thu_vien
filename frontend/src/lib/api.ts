import { getLocalTodayIso } from "@/lib/format";
import type {
  AuthUser,
  BookCreatePayload,
  BookQueryParams,
  BookRecord,
  BookUpdatePayload,
  BulkReminderResponse,
  DashboardStats,
  HealthResponse,
  LoanCreatePayload,
  LoanFilterStatus,
  LoanRecord,
  LoanReminderResult,
  LoanRequestPayload,
  LoginPayload,
  MemberCreatePayload,
  MemberRecord,
  MemberUpdatePayload,
  OtpSentResponse,
  OtpVerifyPayload,
  RegisterOtpPayload,
  SnapshotResponse,
} from "@/types/library";

function getApiBaseUrl(): string {
  if (process.env.NEXT_PUBLIC_API_URL !== undefined) {
    return process.env.NEXT_PUBLIC_API_URL.replace(/\/+$/, "");
  }
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (host !== "localhost" && host !== "127.0.0.1") {
      return "";
    }
  }
  return "http://127.0.0.1:8000";
}

const API_BASE_URL = getApiBaseUrl();

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

interface ErrorPayload {
  detail?: string | Array<{ msg?: string }>;
  message?: string;
}

function extractErrorMessage(payload: ErrorPayload | null, fallback: string): string {
  if (!payload) return fallback;
  if (typeof payload.detail === "string" && payload.detail.trim()) {
    return payload.detail;
  }
  if (Array.isArray(payload.detail) && payload.detail.length > 0) {
    const firstMsg = payload.detail[0]?.msg;
    if (firstMsg) return firstMsg;
  }
  if (typeof payload.message === "string" && payload.message.trim()) {
    return payload.message;
  }
  return fallback;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${API_BASE_URL}${path}`;
  const method = (init?.method ?? "GET").toUpperCase();
  const headers = new Headers(init?.headers);
  if (init?.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (method !== "GET" && method !== "HEAD" && !headers.has("X-Requested-With")) {
    headers.set("X-Requested-With", "XMLHttpRequest");
  }

  let response: Response;
  try {
    response = await fetch(url, {
      ...init,
      headers,
      credentials: "include",
    });
  } catch {
    throw new ApiError(
      0,
      "Không thể kết nối máy chủ Backend. Vui lòng kiểm tra dịch vụ API đang chạy."
    );
  }

  if (response.status === 204) {
    return undefined as T;
  }

  const contentType = response.headers.get("content-type") ?? "";
  const isJson = contentType.includes("application/json");

  if (!response.ok) {
    let payload: ErrorPayload | null = null;
    if (isJson) {
      try {
        payload = (await response.json()) as ErrorPayload;
      } catch {
        payload = null;
      }
    }
    const fallback = `Yêu cầu thất bại (mã lỗi ${response.status})`;
    throw new ApiError(response.status, extractErrorMessage(payload, fallback));
  }

  if (!isJson) {
    return (await response.text()) as unknown as T;
  }

  return (await response.json()) as T;
}

function toQueryString(params: Record<string, string | number | boolean | undefined>): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") {
      search.set(key, String(value));
    }
  }
  const serialized = search.toString();
  return serialized ? `?${serialized}` : "";
}

// 1. System & Auth
export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>("/api/health");
}

export function login(payload: LoginPayload): Promise<AuthUser> {
  return request<AuthUser>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function requestRegisterOtp(payload: RegisterOtpPayload): Promise<OtpSentResponse> {
  return request<OtpSentResponse>("/api/auth/register/request-otp", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function verifyRegisterOtp(payload: OtpVerifyPayload): Promise<AuthUser> {
  return request<AuthUser>("/api/auth/register/verify-otp", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function requestLoginOtp(email: string): Promise<OtpSentResponse> {
  return request<OtpSentResponse>("/api/auth/login/request-otp", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function verifyLoginOtp(payload: OtpVerifyPayload): Promise<AuthUser> {
  return request<AuthUser>("/api/auth/login/verify-otp", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function logout(): Promise<{ message?: string }> {
  return request<{ message?: string }>("/api/auth/logout", {
    method: "POST",
  });
}

export function getMe(): Promise<AuthUser> {
  return request<AuthUser>("/api/auth/me");
}

// 2. Books & Trash
export function getBooks(params: BookQueryParams = {}): Promise<BookRecord[]> {
  const qs = toQueryString({
    q: params.q,
    category: params.category,
    only_available: params.only_available,
    sort_by: params.sort_by,
    order: params.order,
    deleted: params.deleted,
  });
  return request<BookRecord[]>(`/api/books${qs}`);
}

export function createBook(payload: BookCreatePayload): Promise<BookRecord> {
  return request<BookRecord>("/api/books", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateBook(bookId: string, payload: BookUpdatePayload): Promise<BookRecord> {
  return request<BookRecord>(`/api/books/${encodeURIComponent(bookId)}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function deleteBook(bookId: string): Promise<{ message?: string }> {
  return request<{ message?: string }>(`/api/books/${encodeURIComponent(bookId)}`, {
    method: "DELETE",
  });
}

export function restoreBook(bookId: string): Promise<BookRecord> {
  return request<BookRecord>(`/api/books/${encodeURIComponent(bookId)}/restore`, {
    method: "POST",
  });
}

// 3. Members
export function getMembers(params: { q?: string; deleted?: boolean } = {}): Promise<MemberRecord[]> {
  const qs = toQueryString({
    q: params.q,
    deleted: params.deleted,
  });
  return request<MemberRecord[]>(`/api/members${qs}`);
}

export function createMember(payload: MemberCreatePayload): Promise<MemberRecord> {
  return request<MemberRecord>("/api/members", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateMember(memberId: string, payload: MemberUpdatePayload): Promise<MemberRecord> {
  return request<MemberRecord>(`/api/members/${encodeURIComponent(memberId)}`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function deleteMember(memberId: string): Promise<{ message?: string }> {
  return request<{ message?: string }>(`/api/members/${encodeURIComponent(memberId)}`, {
    method: "DELETE",
  });
}

export function restoreMember(memberId: string): Promise<MemberRecord> {
  return request<MemberRecord>(`/api/members/${encodeURIComponent(memberId)}/restore`, {
    method: "POST",
  });
}

export function getMemberLoans(memberId: string): Promise<LoanRecord[]> {
  return request<LoanRecord[]>(`/api/members/${encodeURIComponent(memberId)}/loans`);
}

// 4. Loans, Stats & Reports
export function getLoans(status: LoanFilterStatus = "all"): Promise<LoanRecord[]> {
  const qs = toQueryString({ status });
  return request<LoanRecord[]>(`/api/loans${qs}`);
}

export function getMyLoans(): Promise<LoanRecord[]> {
  return request<LoanRecord[]>("/api/loans/my");
}

export function requestLoan(payload: LoanRequestPayload): Promise<LoanRecord> {
  return request<LoanRecord>("/api/loans/request", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createLoan(payload: LoanCreatePayload): Promise<LoanRecord> {
  return request<LoanRecord>("/api/loans", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function approveLoan(loanId: string): Promise<LoanRecord> {
  return request<LoanRecord>(`/api/loans/${encodeURIComponent(loanId)}/approve`, {
    method: "POST",
  });
}

export function rejectLoan(loanId: string): Promise<LoanRecord> {
  return request<LoanRecord>(`/api/loans/${encodeURIComponent(loanId)}/reject`, {
    method: "POST",
  });
}

export function renewLoan(loanId: string): Promise<LoanRecord> {
  return request<LoanRecord>(`/api/loans/${encodeURIComponent(loanId)}/renew`, {
    method: "POST",
  });
}

export function returnLoan(loanId: string, returnDate?: string): Promise<LoanRecord> {
  return request<LoanRecord>(`/api/loans/${encodeURIComponent(loanId)}/return`, {
    method: "POST",
    body: returnDate ? JSON.stringify({ return_date: returnDate }) : undefined,
  });
}

export function sendLoanReminder(loanId: string, note?: string): Promise<LoanReminderResult> {
  const trimmed = note?.trim();
  return request<LoanReminderResult>(`/api/loans/${encodeURIComponent(loanId)}/remind`, {
    method: "POST",
    body: trimmed ? JSON.stringify({ note: trimmed }) : undefined,
  });
}

export function sendAllOverdueReminders(note?: string): Promise<BulkReminderResponse> {
  const trimmed = note?.trim();
  return request<BulkReminderResponse>("/api/loans/remind-overdue", {
    method: "POST",
    body: trimmed ? JSON.stringify({ note: trimmed }) : undefined,
  });
}

export function getStats(): Promise<DashboardStats> {
  return request<DashboardStats>("/api/stats");
}

export function getExportCsvUrl(): string {
  return `${API_BASE_URL}/api/reports/export.csv`;
}

export async function downloadExportCsv(): Promise<void> {
  const response = await fetch(getExportCsvUrl(), {
    method: "GET",
    credentials: "include",
  });
  if (!response.ok) {
    throw new ApiError(response.status, "Không thể xuất file báo cáo CSV.");
  }
  const blob = await response.blob();
  const objectUrl = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = objectUrl;
  link.download = `libraflow-report-${getLocalTodayIso()}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(objectUrl);
}

export function triggerSnapshot(): Promise<SnapshotResponse> {
  return request<SnapshotResponse>("/api/reports/snapshot", {
    method: "POST",
  });
}
