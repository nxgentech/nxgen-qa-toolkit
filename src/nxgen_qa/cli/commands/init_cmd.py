"""``nxgen-qa init`` command."""

import typer

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import ConflictError, NxGenQAError
from nxgen_qa.models.config import ProjectSettings, ToolkitConfig
from nxgen_qa.storage.database import Database


def register(app: typer.Typer) -> None:
    @app.command("init")
    def init_workspace(
        ctx: typer.Context,
        name: str | None = typer.Option(None, "--name", help="Project name."),
        version: str = typer.Option("0.1.0", "--version", help="Project version."),
        overwrite: bool = typer.Option(
            False, "--overwrite", help="Overwrite existing nxgen-qa.toml."
        ),
    ) -> None:
        """Initialize a local ``.nxgen-qa`` workspace, config file, and SQLite DB."""
        state: CLIState = ctx.obj
        try:
            cfg_mgr = state.build_config_manager()
            project_name = name or cfg_mgr.project_dir.name
            config = ToolkitConfig(project=ProjectSettings(name=project_name, version=version))
            if cfg_mgr.config_path.exists() and not overwrite:
                # Non-destructive: keep existing config, still ensure DB/dirs exist.
                config = cfg_mgr.load()
                config_created = False
            else:
                cfg_mgr.write(config, overwrite=overwrite)
                config_created = True

            data_dir = cfg_mgr.resolve_data_dir(config)
            (data_dir / "logs").mkdir(parents=True, exist_ok=True)
            (data_dir / "checkpoints").mkdir(parents=True, exist_ok=True)
            db_path = cfg_mgr.resolve_db_path(config)
            applied = Database(db_path).initialize()

            payload = {
                "project_dir": str(cfg_mgr.project_dir),
                "config_path": str(cfg_mgr.config_path),
                "config_created": config_created,
                "data_dir": str(data_dir),
                "db_path": str(db_path),
                "migrations_applied": applied,
            }
            if state.json_mode:
                emit_json(payload)
            else:
                state.console.print(f"[bold green]Initialized[/bold green] {cfg_mgr.project_dir}")
                state.console.print(f"  Config: {cfg_mgr.config_path} (created={config_created})")
                state.console.print(f"  Database: {db_path}")
        except (ConflictError, NxGenQAError) as exc:
            handle_error(state, exc)
