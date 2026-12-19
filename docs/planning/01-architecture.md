# NxGen QA Toolkit — Detailed Architecture Specification

- **Project:** NxGen QA Toolkit (`nxgen-qa-toolkit`)
- **Organization:** NxGen Tech
- **Target Version:** 1.0.0
- **License:** MIT
- **Status:** Phase 1 — Planning (Pending Product Owner Approval)

---

## 1. Architectural Goals & Design Principles

1. **Cross-Platform First:** Windows, Linux, and macOS compatibility using `pathlib.Path`, UTF-8 explicit file I/O, POSIX-normalized relative paths in manifests/checkpoints, and platform-agnostic configuration directories.
2. **Non-Destructive by Default:** Read-only verification by default. Commands never delete, overwrite, or mutate user files unless explicitly requested via flags (e.g., `--overwrite`, `--force`) and, where destructive, clearly guarded.
3. **Offline & Local-First:** Zero network requirements and zero telemetry. All QA state lives inside a local project workspace (`.nxgen-qa/` by default) backed by SQLite and JSON/TOML configuration.
4. **Layered, Modular Architecture:** Clear separation between CLI presentation (Typer + Rich), application services, domain models (Pydantic v2), persistence (SQLite + filesystem), and reporting/templating (Jinja2).
5. **Typed & Verifiable:** Strict Python 3.11+ type annotations, docstrings on all public classes/functions, explicit exception hierarchy, and high unit/integration testability via dependency injection.
6. **Zero Proprietary Dependencies:** Pure open-source stack with permissive licenses (MIT / BSD / Apache-2.0 / ISC / PSF).

---

## 2. Layered Architecture Overview

```mermaid
flowchart TD
    User["Developer / QA Engineer / CI"] --> CLI["CLI Layer (Typer + Rich)<br/>src/nxgen_qa/cli/"]
    CLI --> Dashboard["Dashboard Presenter (Rich)<br/>src/nxgen_qa/dashboard/"]
    CLI --> Services["Application Service Layer<br/>src/nxgen_qa/services/"]
    Dashboard --> Services

    subgraph Services["Application Services (10 Core Modules)"]
        TC["Test Case Manager"]
        REP["QA Report Generator"]
        INT["File Integrity Manager"]
        BCK["Backup Verification"]
        CHK["Checkpoint Manager"]
        REL["Release Readiness Manager"]
        CFG["Configuration Manager"]
    end

    Services --> Domain["Domain Models & Schemas (Pydantic v2)<br/>src/nxgen_qa/models/"]
    Services --> Core["Core Utilities: Logging, Errors, Hashing, Paths<br/>src/nxgen_qa/core/"]
    Services --> Storage["Persistence Layer (SQLite Repository)<br/>src/nxgen_qa/storage/"]
    REP --> Templates["Jinja2 HTML Templates<br/>src/nxgen_qa/templates/"]
    Storage --> DB[("Local SQLite DB<br/>.nxgen-qa/qa.db")]
    INT --> FS["Project Files & Manifests<br/>SHA-256 JSON"]
    BCK --> FS
    CHK --> FS
```

### Layer Responsibilities

| Layer | Package | Responsibilities | Prohibited Dependencies |
| --- | --- | --- | --- |
| **CLI Layer** | `nxgen_qa.cli` | Argument parsing, validation feedback, Rich console output, exit-code mapping, `--json` machine output mode. | Must not contain raw SQL or hashing logic. |
| **Dashboard Layer** | `nxgen_qa.dashboard` | Composing Rich tables, panels, progress bars, and status badges from service DTOs. | Must not mutate database state. |
| **Service Layer** | `nxgen_qa.services` | Business workflows, orchestration, rule evaluation, non-destructive guard checks. | Must not print directly to stdout/stderr or call `typer.Exit`. |
| **Domain Layer** | `nxgen_qa.models` | Pydantic v2 schemas, enums, validators, serialization contracts. | Must not perform filesystem or DB I/O. |
| **Storage Layer** | `nxgen_qa.storage` | SQLite connection management, schema migrations, parameterized CRUD repositories. | Must not depend on Typer or Rich. |
| **Core Layer** | `nxgen_qa.core` | Custom exceptions, structured logging, SHA-256 streaming hash utilities, path normalization & symlink safety. | No upward imports. |

---

## 3. Data & Execution Flow

### 3.1 Workspace Initialization & Configuration Resolution

```mermaid
flowchart LR
    Init["nxgen-qa init"] --> Dir[".nxgen-qa/ created"]
    Dir --> ConfigFile["nxgen-qa.toml created"]
    Dir --> DBInit["qa.db schema v1 initialized"]
    Dir --> LogDir[".nxgen-qa/logs/ created"]
```

Configuration precedence (highest to lowest):
1. Explicit CLI flags (e.g., `--config`, `--db`, `--log-level`).
2. Environment variables (`NXGEN_QA_*`).
3. Project config file (`nxgen-qa.toml` in project root or parent search).
4. Built-in Pydantic defaults.

### 3.2 Standard Command Execution Lifecycle

1. CLI parses arguments and builds a runtime context (`ProjectContext`: root path, resolved config, logger, DB path).
2. Structured logging initializes (console level via RichHandler; optional rotating file log under `.nxgen-qa/logs/nxgen-qa.log`).
3. CLI invokes the target service method with validated Pydantic inputs.
4. Service executes inside a deterministic SQLite transaction (for writes) or read-only snapshot (for reads).
5. On domain/validation/IO error, service raises a typed subclass of `NxGenQAError` with error code and actionable remediation hint.
6. CLI formats output (Rich human-readable view or `--json` structured payload) and exits with a standardized exit code.

---

## 4. Standardized Exit Codes

| Code | Name | Meaning |
| --- | --- | --- |
| `0` | `OK` | Operation succeeded; all verifications passed. |
| `1` | `ERROR` | Unexpected runtime or I/O error. |
| `2` | `USAGE_ERROR` | Invalid CLI arguments or configuration schema error. |
| `3` | `VERIFICATION_FAILED` | Integrity mismatch, backup discrepancy, or checkpoint verification failure. |
| `4` | `RELEASE_BLOCKED` | Release readiness evaluation found one or more failing blockers. |
| `5` | `NOT_FOUND` | Requested test case, checkpoint, manifest, or project workspace not found. |
| `6` | `CONFLICT` | Target already exists and `--overwrite`/`--force` was not provided. |

---

## 5. SQLite Schema Overview (Schema Version 1)

SQLite is configured with `PRAGMA foreign_keys = ON;`, `PRAGMA journal_mode = WAL;` (graceful fallback on restricted filesystems), and `PRAGMA busy_timeout = 5000;`. All schema creation and future upgrades are tracked in `schema_migrations`.

```mermaid
erDiagram
    SCHEMA_MIGRATIONS {
        int version PK
        text applied_at
        text description
    }
    TEST_CASES {
        text id PK
        text title
        text description
        text module
        text priority
        text status
        text preconditions
        text steps_json
        text expected_result
        text actual_result
        text tags_json
        text assignee
        text defect_ref
        text created_at
        text updated_at
        text executed_at
    }
    TEST_RUN_HISTORY {
        int id PK
        text test_case_id FK
        text previous_status
        text new_status
        text notes
        text changed_at
    }
    MANIFESTS {
        text id PK
        text name
        text root_path
        text manifest_path
        int file_count
        int total_bytes
        text created_at
    }
    BACKUP_VERIFICATIONS {
        text id PK
        text source_path
        text backup_path
        text status
        int matched_count
        int missing_count
        int mismatched_count
        int extra_count
        text details_json
        text verified_at
    }
    CHECKPOINTS {
        text id PK
        text label
        text description
        text root_path
        text manifest_path
        text git_commit
        int file_count
        int total_bytes
        text created_at
    }
    RELEASE_EVALUATIONS {
        text id PK
        text version
        text status
        int blockers_count
        int warnings_count
        text criteria_json
        text evaluated_at
    }

    TEST_CASES ||--o{ TEST_RUN_HISTORY : "tracks"
```

---

## 6. Cross-Platform & Security Design

- **Path Handling:** All stored relative paths use POSIX forward slashes (`/`) regardless of OS; restored/opened paths are converted back via `pathlib.Path`. Case-sensitivity differences between Windows/macOS and Linux are explicitly checked during manifest and backup comparison.
- **Large File Hashing:** SHA-256 hashing uses streaming `64 KiB` (configurable) chunks to keep memory usage constant on large archives.
- **Symlink & Path Traversal Safety:** Manifest and backup scanners refuse to follow symlinks outside the configured root directory by default, and validate relative paths against `..` traversal segments.
- **Ignore Patterns:** Standard fnmatch/glob exclusion patterns (e.g., `.git/**`, `.nxgen-qa/**`, `__pycache__/**`, `*.pyc`, `.venv/**`) prevent recursive self-hashing.
- **No Hardcoded Secrets:** Configuration and environment loading contain zero embedded credentials, API keys, or tokens.
- **HTML Escaping:** Jinja2 `autoescape=select_autoescape(["html", "xml"])` is strictly enabled to prevent XSS in generated HTML reports when test titles/descriptions contain special characters.

---

## 7. CLI Command Hierarchy

Root command: `nxgen-qa` (with `python -m nxgen_qa` entry point).

| Command Group | Subcommands |
| --- | --- |
| `nxgen-qa init` | Initialize workspace (`.nxgen-qa/`, `nxgen-qa.toml`, SQLite DB) |
| `nxgen-qa config` | `show`, `validate`, `set`, `init` |
| `nxgen-qa test` | `add`, `list`, `show`, `update`, `status`, `import`, `export`, `delete`, `summary` |
| `nxgen-qa report` | `generate` (`--format csv\|json\|html\|all`) |
| `nxgen-qa integrity` | `create`, `verify`, `diff` |
| `nxgen-qa backup` | `verify`, `history` |
| `nxgen-qa checkpoint` | `create`, `list`, `show`, `verify`, `diff` |
| `nxgen-qa release` | `check`, `history`, `criteria` |
| `nxgen-qa dashboard` | Render terminal QA & release readiness dashboard |
| `nxgen-qa version` | Display toolkit version and environment diagnostics |
