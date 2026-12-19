"""Regression tests for DEF-001 (Windows CLI wildcard argument expansion)."""

import json
import subprocess
import sys
from pathlib import Path


def test_exclude_wildcard_preserved_in_subprocess(tmp_path: Path) -> None:
    """Verify ``--exclude`` glob patterns are not expanded by Click on Windows."""
    project = tmp_path / "proj"
    (project / ".venv" / "Lib").mkdir(parents=True)
    (project / ".venv" / "Lib" / "dummy.py").write_text("x = 1\n", encoding="utf-8")
    (project / "keep.py").write_text("print('keep')\n", encoding="utf-8")
    (project / "skip.tmp").write_text("temporary\n", encoding="utf-8")
    manifest_out = tmp_path / "out.manifest.json"

    # Run from `project` cwd so wildcard arguments would match local entries if expanded.
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "nxgen_qa",
            "--json",
            "integrity",
            "create",
            str(project),
            "--output",
            str(manifest_out),
            "--exclude",
            ".venv/**",
            "--exclude",
            "*.tmp",
        ],
        cwd=str(project),
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert completed.returncode == 0, f"stdout={completed.stdout}\nstderr={completed.stderr}"
    payload = json.loads(completed.stdout)
    rel_paths = [entry["relative_path"] for entry in payload["entries"]]
    assert rel_paths == ["keep.py"]
    assert payload["exclude_patterns"] == [".venv/**", "*.tmp"]
