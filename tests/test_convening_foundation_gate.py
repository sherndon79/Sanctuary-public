def test_foundation_builder_can_omit_memory_summary(tmp_path, monkeypatch) -> None:
    from sanctuary.protocol.convening import FoundationBuilder

    builder = FoundationBuilder(tmp_path)

    def _boom() -> str:
        raise AssertionError("gather_memory_summary should not be called")

    monkeypatch.setattr(builder, "gather_memory_summary", _boom)

    text = builder.build_foundation(include_code=False, include_memory_summary=False)
    assert isinstance(text, str)
