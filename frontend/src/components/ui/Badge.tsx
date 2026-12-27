import React from "react";

export type BadgeVariant =
  | "default"
  | "primary"
  | "success"
  | "warning"
  | "danger"
  | "neutral";

const BADGE_CLASSES: Record<BadgeVariant, string> = {
  default: "bg-[#E8EFF5] text-[#234B6E] border-transparent",
  primary: "bg-[#E8EFF5] text-[#234B6E] border-transparent",
  success: "bg-[#E6F2EE] text-[#1B5E4A] border-transparent",
  warning: "bg-[#FBF1DE] text-[#5C3B07] border-transparent",
  danger: "bg-[#FDECEB] text-[#B42318] border-transparent",
  neutral: "bg-[#F3EFE9] text-[#5C534C] border-[#E2D9CE]",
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
