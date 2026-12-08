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
    "bg-[#5C1D13] text-white hover:bg-[#793327] active:bg-[#4B160E] border border-transparent",
  accent:
    "bg-[#5C1D13] text-white hover:bg-[#793327] active:bg-[#4B160E] border border-transparent",
  secondary:
    "bg-[#FFF0F0] text-[#5C1D13] hover:bg-[#FFE9E9] border border-[#DAC1BD]",
  outline:
    "bg-white text-[#2E1417] hover:bg-[#FFF0F0] border border-[#DAC1BD]",
  ghost:
    "bg-transparent text-[#544340] hover:bg-[#FFF0F0] hover:text-[#2E1417] border border-transparent",
  destructive:
    "bg-[#BA1A1A] text-white hover:bg-[#93000A] active:bg-[#690005] border border-transparent",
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
      className={`inline-flex cursor-pointer items-center justify-center font-medium transition-colors duration-100 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#5C1D13] disabled:cursor-not-allowed disabled:opacity-60 ${VARIANT_CLASSES[variant]} ${SIZE_CLASSES[size]} ${className}`}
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
