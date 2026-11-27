"""Build examples/flagship/index.html from index.src.html + data.json.

    python3 examples/flagship/compute.py > examples/flagship/data.json
    python3 examples/flagship/build.py
    python3 examples/flagship/build.py --check   # exit 1 if index.html differs from a fresh build; writes nothing

Placeholders in index.src.html:
    {{path.to.value|fmt}}   number from data.json (fmt: pct, pct1, pct2, f2, f3, f4, int, raw)
    <!--@svg:name-->        static SVG figure generated below (JS only enhances it)
    <!--@table:name-->      generated table body
    <!--@json-->            inline JSON for the page script
Static figures use the shared chart vocabulary (.ch-*) so they follow the theme.
"""
import html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
# Dot-free aliases for placeholders, plus the real source & output of sample.py.
DATA["m"] = {"t025": DATA["multiples"]["0.25"], "t05": DATA["multiples"]["0.5"], "t1": DATA["multiples"]["1.0"],
             "t2": DATA["multiples"]["2.0"], "t4": DATA["multiples"]["4.0"]}
DATA["s"] = {"t05": DATA["sampling"]["0.5"], "t1": DATA["sampling"]["1.0"], "t2": DATA["sampling"]["2.0"]}
DATA["curve_n"] = len(DATA["curve"])
DATA["code_sample"] = html.escape((HERE / "sample.py").read_text(encoding="utf-8").rstrip("\n"), quote=False)
DATA["code_output"] = html.escape((HERE / "sample.out").read_text(encoding="utf-8").rstrip("\n"), quote=False)
DATA["python_version"] = (HERE / "sample.out.version").read_text(encoding="utf-8").split()[-1]


def get(path):
    cur = DATA
    for key in path.split("."):
        cur = cur[int(key)] if isinstance(cur, list) else cur[key]
    return cur


def fmt(v, spec="raw"):
    if spec == "pcts":  # bar labels: never print a non-zero value as 0.0%
        return "<0.1%" if 0 < v < 0.0005 else f"{v * 100:.1f}%"
    if spec == "pct":
        return f"{v * 100:.0f}%"
    if spec.startswith("pct"):
        return f"{v * 100:.{int(spec[3:])}f}%"
    if spec.startswith("f"):
        return f"{v:.{int(spec[1:])}f}"
    if spec == "int":
        return f"{int(round(v)):,}"
    return str(v)


def esc(s):
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------- SVG helpers
def bars_svg(values, labels, *, w=560, h=250, ymax=None, ids=None, group_of=None, title="", desc="",
             value_fmt="pct1", label_size=13, show_values=True, cls="", top_pad=26, grid=False):
    m = {"l": 8, "r": 8, "t": top_pad, "b": 30}
    iw, ih = w - m["l"] - m["r"], h - m["t"] - m["b"]
    n = len(values)
    step = iw / n
    bw = step * 0.62
    ymax = ymax or max(values)
    if grid:
        m["l"] = 40
        iw = w - m["l"] - m["r"]
        step = iw / n
        bw = step * 0.62
    parts = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}" class="{cls}">',
             f"<desc>{esc(desc)}</desc>",
             f'<line class="ch-axis" x1="{m["l"]}" x2="{w - m["r"]}" y1="{m["t"] + ih}" y2="{m["t"] + ih}"/>']
    if grid:
        for g in (0.25, 0.5, 0.75, 1.0):
            gy = m["t"] + ih - g / ymax * ih
            parts.append(f'<line class="ch-grid" x1="{m["l"]}" x2="{w - m["r"]}" y1="{gy:.1f}" y2="{gy:.1f}"/>')
            parts.append(f'<text class="ch-tick" x="{m["l"] - 8}" y="{gy:.1f}" text-anchor="end" dominant-baseline="middle">{g * 100:.0f}%</text>')
    for i, (v, lab) in enumerate(zip(values, labels)):
        x = m["l"] + i * step + (step - bw) / 2
        bh = max(0.0, v / ymax * ih)
        y = m["t"] + ih - bh
        series = group_of(i) if group_of else "ch-s1"
        bid = f' id="{ids}-bar-{i}"' if ids else ""
        lid = f' id="{ids}-val-{i}"' if ids else ""
        parts.append(f'<rect class="ch-bar {series}"{bid} x="{x:.2f}" y="{y:.2f}" width="{bw:.2f}" height="{bh:.2f}" rx="3"/>')
        if show_values:
            parts.append(f'<text class="ch-label" text-anchor="middle"{lid} x="{x + bw / 2:.2f}" y="{y - 7:.2f}">{esc(fmt(v, value_fmt))}</text>')
        parts.append(f'<text class="ch-tick{" ch-tick--lg" if label_size >= 14 else ""}" text-anchor="middle" x="{x + bw / 2:.2f}" y="{m["t"] + ih + 20}">{esc(lab)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def scale(d0, d1, r0, r1):
    return lambda v: r0 + (v - d0) / (d1 - d0) * (r1 - r0)


def entropy_svg():
    curve = DATA["curve"]
    w, h = 640, 300
    m = {"l": 44, "r": 20, "t": 34, "b": 58}
    xs = scale(0, 5, m["l"], w - m["r"])
    ys = scale(0, 2.0, h - m["b"], m["t"])
    p = ['<svg viewBox="0 0 640 300" role="img" aria-labelledby="fig-entropy-title fig-entropy-desc" id="entropy-svg">',
         '<title id="fig-entropy-title">熵随温度变化</title>',
         '<desc id="fig-entropy-desc">示例 logits 的熵 H(T)（单位 nat）随温度 T 从 0.1 增加到 5 单调上升，并逼近上限 log 6 ≈ 1.79。</desc>']
    for v in (0, 0.5, 1.0, 1.5, 2.0):
        y = ys(v)
        p.append(f'<line class="ch-grid" x1="{m["l"]}" x2="{w - m["r"]}" y1="{y:.1f}" y2="{y:.1f}"/>')
        if v < 2.0:
            p.append(f'<text class="ch-tick" x="{m["l"] - 8}" y="{y:.1f}" text-anchor="end" dominant-baseline="middle">{v:.1f}</text>')
    for v in range(0, 6):
        x = xs(v)
        p.append(f'<line class="ch-axis" x1="{x:.1f}" x2="{x:.1f}" y1="{h - m["b"]}" y2="{h - m["b"] + 4}"/>')
        p.append(f'<text class="ch-tick" x="{x:.1f}" y="{h - m["b"] + 20}" text-anchor="middle">{v}</text>')
    p.append(f'<line class="ch-axis" x1="{m["l"]}" x2="{w - m["r"]}" y1="{h - m["b"]}" y2="{h - m["b"]}"/>')
    p.append(f'<text class="ch-title" x="{w - m["r"]}" y="{h - 6}" text-anchor="end">温度 T</text>')
    p.append(f'<text class="ch-title" x="0" y="14">熵 H（nat）</text>')
    logk = DATA["logK"]
    y = ys(logk)
    p.append(f'<line class="ch-rule" x1="{m["l"]}" x2="{w - m["r"]}" y1="{y:.1f}" y2="{y:.1f}"/>')
    p.append(f'<text class="ch-annot-text" x="{w - m["r"]}" y="{y - 8:.1f}" text-anchor="end">上限 log 6 ≈ {logk:.2f}</text>')
    d = "".join(("M" if i == 0 else "L") + f"{xs(c['t']):.2f},{ys(c['H']):.2f}" for i, c in enumerate(curve))
    p.append(f'<path class="ch-line ch-s1" d="{d}" id="entropy-line"/>')
    one = next(c for c in curve if abs(c["t"] - 1.0) < 1e-9)
    p.append(f'<g id="entropy-marker" transform="translate({xs(1.0):.2f} {ys(one["H"]):.2f})">'
             f'<line class="ch-annot" x1="0" x2="0" y1="0" y2="{h - m["b"] - ys(one["H"]):.2f}" id="entropy-drop"/>'
             f'<circle class="ch-marker" r="5"/>'
             f'<text class="ch-annot-text" x="10" y="22" id="entropy-label">T = 1.00，H = {one["H"]:.3f}</text></g>')
    p.append("</svg>")
    return "".join(p).replace('id="entropy-svg"', f'id="entropy-svg" data-x0="{m["l"]}" data-x1="{w - m["r"]}" data-y0="{h - m["b"]}" data-y1="{m["t"]}" data-hmax="2.0" data-tmax="5"')


def reliability_svg(which, label):
    c = DATA["calibration"][which]
    w, h = 300, 300
    m = {"l": 44, "r": 12, "t": 26, "b": 40}
    xs = scale(0, 1, m["l"], w - m["r"])
    ys = scale(0, 1, h - m["b"], m["t"])
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}的可靠性图">']
    for v in (0, 0.25, 0.5, 0.75, 1.0):
        p.append(f'<line class="ch-grid" x1="{m["l"]}" x2="{w - m["r"]}" y1="{ys(v):.1f}" y2="{ys(v):.1f}"/>')
        p.append(f'<text class="ch-tick" x="{m["l"] - 6}" y="{ys(v):.1f}" text-anchor="end" dominant-baseline="middle">{v:g}</text>')
        p.append(f'<text class="ch-tick" x="{xs(v):.1f}" y="{h - m["b"] + 16}" text-anchor="middle">{v:g}</text>')
    bins = c["bins"]
    bw = (xs(1) - xs(0)) / len(bins)
    for b in bins:
        if not b["n"]:
            continue
        x = xs(b["lo"])
        ya = ys(b["accuracy"])
        yc = ys(b["confidence"])
        p.append(f'<rect class="ch-bar ch-s4" x="{x + 1:.2f}" y="{ya:.2f}" width="{bw - 2:.2f}" height="{ys(0) - ya:.2f}" rx="1.5"><title>置信度 {b["lo"]:.2f}–{b["hi"]:.2f}：n = {b["n"]}，平均置信度 {b["confidence"]:.3f}，准确率 {b["accuracy"]:.3f}</title></rect>')
        gap_top, gap_h = min(ya, yc), abs(ya - yc)
        if gap_h > 0.5:
            p.append(f'<rect class="rel-gap" x="{x + 1:.2f}" y="{gap_top:.2f}" width="{bw - 2:.2f}" height="{gap_h:.2f}"/>')
    p.append(f'<line class="ch-rule" x1="{xs(0):.1f}" y1="{ys(0):.1f}" x2="{xs(1):.1f}" y2="{ys(1):.1f}"/>')
    p.append(f'<line class="ch-axis" x1="{m["l"]}" x2="{w - m["r"]}" y1="{ys(0):.1f}" y2="{ys(0):.1f}"/>')
    p.append(f'<text class="ch-label" x="{m["l"]}" y="{m["t"] - 10}">{esc(label)} · ECE {c["ece"] * 100:.1f}%</text>')
    p.append(f'<text class="ch-title" x="{w - m["r"]}" y="{h - 4}" text-anchor="end">平均置信度</text>')
    p.append("</svg>")
    return "".join(p)


def tok_group(i):
    return "ch-s1" if i < 3 else "ch-s5"


def multiples():
    out = []
    for t, vals in DATA["multiples"].items():
        tt = float(t)
        title = f"T = {tt:g}"
        svg = bars_svg(vals, DATA["tokens"], w=220, h=180, ymax=1.0, group_of=tok_group,
                       title=f"温度 {tt:g} 时的分布", desc="、".join(f"{a} {b * 100:.1f}%" for a, b in zip(DATA["tokens"], vals)),
                       value_fmt="pcts", label_size=12, top_pad=22)
        out.append(f'<figure class="hs-panel"><button class="hs-thumb hs-thumb--plain" type="button" data-hs-lightbox data-caption="温度 {tt:g}：{esc("、".join(f"{a} {b * 100:.1f}%" for a, b in zip(DATA["tokens"], vals)))}">{svg}</button>'
                   f'<figcaption class="hs-panel__tag">{title}</figcaption></figure>')
    return "".join(out)


def teacher():
    tch = DATA["teacher"]
    out = []
    for key, tlabel in (("T1", "T = 1"), ("T4", "T = 4")):
        vals = tch[key]
        svg = bars_svg(vals, tch["classes"], w=300, h=200, ymax=1.0, group_of=lambda i: "ch-s1" if i == 0 else "ch-s2",
                       title=f"教师模型在 {tlabel} 时的输出", desc="、".join(f"{a} {b * 100:.2f}%" for a, b in zip(tch["classes"], vals)),
                       value_fmt="pcts", top_pad=22)
        out.append(f'<figure class="hs-panel">{svg}<figcaption class="hs-panel__tag">{tlabel}</figcaption></figure>')
    return "".join(out)


def hero():
    p1 = DATA["multiples"]["1.0"]
    return bars_svg(p1, DATA["tokens"], w=560, h=280, ymax=1.0, ids="hero", group_of=tok_group, grid=True,
                    title="“今天的天气很”之后各候选词的概率（温度 1）", desc="、".join(f"{a} {b * 100:.1f}%" for a, b in zip(DATA["tokens"], p1)) + "。",
                    value_fmt="pct1", label_size=14)


def stage():
    p1 = DATA["multiples"]["1.0"]
    return bars_svg(p1, DATA["tokens"], w=520, h=300, ymax=1.0, ids="stage", group_of=tok_group, grid=True,
                    title="采样舞台：当前温度下的分布", desc="随右侧步骤改变温度。初始为温度 1。", value_fmt="pct1", label_size=14)


def calibration_rows():
    c = DATA["calibration"]
    b, a = c["before"], c["after"]
    rows = [
        ("负对数似然 NLL（越低越好）", f'{b["nll"]:.3f}', f'{a["nll"]:.3f}', a["nll"] - b["nll"], "f3"),
        ("期望校准误差 ECE（15 桶）", f'{b["ece"] * 100:.1f}%', f'{a["ece"] * 100:.1f}%', (a["ece"] - b["ece"]) * 100, "pp"),
        ("准确率（top-1）", f'{b["accuracy"] * 100:.2f}%', f'{a["accuracy"] * 100:.2f}%', (a["accuracy"] - b["accuracy"]) * 100, "pp"),
    ]
    out = []
    for name, vb, va, d, kind in rows:
        sign = "0" if abs(d) < 1e-9 else ("+" if d > 0 else "-")
        dtxt = ("0" if sign == "0" else (f"{abs(d):.3f}" if kind == "f3" else f"{abs(d):.1f} 个百分点"))
        better = (sign == "-" and "NLL" in name) or (sign == "-" and "ECE" in name)
        out.append(f'<tr><th scope="row">{name}</th><td class="hs-num">{vb}</td><td class="hs-num"{" data-best" if better else ""}>{va}</td>'
                   f'<td class="hs-num"><span class="hs-delta" data-sign="{sign}">{"−" if sign == "-" else ""}{dtxt}</span></td></tr>')
    return "".join(out)


def bins_rows():
    c = DATA["calibration"]
    out = []
    for b, a in zip(c["before"]["bins"], c["after"]["bins"]):
        if not b["n"] and not a["n"]:
            continue
        cell = lambda x: "—" if x is None else f"{x:.3f}"
        out.append(f'<tr><th scope="row" class="hs-nowrap">{b["lo"]:.2f}–{b["hi"]:.2f}</th>'
                   f'<td class="hs-num">{b["n"]:,}</td><td class="hs-num">{cell(b["confidence"])}</td><td class="hs-num">{cell(b["accuracy"])}</td>'
                   f'<td class="hs-num">{a["n"]:,}</td><td class="hs-num">{cell(a["confidence"])}</td><td class="hs-num">{cell(a["accuracy"])}</td></tr>')
    return "".join(out)


def curve_rows():
    out = []
    for c in DATA["curve"]:
        if round(c["t"] * 100) % 50 == 0 or c["t"] in (0.1, 0.25, 0.75):
            out.append(f'<tr><th scope="row">{c["t"]:.2f}</th><td class="hs-num">{c["H"]:.3f}</td><td class="hs-num">{c["perplexity"]:.2f}</td>'
                       f'<td class="hs-num">{c["pmax"] * 100:.1f}%</td><td class="hs-num">{c["dHdT"]:.3f}</td></tr>')
    return "".join(out)


def sampling_rows():
    out = []
    toks = DATA["tokens"]
    for t, s in DATA["sampling"].items():
        cells = "".join(f'<td class="hs-num">{c}<span class="hs-muted"> / {e:.0f}</span></td>' for c, e in zip(s["counts"], s["expected"]))
        out.append(f'<tr><th scope="row">T = {float(t):g}</th>{cells}</tr>')
    return "".join(out)


SVGS = {
    "hero": hero, "stage": stage, "multiples": multiples, "teacher": teacher, "entropy": entropy_svg,
    "rel-before": lambda: reliability_svg("before", "校准前（T = 1）"),
    "rel-after": lambda: reliability_svg("after", f'温度缩放后（T̂ = {DATA["calibration"]["T_hat"]:.3f}）'),
}
TABLES = {"calibration": calibration_rows, "bins": bins_rows, "curve": curve_rows, "sampling": sampling_rows}


def page_json():
    keep = {k: DATA[k] for k in ("tokens", "logits", "logK")}
    return '<script type="application/json" id="flagship-data">' + json.dumps(keep, ensure_ascii=False) + "</script>"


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
    src = re.sub(r"<!--@svg:([\w-]+)-->", lambda m: SVGS[m.group(1)](), src)
    src = re.sub(r"<!--@table:([\w-]+)-->", lambda m: TABLES[m.group(1)](), src)
    src = src.replace("<!--@json-->", page_json())
    src = re.sub(r"\{\{([\w.]+)(?:\|(\w+))?\}\}", lambda m: fmt(get(m.group(1)), m.group(2) or "raw"), src)
    left = re.findall(r"\{\{[^}]*\}\}|<!--@[^>]*-->", src)
    if left:
        raise SystemExit(f"unresolved placeholders: {left[:5]}")
    banner = "<!-- GENERATED by examples/flagship/build.py from index.src.html + data.json — edit the source, then rebuild. -->\n"
    page = src.replace("<!doctype html>\n", "<!doctype html>\n" + banner, 1)
    if check:
        return check_fresh(page)
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote index.html ({len(src) / 1024:.1f} KB)")


if __name__ == "__main__":
    sys.exit(build(check="--check" in sys.argv[1:]))
