"""Database migration tests validating Alembic upgrade and downgrade."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from app.db.session import create_db_engine
from sqlalchemy import inspect

API_ROOT = Path(__file__).resolve().parent.parent


def test_alembic_upgrade_downgrade_cycle(tmp_path: Path) -> None:
    db_file = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    cfg = Config(str(API_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(API_ROOT / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    cfg.cmd_opts = type("Opts", (), {"x": [f"sqlalchemy_url={db_url}"]})()

    command.upgrade(cfg, "head")
    engine = create_db_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert {
            "repositories",
            "health_reports",
            "activity_snapshots",
            "contributor_snapshots",
            "recommendations",
            "alembic_version",
        }.issubset(tables)
        unique_constraints = {
            c["name"] for c in inspect(engine).get_unique_constraints("repositories")
        }
        assert "uq_repositories_github_id" in unique_constraints
    finally:
        engine.dispose()

    command.downgrade(cfg, "base")
    engine_after = create_db_engine(db_url)
    try:
        tables_after = set(inspect(engine_after).get_table_names())
        assert "repositories" not in tables_after
        assert "health_reports" not in tables_after
    finally:
        engine_after.dispose()

    command.upgrade(cfg, "head")
