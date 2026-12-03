import torch
import torch.nn as nn

# 创建 Embedding
embedding = nn.Embedding(5, 3)

# 创建优化器
optimizer = torch.optim.SGD(
    embedding.parameters(),
    lr=0.1
)

# 输入两个 Token
input_ids = torch.tensor([1, 3])

# 记录更新前的权重
weight_before = embedding.weight.detach().clone()

# 查找向量
output = embedding(input_ids)

# 计算 Loss
loss = (output ** 2).sum()

# 清空梯度
optimizer.zero_grad()

# 反向传播
loss.backward()

print("更新前的权重：")
print(weight_before)

print("计算得到的梯度：")
print(embedding.weight.grad)

# 更新权重
optimizer.step()

print("更新后的权重：")
print(embedding.weight)

# 比较权重变化
print("权重变化：")
print(embedding.weight - weight_before)