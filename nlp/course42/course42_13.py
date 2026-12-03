import torch
import torch.nn as nn

embedding = nn.Embedding(5, 3)
input_ids = torch.tensor([1,3])

output = embedding(input_ids)
loss = output.sum()

loss.backward()

print("Embedding权重：")
print(embedding.weight)

print("Embedding权重梯度：")
print(embedding.weight.grad)