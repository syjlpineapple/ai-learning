import torch
import torch.nn as nn

embedding = nn.Embedding(5, 3)

print("Embedding权重矩阵：")
print(embedding.weight)

print("权重矩阵形状：", embedding.weight.shape)

print("第0号Token的向量：")
print(embedding.weight[0])

print("第2号Token的向量：")
print(embedding.weight[2])