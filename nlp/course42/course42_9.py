import torch

x = torch.tensor(3.0)
w = torch.tensor(1.0, requires_grad=True)
optimizer = torch.optim.SGD([w], lr=0.3)
target = torch.tensor(6.0)

for epoch in range(100):
    # 1. 清空旧梯度
    optimizer.zero_grad()

    # 2. 模型预测
    y_pred = w * x

    # 3. 计算Loss
    loss = (y_pred - target) ** 2

    # 4. 反向传播
    loss.backward()

    # 5. 更新参数
    optimizer.step()

    print(
        f"第{epoch + 1}轮 | "
        f"w={w.item():.4f} | "
        f"预测值={y_pred.item():.4f} | "
        f"Loss={loss.item():.4f}"
    )