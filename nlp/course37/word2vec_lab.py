"""Train CBOW or Skip-gram on the same small, pretokenized Chinese corpus."""

from __future__ import annotations

import argparse
from importlib.metadata import version

from gensim.models import Word2Vec


def teaching_corpus() -> list[list[str]]:
    patterns = (
        (("配送", "送餐"), (
            "骑手 {} 很 及时", "今天 {} 特别 快", "订单 {} 没有 迟到", "这次 {} 按时 到达",
        )),
        (("口味", "味道"), (
            "这家 {} 偏 清淡", "菜品 {} 很 鲜美", "今天 {} 特别 香", "饭菜 {} 比较 可口",
        )),
        (("包装", "餐盒"), (
            "商家 {} 十分 结实", "外卖 {} 完整 干净", "新款 {} 不会 漏汤", "收到 {} 还是 完好",
        )),
    )
    sentences = [template.format(word).split() for words, templates in patterns
                 for template in templates for word in words]
    return sentences * 20


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--architecture", choices=["cbow", "skip-gram"], default="skip-gram")
    parser.add_argument("--window", type=int, default=2)
    parser.add_argument("--seed", type=int, default=37)
    args = parser.parse_args()
    if args.window < 1:
        parser.error("window must be positive.")

    sentences = teaching_corpus()
    model = Word2Vec(
        sentences, sg=int(args.architecture == "skip-gram"),
        vector_size=24, window=args.window, min_count=1, negative=5,
        hs=0, sample=0, shrink_windows=False, epochs=35, workers=1, seed=args.seed,
    )
    vectors = model.wv
    print(f"gensim={version('gensim')} architecture={args.architecture} window={args.window} seed={args.seed}")
    print(f"sentences={len(sentences)} vocabulary={len(vectors)} dimension={vectors.vector_size}")
    for first, second in [("配送", "送餐"), ("配送", "口味"), ("包装", "餐盒")]:
        print(f"{first}/{second}: {vectors.similarity(first, second):.3f}")
    print("配送 Top-3:", [word for word, _ in vectors.most_similar("配送", topn=3)])
    print("未登录词：", "自取" not in vectors)


if __name__ == "__main__":
    main()
