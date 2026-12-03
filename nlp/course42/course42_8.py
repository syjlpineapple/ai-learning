import torch

w = torch.tensor(5.0, requires_grad=True)
optimizer = torch.optim.SGD([w], lr = 0.1)

optimizer.zero_grad()
loss = 8 * w
loss.backward()
print("第一次更新前的梯度:",w.grad.item())
optimizer.step()
print("第一次更新后w:",w.item())
optimizer.zero_grad()

loss = 4 * w
loss.backward()

print("第二次更新前的梯度", w.grad.item())
optimizer.step()
print("第二次更细后w：",w.item())



