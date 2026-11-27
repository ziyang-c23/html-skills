"""Every repository fact shown on examples/review/index.html comes from this script.

Run from anywhere (Python >= 3.8, standard library only):
    python3 examples/review/compute.py            # writes examples/review/data.json

What it reads (all read-only):
  - assets/css/tokens.css         token counts by tier and category; colour resolution
                                  (light-dark(), var(), color-mix(in oklab)) for the contrast table
  - assets/css, assets/js, assets/fonts, assets/templates
                                  bytes, lines, gzip size (gzip -9, mtime 0), class families, JS registry
  - examples/*/index.html         class usage per page, data-hs names, layout configurations, page meta
  - **/*.md                       docs inventory, "known gaps" sections, philosophy.md §8 decisions,
                                  color.md §3 contrast table (cross-checked), tokens.md catalogue
  - the layer stack               tokens.css → base → layout → components → patterns → motion → print, as
                                  declared by assets/css/html-style.css, with bytes, rules and classes per layer
Nothing depends on git or on file modification times, so a fresh clone reproduces the same data.
The folder examples/review/ itself is excluded from every inventory (it would measure itself).
"""
import gzip
import hashlib
import json
import math
import re
import platform
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ROOT = REPO / "skills" / "html-style"
EXAMPLES = REPO / "examples"
TESTS = REPO / "tests"
SKIP_DIRS = {".git", "node_modules", "tmp", "__pycache__"}
SKIP_FILES = {".DS_Store"}


def read(rel_path):
    p = ROOT / rel_path
    return (p if p.exists() else REPO / rel_path).read_text(encoding="utf-8")


def gz(data):
    return len(gzip.compress(data, compresslevel=9, mtime=0))


def rel(p):
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.relative_to(REPO).as_posix()


TZ = datetime.now().astimezone().tzinfo


def iso(ts):
    return datetime.fromtimestamp(ts, TZ).isoformat(timespec="seconds")


def area_of(path):
    """Group a repo-relative path into the areas used on the page."""
    parts = path.split("/")
    if len(parts) == 1:
        return "根目录"
    if parts[0] == "assets":
        return "assets/" + parts[1] if len(parts) > 2 else "assets"
    if parts[0] == "examples":
        return "examples/" + parts[1] if len(parts) > 2 else "examples"
    if parts[0] == "tests" and len(parts) > 2:
        return "tests"
    return parts[0]


def top_of(path):
    parts = path.split("/")
    return "根目录" if len(parts) == 1 else parts[0]


# ----------------------------------------------------------------------------- working tree
def walk():
    out = []
    for base in (ROOT, EXAMPLES, TESTS):
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            r = p.relative_to(REPO)
            if any(part in SKIP_DIRS for part in r.parts) or p.name in SKIP_FILES or not p.is_file():
                continue
            if r.as_posix().startswith("examples/review/"):
                continue
            st = p.stat()
            out.append({"path": rel(p), "bytes": st.st_size})
    return out


files = walk()


def tally(items, key):
    out = {}
    for f in items:
        a = key(f["path"])
        o = out.setdefault(a, {"files": 0, "bytes": 0})
        o["files"] += 1
        o["bytes"] += f["bytes"]
    return dict(sorted(out.items()))


inventory = {
    "repo": {"files": len(files), "bytes": sum(f["bytes"] for f in files), "by_top": tally(files, top_of), "by_area": tally(files, area_of)},
}


# ----------------------------------------------------------------------------- tokens
def strip_css_comments(s):
    return re.sub(r"/\*.*?\*/", "", s, flags=re.S)


TOKENS_CSS = read("assets/css/tokens.css")


def token_blocks(css):
    """Split tokens.css into tiers by its own @tier markers; return {tier: [(name, value)]}."""
    marks = [(m.start(), m.group(1)) for m in re.finditer(r"@tier (\w+)", css)]
    print_at = css.find("@media print")
    tiers = {}
    for i, (pos, name) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(css)
        chunk = css[pos:end]
        if name == "theme":
            chunk = css[pos:print_at] if print_at > pos else chunk
        tiers[name] = re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", strip_css_comments(chunk))
    tiers["print"] = re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", strip_css_comments(css[print_at:])) if print_at > 0 else []
    # paper tokens (--text-print, --border-print-note …) are declared for every medium so a stray use on screen
    # resolves; they belong to the print tier wherever they are written
    paper = [(n, v) for tier in list(tiers) for n, v in tiers[tier] if n.endswith(("-print", "-print-note"))]
    for tier in list(tiers):
        tiers[tier] = [(n, v) for n, v in tiers[tier] if not n.endswith(("-print", "-print-note"))]
    tiers["print"] = list(dict(paper + tiers["print"]).items())
    return tiers


TIERS = token_blocks(TOKENS_CSS)
PRIMITIVE = dict(TIERS["primitive"])
SEMANTIC = dict(TIERS["semantic"])
CATEGORY_RULES = [
    ("颜色", r"^--color-"),
    ("字体与排版", r"^--(font|text|weight|leading|tracking|measure)"),
    ("间距与页框", r"^--(space|gutter|lane|container|header|scroll|bp)-?"),
    ("形状、线与层级", r"^--(radius|border|focus|shadow|opacity|z)-"),
    ("动效", r"^--(duration|ease|stagger|travel|parallax|scale)-"),
    ("图形与媒体", r"^--(graphic|icon|ratio|target)-"),
]


def category(name):
    for label, rx in CATEGORY_RULES:
        if re.match(rx, name):
            return label
    return "其他"


cat_counts = {}
for name in SEMANTIC:
    c = category(name)
    cat_counts[c] = cat_counts.get(c, 0) + 1
primitive_families = {}
for name in PRIMITIVE:
    fam = re.match(r"--(\w+)-", name).group(1)
    primitive_families[fam] = primitive_families.get(fam, 0) + 1

# primitives must not leak outside tokens.css (rule 2 in its header)
leaks = []
for p in sorted(ROOT.joinpath("assets").rglob("*")):
    if p.suffix in (".css", ".js", ".html") and p.is_file() and p.name != "tokens.css":
        txt = p.read_text(encoding="utf-8")
        for m in re.finditer(r"var\((--(?:scheme|palette|hue|data-cat|data-cool|shadow-ink|scrim)-[\w-]*)", txt):
            leaks.append({"file": rel(p), "token": m.group(1)})
for p in sorted(EXAMPLES.rglob("index*.html")):
    if "review" in p.parts:
        continue
    text = re.sub(r"<code\b[^>]*>.*?</code>", " ", p.read_text(encoding="utf-8"), flags=re.S)   # names shown as text
    for m in re.finditer(r"var\((--(?:scheme|palette|hue|data-cat|data-cool)-[\w-]*)", text):
        leaks.append({"file": rel(p), "token": m.group(1)})

# tokens.md catalogue vs tokens.css
TOKENS_MD = read("references/design/tokens.md")
md_catalogue = [(m.group(1), int(m.group(2))) for m in re.finditer(r"^### (.+?)（(\d+)）\s*$", TOKENS_MD, re.M)]
undocumented = sorted(n for n in SEMANTIC if n not in TOKENS_MD)
documented_missing = sorted({n for n in re.findall(r"`(--(?:color|text|space|font|weight|leading|tracking|measure|radius|border|focus|shadow|opacity|z|duration|ease|stagger|travel|parallax|scale|graphic|icon|ratio|target|lane|container|header|scroll|bp|gutter)[\w-]*)`", TOKENS_MD)
                             if n not in SEMANTIC and n not in dict(TIERS["print"]) and not n.endswith("-")})


tokens = {
    "primitive": len(PRIMITIVE), "semantic": len(SEMANTIC), "print": len(TIERS["print"]),
    "theme_overrides": len(TIERS.get("theme", [])),
    "semantic_by_category": dict(sorted(cat_counts.items(), key=lambda kv: -kv[1])),
    "primitive_families": dict(sorted(primitive_families.items(), key=lambda kv: -kv[1])),
    "light_dark": sum(1 for v in SEMANTIC.values() if "light-dark(" in v),
    "color_mix": sum(1 for v in SEMANTIC.values() if "color-mix(" in v),
    "durations": sorted(n for n in SEMANTIC if n.startswith("--duration-")),
    "primitive_leaks": leaks,
    "md_catalogue_total": sum(n for _, n in md_catalogue), "md_catalogue_sections": len(md_catalogue),
    "undocumented": undocumented, "documented_missing": documented_missing,
    "tokens_css_bytes": len(TOKENS_CSS.encode()), "tokens_css_lines": TOKENS_CSS.count("\n"),
}


# ----------------------------------------------------------------------------- colour resolution
def hex_rgba(h):
    h = h.lstrip("#")
    if len(h) in (3, 4):
        h = "".join(c * 2 for c in h)
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    return (r, g, b, a)


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def delin(c):
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def cbrt(x):
    return math.copysign(abs(x) ** (1 / 3), x)


def srgb_to_oklab(rgb):
    r, g, b = (lin(c) for c in rgb[:3])
    l = cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m = cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s = cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab_to_srgb(lab):
    L, a, b = lab
    l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (delin(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
            delin(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
            delin(-0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s))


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
    out.append(cur.strip())
    return out


ALL_TOKENS = {**PRIMITIVE, **SEMANTIC}


def resolve(expr, scheme):
    """Evaluate a token expression to (r, g, b, a) floats in sRGB for 'light' or 'dark'."""
    e = expr.strip()
    if e.startswith("var("):
        return resolve(ALL_TOKENS[e[4:-1].strip()], scheme)
    if e.startswith("#"):
        return hex_rgba(e)
    if e == "transparent":
        return (0.0, 0.0, 0.0, 0.0)
    if e.startswith("light-dark("):
        a, b = split_args(e[len("light-dark("):-1])
        return resolve(a if scheme == "light" else b, scheme)
    if e.startswith("color-mix("):
        space, c1, c2 = split_args(e[len("color-mix("):-1])
        assert space.strip() == "in oklab", space

        def part(p):
            m = re.match(r"(.+?)\s+([\d.]+)%$", p)
            return (m.group(1), float(m.group(2)) / 100) if m else (p, None)
        (x1, p1), (x2, p2) = part(c1), part(c2)
        p1 = p1 if p1 is not None else 1 - p2
        k1, k2 = resolve(x1, scheme), resolve(x2, scheme)
        a = k1[3] * p1 + k2[3] * (1 - p1)
        if a == 0:
            return (0.0, 0.0, 0.0, 0.0)
        o1, o2 = srgb_to_oklab(k1), srgb_to_oklab(k2)
        lab = tuple((o1[i] * k1[3] * p1 + o2[i] * k2[3] * (1 - p1)) / a for i in range(3))   # premultiplied
        return (*oklab_to_srgb(lab), a)
    if e.startswith("oklch("):
        m = re.match(r"oklch\(([\d.]+)%\s+([\d.]+)\s+([\d.]+)(?:\s*/\s*([\d.]+))?\)", e)
        L, C, H = float(m.group(1)) / 100, float(m.group(2)), math.radians(float(m.group(3)))
        return (*oklab_to_srgb((L, C * math.cos(H), C * math.sin(H))), float(m.group(4) or 1))
    raise ValueError("cannot resolve " + e)


def q8(rgba):
    return tuple(round(c * 255) for c in rgba[:3])


def over(top, below8):
    """Composite a (possibly translucent) colour over an 8-bit backdrop in sRGB, as browsers paint."""
    a = top[3]
    return tuple(round(top[i] * 255 * a + below8[i] * (1 - a)) for i in range(3))


def lum8(c8):
    r, g, b = (lin(v / 255) for v in c8)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg8, bg8):
    a, b = lum8(fg8), lum8(bg8)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def paint(token, scheme, backdrop8=None):
    c = resolve("var(%s)" % token, scheme)
    if backdrop8 is None:
        backdrop8 = q8(resolve("var(--color-canvas)", scheme))
    return over(c, backdrop8) if c[3] < 1 else q8(c)


def pair_ratio(fg, bg, scheme):
    bg8 = paint(bg, scheme)
    return ratio(paint(fg, scheme, bg8), bg8)


def hex8(c):
    return "#%02x%02x%02x" % c


COLOR_TOKENS = [n for n in SEMANTIC if n.startswith("--color-")]
TEXT_RX = re.compile(r"^--color-(text($|-)|on-|accent$|accent-strong$|rose$|link|info$|success$|warning$|danger$|data-[1-5]$|line-strong$)")
SURF_RX = re.compile(r"^--color-(canvas|surface|accent$|accent-strong$|accent-container|accent-quiet|accent-surface|accent-wash|rose-container|(info|success|warning|danger)-surface|selection|mark|code-highlight)")
explorer = {"text": [n for n in COLOR_TOKENS if TEXT_RX.match(n) and n != "--color-link-underline"],
            "surface": [n for n in COLOR_TOKENS if SURF_RX.match(n) and n != "--color-scrim"]}
resolved = {}
for n in sorted(set(explorer["text"] + explorer["surface"])):
    entry = {}
    for s in ("light", "dark"):
        c = resolve("var(%s)" % n, s)
        entry[s] = hex8(q8(c)) + ("%02x" % round(c[3] * 255) if c[3] < 1 else "")
    resolved[n] = entry

# color.md §3: re-compute every row the table states, report the largest difference
COLOR_MD = read("references/design/color.md")
sec3 = COLOR_MD.split("## 3. 对比度", 1)[1].split("\n## ", 1)[0]
STATUS = ["info", "success", "warning", "danger"]


def tok(name):
    name = re.sub(r"[*`]", "", name)
    name = re.sub(r"（.*?）", "", name).strip()
    return "--color-" + name


def nums(cell):
    return [float(x) for x in re.findall(r"\d+\.\d+", cell)]


check_rows = []
for line in sec3.splitlines():
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) != 5 or not re.search(r"\d\.\d", cells[2]) or cells[0] in ("前景", "---"):
        continue
    fg, bg, lt, dk, verdict = cells
    pairs = []          # (fg, bg, expected_light, expected_dark, label)
    lv, dv = nums(lt), nums(dk)
    if fg.startswith("状态色") and len(lv) == 4:
        for i, s in enumerate(STATUS):
            b = "--color-%s-surface" % s if "-surface" in bg else tok(bg)
            pairs.append(("--color-" + s, b, lv[i], dv[i], "%s / %s" % (s, b[8:])))
    elif "–" in lt and "-surface" in bg:
        f = tok(fg)
        pairs.append(("range", [(f, "--color-%s-surface" % s) for s in STATUS], lv, dv, fg + " / 各状态 surface"))
    elif fg.startswith("状态线"):
        pairs.append(("range", [("--color-%s-line" % s, "--color-canvas") for s in STATUS], lv, dv, "状态线 / canvas"))
    elif "合成在" in bg:
        pairs.append((tok(fg), "--color-" + re.match(r"([\w-]+)", bg).group(1), lv[0], dv[0], fg + " / " + bg))
    else:
        f, b = tok(fg), tok(bg)
        if f in SEMANTIC and b in SEMANTIC and len(lv) == 1 and len(dv) == 1:
            pairs.append((f, b, lv[0], dv[0], re.sub(r"[*`]", "", fg) + " / " + re.sub(r"[*`]", "", bg)))
    for p in pairs:
        if p[0] == "range":
            got_l = [pair_ratio(a, b, "light") for a, b in p[1]]
            got_d = [pair_ratio(a, b, "dark") for a, b in p[1]]
            diff = max(abs(min(got_l) - p[2][0]), abs(max(got_l) - p[2][1]), abs(min(got_d) - p[3][0]), abs(max(got_d) - p[3][1]))
            check_rows.append({"label": p[4], "doc": [p[2], p[3]], "got": [[round(min(got_l), 2), round(max(got_l), 2)], [round(min(got_d), 2), round(max(got_d), 2)]], "diff": round(diff, 3)})
        else:
            gl, gd = pair_ratio(p[0], p[1], "light"), pair_ratio(p[0], p[1], "dark")
            check_rows.append({"label": p[4], "fg": p[0], "bg": p[1], "doc": [p[2], p[3]], "got": [round(gl, 2), round(gd, 2)], "diff": round(max(abs(gl - p[2]), abs(gd - p[3])), 3)})

# the static fallback table on the page: the single-pair rows of color.md §3 plus their verdicts
contrast_table = []
for r in check_rows:
    if "fg" not in r:
        continue
    gl, gd = r["got"]
    contrast_table.append({"fg": r["fg"], "bg": r["bg"], "light": gl, "dark": gd,
                           "aa_body": [gl >= 4.5, gd >= 4.5], "aa_large": [gl >= 3, gd >= 3]})
contrast = {
    "rows_checked": len(check_rows), "max_diff": max(r["diff"] for r in check_rows),
    "within_001": sum(1 for r in check_rows if r["diff"] <= 0.011),
    "check": check_rows, "table": contrast_table, "explorer": explorer, "resolved": resolved,
    "method": "WCAG 2.x relative luminance; color-mix() in OKLab (premultiplied), quantised to 8-bit sRGB; translucent layers composited in sRGB over --color-canvas",
}

# heatmap label contrast per sequential level (which label class reads best on each level)
seq_levels = []
for i in range(1, 8):
    row = {"level": i}
    for cls, t in (("light", "--color-text-strong"), ("dark", "--color-text-inverse")):
        row[cls] = [round(ratio(paint(t, s, paint("--color-seq-%d" % i, s)), paint("--color-seq-%d" % i, s)), 2) for s in ("light", "dark")]
    row["best"] = "light" if min(row["light"]) >= min(row["dark"]) else "dark"
    row["best_min"] = max(min(row["light"]), min(row["dark"]))
    seq_levels.append(row)
contrast["seq_labels"] = seq_levels


# ----------------------------------------------------------------------------- CSS, JS, fonts
FAMILY_FILES = [
    ("navigation", "导航", "assets/css/components/navigation.css"),
    ("editorial", "编辑", "assets/css/components/editorial.css"),
    ("research", "研究", "assets/css/components/research.css"),
    ("technical", "技术", "assets/css/components/technical.css"),
    ("data", "数据", "assets/css/components/data.css"),
    ("media", "媒体", "assets/css/components/media.css"),
    ("feedback", "反馈", "assets/css/components/feedback.css"),
    ("spatial", "空间", "assets/css/components/spatial.css"),
    ("layout", "布局", "assets/css/layout/layout.css"),
    ("patterns", "模式", "assets/css/patterns/patterns.css"),
    ("motion", "动效", "assets/css/motion/motion.css"),
]
CLASS_RX = re.compile(r"\.((?:hs|ch|hm|dg|gx)-[A-Za-z0-9_-]+)")
family_of = {}
family_classes = {}
for key, label, path in FAMILY_FILES:
    found = set(CLASS_RX.findall(strip_css_comments(read(path))))
    family_classes[key] = sorted(c for c in found if c not in family_of)
    for c in found:
        family_of.setdefault(c, key)

css_files = []
for p in [ROOT / "assets/css/tokens.css"] + [x for x in sorted(ROOT.joinpath("assets/css").rglob("*.css")) if x.name != "tokens.css"]:
    data = p.read_bytes()
    css_files.append({"path": rel(p), "bytes": len(data), "lines": data.count(b"\n"), "gzip": gz(data)})
js_files, registry = [], {}
for p in sorted(ROOT.joinpath("assets/js").glob("*.js")):
    data = p.read_bytes()
    txt = data.decode()
    names = re.findall(r"register\('([\w-]+)'", txt)
    for n in names:
        registry[n] = p.name
    apis = sorted(set(re.findall(r"HS\.(\w+)\s*=\s*function", txt)))
    js_files.append({"path": rel(p), "bytes": len(data), "lines": data.count(b"\n"), "gzip": gz(data), "registers": names, "apis": apis})

fonts = []
for p in sorted(ROOT.joinpath("assets/fonts").glob("*.woff2")):
    fonts.append({"file": p.name, "bytes": p.stat().st_size})
licenses = []
for p in sorted(ROOT.joinpath("assets/fonts").glob("LICENSE-*.txt")):
    txt = p.read_text(encoding="utf-8")
    first = re.match(r"(Copyright .*?\))", txt.strip()).group(1)
    lic = "SIL Open Font License 1.1" if "SIL Open Font License, Version 1.1" in txt else "未识别"
    licenses.append({"file": p.name, "copyright": first, "license": lic})
font_faces = re.findall(r'font-family:\s*"([^"]+)";\s*src:\s*url\("[^"]*/([\w.-]+)"\)', read("assets/css/base/fonts.css"))

templates = [{"path": rel(p), "bytes": p.stat().st_size} for p in sorted(ROOT.joinpath("assets/templates").glob("*"))]
breakpoints = sorted({int(w) + (1 if frac else 0) for w, frac in re.findall(r"\((?:min|max)-width:\s*(\d+)(\.98)?px\)", "".join(read(f["path"]) for f in css_files))})

css_total = {"files": len(css_files), "bytes": sum(f["bytes"] for f in css_files), "gzip": sum(f["gzip"] for f in css_files),
             "gzip_concat": gz(b"".join((ROOT / f["path"]).read_bytes() for f in css_files)), "lines": sum(f["lines"] for f in css_files)}
core = next(f for f in js_files if f["path"].endswith("html-style.js"))
js_total = {"files": len(js_files), "bytes": sum(f["bytes"] for f in js_files), "gzip": sum(f["gzip"] for f in js_files),
            "lines": sum(f["lines"] for f in js_files), "core_bytes": core["bytes"], "core_gzip": core["gzip"], "modules": len(js_files) - 1}


# ----------------------------------------------------------------------------- example pages
LAYOUT_MARKERS = [
    ("L1", "随笔", ["hs-annotated"]), ("L2", "长文外壳", ["hs-shell--longform"]), ("L3", "滚动舞台", ["hs-scrolly"]),
    ("L4", "操作步骤", ["hs-steps"]), ("L5", "文档外壳", ["hs-shell--docs"]), ("L6", "工作台", ["hs-workbench"]),
    ("L7", "结论先行", ["hs-briefing"]), ("L8", "规格表", ["hs-spec"]), ("L9", "展览", ["hs-exhibit"]), ("L10", "编年", ["hs-chronicle"]),
]


def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", s)).strip()


pages = {}
for p in sorted(EXAMPLES.glob("*/index.html")):
    slug = p.parent.name
    if slug == "review":
        continue
    html_ = p.read_text(encoding="utf-8")
    classes = set()
    for m in re.finditer(r'\sclass="([^"]*)"', html_):
        classes.update(m.group(1).split())
    used = sorted(c for c in classes if c in family_of)
    by_family = {k: sorted(c for c in used if family_of[c] == k) for k, _, _ in FAMILY_FILES}
    hs_names = set()
    for m in re.finditer(r'\sdata-hs="([^"]*)"', html_):
        hs_names.update(m.group(1).split())
    scripts = re.findall(r'<script src="[^"]*/assets/js/([\w.-]+)"', html_)
    nav = re.search(r'<a\b[^>]*aria-current="page"[^>]*>([^<]+)</a>', html_)
    kicker = re.search(r'class="hs-kicker"[^>]*>(.*?)</p>', html_, re.S)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html_, re.S)
    title = re.search(r"<title>(.*?)</title>", html_, re.S)
    desc = re.search(r'<meta name="description" content="([^"]*)"', html_)
    pages[slug] = {
        "slug": slug, "path": rel(p), "bytes": len(html_.encode()),
        "title": strip_tags(title.group(1)).replace(" · html-style", "") if title else slug,
        "h1": strip_tags(h1.group(1)) if h1 else "",
        "kicker": [strip_tags(k) for k in re.findall(r"<(?:span|a)[^>]*>(.*?)</(?:span|a)>", kicker.group(1))] if kicker else [],
        "nav": nav.group(1) if nav else "",
        "description": desc.group(1) if desc else "",
        "classes_used": len(used), "by_family": {k: len(v) for k, v in by_family.items()},
        "hs_names": sorted(hs_names), "js_modules": sorted({registry[n] for n in hs_names if n in registry}),
        "scripts": scripts,
        "layouts": [code for code, _, marks in LAYOUT_MARKERS if any(m in classes for m in marks)],
        "lit_plates": len(re.findall(r'class="[^"]*\bhs-plate--lit\b', html_)),
        "files_in_folder": sum(1 for f in files if f["path"].startswith("examples/%s/" % slug)),
        "folder_bytes": sum(f["bytes"] for f in files if f["path"].startswith("examples/%s/" % slug)),
    }

nav_order = ["flagship", "essay", "paper-notes", "tutorial", "motion-lab", "interaction-lab"]
page_order = [s for s in nav_order if s in pages] + sorted(s for s in pages if s not in nav_order)
LAYOUT_MD = read("references/design/layout.md")
bp_doc = re.search(r"只用五个宽度：\*\*(.+?)\*\*", LAYOUT_MD)
breakpoints_doc = [int(x) for x in re.findall(r"\d+", bp_doc.group(1))] if bp_doc else []
ENG = (REPO / "docs" / "research" / "engineering-research.md").read_text(encoding="utf-8")   # repository docs
b4 = re.search(r"^\| B4 \| (.+?) \| (.+?) \| (.+?) \| (.+?) \|$", ENG, re.M)
baseline = {"feature": b4.group(1), "support": b4.group(2), "verdict": b4.group(4), "source": "docs/research/engineering-research.md B4"} if b4 else None

defined_total = sum(len(v) for v in family_classes.values())
union = set()
for slug in pages:
    html_ = (REPO / pages[slug]["path"]).read_text(encoding="utf-8")
    for m in re.finditer(r'\sclass="([^"]*)"', html_):
        union.update(c for c in m.group(1).split() if c in family_of)
unused = {k: [c for c in v if c not in union] for k, v in family_classes.items()}
families = [{"key": k, "label": label, "file": path, "defined": len(family_classes[k]),
             "used_anywhere": len([c for c in family_classes[k] if c in union])} for k, label, path in FAMILY_FILES]


def page_classes(path):
    out = set()
    for m in re.finditer(r'\sclass="([^"]*)"', (REPO / path).read_text(encoding="utf-8")):
        out.update(c for c in m.group(1).split() if c in family_of)
    return out


class_sets = {s: page_classes(p["path"]) for s, p in pages.items()}
core = set.intersection(*class_sets.values()) if class_sets else set()
jaccard = {}
order = [s for s in page_order]
for i, a in enumerate(order):
    for b in order[i + 1:]:
        A, B = class_sets[a], class_sets[b]
        jaccard[a + "|" + b] = round(len(A & B) / len(A | B), 3)
KEY_PARTS = ["hs-kicker", "hs-title", "hs-dek", "hs-meta", "hs-doc-head", "hs-cover", "hs-toc", "hs-pager", "hs-summary"]
presence = {c: [s for s in order if c in class_sets[s]] for c in KEY_PARTS}
shared = {
    "presence": presence,
    "core": sorted(core), "core_by_family": {k: sum(1 for c in core if family_of[c] == k) for k, _, _ in FAMILY_FILES},
    "jaccard": jaccard, "jaccard_mean": round(sum(jaccard.values()) / len(jaccard), 3) if jaccard else None,
    "jaccard_min": min(jaccard.items(), key=lambda kv: kv[1]) if jaccard else None,
    "jaccard_max": max(jaccard.items(), key=lambda kv: kv[1]) if jaccard else None,
    "only_one_page": sum(1 for c in union if sum(c in s for s in class_sets.values()) == 1),
}


# ----------------------------------------------------------------------------- doc drift, checks in repo
def css_rules(css):
    return [(sel.strip(), body) for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", strip_css_comments(css))]


ALL_RULES = []
for f in css_files:
    if f["path"].endswith("/tokens.css"):
        continue
    ALL_RULES += [(f["path"], sel, body) for sel, body in css_rules(read(f["path"]))]
faint_rules = [{"file": p, "selector": re.sub(r"\s+", " ", sel)[:90]} for p, sel, body in ALL_RULES if "--color-text-faint" in body]
gap1 = COLOR_MD.split("## 10. 已知缺口", 1)[1].split("\n2. ", 1)[0] if "## 10. 已知缺口" in COLOR_MD else ""
listed_src = gap1.split("在用它：", 1)[1] if "在用它：" in gap1 else ""
listed = [s for s in re.findall(r"`([^`]+)`", listed_src) if not s.startswith("--")]


def colour_of(selector):
    """The colour token a selector's own rule sets (first rule whose selector list contains it)."""
    for p, sel, body in ALL_RULES:
        if any(x.strip() == selector or x.strip().endswith(" " + selector) for x in sel.split(",")):
            m = re.search(r"(?<![-\w])color:\s*var\((--color-[\w-]+)\)", body)
            if m:
                return m.group(1)
    return None


drift = {
    "faint_listed_in_color_md": [{"selector": s, "now": colour_of(s)} for s in listed],
    "faint_rules": faint_rules,
    "tokens_md_missing": undocumented,
    "notice_missing": None,  # filled below
}
repo_checks = {
    "scripts": sorted(rel(p) for p in ROOT.joinpath("scripts").rglob("*") if p.is_file()) if ROOT.joinpath("scripts").exists() else [],
    "tests": sorted(rel(p) for p in TESTS.iterdir() if p.is_file() and p.suffix in (".py", ".mjs", ".cjs", ".js")) if TESTS.exists() else [],
    "tokens_header_claims_check": "scripts/check.py" in TOKENS_CSS,
}


# ----------------------------------------------------------------------------- docs, gaps, decisions
docs = []
for base in (ROOT, TESTS):
    if not base.is_dir():
        continue
    for p in sorted(base.rglob("*.md")):
        r = p.relative_to(REPO)
        if any(part in SKIP_DIRS for part in r.parts):
            continue
        txt = p.read_text(encoding="utf-8")
        docs.append({"path": r.as_posix(), "bytes": len(txt.encode()), "lines": txt.count("\n"),
                     "han": len(re.findall(r"[一-鿿]", txt)), "headings": len(re.findall(r"^#{1,4} ", txt, re.M))})


def gap_items(txt):
    """List items under headings named 已知缺口 / 实现现状与注意事项 (until the next heading of that level or higher)."""
    out = []
    lines = txt.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^(#{2,4}) (.*)$", lines[i])
        if m and re.search(r"已知缺口|实现现状与注意事项", m.group(2)):
            level, head, items = len(m.group(1)), m.group(2), []
            i += 1
            while i < len(lines):
                n = re.match(r"^(#{1,6}) ", lines[i])
                if n and len(n.group(1)) <= level:
                    break
                if re.match(r"^(\d+\.|-) \S", lines[i]):
                    items.append(re.sub(r"^(\d+\.|-) ", "", lines[i]).strip())
                i += 1
            out.append({"heading": head, "items": items})
            continue
        i += 1
    return out


gaps = []
for d in docs:
    secs = gap_items((REPO / d["path"]).read_text(encoding="utf-8"))
    n = sum(len(s["items"]) for s in secs)
    if n:
        gaps.append({"path": d["path"], "sections": [s["heading"] for s in secs], "items": n})
gap_total = sum(g["items"] for g in gaps)

PHIL = read("references/design/philosophy.md")
decisions = []
for m in re.finditer(r"^\| (D\d+) \| (.+?) \| (.+?) \|$", PHIL, re.M):
    decisions.append({"id": m.group(1), "decision": m.group(2).strip(), "rationale": m.group(3).strip()})

# Source phrases the page references; build.py marks a case if its phrase disappears from the doc.
CASE_SOURCES = {
    "lightbox": ("references/components/media.md", 'data-hs="lightbox"'),
    "faint": ("references/design/color.md", "`--color-text-faint` 仅用于装饰"),
    "check": ("references/design/color.md", "scripts/contrast.py --verify references/design/color.md"),
    "container": ("references/design/layout.md", "绝大多数组件响应视口媒体查询"),
    "stacked": ("references/components/data.md", "误差条不画在堆叠柱上"),
}
case_sources = {k: {"path": path, "phrase": phrase, "present": phrase in read(path)} for k, (path, phrase) in CASE_SOURCES.items()}

notice = read("NOTICE.md")
notice_refs = sorted(set(re.findall(r"assets/[\w./-]+", notice)))
notice_missing = [r for r in notice_refs if not (ROOT / r).exists()]
drift["notice_missing"] = notice_missing


# ----------------------------------------------------------------------------- layer stack
# How a page is assembled, read from the one CSS entry point: the @layer order it declares and the
# files it imports into each layer, plus the page's own @layer page and the optional JS modules.
ENTRY = strip_css_comments(read("assets/css/html-style.css"))
order = re.search(r"@layer\s+([^;{]+);", ENTRY).group(1).replace(" ", "").split(",")
imports = re.findall(r'@import\s+url\("([^"]+)"\)', ENTRY)
by_layer = {name: [] for name in order}
for ref in imports:
    path = (ROOT / "assets/css" / ref).resolve()
    text = path.read_text(encoding="utf-8")
    m = re.search(r"@layer\s+([\w-]+)\s*\{", text)
    name = m.group(1) if m else "(unlayered)"
    body = strip_css_comments(text)
    by_layer.setdefault(name, []).append({
        "path": rel(path), "bytes": len(text.encode()), "gzip": gz(text.encode()),
        "rules": body.count("{") - body.count("@layer") - len(re.findall(r"@(?:media|supports|container|starting-style)\b", body)),
        "classes": len(set(re.findall(r"\.(hs-[\w-]+)", body))),
        "custom_props": len(set(re.findall(r"(--[\w-]+)\s*:", body))),
    })
LAYER_NOTES = {
    "tokens": "唯一的数值来源：颜色、字体、尺寸、间距、圆角、阴影、层级、时长与缓动",
    "reset": "去掉浏览器默认样式，保留 hidden=\"until-found\"",
    "base": "本地字体、正文排印、标题、链接、代码与公式的默认外观",
    "layout": "文章通道网格、外壳、布局原语与 L1–L10 构图",
    "components": "八个组件族：导航、编辑、研究、技术、数据、媒体、反馈、空间",
    "patterns": "组件的组合：论证主线、主张卡、先预测后揭示、可探索模型等",
    "motion": "动效工具类与按动效状态门控的过渡",
    "page": "页面自己的 <style>@layer page { … }，只能用语义 token",
    "utilities": "少量显式工具类，在页面层之后",
    "print": "打印：浅色纸面、展开折叠内容、隐藏界面与浮层",
}
layers = []
for name in order:
    fs_ = by_layer.get(name, [])
    layers.append({"name": name, "note": LAYER_NOTES.get(name, ""), "files": fs_,
                   "bytes": sum(f["bytes"] for f in fs_), "gzip": sum(f["gzip"] for f in fs_),
                   "rules": sum(f["rules"] for f in fs_), "classes": sum(f["classes"] for f in fs_)})
page_layer_blocks = {s: len(re.findall(r"<style>\s*@layer page", (REPO / p["path"]).read_text(encoding="utf-8"))) for s, p in pages.items()}
stack = {"order": order, "layers": layers, "imports": len(imports), "page_layer_blocks": page_layer_blocks,
         "js": [{"path": f["path"], "bytes": f["bytes"], "gzip": f["gzip"], "registers": f["registers"]} for f in js_files]}


# ----------------------------------------------------------------------------- write
now = datetime.now(TZ).isoformat(timespec="seconds")
out = {
    "computed_at": now, "python": platform.python_version(),
    "inventory": inventory, "tokens": tokens, "contrast": contrast,
    "css": {"files": css_files, "total": css_total, "breakpoints": breakpoints, "breakpoints_doc": breakpoints_doc},
    "js": {"files": js_files, "total": js_total, "registry": registry},
    "fonts": {"files": fonts, "bytes": sum(f["bytes"] for f in fonts), "licenses": licenses, "faces": font_faces},
    "templates": templates,
    "families": families, "family_unused": unused, "family_classes": family_classes, "classes_defined": defined_total, "classes_used_anywhere": len(union),
    "pages": pages, "page_order": page_order, "baseline": baseline, "layout_markers": [{"code": c, "name": n, "classes": m} for c, n, m in LAYOUT_MARKERS],
    "docs": {"files": docs, "count": len(docs), "bytes": sum(d["bytes"] for d in docs), "han": sum(d["han"] for d in docs)},
    "gaps": {"files": gaps, "total": gap_total}, "decisions": decisions, "case_sources": case_sources,
    "notice": {"refs": notice_refs, "missing": notice_missing},
    "shared": shared, "drift": drift, "repo_checks": repo_checks,
    "stack": stack,
}
(HERE / "data.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("wrote data.json: %d files, %d semantic tokens, %d pages, %d contrast rows checked (max diff %.3f), %d gap items"
      % (len(files), len(SEMANTIC), len(pages), len(check_rows), contrast["max_diff"], gap_total))
