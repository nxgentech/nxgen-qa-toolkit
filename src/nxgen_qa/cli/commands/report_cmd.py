"""``nxgen-qa report`` commands."""

from pathlib import Path

import typer

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import NxGenQAError
from nxgen_qa.models.report import ReportFormat

report_app = typer.Typer(help="Generate CSV, JSON, and HTML QA reports.")


@report_app.command("generate")
def generate_report(
    ctx: typer.Context,
    fmt: list[ReportFormat] = typer.Option(
        [ReportFormat.ALL], "--format", "-f", help="Report format(s): csv, json, html, all."
    ),
    output: Path = typer.Option(Path("reports"), "--output", "-o", help="Output directory."),
    base_name: str = typer.Option("qa-report", "--name", help="Base filename without extension."),
    include_history: bool = typer.Option(False, "--include-history"),
    overwrite: bool = typer.Option(False, "--overwrite"),
) -> None:
    """Generate QA reports from live SQLite state."""
    state: CLIState = ctx.obj
    try:
        pc = state.load_context()
        reports = pc.report_generator.generate(
            fmt,
            output,
            base_name=base_name,
            include_history=include_history,
            overwrite=overwrite,
        )
        if state.json_mode:
            emit_json([r.model_dump(mode="json") for r in reports])
        else:
            for rep in reports:
                state.console.print(
                    f"[bold green]Generated[/bold green] {rep.format.upper()}: "
                    f"{rep.output_path} ({rep.size_bytes} bytes)"
                )
    except NxGenQAError as exc:
        handle_error(state, exc)
