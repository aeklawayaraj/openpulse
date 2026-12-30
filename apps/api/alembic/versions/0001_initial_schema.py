"""Initial OpenPulse schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-31
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JsonType = sa.JSON().with_variant(JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "repositories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("github_id", sa.BigInteger(), nullable=True),
        sa.Column("owner", sa.String(length=39), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("owner_lower", sa.String(length=39), nullable=False),
        sa.Column("name_lower", sa.String(length=100), nullable=False),
        sa.Column("html_url", sa.String(length=256), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("primary_language", sa.String(length=64), nullable=True),
        sa.Column("topics", JsonType, nullable=False),
        sa.Column("license_spdx", sa.String(length=64), nullable=True),
        sa.Column("default_branch", sa.String(length=128), nullable=True),
        sa.Column("stars_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("forks_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("watchers_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("open_issues_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("size_kb", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_archived", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_fork", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("has_issues", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at_gh", sa.DateTime(timezone=True), nullable=True),
        sa.Column("pushed_at_gh", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at_gh", sa.DateTime(timezone=True), nullable=True),
        sa.Column("community_health_pct", sa.Integer(), nullable=True),
        sa.Column("has_readme", sa.Boolean(), nullable=True),
        sa.Column("has_contributing", sa.Boolean(), nullable=True),
        sa.Column("has_code_of_conduct", sa.Boolean(), nullable=True),
        sa.Column("has_issue_template", sa.Boolean(), nullable=True),
        sa.Column("has_pr_template", sa.Boolean(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_analyzed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_repositories")),
        sa.UniqueConstraint("owner_lower", "name_lower", name="uq_repositories_owner_name_lower"),
    )
    op.create_index("ix_repositories_github_id", "repositories", ["github_id"], unique=False)
    op.create_index(
        "ix_repositories_last_analyzed_at", "repositories", ["last_analyzed_at"], unique=False
    )

    op.create_table(
        "health_reports",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("repository_id", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("methodology_version", sa.String(length=32), nullable=False),
        sa.Column("analysis_window_days", sa.Integer(), nullable=False),
        sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("data_completeness_pct", sa.Integer(), nullable=False),
        sa.Column("available_dimensions", sa.Integer(), nullable=False),
        sa.Column("total_dimensions", sa.Integer(), nullable=False, server_default="4"),
        sa.Column("maintenance_score", sa.Float(), nullable=True),
        sa.Column("contributor_diversity_score", sa.Float(), nullable=True),
        sa.Column("issue_management_score", sa.Float(), nullable=True),
        sa.Column("pr_responsiveness_score", sa.Float(), nullable=True),
        sa.Column("dimensions_json", JsonType, nullable=False),
        sa.Column("warnings_json", JsonType, nullable=False),
        sa.Column("github_api_calls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rate_limit_remaining", sa.Integer(), nullable=True),
        sa.Column("contributors_total_fetched", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("contributors_human_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("contributors_bot_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "contributors_truncated",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "contributors_total_human_commits",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
        sa.Column("top_contributor_share_pct", sa.Float(), nullable=True),
        sa.Column("bus_factor_50", sa.Integer(), nullable=True),
        sa.Column("effective_contributors", sa.Float(), nullable=True),
        sa.Column("hhi_index", sa.Float(), nullable=True),
        sa.Column("contributors_note", sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(
            ["repository_id"],
            ["repositories.id"],
            name=op.f("fk_health_reports_repository_id_repositories"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_health_reports")),
        sa.UniqueConstraint(
            "repository_id",
            "idempotency_key",
            name="uq_health_reports_repo_idempotency",
        ),
    )
    op.create_index(
        "ix_health_reports_repo_analyzed_at",
        "health_reports",
        ["repository_id", "analyzed_at"],
        unique=False,
    )

    op.create_table(
        "activity_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column(
            "commit_activity_available",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("commit_activity_note", sa.String(length=500), nullable=True),
        sa.Column("total_commits_12w", sa.Integer(), nullable=True),
        sa.Column("active_weeks_12w", sa.Integer(), nullable=True),
        sa.Column("total_commits_52w", sa.Integer(), nullable=True),
        sa.Column("weekly_commits_json", JsonType, nullable=False),
        sa.Column("issue_summary_json", JsonType, nullable=False),
        sa.Column("pr_summary_json", JsonType, nullable=False),
        sa.ForeignKeyConstraint(
            ["report_id"],
            ["health_reports.id"],
            name=op.f("fk_activity_snapshots_report_id_health_reports"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_activity_snapshots")),
        sa.UniqueConstraint("report_id", name="uq_activity_snapshots_report_id"),
    )

    op.create_table(
        "contributor_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("login", sa.String(length=100), nullable=False),
        sa.Column("contributions", sa.Integer(), nullable=False),
        sa.Column("is_bot", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("share_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("avatar_url", sa.String(length=512), nullable=True),
        sa.ForeignKeyConstraint(
            ["report_id"],
            ["health_reports.id"],
            name=op.f("fk_contributor_snapshots_report_id_health_reports"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_contributor_snapshots")),
        sa.UniqueConstraint("report_id", "login", name="uq_contributor_snapshots_report_login"),
    )
    op.create_index(
        "ix_contributor_snapshots_report_rank",
        "contributor_snapshots",
        ["report_id", "rank"],
        unique=False,
    )

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("report_id", sa.Integer(), nullable=False),
        sa.Column("rule_id", sa.String(length=64), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("dimension", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("evidence_json", JsonType, nullable=False),
        sa.Column("suggested_action", sa.Text(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(
            ["report_id"],
            ["health_reports.id"],
            name=op.f("fk_recommendations_report_id_health_reports"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_recommendations")),
        sa.UniqueConstraint("report_id", "rule_id", name="uq_recommendations_report_rule"),
    )
    op.create_index(
        "ix_recommendations_report_sort",
        "recommendations",
        ["report_id", "sort_order"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_recommendations_report_sort", table_name="recommendations")
    op.drop_table("recommendations")
    op.drop_index("ix_contributor_snapshots_report_rank", table_name="contributor_snapshots")
    op.drop_table("contributor_snapshots")
    op.drop_table("activity_snapshots")
    op.drop_index("ix_health_reports_repo_analyzed_at", table_name="health_reports")
    op.drop_table("health_reports")
    op.drop_index("ix_repositories_last_analyzed_at", table_name="repositories")
    op.drop_index("ix_repositories_github_id", table_name="repositories")
    op.drop_table("repositories")
