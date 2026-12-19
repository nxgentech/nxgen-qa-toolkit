# CLI Reference

Root command: `nxgen-qa` (or `python -m nxgen_qa`).

## Global Options

| Option | Description |
| --- | --- |
| `--project-dir PATH` | Override workspace root directory. |
| `--config PATH` | Override `nxgen-qa.toml` path. |
| `--log-level TEXT` | Override log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| `--json` | Emit structured JSON output to stdout (logs routed to stderr at WARNING+). |
| `--quiet`, `-q` | Suppress console logging. |
| `--verbose`, `-v` | Enable DEBUG logging. |

## Commands

| Command | Summary |
| --- | --- |
| `nxgen-qa version` | Print toolkit version, Python runtime, and OS platform. |
| `nxgen-qa init [--name] [--version] [--overwrite]` | Initialize `.nxgen-qa/`, `nxgen-qa.toml`, and SQLite DB. |
| `nxgen-qa config show` | Print resolved TOML configuration. |
| `nxgen-qa config validate` | Validate configuration syntax and Pydantic schema. |
| `nxgen-qa config init [--overwrite]` | Write default `nxgen-qa.toml`. |
| `nxgen-qa config set SECTION.KEY VALUE` | Update a configuration setting. |
| `nxgen-qa test add --title ...` | Create a new test case. |
| `nxgen-qa test list [--status] [--priority] [--module] [--tag] [--search]` | List test cases with optional filters. |
| `nxgen-qa test show CASE_ID` | Display test case details and history. |
| `nxgen-qa test update CASE_ID [options]` | Update fields on a test case. |
| `nxgen-qa test status CASE_ID STATUS [--actual] [--notes] [--defect-ref]` | Transition status and append history. |
| `nxgen-qa test import FILE [--format] [--on-duplicate skip\|update\|error]` | Import test cases from CSV or JSON. |
| `nxgen-qa test export OUTPUT [--format] [--overwrite]` | Export test cases to CSV or JSON. |
| `nxgen-qa test delete CASE_ID --yes` | Permanently delete a test case (requires `--yes`). |
| `nxgen-qa test summary` | Display aggregated test statistics. |
| `nxgen-qa report generate [--format csv\|json\|html\|all] [--output DIR] [--name] [--include-history] [--overwrite]` | Generate QA reports. |
| `nxgen-qa integrity create ROOT [--output FILE] [--name] [--exclude] [--overwrite]` | Create a SHA-256 manifest. |
| `nxgen-qa integrity verify MANIFEST [--root DIR] [--ignore-extra]` | Verify a directory against a manifest. |
| `nxgen-qa integrity diff BASE TARGET` | Diff two SHA-256 manifests. |
| `nxgen-qa backup verify --source DIR --backup DIR [--allow-extra] [--size-only]` | Verify backup completeness and integrity (read-only). |
| `nxgen-qa backup history [--limit N]` | Show backup verification history. |
| `nxgen-qa checkpoint create LABEL [--root DIR] [--description] [--include-db]` | Create a named development checkpoint. |
| `nxgen-qa checkpoint list` | List saved checkpoints. |
| `nxgen-qa checkpoint show ID_OR_LABEL` | Show checkpoint metadata. |
| `nxgen-qa checkpoint verify ID_OR_LABEL [--root DIR] [--ignore-extra]` | Verify workspace against a checkpoint. |
| `nxgen-qa checkpoint diff FROM TO` | Diff two checkpoints. |
| `nxgen-qa release check [--version] [--strict] [--no-persist]` | Evaluate release readiness criteria. |
| `nxgen-qa release criteria` | Display active release criteria thresholds. |
| `nxgen-qa release history [--limit N]` | Show release evaluation history. |
| `nxgen-qa dashboard [--limit N]` | Display terminal QA & release readiness dashboard. |
