import torch
import torch.nn as nn

embedding = nn.Embedding(5, 3)

optimizer = torch.optim.SGD(
    embedding.parameters(),
    lr=0.1
)

input_ids = torch.tensor([1, 3])

# 保存更新前的权重
weight_before = embedding.weight.detach().clone()

# 前向计算
output = embedding(input_ids)
loss = (output ** 2).sum()

# 计算梯度
optimizer.zero_grad()
loss.backward()

print("更新前的权重：")
print(weight_before)

print("更新前的梯度：")
print(embedding.weight.grad)

# 更新权重
optimizer.step()

print("更新后的权重：")
print(embedding.weight)

print("权重变化量：")
print(embedding.weight - weight_before)