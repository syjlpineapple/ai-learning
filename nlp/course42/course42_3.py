import torch.nn

embedding = torch.nn.Embedding(
    num_embeddings=5,
    embedding_dim=4
)

input_ids = torch.tensor([0,2,1,3,4])
output = embedding(input_ids)

print("Embedding权重矩阵：")
print(embedding.weight)

print("输出：")
print(output)

print("输入形状：", input_ids.shape)
print("输出形状：", output.shape)

print("第2号Token的输出：", output[2])
print("权重矩阵第2行：", embedding.weight[2])