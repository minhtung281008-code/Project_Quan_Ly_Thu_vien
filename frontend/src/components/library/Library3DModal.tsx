"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import { Compass, ExternalLink, MapPin, X } from "lucide-react";
import { getBooks } from "@/lib/api";
import {
  getShelfLocation,
  isSimulatorNodeId,
  LIBRARY_3D_ZONES,
  type SimulatorNodeId,
} from "@/lib/shelfMap";
import type { BookRecord } from "@/types/library";

interface Library3DModalProps {
  open: boolean;
  onClose: () => void;
  initialNode?: SimulatorNodeId;
  book?: BookRecord | null;
  books?: BookRecord[];
}

function toSafeBookPayload(list: BookRecord[]) {
  return list.slice(0, 200).map((b) => ({
    book_id: b.book_id,
    title: b.title,
    author: b.author,
    category: b.category,
    year: b.year,
    total: b.total,
    available: b.available,
  }));
}

export function Library3DModal({
  open,
  onClose,
  initialNode,
  book,
  books,
}: Library3DModalProps) {
  const bookShelf = book ? getShelfLocation(book.category) : null;
  const resolvedInitial: SimulatorNodeId =
    initialNode ?? bookShelf?.nodeId ?? "sanh-chinh";

  const [activeNode, setActiveNode] =
    useState<SimulatorNodeId>(resolvedInitial);
  const [iframeSrc, setIframeSrc] = useState<string>(
    `/simulator-3d.html?embed=1&node=${encodeURIComponent(resolvedInitial)}`
  );
  const [fallbackBooks, setFallbackBooks] = useState<BookRecord[] | null>(null);
  const iframeRef = useRef<HTMLIFrameElement | null>(null);
  const simReadyRef = useRef<boolean>(false);
  const prevOpenRef = useRef<boolean>(false);

  const liveBooks = books && books.length > 0 ? books : fallbackBooks;

  const postToSim = useCallback((payload: Record<string, unknown>) => {
    const win = iframeRef.current?.contentWindow;
    if (!win) return;
    // sandbox="allow-scripts allow-pointer-lock" yields opaque origin "null";
    // only public non-sensitive catalog/navigation messages are sent.
    win.postMessage(payload, "*");
  }, []);

  // Capture initial URL once per open transition (prevents WebGL iframe remount on zone switch)
  useEffect(() => {
    if (open && !prevOpenRef.current) {
      const target = initialNode ?? bookShelf?.nodeId ?? "sanh-chinh";
      simReadyRef.current = false;
      setActiveNode(target);
      setIframeSrc(
        `/simulator-3d.html?embed=1&node=${encodeURIComponent(target)}`
      );
    }
    prevOpenRef.current = open;
  }, [open, initialNode, bookShelf?.nodeId]);

  // Lazy-fetch live catalog if parent did not pass books
  useEffect(() => {
    if (!open || (books && books.length > 0)) return;
    let cancelled = false;
    void getBooks({ deleted: false })
      .then((list) => {
        if (!cancelled) setFallbackBooks(list);
      })
      .catch(() => {
        // Simulator keeps its embedded 43-subject snapshot if API is unreachable
      });
    return () => {
      cancelled = true;
    };
  }, [open, books]);

  // Sync updated catalog into running iframe
  useEffect(() => {
    if (!open || !simReadyRef.current || !liveBooks || liveBooks.length === 0) {
      return;
    }
    postToSim({
      type: "LIBRAFLOW_SYNC_BOOKS",
      books: toSafeBookPayload(liveBooks),
    });
  }, [open, liveBooks, postToSim]);

  // Handle inbound postMessage events strictly from our iframe contentWindow
  useEffect(() => {
    if (!open) return;
    const handleMessage = (e: MessageEvent) => {
      if (e.source !== iframeRef.current?.contentWindow) return;
      if (!e.data || typeof e.data !== "object") return;
      const msg = e.data as { type?: unknown; nodeId?: unknown };

      if (msg.type === "LIBRAFLOW_SIM_READY") {
        simReadyRef.current = true;
        if (liveBooks && liveBooks.length > 0) {
          postToSim({
            type: "LIBRAFLOW_SYNC_BOOKS",
            books: toSafeBookPayload(liveBooks),
          });
        }
        if (book) {
          postToSim({
            type: "LIBRAFLOW_FOCUS_BOOK",
            bookId: book.book_id,
            goToShelf: false,
          });
        }
      } else if (
        msg.type === "LIBRAFLOW_NODE_CHANGED" &&
        typeof msg.nodeId === "string" &&
        isSimulatorNodeId(msg.nodeId)
      ) {
        setActiveNode(msg.nodeId);
      } else if (msg.type === "LIBRAFLOW_REQUEST_CLOSE") {
        onClose();
      }
    };

    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [open, liveBooks, book, onClose, postToSim]);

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

  const handleZoneClick = (nodeId: SimulatorNodeId) => {
    setActiveNode(nodeId);
    postToSim({ type: "LIBRAFLOW_GO_TO_NODE", nodeId });
  };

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
                    onClick={() => handleZoneClick(zone.nodeId)}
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

        {/* Embedded 3D Viewport (persistent iframe, switched via postMessage) */}
        <div className="relative h-[72vh] min-h-[460px] w-full bg-[#16181c]">
          <iframe
            ref={iframeRef}
            src={iframeSrc}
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
