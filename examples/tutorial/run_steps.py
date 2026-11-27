"""Reproduce every terminal output shown in the tutorial page.

    python3 run_steps.py bytes | pairs | merge | train | codec | roundtrip
    python3 run_steps.py debug | trace | faq
    python3 run_steps.py stats   # JSON consumed by build.py (numbers, tables, figures)

Run from this folder. Standard library only; output is deterministic.
Each step uses only the bpe.py functions written up to that step, so
`python3 run_steps.py bytes` already works when bpe.py holds just to_bytes().
"""
import difflib
import json
import os
import platform
import sys
from collections import Counter

import bpe

HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB_SIZE = 512
CHECK_SIZES = [256, 300, 384, 448, VOCAB_SIZE]  # vocab sizes the page script verifies itself on
SAMPLES = [  # held-out sentences: none of them occurs in corpus.txt
    "",
    "分词器把文本切成 token：Hello, 世界！🙂",
    "Wait... 1000 个 aaa",
    "Hmm...",
    "👋🏽 与 👩‍💻：一个字形，好几个码位",
    "é 与 é 看起来一样，字节不同",
]
DEMO = "面包店七点开门，sourdough 九点出炉。"


def corpus():
    with open(os.path.join(HERE, "corpus.txt"), encoding="utf-8") as f:
        return f.read()


def is_utf8(data):
    try:
        data.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


def show(token):
    """Readable form of a token's bytes: the text if it is valid UTF-8, else hex."""
    return repr(token.decode("utf-8")) if is_utf8(token) else token.hex(" ") + " (不完整的 UTF-8)"


def trained(merge_fn=None):
    """Train on corpus.txt, optionally with another merge() swapped into bpe.py."""
    original = bpe.merge
    if merge_fn:
        bpe.merge = merge_fn
    try:
        tok, log = bpe.BPETokenizer(), []
        tok.train(corpus(), VOCAB_SIZE, on_merge=lambda *m: log.append(m))
        return tok, log
    finally:
        bpe.merge = original


def replay(tok, text, merge_fn=None):
    """The obvious encoder: apply every merge, in learning order, to the whole text."""
    merge_fn = merge_fn or bpe.merge
    ids = bpe.to_bytes(text)
    for pair, new_id in tok.merges.items():
        ids = merge_fn(ids, pair, new_id)
    return ids


# ---- the six steps -------------------------------------------------------------
def step_bytes():
    from bpe import to_bytes
    for s in ["BPE", "分词", "🙂"]:
        print(f"to_bytes({s!r}) = {to_bytes(s)}")
    print("'分' 的 UTF-8 是 3 个字节：", "分".encode("utf-8").hex(" "))
    text = corpus()
    print(f"corpus.txt：{len(text)} 个字符，{len(to_bytes(text))} 个字节")


def step_pairs():
    from bpe import pair_counts, to_bytes
    print(f"pair_counts([1, 2, 1, 2, 3]) = {pair_counts([1, 2, 1, 2, 3])}")
    ids = to_bytes(corpus())
    counts = pair_counts(ids)
    print(f"corpus.txt：{len(ids) - 1} 个相邻对，{len(counts)} 种不同的对")
    print("出现最多的 5 对：")
    for pair, n in sorted(counts.items(), key=lambda kv: -kv[1])[:5]:
        print(f"  {n:4} 次  {str(pair):10}  {show(bytes(pair))}")


def step_merge():
    from bpe import merge, pair_counts, to_bytes
    for ids, pair in [([1, 2, 3, 1, 2], (1, 2)), ([97, 97, 97], (97, 97)),
                      ([97, 97, 97, 97], (97, 97))]:
        print(f"merge({ids}, {pair}, 256) = {merge(ids, pair, 256)}")
    ids = to_bytes(corpus())
    counts = pair_counts(ids)
    pair = max(counts, key=counts.get)
    after = merge(ids, pair, 256)
    print(f"把 {pair} 合并成 256：{len(ids)} -> {len(after)} 个 id，"
          f"少了 {len(ids) - len(after)} 个")


def step_train():
    from bpe import to_bytes
    text = corpus()
    print(f"在 corpus.txt（{len(to_bytes(text))} 字节）上训练，vocab_size={VOCAB_SIZE}")
    tok, log = trained()
    for k, (pair, new_id, count, length) in enumerate(log, start=1):
        if k <= 10 or k == len(log):
            print(f"  #{k:<3} {str(pair):10} -> {new_id}  {count:3} 次"
                  f"  剩 {length:4} 个  {show(tok.vocab[new_id])}")
        elif k == 11:
            print(f"  …… 第 11–{len(log) - 1} 次合并省略 ……")
    final = log[-1][3]
    print(f"学到 {len(tok.merges)} 条合并，词表共 {len(tok.vocab)} 个 id")
    print(f"{len(to_bytes(text))} 字节 -> {final} 个 token，"
          f"平均每个 token {len(to_bytes(text)) / final:.2f} 字节")


def step_codec():
    from bpe import to_bytes
    tok, _ = trained()
    ids = tok.encode(DEMO)
    print(f"text = {DEMO!r}")
    print(f"encode(text) = {ids}")
    print(f"{len(to_bytes(DEMO))} 字节 -> {len(ids)} 个 token，逐个看（hex 表示不完整的 UTF-8）：")
    shown = [repr(tok.vocab[i].decode("utf-8")) if is_utf8(tok.vocab[i]) else tok.vocab[i].hex(" ")
             for i in ids]
    for row in range(0, len(shown), 8):
        print("  " + " | ".join(shown[row:row + 8]))
    print(f"decode(encode(text)) == text：{tok.decode(ids) == DEMO}")
    pieces = "".join(tok.decode([i]) for i in ids)
    print(f"逐个 decode 再拼接：{pieces!r}，等于 text：{pieces == DEMO}")
    texts = [corpus()] + SAMPLES
    same = all(tok.encode(t) == replay(tok, t) for t in texts)
    print(f"encode 与按顺序重放全部合并的结果一致（corpus.txt 和 {len(SAMPLES)} 个例句）：{same}")


def step_roundtrip():
    from bpe import to_bytes
    tok, _ = trained()
    ok = 0
    for s in SAMPLES:
        ids = tok.encode(s)
        good = tok.decode(ids) == s
        ok += good
        print(f"{'ok' if good else 'FAIL':4}  {len(to_bytes(s)):3} 字节 -> {len(ids):3} 个 token  {s!r}")
    print(f"{ok}/{len(SAMPLES)} 条往返一致")


# ---- the debugging example -------------------------------------------------------
def step_debug():
    """Symptom: test_bpe.py and three round trips, run with the first merge() swapped in."""
    import unittest
    import buggy_merge
    from bpe import merge
    original, bpe.merge = bpe.merge, buggy_merge.merge
    try:
        import test_bpe  # binds test_bpe.merge to the swapped-in function
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_bpe)
        result = unittest.TestResult()
        suite.run(result)
    finally:
        bpe.merge = original
    print("把第一版 merge（buggy_merge.py）换进 bpe.py，再跑 test_bpe.py：")
    failed = {}
    for test, trace in result.failures + result.errors:
        name = getattr(test, "test_case", test)._testMethodName
        sub = test.params.get("text") if hasattr(test, "params") else None
        first = next(l for l in trace.splitlines() if l.split(":")[0].endswith("Error"))
        failed.setdefault(name, []).append((sub, first))
    for name in sorted(unittest.defaultTestLoader.getTestCaseNames(test_bpe.RoundTripTest)):
        for sub, first in failed.get(name, []):
            print(f"  FAIL  {name}" + (f"（text={sub!r}）" if sub is not None else ""))
            print(f"        {first}")
        if name not in failed:
            print(f"  ok    {name}")
    bad, _ = trained(buggy_merge.merge)
    print(f"用第一版 merge 训练（vocab_size={VOCAB_SIZE}），再往返 3 个句子：")
    for s in ["Wait... 1000 个 aaa", "Hmm...", "the city was still waking up..."]:
        original, bpe.merge = bpe.merge, buggy_merge.merge
        try:
            ids = bad.encode(s)
            back = bad.decode(ids)
        finally:
            bpe.merge = original
        print(f"  {'ok  ' if back == s else 'FAIL'}  {s!r} -> {back!r}")


def step_trace():
    """Cause: the first merge() step by step, and how far the damage reached."""
    import buggy_merge
    from bpe import to_bytes
    good, _ = trained()
    bad, _ = trained(buggy_merge.merge)
    ids, pair, new_id = [46, 46, 46], (46, 46), good.merges[(46, 46)]
    positions = [i for i in range(len(ids) - 1) if (ids[i], ids[i + 1]) == pair]
    out = list(ids)
    print(f"第一版处理 {ids}，pair={pair}，new_id={new_id}：")
    print(f"  positions = {positions}")
    for i in reversed(positions):
        out[i:i + 2] = [new_id]
        print(f"  i={i}：out[{i}:{i + 2}] = [{new_id}]，out 变成 {out}")
    assert out == buggy_merge.merge(ids, pair, new_id)
    print(f"  结果解码为 {good.decode(out)!r}，少了一个 '.'")
    space = good.merges[(46, 32)]
    print(f"'Wait... ' 没出错，因为 (46, 32) = {space} 比 (46, 46) = {new_id} 学得早：")
    print(f"  encode('Wait... ') = {good.encode('Wait... ')}")
    text = to_bytes(corpus())
    kept = b"".join(bad.vocab[i] for i in replay(bad, corpus(), buggy_merge.merge))
    print(f"训练文本也被改动：经第一版处理后少了 {len(text) - len(kept)} 个字节")
    ops = difflib.SequenceMatcher(None, bytes(text), kept, autojunk=False).get_opcodes()
    for tag, i1, i2, j1, _ in ops:
        if tag != "equal":
            print(f"  {around(bytes(text), i1, i2)!r} -> {around(kept, j1, j1)!r}")
    k = next(k for k, (a, b) in enumerate(zip(good.merges, bad.merges), start=1) if a != b)
    for name, tok in [("修好后", good), ("第一版", bad)]:
        p = list(tok.merges)[k - 1]
        print(f"{name}的第 {k} 次合并：{p} -> {tok.merges[p]} {show(tok.vocab[tok.merges[p]])}")


def around(buf, lo, hi):
    """The two words around buf[lo:hi], for printing where bytes went missing."""
    start = buf.rfind(b" ", 0, buf.rfind(b" ", 0, lo)) + 1
    ends = [p for p in (buf.find(b" ", hi), buf.find(b"\n", hi)) if p != -1]
    return buf[start:min(ends or [len(buf)])].decode("utf-8", "replace")


def step_faq():
    from bpe import BPETokenizer, pair_counts
    tok, _ = trained()
    partial = next(i for i, b in tok.vocab.items() if i >= 256 and not is_utf8(b))
    print(f"decode([{partial}]) = {tok.decode([partial])!r}   # {tok.vocab[partial]!r}")
    for call in [lambda: tok.decode([partial], errors="strict"),
                 lambda: BPETokenizer().train("abc", 100),
                 lambda: tok.decode([9999]),
                 lambda: BPETokenizer.load("missing.json")]:
        try:
            call()
        except Exception as e:  # show the exact exception a reader would see
            print(f"{type(e).__name__}: {e}")
    counts = pair_counts([1, 2, 3, 1, 2, 3])
    print(f"pair_counts([1, 2, 3, 1, 2, 3]) = {counts}")
    print(f"max(counts, key=counts.get) = {max(counts, key=counts.get)}")
    small = BPETokenizer()
    print(f"BPETokenizer().train('abcabc', 300) = {small.train('abcabc', 300)}   # merges: {list(small.merges)}")


# ---- numbers for the page ----------------------------------------------------------
def prefix_info(prefix, text):
    """Code points whose UTF-8 starts with `prefix`, and the corpus characters among them."""
    cps = [c for c in range(0x80, 0x110000) if not 0xD800 <= c <= 0xDFFF
           and chr(c).encode("utf-8").startswith(prefix) and len(chr(c).encode("utf-8")) > len(prefix)]
    seen = Counter(ch for ch in text if ch.encode("utf-8").startswith(prefix))
    return {"first": f"U+{cps[0]:04X}", "last": f"U+{cps[-1]:04X}", "n": len(cps),
            "chars": [[ch, n] for ch, n in seen.most_common()]}


def step_stats():
    from bpe import pair_counts, to_bytes
    text = corpus()
    tok, log = trained()
    merges = []
    for k, (pair, new_id, count, length) in enumerate(log, start=1):
        data = tok.vocab[new_id]
        merges.append({"rank": k, "id": new_id, "pair": list(pair), "count": count,
                       "len_after": length, "hex": data.hex(" "), "nbytes": len(data),
                       "text": data.decode("utf-8") if is_utf8(data) else None})

    def pieces(s):
        return [{"id": i, "hex": tok.vocab[i].hex(" "),
                 "text": tok.vocab[i].decode("utf-8") if is_utf8(tok.vocab[i]) else None}
                for i in tok.encode(s)]

    samples = []
    for s in SAMPLES + [DEMO]:
        ids = tok.encode(s)
        samples.append({"text": s, "chars": len(s), "bytes": len(to_bytes(s)), "tokens": len(ids),
                        "ids": ids, "ok": tok.decode(ids) == s, "pieces": pieces(s)})
    files = {}
    for name in ["bpe.py", "test_bpe.py", "run_steps.py", "buggy_merge.py", "demo_train.py",
                 "demo_codec.py", "corpus.txt"]:
        with open(os.path.join(HERE, name), encoding="utf-8") as f:
            body = f.read().splitlines()
        files[name] = {"lines": len(body), "blank": sum(1 for x in body if not x.strip())}
    partial_first = [m for m in merges if m["text"] is None][:3]

    # Ids from tokenizers actually trained at smaller vocab sizes: the page script checks
    # its own encoder against them, and prefix_ok shows a smaller vocab_size learns exactly
    # the first vocab_size - 256 merges of the 512 run.
    texts, runs, prefix_ok = SAMPLES + [DEMO], [], True
    for size in CHECK_SIZES:
        small = bpe.BPETokenizer()
        small.train(text, size)
        prefix_ok = prefix_ok and list(small.merges) == list(tok.merges)[:size - 256]
        runs.append({"vocab_size": size, "ids": [small.encode(s) for s in texts]})

    # The buggy merge(): where its training run first differs, and what it did to corpus.txt.
    import buggy_merge
    bad, _ = trained(buggy_merge.merge)
    diverge = next(k for k, (a, b) in enumerate(zip(tok.merges, bad.merges), start=1) if a != b)
    kept = b"".join(bad.vocab[i] for i in replay(bad, text, buggy_merge.merge))

    # The first round in which two pairs share the top count; max() kept the one seen first.
    ids, tie = to_bytes(text), None
    for k, (pair, new_id) in enumerate(tok.merges.items(), start=1):
        counts = pair_counts(ids)
        top = [p for p, c in counts.items() if c == counts[pair]]
        if len(top) > 1:
            tie = {"rank": k, "count": counts[pair], "pairs": [list(p) for p in top], "chosen": list(pair)}
            break
        ids = bpe.merge(ids, pair, new_id)

    # 4-byte characters (the corpus's emoji): is every byte of them still its own token?
    starts, pos = [], 0
    for ch in text:
        if len(ch.encode("utf-8")) == 4:
            starts.append(pos)
        pos += len(ch.encode("utf-8"))
    spans, pos = [], 0
    for i in tok.encode(text):
        spans.append((pos, pos + len(tok.vocab[i])))
        pos += len(tok.vocab[i])
    split4 = all(b - a == 1 for a, b in spans if any(s < b and a < s + 4 for s in starts))
    out = {
        "python": platform.python_implementation() + " " + platform.python_version(),
        "platform": f"{platform.system()} {platform.machine()}",
        "corpus": {"chars": len(text), "bytes": len(to_bytes(text)),
                   "paragraphs": len([p for p in text.split("\n\n") if p.strip()]),
                   "emoji": sum(1 for ch in text if ord(ch) >= 0x1F000)},
        "pairs": {"total": len(to_bytes(text)) - 1, "distinct": len(pair_counts(to_bytes(text)))},
        "vocab_size": VOCAB_SIZE, "n_merges": len(tok.merges), "vocab_len": len(tok.vocab),
        "final_len": log[-1][3], "merges": merges,
        "partial_tokens": sum(1 for m in merges if m["text"] is None),
        "emoji_merges": sum(1 for m in merges if m["hex"].startswith("f0")),
        "emoji_pair": pair_counts(to_bytes(text)).get((0xF0, 0x9F), 0),  # first two bytes of a 4-byte emoji
        "prefixes": [dict(rank=m["rank"], hex=m["hex"], **prefix_info(bytes.fromhex(m["hex"]), text))
                     for m in partial_first],
        "samples": samples, "demo": DEMO, "files": files,
        "held_out": all(s not in text for s in SAMPLES if s),
        "tie": tie, "four_byte": {"n": len(starts), "split": split4},
        "checks": {"texts": texts, "runs": runs, "prefix_ok": prefix_ok},
        "debug": {"diverge": diverge, "lost_bytes": len(to_bytes(text)) - len(kept),
                  "good_text": show(tok.vocab[list(tok.merges.values())[diverge - 1]]),
                  "bad_text": show(bad.vocab[list(bad.merges.values())[diverge - 1]])},
        "model": [list(p) for p in tok.merges],
    }
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    print()


STEPS = {"bytes": step_bytes, "pairs": step_pairs, "merge": step_merge, "train": step_train,
         "codec": step_codec, "roundtrip": step_roundtrip, "debug": step_debug,
         "trace": step_trace, "faq": step_faq, "stats": step_stats}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in STEPS:
        sys.exit("usage: python3 run_steps.py " + " | ".join(STEPS))
    STEPS[sys.argv[1]]()
