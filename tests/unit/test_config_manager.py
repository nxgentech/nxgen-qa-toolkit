"""Unit tests for Configuration Manager."""

from pathlib import Path

import pytest

from nxgen_qa.core.errors import ConfigurationError, ConflictError
from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.services.config_manager import ConfigManager, find_config_file


def test_config_write_load_and_non_destructive(tmp_path: Path) -> None:
    mgr = ConfigManager(tmp_path)
    # Missing file falls back to defaults
    default_cfg = mgr.load()
    assert default_cfg.project.name == "My Project"

    written = mgr.write(ToolkitConfig())
    assert written.is_file()
    with pytest.raises(ConflictError):
        mgr.write(ToolkitConfig())

    mgr.write(ToolkitConfig(), overwrite=True)
    loaded = mgr.load()
    assert loaded.integrity.algorithm == "sha256"


def test_config_set_value_and_env_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mgr = ConfigManager(tmp_path)
    mgr.write(ToolkitConfig())
    updated = mgr.set_value("project.version", "1.2.3")
    assert updated.project.version == "1.2.3"
    updated = mgr.set_value("release.block_on_failed_tests", "true")
    assert updated.release.block_on_failed_tests is True
    updated = mgr.set_value("release.min_test_cases", "5")
    assert updated.release.min_test_cases == 5
    updated = mgr.set_value("release.min_pass_rate", "85.5")
    assert updated.release.min_pass_rate == 85.5
    updated = mgr.set_value("release.required_files", '["README.md"]')
    assert updated.release.required_files == ["README.md"]
    updated = mgr.set_value("release.max_pending_ratio", "null")
    assert updated.release.max_pending_ratio is None

    monkeypatch.setenv("NXGEN_QA_LOG_LEVEL", "debug")
    monkeypatch.setenv("NXGEN_QA_DB_PATH", "custom/qa.db")
    monkeypatch.setenv("NXGEN_QA_PROJECT_NAME", "EnvProject")
    overridden = mgr.load()
    assert overridden.logging.level == "DEBUG"
    assert overridden.database.path == "custom/qa.db"
    assert overridden.project.name == "EnvProject"

    nested = tmp_path / "a" / "b"
    nested.mkdir(parents=True)
    assert find_config_file(nested) == mgr.config_path


def test_config_invalid_syntax_and_keys(tmp_path: Path) -> None:
    mgr = ConfigManager(tmp_path)
    mgr.config_path.write_text("[project\ninvalid toml", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        mgr.load()

    mgr.write(ToolkitConfig(), overwrite=True)
    with pytest.raises(ConfigurationError):
        mgr.set_value("invalid_key", "1")
    with pytest.raises(ConfigurationError):
        mgr.set_value("project.nonexistent", "1")
    with pytest.raises(ConfigurationError):
        mgr.set_value("logging.level", "NOPE")
