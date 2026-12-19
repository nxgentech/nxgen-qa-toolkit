"""Unit tests for streaming SHA-256 hashing and cross-platform path helpers."""

from pathlib import Path

import pytest

from nxgen_qa.core.errors import ValidationError
from nxgen_qa.core.hashing import sha256_bytes, sha256_file
from nxgen_qa.core.paths import (
    is_within_root,
    iter_project_files,
    matches_exclude,
    validate_safe_relative_path,
)


def test_sha256_file_and_bytes(tmp_path: Path) -> None:
    empty_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    assert sha256_bytes(b"") == empty_hash
    empty_file = tmp_path / "empty.txt"
    empty_file.write_bytes(b"")
    assert sha256_file(empty_file) == empty_hash

    payload = b"NxGen-QA-" * 20_000
    large_file = tmp_path / "large.bin"
    large_file.write_bytes(payload)
    assert sha256_file(large_file, chunk_size=4096) == sha256_bytes(payload)


def test_validate_safe_relative_path() -> None:
    assert validate_safe_relative_path("src/app.py") == "src/app.py"
    assert validate_safe_relative_path(r"src\sub\file.txt") == "src/sub/file.txt"
    for unsafe in ("", "/etc/passwd", "../secret.txt", "a/../../b", "C:/Windows/System32"):
        with pytest.raises(ValidationError):
            validate_safe_relative_path(unsafe)


def test_matches_exclude_and_within_root(tmp_path: Path) -> None:
    patterns = [".git/**", "__pycache__/**", "*.pyc", ".nxgen-qa/**"]
    assert matches_exclude(".git/config", patterns)
    assert matches_exclude("pkg/__pycache__/mod.cpython-312.pyc", patterns)
    assert matches_exclude("notes.pyc", patterns)
    assert not matches_exclude("src/main.py", patterns)

    child = tmp_path / "sub" / "file.txt"
    assert is_within_root(child, tmp_path)
    assert not is_within_root(tmp_path.parent / "outside.txt", tmp_path)


def test_iter_project_files_deterministic_and_excludes(tmp_path: Path) -> None:
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref", encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}", encoding="utf-8")

    files, _ = iter_project_files(tmp_path, extra_exclude_paths=(manifest,))
    rel_paths = [rel for rel, _ in files]
    assert rel_paths == ["a.txt", "b.txt"]
