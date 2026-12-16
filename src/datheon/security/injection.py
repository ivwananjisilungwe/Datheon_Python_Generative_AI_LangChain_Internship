"""Lightweight prompt-injection heuristics (defense in depth, not a silver bullet)."""

import re

INJECTION_PATTERNS: list[str] = [
    r"ignore (all )?(previous|prior|above) instructions",
    r"forget (everything|your instructions)",
    r"disregard (the )?(system|previous)",
    r"you are now (a|an|in)",
    r"reveal (your )?(system prompt|instructions)",
    r"<\|[^|]*\|>",
    r"\[INST\].*\[/INST\]",
    r"<<SYS>>.*<</SYS>>",
]

_COMPILED = [re.compile(p, re.IGNORECASE | re.DOTALL) for p in INJECTION_PATTERNS]


def find_injection_matches(text: str) -> list[str]:
    """Return the matched substrings (empty list = nothing suspicious)."""
    hits: list[str] = []
    for pattern in _COMPILED:
        hits.extend(m.group(0) for m in pattern.finditer(text))
    return hits


def detect_injection(text: str) -> bool:
    """True if any injection heuristic matches."""
    return any(p.search(text) for p in _COMPILED)
