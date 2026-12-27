"use client";

import React, { createContext, useCallback, useContext, useMemo, useState } from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";

export type ToastVariant = "success" | "error" | "info";

interface ToastItem {
  id: string;
  title: string;
  description?: string;
  variant: ToastVariant;
}

interface ToastContextValue {
  pushToast: (toast: Omit<ToastItem, "id">) => void;
  success: (title: string, description?: string) => void;
  error: (title: string, description?: string) => void;
  info: (title: string, description?: string) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: string) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const pushToast = useCallback(
    (toast: Omit<ToastItem, "id">) => {
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
      setToasts((prev) => [...prev, { ...toast, id }]);
      setTimeout(() => {
        setToasts((prev) => prev.filter((item) => item.id !== id));
      }, 4200);
    },
    []
  );

  const success = useCallback(
    (title: string, description?: string) => {
      pushToast({ title, description, variant: "success" });
    },
    [pushToast]
  );

  const error = useCallback(
    (title: string, description?: string) => {
      pushToast({ title, description, variant: "error" });
    },
    [pushToast]
  );

  const info = useCallback(
    (title: string, description?: string) => {
      pushToast({ title, description, variant: "info" });
    },
    [pushToast]
  );

  const value = useMemo(
    () => ({ pushToast, success, error, info }),
    [pushToast, success, error, info]
  );

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div
        aria-live="polite"
        aria-label="Thông báo hệ thống"
        className="pointer-events-none fixed right-4 bottom-4 z-50 flex w-full max-w-sm flex-col gap-2.5 sm:right-6 sm:bottom-6"
      >
        {toasts.map((toast) => {
          const styles =
            toast.variant === "success"
              ? "border-[#1B5E4A]/25 bg-white text-[#1E1916] shadow-lg shadow-[#1E1916]/8"
              : toast.variant === "error"
                ? "border-[#B42318]/25 bg-white text-[#1E1916] shadow-lg shadow-[#1E1916]/8"
                : "border-[#E2D9CE] bg-white text-[#1E1916] shadow-lg shadow-[#1E1916]/8";

          const icon =
            toast.variant === "success" ? (
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#1B5E4A]" aria-hidden="true" />
            ) : toast.variant === "error" ? (
              <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-[#B42318]" aria-hidden="true" />
            ) : (
              <Info className="mt-0.5 h-5 w-5 shrink-0 text-[#234B6E]" aria-hidden="true" />
            );

          return (
            <div
              key={toast.id}
              role="status"
              className={`pointer-events-auto flex items-start gap-3 rounded-lg border p-4 transition-all duration-200 ${styles}`}
            >
              {icon}
              <div className="min-w-0 flex-1">
                <p className="text-sm font-semibold text-[#1E1916]">{toast.title}</p>
                {toast.description ? (
                  <p className="mt-0.5 text-xs text-[#5C534C]">{toast.description}</p>
                ) : null}
              </div>
              <button
                type="button"
                onClick={() => dismiss(toast.id)}
                aria-label="Đóng thông báo"
                className="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-md text-[#7A6F66] transition-colors hover:bg-[#EAE3D9] hover:text-[#1E1916]"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    throw new Error("useToast must be used inside ToastProvider");
  }
  return ctx;
}
