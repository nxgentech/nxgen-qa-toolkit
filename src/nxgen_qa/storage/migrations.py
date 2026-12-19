"""SQLite schema migrations."""

import sqlite3

from nxgen_qa.core.time_utils import utc_now_iso

SCHEMA_V1_STATEMENTS: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS schema_migrations (
        version INTEGER PRIMARY KEY,
        applied_at TEXT NOT NULL,
        description TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS test_cases (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        module TEXT NOT NULL DEFAULT 'general',
        priority TEXT NOT NULL DEFAULT 'medium',
        status TEXT NOT NULL DEFAULT 'pending',
        preconditions TEXT NOT NULL DEFAULT '',
        steps_json TEXT NOT NULL DEFAULT '[]',
        expected_result TEXT NOT NULL DEFAULT '',
        actual_result TEXT NOT NULL DEFAULT '',
        tags_json TEXT NOT NULL DEFAULT '[]',
        assignee TEXT NOT NULL DEFAULT '',
        defect_ref TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        executed_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS test_run_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        test_case_id TEXT NOT NULL,
        previous_status TEXT,
        new_status TEXT NOT NULL,
        notes TEXT NOT NULL DEFAULT '',
        changed_at TEXT NOT NULL,
        FOREIGN KEY (test_case_id) REFERENCES test_cases (id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS manifests (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        root_path TEXT NOT NULL,
        manifest_path TEXT NOT NULL,
        file_count INTEGER NOT NULL,
        total_bytes INTEGER NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS backup_verifications (
        id TEXT PRIMARY KEY,
        source_path TEXT NOT NULL,
        backup_path TEXT NOT NULL,
        status TEXT NOT NULL,
        matched_count INTEGER NOT NULL,
        missing_count INTEGER NOT NULL,
        mismatched_count INTEGER NOT NULL,
        extra_count INTEGER NOT NULL,
        details_json TEXT NOT NULL,
        verified_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS checkpoints (
        id TEXT PRIMARY KEY,
        label TEXT NOT NULL UNIQUE,
        description TEXT NOT NULL DEFAULT '',
        root_path TEXT NOT NULL,
        manifest_path TEXT NOT NULL,
        db_snapshot_path TEXT,
        git_commit TEXT,
        file_count INTEGER NOT NULL,
        total_bytes INTEGER NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS release_evaluations (
        id TEXT PRIMARY KEY,
        version TEXT NOT NULL,
        status TEXT NOT NULL,
        blockers_count INTEGER NOT NULL,
        warnings_count INTEGER NOT NULL,
        criteria_json TEXT NOT NULL,
        evaluated_at TEXT NOT NULL
    )
    """,
)

MIGRATIONS: tuple[tuple[int, str, tuple[str, ...]], ...] = (
    (1, "Initial QA toolkit schema", SCHEMA_V1_STATEMENTS),
)


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Apply all pending SQLite migrations and return applied version numbers."""
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL,
            description TEXT NOT NULL
        )
        """
    )
    rows = conn.execute("SELECT version FROM schema_migrations").fetchall()
    applied = {int(row[0]) for row in rows}
    newly_applied: list[int] = []

    for version, description, statements in MIGRATIONS:
        if version in applied:
            continue
        for stmt in statements:
            conn.execute(stmt)
        conn.execute(
            "INSERT INTO schema_migrations (version, applied_at, description) VALUES (?, ?, ?)",
            (version, utc_now_iso(), description),
        )
        newly_applied.append(version)

    conn.commit()
    return newly_applied
