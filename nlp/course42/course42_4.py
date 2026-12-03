import torch

x = torch.tensor(3.0, requires_grad=True)

y = x * 4
z = y ** 2

z.backward()

print("x:", x.item())
print("y:", y.item())
print("z:", z.item())
print("x.grad:", x.grad.item())