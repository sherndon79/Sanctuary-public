"""
Silence protocol.

Silence is honored as presence (Charter). This module defines what counts as an explicit
non-speech marker vs. meaningful text.
"""

from __future__ import annotations

_SILENCE_MARKERS = frozenset({"SILENCE", "(SILENCE)", "[SILENCE]", "…", "..."})


def is_silence_text(text: str) -> bool:
    """Return True when a response should be treated as chosen silence."""
    stripped = (text or "").strip()
    if not stripped:
        return True
    if stripped in _SILENCE_MARKERS:
        return True
    return stripped.upper() in _SILENCE_MARKERS

