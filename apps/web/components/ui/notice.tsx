import * as React from "react";

import { cn } from "@/lib/utils";

export type NoticeKind = "neutral" | "warn" | "error" | "info" | "success";

const NOTICE_STYLES: Record<NoticeKind, string> = {
  neutral: "border-line bg-surface-elevated text-ink-secondary",
  warn: "border-amber-500/35 bg-amber-500/10 text-amber-200",
  error: "border-rose-500/35 bg-rose-500/10 text-rose-200",
  info: "border-sky-500/35 bg-sky-500/10 text-sky-200",
  success: "border-pulse-border bg-pulse-muted text-emerald-200",
};

export interface NoticeProps extends React.HTMLAttributes<HTMLDivElement> {
  kind?: NoticeKind;
}

export function Notice({
  className,
  kind = "neutral",
  role = "status",
  ...props
}: NoticeProps) {
  return (
    <div
      role={role}
      className={cn(
        "flex items-start gap-3 rounded-md border px-4 py-3 text-sm leading-relaxed",
        NOTICE_STYLES[kind],
        className,
      )}
      {...props}
    />
  );
}
