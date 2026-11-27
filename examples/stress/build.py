"""Build examples/stress/index.html (压力测试) from index.src.html.

Standard-library Python only. Everything shown on the page is either written in
index.src.html (real text, real code, real formulas), computed here, or read
from measure.json (the browser measurements written by measure.mjs).

Reproduce (from the repository root):

    python3 examples/stress/build.py          # 1. build once (results show as "尚未测量")
    node examples/stress/measure.mjs          # 2. measure the built page (Playwright + Chromium)
    python3 examples/stress/build.py          # 3. rebuild: the "实测" columns now come from measure.json
    node examples/stress/measure.mjs          # 4. measure again; repeat 3–4 until measure.json is stable

measure.mjs imports `playwright`; Node resolves it from skills/html-style/node_modules
(`(cd skills/html-style && npm ci && npx playwright install chromium)` installs it).

What build.py computes (all deterministic):
  * tokens   – parses skills/html-style/assets/css/tokens.css, resolves every text/surface token
               in light and dark (light-dark(), var(), color-mix(in oklab)) and the
               WCAG 2.x contrast ratio of every pair → wide table + heatmap.
  * logistic – x(n+1) = r·x(n)·(1 − x(n)) for 12 values of r → small multiples.
  * scatter  – 2 400 synthetic points (seeded Mersenne Twister + Box–Muller).
  * numbers  – Python int/float facts (2**64, 20!, float64 limits, 100!).
  * unicode  – code points, UTF-8/UTF-16 of the CJK Extension B specimens.
  * results  – per-case tables, verdicts and observations from measure.json.

Placeholders in index.src.html:
    {{key}}                  value from VALUES (below)
    <!--@name-->             HTML block from BLOCKS
    <!--@result:case-->      measured result block for one case
"""
import hashlib
import html
import json
import math
import random
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent / "skills" / "html-style"
TOKENS_CSS = REPO / "assets" / "css" / "tokens.css"
MEASURE = HERE / "measure.json"


def esc(s):
    return html.escape(str(s), quote=True)


# =============================================================================
# 1. Colour: tokens.css → resolved sRGB per scheme → WCAG contrast
# =============================================================================
def parse_tokens():
    """Return {name: value} for the primitive + semantic :root blocks of tokens.css."""
    css = TOKENS_CSS.read_text(encoding="utf-8")
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    head = css.split("@media (prefers-reduced-motion")[0]
    head = head.split(':root[data-theme="light"]')[0]
    return {m.group(1): m.group(2).strip() for m in re.finditer(r"(--[\w-]+)\s*:\s*([^;]+);", head)}


def split_args(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lin_to_srgb(c):
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1 / 2.4)) - 0.055


def to_oklab(rgb):
    """Björn Ottosson's OKLab (2020) from gamma-encoded sRGB in 0..1."""
    r, g, b = (srgb_to_lin(c) for c in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = (math.copysign(abs(v) ** (1 / 3), v) for v in (l, m, s))
    return (0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
            1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
            0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_)


def from_oklab(lab):
    L, a, b = lab
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return tuple(min(1.0, max(0.0, lin_to_srgb(v))) for v in (r, g, bb))


class Resolver:
    def __init__(self, tokens):
        self.t = tokens

    def color(self, expr, scheme, depth=0):
        """Resolve a CSS colour expression to (r, g, b, alpha) floats, or None."""
        if depth > 30:
            raise ValueError("token cycle: " + expr)
        e = expr.strip()
        if e.startswith("#"):
            h = e[1:]
            if len(h) == 3:
                h = "".join(c * 2 for c in h)
            return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, 1.0)
        if e == "transparent":
            return (0.0, 0.0, 0.0, 0.0)
        m = re.fullmatch(r"var\((--[\w-]+)\)", e)
        if m:
            return self.color(self.t[m.group(1)], scheme, depth + 1)
        if e.startswith("light-dark("):
            a, b = split_args(e[len("light-dark("):-1])
            return self.color(a if scheme == "light" else b, scheme, depth + 1)
        if e.startswith("color-mix("):
            args = split_args(e[len("color-mix("):-1])
            assert args[0].replace(" ", "") == "inoklab", args[0]

            def part(s):
                mm = re.fullmatch(r"(.+?)\s+([\d.]+)%", s.strip())
                return (mm.group(1), float(mm.group(2)) / 100) if mm else (s.strip(), None)
            (c1, p1), (c2, p2) = part(args[1]), part(args[2])
            if p1 is None and p2 is None:
                p1 = p2 = 0.5
            elif p1 is None:
                p1 = 1 - p2
            elif p2 is None:
                p2 = 1 - p1
            k1, k2 = self.color(c1, scheme, depth + 1), self.color(c2, scheme, depth + 1)
            if k1[3] < 1 or k2[3] < 1:
                return (0.0, 0.0, 0.0, 0.5)  # translucent mix: not a text or surface colour
            l1, l2 = to_oklab(k1[:3]), to_oklab(k2[:3])
            t = p1 / (p1 + p2)
            mix = tuple(t * x + (1 - t) * y for x, y in zip(l1, l2))
            return from_oklab(mix) + (1.0,)
        return None


def to_hex(rgb):
    return "#" + "".join(f"{round(c * 255):02x}" for c in rgb[:3])


def rel_lum(hex_color):
    """WCAG 2.x relative luminance of an 8-bit sRGB colour (threshold 0.04045)."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b)]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    la, lb = rel_lum(a), rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# Rows: every token used for text or marks; columns: every opaque surface.
TEXT_TOKENS = [
    ("--color-text", "text"), ("--color-text-strong", "text"), ("--color-text-muted", "text"),
    ("--color-text-faint", "decor"), ("--color-accent", "text"), ("--color-accent-strong", "text"),
    ("--color-link-visited", "text"), ("--color-rose", "text"), ("--color-info", "text"),
    ("--color-success", "text"), ("--color-warning", "text"), ("--color-danger", "text"),
    ("--color-on-accent-container", "text"), ("--color-on-accent-quiet", "text"),
    ("--color-on-rose-container", "text"),
    ("--color-data-1", "mark"), ("--color-data-2", "mark"), ("--color-data-3", "mark"),
    ("--color-data-4", "mark"), ("--color-data-5", "mark"), ("--color-line-strong", "mark"),
]
SURFACES = [
    "--color-canvas", "--color-surface", "--color-surface-raised", "--color-surface-tint",
    "--color-surface-well", "--color-surface-band", "--color-accent-container", "--color-accent-quiet",
    "--color-rose-container", "--color-accent-surface", "--color-info-surface", "--color-success-surface",
    "--color-warning-surface", "--color-danger-surface",
]
SCHEMES = ("light", "dark")


def short(name):
    return name.replace("--color-", "")


def compute_colors():
    res = Resolver(parse_tokens())
    resolved = {}
    for name in [t for t, _ in TEXT_TOKENS] + SURFACES:
        resolved[name] = {}
        for sc in SCHEMES:
            c = res.color(f"var({name})", sc)
            if c is None or c[3] < 1:
                raise SystemExit(f"cannot resolve {name} ({sc})")
            resolved[name][sc] = to_hex(c)
    ratios = {}
    for t, _ in TEXT_TOKENS:
        for sc in SCHEMES:
            for s in SURFACES:
                ratios[(t, sc, s)] = contrast(resolved[t][sc], resolved[s][sc])
    return resolved, ratios


COLORS, RATIOS = compute_colors()
REQUIRED = {"text": 4.5, "mark": 3.0, "decor": None}


def ratio_stats():
    text_pairs = [(k, v) for k, v in RATIOS.items() if dict(TEXT_TOKENS)[k[0]] == "text"]
    mark_pairs = [(k, v) for k, v in RATIOS.items() if dict(TEXT_TOKENS)[k[0]] == "mark"]
    return {
        "pairs": len(RATIOS),
        "text_pairs": len(text_pairs),
        "text_below": sum(1 for _, v in text_pairs if v < 4.5),
        "mark_pairs": len(mark_pairs),
        "mark_below": sum(1 for _, v in mark_pairs if v < 3.0),
        "max": max(RATIOS.values()),
        "min": min(RATIOS.values()),
        "text_on_canvas_min": min(v for (t, sc, s), v in text_pairs if s in ("--color-canvas", "--color-surface")),
    }


STATS = ratio_stats()


def flag(v, kind):
    need = REQUIRED[kind]
    if need is None:
        return ""
    if v < 3.0:
        return '<span class="st-flag" title="低于 3:1">‡</span>'
    if kind == "text" and v < 4.5:
        return '<span class="st-flag" title="低于 4.5:1">†</span>'
    return ""


def contrast_table():
    head1 = ('<tr><th scope="col" rowspan="2">文字或标记</th>'
             f'<th scope="colgroup" colspan="{len(SURFACES)}" class="st-group">浅色</th>'
             f'<th scope="colgroup" colspan="{len(SURFACES)}" class="st-group">深色</th></tr>')
    head2 = "<tr>" + "".join(f'<th scope="col" class="hs-num">{esc(short(s))}</th>' for _ in SCHEMES for s in SURFACES) + "</tr>"
    rows = []
    kind_label = {"text": "正文", "mark": "标记", "decor": "装饰"}
    for t, kind in TEXT_TOKENS:
        cells = []
        for sc in SCHEMES:
            for s in SURFACES:
                v = RATIOS[(t, sc, s)]
                cells.append(f'<td class="hs-num">{v:.2f}{flag(v, kind)}</td>')
        rows.append(f'<tr><th scope="row"><code>{esc(short(t))}</code><span class="st-kind">{kind_label[kind]}</span></th>{"".join(cells)}</tr>')
    return f"<thead>{head1}{head2}</thead><tbody>{''.join(rows)}</tbody>"


HM_BINS = [3.0, 4.5, 7.0, 9.0, 11.0, 14.0]  # → hm-1 … hm-7


def hm_class(v):
    return 1 + sum(1 for b in HM_BINS if v >= b)


def heatmap_svg():
    """Rows: text/mark tokens stacked by scheme (light above dark); 14 surface columns fit A4 print at 1:1."""
    cw, ch, lw, top, block_gap = 34, 22, 150, 38, 34
    n = len(SURFACES)
    n_rows = len(TEXT_TOKENS)
    w = lw + n * cw + 6
    block_h = top + n_rows * ch
    h = 2 * block_h + block_gap + 8
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="hm-title hm-desc" id="heatmap-svg">',
         '<title id="hm-title">文字令牌 × 表面令牌的对比度热图（浅色与深色）</title>',
         f'<desc id="hm-desc">{n_rows} 个文字与标记令牌在 {n} 个表面上的 WCAG 对比度，上半为浅色、下半为深色；'
         f'共 {len(RATIOS)} 格，范围 {STATS["min"]:.2f} 到 {STATS["max"]:.2f}。列号对应的表面见图下列表，数值见表 2。</desc>']
    for gi, sc in enumerate(SCHEMES):
        y_base = gi * (block_h + block_gap)
        p.append(f'<text class="ch-title" x="{lw + n * cw / 2}" y="{y_base + 14}" text-anchor="middle">{"浅色" if sc == "light" else "深色"}</text>')
        for j in range(n):
            p.append(f'<text class="ch-tick" x="{lw + j * cw + cw / 2}" y="{y_base + top - 10}" text-anchor="middle">{j + 1}</text>')
        for i, (t, _) in enumerate(TEXT_TOKENS):
            y = y_base + top + i * ch
            p.append(f'<text class="ch-tick" x="{lw - 8}" y="{y + ch / 2:.1f}" text-anchor="end" dominant-baseline="middle">{esc(short(t))}</text>')
            for j, s in enumerate(SURFACES):
                v = RATIOS[(t, sc, s)]
                k = hm_class(v)
                x = lw + j * cw
                p.append(f'<rect class="hm-cell hm-{k}" x="{x}" y="{y}" width="{cw}" height="{ch}"/>')
                ink = "hm-label--dark" if k >= 5 else "hm-label--light"
                p.append(f'<text class="hm-label {ink}" x="{x + cw / 2}" y="{y + ch / 2:.1f}" text-anchor="middle" dominant-baseline="central">{v:.1f}</text>')
    p.append("</svg>")
    return "".join(p)


def heatmap_legend():
    edges = ["< 3"] + [f"{a:g}–{b:g}" for a, b in zip(HM_BINS, HM_BINS[1:])] + [f"≥ {HM_BINS[-1]:g}"]
    items = "".join(f'<li><span class="hs-swatch st-hm-swatch" data-k="{i + 1}"></span>{esc(e)}</li>' for i, e in enumerate(edges))
    return f'<ul class="hs-legend" aria-label="颜色分级（对比度）">{items}</ul>'


# =============================================================================
# 2. Computed data: logistic map, synthetic scatter, numbers, Unicode, hashes
# =============================================================================
LOGISTIC_R = [2.6, 2.9, 3.2, 3.4, 3.5, 3.56, 3.6, 3.7, 3.74, 3.83, 3.9, 4.0]
X0 = 0.2


def logistic(r, n, x0=X0):
    xs = [x0]
    for _ in range(n):
        xs.append(r * xs[-1] * (1 - xs[-1]))
    return xs


def attractor(r):
    x = X0
    for _ in range(20000):
        x = r * x * (1 - x)
    win = []
    for _ in range(160):
        x = r * x * (1 - x)
        win.append(x)
    for p in range(1, 33):
        if all(abs(win[i + p] - win[i]) < 1e-9 for i in range(len(win) - p)):
            return p, sorted(win[:p])
    return None, []


ATTRACTORS = {r: attractor(r) for r in LOGISTIC_R}


def attractor_text(r):
    p, pts = ATTRACTORS[r]
    if p is None:
        return "20 000 步后仍未检出不超过 32 的周期"
    if p == 1:
        return f"收敛到不动点 {pts[0]:.4f}"
    if p <= 3:
        return f"周期 {p}：" + "、".join(f"{v:.3f}" for v in pts)
    return f"周期 {p}"


def multiples_svg():
    out = []
    w, h = 200, 132
    m = {"l": 24, "r": 6, "t": 10, "b": 22}
    for r in LOGISTIC_R:
        xs = logistic(r, 60)
        sx = lambda i: m["l"] + i / 60 * (w - m["l"] - m["r"])
        sy = lambda v: h - m["b"] - v * (h - m["t"] - m["b"])
        fixed = 1 - 1 / r
        d = "".join(("M" if i == 0 else "L") + f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(xs))
        label = f"r = {r:g}：{attractor_text(r)}"
        p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">',
             f'<line class="ch-grid" x1="{m["l"]}" x2="{w - m["r"]}" y1="{sy(1):.1f}" y2="{sy(1):.1f}"/>',
             f'<line class="ch-grid" x1="{m["l"]}" x2="{w - m["r"]}" y1="{sy(0.5):.1f}" y2="{sy(0.5):.1f}"/>',
             f'<line class="ch-axis" x1="{m["l"]}" x2="{w - m["r"]}" y1="{sy(0):.1f}" y2="{sy(0):.1f}"/>',
             f'<line class="ch-rule" x1="{m["l"]}" x2="{w - m["r"]}" y1="{sy(fixed):.1f}" y2="{sy(fixed):.1f}"/>',
             f'<text class="ch-tick" x="{m["l"] - 4}" y="{sy(1):.1f}" text-anchor="end" dominant-baseline="middle">1</text>',
             f'<text class="ch-tick" x="{m["l"] - 4}" y="{sy(0):.1f}" text-anchor="end" dominant-baseline="middle">0</text>',
             f'<text class="ch-tick" x="{sx(0):.1f}" y="{h - 6}" text-anchor="start">0</text>',
             f'<text class="ch-tick" x="{sx(60):.1f}" y="{h - 6}" text-anchor="end">60</text>',
             f'<path class="ch-line ch-s1 st-thin" d="{d}"/>', "</svg>"]
        out.append(f'<figure class="hs-panel">{"".join(p)}<figcaption class="hs-panel__tag">r = {r:g}</figcaption></figure>')
    return "".join(out)


def multiples_rows():
    rows = []
    for r in LOGISTIC_R:
        p, pts = ATTRACTORS[r]
        xs = logistic(r, 60)
        rows.append(f'<tr><th scope="row">{r:g}</th><td class="hs-num">{1 - 1 / r:.4f}</td><td class="hs-num">{xs[57]:.4f}</td>'
                    f'<td class="hs-num">{xs[58]:.4f}</td><td class="hs-num">{xs[59]:.4f}</td><td class="hs-num">{xs[60]:.4f}</td>'
                    f'<td>{esc(attractor_text(r))}</td></tr>')
    return "".join(rows)


def cobweb_svg(r=3.83):
    w = h = 300
    m = 30
    s = lambda v: m + v * (w - 2 * m)
    sy = lambda v: h - m - v * (h - 2 * m)
    curve = "".join(("M" if i == 0 else "L") + f"{s(i / 100):.1f},{sy(r * (i / 100) * (1 - i / 100)):.1f}" for i in range(101))
    x = X0
    for _ in range(2000):
        x = r * x * (1 - x)
    pts = [(s(x), sy(0) if False else sy(x))]
    path = f"M{s(x):.1f},{sy(x):.1f}"
    for _ in range(24):
        y = r * x * (1 - x)
        path += f"L{s(x):.1f},{sy(y):.1f}L{s(y):.1f},{sy(y):.1f}"
        x = y
    p, att = ATTRACTORS[r]
    return (f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="cob-title cob-desc">'
            f'<title id="cob-title">r = {r:g} 的蛛网图</title>'
            f'<desc id="cob-desc">抛物线 f(x) = {r:g}·x·(1 − x) 与对角线 y = x；预热 2 000 步后的 24 次迭代在三个点之间循环：'
            f'{"、".join(f"{v:.3f}" for v in att)}。</desc>'
            f'<line class="ch-axis" x1="{m}" y1="{sy(0)}" x2="{w - m}" y2="{sy(0)}"/>'
            f'<line class="ch-axis" x1="{m}" y1="{sy(0)}" x2="{m}" y2="{sy(1)}"/>'
            f'<line class="ch-rule" x1="{s(0)}" y1="{sy(0)}" x2="{s(1)}" y2="{sy(1)}"/>'
            f'<path class="ch-line ch-context" d="{curve}"/>'
            f'<path class="ch-line ch-s1 st-thin" d="{path}"/>'
            f'<text class="ch-tick" x="{m}" y="{h - 10}" text-anchor="middle">0</text>'
            f'<text class="ch-tick" x="{w - m}" y="{h - 10}" text-anchor="middle">1</text>'
            f'<text class="ch-title" x="{w - m}" y="{sy(1) - 8}" text-anchor="end">y = x</text>'
            "</svg>")


SEED = 20261123


def scatter_points():
    rng = random.Random(SEED)

    def gauss():  # Box–Muller on the Mersenne Twister stream (stable across CPython 3.x)
        u1 = 1.0 - rng.random()
        u2 = rng.random()
        return math.sqrt(-2.0 * math.log(u1)) * math.cos(2 * math.pi * u2)
    pts, clipped = [], 0
    rho = 0.6
    for i in range(2400):
        if i < 1600:
            z1, z2 = gauss(), gauss()
            x, y, g = 0.35 + 0.10 * z1, 0.40 + 0.08 * (rho * z1 + math.sqrt(1 - rho * rho) * z2), "A"
        else:
            x, y, g = 0.72 + 0.06 * gauss(), 0.66 + 0.06 * gauss(), "B"
        if not (0 <= x <= 1 and 0 <= y <= 1):
            clipped += 1
            x, y = min(1, max(0, x)), min(1, max(0, y))
        pts.append((x, y, g))
    return pts, clipped


POINTS, CLIPPED = scatter_points()


def pearson(pts):
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxx = sum((p[0] - mx) ** 2 for p in pts)
    syy = sum((p[1] - my) ** 2 for p in pts)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
    return mx, my, math.sqrt(sxx / (n - 1)), math.sqrt(syy / (n - 1)), sxy / math.sqrt(sxx * syy)


SCATTER_STATS = {g: pearson([p for p in POINTS if p[2] == g]) for g in ("A", "B")}
SCATTER_STATS["all"] = pearson(POINTS)


def scatter_svg():
    w, h = 640, 400
    m = {"l": 56, "r": 12, "t": 14, "b": 34}
    sx = lambda v: m["l"] + v * (w - m["l"] - m["r"])
    sy = lambda v: h - m["b"] - v * (h - m["t"] - m["b"])
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="sc-title sc-desc" id="scatter-svg">',
         '<title id="sc-title">2 400 个合成测试点的散点图</title>',
         f'<desc id="sc-desc">合成测试数据（种子 {SEED}）：A 组 1 600 点围绕 (0.35, 0.40)，相关系数约 {SCATTER_STATS["A"][4]:.2f}；'
         f'B 组 800 点围绕 (0.72, 0.66)。不代表任何真实测量。</desc>']
    for v in (0, 0.25, 0.5, 0.75, 1):
        p.append(f'<line class="ch-grid" x1="{m["l"]}" x2="{w - m["r"]}" y1="{sy(v):.1f}" y2="{sy(v):.1f}"/>')
        p.append(f'<text class="ch-tick" x="{m["l"] - 6}" y="{sy(v):.1f}" text-anchor="end" dominant-baseline="middle">{v:g}</text>')
        p.append(f'<text class="ch-tick" x="{sx(v):.1f}" y="{h - m["b"] + 18}" text-anchor="middle">{v:g}</text>')
    p.append(f'<line class="ch-axis" x1="{m["l"]}" x2="{w - m["r"]}" y1="{sy(0)}" y2="{sy(0)}"/>')
    p.append('<g class="st-dots">')
    for x, y, g in POINTS:
        p.append(f'<circle class="st-dot st-dot--{g.lower()}" cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="1.7"/>')
    p.append("</g>")
    p.append(f'<text class="ch-label" x="{sx(0.18):.1f}" y="{sy(0.70):.1f}">A 组 1 600 点</text>')
    p.append(f'<text class="ch-label" x="{sx(0.80):.1f}" y="{sy(0.90):.1f}">B 组 800 点</text>')
    p.append("</svg>")
    return "".join(p)


def scatter_rows():
    rows = []
    for g, label in (("A", "A 组"), ("B", "B 组"), ("all", "全部")):
        mx, my, sdx, sdy, r = SCATTER_STATS[g]
        n = sum(1 for p in POINTS if g == "all" or p[2] == g)
        rows.append(f'<tr><th scope="row">{label}</th><td class="hs-num">{n:,}</td><td class="hs-num">{mx:.3f}</td><td class="hs-num">{my:.3f}</td>'
                    f'<td class="hs-num">{sdx:.3f}</td><td class="hs-num">{sdy:.3f}</td><td class="hs-num">{r:.3f}</td></tr>')
    return "".join(rows)


def scatter_sample_rows():
    return "".join(f'<tr><th scope="row">{i + 1}</th><td class="hs-num">{x:.4f}</td><td class="hs-num">{y:.4f}</td><td>{g}</td></tr>'
                   for i, (x, y, g) in enumerate(POINTS) if i % 40 == 0)


def group3(digits):
    """SI-style digit grouping with a narrow no-break space (U+202F)."""
    s = str(digits)
    neg = s.startswith("-")
    s = s.lstrip("-")
    if "." in s:
        a, b = s.split(".")
    else:
        a, b = s, ""
    a = " ".join(a[max(0, i - 3):i] for i in range(len(a), 0, -3)[::-1])
    b = " ".join(b[i:i + 3] for i in range(0, len(b), 3))
    return ("−" if neg else "") + a + ("." + b if b else "")


SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def sci(v, digits):
    mant, exp = f"{v:.{digits}e}".split("e")
    mant = mant.replace("-", "−")
    return f"{mant}\u00a0×\u00a010{str(int(exp)).translate(SUP)}"


EPS = sys.float_info.epsilon
FMAX = sys.float_info.max
FMIN = sys.float_info.min
SUB = math.ulp(0.0)


def numbers_rows():
    rows = [
        ("2⁶⁴", group3(2 ** 64), sci(float(2 ** 64), 6), "Python 整数 2**64", "computed"),
        ("20!", group3(math.factorial(20)), sci(float(math.factorial(20)), 6), "math.factorial(20)", "computed"),
        ("光速 c（m/s）", group3(299792458), sci(299792458.0, 8), "SI 定义值（2019）", "fact"),
        ("绝对零度（°C）", group3("-273.15"), sci(-273.15, 4), "摄氏温标的定义", "fact"),
        ("float64 机器精度 ε", group3(f"{EPS:.31f}".rstrip("0")), sci(EPS, 15), "sys.float_info.epsilon", "computed"),
        ("−0.0", "−0.0", "−0.0", "repr(-0.0)", "computed"),
        ("float64 最大值", "—", sci(FMAX, 16), "sys.float_info.max", "computed"),
        ("float64 最小正规数", "—", sci(FMIN, 16), "sys.float_info.min", "computed"),
        ("float64 最小次正规数", "—", sci(SUB, 15), "math.ulp(0.0)", "computed"),
        ("阿伏伽德罗常数（mol⁻¹）", "—", "6.022 140 76 × 10²³", "SI 定义值（2019）", "fact"),
        ("普朗克常数（J·s）", "—", "6.626 070 15 × 10⁻³⁴", "SI 定义值（2019）", "fact"),
    ]
    out = []
    for name, dec, s, src, claim in rows:
        out.append(f'<tr><th scope="row">{esc(name)}</th><td class="hs-num st-dec">{esc(dec)}</td><td class="hs-num">{esc(s)}</td>'
                   f'<td>{esc(src)}</td></tr>')
    return "".join(out)


def kpi_extreme():
    items = [
        ("2⁶⁴", group3(2 ** 64), "", "无符号 64 位整数的取值个数"),
        ("阿伏伽德罗常数", "6.022 140 76 × 10²³", "mol⁻¹", "SI 定义值"),
        ("绝对零度", "−273.15", "°C", "摄氏温标的定义"),
        ("最小次正规数", sci(SUB, 3), "", "float64，math.ulp(0.0)"),
    ]
    return "".join(f'<div class="hs-kpi"><span class="hs-kpi__label">{esc(a)}</span><span class="hs-kpi__value">{esc(b)}'
                   f'{f"<span class=hs-kpi__unit>{esc(c)}</span>" if c else ""}</span><span class="hs-kpi__note">{esc(d)}</span></div>'
                   for a, b, c, d in items)


EXT_B = ["\U00020BB7", "\U00029E3D", "\U0002A6A5"]


def utf16(ch):
    b = ch.encode("utf-16-be")
    return " ".join(b[i:i + 2].hex().upper() for i in range(0, len(b), 2))


def utf8(ch):
    return " ".join(f"{x:02X}" for x in ch.encode("utf-8"))


def unicode_list():
    """Five nested levels: code space → plane → block → character → encodings."""
    def char_items(chs):
        items = []
        for n, ch in enumerate(chs):
            cp = ord(ch)
            deep = ' id="nest-5"' if n == 0 else ""
            items.append(
                f'<li><span lang="zh-Hans">{ch}</span> U+{cp:04X}'
                '<ul>'
                f'<li{deep}>名称 <code>{esc(unicodedata.name(ch, "（无名称）"))}</code></li>'
                f'<li>UTF-16：<code>{utf16(ch)}</code>（代理对，JavaScript 的 <code>length</code> 为 {len(ch.encode("utf-16-be")) // 2}）</li>'
                f'<li>UTF-8：<code>{utf8(ch)}</code></li>'
                f'<li>East Asian Width：<code>{unicodedata.east_asian_width(ch)}</code></li>'
                '</ul></li>')
        return "".join(items)
    han = "汉"
    return (
        '<ul class="st-nest" id="nest">'
        '<li>Unicode 编码空间：U+0000 至 U+10FFFF，共 17 个平面'
        '<ol>'
        '<li>第 0 平面（基本多文种平面，BMP）：U+0000–U+FFFF'
        '<ul><li>中日韩统一表意文字：U+4E00–U+9FFF'
        f'<ol><li><span lang="zh-Hans">{han}</span> U+{ord(han):04X}'
        f'<ul><li>UTF-16：<code>{utf16(han)}</code>（一个码元）</li><li>UTF-8：<code>{utf8(han)}</code></li></ul>'
        '</li></ol></li></ul></li>'
        '<li>第 2 平面（表意文字补充平面，SIP）：U+20000–U+2FFFF'
        '<ul><li>中日韩统一表意文字扩展 B：U+20000–U+2A6DF'
        f'<ol>{char_items(EXT_B)}</ol>'
        '</li></ul></li>'
        '</ol></li></ul>')


WORDS = {
    "en": "Pneumonoultramicroscopicsilicovolcanoconiosis",
    "de": "Rindfleischetikettierungsüberwachungsaufgabenübertragungsgesetz",
    "caffeine": "1,3,7-trimethyl-3,7-dihydro-1H-purine-2,6-dione",
    "glucose": "(2R,3S,4R,5R)-2,3,4,5,6-pentahydroxyhexanal",
    "ibuprofen": "2-[4-(2-methylpropyl)phenyl]propanoic acid",
}
EMOJI = ["\U0001F469\U0001F3FD‍\U0001F4BB", "\U0001F468‍\U0001F469‍\U0001F467‍\U0001F466",
         "\U0001F3F3️‍\U0001F308", "\U0001F9D1\U0001F3FF‍\U0001F52C"]


def emoji_rows():
    names = ["女性技术人员：中等肤色", "家庭：男人、女人、女孩、男孩", "彩虹旗", "科学家：深肤色"]
    out = []
    for e, n in zip(EMOJI, names):
        cps = " ".join(f"U+{ord(c):04X}" for c in e)
        out.append(f'<tr><th scope="row">{esc(n)}</th><td class="st-emoji">{e}</td><td><code>{cps}</code></td>'
                   f'<td class="hs-num">{len(e)}</td><td class="hs-num">{len(e.encode("utf-16-le")) // 2}</td><td class="hs-num">{len(e.encode("utf-8"))}</td></tr>')
    return "".join(out)


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# Binomial expansion (x + y)^n as MathML, coefficients from math.comb.
def binomial_mathml(n, display=False):
    def mono(var, k):
        if k == 0:
            return ""
        if k == 1:
            return f"<mi>{var}</mi>"
        return f"<msup><mi>{var}</mi><mn>{k}</mn></msup>"
    terms = []
    for k in range(n + 1):
        c = math.comb(n, k)
        body = (f"<mn>{c}</mn>" if c != 1 else "") + mono("x", n - k) + mono("y", k)
        terms.append(body)
    rhs = "<mo>+</mo>".join(terms)
    lhs = f'<msup><mrow><mo stretchy="false">(</mo><mi>x</mi><mo>+</mo><mi>y</mi><mo stretchy="false">)</mo></mrow><mn>{n}</mn></msup>'
    disp = ' display="block"' if display else ""
    return f'<math{disp}>{lhs}<mo>=</mo>{rhs}</math>'


# =============================================================================
# 3. Code excerpts taken from files shipped in the repo (always current)
# =============================================================================
def find_line(path, needle):
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return i, line
    return None, None


def excerpt_function(path, start_pat, stop_pat=None, max_lines=40):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if re.search(start_pat, line):
            out = [line]
            indent = len(line) - len(line.lstrip())
            for nxt in lines[i + 1:i + max_lines]:
                if stop_pat and re.search(stop_pat, nxt):
                    out.append(nxt)
                    break
                if not stop_pat and nxt.strip() and (len(nxt) - len(nxt.lstrip())) <= indent:
                    break
                out.append(nxt)
            while out and not out[-1].strip():
                out.pop()
            return i + 1, "\n".join(out)
    raise SystemExit(f"excerpt not found: {start_pat} in {path}")


EASE_LINE_NO, EASE_LINE = find_line(TOKENS_CSS, "--ease-spring: linear(")
_tok_lines = TOKENS_CSS.read_text(encoding="utf-8").splitlines()
EASE_START = EASE_LINE_NO - 1          # the comment line above --ease-spring
EASE_BLOCK = "\n".join(l[4:] if l.startswith("    ") else l for l in _tok_lines[EASE_START - 1:EASE_START + 3])
PY_LUM_LINE, PY_LUM = excerpt_function(Path(__file__), r"^def rel_lum\(")
JS_LUM_LINE, JS_LUM = excerpt_function(HERE / "measure.mjs", r"function relLum\(", r"^\s*}\s*$")


def code_block(src):
    return html.escape(src, quote=False)


# =============================================================================
# 3b. Degenerate data for the shared chart function (drawn in the browser)
# =============================================================================
# Each case: id, title (what the input is), the HS.chart spec, and what measure.mjs expects:
# subpaths = drawn line segments (a gap breaks the line; a run of one point draws none),
# dots = points drawn as dots (scatter, or a point with no neighbour to join), dashes = "—"
# cells in the data table (null and NaN; ±Infinity is written ∞), ticks = the value axis still
# carries ticks. JSON cannot hold ±Infinity / NaN, so they are written as strings and turned
# back into numbers by the page script.
def _line(ys, **kw):
    return {"type": "line", "series": [dict({"id": "s", "name": "y", "values": [{"x": i + 1, "y": y} for i, y in enumerate(ys)]}, **kw)]}


DEGEN = [
    {"id": "const", "title": "常数序列（4 个点都是 5）", "spec": _line([5, 5, 5, 5]), "expect": {"subpaths": 1, "ticks": True}},
    {"id": "zero", "title": "全零", "spec": _line([0, 0, 0]), "expect": {"subpaths": 1, "ticks": True}},
    {"id": "single", "title": "只有一个点", "spec": {"type": "line", "series": [{"id": "s", "name": "y", "values": [{"x": 3, "y": 7}]}]}, "expect": {"subpaths": 0, "dots": 1, "ticks": True}},
    {"id": "empty", "title": "没有数据", "spec": {"type": "line", "series": [{"id": "s", "name": "y", "values": []}]}, "expect": {"subpaths": 0}},
    {"id": "gaps", "title": "中间有 null 与 NaN", "spec": _line([1, None, 3, 4, "NaN", 2, 3]), "expect": {"subpaths": 2, "dots": 1, "dashes": 2}},
    {"id": "inf", "title": "含 +∞ 与 −∞ 的散点", "spec": {"type": "scatter", "series": [{"id": "s", "name": "y", "values": [{"x": 1, "y": 1}, {"x": 2, "y": "Infinity"}, {"x": 3, "y": "-Infinity"}, {"x": 4, "y": 2}]}]}, "expect": {"dots": 2, "dashes": 0}},
    {"id": "bar-zero", "title": "柱高全为 0", "spec": {"type": "bar", "series": [{"id": "s", "name": "y", "labels": True, "values": [{"x": c, "y": 0} for c in "ABC"]}]}, "expect": {"ticks": True}},
    {"id": "stack-zero", "title": "两层堆叠都为 0", "spec": {"type": "bar", "stacked": True, "series": [{"id": "a", "name": "a", "labels": True, "values": [{"x": "A", "y": 0}, {"x": "B", "y": 0}]}, {"id": "b", "name": "b", "labels": True, "values": [{"x": "A", "y": 0}, {"x": "B", "y": 0}]}]}, "expect": {"ticks": True}},
    {"id": "huge", "title": "从 10⁻¹² 到 10¹⁵", "spec": _line([1e-12, 1e15]), "expect": {"subpaths": 1, "ticks": True}},
    {"id": "tiny", "title": "10⁶ 附近只差 10⁻¹⁰", "spec": _line([1e6, 1e6 + 1e-10]), "expect": {"subpaths": 1, "ticks": True}},
    {"id": "domain", "title": "显式定义域 [2, 2]", "spec": dict(_line([2, 2]), y={"domain": [2, 2]}), "expect": {"subpaths": 1, "ticks": True}},
    {"id": "heat", "title": "热图：常数、null 与 +∞", "spec": {"type": "heatmap", "heat": {"rows": ["r1", "r2"], "cols": ["c1", "c2", "c3"], "values": [[3, 3, 3], [3, None, "Infinity"]]}}, "expect": {"dashes": 1}},
]


def degen_panels():
    """Static fallback per panel: the title and a one-line description of the input (no JS → no chart)."""
    out = []
    for c in DEGEN:
        out.append(f'<figure class="hs-panel hs-chart"><figcaption class="hs-panel__tag">{esc(c["title"])}</figcaption>'
                   f'<div class="hs-chart__canvas" id="degen-{c["id"]}" data-static>图由浏览器加载时绘制。</div></figure>')
    return "".join(out)


def degen_json():
    return '<script type="application/json" id="degen-specs">' + json.dumps(DEGEN, ensure_ascii=False, separators=(",", ":")) + "</script>"


# =============================================================================
# 4. Measurements (measure.json) → result blocks
# =============================================================================
CONFIGS = [("1440", "1440 浅色"), ("1280", "1280 浅色"), ("768", "768 浅色"), ("390", "390 浅色"),
           ("390d", "390 深色"), ("print", "打印")]
SCREEN = [c for c, _ in CONFIGS if c != "print"]
CASES = [
    ("titles", "超长标题", "text"), ("mixed", "中英混排", "text"), ("inline", "不换行的行内组件", "text"),
    ("url", "长 URL 与长邮箱", "text"), ("code", "长代码行", "code"), ("words", "不可断的长词", "text"),
    ("math", "复杂公式", "code"), ("table", "宽表格", "data"), ("charts", "多图与高密度图表", "data"),
    ("degenerate", "退化数据", "data"), ("combo", "多组件混排", "comp"), ("nesting", "五层嵌套列表", "comp"), ("toc", "超长目录项与面包屑", "comp"),
    ("empty", "空状态", "comp"), ("numbers", "极端数字", "data"), ("rtl", "从右到左的片段", "text"),
    ("print", "打印", "print"),
]
TAGS = {"text": "文字排版", "code": "代码与公式", "data": "数据与图表", "comp": "组件与导航", "print": "打印"}

M = json.loads(MEASURE.read_text(encoding="utf-8")) if MEASURE.exists() else None


def px(v, signed=False):
    if v is None:
        return "—"
    r = round(v)
    if abs(v) < 0.5:
        return "0"
    return (f"+{r:,}" if signed and r > 0 else f"{r:,}").replace(",", " ")


def case_result(cfg, cid):
    if not M:
        return None
    return M.get("results", {}).get(cfg, {}).get("cases", {}).get(cid)


def evaluate(cfg, res):
    """Verdict for one case under one configuration.

    Reasons are (key, label, detail) triples so that the same problem measured under several
    conditions can be shown on one line with its per-condition values."""
    fails, defects = [], []
    if res is None:
        return None, [], []
    if res.get("pageOverflow", 0) > 0.5:
        fails.append(("page", "页面横向溢出", f"{px(res['pageOverflow'])} px"))
    for b in res.get("boxes", []):
        if b.get("hidden"):
            continue
        worst = f"，最远的是 {b['worst']}" if b.get("worst") else ""
        if b.get("overflow", 0) > 2:
            fails.append(("box:" + b["label"], f"“{b['label']}”的内容越出框", f"{px(b['overflow'])} px{worst}"))
        elif b.get("overflow", 0) > 0.5:
            defects.append(("minor:" + b["label"], f"“{b['label']}”轻微越界（≤ 2 px）", f"{b['overflow']:.1f} px{worst}"))
        for c in b.get("clipped", []):
            fails.append(("clip:" + c["label"], f"{c['label']} 的内容被裁掉", f"{px(c['overflow'])} px"))
        for sc in b.get("scrollers", []):
            if cfg == "print" and sc["overflow"] > 0.5:
                fails.append(("pscroll:" + sc["label"], f"打印时 {sc['label']} 仍是滚动容器，溢出部分印不出来", f"{px(sc['overflow'])} px"))
            elif cfg != "print" and not sc.get("focusable"):
                defects.append(("nofocus:" + sc["label"], f"{sc['label']} 可以横滚，但键盘无法聚焦", f"{px(sc['overflow'])} px"))
    for ch in res.get("checks", []):
        if not ch.get("ok"):
            (fails if ch.get("severity") == "fail" else defects).append(("check:" + ch["id"], ch["label"], ch.get("detail") or ""))
    v = "fail" if fails else ("defect" if defects else "pass")
    return v, fails, defects


V_LABEL = {"pass": "通过", "defect": "缺陷", "fail": "未通过", None: "未测"}


def badge(v, extra=""):
    return f'<span class="st-v" data-v="{v or "none"}">{V_LABEL[v]}{extra}</span>'


def verdict_matrix():
    table = {}
    for cid, _, _ in CASES:
        for cfg, _ in CONFIGS:
            table[(cid, cfg)] = evaluate(cfg, case_result(cfg, cid))
    return table


VM = verdict_matrix()


def counts():
    c = {"pass": 0, "defect": 0, "fail": 0, "none": 0}
    for (cid, cfg), (v, _, _) in VM.items():
        c[v or "none"] += 1
    return c


COUNTS = counts()


def scoreboard_rows():
    rows = []
    for cid, name, tag in CASES:
        cells = []
        for cfg, label in CONFIGS:
            v, fails, defects = VM[(cid, cfg)]
            res = case_result(cfg, cid)
            extra = ""
            if res and res.get("pageOverflow", 0) > 0.5:
                extra = f'<span class="st-v__px">{px(res["pageOverflow"], True)} px</span>'
            cells.append(f"<td>{badge(v, extra)}</td>")
        rows.append(f'<tr data-tags="{tag}"><th scope="row"><a href="#case-{cid}">{esc(name)}</a></th>{"".join(cells)}</tr>')
    n_cols = len(CONFIGS) + 1
    rows.append(f'<tr class="hs-filter-empty" hidden><td colspan="{n_cols}"><div class="hs-state" data-state="empty">'
                '<p class="hs-state__title">没有动效类案例</p>'
                '<p>这一页只测排版、数据与组件。动效与交互的边界条件由<a href="../motion-lab/index.html">动效实验台</a>和'
                f'<a href="../interaction-lab/index.html">交互实验室</a>负责；清除筛选可回到全部 {len(CASES)} 个案例。</p></div></td></tr>')
    return "".join(rows)


def kpis():
    total = sum(COUNTS.values()) - COUNTS["none"]
    errs = console_total()
    items = [("测量", f"{total}" if M else "—", "次", f"{len(CASES)} 个案例 × {len(CONFIGS)} 种条件"),
             ("通过", f"{COUNTS['pass']}" if M else "—", "", "无溢出且检查项全部满足"),
             ("缺陷", f"{COUNTS['defect']}" if M else "—", "", "不溢出，但有可测的排版或可用性问题"),
             ("未通过", f"{COUNTS['fail']}" if M else "—", "", "溢出、裁切或硬性检查失败"),
             ("控制台错误", f"{errs}" if M else "—", "", "五种屏幕条件合计")]
    return "".join(f'<div class="hs-kpi"{" data-emphasis" if a == "未通过" and M and COUNTS["fail"] else ""}><span class="hs-kpi__label">{a}</span>'
                   f'<span class="hs-kpi__value">{b}{f"<span class=hs-kpi__unit>{c}</span>" if c else ""}</span>'
                   f'<span class="hs-kpi__note">{d}</span></div>' for a, b, c, d in items)


def console_total():
    if not M:
        return 0
    return sum(len(M["results"][c]["global"].get("console", [])) + len(M["results"][c]["global"].get("pageErrors", []))
               for c in SCREEN if c in M.get("results", {}))


def fact(cfg, cid, key, default=None):
    res = case_result(cfg, cid)
    if not res:
        return default
    return res.get("facts", {}).get(key, default)


def check(cfg, cid, key):
    res = case_result(cfg, cid)
    if not res:
        return None
    for ch in res.get("checks", []):
        if ch["id"] == key:
            return ch
    return None


def main_box(res):
    boxes = [b for b in (res or {}).get("boxes", []) if not b.get("hidden")]
    return boxes[0] if boxes else None


def result_block(cid):
    if not M:
        return ('<div class="st-result hs-lane-wide"><p class="st-result__head"><span class="st-result__label">实测</span>'
                f'{badge(None)}尚未测量：运行 <code>node examples/stress/measure.mjs</code> 后重新执行 build.py。</p></div>')
    rows = []
    for cfg, label in CONFIGS:
        res = case_result(cfg, cid)
        v, fails, defects = VM[(cid, cfg)]
        if res is None:
            rows.append(f'<tr><th scope="row">{label}</th><td colspan="6">未测</td></tr>')
            continue
        boxes = [b for b in res.get("boxes", []) if not b.get("hidden")]
        mb = boxes[0] if boxes else None
        over = max([b.get("overflow", 0) for b in boxes] or [0])
        scroll = [s for b in boxes for s in b.get("scrollers", [])]
        scroll_txt = "、".join(f"{s['label']} {px(s['overflow'])}" for s in scroll[:2]) + ("…" if len(scroll) > 2 else "") if scroll else "—"
        checks = res.get("checks", [])
        ok = sum(1 for c in checks if c.get("ok"))
        rows.append(f'<tr><th scope="row">{label}</th><td class="hs-num">{px(res.get("pageOverflow", 0))}</td>'
                    f'<td class="hs-num">{px(mb["width"]) if mb else "隐藏"}</td><td class="hs-num">{px(over)}</td>'
                    f'<td>{esc(scroll_txt)}</td><td class="hs-num">{ok} / {len(checks)}</td><td>{badge(v)}</td></tr>')
    table = ('<div class="hs-table-wrap" role="region" tabindex="0" aria-labelledby="res-' + cid + '-cap" style="--hs-table-min: 40rem">'
             '<table class="hs-table hs-table--dense st-res-table">'
             f'<caption id="res-{cid}-cap">“{esc(dict((c, n) for c, n, _ in CASES)[cid])}”的实测：单位 px，{esc(browser_short())}，{esc(M["measuredAt"][:10])} 测量</caption>'
             '<thead><tr><th scope="col">条件</th><th scope="col" class="hs-num">页面横向溢出</th><th scope="col" class="hs-num">主框宽</th>'
             '<th scope="col" class="hs-num">框内意外溢出</th><th scope="col">预期内横滚</th><th scope="col" class="hs-num">检查项</th><th scope="col">判定</th></tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table></div>')
    # One line per problem; the per-condition values are grouped when they repeat.
    reasons = {}
    for cfg, label in CONFIGS:
        v, fails, defects = VM[(cid, cfg)]
        for kind, lst in (("fail", fails), ("defect", defects)):
            for key, text, detail in lst:
                entry = reasons.setdefault((kind, key), {"text": text, "details": {}})
                entry["details"].setdefault(detail, []).append(label)
    items = []
    for (kind, key), e in sorted(reasons.items(), key=lambda kv: kv[0][0] != "fail"):
        parts = []
        for detail, labels in e["details"].items():
            where = "、".join(labels)
            parts.append(f"{esc(detail)}<span class=\"st-where\">（{esc(where)}）</span>" if detail else f"<span class=\"st-where\">{esc(where)}</span>")
        items.append(f'<li>{badge(kind)}<span>{esc(e["text"])}：{"；".join(parts)}</span></li>')
    obs = "".join(f"<li>{o}</li>" for o in observations(cid))
    worst = "fail" if any(VM[(cid, c)][0] == "fail" for c, _ in CONFIGS) else (
        "defect" if any(VM[(cid, c)][0] == "defect" for c, _ in CONFIGS) else "pass")
    summary = {"pass": "六种条件下都通过。", "defect": "没有溢出，但测到了下列缺陷。", "fail": "至少一种条件下未通过，原因如下。"}[worst]
    return (f'<div class="st-result hs-lane-wide" id="result-{cid}"><p class="st-result__head"><span class="st-result__label">实测</span>{badge(worst)}{summary}</p>'
            f'{table}'
            + (f'<ul class="st-reasons">{"".join(items)}</ul>' if items else "")
            + (f'<ul class="st-obs">{obs}</ul>' if obs else "")
            + "</div>")


def browser_short():
    m = re.search(r"Chromium ([\d.]+)", M["browser"]) if M else None
    return f"Chromium {m.group(1)}" if m else "Chromium"


def f1(v):
    return "—" if v is None else f"{v:.1f}"


def observations(cid):
    """Plain-language facts from the per-case probes (measure.mjs)."""
    o = []
    if not M:
        return o
    if cid == "titles":
        for cfg in ("1440", "390"):
            lines = fact(cfg, cid, "lines")
            split = fact(cfg, cid, "longWordLines")
            if lines:
                o.append(f"{cfg} px：三个标题分别排成 {lines[0]}、{lines[1]}、{lines[2]} 行；英文长词占 {split} 行"
                         + ("（被 <code>overflow-wrap: break-word</code> 硬断，断处没有连字符）" if split and split > 1 else "") + "。")
    elif cid == "mixed":
        g = fact("1440", cid, "autospaceGap")
        if g is not None:
            o.append(f"<code>text-autospace</code> {'受支持' if fact('1440', cid, 'autospaceSupported') else '不受支持'}：在 17 px 正文里，每个中西文交界多出 {g:.2f} px"
                     f"（约 {g / 17:.3f} em）；手打空格的交界多出 {fact('1440', cid, 'manualGap'):.2f} px，二者叠加时自动间距不再追加（测得 {fact('1440', cid, 'bothGap'):.2f} px）。")
        pw = fact("1440", cid, "punct")
        if pw:
            o.append("中文语境下的标点宽度（以 1 em = 正文字号计）：" + "，".join(f"“{esc(k)}” {v:.2f} em" for k, v in pw.items())
                     + "。按 GB/T 15834 的习惯，破折号和省略号各占两个汉字宽（2 em）。")
    elif cid == "url":
        for cfg in ("390",):
            a, b = fact(cfg, cid, "tableLink"), fact(cfg, cid, "tablePlain")
            if a and b:
                if b["table"] > b["wrap"] + 0.5:
                    plain_note = f"同一 URL 写成纯文本时表格被撑到 {px(b['table'])} px，只能横滚才能读完。"
                else:
                    plain_note = f"同一 URL 写成纯文本时表格宽 {px(b['table'])} px（容器 {px(b['wrap'])} px），已在单元格内折行，没有撑宽表格。"
                o.append(f"390 px：URL 写成链接的表格宽 {px(a['table'])} px（容器 {px(a['wrap'])} px）；" + plain_note)
            cap = fact(cfg, cid, "caption")
            if cap:
                beyond_note = f"最右端越出容器可见区 {px(cap['beyond'])} px。" if cap["beyond"] > 0.5 else "未越出容器可见区。"
                o.append(f"390 px：含纯文本 URL 的表题排成 {cap['lines']} 行，{beyond_note}")
    elif cid == "code":
        for cfg in ("1440", "390"):
            pre = fact(cfg, cid, "pre")
            if pre:
                o.append(f"{cfg} px：长行代码块内容宽 {px(pre['scrollWidth'])} px、可见 {px(pre['clientWidth'])} px，"
                         f"{'已由 hs-code.js 设为可聚焦的 region' if pre.get('focusable') else '不可聚焦'}；开启 <code>data-wrap</code> 的同一行排成 {pre.get('wrapLines')} 行。")
        il = fact("390", cid, "inlineLines")
        if il:
            o.append(f"390 px：最长的行内代码（64 位十六进制摘要）排成 {il} 行，没有越出段落。")
    elif cid == "words":
        ws = fact("390", cid, "words")
        if ws:
            o.append("390 px 时各词所占行数：" + "，".join(f"{esc(k)} {v} 行" for k, v in ws.items()) + "。")
        g = fact("1440", cid, "graphemes")
        if g:
            o.append(f"四个 emoji 序列共 {g['units']} 个 UTF-16 码元，<code>Intl.Segmenter</code> 切成 {g['clusters']} 个字素簇；"
                     "测量环境没有彩色 emoji 字体，截图中它们显示为分开的方框，但换行仍以字素簇为单位。")
        tofu = fact("1440", cid, "tofu")
        if tofu is not None:
            o.append("扩展 B 字形覆盖（以缺字方框为参照的像素比对）：" + "，".join(f"{esc(k)} {'缺字' if v else '有字形'}" for k, v in tofu.items()) + "。")
    elif cid == "math":
        for cfg in ("1440", "768", "390"):
            im = fact(cfg, cid, "inline")
            if im:
                o.append(f"{cfg} px：行内展开式宽 {px(im['width'])} px，所在容器宽 {px(im['container'])} px，"
                         + ("放得下。" if im["width"] <= im["container"] + 0.5 else f"越出 {px(im['width'] - im['container'])} px（行内 MathML 在 Chromium 中不会断行）。"))
        sp = fact("1440", cid, "alignSpread")
        if sp is not None:
            if sp > 0.5:
                o.append(f"多行推导中各行“=”的水平位置相差 {sp:.1f} px：<code>columnalign</code> 不在 MathML Core 里，Chromium 把每格居中。")
            else:
                o.append(f"多行推导中各行“=”的水平位置相差 {sp:.1f} px，等号已对齐。")
    elif cid == "table":
        st = fact("1440", cid, "sticky")
        if st:
            o.append(f"表格滚动 {st['scrolled']} px 后：第一行表头顶边 {st['row1']:.0f} px，第二行顶边 {st['row2']:.0f} px，"
                     f"{'两行重叠 ' + f1(st['overlap']) + ' px' if st['overlap'] > 0.5 else '没有重叠'}（相对滚动容器顶边）。")
        fc = fact("390", cid, "filter")
        if fc:
            o.append(f"390 px：筛选无结果时，提示行的 colspan 为 {fc['colspan']}（表格实际 {fc['columns']} 列），"
                     f"提示文字位于表格内 {px(fc['textLeft'])}–{px(fc['textRight'])} px，容器可见宽 {px(fc['visible'])} px。")
        na = fact("1440", cid, "numSpread")
        if na is not None:
            o.append(f"数值列右缘最大偏差 {na:.2f} px（<code>.hs-num</code> 右对齐 + <code>tabular-nums</code>）。")
        cv = fact("1440", cid, "covers")
        if cv:
            if cv["mismatched"] > 0:
                o.append(f"全页 {cv['total']} 个表格包裹层中，{cv['mismatched']} 个放在非画布表面上，滚动阴影的遮罩仍画成画布色"
                         "（截图取样：白底上左右边缘为 rgb(250, 241, 249)，发光板上为 rgb(16, 13, 17)）。")
            else:
                o.append(f"全页 {cv['total']} 个表格包裹层中，0 个出现画布色遮罩色带（滚动阴影随表面透明叠画）。")
        cc = M.get("contrastCheck")
        if cc:
            o.append(f"颜色交叉核对：build.py 解析出的 {cc['tokens']} 个“令牌 × 主题”颜色与 Chromium 实际绘制的像素相比，"
                     f"最大通道差 {cc['maxChannelDiff']}/255，由此带来的对比度最大差 {cc['maxContrastDiff']:.3f}。")
    elif cid == "charts":
        hm = fact("1440", cid, "heatmap")
        hs = fact("390", cid, "heatmap")
        if hm and hs:
            o.append(f"热图标签：1440 px 时渲染字号 {hm['font']:.1f} px、重叠 {hm['collisions']} 处；390 px 时 {hs['font']:.1f} px、重叠 {hs['collisions']} 处"
                     f"（--hs-k 为 {hs['k']:.2f}，上限 2.6）。")
        n = fact("1440", cid, "nodes")
        if n:
            o.append(f"图表区共 {n['svg']} 个 SVG、{n['circles']:,} 个圆点、{n['text']:,} 个文字节点；每行面板数：1440 px {fact('1440', cid, 'panelCols')}，"
                     f"768 px {fact('768', cid, 'panelCols')}，390 px {fact('390', cid, 'panelCols')}。")
    elif cid == "degenerate":
        d = fact("1440", cid, "degenerate")
        if d:
            drawn = sum(1 for x in d if x["drawn"])
            bad = sum(x["bad"] + x["tableBad"] for x in d)
            o.append(f"1440 px：{len(d)} 组输入画出 {drawn} 张图，SVG 属性与数据表中的 NaN / Infinity 共 {bad} 处。")
            g = next((x for x in d if x["id"] == "gaps"), None)
            if g:
                o.append(f"“中间有 null 与 NaN”（7 个点）：折线在两个空值处断开，画成 {g['subpaths']} 段，"
                         f"两边都没有邻点的那个点画成 {g.get('dots', '—')} 个圆点；数据表里写成“—”的格子 {g['tableDash']} 个。")
            for k in ("const", "tiny"):
                x = next((y for y in d if y["id"] == k), None)
                if x:
                    o.append(f"“{esc(next(c['title'] for c in DEGEN if c['id'] == k))}”的纵轴有 {x['ticks']} 个刻度，前三个是 {esc(x['tickText'])}。")
    elif cid == "combo":
        pop = fact("390", cid, "popover")
        if pop:
            o.append(f"390 px：点开脚注后预览框宽 {px(pop['width'])} px、左右边距 {px(pop['left'])} / {px(pop['rightGap'])} px，"
                     f"内容高 {px(pop['scrollHeight'])} px、可见 {px(pop['clientHeight'])} px（{'框内滚动' if pop['scrollHeight'] > pop['clientHeight'] + 1 else '无需滚动'}）。")
        q = fact("1440", cid, "quoteSizes")
        if q:
            o.append(f"嵌套引文字号：正文 {q[0]:.2f} px → 外层 {q[1]:.2f} px → 内层 {q[2]:.2f} px（每层 1.06 em 叠加）。")
        tb = fact("1440", cid, "tabs")
        if tb:
            o.append(f"标签页键盘测试：按 → 后选中“{esc(tb['after'])}”，面板{'随之切换' if tb['panel'] else '没有切换'}。")
    elif cid == "nesting":
        for cfg in ("1440", "390"):
            lv = fact(cfg, cid, "levels")
            if lv:
                o.append(f"{cfg} px：五层的左缩进依次为 " + "、".join(px(x) for x in lv["indent"]) + f" px，第 5 层可用宽度 {px(lv['width5'])} px。")
    elif cid == "toc":
        r = fact("1440", cid, "rail")
        if r:
            o.append(f"1440 px：目录栏宽 {px(r['width'])} px，最长条目排成 {r['maxLines']} 行；栏内横向溢出 {px(r['overflowX'])} px。")
        cm = fact("390", cid, "command")
        if cm:
            o.append(f"390 px：命令菜单里搜索“Pneumono”得到 {cm['results']} 条结果，对话框横向溢出 {px(cm['overflowX'])} px。")
    elif cid == "empty":
        ch = fact("1440", cid, "chip")
        if ch:
            o.append(f"点击“动效”筛选后计数显示“{esc(ch['count'])}”，空状态{'可见' if ch['visible'] else '不可见'}；清除后恢复 {ch['restored']} 行。")
        raw = fact("1440", cid, "rawHeight")
        if raw is not None:
            o.append(f"空 tbody 的表格总高 {px(raw)} px：只剩表题和表头，读者分不清是“没有数据”还是“没加载出来”。")
    elif cid == "numbers":
        d = fact("1440", cid, "decimalSpread")
        if d is not None:
            if d <= 1:
                o.append(f"十进制列已由 <code>hs-data.js</code> 的 <code>data-align=\"decimal\"</code> 按小数点对齐（1440 px 最大偏差 {d:.2f} px）。")
            else:
                o.append(f"十进制列里小数点的水平位置最多相差 {px(d)} px：右对齐只对齐末位，CSS 没有按小数点对齐。")
        t = fact("1440", cid, "tabular")
        if t:
            o.append(f"“1111111111”与“0000000000”的宽度：正文（proportional-nums）{t['bodyOnes']:.1f} / {t['bodyZeros']:.1f} px，表格内（tabular-nums）{t['tableOnes']:.1f} / {t['tableZeros']:.1f} px。")
        for cfg in ("1440", "768", "390"):
            k, ov = fact(cfg, cid, "kpiLines"), fact(cfg, cid, "kpiOver")
            if k and ov:
                o.append(f"{cfg} px：四个 KPI 数值分别排成 " + "、".join(str(x) for x in k) + " 行；越出各自格子 "
                         + "、".join(px(x) for x in ov) + " px。")
    elif cid == "rtl":
        r = fact("1440", cid, "order")
        if r:
            o.append(f"未隔离：希伯来词后的数字出现在词的{'左侧' if r['plainDigitLeft'] else '右侧'}；用 <code>&lt;bdi&gt;</code> 隔离后出现在{'左侧' if r['bdiDigitLeft'] else '右侧'}。"
                     f"阿拉伯语同样测试：未隔离 {'左侧' if r['arPlainDigitLeft'] else '右侧'}，隔离后 {'左侧' if r['arBdiDigitLeft'] else '右侧'}。")
    elif cid == "print":
        p = M.get("print", {})
        if p:
            o.append(f"Chromium 以 A4 输出 PDF 共 {p.get('pages', '—')} 页（<code>page.pdf</code>，preferCSSPageSize）。")
        fp = fact("print", cid, "printFacts")
        if fp:
            o.append(f"打印模拟下：<code>.hs-only-print</code> 的 display 为 <code>{esc(fp['onlyPrint'])}</code>；目录栏 <code>{esc(fp['rail'])}</code>；"
                     f"发光板背景 <code>{esc(fp['litBg'])}</code>；长代码 <code>white-space: {esc(fp['preWs'])}</code>；外链后缀 {esc(fp['linkAfter'])}。")
            if fp.get("maths"):
                o.append("打印时仍会被裁切的块级公式（px）：" + "，".join(f"{esc(m['id'])} {px(m['cut'])}" for m in fp["maths"]) + "。")
            if fp.get("tables"):
                o.append("越出纸面的表格（px）：" + "，".join(f"{esc(t['id'])} {px(t['over'])}" for t in fp["tables"]) + "。")
            if fp.get("codes"):
                o.append("被裁切的代码块（px）：" + "，".join(f"{esc(c['id'])} {px(c['cut'])}" for c in fp["codes"])
                         + "。<code>pre</code> 已改为 <code>pre-wrap</code>，但 <code>.hs-code code</code> 的 <code>min-inline-size: max-content</code> 没有在打印时取消，长行仍然不折，外层的 <code>overflow: hidden</code> 把它裁掉。")
    return o


# =============================================================================
# 5. Shared-layer issues: located by searching the shared files at build time
# =============================================================================
ISSUES = [
    {"case": "print", "check": "only-print", "title": "<code>.hs-only-print</code> 在打印时依然隐藏",
     "where": [("assets/css/utilities.css", ".hs-only-print { display: none !important; }"),
               ("assets/css/print.css", ".hs-only-print { display: block !important; }")],
     "symptom": "两条声明都带 <code>!important</code>。级联层对重要声明的优先级是反过来的：先声明的 <code>utilities</code> 层压过后声明的 <code>print</code> 层，所以打印时它仍是 <code>display: none</code>。",
     "fix": "把屏幕端的隐藏改成 <code>@media screen { .hs-only-print { display: none !important; } }</code>，或去掉 utilities 中的 <code>!important</code>。"},
    {"case": "table", "check": "sticky-rows", "title": "多行表头吸顶时互相覆盖",
     "where": [("assets/css/components/data.css", ".hs-table thead th {")],
     "symptom": "每个 <code>thead th</code> 都是 <code>position: sticky; top: 0</code>。两行表头滚动后都贴在顶边，第二行盖住第一行（分组表头“浅色 / 深色”看不见）。",
     "fix": "改为让整个 <code>thead</code> 吸顶：<code>.hs-table thead { position: sticky; top: 0; z-index: 1 }</code>，<code>th</code> 只保留背景色。"},
    {"case": "table", "check": "filter-visible", "title": "宽表筛选无结果时，提示落在可见区之外",
     "where": [("assets/js/hs-data.js", "empty.innerHTML = '<td colspan="), ("assets/css/components/data.css", ".hs-table-empty td {")],
     "symptom": "提示行跨满整张表并居中；表格比容器宽时，提示文字位于表格中部，窄屏上要横滚才能看到。",
     "fix": "提示单元格内放 <code>position: sticky; left: 0</code>、宽度等于容器可见宽度的块（例如 <code>max-inline-size: min(100%, 100cqi)</code>），或把空状态放到表格外。"},
    {"case": "table", "check": "filter-colspan", "title": "筛选空行的 colspan 按表头单元格总数计算",
     "where": [("assets/js/hs-data.js", "var heads = $$('thead th', table);")],
     "symptom": "<code>heads.length</code> 统计的是所有表头行的单元格，多行表头时 colspan 大于实际列数。",
     "fix": "用 <code>table.rows[0]</code> 的 colspan 之和或 <code>tbody</code> 首行的单元格数作为列数。"},
    {"case": "math", "check": "inline-fit", "title": "窄栏里的长行内公式越出容器",
     "where": [("assets/css/base/base.css", "math { font-family: var(--font-math);")],
     "symptom": "Chromium 不在行内 MathML 中断行，长公式是一个不可分的盒子；共享层只给块级公式设了 <code>overflow-x: auto</code>。",
     "fix": "给行内公式一个可滚动的外壳（如 <code>.hs-math-inline { display: inline-block; max-inline-size: 100%; overflow-x: auto; vertical-align: middle }</code>），并在文档里提示长式改用块级。"},
    {"case": "inline", "check": None, "title": "带 <code>white-space: nowrap</code> 的行内组件在窄屏越界",
     "where": [("assets/css/components/editorial.css", "white-space: nowrap;\n  }\n  .hs-claim::before"),
               ("assets/css/components/editorial.css", "white-space: nowrap;\n    padding-bottom: 0.05em;"),
               ("assets/css/components/feedback.css", "white-space: nowrap;\n    vertical-align: 0.1em;")],
     "symptom": "<code>.hs-claim</code>、<code>.hs-key</code>、<code>.hs-badge</code> 一律不换行；标签稍长就比 390 px 的正文栏宽。",
     "fix": "改为 <code>white-space: normal</code> 并加 <code>max-inline-size: 100%</code>；或仅在 <code>(min-width: 480px)</code> 时不换行。"},
    {"case": "url", "check": "plain-url", "title": "纯文本长 URL 撑宽表格",
     "where": [("assets/css/base/base.css", "overflow-wrap: break-word;")],
     "symptom": "正文用 <code>overflow-wrap: break-word</code>，它不影响最小内容宽度；表格按最小内容宽度分配列宽，纯文本 URL 因此把整张表撑宽。链接已单独设为 <code>anywhere</code>，纯文本没有。",
     "fix": "在 <code>.hs-table :is(td, th, caption)</code> 上设 <code>overflow-wrap: anywhere</code>。"},
    {"case": "mixed", "check": "cjk-punct", "title": "中文里的引号、破折号、省略号用了 Outfit 的西文字形",
     "where": [("assets/css/base/fonts.css", "U+2000-206F, U+20AC")],
     "symptom": "Outfit 的 <code>unicode-range</code> 包含 U+2000–206F，而字体栈里 Outfit 在中文字体之前，所以中文句子里的 “” —— …… 都由 Outfit 绘制，宽度远小于两个汉字。",
     "fix": "为 <code>:lang(zh)</code> 增加一个只覆盖这些标点的 <code>@font-face</code>（<code>src: local(\"PingFang SC\"), local(\"Noto Sans CJK SC\")</code>，<code>unicode-range: U+2014, U+2018-2019, U+201C-201D, U+2026, U+00B7</code>），放在 Outfit 之前。"},
    {"case": "charts", "check": "heatmap-collide", "title": "高密度热图在窄屏上标签重叠",
     "where": [("assets/js/html-style.js", "svg.style.setProperty('--hs-k', clamp(vb.width / w, 0.5, 2.6).toFixed(3));")],
     "symptom": "恒定字号让标签保持设计尺寸，但格子随图缩小；viewBox 超过 900 时还会被 2.6 的上限截断，标签同时变小又重叠。",
     "fix": "已提供：<code>.hs-chart__canvas--scroll</code> 加 <code>--hs-chart-min</code> 给图一个最小绘制宽度，窄屏在自己的框内横滚、打印时整图等比缩小；格内数字放不下时由核心脚本隐藏，数值仍在表 2。本页图 3 已使用。"},
    {"case": "table", "check": "freeze", "title": "宽表没有冻结首列",
     "where": [("assets/css/components/data.css", ".hs-table tbody th[scope=\"row\"] { white-space: nowrap; }")],
     "symptom": "横滚到右侧后，行头（令牌名）滚出视野，读者不知道当前读的是哪一行。",
     "fix": "已提供：给表格加 <code>.hs-table--freeze</code>，首列 <code>position: sticky</code>，底色取所在表面（<code>--hs-surface</code>）。本页表 2 已使用。"},
    {"case": "table", "check": "cover-color", "title": "表格放进纸面板或发光板后，两侧出现画布色色带",
     "where": [("assets/css/components/data.css", "linear-gradient(to right, var(--color-canvas) 30%, transparent) left / 1.5rem 100% no-repeat local,")],
     "symptom": "<code>.hs-table-wrap</code> 的滚动阴影遮罩写死为 <code>--color-canvas</code>。表格不在画布上时（白色纸面板、发光板、提示框），左右边缘各画出一条约 1.5 rem 宽的画布色渐变；本页测得白底上为 rgb(250, 241, 249)，发光板上为 rgb(16, 13, 17)，而底色分别是 rgb(255, 255, 255) 与 rgb(22, 18, 23)。",
     "fix": "遮罩色改用局部变量 <code>var(--hs-table-cover, var(--color-canvas))</code>，在 <code>.hs-plate</code>、<code>.hs-plate--lit</code>、<code>.hs-callout</code>、<code>.hs-table--plate</code> 等表面上把它设为各自的底色。"},
    {"case": "math", "check": "align", "title": "多行推导无法按等号对齐",
     "where": [("assets/css/base/base.css", "math[display=\"block\"] {")],
     "symptom": "Chromium 的 MathML Core 不支持 <code>columnalign</code>，<code>mtable</code> 每格居中；共享层没有替代规则。",
     "fix": "为对齐推导提供 CSS 约定（如 <code>mtable.hs-align mtd:nth-child(odd) { text-align: right } mtd:nth-child(even) { text-align: left }</code>），或在文档中推荐 <code>.hs-derivation</code>。"},
    {"case": "numbers", "check": "kpi-overlap", "title": "不可断的 KPI 数值压到相邻一格",
     "where": [("assets/css/components/data.css", ".hs-kpi {\n    display: grid;")],
     "symptom": "<code>.hs-kpi</code> 是只有一条隐式 <code>auto</code> 列的网格；数字用窄不换行空格分组后成为一个不可断的串，<code>auto</code> 列按它的最小内容宽度撑开，数值越出自己的格子，压在右边那一格上（<code>overflow-wrap: break-word</code> 不降低最小内容宽度，所以也来不及断行）。",
     "fix": "给 <code>.hs-kpi</code> 加 <code>grid-template-columns: minmax(0, 1fr)</code>；数值再配合容器查询单位缩小字号（如 <code>font-size: min(var(--hs-kpi-size), 9cqi)</code>），而不是在数字中间断行。"},
    {"case": "print", "check": "print-code", "title": "打印时长代码行被裁掉",
     "where": [("assets/css/components/technical.css", ".hs-code code { display: block; min-inline-size: max-content;"),
               ("assets/css/print.css", ".hs-code pre, .hs-terminal pre { white-space: pre-wrap; overflow-wrap: anywhere; }")],
     "symptom": "print.css 把 <code>pre</code> 改成 <code>pre-wrap</code>，但没有取消 <code>.hs-code code</code> 的 <code>min-inline-size: max-content</code>：代码行仍按最长一行排，外层 <code>.hs-code</code> 的 <code>overflow: hidden</code> 把右侧裁掉，纸上缺字。",
     "fix": "在 print.css 中加 <code>.hs-code code { min-inline-size: 0; overflow-wrap: anywhere; }</code>（与 <code>[data-wrap]</code> 的规则相同）。"},
    {"case": "print", "check": "print-tables", "title": "打印时宽表越出纸面",
     "where": [("assets/css/print.css", ".hs-table-wrap, .hs-code pre, .hs-terminal pre { overflow: visible !important;"),
               ("assets/css/components/data.css", ".hs-table-wrap > table { min-inline-size: max(100%, var(--hs-table-min, 0px)); }")],
     "symptom": "打印时表格包裹层不再滚动，而 <code>--hs-table-min</code> 与不换行的列头仍然生效，宽于 A4 可印宽度的表格右侧印不出来。",
     "fix": "打印时取消最小宽度并允许列头换行：<code>.hs-table-wrap > table { min-inline-size: 0 } .hs-table thead th { white-space: normal }</code>；超宽表再按 <code>@page { size: A4 landscape }</code> 或 <code>zoom</code> 处理，并在文档里写明。"},
    {"case": "print", "check": "print-math", "title": "打印时过宽的块级公式被裁切",
     "where": [("assets/css/base/base.css", "math[display=\"block\"] {"), ("assets/css/print.css", ".hs-table-wrap, .hs-code pre, .hs-terminal pre { overflow: visible !important;")],
     "symptom": "<code>math[display=block]</code> 与 <code>.hs-equation &gt; math</code> 设了 <code>overflow-x: auto</code>；若打印样式没有改回 <code>overflow: visible</code>，超出 A4 可印宽度的公式在纸上会被裁切。",
     "fix": "在 print.css 中为 <code>math[display=block], .hs-equation &gt; math, .hs-derivation__expr</code> 设 <code>overflow: visible</code>，过宽时用 <code>zoom</code> 或 <code>font-size</code> 缩小，并在文档里提示长式应分行。"},
    {"case": "code", "check": "inline-code-fit", "title": "行内代码折行时，复制的内边距越出栏宽 1 px 左右",
     "where": [("assets/css/base/base.css", "box-decoration-break: clone;")],
     "symptom": "<code>:not(pre) &gt; code</code> 用 <code>box-decoration-break: clone</code> 给每个行片段都加 0.36 em 的内边距；在空格处折行时，行尾片段的内边距没有计入行宽，背景越出正文栏约 1 px。",
     "fix": "影响很小；若要消除，可把行内代码的左右内边距改为 <code>padding-inline: 0.36em 0</code> 加 <code>margin-inline-end: 0.36em</code>，或接受这一像素级越界。"},
]


def locate(rel, needle):
    p = REPO / rel
    if not p.exists():
        return None
    text = p.read_text(encoding="utf-8")
    i = text.find(needle)
    if i < 0:
        return None
    return text.count("\n", 0, i) + 1


def issue_status(issue):
    """True = reproduced (with the conditions), False = measured and not reproduced, None = not measured."""
    if not M:
        return None, []
    hits, seen = [], False
    for cfg, label in CONFIGS:
        v, fails, defects = VM[(issue["case"], cfg)]
        if issue["check"]:
            ch = check(cfg, issue["case"], issue["check"])
            if ch is not None:
                seen = True
                if not ch.get("ok"):
                    hits.append(label)
        elif v is not None:
            seen = True
            if v in ("fail", "defect"):
                hits.append(label)
    if not seen:
        return None, []
    return bool(hits), hits


def issues_list():
    out = []
    for it in ISSUES:
        status, hits = issue_status(it)
        if status is False:
            state = '<span class="st-v" data-v="pass">本次未复现</span>'
        elif status is None:
            state = badge(None)
        else:
            state = f'<span class="st-v" data-v="fail">复现</span><span class="st-where">{esc("、".join(hits))}</span>'
        locs = []
        for rel, needle in it["where"]:
            ln = locate(rel, needle)
            locs.append(f'<code>{esc(rel)}:{ln}</code>' if ln else f'<code>{esc(rel)}</code>（相关代码已重构）')
        out.append(f'<li class="st-issue"><p class="st-issue__head"><a href="#case-{it["case"]}">{it["title"]}</a>{state}</p>'
                   f'<dl class="hs-slots"><div><dt>位置</dt><dd>{"，".join(locs)}</dd></div>'
                   f'<div><dt>现象</dt><dd>{it["symptom"]}</dd></div><div><dt>建议</dt><dd>{it["fix"]}</dd></div></dl></li>')
    return "".join(out)


def errors_rows(raw=False):
    if not M:
        return '<tr><td colspan="3">尚未测量</td></tr>' if not raw else ""
    rows = []
    for cfg, label in CONFIGS:
        g = M["results"].get(cfg, {}).get("global", {})
        for e in g.get("pageErrors", []):
            rows.append(f'<tr><th scope="row">{label}</th><td>pageerror</td><td>{esc(e)}</td></tr>')
    if not rows and not raw:
        return '<tr class="hs-table-empty"><td colspan="3">六种条件下都没有捕获到页面错误（pageerror）。</td></tr>'
    return "".join(rows)


def requests_rows():
    if not M:
        return '<tr><td colspan="2">尚未测量</td></tr>'
    rows = []
    for cfg, label in CONFIGS:
        g = M["results"].get(cfg, {}).get("global", {})
        for u in g.get("external", []):
            rows.append(f'<tr><th scope="row">{label}</th><td>{esc(u)}</td></tr>')
    return "".join(rows) or '<tr class="hs-table-empty"><td colspan="2">没有任何非 file:// 请求：页面完全离线。</td></tr>'


def console_rows():
    if not M:
        return '<tr><td colspan="3">尚未测量</td></tr>'
    rows = []
    for cfg, label in CONFIGS:
        g = M["results"].get(cfg, {}).get("global", {})
        for e in g.get("console", []):
            rows.append(f'<tr><th scope="row">{label}</th><td>{esc(e.split(":")[0])}</td><td>{esc(e)}</td></tr>')
    return "".join(rows) or '<tr class="hs-table-empty"><td colspan="3">六种条件下控制台没有错误或警告。</td></tr>'


# =============================================================================
# 6. Assemble
# =============================================================================
def meta_value(key):
    if not M:
        return "尚未测量"
    ver = re.search(r"Chromium (\d+)", M["browser"])
    return {"date": M["measuredAt"][:10], "browser": M["browser"], "playwright": M.get("playwright", "—"),
            "chromium": ver.group(1) if ver else "—"}[key]


def zh_number(n):
    """1–99 in Chinese numerals (十七, 二十, 二十三); other values as digits."""
    d = "零一二三四五六七八九"
    if not 0 < n < 100:
        return str(n)
    tens, ones = divmod(n, 10)
    return (("" if tens == 1 else d[tens]) + "十" if tens else "") + (d[ones] if ones else "")


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2


def marks_sentence():
    """Which categorical data colour has the lowest median contrast across the 14 surfaces, per scheme."""
    out = []
    for sc, name in (("light", "浅色"), ("dark", "深色")):
        meds = {t: median([RATIOS[(t, sc, s)] for s in SURFACES]) for t, k in TEXT_TOKENS if t.startswith("--color-data-")}
        lo = min(meds, key=meds.get)
        hi = max(meds, key=meds.get)
        out.append(f"{name}主题下中位数最低的是 {short(lo)}（{meds[lo]:.1f}），最高的是 {short(hi)}（{meds[hi]:.1f}）")
    return "；".join(out)


VALUES = {
    "words.en": WORDS["en"], "words.en.len": len(WORDS["en"]),
    "words.de": WORDS["de"], "words.de.len": len(WORDS["de"]),
    "words.caffeine": WORDS["caffeine"], "words.glucose": WORDS["glucose"], "words.ibuprofen": WORDS["ibuprofen"],
    "pow2_256": str(2 ** 256), "pow2_256.len": len(str(2 ** 256)),
    "fact100": str(math.factorial(100)), "fact100.len": len(str(math.factorial(100))),
    "sha.tokens": sha256(TOKENS_CSS),
    "ext_b": "".join(EXT_B),
    "emoji": "".join(EMOJI),
    "ease.line": EASE_LINE_NO, "ease.len": len(EASE_LINE.strip()), "ease.start": EASE_START,
    "py_lum.line": PY_LUM_LINE, "js_lum.line": JS_LUM_LINE,
    "code.ease": code_block(EASE_BLOCK),
    "code.py_lum": code_block(PY_LUM), "code.js_lum": code_block(JS_LUM),
    "stats.pairs": STATS["pairs"], "stats.text_pairs": STATS["text_pairs"], "stats.text_below": STATS["text_below"],
    "stats.mark_pairs": STATS["mark_pairs"], "stats.mark_below": STATS["mark_below"],
    "stats.max": f"{STATS['max']:.2f}", "stats.min": f"{STATS['min']:.2f}",
    "n_text": len(TEXT_TOKENS), "n_surf": len(SURFACES), "n_cols": 1 + 2 * len(SURFACES),
    "scatter.seed": SEED, "scatter.clipped": CLIPPED,
    "scatter.rA": f"{SCATTER_STATS['A'][4]:.3f}", "scatter.rAll": f"{SCATTER_STATS['all'][4]:.3f}",
    "eps": repr(EPS), "fmax": repr(FMAX), "sub": repr(SUB),
    "meta.date": meta_value("date"), "meta.browser": meta_value("browser"), "meta.playwright": meta_value("playwright"), "meta.chromium": meta_value("chromium"),
    "n_cases": len(CASES), "n_configs": len(CONFIGS), "n_cases.zh": zh_number(len(CASES)),
    "degen.n": len(DEGEN),
    "count.fail": COUNTS["fail"], "count.defect": COUNTS["defect"], "count.pass": COUNTS["pass"],
    "python": str(sys.version_info[0]),  # major version: stdlib arithmetic is deterministic across Python 3.x
    "marks.sentence": marks_sentence(),
}

BLOCKS = {
    "kpis": kpis, "scoreboard": scoreboard_rows, "contrast-table": contrast_table,
    "heatmap": heatmap_svg, "heatmap-legend": heatmap_legend,
    "multiples": multiples_svg, "multiples-rows": multiples_rows, "cobweb": cobweb_svg,
    "scatter": scatter_svg, "scatter-rows": scatter_rows, "scatter-sample": scatter_sample_rows,
    "numbers-rows": numbers_rows, "kpi-extreme": kpi_extreme, "unicode-list": unicode_list,
    "emoji-rows": emoji_rows, "binomial-6": lambda: binomial_mathml(6), "binomial-9-block": lambda: binomial_mathml(9, True),
    "issues": issues_list, "errors-raw": lambda: errors_rows(raw=True), "errors-rows": errors_rows,
    "requests-rows": requests_rows, "console-rows": console_rows,
    "degen-panels": degen_panels, "degen-json": degen_json,
}


def stress_json():
    data = {"colors": COLORS, "surfaces": SURFACES, "text": [t for t, _ in TEXT_TOKENS]}
    return '<script type="application/json" id="stress-data">' + json.dumps(data, separators=(",", ":")) + "</script>"


def check_fresh(page):
    """`python3 examples/stress/build.py --check`: compare a fresh build with the committed index.html;
    write nothing; exit 1 if they differ. (Documented here, not in the module docstring, so the line
    numbers this page quotes from build.py do not move.)"""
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
    src = re.sub(r"<!--@result:([\w-]+)-->", lambda m: result_block(m.group(1)), src)
    src = re.sub(r"<!--@([\w-]+)-->", lambda m: stress_json() if m.group(1) == "json" else BLOCKS[m.group(1)](), src)
    src = re.sub(r"\{\{([\w.]+)\}\}", lambda m: str(VALUES[m.group(1)]), src)
    left = re.findall(r"\{\{[^}]*\}\}|<!--@[^>]*-->", src)
    if left:
        raise SystemExit(f"unresolved placeholders: {left[:5]}")
    banner = "<!-- GENERATED by examples/stress/build.py from index.src.html (+ measure.json) — edit the source, then rebuild. -->\n"
    page = src.replace("<!doctype html>\n", "<!doctype html>\n" + banner, 1)
    if check:
        return check_fresh(page)
    (HERE / "index.html").write_text(page, encoding="utf-8")
    state = f"measured {M['measuredAt']}" if M else "no measure.json yet"
    print(f"wrote index.html ({len(src) / 1024:.1f} KB; {state}; verdicts pass {COUNTS['pass']} / defect {COUNTS['defect']} / fail {COUNTS['fail']})")


if __name__ == "__main__":
    sys.exit(build(check="--check" in sys.argv[1:]))
