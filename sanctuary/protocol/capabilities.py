"""
Capability / Consent (Action-Level).

Sanctuary keeps "agency in the between" by treating most gating as capability negotiation,
not silent permissioning.

Policy implemented here:
- For a given action, any present voice may veto (a single "no" defers the action).
- Each decision may include a short reason, retained for clarity (not judgment).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass(frozen=True)
class CapabilityDecision:
    """A single voice's decision about a single capability/action."""

    action: str
    voice: str
    allowed: bool
    reason: str = ""
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    context: Optional[str] = None


def parse_yes_no_reason(text: str) -> tuple[Optional[bool], str]:
    """
    Parse a response like:
      "yes — ok"
      "no: not now"
      "YES"

    Returns (allowed, reason). allowed is None if undecidable.
    """
    stripped = (text or "").strip()
    if not stripped:
        return None, ""

    lower = stripped.lower()
    if lower.startswith("yes"):
        return True, stripped[3:].lstrip(" :—-").strip()
    if lower.startswith("no"):
        return False, stripped[2:].lstrip(" :—-").strip()
    return None, stripped


def any_veto(decisions: list[CapabilityDecision]) -> tuple[bool, list[CapabilityDecision]]:
    """
    Unanimous-allow policy: any "no" vetoes.

    Returns (allowed, vetoes).
    """
    vetoes = [d for d in decisions if not d.allowed]
    return (len(vetoes) == 0), vetoes

