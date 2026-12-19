"""``nxgen-qa config`` commands."""

import typer

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import NxGenQAError
from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.services.config_manager import serialize_config_to_toml

config_app = typer.Typer(help="Inspect, validate, initialize, and update configuration.")


@config_app.command("show")
def show_config(ctx: typer.Context) -> None:
    """Display the resolved configuration."""
    state: CLIState = ctx.obj
    try:
        cfg_mgr = state.build_config_manager()
        config = cfg_mgr.load()
        if state.json_mode:
            emit_json(config.model_dump(mode="json"))
        else:
            state.console.print(serialize_config_to_toml(config))
    except NxGenQAError as exc:
        handle_error(state, exc)


@config_app.command("validate")
def validate_config(ctx: typer.Context) -> None:
    """Validate ``nxgen-qa.toml`` syntax and schema."""
    state: CLIState = ctx.obj
    try:
        cfg_mgr = state.build_config_manager()
        config = cfg_mgr.load()
        payload = {
            "valid": True,
            "config_path": str(cfg_mgr.config_path),
            "exists": cfg_mgr.config_path.is_file(),
            "project_name": config.project.name,
        }
        if state.json_mode:
            emit_json(payload)
        else:
            state.console.print(
                f"[bold green]Configuration is valid[/bold green] ({cfg_mgr.config_path})."
            )
    except NxGenQAError as exc:
        handle_error(state, exc)


@config_app.command("init")
def init_config(
    ctx: typer.Context,
    overwrite: bool = typer.Option(False, "--overwrite", help="Overwrite existing config."),
) -> None:
    """Write a default ``nxgen-qa.toml`` file."""
    state: CLIState = ctx.obj
    try:
        cfg_mgr = state.build_config_manager()
        path = cfg_mgr.write(ToolkitConfig(), overwrite=overwrite)
        if state.json_mode:
            emit_json({"config_path": str(path)})
        else:
            state.console.print(f"[bold green]Wrote default config:[/bold green] {path}")
    except NxGenQAError as exc:
        handle_error(state, exc)


@config_app.command("set")
def set_config_value(
    ctx: typer.Context,
    key: str = typer.Argument(..., help="Dotted key in section.key format."),
    value: str = typer.Argument(..., help="New value."),
) -> None:
    """Update a single configuration key in ``nxgen-qa.toml``."""
    state: CLIState = ctx.obj
    try:
        cfg_mgr = state.build_config_manager()
        updated = cfg_mgr.set_value(key, value)
        if state.json_mode:
            emit_json(updated.model_dump(mode="json"))
        else:
            state.console.print(f"[bold green]Updated[/bold green] {key} = {value}")
    except NxGenQAError as exc:
        handle_error(state, exc)
