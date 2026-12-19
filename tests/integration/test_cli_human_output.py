"""Integration tests exercising Rich human-readable CLI output and error branches."""

import shutil
from pathlib import Path

from typer.testing import CliRunner

from nxgen_qa.cli.app import app

runner = CliRunner()


def test_human_output_across_all_command_groups(temp_workspace: Path, tmp_path: Path) -> None:
    pdir = str(temp_workspace)
    backup_dir = tmp_path / "bck_human"
    shutil.copytree(temp_workspace / "src_app", backup_dir)

    # Init & Config
    assert runner.invoke(app, ["--project-dir", pdir, "init", "--name", "HumanDemo"]).exit_code == 0
    assert runner.invoke(app, ["--project-dir", pdir, "config", "show"]).exit_code == 0
    assert runner.invoke(app, ["--project-dir", pdir, "config", "validate"]).exit_code == 0
    assert (
        runner.invoke(
            app, ["--project-dir", pdir, "config", "set", "project.version", "1.0.0"]
        ).exit_code
        == 0
    )

    # Test cases CRUD, import, export, summary, delete
    assert (
        runner.invoke(
            app,
            [
                "--project-dir",
                pdir,
                "test",
                "add",
                "--title",
                "Smoke",
                "--module",
                "core",
                "--priority",
                "high",
            ],
        ).exit_code
        == 0
    )
    assert runner.invoke(app, ["--project-dir", pdir, "test", "list"]).exit_code == 0
    assert runner.invoke(app, ["--project-dir", pdir, "test", "show", "TC-0001"]).exit_code == 0
    assert (
        runner.invoke(
            app,
            ["--project-dir", pdir, "test", "update", "TC-0001", "--title", "Smoke v2"],
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app,
            ["--project-dir", pdir, "test", "status", "TC-0001", "passed", "--notes", "ok"],
        ).exit_code
        == 0
    )
    assert runner.invoke(app, ["--project-dir", pdir, "test", "summary"]).exit_code == 0

    csv_export = tmp_path / "cases.csv"
    assert (
        runner.invoke(app, ["--project-dir", pdir, "test", "export", str(csv_export)]).exit_code
        == 0
    )
    assert (
        runner.invoke(app, ["--project-dir", pdir, "test", "import", str(csv_export)]).exit_code
        == 0
    )
    # Delete without --yes fails (exit code 2), with --yes succeeds
    assert runner.invoke(app, ["--project-dir", pdir, "test", "delete", "TC-0001"]).exit_code == 2
    assert (
        runner.invoke(app, ["--project-dir", pdir, "test", "delete", "TC-0001", "--yes"]).exit_code
        == 0
    )

    # Re-add one passing test so release check passes
    assert (
        runner.invoke(
            app,
            ["--project-dir", pdir, "test", "add", "--title", "Final", "--status", "passed"],
        ).exit_code
        == 0
    )

    # Integrity create, verify, diff
    m1 = tmp_path / "m1.json"
    m2 = tmp_path / "m2.json"
    src_app = temp_workspace / "src_app"
    assert (
        runner.invoke(
            app, ["--project-dir", pdir, "integrity", "create", str(src_app), "--output", str(m1)]
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app, ["--project-dir", pdir, "integrity", "create", str(src_app), "--output", str(m2)]
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(app, ["--project-dir", pdir, "integrity", "verify", str(m1)]).exit_code == 0
    )
    assert (
        runner.invoke(app, ["--project-dir", pdir, "integrity", "diff", str(m1), str(m2)]).exit_code
        == 0
    )

    # Backup verify & history
    assert (
        runner.invoke(
            app,
            [
                "--project-dir",
                pdir,
                "backup",
                "verify",
                "--source",
                str(src_app),
                "--backup",
                str(backup_dir),
            ],
        ).exit_code
        == 0
    )
    assert runner.invoke(app, ["--project-dir", pdir, "backup", "history"]).exit_code == 0

    # Checkpoint create, list, show, verify, diff
    assert (
        runner.invoke(
            app, ["--project-dir", pdir, "checkpoint", "create", "c1", "--root", str(src_app)]
        ).exit_code
        == 0
    )
    assert (
        runner.invoke(
            app, ["--project-dir", pdir, "checkpoint", "create", "c2", "--root", str(src_app)]
        ).exit_code
        == 0
    )
    assert runner.invoke(app, ["--project-dir", pdir, "checkpoint", "list"]).exit_code == 0
    assert runner.invoke(app, ["--project-dir", pdir, "checkpoint", "show", "c1"]).exit_code == 0
    assert runner.invoke(app, ["--project-dir", pdir, "checkpoint", "verify", "c1"]).exit_code == 0
    assert (
        runner.invoke(app, ["--project-dir", pdir, "checkpoint", "diff", "c1", "c2"]).exit_code == 0
    )

    # Release criteria, check, history
    assert runner.invoke(app, ["--project-dir", pdir, "release", "criteria"]).exit_code == 0
    assert runner.invoke(app, ["--project-dir", pdir, "release", "check"]).exit_code == 0
    assert runner.invoke(app, ["--project-dir", pdir, "release", "history"]).exit_code == 0

    # Report generate human output
    rep_dir = tmp_path / "human_reports"
    assert (
        runner.invoke(
            app,
            [
                "--project-dir",
                pdir,
                "report",
                "generate",
                "--format",
                "html",
                "--output",
                str(rep_dir),
            ],
        ).exit_code
        == 0
    )

    # Error exit code 3 on drifted backup
    (backup_dir / "hello.py").write_text("print('drift')\n", encoding="utf-8")
    assert (
        runner.invoke(
            app,
            [
                "--project-dir",
                pdir,
                "backup",
                "verify",
                "--source",
                str(src_app),
                "--backup",
                str(backup_dir),
            ],
        ).exit_code
        == 3
    )
    assert (
        runner.invoke(
            app, ["--project-dir", pdir, "integrity", "verify", str(m1), "--root", str(backup_dir)]
        ).exit_code
        == 3
    )
    assert (
        runner.invoke(
            app,
            ["--project-dir", pdir, "checkpoint", "verify", "c1", "--root", str(backup_dir)],
        ).exit_code
        == 3
    )
