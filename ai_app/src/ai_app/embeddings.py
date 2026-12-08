"""离线文本向量化抽象及可替换实现。"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import re
from typing import Protocol, Sequence, runtime_checkable

import numpy as np

_TOKEN = re.compile(r"[\w]+|[^\s\w]", re.UNICODE)
_BGE_QUERY_INSTRUCTION = "为这个句子生成表示以用于检索相关文章："


class EmbeddingError(RuntimeError):
    """嵌入模型无法在当前离线环境中使用时抛出。"""


@runtime_checkable
class Embedder(Protocol):
    """把文档和查询分别编码到同一向量空间的契约。"""

    dimension: int

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        """编码待索引的文档块，返回 shape 为 (数量, 维度) 的 float32 矩阵。"""

    def embed_query(self, text: str) -> np.ndarray:
        """编码一条查询，返回 shape 为 (维度,) 的 float32 向量。"""


def _normalize_rows(vectors: np.ndarray) -> np.ndarray:
    """逐行 L2 归一化，避免余弦相似度被文本长度主导。"""
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if np.any(norms == 0):
        raise EmbeddingError("嵌入结果包含零向量，无法计算余弦相似度。")
    return (vectors / norms).astype(np.float32, copy=False)


class FakeEmbedder:
    """零网络、确定性的教学嵌入器，仅用于测试和本地命令演示。

    它以 token 的 SHA-256 摘要构造带符号哈希向量。文档和查询使用不同的公开
    方法，但保持同一词项映射，以便演示“相同词更接近”的检索流程。
    """

    def __init__(self, dimension: int = 64) -> None:
        if dimension <= 0:
            raise ValueError("FakeEmbedder 的 dimension 必须大于 0")
        self.dimension = dimension

    def _embed(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimension, dtype=np.float32)
        tokens = _TOKEN.findall(text.lower()) or ["<空文本>"]
        for token in tokens:
            digest = sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:8], "big") % self.dimension
            vector[index] += 1.0 if digest[8] & 1 else -1.0
        return _normalize_rows(vector.reshape(1, -1))[0]

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        return np.vstack([self._embed(text) for text in texts]).astype(np.float32, copy=False)

    def embed_query(self, text: str) -> np.ndarray:
        return self._embed(text)


class BGEEmbedder:
    """只从本地模型目录或本地 Hugging Face 缓存加载 BGE 模型。"""

    def __init__(self, model_path: str | Path) -> None:
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(str(model_path), local_files_only=True)
        except ImportError as error:
            raise EmbeddingError("未安装 sentence-transformers。请在 ai_app 中执行 uv sync。") from error
        except OSError as error:
            raise EmbeddingError(
                f"无法离线加载 BGE 模型：{model_path}。请传入本地模型目录或预先放入本地缓存。"
            ) from error

        get_dimension = getattr(self._model, "get_embedding_dimension", self._model.get_sentence_embedding_dimension)
        dimension = get_dimension()
        if not dimension:
            raise EmbeddingError("BGE 模型未返回向量维度，无法建立索引。")
        self.dimension = int(dimension)

    def _encode(self, texts: Sequence[str], *, is_query: bool) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        # BGE 的查询带检索指令，文档保持原文；两者由同一模型映射到可比较的空间。
        prepared = [f"{_BGE_QUERY_INSTRUCTION}{text}" for text in texts] if is_query else list(texts)
        try:
            vectors = self._model.encode(prepared, convert_to_numpy=True, normalize_embeddings=True)
        except OSError as error:
            raise EmbeddingError("BGE 模型在本地推理时失败。请检查模型文件是否完整。") from error
        matrix = np.asarray(vectors, dtype=np.float32)
        if matrix.ndim == 1:
            matrix = matrix.reshape(1, -1)
        if matrix.shape[1] != self.dimension:
            raise EmbeddingError("BGE 返回的向量维度与模型声明不一致。")
        return matrix

    def embed_documents(self, texts: Sequence[str]) -> np.ndarray:
        return self._encode(texts, is_query=False)

    def embed_query(self, text: str) -> np.ndarray:
        return self._encode([text], is_query=True)[0]
