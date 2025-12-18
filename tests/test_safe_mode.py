from sanctuary.protocol.safe_mode import (
    SAFE_MODE,
    apply_convene_overrides,
    apply_trialogue_overrides,
)


def test_safe_mode_overrides_trialogue():
    web_search, persist, reverie, embed = apply_trialogue_overrides(
        safe=True,
        web_search=True,
        persist_web_search=True,
        reverie=True,
        embed=None,
    )
    assert web_search == SAFE_MODE.web_search
    assert persist == SAFE_MODE.persist_web_search
    assert reverie == SAFE_MODE.reverie
    assert embed is False


def test_safe_mode_overrides_convene():
    assert apply_convene_overrides(safe=True, web_search=True) is False
