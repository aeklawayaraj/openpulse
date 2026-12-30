import * as React from "react";

import { cn } from "@/lib/utils";

export function PlaceholderBlock({
  className,
  ...props
}: React.HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      aria-hidden="true"
      className={cn("skeleton-shimmer rounded border border-line/40", className)}
      {...props}
    />
  );
}
