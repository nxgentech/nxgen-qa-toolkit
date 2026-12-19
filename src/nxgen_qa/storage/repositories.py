"""Parameterized SQLite repositories for all persisted toolkit entities."""

import json
import sqlite3
from typing import Any

from nxgen_qa.core.errors import ConflictError, EntityNotFoundError
from nxgen_qa.models.backup import BackupVerificationResult
from nxgen_qa.models.checkpoint import Checkpoint
from nxgen_qa.models.release import CriterionResult, ReleaseEvaluation
from nxgen_qa.models.test_case import (
    TestCase,
    TestPriority,
    TestRunHistoryEntry,
    TestStatus,
)
from nxgen_qa.storage.database import Database


def _row_to_test_case(row: sqlite3.Row) -> TestCase:
    return TestCase(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        module=row["module"],
        priority=TestPriority(row["priority"]),
        status=TestStatus(row["status"]),
        preconditions=row["preconditions"],
        steps=json.loads(row["steps_json"]),
        expected_result=row["expected_result"],
        actual_result=row["actual_result"],
        tags=json.loads(row["tags_json"]),
        assignee=row["assignee"],
        defect_ref=row["defect_ref"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        executed_at=row["executed_at"],
    )


class TestCaseRepository:
    """SQLite repository for ``test_cases`` and ``test_run_history``."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def insert(self, case: TestCase) -> TestCase:
        try:
            with self.db.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO test_cases (
                        id, title, description, module, priority, status,
                        preconditions, steps_json, expected_result, actual_result,
                        tags_json, assignee, defect_ref, created_at, updated_at, executed_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        case.id,
                        case.title,
                        case.description,
                        case.module,
                        case.priority.value,
                        case.status.value,
                        case.preconditions,
                        json.dumps(case.steps),
                        case.expected_result,
                        case.actual_result,
                        json.dumps(case.tags),
                        case.assignee,
                        case.defect_ref,
                        case.created_at,
                        case.updated_at,
                        case.executed_at,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(
                f"Test case '{case.id}' already exists.",
                hint="Use a unique ID or update the existing test case.",
            ) from exc
        return case

    def get(self, case_id: str) -> TestCase:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM test_cases WHERE id = ?", (case_id,)).fetchone()
        if row is None:
            raise EntityNotFoundError(
                f"Test case '{case_id}' not found.",
                hint="Run 'nxgen-qa test list' to see existing IDs.",
            )
        return _row_to_test_case(row)

    def exists(self, case_id: str) -> bool:
        with self.db.connect() as conn:
            row = conn.execute("SELECT 1 FROM test_cases WHERE id = ?", (case_id,)).fetchone()
        return row is not None

    def list_all(
        self,
        *,
        status: TestStatus | None = None,
        priority: TestPriority | None = None,
        module: str | None = None,
        tag: str | None = None,
        search: str | None = None,
    ) -> list[TestCase]:
        clauses: list[str] = []
        params: list[Any] = []
        if status is not None:
            clauses.append("status = ?")
            params.append(status.value)
        if priority is not None:
            clauses.append("priority = ?")
            params.append(priority.value)
        if module is not None:
            clauses.append("module = ?")
            params.append(module)
        if search is not None:
            like = f"%{search}%"
            clauses.append("(id LIKE ? OR title LIKE ? OR description LIKE ?)")
            params.extend([like, like, like])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        with self.db.connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM test_cases {where} ORDER BY id ASC",
                params,
            ).fetchall()
        cases = [_row_to_test_case(row) for row in rows]
        if tag is not None:
            cases = [c for c in cases if tag in c.tags]
        return cases

    def update(self, case: TestCase) -> TestCase:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                UPDATE test_cases
                SET title = ?, description = ?, module = ?, priority = ?, status = ?,
                    preconditions = ?, steps_json = ?, expected_result = ?, actual_result = ?,
                    tags_json = ?, assignee = ?, defect_ref = ?, updated_at = ?, executed_at = ?
                WHERE id = ?
                """,
                (
                    case.title,
                    case.description,
                    case.module,
                    case.priority.value,
                    case.status.value,
                    case.preconditions,
                    json.dumps(case.steps),
                    case.expected_result,
                    case.actual_result,
                    json.dumps(case.tags),
                    case.assignee,
                    case.defect_ref,
                    case.updated_at,
                    case.executed_at,
                    case.id,
                ),
            )
            if cur.rowcount == 0:
                raise EntityNotFoundError(f"Test case '{case.id}' not found.")
        return case

    def delete(self, case_id: str) -> None:
        with self.db.connect() as conn:
            cur = conn.execute("DELETE FROM test_cases WHERE id = ?", (case_id,))
            if cur.rowcount == 0:
                raise EntityNotFoundError(f"Test case '{case_id}' not found.")

    def record_history(
        self,
        test_case_id: str,
        previous_status: str | None,
        new_status: str,
        notes: str,
        changed_at: str,
    ) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO test_run_history (
                    test_case_id, previous_status, new_status, notes, changed_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (test_case_id, previous_status, new_status, notes, changed_at),
            )

    def get_history(self, test_case_id: str | None = None) -> list[TestRunHistoryEntry]:
        with self.db.connect() as conn:
            if test_case_id is not None:
                rows = conn.execute(
                    "SELECT * FROM test_run_history WHERE test_case_id = ? ORDER BY id ASC",
                    (test_case_id,),
                ).fetchall()
            else:
                rows = conn.execute("SELECT * FROM test_run_history ORDER BY id ASC").fetchall()
        return [
            TestRunHistoryEntry(
                id=row["id"],
                test_case_id=row["test_case_id"],
                previous_status=row["previous_status"],
                new_status=row["new_status"],
                notes=row["notes"],
                changed_at=row["changed_at"],
            )
            for row in rows
        ]

    def next_sequence_number(self) -> int:
        with self.db.connect() as conn:
            row = conn.execute("SELECT COUNT(*) FROM test_cases").fetchone()
        return int(row[0]) + 1 if row else 1


class ManifestRepository:
    """SQLite repository for generated integrity manifest metadata."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def save(
        self,
        manifest_id: str,
        name: str,
        root_path: str,
        manifest_path: str,
        file_count: int,
        total_bytes: int,
        created_at: str,
    ) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO manifests (
                    id, name, root_path, manifest_path, file_count, total_bytes, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (manifest_id, name, root_path, manifest_path, file_count, total_bytes, created_at),
            )

    def get_latest(self) -> dict[str, Any] | None:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM manifests ORDER BY created_at DESC LIMIT 1"
            ).fetchone()
        return dict(row) if row is not None else None


class BackupRepository:
    """SQLite repository for backup verification history."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def save(self, result: BackupVerificationResult) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO backup_verifications (
                    id, source_path, backup_path, status, matched_count,
                    missing_count, mismatched_count, extra_count, details_json, verified_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.id,
                    result.source_path,
                    result.backup_path,
                    result.status,
                    result.matched_count,
                    len(result.missing_files),
                    len(result.mismatched_files),
                    len(result.extra_files),
                    result.model_dump_json(),
                    result.verified_at,
                ),
            )

    def list_history(self, limit: int = 20) -> list[BackupVerificationResult]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT details_json FROM backup_verifications ORDER BY verified_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [BackupVerificationResult.model_validate_json(row["details_json"]) for row in rows]

    def get_latest(self) -> BackupVerificationResult | None:
        history = self.list_history(limit=1)
        return history[0] if history else None


class CheckpointRepository:
    """SQLite repository for development checkpoints."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def insert(self, checkpoint: Checkpoint) -> Checkpoint:
        try:
            with self.db.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO checkpoints (
                        id, label, description, root_path, manifest_path,
                        db_snapshot_path, git_commit, file_count, total_bytes, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        checkpoint.id,
                        checkpoint.label,
                        checkpoint.description,
                        checkpoint.root_path,
                        checkpoint.manifest_path,
                        checkpoint.db_snapshot_path,
                        checkpoint.git_commit,
                        checkpoint.file_count,
                        checkpoint.total_bytes,
                        checkpoint.created_at,
                    ),
                )
        except sqlite3.IntegrityError as exc:
            raise ConflictError(
                f"Checkpoint label '{checkpoint.label}' already exists.",
                hint="Choose a unique checkpoint label.",
            ) from exc
        return checkpoint

    def get(self, identifier: str) -> Checkpoint:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM checkpoints WHERE id = ? OR label = ?",
                (identifier, identifier),
            ).fetchone()
        if row is None:
            raise EntityNotFoundError(
                f"Checkpoint '{identifier}' not found.",
                hint="Run 'nxgen-qa checkpoint list' to see available checkpoints.",
            )
        return Checkpoint(**dict(row))

    def list_all(self) -> list[Checkpoint]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM checkpoints ORDER BY created_at DESC").fetchall()
        return [Checkpoint(**dict(row)) for row in rows]

    def get_latest(self) -> Checkpoint | None:
        items = self.list_all()
        return items[0] if items else None


class ReleaseRepository:
    """SQLite repository for release readiness evaluations."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def save(self, evaluation: ReleaseEvaluation) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO release_evaluations (
                    id, version, status, blockers_count, warnings_count, criteria_json, evaluated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evaluation.id,
                    evaluation.version,
                    evaluation.status,
                    evaluation.blockers_count,
                    evaluation.warnings_count,
                    json.dumps([c.model_dump(mode="json") for c in evaluation.criteria]),
                    evaluation.evaluated_at,
                ),
            )

    def list_history(self, limit: int = 20) -> list[ReleaseEvaluation]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM release_evaluations ORDER BY evaluated_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        results: list[ReleaseEvaluation] = []
        for row in rows:
            criteria = [
                CriterionResult.model_validate(item) for item in json.loads(row["criteria_json"])
            ]
            results.append(
                ReleaseEvaluation(
                    id=row["id"],
                    version=row["version"],
                    status=row["status"],
                    blockers_count=row["blockers_count"],
                    warnings_count=row["warnings_count"],
                    criteria=criteria,
                    evaluated_at=row["evaluated_at"],
                )
            )
        return results

    def get_latest(self) -> ReleaseEvaluation | None:
        history = self.list_history(limit=1)
        return history[0] if history else None
