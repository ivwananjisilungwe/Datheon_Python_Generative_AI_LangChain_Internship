"""Secret masking for logs and error messages."""

import re

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"sk-[A-Za-z0-9_-]{8,}"), "sk-***"),
    (re.compile(r"AIza[A-Za-z0-9_-]{10,}"), "AIza***"),
    (re.compile(r"tvl_[A-Za-z0-9_-]{8,}"), "tvl_***"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "gh***"),
]


def mask_secret(value: str, visible: int = 0) -> str:
    """Mask a secret, optionally leaving a short visible prefix."""
    if not value:
        return ""
    if visible > 0 and len(value) > visible:
        return value[:visible] + "***"
    return "***"


def redact_text(text: str) -> str:
    """Replace anything that looks like an API key/token in ``text``."""
    redacted = text
    for pattern, replacement in _PATTERNS:
        redacted = pattern.sub(replacement, redacted)
    return redacted
