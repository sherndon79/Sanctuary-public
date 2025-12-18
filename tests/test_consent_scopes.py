from sanctuary.protocol.consent import ConsentProtocol, ConsentScope


def test_accept_does_not_imply_speak_scope() -> None:
    consent = ConsentProtocol()
    consent.offer("Claude")
    consent.accept("Claude")

    assert consent.is_present("Claude") is True
    assert consent.is_allowed("Claude", ConsentScope.SPEAK) is False

    consent.grant("Claude", ConsentScope.SPEAK, True)
    assert consent.is_allowed("Claude", ConsentScope.SPEAK) is True
