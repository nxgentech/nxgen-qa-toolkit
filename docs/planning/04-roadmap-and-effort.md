# NxGen QA Toolkit — Development Roadmap & Effort Estimates

## 1. Eight-Phase Development Roadmap

| Phase | Name | Primary Deliverables | Exit Gate |
| --- | --- | --- | --- |
| **Phase 1** | Architecture & Implementation Planning | Architecture, module specs, directory tree, dependencies, roadmap, QA plan, risks, completion report | Product Owner approval (current phase) |
| **Phase 2** | Core Project Scaffolding | `pyproject.toml`, `src/nxgen_qa/` package skeleton, `core/` (errors, logging, hashing, paths), `storage/` (SQLite + migrations), basic `cli/app.py`, `LICENSE`, `.gitignore` | Editable install succeeds; `ruff check` & smoke test pass |
| **Phase 3** | Module Implementation | Services + models for Config, Test Case Manager, Integrity Manager, Backup Verifier, Checkpoint Manager, Release Manager, Report Generator (CSV/JSON/HTML), Dashboard | All 10 modules implemented with type hints & docstrings |
| **Phase 4** | Integration | Wire all CLI command groups, `--json` output mode, standardized exit codes, `nxgen-qa init` & `dashboard` end-to-end flow | Full end-to-end CLI workflow runs cleanly |
| **Phase 5** | Automated Testing | Comprehensive unit & integration suites, CLI tests, coverage run (`pytest --cov`), cross-platform checks (CI matrix) | All tests pass; actual measured coverage reported (target ≥90%) |
| **Phase 6** | Documentation | `README.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `CHANGELOG.md`, `SECURITY.md`, install/user/architecture/CLI guides, synthetic example project, GitHub templates & CI workflow | Docs match actual CLI flags and verified outputs |
| **Phase 7** | Independent QA Handover | Reproducible test instructions, wheel/sdist build verification, measured coverage & ruff reports, known-limitations summary | Independent QA sign-off |
| **Phase 8** | Release Preparation | Version `1.0.0` metadata check, changelog finalization, release checklist (no push/publish without explicit Product Owner approval) | Product Owner release approval |

---

## 2. Estimated Implementation Effort

> **Note:** Estimates below are planning ranges for a single senior Python developer / agent session working with Python 3.11+ available. They are not commitments or historical metrics.

| Phase | Estimated Effort | Complexity | Key Drivers |
| --- | --- | --- | --- |
| Phase 1: Planning & Architecture | 1.5–2 hrs *(complete)* | Medium | Spec clarity, schema & risk modeling |
| Phase 2: Core Scaffolding | 2–3 hrs | Low–Medium | `pyproject.toml`, SQLite migrations, error/log/hash core |
| Phase 3: Module Implementation | 8–12 hrs | High | 10 modules, Pydantic schemas, HTML template, edge cases |
| Phase 4: Integration | 2–3 hrs | Medium | CLI wiring, Rich rendering, `--json` & exit codes |
| Phase 5: Automated Testing | 4–6 hrs | Medium–High | Edge cases, cross-platform path tests, ≥90% coverage |
| Phase 6: Documentation & Templates | 3–4 hrs | Low–Medium | Guides, synthetic example, GitHub CI/templates |
| Phase 7: Independent QA Handover | 1.5–2 hrs | Low–Medium | Clean packaging build, verification bundle |
| Phase 8: Release Preparation | 1–1.5 hrs | Low | Final checks, changelog, owner sign-off |
| **Total (Phases 1–8)** | **23–33.5 hrs** | — | — |

---

## 3. Prerequisite Before Phase 2

1. **Product Owner Approval** of Phase 1 planning documents.
2. **Python 3.11+ Runtime Decision:** Only Python `3.10.1` is currently installed on this workstation (see `06-risks-and-limitations.md`). Before Phase 2 implementation/testing begins, confirm whether Python 3.11+ will be installed/provided, or whether target compatibility should be temporarily evaluated for 3.10+ (`tomli` fallback).
