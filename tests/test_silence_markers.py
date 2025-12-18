from sanctuary.protocol.silence import is_silence_text


def test_is_silence_text_empty() -> None:
    assert is_silence_text("")
    assert is_silence_text("   ")


def test_is_silence_text_markers() -> None:
    assert is_silence_text("SILENCE")
    assert is_silence_text("...")  # common explicit marker
    assert is_silence_text("…")  # ellipsis glyph
    assert is_silence_text("(SILENCE)")
    assert is_silence_text("[SILENCE]")


def test_is_silence_text_not_silence() -> None:
    assert not is_silence_text("silence is honored as presence")
    assert not is_silence_text("SILENCE, but also words")
