import React from "react";

export type BadgeVariant =
  | "default"
  | "primary"
  | "success"
  | "warning"
  | "danger"
  | "neutral";

const BADGE_CLASSES: Record<BadgeVariant, string> = {
  default: "bg-[#A1C9FE] text-[#2A5483] border-transparent",
  primary: "bg-[#A1C9FE] text-[#2A5483] border-transparent",
  success: "bg-[#D3F4E2] text-[#0B3B24] border-transparent",
  warning: "bg-[#FFE6C2] text-[#4D2C00] border-transparent",
  danger: "bg-[#FFDAD6] text-[#93000A] border-transparent",
  neutral: "bg-[#FFF0F0] text-[#544340] border-[#DAC1BD]",
};

export interface BadgeProps {
  variant?: BadgeVariant;
  children: React.ReactNode;
  className?: string;
}

export function Badge({
  variant = "default",
  children,
  className = "",
}: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border px-2.5 py-1 text-xs font-medium ${BADGE_CLASSES[variant]} ${className}`}
    >
      {children}
    </span>
  );
}
