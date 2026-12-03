import torch

w1 = torch.tensor(3.0, requires_grad=True)
w2 = torch.tensor(1.0, requires_grad=True)

optimizer = torch.optim.SGD([w1, w2], lr=0.1)

loss = w1 ** 2 + w2 ** 2
loss.backward()

print("清零前：")
print("w1.grad:", w1.grad.item())
print("w2.grad:", w2.grad.item())

# 方式一：默认清零，设置为 None
optimizer.zero_grad()

print("默认清零后：")
print("w1.grad:", w1.grad)
print("w2.grad:", w2.grad)

# 再次计算梯度
loss = w1 ** 2 + w2 ** 2
loss.backward()

# 方式二：将梯度设置为数值0
optimizer.zero_grad(set_to_none=False)

print("设置为0后：")
print("w1.grad:", w1.grad.item())
print("w2.grad:", w2.grad.item())