"""``nxgen-qa release`` commands."""

import typer
from rich.table import Table

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import ExitCode, NxGenQAError

release_app = typer.Typer(help="Evaluate release acceptance criteria and blockers.")


@release_app.command("check")
def check_release(
    ctx: typer.Context,
    version: str | None = typer.Option(None, "--version", "-v", help="Target release version."),
    strict: bool = typer.Option(False, "--strict", help="Treat warnings as blockers."),
    no_persist: bool = typer.Option(False, "--no-persist", help="Do not save evaluation."),
) -> None:
    """Evaluate release readiness criteria against live project data."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        evaluation = pc.release_manager.evaluate(version=version, persist=not no_persist)
        if state.json_mode:
            emit_json(evaluation.model_dump(mode="json"))
        else:
            table = Table(title=f"Release Readiness — v{evaluation.version}")
            table.add_column("Criterion", style="cyan")
            table.add_column("Status")
            table.add_column("Blocking")
            table.add_column("Message")
            for crit in evaluation.criteria:
                table.add_row(
                    crit.name,
                    crit.status.value.upper(),
                    "yes" if crit.blocking else "no",
                    crit.message,
                )
            state.console.print(table)
            style = "green" if evaluation.status == "ready" else "yellow"
            if evaluation.status == "blocked":
                style = "red"
            state.console.print(
                f"[{style} bold]{evaluation.status.replace('_', ' ').upper()}[/{style} bold] "
                f"(blockers={evaluation.blockers_count}, warnings={evaluation.warnings_count})"
            )

        if evaluation.status == "blocked" or (strict and evaluation.warnings_count > 0):
            raise typer.Exit(code=int(ExitCode.RELEASE_BLOCKED))
    except NxGenQAError as exc:
        handle_error(state, exc)


@release_app.command("criteria")
def show_criteria(ctx: typer.Context) -> None:
    """Display active release readiness criteria thresholds."""
    state: CLIState = ctx.obj
    try:
        cfg = state.build_config_manager().load()
        if state.json_mode:
            emit_json(cfg.release.model_dump(mode="json"))
        else:
            for key, value in cfg.release.model_dump(mode="json").items():
                state.console.print(f"{key}: {value}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@release_app.command("history")
def release_history(
    ctx: typer.Context,
    limit: int = typer.Option(20, "--limit", "-n"),
) -> None:
    """Show persisted release readiness evaluation history."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        history = pc.release_manager.list_history(limit=limit)
        if state.json_mode:
            emit_json([h.model_dump(mode="json") for h in history])
            return
        table = Table(title=f"Release Evaluations ({len(history)})")
        table.add_column("ID", style="cyan")
        table.add_column("Version")
        table.add_column("Status")
        table.add_column("Blockers", justify="right")
        table.add_column("Warnings", justify="right")
        table.add_column("Evaluated At")
        for item in history:
            table.add_row(
                item.id,
                item.version,
                item.status.upper(),
                str(item.blockers_count),
                str(item.warnings_count),
                item.evaluated_at,
            )
        state.console.print(table)
    except NxGenQAError as exc:
        handle_error(state, exc)
