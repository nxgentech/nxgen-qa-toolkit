"""Test case management domain models."""

from enum import StrEnum

from pydantic import BaseModel, Field


class TestPriority(StrEnum):
    """Test case priority level."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TestStatus(StrEnum):
    """Test case execution status."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    PASSED = "passed"
    FAILED = "failed"
    BLOCKED = "blocked"
    SKIPPED = "skipped"


EXECUTED_STATUSES: frozenset[TestStatus] = frozenset(
    {TestStatus.PASSED, TestStatus.FAILED, TestStatus.BLOCKED, TestStatus.SKIPPED}
)


class TestCaseCreate(BaseModel):
    """Payload for creating a new test case."""

    id: str | None = None
    title: str = Field(min_length=1, max_length=250)
    description: str = ""
    module: str = "general"
    priority: TestPriority = TestPriority.MEDIUM
    status: TestStatus = TestStatus.PENDING
    preconditions: str = ""
    steps: list[str] = Field(default_factory=list)
    expected_result: str = ""
    actual_result: str = ""
    tags: list[str] = Field(default_factory=list)
    assignee: str = ""
    defect_ref: str = ""


class TestCaseUpdate(BaseModel):
    """Partial update payload for an existing test case."""

    title: str | None = Field(default=None, min_length=1, max_length=250)
    description: str | None = None
    module: str | None = None
    priority: TestPriority | None = None
    preconditions: str | None = None
    steps: list[str] | None = None
    expected_result: str | None = None
    actual_result: str | None = None
    tags: list[str] | None = None
    assignee: str | None = None
    defect_ref: str | None = None


class TestCase(BaseModel):
    """Persisted test case record."""

    id: str
    title: str
    description: str = ""
    module: str = "general"
    priority: TestPriority = TestPriority.MEDIUM
    status: TestStatus = TestStatus.PENDING
    preconditions: str = ""
    steps: list[str] = Field(default_factory=list)
    expected_result: str = ""
    actual_result: str = ""
    tags: list[str] = Field(default_factory=list)
    assignee: str = ""
    defect_ref: str = ""
    created_at: str
    updated_at: str
    executed_at: str | None = None


class TestRunHistoryEntry(BaseModel):
    """Audit trail entry for a test case status transition."""

    id: int
    test_case_id: str
    previous_status: str | None
    new_status: str
    notes: str = ""
    changed_at: str


class ImportResult(BaseModel):
    """Summary returned after importing test cases from CSV or JSON."""

    source_path: str
    created: int = 0
    updated: int = 0
    skipped: int = 0
    errors: list[str] = Field(default_factory=list)


class TestSummary(BaseModel):
    """Aggregated statistics computed strictly from recorded test cases."""

    total: int = 0
    by_status: dict[str, int] = Field(default_factory=dict)
    by_priority: dict[str, int] = Field(default_factory=dict)
    by_module: dict[str, int] = Field(default_factory=dict)
    executed_count: int = 0
    pass_rate_percent: float | None = None
