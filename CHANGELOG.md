# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-20

### Added
- **Phase 1:** Architecture, module specifications, directory layout, dependency inventory, roadmap, acceptance criteria, QA test plan, and risk register under `docs/planning/`.
- **Core (`nxgen_qa.core`):** Standardized exception hierarchy (`ExitCode` 0–6), structured logging with sensitive-pattern redaction and rotating file handler, streaming SHA-256 hashing, cross-platform path normalization and symlink safety, UTC timestamp utilities.
- **Storage (`nxgen_qa.storage`):** SQLite database manager with WAL fallback, idempotent schema v1 migrations, and parameterized repositories.
- **Module 1 (Test Case Manager):** Full CRUD, status transition history, CSV/JSON import (BOM-safe, duplicate policies) and export, filtering, and honest summary statistics.
- **Module 2 (QA Report Generator):** Deterministic CSV, JSON, and self-contained auto-escaped HTML reports.
- **Module 3 (File Integrity Manager):** Create, load, verify, and diff SHA-256 manifests.
- **Module 4 (Backup Verification):** Read-only source-vs-backup and manifest-vs-backup completeness and SHA-256 verification with history.
- **Module 5 (Checkpoint Manager):** Named development checkpoints with manifests, optional DB snapshots, optional Git commit detection, verification, and diff.
- **Module 6 (Release Readiness Manager):** Configurable acceptance criteria evaluation, blocker/warning reporting, and history.
- **Module 7 (Project Dashboard):** Rich terminal dashboard and `--json` snapshot output.
- **Module 8 (Configuration Manager):** TOML configuration (`nxgen-qa.toml`) via stdlib `tomllib`, Pydantic validation, and `NXGEN_QA_*` environment overrides.
- **Module 9 (CLI Manager):** Full Typer CLI (`init`, `config`, `test`, `report`, `integrity`, `backup`, `checkpoint`, `release`, `dashboard`, `version`).
- **Module 10 (Logging & Error Handling):** Consistent human and JSON error output with actionable remediation hints.
- Open-source documentation, synthetic example project, GitHub issue/PR templates, and cross-platform CI workflow.
