# Contributing to NxGen QA Toolkit

Thank you for your interest in contributing to NxGen QA Toolkit!

## Development Setup

1. Ensure Python **3.11+** (recommended: Python **3.12**) is installed.
2. Create an isolated virtual environment:
   ```bash
   python -m venv .venv
   # Activate it for your OS, then:
   pip install -e ".[dev]"
   ```
3. Run quality checks before submitting changes:
   ```bash
   ruff check src tests
   ruff format --check src tests
   pytest --cov=nxgen_qa --cov-branch --cov-report=term-missing
   ```

## Guidelines

- Follow the layered architecture (`cli/` → `services/` → `models/` / `storage/` / `core/`).
- Add type hints and concise docstrings to public functions and classes.
- Keep default operations non-destructive.
- Use synthetic data only in tests and examples.
- Include unit or integration tests for new features or bug fixes.
- Do not introduce proprietary dependencies or hardcoded credentials.

## Pull Request Checklist

- Tests pass locally.
- `ruff check` and `ruff format --check` pass cleanly.
- Documentation (`docs/`, `README.md`, `CHANGELOG.md`) is updated if behavior changed.
- No fabricated metrics, screenshots, or unverified claims.
