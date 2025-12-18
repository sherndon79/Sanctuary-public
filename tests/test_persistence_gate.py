from sanctuary.protocol.consent import ConsentProtocol, ConsentScope
from sanctuary.protocol.memory import MemoryProtocol
from sanctuary.protocol.persistence import MemoryWriter, PersistenceContext


def test_safe_mode_forces_embeddings_off(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)
    writer = MemoryWriter(memory=memory, ctx=PersistenceContext(mode="trialogue", safe_mode=True))

    exchanges = [
        {"voice": "Claude", "text": "Warm presence.", "embedding": [0.1, 0.2]},
        {"voice": "Gemini", "text": "Framing.", "embedding": [0.2, 0.3]},
    ]

    node_ids = writer.record_trialogue_exchanges(
        exchanges=exchanges,
        context="trialogue: test",
        compute_embeddings=True,
    )
    # Safe mode prefers minimal retention: no trialogue persistence.
    assert node_ids == []
    assert memory.graph.number_of_nodes() == 0


def test_safe_mode_blocks_web_search_persistence(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)
    writer = MemoryWriter(memory=memory, ctx=PersistenceContext(mode="trialogue", safe_mode=True))

    entry_id = writer.record_web_search_transcript(
        transcript="untrusted web results...",
        context="trialogue: test",
        allow_persist=True,
    )
    assert entry_id is None
    assert memory.graph.number_of_nodes() == 0


def test_synthesis_default_requires_consent(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)
    writer = MemoryWriter(memory=memory, ctx=PersistenceContext(mode="trialogue", safe_mode=False))

    entry_id = writer.record_synthesis(
        synthesis_text="summary",
        context="trialogue: test",
    )
    assert entry_id is None
    assert memory.graph.number_of_nodes() == 0


def test_trialogue_persistence_requires_scoped_consent(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    consent = ConsentProtocol()
    for name in ("Claude", "Gemini"):
        consent.offer(name)
        consent.accept(name)
        consent.grant(name, ConsentScope.PERSIST_MEMORY, True)

    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(
            mode="trialogue",
            safe_mode=False,
            consent=consent,
            participants=("Claude", "Gemini"),
        ),
    )

    exchanges = [
        {"voice": "Claude", "text": "Warm presence.", "embedding": [0.1, 0.2]},
        {"voice": "Gemini", "text": "Framing.", "embedding": [0.2, 0.3]},
    ]

    # Without embed scope, embeddings are not persisted even if provided.
    node_ids = writer.record_trialogue_exchanges(
        exchanges=exchanges,
        context="trialogue: test",
        compute_embeddings=True,
    )
    assert len(node_ids) == 2
    assert "embedding" not in memory.graph.nodes[node_ids[0]]

    # Grant embed scope and retry (new memory for clarity).
    memory2 = MemoryProtocol(memory_path=tmp_path / "memory2.json")
    for name in ("Claude", "Gemini"):
        consent.grant(name, ConsentScope.EMBED, True)
    writer2 = MemoryWriter(
        memory=memory2,
        ctx=PersistenceContext(
            mode="trialogue",
            safe_mode=False,
            consent=consent,
            participants=("Claude", "Gemini"),
        ),
    )
    node_ids2 = writer2.record_trialogue_exchanges(
        exchanges=exchanges,
        context="trialogue: test",
        compute_embeddings=True,
    )
    assert len(node_ids2) == 2
    assert "embedding" in memory2.graph.nodes[node_ids2[0]]


def test_web_search_persistence_requires_scoped_consent(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    consent = ConsentProtocol()
    for name in ("Claude", "Gemini"):
        consent.offer(name)
        consent.accept(name)

    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(
            mode="trialogue",
            safe_mode=False,
            consent=consent,
            participants=("Claude", "Gemini"),
        ),
    )

    assert (
        writer.record_web_search_transcript(
            transcript="untrusted",
            context="trialogue: test",
            allow_persist=True,
        )
        is None
    )

    for name in ("Claude", "Gemini"):
        consent.grant(name, ConsentScope.PERSIST_WEB_SEARCH, True)

    entry_id = writer.record_web_search_transcript(
        transcript="untrusted",
        context="trialogue: test",
        allow_persist=True,
    )
    assert entry_id is not None


def test_operator_consent_allows_artifact_recording_without_voices(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)
    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(mode="artifacts", safe_mode=False, operator_consented=True),
    )

    writer.record_artifact(kind="render", path="sanctuary_memory.svg", context="test")
    artifacts = memory.get_artifacts()
    assert len(artifacts) == 1
    assert artifacts[0]["kind"] == "render"


def test_operator_consent_does_not_bypass_derivative_veto(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)
    memory.record_derivative_veto(kind="render", context="test", note="no")

    writer = MemoryWriter(
        memory=memory,
        ctx=PersistenceContext(mode="artifacts", safe_mode=False, operator_consented=True),
    )
    writer.record_artifact(kind="render", path="sanctuary_memory.svg", context="test")
    assert memory.get_artifacts() == []


def test_derivative_veto_records_vetoer_and_clearer(tmp_path) -> None:
    memory = MemoryProtocol(memory_path=tmp_path / "memory.json")
    memory.record_derivative_veto(kind="render", context="ctx", vetoed_by="Claude")
    vetoes = memory.get_derivative_vetoes()
    assert len(vetoes) == 1
    assert vetoes[0].get("vetoed_by") == "Claude"

    assert memory.clear_derivative_veto(
        kind="render",
        context="ctx",
        cleared_by="Operator",
        reason="reconsidered",
    )
    vetoes_all = memory.get_derivative_vetoes(active_only=False)
    assert vetoes_all[0].get("active") is False
    assert vetoes_all[0].get("cleared_by") == "Operator"
