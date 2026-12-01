import torch

sentences = [
    [102,205,306],
    [102,207],
    [103,208,309,410]
]
print("原始数据：",sentences)

padded_sentences = [
    [101,205,306,0],
    [102,207,0,0],
    [103,208,309,410],
]
input_ids = torch.tensor(padded_sentences)
print("\nInput IDS:")
print(input_ids)

print("Shape:",input_ids.shape)
print("维度:",input_ids.ndim)

# 创建Attention Mask
attention_mask = torch.tensor([
    [1,1,1,0],
    [1,1,0,0],
    [1,1,1,1]
])

print("\nAttention Mask:")
print(attention_mask)
print("Shape:",attention_mask.shape)

# 四：从二维到三维：Embedding
"""
每个Token ID都可以通过Embedding层转换成一个向量
为了方便理解，假设每个Token转换成4维向量，而不是实际常见的512维
"""

embedding = torch.nn.Embedding(
    num_embeddings=500,
    embedding_dim=4,
    padding_idx=0
)

token_vectors = embedding(input_ids)

print("\nToken 向量:")
print(token_vectors)

print("Shape:",token_vectors.shape)
print("维度：",token_vectors.ndim)