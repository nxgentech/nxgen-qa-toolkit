# NxGen QA Toolkit — Acceptance Criteria & QA Test Plan

## 1. Acceptance Criteria

### 1.1 Functional Criteria

- [ ] **AC-01 (Init & Config):** `nxgen-qa init` creates `.nxgen-qa/`, `nxgen-qa.toml`, and initializes SQLite schema v1 non-destructively (refuses to overwrite existing config without `--overwrite`).
- [ ] **AC-02 (Test Case Manager):** Full CRUD, status transition history, CSV/JSON import & export, filtering, and honest summary metrics (no division by zero when 0 tests exist).
- [ ] **AC-03 (Report Generator):** Generates valid CSV, valid JSON, and self-contained escaped HTML reports; refuses overwrite unless `--overwrite` is passed; unrun checks appear as `"Not yet executed"` / `null`.
- [ ] **AC-04 (File Integrity Manager):** Generates deterministic SHA-256 manifests using streaming chunk reads, detects missing/modified/extra files, ignores configured globs, and avoids escaping root via symlinks.
- [ ] **AC-05 (Backup Verification):** Read-only comparison of backup vs. source directory (or saved manifest), accurately reporting matched, missing, mismatched, and extra files and persisting history.
- [ ] **AC-06 (Checkpoint Manager):** Creates, lists, shows, verifies, and diffs named development checkpoints; handles missing Git gracefully (`git_commit = null`).
- [ ] **AC-07 (Release Readiness):** Evaluates configured criteria from real persisted data and returns exit code `0` (ready) or `4` (blocked), with clear remediation messages per blocker.
- [ ] **AC-08 (Project Dashboard):** Renders clear Rich dashboard summarizing QA progress, pending/blocked tasks, backup/checkpoint status, and release verdict; supports `--json` and `NO_COLOR=1`.
- [ ] **AC-09 (CLI Manager):** All commands have docstrings/help text, global `--config`, `--project-dir`, `--log-level`, `--json`, and consistent exit codes `0–6`.
- [ ] **AC-10 (Logging & Errors):** Typed exception hierarchy yields clear error messages and hints; `--json` stdout stays clean JSON with no interleaved log banners.

### 1.2 Quality, Security & Compliance Criteria

- [ ] **QC-01:** Standard `src/` layout builds cleanly into wheel and sdist via `pyproject.toml` + `hatchling`.
- [ ] **QC-02:** `ruff check` and `ruff format --check` pass with zero errors.
- [ ] **QC-03:** Automated unit & integration tests pass with **≥90% target coverage**; actual measured coverage percentage is reported honestly (never rounded up or fabricated).
- [ ] **QC-04:** Windows, Linux, and macOS compatibility verified via GitHub Actions CI matrix (Python 3.11 and 3.12).
- [ ] **QC-05:** Zero hardcoded credentials, zero proprietary dependencies, zero network calls during normal operation.
- [ ] **QC-06:** All open-source docs, synthetic examples, GitHub issue/PR templates, and MIT `LICENSE` are present and match actual implemented commands.

### 1.3 Mandatory Project Restrictions

- [ ] All files remain exclusively inside `D:\NxGen-QA-Toolkit`.
- [ ] NxPharma and WP Editor are never accessed or modified.
- [ ] Git is not installed without owner approval.
- [ ] Nothing is pushed or published to GitHub without owner approval.
- [ ] No fabricated contributors, downloads, stars, adoption metrics, or test results.

---

## 2. QA Test Plan

### 2.1 Test Levels

| Level | Scope | Location | Tooling |
| --- | --- | --- | --- |
| **Unit Tests** | Pure functions, Pydantic validation, hashing, path normalization, TOML read/write, rule evaluation, error mapping | `tests/unit/` | `pytest` + `tmp_path` |
| **Storage Integration Tests** | SQLite initialization, WAL fallback, schema migrations, foreign-key integrity, concurrent busy timeout, rollback on error | `tests/integration/test_sqlite_migrations.py` | `pytest` |
| **End-to-End Workflow Tests** | Full lifecycle: init → add/import tests → status updates → integrity manifest → backup verify → checkpoint → release check → CSV/JSON/HTML reports → dashboard | `tests/integration/test_full_workflow.py` | `pytest` |
| **CLI Contract Tests** | Exit codes (`0–6`), `--help`, `--json` validity, non-destructive conflict refusal, error hints | `tests/integration/test_cli_commands.py` | `typer.testing.CliRunner` |

### 2.2 Key Negative & Edge-Case Scenarios

1. Corrupted or invalid `nxgen-qa.toml` → exit code `2` with clear syntax/validation error.
2. Uninitialized workspace command execution → exit code `5` suggesting `nxgen-qa init`.
3. Importing CSV with UTF-8 BOM, missing required columns, or duplicate IDs (`skip`, `update`, `error` modes).
4. HTML report escaping when a test case title contains `<script>alert(1)</script>`.
5. Empty directory, 0-byte file, binary file, Unicode filename, and nested spaces in paths during SHA-256 hashing.
6. Symlink pointing outside root directory during integrity/backup scan (skipped safely, never dereferenced out-of-root).
7. Manifest verification when manifest file lives inside the scanned root (self-excluded).
8. Backup verification with 1 modified byte, 1 missing file, and 1 extra file (read-only guarantee verified by checking source/backup mtimes).
9. Checkpoint creation when `git` binary is missing on PATH (`git_commit` is `None`, succeeds without error).
10. Release check with zero test cases, failing critical test, stale backup, and `--strict` warning mode.
11. `NO_COLOR=1` and non-TTY dashboard rendering.

### 2.3 Coverage & CI Matrix

- Coverage command: `pytest --cov=nxgen_qa --cov-branch --cov-report=term-missing --cov-fail-under=90`
- Planned GitHub Actions matrix (`.github/workflows/ci.yml`):
  - OS: `ubuntu-latest`, `windows-latest`, `macos-latest`
  - Python: `3.11`, `3.12`
  - Checks: `ruff check`, `ruff format --check`, `pytest` with coverage, `python -m build`.
