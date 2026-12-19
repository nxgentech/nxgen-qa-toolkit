"""Shared pytest fixtures for NxGen QA Toolkit tests."""

from pathlib import Path

import pytest

from nxgen_qa.models.config import ProjectSettings, ToolkitConfig
from nxgen_qa.storage.database import Database


@pytest.fixture
def temp_workspace(tmp_path: Path) -> Path:
    """Create a clean temporary project directory with sample source files."""
    src = tmp_path / "src_app"
    src.mkdir()
    (src / "hello.py").write_text("print('hello')\n", encoding="utf-8")
    (src / "data.bin").write_bytes(b"\x00\x01\x02\x03")
    (src / "empty.txt").write_text("", encoding="utf-8")
    (tmp_path / "README.md").write_text("# Sample Project\n", encoding="utf-8")
    (tmp_path / "LICENSE").write_text("MIT\n", encoding="utf-8")
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n", encoding="utf-8")
    return tmp_path


@pytest.fixture
def initialized_db(tmp_path: Path) -> Database:
    """Create and initialize a temporary SQLite database."""
    db = Database(tmp_path / ".nxgen-qa" / "qa.db")
    db.initialize()
    return db


@pytest.fixture
def sample_config() -> ToolkitConfig:
    """Return a default ToolkitConfig for tests."""
    return ToolkitConfig(project=ProjectSettings(name="Synthetic QA Project", version="1.0.0"))
