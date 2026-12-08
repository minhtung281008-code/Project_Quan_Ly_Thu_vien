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
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#CBD5E1] bg-white/70 px-6 py-12 text-center">
      <div
        className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#FFF0F0] text-[#5C1D13]"
        aria-hidden="true"
      >
        {icon}
      </div>
      <h3 className="mt-4 text-base font-bold text-[#2E1417]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[#544340]">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}
