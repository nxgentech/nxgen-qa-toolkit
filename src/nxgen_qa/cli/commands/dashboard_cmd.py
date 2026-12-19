"""``nxgen-qa dashboard`` command."""

import typer

from nxgen_qa.cli.context import CLIState
from nxgen_qa.cli.output import emit_json, handle_error
from nxgen_qa.core.errors import NxGenQAError
from nxgen_qa.core.time_utils import utc_now_iso
from nxgen_qa.dashboard.renderer import DashboardData, render_dashboard
from nxgen_qa.models.test_case import TestStatus


def register(app: typer.Typer) -> None:
    @app.command("dashboard")
    def show_dashboard(
        ctx: typer.Context,
        limit: int = typer.Option(10, "--limit", "-n", help="Max attention items shown."),
    ) -> None:
        """Display QA progress, pending tasks, and release readiness."""
        state: CLIState = ctx.obj
        try:
            pc = state.load_context()
            all_cases = pc.test_manager.list_cases()
            attention_statuses = {TestStatus.FAILED, TestStatus.BLOCKED, TestStatus.PENDING}
            attention = [c for c in all_cases if c.status in attention_statuses][:limit]
            data = DashboardData(
                project_name=pc.config.project.name,
                project_version=pc.config.project.version,
                project_dir=str(pc.project_dir),
                generated_at=utc_now_iso(),
                test_summary=pc.test_manager.get_summary(),
                attention_items=attention,
                latest_manifest=pc.manifest_repo.get_latest(),
                latest_backup=pc.backup_repo.get_latest(),
                latest_checkpoint=pc.checkpoint_repo.get_latest(),
                latest_release=pc.release_repo.get_latest(),
            )
            if state.json_mode:
                emit_json(data.model_dump(mode="json"))
            else:
                render_dashboard(data, state.console)
        except NxGenQAError as exc:
            handle_error(state, exc)
