"""Unit tests for Test Case Manager."""

import json
from pathlib import Path

import pytest

from nxgen_qa.core.errors import ConflictError, EntityNotFoundError, ValidationError
from nxgen_qa.models.test_case import TestCaseCreate, TestCaseUpdate, TestPriority, TestStatus
from nxgen_qa.services.test_case_manager import TestCaseManager
from nxgen_qa.storage.database import Database
from nxgen_qa.storage.repositories import TestCaseRepository


def _make_manager(db: Database) -> TestCaseManager:
    return TestCaseManager(TestCaseRepository(db))


def test_empty_summary_no_division_by_zero(initialized_db: Database) -> None:
    mgr = _make_manager(initialized_db)
    summary = mgr.get_summary()
    assert summary.total == 0
    assert summary.executed_count == 0
    assert summary.pass_rate_percent is None


def test_crud_filters_status_history_and_delete(initialized_db: Database) -> None:
    mgr = _make_manager(initialized_db)
    tc1 = mgr.create_case(
        TestCaseCreate(
            title="Login works",
            module="auth",
            priority=TestPriority.CRITICAL,
            tags=["smoke", "auth"],
        )
    )
    assert tc1.id == "TC-0001"
    with pytest.raises(ConflictError):
        mgr.create_case(TestCaseCreate(id=tc1.id, title="Duplicate"))

    updated = mgr.update_case(tc1.id, TestCaseUpdate(assignee="qa-bot"))
    assert updated.assignee == "qa-bot"

    done = mgr.set_status(
        tc1.id, TestStatus.PASSED, actual_result="200 OK", notes="Verified locally"
    )
    assert done.status == TestStatus.PASSED
    assert done.executed_at is not None

    filtered = mgr.list_cases(status=TestStatus.PASSED, module="auth", tag="smoke", search="Login")
    assert len(filtered) == 1
    assert len(mgr.get_history(tc1.id)) == 2

    summary = mgr.get_summary()
    assert summary.total == 1
    assert summary.pass_rate_percent == 100.0

    with pytest.raises(ValidationError):
        mgr.delete_case(tc1.id, confirm=False)
    mgr.delete_case(tc1.id, confirm=True)
    with pytest.raises(EntityNotFoundError):
        mgr.get_case(tc1.id)


def test_import_export_csv_and_json_with_duplicates(
    initialized_db: Database, tmp_path: Path
) -> None:
    mgr = _make_manager(initialized_db)
    csv_file = tmp_path / "cases.csv"
    csv_file.write_text(
        "\ufeffid,title,module,priority,status,tags,steps\n"
        'TC-100,Check BOM,import,high,passed,"smoke,csv",step1 | step2\n'
        "TC-101,Bad prio,import,invalid,pending,,\n",
        encoding="utf-8",
    )
    res = mgr.import_cases(csv_file)
    assert res.created == 1
    assert len(res.errors) == 1

    # Duplicate skip, update, and error
    skip_res = mgr.import_cases(csv_file, on_duplicate="skip")
    assert skip_res.skipped == 1
    with pytest.raises(ConflictError):
        mgr.import_cases(csv_file, on_duplicate="error")

    upd_json = tmp_path / "update.json"
    upd_json.write_text(
        json.dumps(
            [
                {
                    "id": "TC-100",
                    "title": "Check BOM Updated",
                    "module": "import",
                    "priority": "critical",
                    "status": "failed",
                }
            ]
        ),
        encoding="utf-8",
    )
    upd_res = mgr.import_cases(upd_json, on_duplicate="update")
    assert upd_res.updated == 1
    assert mgr.get_case("TC-100").status == TestStatus.FAILED

    csv_out = tmp_path / "export.csv"
    json_out = tmp_path / "export.json"
    mgr.export_cases(csv_out)
    mgr.export_cases(json_out)
    assert csv_out.is_file() and json_out.is_file()
    with pytest.raises(ConflictError):
        mgr.export_cases(csv_out)
