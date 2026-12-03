import torch

x = torch.tensor(3.0)
w = torch.tensor(1.0, requires_grad=True)
target = torch.tensor(6.0)

optimizer = torch.optim.SGD([w], lr=0.1)
for epoch in range(10):
    optimizer.zero_grad()

    y_pred = w * x
    loss = (y_pred - target) ** 2
    loss.backward()

    # 5. 更新参数
    print(
        f"第{epoch + 1}轮 | "
        f"w={w.item():.4f} | "
        f"梯度={w.grad.item():.4f} | "
        f"预测值={y_pred.item():.4f} | "
        f"Loss={loss.item():.4f}"
    )

    optimizer.step()

