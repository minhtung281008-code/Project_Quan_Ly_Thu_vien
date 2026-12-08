import type { LoanRecord } from "@/types/library";

export const FINE_PER_DAY_VND = 5000;

export function formatVnd(amount: number): string {
  const safeAmount = Number.isFinite(amount) ? Math.max(0, Math.round(amount)) : 0;
  return `${new Intl.NumberFormat("vi-VN").format(safeAmount)}đ`;
}

export function formatDateVn(dateStr: string | null | undefined): string {
  if (!dateStr) return "—";
  const parsed = new Date(dateStr);
  if (Number.isNaN(parsed.getTime())) {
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
  const due = new Date(loan.due_date);
  if (Number.isNaN(due.getTime())) {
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
