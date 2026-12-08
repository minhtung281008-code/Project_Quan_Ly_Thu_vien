"use client";

import React, { useCallback, useEffect, useState } from "react";
import { BookMarked, RefreshCw, RotateCcw, Trash2, Users } from "lucide-react";
import {
  ApiError,
  getBooks,
  getMembers,
  restoreBook,
  restoreMember,
} from "@/lib/api";
import type { BookRecord, MemberRecord } from "@/types/library";
import { useToast } from "@/components/providers/ToastProvider";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";

type TrashTab = "books" | "members";

export default function AdminTrashPage() {
  const toast = useToast();

  const [activeTab, setActiveTab] = useState<TrashTab>("books");
  const [deletedBooks, setDeletedBooks] = useState<BookRecord[]>([]);
  const [deletedMembers, setDeletedMembers] = useState<MemberRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [restoringId, setRestoringId] = useState<string | null>(null);

  const loadTrash = useCallback(async () => {
    setLoading(true);
    try {
      const [booksRes, membersRes] = await Promise.all([
        getBooks({ deleted: true }),
        getMembers({ deleted: true }),
      ]);
      setDeletedBooks(booksRes);
      setDeletedMembers(membersRes);
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể tải dữ liệu thùng rác.";
      toast.error("Lỗi tải dữ liệu", msg);
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    void loadTrash();
  }, [loadTrash]);

  const handleRestoreBook = async (book: BookRecord) => {
    setRestoringId(book.book_id);
    try {
      await restoreBook(book.book_id);
      toast.success(
        "Khôi phục sách thành công",
        `Đầu sách "${book.title}" đã quay lại kho sách hoạt động.`
      );
      await loadTrash();
    } catch (err) {
      const msg =
        err instanceof ApiError ? err.detail : "Không thể khôi phục đầu sách.";
      toast.error("Khôi phục thất bại", msg);
    } finally {
      setRestoringId(null);
    }
  };

  const handleRestoreMember = async (member: MemberRecord) => {
    setRestoringId(member.member_id);
    try {
      await restoreMember(member.member_id);
      toast.success(
        "Khôi phục bạn đọc thành công",
        `Hồ sơ "${member.name}" đã được kích hoạt trở lại.`
      );
      await loadTrash();
    } catch (err) {
      const msg =
        err instanceof ApiError
          ? err.detail
          : "Không thể khôi phục hồ sơ bạn đọc.";
      toast.error("Khôi phục thất bại", msg);
    } finally {
      setRestoringId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#2E1417] sm:text-3xl">
            Thùng rác & Khôi phục
          </h1>
          <p className="mt-1 text-sm text-[#544340]">
            Quản lý các đầu sách và hồ sơ bạn đọc đã xóa mềm, hỗ trợ khôi phục chỉ với 1
            thao tác.
          </p>
        </div>
        <Button
          variant="outline"
          size="md"
          onClick={() => void loadTrash()}
          icon={<RefreshCw className="h-4 w-4" />}
        >
          Làm mới
        </Button>
      </div>

      {/* Tabs */}
      <div className="flex gap-1.5 rounded-2xl bg-[#FFF0F0] p-1.5 w-fit">
        <button
          type="button"
          onClick={() => setActiveTab("books")}
          className={`inline-flex min-h-[40px] cursor-pointer items-center gap-2 rounded-xl px-4 py-1.5 text-sm font-bold transition-all ${
            activeTab === "books"
              ? "bg-white text-[#5C1D13] shadow-2xs"
              : "text-[#544340] hover:text-[#2E1417]"
          }`}
        >
          <BookMarked className="h-4 w-4" aria-hidden="true" />
          Sách đã xóa ({deletedBooks.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("members")}
          className={`inline-flex min-h-[40px] cursor-pointer items-center gap-2 rounded-xl px-4 py-1.5 text-sm font-bold transition-all ${
            activeTab === "members"
              ? "bg-white text-[#5C1D13] shadow-2xs"
              : "text-[#544340] hover:text-[#2E1417]"
          }`}
        >
          <Users className="h-4 w-4" aria-hidden="true" />
          Bạn đọc đã xóa ({deletedMembers.length})
        </button>
      </div>

      {/* Content */}
      {loading ? (
        <div className="h-60 animate-pulse rounded-2xl border border-[#DAC1BD] bg-white" />
      ) : activeTab === "books" ? (
        deletedBooks.length === 0 ? (
          <EmptyState
            icon={<Trash2 className="h-6 w-6" />}
            title="Thùng rác Sách đang trống"
            description="Không có đầu sách nào đang ở trạng thái xóa mềm."
          />
        ) : (
          <div className="overflow-hidden rounded-2xl border border-[#DAC1BD] bg-white shadow-2xs">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-[#DAC1BD] text-left text-sm">
                <thead className="bg-[#FFF8F7] text-xs font-bold uppercase tracking-wider text-[#544340]">
                  <tr>
                    <th className="px-4 py-3.5">Mã sách</th>
                    <th className="px-4 py-3.5">Tên sách & Tác giả</th>
                    <th className="px-4 py-3.5">Thể loại</th>
                    <th className="px-4 py-3.5">Số bản</th>
                    <th className="px-4 py-3.5 text-right">Khôi phục</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#DAC1BD] bg-white">
                  {deletedBooks.map((book) => (
                    <tr key={book.book_id} className="hover:bg-[#FFF0F0]/80">
                      <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs font-bold text-[#544340]">
                        {book.book_id}
                      </td>
                      <td className="px-4 py-3.5">
                        <p className="font-bold text-[#2E1417]">{book.title}</p>
                        <p className="text-xs text-[#544340]">{book.author}</p>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-[#544340]">
                        {book.category}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5">
                        <Badge variant="neutral">
                          {book.available} / {book.total} bản
                        </Badge>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3.5 text-right">
                        <Button
                          variant="primary"
                          size="sm"
                          loading={restoringId === book.book_id}
                          onClick={() => void handleRestoreBook(book)}
                          icon={<RotateCcw className="h-3.5 w-3.5" />}
                        >
                          Khôi phục
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )
      ) : deletedMembers.length === 0 ? (
        <EmptyState
          icon={<Trash2 className="h-6 w-6" />}
          title="Thùng rác Bạn đọc đang trống"
          description="Không có hồ sơ bạn đọc nào đang ở trạng thái xóa mềm."
        />
      ) : (
        <div className="overflow-hidden rounded-2xl border border-[#DAC1BD] bg-white shadow-2xs">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-[#DAC1BD] text-left text-sm">
              <thead className="bg-[#FFF8F7] text-xs font-bold uppercase tracking-wider text-[#544340]">
                <tr>
                  <th className="px-4 py-3.5">Mã bạn đọc</th>
                  <th className="px-4 py-3.5">Họ và tên</th>
                  <th className="px-4 py-3.5">Liên hệ</th>
                  <th className="px-4 py-3.5 text-right">Khôi phục</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#DAC1BD] bg-white">
                {deletedMembers.map((member) => (
                  <tr key={member.member_id} className="hover:bg-[#FFF0F0]/80">
                    <td className="whitespace-nowrap px-4 py-3.5 font-mono text-xs font-bold text-[#544340]">
                      {member.member_id}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 font-bold text-[#2E1417]">
                      {member.name}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-[#544340]">
                      {member.contact}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3.5 text-right">
                      <Button
                        variant="primary"
                        size="sm"
                        loading={restoringId === member.member_id}
                        onClick={() => void handleRestoreMember(member)}
                        icon={<RotateCcw className="h-3.5 w-3.5" />}
                      >
                        Khôi phục
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
