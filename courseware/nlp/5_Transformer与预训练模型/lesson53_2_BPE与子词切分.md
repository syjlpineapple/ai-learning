---
kind: lesson
outline: [2, 2]
time: 40 分钟
uses: [子词, BPE, merge rule, 训练期, 编码期, WordPiece]
---

# 第 53 课（二）：BPE 与子词切分

子词（subword）不是按完整词硬切，也不是永远按单个字符切。它把常见片段当作一个 token，把罕见词拆成多个较小片段。这样词表不会无限变大，也不会轻易把新词全部变成 `[UNK]`。

BPE（Byte Pair Encoding）是常见的子词算法之一。这里用字母玩具例子理解它的规则，不把它当成中文 BGE tokenizer 的实现。

## 1. BPE 学的是合并规则

训练开始时，玩具例子可以把 `lower` 看成：

```text
l o w e r
```

训练期会统计语料中相邻单位的出现情况，反复选择要合并的对。假设从训练语料中学到了以下顺序的规则：

```text
l + o  → lo
lo + w → low
e + r  → er
```

这些规则可把常见片段合并出来。规则是从训练语料中学得的，不是看到一条新输入时临时猜出来的。

## 2. 编码期只应用已学规则

编码期拿到 `lower` 或 `lowest` 时，不重新统计频率、不新增规则，只按既有规则依次合并：

```text
lower  : l o w e r   → lo w e r → low e r → [low, er]
lowest : l o w e s t → lo w e s t → low e s t → [low, e, s, t]
```

下面代码把规则直接写死，模拟“训练完成后”的编码。它特意没有训练过程，因为这一节要区分两件事：训练期学习规则，编码期只应用规则。

```python
def apply_merges(symbols, rules):
    for left, right in rules:
        merged = []
        i = 0
        while i < len(symbols):
            if i + 1 < len(symbols) and (symbols[i], symbols[i + 1]) == (left, right):
                merged.append(left + right)
                i += 2
            else:
                merged.append(symbols[i])
                i += 1
        symbols = merged
    return symbols

rules = [("l", "o"), ("lo", "w"), ("e", "r")]
print("规则:", ["".join(pair) + " -> " + "".join(pair) for pair in rules])
print("lower :", apply_merges(list("lower"), rules))
print("lowest:", apply_merges(list("lowest"), rules))
```

运行结果：

```text
规则: ['lo -> lo', 'low -> low', 'er -> er']
lower : ['low', 'er']
lowest: ['low', 'e', 's', 't']
```

`lowest` 没有变成一个整体 token，不是失败。它仍由已知的 `low` 和更小的字符单位组成，因此能被编码。

## 3. BPE、WordPiece 不是同一个算法

BPE 和 WordPiece 都属于子词切分思路，都会学习词表并让罕见词拆成较小单元，因此现象看起来相近。

但两者的**训练时选择词表项的规则不同**：BPE 以逐步合并高频相邻对为核心；WordPiece 用自己的评分准则选择词表项。不能因为两者都能把英文拆成片段，就把 WordPiece 叫成 BPE。

实际加载模型时，不要根据肉眼看到的 token 猜算法。应查看 tokenizer 的类型和模型资料。本机 BGE 的实测 tokenizer 是 `BertTokenizer`，它实际使用 WordPiece；详细输出见 [《用 Hugging Face Tokenizer 查看输入输出》](./lesson53_3_用HuggingFaceTokenizer查看输入输出.md)。

## 4. 子词带来的取舍

| 切分单位 | 优点 | 缺点 |
|---|---|---|
| 单字 | 简单，中文基线易实现 | 难保留常见片段，英文词会碎得多 |
| 整词 | 词义边界直观 | 词表大，新词容易变 `[UNK]` |
| 子词 | 常见片段可复用，少见词仍可拆开 | 规则和特殊符号必须与模型训练时一致 |

子词不是“切得越细越好”。token 切得更多，序列会变长，Transformer 的计算也会增加；切得过粗，则覆盖新词的能力变弱。

## 5. 小测与作业

**1.** BPE 的训练期和编码期分别做什么？

**2.** 已有规则 `l+o→lo`、`lo+w→low`、`e+r→er` 时，为什么 `lowest` 可以含有 `low`，却不一定含有 `er`？

**3.** “BPE 与 WordPiece 都是子词算法”能否推出“WordPiece 就是 BPE”？

<details><summary>答案</summary>

1. 训练期从语料学习合并规则或词表；编码期不再学习，只将已学规则用于新文本。
2. `lowest` 有连续的 `l o w`，没有连续的 `e r`，所以只能应用前两条规则。
3. 不能。它们目标相近，但训练时选择词表项的算法不同。

</details>

作业：在 `rules` 末尾增加 `("e", "s")` 和 `("es", "t")`，先预测 `lowest` 的输出，再运行验证。最后说明这代表了训练期的什么变化。
