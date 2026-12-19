"""``nxgen-qa test`` commands for managing QA test cases."""

from pathlib import Path
from typing import Literal

import typer
from rich.table import Table

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import NxGenQAError
from nxgen_qa.models.test_case import TestCaseCreate, TestCaseUpdate, TestPriority, TestStatus

test_app = typer.Typer(help="Create, import, update, and track QA test cases.")


@test_app.command("add")
def add_test_case(
    ctx: typer.Context,
    title: str = typer.Option(..., "--title", "-t", help="Test case title."),
    case_id: str | None = typer.Option(None, "--id", help="Optional explicit ID."),
    module: str = typer.Option("general", "--module", "-m", help="Module/feature name."),
    priority: TestPriority = typer.Option(TestPriority.MEDIUM, "--priority", "-p"),
    status: TestStatus = typer.Option(TestStatus.PENDING, "--status", "-s"),
    description: str = typer.Option("", "--description", "-d"),
    expected: str = typer.Option("", "--expected"),
    tags: str = typer.Option("", "--tags", help="Comma-separated tags."),
    assignee: str = typer.Option("", "--assignee"),
) -> None:
    """Create a new QA test case."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        tag_list = [t.strip() for t in tags.split(",") if t.strip()]
        created = pc.test_manager.create_case(
            TestCaseCreate(
                id=case_id,
                title=title,
                description=description,
                module=module,
                priority=priority,
                status=status,
                expected_result=expected,
                tags=tag_list,
                assignee=assignee,
            )
        )
        if state.json_mode:
            emit_json(created.model_dump(mode="json"))
        else:
            state.console.print(f"[bold green]Created[/bold green] {created.id}: {created.title}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("list")
def list_test_cases(
    ctx: typer.Context,
    status: TestStatus | None = typer.Option(None, "--status", "-s"),
    priority: TestPriority | None = typer.Option(None, "--priority", "-p"),
    module: str | None = typer.Option(None, "--module", "-m"),
    tag: str | None = typer.Option(None, "--tag"),
    search: str | None = typer.Option(None, "--search"),
) -> None:
    """List test cases matching optional filters."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        cases = pc.test_manager.list_cases(
            status=status, priority=priority, module=module, tag=tag, search=search
        )
        if state.json_mode:
            emit_json([c.model_dump(mode="json") for c in cases])
            return
        table = Table(title=f"Test Cases ({len(cases)})")
        table.add_column("ID", style="cyan")
        table.add_column("Module")
        table.add_column("Priority")
        table.add_column("Status")
        table.add_column("Title")
        for case in cases:
            table.add_row(case.id, case.module, case.priority.value, case.status.value, case.title)
        state.console.print(table)
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("show")
def show_test_case(ctx: typer.Context, case_id: str = typer.Argument(...)) -> None:
    """Show full details and history of a test case."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        case = pc.test_manager.get_case(case_id)
        history = pc.test_manager.get_history(case_id)
        if state.json_mode:
            emit_json(
                {
                    "test_case": case.model_dump(mode="json"),
                    "history": [h.model_dump(mode="json") for h in history],
                }
            )
            return
        state.console.print(f"[bold cyan]{case.id}[/bold cyan] — {case.title}")
        state.console.print(
            f"Module: {case.module} | Priority: {case.priority.value} | Status: {case.status.value}"
        )
        if case.description:
            state.console.print(f"Description: {case.description}")
        if case.expected_result:
            state.console.print(f"Expected: {case.expected_result}")
        if case.actual_result:
            state.console.print(f"Actual: {case.actual_result}")
        if history:
            state.console.print(f"History entries: {len(history)}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("update")
def update_test_case(
    ctx: typer.Context,
    case_id: str = typer.Argument(...),
    title: str | None = typer.Option(None, "--title", "-t"),
    module: str | None = typer.Option(None, "--module", "-m"),
    priority: TestPriority | None = typer.Option(None, "--priority", "-p"),
    description: str | None = typer.Option(None, "--description", "-d"),
    expected: str | None = typer.Option(None, "--expected"),
    actual: str | None = typer.Option(None, "--actual"),
    assignee: str | None = typer.Option(None, "--assignee"),
    defect_ref: str | None = typer.Option(None, "--defect-ref"),
) -> None:
    """Update fields on an existing test case."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        updated = pc.test_manager.update_case(
            case_id,
            TestCaseUpdate(
                title=title,
                module=module,
                priority=priority,
                description=description,
                expected_result=expected,
                actual_result=actual,
                assignee=assignee,
                defect_ref=defect_ref,
            ),
        )
        if state.json_mode:
            emit_json(updated.model_dump(mode="json"))
        else:
            state.console.print(f"[bold green]Updated[/bold green] {updated.id}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("status")
def set_test_status(
    ctx: typer.Context,
    case_id: str = typer.Argument(...),
    new_status: TestStatus = typer.Argument(...),
    actual: str | None = typer.Option(None, "--actual"),
    notes: str = typer.Option("", "--notes"),
    defect_ref: str | None = typer.Option(None, "--defect-ref"),
) -> None:
    """Transition a test case status and record history."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        updated = pc.test_manager.set_status(
            case_id, new_status, actual_result=actual, notes=notes, defect_ref=defect_ref
        )
        if state.json_mode:
            emit_json(updated.model_dump(mode="json"))
        else:
            state.console.print(
                f"[bold green]Updated[/bold green] {updated.id} -> {updated.status.value}"
            )
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("import")
def import_test_cases(
    ctx: typer.Context,
    file_path: Path = typer.Argument(..., help="CSV or JSON file to import."),
    fmt: str | None = typer.Option(None, "--format", "-f"),
    on_duplicate: Literal["skip", "update", "error"] = typer.Option("skip", "--on-duplicate"),
) -> None:
    """Import test cases from CSV or JSON."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        res = pc.test_manager.import_cases(file_path, fmt=fmt, on_duplicate=on_duplicate)
        if state.json_mode:
            emit_json(res.model_dump(mode="json"))
        else:
            state.console.print(
                f"[bold green]Imported[/bold green] created={res.created} "
                f"updated={res.updated} skipped={res.skipped} errors={len(res.errors)}"
            )
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("export")
def export_test_cases(
    ctx: typer.Context,
    output_path: Path = typer.Argument(..., help="Target CSV or JSON file."),
    fmt: str | None = typer.Option(None, "--format", "-f"),
    overwrite: bool = typer.Option(False, "--overwrite"),
) -> None:
    """Export all test cases to CSV or JSON."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        saved = pc.test_manager.export_cases(output_path, fmt=fmt, overwrite=overwrite)
        if state.json_mode:
            emit_json({"output_path": str(saved)})
        else:
            state.console.print(f"[bold green]Exported[/bold green] to {saved}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("delete")
def delete_test_case(
    ctx: typer.Context,
    case_id: str = typer.Argument(...),
    yes: bool = typer.Option(False, "--yes", "-y", help="Confirm permanent deletion."),
) -> None:
    """Delete a test case (requires ``--yes``)."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        pc.test_manager.delete_case(case_id, confirm=yes)
        if state.json_mode:
            emit_json({"deleted": case_id})
        else:
            state.console.print(f"[bold green]Deleted[/bold green] {case_id}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@test_app.command("summary")
def test_summary(ctx: typer.Context) -> None:
    """Show aggregated test case summary statistics."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        summary = pc.test_manager.get_summary()
        if state.json_mode:
            emit_json(summary.model_dump(mode="json"))
        else:
            rate = (
                f"{summary.pass_rate_percent:.2f}%"
                if summary.pass_rate_percent is not None
                else "N/A"
            )
            state.console.print(
                f"Total: {summary.total} | Executed: {summary.executed_count} | Pass rate: {rate}"
            )
            state.console.print(f"By status: {summary.by_status}")
    except NxGenQAError as exc:
        handle_error(state, exc)
