import torch
import torch.nn as nn

embedding = nn.Embedding(5, 3)

input_ids = torch.tensor([1, 3])

output = embedding(input_ids)

loss = (output ** 2).sum()

loss.backward()

print("Output:")
print(output)

print("Loss:")
print(loss.item())

print("Embedding梯度:")
print(embedding.weight.grad)