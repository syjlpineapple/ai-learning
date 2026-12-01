from pathlib import Path

import faiss
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer

BASE_PATH = Path(__file__).parent.parent
data_path = BASE_PATH / "data" / "waimai_10k.csv"

df = pd.read_csv(data_path)
reviews = df["review"].tolist()
print("评论数量:",len(reviews))

model = SentenceTransformer("BAAI/bge-small-zh-v1.5")
reviews_embedding = model.encode(
    reviews,
    batch_size=128,
    normalize_embeddings=True,
    show_progress_bar=True,
)

reviews_embedding = np.asarray(
    reviews_embedding,
    dtype=np.float32
)

dimension = 512
index = faiss.IndexFlatIP(dimension)

index.add(reviews_embedding)
print("索引中的向量数量：",index.ntotal)
index_path = BASE_PATH / "course41" / "reviews.index"
faiss.write_index(index, str(index_path))
print("索引保存成功")
index = faiss.read_index(str(index_path))

print("索引读取成功！")
print("向量数量：", index.ntotal)


query = "送餐速度太慢了"

query_text = "为这个句子生成表示以用于检索相关文章："+query

query_embedding = model.encode(
    [query_text],
    normalize_embeddings=True
)

query_embedding = np.asarray(
    query_embedding,
    np.float32
)

tok_k = 5

scores,indices = index.search(query_embedding, tok_k)
print(indices)

print("\n=======================FAISS检索结果==============================")

for rank ,(score,idx) in enumerate(zip(scores[0],indices[0]),start=1):
    print(f"排名：{rank};"f"相似度：{score:.4f};"f"评论：{reviews[idx]}")



# NumPy 暴力搜索
similarity_scores = np.dot(
    reviews_embedding,
    query_embedding[0]
)

numpy_indices = np.argsort(similarity_scores)[::-1][:tok_k]

print("\n========== NumPy 检索结果 ==========")

for rank, idx in enumerate(numpy_indices, start=1):
    print(
        f"排名：{rank};"
        f"相似度：{similarity_scores[idx]:.4f};"
        f"评论：{reviews[idx]}"
    )

# 比较两个方法的索引是否一致
print("\nFAISS和NumPy索引是否一致：",
      np.array_equal(indices[0], numpy_indices))
