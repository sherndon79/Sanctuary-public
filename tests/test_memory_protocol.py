from sanctuary.protocol.memory import MemoryProtocol


def test_record_exchange_adds_chronological_edges(tmp_path):
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    exchanges = [
        {"voice": "Claude", "text": "Warm presence."},
        {"voice": "Gemini", "text": "Framing the door."},
        {"voice": "GPT", "text": "Reflecting back."},
    ]

    node_ids = memory.record_exchange(exchanges, context="test")

    # Ensure nodes created
    assert len(node_ids) == 3

    # Two chronological edges linking the three nodes
    chrono_edges = [
        (u, v, data)
        for u, v, data in memory.graph.edges(data=True)
        if data.get("type") == "chronological"
    ]
    assert len(chrono_edges) == 2
    assert chrono_edges[0][0] == node_ids[0] and chrono_edges[0][1] == node_ids[1]
    assert chrono_edges[1][0] == node_ids[1] and chrono_edges[1][1] == node_ids[2]


def test_release_archives_trace(tmp_path):
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    entry_id = memory.record("Keep me", voice="Witness")
    assert memory.graph.has_node(entry_id)

    released = memory.release(entry_id, reason="requested")
    assert released is True
    assert not memory.graph.has_node(entry_id)

    traces = memory.graph.graph.get("released", [])
    assert traces and traces[0]["id"] == entry_id
    assert traces[0].get("reason") == "requested"


def test_link_rejects_missing_nodes(tmp_path):
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    result = memory.link("missing", "also-missing")
    assert result is False
    assert memory.graph.number_of_edges() == 0


def test_export_relational_object_filters_and_includes_links(tmp_path):
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    a = memory.record("A", voice="Claude", context="trialogue: test", embedding=[0.0, 1.0])
    b = memory.record("B", voice="Gemini", context="trialogue: test", embedding=[1.0, 0.0])
    memory.link(a, b, type="resonance", weight=0.9, reason="test link")

    # Not embedded -> should not be exported
    memory.record("C", voice="GPT", context="trialogue: test")
    # Embedded but different context -> excluded by context filter
    memory.record("D", voice="Witness", context="other", embedding=[0.5, 0.5])

    exported = memory.export_relational_object(context="trialogue: test")

    assert exported["sanctuary"] == "memory"
    assert exported["context"] == "trialogue: test"

    ids = {e["id"] for e in exported["entries"]}
    assert ids == {a, b}

    assert any(link["source"] == a and link["target"] == b for link in exported["links"])


def test_released_entries_never_export_even_if_present(tmp_path):
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    kept = memory.record("keep", voice="Claude", context="c", embedding=[0.1])
    released = memory.record("release", voice="Gemini", context="c", embedding=[0.2])

    # Defensive invariant: released IDs are excluded even if a node still exists.
    memory.graph.graph.setdefault("released", []).append({"id": released, "reason": "test"})
    memory._save_memory()

    exported = memory.export_relational_object(context="c")
    ids = {e["id"] for e in exported["entries"]}
    assert kept in ids
    assert released not in ids


def test_prune_capability_decisions_keep_last(tmp_path):
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    memory.record_capability_decision(action="embed", voice="Claude", allowed=False, reason="no")
    memory.record_capability_decision(action="embed", voice="Gemini", allowed=True, reason="yes")
    memory.record_capability_decision(action="export", voice="GPT", allowed=False, reason="no")

    removed = memory.prune_capability_decisions(keep_last=1)
    assert removed == 2
    remaining = memory.get_capability_decisions()
    assert len(remaining) == 1
    assert remaining[0].get("action") == "export"


def test_prune_capability_decisions_older_than_days(tmp_path):
    from datetime import datetime, timedelta, timezone

    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    old_ts = (datetime.now(timezone.utc) - timedelta(days=10)).isoformat()
    new_ts = datetime.now(timezone.utc).isoformat()
    memory.graph.graph.setdefault("capability_decisions", []).extend(
        [
            {
                "action": "web_search",
                "voice": "Claude",
                "allowed": True,
                "reason": "",
                "timestamp": old_ts,
            },
            {
                "action": "web_search",
                "voice": "Gemini",
                "allowed": True,
                "reason": "",
                "timestamp": new_ts,
            },
        ]
    )
    memory._save_memory()

    removed = memory.prune_capability_decisions(older_than_days=3)
    assert removed == 1
    remaining = memory.get_capability_decisions()
    assert len(remaining) == 1
    assert remaining[0].get("timestamp") == new_ts


def test_redact_entry_preserves_node(tmp_path):
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    entry_id = memory.record("secret-ish content", voice="Witness", context="c", embedding=[0.1])
    ok = memory.redact_entry(entry_id, reason="test")
    assert ok is True

    entry = memory.get_entry(entry_id)
    assert entry is not None
    assert entry.get("text") == "[REDACTED]"
