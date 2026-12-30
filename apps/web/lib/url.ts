const OWNER_RE = /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$/;
const REPO_RE = /^[A-Za-z0-9._-]{1,100}$/;

export interface UrlValidationResult {
  valid: boolean;
  error?: string;
  owner?: string;
  name?: string;
}

/**
 * Client-side preflight validation mirroring backend rules in
 * apps/api/app/core/url_validator.py. Backend validation remains authoritative.
 */
export function validateGitHubRepoUrl(input: string): UrlValidationResult {
  // Reject control characters (including CR/LF/TAB) before trimming outer spaces.
  if (/[\x00-\x1f\x7f]/.test(input)) {
    return { valid: false, error: "URL must not contain spaces or control characters." };
  }
  const candidate = input.replace(/^ +| +$/g, "");
  if (!candidate) {
    return { valid: false, error: "Enter a public GitHub repository URL." };
  }
  if (candidate.length > 256) {
    return { valid: false, error: "Repository URL is too long." };
  }
  if (/\s/.test(candidate)) {
    return { valid: false, error: "URL must not contain spaces or control characters." };
  }
  if (candidate.includes("\\") || candidate.includes("%")) {
    return { valid: false, error: "URL contains unsupported characters." };
  }
  if (candidate.includes("@")) {
    return { valid: false, error: "Userinfo ('@') is not allowed in repository URLs." };
  }
  if (candidate.includes("?")) {
    return { valid: false, error: "Remove query parameters. Use https://github.com/owner/repo." };
  }
  if (candidate.includes("#")) {
    return { valid: false, error: "Remove URL fragments ('#'). Use https://github.com/owner/repo." };
  }

  let parsed: URL;
  try {
    parsed = new URL(candidate);
  } catch {
    return { valid: false, error: "Enter a valid URL such as https://github.com/owner/repo." };
  }

  if (parsed.protocol !== "https:") {
    return { valid: false, error: "Only https://github.com URLs are supported." };
  }
  if (parsed.host.toLowerCase() !== "github.com") {
    return { valid: false, error: "Only github.com repository URLs are accepted." };
  }

  let trimmed = parsed.pathname.slice(1);
  if (trimmed.endsWith("/")) {
    trimmed = trimmed.slice(0, -1);
  }
  const parts = trimmed.split("/");
  if (parts.length !== 2 || !parts[0] || !parts[1]) {
    return {
      valid: false,
      error: "Use the exact format https://github.com/owner/repo (no extra path segments).",
    };
  }

  const [owner, name] = parts;
  if (owner === "." || owner === ".." || !OWNER_RE.test(owner) || owner.includes("--")) {
    return { valid: false, error: "Invalid GitHub owner name." };
  }
  if (name === "." || name === ".." || !REPO_RE.test(name)) {
    return { valid: false, error: "Invalid GitHub repository name." };
  }
  if (name.toLowerCase().endsWith(".git")) {
    return { valid: false, error: "Remove the trailing '.git' suffix from the repository URL." };
  }

  return { valid: true, owner, name };
}
