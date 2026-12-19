"""CLI runtime context wiring configuration, logging, database, and services."""

from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console

from nxgen_qa.core.errors import WorkspaceNotInitializedError
from nxgen_qa.core.logging import configure_logging
from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.services.backup_verifier import BackupVerifier
from nxgen_qa.services.checkpoint_manager import CheckpointManager
from nxgen_qa.services.config_manager import ConfigManager, find_config_file
from nxgen_qa.services.integrity_manager import IntegrityManager
from nxgen_qa.services.release_manager import ReleaseManager
from nxgen_qa.services.report_generator import ReportGenerator
from nxgen_qa.services.test_case_manager import TestCaseManager
from nxgen_qa.storage.database import Database
from nxgen_qa.storage.repositories import (
    BackupRepository,
    CheckpointRepository,
    ManifestRepository,
    ReleaseRepository,
    TestCaseRepository,
)


@dataclass
class CLIState:
    """Global CLI options parsed on the root Typer callback."""

    project_dir: Path | None = None
    config_path: Path | None = None
    log_level: str | None = None
    json_mode: bool = False
    quiet: bool = False
    verbose: bool = False
    console: Console = field(default_factory=Console)
    err_console: Console = field(default_factory=lambda: Console(stderr=True))

    def resolved_project_dir(self) -> Path:
        if self.project_dir is not None:
            return self.project_dir.resolve()
        found = find_config_file(Path.cwd())
        if found is not None:
            return found.parent.resolve()
        return Path.cwd().resolve()

    def build_config_manager(self) -> ConfigManager:
        project_dir = self.resolved_project_dir()
        return ConfigManager(project_dir, config_path=self.config_path)

    def load_context(self, *, require_initialized: bool = True) -> "ProjectContext":
        cfg_mgr = self.build_config_manager()
        config = cfg_mgr.load()
        db_path = cfg_mgr.resolve_db_path(config)
        data_dir = cfg_mgr.resolve_data_dir(config)

        level = self.log_level or ("DEBUG" if self.verbose else config.logging.level)
        log_file = (
            data_dir / "logs" / "nxgen-qa.log"
            if (config.logging.file_enabled and data_dir.is_dir())
            else None
        )
        configure_logging(
            level=level,
            log_file=log_file,
            max_bytes=config.logging.max_bytes,
            backup_count=config.logging.backup_count,
            json_mode=self.json_mode,
            quiet=self.quiet,
        )

        if require_initialized and not db_path.is_file():
            raise WorkspaceNotInitializedError(
                f"Workspace is not initialized at {cfg_mgr.project_dir} (missing {db_path}).",
                hint="Run 'nxgen-qa init' to initialize the QA workspace.",
            )

        db = Database(db_path)
        return ProjectContext(
            state=self,
            project_dir=cfg_mgr.project_dir,
            data_dir=data_dir,
            db_path=db_path,
            config_manager=cfg_mgr,
            config=config,
            db=db,
        )


class ProjectContext:
    """Service container bound to a single project workspace."""

    def __init__(
        self,
        *,
        state: CLIState,
        project_dir: Path,
        data_dir: Path,
        db_path: Path,
        config_manager: ConfigManager,
        config: ToolkitConfig,
        db: Database,
    ) -> None:
        self.state = state
        self.project_dir = project_dir
        self.data_dir = data_dir
        self.db_path = db_path
        self.config_manager = config_manager
        self.config = config
        self.db = db

        self.test_repo = TestCaseRepository(db)
        self.manifest_repo = ManifestRepository(db)
        self.backup_repo = BackupRepository(db)
        self.checkpoint_repo = CheckpointRepository(db)
        self.release_repo = ReleaseRepository(db)

        self.test_manager = TestCaseManager(self.test_repo)
        self.integrity_manager = IntegrityManager(self.manifest_repo)
        self.backup_verifier = BackupVerifier(self.backup_repo, self.integrity_manager)
        self.checkpoint_manager = CheckpointManager(
            self.checkpoint_repo,
            self.integrity_manager,
            data_dir / "checkpoints",
            db_path=db_path,
        )
        self.release_manager = ReleaseManager(
            project_dir=project_dir,
            config=config,
            test_case_manager=self.test_manager,
            backup_repo=self.backup_repo,
            checkpoint_repo=self.checkpoint_repo,
            manifest_repo=self.manifest_repo,
            release_repo=self.release_repo,
        )
        self.report_generator = ReportGenerator(
            config=config,
            test_case_manager=self.test_manager,
            manifest_repo=self.manifest_repo,
            backup_repo=self.backup_repo,
            checkpoint_repo=self.checkpoint_repo,
            release_repo=self.release_repo,
        )
