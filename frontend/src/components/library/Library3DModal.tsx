"use client";

import React, { useEffect, useState } from "react";
import { Compass, ExternalLink, MapPin, X } from "lucide-react";
import {
  getShelfLocation,
  LIBRARY_3D_ZONES,
  type SimulatorNodeId,
} from "@/lib/shelfMap";
import type { BookRecord } from "@/types/library";

interface Library3DModalProps {
  open: boolean;
  onClose: () => void;
  initialNode?: SimulatorNodeId;
  book?: BookRecord | null;
}

export function Library3DModal({
  open,
  onClose,
  initialNode,
  book,
}: Library3DModalProps) {
  const bookShelf = book ? getShelfLocation(book.category) : null;
  const resolvedInitial: SimulatorNodeId =
    initialNode ?? bookShelf?.nodeId ?? "sanh-chinh";

  const [activeNode, setActiveNode] =
    useState<SimulatorNodeId>(resolvedInitial);

  useEffect(() => {
    if (open) {
      setActiveNode(initialNode ?? bookShelf?.nodeId ?? "sanh-chinh");
    }
  }, [open, initialNode, bookShelf?.nodeId]);

  useEffect(() => {
    if (!open) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
      }
    };
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    window.addEventListener("keydown", handleKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", handleKey);
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="library-3d-modal-title"
    >
      <div
        className="fixed inset-0 bg-[#1E1916]/60 backdrop-blur-xs"
        onClick={onClose}
        aria-hidden="true"
      />

      <div className="relative z-10 flex w-full max-w-6xl flex-col overflow-hidden rounded-lg border border-[#E2D9CE] bg-[#FAF8F5] shadow-2xl">
        {/* Header */}
        <div className="flex flex-col gap-3 border-b border-[#E2D9CE] bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-5">
          <div className="flex min-w-0 items-center gap-3">
            <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-[#6E2419] text-white">
              <Compass className="h-5 w-5" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <h2
                id="library-3d-modal-title"
                className="font-headline truncate text-lg font-bold text-[#1E1916] sm:text-xl"
              >
                Không gian Thư viện FPT 3D
              </h2>
              {book && bookShelf ? (
                <p className="flex items-center gap-1.5 truncate text-xs font-medium text-[#5C534C]">
                  <MapPin
                    className="h-3.5 w-3.5 shrink-0 text-[#6E2419]"
                    aria-hidden="true"
                  />
                  <span className="font-mono text-[#234B6E]">
                    {book.book_id}
                  </span>
                  <span className="truncate">
                    {book.title} — {bookShelf.floor} · {bookShelf.shelf}
                  </span>
                </p>
              ) : (
                <p className="text-xs text-[#5C534C]">
                  Khám phá 3 tầng thư viện &amp; định vị kệ 43 môn Khoa học dữ
                  liệu ứng dụng
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex flex-wrap items-center gap-1">
              {LIBRARY_3D_ZONES.map((zone) => {
                const isActive = activeNode === zone.nodeId;
                return (
                  <button
                    key={zone.nodeId}
                    type="button"
                    onClick={() => setActiveNode(zone.nodeId)}
                    className={`cursor-pointer rounded-md px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                      isActive
                        ? "bg-[#6E2419] text-white"
                        : "border border-[#E2D9CE] bg-[#FAF8F5] text-[#5C534C] hover:bg-[#EAE3D9] hover:text-[#1E1916]"
                    }`}
                  >
                    {zone.label}
                  </button>
                );
              })}
            </div>

            <a
              href={`/simulator?node=${encodeURIComponent(activeNode)}`}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 rounded-md border border-[#E2D9CE] bg-white px-2.5 py-1.5 text-xs font-semibold text-[#234B6E] transition-colors hover:bg-[#F3EFE9]"
            >
              Mở toàn trang
              <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
            </a>

            <button
              type="button"
              onClick={onClose}
              aria-label="Đóng bản đồ 3D"
              className="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-md border border-[#E2D9CE] bg-white text-[#5C534C] transition-colors hover:bg-[#EAE3D9] hover:text-[#1E1916]"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>

        {/* Embedded 3D Viewport */}
        <div className="relative h-[72vh] min-h-[460px] w-full bg-[#16181c]">
          <iframe
            key={activeNode}
            src={`/simulator-3d.html?node=${encodeURIComponent(activeNode)}`}
            title="Mô phỏng 3D Thư viện FPT HCMC"
            sandbox="allow-scripts allow-pointer-lock"
            className="h-full w-full border-0"
            allow="fullscreen"
            allowFullScreen
          />
        </div>
      </div>
    </div>
  );
}
