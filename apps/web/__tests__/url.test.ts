import { describe, expect, it } from "vitest";

import { validateGitHubRepoUrl } from "@/lib/url";

describe("validateGitHubRepoUrl", () => {
  it("accepts canonical GitHub repository URLs with or without trailing slash", () => {
    expect(validateGitHubRepoUrl("https://github.com/fastapi/fastapi")).toEqual({
      valid: true,
      owner: "fastapi",
      name: "fastapi",
    });
    expect(validateGitHubRepoUrl("https://github.com/vercel/next.js/")).toEqual({
      valid: true,
      owner: "vercel",
      name: "next.js",
    });
  });

  it("rejects invalid hosts, queries, fragments, extra segments, and http", () => {
    const invalid = [
      "",
      "http://github.com/owner/repo",
      "https://gitlab.com/owner/repo",
      "https://github.com/owner/repo/tree/main",
      "https://github.com/owner/repo?tab=readme",
      "https://github.com/owner/repo#section",
      "https://user@github.com/owner/repo",
      "https://github.com/owner/repo.git",
      "https://github.com/owner",
      "https://github.com/owner%2fsub/repo",
      "https://github.com/owner/repo\n",
      "\thttps://github.com/owner/repo",
    ];
    for (const url of invalid) {
      expect(validateGitHubRepoUrl(url).valid).toBe(false);
    }
  });
});
