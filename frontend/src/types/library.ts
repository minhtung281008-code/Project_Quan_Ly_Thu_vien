export type UserRole = "librarian" | "reader";

export interface AuthUser {
  id: number;
  username: string;
  full_name: string;
  role: UserRole;
  member_id: string | null;
  created_at?: string;
}

export interface LoginPayload {
  /** Tên đăng nhập hoặc địa chỉ Gmail. */
  username: string;
  password: string;
}

export interface RegisterOtpPayload {
  username: string;
  password: string;
  full_name: string;
  email: string;
}

export interface OtpVerifyPayload {
  email: string;
  otp: string;
}

export interface OtpSentResponse {
  message: string;
  delivery: "smtp" | "console";
  expires_in: number;
  resend_after: number;
}

export interface BookRecord {
  book_id: string;
  title: string;
  author: string;
  category: string;
  year: number;
  total: number;
  available: number;
  is_deleted: boolean | number;
}

export interface BookCreatePayload {
  book_id: string;
  title: string;
  author: string;
  category: string;
  year: number;
  total: number;
}

export interface BookUpdatePayload {
  title?: string;
  author?: string;
  category?: string;
  year?: number;
  total?: number;
  available?: number;
}

export type BookSortField = "book_id" | "title" | "author" | "year" | "available";
export type SortOrder = "asc" | "desc";

export interface BookQueryParams {
  q?: string;
  category?: string;
  only_available?: boolean;
  sort_by?: BookSortField;
  order?: SortOrder;
  deleted?: boolean;
}

export interface MemberRecord {
  member_id: string;
  name: string;
  contact: string;
  is_deleted: boolean | number;
  active_loans?: number;
}

export interface MemberCreatePayload {
  member_id: string;
  name: string;
  contact: string;
}

export interface MemberUpdatePayload {
  name?: string;
  contact?: string;
}

export type LoanStatus = "pending" | "active" | "returned" | "rejected";
export type LoanFilterStatus = "all" | "pending" | "active" | "overdue" | "returned";

export interface LoanRecord {
  loan_id: string;
  book_id: string;
  member_id: string;
  borrow_date: string;
  due_date: string;
  return_date: string | null;
  renew_count: number;
  fine: number;
  status: LoanStatus;
  book_title?: string;
  member_name?: string;
  member_email?: string | null;
  last_reminded_at?: string | null;
  is_overdue?: boolean;
  overdue_days?: number;
  estimated_fine?: number;
}

export interface LoanReminderResult {
  loan_id: string;
  member_id: string;
  member_name: string;
  book_title: string;
  recipient_email: string;
  overdue_days: number;
  estimated_fine: number;
  delivery: "smtp" | "console";
  reminded_at: string;
  message: string;
}

export interface BulkReminderFailure {
  loan_id: string;
  member_name: string;
  reason: string;
}

export interface BulkReminderResponse {
  total_overdue: number;
  sent_count: number;
  skipped_count: number;
  delivery: "smtp" | "console" | "mixed" | "none";
  results: LoanReminderResult[];
  skipped: BulkReminderFailure[];
  message: string;
}

export interface LoanCreatePayload {
  book_id: string;
  member_id: string;
  borrow_date?: string;
}

export interface LoanRequestPayload {
  book_id: string;
}

export interface StatsDailyPoint {
  date: string;
  borrowed: number;
  returned: number;
}

export interface StatsCategoryPoint {
  category: string;
  count: number;
  available?: number;
}

export interface DashboardStats {
  total_books: number;
  total_copies: number;
  available_copies: number;
  total_members: number;
  active_loans: number;
  pending_loans: number;
  overdue_loans: number;
  collected_fine: number;
  estimated_fine: number;
  daily_trends: StatsDailyPoint[];
  categories: StatsCategoryPoint[];
}

export interface SnapshotResponse {
  message?: string;
  books_file?: string;
  loans_file?: string;
  files?: string[];
}

export interface HealthResponse {
  status: string;
  database?: string;
}
