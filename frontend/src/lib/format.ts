import type { LoanRecord } from "@/types/library";

export const FINE_PER_DAY_VND = 5000;

export function getLocalTodayIso(date: Date = new Date()): string {
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, "0");
  const dd = String(date.getDate()).padStart(2, "0");
  return `${yyyy}-${mm}-${dd}`;
}

export function parseLocalDate(dateStr: string): Date | null {
  const trimmed = dateStr.trim();
  const dateOnlyMatch = /^(\d{4})-(\d{2})-(\d{2})$/.exec(trimmed);
  if (dateOnlyMatch) {
    const year = Number(dateOnlyMatch[1]);
    const month = Number(dateOnlyMatch[2]);
    const day = Number(dateOnlyMatch[3]);
    const dt = new Date(year, month - 1, day);
    if (
      dt.getFullYear() === year &&
      dt.getMonth() === month - 1 &&
      dt.getDate() === day
    ) {
      return dt;
    }
    return null;
  }
  const parsed = new Date(trimmed);
  return Number.isNaN(parsed.getTime()) ? null : parsed;
}

export function formatVnd(amount: number): string {
  const safeAmount = Number.isFinite(amount) ? Math.max(0, Math.round(amount)) : 0;
  return `${new Intl.NumberFormat("vi-VN").format(safeAmount)}đ`;
}

export function formatDateVn(dateStr: string | null | undefined): string {
  if (!dateStr) return "—";
  const parsed = parseLocalDate(dateStr);
  if (!parsed) {
    return dateStr;
  }
  const dd = String(parsed.getDate()).padStart(2, "0");
  const mm = String(parsed.getMonth() + 1).padStart(2, "0");
  const yyyy = parsed.getFullYear();
  return `${dd}/${mm}/${yyyy}`;
}

export function computeOverdueDays(loan: LoanRecord): number {
  if (typeof loan.overdue_days === "number") {
    return Math.max(0, loan.overdue_days);
  }
  if (loan.status !== "active") {
    return 0;
  }
  const due = parseLocalDate(loan.due_date);
  if (!due) {
    return 0;
  }
  const today = new Date();
  const startOfToday = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  const startOfDue = new Date(due.getFullYear(), due.getMonth(), due.getDate());
  const diffMs = startOfToday.getTime() - startOfDue.getTime();
  if (diffMs <= 0) return 0;
  return Math.floor(diffMs / (1000 * 60 * 60 * 24));
}

export function isLoanOverdue(loan: LoanRecord): boolean {
  if (typeof loan.is_overdue === "boolean") {
    return loan.is_overdue;
  }
  return loan.status === "active" && computeOverdueDays(loan) > 0;
}

export function computeEstimatedFine(loan: LoanRecord): number {
  if (loan.status === "returned") {
    return loan.fine;
  }
  if (typeof loan.estimated_fine === "number") {
    return Math.max(0, loan.estimated_fine);
  }
  const overdueDays = computeOverdueDays(loan);
  return overdueDays * FINE_PER_DAY_VND;
}
