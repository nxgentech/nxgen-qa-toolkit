"""Configuration Manager: load, validate, initialize, and update ``nxgen-qa.toml``."""

import json
import os
import tomllib
from pathlib import Path
from typing import Any

from pydantic import ValidationError as PydanticValidationError

from nxgen_qa.core.errors import ConfigurationError, ConflictError
from nxgen_qa.models.config import ToolkitConfig

CONFIG_FILENAME = "nxgen-qa.toml"


def _format_toml_value(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, list):
        items = ", ".join(_format_toml_value(v) for v in value)
        return f"[{items}]"
    raise ConfigurationError(f"Unsupported TOML value type: {type(value).__name__}")


def serialize_config_to_toml(config: ToolkitConfig) -> str:
    """Serialize a ``ToolkitConfig`` into clean, human-readable TOML."""
    data = config.model_dump(mode="python")
    lines: list[str] = [
        "# NxGen QA Toolkit configuration file",
        "# Documentation: docs/user-guide.md",
        "",
    ]
    for section, values in data.items():
        lines.append(f"[{section}]")
        for key, value in values.items():
            if value is None:
                lines.append(f"# {key} = ")
                continue
            lines.append(f"{key} = {_format_toml_value(value)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def find_config_file(start_dir: Path) -> Path | None:
    """Search ``start_dir`` and its parents for ``nxgen-qa.toml``."""
    current = start_dir.resolve()
    for candidate_dir in (current, *current.parents):
        candidate = candidate_dir / CONFIG_FILENAME
        if candidate.is_file():
            return candidate
    return None


class ConfigManager:
    """Manages project-specific TOML configuration with environment overrides."""

    def __init__(self, project_dir: Path, config_path: Path | None = None) -> None:
        self.project_dir = project_dir.resolve()
        self.config_path = (
            config_path.resolve() if config_path is not None else self.project_dir / CONFIG_FILENAME
        )

    def load(self) -> ToolkitConfig:
        """Load configuration from TOML, falling back to defaults if absent."""
        raw: dict[str, Any] = {}
        if self.config_path.is_file():
            try:
                raw = tomllib.loads(self.config_path.read_text(encoding="utf-8"))
            except (tomllib.TOMLDecodeError, OSError) as exc:
                raise ConfigurationError(
                    f"Failed to parse configuration file {self.config_path}: {exc}",
                    hint="Verify valid TOML syntax in nxgen-qa.toml.",
                ) from exc

        self._apply_env_overrides(raw)

        try:
            return ToolkitConfig.model_validate(raw)
        except PydanticValidationError as exc:
            raise ConfigurationError(
                f"Invalid configuration in {self.config_path}: {exc}",
                hint="Run 'nxgen-qa config validate' to inspect errors.",
            ) from exc

    def _apply_env_overrides(self, raw: dict[str, Any]) -> None:
        """Apply supported ``NXGEN_QA_*`` environment variable overrides."""
        log_level = os.environ.get("NXGEN_QA_LOG_LEVEL")
        if log_level:
            raw.setdefault("logging", {})["level"] = log_level.upper()
        db_path = os.environ.get("NXGEN_QA_DB_PATH")
        if db_path:
            raw.setdefault("database", {})["path"] = db_path
        project_name = os.environ.get("NXGEN_QA_PROJECT_NAME")
        if project_name:
            raw.setdefault("project", {})["name"] = project_name

    def write(self, config: ToolkitConfig, *, overwrite: bool = False) -> Path:
        """Write configuration to disk non-destructively unless ``overwrite=True``."""
        if self.config_path.exists() and not overwrite:
            raise ConflictError(
                f"Configuration file already exists: {self.config_path}",
                hint="Pass --overwrite to replace the existing configuration file.",
            )
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        self.config_path.write_text(serialize_config_to_toml(config), encoding="utf-8")
        return self.config_path

    def set_value(self, dotted_key: str, raw_value: str) -> ToolkitConfig:
        """Update a single ``section.key`` setting and persist it."""
        parts = dotted_key.split(".")
        if len(parts) != 2:
            raise ConfigurationError(
                f"Invalid config key '{dotted_key}'. Expected 'section.key' format.",
                hint="Example: nxgen-qa config set project.version 1.0.0",
            )
        section, key = parts
        config = self.load()
        data = config.model_dump(mode="python")
        if section not in data or key not in data[section]:
            raise ConfigurationError(
                f"Unknown configuration key: '{dotted_key}'.",
                hint="Run 'nxgen-qa config show' to inspect valid keys.",
            )

        data[section][key] = self._coerce_value(raw_value)
        try:
            updated = ToolkitConfig.model_validate(data)
        except PydanticValidationError as exc:
            raise ConfigurationError(f"Invalid value for '{dotted_key}': {exc}") from exc

        self.write(updated, overwrite=True)
        return updated

    @staticmethod
    def _coerce_value(raw_value: str) -> Any:
        lowered = raw_value.strip().lower()
        if lowered == "true":
            return True
        if lowered == "false":
            return False
        if lowered == "none" or lowered == "null":
            return None
        try:
            return int(raw_value)
        except ValueError:
            pass
        try:
            return float(raw_value)
        except ValueError:
            pass
        if raw_value.strip().startswith("["):
            try:
                return json.loads(raw_value)
            except json.JSONDecodeError:
                pass
        return raw_value

    def resolve_db_path(self, config: ToolkitConfig) -> Path:
        """Resolve the configured SQLite DB path relative to the project directory."""
        candidate = Path(config.database.path)
        return candidate if candidate.is_absolute() else (self.project_dir / candidate).resolve()

    def resolve_data_dir(self, config: ToolkitConfig) -> Path:
        """Resolve the configured toolkit data directory."""
        candidate = Path(config.project.data_dir)
        return candidate if candidate.is_absolute() else (self.project_dir / candidate).resolve()
