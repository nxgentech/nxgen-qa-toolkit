"""``nxgen-qa backup`` commands."""

from pathlib import Path

import typer
from rich.table import Table

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import ExitCode, NxGenQAError
from nxgen_qa.models.backup import BackupVerificationRequest

backup_app = typer.Typer(help="Validate backup completeness and SHA-256 integrity.")


@backup_app.command("verify")
def verify_backup(
    ctx: typer.Context,
    source: Path = typer.Option(..., "--source", "-s", help="Source directory."),
    backup: Path = typer.Option(..., "--backup", "-b", help="Backup directory to verify."),
    allow_extra: bool = typer.Option(False, "--allow-extra", help="Do not fail on extra files."),
    size_only: bool = typer.Option(False, "--size-only", help="Compare file sizes only."),
) -> None:
    """Verify a backup directory against a source directory (read-only)."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context(require_initialized=False)
        persist = pc.db_path.is_file()
        req = BackupVerificationRequest(
            source_path=str(source),
            backup_path=str(backup),
            exclude_patterns=pc.config.integrity.exclude,
            verify_hashes=not size_only,
            allow_extra=allow_extra,
            follow_symlinks=pc.config.integrity.follow_symlinks,
        )
        res = pc.backup_verifier.verify_backup(
            req,
            chunk_size=pc.config.integrity.chunk_size_bytes,
            persist=persist,
        )
        if state.json_mode:
            emit_json(res.model_dump(mode="json"))
        else:
            style = "green" if res.status == "passed" else "red"
            state.console.print(
                f"[{style} bold]{res.status.upper()}[/{style} bold] — "
                f"matched={res.matched_count} missing={len(res.missing_files)} "
                f"mismatched={len(res.mismatched_files)} extra={len(res.extra_files)}"
            )
        if res.status != "passed":
            raise typer.Exit(code=int(ExitCode.VERIFICATION_FAILED))
    except NxGenQAError as exc:
        handle_error(state, exc)


@backup_app.command("history")
def backup_history(
    ctx: typer.Context,
    limit: int = typer.Option(20, "--limit", "-n"),
) -> None:
    """List persisted backup verification history."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        history = pc.backup_verifier.list_history(limit=limit)
        if state.json_mode:
            emit_json([h.model_dump(mode="json") for h in history])
            return
        table = Table(title=f"Backup Verifications ({len(history)})")
        table.add_column("ID", style="cyan")
        table.add_column("Status")
        table.add_column("Matched", justify="right")
        table.add_column("Missing", justify="right")
        table.add_column("Mismatched", justify="right")
        table.add_column("Verified At")
        for item in history:
            table.add_row(
                item.id,
                item.status.upper(),
                str(item.matched_count),
                str(len(item.missing_files)),
                str(len(item.mismatched_files)),
                item.verified_at,
            )
        state.console.print(table)
    except NxGenQAError as exc:
        handle_error(state, exc)
