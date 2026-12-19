"""Cross-platform path normalization, symlink safety, and ignore-pattern matching."""

import fnmatch
import os
from collections.abc import Iterable
from pathlib import Path

from nxgen_qa.core.errors import ValidationError

DEFAULT_EXCLUDE_PATTERNS: tuple[str, ...] = (
    ".git/**",
    ".git",
    ".nxgen-qa/**",
    ".nxgen-qa",
    ".venv/**",
    ".venv",
    "__pycache__/**",
    "*.pyc",
    "*.pyo",
    ".pytest_cache/**",
    ".ruff_cache/**",
    "*.egg-info/**",
)


def to_posix_rel(path: Path, root: Path) -> str:
    """Return a POSIX-normalized relative path from ``root`` to ``path``."""
    return path.relative_to(root).as_posix()


def validate_safe_relative_path(rel_path: str) -> str:
    """Reject absolute paths and ``..`` traversal segments in manifest entries."""
    normalized = rel_path.replace("\\", "/")
    if not normalized or normalized.startswith("/"):
        raise ValidationError(f"Unsafe relative path: {rel_path!r}")
    parts = normalized.split("/")
    if ".." in parts:
        raise ValidationError(f"Path traversal detected in entry: {rel_path!r}")
    # Reject Windows drive letters like C:/foo
    if len(parts[0]) == 2 and parts[0][1] == ":" and parts[0][0].isalpha():
        raise ValidationError(f"Drive-prefixed path is not allowed: {rel_path!r}")
    return normalized


def is_within_root(candidate: Path, root: Path) -> bool:
    """Return True if ``candidate`` resolves inside ``root``."""
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def matches_exclude(rel_posix: str, patterns: Iterable[str]) -> bool:
    """Return True if ``rel_posix`` matches any glob exclusion pattern."""
    basename = rel_posix.rsplit("/", maxsplit=1)[-1]
    for pattern in patterns:
        norm_pat = pattern.replace("\\", "/")
        if norm_pat.startswith("./"):
            norm_pat = norm_pat[2:]
        if fnmatch.fnmatch(rel_posix, norm_pat):
            return True
        if fnmatch.fnmatch(basename, norm_pat):
            return True
        if norm_pat.endswith("/**"):
            prefix = norm_pat[:-3]
            if rel_posix == prefix or rel_posix.startswith(prefix + "/"):
                return True
    return False


def iter_project_files(
    root: Path,
    exclude_patterns: Iterable[str] | None = None,
    *,
    follow_symlinks: bool = False,
    extra_exclude_paths: Iterable[Path] = (),
) -> tuple[list[tuple[str, Path]], list[str]]:
    """Walk ``root`` deterministically and return ``(files, warnings)``.

    Each item in ``files`` is ``(posix_relative_path, absolute_path)`` sorted by
    relative path. Symlinks escaping ``root`` are always skipped with a warning.
    """
    resolved_root = root.resolve()
    patterns = list(exclude_patterns if exclude_patterns is not None else DEFAULT_EXCLUDE_PATTERNS)
    excluded_abs = {p.resolve() for p in extra_exclude_paths}
    collected: list[tuple[str, Path]] = []
    warnings: list[str] = []

    for dirpath, dirnames, filenames in os.walk(resolved_root, followlinks=follow_symlinks):
        current_dir = Path(dirpath)

        # Prune excluded directories in-place for efficiency
        kept_dirs: list[str] = []
        for dirname in sorted(dirnames):
            candidate_dir = current_dir / dirname
            rel_dir = to_posix_rel(candidate_dir, resolved_root)
            if matches_exclude(rel_dir, patterns) or matches_exclude(rel_dir + "/", patterns):
                continue
            if candidate_dir.is_symlink() and not follow_symlinks:
                warnings.append(f"Skipped symlink directory: {rel_dir}")
                continue
            if candidate_dir.is_symlink() and not is_within_root(candidate_dir, resolved_root):
                warnings.append(f"Skipped out-of-root symlink directory: {rel_dir}")
                continue
            kept_dirs.append(dirname)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            candidate = current_dir / filename
            rel_posix = to_posix_rel(candidate, resolved_root)
            if matches_exclude(rel_posix, patterns):
                continue
            if candidate.resolve() in excluded_abs:
                continue
            if candidate.is_symlink():
                if not follow_symlinks:
                    warnings.append(f"Skipped symlink file: {rel_posix}")
                    continue
                if not is_within_root(candidate, resolved_root):
                    warnings.append(f"Skipped out-of-root symlink file: {rel_posix}")
                    continue
            collected.append((rel_posix, candidate))

    collected.sort(key=lambda item: item[0])
    return collected, warnings
