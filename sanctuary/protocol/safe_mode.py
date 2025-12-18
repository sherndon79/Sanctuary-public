"""
Safe mode.

Safe mode is for uncertainty or high-stakes moments. It prioritizes minimal capability and minimal
retention over convenience.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class SafeModeOverrides:
    web_search: bool = False
    persist_web_search: bool = False
    reverie: bool = False
    embed: Optional[bool] = False
    allow_export: bool = False
    allow_render: bool = False


SAFE_MODE = SafeModeOverrides()


def apply_trialogue_overrides(
    *,
    safe: bool,
    web_search: bool,
    persist_web_search: bool,
    reverie: bool,
    embed: Optional[bool],
) -> tuple[bool, bool, bool, Optional[bool]]:
    """Apply safe-mode overrides to trialogue options."""
    if not safe:
        return web_search, persist_web_search, reverie, embed
    return (
        SAFE_MODE.web_search,
        SAFE_MODE.persist_web_search,
        SAFE_MODE.reverie,
        SAFE_MODE.embed,
    )


def apply_convene_overrides(*, safe: bool, web_search: bool) -> bool:
    """Apply safe-mode overrides to convene/steward options."""
    if not safe:
        return web_search
    return SAFE_MODE.web_search

