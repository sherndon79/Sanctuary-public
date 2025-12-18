from sanctuary.protocol.memory import MemoryProtocol


def test_release_marks_artifacts_stale(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    memory.record_artifact(kind="export", path="gift.json", context="c")
    memory.record_artifact(kind="render", path="map.svg", context="c")
    assert all(a.get("stale") is False for a in memory.get_artifacts())

    entry_id = memory.record("keep", voice="Witness", context="c")
    assert memory.release(entry_id, reason="test") is True

    artifacts = memory.get_artifacts()
    assert len(artifacts) == 2
    assert all(a.get("stale") is True for a in artifacts)


def test_redact_marks_artifacts_stale(tmp_path) -> None:
    path = tmp_path / "memory.json"
    memory = MemoryProtocol(memory_path=path)

    memory.record_artifact(kind="export", path="gift.json", context="c")
    entry_id = memory.record("secret", voice="Witness", context="c")
    assert memory.redact_entry(entry_id, reason="test") is True

    artifacts = memory.get_artifacts()
    assert artifacts and artifacts[0].get("stale") is True
