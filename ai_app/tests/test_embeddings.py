from __future__ import annotations

import numpy as np

from ai_app.embeddings import Embedder, FakeEmbedder


def test_fake_embedder_is_deterministic_and_normalized() -> None:
    embedder = FakeEmbedder(dimension=16)

    documents = embedder.embed_documents(["Python 测试", "向量 检索"])

    assert isinstance(embedder, Embedder)
    assert documents.shape == (2, 16)
    assert documents.dtype == np.float32
    assert np.allclose(np.linalg.norm(documents, axis=1), 1.0)
    assert np.array_equal(documents[0], embedder.embed_query("Python 测试"))


def test_fake_embedder_rejects_invalid_dimension() -> None:
    try:
        FakeEmbedder(dimension=0)
    except ValueError as error:
        assert "dimension" in str(error)
    else:
        raise AssertionError("应拒绝非正向量维度")
