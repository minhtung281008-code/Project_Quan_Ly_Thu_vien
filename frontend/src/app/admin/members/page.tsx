"use client";

import React, { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  Edit3,
  History,
  Mail,
  Plus,
  Search,
  Trash2,
  Users,
} from "lucide-react";
import {
  ApiError,
  createMember,
  deleteMember,
  getMemberLoans,
  getMembers,
  updateMember,
} from "@/lib/api";
import {
  computeEstimatedFine,
  formatDateVn,
  formatVnd,
  isLoanOverdue,
} from "@/lib/format";
import type { LoanRecord, MemberRecord } from "@/types/library";
import { useToast } from "@/components/providers/ToastProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Drawer } from "@/components/ui/Drawer";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";

interface MemberFormState {
  member_id: string;
  name: string;
  contact: string;
}

const INITIAL_FORM: MemberFormState = {
  member_id: "",
  name: "",
  contact: "",
};

function AdminMembersContent() {
  const toast = useToast();
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q") ?? "";

  const [members, setMembers] = useState<MemberRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [searchText, setSearchText] = useState<string>(initialQuery);

  useEffect(() => {
    const qParam = searchParams.get("q");
    if (qParam !== null) {
      setSearchText(qParam);
    }
  }, [searchParams]);

  // Form Modal
  const [formOpen, setFormOpen] = useState<boolean>(false);
  const [editingMember, setEditingMember] = useState<MemberRecord | null>(null);
  const [form, setForm] = useState<MemberFormState>(INITIAL_FORM);
  const [saving, setSaving] = useState<boolean>(false);
  const [formError, setFormError] = useState<string | null>(null);

  // Soft delete modal
  const [deletingMember, setDeletingMember] = useState<MemberRecord | null>(null);
  const [deleting, setDeleting] = useState<boolean>(false);

  // Slide-over Loan History Drawer
  const [historyMember, setHistoryMember] = useState<MemberRecord | null>(null);
  const [historyLoans, setHistoryLoans] = useState<LoanRecord[]>([]);
  const [loadingHistory, setLoadingHistory] = useState<boolean>(false);

  const loadMembers = useCallback(async () => {
    setLoading(true);
    try {
      const data = await getMembers({
        q: searchText.trim() || undefined,
        deleted: false,
      });
      setMembers(data);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải danh sách bạn đọc.";
      toast.error("Lỗi tải dữ liệu", msg);
    } finally {
      setLoading(false);
    }
  }, [searchText, toast]);

  useEffect(() => {
    const timer = setTimeout(() => {
      void loadMembers();
    }, 220);
    return () => clearTimeout(timer);
  }, [loadMembers]);

  const openCreateModal = () => {
    setEditingMember(null);
    setForm(INITIAL_FORM);
    setFormError(null);
    setFormOpen(true);
  };

  const openEditModal = (member: MemberRecord) => {
    setEditingMember(member);
    setForm({
      member_id: member.member_id,
      name: member.name,
      contact: member.contact,
    });
    setFormError(null);
    setFormOpen(true);
  };

  const openHistoryDrawer = async (member: MemberRecord) => {
    setHistoryMember(member);
    setHistoryLoans([]);
    setLoadingHistory(true);
    try {
      const loans = await getMemberLoans(member.member_id);
      setHistoryLoans(loans);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải lịch sử mượn của bạn đọc.";
      toast.error("Lỗi tải lịch sử", msg);
    } finally {
      setLoadingHistory(false);
    }
  };

  const handleSave = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);

    if (!form.member_id.trim() || !form.name.trim() || !form.contact.trim()) {
      setFormError("Vui lòng điền đầy đủ Mã bạn đọc, Họ tên và Thông tin liên hệ.");
      return;
    }

    setSaving(true);
    try {
      if (editingMember) {
        await updateMember(editingMember.member_id, {
          name: form.name.trim(),
          contact: form.contact.trim(),
        });
        toast.success(
          "Cập nhật bạn đọc thành công",
          `Đã cập nhật hồ sơ ${editingMember.member_id}.`
        );
      } else {
        await createMember({
          member_id: form.member_id.trim().toUpperCase(),
          name: form.name.trim(),
          contact: form.contact.trim(),
        });
        toast.success(
          "Thêm bạn đọc thành công",
          `Đã tạo hồ sơ cho ${form.name.trim()}.`
        );
      }
      setFormOpen(false);
      await loadMembers();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể lưu hồ sơ bạn đọc.";
      setFormError(msg);
    } finally {
      setSaving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deletingMember) return;
    setDeleting(true);
    try {
      await deleteMember(deletingMember.member_id);
      toast.success(
        "Đã chuyển bạn đọc vào Thùng rác",
        `Hồ sơ ${deletingMember.member_id} có thể khôi phục lại trong mục Thùng rác.`
      );
      setDeletingMember(null);
      await loadMembers();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể xóa mềm bạn đọc này.";
      toast.error("Xóa mềm thất bại", msg);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="font-headline text-3xl font-bold tracking-tight text-[#1E1916]">
            Quản lý Bạn đọc
          </h1>
          <p className="mt-1 text-sm text-[#5C534C]">
            Quản lý hồ sơ thành viên thư viện và tra cứu lịch sử mượn trả chi tiết.
          </p>
        </div>
        <Button
          variant="primary"
          size="md"
          onClick={openCreateModal}
          icon={<Plus className="h-4 w-4" />}
        >
          Thêm bạn đọc
        </Button>
      </div>

      {/* Search Bar */}
      <div className="rounded-lg border border-[#E2D9CE] bg-white p-4">
        <div className="relative max-w-md">
          <label htmlFor="admin-members-search" className="sr-only">
            Tìm kiếm bạn đọc
          </label>
          <Search
            className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-[#7A6F66]"
            aria-hidden="true"
          />
          <input
            id="admin-members-search"
            type="search"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Tìm theo mã bạn đọc, họ tên hoặc email..."
            className="min-h-[42px] w-full rounded-md border border-[#E2D9CE] bg-white py-2 pr-4 pl-10 text-sm text-[#1E1916] placeholder:text-[#7A6F66] focus:border-[#6E2419] focus:outline-none"
          />
        </div>
      </div>

      {/* Members Table */}
      {loading ? (
        <div className="h-64 animate-pulse rounded-lg border border-[#E2D9CE] bg-white" />
      ) : members.length === 0 ? (
        <EmptyState
          icon={<Users className="h-6 w-6" />}
          title="Chưa có hồ sơ bạn đọc phù hợp"
          description="Nhấn 'Thêm bạn đọc' để tạo mới hồ sơ thành viên thư viện."
          action={
            <Button variant="primary" onClick={openCreateModal}>
              Thêm bạn đọc
            </Button>
          }
        />
      ) : (
        <div className="overflow-hidden rounded-lg border border-[#E2D9CE] bg-white">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-[#E2D9CE] text-left text-sm">
              <thead className="bg-[#F3EFE9] text-xs font-semibold text-[#5C534C]">
                <tr>
                  <th className="px-4 py-3.5">Mã bạn đọc</th>
                  <th className="px-4 py-3.5">Họ và tên</th>
                  <th className="px-4 py-3.5">Liên hệ</th>
                  <th className="px-4 py-3.5 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2D9CE] bg-white">
                {members.map((member) => (
                  <tr
                    key={member.member_id}
                    className="transition-colors hover:bg-[#FAF8F5]"
                  >
                    <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs font-medium text-[#6E2419]">
                      {member.member_id}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 font-bold text-[#1E1916]">
                      {member.name}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-[#5C534C]">
                      <span className="inline-flex items-center gap-1.5">
                        <Mail className="h-3.5 w-3.5 text-[#7A6F66]" aria-hidden="true" />
                        {member.contact}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-right">
                      <div className="inline-flex items-center gap-2">
                        <Button
                          variant="secondary"
                          size="sm"
                          onClick={() => void openHistoryDrawer(member)}
                          icon={<History className="h-3.5 w-3.5" />}
                        >
                          Lịch sử mượn
                        </Button>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => openEditModal(member)}
                          icon={<Edit3 className="h-3.5 w-3.5" />}
                        >
                          Sửa
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setDeletingMember(member)}
                          className="text-[#B42318] hover:bg-[#FDECEB] hover:text-[#912018]"
                          icon={<Trash2 className="h-3.5 w-3.5" />}
                        >
                          Xóa
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Add / Edit Member Modal */}
      <Modal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        title={
          editingMember
            ? `Cập nhật bạn đọc ${editingMember.member_id}`
            : "Thêm bạn đọc mới"
        }
      >
        <form onSubmit={handleSave} className="space-y-4">
          {formError ? (
            <div
              role="alert"
              className="rounded-md border border-[#B42318]/25 bg-[#FDECEB] px-3.5 py-2.5 text-xs font-medium text-[#B42318]"
            >
              {formError}
            </div>
          ) : null}

          <div>
            <label htmlFor="member-id" className="block text-sm font-semibold text-[#1E1916]">
              Mã bạn đọc
            </label>
            <input
              id="member-id"
              type="text"
              required
              disabled={Boolean(editingMember)}
              value={form.member_id}
              onChange={(e) => setForm((prev) => ({ ...prev, member_id: e.target.value }))}
              placeholder="VD: DG003"
              className="mt-1.5 min-h-[42px] w-full rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm text-[#1E1916] placeholder:text-[#7A6F66] disabled:bg-[#EAE3D9] disabled:text-[#5C534C] focus:border-[#6E2419] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="member-name" className="block text-sm font-semibold text-[#1E1916]">
              Họ và tên
            </label>
            <input
              id="member-name"
              type="text"
              required
              value={form.name}
              onChange={(e) => setForm((prev) => ({ ...prev, name: e.target.value }))}
              placeholder="Nguyễn Văn A"
              className="mt-1.5 min-h-[42px] w-full rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm text-[#1E1916] placeholder:text-[#7A6F66] focus:border-[#6E2419] focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="member-contact" className="block text-sm font-semibold text-[#1E1916]">
              Email / Số điện thoại
            </label>
            <input
              id="member-contact"
              type="text"
              required
              value={form.contact}
              onChange={(e) => setForm((prev) => ({ ...prev, contact: e.target.value }))}
              placeholder="example@domain.com"
              className="mt-1.5 min-h-[42px] w-full rounded-md border border-[#E2D9CE] bg-white px-3.5 text-sm text-[#1E1916] placeholder:text-[#7A6F66] focus:border-[#6E2419] focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2.5 pt-3">
            <Button variant="outline" onClick={() => setFormOpen(false)}>
              Hủy
            </Button>
            <Button type="submit" variant="primary" loading={saving}>
              {editingMember ? "Lưu thay đổi" : "Tạo hồ sơ"}
            </Button>
          </div>
        </form>
      </Modal>

      {/* Soft Delete Confirmation Modal */}
      <Modal
        open={Boolean(deletingMember)}
        onClose={() => setDeletingMember(null)}
        title="Xác nhận xóa mềm bạn đọc"
        description="Hệ thống sẽ chặn xóa nếu bạn đọc đang có phiếu mượn chưa trả."
      >
        {deletingMember ? (
          <div className="space-y-4">
            <div className="rounded-lg border border-[#E2D9CE] bg-[#FAF8F5] p-4 text-sm">
              <p className="font-bold text-[#1E1916]">{deletingMember.name}</p>
              <p className="mt-1 text-xs text-[#5C534C]">
                Mã: {deletingMember.member_id} • Liên hệ: {deletingMember.contact}
              </p>
            </div>
            <div className="flex justify-end gap-2.5">
              <Button variant="outline" onClick={() => setDeletingMember(null)}>
                Hủy
              </Button>
              <Button
                variant="destructive"
                loading={deleting}
                onClick={() => void handleConfirmDelete()}
              >
                Chuyển vào Thùng rác
              </Button>
            </div>
          </div>
        ) : null}
      </Modal>

      {/* Slide-over Loan History Drawer */}
      <Drawer
        open={Boolean(historyMember)}
        onClose={() => setHistoryMember(null)}
        title={
          historyMember
            ? `Lịch sử mượn — ${historyMember.name}`
            : "Lịch sử mượn trả"
        }
        subtitle={
          historyMember
            ? `Mã bạn đọc: ${historyMember.member_id} • ${historyMember.contact}`
            : undefined
        }
      >
        {loadingHistory ? (
          <div className="space-y-3">
            {Array.from({ length: 3 }).map((_, idx) => (
              <div
                key={idx}
                className="h-24 animate-pulse rounded-lg border border-[#E2D9CE] bg-[#F3EFE9]"
              />
            ))}
          </div>
        ) : historyLoans.length === 0 ? (
          <EmptyState
            icon={<History className="h-6 w-6" />}
            title="Chưa có lịch sử mượn sách"
            description="Bạn đọc này hiện chưa phát sinh giao dịch mượn trả nào."
          />
        ) : (
          <div className="space-y-3">
            {historyLoans.map((loan) => {
              const overdue = isLoanOverdue(loan);
              const fine = computeEstimatedFine(loan);

              return (
                <div
                  key={loan.loan_id}
                  className="rounded-lg border border-[#E2D9CE] bg-[#FAF8F5] p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-xs font-medium text-[#6E2419]">
                      {loan.loan_id}
                    </span>
                    {loan.status === "pending" ? (
                      <Badge variant="warning">Chờ duyệt</Badge>
                    ) : loan.status === "returned" ? (
                      <Badge variant="success">Đã trả</Badge>
                    ) : loan.status === "rejected" ? (
                      <Badge variant="neutral">Từ chối</Badge>
                    ) : overdue ? (
                      <Badge variant="danger">Quá hạn</Badge>
                    ) : (
                      <Badge variant="primary">Đang mượn</Badge>
                    )}
                  </div>
                  <p className="mt-2 text-sm font-bold text-[#1E1916]">
                    {loan.book_title ?? `Mã sách ${loan.book_id}`}{" "}
                    <span className="text-xs font-normal text-[#5C534C]">
                      ({loan.book_id})
                    </span>
                  </p>
                  <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-[#5C534C]">
                    <span>Mượn: {formatDateVn(loan.borrow_date)}</span>
                    <span>Hạn trả: {formatDateVn(loan.due_date)}</span>
                    {loan.return_date ? (
                      <span>Trả: {formatDateVn(loan.return_date)}</span>
                    ) : null}
                  </div>
                  {fine > 0 ? (
                    <p className="mt-2 text-xs font-bold text-[#B42318]">
                      Tiền phạt: {formatVnd(fine)}
                    </p>
                  ) : null}
                </div>
              );
            })}
          </div>
        )}
      </Drawer>
    </div>
  );
}

export default function AdminMembersPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <div className="h-12 w-64 animate-pulse rounded-md bg-[#EAE3D9]" />
          <div className="h-64 animate-pulse rounded-lg border border-[#E2D9CE] bg-white" />
        </div>
      }
    >
      <AdminMembersContent />
    </Suspense>
  );
}
