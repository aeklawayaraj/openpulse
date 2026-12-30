"""Unit tests for strict GitHub repository URL validation."""

from __future__ import annotations

import pytest
from app.core.exceptions import InvalidRepositoryURLError
from app.core.url_validator import parse_github_repo_url, validate_owner_name


@pytest.mark.parametrize(
    ("raw_url", "expected_owner", "expected_name"),
    [
        ("https://github.com/fastapi/fastapi", "fastapi", "fastapi"),
        ("https://github.com/fastapi/fastapi/", "fastapi", "fastapi"),
        ("  https://github.com/pydantic/pydantic/  ", "pydantic", "pydantic"),
        ("https://github.com/vercel/next.js", "vercel", "next.js"),
        ("https://github.com/org-name/repo_name-1.0", "org-name", "repo_name-1.0"),
        ("https://github.com/a/b", "a", "b"),
        ("HTTPS://GITHUB.COM/Owner/Repo", "Owner", "Repo"),
        ("https://github.com/octocat/.github", "octocat", ".github"),
    ],
)
def test_accepts_canonical_github_urls(
    raw_url: str,
    expected_owner: str,
    expected_name: str,
) -> None:
    parsed = parse_github_repo_url(raw_url)
    assert parsed.owner == expected_owner
    assert parsed.name == expected_name
    assert parsed.owner_lower == expected_owner.lower()
    assert parsed.name_lower == expected_name.lower()


@pytest.mark.parametrize(
    "bad_url",
    [
        "",
        "   ",
        "http://github.com/owner/repo",
        "ftp://github.com/owner/repo",
        "https://gitlab.com/owner/repo",
        "https://www.github.com/owner/repo",
        "https://api.github.com/repos/owner/repo",
        "https://github.com.evil.com/owner/repo",
        "https://github.com:443/owner/repo",
        "https://github.com:8443/owner/repo",
        "https://user@github.com/owner/repo",
        "https://user:pass@github.com/owner/repo",
        "https://github.com/owner/repo/tree/main",
        "https://github.com/owner/repo/issues/1",
        "https://github.com/owner/repo//",
        "https://github.com/owner//repo",
        "https://github.com/owner",
        "https://github.com/",
        "https://github.com/owner/repo?tab=readme-ov-file",
        "https://github.com/owner/repo?",
        "https://github.com/owner/repo#readme",
        "https://github.com/owner/repo.git",
        "https://github.com/owner%2fextra/repo",
        "https://github.com/owner\\repo",
        "https://github.com/-badowner/repo",
        "https://github.com/badowner-/repo",
        "https://github.com/bad--owner/repo",
        "https://github.com/../repo",
        "https://github.com/owner/..",
        "https://github.com/owner/repo\n",
        "not a url at all",
    ],
)
def test_rejects_invalid_or_unsafe_urls(bad_url: str) -> None:
    with pytest.raises(InvalidRepositoryURLError):
        parse_github_repo_url(bad_url)


def test_validate_owner_name_rejects_path_traversal() -> None:
    with pytest.raises(InvalidRepositoryURLError):
        validate_owner_name("..", "secret")
    with pytest.raises(InvalidRepositoryURLError):
        validate_owner_name("owner", ".")
    with pytest.raises(InvalidRepositoryURLError):
        validate_owner_name("owner", "repo.git")
