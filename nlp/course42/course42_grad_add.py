import torch

x = torch.tensor(2.0, requires_grad=True)

y = x ** 2

y.backward()
print("第一次梯度：", x.grad)

x.grad.zero_()

y = x ** 3

y.backward()
print("第二次梯度：", x.grad)