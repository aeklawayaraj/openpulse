import Link from "next/link";

export function AppFooter() {
  return (
    <footer className="mt-16 border-t border-line bg-surface-subtle/70">
      <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-6 text-xs text-ink-muted sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <p className="max-w-2xl leading-relaxed">
          OpenPulse computes heuristic indicators from bounded samples of the public GitHub REST
          API. Scores are not objective scientific measurements of code quality, security, or
          maintainer effort.
        </p>
        <div className="flex shrink-0 items-center gap-4">
          <Link
            href="/methodology"
            className="underline-offset-4 transition-colors hover:text-ink hover:underline"
          >
            Scoring methodology
          </Link>
          <span className="rounded border border-line bg-surface px-1.5 py-0.5 font-mono text-[10px]">
            Apache-2.0
          </span>
        </div>
      </div>
    </footer>
  );
}
