# NxGen QA Toolkit — Module Specifications

All 10 required modules are specified below with clear responsibilities, public interfaces, data models, CLI commands, edge cases, and non-destructive guarantees.

---

## Module 1: Test Case Manager (`nxgen_qa.services.test_case_manager`)

- **Purpose:** Create, import, update, query, and track QA test cases and status transition history in SQLite.
- **Domain Models (`models/test_case.py`):**
  - `TestPriority`: `low | medium | high | critical`
  - `TestStatus`: `pending | in_progress | passed | failed | blocked | skipped`
  - `TestCaseCreate`, `TestCaseUpdate`, `TestCase`, `TestRunHistoryEntry`, `TestSummary`
- **Public Service Methods:**
  - `create_case(data: TestCaseCreate) -> TestCase`
  - `get_case(case_id: str) -> TestCase`
  - `list_cases(status=None, priority=None, module=None, tag=None, search=None) -> list[TestCase]`
  - `update_case(case_id: str, patch: TestCaseUpdate) -> TestCase`
  - `set_status(case_id: str, new_status: TestStatus, actual_result=None, notes=None) -> TestCase` (appends to `test_run_history`)
  - `import_cases(file_path: Path, fmt: str | None = None, on_duplicate: Literal["skip", "error", "update"] = "skip") -> ImportResult` (supports CSV and JSON)
  - `export_cases(file_path: Path, fmt: str | None = None) -> Path`
  - `delete_case(case_id: str, *, confirm: bool = False) -> None` (requires explicit confirmation)
  - `get_summary() -> TestSummary` (counts by status, priority, module; pass rate computed strictly from recorded data, `None` when 0 executed)
- **CLI Commands:** `nxgen-qa test add|list|show|update|status|import|export|delete|summary`
- **Key Edge Cases:** Duplicate IDs on import; invalid status transitions; UTF-8 BOM in Excel-exported CSVs; empty dataset summary (`0` cases must not divide by zero).

---

## Module 2: QA Report Generator (`nxgen_qa.services.report_generator`)

- **Purpose:** Generate deterministic CSV, JSON, and self-contained HTML QA reports from live SQLite state, integrity checks, backup verifications, checkpoints, and release evaluations.
- **Domain Models (`models/report.py`):**
  - `ReportFormat`: `csv | json | html | all`
  - `ReportBundle` (project metadata, test summary, test cases, latest integrity/backup/checkpoint/release records, generated timestamp, toolkit version)
  - `GeneratedReport` (`format`, `output_path`, `size_bytes`, `sha256`)
- **Public Service Methods:**
  - `build_bundle(include_history: bool = False) -> ReportBundle`
  - `generate(formats: list[ReportFormat], output_dir: Path, overwrite: bool = False) -> list[GeneratedReport]`
- **Templates:** `templates/qa_report.html.j2` — clean, responsive, self-contained HTML/CSS report (no external CDN dependencies, autoescaping enabled).
- **CLI Commands:** `nxgen-qa report generate --format [csv|json|html|all] --output <dir> [--overwrite]`
- **Non-Destructive Rule:** Refuses to overwrite existing report files unless `--overwrite` is supplied (exits with code `6`).
- **Integrity Guarantee:** Reports never fabricate missing metrics; unrun checks display `"Not yet executed"` / `null`.

---

## Module 3: File Integrity Manager (`nxgen_qa.services.integrity_manager`)

- **Purpose:** Generate, verify, and compare SHA-256 cryptographic manifests for directory trees.
- **Domain Models (`models/integrity.py`):**
  - `ManifestEntry` (`relative_path`, `sha256`, `size_bytes`, `mtime_utc`)
  - `IntegrityManifest` (`schema_version`, `id`, `name`, `root_path`, `algorithm="sha256"`, `exclude_patterns`, `created_at`, `file_count`, `total_bytes`, `entries`)
  - `IntegrityDiff` (`matched`, `missing`, `modified`, `extra`, `permission_errors`)
  - `IntegrityVerificationResult` (`manifest_id`, `status: passed|failed`, `diff`, `verified_at`)
- **Public Service Methods:**
  - `create_manifest(root_path: Path, output_path: Path, *, name=None, exclude=None, follow_symlinks=False, overwrite=False) -> IntegrityManifest`
  - `load_manifest(manifest_path: Path) -> IntegrityManifest`
  - `verify_manifest(manifest_path: Path, root_path: Path | None = None, *, check_extra: bool = True) -> IntegrityVerificationResult`
  - `diff_manifests(base_path: Path, target_path: Path) -> IntegrityDiff`
- **CLI Commands:** `nxgen-qa integrity create|verify|diff`
- **Key Edge Cases:** Empty directories/files (0-byte SHA-256), unreadable files (recorded as errors rather than crashing), symlinks outside root (skipped safely with warning), very large files (64 KiB chunk streaming), self-exclusion of output manifest file if written inside root.

---

## Module 4: Backup Verification (`nxgen_qa.services.backup_verifier`)

- **Purpose:** Validate that a backup directory matches a source directory (or saved manifest) for completeness, file size, and SHA-256 content integrity.
- **Domain Models (`models/backup.py`):**
  - `BackupVerificationRequest` (`source_path`, `backup_path`, `exclude_patterns`, `verify_hashes=True`, `allow_extra=False`)
  - `BackupVerificationResult` (`id`, `source_path`, `backup_path`, `status`, `matched_count`, `missing_files`, `mismatched_files`, `extra_files`, `errors`, `verified_at`, `duration_seconds`)
- **Public Service Methods:**
  - `verify_backup(request: BackupVerificationRequest, *, persist: bool = True) -> BackupVerificationResult`
  - `verify_backup_against_manifest(manifest_path: Path, backup_path: Path, *, allow_extra: bool = False) -> BackupVerificationResult`
  - `list_history(limit: int = 20) -> list[BackupVerificationResult]`
- **CLI Commands:** `nxgen-qa backup verify|history`
- **Non-Destructive Rule:** Strictly read-only against both source and backup directories.

---

## Module 5: Checkpoint Manager (`nxgen_qa.services.checkpoint_manager`)

- **Purpose:** Capture named, immutable development checkpoint snapshots (metadata + SHA-256 manifest + optional environment/DB snapshot metadata) and verify/diff them later.
- **Domain Models (`models/checkpoint.py`):**
  - `Checkpoint` (`id`, `label`, `description`, `root_path`, `manifest_path`, `git_commit: str | None`, `file_count`, `total_bytes`, `created_at`)
  - `CheckpointVerificationResult` (`checkpoint_id`, `label`, `integrity_result`, `verified_at`)
- **Public Service Methods:**
  - `create_checkpoint(label: str, root_path: Path, *, description=None, exclude=None, include_db_copy=False) -> Checkpoint`
  - `list_checkpoints() -> list[Checkpoint]`
  - `get_checkpoint(checkpoint_id_or_label: str) -> Checkpoint`
  - `verify_checkpoint(checkpoint_id_or_label: str, *, root_path: Path | None = None) -> CheckpointVerificationResult`
  - `diff_checkpoints(from_id: str, to_id: str) -> IntegrityDiff`
- **CLI Commands:** `nxgen-qa checkpoint create|list|show|verify|diff`
- **Optional Git Integration:** Safely checks if `git` is available on PATH; records `git_commit = None` gracefully if Git is not installed (no error, no auto-install).

---

## Module 6: Release Readiness Manager (`nxgen_qa.services.release_manager`)

- **Purpose:** Evaluate configurable release acceptance criteria against real project evidence and surface explicit blockers, warnings, and pass/fail verdicts.
- **Domain Models (`models/release.py`):**
  - `CriterionStatus`: `passed | failed | warning | skipped`
  - `CriterionResult` (`criterion_id`, `name`, `status`, `blocking`, `message`, `actual_value`, `threshold`)
  - `ReleaseEvaluation` (`id`, `version`, `status: ready|blocked|ready_with_warnings`, `blockers_count`, `warnings_count`, `criteria`, `evaluated_at`)
- **Built-in Configurable Criteria:**
  1. `min_test_cases`: Minimum number of registered test cases (default `1`).
  2. `no_failed_critical`: Zero failed tests with priority `critical` (blocking).
  3. `no_failed_tests`: Zero failed tests of any priority (configurable blocking).
  4. `max_pending_ratio`: Maximum allowed ratio of pending tests (configurable).
  5. `min_pass_rate`: Minimum pass rate percentage across executed tests (configurable).
  6. `backup_verified`: At least one passing backup verification within max age (optional/configurable).
  7. `checkpoint_exists`: At least one checkpoint recorded (optional/configurable).
  8. `integrity_manifest_present`: Valid integrity manifest recorded (optional/configurable).
  9. `required_files`: Configurable list of required docs/files (e.g., `README.md`, `LICENSE`, `CHANGELOG.md`).
- **CLI Commands:** `nxgen-qa release check|history|criteria`
- **Exit Code:** Returns `0` for `ready`/`ready_with_warnings` (or `4` with `--strict` on warnings) and `4` for `blocked`.

---

## Module 7: Project Dashboard (`nxgen_qa.dashboard.renderer`)

- **Purpose:** Display a concise, readable terminal dashboard using Rich summarizing QA progress, pending/blocked tasks, latest backup & checkpoint status, and release readiness verdict.
- **Panels:**
  1. Header panel (project name, version, workspace path, DB timestamp).
  2. Test Case Progress (Rich table + progress bar: total, passed, failed, blocked, pending, pass rate).
  3. Pending / High-Priority Attention List (up to N pending, failed, or blocked items).
  4. Integrity, Backup & Checkpoint Status (latest verification status & age).
  5. Release Readiness Verdict (badge: `READY`, `READY WITH WARNINGS`, or `BLOCKED` + blocker list).
- **CLI Command:** `nxgen-qa dashboard [--json] [--limit 10]`
- **Fallback:** Gracefully renders without ANSI color when `NO_COLOR=1` or non-TTY stdout is detected.

---

## Module 8: Configuration Manager (`nxgen_qa.services.config_manager`)

- **Purpose:** Load, validate, initialize, inspect, and update project-specific `nxgen-qa.toml` configuration using Pydantic v2 and Python 3.11's stdlib `tomllib`.
- **Configuration Sections (`models/config.py`):**
  - `[project]`: `name`, `version`, `root`, `data_dir` (default `.nxgen-qa`)
  - `[database]`: `path` (default `.nxgen-qa/qa.db`)
  - `[integrity]`: `algorithm` (`sha256`), `chunk_size_bytes` (`65536`), `follow_symlinks` (`false`), `exclude` (list of glob patterns)
  - `[backup]`: `verify_hashes` (`true`), `allow_extra` (`false`), `max_age_days` (`7`)
  - `[release]`: threshold settings and `required_files`
  - `[logging]`: `level` (`INFO`), `file_enabled` (`true`), `max_bytes` (`5242880`), `backup_count` (`3`)
- **CLI Commands:** `nxgen-qa config init|show|validate|set`
- **Note:** Uses `tomllib` (stdlib in Python 3.11+) for reading and a clean serializer for writing valid TOML without adding heavy dependencies.

---

## Module 9: CLI Manager (`nxgen_qa.cli.app`)

- **Purpose:** Expose all toolkit functionality through a well-documented, discoverable Typer CLI with global flags, rich help text, shell completion support, and consistent `--json` output.
- **Global Options:**
  - `--config <path>` — Override config file location.
  - `--project-dir <path>` — Override workspace root.
  - `--log-level [DEBUG|INFO|WARNING|ERROR]` — Override logging verbosity.
  - `--json` — Emit structured JSON instead of formatted Rich output.
  - `--quiet` / `--verbose` — Adjust console verbosity.
  - `--version` — Print version and exit.
- **Entry Points:**
  - Console script: `nxgen-qa = "nxgen_qa.cli.app:main"`
  - Module runner: `python -m nxgen_qa`

---

## Module 10: Logging & Error Handling (`nxgen_qa.core.logging`, `nxgen_qa.core.errors`)

- **Purpose:** Provide consistent, actionable error reporting and structured execution logs across CLI, services, and storage.
- **Exception Hierarchy (`core/errors.py`):**
  - `NxGenQAError` (base: `message`, `error_code`, `exit_code`, `hint`)
    - `ConfigurationError` (exit `2`)
    - `WorkspaceNotInitializedError` (exit `5`)
    - `EntityNotFoundError` (exit `5`)
    - `ConflictError` (exit `6`)
    - `ValidationError` (exit `2`)
    - `IntegrityError` (exit `3`)
    - `BackupVerificationError` (exit `3`)
    - `CheckpointError` (exit `3`)
    - `ReleaseBlockedError` (exit `4`)
    - `StorageError` (exit `1`)
- **Logging (`core/logging.py`):**
  - Console handler using `rich.logging.RichHandler` (suppressed or routed to stderr when `--json` is used so stdout remains valid JSON).
  - Optional rotating file handler (`RotatingFileHandler`) writing UTF-8 logs to `.nxgen-qa/logs/nxgen-qa.log`.
  - Redaction helper for sensitive-looking key/value patterns if ever passed in config/log context.
