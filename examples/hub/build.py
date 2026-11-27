"""Build examples/index.html (the hub, "全部示例") from examples/hub/index.src.html.

    python3 examples/hub/build.py            # writes examples/index.html
    python3 examples/hub/build.py --check    # exit 1 if examples/index.html is out of date; writes nothing

Every number on the hub is read from examples/review/data.json (compute.py) and
examples/review/measure.json (capture.cjs); this script only reads them. The one screenshot the
hub takes itself (the review page's first screen — review/capture.cjs does not photograph its own
page) comes from examples/hub/capture.cjs, whose media.json supplies the <img> width/height.

Python standard library only. No clock, no network: the output depends only on files in the repo,
so --check is deterministic. It is also deliberately sensitive to the example pages themselves:
when a page's size differs from the one compute.py recorded in data.json, its status line says
"此后页面改过", so editing any example makes this page stale until the pipeline below is re-run.
Order of a full refresh:
    python3 examples/review/compute.py && node examples/review/capture.cjs && python3 examples/review/build.py
    node examples/hub/capture.cjs        # only if the review page's first screen changed
    python3 examples/hub/build.py

The template's links are written relative to examples/hub/ (so they resolve where the template
lives); generated fragments are written relative to examples/. Template links are rebased first,
then the fragments are inserted, then every relative link in the result is checked.
"""
import html
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent            # examples/hub
EX = HERE.parent                                   # examples
SRC = HERE / "index.src.html"
OUT = EX / "index.html"
REVIEW = EX / "review"

# Order of the entries on the page (the brief's order; review is the feature).
PAGES = ["review", "flagship", "essay", "paper-notes", "tutorial", "motion-lab", "interaction-lab", "stress"]
# Words used in the command menu's keywords (the header's nav labels + the slug).
NAV = {"review": "综合 Demo 复盘", "flagship": "温度", "essay": "随笔", "paper-notes": "论文笔记", "tutorial": "教程",
       "motion-lab": "动效 实验台", "interaction-lab": "交互 实验室", "stress": "压力测试"}

# Alt text: what is visible in each first-screen screenshot (checked by eye against the images).
ALT = {
    "review": "复盘页的首屏：左侧是目录栏；中间是栏目名“项目复盘”、标题“一套视觉 DNA，撑得起这么多种页面吗”、衬线导语和一行元信息；下方“结论”一节以一行衬线大字开头。",
    "flagship": "温度页的首屏：左半边是特大号标题“温度”、副题“一个除法如何改变整个分布”、衬线导语和作者、日期等元信息；右半边是一块夜色面板，柱状图画出候选字的概率，下面是温度滑块、熵等读数和几个预设按钮。",
    "essay": "随笔页的首屏：居中的大号标题“把论文读成地图”，下面是衬线导语、作者与日期，以及略读、通读、细读的切换；再往下露出一张等高线风格的地图，标着问题、机制、证据、边界几个地名。",
    "paper-notes": "论文笔记页的首屏：左侧是目录栏；中间是英文论文标题 Adam: A Method for Stochastic Optimization、作者、衬线导语和笔记元信息（阅读状态、标签、更新日期），下方是一段 TL;DR；右侧边栏列出发表处、arXiv 编号、版本与后续工作。",
    "tutorial": "教程页的首屏：左侧是按步骤排列的目录；中间是标题“从零写一个字节级 BPE 分词器”、导语和读者、环境、代码量、更新日期等元信息；下方一块夜色面板里，一句中英混排的句子被切成一排彩色 token，右侧是词表大小滑块。",
    "motion-lab": "动效实验台的首屏：左半边是大号标题“动效实验台”、副题“每一段运动都能被触发、打断，也能被关闭”、导语和一个“重放标题”按钮；右半边是一块夜色面板“此刻的动效状态”，逐行列出系统偏好、站内覆盖、生效状态与环境动效，下面是切换按钮和一列动效 token 的当前值。",
    "interaction-lab": "交互实验室的首屏：左半边是标题“状态写在属性里，焦点总有去处”、导语和元信息；右半边是一块夜色面板“状态探针”，左边一个“保存草稿”按钮，右边几个开关分别对应 disabled、aria-disabled、aria-pressed、aria-busy，下方显示按钮的 HTML 以及能否用 Tab 到达、点击是否执行。",
    "stress": "压力测试页的首屏：左侧是一列很长的目录；中间是面包屑、两行大标题“把最难排的真实内容交给 html-style，逐项记下它的表现”、导语与测量环境；下方一排数字汇总测量次数、通过、缺陷、未通过和控制台错误。",
}


def fail(msg):
    raise SystemExit("hub/build.py: " + msg)


def load(p):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"{p.relative_to(EX.parent)} is missing")


D = load(REVIEW / "data.json")
M = load(REVIEW / "measure.json")
H = load(HERE / "media.json")
esc = lambda s: html.escape(str(s), quote=True)


def page_html(slug):
    return (EX / slug / "index.html").read_text(encoding="utf-8")


def hm(iso):
    return iso[11:16]


# ------------------------------------------------------------------------------------ coverage
others = set(D["pages"])
if others != set(PAGES) - {"review"}:
    fail(f"data.json lists pages {sorted(others)}, the hub describes {sorted(set(PAGES) - {'review'})}: "
         "add or remove an entry in index.src.html and PAGES/ALT here")
for slug in others:
    if slug not in M.get("pages", {}):
        fail(f"measure.json has no measurements for {slug}: re-run examples/review/capture.cjs")
    if f"{slug}-1440" not in M.get("media", {}):
        fail(f"measure.json has no {slug}-1440 screenshot: re-run examples/review/capture.cjs")

# ------------------------------------------------------------------------------------ titles
def title_of(slug):
    if slug in D["pages"]:
        return D["pages"][slug]["title"]
    t = re.search(r"<title>(.*?)</title>", page_html(slug), re.S)
    return re.sub(r"\s+", " ", t.group(1)).replace(" · html-style", "").strip()


# ------------------------------------------------------------------------------------ layouts
# Same rule as review/compute.py: a configuration counts when one of its marker classes appears.
MARKERS = [(m["code"], m["name"], m["classes"]) for m in D["layout_markers"]]
NAME = {c: n for c, n, _ in MARKERS}


def classes_in(src):
    out = set()
    for m in re.finditer(r'\sclass="([^"]*)"', src):
        out.update(m.group(1).split())
    return out


def layout_codes(slug):
    if slug in D["pages"]:
        return list(D["pages"][slug]["layouts"])
    cls = classes_in(page_html(slug))
    return [c for c, _, marks in MARKERS if any(k in cls for k in marks)]


LAYOUTS = {s: layout_codes(s) for s in PAGES}
# The map says "L5 文档外壳还没有页面用过": stop the build if that stops being true.
if any("L5" in codes for codes in LAYOUTS.values()):
    fail("a page now uses L5: update the 工程文档、API 参考 row of the map in index.src.html")


def layouts_text(slug):
    return "、".join(f"{c} {NAME[c]}" for c in LAYOUTS[slug]) or "无"


# ------------------------------------------------------------------------------------ status
def badge(tone, text):
    return f'<span class="hs-badge" data-tone="{tone}">{esc(text)}</span>'


def status_html(slug):
    if slug == "review":
        return (badge("neutral", "不自测") + esc(f"复盘页不测量自己；页内数字截至 {hm(D['computed_at'])} 读取的仓库"
                                                 f"与 {hm(M['captured_at'])} 捕获的各页"))
    p = M["pages"][slug]
    ov = {k: p["overflow"][k]["scrollWidth"] - p["overflow"][k]["clientWidth"] for k in ("1440", "390", "dark")}
    errs = sum(len(v["errors"]) for v in p["console"].values())
    failed = sum(len(v["failed"]) for v in p["console"].values())
    axl, axd = p["axe"]["light"]["violations"], p["axe"]["dark"]["violations"]
    orphans = p["checks"]["lightboxOrphans"]
    idle = p["checks"]["hsElements"] - p["checks"]["hsReady"]
    bad, good = [], []
    if ov["1440"] > 0:
        bad.append(f"1440 宽度横向溢出 {ov['1440']} px")
    if ov["dark"] > 0 and ov["dark"] != ov["1440"]:
        bad.append(f"深色 1440 宽度横向溢出 {ov['dark']} px")
    if ov["390"] > 0:
        bad.append(f"390 宽度横向溢出 {ov['390']} px")
    if errs:
        bad.append(f"控制台报错 {errs} 条")
    if failed:
        bad.append(f"{failed} 个请求失败")
    if axl or axd:
        bad.append(f"axe 违规：浅色 {axl} 条，深色 {axd} 条")
    if orphans:
        bad.append(f"{orphans} 个放大按钮不在灯箱作用域里，点了没有反应")
    if idle:
        bad.append(f"{idle} 个组件没有初始化")
    if not any(v > 0 for v in ov.values()):
        good.append("1440 与 390 宽度都不溢出")
    if not errs and not failed:
        good.append("控制台无报错")
    if not (axl or axd):
        good.append("axe 浅色与深色零违规")
    text = f"{hm(p['captured_at'])} 实测：" + "；".join(x for x in ("，".join(bad), "，".join(good)) if x)
    # Honest about staleness: the page differs from the one compute.py read next to this capture.
    if len(page_html(slug).encode("utf-8")) != D["pages"][slug]["bytes"]:
        text += "。此后页面改过，以页面本身为准"
    return badge("warning" if bad else "success", "有问题" if bad else "通过") + esc(text)


# ------------------------------------------------------------------------------------ screenshots
def shot(slug):
    if slug == "review":
        src, w, h = "hub/" + H["file"], H["width"], H["height"]
        source = "hub/capture.cjs 另拍，视口与设置和其余几张相同"
    else:
        m = M["media"][f"{slug}-1440"]
        src, w, h = "review/" + m["file"], m["width"], m["height"]
        source = f"review/capture.cjs 于 {hm(M['pages'][slug]['captured_at'])} 捕获"
    caption = f"{title_of(slug)}：首屏截图，浅色。{source}。"
    return (f'<button class="hs-thumb hub-shot" type="button" data-caption="{esc(caption)}">'
            f'<img src="{esc(src)}" width="{w}" height="{h}" alt="{esc(ALT[slug])}"></button>')


# ------------------------------------------------------------------------------------ command menu
def command_index():
    items = [{"title": title_of(s), "group": "示例页", "hint": "打开", "href": f"{s}/index.html",
              "keywords": f"{s} {NAV[s]}"} for s in PAGES]
    body = json.dumps(items, ensure_ascii=False, indent=None).replace("</", "<\\/")
    return f'<script type="application/json" data-hs-command-index>{body}</script>'


# ------------------------------------------------------------------------------------ assemble
URL_ATTR = re.compile(r'(\s(?:href|src)=")([^"]*)(")')
SCHEME = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//|#)")


def rebase(url):
    """A link written relative to examples/hub/ → the same target, relative to examples/."""
    if not url or SCHEME.match(url):
        return url
    path, sep, frag = url.partition("#")
    target = os.path.normpath(os.path.join(HERE, path))
    return os.path.relpath(target, EX).replace(os.sep, "/") + (sep + frag if sep else "")


def render():
    src = SRC.read_text(encoding="utf-8")
    src, n = re.subn(r"\A<!doctype html>\n<!--.*?-->\n",
                     "<!doctype html>\n<!-- Generated by examples/hub/build.py from examples/hub/index.src.html; "
                     "edit those, not this file. -->\n", src, count=1, flags=re.S)
    if not n:
        fail("index.src.html must start with <!doctype html> and its source comment")
    src = URL_ATTR.sub(lambda m: m.group(1) + rebase(m.group(2)) + m.group(3), src)

    values = {
        "n_pages": len(D["pages"]) + 1, "n_others": len(D["pages"]), "n_decisions": len(D["decisions"]),
        "captured_iso": M["captured_at"], "captured_date": M["captured_at"][:10], "captured_hm": hm(M["captured_at"]),
        "chromium": M["tool"]["chromium"],
        "shot_w": M["viewports"]["desktop"]["width"], "shot_h": M["viewports"]["desktop"]["height"],
    }
    for s in PAGES:
        values[f"title:{s}"] = title_of(s)
        values[f"layouts:{s}"] = layouts_text(s)
    blocks = {"command-index": command_index()}
    for s in PAGES:
        blocks[f"shot:{s}"] = shot(s)
        blocks[f"status:{s}"] = status_html(s)

    used_v, used_b = set(), set()

    def val(m):
        if m.group(1) not in values:
            fail(f"unknown value {{{{{m.group(1)}}}}} in index.src.html")
        used_v.add(m.group(1))
        return esc(values[m.group(1)])

    def blk(m):
        if m.group(1) not in blocks:
            fail(f"unknown block <!--@{m.group(1)}--> in index.src.html")
        used_b.add(m.group(1))
        return blocks[m.group(1)]

    out = re.sub(r"\{\{([\w:-]+)\}\}", val, src)
    out = re.sub(r"<!--@([\w:-]+)-->", blk, out)
    unused = sorted((set(values) - used_v) | (set(blocks) - used_b))
    if unused:
        fail(f"values never used by index.src.html: {unused}")
    return out


# ------------------------------------------------------------------------------------ validate
def ids_in(src):
    return set(re.findall(r'\sid="([^"]+)"', src))


def validate(out):
    problems = []
    for leftover in ("{{", "}}", "<!--@"):
        if leftover in out:
            problems.append(f"leftover placeholder {leftover!r}")
    own_ids = ids_in(out)
    cache = {}
    for m in URL_ATTR.finditer(out):
        url = m.group(2)
        if not url or re.match(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)", url):
            continue
        path, _, frag = url.partition("#")
        if not path:
            if frag and frag not in own_ids:
                problems.append(f"#{frag}: no such id on the hub")
            continue
        target = (EX / path).resolve()
        if target == OUT.resolve():                       # the brand link points at this page itself
            if frag and frag not in own_ids:
                problems.append(f"{url}: no such id on the hub")
            continue
        if not target.exists():
            problems.append(f"{url}: {target} does not exist")
            continue
        if frag and target.suffix == ".html":
            if target not in cache:
                cache[target] = ids_in(target.read_text(encoding="utf-8"))
            if frag not in cache[target]:
                problems.append(f"{url}: no id=\"{frag}\" in {target.relative_to(EX)}")
    for img in re.findall(r"<img\b[^>]*>", out):
        if not re.search(r'\salt="[^"]+"', img):
            problems.append(f"image without alt text: {img[:80]}")
    for a in re.findall(r"<a\b[^>]*>(.*?)</a>", out, re.S):
        if re.search(r"(→|->)\s*$", re.sub(r"<[^>]+>", "", a)):
            problems.append(f"link text ends with an arrow: {a[:60]}")
    if problems:
        fail("validation failed:\n  " + "\n  ".join(problems))


def main():
    out = render()
    validate(out)
    if "--check" in sys.argv:
        current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if current != out:
            raise SystemExit("examples/index.html is out of date: run python3 examples/hub/build.py")
        print(f"ok: examples/index.html matches its sources ({len(PAGES)} pages, measure.json {M['captured_at']})")
        return
    OUT.write_text(out, encoding="utf-8")
    print(f"wrote examples/index.html ({len(out.encode('utf-8'))} bytes, {len(PAGES)} pages; "
          f"data.json {D['computed_at']}, measure.json {M['captured_at']})")


if __name__ == "__main__":
    main()
