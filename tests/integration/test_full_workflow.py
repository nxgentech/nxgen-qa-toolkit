"""End-to-end integration test covering all 10 toolkit modules together."""

import json
import shutil
from pathlib import Path

from typer.testing import CliRunner

from nxgen_qa.cli.app import app

runner = CliRunner()


def test_full_cli_workflow_end_to_end(temp_workspace: Path, tmp_path: Path) -> None:
    pdir = str(temp_workspace)
    backup_dir = tmp_path / "backup_e2e"
    shutil.copytree(temp_workspace / "src_app", backup_dir)

    # 1. init
    r = runner.invoke(
        app, ["--project-dir", pdir, "--json", "init", "--name", "E2E App", "--version", "1.0.0"]
    )
    assert r.exit_code == 0, r.output
    assert json.loads(r.output)["config_created"] is True

    # 2. config show & validate
    r = runner.invoke(app, ["--project-dir", pdir, "--json", "config", "validate"])
    assert r.exit_code == 0
    assert json.loads(r.output)["valid"] is True

    # 3. test add, list, status, show, summary
    r = runner.invoke(
        app,
        [
            "--project-dir",
            pdir,
            "--json",
            "test",
            "add",
            "--title",
            "Verify startup",
            "--module",
            "core",
            "--priority",
            "critical",
        ],
    )
    assert r.exit_code == 0, r.output
    case_id = json.loads(r.output)["id"]

    r = runner.invoke(app, ["--project-dir", pdir, "--json", "test", "status", case_id, "passed"])
    assert r.exit_code == 0, r.output

    r = runner.invoke(app, ["--project-dir", pdir, "--json", "test", "show", case_id])
    assert r.exit_code == 0
    assert json.loads(r.output)["test_case"]["status"] == "passed"

    r = runner.invoke(app, ["--project-dir", pdir, "--json", "test", "summary"])
    assert r.exit_code == 0
    assert json.loads(r.output)["pass_rate_percent"] == 100.0

    # 4. integrity create & verify
    manifest_file = tmp_path / "e2e.manifest.json"
    r = runner.invoke(
        app,
        [
            "--project-dir",
            pdir,
            "--json",
            "integrity",
            "create",
            str(temp_workspace / "src_app"),
            "--output",
            str(manifest_file),
            "--name",
            "src-baseline",
        ],
    )
    assert r.exit_code == 0, r.output

    r = runner.invoke(
        app, ["--project-dir", pdir, "--json", "integrity", "verify", str(manifest_file)]
    )
    assert r.exit_code == 0, r.output
    assert json.loads(r.output)["status"] == "passed"

    # 5. backup verify & history
    r = runner.invoke(
        app,
        [
            "--project-dir",
            pdir,
            "--json",
            "backup",
            "verify",
            "--source",
            str(temp_workspace / "src_app"),
            "--backup",
            str(backup_dir),
        ],
    )
    assert r.exit_code == 0, r.output
    assert json.loads(r.output)["status"] == "passed"

    r = runner.invoke(app, ["--project-dir", pdir, "--json", "backup", "history"])
    assert r.exit_code == 0
    assert len(json.loads(r.output)) == 1

    # 6. checkpoint create, list, show, verify
    r = runner.invoke(
        app,
        [
            "--project-dir",
            pdir,
            "--json",
            "checkpoint",
            "create",
            "milestone-1",
            "--root",
            str(temp_workspace / "src_app"),
        ],
    )
    assert r.exit_code == 0, r.output

    r = runner.invoke(
        app,
        ["--project-dir", pdir, "--json", "checkpoint", "verify", "milestone-1"],
    )
    assert r.exit_code == 0, r.output
    assert json.loads(r.output)["integrity_result"]["status"] == "passed"

    # 7. release check & history
    r = runner.invoke(app, ["--project-dir", pdir, "--json", "release", "check"])
    assert r.exit_code == 0, r.output
    assert json.loads(r.output)["status"] == "ready"

    r = runner.invoke(app, ["--project-dir", pdir, "--json", "release", "history"])
    assert r.exit_code == 0
    assert len(json.loads(r.output)) == 1

    # 8. report generate (csv, json, html)
    report_dir = tmp_path / "e2e_reports"
    r = runner.invoke(
        app,
        [
            "--project-dir",
            pdir,
            "--json",
            "report",
            "generate",
            "--format",
            "all",
            "--output",
            str(report_dir),
        ],
    )
    assert r.exit_code == 0, r.output
    assert len(json.loads(r.output)) == 3
    assert (report_dir / "qa-report.html").is_file()

    # 9. dashboard (both rich and json)
    r = runner.invoke(app, ["--project-dir", pdir, "dashboard"])
    assert r.exit_code == 0, r.output
    assert "E2E App" in r.output

    r = runner.invoke(app, ["--project-dir", pdir, "--json", "dashboard"])
    assert r.exit_code == 0
    assert json.loads(r.output)["latest_release"]["status"] == "ready"
