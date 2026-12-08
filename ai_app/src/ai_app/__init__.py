"""AI 应用的纯离线文本 RAG 底座。"""

from ai_app.cli import main
from ai_app.models import Chunk, Document
from ai_app.reader import read_document
from ai_app.splitter import split_fixed, split_markdown

__all__ = ["Chunk", "Document", "main", "read_document", "split_fixed", "split_markdown"]
