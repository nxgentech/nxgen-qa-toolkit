# Architecture Overview

NxGen QA Toolkit uses a layered, local-first architecture designed for cross-platform reliability and testability.

For the full Phase 1 design specification, ER diagram, and module contracts, see:
- [01-architecture.md](planning/01-architecture.md)
- [02-module-specifications.md](planning/02-module-specifications.md)
- [03-directory-and-dependencies.md](planning/03-directory-and-dependencies.md)

## Layers

- `nxgen_qa.cli` — Typer command routing, global options (`--project-dir`, `--config`, `--log-level`, `--json`), Rich/JSON output formatting, exit-code mapping.
- `nxgen_qa.dashboard` — Rich terminal dashboard presenter consuming immutable `DashboardData`.
- `nxgen_qa.services` — Business logic for Config, Test Cases, Integrity Manifests, Backup Verification, Checkpoints, Release Readiness, and Report Generation.
- `nxgen_qa.models` — Pydantic v2 schemas and enums.
- `nxgen_qa.storage` — SQLite connection management (with WAL fallback), idempotent migrations, and parameterized repositories.
- `nxgen_qa.core` — Exception hierarchy, structured logging with secret redaction, streaming SHA-256 hashing, safe path traversal checks, and UTC time helpers.
- `nxgen_qa.templates` — Self-contained Jinja2 HTML report template with strict autoescaping.

## Standardized Exit Codes

| Code | Name | Meaning |
| --- | --- | --- |
| `0` | `OK` | Operation succeeded; all verifications passed. |
| `1` | `ERROR` | Unexpected runtime or storage error. |
| `2` | `USAGE_ERROR` | Invalid CLI arguments, input data, or TOML config error. |
| `3` | `VERIFICATION_FAILED` | Integrity, backup, or checkpoint verification failed. |
| `4` | `RELEASE_BLOCKED` | Release readiness check found blocking failures. |
| `5` | `NOT_FOUND` | Missing workspace, test case, manifest, or checkpoint. |
| `6` | `CONFLICT` | Target exists and `--overwrite` was not supplied. |
