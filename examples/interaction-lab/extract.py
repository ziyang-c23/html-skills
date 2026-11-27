"""Generate the data regions of examples/interaction-lab/index.html from the repository itself.

    python3 examples/interaction-lab/extract.py              # rewrite the generated regions
    python3 examples/interaction-lab/extract.py --check      # exit 1 if index.html is out of date
    python3 examples/interaction-lab/extract.py --print      # print every fact, change nothing
    python3 examples/interaction-lab/extract.py --verify-js  # needs node: run the real GEN.lorenz and compare

Every number the page states is read from a file in this repository; none is typed in by hand.
  tokens    skills/html-style/assets/css/tokens.css (semantic tier) → the sortable token table and token values
  css       assets/css/**: control sizes (min-height, inline-size …) resolved to px at 1rem = 16px
  js        assets/js/*.js: delays, step sizes and thresholds read from the source with patterns
  finder    assets/js/*.js, one item per "/* ---- Title" section; tags are regex hits inside it
  graph     assets/js/*.js, `HS.x =` definitions and `HS.x` uses across files → graph JSON
  modules   assets/js/*.js, line counts and HS.register('name') calls → pagination demo
  lorenz    GEN.lorenz of hs-spatial.js, re-run here with the constants parsed from that source
  research  docs/research/interaction-research.md (repository root): rows of the §4.1 state table, the F8 delay rule
  lab.js    the demo timings declared at the top of lab.js
  page      counts of things on this page (cards, sections, slides …) read from index.html itself
Generated regions are delimited by HTML comments "x:NAME" … "/x:NAME". When a pattern stops
matching its source the script exits and names the file: update the pattern, never the number.
Only the Python standard library is used.
"""
import html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ROOT = REPO / "skills" / "html-style"
TOKENS = ROOT / "assets" / "css" / "tokens.css"
CSS_DIR = ROOT / "assets" / "css"
JS_DIR = ROOT / "assets" / "js"
RESEARCH = REPO / "docs" / "research" / "interaction-research.md"
LABJS = HERE / "lab.js"
PAGE = HERE / "index.html"
REM_PX = 16     # CSS px per rem at the browser default; used for every rem → px conversion
PER_PAGE = 3    # scripts per page in the pagination demo


def esc(s):
    return html.escape(str(s), quote=True)


def fmt_num(v):
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v))}"
    return f"{v:.2f}".rstrip("0").rstrip(".")


ZH_DIGITS = "零一二三四五六七八九"


def zh_num(n):
    """Chinese numeral for 0–99 (counts written in prose)."""
    n = int(n)
    if n < 10:
        return ZH_DIGITS[n]
    if n < 20:
        return "十" + (ZH_DIGITS[n % 10] if n % 10 else "")
    if n < 100:
        return ZH_DIGITS[n // 10] + "十" + (ZH_DIGITS[n % 10] if n % 10 else "")
    return str(n)


def fail(msg):
    raise SystemExit("extract.py: " + msg)


# --------------------------------------------------------------------------- tokens
CATEGORY = {
    "color": "颜色", "font": "字体", "text": "字号", "weight": "字重", "leading": "行高", "tracking": "字距",
    "measure": "行宽", "space": "间距", "gutter": "间距", "lane": "布局", "container": "布局", "header": "布局",
    "scroll": "布局", "bp": "断点", "radius": "圆角", "border": "描边", "focus": "焦点", "shadow": "阴影",
    "opacity": "透明度", "z": "层级", "graphic": "图形", "icon": "图标", "ratio": "比例", "target": "目标尺寸",
    "duration": "时长", "ease": "缓动", "stagger": "错峰", "travel": "位移", "parallax": "位移", "scale": "缩放",
}


def read_tokens():
    lines = TOKENS.read_text(encoding="utf-8").split("\n")
    prim, sem = {}, []
    tier = None
    for i, line in enumerate(lines, 1):
        if "@tier primitive" in line:
            tier = "primitive"
        elif "@tier semantic" in line:
            tier = "semantic"
        elif "@tier theme" in line:
            tier = None
        for m in re.finditer(r"(--[a-z0-9-]+):\s*([^;]+);", line):
            name, value = m.group(1), m.group(2).strip()
            if tier == "primitive":
                prim[name] = value
            elif tier == "semantic":
                sem.append({"line": i, "name": name, "value": value})
    return prim, sem


_TOK = {}


def tok(name):
    """Value of a token, following var() aliases (primitive and semantic tiers)."""
    if not _TOK:
        prim, sem = read_tokens()
        _TOK.update(prim)
        _TOK.update({t["name"]: t["value"] for t in sem})
    if name not in _TOK:
        fail(f"assets/css/tokens.css: {name} not found")
    v = _TOK[name]
    m = re.fullmatch(r"var\((--[a-z0-9-]+)\)", v)
    return tok(m.group(1)) if m else v


def px(v):
    """CSS length → px (rem at REM_PX, var() resolved through tokens.css, calc(a + b))."""
    v = " ".join(v.split())
    m = re.fullmatch(r"var\((--[a-z0-9-]+)\)", v)
    if m:
        return px(tok(m.group(1)))
    m = re.fullmatch(r"calc\((.+)\)", v)
    if m and " + " in m.group(1):
        return sum(px(t) for t in m.group(1).split(" + "))
    m = re.fullmatch(r"(-?[\d.]+)rem", v)
    if m:
        return float(m.group(1)) * REM_PX
    m = re.fullmatch(r"(-?[\d.]+)px", v)
    if m:
        return float(m.group(1))
    if v == "0":
        return 0.0
    fail(f"cannot convert {v!r} to px")


def resolve_color(value, prim, semd, depth=0):
    """Return (light, dark) hex strings when the value is a plain light-dark() of primitives or an alias."""
    if depth > 6:
        return None
    m = re.fullmatch(r"light-dark\(var\((--[a-z0-9-]+)\),\s*var\((--[a-z0-9-]+)\)\)", value)
    if m:
        a, b = prim.get(m.group(1)), prim.get(m.group(2))
        if a and b and a.startswith("#") and b.startswith("#"):
            return a, b
        return None
    m = re.fullmatch(r"var\((--[a-z0-9-]+)\)", value)
    if m and m.group(1) in semd:
        return resolve_color(semd[m.group(1)], prim, semd, depth + 1)
    return None


def numeric(value, semd, depth=0):
    """(display, sort value) for scalar tokens; None when not a scalar."""
    v = value.strip()
    m = re.fullmatch(r"var\((--[a-z0-9-]+)\)", v)
    if m and m.group(1) in semd and depth < 6:
        return numeric(semd[m.group(1)], semd, depth + 1)
    m = re.fullmatch(r"calc\(var\((--[a-z0-9-]+)\)\s*\+\s*var\((--[a-z0-9-]+)\)\)", v)
    if m and depth < 6:
        a, b = numeric(semd.get(m.group(1), ""), semd, depth + 1), numeric(semd.get(m.group(2), ""), semd, depth + 1)
        if a and b and a[0].endswith(" px") and b[0].endswith(" px"):
            s = a[1] + b[1]
            return f"{fmt_num(s)} px", s
        return None
    m = re.fullmatch(r"clamp\(\s*([\d.]+)rem\s*,.*,\s*([\d.]+)rem\s*\)", v)
    if m:
        lo, hi = float(m.group(1)) * REM_PX, float(m.group(2)) * REM_PX
        return f"{fmt_num(lo)}–{fmt_num(hi)} px", lo
    m = re.fullmatch(r"(-?[\d.]+)rem", v)
    if m:
        p = float(m.group(1)) * REM_PX
        return f"{fmt_num(p)} px", p
    m = re.fullmatch(r"(-?[\d.]+)px", v)
    if m:
        return f"{fmt_num(float(m.group(1)))} px", float(m.group(1))
    m = re.fullmatch(r"(-?[\d.]+)ms", v)
    if m:
        return f"{fmt_num(float(m.group(1)))} ms", float(m.group(1))
    m = re.fullmatch(r"(-?[\d.]+)em", v)
    if m:
        return f"{fmt_num(float(m.group(1)))} em", float(m.group(1))
    m = re.fullmatch(r"([\d.]+)\s*/\s*([\d.]+)", v)
    if m:
        r = float(m.group(1)) / float(m.group(2))
        return f"{r:.3f}", r
    if v == "0":
        return "0 px", 0.0
    m = re.fullmatch(r"-?[\d.]+", v)
    if m:
        return fmt_num(float(v)), float(v)
    return None


def token_rows():
    prim, sem = read_tokens()
    semd = {t["name"]: t["value"] for t in sem}
    rows = []
    for t in sem:
        name, value = t["name"], t["value"]
        prefix = re.match(r"--([a-z]+)", name).group(1)
        cat = CATEGORY.get(prefix, prefix)
        shown = value if len(value) <= 56 else value[:54] + "…"
        if prefix == "color":
            pair = resolve_color(value, prim, semd)
            sw = (f'<span class="lab-swatch" data-theme="light" style="background: var({name})"></span>'
                  f'<span class="lab-swatch" data-theme="dark" style="background: var({name})"></span>')
            if pair:
                val = f'<span class="lab-val">{sw}<span>{esc(pair[0])} / {esc(pair[1])}</span></span>'
            else:
                val = f'<span class="lab-val">{sw}<code>{esc(shown)}</code></span>'
            num = ("—", None)
        else:
            val = f"<code>{esc(shown)}</code>"
            n = numeric(value, semd)
            num = n if n else ("—", None)
        dv = f' data-value="{num[1]:.4f}"' if num[1] is not None else ""
        rows.append(f'<tr><th scope="row"><code>{esc(name)}</code></th><td>{esc(cat)}</td><td>{val}</td>'
                    f'<td class="hs-num"{dv}>{esc(num[0])}</td><td class="hs-num">{t["line"]}</td></tr>')
    return rows, sem


# --------------------------------------------------------------------------- css
def split_top(s, sep=","):
    """Split on sep outside parentheses / brackets; collapse whitespace."""
    out, depth, cur = [], 0, []
    for c in s:
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if c == sep and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(c)
    out.append("".join(cur))
    return [" ".join(x.split()) for x in out if x.strip()]


_CSS = {}


def css_rules(rel):
    """Innermost rule blocks of a stylesheet: selectors, declarations, enclosing at-rules, line."""
    if rel not in _CSS:
        raw = (CSS_DIR / rel).read_text(encoding="utf-8")
        text = re.sub(r"/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m.group(0)), raw, flags=re.S)
        rules, stack, start = [], [], 0
        for i, c in enumerate(text):
            if c == "{":
                stack.append((text[start:i].split(";")[-1].strip(), i))
                start = i + 1
            elif c == "}":
                if not stack:
                    fail(f"assets/css/{rel}: unbalanced braces near line {text.count(chr(10), 0, i) + 1}")
                prelude, opened = stack.pop()
                body = text[opened + 1:i]
                if "{" not in body:
                    decls = {}
                    for d in split_top(body, ";"):
                        if ":" in d:
                            k, val = d.split(":", 1)
                            decls[k.strip()] = " ".join(val.split())
                    rules.append({"ctx": [p for p, _ in stack], "sels": split_top(prelude), "decls": decls,
                                  "line": text.count("\n", 0, opened) + 1})
                start = i + 1
        _CSS[rel] = rules
    return _CSS[rel]


def css(rel, sel, prop, media=None):
    """(value, line, media preludes) of the last rule for exactly `sel` that sets `prop`.
    media=None: only rules outside @media; otherwise rules inside an @media containing that text."""
    hit = None
    for r in css_rules(rel):
        medias = [c for c in r["ctx"] if c.startswith("@media")]
        if media is None and medias:
            continue
        if media is not None and not any(media in c for c in medias):
            continue
        if sel in r["sels"] and prop in r["decls"]:
            hit = (r["decls"][prop], r["line"], medias)
    if hit is None:
        fail(f"assets/css/{rel}: no `{prop}` for `{sel}`" + (f" inside @media {media}" if media else ""))
    return hit


def css_any(rel, sel, props):
    """True when some rule for exactly `sel` (outside @media) sets one of `props`."""
    return any(sel in r["sels"] and any(p in r["decls"] for p in props)
               for r in css_rules(rel) if not any(c.startswith("@media") for c in r["ctx"]))


def note(v):
    """How the source wrote a length: token name as code, rem as written, nothing for px."""
    m = re.fullmatch(r"var\((--[a-z0-9-]+)\)", v)
    if m:
        return f"<code>{esc(m.group(1))}</code>"
    return esc(v) if v.endswith("rem") else ""


def paren(*notes):
    notes = [n for n in notes if n]
    if not notes:
        return ""
    if len(set(notes)) == 1:
        return f"（{notes[0]}）"
    return "（" + " × ".join(notes) + "）"


# --------------------------------------------------------------------------- js / lab.js / research
def src_match(path, label, pattern, groups=1):
    m = re.search(pattern, path.read_text(encoding="utf-8"))
    if not m:
        fail(f"{label}: pattern {pattern!r} no longer matches; update extract.py (never type the number in)")
    return m.groups() if groups > 1 else m.group(1)


def js(fname, pattern, groups=1):
    return src_match(JS_DIR / fname, "assets/js/" + fname, pattern, groups)


def lab(pattern):
    if not LABJS.exists():
        fail("lab.js is missing next to index.html")
    return src_match(LABJS, "examples/interaction-lab/lab.js", pattern)


def research_facts():
    md = RESEARCH.read_text(encoding="utf-8")
    m = re.search(r"^### 4\.1 状态表\n(.*?)^#{2,3} ", md, re.S | re.M)
    if not m:
        fail("docs/research/interaction-research.md: section 4.1 (状态表) not found")
    rows = [l for l in m.group(1).split("\n") if l.startswith("| ")]
    states = [r.split("|")[1].strip() for r in rows[1:]]
    f8 = re.search(r"超过 (\d+)s 才显示指示（F8）", m.group(1))
    if not f8:
        fail("docs/research/interaction-research.md §4.1: the F8 rule (超过 Ns 才显示指示) not found")
    return {"states": states, "f8_s": int(f8.group(1))}


# --------------------------------------------------------------------------- finder
TAGS = [  # (key, label, regex applied to one section's code)
    ("kbd", "键盘", r"'keydown'"),
    ("pointer", "指针移动", r"'pointermove'"),
    ("pinch", "双指", r"size === 2"),
    ("wheel", "滚轮", r"'wheel'"),
    ("announce", "读屏播报", r"\bannounce\("),
    ("focus", "移动焦点", r"\.focus\(|focusTarget\("),
    ("store", "本地存储", r"\bstore\.(?:get|set)\(|HS\.store\."),
    ("vt", "视图过渡", r"startViewTransition|HS\.transition\("),
    ("longpress", "长按", r"contextmenu|longpress|long-press"),
]
ZH = {  # Chinese names for the section titles (the titles themselves are code comments)
    "Tokens": "读取令牌", "Motion state": "动效状态", "Announcements": "读屏播报区", "Errors never break the page": "错误隔离",
    "Registry": "组件注册表", "Built-in: theme toggle": "主题开关", "Built-in: copy": "复制按钮", "Built-in: heading anchors": "标题锚点",
    "Built-in: constant-size SVG text": "SVG 恒定字号", "Built-in: print & find-in-page": "打印与页内查找", "Boot": "启动",
    "Light dismiss": "轻触关闭",
    "CSS ambient loops stop painting work while offscreen": "环境动效离屏暂停",
    "TOC scrollspy": "目录 scrollspy", "Floating nav": "浮动导航", "Tabs": "标签页", "Back to top": "回到顶部",
    "Reading progress fallback": "阅读进度回退", "Generic dialog openers": "对话框开关",
    "Command menu: other pages of the site": "命令菜单：跨页索引", "Command menu: matching": "命令菜单：检索匹配",
    "Command menu": "命令菜单：开关与弹窗",
    "Shared preview popover": "注释与引文预览", "Evidence trace": "证据追踪", "Colour-keyed prose": "色键正文",
    "Layered reading": "分层阅读", "Predict, then reveal": "先预测再揭晓", "Reveal": "次要内容显现", "Text reveal": "文字显现",
    "SVG draw-on-view": "SVG 描线", "Tween numeric attributes": "数值补间", "FLIP": "FLIP 重排动画",
    "View transition helper": "视图过渡", "Playback controller": "回放控制器", "Tilt": "指针倾斜",
    "Formatting": "数字格式", "Tables: sort + filter": "表格排序与筛选", "Scales": "比例尺", "SVG helpers": "SVG 工具",
    "Label ink picked by contrast": "按对比度选标签颜色", "Range fill": "滑杆填充",
    "Chart": "图表", "Explorable": "可探索模型", "Toasts": "通知", "Tooltips": "工具提示", "Form validation": "表单校验",
    "Filter chips": "筛选标签", "Lightbox": "灯箱", "Carousel": "轮播", "Before / after comparison": "前后对比",
    "Hotspots": "图片热点", "Pan / zoom": "平移缩放画布", "3D viewer (canvas)": "三维视图", "Graph explorer": "关系图",
    "Reorderable list": "可排序列表",
    "Built-in: overflowing scroll containers are keyboard-reachable regions": "溢出滚动区可用键盘到达",
    "Copy this page's link": "复制本页链接（剪贴板与选区回退）",
    "Single-key \"/\" shortcut": "单键 / 快捷键（可关闭）",
    "Site menu on narrow screens": "窄屏站点菜单（抽屉）",
    "Docs tree": "文档导航树（展开当前页分支）",
    "Decimal alignment": "表格小数点对齐",
    "KPI single-line fit": "KPI 单行自适应",
    "Media": "海报按需播视频",
    "Number stepper": "数字步进器",
    "The labels the reader sees": "关系图标签避让与放置",
    "Scrollytelling step activation": "滚动叙事步进",
}
ORDER = ["html-style.js", "hs-navigation.js", "hs-reading.js", "hs-motion.js", "hs-data.js", "hs-code.js",
         "hs-media.js", "hs-feedback.js", "hs-spatial.js"]
UNNAMED = []


def zh_name(title):
    for k, v in ZH.items():
        if title == k or title.startswith((k + ":", k + " (", k + ",", k + " —")):
            return v
    for k, v in ZH.items():
        if title.startswith(k):
            return v
    UNNAMED.append(title)  # shown in English until someone adds a Chinese name to ZH
    return title


def js_sections():
    out = []
    for fname in ORDER:
        lines = (JS_DIR / fname).read_text(encoding="utf-8").split("\n")
        starts = [i for i, l in enumerate(lines) if re.match(r"\s*/\* ---- ", l)]
        for k, st in enumerate(starts):
            en = starts[k + 1] if k + 1 < len(starts) else len(lines)
            title = re.sub(r"\s*-{3,}.*$", "", re.sub(r"^\s*/\* ---- ", "", lines[st])).strip()
            title = re.sub(r"\s*\*/\s*$", "", title)
            block = "\n".join(lines[st + 1:en])
            tags = [key for key, _, rx in TAGS if re.search(rx, block)]
            out.append({"file": fname, "start": st + 1, "end": en, "title": title, "zh": zh_name(title), "tags": tags})
    return out


def finder_html(sections):
    label = {k: lab_ for k, lab_, _ in TAGS}
    items = []
    for s in sections:
        badges = "".join(f'<span class="hs-badge" data-tone="neutral">{label[t]}</span>' for t in s["tags"])
        items.append(f'<li data-tags="{" ".join(s["tags"]) or "none"}"><span class="lab-finder__name">{esc(s["zh"])}</span>'
                     f'<code>{esc(s["file"])}:{s["start"]}–{s["end"]}</code><span class="lab-finder__tags">{badges}</span></li>')
    return items


def chips_html(sections):
    out = []
    for key, lab_, _ in TAGS:
        n = sum(1 for s in sections if key in s["tags"])
        out.append(f'<button class="hs-chip" type="button" data-filter="{key}" aria-pressed="false">{lab_}'
                   f'<span class="hs-chip__count">{n}</span></button>')
    return out


# --------------------------------------------------------------------------- graph + modules
def js_facts():
    files = {f: (JS_DIR / f).read_text(encoding="utf-8") for f in ORDER}
    defs = {}
    for f, src in files.items():
        for i, line in enumerate(src.split("\n"), 1):
            m = re.search(r"\bHS\.([A-Za-z0-9_]+)\s*=(?!=)", line)
            if m:
                defs[m.group(1)] = (f, i)
    core = re.search(r"var api = \{(.*?)\};", files["html-style.js"], re.S)
    if not core:
        fail("assets/js/html-style.js: `var api = { … };` not found")
    core_api = [k for k in re.findall(r"([A-Za-z$]+[A-Za-z0-9$]*)\s*:", core.group(1)) if k != "version"]
    uses = {}
    for f, src in files.items():
        used = set(re.findall(r"\bHS\.([A-Za-z0-9_]+)\b(?!\s*=[^=])", src))
        uses[f] = sorted(u for u in used if u in defs and defs[u][0] != f)
    regs = {f: re.findall(r"HS\.register\('([^']+)'", src) for f, src in files.items()}
    nlines = {f: len(src.rstrip("\n").split("\n")) for f, src in files.items()}
    return files, defs, core_api, uses, regs, nlines


def short(f):
    return "html-style" if f == "html-style.js" else f[3:-3]


def graph_json():
    files, defs, core_api, uses, regs, nlines = js_facts()
    nodes, links = [], []
    cross_used = {api for f in ORDER for api in uses[f]}
    for f in ORDER:
        if f == "html-style.js":
            note_ = (f"{f}，{nlines[f]} 行。核心：注册表、动效状态、读屏播报、主题与动效开关、复制、标题锚点、打印。"
                     f"公开的 api：{'、'.join(core_api)}。")
            nodes.append({"id": f, "label": short(f), "group": 1, "note": note_})
        else:
            r = "、".join(regs[f]) if regs[f] else "无"
            nodes.append({"id": f, "label": short(f), "group": 2, "note": f"{f}，{nlines[f]} 行。注册的 data-hs 组件：{r}。"})
            links.append({"source": f, "target": "html-style.js"})
    for api, (f, line) in sorted(defs.items(), key=lambda kv: (ORDER.index(kv[1][0]), kv[1][1])):
        users = [u for u in ORDER if api in uses[u]]
        who = "、".join(users) if users else "没有其他脚本"
        nodes.append({"id": "api:" + api, "label": api + "()", "group": 4 if api in cross_used else 3,
                      "note": f"HS.{api}，定义在 {f} 第 {line} 行；调用它的其他脚本：{who}。"})
        links.append({"source": f, "target": "api:" + api})
        for u in users:
            links.append({"source": u, "target": "api:" + api})
    return {"nodes": nodes, "links": links}, (files, defs, core_api, uses, regs, nlines)


def graph_noscript(graph):
    """The adjacency list that hs-spatial.js builds under the graph, written statically for readers
    without JavaScript (same neighbour order: links in order, both directions)."""
    idx = {n["id"]: i for i, n in enumerate(graph["nodes"])}
    nb = [[] for _ in graph["nodes"]]
    for l in graph["links"]:
        a, b = idx.get(l["source"]), idx.get(l["target"])
        if a is not None and b is not None:
            nb[a].append(b)
            nb[b].append(a)
    items = "".join(f'<li>{esc(n["label"])} — {"、".join(esc(graph["nodes"][k]["label"]) for k in nb[i])}</li>'
                    for i, n in enumerate(graph["nodes"]))
    return (f'\n      <noscript><details class="hs-chart__data" open><summary>以列表查看关系</summary>'
            f'<ul class="hs-small">{items}</ul></details></noscript>\n')


def modules_html(facts):
    """The paged script list and its pagination nav (one <ol> per page)."""
    files, defs, core_api, uses, regs, nlines = facts
    items = []
    for f in ORDER:
        if regs[f]:
            what = "注册 " + "、".join(f"<code>{esc(r)}</code>" for r in regs[f])
        else:
            own = [a for a, (df, _) in defs.items() if df == f]
            what = "不注册组件；" + ("提供 " + "、".join(f"<code>HS.{esc(a)}</code>" for a in own) if own else "提供核心 api")
        items.append(f'<li><span class="lab-mod__name"><code>{esc(f)}</code></span><span class="lab-mod__lines">{nlines[f]} 行</span>'
                     f'<span class="lab-mod__what">{what}</span></li>')
    out = []
    for p in range(0, len(items), PER_PAGE):
        k = p // PER_PAGE + 1
        out.append(f'<ol class="lab-mods" id="mods-p{k}" start="{p + 1}" aria-label="第 {k} 页">' + "".join(items[p:p + PER_PAGE]) + "</ol>")
    n = len(out)
    current = ' aria-current="page"'
    links = "".join(f'<li><a href="#mods-p{k}"{current if k == 1 else ""} data-page="{k}">{k}</a></li>' for k in range(1, n + 1))
    nxt = '<a href="#mods-p2" data-page-next>下一页</a>' if n > 1 else '<span aria-disabled="true" data-page-next>下一页</span>'
    out.append(f'<nav class="hs-pagination" aria-label="脚本列表分页" id="mod-pager"><span aria-disabled="true" data-page-prev>上一页</span>'
               f'<ol>{links}</ol>{nxt}</nav>')
    return out, n


# --------------------------------------------------------------------------- lorenz
LORENZ_RX = (r"var s = ([\d.]+), r = ([\d.]+), b = ([\d.]+) / ([\d.]+), dt = ([\d.]+), x = ([\d.]+), y = ([\d.]+), "
             r"z = ([\d.]+), raw = \[\], total = (\d+), skip = (\d+);")


def lorenz_consts():
    g = js("hs-spatial.js", LORENZ_RX, 10)
    return {"s": float(g[0]), "r": float(g[1]), "b_num": float(g[2]), "b_den": float(g[3]), "dt": float(g[4]),
            "x0": float(g[5]), "y0": float(g[6]), "z0": float(g[7]), "total": int(g[8]), "skip": int(g[9]),
            "src": g}


def lorenz(n):
    """Same operations, in the same order, as GEN.lorenz in assets/js/hs-spatial.js (constants parsed from it)."""
    c = lorenz_consts()
    s, r, b, dt = c["s"], c["r"], c["b_num"] / c["b_den"], c["dt"]
    x, y, z = c["x0"], c["y0"], c["z0"]
    raw, total, skip = [], c["total"], c["skip"]

    def f(x, y, z):
        return [s * (y - x), x * (r - z) - y, x * y - b * z]

    for i in range(total + skip):
        k1 = f(x, y, z)
        k2 = f(x + dt / 2 * k1[0], y + dt / 2 * k1[1], z + dt / 2 * k1[2])
        k3 = f(x + dt / 2 * k2[0], y + dt / 2 * k2[1], z + dt / 2 * k2[2])
        k4 = f(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2])
        x += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        y += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        z += dt / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2])
        if i >= skip:
            raw.append([x, z, y])
    stride = max(1, len(raw) // n)
    pts, i = [], 0
    while i < len(raw) and len(pts) < n:
        pts.append(raw[i])
        i += stride
    return pts, stride


VERIFY_JS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[1], 'utf8');
const m = src.match(/lorenz: (function \(n\) \{[\s\S]*?\n    \}),\n    icosahedron/);
if (!m) { console.log('null'); process.exit(0); }
const pts = eval('(' + m[1] + ')')(Number(process.argv[2]));
console.log(JSON.stringify(pts));
"""


def verify_js(n):
    """Run the real GEN.lorenz source from hs-spatial.js in Node and compare with the Python replica."""
    import subprocess
    pts_js = json.loads(subprocess.run(["node", "-e", VERIFY_JS, str(JS_DIR / "hs-spatial.js"), str(n)],
                                       capture_output=True, text=True, check=True).stdout)
    pts, _ = lorenz(n)
    lo = [min(p[k] for p in pts) for k in range(3)]
    hi = [max(p[k] for p in pts) for k in range(3)]
    half = max(hi[k] - lo[k] for k in range(3)) / 2
    norm = [[(p[k] - (lo[k] + hi[k]) / 2) / half for k in range(3)] for p in pts]
    same = pts_js is not None and len(pts_js) == len(norm) and all(a == b for p, q in zip(pts_js, norm) for a, b in zip(p, q))
    return same, len(norm)


def lorenz_facts(n):
    pts, stride = lorenz(n)
    xs, zs, ys = [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts]
    return {
        "n": len(pts), "stride": stride,
        "x": f"{min(xs):.2f} 到 {max(xs):.2f}", "y": f"{min(ys):.2f} 到 {max(ys):.2f}", "z": f"{min(zs):.2f} 到 {max(zs):.2f}",
        "xneg": sum(1 for v in xs if v < 0), "xpos": sum(1 for v in xs if v > 0),
    }


# --------------------------------------------------------------------------- page counts
def page_counts(page):
    def block(rx):
        m = re.search(rx, page, re.S)
        if not m:
            fail(f"index.html: block {rx!r} not found")
        return m.group(0)

    def sheet(fid):
        b = block(rf'<figure[^>]*id="{fid}".*?</figure>')
        return {"rows": b.count('class="lab-matrix__row"'), "cols": int(re.search(r"--hs-lab-cols: (\d+)", b).group(1))}

    cmd = json.loads(block(r'<script type="application/json" data-hs-command-index>(.*?)</script>')
                     .split(">", 1)[1].rsplit("</script>", 1)[0])
    article = block(r'<article class="hs-article lab-article".*?</main>')
    return {
        "sheets": {k: sheet("sheet-" + k) for k in ("buttons", "select", "inputs", "slider")},
        "cards": page.count('class="hs-world__card'), "groups": page.count('class="lab-wlabel"'),
        "parts": block(r'<ol[^>]*id="reorder-list".*?</ol>').count("<li "),
        "h2": len(re.findall(r"<h2 id=", article)),
        "gallery": len(re.findall(r"data-hs-lightbox\b(?!=)", page)),
        "slides": page.count('<article class="lab-gesture">'),
        "commands": len(cmd),
        "notes": page.count("<li data-note="),
        "tri": len(re.findall(r"data-tri[\s>]", page)),
        "tri_on": len(re.findall(r"data-tri checked", page)),
        "lorenz_n": int(block(r'data-generator="lorenz" data-count="\d+"').rsplit('"', 2)[1]),
        "minlen": int(re.search(r'id="f-name"[^>]*minlength="(\d+)"', page).group(1)),
        "maxlen": int(re.search(r'id="f-note"[^>]*maxlength="(\d+)"', page).group(1)),
    }


# --------------------------------------------------------------------------- generated figures
def ill_focus(gap, width, height):
    """Focus-ring geometry, drawn at 1:1 and at Z× (gap, ring width, button height in px)."""
    Z = 6
    by, bh = 98 - height / 2, height
    o = gap + width / 2
    x0 = 202                                  # straight edge of the zoomed button
    g1, w1 = x0 + Z * gap, Z * width          # zoomed gap end, zoomed ring width
    t1, t2 = x0 + Z * gap / 2, g1 + w1 / 2
    f = fmt_num
    return (
        f'<svg class="lab-ill" viewBox="0 0 280 180" width="560" height="360" role="img" aria-label="焦点环的几何：按钮外先留 {f(gap)} 像素间隙，再画 {f(width)} 像素实线描边；右边是放大 {Z} 倍的按钮边缘">'
        f'<rect class="f-surface" width="280" height="180" rx="10"/>'
        f'<text class="t-strong" x="16" y="26">焦点环：{f(gap)}px 间隙加 {f(width)}px 描边</text>'
        f'<rect class="s-ring" x="{f(20 - o)}" y="{f(by - o)}" width="{f(100 + 2 * o)}" height="{f(bh + 2 * o)}" rx="{f(bh / 2 + o)}" stroke-width="{f(width)}"/>'
        f'<rect class="f-accent" x="20" y="{f(by)}" width="100" height="{f(bh)}" rx="{f(bh / 2)}"/>'
        f'<text class="t-on-accent" x="70" y="{f(by + bh / 2 + 5)}" text-anchor="middle">保存</text>'
        f'<line class="s-subtle s-dash" x1="{f(120 + o + width / 2 + 2)}" y1="98" x2="150" y2="98"/>'
        f'<text class="t-muted" x="207" y="44" text-anchor="middle">放大 {Z} 倍</text>'
        f'<rect class="f-canvas" x="150" y="52" width="114" height="92" rx="8"/>'
        f'<path class="f-accent" d="M158,52 H{x0} V144 H158 A8,8 0 0 1 150,136 V60 A8,8 0 0 1 158,52 Z"/>'
        f'<rect class="f-accent" x="{f(g1)}" y="52" width="{f(w1)}" height="92"/>'
        f'<rect class="s-subtle" x="150" y="52" width="114" height="92" rx="8"/>'
        f'<line class="s-subtle" x1="{f(t1)}" y1="146" x2="{f(t1)}" y2="152"/>'
        f'<line class="s-subtle" x1="{f(t2)}" y1="146" x2="{f(t2)}" y2="152"/>'
        f'<text x="{f(t1 - 4)}" y="166" text-anchor="end">间隙 {f(gap)}px</text>'
        f'<text x="{f(t2 + 4)}" y="166">描边 {f(width)}px</text>'
        f'</svg>')


def ill_targets(sizes):
    """Three target sizes drawn at 2× on a common baseline: [(px, caption), …]."""
    parts, x = [], 20
    labels = []
    for k, (s, cap) in enumerate(sizes):
        d = 2 * s
        rx = max(4, round(s * 0.23))
        parts.append(f'<rect class="f-quiet s-accent" x="{fmt_num(x)}" y="{fmt_num(132 - d)}" width="{fmt_num(d)}" height="{fmt_num(d)}" rx="{rx}"/>')
        cx = x + s
        labels.append(f'<text class="t-strong" x="{fmt_num(cx)}" y="152" text-anchor="middle">{fmt_num(s)}px</text>'
                      f'<text class="t-muted" x="{fmt_num(cx)}" y="168" text-anchor="middle">{cap}</text>')
        x += d + (20 if k == 0 else 18)
    aria = "，".join(f"{fmt_num(s)} 像素是{c}" for s, c in [(sizes[0][0], " WCAG 2.5.8 的最低要求"), (sizes[1][0], "标签"), (sizes[2][0], "主要控件")])
    return (f'<svg class="lab-ill" viewBox="0 0 280 180" width="560" height="360" role="img" aria-label="三个方块按 2 倍比例比较可点目标的边长：{aria}">'
            f'<rect class="f-surface" width="280" height="180" rx="10"/>'
            f'<text class="t-strong" x="16" y="26">可点目标的边长（按 2 倍绘制）</text>'
            + "".join(parts) + '<line class="s-subtle" x1="14" y1="133" x2="270" y2="133"/>' + "".join(labels) + "</svg>")


# --------------------------------------------------------------------------- facts
def facts(page):
    F = {}
    nav, fb, med, sp, dat = "components/navigation.css", "components/feedback.css", "components/media.css", "components/spatial.css", "components/data.css"

    def put(name, value):
        F[name] = value if isinstance(value, str) else fmt_num(value)

    # tokens
    focus_w, focus_off = px(tok("--focus-width")), px(tok("--focus-offset"))
    tmin, tcomf = px(tok("--target-min")), px(tok("--target-comfort"))
    put("f-focus-w", focus_w); put("f-focus-off", focus_off); put("f-tmin", tmin); put("f-tcomf", tcomf)
    put("f-scale-press", tok("--scale-press")); put("f-scale-pop", tok("--scale-pop"))
    so = re.fullmatch(r"calc\(var\((--[a-z0-9-]+)\) \+ var\((--[a-z0-9-]+)\)\)", " ".join(tok("--scroll-offset").split()))
    if not so:
        fail("assets/css/tokens.css: --scroll-offset is no longer calc(var(header) + var(space))")
    put("f-header-h", px(tok(so.group(1)))); put("f-scroll-extra", px(tok(so.group(2))))
    put("f-rem", REM_PX)

    # css: control sizes
    btn = css(nav, ".hs-button", "min-height")[0]
    small = css(nav, ".hs-button--small", "min-height")[0]
    icon_w, icon_h = css(nav, ".hs-icon-button", "inline-size")[0], css(nav, ".hs-icon-button", "block-size")[0]
    chip = css(fb, ".hs-chip", "min-height")[0]
    check = css(fb, ".hs-check", "min-height")[0]
    field = css(fb, ".hs-input", "min-height")[0]
    rng = css(fb, ".hs-range", "block-size")[0]
    sw_w, sw_h = css(fb, ".hs-switch", "inline-size")[0], css(fb, ".hs-switch", "block-size")[0]
    tab = css(nav, '.hs-tabs [role="tab"]', "min-height")[0]
    summ = css(nav, ".hs-accordion summary", "min-height")[0]
    page_w, page_h = css(nav, ".hs-pagination a", "min-inline-size")[0], css(nav, ".hs-pagination a", "min-block-size")[0]
    btt = css(nav, ".hs-back-to-top", "inline-size")[0]
    trig = css(nav, ".hs-command-trigger", "min-height")[0]
    trig_n, _, trig_media = css(nav, ".hs-command-trigger", "inline-size", media="max-width")
    th = css(dat, ".hs-table th button", "min-height")[0]
    h_w, h_h = css(fb, ".hs-reorder__handle", "inline-size")[0], css(fb, ".hs-reorder__handle", "block-size")[0]
    mv_w, mv_h = css(fb, ".hs-reorder__moves button", "inline-size")[0], css(fb, ".hs-reorder__moves button", "block-size")[0]
    hot = css(med, ".hs-hotspot", "inline-size")[0]
    vp_w, vp_h = css(sp, ".hs-viewport__controls .hs-icon-button", "inline-size")[0], css(sp, ".hs-viewport__controls .hs-icon-button", "block-size")[0]
    toc_pad = split_top(css(nav, ".hs-toc a", "padding")[0], " ")[0]
    toast_w = re.match(r"min\(([\d.]+rem)", css(fb, ".hs-toaster", "inline-size")[0])
    toast_btn = css(fb, ".hs-toast .hs-button--ghost", "min-height")[0]
    # fields draw the site-wide focus ring (outline, --focus-width / --focus-offset); the page states those tokens
    ring_in = css(fb, ":is(.hs-input, .hs-select, .hs-textarea):focus-visible", "outline")[0] == "var(--focus-width) solid var(--color-focus)"
    ring_rg = re.search(r", 0 0 0 ([\d.]+)px", css(fb, ".hs-range:focus-visible::-webkit-slider-thumb", "box-shadow")[0])
    fn_media = css(nav, ".hs-floatnav[data-mobile-only]", "display", media="min-width")[2]
    bp = lambda pre: fmt_num(math.ceil(float(re.search(r"width:\s*([\d.]+)px", " ".join(pre)).group(1))))
    if not (toast_w and ring_in and ring_rg):
        fail("assets/css/components/feedback.css: toaster width, field focus ring or range focus shadow changed shape")
    for name, v in [("f-btn", btn), ("f-small", small), ("f-icon", icon_w), ("f-chip", chip), ("f-check", check),
                    ("f-field", field), ("f-range", rng), ("f-tab", tab), ("f-summary", summ), ("f-page", page_w),
                    ("f-btt", btt), ("f-trigger", trig), ("f-th", th), ("f-handle-w", h_w), ("f-handle-h", h_h),
                    ("f-move", mv_w), ("f-vp", vp_w), ("f-toast-btn", toast_btn), ("f-sw-w", sw_w), ("f-sw-h", sw_h)]:
        put(name, px(v))
        F[name + "-src"] = note(v)
    reduce = re.search(r':root\[data-motion="reduce"\] \{([^}]*)\}', TOKENS.read_text(encoding="utf-8"))
    pop_r = reduce and re.search(r"--scale-pop:\s*([\d.]+);", reduce.group(1))
    if not pop_r:
        fail('assets/css/tokens.css: --scale-pop not found in :root[data-motion="reduce"]')
    put("f-scale-pop-reduce", pop_r.group(1))
    put("f-hot", round(px(hot))); put("f-hot-rem", hot)
    hb = re.match(r"([\d.]+px|var\(--[a-z0-9-]+\)) ", css(nav, ".hs-header", "border-bottom")[0])
    if not hb:
        fail("assets/css/components/navigation.css: .hs-header border-bottom changed shape")
    put("f-header-border", px(hb.group(1)))
    put("f-toast-w", toast_w.group(1)); put("f-ring-rg", float(ring_rg.group(1)))
    put("f-floatnav-bp", bp(fn_media)); put("f-trigger-bp", bp(trig_media))

    # css → the "shared size" column of the target table (measured live by lab.js in the next column)
    def size(w, h, at_least=False):
        a, b = px(w), px(h)
        return f"{'至少 ' if at_least else ''}{fmt_num(a)} × {fmt_num(b)}px{paren(note(w), note(h))}"

    def minh(v, word="最小高度"):
        return f"{word} {fmt_num(px(v))}px{paren(note(v))}"

    bc_none = not css_any(nav, ".hs-breadcrumb a", ["min-height", "min-block-size", "block-size", "height", "padding", "padding-block"])
    rows = [
        ("#btn-busy", "主要按钮", minh(btn)),
        ("#notes .hs-button--small", "小号按钮", minh(small)),
        (".hs-header .hs-icon-button", "图标按钮", size(icon_w, icon_h)),
        ("#fig-canvas .hs-viewport__controls .hs-icon-button", "画布控制按钮", size(vp_w, vp_h)),
        (".lab-finder .hs-chip", "标签", minh(chip)),
        ("#tc-mac", "标签页", minh(tab)),
        ("#f-name", "输入框", minh(field)),
        ("#li-size", "滑杆", minh(rng, "高")),
        ("#sw-targets", "开关本体", size(sw_w, sw_h) + "，整行文字也可点"),
        ("#tri .hs-check", "复选框行", minh(check) + "，整行可点"),
        ("#mod-pager a[data-page]", "页码", size(page_w, page_h, at_least=True)),
        ("#tab-tokens th button", "表头排序按钮", minh(th)),
        ("#reorder-list .hs-reorder__handle", "排序把手", size(h_w, h_h)),
        ("#reorder-list [data-move]", "上移、下移按钮", size(mv_w, mv_h)),
        ("#hot .hs-hotspot", "热点", f"约 {fmt_num(round(px(hot)))} × {fmt_num(round(px(hot)))}px（{esc(hot)}）"),
        (".hs-rail .hs-toc a", "目录链接", f"上下各 {esc(toc_pad)} 内边距，没有最小高度"),
        (".hs-breadcrumb a", "面包屑链接", "没有最小尺寸" if bc_none else "见 navigation.css"),
        (".hs-command-trigger", "页头的查找按钮", minh(trig) + f"；窄于 {bp(trig_media)}px 时宽 {fmt_num(px(trig_n))}px{paren(note(trig_n))}"),
    ]
    F["targets-rows"] = "\n" + "\n".join(
        f'          <tr data-measure="{esc(sel)}"><th scope="row">{label}</th><td>{desc}</td>'
        f'<td class="hs-num">需要脚本</td><td>—</td><td>—</td></tr>' for sel, label, desc in rows) + "\n          "

    # js: delays, steps, thresholds
    skip_ms, delay_ms = js("hs-feedback.js", r"tipFor \? (\d+) : (\d+)", 2)
    put("f-tip-delay", delay_ms); put("f-tip-skip", skip_ms)
    put("f-toast-s", int(js("hs-feedback.js", r"opts\.timeout == null \? (\d+)")) / 1000)
    put("f-demo-s", int(js("hs-feedback.js", r"setTimeout\(function \(\) \{ finish\(true\); \}, (\d+)\)")) / 1000)
    put("f-cmd-ms", js("hs-navigation.js", r"status\.textContent = results\.length[^\n]*\}, (\d+)\)"))
    put("f-toc-off", js("hs-navigation.js", r"getBoundingClientRect\(\)\.height : 0\) \+ (\d+)"))
    put("f-toc-pct", float(js("hs-navigation.js", r"headerOffset\(\) \+ window\.innerHeight \* ([\d.]+)")) * 100)
    put("f-btt-k", js("hs-navigation.js", r"window\.scrollY > window\.innerHeight \* ([\d.]+)"))
    put("f-table-ms", js("hs-data.js", r"HS\.announce\(shown \+ ' 行符合[^\n]*\}, (\d+)\)"))
    pz_big, pz_step = js("hs-spatial.js", r"var step = ev\.shiftKey \? (\d+) : (\d+)", 2)
    pz_zoom = float(js("hs-spatial.js", r"ev\.key === '\+' \|\| ev\.key === '='\) \{ zoomAt\(([\d.]+)"))
    put("f-pz-step", pz_step); put("f-pz-big", pz_big); put("f-pz-zoom", pz_zoom); put("f-pz-zoom-pct", pz_zoom * 100)
    put("f-pz-ms", js("hs-spatial.js", r"setTimeout\(function \(\) \{ apply\(true\); \}, (\d+)\)"))
    put("f-pz-z0", float(js("hs-spatial.js", r"var s = \{ x: 0, y: 0, z: ([\d.]+) \}")) * 100)
    v3_big, v3_step = js("hs-spatial.js", r"var st = ev\.shiftKey \? ([\d.]+) : ([\d.]+)", 2)
    put("f-v3-step", round(math.degrees(float(v3_step)))); put("f-v3-big", round(math.degrees(float(v3_big))))
    put("f-v3-zoom", float(js("hs-spatial.js", r"ev\.key === '='\) view\.zoom = HS\.clamp\(view\.zoom \* ([\d.]+)")))
    put("f-v3-ms", js("hs-spatial.js", r"if \(ro\) HS\.announce\(ro\.textContent\); \}, (\d+)\)"))
    yaw0 = float(js("hs-spatial.js", r"'data-yaw'\)[^;]*?(-?\d*\.\d+)"))
    pitch0 = float(js("hs-spatial.js", r"'data-pitch'\)[^;]*?(-?\d*\.\d+)"))
    zoom0 = float(js("hs-spatial.js", r"var view = \{[^}]*zoom: ([\d.]+)"))
    F["v3-readout"] = (f"偏航 <b>{round(math.degrees(yaw0))}°</b>，俯仰 <b>{round(math.degrees(pitch0))}°</b>，"
                       f"缩放 <b>{fmt_num(zoom0 * 100)}%</b>")
    palette = js("hs-spatial.js", r"palette = \[([^\]]+)\]\.map")
    put("f-v3-levels", zh_num(len(re.findall(r"'--color-[a-z0-9-]+'", palette))))
    put("f-lb-swipe", js("hs-media.js", r"Math\.abs\(dx\) > (\d+)"))
    put("f-lb-dbl", js("hs-media.js", r"resetZoom\(\); else setZoom\((\d+)\)"))

    # lorenz constants (the same ones the replica uses)
    c = lorenz_consts()
    put("lz-sigma", c["s"]); put("lz-rho", c["r"]); put("lz-beta", f"{c['src'][2]}/{c['src'][3]}")
    put("lz-dt", c["src"][4]); put("lz-start", f"({c['src'][5]}, {c['src'][6]}, {c['src'][7]})")
    put("lz-skip", c["skip"]); put("lz-total", c["total"]); put("lz-time", c["total"] * c["dt"])

    # research
    rs = research_facts()
    put("rs-states", len(rs["states"])); put("rs-f8", rs["f8_s"])

    # lab.js demo timings
    busy, load, indicator = int(lab(r"var BUSY_MS = (\d+);")), int(lab(r"var LOAD_MS = (\d+);")), int(lab(r"var INDICATOR_AFTER = (\d+);"))
    if indicator != rs["f8_s"] * 1000:
        fail(f"lab.js INDICATOR_AFTER = {indicator} ms, but interaction research §4.1 says {rs['f8_s']} s (F8)")
    put("lab-busy-s", busy / 1000); put("lab-load-s", load / 1000); put("lab-indicator-s", indicator / 1000)

    # this page
    pc = page_counts(page)
    for k, v in pc["sheets"].items():
        put(f"pg-{k}-rows", zh_num(v["rows"])); put(f"pg-{k}-cols", zh_num(v["cols"]))
    put("pg-cards", pc["cards"]); put("pg-groups", zh_num(pc["groups"]))
    put("pg-parts", zh_num(pc["parts"])); put("pg-parts-n", pc["parts"])
    put("pg-gallery", zh_num(pc["gallery"])); put("pg-gallery-n", pc["gallery"])
    put("pg-slides", zh_num(pc["slides"])); put("pg-slides-n", pc["slides"])
    put("pg-commands", pc["commands"]); put("pg-notes", zh_num(pc["notes"]))
    put("pg-tri", pc["tri"]); put("pg-tri-on", pc["tri_on"])
    put("pg-minlen", pc["minlen"]); put("pg-maxlen", pc["maxlen"])
    if pc["parts"] != pc["h2"]:
        fail(f"index.html: the reorder list has {pc['parts']} items but the article has {pc['h2']} h2 sections")
    if pc["cards"] != len(rs["states"]) - 1:
        fail(f"index.html: {pc['cards']} canvas cards, but §4.1 lists {len(rs['states'])} states (cards = all but default)")

    # generated figures
    F["ill-focus"] = ill_focus(focus_off, focus_w, tcomf)
    F["ill-targets"] = ill_targets([(tmin, "最低（AA）"), (px(chip), "标签"), (tcomf, "主要控件")])
    return F, pc, rs


# --------------------------------------------------------------------------- assemble
def regions(page):
    rows, sem = token_rows()
    sections = js_sections()
    graph, jf = graph_json()
    files, defs, core_api, uses, regs, nlines = jf
    F, pc, rs = facts(page)
    lz = lorenz_facts(pc["lorenz_n"])
    nreg = sum(len(v) for v in regs.values())
    keyed = {k: sum(1 for s in sections if k in s["tags"]) for k, _, _ in TAGS}
    mods, npages = modules_html(jf)
    r = {
        "token-rows": "\n" + "\n".join(rows) + "\n",
        "token-count": str(len(sem)),
        "finder-items": "\n" + "\n".join(finder_html(sections)) + "\n",
        "finder-chips": "\n" + "\n".join(chips_html(sections)) + "\n",
        "finder-count": f"{len(sections)} / {len(sections)}",
        "finder-total": str(len(sections)),
        "graph-script": ('\n        <script type="application/json" data-graph>'
                         + json.dumps(graph, ensure_ascii=False).replace("</", "<\\/") + "</script>\n"),
        "graph-noscript": graph_noscript(graph),
        "graph-nodes": str(len(graph["nodes"])), "graph-links": str(len(graph["links"])),
        "modules": "\n" + "\n".join(mods) + "\n", "mod-pages": str(npages), "mod-pages-zh": zh_num(npages),
        "per-page": str(PER_PAGE),
        "js-count": str(len(ORDER)), "js-count-zh": zh_num(len(ORDER)), "reg-count": str(nreg),
        "lz-n": str(lz["n"]), "lz-stride": str(lz["stride"]),
        "lz-x": lz["x"], "lz-y": lz["y"], "lz-z": lz["z"], "lz-xneg": str(lz["xneg"]), "lz-xpos": str(lz["xpos"]),
    }
    r.update(F)
    used_keys = set(re.findall(r"<!--x:([\w-]+)-->", page))
    r = {k: v for k, v in r.items() if k in used_keys}
    summary = {"tokens": len(sem), "sections": len(sections), "tags": keyed, "graph": (len(graph["nodes"]), len(graph["links"])),
               "registered": nreg, "lorenz": lz, "page": pc, "research_states": rs["states"],
               "facts": {k: v for k, v in F.items() if not k.startswith(("ill-", "targets-"))},
               "unnamed_sections": UNNAMED}
    return r, summary


def apply(page, r):
    missing = []

    def sub(m):
        name = m.group(1)
        if name not in r:
            missing.append(name)
            return m.group(0)
        return f"<!--x:{name}-->{r[name]}<!--/x:{name}-->"

    out = re.sub(r"<!--x:([\w-]+)-->.*?<!--/x:\1-->", sub, page, flags=re.S)
    found = set(re.findall(r"<!--x:([\w-]+)-->", page))
    unused = sorted(set(r) - found)
    return out, missing, unused


def main():
    if "--verify-js" in sys.argv:
        same, n = verify_js(page_counts(PAGE.read_text(encoding="utf-8"))["lorenz_n"])
        print(f"lorenz: Python replica {'matches' if same else 'DIFFERS FROM'} hs-spatial.js bit for bit ({n} points)")
        if not same:
            raise SystemExit(1)
        return
    page = PAGE.read_text(encoding="utf-8")
    r, summary = regions(page)
    if "--print" in sys.argv:
        print(json.dumps(summary, ensure_ascii=False, indent=1))
        return
    out, missing, unused = apply(page, r)
    if missing:
        fail(f"unknown regions in index.html: {missing}")
    if UNNAMED:
        print(f"note: sections without a Chinese name (shown in English): {UNNAMED}")
    if "--check" in sys.argv:
        if out != page:
            raise SystemExit("index.html is out of date: run python3 examples/interaction-lab/extract.py")
        print(f"ok: index.html matches the repo ({summary['tokens']} tokens, {summary['sections']} sections, "
              f"{len(r)} generated values)")
        return
    if unused:
        print(f"note: values not used by index.html: {unused}")
    PAGE.write_text(out, encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("tokens", "sections", "graph", "registered")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
