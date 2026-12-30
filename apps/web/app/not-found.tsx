import Link from "next/link";

export default function NotFoundPage() {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-line bg-surface px-6 py-16 text-center">
      <p className="font-mono text-xs text-ink-muted">404</p>
      <h1 className="mt-2 text-lg font-semibold text-ink">Page not found</h1>
      <p className="mt-1 max-w-md text-xs text-ink-secondary">
        The requested OpenPulse page does not exist.
      </p>
      <Link
        href="/"
        className="mt-5 inline-flex h-9 items-center rounded-md border border-pulse/40 bg-pulse-strong px-4 text-xs font-semibold text-slate-950 hover:bg-pulse"
      >
        Back to dashboard
      </Link>
    </div>
  );
}
