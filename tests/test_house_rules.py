from sanctuary.protocol.house_rules import RULES, render_house_rules_markdown


def test_house_rules_defaults_are_explicit():
    assert RULES.default_web_search_enabled is False
    assert RULES.default_persist_web_search is False
    assert RULES.default_reverie_enabled is True
    assert RULES.max_web_searches_per_voice >= 1


def test_house_rules_include_web_search_in_consent_actions():
    assert "web_search" in RULES.unanimous_consent_actions
    assert "read_memory" in RULES.unanimous_consent_actions


def test_house_rules_markdown_renders():
    text = render_house_rules_markdown()
    assert "House Rules" in text
    assert "Web search" in text
