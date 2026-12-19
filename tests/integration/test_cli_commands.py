"""CLI contract tests covering exit codes, uninitialized workspace, and errors."""

import json
from pathlib import Path

from typer.testing import CliRunner

from nxgen_qa.cli.app import app
from nxgen_qa.core.errors import ExitCode

runner = CliRunner()


def test_version_command_text_and_json() -> None:
    r = runner.invoke(app, ["version"])
    assert r.exit_code == 0
    assert "NxGen QA Toolkit v1.0.0" in r.output

    rj = runner.invoke(app, ["--json", "version"])
    assert rj.exit_code == 0
    payload = json.loads(rj.output)
    assert payload["version"] == "1.0.0"


def test_uninitialized_workspace_exit_code_5(tmp_path: Path) -> None:
    r = runner.invoke(app, ["--project-dir", str(tmp_path), "--json", "test", "list"])
    assert r.exit_code == int(ExitCode.NOT_FOUND)
    payload = json.loads(r.output)
    assert payload["error"]["error_code"] == "WORKSPACE_NOT_INITIALIZED"


def test_config_conflict_and_release_blocked_exit_codes(tmp_path: Path) -> None:
    pdir = str(tmp_path)
    assert runner.invoke(app, ["--project-dir", pdir, "config", "init"]).exit_code == 0

    r_conflict = runner.invoke(app, ["--project-dir", pdir, "--json", "config", "init"])
    assert r_conflict.exit_code == int(ExitCode.CONFLICT)

    assert runner.invoke(app, ["--project-dir", pdir, "init"]).exit_code == 0
    # Release check blocked because 0 test cases and missing required docs
    r_blocked = runner.invoke(app, ["--project-dir", pdir, "--json", "release", "check"])
    assert r_blocked.exit_code == int(ExitCode.RELEASE_BLOCKED)
    assert json.loads(r_blocked.output)["status"] == "blocked"
