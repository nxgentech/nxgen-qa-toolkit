"""``nxgen-qa checkpoint`` commands."""

from pathlib import Path

import typer
from rich.table import Table

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import ExitCode, NxGenQAError

checkpoint_app = typer.Typer(help="Create, list, show, verify, and diff development checkpoints.")


@checkpoint_app.command("create")
def create_checkpoint(
    ctx: typer.Context,
    label: str = typer.Argument(..., help="Unique checkpoint label."),
    root: Path = typer.Option(Path("."), "--root", "-r"),
    description: str = typer.Option("", "--description", "-d"),
    include_db: bool = typer.Option(False, "--include-db", help="Copy SQLite DB into checkpoint."),
) -> None:
    """Create a named immutable development checkpoint."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        chk = pc.checkpoint_manager.create_checkpoint(
            label,
            root,
            description=description,
            exclude_patterns=pc.config.integrity.exclude,
            chunk_size=pc.config.integrity.chunk_size_bytes,
            follow_symlinks=pc.config.integrity.follow_symlinks,
            include_db_copy=include_db,
        )
        if state.json_mode:
            emit_json(chk.model_dump(mode="json"))
        else:
            state.console.print(
                f"[bold green]Checkpoint created:[/bold green] {chk.label} ({chk.id}, "
                f"{chk.file_count} files)"
            )
    except NxGenQAError as exc:
        handle_error(state, exc)


@checkpoint_app.command("list")
def list_checkpoints(ctx: typer.Context) -> None:
    """List saved checkpoints."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        items = pc.checkpoint_manager.list_checkpoints()
        if state.json_mode:
            emit_json([c.model_dump(mode="json") for c in items])
            return
        table = Table(title=f"Checkpoints ({len(items)})")
        table.add_column("ID", style="cyan")
        table.add_column("Label")
        table.add_column("Files", justify="right")
        table.add_column("Git Commit")
        table.add_column("Created At")
        for chk in items:
            table.add_row(
                chk.id, chk.label, str(chk.file_count), chk.git_commit or "N/A", chk.created_at
            )
        state.console.print(table)
    except NxGenQAError as exc:
        handle_error(state, exc)


@checkpoint_app.command("show")
def show_checkpoint(ctx: typer.Context, identifier: str = typer.Argument(...)) -> None:
    """Show metadata for a checkpoint."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        chk = pc.checkpoint_manager.get_checkpoint(identifier)
        if state.json_mode:
            emit_json(chk.model_dump(mode="json"))
        else:
            state.console.print(f"[bold cyan]{chk.label}[/bold cyan] ({chk.id})")
            state.console.print(f"Files: {chk.file_count} | Bytes: {chk.total_bytes}")
            state.console.print(f"Manifest: {chk.manifest_path}")
            state.console.print(f"Git commit: {chk.git_commit or 'N/A'}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@checkpoint_app.command("verify")
def verify_checkpoint(
    ctx: typer.Context,
    identifier: str = typer.Argument(...),
    root: Path | None = typer.Option(None, "--root", "-r"),
    ignore_extra: bool = typer.Option(False, "--ignore-extra"),
) -> None:
    """Verify current files against a saved checkpoint."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        res = pc.checkpoint_manager.verify_checkpoint(
            identifier,
            root_path=root,
            check_extra=not ignore_extra,
            chunk_size=pc.config.integrity.chunk_size_bytes,
        )
        if state.json_mode:
            emit_json(res.model_dump(mode="json"))
        else:
            status = res.integrity_result.status
            diff = res.integrity_result.diff
            style = "green" if status == "passed" else "red"
            state.console.print(
                f"[{style} bold]{status.upper()}[/{style} bold] — {res.label}: "
                f"matched={len(diff.matched)} missing={len(diff.missing)} "
                f"modified={len(diff.modified)} extra={len(diff.extra)}"
            )
        if res.integrity_result.status != "passed":
            raise typer.Exit(code=int(ExitCode.VERIFICATION_FAILED))
    except NxGenQAError as exc:
        handle_error(state, exc)


@checkpoint_app.command("diff")
def diff_checkpoints(
    ctx: typer.Context,
    from_id: str = typer.Argument(...),
    to_id: str = typer.Argument(...),
) -> None:
    """Compare two checkpoints by ID or label."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        diff = pc.checkpoint_manager.diff_checkpoints(from_id, to_id)
        if state.json_mode:
            emit_json(diff.model_dump(mode="json"))
        else:
            state.console.print(
                f"matched={len(diff.matched)} missing={len(diff.missing)} "
                f"modified={len(diff.modified)} extra={len(diff.extra)}"
            )
    except NxGenQAError as exc:
        handle_error(state, exc)
