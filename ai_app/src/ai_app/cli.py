"""离线 RAG 索引与检索命令行入口，保留原有文件检查用法。"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Sequence

from ai_app.embeddings import BGEEmbedder, Embedder, EmbeddingError, FakeEmbedder
from ai_app.errors import DocumentReadError
from ai_app.rag import Answer, FakeChatClient, RAG
from ai_app.reader import read_document
from ai_app.splitter import split_fixed, split_markdown
from ai_app.vector_store import ChromaVectorStore, NumpyVectorStore, VectorStore, VectorStoreError


def build_parser() -> argparse.ArgumentParser:
    """构建旧版“读取并切块”命令的参数解析器。"""
    parser = argparse.ArgumentParser(description="检查本地 TXT/Markdown 的读取与切块结果。")
    parser.add_argument("path", type=Path, help="UTF-8 或 UTF-8 BOM 的 TXT/Markdown 文件")
    _add_split_options(parser)
    return parser


def _add_split_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--mode", choices=("fixed", "markdown"), default="markdown", help="切块方式，默认 markdown")
    parser.add_argument("--chunk-size", type=int, default=500, help="每块最多字符数，默认 500")
    parser.add_argument("--overlap", type=int, default=50, help="固定窗口重叠字符数，默认 50")


def build_command_parser() -> argparse.ArgumentParser:
    """构建 index/query 子命令解析器。"""
    parser = argparse.ArgumentParser(description="离线 RAG：建立向量索引并查询本地资料。")
    subcommands = parser.add_subparsers(dest="command", required=True)

    index = subcommands.add_parser("index", help="读取、切块、嵌入并写入索引")
    index.add_argument("path", type=Path, help="要索引的 UTF-8 TXT 或 Markdown 文件")
    _add_split_options(index)
    _add_backend_options(index)

    query = subcommands.add_parser("query", help="从已有索引检索相关文本块")
    query.add_argument("text", help="查询文本")
    query.add_argument("--top-k", type=int, default=3, help="最多返回几条结果，默认 3")
    query.add_argument(
        "--allow-document-id",
        action="append",
        dest="allowed_document_ids",
        help="只允许检索该文档 ID；可重复传入，筛选发生在向量打分前。",
    )
    _add_backend_options(query)

    ask = subcommands.add_parser("ask", help="检索本地资料后用确定性 FakeChatClient 演示回答")
    ask.add_argument("text", help="问题文本")
    ask.add_argument("--top-k", type=int, default=3, help="最多使用几条检索结果，默认 3")
    ask.add_argument("--min-score", type=float, default=0.0, help="低于该相似度分数时拒答，默认 0")
    ask.add_argument("--max-context-chars", type=int, default=4000, help="上下文完整文本块的总字符上限，默认 4000")
    ask.add_argument(
        "--allow-document-id",
        action="append",
        dest="allowed_document_ids",
        help="只允许检索该文档 ID；可重复传入，筛选发生在向量打分前。",
    )
    _add_backend_options(ask)
    return parser


def _add_backend_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--store", type=Path, default=Path(".rag-index"), help="索引目录，默认 .rag-index")
    parser.add_argument("--backend", choices=("numpy", "chroma"), default="numpy", help="存储后端，默认 numpy")
    parser.add_argument("--collection", default="rag_chunks", help="Chroma collection 名称，默认 rag_chunks")
    parser.add_argument("--embedder", choices=("fake", "bge"), default="fake", help="嵌入器，默认 fake")
    parser.add_argument("--model", help="BGE 本地模型目录或本地缓存模型名；BGE 不会联网下载")


def _split(path: Path, *, mode: str, chunk_size: int, overlap: int):
    document = read_document(path)
    splitter = split_fixed if mode == "fixed" else split_markdown
    return document, splitter(document, chunk_size=chunk_size, overlap=overlap)


def _make_embedder(name: str, model: str | Path | None) -> Embedder:
    if name == "fake":
        return FakeEmbedder()
    if model is None:
        raise ValueError("使用 --embedder bge 时必须提供 --model 本地模型目录或缓存模型名。")
    return BGEEmbedder(model)


def _make_store(backend: str, path: Path, collection: str) -> VectorStore:
    if backend == "numpy":
        return NumpyVectorStore(path)
    return ChromaVectorStore(path, collection_name=collection)


def _inspect(args: argparse.Namespace) -> int:
    document, chunks = _split(args.path, mode=args.mode, chunk_size=args.chunk_size, overlap=args.overlap)
    print(f"文档：{document.title}")
    print(f"来源：{document.source}")
    print(f"文档 ID：{document.id}")
    print(f"内容摘要：{document.content_hash}")
    print(f"切块数：{len(chunks)}")
    for index, chunk in enumerate(chunks, start=1):
        path = " > ".join(chunk.title_path)
        print(f"[{index}] {chunk.start_offset}:{chunk.end_offset} {path} | {chunk.id}")
    return 0


def _index(args: argparse.Namespace) -> int:
    document, chunks = _split(args.path, mode=args.mode, chunk_size=args.chunk_size, overlap=args.overlap)
    if not chunks:
        raise ValueError("文档清洗后没有可索引的文本块。")
    embedder = _make_embedder(args.embedder, args.model)
    store = _make_store(args.backend, args.store, args.collection)
    store.upsert(chunks, embedder.embed_documents([chunk.content for chunk in chunks]))
    print(f"已索引文档：{document.title}")
    print(f"文档 ID：{document.id}")
    print(f"写入文本块：{len(chunks)}")
    print(f"后端：{args.backend}")
    print(f"索引目录：{args.store}")
    return 0


def _ask(args: argparse.Namespace) -> int:
    embedder = _make_embedder(args.embedder, args.model)
    store = _make_store(args.backend, args.store, args.collection)
    answer = RAG(
        embedder,
        store,
        FakeChatClient(),
        min_score=args.min_score,
        max_context_chars=args.max_context_chars,
    ).ask(args.text, top_k=args.top_k, allowed_document_ids=args.allowed_document_ids)
    _print_answer(args.text, answer)
    return 0


def _print_answer(question: str, answer: Answer) -> None:
    print(f"问题：{question}")
    print(f"状态：{answer.status.value}")
    print(f"回答：{answer.content}")
    print(f"引用数：{len(answer.citations)}")
    for index, citation in enumerate(answer.citations, start=1):
        title_path = " > ".join(citation.title_path)
        print(f"[{index}] 分数：{citation.score:.4f} | 文档 ID：{citation.document_id}")
        print(f"    来源：{citation.source} | 标题：{title_path} | 范围：{citation.start_offset}:{citation.end_offset}")


def _query(args: argparse.Namespace) -> int:
    embedder = _make_embedder(args.embedder, args.model)
    store = _make_store(args.backend, args.store, args.collection)
    results = store.query(
        embedder.embed_query(args.text),
        top_k=args.top_k,
        allowed_document_ids=args.allowed_document_ids,
    )
    print(f"查询：{args.text}")
    print(f"命中数：{len(results)}")
    for index, result in enumerate(results, start=1):
        path = " > ".join(result.chunk.title_path)
        print(f"[{index}] 分数：{result.score:.4f} | 文档 ID：{result.chunk.document_id}")
        print(f"    来源：{result.chunk.source} | 标题：{path}")
        print(f"    内容：{result.chunk.content}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """执行旧版检查、index、query 或 ask，返回 shell 可用的退出码。"""
    values = list(sys.argv[1:] if argv is None else argv)
    try:
        # 旧命令 ai-app PATH --mode ... 仍可使用，不强制用户迁移到子命令。
        if values and values[0] not in {"index", "query", "ask"}:
            return _inspect(build_parser().parse_args(values))
        args = build_command_parser().parse_args(values)
        if args.command == "index":
            return _index(args)
        if args.command == "ask":
            return _ask(args)
        return _query(args)
    except (DocumentReadError, EmbeddingError, VectorStoreError, ValueError) as error:
        print(f"错误：{error}")
        return 2
