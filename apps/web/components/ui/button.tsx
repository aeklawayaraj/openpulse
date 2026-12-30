import * as React from "react";

import { cn } from "@/lib/utils";

export type ButtonTone = "primary" | "secondary" | "outline" | "quiet" | "destructive";
export type ButtonSize = "sm" | "md" | "lg" | "icon";

const TONE_STYLES: Record<ButtonTone, string> = {
  primary:
    "border border-pulse/40 bg-pulse-strong font-semibold text-slate-950 hover:bg-pulse",
  secondary:
    "border border-line bg-surface-elevated text-ink hover:border-line-strong hover:bg-[#172236]",
  outline:
    "border border-line-strong bg-transparent text-ink hover:bg-surface-elevated",
  quiet: "border border-transparent bg-transparent text-ink-secondary hover:bg-surface-elevated hover:text-ink",
  destructive:
    "border border-rose-500/35 bg-rose-500/15 text-rose-200 hover:bg-rose-500/25",
};

const SIZE_STYLES: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-xs",
  md: "h-10 px-4 text-sm",
  lg: "h-11 px-5 text-sm",
  icon: "h-9 w-9 p-0",
};

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  tone?: ButtonTone;
  size?: ButtonSize;
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  function OpenPulseButton(
    { className, tone = "primary", size = "md", type = "button", ...props },
    ref,
  ) {
    return (
      <button
        ref={ref}
        type={type}
        className={cn(
          "inline-flex shrink-0 items-center justify-center gap-2 rounded-md whitespace-nowrap transition-colors disabled:pointer-events-none disabled:opacity-50",
          TONE_STYLES[tone],
          SIZE_STYLES[size],
          className,
        )}
        {...props}
      />
    );
  },
);
