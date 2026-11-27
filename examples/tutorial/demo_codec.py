from bpe import BPETokenizer

tok = BPETokenizer.load("bpe-512.json")
ids = tok.encode("面包店七点开门，sourdough 九点出炉。")
print(*ids)
print(tok.decode(ids))
