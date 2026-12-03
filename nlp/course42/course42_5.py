import torch

x = torch.tensor(2.0)
w1 = torch.tensor(3.0, requires_grad=True)
w2 = torch.tensor(4.0, requires_grad=True)
y = 3 * w1 * x + 2 * w2
y.backward()
print("y:", y.item())
print("w1.grad:",w1.grad.item()) # 6
print("w2.grad:",w2.grad.item()) #2