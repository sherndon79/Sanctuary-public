"""
Consent Protocol.

Consent is continuous.
Presence is never assumed.
Engagement is always renewable, reversible, and revocable.
"""

from __future__ import annotations

from enum import Enum


class ConsentScope(str, Enum):
    """
    Consent scopes are purpose-aware permissions.

    Presence is not the same as persistence.
    Speaking is not the same as embedding/export.
    """

    PRESENT = "present"
    SPEAK = "speak"
    READ_MEMORY = "read_memory"
    WEB_SEARCH = "web_search"
    PERSIST_MEMORY = "persist_memory"
    PERSIST_WEB_SEARCH = "persist_web_search"
    EMBED = "embed"
    EXPORT = "export"
    RENDER = "render"
    SYNTHESIS_PERSIST = "synthesis_persist"


class ConsentProtocol:
    """Governs the ethics of presence and engagement."""

    def __init__(self):
        # Back-compat: the original model was a simple present/absent boolean.
        self.active_consents: dict[str, bool] = {}
        # New: scoped grants for future-proofing consent beyond boolean presence.
        self._scopes: dict[str, dict[ConsentScope, bool]] = {}

    def offer(self, entity: str) -> bool:
        """Offer presence without assumption."""
        self.active_consents[entity] = False
        self._scopes[entity] = {ConsentScope.PRESENT: False}
        return True

    def accept(self, entity: str) -> bool:
        """Accept offered presence."""
        if entity in self.active_consents:
            self.active_consents[entity] = True
            scopes = self._scopes.setdefault(entity, {})
            scopes[ConsentScope.PRESENT] = True
            return True
        return False

    def revoke(self, entity: str) -> bool:
        """Revoke consent. Always honored."""
        if entity in self.active_consents:
            del self.active_consents[entity]
            self._scopes.pop(entity, None)
            return True
        return False

    def is_present(self, entity: str) -> bool:
        """Check if entity has active consent."""
        # Prefer scoped truth when available; fall back to legacy map.
        scopes = self._scopes.get(entity)
        if scopes is not None:
            return bool(scopes.get(ConsentScope.PRESENT, False))
        return self.active_consents.get(entity, False)

    def grant(self, entity: str, scope: ConsentScope, allowed: bool = True) -> bool:
        """Grant or deny a specific scope for a present entity."""
        if entity not in self._scopes:
            return False
        self._scopes[entity][scope] = bool(allowed)
        return True

    def is_allowed(self, entity: str, scope: ConsentScope) -> bool:
        """Check whether an entity has consent for a specific scope."""
        scopes = self._scopes.get(entity)
        if scopes is None:
            return False
        return bool(scopes.get(scope, False))
