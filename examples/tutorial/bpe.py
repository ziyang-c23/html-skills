"""Byte-pair encoding (BPE) on UTF-8 bytes, standard library only.

    python3 bpe.py train corpus.txt --vocab-size 512 -o bpe-512.json
    python3 bpe.py encode bpe-512.json "你好，BPE"
    python3 bpe.py decode bpe-512.json 228 189 160

Ids 0-255 are raw bytes; each merge learned in training adds one id.
"""
import argparse
import json


def to_bytes(text):
    """Text -> list of its UTF-8 byte values (0-255)."""
    return list(text.encode("utf-8"))


def pair_counts(ids):
    """Count adjacent pairs: [1, 2, 1, 2] -> {(1, 2): 2, (2, 1): 1}."""
    counts = {}
    for pair in zip(ids, ids[1:]):
        counts[pair] = counts.get(pair, 0) + 1
    return counts


def merge(ids, pair, new_id):
    """Replace `pair` with `new_id`, scanning left to right without overlaps."""
    out = []
    i = 0
    while i < len(ids):
        if i + 1 < len(ids) and (ids[i], ids[i + 1]) == pair:
            out.append(new_id)
            i += 2  # jump past both halves, so "aaa" -> [aa, a]
        else:
            out.append(ids[i])
            i += 1
    return out


class BPETokenizer:
    def __init__(self):
        self.merges = {}  # (left id, right id) -> new id, in learning order
        self.vocab = {i: bytes([i]) for i in range(256)}  # id -> its bytes

    def train(self, text, vocab_size, on_merge=None):
        """Learn up to vocab_size - 256 merges from text; return how many."""
        if vocab_size < 256:
            raise ValueError(f"vocab_size must be >= 256, got {vocab_size}")
        self.merges = {}
        self.vocab = {i: bytes([i]) for i in range(256)}
        ids = to_bytes(text)
        for new_id in range(256, vocab_size):
            counts = pair_counts(ids)
            if not counts:
                break
            pair = max(counts, key=counts.get)  # ties: first seen in text
            if counts[pair] < 2:
                break  # a pair seen once is not worth a new id
            ids = merge(ids, pair, new_id)
            self.merges[pair] = new_id
            self.vocab[new_id] = self.vocab[pair[0]] + self.vocab[pair[1]]
            if on_merge:
                on_merge(pair, new_id, counts[pair], len(ids))
        return len(self.merges)

    def encode(self, text):
        """Text -> ids, applying merges in the order they were learned."""
        ids = to_bytes(text)
        while len(ids) >= 2:
            pairs = set(zip(ids, ids[1:]))
            pair = min(pairs, key=lambda p: self.merges.get(p, float("inf")))
            if pair not in self.merges:
                break  # no learned merge applies any more
            ids = merge(ids, pair, self.merges[pair])
        return ids

    def decode(self, ids, errors="replace"):
        """Ids -> text. Broken UTF-8 becomes U+FFFD unless errors="strict"."""
        data = b"".join(self.vocab[i] for i in ids)
        return data.decode("utf-8", errors=errors)

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"merges": list(self.merges)}, f)

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            pairs = json.load(f)["merges"]
        tok = cls()
        for new_id, (a, b) in enumerate(pairs, start=256):
            tok.merges[(a, b)] = new_id
            tok.vocab[new_id] = tok.vocab[a] + tok.vocab[b]
        return tok


def main(argv=None):
    cli = argparse.ArgumentParser(description="Byte-level BPE tokenizer.")
    sub = cli.add_subparsers(dest="command", required=True)
    train = sub.add_parser("train", help="learn merges from a UTF-8 file")
    train.add_argument("corpus")
    train.add_argument("--vocab-size", type=int, default=512)
    train.add_argument("-o", "--out", required=True)
    enc = sub.add_parser("encode", help="print the token ids of TEXT")
    enc.add_argument("model")
    enc.add_argument("text")
    dec = sub.add_parser("decode", help="print the text of IDS")
    dec.add_argument("model")
    dec.add_argument("ids", type=int, nargs="+")
    args = cli.parse_args(argv)

    if args.command == "train":
        with open(args.corpus, encoding="utf-8") as f:
            text = f.read()
        tok = BPETokenizer()
        n = tok.train(text, args.vocab_size)
        tok.save(args.out)
        size, tokens = len(to_bytes(text)), len(tok.encode(text))
        print(f"learned {n} merges, vocab size {256 + n}")
        print(f"{size} bytes -> {tokens} tokens ({size / tokens:.2f} bytes/token)")
        print(f"saved {args.out}")
    else:
        tok = BPETokenizer.load(args.model)
        if args.command == "encode":
            print(*tok.encode(args.text))
        else:
            print(tok.decode(args.ids))


if __name__ == "__main__":
    main()
