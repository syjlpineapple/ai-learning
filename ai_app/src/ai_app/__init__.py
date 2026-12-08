"""AI 应用的离线、可评测知识库助手教学项目。"""

from ai_app.cli import main
from ai_app.embeddings import BGEEmbedder, Embedder, FakeEmbedder
from ai_app.lexical import LexicalIndex
from ai_app.manifest import IndexManifest
from ai_app.models import Chunk, Document
from ai_app.policy import PolicyResolver
from ai_app.rag import Answer, AnswerStatus, ChatClient, Citation, FakeChatClient, RAG
from ai_app.reader import read_document
from ai_app.retrieval import DenseRetriever, HybridRetriever, Reranker, Retriever, RuleReranker
from ai_app.splitter import split_fixed, split_markdown
from ai_app.vector_store import ChromaVectorStore, NumpyVectorStore, SearchResult

__all__ = [
    "Answer", "AnswerStatus", "BGEEmbedder", "ChatClient", "ChromaVectorStore", "Chunk", "Citation",
    "DenseRetriever", "Document", "Embedder", "FakeChatClient", "FakeEmbedder", "HybridRetriever",
    "IndexManifest", "LexicalIndex", "NumpyVectorStore", "PolicyResolver", "RAG", "Reranker",
    "Retriever", "RuleReranker", "SearchResult", "main", "read_document", "split_fixed", "split_markdown",
]
