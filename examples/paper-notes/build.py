"""Build examples/paper-notes/index.html from index.src.html + experiment.json.

    python3 examples/paper-notes/experiment.py > examples/paper-notes/experiment.json
    python3 examples/paper-notes/build.py
    python3 examples/paper-notes/build.py --check   # exit 1 if index.html differs from a fresh build; writes nothing

Placeholders in index.src.html
    {{path.to.value|fmt}}  number from experiment.json (fmt: f0 f1 f2 f3 f4; sci1 sci2 = m×10^n (HTML);
                           psci2 = the same in plain text; pow10 = an exact power of ten as 10^n (HTML);
                           sf2 = signed fixed-point; pct1; int (thousands separator); steps (a median of step counts); minus; raw)
    {{=name|fmt}}          a value derived below in DERIVED (still computed from experiment.json)
    {{@name}}              a special string (e.g. the code lines to highlight)
    [[name]]               inline MathML from MATH
    <!--@svg:name-->        static SVG figure (shared .ch-* chart vocabulary; follows the theme)
    <!--@table:name-->     generated table rows
    <!--@code:name-->      source lines copied verbatim from experiment.py (escaped)
Nothing on the page is typed in by hand that the script computed. The paper's own constants
(its defaults, theorem conditions, section numbers) are quoted as citations.
"""
import html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "experiment.json").read_text(encoding="utf-8"))
SRC_PY = (HERE / "experiment.py").read_text(encoding="utf-8")
Q = DATA["quad"]
PA, PB = Q["problems"]["axis"], Q["problems"]["rot45"]
ON = DATA["online"]
SUP = str.maketrans("0123456789-+", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺")


# ------------------------------------------------------------------ formatting
def sci_parts(v, digits=2):
    if v == 0:
        return "0", 0
    e = math.floor(math.log10(abs(v)))
    mant = v / 10 ** e
    if round(abs(mant), digits) >= 10:
        mant, e = mant / 10, e + 1
    return f"{mant:.{digits}f}", e


def sci(v, digits=2, html_out=True):
    """2.95×10<sup>−6</sup> (HTML) or 2.95×10⁻⁶ (plain, for SVG / aria)."""
    if v is None:
        return "—"
    mant, e = sci_parts(v, digits)
    exp = str(e).replace("-", "−")
    if html_out:
        return f"{mant}×10<sup>{exp}</sup>"
    return f"{mant}×10{str(e).translate(SUP)}"


def fmt(v, spec="raw"):
    if v is None:
        return "—"
    if spec == "pow10":                              # an exact power of ten: 10<sup>−3</sup>
        e = round(math.log10(v))
        if abs(v - 10.0 ** e) > 1e-12 * abs(v):
            raise SystemExit(f"pow10: {v} is not a power of ten")
        return f"10<sup>{str(e).replace('-', '−')}</sup>"
    if spec.startswith("sf"):                        # signed fixed-point: +0.63, −0.52
        return f"{v:+.{int(spec[2:])}f}".replace("-", "−")
    if spec.startswith("sci"):
        return sci(v, int(spec[3:] or 2))
    if spec.startswith("psci"):                      # plain-text scientific (for attributes)
        return sci(v, int(spec[4:] or 2), html_out=False)
    if spec.startswith("pct"):
        return f"{v * 100:.{int(spec[3:] or 0)}f}%"
    if spec.startswith("f"):
        s = f"{v:.{int(spec[1:])}f}"
        return s.replace("-", "−")
    if spec == "int":
        return f"{int(round(v)):,}"
    if spec == "steps":                              # medians of integers may end in .5
        return f"{v:,.1f}".rstrip("0").rstrip(".") if v != int(v) else f"{int(v):,}"
    if spec == "minus":
        return str(v).replace("-", "−")
    return str(v)


def get(path):
    cur = DATA
    for key in path.split("."):
        cur = cur[int(key)] if isinstance(cur, list) else cur[key]
    return cur


def esc(s):
    return html.escape(str(s), quote=True)


def orders(lo_is_better_ref, value):
    """How many orders of magnitude `value` is below the reference (positive = lower = better)."""
    return math.log10(lo_is_better_ref / value)


# ------------------------------------------------------------------ derived values
ab = {(row["beta2"], row["bias_correction"]): row for row in DATA["ablation"]["rows"]}
ALPHA0 = DATA["defaults"]["alpha"]
MC_ROWS = DATA["bias"]["mc"]["rows"]
SCALE_RUNS = DATA["scale"]["runs"]
PERIOD = ON["period"]


def final_ratio(b2):
    """Ratio (>= 1) of final-loss medians with and without bias correction, at one beta2."""
    a, b = ab[(b2, True)]["final"]["med"], ab[(b2, False)]["final"]["med"]
    return max(a / b, b / a)


def ranges_overlap(b2):
    a, b = ab[(b2, True)]["final"], ab[(b2, False)]["final"]
    return a["lo"] <= b["hi"] and b["lo"] <= a["hi"]


DERIVED = {
    "adam_vs_sgd_axis": orders(PA["results"]["sgd"]["final"]["med"], PA["results"]["adam"]["final"]["med"]),
    "adam_vs_mom_axis": PA["results"]["momentum"]["final"]["med"] / PA["results"]["adam"]["final"]["med"],
    "mom_vs_adam_rot": PB["results"]["adam"]["final"]["med"] / PB["results"]["momentum"]["final"]["med"],
    "alpha_axis": PA["tuned"]["adam"],
    "travel_default": PA["w0"][0] / PA["results"]["adam_default"]["lr"],   # distance / alpha, in steps
    "travel_tuned": PA["w0"][0] / PA["tuned"]["adam"],
    "online_regret_final_adam": ON["runs"]["+0"]["adam"]["avg_regret"][str(ON["setup"]["T"])],
    "online_regret_final_ams": ON["runs"]["+0"]["amsgrad"]["avg_regret"][str(ON["setup"]["T"])],
    "online_ams_x": ON["runs"]["+0"]["amsgrad"]["x"],
    "sweep_fail_max": max(r["beta2"] for r in ON["sweep"] if r["x"] > 0.5),
    "sweep_ok_min": min(r["beta2"] for r in ON["sweep"] if r["x"] < -0.5),
    "sweep_lo": min(r["beta2"] for r in ON["sweep"]),
    "sweep_hi": max(r["beta2"] for r in ON["sweep"]),
    "step1_over_alpha": abs(DATA["worked"]["step1"]["delta"]) / ALPHA0,
    "step2_over_alpha": abs(DATA["worked"]["step2"]["delta"]) / ALPHA0,
    "nobc1_over_alpha": abs(DATA["worked"]["no_bc"]["delta1"]) / ALPHA0,
    "nobc2_over_alpha": abs(DATA["worked"]["no_bc"]["delta2"]) / ALPHA0,
    "mc_steps": max(r["t"] for r in MC_ROWS),
    "mc_mhat_lo": min(r["mean_m_hat"] for r in MC_ROWS),
    "mc_mhat_hi": max(r["mean_m_hat"] for r in MC_ROWS),
    "mc_vhat_lo": min(r["mean_v_hat"] for r in MC_ROWS),
    "mc_vhat_hi": max(r["mean_v_hat"] for r in MC_ROWS),
    "eg2": DATA["bias"]["mc"]["mu"] ** 2 + DATA["bias"]["mc"]["sd"] ** 2,
    "mc_max_z": max(abs(r["mean_m"] - r["theory_m"]) / r["se_m"] for r in MC_ROWS),
    "mult99_peak": DATA["bias"]["no_bc_multiplier"]["0.99"]["peak"],
    "mult999_first": DATA["bias"]["no_bc_multiplier"]["0.999"]["first"],
    "mult999_peak": DATA["bias"]["no_bc_multiplier"]["0.999"]["peak"],
    "mult999_t": DATA["bias"]["no_bc_multiplier"]["0.999"]["peak_t"],
    "mult9999_first": DATA["bias"]["no_bc_multiplier"]["0.9999"]["first"],
    "mult9999_peak": DATA["bias"]["no_bc_multiplier"]["0.9999"]["peak"],
    "t90_ratio": DATA["bias"]["t90"]["beta2"] / DATA["bias"]["t90"]["beta1"],
    "pred_wrong_hi": DATA["worked"]["g"][0] / DATA["defaults"]["one_minus_beta1"],   # a distractor: corrects twice
    "nobc2_vs_bc2": abs(DATA["worked"]["no_bc"]["delta2"]) / abs(DATA["worked"]["step2"]["delta"]),
    "abl_999_peak": ab[(0.999, False)]["max_step_over_alpha"],
    "abl_9999_peak": ab[(0.9999, False)]["max_step_over_alpha"],
    "abl_99_peak": ab[(0.99, False)]["max_step_over_alpha"],
    "abl_final_ratio_max": max(final_ratio(b2) for b2 in (0.99, 0.999, 0.9999)),
    "scale_up": next(x["max_abs_diff_w"] for x in SCALE_RUNS if x["c"] > 1),
    "scale_down": next(x["max_abs_diff_w"] for x in SCALE_RUNS if x["c"] < 1),
    "scale_up_c": next(x["c"] for x in SCALE_RUNS if x["c"] > 1),
    "scale_down_c": next(x["c"] for x in SCALE_RUNS if x["c"] < 1),
    "scale_down_inv": 1 / next(x["c"] for x in SCALE_RUNS if x["c"] < 1),
    "cond": Q["setup"]["lambda"][1] / Q["setup"]["lambda"][0],
    "sparse_k_minus_1": DATA["bias"]["sparse"]["K"] - 1,
    "lr_min": min(Q["setup"]["lr_grid"]),
    "lr_max": max(Q["setup"]["lr_grid"]),
    "tune_lo": min(Q["setup"]["tune_seeds"]), "tune_hi": max(Q["setup"]["tune_seeds"]),
    "eval_lo": min(Q["setup"]["eval_seeds"]), "eval_hi": max(Q["setup"]["eval_seeds"]),
    "n_eval": len(Q["setup"]["eval_seeds"]),
    "n_tune": len(Q["setup"]["tune_seeds"]),
    "n_grid": len(Q["setup"]["lr_grid"]),
    # the counterexample's per-period steps, in units of alpha_t (magnitudes)
    "per_c": abs(PERIOD["adam"]["steps"][0]),
    "per_adam_1": abs(PERIOD["adam"]["steps"][1]),
    "per_adam_2": abs(PERIOD["adam"]["steps"][2]),
    "per_adam_net": abs(PERIOD["adam"]["net"]),
    "per_ams_1": abs(PERIOD["amsgrad"]["steps"][1]),
    "per_ams_net": abs(PERIOD["amsgrad"]["net"]),
}

# Sentences on the page that make a qualitative claim about the data; fail the build if the
# data no longer supports them, instead of shipping a stale sentence.
CHECKS = {
    "ablation: final-loss ranges with and without correction overlap for every beta2":
        all(ranges_overlap(b2) for b2 in (0.99, 0.999, 0.9999)),
    "ablation: no run diverged": all(row["diverged"] == 0 for row in DATA["ablation"]["rows"]),
    "counterexample: Adam drifts to +1, AMSGrad to -1 per period":
        PERIOD["adam"]["net"] > 0 > PERIOD["amsgrad"]["net"],
    "counterexample: Adam ends at +1 from every start, AMSGrad near -1":
        all(ON["runs"][s]["adam"]["x"] == 1.0 and ON["runs"][s]["adam_bc"]["x"] == 1.0
            and ON["runs"][s]["amsgrad"]["x"] < -0.99 for s in ("+1", "+0", "-1")),
    "worked example: step 2 keeps the sign of step 1": DATA["worked"]["step2"]["m"] > 0,
}
failed = [name for name, ok in CHECKS.items() if not ok]
if failed:
    raise SystemExit("claims no longer supported by experiment.json: " + "; ".join(failed))


# ------------------------------------------------------------------ inline MathML
def mi(x):
    return f"<mi>{x}</mi>"


def sub(base, s):
    return f"<msub>{base}{s}</msub>"


HAT = lambda x: f'<mover accent="true"><mi>{x}</mi><mo>^</mo></mover>'  # noqa: E731
T_ = "<mi>t</mi>"
TM1 = "<mrow><mi>t</mi><mo>−</mo><mn>1</mn></mrow>"
B1, B2 = sub(mi("β"), "<mn>1</mn>"), sub(mi("β"), "<mn>2</mn>")
B1T = "<msubsup><mi>β</mi><mn>1</mn><mi>t</mi></msubsup>"
B2T = "<msubsup><mi>β</mi><mn>2</mn><mi>t</mi></msubsup>"
MATH_BODY = {
    "theta": mi("θ"), "theta_t": sub(mi("θ"), T_), "theta_0": sub(mi("θ"), "<mn>0</mn>"), "theta_t1": sub(mi("θ"), TM1),
    "f_t": sub(mi("f"), T_), "g_t": sub(mi("g"), T_), "g_1": sub(mi("g"), "<mn>1</mn>"), "g_2": sub(mi("g"), "<mn>2</mn>"),
    "g_i": sub(mi("g"), mi("i")), "g": mi("g"),
    "m_t": sub(mi("m"), T_), "v_t": sub(mi("v"), T_), "m_0": sub(mi("m"), "<mn>0</mn>"), "v_0": sub(mi("v"), "<mn>0</mn>"),
    "m_1": sub(mi("m"), "<mn>1</mn>"), "v_1": sub(mi("v"), "<mn>1</mn>"),
    "mhat_t": sub(HAT("m"), T_), "vhat_t": sub(HAT("v"), T_), "mhat_1": sub(HAT("m"), "<mn>1</mn>"), "vhat_1": sub(HAT("v"), "<mn>1</mn>"),
    "mhat": HAT("m"), "vhat": HAT("v"),
    "alpha": mi("α"), "alpha_t": sub(mi("α"), T_), "eps": mi("ε"), "b1": B1, "b2": B2, "b1t": B1T, "b2t": B2T,
    "one_b1t": f"<mn>1</mn><mo>−</mo>{B1T}", "one_b2t": f"<mn>1</mn><mo>−</mo>{B2T}",
    "one_b1": f"<mn>1</mn><mo>−</mo>{B1}", "one_b2": f"<mn>1</mn><mo>−</mo>{B2}",
    "gt2": "<msubsup><mi>g</mi><mi>t</mi><mn>2</mn></msubsup>",
    "Eg": "<mi>𝔼</mi><mo stretchy=\"false\">[</mo><mi>g</mi><mo stretchy=\"false\">]</mo>",
    "Eg2": "<mi>𝔼</mi><mo stretchy=\"false\">[</mo><msup><mi>g</mi><mn>2</mn></msup><mo stretchy=\"false\">]</mo>",
    "Delta_t": sub('<mi mathvariant="normal">Δ</mi>', T_),
    "ratio": f"<mfrac>{sub(HAT('m'), T_)}<msqrt>{sub(HAT('v'), T_)}</msqrt></mfrac>",
    "xstar": "<msup><mi>x</mi><mo>*</mo></msup>",
    "x_t": sub(mi("x"), T_), "x_1": sub(mi("x"), "<mn>1</mn>"), "C": mi("C"), "T": mi("T"),
    "R_T": f"<msub><mi>R</mi><mi>T</mi></msub><mo>/</mo><mi>T</mi>",
    "vmax": f"{sub(HAT('v'), T_)}<mo>=</mo><mi>max</mi><mo>⁡</mo><mo stretchy=\"false\">(</mo>{sub(HAT('v'), TM1)}<mo>,</mo>{sub(mi('v'), T_)}<mo stretchy=\"false\">)</mo>",
    "b2_thm": f"{B2}<mo>=</mo><mfrac><mn>1</mn><mrow><mn>1</mn><mo>+</mo><msup><mi>C</mi><mn>2</mn></msup></mrow></mfrac>",
    "alpha_sched": f"{sub(mi('α'), T_)}<mo>=</mo><mi>α</mi><mo>/</mo><msqrt><mi>t</mi></msqrt>",
    "F": "<mi>F</mi><mo>=</mo><mo stretchy=\"false\">[</mo><mo>−</mo><mn>1</mn><mo>,</mo><mn>1</mn><mo stretchy=\"false\">]</mo>",
    "lam_max": "<mn>2</mn><mo>/</mo><msub><mi>λ</mi><mi>max</mi></msub>",
}


P_ = lambda s: f'<mo stretchy="false">(</mo>{s}<mo stretchy="false">)</mo>'  # noqa: E731
LARR = "<mo>←</mo>"
MATH_BODY.update({  # Algorithm 1, one line each (inline: no fractions, so lines keep one height)
    "alg_init": f'{sub(mi("m"), "<mn>0</mn>")}{LARR}<mn>0</mn><mo>,</mo><mspace width="0.6em"/>{sub(mi("v"), "<mn>0</mn>")}{LARR}<mn>0</mn>'
                f'<mo>,</mo><mspace width="0.6em"/><mi>t</mi>{LARR}<mn>0</mn>',
    "alg_t": f"<mi>t</mi>{LARR}<mi>t</mi><mo>+</mo><mn>1</mn>",
    "alg_g": f'{sub(mi("g"), T_)}{LARR}<msub><mo>∇</mo><mi>θ</mi></msub>{sub(mi("f"), T_)}{P_(sub(mi("θ"), TM1))}',
    "alg_m": f'{sub(mi("m"), T_)}{LARR}{B1}<mo>·</mo>{sub(mi("m"), TM1)}<mo>+</mo>{P_("<mn>1</mn><mo>−</mo>" + B1)}<mo>·</mo>{sub(mi("g"), T_)}',
    "alg_v": f'{sub(mi("v"), T_)}{LARR}{B2}<mo>·</mo>{sub(mi("v"), TM1)}<mo>+</mo>{P_("<mn>1</mn><mo>−</mo>" + B2)}<mo>·</mo>'
             f'<msubsup><mi>g</mi><mi>t</mi><mn>2</mn></msubsup>',
    "alg_mhat": f'{sub(HAT("m"), T_)}{LARR}{sub(mi("m"), T_)}<mo>/</mo>{P_("<mn>1</mn><mo>−</mo>" + B1T)}',
    "alg_vhat": f'{sub(HAT("v"), T_)}{LARR}{sub(mi("v"), T_)}<mo>/</mo>{P_("<mn>1</mn><mo>−</mo>" + B2T)}',
    "alg_theta": f'{sub(mi("θ"), T_)}{LARR}{sub(mi("θ"), TM1)}<mo>−</mo><mi>α</mi><mo>·</mo>{sub(HAT("m"), T_)}<mo>/</mo>'
                 f'{P_("<msqrt>" + sub(HAT("v"), T_) + "</msqrt><mo>+</mo><mi>ε</mi>")}',
})


def math_inline(name):
    return f"<math>{MATH_BODY[name]}</math>"


# ------------------------------------------------------------------ SVG helpers
def lin(d0, d1, r0, r1):
    return lambda v: r0 + (v - d0) / (d1 - d0) * (r1 - r0)


def spread(labels, gap, lo, hi):
    """Push label y positions apart (sorted top to bottom) so they never overlap."""
    labels.sort(key=lambda a: a[0])
    for i in range(1, len(labels)):
        if labels[i][0] - labels[i - 1][0] < gap:
            labels[i][0] = labels[i - 1][0] + gap
    over = labels[-1][0] - hi if labels else 0
    if over > 0:
        for a in labels:
            a[0] -= over
    for i in range(len(labels) - 2, -1, -1):
        if labels[i + 1][0] - labels[i][0] < gap:
            labels[i][0] = labels[i + 1][0] - gap
    return labels


SERIES = [  # key, label, classes, plain-text name
    ("sgd", "SGD", "ch-s4", "SGD"),
    ("momentum", "动量", "ch-s2", "动量 SGD"),
    ("adam", "Adam", "", "Adam"),
    ("adam_nobc", "无修正", "ch-dash", "Adam（无偏差修正）"),
]
YLO, YHI = -7, 2

# SVG text keeps its designed px size at every width (HtmlStyle.fitText scales font-size by
# k = viewBox width / rendered width), so text grows in viewBox units on narrow screens.
# Offsets from an anchor are therefore written in em (dx/dy), and margins are sized for the
# narrowest rendering (loss panels ~340 px -> k ~1.4; the online figure ~347 px -> k ~1.85).
LABEL_GAP = 20          # min vertical distance between end-of-line labels (viewBox units, k ~1.4)


def loss_svg(key, title):
    P = Q["problems"][key]
    steps = P["curves"]["steps"]
    T = Q["setup"]["T"]
    W, H = 470, 330
    m = {"l": 46, "r": 62, "t": 34, "b": 50}
    xs = lin(0, T, m["l"], W - m["r"])
    ys = lin(YHI, YLO, m["t"], H - m["b"])
    base = H - m["b"]

    def yv(v):
        return ys(max(YLO, min(YHI, math.log10(v))))

    desc = "；".join(
        f'{name}：最终约 {sci(P["results"][k]["final"]["med"], 1, False)}'
        for k, _, _, name in SERIES)
    gid = f"loss-{key}"
    p = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="{gid}-t {gid}-d" id="{gid}-svg">',
         f'<title id="{gid}-t">{esc(title)}：损失中位数随步数变化</title>',
         f'<desc id="{gid}-d">横轴为步数（0 到 {T:,}），纵轴为对数刻度的损失。{esc(desc)}。</desc>']
    for e in range(YLO, YHI + 1):
        y = ys(e)
        p.append(f'<line class="ch-grid" x1="{m["l"]}" x2="{W - m["r"]}" y1="{y:.1f}" y2="{y:.1f}"/>')
        if e % 2 == 0:
            p.append(f'<text class="ch-tick" x="{m["l"]}" y="{y:.1f}" dx="-0.5em" text-anchor="end" dominant-baseline="middle">10{str(e).translate(SUP)}</text>')
    for s in range(0, T + 1, 1000):
        x = xs(s)
        p.append(f'<line class="ch-axis" x1="{x:.1f}" x2="{x:.1f}" y1="{base}" y2="{base + 4}"/>')
        p.append(f'<text class="ch-tick" x="{x:.1f}" y="{base}" dy="1.3em" text-anchor="middle">{s:,}</text>')
    p.append(f'<line class="ch-axis" x1="{m["l"]}" x2="{W - m["r"]}" y1="{base}" y2="{base}"/>')
    p.append('<text class="ch-title" x="0" y="0" dy="1em">损失（对数刻度）</text>')
    p.append(f'<text class="ch-title" x="{W - m["r"]}" y="{base}" dy="2.6em" text-anchor="end">步数</text>')
    labels = []
    for k, label, cls, _ in SERIES:
        vals = P["curves"][k]
        d = "".join(("M" if i == 0 else "L") + f"{xs(s):.1f},{yv(v):.1f}" for i, (s, v) in enumerate(zip(steps, vals)))
        p.append(f'<path class="ch-line {cls}" d="{d}" data-series="{k}"/>')
        labels.append([yv(vals[-1]), label, cls])
    for y, label, cls in spread(labels, LABEL_GAP, m["t"], base):
        cls_text = "ch-label" + (" ch-label--muted" if "ch-dash" in cls else "")
        p.append(f'<text class="{cls_text}" x="{W - m["r"]}" y="{y:.1f}" dx="0.45em" dominant-baseline="middle">{esc(label)}</text>')
    p.append("</svg>")
    return "".join(p)


def loss_panels():
    out = []
    for key, tag, title in (("axis", "（a）坐标对齐", "坐标对齐的问题"), ("rot45", "（b）旋转 45°", "旋转 45° 的问题")):
        out.append(f'<figure class="hs-panel" id="panel-{key}"><figcaption class="hs-panel__tag">{tag}</figcaption>'
                   f'<div class="hs-chart__canvas">{loss_svg(key, title)}</div></figure>')
    return "".join(out)


def online_svg():
    st = ON["setup"]
    ts = st["trace_t"]
    W, H = 640, 300
    m = {"l": 40, "r": 14, "t": 38, "b": 42}
    lx0, lx1 = math.log10(ts[0]), math.log10(ts[-1])
    xs = lin(lx0, lx1, m["l"], W - m["r"])
    ys = lin(1.0, -1.0, m["t"], H - m["b"])
    base = H - m["b"]
    p = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-labelledby="online-t online-d" id="online-svg">',
         '<title id="online-t">反例上的迭代轨迹</title>',
         f'<desc id="online-d">横轴为对数刻度的步数 t（每 3 步记一次，到 t = {ts[-1]:,}），纵轴为迭代点 x，+1 是最差点，−1 是最优点。'
         f'从 x = 0 出发，Adam 升到 +1 并停在那里，AMSGrad 降到 −1 附近；从 −1 出发的 Adam 与从 +1 出发的 AMSGrad（虚线）'
         f'也分别走到 +1 与 −1。</desc>']
    for v, lab in ((1.0, "+1"), (0.5, ""), (0.0, "0"), (-0.5, ""), (-1.0, "−1")):
        y = ys(v)
        p.append(f'<line class="{"ch-axis" if abs(v) == 1 else "ch-grid"}" x1="{m["l"]}" x2="{W - m["r"]}" y1="{y:.1f}" y2="{y:.1f}"/>')
        if lab:
            p.append(f'<text class="ch-tick" x="{m["l"]}" y="{y:.1f}" dx="-0.5em" text-anchor="end" dominant-baseline="middle">{lab}</text>')
    for e in range(1, int(lx1) + 1):
        x = xs(e)
        p.append(f'<line class="ch-grid" x1="{x:.1f}" x2="{x:.1f}" y1="{m["t"]}" y2="{base}"/>')
        p.append(f'<text class="ch-tick" x="{x:.1f}" y="{base}" dy="1.35em" text-anchor="middle">10{str(e).translate(SUP)}</text>')
    # Axis names: "x" above the y axis; "t" at the end of the tick row (the caption spells both out).
    p.append('<text class="ch-title" x="0" y="0" dy="1em">迭代点 x</text>')
    p.append(f'<text class="ch-title" x="{W - m["r"]}" y="{base}" dy="1.35em" text-anchor="end">t</text>')
    # What the two boundary values mean, inside the plot where every trace is still far away.
    p.append(f'<text class="ch-annot-text" x="{m["l"]}" y="{ys(1.0):.1f}" dx="0.5em" dy="1.2em">最差点</text>')
    p.append(f'<text class="ch-annot-text" x="{m["l"]}" y="{ys(-1.0):.1f}" dx="0.5em" dy="-0.55em">最优点</text>')
    lines = [("+0", "adam", "", "Adam"), ("+0", "amsgrad", "ch-s2", "AMSGrad"),
             ("-1", "adam", "ch-dash ch-thin", None), ("+1", "amsgrad", "ch-s2 ch-dash ch-thin", None)]
    for start, key, cls, label in lines:
        tr = ON["runs"][start][key]["trace"]
        d = "".join(("M" if i == 0 else "L") + f"{xs(math.log10(t)):.1f},{ys(v):.1f}" for i, (t, v) in enumerate(zip(ts, tr)))
        p.append(f'<path class="ch-line {cls}" d="{d}" data-series="{key}{start}"/>')
        if label:  # end-of-line label, inside the plot: below a line that ends at +1, above one that ends at -1
            dy = "1.3em" if tr[-1] > 0 else "-0.55em"
            p.append(f'<text class="ch-label" x="{W - m["r"]}" y="{ys(tr[-1]):.1f}" dy="{dy}" text-anchor="end">{label}</text>')
    p.append("</svg>")
    return "".join(p)


# ------------------------------------------------------------------ tables
def best_mark(rows, key):
    vals = [rw[key] for rw in rows if rw.get(key) is not None]
    return min(vals) if vals else None


def results_rows():
    out = []
    names = [("sgd", "SGD"), ("momentum", "动量 SGD"), ("adam_default", "Adam，α = 0.001（论文默认，未调）"), ("adam", "Adam（调参）")]
    for pkey, P, label in (("axis", PA, "（a）坐标对齐"), ("rot45", PB, "（b）旋转 45°")):
        ref = P["results"]["sgd"]["final"]["med"]
        best = min(P["results"][k]["final"]["med"] for k, _ in names)
        out.append(f'<tbody><tr class="group-row" data-group-start><th scope="rowgroup" colspan="6">{label}</th></tr>')
        for k, name in names:
            R = P["results"][k]
            fin = R["final"]
            reach = R["reach"]
            reach_txt = fmt(reach["med"], "steps") if reach["med"] is not None else f'未达到（{reach["hit"]}/{reach["of"]}）'
            if k == "sgd":
                delta = '<span class="hs-delta" data-sign="0">基线</span>'
            else:
                dv = orders(ref, fin["med"])
                sign = "+" if dv > 0.05 else "-" if dv < -0.05 else "0"
                txt = f"{abs(dv):.1f}" if sign != "0" else "0"
                delta = f'<span class="hs-delta" data-sign="{sign}">{"−" if sign == "-" else ""}{txt}</span>'
            out.append(
                f'<tr{" data-base" if k == "sgd" else ""}><th scope="row">{name}</th>'
                f'<td class="hs-num">{fmt(R["lr"], "raw")}</td>'
                f'<td class="hs-num"{" data-best" if fin["med"] == best else ""}>{sci(fin["med"])}</td>'
                f'<td class="hs-num hs-ci">{sci(fin["lo"], 1)} – {sci(fin["hi"], 1)}</td>'
                f'<td class="hs-num">{reach_txt}</td>'
                f'<td class="hs-num">{delta}</td></tr>')
        out.append('</tbody>')
    return "".join(out)


def ablation_rows():
    rows = DATA["ablation"]["rows"]
    base = next(rw for rw in rows if rw["beta2"] == 0.999 and rw["bias_correction"])
    out = []
    for rw in rows:
        is_base = rw is base
        b2_changed = rw["beta2"] != base["beta2"]
        bc_changed = rw["bias_correction"] != base["bias_correction"]
        gain = base["reach"]["med"] - rw["reach"]["med"]
        sign = "+" if gain > 0 else "-" if gain < 0 else "0"
        delta = ('<span class="hs-delta" data-sign="0">基线</span>' if is_base else
                 f'<span class="hs-delta" data-sign="{sign}">{"−" if sign == "-" else ""}{fmt(abs(gain), "steps")}</span>')
        out.append(
            f'<tr{" data-base" if is_base else ""}{" data-group-start" if rw["bias_correction"] and rw["beta2"] != 0.99 else ""}>'
            f'<td class="hs-num"{" data-changed" if b2_changed else ""}>{rw["beta2"]}</td>'
            f'<td{" data-changed" if bc_changed else ""}>{"有" if rw["bias_correction"] else "无"}</td>'
            f'<td class="hs-num">{rw["max_step_over_alpha"]:.2f}</td>'
            f'<td class="hs-num">{fmt(rw["at100"], "sci2") if rw["at100"] < 0.01 else fmt(rw["at100"], "f2")}</td>'
            f'<td class="hs-num">{sci(rw["final"]["med"])}</td>'
            f'<td class="hs-num">{fmt(rw["reach"]["med"], "steps")}</td>'
            f'<td class="hs-num">{delta}</td></tr>')
    return "".join(out)


def sweep_rows():
    out = []
    names = ("sgd", "momentum", "adam")
    grid = Q["setup"]["lr_grid"]
    for i, lr in enumerate(grid):
        cells = []
        for P in (PA, PB):
            for k in names:
                v = P["sweep"][k][i]
                chosen = P["tuned"][k] == lr
                txt = "发散" if v is None else sci(v, 1)
                cls = " is-chosen" if chosen else ""
                mark = '<span class="hs-visually-hidden">（选中）</span>' if chosen else ""
                cells.append(f'<td class="hs-num{cls}">{txt}{mark}</td>')
        out.append(f'<tr><th scope="row" class="hs-num">{lr:g}</th>{"".join(cells)}</tr>')
    return "".join(out)


def curve_rows():
    out = []
    steps = PA["curves"]["steps"]
    for s in (0, 1, 10, 50, 100, 200, 500, 1000, 1500, 2000, 2500, 3000):
        i = steps.index(s)
        cells = "".join(f'<td class="hs-num">{sci(P["curves"][k][i], 1)}</td>' for P in (PA, PB) for k, _, _, _ in SERIES)
        out.append(f'<tr><th scope="row" class="hs-num">{s:,}</th>{cells}</tr>')
    return "".join(out)


def mc_rows():
    out = []
    for rw in DATA["bias"]["mc"]["rows"]:
        out.append(f'<tr><th scope="row" class="hs-num">{rw["t"]}</th>'
                   f'<td class="hs-num">{rw["mean_m"]:.4f}</td><td class="hs-num">{rw["theory_m"]:.4f}</td><td class="hs-num">{rw["mean_m_hat"]:.4f}</td>'
                   f'<td class="hs-num">{rw["mean_v"]:.5f}</td><td class="hs-num">{rw["theory_v"]:.5f}</td><td class="hs-num">{rw["mean_v_hat"]:.4f}</td></tr>')
    return "".join(out)


def worked_rows():
    w = DATA["worked"]
    out = []
    for t, s, g in ((1, w["step1"], w["g"][0]), (2, w["step2"], w["g"][1])):
        out.append(f'<tr><th scope="row" class="hs-num">{t}</th><td class="hs-num">{fmt(g, "f0")}</td>'
                   f'<td class="hs-num">{fmt(s["m"], "f4")}</td><td class="hs-num">{fmt(s["v"], "f6")}</td>'
                   f'<td class="hs-num">{fmt(s["m_hat"], "f4")}</td><td class="hs-num">{fmt(s["v_hat"], "f4")}</td>'
                   f'<td class="hs-num">{fmt(s["delta"] * 1000, "f3")}α</td></tr>')
    return "".join(out)


START_LABEL = {1.0: "+1（最差点）", 0.0: "0", -1.0: "−1（最优点）"}


def xcell(x):
    return f'<td class="hs-num">{"+" if x > 0 else ""}{fmt(x, "f4")}</td>'


def online_rows():
    out = []
    T = str(ON["setup"]["T"])
    out.append(f'<tbody><tr class="group-row"><th scope="rowgroup" colspan="6">（A）定理 1 的设定：C = {ON["setup"]["C"]:g}，β<sub>1</sub> = 0，'
               f'β<sub>2</sub> = {ON["setup"]["beta2_theorem"]:g}，T = {ON["setup"]["T"]:,}</th></tr>')
    for start, x1 in (("+1", 1.0), ("+0", 0.0), ("-1", -1.0)):
        R = ON["runs"][start]
        out.append(f'<tr><th scope="row">{START_LABEL[x1]}</th>{xcell(R["adam"]["x"])}'
                   f'<td class="hs-num">{R["adam"]["avg_regret"][T]:.4f}</td>{xcell(R["adam_bc"]["x"])}'
                   f'{xcell(R["amsgrad"]["x"])}<td class="hs-num">{R["amsgrad"]["avg_regret"][T]:.4f}</td></tr>')
    out.append('</tbody>')
    syn = ON["synthetic"]
    for b2 in (0.99, 0.999):
        out.append(f'<tbody><tr class="group-row" data-group-start><th scope="rowgroup" colspan="6">（{"B" if b2 == 0.99 else "C"}）论文第 5 节的合成设定：'
                   f'每 {syn["period"]} 步一次 {syn["big"]:g}x，其余 {syn["small"]:g}x，β<sub>1</sub> = {syn["beta1"]:g}，β<sub>2</sub> = {b2:g}，'
                   f'T = {syn["T"]:,}</th></tr>')
        for rw in syn["rows"]:
            if rw["beta2"] != b2:
                continue
            out.append(f'<tr><th scope="row">{START_LABEL[rw["x1"]]}</th>{xcell(rw["adam_x"])}'
                       f'<td class="hs-num">{rw["adam_regret"]:.4f}</td>{xcell(rw["adam_bc_x"])}'
                       f'{xcell(rw["amsgrad_x"])}<td class="hs-num">{rw["amsgrad_regret"]:.4f}</td></tr>')
        out.append('</tbody>')
    return "".join(out)


def online_sweep_rows():
    out = []
    for rw in ON["sweep"]:
        bad = rw["x"] > 0.5
        out.append(f'<tr><th scope="row" class="hs-num">{rw["beta2"]:g}</th>{xcell(rw["x"])}'
                   f'<td class="hs-num">{rw["avg_regret"]:.4f}</td><td>{"停在最差点 +1" if bad else "到达 −1 附近"}</td></tr>')
    return "".join(out)


# ------------------------------------------------------------------ code from experiment.py
def snippet(start_marker, end_marker):
    lines = SRC_PY.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith(start_marker))
    j = next(k for k, ln in enumerate(lines) if ln.startswith(end_marker) and k > i)
    return "\n".join(lines[i + 1:j]).strip("\n")


def function_source(name):
    lines = SRC_PY.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith(f"def {name}("))
    j = i + 1
    while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
        j += 1
    return "\n".join(lines[i:j]).rstrip("\n")


CODE = {
    "adam_step": lambda: snippet("# >>> snippet", "# <<< snippet"),
    "online": lambda: function_source("online"),
}


def code_marks(name, needle_lines):
    src = CODE[name]().splitlines()
    marks = [str(k + 1) for k, ln in enumerate(src) if any(n in ln for n in needle_lines)]
    return ",".join(marks)


SPECIAL = {
    "online_marks": lambda: code_marks("online", ("if amsgrad:", "vmax = max(vmax, v_hat)", "v_hat = vmax")),
}


# ------------------------------------------------------------------ build
SVGS = {"loss": loss_panels, "online": online_svg}
TABLES = {"results": results_rows, "ablation": ablation_rows, "sweep": sweep_rows, "curves": curve_rows,
          "mc": mc_rows, "worked": worked_rows, "online": online_rows, "online-sweep": online_sweep_rows}


def check_fresh(page):
    """--check: compare a fresh build with the committed index.html; write nothing. Returns the exit status."""
    path, root = HERE / "index.html", HERE.parent.parent
    if path.exists() and path.read_bytes() == page.encode("utf-8"):
        print(f"ok: {path.relative_to(root)} matches a fresh build")
        return 0
    old = path.read_text(encoding="utf-8", errors="replace").split("\n") if path.exists() else []
    new = page.split("\n")
    line = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new))) + 1
    print(f"STALE: {path.relative_to(root)} differs from a fresh build (first difference at line {line}); "
          f"run python3 {Path(__file__).resolve().relative_to(root)}")
    return 1


def build(check=False):
    src = (HERE / "index.src.html").read_text(encoding="utf-8")
    src = re.sub(r"<!--@svg:([\w-]+)-->", lambda mm: SVGS[mm.group(1)](), src)
    src = re.sub(r"<!--@table:([\w-]+)-->", lambda mm: TABLES[mm.group(1)](), src)
    src = re.sub(r"<!--@code:([\w-]+)-->", lambda mm: html.escape(CODE[mm.group(1)](), quote=False), src)
    src = re.sub(r"\{\{@([\w-]+)\}\}", lambda mm: SPECIAL[mm.group(1)](), src)
    src = re.sub(r"\{\{=([\w]+)(?:\|(\w+))?\}\}", lambda mm: fmt(DERIVED[mm.group(1)], mm.group(2) or "raw"), src)
    src = re.sub(r"\{\{([\w.+-]+)(?:\|(\w+))?\}\}", lambda mm: fmt(get(mm.group(1)), mm.group(2) or "raw"), src)
    src = re.sub(r"\[\[(\w+)\]\]", lambda mm: math_inline(mm.group(1)), src)
    left = re.findall(r"\{\{[^}]*\}\}|<!--@[^>]*-->|\[\[\w+\]\]", src)
    if left:
        raise SystemExit(f"unresolved placeholders: {left[:5]}")
    banner = "<!-- GENERATED by examples/paper-notes/build.py from index.src.html + experiment.json. Edit the source, then rebuild. -->\n"
    page = src.replace("<!doctype html>\n", "<!doctype html>\n" + banner, 1)
    if check:
        return check_fresh(page)
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote index.html ({len(src.encode('utf-8')) / 1024:.1f} KB)")


if __name__ == "__main__":
    sys.exit(build(check="--check" in sys.argv[1:]))
