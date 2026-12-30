export function formatCompactNumber(value: number): string {
  return new Intl.NumberFormat("en-US", {
    notation: value >= 10000 ? "compact" : "standard",
    maximumFractionDigits: value >= 10000 ? 1 : 0,
  }).format(value);
}

export function formatScore(score: number | null): string {
  if (score === null || Number.isNaN(score)) return "N/A";
  return Math.round(score).toString();
}

export function formatScoreDecimal(score: number | null): string {
  if (score === null || Number.isNaN(score)) return "N/A";
  return score.toFixed(1);
}

export function formatPercent(value: number | null): string {
  if (value === null || Number.isNaN(value)) return "N/A";
  return `${value.toFixed(1)}%`;
}

export function formatWeight(weight: number | null): string {
  if (weight === null || Number.isNaN(weight)) return "—";
  return `${Math.round(weight * 100)}%`;
}

export function formatHoursAsDuration(hours: number | null): string {
  if (hours === null || Number.isNaN(hours)) return "N/A";
  if (hours < 1) return `${Math.round(hours * 60)}m`;
  if (hours < 48) return `${hours.toFixed(1)}h`;
  return `${(hours / 24).toFixed(1)}d`;
}

export function formatDays(days: number | null): string {
  if (days === null || Number.isNaN(days)) return "N/A";
  if (days < 1) return `${Math.round(days * 24)}h`;
  return `${days.toFixed(1)}d`;
}

export function formatRelativeDate(iso: string | null): string {
  if (!iso) return "Unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Unknown";
  const diffSeconds = Math.floor((Date.now() - date.getTime()) / 1000);
  if (diffSeconds < 60) return "just now";
  const diffMinutes = Math.floor(diffSeconds / 60);
  if (diffMinutes < 60) return `${diffMinutes}m ago`;
  const diffHours = Math.floor(diffMinutes / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 30) return `${diffDays}d ago`;
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  });
}

export function formatTimestamp(iso: string | null): string {
  if (!iso) return "Unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return date.toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZoneName: "short",
  });
}

export function scoreTone(score: number | null): "good" | "warn" | "bad" | "neutral" {
  if (score === null) return "neutral";
  if (score >= 75) return "good";
  if (score >= 50) return "warn";
  return "bad";
}

export function scoreLabel(score: number | null): string {
  if (score === null) return "Unavailable";
  if (score >= 80) return "Strong signals";
  if (score >= 65) return "Healthy signals";
  if (score >= 50) return "Mixed signals";
  if (score >= 30) return "Needs attention";
  return "At risk";
}
