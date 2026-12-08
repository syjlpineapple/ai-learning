"""最小命令行入口：检查本地文本的读取与切块结果。"""

from __future__ import annotations

import argparse
from pathlib import Path

from ai_app.errors import DocumentReadError
from ai_app.reader import read_document
from ai_app.splitter import split_fixed, split_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="纯离线文本 RAG 底座：读取、清洗并切分 TXT/Markdown。")
    parser.add_argument("path", type=Path, help="UTF-8 或 UTF-8 BOM 的 TXT/Markdown 文件")
    parser.add_argument("--mode", choices=("fixed", "markdown"), default="markdown", help="切块方式，默认 markdown")
    parser.add_argument("--chunk-size", type=int, default=500, help="每块最多字符数，默认 500")
    parser.add_argument("--overlap", type=int, default=50, help="固定窗口重叠字符数，默认 50")
    return parser


def main(argv: list[str] | None = None) -> int:
    """执行读取和切块，返回可供 shell 使用的退出码。"""
    args = build_parser().parse_args(argv)
    try:
        document = read_document(args.path)
        splitter = split_fixed if args.mode == "fixed" else split_markdown
        chunks = splitter(document, chunk_size=args.chunk_size, overlap=args.overlap)
    except (DocumentReadError, ValueError) as error:
        print(f"错误：{error}")
        return 2

    print(f"文档：{document.title}")
    print(f"来源：{document.source}")
    print(f"文档 ID：{document.id}")
    print(f"内容摘要：{document.content_hash}")
    print(f"切块数：{len(chunks)}")
    for index, chunk in enumerate(chunks, start=1):
        path = " > ".join(chunk.title_path)
        print(f"[{index}] {chunk.start_offset}:{chunk.end_offset} {path} | {chunk.id}")
    return 0
