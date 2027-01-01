import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { CommitActivityChart } from "@/components/charts/commit-activity-chart";
import type { WeeklyCommitPoint } from "@openpulse/shared-types";

function makeWeeks(count: number): WeeklyCommitPoint[] {
  return Array.from({ length: count }, (_, index) => ({
    week_start: `2026-${String(Math.floor(index / 4) + 1).padStart(2, "0")}-${String((index % 4) * 7 + 1).padStart(2, "0")}`,
    total: index + 1,
  }));
}

describe("CommitActivityChart", () => {
  it("renders the unavailable state for an empty series", () => {
    const { container } = render(<CommitActivityChart data={[]} />);

    expect(
      screen.getByText("No weekly commit data available from GitHub."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("group", { name: "Commit chart range" }),
    ).not.toBeInTheDocument();
    expect(container.textContent).not.toMatch(/Total:/);
  });

  it("hides the range toggle and reports stats for a 12-week series", () => {
    const { container } = render(<CommitActivityChart data={makeWeeks(8)} />);

    expect(
      screen.queryByRole("group", { name: "Commit chart range" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "12w" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "52w" })).not.toBeInTheDocument();
    expect(container.textContent).toContain("Total: 36 commits");
    expect(container.textContent).toContain("Avg: 4.5/wk");
    expect(container.textContent).toContain("Peak: 8/wk");
    expect(
      screen.getByRole("img", { name: "Weekly commit activity chart (12w)" }),
    ).toBeInTheDocument();
  });

  it("switches between 52w and 12w for a longer series and updates stats", async () => {
    const user = userEvent.setup();
    const { container } = render(<CommitActivityChart data={makeWeeks(20)} />);

    const toggle = screen.getByRole("group", { name: "Commit chart range" });
    expect(toggle).toBeInTheDocument();
    const twelve = screen.getByRole("button", { name: "12w" });
    const fiftyTwo = screen.getByRole("button", { name: "52w" });

    expect(fiftyTwo).toHaveAttribute("aria-pressed", "true");
    expect(twelve).toHaveAttribute("aria-pressed", "false");
    expect(container.textContent).toContain("Total: 210 commits");
    expect(container.textContent).toContain("Avg: 10.5/wk");
    expect(container.textContent).toContain("Peak: 20/wk");
    expect(
      screen.getByRole("img", { name: "Weekly commit activity chart (52w)" }),
    ).toBeInTheDocument();

    await user.click(twelve);

    expect(twelve).toHaveAttribute("aria-pressed", "true");
    expect(fiftyTwo).toHaveAttribute("aria-pressed", "false");
    expect(container.textContent).toContain("Total: 174 commits");
    expect(container.textContent).toContain("Avg: 14.5/wk");
    expect(container.textContent).toContain("Peak: 20/wk");
    expect(
      screen.getByRole("img", { name: "Weekly commit activity chart (12w)" }),
    ).toBeInTheDocument();

    await user.click(fiftyTwo);

    expect(fiftyTwo).toHaveAttribute("aria-pressed", "true");
    expect(container.textContent).toContain("Total: 210 commits");
    expect(container.textContent).toContain("Avg: 10.5/wk");
  });

  it("shows the toggle at the 13-week boundary and defaults to the 52w view", () => {
    const { container } = render(<CommitActivityChart data={makeWeeks(13)} />);

    expect(
      screen.getByRole("group", { name: "Commit chart range" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "52w" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    expect(container.textContent).toContain("Total: 91 commits");
    expect(container.textContent).toContain("Avg: 7.0/wk");
    expect(container.textContent).toContain("Peak: 13/wk");
  });
});
