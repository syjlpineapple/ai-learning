import torch

# 创建参数
w = torch.tensor(5.0, requires_grad=True)

# 创建优化器
optimizer = torch.optim.SGD([w], lr=0.1)

# 手动设置梯度，用于验证参数更新
w.grad = torch.tensor(8.0)

print("更新前 w:", w.item())
print("当前梯度:", w.grad.item())

# 更新参数
optimizer.step()

print("更新后 w:", w.item())