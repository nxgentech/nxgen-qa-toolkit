# User Guide

## 1. Initialize a Project Workspace

```bash
nxgen-qa init --name "Sample App" --version "1.0.0"
```

This creates:
- `nxgen-qa.toml` (project configuration)
- `.nxgen-qa/qa.db` (local SQLite database, schema v1)
- `.nxgen-qa/logs/` and `.nxgen-qa/checkpoints/`

Re-running `nxgen-qa init` is non-destructive and preserves your existing `nxgen-qa.toml` unless `--overwrite` is passed.

## 2. Manage Test Cases

```bash
# Add a test case
nxgen-qa test add --title "User login succeeds" --module auth --priority critical

# Import from CSV or JSON (supports --on-duplicate skip|update|error)
nxgen-qa test import examples/sample-project/sample-test-cases.csv

# Update status and record execution history
nxgen-qa test status TC-0001 passed --actual "HTTP 200" --notes "Verified locally"

# Filter and inspect
nxgen-qa test list --status passed --module auth
nxgen-qa test summary

# Export
nxgen-qa test export exports/test-cases.json
```

## 3. Generate & Verify SHA-256 Manifests

```bash
nxgen-qa integrity create ./src --output manifest.sha256.json --name "release-src"
nxgen-qa integrity verify manifest.sha256.json --root ./src
nxgen-qa integrity diff baseline.json current.json
```

## 4. Verify Backups (Read-Only)

```bash
nxgen-qa backup verify --source ./data --backup ./backups/data-2026-12-20
nxgen-qa backup history
```

Use `--allow-extra` if the backup directory intentionally retains extra files.

## 5. Development Checkpoints

```bash
nxgen-qa checkpoint create pre-release --root . --description "Before release QA" --include-db
nxgen-qa checkpoint list
nxgen-qa checkpoint verify pre-release
nxgen-qa checkpoint diff pre-release post-fix
```

If Git is installed and the directory is a Git repository, the HEAD commit hash is recorded automatically; otherwise `git_commit` is `null`.

## 6. Release Readiness Checks

```bash
nxgen-qa release criteria
nxgen-qa release check --version 1.0.0
nxgen-qa release check --strict   # treat warnings as blockers (exit code 4)
nxgen-qa release history
```

## 7. Generate Reports & View Dashboard

```bash
nxgen-qa report generate --format all --output reports
nxgen-qa dashboard
nxgen-qa --json dashboard
```
