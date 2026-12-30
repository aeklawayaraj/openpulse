"""Make repositories.github_id unique (nullable) to preserve history across renames.

Revision ID: 0002_unique_github_id
Revises: 0001_initial_schema
Create Date: 2026-12-31
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0002_unique_github_id"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index("ix_repositories_github_id", table_name="repositories")
    with op.batch_alter_table("repositories") as batch_op:
        batch_op.create_unique_constraint("uq_repositories_github_id", ["github_id"])


def downgrade() -> None:
    with op.batch_alter_table("repositories") as batch_op:
        batch_op.drop_constraint("uq_repositories_github_id", type_="unique")
    op.create_index("ix_repositories_github_id", "repositories", ["github_id"], unique=False)
