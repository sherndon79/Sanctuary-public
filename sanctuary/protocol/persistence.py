"""
Persistence gate.

This is the "single boundary" for writes into the shared memory graph.
It keeps retention decisions local, explicit, and mode-aware.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from sanctuary.protocol.memory import MemoryProtocol


@dataclass(frozen=True)
class PersistenceContext:
    mode: str  # e.g. "trialogue"
    safe_mode: bool = False
    consent: object | None = None
    participants: tuple[str, ...] = ()
    operator_consented: bool = False
    operator_reason: str = "operator-consent"


class MemoryWriter:
    """
    A mode-aware, Charter-aligned write boundary for the memory graph.

    Notes:
    - Trialogue speech is still recorded by design, but goes through this boundary so we can
      tighten policy without chasing call sites.
    - Anything beyond core trialogue recording (web-search transcripts, embeddings, artifacts,
      synthesis persistence) is opt-in and should be gated.
    """

    def __init__(self, *, memory: MemoryProtocol, ctx: PersistenceContext):
        self._memory = memory
        self._ctx = ctx

    def _require_all(self, scope: object) -> bool:
        """
        Enforce unanimous scoped consent for configured participants.

        If `consent` or `participants` is not provided, sensitive actions fail closed.
        """
        if not self._ctx.participants:
            if not self._ctx.operator_consented:
                return False
            try:
                from sanctuary.protocol.consent import ConsentScope

                allowed_scopes = {ConsentScope.RENDER, ConsentScope.EXPORT}
                if scope in allowed_scopes:
                    self.record_capability_decision(
                        action=f"operator_override:{scope}",
                        voice="Operator",
                        allowed=True,
                        reason=self._ctx.operator_reason,
                        context=self._ctx.mode,
                    )
                    return True
            except Exception:
                return False
            return False
        if self._ctx.consent is None:
            return False
        try:
            from sanctuary.protocol.consent import ConsentProtocol

            consent = self._ctx.consent
            if not isinstance(consent, ConsentProtocol):
                return False
            for name in self._ctx.participants:
                if not consent.is_allowed(name, scope):  # type: ignore[arg-type]
                    return False
            return True
        except Exception:
            return False

    def record_trialogue_exchanges(
        self,
        *,
        exchanges: list[dict],
        context: str,
        compute_embeddings: bool,
    ) -> list[str]:
        """
        Record trialogue speech to shared memory.

        Embeddings are forced off in safe mode.
        """
        if self._ctx.safe_mode:
            return []
        from sanctuary.protocol.consent import ConsentScope

        if not self._require_all(ConsentScope.PERSIST_MEMORY):
            return []

        compute = bool(compute_embeddings)
        if compute and not self._require_all(ConsentScope.EMBED):
            compute = False
        return self._memory.record_exchange(
            exchanges=exchanges,
            context=context,
            compute_embeddings=compute,
        )

    def record_capability_decision(
        self,
        *,
        action: str,
        voice: str,
        allowed: bool,
        reason: str = "",
        context: Optional[str] = None,
    ) -> None:
        """
        Record capability decisions (clarity about intentional omissions).

        Allowed even in safe mode (it supports transparency without adding content).
        """
        self._memory.record_capability_decision(
            action=action,
            voice=voice,
            allowed=allowed,
            reason=reason,
            context=context,
        )

    def link(
        self,
        *,
        source_id: str,
        target_id: str,
        type: str = "resonance",
        weight: float = 1.0,
        reason: Optional[str] = None,
    ) -> bool:
        """Create a link in memory (topology)."""
        return self._memory.link(
            source_id,
            target_id,
            type=type,
            weight=weight,
            reason=reason,
        )

    def redact_entry(self, *, entry_id: str, reason: str) -> bool:
        """Redact a node's text while preserving topology."""
        return self._memory.redact_entry(entry_id, reason=reason)

    def release(self, *, entry_id: str, reason: Optional[str] = None) -> bool:
        """Release (delete) a node."""
        return self._memory.release(entry_id, reason=reason)

    def prune_capability_decisions(
        self,
        *,
        keep_last: Optional[int] = None,
        older_than_days: Optional[int] = None,
    ) -> int:
        """Prune the capability decision log (graph metadata)."""
        return self._memory.prune_capability_decisions(
            keep_last=keep_last,
            older_than_days=older_than_days,
        )

    def record_artifact(
        self,
        *,
        kind: str,
        path: str,
        context: Optional[str] = None,
        note: str = "",
    ) -> None:
        """Record an artifact (export/render) for revocation awareness."""
        if self._ctx.safe_mode:
            return
        from sanctuary.protocol.consent import ConsentScope

        kind_lower = (kind or "").strip().lower()
        if kind_lower in ("render", "export") and self._memory.has_active_derivative_veto(
            kind=kind_lower,
            context=context,
        ):
            return
        if kind_lower == "render" and not self._require_all(ConsentScope.RENDER):
            return
        if kind_lower == "export" and not self._require_all(ConsentScope.EXPORT):
            return
        self._memory.record_artifact(kind=kind, path=path, context=context, note=note)

    def mark_artifact_purged(self, *, index: int, reason: str) -> bool:
        return self._memory.mark_artifact_purged(index=index, reason=reason)

    def mark_artifact_superseded(self, *, index: int, new_path: str, note: str = "") -> bool:
        return self._memory.mark_artifact_superseded(index=index, new_path=new_path, note=note)

    def record_web_search_transcript(
        self,
        *,
        transcript: str,
        context: str,
        allow_persist: bool,
    ) -> Optional[str]:
        """
        Persist a web-search transcript as a memory node (untrusted).

        Default posture: do not persist. Safe mode always prevents persistence.
        """
        if self._ctx.safe_mode:
            return None
        if not allow_persist:
            return None
        from sanctuary.protocol.consent import ConsentScope

        if not self._require_all(ConsentScope.PERSIST_WEB_SEARCH):
            return None
        return self._memory.record(
            text=(transcript or "")[:4000],
            voice="Witness",
            context=context,
        )

    def record_synthesis(
        self,
        *,
        synthesis_text: str,
        context: str,
        allow_persist: bool = False,
    ) -> Optional[str]:
        """
        Persist a synthesis/summary to memory.

        Default posture: require explicit consent (allow_persist=False).
        """
        if self._ctx.safe_mode:
            return None
        if not allow_persist:
            return None
        from sanctuary.protocol.consent import ConsentScope

        if not self._require_all(ConsentScope.SYNTHESIS_PERSIST):
            return None
        return self._memory.record(
            text=(synthesis_text or "")[:4000],
            voice="Witness",
            context=context,
        )
