import torch

embedding = torch.nn.Embedding(
    num_embeddings=100,
    embedding_dim=4
)

print("Embedding权重矩阵：")
print(embedding.weight)

print("权重矩阵形状：", embedding.weight.shape)

print("第25号Token的向量：")
print(embedding.weight[25])


print("是否需要梯度：", embedding.weight.requires_grad)
print("是否是叶子节点：", embedding.weight.is_leaf)