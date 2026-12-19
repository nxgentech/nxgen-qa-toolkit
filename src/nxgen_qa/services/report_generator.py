"""QA Report Generator: deterministic CSV, JSON, and self-contained HTML reports."""

import csv
import json
from pathlib import Path

from jinja2 import Environment, PackageLoader

from nxgen_qa import __version__
from nxgen_qa.core.errors import ConflictError
from nxgen_qa.core.hashing import sha256_file
from nxgen_qa.core.time_utils import utc_now_iso
from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.models.report import GeneratedReport, ReportBundle, ReportFormat
from nxgen_qa.services.test_case_manager import CSV_COLUMNS, TestCaseManager
from nxgen_qa.storage.repositories import (
    BackupRepository,
    CheckpointRepository,
    ManifestRepository,
    ReleaseRepository,
)


class ReportGenerator:
    """Generates CSV, JSON, and escaped HTML QA reports from live SQLite state."""

    def __init__(
        self,
        *,
        config: ToolkitConfig,
        test_case_manager: TestCaseManager,
        manifest_repo: ManifestRepository,
        backup_repo: BackupRepository,
        checkpoint_repo: CheckpointRepository,
        release_repo: ReleaseRepository,
    ) -> None:
        self.config = config
        self.test_case_manager = test_case_manager
        self.manifest_repo = manifest_repo
        self.backup_repo = backup_repo
        self.checkpoint_repo = checkpoint_repo
        self.release_repo = release_repo
        self._jinja_env = Environment(
            loader=PackageLoader("nxgen_qa", "templates"),
            autoescape=True,
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def build_bundle(self, *, include_history: bool = False) -> ReportBundle:
        """Assemble a complete report bundle from real persisted records."""
        return ReportBundle(
            project_name=self.config.project.name,
            project_version=self.config.project.version,
            toolkit_version=__version__,
            generated_at=utc_now_iso(),
            test_summary=self.test_case_manager.get_summary(),
            test_cases=self.test_case_manager.list_cases(),
            history=self.test_case_manager.get_history() if include_history else [],
            latest_manifest=self.manifest_repo.get_latest(),
            latest_backup=self.backup_repo.get_latest(),
            latest_checkpoint=self.checkpoint_repo.get_latest(),
            latest_release=self.release_repo.get_latest(),
        )

    def generate(
        self,
        formats: list[ReportFormat],
        output_dir: Path,
        *,
        base_name: str = "qa-report",
        include_history: bool = False,
        overwrite: bool = False,
    ) -> list[GeneratedReport]:
        """Write one or more report formats into ``output_dir`` non-destructively."""
        resolved_formats: list[ReportFormat] = []
        for fmt in formats:
            if fmt == ReportFormat.ALL:
                resolved_formats.extend([ReportFormat.CSV, ReportFormat.JSON, ReportFormat.HTML])
            elif fmt not in resolved_formats:
                resolved_formats.append(fmt)

        output_dir = output_dir.resolve()
        targets = {fmt: output_dir / f"{base_name}.{fmt.value}" for fmt in resolved_formats}
        for target_path in targets.values():
            if target_path.exists() and not overwrite:
                raise ConflictError(
                    f"Report file already exists: {target_path}",
                    hint="Pass --overwrite to replace existing report files.",
                )

        output_dir.mkdir(parents=True, exist_ok=True)
        bundle = self.build_bundle(include_history=include_history)
        generated: list[GeneratedReport] = []

        for fmt, target_path in targets.items():
            if fmt == ReportFormat.CSV:
                self._write_csv(bundle, target_path)
            elif fmt == ReportFormat.JSON:
                self._write_json(bundle, target_path)
            elif fmt == ReportFormat.HTML:
                self._write_html(bundle, target_path)
            generated.append(
                GeneratedReport(
                    format=fmt.value,
                    output_path=str(target_path),
                    size_bytes=target_path.stat().st_size,
                    sha256=sha256_file(target_path),
                )
            )
        return generated

    @staticmethod
    def _write_csv(bundle: ReportBundle, path: Path) -> None:
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
            writer.writeheader()
            for case in bundle.test_cases:
                writer.writerow(
                    {
                        "id": case.id,
                        "title": case.title,
                        "description": case.description,
                        "module": case.module,
                        "priority": case.priority.value,
                        "status": case.status.value,
                        "preconditions": case.preconditions,
                        "steps": " | ".join(case.steps),
                        "expected_result": case.expected_result,
                        "actual_result": case.actual_result,
                        "tags": ",".join(case.tags),
                        "assignee": case.assignee,
                        "defect_ref": case.defect_ref,
                    }
                )

    @staticmethod
    def _write_json(bundle: ReportBundle, path: Path) -> None:
        path.write_text(json.dumps(bundle.model_dump(mode="json"), indent=2), encoding="utf-8")

    def _write_html(self, bundle: ReportBundle, path: Path) -> None:
        template = self._jinja_env.get_template("qa_report.html.j2")
        html = template.render(bundle=bundle)
        path.write_text(html, encoding="utf-8")
