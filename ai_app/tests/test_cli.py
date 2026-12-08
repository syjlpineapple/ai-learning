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


def test_cli_indexes_and_queries_fake_vectors(tmp_path: Path, capsys: object) -> None:
    path = tmp_path / "handbook.md"
    path.write_text("# 手册\n\nPython 测试要使用 pytest。", encoding="utf-8")
    store = tmp_path / "index"

    assert main(["index", str(path), "--store", str(store), "--mode", "markdown"]) == 0
    index_output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert "写入文本块：1" in index_output

    assert main(["query", "Python 测试", "--store", str(store), "--top-k", "1"]) == 0
    query_output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert "命中数：1" in query_output
    assert "pytest" in query_output


def test_cli_requires_local_bge_model(tmp_path: Path, capsys: object) -> None:
    path = tmp_path / "sample.txt"
    path.write_text("示例", encoding="utf-8")

    assert main(["index", str(path), "--embedder", "bge"]) == 2

    assert "必须提供 --model" in capsys.readouterr().out  # type: ignore[attr-defined]


def test_cli_asks_with_fake_client_and_prints_real_citation(tmp_path: Path, capsys: object) -> None:
    path = tmp_path / "handbook.md"
    path.write_text("# 手册\n\npytest 用于 Python 测试。", encoding="utf-8")
    store = tmp_path / "index"
    assert main(["index", str(path), "--store", str(store), "--mode", "markdown"]) == 0
    capsys.readouterr()

    assert main(["ask", "Python 测试", "--store", str(store), "--top-k", "1"]) == 0

    output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert "状态：answered" in output
    assert "FakeChatClient 的确定性演示回答" in output
    assert "来源：" in output
    assert "handbook.md" in output


def test_cli_ask_refuses_empty_index_without_citation(tmp_path: Path, capsys: object) -> None:
    assert main(["ask", "没有资料", "--store", str(tmp_path / "empty")]) == 0

    output = capsys.readouterr().out  # type: ignore[attr-defined]
    assert "状态：insufficient_context" in output
    assert "引用数：0" in output
