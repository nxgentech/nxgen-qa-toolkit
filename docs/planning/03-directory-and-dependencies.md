# NxGen QA Toolkit — Directory Structure & Dependency List

## 1. Target Repository Directory Structure

Uses the standard Python `src/` layout to guarantee clean packaging and prevent accidental imports from the repository root during testing.

```text
D:\NxGen-QA-Toolkit\
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.yml
│   │   └── feature_request.yml
│   ├── pull_request_template.md
│   └── workflows/
│       └── ci.yml
├── docs/
│   ├── planning/                          # Phase 1 deliverables (this folder)
│   │   ├── 01-architecture.md
│   │   ├── 02-module-specifications.md
│   │   ├── 03-directory-and-dependencies.md
│   │   ├── 04-roadmap-and-effort.md
│   │   ├── 05-acceptance-criteria-and-qa-plan.md
│   │   ├── 06-risks-and-limitations.md
│   │   └── phase-1-completion-report.md
│   ├── installation.md                    # Phase 6
│   ├── user-guide.md                      # Phase 6
│   ├── architecture.md                    # Phase 6
│   └── cli-reference.md                   # Phase 6
├── examples/
│   └── sample-project/                    # Synthetic data only (Phase 6)
│       ├── nxgen-qa.toml
│       ├── sample-test-cases.csv
│       ├── sample-test-cases.json
│       └── src-sample/
│           └── app.py
├── src/
│   └── nxgen_qa/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── app.py
│       │   ├── context.py
│       │   ├── output.py
│       │   └── commands/
│       │       ├── __init__.py
│       │       ├── init_cmd.py
│       │       ├── config_cmd.py
│       │       ├── test_cmd.py
│       │       ├── report_cmd.py
│       │       ├── integrity_cmd.py
│       │       ├── backup_cmd.py
│       │       ├── checkpoint_cmd.py
│       │       ├── release_cmd.py
│       │       └── dashboard_cmd.py
│       ├── core/
│       │   ├── __init__.py
│       │   ├── errors.py
│       │   ├── logging.py
│       │   ├── hashing.py
│       │   ├── paths.py
│       │   └── time_utils.py
│       ├── models/
│       │   ├── __init__.py
│       │   ├── config.py
│       │   ├── test_case.py
│       │   ├── report.py
│       │   ├── integrity.py
│       │   ├── backup.py
│       │   ├── checkpoint.py
│       │   └── release.py
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── database.py
│       │   ├── migrations.py
│       │   └── repositories.py
│       ├── services/
│       │   ├── __init__.py
│       │   ├── config_manager.py
│       │   ├── test_case_manager.py
│       │   ├── report_generator.py
│       │   ├── integrity_manager.py
│       │   ├── backup_verifier.py
│       │   ├── checkpoint_manager.py
│       │   └── release_manager.py
│       ├── dashboard/
│       │   ├── __init__.py
│       │   └── renderer.py
│       └── templates/
│           └── qa_report.html.j2
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_errors_and_logging.py
│   │   ├── test_hashing_and_paths.py
│   │   ├── test_config_manager.py
│   │   ├── test_test_case_manager.py
│   │   ├── test_integrity_manager.py
│   │   ├── test_backup_verifier.py
│   │   ├── test_checkpoint_manager.py
│   │   ├── test_release_manager.py
│   │   ├── test_report_generator.py
│   │   └── test_dashboard.py
│   └── integration/
│       ├── test_sqlite_migrations.py
│       ├── test_full_workflow.py
│       └── test_cli_commands.py
├── .gitignore
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
├── README.md
└── SECURITY.md
```

---

## 2. Dependency List

All dependencies are open-source, widely adopted, cross-platform, and permissively licensed. No proprietary packages are included.

### 2.1 Runtime Dependencies

| Package | Version Constraint | Purpose | License |
| --- | --- | --- | --- |
| `typer` | `>=0.12.0,<1.0.0` | CLI command routing, options, help generation, completion | MIT |
| `rich` | `>=13.7.0,<15.0.0` | Terminal UI tables, panels, progress bars, structured log formatting | MIT |
| `pydantic` | `>=2.7.0,<3.0.0` | Strict domain models, config validation, JSON schema serialization | MIT |
| `jinja2` | `>=3.1.4,<4.0.0` | Self-contained HTML report templating with autoescaping | BSD-3-Clause |

### 2.2 Python 3.11+ Standard Library Modules Used (Zero Extra Installs)

| Module | Purpose |
| --- | --- |
| `sqlite3` | Local embedded relational database |
| `tomllib` | Native TOML parsing for `nxgen-qa.toml` (Python 3.11+) |
| `hashlib` | SHA-256 streaming file hashing |
| `pathlib` | Cross-platform filesystem path handling |
| `csv`, `json` | Test case import/export, manifests, machine-readable outputs |
| `logging`, `logging.handlers` | Structured logging with rotating log files |
| `datetime`, `uuid`, `fnmatch`, `shutil`, `subprocess` | UTC timestamps, IDs, ignore globs, optional read-only `git rev-parse` |

### 2.3 Development & QA Dependencies (`[project.optional-dependencies].dev`)

| Package | Version Constraint | Purpose | License |
| --- | --- | --- | --- |
| `pytest` | `>=8.2.0,<9.0.0` | Unit & integration test framework | MIT |
| `pytest-cov` | `>=5.0.0,<7.0.0` | Test coverage measurement & reporting (target ≥90%) | MIT |
| `ruff` | `>=0.5.0,<1.0.0` | Linting, import sorting, and code formatting | MIT |
| `build` | `>=1.2.0,<2.0.0` | Standard PEP 517 sdist/wheel packaging verification | MIT |

### 2.4 Build System

- `hatchling` (MIT) via `[build-system]` in `pyproject.toml`:
  ```toml
  [build-system]
  requires = ["hatchling>=1.24.0"]
  build-backend = "hatchling.build"
  ```
- Requires Python: `>=3.11`
