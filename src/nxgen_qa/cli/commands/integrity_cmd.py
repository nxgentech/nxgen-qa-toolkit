"""``nxgen-qa integrity`` commands."""

from pathlib import Path

import typer

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import ExitCode, NxGenQAError

integrity_app = typer.Typer(help="Generate, verify, and diff SHA-256 file manifests.")


@integrity_app.command("create")
def create_manifest(
    ctx: typer.Context,
    root: Path = typer.Argument(Path("."), help="Directory to scan."),
    output: Path = typer.Option(
        Path("manifest.sha256.json"), "--output", "-o", help="Output manifest JSON path."
    ),
    name: str | None = typer.Option(None, "--name", help="Optional manifest label."),
    exclude: list[str] | None = typer.Option(None, "--exclude", "-e", help="Glob exclusion."),
    overwrite: bool = typer.Option(False, "--overwrite"),
) -> None:
    """Generate a deterministic SHA-256 manifest for a directory tree."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context(require_initialized=False)
        persist = pc.db_path.is_file()
        patterns = exclude if exclude else pc.config.integrity.exclude
        manifest = pc.integrity_manager.create_manifest(
            root,
            output,
            name=name,
            exclude_patterns=patterns,
            chunk_size=pc.config.integrity.chunk_size_bytes,
            follow_symlinks=pc.config.integrity.follow_symlinks,
            overwrite=overwrite,
            persist_metadata=persist,
        )
        if state.json_mode:
            emit_json(manifest.model_dump(mode="json"))
        else:
            state.console.print(
                f"[bold green]Manifest created[/bold green] {output} "
                f"({manifest.file_count} files, {manifest.total_bytes} bytes)"
            )
    except NxGenQAError as exc:
        handle_error(state, exc)


@integrity_app.command("verify")
def verify_manifest(
    ctx: typer.Context,
    manifest_path: Path = typer.Argument(..., help="Manifest JSON file to verify against."),
    root: Path | None = typer.Option(None, "--root", "-r", help="Override root directory."),
    ignore_extra: bool = typer.Option(False, "--ignore-extra"),
) -> None:
    """Verify directory contents against a SHA-256 manifest."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context(require_initialized=False)
        res = pc.integrity_manager.verify_manifest(
            manifest_path,
            root_path=root,
            check_extra=not ignore_extra,
            chunk_size=pc.config.integrity.chunk_size_bytes,
            follow_symlinks=pc.config.integrity.follow_symlinks,
        )
        if state.json_mode:
            emit_json(res.model_dump(mode="json"))
        else:
            style = "green" if res.status == "passed" else "red"
            state.console.print(
                f"[{style} bold]{res.status.upper()}[/{style} bold] — "
                f"matched={len(res.diff.matched)} missing={len(res.diff.missing)} "
                f"modified={len(res.diff.modified)} extra={len(res.diff.extra)}"
            )
        if res.status != "passed":
            raise typer.Exit(code=int(ExitCode.VERIFICATION_FAILED))
    except NxGenQAError as exc:
        handle_error(state, exc)


@integrity_app.command("diff")
def diff_manifests(
    ctx: typer.Context,
    base: Path = typer.Argument(..., help="Base manifest JSON."),
    target: Path = typer.Argument(..., help="Target manifest JSON."),
) -> None:
    """Compare two SHA-256 manifests."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context(require_initialized=False)
        diff = pc.integrity_manager.diff_manifests(base, target)
        if state.json_mode:
            emit_json(diff.model_dump(mode="json"))
        else:
            state.console.print(
                f"matched={len(diff.matched)} missing={len(diff.missing)} "
                f"modified={len(diff.modified)} extra={len(diff.extra)}"
            )
    except NxGenQAError as exc:
        handle_error(state, exc)
