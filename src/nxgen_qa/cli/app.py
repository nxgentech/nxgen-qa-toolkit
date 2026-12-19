"""Root Typer CLI application for NxGen QA Toolkit."""

import platform
from pathlib import Path

import typer

from nxgen_qa import __version__
from nxgen_qa.cli.commands import (
    backup_cmd,
    checkpoint_cmd,
    config_cmd,
    dashboard_cmd,
    init_cmd,
    integrity_cmd,
    release_cmd,
    report_cmd,
    test_cmd,
)
from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json

app = typer.Typer(
    name="nxgen-qa",
    help=(
        "NxGen QA Toolkit — cross-platform software QA, SHA-256 integrity, "
        "backup verification, checkpoint, and release readiness CLI."
    ),
    no_args_is_help=True,
)


@app.callback()
def main_callback(
    ctx: typer.Context,
    project_dir: Path | None = typer.Option(
        None, "--project-dir", help="Project workspace root directory."
    ),
    config: Path | None = typer.Option(None, "--config", help="Override nxgen-qa.toml path."),
    log_level: str | None = typer.Option(None, "--log-level", help="Logging level override."),
    json_mode: bool = typer.Option(False, "--json", help="Emit structured JSON output."),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Suppress console log messages."),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable DEBUG logging."),
) -> None:
    """Configure shared CLI runtime options."""
    ctx.obj = CLIState(
        project_dir=project_dir,
        config_path=config,
        log_level=log_level,
        json_mode=json_mode,
        quiet=quiet,
        verbose=verbose,
    )


@app.command("version")
def show_version(ctx: typer.Context) -> None:
    """Display toolkit version and runtime diagnostics."""
    state: CLIState = ctx.obj
    payload = {
        "toolkit": "nxgen-qa-toolkit",
        "version": __version__,
        "python": platform.python_version(),
        "platform": platform.platform(),
    }
    if state.json_mode:
        emit_json(payload)
    else:
        state.console.print(
            f"NxGen QA Toolkit v{__version__} (Python {payload['python']}, {payload['platform']})"
        )


init_cmd.register(app)
dashboard_cmd.register(app)
app.add_typer(config_cmd.config_app, name="config")
app.add_typer(test_cmd.test_app, name="test")
app.add_typer(report_cmd.report_app, name="report")
app.add_typer(integrity_cmd.integrity_app, name="integrity")
app.add_typer(backup_cmd.backup_app, name="backup")
app.add_typer(checkpoint_cmd.checkpoint_app, name="checkpoint")
app.add_typer(release_cmd.release_app, name="release")


def main() -> None:
    """Console script entry point.

    Disables Click's Windows ``argv`` wildcard expansion so glob patterns passed
    to options like ``--exclude ".venv/**"`` reach Typer/fnmatch literally.
    """
    command = typer.main.get_command(app)
    command.main(prog_name="nxgen-qa", windows_expand_args=False)
