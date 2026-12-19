"""Test Case Manager: CRUD, status transitions, CSV/JSON import/export, and summaries."""

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import ValidationError as PydanticValidationError

from nxgen_qa.core.errors import ConflictError, ValidationError
from nxgen_qa.core.time_utils import utc_now_iso
from nxgen_qa.models.test_case import (
    EXECUTED_STATUSES,
    ImportResult,
    TestCase,
    TestCaseCreate,
    TestCaseUpdate,
    TestPriority,
    TestRunHistoryEntry,
    TestStatus,
    TestSummary,
)
from nxgen_qa.storage.repositories import TestCaseRepository

CSV_COLUMNS = [
    "id",
    "title",
    "description",
    "module",
    "priority",
    "status",
    "preconditions",
    "steps",
    "expected_result",
    "actual_result",
    "tags",
    "assignee",
    "defect_ref",
]


def _detect_format(path: Path, explicit: str | None) -> str:
    fmt = explicit.lower() if explicit else path.suffix.lstrip(".").lower()
    if fmt not in {"csv", "json"}:
        raise ValidationError(f"Unsupported import/export format: {fmt!r}. Use 'csv' or 'json'.")
    return fmt


def _split_list_field(raw: str | list[str] | None, sep: str = ";") -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, list):
        return [str(item).strip() for item in raw if str(item).strip()]
    return [part.strip() for part in str(raw).split(sep) if part.strip()]


class TestCaseManager:
    """Service managing QA test cases and execution history."""

    def __init__(self, repo: TestCaseRepository) -> None:
        self.repo = repo

    def _generate_id(self) -> str:
        seq = self.repo.next_sequence_number()
        while True:
            candidate = f"TC-{seq:04d}"
            if not self.repo.exists(candidate):
                return candidate
            seq += 1

    def create_case(self, payload: TestCaseCreate) -> TestCase:
        """Create and persist a new test case with an initial history entry."""
        now = utc_now_iso()
        case_id = payload.id.strip() if payload.id else self._generate_id()
        executed_at = now if payload.status in EXECUTED_STATUSES else None
        case = TestCase(
            id=case_id,
            title=payload.title.strip(),
            description=payload.description,
            module=payload.module.strip() or "general",
            priority=payload.priority,
            status=payload.status,
            preconditions=payload.preconditions,
            steps=payload.steps,
            expected_result=payload.expected_result,
            actual_result=payload.actual_result,
            tags=payload.tags,
            assignee=payload.assignee,
            defect_ref=payload.defect_ref,
            created_at=now,
            updated_at=now,
            executed_at=executed_at,
        )
        created = self.repo.insert(case)
        self.repo.record_history(created.id, None, created.status.value, "Created", now)
        return created

    def get_case(self, case_id: str) -> TestCase:
        """Fetch a single test case by ID."""
        return self.repo.get(case_id)

    def list_cases(
        self,
        *,
        status: TestStatus | None = None,
        priority: TestPriority | None = None,
        module: str | None = None,
        tag: str | None = None,
        search: str | None = None,
    ) -> list[TestCase]:
        """List test cases matching optional filters."""
        return self.repo.list_all(
            status=status,
            priority=priority,
            module=module,
            tag=tag,
            search=search,
        )

    def update_case(self, case_id: str, patch: TestCaseUpdate) -> TestCase:
        """Apply partial field updates to an existing test case."""
        existing = self.repo.get(case_id)
        updates = patch.model_dump(exclude_none=True)
        updated = existing.model_copy(update={**updates, "updated_at": utc_now_iso()})
        return self.repo.update(updated)

    def set_status(
        self,
        case_id: str,
        new_status: TestStatus,
        *,
        actual_result: str | None = None,
        notes: str = "",
        defect_ref: str | None = None,
    ) -> TestCase:
        """Transition a test case status and append an audit trail record."""
        existing = self.repo.get(case_id)
        now = utc_now_iso()
        updates: dict[str, object] = {
            "status": new_status,
            "updated_at": now,
        }
        if new_status in EXECUTED_STATUSES:
            updates["executed_at"] = now
        if actual_result is not None:
            updates["actual_result"] = actual_result
        if defect_ref is not None:
            updates["defect_ref"] = defect_ref
        updated = self.repo.update(existing.model_copy(update=updates))
        self.repo.record_history(
            case_id,
            existing.status.value,
            new_status.value,
            notes,
            now,
        )
        return updated

    def delete_case(self, case_id: str, *, confirm: bool = False) -> None:
        """Delete a test case only when explicitly confirmed."""
        if not confirm:
            raise ValidationError(
                "Deleting a test case requires explicit confirmation (--yes).",
                hint="Re-run with --yes to confirm deletion.",
            )
        self.repo.delete(case_id)

    def get_history(self, case_id: str | None = None) -> list[TestRunHistoryEntry]:
        """Return status transition history for one or all test cases."""
        return self.repo.get_history(case_id)

    def import_cases(
        self,
        file_path: Path,
        *,
        fmt: str | None = None,
        on_duplicate: Literal["skip", "update", "error"] = "skip",
    ) -> ImportResult:
        """Import test cases from a CSV or JSON file."""
        if not file_path.is_file():
            raise ValidationError(f"Import file not found: {file_path}")
        resolved_fmt = _detect_format(file_path, fmt)
        rows = self._read_import_rows(file_path, resolved_fmt)
        result = ImportResult(source_path=str(file_path))

        for index, raw in enumerate(rows, start=1):
            try:
                payload = self._row_to_create_payload(raw)
            except (PydanticValidationError, ValueError) as exc:
                result.errors.append(f"Row {index}: {exc}")
                continue

            if payload.id and self.repo.exists(payload.id):
                if on_duplicate == "skip":
                    result.skipped += 1
                    continue
                if on_duplicate == "error":
                    raise ConflictError(f"Duplicate test case ID '{payload.id}' at row {index}.")
                if on_duplicate == "update":
                    existing = self.repo.get(payload.id)
                    patch = TestCaseUpdate(
                        title=payload.title,
                        description=payload.description,
                        module=payload.module,
                        priority=payload.priority,
                        preconditions=payload.preconditions,
                        steps=payload.steps,
                        expected_result=payload.expected_result,
                        actual_result=payload.actual_result,
                        tags=payload.tags,
                        assignee=payload.assignee,
                        defect_ref=payload.defect_ref,
                    )
                    self.update_case(existing.id, patch)
                    if payload.status != existing.status:
                        self.set_status(existing.id, payload.status, notes="Updated via import")
                    result.updated += 1
                    continue

            self.create_case(payload)
            result.created += 1

        return result

    def _read_import_rows(self, file_path: Path, fmt: str) -> list[dict[str, object]]:
        text = file_path.read_text(encoding="utf-8-sig")
        if fmt == "json":
            try:
                data = json.loads(text)
            except json.JSONDecodeError as exc:
                raise ValidationError(f"Invalid JSON in {file_path}: {exc}") from exc
            if isinstance(data, dict) and "test_cases" in data:
                data = data["test_cases"]
            if not isinstance(data, list):
                raise ValidationError("JSON import must be a list of test case objects.")
            return data

        reader = csv.DictReader(text.splitlines())
        if not reader.fieldnames or "title" not in reader.fieldnames:
            raise ValidationError("CSV import must contain at least a 'title' header column.")
        return list(reader)

    @staticmethod
    def _row_to_create_payload(raw: dict[str, object]) -> TestCaseCreate:
        case_id = str(raw["id"]).strip() if raw.get("id") else None
        title = str(raw.get("title") or "").strip()
        priority_raw = str(raw.get("priority") or "medium").strip().lower()
        status_raw = str(raw.get("status") or "pending").strip().lower()
        return TestCaseCreate(
            id=case_id or None,
            title=title,
            description=str(raw.get("description") or ""),
            module=str(raw.get("module") or "general"),
            priority=TestPriority(priority_raw),
            status=TestStatus(status_raw),
            preconditions=str(raw.get("preconditions") or ""),
            steps=_split_list_field(raw.get("steps"), sep="|"),  # type: ignore[arg-type]
            expected_result=str(raw.get("expected_result") or ""),
            actual_result=str(raw.get("actual_result") or ""),
            tags=_split_list_field(raw.get("tags"), sep=","),  # type: ignore[arg-type]
            assignee=str(raw.get("assignee") or ""),
            defect_ref=str(raw.get("defect_ref") or ""),
        )

    def export_cases(
        self,
        file_path: Path,
        *,
        fmt: str | None = None,
        overwrite: bool = False,
    ) -> Path:
        """Export all test cases to CSV or JSON non-destructively."""
        if file_path.exists() and not overwrite:
            raise ConflictError(
                f"Export target already exists: {file_path}",
                hint="Pass --overwrite to replace the existing file.",
            )
        resolved_fmt = _detect_format(file_path, fmt)
        cases = self.repo.list_all()
        file_path.parent.mkdir(parents=True, exist_ok=True)

        if resolved_fmt == "json":
            payload = [case.model_dump(mode="json") for case in cases]
            file_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            return file_path

        with file_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            for case in cases:
                writer.writerow(
                    {
                        "id": case.id,
                        "title": case.title,
                        "description": case.description,
                        "module": case.module,
                        "priority": case.priority.value,
                        "status": case.status.value,
                        "preconditions": case.preconditions,
                        "steps": " | ".join(case.steps),
                        "expected_result": case.expected_result,
                        "actual_result": case.actual_result,
                        "tags": ",".join(case.tags),
                        "assignee": case.assignee,
                        "defect_ref": case.defect_ref,
                    }
                )
        return file_path

    def get_summary(self) -> TestSummary:
        """Compute summary statistics strictly from persisted test cases."""
        cases = self.repo.list_all()
        status_counts = Counter(case.status.value for case in cases)
        priority_counts = Counter(case.priority.value for case in cases)
        module_counts = Counter(case.module for case in cases)

        by_status = {status.value: status_counts.get(status.value, 0) for status in TestStatus}
        by_priority = {prio.value: priority_counts.get(prio.value, 0) for prio in TestPriority}
        executed = sum(by_status[s.value] for s in EXECUTED_STATUSES)
        pass_rate: float | None = None
        if executed > 0:
            pass_rate = round((by_status[TestStatus.PASSED.value] / executed) * 100.0, 2)

        return TestSummary(
            total=len(cases),
            by_status=by_status,
            by_priority=by_priority,
            by_module=dict(sorted(module_counts.items())),
            executed_count=executed,
            pass_rate_percent=pass_rate,
        )
