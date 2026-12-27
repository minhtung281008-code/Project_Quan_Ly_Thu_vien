import React from "react";

export interface EmptyStateProps {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-[#E2D9CE] bg-white/80 px-6 py-12 text-center">
      <div
        className="flex h-14 w-14 items-center justify-center rounded-lg bg-[#F3EFE9] text-[#6E2419]"
        aria-hidden="true"
      >
        {icon}
      </div>
      <h3 className="mt-4 text-base font-bold text-[#1E1916]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[#5C534C]">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}
