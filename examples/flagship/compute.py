"""Every number shown on examples/flagship/index.html comes from this script.

Run:  python3 examples/flagship/compute.py  > examples/flagship/data.json
Pure standard library (Python ≥ 3.8). Deterministic: fixed seeds, no clock, no I/O
besides stdout. Logits are illustrative assumptions, not outputs of any real model;
the calibration study is a seeded simulation of the *method* of Guo et al. (2017),
not a reproduction of their numbers.
"""
import json
import math
import random

# --- 1. Illustrative next-token logits ("今天的天气很…") -------------------------
TOKENS = ["好", "热", "冷", "晴朗", "糟糕", "闷"]
LOGITS = [3.2, 2.5, 1.9, 1.1, 0.4, -0.3]

# Illustrative teacher logits for distillation ("这张图片是…")
TEACHER_CLASSES = ["猫", "狗", "狐狸", "汽车", "卡车"]
TEACHER_LOGITS = [9.0, 5.5, 4.5, -1.0, -1.5]


def softmax(z, t=1.0):
    m = max(v / t for v in z)
    e = [math.exp(v / t - m) for v in z]
    s = sum(e)
    return [v / s for v in e]


def entropy(p):
    return -sum(q * math.log(q) for q in p if q > 0)


def variance_under(p, z):
    mean = sum(q * v for q, v in zip(p, z))
    return sum(q * (v - mean) ** 2 for q, v in zip(p, z))


def r(x, n=4):
    return float(f"{x:.{n}g}") if abs(x) < 1e-3 and x != 0 else round(x, n)


out = {"tokens": TOKENS, "logits": LOGITS}

# Entropy curve and its derivative check: dH/dT = Var_p(z) / T^3
curve = []
t = 0.1
while t <= 5.0001:
    p = softmax(LOGITS, t)
    h = entropy(p)
    curve.append({
        "t": round(t, 2),
        "H": round(h, 6),
        "perplexity": round(math.exp(h), 6),
        "pmax": round(max(p), 6),
        "dHdT": round(variance_under(p, LOGITS) / t ** 3, 6),
    })
    t += 0.05
out["curve"] = curve
out["logK"] = round(math.log(len(LOGITS)), 6)

# Finite-difference check of the derivation at T = 1
eps = 1e-5
fd = (entropy(softmax(LOGITS, 1 + eps)) - entropy(softmax(LOGITS, 1 - eps))) / (2 * eps)
analytic = variance_under(softmax(LOGITS, 1.0), LOGITS) / 1.0 ** 3
out["derivative_check"] = {"T": 1.0, "finite_difference": round(fd, 6), "analytic": round(analytic, 6)}

# Small multiples
out["multiples"] = {str(tt): [round(v, 6) for v in softmax(LOGITS, tt)] for tt in (0.25, 0.5, 1.0, 2.0, 4.0)}

# KPIs at T = 1
p1 = softmax(LOGITS, 1.0)
out["kpi_T1"] = {
    "pmax": round(max(p1), 6),
    "H": round(entropy(p1), 6),
    "perplexity": round(math.exp(entropy(p1)), 6),
    "tail": round(sum(sorted(p1, reverse=True)[3:]), 6),
}

# Distillation illustration
out["teacher"] = {
    "classes": TEACHER_CLASSES,
    "logits": TEACHER_LOGITS,
    "T1": [float(f"{v:.6g}") for v in softmax(TEACHER_LOGITS, 1.0)],
    "T4": [round(v, 6) for v in softmax(TEACHER_LOGITS, 4.0)],
}

# --- 2. Sampling: 1 000 draws per temperature, seed 7 -----------------------------
sampling = {}
for tt in (0.5, 1.0, 2.0):
    rng = random.Random(7)
    p = softmax(LOGITS, tt)
    draws = rng.choices(range(len(TOKENS)), weights=p, k=1000)
    counts = [draws.count(i) for i in range(len(TOKENS))]
    sampling[str(tt)] = {"expected": [round(1000 * q, 3) for q in p], "counts": counts}
out["sampling"] = sampling

# --- 3. Temperature scaling on a seeded simulation --------------------------------
# A K-class "model" reports softmax(z). Labels are drawn from softmax(z / T_TRUE),
# i.e. the world is flatter than the model believes (T_TRUE > 1 → over-confidence).
K, N, N_CAL, T_TRUE, SIGMA, SEED = 5, 20000, 5000, 2.0, 2.5, 2026
rng = random.Random(SEED)
samples = []
for _ in range(N):
    z = [rng.gauss(0.0, SIGMA) for _ in range(K)]
    y = rng.choices(range(K), weights=softmax(z, T_TRUE), k=1)[0]
    samples.append((z, y))
cal, test = samples[:N_CAL], samples[N_CAL:]


def nll(data, t):
    total = 0.0
    for z, y in data:
        m = max(v / t for v in z)
        lse = m + math.log(sum(math.exp(v / t - m) for v in z))
        total += lse - z[y] / t
    return total / len(data)


def golden(f, a, b, tol=1e-5):
    g = (math.sqrt(5) - 1) / 2
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd_ = f(c), f(d)
    while b - a > tol:
        if fc < fd_:
            b, d, fd_ = d, c, fc
            c = b - g * (b - a)
            fc = f(c)
        else:
            a, c, fc = c, d, fd_
            d = a + g * (b - a)
            fd_ = f(d)
    return (a + b) / 2


T_HAT = golden(lambda t: nll(cal, t), 0.05, 10.0)

BINS = 15


def reliability(data, t):
    bins = [[0, 0.0, 0] for _ in range(BINS)]  # count, sum confidence, correct
    correct_total = 0
    for z, y in data:
        p = softmax(z, t)
        conf = max(p)
        pred = p.index(conf)
        b = min(BINS - 1, int(conf * BINS))
        bins[b][0] += 1
        bins[b][1] += conf
        bins[b][2] += int(pred == y)
        correct_total += int(pred == y)
    ece = sum(n / len(data) * abs(c / n - s / n) for n, s, c in bins if n)
    table = [
        {"lo": round(i / BINS, 6), "hi": round((i + 1) / BINS, 6), "n": n,
         "confidence": round(s / n, 6) if n else None, "accuracy": round(c / n, 6) if n else None}
        for i, (n, s, c) in enumerate(bins)
    ]
    return {"ece": round(ece, 6), "accuracy": round(correct_total / len(data), 6), "nll": round(nll(data, t), 6), "bins": table}


before, after = reliability(test, 1.0), reliability(test, T_HAT)
out["calibration"] = {
    "setup": {"K": K, "N": N, "N_cal": N_CAL, "N_test": N - N_CAL, "T_true": T_TRUE, "sigma": SIGMA, "seed": SEED, "bins": BINS},
    "T_hat": round(T_HAT, 6),
    "before": before,
    "after": after,
}

print(json.dumps(out, ensure_ascii=False, indent=1))
