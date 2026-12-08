"""AI 应用的离线 RAG 文本、索引与检索底座。"""

from ai_app.cli import main
from ai_app.embeddings import BGEEmbedder, Embedder, FakeEmbedder
from ai_app.models import Chunk, Document
from ai_app.reader import read_document
from ai_app.splitter import split_fixed, split_markdown
from ai_app.vector_store import ChromaVectorStore, NumpyVectorStore, SearchResult

__all__ = [
    "BGEEmbedder",
    "ChromaVectorStore",
    "Chunk",
    "Document",
    "Embedder",
    "FakeEmbedder",
    "NumpyVectorStore",
    "SearchResult",
    "main",
    "read_document",
    "split_fixed",
    "split_markdown",
]
