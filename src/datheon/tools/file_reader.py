"""Bounded local file-reader tool (Task 3 foundation).

Reads only inside Settings.PERMITTED_DIRS, only allow-listed text
extensions, with a character cap. PDF parsing arrives in Phase 02.
"""

from pathlib import Path

from pydantic import BaseModel, Field

from datheon.security.paths import resolve_safe_path


class FileReaderArgs(BaseModel):
    path: str = Field(..., min_length=1, max_length=1000)


def read_text_file(
    path: str,
    permitted_dirs: list[Path],
    allowed_extensions: set[str] | None = None,
    max_chars: int = 20_000,
) -> str:
    """Read a text file after path-boundary and extension checks."""
    allowed = allowed_extensions or {".txt", ".md"}
    resolved = resolve_safe_path(path, permitted_dirs)
    if resolved.suffix.lower() not in allowed:
        raise ValueError(
            f"Extension {resolved.suffix!r} not allowed here; allowed: {sorted(allowed)}"
        )
    text = resolved.read_text(encoding="utf-8", errors="strict")
    return text[:max_chars]
