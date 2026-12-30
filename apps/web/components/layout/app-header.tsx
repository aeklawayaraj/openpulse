"use client";

import { Activity } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

export function AppHeader() {
  const pathname = usePathname();
  const isDashboard = pathname === "/" || pathname.startsWith("/repos/");
  const isMethodology = pathname === "/methodology";

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-canvas/90 backdrop-blur-md">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between gap-4 px-4 sm:px-6">
        <Link
          href="/"
          className="group flex items-center gap-2.5 text-sm font-semibold tracking-tight text-ink transition-colors hover:text-white"
        >
          <span className="relative flex h-7 w-7 items-center justify-center rounded-md border border-pulse-border bg-pulse-muted text-pulse">
            <Activity className="h-4 w-4" aria-hidden="true" />
          </span>
          <span className="flex items-center gap-2">
            <span>OpenPulse</span>
            <span className="hidden h-1.5 w-1.5 rounded-full bg-pulse sm:inline-block" aria-hidden="true" />
          </span>
          <span className="hidden rounded border border-line bg-surface-subtle px-1.5 py-0.5 font-mono text-[10px] font-normal text-ink-muted sm:inline">
            v1.0.0
          </span>
        </Link>

        <nav aria-label="Primary navigation" className="flex h-full items-center gap-1">
          <Link
            href="/"
            aria-current={isDashboard ? "page" : undefined}
            className={`relative flex h-full items-center px-3 text-xs font-medium transition-colors hover:text-ink ${
              isDashboard ? "text-ink" : "text-ink-muted"
            }`}
          >
            Dashboard
            {isDashboard ? (
              <span
                aria-hidden="true"
                className="absolute bottom-0 left-2 right-2 h-[2px] rounded-full bg-pulse"
              />
            ) : null}
          </Link>
          <Link
            href="/methodology"
            aria-current={isMethodology ? "page" : undefined}
            className={`relative flex h-full items-center px-3 text-xs font-medium transition-colors hover:text-ink ${
              isMethodology ? "text-ink" : "text-ink-muted"
            }`}
          >
            Methodology
            {isMethodology ? (
              <span
                aria-hidden="true"
                className="absolute bottom-0 left-2 right-2 h-[2px] rounded-full bg-pulse"
              />
            ) : null}
          </Link>
        </nav>
      </div>
    </header>
  );
}
