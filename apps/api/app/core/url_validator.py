"""Strict GitHub repository URL validator and parser.

Only canonical HTTPS URLs pointing directly to https://github.com/<owner>/<repo>
or https://github.com/<owner>/<repo>/ are accepted. Query strings, fragments,
userinfo, non-default ports, extra path segments, percent-encoding tricks, and
other hosts are explicitly rejected.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from app.core.exceptions import InvalidRepositoryURLError

_OWNER_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
_REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}$")
_CONTROL_OR_SPACE_RE = re.compile(r"[\s\x00-\x1f\x7f]")


@dataclass(frozen=True, slots=True)
class ParsedGitHubRepository:
    """Validated canonical owner/name identifiers."""

    owner: str
    name: str

    @property
    def owner_lower(self) -> str:
        return self.owner.lower()

    @property
    def name_lower(self) -> str:
        return self.name.lower()

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.name}"

    @property
    def canonical_url(self) -> str:
        return f"https://github.com/{self.owner}/{self.name}"


def validate_owner_name(owner: str, name: str) -> ParsedGitHubRepository:
    """Validate standalone owner/name path parameters (e.g., on GET routes)."""
    if not owner or not name:
        raise InvalidRepositoryURLError("Repository owner and name are required.")
    if owner in {".", ".."} or not _OWNER_RE.fullmatch(owner):
        raise InvalidRepositoryURLError(
            "Invalid GitHub owner name.",
            details={"owner": owner},
        )
    if "--" in owner:
        raise InvalidRepositoryURLError(
            "GitHub owner names cannot contain consecutive hyphens.",
            details={"owner": owner},
        )
    if name in {".", ".."} or not _REPO_RE.fullmatch(name):
        raise InvalidRepositoryURLError(
            "Invalid GitHub repository name.",
            details={"name": name},
        )
    if name.lower().endswith(".git"):
        raise InvalidRepositoryURLError(
            "Remove the trailing '.git' suffix from the repository name.",
            details={"name": name},
        )
    return ParsedGitHubRepository(owner=owner, name=name)


def parse_github_repo_url(raw_url: str) -> ParsedGitHubRepository:
    """Strictly parse and validate a public GitHub repository URL."""
    if not isinstance(raw_url, str):
        raise InvalidRepositoryURLError("Repository URL must be a string.")

    # Reject control characters (including CR/LF/TAB) before trimming outer spaces.
    if re.search(r"[\x00-\x1f\x7f]", raw_url):
        raise InvalidRepositoryURLError(
            "Repository URL must not contain whitespace or control characters."
        )

    candidate = raw_url.strip(" ")
    if not candidate:
        raise InvalidRepositoryURLError("Repository URL cannot be empty.")

    if len(candidate) > 256:
        raise InvalidRepositoryURLError("Repository URL is too long.")

    if _CONTROL_OR_SPACE_RE.search(candidate):
        raise InvalidRepositoryURLError(
            "Repository URL must not contain whitespace or control characters."
        )

    # Reject characters commonly used for parser confusion or smuggling before urlsplit.
    if "\\" in candidate:
        raise InvalidRepositoryURLError("Repository URL must not contain backslashes.")
    if "%" in candidate:
        raise InvalidRepositoryURLError(
            "Percent-encoded characters are not supported in repository URLs."
        )
    if "@" in candidate:
        raise InvalidRepositoryURLError("Userinfo ('@') is not permitted in repository URLs.")
    if "?" in candidate:
        raise InvalidRepositoryURLError(
            "Query strings are not supported. Use https://github.com/owner/repo."
        )
    if "#" in candidate:
        raise InvalidRepositoryURLError(
            "URL fragments ('#') are not supported. Use https://github.com/owner/repo."
        )

    parts = urlsplit(candidate)

    if parts.scheme.lower() != "https":
        raise InvalidRepositoryURLError(
            "Only https:// URLs pointing to github.com are accepted."
        )

    # Enforce exact host and forbid explicit ports (e.g. github.com:443 or github.com:8443).
    if parts.netloc.lower() != "github.com":
        raise InvalidRepositoryURLError(
            "Only https://github.com/owner/repo URLs without custom ports are accepted."
        )

    path = parts.path
    if not path.startswith("/"):
        raise InvalidRepositoryURLError(
            "Invalid repository URL format. Expected https://github.com/owner/repo."
        )

    # Allow at most one trailing slash; reject double slashes or extra path segments.
    trimmed_path = path[1:]
    if trimmed_path.endswith("/"):
        trimmed_path = trimmed_path[:-1]

    if not trimmed_path:
        raise InvalidRepositoryURLError(
            "Repository URL must include owner and repository name."
        )

    segments = trimmed_path.split("/")
    if len(segments) != 2 or any(not segment for segment in segments):
        raise InvalidRepositoryURLError(
            "Use the canonical repository URL format: https://github.com/owner/repo."
        )

    owner, name = segments
    return validate_owner_name(owner, name)
