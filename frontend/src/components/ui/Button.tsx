"use client";

import React from "react";
import { Loader2 } from "lucide-react";

export type ButtonVariant =
  | "primary"
  | "accent"
  | "secondary"
  | "outline"
  | "ghost"
  | "destructive";

export type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  icon?: React.ReactNode;
}

const VARIANT_CLASSES: Record<ButtonVariant, string> = {
  primary:
    "bg-[#6E2419] text-white hover:bg-[#541A11] active:bg-[#43140D] border border-transparent",
  accent:
    "bg-[#6E2419] text-white hover:bg-[#541A11] active:bg-[#43140D] border border-transparent",
  secondary:
    "bg-[#F3EFE9] text-[#6E2419] hover:bg-[#EAE3D9] border border-[#E2D9CE]",
  outline:
    "bg-white text-[#1E1916] hover:bg-[#F3EFE9] border border-[#E2D9CE]",
  ghost:
    "bg-transparent text-[#5C534C] hover:bg-[#EAE3D9] hover:text-[#1E1916] border border-transparent",
  destructive:
    "bg-[#B42318] text-white hover:bg-[#912018] active:bg-[#7A1B14] border border-transparent",
};

const SIZE_CLASSES: Record<ButtonSize, string> = {
  sm: "min-h-[36px] px-3 py-1.5 text-xs gap-1.5 rounded-md",
  md: "min-h-[42px] px-4 py-2 text-sm gap-2 rounded-md",
  lg: "min-h-[46px] px-6 py-2.5 text-base gap-2.5 rounded-md",
};

export function Button({
  variant = "primary",
  size = "md",
  loading = false,
  icon,
  disabled,
  className = "",
  children,
  type = "button",
  ...rest
}: ButtonProps) {
  const isDisabled = disabled || loading;

  return (
    <button
      type={type}
      disabled={isDisabled}
      className={`inline-flex cursor-pointer items-center justify-center font-medium transition-colors duration-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#6E2419] disabled:cursor-not-allowed disabled:opacity-60 ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
      {...rest}
    >
      {loading ? (
        <Loader2 className="h-4 w-4 animate-spin shrink-0" aria-hidden="true" />
      ) : icon ? (
        <span className="shrink-0" aria-hidden="true">
          {icon}
        </span>
      ) : null}
      {children}
    </button>
  );
}
