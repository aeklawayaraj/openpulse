import * as React from "react";

import { cn } from "@/lib/utils";

export const TextField = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(function OpenPulseTextField({ className, type = "text", ...props }, ref) {
  return (
    <input
      ref={ref}
      type={type}
      className={cn(
        "h-10 w-full rounded-md border border-line-strong bg-surface-subtle px-3 py-2 text-sm text-ink placeholder:text-ink-muted transition-colors focus:border-pulse/60 disabled:cursor-not-allowed disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
});
