"use client";

import { AlertCircle, ArrowRight, CornerDownLeft, Loader2, Search } from "lucide-react";
import { useRouter } from "next/navigation";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { Notice } from "@/components/ui/notice";
import { TextField } from "@/components/ui/text-field";
import { analyzeRepository, ApiClientError } from "@/lib/api";
import { validateGitHubRepoUrl } from "@/lib/url";

const EXAMPLE_REPOS = [
  "https://github.com/fastapi/fastapi",
  "https://github.com/vercel/next.js",
  "https://github.com/pydantic/pydantic",
];

interface RepoAnalyzeFormProps {
  initialUrl?: string;
  onSuccess?: (owner: string, name: string) => void;
}

export function RepoAnalyzeForm({ initialUrl = "", onSuccess }: RepoAnalyzeFormProps) {
  const router = useRouter();
  const [url, setUrl] = React.useState(initialUrl);
  const [errorState, setErrorState] = React.useState<{
    message: string;
    retryable: boolean;
  } | null>(null);
  const [submitting, setSubmitting] = React.useState(false);

  async function submitUrl(rawUrl: string) {
    setErrorState(null);
    const check = validateGitHubRepoUrl(rawUrl);
    if (!check.valid) {
      setErrorState({
        message: check.error ?? "Invalid repository URL.",
        retryable: false,
      });
      return;
    }

    setSubmitting(true);
    try {
      const result = await analyzeRepository(rawUrl.replace(/^ +| +$/g, ""), false);
      const { owner, name } = result.repository;
      if (onSuccess) {
        onSuccess(owner, name);
      }
      router.push(`/repos/${encodeURIComponent(owner)}/${encodeURIComponent(name)}`);
    } catch (error) {
      if (error instanceof ApiClientError) {
        setErrorState({
          message: error.message,
          retryable: error.status !== 422 && error.status !== 404,
        });
      } else {
        setErrorState({
          message: "Unexpected error while analyzing repository.",
          retryable: true,
        });
      }
    } finally {
      setSubmitting(false);
    }
  }

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitUrl(url);
  }

  return (
    <div className="space-y-3">
      <form onSubmit={handleSubmit} noValidate aria-label="Analyze GitHub repository">
        <label
          htmlFor="repo-url-input"
          className="mb-2 block text-[11px] font-medium uppercase tracking-wider text-ink-muted"
        >
          Public GitHub repository URL
        </label>
        <div className="flex flex-col gap-2.5 sm:flex-row">
          <div className="relative flex-1">
            <Search
              className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted"
              aria-hidden="true"
            />
            <TextField
              id="repo-url-input"
              name="url"
              type="url"
              inputMode="url"
              autoComplete="off"
              spellCheck={false}
              value={url}
              onChange={(event) => {
                setUrl(event.target.value);
                if (errorState) setErrorState(null);
              }}
              placeholder="https://github.com/owner/repo"
              aria-invalid={errorState ? "true" : "false"}
              aria-describedby={errorState ? "repo-url-error" : "repo-url-hint"}
              className="h-11 bg-canvas/80 pl-10 pr-10 font-mono text-xs shadow-control sm:text-[13px]"
              disabled={submitting}
            />
            <span
              aria-hidden="true"
              className="pointer-events-none absolute right-3 top-1/2 hidden -translate-y-1/2 items-center rounded border border-line bg-surface px-1.5 py-0.5 text-ink-muted sm:inline-flex"
            >
              <CornerDownLeft className="h-3 w-3" />
            </span>
          </div>
          <Button
            type="submit"
            size="lg"
            disabled={submitting}
            className="h-11 min-w-[152px] px-5"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                Analyzing...
              </>
            ) : (
              <>
                Analyze Repo
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </>
            )}
          </Button>
        </div>
        <p id="repo-url-hint" className="mt-2 text-[11px] text-ink-muted">
          Canonical format only:{" "}
          <code className="rounded border border-line bg-canvas/70 px-1.5 py-0.5 font-mono text-[10px] text-ink-secondary">
            https://github.com/owner/repo
          </code>{" "}
          · fetches read-only telemetry strictly from{" "}
          <code className="font-mono text-[10px] text-ink-secondary">api.github.com</code>
        </p>
      </form>

      <div aria-live="polite" className="sr-only">
        {submitting ? "Analyzing repository telemetry from GitHub." : ""}
      </div>

      {errorState ? (
        <Notice id="repo-url-error" kind="error" role="alert" className="py-2.5 text-xs">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <div className="flex flex-1 flex-wrap items-center justify-between gap-2">
            <span>{errorState.message}</span>
            {errorState.retryable ? (
              <Button
                tone="outline"
                size="sm"
                onClick={() => void submitUrl(url)}
                disabled={submitting || !url.trim()}
              >
                Retry
              </Button>
            ) : null}
          </div>
        </Notice>
      ) : null}

      <div className="flex flex-wrap items-center gap-1.5 pt-0.5 text-[11px] text-ink-muted">
        <span className="mr-1">Examples:</span>
        {EXAMPLE_REPOS.map((example) => (
          <button
            key={example}
            type="button"
            disabled={submitting}
            onClick={() => {
              setUrl(example);
              setErrorState(null);
            }}
            className="rounded border border-line bg-canvas/60 px-2 py-0.5 font-mono text-[11px] text-ink-secondary transition-colors hover:border-pulse/40 hover:bg-surface-elevated hover:text-ink disabled:opacity-50"
          >
            {example.replace("https://github.com/", "")}
          </button>
        ))}
      </div>
    </div>
  );
}
