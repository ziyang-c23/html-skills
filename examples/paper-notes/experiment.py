"""Every number on examples/paper-notes/index.html comes from this script.

Run:  python3 examples/paper-notes/experiment.py > examples/paper-notes/experiment.json
Standard library only (Python >= 3.8). Deterministic: fixed seeds, no clock, no file
I/O; the JSON goes to stdout. Runs in well under a minute.

Scope. A toy check of the *behaviour* that Kingma & Ba (ICLR 2015, arXiv:1412.6980)
describe -- per-coordinate step sizes, steps bounded by alpha, initialisation bias
correction -- plus the online counterexample of Reddi, Kale & Kumar (ICLR 2018).
It reproduces no experiment, dataset or number from either paper.

Parts
  0. The defaults the page quotes, read from adam_step's signature, and quantities derived
     from them (memory horizons 1/(1 - beta), the Section 2.1 bound factor).
  1. Worked example: the first two Adam steps by hand (g1 = 2, g2 = -1), and a variant.
  2. Bias correction: Monte-Carlo check of E[m_t] = (1 - beta1^t) E[g]; how much larger
     early steps get without it; the sparse-gradient bound of Section 2.1.
  3. Noisy ill-conditioned quadratic: SGD, SGD + momentum, Adam; learning rates tuned on
     separate seeds; the same problem axis-aligned and rotated by 45 degrees.
  4. Ablation: beta2 x bias correction at the tuned Adam stepsize.
  5. Scale invariance: multiply every gradient by c.
  6. Online counterexample (Reddi et al. 2018, Theorem 1 setting): Adam vs AMSGrad, plus the
     per-period step sizes that explain the outcome.
"""
import inspect
import json
import platform
import random

# >>> snippet: update rule (index.html shows these lines verbatim; they run on their own)
import math


def adam_step(theta, g, state, alpha=0.001, beta1=0.9, beta2=0.999, eps=1e-8,
              bias_correction=True):
    """One Adam update (Kingma & Ba 2015, Algorithm 1), element-wise on lists.

    Start with state = {"t": 0, "m": [0.0] * n, "v": [0.0] * n}.
    """
    state["t"] += 1
    t = state["t"]
    state["m"] = [beta1 * m + (1 - beta1) * gi for m, gi in zip(state["m"], g)]
    state["v"] = [beta2 * v + (1 - beta2) * gi * gi for v, gi in zip(state["v"], g)]
    m_hat, v_hat = state["m"], state["v"]
    if bias_correction:  # divide out the (1 - beta^t) left by the zero init
        m_hat = [m / (1 - beta1 ** t) for m in m_hat]
        v_hat = [v / (1 - beta2 ** t) for v in v_hat]
    return [p - alpha * m / (math.sqrt(v) + eps)
            for p, m, v in zip(theta, m_hat, v_hat)]
# <<< snippet


def sgd_step(theta, g, lr):
    return [p - lr * gi for p, gi in zip(theta, g)]


def momentum_step(theta, g, state, lr, beta=0.9):
    """Heavy-ball momentum: u <- beta * u + g, theta <- theta - lr * u."""
    state["u"] = [beta * u + gi for u, gi in zip(state["u"], g)]
    return [p - lr * u for p, u in zip(theta, state["u"])]


def r(x, n=6):
    """Round for JSON to n significant digits (keeps tiny losses readable)."""
    if x is None or x != x or x in (float("inf"), float("-inf")):
        return None
    return float(f"{x:.{n}g}")


def median(xs):
    xs = sorted(xs)
    k = len(xs)
    return xs[k // 2] if k % 2 else 0.5 * (xs[k // 2 - 1] + xs[k // 2])


# major version only: stdlib arithmetic and Mersenne Twister are deterministic across Python 3.x,
# so the committed JSON stays fresh across different Python 3.x environments.
out = {"meta": {"python": platform.python_version_tuple()[0]}}

# --- 0. Defaults ---------------------------------------------------------------------------
# The page quotes the paper's defaults; take them from the function that every run below calls.
DEF = {k: p.default for k, p in inspect.signature(adam_step).parameters.items()
       if isinstance(p.default, float)}
out["defaults"] = {
    **DEF,
    "horizon_m": round(1 / (1 - DEF["beta1"])),          # an EMA with decay beta remembers ~1/(1 - beta) steps
    "horizon_v": round(1 / (1 - DEF["beta2"])),
    "one_minus_beta1": r(1 - DEF["beta1"], 6),
    "sqrt_one_minus_beta2": r(math.sqrt(1 - DEF["beta2"]), 6),
    "bound_factor": r((1 - DEF["beta1"]) / math.sqrt(1 - DEF["beta2"]), 6),   # Section 2.1, first case
}

# --- 1. Worked example -----------------------------------------------------------------
def two_steps(g1, g2, bias_correction=True):
    st = {"t": 0, "m": [0.0], "v": [0.0]}
    th0 = [0.0]
    th1 = adam_step(th0, [g1], st, bias_correction=bias_correction)
    s1 = {"m": st["m"][0], "v": st["v"][0], "theta": th1[0], "delta": th1[0] - th0[0]}
    th2 = adam_step(th1, [g2], st, bias_correction=bias_correction)
    s2 = {"m": st["m"][0], "v": st["v"][0], "theta": th2[0], "delta": th2[0] - th1[0]}
    return s1, s2


G1, G2, SCALE = 2.0, -1.0, 100.0
s1, s2 = two_steps(G1, G2)
s1.update(m_hat=s1["m"] / (1 - 0.9), v_hat=s1["v"] / (1 - 0.999))
s2.update(m_hat=s2["m"] / (1 - 0.9 ** 2), v_hat=s2["v"] / (1 - 0.999 ** 2))
x1, x2 = two_steps(G1 * SCALE, G2 * SCALE)           # variant (a): every gradient x 100
n1, n2 = two_steps(G1, G2, bias_correction=False)   # variant (b): no bias correction
out["worked"] = {
    "g": [G1, G2],
    "step1": {k: r(v, 9) for k, v in s1.items()},
    "step2": {k: r(v, 9) for k, v in s2.items()},
    "scaled100": {"delta1": r(x1["delta"], 9), "delta2": r(x2["delta"], 9),
                  "max_abs_diff": r(max(abs(x1["delta"] - s1["delta"]), abs(x2["delta"] - s2["delta"])), 3),
                  "scale": SCALE, "g": [G1 * SCALE, G2 * SCALE]},
    "no_bc": {"delta1": r(n1["delta"], 9), "delta2": r(n2["delta"], 9),
              "sqrt_v1": r(math.sqrt(n1["v"]), 6)},
}

# --- 2. Bias correction ----------------------------------------------------------------
# 2a. Monte-Carlo: stationary gradients g_i ~ N(mu, sd^2); average m_t, v_t over many runs.
MC_RUNS, MC_SEED, MU, SD = 20000, 7, 1.0, 1.0
MC_T = (1, 2, 5, 10, 20, 50)
rng = random.Random(MC_SEED)
sums = {t: [0.0, 0.0, 0.0] for t in MC_T}       # sum m, sum v, sum m^2
for _ in range(MC_RUNS):
    m = v = 0.0
    for t in range(1, max(MC_T) + 1):
        g = rng.gauss(MU, SD)
        m = 0.9 * m + 0.1 * g
        v = 0.999 * v + 0.001 * g * g
        if t in sums:
            sums[t][0] += m
            sums[t][1] += v
            sums[t][2] += m * m
mc = []
for t in MC_T:
    em, ev = sums[t][0] / MC_RUNS, sums[t][1] / MC_RUNS
    se_m = math.sqrt(max(0.0, sums[t][2] / MC_RUNS - em * em) / MC_RUNS)   # standard error of mean m_t
    mc.append({"t": t, "mean_m": r(em, 5), "theory_m": r((1 - 0.9 ** t) * MU, 5), "se_m": r(se_m, 3),
               "mean_m_hat": r(em / (1 - 0.9 ** t), 5),
               "mean_v": r(ev, 5), "theory_v": r((1 - 0.999 ** t) * (MU * MU + SD * SD), 5),
               "mean_v_hat": r(ev / (1 - 0.999 ** t), 5)})


def first_t(beta, level=0.9):
    t = 1
    while 1 - beta ** t < level:
        t += 1
    return t


# 2b. Without correction and with a constant gradient, the step is
#     alpha * (1 - beta1^t) / sqrt(1 - beta2^t) instead of alpha. Peak of that factor:
mult = {}
for b2 in (0.99, 0.999, 0.9999):
    best_t, best = 1, 0.0
    for t in range(1, 100001):
        k = (1 - 0.9 ** t) / math.sqrt(1 - b2 ** t)
        if k > best:
            best_t, best = t, k
    mult[str(b2)] = {"first": r((1 - 0.9) / math.sqrt(1 - b2), 4), "peak": r(best, 4), "peak_t": best_t}

# 2c. Section 2.1 bound alpha * (1 - beta1) / sqrt(1 - beta2): reached only when a gradient
#     has been zero at every earlier step. Probe: g = 0 for t < K, g = 1 at t = K.
K = 10000
st = {"t": 0, "m": [0.0], "v": [0.0]}
th = [0.0]
for t in range(1, K + 1):
    prev = th[0]
    th = adam_step(th, [1.0 if t == K else 0.0], st)
sparse = {"K": K, "step_over_alpha": r(abs(th[0] - prev) / 0.001, 5), "bound": r(0.1 / math.sqrt(0.001), 5)}

out["bias"] = {"mc": {"runs": MC_RUNS, "seed": MC_SEED, "mu": MU, "sd": SD, "rows": mc},
               "t90": {"beta1": first_t(0.9), "beta2": first_t(0.999)},
               "no_bc_multiplier": mult, "sparse": sparse,
               # correcting m but not v: the first step is alpha / sqrt(1 - beta2) for any constant gradient
               "m_only_first": r(1 / math.sqrt(1 - 0.999), 4)}

# --- 3. Noisy ill-conditioned quadratic --------------------------------------------------
LAM = (0.01, 100.0)          # curvatures along the two eigen-directions: condition number 1e4
SIGMA = 0.01                 # std of additive Gaussian noise on each gradient coordinate
T = 3000
TUNE_SEEDS = list(range(1000, 1005))
EVAL_SEEDS = list(range(10))
LR_GRID = [1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 5e-3, 1e-2, 2e-2, 5e-2, 0.1, 0.2, 0.5, 1.0]
TAIL = 300                   # tuning score: mean loss over the last 300 steps
WINDOW = 200                 # "largest early step" is measured over the first 200 steps
DIVERGE = 1e6                # a run counts as diverged once the loss exceeds this (or is not finite)
OPTS = ("sgd", "momentum", "adam")
CURVE_STEPS = list(range(0, 101)) + list(range(110, 501, 10)) + list(range(525, T + 1, 25))


def make_problem(deg):
    """H = R diag(LAM) R^T; start at R (1, 1), so f(w0) is identical for every angle."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    l1, l2 = LAM
    H = ((c * c * l1 + s * s * l2, c * s * (l1 - l2)), (c * s * (l1 - l2), s * s * l1 + c * c * l2))
    return H, (c - s, s + c)


def f(H, w):
    return 0.5 * (w[0] * (H[0][0] * w[0] + H[0][1] * w[1]) + w[1] * (H[1][0] * w[0] + H[1][1] * w[1]))


def run(opt, lr, H, w0, seed, beta2=0.999, bias_correction=True, scale=1.0):
    rng = random.Random(seed)
    w = list(w0)
    state = {"t": 0, "m": [0.0, 0.0], "v": [0.0, 0.0], "u": [0.0, 0.0]}
    losses, ws, max_step = [f(H, w)], [tuple(w)], 0.0
    for t in range(1, T + 1):
        g = [scale * (H[i][0] * w[0] + H[i][1] * w[1] + SIGMA * rng.gauss(0.0, 1.0)) for i in (0, 1)]
        prev = w
        if opt == "sgd":
            w = sgd_step(w, g, lr)
        elif opt == "momentum":
            w = momentum_step(w, g, state, lr)
        else:
            w = adam_step(w, g, state, alpha=lr, beta2=beta2, bias_correction=bias_correction)
        if t <= WINDOW:
            max_step = max(max_step, max(abs(a - b) for a, b in zip(w, prev)))
        loss = f(H, w)
        if not math.isfinite(loss) or loss > DIVERGE:
            return {"diverged": t, "losses": losses}
        losses.append(loss)
        ws.append(tuple(w))
    return {"diverged": None, "losses": losses, "ws": ws, "max_step_over_lr": max_step / lr}


def tail_score(res):
    if res["diverged"]:
        return float("inf")
    tail = res["losses"][-TAIL:]
    return sum(tail) / len(tail)


def first_below(losses, level=1e-3):
    for t, v in enumerate(losses):
        if v <= level:
            return t
    return None


def summarise(runs, lr):
    ok = [x for x in runs if not x["diverged"]]
    finals = [tail_score(x) for x in ok]
    reach = [first_below(x["losses"]) for x in ok]
    hit = [x for x in reach if x is not None]
    return {
        "lr": lr,
        "diverged": len(runs) - len(ok),
        "final": {"med": r(median(finals), 4), "lo": r(min(finals), 4), "hi": r(max(finals), 4)},
        "at": {str(k): r(median([x["losses"][k] for x in ok]), 4) for k in (10, 100, 1000)},
        "reach": {"med": median(hit) if len(hit) == len(ok) else None, "hit": len(hit), "of": len(runs)},
        "max_step_over_lr": r(max(x["max_step_over_lr"] for x in ok), 4),
    }


quad = {"setup": {"lambda": list(LAM), "sigma": SIGMA, "T": T, "tune_seeds": TUNE_SEEDS, "eval_seeds": EVAL_SEEDS,
                  "lr_grid": LR_GRID, "tail": TAIL, "momentum_beta": 0.9, "level": 1e-3, "max_step_window": WINDOW, "diverge": DIVERGE,
                  "adam": {"beta1": 0.9, "beta2": 0.999, "eps": 1e-8}},
        "problems": {}}
for name, deg in (("axis", 0.0), ("rot45", 45.0)):
    H, w0 = make_problem(deg)
    prob = {"deg": deg, "f0": r(f(H, w0)), "w0": [r(w0[0], 4), r(w0[1], 4)], "H": [[r(x, 6) for x in row] for row in H],
            "sweep": {}, "tuned": {}, "results": {}, "curves": {"steps": CURVE_STEPS}}
    for opt in OPTS:
        scores = [median([tail_score(run(opt, lr, H, w0, s)) for s in TUNE_SEEDS]) for lr in LR_GRID]
        prob["sweep"][opt] = [r(x, 3) for x in scores]
        prob["tuned"][opt] = LR_GRID[min(range(len(LR_GRID)), key=lambda i: scores[i])]
    # Fresh seeds. "adam_default": the paper's alpha = 0.001, untuned.
    # "adam_nobc": the tuned Adam with only the bias correction removed (the ablation).
    plan = {"sgd": ("sgd", prob["tuned"]["sgd"], True), "momentum": ("momentum", prob["tuned"]["momentum"], True),
            "adam_default": ("adam", 0.001, True), "adam": ("adam", prob["tuned"]["adam"], True),
            "adam_nobc": ("adam", prob["tuned"]["adam"], False)}
    for key, (opt, lr, bc) in plan.items():
        runs = [run(opt, lr, H, w0, s, bias_correction=bc) for s in EVAL_SEEDS]
        prob["results"][key] = summarise(runs, lr)
        if key != "adam_default":
            ok = [x for x in runs if not x["diverged"]]
            prob["curves"][key] = [r(median([x["losses"][k] for x in ok]), 4) for k in CURVE_STEPS]
    quad["problems"][name] = prob
out["quad"] = quad

# --- 4. Ablation: beta2 x bias correction (axis-aligned problem, tuned Adam alpha) ---------
H, w0 = make_problem(0.0)
alpha = quad["problems"]["axis"]["tuned"]["adam"]
rows = []
for b2 in (0.99, 0.999, 0.9999):
    for bc in (True, False):
        sm = summarise([run("adam", alpha, H, w0, s, beta2=b2, bias_correction=bc) for s in EVAL_SEEDS], alpha)
        rows.append({"beta2": b2, "bias_correction": bc, "max_step_over_alpha": sm["max_step_over_lr"],
                     "at10": sm["at"]["10"], "at100": sm["at"]["100"], "final": sm["final"],
                     "diverged": sm["diverged"], "reach": sm["reach"]})
out["ablation"] = {"alpha": alpha, "beta1": 0.9, "rows": rows}

# --- 5. Scale invariance: multiply every stochastic gradient by c ------------------------
base = run("adam", alpha, H, w0, EVAL_SEEDS[0])
scale = []
for c in (1e3, 1e-3):
    other = run("adam", alpha, H, w0, EVAL_SEEDS[0], scale=c)
    diff = max(max(abs(a - b) for a, b in zip(p, q)) for p, q in zip(base["ws"], other["ws"]))
    scale.append({"c": c, "max_abs_diff_w": r(diff, 3)})
out["scale"] = {"alpha": alpha, "seed": EVAL_SEEDS[0], "runs": scale}

# --- 6. Online counterexample (Reddi, Kale & Kumar 2018, Section 3, Theorem 1) ------------
# F = [-1, 1]; f_t(x) = C x if t mod 3 == 1 else -x. With C > 2 the best fixed point is x* = -1.
# Theorem 1 setting: beta1 = 0, beta2 = 1 / (1 + C^2), alpha_t = alpha / sqrt(t), alpha < sqrt(1 - beta2).
C = 3.0
ALPHA_ON = 0.5
T_ON = 300000                                   # a multiple of 3: ends on a period boundary
TRACE_T = sorted({max(3, 3 * round(10 ** (k / 30) / 3)) for k in range(0, 165)} | {T_ON})
TRACE_T = [t for t in TRACE_T if t <= T_ON]
REGRET_T = (300, 3000, 30000, T_ON)


def online(beta1, beta2, x1, amsgrad=False, bias_correction=False, alpha=ALPHA_ON, eps=1e-8, trace=False,
           big=C, small=-1.0, period=3, T=T_ON):
    """Projected Adam / AMSGrad on the 1-D sequence. Like Reddi et al., Adam is run without
    the bias correction by default; AMSGrad is their Algorithm 2 (v_hat = running max of v)."""
    x, m, v, vmax, regret = x1, 0.0, 0.0, 0.0, 0.0
    marks, regrets = set(TRACE_T) if trace else set(), {}
    xs = []
    for t in range(1, T + 1):
        g = big if t % period == 1 else small
        regret += g * x - g * (-1.0)            # f_t(x_t) - f_t(x*)
        m = beta1 * m + (1 - beta1) * g
        v = beta2 * v + (1 - beta2) * g * g
        m_hat, v_hat = m, v
        if bias_correction:
            m_hat, v_hat = m / (1 - beta1 ** t), v / (1 - beta2 ** t)
        if amsgrad:
            vmax = max(vmax, v_hat)
            v_hat = vmax
        x = min(1.0, max(-1.0, x - alpha / math.sqrt(t) * m_hat / (math.sqrt(v_hat) + eps)))
        if t in marks:
            xs.append(r(x, 5))                   # iterate after t updates (t is a multiple of 3)
        if t in REGRET_T or t == T:
            regrets[str(t)] = r(regret / t, 4)
    return {"x": r(x, 6), "avg_regret": regrets, "trace": xs or None}


b2_thm = 1 / (1 + C * C)
online_out = {
    "setup": {"C": C, "alpha": ALPHA_ON, "T": T_ON, "beta2_theorem": r(b2_thm, 6), "alpha_bound": r(math.sqrt(1 - b2_thm), 6),
              "trace_t": TRACE_T, "regret_t": list(REGRET_T), "regret_at_plus1": r(2 * (C - 2) / 3, 6)},
    "runs": {}, "sweep": [],
}
for x1 in (1.0, 0.0, -1.0):
    online_out["runs"][f"{x1:+.0f}"] = {
        "adam": online(0.0, b2_thm, x1, trace=True),
        "adam_bc": online(0.0, b2_thm, x1, bias_correction=True),
        "amsgrad": online(0.0, b2_thm, x1, amsgrad=True, trace=True),
        "adam_defaults": online(0.9, 0.999, x1, bias_correction=True),
    }
SWEEP_X1, SWEEP_BETA1 = 0.0, 0.0
online_out["sweep_setup"] = {"x1": SWEEP_X1, "beta1": SWEEP_BETA1}
for b2 in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.99, 0.999):
    res = online(SWEEP_BETA1, b2, SWEEP_X1)
    online_out["sweep"].append({"beta2": b2, "x": res["x"], "avg_regret": res["avg_regret"][str(T_ON)]})


# 6a. Why Adam drifts to +1 and AMSGrad to -1 in the Theorem 1 setting. With beta1 = 0, m_t = g_t,
#      so each update is alpha_t * g_t / sqrt(v_hat_t). Once v has settled into its period-3 cycle,
#      record the three signed steps of one period in units of alpha_t (+ = towards x = +1).
#      alpha_t barely changes within a period at large t, so their sum is the net drift per period.
def period_steps(beta2, amsgrad, periods=400):
    v = vmax = 0.0
    steps = []
    for t in range(1, 3 * periods + 1):
        g = C if t % 3 == 1 else -1.0
        v = beta2 * v + (1 - beta2) * g * g
        vmax = max(vmax, v)
        if t > 3 * (periods - 1):
            steps.append(-g / math.sqrt(vmax if amsgrad else v))
    return {"steps": [r(s, 4) for s in steps], "net": r(sum(steps), 4)}


online_out["period"] = {"beta2": r(b2_thm, 6), "adam": period_steps(b2_thm, False),
                        "amsgrad": period_steps(b2_thm, True)}

# 6b. The synthetic online setting of Reddi et al., Section 5: f_t(x) = 1010 x every 101st step,
#     -10 x otherwise (x* = -1), with beta1 = 0.9. They use beta2 = 0.99; I also try 0.999.
T_SYN = 303000                                  # a multiple of 101: ends on a period boundary
syn = {"big": 1010.0, "small": -10.0, "period": 101, "T": T_SYN, "alpha": ALPHA_ON, "beta1": 0.9, "rows": []}
for b2 in (0.99, 0.999):
    for x1 in (1.0, 0.0, -1.0):
        kw = dict(big=1010.0, small=-10.0, period=101, T=T_SYN)
        a = online(0.9, b2, x1, **kw)
        abc = online(0.9, b2, x1, bias_correction=True, **kw)
        ams = online(0.9, b2, x1, amsgrad=True, **kw)
        syn["rows"].append({"beta2": b2, "x1": x1, "adam_x": a["x"], "adam_regret": a["avg_regret"][str(T_SYN)],
                            "adam_bc_x": abc["x"], "amsgrad_x": ams["x"], "amsgrad_regret": ams["avg_regret"][str(T_SYN)]})
online_out["synthetic"] = syn
out["online"] = online_out

print(json.dumps(out, ensure_ascii=False, indent=1))
