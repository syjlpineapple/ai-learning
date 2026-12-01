"""
实战评估
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

BASE_PATH = Path(__file__).parent.parent
data_path = BASE_PATH / "data" / "waimai_10k.csv"

df = pd.read_csv(data_path)
reviews = df["review"].tolist()
print("总评论数：", len(reviews))

model = SentenceTransformer("BAAI/bge-small-zh-v1.5")

reviews_embedding = model.encode(
    reviews,
    batch_size=64,
    show_progress_bar=True,
    normalize_embeddings=True
)

queries = ["送餐速度太慢", "食物味道很好", "分量太少了", "服务态度不好", "包装非常差"]

for query in queries:
    query_text = "为这个句子生成表示以用于检索相关文章："+query

    query_embedding = model.encode(
        [query_text],
        normalize_embeddings=True
    )

    similarity_scores = np.dot(reviews_embedding, query_embedding[0])
    indices = np.argsort(similarity_scores)[::-1][:100]

    top_100 = indices[:100]
    print("\n"+"="*10+query + "="*10)
    print(query+"100条")
    for rank,index in enumerate(top_100):
        print(f"排名：{rank};    评论：{reviews[index]};    相似度：{round(float(similarity_scores[index]), 4)}")

    print("\n"+query + "5条")
    top_5 = indices[:5]
    for rank,index in enumerate(top_5):
        print(f"排名：{rank};    评论：{reviews[index]};    相似度：{round(float(similarity_scores[index]), 4)}")

    print("\n"+query + "10条")
    top_10 = indices[:10]
    for rank,index in enumerate(top_10):
        print(f"排名：{rank};    评论：{reviews[index]};    相似度：{round(float(similarity_scores[index]), 4)}")