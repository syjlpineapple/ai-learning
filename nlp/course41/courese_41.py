"""
学习向量数据库
"""

import faiss
from nlp.course39.course_39_1 import review_embeddings

print("FAISS版本：",faiss.__version__)
print("FAISS安装成功")

# 创建索引对象
# 维度
dimension = 512

"""
拆开理解：
- Index：索引。
- Flat：直接比较全部向量，不做近似搜索。
- IP：Inner Product，内积。
"""
index = faiss.IndexFlatIP(dimension)
index.add(review_embeddings)

print("索引中的向量数量：",index.ntotal)


