"""Build examples/essay/index.html from index.src.html (Python 3 standard library only).

    python3 examples/essay/build.py
    python3 examples/essay/build.py --check   # exit 1 if index.html differs from a fresh build; writes nothing

What it does — deterministic, no randomness, no network:
  1. Draws the static map illustrations (wide, tall for narrow screens, and the small
     margin locator). The terrain is a sum of Gaussian hills contoured with marching
     squares. It is decoration and encodes no data; only the four places, the route
     between them and the frontier carry meaning.
  2. Counts the essay per reading layer (skim / read / deep): Han characters plus Latin
     words between <!--@count:start--> and <!--@count:end-->, skipping svg, pre, math,
     aria-hidden and visually hidden text. These are the only numbers the page prints
     about itself.
  3. Replaces <!--@svg:name--> and {{name}} placeholders and writes index.html.

Placeholders: {{chars.skim}} {{chars.read}} {{chars.deep}} (rounded to 100, "约 N 字").
"""
import html
import math
import re
import sys
from collections import defaultdict
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent

ROLES = ("problem", "mechanism", "evidence", "boundary")
NAMES = {"problem": "问题", "mechanism": "机制", "evidence": "证据", "boundary": "边界"}
SUBS = {"problem": "为什么值得做", "mechanism": "为什么会成立", "evidence": "我们怎么知道", "boundary": "到哪里为止"}


def f1(v):
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


# ---------------------------------------------------------------------- terrain
def make_field(hills, ripple):
    amp, kx, ky = ripple

    def field(x, y):
        v = 0.0
        for cx, cy, h, sx, sy, rot in hills:
            dx, dy = x - cx, y - cy
            if rot:
                c, s = math.cos(rot), math.sin(rot)
                dx, dy = dx * c + dy * s, -dx * s + dy * c
            v += h * math.exp(-(dx * dx) / (2 * sx * sx) - (dy * dy) / (2 * sy * sy))
        return v + amp * math.sin(x / kx + 0.7) * math.cos(y / ky - 0.4)
    return field


def marching_squares(grid, step, level):
    """Return line segments of the iso-line `level` over a sampled grid."""
    ny, nx = len(grid), len(grid[0])
    segs = []

    def lerp(p, q, a, b):
        t = (level - a) / (b - a)
        return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))

    for j in range(ny - 1):
        for i in range(nx - 1):
            tl, tr, br, bl = grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]
            idx = (tl > level) << 3 | (tr > level) << 2 | (br > level) << 1 | (bl > level)
            if idx in (0, 15):
                continue
            x0, y0, x1, y1 = i * step, j * step, (i + 1) * step, (j + 1) * step
            top = lerp((x0, y0), (x1, y0), tl, tr)
            right = lerp((x1, y0), (x1, y1), tr, br)
            bottom = lerp((x0, y1), (x1, y1), bl, br)
            left = lerp((x0, y0), (x0, y1), tl, bl)
            centre_up = (tl + tr + br + bl) / 4 > level
            table = {
                1: [(left, bottom)], 2: [(bottom, right)], 3: [(left, right)], 4: [(top, right)],
                5: [(left, top), (bottom, right)] if centre_up else [(top, right), (left, bottom)],
                6: [(top, bottom)], 7: [(left, top)], 8: [(left, top)], 9: [(top, bottom)],
                10: [(top, right), (left, bottom)] if centre_up else [(left, top), (bottom, right)],
                11: [(top, right)], 12: [(left, right)], 13: [(bottom, right)], 14: [(left, bottom)],
            }
            segs.extend(table[idx])
    return segs


def join_segments(segs):
    key = lambda p: (round(p[0], 5), round(p[1], 5))
    ends = defaultdict(list)
    for k, (a, b) in enumerate(segs):
        ends[key(a)].append(k)
        ends[key(b)].append(k)
    used = [False] * len(segs)
    lines = []
    for k in range(len(segs)):
        if used[k]:
            continue
        used[k] = True
        line = list(segs[k])
        for forward in (True, False):
            while True:
                end = line[-1] if forward else line[0]
                nxt = next((m for m in ends[key(end)] if not used[m]), None)
                if nxt is None:
                    break
                used[nxt] = True
                a, b = segs[nxt]
                other = b if key(a) == key(end) else a
                if forward:
                    line.append(other)
                else:
                    line.insert(0, other)
        lines.append(line)
    return lines


def simplify(points, tol):
    """Ramer–Douglas–Peucker."""
    if len(points) < 3:
        return points
    (ax, ay), (bx, by) = points[0], points[-1]
    dx, dy = bx - ax, by - ay
    norm = math.hypot(dx, dy) or 1e-9
    best, idx = -1.0, 0
    for i in range(1, len(points) - 1):
        px, py = points[i]
        d = abs(dy * px - dx * py + bx * ay - by * ax) / norm if (dx or dy) else math.hypot(px - ax, py - ay)
        if d > best:
            best, idx = d, i
    if best <= tol:
        return [points[0], points[-1]]
    return simplify(points[: idx + 1], tol)[:-1] + simplify(points[idx:], tol)


def smooth_path(points, closed):
    """Catmull–Rom spline through the points, as cubic Bézier path data."""
    n = len(points)
    if n < 2:
        return ""
    if closed:
        pts = points[:-1] if points[0] == points[-1] else points[:]
        n = len(pts)
        get = lambda i: pts[i % n]
        rng = range(n)
        d = [f"M{f1(pts[0][0])},{f1(pts[0][1])}"]
    else:
        pts = points
        get = lambda i: pts[min(max(i, 0), n - 1)]
        rng = range(n - 1)
        d = [f"M{f1(pts[0][0])},{f1(pts[0][1])}"]
    for i in rng:
        p0, p1, p2, p3 = get(i - 1), get(i), get(i + 1), get(i + 2)
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d.append(f"C{f1(c1[0])},{f1(c1[1])} {f1(c2[0])},{f1(c2[1])} {f1(p2[0])},{f1(p2[1])}")
    if closed:
        d.append("Z")
    return "".join(d)


def contour_paths(w, h, hills, ripple, levels, step=8, tol=1.1, min_len=60, index_every=4):
    field = make_field(hills, ripple)
    nx, ny = int(w // step) + 2, int(h // step) + 2
    grid = [[field(i * step, j * step) for i in range(nx)] for j in range(ny)]
    out = []
    for li, level in enumerate(levels):
        for line in join_segments(marching_squares(grid, step, level)):
            length = sum(math.dist(line[i], line[i + 1]) for i in range(len(line) - 1))
            if length < min_len:
                continue
            closed = math.dist(line[0], line[-1]) < 1e-6
            pts = simplify(line, tol)
            if closed and pts[0] != pts[-1]:
                pts.append(pts[0])
            cls = "map-contour map-contour--index" if (li + 1) % index_every == 0 else "map-contour"
            out.append(f'<path class="{cls}" d="{smooth_path(pts, closed)}"/>')
    return out


# ---------------------------------------------------------------------- route
def bezier_point(p0, c1, c2, p1, t):
    u = 1 - t
    return (u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * p1[0],
            u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * p1[1])


def bezier_length(p0, c1, c2, p1, n=200):
    pts = [bezier_point(p0, c1, c2, p1, i / n) for i in range(n + 1)]
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(n))


def leg_paths(places, legs, draw):
    """One path per leg; the drawing is sequenced by fractions of a single story duration."""
    lengths = [bezier_length(places[a], c1, c2, places[b]) for a, b, c1, c2 in legs]
    total = sum(lengths)
    out, start = [], 0.0
    eases = ["var(--ease-exit)"] + ["var(--ease-linear)"] * (len(legs) - 2) + ["var(--ease-enter)"]
    for (a, b, c1, c2), ln, ease in zip(legs, lengths, eases):
        p0, p1 = places[a], places[b]
        d = f"M{f1(p0[0])},{f1(p0[1])} C{f1(c1[0])},{f1(c1[1])} {f1(c2[0])},{f1(c2[1])} {f1(p1[0])},{f1(p1[1])}"
        frac = ln / total
        style = f' style="--hs-leg-start: {start:.3f}; --hs-leg-dur: {frac:.3f}; --hs-leg-ease: {ease}"' if draw else ""
        cls = "map-leg hs-draw" if draw else "map-leg"
        out.append(f'<path class="{cls}" data-role="{b}" pathLength="1" d="{d}"{style}/>')
        start += frac
    return out


# ---------------------------------------------------------------------- symbols
def node_svg(role, x, y, label_at, scale=1.0, sub=True):
    """Cartographic symbol per role: town ◎, mountain pass )(, survey point △, boundary marker ◇."""
    s = scale
    if role == "problem":
        mark = f'<circle class="map-mark" r="{f1(9 * s)}"/><circle class="map-dot" r="{f1(3.6 * s)}"/>'
    elif role == "mechanism":
        mark = (f'<circle class="map-mark map-mark--ghost" r="{f1(9 * s)}"/>'
                f'<path class="map-pass" d="M{f1(-13 * s)},{f1(-10 * s)} Q{f1(-5 * s)},0 {f1(-13 * s)},{f1(10 * s)} '
                f'M{f1(13 * s)},{f1(-10 * s)} Q{f1(5 * s)},0 {f1(13 * s)},{f1(10 * s)}"/>'
                f'<circle class="map-dot" r="{f1(3.6 * s)}"/>')
    elif role == "evidence":
        mark = (f'<path class="map-mark" d="M0,{f1(-12 * s)} L{f1(10.5 * s)},{f1(7 * s)} L{f1(-10.5 * s)},{f1(7 * s)} Z"/>'
                f'<circle class="map-dot" cy="{f1(1.5 * s)}" r="{f1(3.2 * s)}"/>')
    else:
        mark = (f'<path class="map-mark" d="M0,{f1(-10.5 * s)} L{f1(10.5 * s)},0 L0,{f1(10.5 * s)} L{f1(-10.5 * s)},0 Z"/>'
                f'<circle class="map-dot" r="{f1(3.4 * s)}"/>')
    dx, dy, anchor = label_at  # name baseline offset; the sub-label sits one line below it
    texts = [f'<text class="map-name" x="{f1(dx)}" y="{f1(dy)}" text-anchor="{anchor}">{NAMES[role]}</text>']
    if sub:
        texts.append(f'<text class="map-sub" x="{f1(dx)}" y="{f1(dy + 24)}" text-anchor="{anchor}">{SUBS[role]}</text>')
    return (f'<g class="map-node" data-role="{role}" transform="translate({f1(x)} {f1(y)})">'
            f'<circle class="map-halo" r="{f1(26 * s)}"/>{mark}{"".join(texts)}</g>')


def north_star(x, y, r=13):
    """The brand ✦ doubles as the north arrow (the system's only ornament)."""
    k = r / 10
    d = (f"M0,{f1(-10 * k)} C{f1(1 * k)},{f1(-2.5 * k)} {f1(2.5 * k)},{f1(-1 * k)} {f1(10 * k)},0 "
         f"C{f1(2.5 * k)},{f1(1 * k)} {f1(1 * k)},{f1(2.5 * k)} 0,{f1(10 * k)} "
         f"C{f1(-1 * k)},{f1(2.5 * k)} {f1(-2.5 * k)},{f1(1 * k)} {f1(-10 * k)},0 "
         f"C{f1(-2.5 * k)},{f1(-1 * k)} {f1(-1 * k)},{f1(-2.5 * k)} 0,{f1(-10 * k)}Z")
    return (f'<g class="map-compass" transform="translate({f1(x)} {f1(y)})">'
            f'<path class="map-north" d="{d}"/>'
            f'<text class="map-note" x="0" y="{f1(-r - 9)}" text-anchor="middle">北</text></g>')


def frame(w, h, inset=0.5, ticks=100):
    out = [f'<rect class="map-neat" x="{inset}" y="{inset}" width="{w - 2 * inset}" height="{h - 2 * inset}"/>',
           f'<rect class="map-neat map-neat--inner" x="7" y="7" width="{w - 14}" height="{h - 14}"/>']
    for x in range(ticks, w, ticks):
        out.append(f'<path class="map-tick" d="M{x},0.5 V7 M{x},{h - 7} V{h - 0.5}"/>')
    for y in range(ticks, h, ticks):
        out.append(f'<path class="map-tick" d="M0.5,{y} H7 M{w - 7},{y} H{w - 0.5}"/>')
    return out


def wavy(points):
    """A hand-drawn-looking open line through the given points."""
    return smooth_path(points, False)


# ---------------------------------------------------------------------- maps
def map_svg(variant):
    if variant == "wide":
        w, h = 1200, 540
        places = {"problem": (170, 352), "mechanism": (474, 188), "evidence": (790, 338), "boundary": (1022, 200)}
        legs = [("problem", "mechanism", (270, 356), (344, 192)),
                ("mechanism", "evidence", (604, 184), (640, 342)),
                ("evidence", "boundary", (902, 335), (918, 204))]
        labels = {"problem": (0, 48, "middle"), "mechanism": (0, -52, "middle"),
                  "evidence": (0, 48, "middle"), "boundary": (-24, 48, "end")}
        hills = [(372, 92, 1.0, 150, 92, 0.15), (600, 318, 0.92, 128, 104, -0.2), (800, 346, 1.18, 112, 98, 0),
                 (205, 548, 0.55, 170, 72, 0), (960, 78, 0.62, 120, 74, 0.3), (110, 120, 0.42, 90, 70, 0)]
        frontier = [(1092, 0), (1078, 90), (1096, 190), (1074, 300), (1090, 420), (1080, 540)]
        survey = frontier + [(0, 540), (0, 0)]
        unsurveyed_label = (1140, 300)
        ret = "M1022,200 C1086,282 1052,452 836,474 C620,496 330,482 170,352"
        ret_label = (600, 503, "middle")
        compass = (62, 66)
        levels = [0.12 * k for k in range(1, 11)]
    else:  # tall, for narrow screens
        w, h = 600, 800
        places = {"problem": (156, 150), "mechanism": (424, 298), "evidence": (176, 470), "boundary": (420, 612)}
        legs = [("problem", "mechanism", (250, 150), (330, 298)),
                ("mechanism", "evidence", (520, 298), (270, 470)),
                ("evidence", "boundary", (90, 470), (330, 612))]
        labels = {"problem": (0, 48, "middle"), "mechanism": (0, -54, "middle"),
                  "evidence": (0, 48, "middle"), "boundary": (0, 48, "middle")}
        hills = [(520, 176, 1.0, 104, 92, 0.2), (330, 408, 0.9, 112, 92, -0.3), (168, 492, 1.12, 92, 86, 0),
                 (80, 250, 0.5, 70, 90, 0), (470, 560, 0.55, 90, 60, 0)]
        frontier = [(0, 704), (120, 690), (250, 710), (380, 688), (500, 706), (600, 694)]
        survey = [(0, 0), (600, 0)] + frontier[::-1]
        unsurveyed_label = (300, 758)
        ret = "M420,612 C560,560 590,300 540,190 C500,104 300,70 156,150"
        ret_label = (566, 380, "middle")
        compass = (50, 58)
        levels = [0.12 * k for k in range(1, 11)]

    vid = f"map-{variant}"
    survey_d = "M" + " L".join(f"{f1(x)},{f1(y)}" for x, y in survey) + "Z"
    if variant == "wide":
        beyond = "M" + " L".join(f"{f1(x)},{f1(y)}" for x, y in frontier) + f" L{w},{h} L{w},0Z"
    else:
        beyond = "M" + " L".join(f"{f1(x)},{f1(y)}" for x, y in frontier) + f" L{w},{h} L0,{h}Z"
    desc = ("示意地图。路线从“问题”出发，经过山口处的“机制”、山顶测量点上的“证据”，到达虚线边界旁的“边界”；"
            "边界以外的区域标为“未勘察”，没有等高线。一条点状虚线从“边界”折回“问题”，标为“回程”。等高线只是装饰，不代表任何数据。")
    p = [f'<svg class="map-svg map-svg--{variant}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{vid}-title {vid}-desc">',
         f'<title id="{vid}-title">一篇论文的地形（示意图）</title>',
         f'<desc id="{vid}-desc">{desc}</desc>',
         "<defs>",
         f'<clipPath id="{vid}-survey"><path d="{survey_d}"/></clipPath>',
         f'<pattern id="{vid}-hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         f'<line class="map-hatch" x1="0" y1="0" x2="0" y2="9"/></pattern>',
         "</defs>"]
    p += frame(w, h)
    p.append(f'<g clip-path="url(#{vid}-survey)">')
    p += contour_paths(w, h, hills, (0.035, 53, 41), levels)
    p.append("</g>")
    p.append(f'<path class="map-unsurveyed" d="{beyond}" fill="url(#{vid}-hatch)"/>')
    p.append(f'<path class="map-frontier" data-role="boundary" d="{wavy(frontier)}"/>')
    ux, uy = unsurveyed_label
    p.append(f'<text class="map-void" x="{ux}" y="{uy}" text-anchor="middle">未勘察</text>')
    p.append(f'<path class="map-return" data-role="problem" d="{ret}"/>')
    rx, ry, ra = ret_label
    p.append(f'<text class="map-note" x="{rx}" y="{ry}" text-anchor="{ra}">回程</text>')
    p += leg_paths(places, legs, draw=True)
    for role in ROLES:
        x, y = places[role]
        p.append(node_svg(role, x, y, labels[role]))
    p.append(north_star(*compass))
    p.append("</svg>")
    return "".join(p)


def locator_svg():
    w, h = 240, 176
    places = {"problem": (34, 112), "mechanism": (92, 54), "evidence": (150, 112), "boundary": (196, 58)}
    legs = [("problem", "mechanism", (56, 112), (66, 54)),
            ("mechanism", "evidence", (124, 54), (122, 112)),
            ("evidence", "boundary", (178, 112), (172, 58))]
    labels = {"problem": (0, 34, "middle"), "mechanism": (0, -22, "middle"),
              "evidence": (0, 34, "middle"), "boundary": (0, -22, "middle")}
    frontier = [(222, 0), (216, 60), (224, 120), (218, 176)]
    beyond = "M" + " L".join(f"{f1(x)},{f1(y)}" for x, y in frontier) + f" L{w},{h} L{w},0Z"
    p = [f'<svg class="map-svg map-svg--locator" viewBox="0 0 {w} {h}" focusable="false">',
         '<defs><pattern id="map-locator-hatch" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<line class="map-hatch" x1="0" y1="0" x2="0" y2="7"/></pattern></defs>',
         f'<rect class="map-neat" x="0.5" y="0.5" width="{w - 1}" height="{h - 1}"/>',
         f'<path class="map-unsurveyed" d="{beyond}" fill="url(#map-locator-hatch)"/>',
         f'<path class="map-frontier" data-role="boundary" d="{wavy(frontier)}"/>',
         '<path class="map-return" data-role="problem" d="M196,58 C226,96 214,156 150,160 C92,164 52,150 34,112"/>']
    p += leg_paths(places, legs, draw=False)
    for role in ROLES:
        x, y = places[role]
        p.append(node_svg(role, x, y, labels[role], scale=0.72, sub=False))
    p.append("</svg>")
    return "".join(p)


SVGS = {"map-wide": lambda: map_svg("wide"), "map-tall": lambda: map_svg("tall"), "locator": locator_svg}


# ---------------------------------------------------------------------- counting
HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿]")
WORD = re.compile(r"[A-Za-z0-9]+(?:['’.\-][A-Za-z0-9]+)*")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
SKIP_TAGS = {"svg", "pre", "math", "script", "style", "template"}


class LayerCounter(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []  # (tag, layer, skip)
        self.counts = {"base": 0, "read": 0, "deep": 0}
        self.han = {"base": 0, "read": 0, "deep": 0}

    def handle_starttag(self, tag, attrs):
        if tag in VOID:
            return
        a = dict(attrs)
        parent_layer = self.stack[-1][1] if self.stack else "base"
        parent_skip = self.stack[-1][2] if self.stack else False
        layer = a.get("data-layer") or parent_layer
        skip = (parent_skip or tag in SKIP_TAGS or a.get("aria-hidden") == "true"
                or "hs-visually-hidden" in (a.get("class") or "").split())
        self.stack.append((tag, layer, skip))

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        while self.stack:
            t = self.stack.pop()[0]
            if t == tag:
                break

    def handle_data(self, data):
        if self.stack and self.stack[-1][2]:
            return
        layer = self.stack[-1][1] if self.stack else "base"
        han = len(HAN.findall(data))
        self.han[layer] += han
        self.counts[layer] += han + len(WORD.findall(data))


def count_layers(src):
    m = re.search(r"<!--@count:start-->(.*?)<!--@count:end-->", src, re.S)
    if not m:
        raise SystemExit("count markers missing")
    c = LayerCounter()
    c.feed(m.group(1))
    c.close()
    base, read, deep = c.counts["base"], c.counts["read"], c.counts["deep"]
    return {"skim": base, "read": base + read, "deep": base + read + deep, "_only": c.counts, "_han": c.han}


def about(n):
    return f"{int(round(n, -2)):,}"


# ---------------------------------------------------------------------- build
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
    counts = count_layers(src)
    values = {"chars.skim": about(counts["skim"]), "chars.read": about(counts["read"]), "chars.deep": about(counts["deep"])}
    out = re.sub(r"<!--@svg:([\w-]+)-->", lambda m: SVGS[m.group(1)](), src)
    out = out.replace("<!--@count:start-->", "").replace("<!--@count:end-->", "")
    out = re.sub(r"\{\{([\w.]+)\}\}", lambda m: values[m.group(1)], out)
    left = re.findall(r"\{\{[^}]*\}\}|<!--@[^>]*-->", out)
    if left:
        raise SystemExit(f"unresolved placeholders: {left[:5]}")
    banner = "<!-- GENERATED by examples/essay/build.py from index.src.html — edit the source, then rebuild. -->\n"
    page = out.replace("<!doctype html>\n", "<!doctype html>\n" + banner, 1)
    if check:
        return check_fresh(page)
    (HERE / "index.html").write_text(page, encoding="utf-8")
    only = counts["_only"]
    print(f"counted (Han characters + Latin words): unmarked {only['base']}, read-only {only['read']}, deep-only {only['deep']}")
    print(f"layers: skim {counts['skim']}, read {counts['read']}, deep {counts['deep']}  ->  shown as 约 {values['chars.skim']} / {values['chars.read']} / {values['chars.deep']} 字")
    han = counts["_han"]
    print(f"Han characters only: skim {han['base']}, read {han['base'] + han['read']}, deep {sum(han.values())}")
    print(f"wrote index.html ({len(out.encode('utf-8')) / 1024:.1f} KB)")


if __name__ == "__main__":
    sys.exit(build(check="--check" in sys.argv[1:]))
