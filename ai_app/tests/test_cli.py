from __future__ import annotations

from pathlib import Path

from ai_app.cli import main


def test_cli_reports_document_and_chunks(tmp_path: Path, capsys: object) -> None:
    path = tmp_path / "sample.txt"
    path.write_text("第一段。", encoding="utf-8")

    assert main([str(path), "--mode", "fixed", "--chunk-size", "10", "--overlap", "0"]) == 0

    output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert "文档：sample" in output
    assert "切块数：1" in output


def test_cli_returns_error_code_for_pdf(tmp_path: Path, capsys: object) -> None:
    path = tmp_path / "sample.pdf"
    path.write_bytes(b"pdf")

    assert main([str(path)]) == 2

    assert "不支持读取 PDF" in capsys.readouterr().out  # type: ignore[attr-defined]
