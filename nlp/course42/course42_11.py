import torch
import torch.nn as nn

embedding = nn.Embedding(
    num_embeddings=5,
    embedding_dim=3
)

input_ids = torch.tensor([0,2,4])

output = embedding(input_ids)

print(embedding)
print(embedding.weight)
print("输入：",input_ids)
print("输出：")
print(output)


print("权重矩阵形状：", embedding.weight.shape)
print("输出形状：", output.shape)