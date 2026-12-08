"""离线知识库助手的命令行入口。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Sequence

from ai_app.embeddings import BGEEmbedder, Embedder, EmbeddingError, FakeEmbedder
from ai_app.errors import DocumentReadError
from ai_app.evaluation import hit_at_k, mean_reciprocal_rank, recall_at_k
from ai_app.lexical import LexicalIndex
from ai_app.manifest import IndexManifest, SourceEntry
from ai_app.models import Document
from ai_app.policy import PolicyResolver
from ai_app.rag import Answer, FakeChatClient, RAG
from ai_app.reader import read_document
from ai_app.retrieval import DenseRetriever, HybridRetriever, RuleReranker
from ai_app.splitter import split_fixed, split_markdown
from ai_app.vector_store import ChromaVectorStore, NumpyVectorStore, SearchResult, VectorStore, VectorStoreError

_SUPPORTED_SUFFIXES = {".txt", ".md", ".markdown"}


def build_parser() -> argparse.ArgumentParser:
    """构建保留的单文件读取与切块检查解析器。"""
    parser = argparse.ArgumentParser(description="检查本地 TXT/Markdown 的读取与切块结果。")
    parser.add_argument("path", type=Path, help="UTF-8 或 UTF-8 BOM 的 TXT/Markdown 文件")
    _add_split_options(parser)
    return parser


def _add_split_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--mode", choices=("fixed", "markdown"), default="markdown", help="切块方式，默认 markdown")
    parser.add_argument("--chunk-size", type=int, default=500, help="每块最多字符数，默认 500")
    parser.add_argument("--overlap", type=int, default=50, help="固定窗口重叠字符数，默认 50")


def _add_backend_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--store", type=Path, default=Path(".rag-index"), help="索引目录，默认 .rag-index")
    parser.add_argument("--backend", choices=("numpy", "chroma"), default="numpy", help="存储后端，默认 numpy")
    parser.add_argument("--collection", default="rag_chunks", help="Chroma collection 名称，默认 rag_chunks")
    parser.add_argument("--embedder", choices=("fake", "bge"), default="fake", help="嵌入器，默认 fake")
    parser.add_argument("--model", help="BGE 本地模型目录或本地缓存模型名；BGE 不会联网下载")


def _add_project_index_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("corpus", type=Path, help="只包含 TXT/Markdown 的公开语料目录")
    _add_split_options(parser)
    _add_backend_options(parser)


def _add_access_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--principal", required=True, help="静态策略中的主体名称；未知主体默认无权访问")
    parser.add_argument("--policy", type=Path, required=True, help="静态主体到源文件白名单的 JSON 文件")


def build_command_parser() -> argparse.ArgumentParser:
    """构建单文件教学命令和知识库助手项目命令。"""
    parser = argparse.ArgumentParser(description="离线知识库助手：混合检索、增量更新、静态权限与评测。")
    subcommands = parser.add_subparsers(dest="command", required=True)

    index = subcommands.add_parser("index", help="兼容：索引单个文件，不创建项目 manifest")
    index.add_argument("path", type=Path, help="要索引的 UTF-8 TXT 或 Markdown 文件")
    _add_split_options(index)
    _add_backend_options(index)

    query = subcommands.add_parser("query", help="兼容：直接从已有向量索引检索")
    query.add_argument("text", help="查询文本")
    query.add_argument("--top-k", type=int, default=3, help="最多返回几条结果，默认 3")
    query.add_argument("--allow-document-id", action="append", dest="allowed_document_ids", help="教学用文档 ID 白名单")
    _add_backend_options(query)

    build = subcommands.add_parser("build", help="从语料目录首次建立项目索引、manifest 和词法索引")
    _add_project_index_options(build)
    update = subcommands.add_parser("update", help="按内容摘要增量更新项目索引")
    _add_project_index_options(update)

    search = subcommands.add_parser("search", help="按主体权限执行词法+向量 RRF 混合检索")
    search.add_argument("text", help="查询文本")
    search.add_argument("--top-k", type=int, default=3, help="最多返回几条结果，默认 3")
    _add_backend_options(search)
    _add_access_options(search)

    ask = subcommands.add_parser("ask", help="按主体权限检索后用 FakeChatClient 演示回答")
    ask.add_argument("text", help="问题文本")
    ask.add_argument("--top-k", type=int, default=3, help="最多使用几条检索结果，默认 3")
    ask.add_argument("--min-score", type=float, default=0.0, help="RRF 分数低于此值时拒答，默认 0")
    ask.add_argument("--max-context-chars", type=int, default=4000, help="上下文完整文本块的总字符上限，默认 4000")
    _add_backend_options(ask)
    ask.add_argument("--policy", type=Path, help="静态主体到源文件白名单；与 --principal 必须同时提供")
    ask.add_argument("--principal", help="静态策略中的主体名称；与 --policy 必须同时提供")

    evaluate = subcommands.add_parser("evaluate", help="运行公开的开发集或冻结最终集检索评测")
    evaluate.add_argument("--cases", type=Path, required=True, help="评测 JSON；文件内容固定且不会被命令修改")
    evaluate.add_argument("--top-k", type=int, default=3, help="指标的 K，默认 3")
    evaluate.add_argument("--report", type=Path, help="可选 JSON 报告输出路径")
    _add_backend_options(evaluate)
    evaluate.add_argument("--policy", type=Path, required=True, help="静态主体到源文件白名单的 JSON 文件")
    return parser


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


def _split(path: Path, *, mode: str, chunk_size: int, overlap: int, source: str | None = None):
    document = read_document(path)
    if source is not None:
        document = Document.create(
            source=source, title=document.title, content=document.content,
            title_path=document.title_path, metadata=document.metadata,
        )
    splitter = split_fixed if mode == "fixed" else split_markdown
    return document, splitter(document, chunk_size=chunk_size, overlap=overlap)


def _inspect(args: argparse.Namespace) -> int:
    document, chunks = _split(args.path, mode=args.mode, chunk_size=args.chunk_size, overlap=args.overlap)
    print(f"文档：{document.title}\n来源：{document.source}\n文档 ID：{document.id}\n内容摘要：{document.content_hash}\n切块数：{len(chunks)}")
    for index, chunk in enumerate(chunks, start=1):
        print(f"[{index}] {chunk.start_offset}:{chunk.end_offset} {' > '.join(chunk.title_path)} | {chunk.id}")
    return 0


def _index(args: argparse.Namespace) -> int:
    document, chunks = _split(args.path, mode=args.mode, chunk_size=args.chunk_size, overlap=args.overlap)
    if not chunks:
        raise ValueError("文档清洗后没有可索引的文本块。")
    embedder = _make_embedder(args.embedder, args.model)
    store = _make_store(args.backend, args.store, args.collection)
    store.upsert(chunks, embedder.embed_documents([chunk.content for chunk in chunks]))
    LexicalIndex(store.all_chunks()).save(args.store)
    print(f"已索引文档：{document.title}\n文档 ID：{document.id}\n写入文本块：{len(chunks)}\n后端：{args.backend}\n索引目录：{args.store}")
    return 0


def _index_config(args: argparse.Namespace, embedder: Embedder) -> dict[str, object]:
    return {
        "backend": args.backend, "collection": args.collection, "embedder": args.embedder,
        "model": str(args.model or ""), "dimension": embedder.dimension, "mode": args.mode,
        "chunk_size": args.chunk_size, "overlap": args.overlap, "lexical_version": 1,
    }


def _source_files(corpus: Path) -> list[Path]:
    if not corpus.is_dir():
        raise ValueError(f"语料目录不存在或不是目录：{corpus}。")
    return sorted(path for path in corpus.rglob("*") if path.is_file() and path.suffix.lower() in _SUPPORTED_SUFFIXES)


def _sync(args: argparse.Namespace, *, require_missing_manifest: bool) -> int:
    embedder = _make_embedder(args.embedder, args.model)
    config = _index_config(args, embedder)
    existing = IndexManifest.load(args.store)
    if require_missing_manifest and existing is not None:
        raise ValueError("项目 manifest 已存在，请使用 update；如需重建请使用新的索引目录。")
    if not require_missing_manifest and existing is None:
        raise ValueError("项目 manifest 不存在，请先执行 build。")
    manifest = existing or IndexManifest.empty(config)
    manifest.validate_config(config)
    store = _make_store(args.backend, args.store, args.collection)
    entries = dict(manifest.sources)
    seen: set[str] = set()
    written = skipped = deleted = 0
    for path in _source_files(args.corpus):
        source = path.relative_to(args.corpus).as_posix()
        seen.add(source)
        document, chunks = _split(path, mode=args.mode, chunk_size=args.chunk_size, overlap=args.overlap, source=source)
        if not chunks:
            raise ValueError(f"文档清洗后没有可索引的文本块：{source}。")
        previous = entries.get(source)
        if previous is not None and previous.content_hash == document.content_hash:
            skipped += 1
            continue
        store.upsert(chunks, embedder.embed_documents([chunk.content for chunk in chunks]))
        if previous is not None:
            store.delete([previous.document_id])
        entries[source] = SourceEntry(document.content_hash, document.id, tuple(chunk.id for chunk in chunks))
        written += 1
    for source in sorted(set(entries) - seen):
        store.delete([entries[source].document_id])
        del entries[source]
        deleted += 1
    LexicalIndex(store.all_chunks()).save(args.store)
    manifest.with_sources(entries).save(args.store)
    print(f"索引完成：写入 {written}，跳过 {skipped}，删除 {deleted}。\nmanifest：{args.store / 'manifest.json'}")
    return 0


def _project_retriever(args: argparse.Namespace) -> tuple[HybridRetriever, Embedder, frozenset[str]]:
    manifest = IndexManifest.load(args.store)
    if manifest is None:
        raise ValueError("项目 manifest 不存在，请先执行 build。")
    embedder = _make_embedder(args.embedder, args.model)
    manifest.validate_config(_index_config_for_query(args, embedder, manifest))
    allowed = PolicyResolver.load(args.policy).allowed_document_ids(args.principal, manifest)
    store = _make_store(args.backend, args.store, args.collection)
    return HybridRetriever(DenseRetriever(store), LexicalIndex.load(args.store), reranker=RuleReranker()), embedder, allowed


def _index_config_for_query(args: argparse.Namespace, embedder: Embedder, manifest: IndexManifest) -> dict[str, object]:
    """查询沿用 manifest 切块配置，只检查会改变向量空间的参数。"""
    return {
        **dict(manifest.config), "backend": args.backend, "collection": args.collection,
        "embedder": args.embedder, "model": str(args.model or ""), "dimension": embedder.dimension,
    }


def _query(args: argparse.Namespace) -> int:
    embedder = _make_embedder(args.embedder, args.model)
    results = _make_store(args.backend, args.store, args.collection).query(
        embedder.embed_query(args.text), top_k=args.top_k, allowed_document_ids=args.allowed_document_ids
    )
    _print_results(args.text, results)
    return 0


def _print_results(text: str, results: Sequence[SearchResult]) -> None:
    print(f"查询：{text}\n命中数：{len(results)}")
    for index, result in enumerate(results, start=1):
        print(f"[{index}] 分数：{result.score:.4f} | 来源：{result.chunk.source} | 标题：{' > '.join(result.chunk.title_path)}")
        print(f"    内容：{result.chunk.content}")


def _search(args: argparse.Namespace) -> int:
    retriever, embedder, allowed = _project_retriever(args)
    results = retriever.search(args.text, embedder.embed_query(args.text), top_k=args.top_k, allowed_document_ids=allowed)
    _print_results(args.text, results)
    return 0


def _print_answer(question: str, answer: Answer) -> None:
    print(f"问题：{question}\n状态：{answer.status.value}\n回答：{answer.content}\n引用数：{len(answer.citations)}")
    for index, citation in enumerate(answer.citations, start=1):
        print(f"[{index}] 分数：{citation.score:.4f} | 来源：{citation.source} | 标题：{' > '.join(citation.title_path)}")


def _ask(args: argparse.Namespace) -> int:
    if bool(args.principal) != bool(args.policy):
        raise ValueError("--principal 与 --policy 必须同时提供。")
    if args.principal and args.policy:
        retriever, embedder, allowed = _project_retriever(args)
        answer = RAG(embedder, retriever, FakeChatClient(), min_score=args.min_score, max_context_chars=args.max_context_chars).ask(
            args.text, top_k=args.top_k, allowed_document_ids=allowed
        )
    else:
        # 兼容旧的单索引演示入口；它不构成主体授权流程。
        embedder = _make_embedder(args.embedder, args.model)
        store = _make_store(args.backend, args.store, args.collection)
        answer = RAG(embedder, store, FakeChatClient(), min_score=args.min_score, max_context_chars=args.max_context_chars).ask(
            args.text, top_k=args.top_k
        )
    _print_answer(args.text, answer)
    return 0


def _evaluate(args: argparse.Namespace) -> int:
    manifest = IndexManifest.load(args.store)
    if manifest is None:
        raise ValueError("项目 manifest 不存在，请先执行 build。")
    try:
        data = json.loads(args.cases.read_text(encoding="utf-8"))
        cases = data["cases"]
        split = data["split"]
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        raise ValueError(f"无法读取评测集：{args.cases}。") from error
    if split not in {"development", "final"} or not isinstance(cases, list):
        raise ValueError("评测集必须声明 split 为 development 或 final，并包含 cases 列表。")
    if split == "final" and data.get("frozen") is not True:
        raise ValueError("最终评测集必须显式标记 frozen: true，运行时不会修改它。")
    embedder = _make_embedder(args.embedder, args.model)
    manifest.validate_config(_index_config_for_query(args, embedder, manifest))
    retriever = HybridRetriever(DenseRetriever(_make_store(args.backend, args.store, args.collection)), LexicalIndex.load(args.store), reranker=RuleReranker())
    policy = PolicyResolver.load(args.policy)
    ranked: list[list[SearchResult]] = []
    expected: list[set[str]] = []
    report_cases = []
    for case in cases:
        principal = str(case["principal"])
        allowed = policy.allowed_document_ids(principal, manifest)
        expected_sources = set(case["expected_sources"])
        expected_ids = {
            chunk_id
            for source, entry in manifest.sources.items()
            if source in expected_sources
            for chunk_id in entry.chunk_ids
        }
        results = retriever.search(str(case["query"]), embedder.embed_query(str(case["query"])), top_k=args.top_k, allowed_document_ids=allowed)
        ranked.append(results)
        expected.append(expected_ids)
        report_cases.append({"id": str(case["id"]), "principal": principal, "returned_sources": [result.chunk.source for result in results]})
    report = {"split": split, "case_count": len(cases), "top_k": args.top_k, "hit_at_k": hit_at_k(ranked, expected, args.top_k), "recall_at_k": recall_at_k(ranked, expected, args.top_k), "mrr": mean_reciprocal_rank(ranked, expected), "cases": report_cases}
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(rendered + "\n", encoding="utf-8")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """执行检查、兼容命令或知识库助手项目流程，返回 shell 可用退出码。"""
    values = list(sys.argv[1:] if argv is None else argv)
    try:
        if values and values[0] not in {"index", "query", "build", "update", "search", "ask", "evaluate"}:
            return _inspect(build_parser().parse_args(values))
        args = build_command_parser().parse_args(values)
        if args.command == "index":
            return _index(args)
        if args.command == "query":
            return _query(args)
        if args.command == "build":
            return _sync(args, require_missing_manifest=True)
        if args.command == "update":
            return _sync(args, require_missing_manifest=False)
        if args.command == "search":
            return _search(args)
        if args.command == "ask":
            return _ask(args)
        return _evaluate(args)
    except (DocumentReadError, EmbeddingError, VectorStoreError, ValueError) as error:
        print(f"错误：{error}")
        return 2
