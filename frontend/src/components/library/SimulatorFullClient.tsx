"use client";

import React, { useEffect, useRef, useState } from "react";
import { getBooks } from "@/lib/api";
import type { BookRecord } from "@/types/library";

interface SimulatorFullClientProps {
  iframeSrc: string;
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

export function SimulatorFullClient({ iframeSrc }: SimulatorFullClientProps) {
  const iframeRef = useRef<HTMLIFrameElement | null>(null);
  const readyRef = useRef<boolean>(false);
  const [books, setBooks] = useState<BookRecord[] | null>(null);

  useEffect(() => {
    let cancelled = false;
    void getBooks({ deleted: false })
      .then((list) => {
        if (!cancelled) setBooks(list);
      })
      .catch(() => {
        // Fallback to built-in 43-subject snapshot inside simulator-3d.html
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!readyRef.current || !books || books.length === 0) return;
    iframeRef.current?.contentWindow?.postMessage(
      {
        type: "LIBRAFLOW_SYNC_BOOKS",
        books: toSafeBookPayload(books),
      },
      "*"
    );
  }, [books]);

  useEffect(() => {
    const handleMessage = (e: MessageEvent) => {
      if (e.source !== iframeRef.current?.contentWindow) return;
      if (!e.data || typeof e.data !== "object") return;
      const msg = e.data as { type?: unknown };
      if (msg.type === "LIBRAFLOW_SIM_READY") {
        readyRef.current = true;
        if (books && books.length > 0) {
          iframeRef.current?.contentWindow?.postMessage(
            {
              type: "LIBRAFLOW_SYNC_BOOKS",
              books: toSafeBookPayload(books),
            },
            "*"
          );
        }
      }
    };
    window.addEventListener("message", handleMessage);
    return () => window.removeEventListener("message", handleMessage);
  }, [books]);

  return (
    <iframe
      ref={iframeRef}
      src={iframeSrc}
      title="Mô phỏng 3D Thư Viện FPT HCMC"
      sandbox="allow-scripts allow-pointer-lock"
      className="h-full w-full border-0"
      allow="fullscreen"
      allowFullScreen
    />
  );
}
