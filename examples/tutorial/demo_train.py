from bpe import BPETokenizer

with open("corpus.txt", encoding="utf-8") as f:
    text = f.read()

tok = BPETokenizer()
n = tok.train(text, vocab_size=512)
tok.save("bpe-512.json")

size, tokens = len(text.encode("utf-8")), len(tok.encode(text))
print(f"learned {n} merges, vocab size {len(tok.vocab)}")
print(f"{size} bytes -> {tokens} tokens ({size / tokens:.2f} bytes/token)")
