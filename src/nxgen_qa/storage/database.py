"""SQLite database connection management and migration bootstrap."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from nxgen_qa.core.errors import StorageError
from nxgen_qa.core.logging import get_logger
from nxgen_qa.storage.migrations import apply_migrations

logger = get_logger("storage")


class Database:
    """Thread-safe local SQLite database wrapper with WAL fallback."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def initialize(self) -> list[int]:
        """Create parent directories, initialize database file, and run migrations."""
        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            with self.connect() as conn:
                applied = apply_migrations(conn)
                return applied
        except sqlite3.Error as exc:
            raise StorageError(
                f"Failed to initialize SQLite database at {self.db_path}: {exc}",
                hint="Check directory permissions and disk space.",
            ) from exc

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        """Open a configured SQLite connection inside a transaction context."""
        conn: sqlite3.Connection | None = None
        try:
            conn = sqlite3.connect(str(self.db_path), timeout=5.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute("PRAGMA busy_timeout = 5000;")
            try:
                conn.execute("PRAGMA journal_mode = WAL;")
            except sqlite3.OperationalError:
                logger.warning("WAL mode unavailable for %s; falling back to DELETE.", self.db_path)
                conn.execute("PRAGMA journal_mode = DELETE;")
            yield conn
            conn.commit()
        except sqlite3.IntegrityError:
            if conn is not None:
                conn.rollback()
            raise
        except sqlite3.Error as exc:
            if conn is not None:
                conn.rollback()
            raise StorageError(f"SQLite error: {exc}") from exc
        finally:
            if conn is not None:
                conn.close()
