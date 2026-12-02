import torch
x = torch.tensor(4.0,requires_grad=True)
y = 2*x
z = y ** 2
z.backward()

print("x的值",x.item())
print("y的值",y.item())
print("z的值",z.item())
print("x的梯度",x.grad.item())