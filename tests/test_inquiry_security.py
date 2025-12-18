from sanctuary.protocol import inquiry


def test_inquire_blocks_dotenv(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text("OPENAI_API_KEY=secret\n")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "README.md").write_text("hello\n")

    monkeypatch.setattr(inquiry, "SANCTUARY_ROOT", tmp_path)

    blocked = inquiry.inquire(".env")
    assert not blocked.exists
    assert blocked.error and "blocked" in blocked.error.lower()

    allowed = inquiry.inquire("docs/README.md")
    assert allowed.exists
    assert "hello" in allowed.content


def test_list_files_filters_sensitive(monkeypatch, tmp_path):
    (tmp_path / ".env").write_text("OPENAI_API_KEY=secret\n")
    (tmp_path / "sanctuary").mkdir()
    (tmp_path / "sanctuary" / "ok.py").write_text("print('ok')\n")

    monkeypatch.setattr(inquiry, "SANCTUARY_ROOT", tmp_path)

    listing = inquiry.list_files(".", "*")
    assert ".env" not in listing
    assert "sanctuary/ok.py" in listing

