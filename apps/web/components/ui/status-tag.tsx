import * as React from "react";

import { cn } from "@/lib/utils";

export type TagKind = "neutral" | "pulse" | "warn" | "bad" | "info";

const TAG_STYLES: Record<TagKind, string> = {
  neutral: "border-line bg-surface-elevated text-ink-secondary",
  pulse: "border-pulse-border bg-pulse-muted text-emerald-300",
  warn: "border-amber-500/35 bg-amber-500/10 text-amber-300",
  bad: "border-rose-500/35 bg-rose-500/10 text-rose-300",
  info: "border-sky-500/35 bg-sky-500/10 text-sky-300",
};

export interface StatusTagProps extends React.HTMLAttributes<HTMLSpanElement> {
  kind?: TagKind;
}

export function StatusTag({ className, kind = "neutral", ...props }: StatusTagProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap",
        TAG_STYLES[kind],
        className,
      )}
      {...props}
    />
  );
}
