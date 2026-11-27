import math, random

def softmax(logits, t=1.0):
    m = max(z / t for z in logits)              # subtract max: avoids overflow
    e = [math.exp(z / t - m) for z in logits]
    s = sum(e)
    return [v / s for v in e]

def entropy(p):
    return -sum(q * math.log(q) for q in p if q > 0)

tokens = ["好", "热", "冷", "晴朗", "糟糕", "闷"]
logits = [3.2, 2.5, 1.9, 1.1, 0.4, -0.3]       # illustrative, not from a model

for t in (0.5, 1.0, 2.0):
    p = softmax(logits, t)
    rng = random.Random(7)                       # same seed for every T
    draws = rng.choices(tokens, weights=p, k=1000)
    top = ", ".join(f"{w}:{draws.count(w)}" for w in tokens)
    print(f"T={t:<4} H={entropy(p):.3f}  {top}")
