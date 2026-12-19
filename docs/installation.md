# Installation Guide

## Prerequisites

- **Python 3.11 or 3.12** (Python 3.12 recommended).
- No Git or external database installation is required.

## Install from Source (Isolated Virtual Environment)

### Windows (PowerShell)

```powershell
cd D:\NxGen-QA-Toolkit
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\nxgen-qa.exe version
```

### Linux / macOS

```bash
cd /path/to/NxGen-QA-Toolkit
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
nxgen-qa version
```

## Module Runner Alternative

You can always invoke the CLI via Python without relying on script PATH entries:

```bash
python -m nxgen_qa version
```

## Verify Installation

```bash
nxgen-qa --json version
pytest
```
