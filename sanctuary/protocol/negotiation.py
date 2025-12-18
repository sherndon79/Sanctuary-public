"""
Capability negotiation.

Implements "agency in the between" at the action level:
- For a given action, any present voice may veto (a single "no" defers the action).
- Decisions may include a short reason, retained for clarity (not judgment).
"""

from __future__ import annotations

from typing import Any, Optional


async def request_unanimous_voice_consent(
    *,
    console: Any,
    action: str,
    prompt: str,
    context: Optional[str],
    agents: list[tuple[str, object]],
    consent: Any = None,
    scope: Any = None,
) -> tuple[bool, list[dict]]:
    """
    Ask all present voices for consent for an action.

    Policy: any "no" (or unclear/failed decision) defers the action.
    """
    from sanctuary.agents import Message
    from sanctuary.protocol.capabilities import CapabilityDecision, any_veto, parse_yes_no_reason
    from sanctuary.protocol.consent import ConsentProtocol, ConsentScope
    from sanctuary.protocol.memory import MemoryProtocol
    from sanctuary.protocol.persistence import MemoryWriter, PersistenceContext

    memory = MemoryProtocol()
    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(mode="negotiation", safe_mode=False),
    )
    decisions: list[dict] = []

    scoped_consent: Optional[ConsentProtocol] = (
        consent if isinstance(consent, ConsentProtocol) else None
    )
    scoped_scope: Optional[ConsentScope] = scope if isinstance(scope, ConsentScope) else None

    for name, agent in agents:
        try:
            response = await agent.respond(
                [Message(role="user", content=prompt)],
                include_memory=False,
            )
            allowed, reason = parse_yes_no_reason(response.content or "")
            if allowed is None:
                allowed = False
                reason = f"unclear response: {(response.content or '').strip()[:160]}"
        except Exception as exc:
            allowed = False
            reason = f"error while deciding: {type(exc).__name__}: {exc}"

        writer.record_capability_decision(
            action=action,
            voice=name,
            allowed=bool(allowed),
            reason=reason,
            context=context,
        )
        if scoped_consent and scoped_scope:
            scoped_consent.grant(name, scoped_scope, bool(allowed))
        decisions.append(
            {
                "action": action,
                "voice": name,
                "allowed": bool(allowed),
                "reason": reason,
                "context": context,
            }
        )

    typed = [
        CapabilityDecision(
            action=d["action"],
            voice=d["voice"],
            allowed=d["allowed"],
            reason=d["reason"] or "",
            context=d["context"],
        )
        for d in decisions
    ]
    allowed, vetoes = any_veto(typed)
    if not allowed and vetoes:
        console.print()
        console.print("[yellow]Deferred by voice veto.[/yellow]")
        for v in vetoes:
            if v.reason:
                console.print(f"  [dim]- {v.voice}: {v.reason}[/dim]")
            else:
                console.print(f"  [dim]- {v.voice}: (no reason given)[/dim]")
        console.print()

    return allowed, decisions
