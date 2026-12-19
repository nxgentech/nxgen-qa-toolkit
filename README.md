# NxGen QA Toolkit

A cross-platform, open-source Python CLI toolkit for software quality assurance, SHA-256 file integrity verification, backup validation, development checkpointing, and release readiness checks.

- **Organization:** NxGen Tech
- **Version:** `1.0.0` (pending independent QA sign-off)
- **License:** MIT
- **Python:** 3.11+ (tested on Python 3.12)
- **Repository:** <https://github.com/nxgentech/nxgen-qa-toolkit>

---

## Features

1. **Test Case Manager** — Create, filter, update, import/export (CSV/JSON), and track test cases and status transition history in local SQLite.
2. **QA Report Generator** — Export CSV, JSON, and self-contained, auto-escaped HTML reports from real workspace records.
3. **File Integrity Manager** — Generate, verify, and diff deterministic SHA-256 manifests with streaming reads and symlink safety.
4. **Backup Verification** — Read-only comparison of backup directories against source trees or saved manifests.
5. **Checkpoint Manager** — Capture and verify named development checkpoints (SHA-256 manifest + optional SQLite DB snapshot + optional Git commit hash when Git is present).
6. **Release Readiness Manager** — Evaluate configurable acceptance criteria and report blockers and warnings with deterministic exit codes.
7. **Project Dashboard** — Render QA progress, attention items, operational status, and release readiness in the terminal with Rich (or `--json`).
8. **Configuration Manager** — Manage project-specific `nxgen-qa.toml` settings with Pydantic validation and `NXGEN_QA_*` environment overrides.
9. **CLI Manager** — Discoverable Typer CLI with global `--project-dir`, `--config`, `--log-level`, `--json`, and standardized exit codes (`0–6`).
10. **Logging & Error Handling** — Typed exception hierarchy, actionable hints, sensitive-pattern redaction, and optional rotating log files.

## Quick Start

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -e ".[dev]"

nxgen-qa init --name "Demo App" --version "1.0.0"
nxgen-qa test add --title "Verify startup" --module core --priority critical
nxgen-qa test status TC-0001 passed
nxgen-qa release check
nxgen-qa report generate --format all --output reports
nxgen-qa dashboard
```

## Documentation

- [Installation Guide](docs/installation.md)
- [User Guide](docs/user-guide.md)
- [Architecture Overview](docs/architecture.md)
- [CLI Reference](docs/cli-reference.md)
- [Contributing](CONTRIBUTING.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Security Policy](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Design Principles

- **Offline & local-first** — No network calls, telemetry, or hardcoded credentials.
- **Non-destructive defaults** — Verification commands are read-only; overwrite/delete actions require explicit flags (`--overwrite`, `--yes`).
- **Honest metrics** — Reports and dashboards show only recorded project data; unrun checks appear as `Not yet executed` / `null`.

## License

MIT License — see [LICENSE](LICENSE).
