"""Project Dashboard renderer displaying QA progress and release readiness."""

from typing import Any

from pydantic import BaseModel, Field
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from nxgen_qa.models.backup import BackupVerificationResult
from nxgen_qa.models.checkpoint import Checkpoint
from nxgen_qa.models.release import ReleaseEvaluation
from nxgen_qa.models.test_case import TestCase, TestStatus, TestSummary


class DashboardData(BaseModel):
    """Structured snapshot displayed by the terminal dashboard."""

    project_name: str
    project_version: str
    project_dir: str
    generated_at: str
    test_summary: TestSummary
    attention_items: list[TestCase] = Field(default_factory=list)
    latest_manifest: dict[str, Any] | None = None
    latest_backup: BackupVerificationResult | None = None
    latest_checkpoint: Checkpoint | None = None
    latest_release: ReleaseEvaluation | None = None


def _status_style(status: str) -> str:
    if status in {"passed", "ready"}:
        return "bold green"
    if status in {"failed", "blocked"}:
        return "bold red"
    if status in {"warning", "ready_with_warnings", "in_progress"}:
        return "bold yellow"
    return "dim"


def render_dashboard(data: DashboardData, console: Console) -> None:
    """Render the QA project dashboard to ``console`` using Rich panels/tables."""
    header_text = Text()
    header_text.append(f"{data.project_name}", style="bold cyan")
    header_text.append(f"  v{data.project_version}\n", style="cyan")
    header_text.append(
        f"Workspace: {data.project_dir}  |  Snapshot: {data.generated_at}", style="dim"
    )
    console.print(
        Panel(header_text, title="NxGen QA Toolkit — Project Dashboard", border_style="cyan")
    )

    # Test Case Progress table
    summary = data.test_summary
    pass_rate = (
        f"{summary.pass_rate_percent:.2f}%" if summary.pass_rate_percent is not None else "N/A"
    )
    progress_table = Table(title="Test Case Progress", expand=True)
    progress_table.add_column("Total", justify="right")
    progress_table.add_column("Executed", justify="right")
    progress_table.add_column("Passed", justify="right", style="green")
    progress_table.add_column("Failed", justify="right", style="red")
    progress_table.add_column("Blocked", justify="right", style="yellow")
    progress_table.add_column("Pending", justify="right")
    progress_table.add_column("Pass Rate", justify="right", style="bold")
    progress_table.add_row(
        str(summary.total),
        str(summary.executed_count),
        str(summary.by_status.get(TestStatus.PASSED.value, 0)),
        str(summary.by_status.get(TestStatus.FAILED.value, 0)),
        str(summary.by_status.get(TestStatus.BLOCKED.value, 0)),
        str(summary.by_status.get(TestStatus.PENDING.value, 0)),
        pass_rate,
    )
    console.print(progress_table)

    # Attention items
    if data.attention_items:
        attn_table = Table(title="Pending / Failed / Blocked Attention Items", expand=True)
        attn_table.add_column("ID", style="cyan", no_wrap=True)
        attn_table.add_column("Priority")
        attn_table.add_column("Status")
        attn_table.add_column("Module")
        attn_table.add_column("Title")
        for item in data.attention_items:
            attn_table.add_row(
                item.id,
                item.priority.value,
                Text(item.status.value.upper(), style=_status_style(item.status.value)),
                item.module,
                item.title,
            )
        console.print(attn_table)
    else:
        console.print(Panel("No pending, failed, or blocked test cases.", title="Attention Items"))

    # Operational status table
    ops_table = Table(title="Integrity, Backup & Checkpoint Status", expand=True)
    ops_table.add_column("Area", style="bold")
    ops_table.add_column("Status")
    ops_table.add_column("Details")

    if data.latest_manifest:
        ops_table.add_row(
            "Integrity Manifest",
            Text("RECORDED", style="bold green"),
            f"{data.latest_manifest['name']} ({data.latest_manifest['file_count']} files)",
        )
    else:
        ops_table.add_row(
            "Integrity Manifest", Text("NOT RUN", style="dim"), "No manifest recorded."
        )

    if data.latest_backup:
        ops_table.add_row(
            "Backup Verification",
            Text(data.latest_backup.status.upper(), style=_status_style(data.latest_backup.status)),
            f"Matched: {data.latest_backup.matched_count}, "
            f"Missing: {len(data.latest_backup.missing_files)}, "
            f"Mismatched: {len(data.latest_backup.mismatched_files)}",
        )
    else:
        ops_table.add_row(
            "Backup Verification", Text("NOT RUN", style="dim"), "No verification recorded."
        )

    if data.latest_checkpoint:
        ops_table.add_row(
            "Checkpoint",
            Text("RECORDED", style="bold green"),
            f"{data.latest_checkpoint.label} ({data.latest_checkpoint.file_count} files)",
        )
    else:
        ops_table.add_row("Checkpoint", Text("NOT RUN", style="dim"), "No checkpoint recorded.")

    console.print(ops_table)

    # Release Readiness panel
    if data.latest_release:
        rel = data.latest_release
        rel_text = Text()
        rel_text.append(rel.status.replace("_", " ").upper(), style=_status_style(rel.status))
        rel_text.append(
            f"  (version {rel.version} | blockers: {rel.blockers_count} "
            f"| warnings: {rel.warnings_count})\n"
        )
        rel_text.append(f"Evaluated: {rel.evaluated_at}", style="dim")
        console.print(Panel(rel_text, title="Release Readiness", border_style="blue"))
    else:
        console.print(
            Panel(
                "No release readiness evaluation recorded yet. Run 'nxgen-qa release check'.",
                title="Release Readiness",
            )
        )
