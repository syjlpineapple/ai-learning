from __future__ import annotations

from ai_app.text import clean_text


def test_clean_text_is_idempotent() -> None:
    raw = "\ufeff第一行  \r\n\r\n\r\n第二\x00行\r"

    once = clean_text(raw)

    assert once == "\ufeff第一行\n\n第二行"
    assert clean_text(once) == once
