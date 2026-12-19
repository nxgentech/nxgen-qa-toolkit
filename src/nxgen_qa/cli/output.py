"""Consistent JSON and Rich output/error helpers for CLI commands."""

import json
import sys
from typing import Any, NoReturn

import typer

from nxgen_qa.cli.context import CLIState
from nxgen_qa.core.errors import NxGenQAError


def emit_json(data: Any) -> None:
    """Write formatted JSON directly to stdout without Rich wrapping."""
    sys.stdout.write(json.dumps(data, indent=2, default=str) + "\n")


def handle_error(state: CLIState, exc: NxGenQAError) -> NoReturn:
    """Render a toolkit error (JSON or Rich) and exit with its standardized code."""
    if state.json_mode:
        emit_json({"error": exc.to_dict()})
    else:
        state.err_console.print(f"[bold red]Error [{exc.error_code}]:[/bold red] {exc.message}")
        if exc.hint:
            state.err_console.print(f"[dim]Hint:[/dim] {exc.hint}")
    raise typer.Exit(code=int(exc.exit_code))
