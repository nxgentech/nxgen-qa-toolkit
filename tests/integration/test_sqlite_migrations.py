"""Integration tests for SQLite initialization and idempotent migrations."""

from pathlib import Path

from nxgen_qa.storage.database import Database


def test_sqlite_migrations_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "nested" / "qa.db"
    db = Database(db_path)
    first = db.initialize()
    assert first == [1]

    # Second run applies nothing
    second = db.initialize()
    assert second == []

    with db.connect() as conn:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
    expected_tables = {
        "schema_migrations",
        "test_cases",
        "test_run_history",
        "manifests",
        "backup_verifications",
        "checkpoints",
        "release_evaluations",
    }
    assert expected_tables.issubset(tables)
