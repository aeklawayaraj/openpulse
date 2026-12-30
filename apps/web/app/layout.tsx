import type { Metadata } from "next";

import { AppFooter } from "@/components/layout/app-footer";
import { AppHeader } from "@/components/layout/app-header";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "OpenPulse — Open-Source Repository Health Analytics",
    template: "%s | OpenPulse",
  },
  description:
    "Heuristic repository health analytics for open-source maintainers covering maintenance cadence, contributor diversity, issue backlog, and PR responsiveness.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body className="flex min-h-screen flex-col">
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-md focus:bg-pulse-strong focus:px-4 focus:py-2 focus:text-xs focus:font-semibold focus:text-slate-950"
        >
          Skip to main content
        </a>
        <AppHeader />
        <main id="main-content" tabIndex={-1} className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 focus:outline-none">
          {children}
        </main>
        <AppFooter />
      </body>
    </html>
  );
}
