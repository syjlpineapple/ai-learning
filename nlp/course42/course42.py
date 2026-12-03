import torch

"""
用 PyTorch 创建 NLP 三维张量

"""

# 创建标量
a = torch.tensor(5)

# 创建向量
b = torch.tensor([1,2,3])

# 创建矩阵
c = torch.tensor([
    [1,2,3],
    [4,5,6]
])

print("标量：",a)
print("标量维度：",a.ndim)
print("标量形状：", a.shape)

print("\n标量：",b)
print("标量维度：",b.ndim)
print("标量形状：", b.shape)


print("\n标量：",c)
print("标量维度：",c.ndim)
print("标量形状：", c.shape)


