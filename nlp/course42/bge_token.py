from sentence_transformers import SentenceTransformer

model = SentenceTransformer("BAAI/bge-small-zh-v1.5")
tokenizer = model.tokenizer

# 获取词表
vocab = tokenizer.get_vocab()

# 按照 Token ID 排序
vocab_list = sorted(vocab.items(), key=lambda x: x[1])

print("词表数量：", len(vocab_list))

# 保存完整词表
with open("bge_vocab.txt", "w", encoding="utf-8") as f:
    for token, token_id in vocab_list:
        f.write(f"{token_id}\t{token}\n")

# 查看前30个
for token, token_id in vocab_list[:30]:
    print(token_id, token)