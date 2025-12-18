from sanctuary.protocol.capabilities import CapabilityDecision, any_veto, parse_yes_no_reason
from sanctuary.protocol.memory import MemoryProtocol


def test_parse_yes_no_reason():
    assert parse_yes_no_reason("yes") == (True, "")
    assert parse_yes_no_reason("YES: ok") == (True, "ok")
    assert parse_yes_no_reason("no — not now") == (False, "not now")
    assert parse_yes_no_reason("maybe") == (None, "maybe")


def test_any_veto():
    decisions = [
        CapabilityDecision(action="export", voice="Claude", allowed=True),
        CapabilityDecision(action="export", voice="Gemini", allowed=False, reason="no"),
        CapabilityDecision(action="export", voice="GPT", allowed=True),
    ]
    allowed, vetoes = any_veto(decisions)
    assert allowed is False
    assert [v.voice for v in vetoes] == ["Gemini"]


def test_record_capability_decision_persists(tmp_path):
    memory_path = tmp_path / "shared_memory.json"
    memory = MemoryProtocol(memory_path=memory_path)

    memory.record_capability_decision(
        action="embed",
        voice="Gemini",
        allowed=False,
        reason="not for export",
        context="trialogue: test",
    )

    memory2 = MemoryProtocol(memory_path=memory_path)
    decisions = memory2.graph.graph.get("capability_decisions", [])
    assert len(decisions) == 1
    assert decisions[0]["action"] == "embed"
    assert decisions[0]["voice"] == "Gemini"
    assert decisions[0]["allowed"] is False
    assert decisions[0]["reason"] == "not for export"

