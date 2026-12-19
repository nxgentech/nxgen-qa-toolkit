# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `1.0.x` | Yes (current development release candidate) |

## Security Design Notes

- **No network calls or telemetry** during normal CLI execution.
- **No hardcoded credentials** or tokens.
- **Path traversal & symlink safety:** Manifest entries reject absolute paths, drive-prefixed paths, and `..` segments. Default directory scans do not follow symlinks outside the configured root.
- **XSS prevention:** HTML QA reports strictly enable Jinja2 autoescaping (`html`/`xml`).
- **Log redaction:** Common credential-like patterns (`api_key`, `token`, `secret`, `password`) are masked before writing to logs.
- **Non-destructive defaults:** Verification commands are read-only; overwrite/delete actions require explicit flags (`--overwrite`, `--yes`).

## Reporting a Vulnerability

Please do not open public issues for suspected security vulnerabilities. Report vulnerabilities privately to the NxGen Tech maintainers via GitHub Security Advisories on the repository:

<https://github.com/nxgentech/nxgen-qa-toolkit/security/advisories>

Include reproduction steps, affected version, OS/Python version, and potential impact. We will acknowledge receipt and coordinate remediation as promptly as practical.
