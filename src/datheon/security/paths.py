"""Path traversal prevention: resolve + containment check against PERMITTED_DIRS."""

from pathlib import Path


def resolve_safe_path(user_path: str | Path, permitted_dirs: list[Path]) -> Path:
    """Resolve ``user_path`` and ensure it lies inside a permitted directory.

    Symlinks are resolved before the check, so ``dir/link -> /etc`` style
    escapes are rejected too.

    Raises:
        PermissionError: if the resolved path is outside every permitted dir.
        FileNotFoundError: if the resolved path does not exist.
    """
    requested = Path(user_path).resolve()
    permitted = [Path(d).resolve() for d in permitted_dirs]
    for base in permitted:
        try:
            requested.relative_to(base)
        except ValueError:
            continue
        if not requested.exists():
            raise FileNotFoundError(f"Path does not exist: {requested}")
        return requested
    raise PermissionError(
        f"Path {user_path!r} is outside the permitted directories"
    )


def is_within_permitted(user_path: str | Path, permitted_dirs: list[Path]) -> bool:
    """Non-raising containment check (path need not exist)."""
    requested = Path(user_path).resolve()
    return any(
        requested == Path(d).resolve() or Path(d).resolve() in requested.parents
        for d in permitted_dirs
    )
