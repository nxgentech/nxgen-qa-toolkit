# NxGen QA Toolkit — Risks & Limitations

## 1. Verified Environment Findings (Observed on 2026-12-20)

| Finding | Observed Value | Impact | Action Required |
| --- | --- | --- | --- |
| **Python Version Mismatch** | `C:\Python310\python.exe` (Python `3.10.1`) is the only installed Python runtime detected via `py -0p`. | Required stack specifies **Python 3.11+** (needed for stdlib `tomllib` and modern typing). Cannot run/verify Python 3.11+ locally yet. | Product Owner to decide: (a) install Python 3.11+ locally, or (b) approve supporting Python 3.10+ with `tomli` fallback dependency. |
| **Git Not Installed** | `git` command not found on PATH. | Cannot initialize local git repo or run local `git` commit checks. Per mandatory restrictions, Git will **not** be installed without owner approval. | Checkpoint Manager gracefully sets `git_commit = None` when `git` is absent. |
| **`uv` Not Installed** | `uv` command not found on PATH. | Standard `python -m venv` / `pip` will be used unless `uv` is installed later. | No blocker once target Python runtime is confirmed. |
| **Workspace Empty** | `D:\NxGen-QA-Toolkit` had no files prior to Phase 1 planning. | Clean greenfield repository; zero migration risk. | Ready for Phase 2 upon approval. |

---

## 2. Project Risks & Mitigations

| ID | Risk | Likelihood | Severity | Mitigation |
| --- | --- | --- | --- | --- |
| **R-01** | Python 3.10.1 vs. 3.11+ runtime mismatch delays local verification | High | High | Resolve before Phase 2 starts; keep code compatible with 3.11+ (or add `tomli; python_version < '3.11'` only if owner approves). |
| **R-02** | Cross-platform path & case-sensitivity mismatches (Windows NTFS vs. Linux ext4) | Medium | High | Normalize manifest paths to POSIX `/`, explicitly test case-only collisions, avoid OS-specific commands. |
| **R-03** | Symlink loops or path-traversal reads during directory hashing | Low | High | Default `follow_symlinks = false`; validate resolved paths stay inside root directory. |
| **R-04** | Self-hashing recursion (`.nxgen-qa/` or output manifest included in scan) | Medium | Medium | Default exclude patterns include `.nxgen-qa/**`, `.git/**`, `__pycache__/**`, and dynamically exclude the target manifest output path. |
| **R-05** | Slow hashing on very large backup trees | Medium | Medium | Streaming `64 KiB` SHA-256 reads; optional fast size+mtime pre-check only if explicitly requested (default remains full SHA-256 verification for integrity). |
| **R-06** | SQLite `WAL` mode issues on certain network/synced filesystems | Low | Medium | Catch `sqlite3.OperationalError` on WAL pragma and fall back cleanly to `DELETE` journal mode with warning log. |
| **R-07** | HTML report XSS via untrusted test descriptions | Low | Medium | Enforce Jinja2 `autoescape=True` and add explicit escaping unit tests. |
| **R-08** | Scope creep before v1.0.0 release | Medium | Medium | Keep v1.0.0 strictly focused on the 10 required modules and local CLI workflow; defer GUI/cloud/remote sync. |

---

## 3. Known v1.0.0 Scope Limitations

1. **Local-Only CLI Toolkit:** No web server, SaaS backend, cloud sync, or real-time multi-user collaboration in v1.0.0.
2. **File-System Checkpoints (Metadata + Manifests):** Checkpoints store immutable SHA-256 manifests and metadata (plus optional DB copy), **not** full duplicate archives of source directories, to stay lightweight and non-destructive.
3. **No Built-In Encryption or Code Signing:** SHA-256 manifests verify integrity against accidental corruption or drift, not cryptographic authenticity against an adversary who can also edit the manifest file.
4. **No Automatic Backup Creation/Restoration:** v1.0.0 verifies backup completeness and integrity; it does not overwrite or restore user directories.
5. **No Automated GitHub Publishing:** Per project rules, publishing, pushing, and release tagging remain manual owner-approved actions.
