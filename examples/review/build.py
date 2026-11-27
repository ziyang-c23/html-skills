"""Build examples/review/index.html from index.src.html + data.json + measure.json.

    python3 examples/review/compute.py        # repository facts      -> data.json
    node examples/review/capture.cjs          # screenshots, measures  -> media/, measure.json
    python3 examples/review/build.py          # this file             -> index.html
    python3 examples/review/build.py --check  # exit 1 if index.html differs from a fresh build; writes nothing
Run from the repository root; capture.cjs needs `(cd skills/html-style && npm ci && npx playwright install chromium)`.

Placeholders in index.src.html
    {{d.path|fmt}}   value from data.json         {{m.path|fmt}}   value from measure.json
    {{x.name|fmt}}   value derived below          <!--@name-->     generated block (BLOCKS)
    <!--@adr:D1:decision--> / <!--@adr:D1:rationale-->   philosophy.md §8, verbatim (Markdown → HTML)
    fmt: raw int f1 f2 f3 kb kb1 mb2 hm date pct pct1
Static SVG figures use the shared chart vocabulary (.ch-*, .hm-*) so they follow the theme; the page
script only enhances them. Nothing measured is typed by hand: numbers come from the two JSON files.
"""
import html
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath

HERE = Path(__file__).resolve().parent
D = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
M = json.loads((HERE / "measure.json").read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


def kb(n, digits=1):
    return f"{n / 1024:.{digits}f} KB"


def hm(iso):
    return datetime.fromisoformat(iso).strftime("%H:%M")


def date_of(iso):
    return datetime.fromisoformat(iso).strftime("%Y-%m-%d")


def fmt(v, spec="raw"):
    if spec == "int":
        return f"{int(round(v)):,}"
    if spec.startswith("f") and spec[1:].isdigit():
        return f"{v:.{int(spec[1:])}f}"
    if spec == "kb":
        return f"{v / 1024:.0f}"
    if spec == "kb1":
        return f"{v / 1024:.1f}"
    if spec == "mb2":
        return f"{v / 1024 / 1024:.2f}"
    if spec == "hm":
        return hm(v)
    if spec == "date":
        return date_of(v)
    if spec == "pct":
        return f"{v * 100:.0f}%"
    if spec == "pct1":
        return f"{v * 100:.1f}%"
    return str(v)


def md_inline(s, base="skills/html-style/references/design"):
    """The small Markdown subset used in philosophy.md table cells → HTML (links re-based to this page)."""
    out, pos = [], 0
    for m in re.finditer(r"`([^`]+)`|\*\*([^*]+)\*\*|\[([^\]]+)\]\(([^)]+)\)", s):
        out.append(esc(s[pos:m.start()]))
        if m.group(1):
            out.append(f"<code>{esc(m.group(1))}</code>")
        elif m.group(2):
            out.append(f"<strong>{esc(m.group(2))}</strong>")
        else:
            target = m.group(4)
            if not re.match(r"^[a-z]+:", target):
                # re-base a link written in <base>/ (inside html-style) onto this page, two levels below the skill
                # root; links that leave the skill (repository docs) keep their extra "../" segments
                parts, above = [], 0
                for seg in (PurePosixPath(base) / target).parts:
                    if seg == "..":
                        if parts:
                            parts.pop()
                        else:
                            above += 1
                    elif seg != ".":
                        parts.append(seg)
                target = "../../" + "../" * above + "/".join(parts)
            out.append(f'<a href="{esc(target)}">{esc(m.group(3))}</a>')
        pos = m.end()
    out.append(esc(s[pos:]))
    return "".join(out)


# ============================================================================ derived values
PAGES = D["pages"]
ORDER = D["page_order"]
MP = M["pages"]


def name_of(slug):
    p = PAGES[slug]
    return p["nav"] or (p["kicker"][0] if p["kicker"] else slug)


def doc_overflow(slug, w):
    o = MP.get(slug, {}).get("overflow", {}).get(str(w))
    return None if o is None else o["scrollWidth"] - o["clientWidth"]


def errors(slug):
    c = MP.get(slug, {}).get("console", {})
    return sum(len(v["errors"]) for v in c.values())


def axe_of(slug, scheme):
    a = MP.get(slug, {}).get("axe", {}).get(scheme)
    return None if a is None else a["violations"]


measured = [s for s in ORDER if s in MP]
axe_clean = [s for s in measured if axe_of(s, "light") == 0 and axe_of(s, "dark") == 0]
ovf_clean = [s for s in measured if doc_overflow(s, 1440) == 0 and doc_overflow(s, 390) == 0]
con_clean = [s for s in measured if errors(s) == 0]
orphans = {s: MP[s]["checks"]["lightboxOrphans"] for s in measured if MP[s]["checks"]["lightboxOrphans"]}
css_t, js_t = D["css"]["total"], D["js"]["total"]
shared = D["shared"]
jmin, jmax = shared["jaccard_min"], shared["jaccard_max"]
layouts_used = sorted({l for s in ORDER for l in PAGES[s]["layouts"]}, key=lambda c: int(c[1:]))
media_files = sorted(p for p in (HERE / "media").glob("*.webp"))
media_bytes = sum(p.stat().st_size for p in media_files)
page_traits = {s: MP[s]["traits"] for s in measured if "traits" in MP[s]}
STACK = D["stack"]


def tsum(t, k):
    return sum(v[k] for v in t.values())


X = {
    "n_pages": len(ORDER), "n_measured": len(measured),
    "types": "、".join(dict.fromkeys(PAGES[s]["kicker"][0] for s in ORDER if PAGES[s]["kicker"])),
    "core": len(shared["core"]), "union": D["classes_used_anywhere"], "rest": D["classes_used_anywhere"] - len(shared["core"]),
    "defined": D["classes_defined"], "coverage": D["classes_used_anywhere"] / D["classes_defined"],
    "only_one": shared["only_one_page"],
    "jmean": shared["jaccard_mean"], "jmin": jmin[1], "jmax": jmax[1],
    "jmin_pair": "与".join(name_of(s) for s in jmin[0].split("|")), "jmax_pair": "与".join(name_of(s) for s in jmax[0].split("|")),
    "axe_clean": len(axe_clean), "ovf_clean": len(ovf_clean), "con_clean": len(con_clean),
    "axe_total": sum((axe_of(s, "light") or 0) + (axe_of(s, "dark") or 0) for s in measured),
    "gzip_total": css_t["gzip"] + js_t["gzip"],
    "captured": M["captured_at"], "computed": D["computed_at"],
    "chromium": M["tool"]["chromium"], "axe_version": M["tool"]["axe_core"], "playwright": M["tool"]["playwright"],
    "media_kb": media_bytes, "media_n": len(media_files), "media_budget": 1.5 * 1024 * 1024,
    "orphans_flagship": orphans.get("flagship", 0),
    "layouts_used": "、".join(layouts_used),
    "caps": tsum(page_traits, "capsLabels"), "dots": tsum(page_traits, "dotMeta"), "arrows": tsum(page_traits, "arrowLinks"),
    "mono_tutorial": page_traits.get("tutorial", {}).get("monoSmall", 0),
    "mono_total": tsum(page_traits, "monoSmall"),
    "drift_faint_fixed": sum(1 for r in D["drift"]["faint_listed_in_color_md"] if r["now"] and r["now"] != "--color-text-faint"),
    "drift_faint_listed": len(D["drift"]["faint_listed_in_color_md"]),
    "tokens_md_missing": len(D["drift"]["tokens_md_missing"]), "notice_missing": len(D["drift"]["notice_missing"]),
    "scripts_n": len(D["repo_checks"]["scripts"]), "tests_n": len(D["repo_checks"]["tests"]),
    "lit_n": sum(1 for k in M["media"] if k.endswith("-lit")),
    "contrast_rows": D["contrast"]["rows_checked"], "contrast_maxdiff": D["contrast"]["max_diff"],
    "fonts_kb": D["fonts"]["bytes"],
    "repo_files": D["inventory"]["repo"]["files"], "repo_bytes": D["inventory"]["repo"]["bytes"],
    "layers_n": len(STACK["order"]), "imports_n": STACK["imports"], "last_layer": len(STACK["order"]) - 1,
    "stack_total": sum(l["bytes"] for l in STACK["layers"]), "modules_n": len(STACK["js"]) - 1,
    "registry_n": len(D["js"]["registry"]),
    "gap_docs": len(D["gaps"]["files"]),
    "nav_min": min(PAGES[s]["by_family"]["navigation"] for s in ORDER),
    "max_share": max(PAGES[s]["classes_used"] for s in ORDER) / D["classes_defined"],
    "max_share_page": name_of(max(ORDER, key=lambda s: PAGES[s]["classes_used"])),
    "leaks": len(D["tokens"]["primitive_leaks"]),
}
X["review_layouts"] = "L2、L7、L8、L9、L10"   # replaced by the measured list after the first pass (see build())


def lookup(path):
    root, *rest = path.split(".")
    cur = {"d": D, "m": M, "x": X}[root]
    for k in rest:
        cur = cur[int(k)] if isinstance(cur, list) else cur[k]
    return cur


# ============================================================================ figures
FAM = D["families"]
CLASS_FAMILY = {c: k for k, cs in D["family_classes"].items() for c in cs}


def heat_level(v, vmax):
    if not v:
        return 0
    return max(1, min(7, 1 + int((v - 1) / max(1, vmax - 1) * 6.999)))


def heatmap_svg(rows):
    """rows: [(label, {family: count})]. Cells carry a surface chip so every count stays ≥ 4.5:1."""
    cw, ch, lw, top = 58, 34, 100, 46
    w = lw + cw * len(FAM) + 4
    h = top + ch * len(rows) + 8
    vmax = max(max(r[1].values()) for r in rows)
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="hm-title hm-desc">',
         '<title id="hm-title">每个示例页用到的组件类，按家族统计</title>',
         f'<desc id="hm-desc">{len(rows)} 行页面 × {len(FAM)} 列组件家族；格内数字是该页用到的、由该家族 CSS 文件定义的不同类名个数，颜色越深数量越多。同样的数字见下方数据表。</desc>']
    for j, f in enumerate(FAM):
        x = lw + j * cw + cw / 2
        p.append(f'<text class="ch-tick" x="{x:.1f}" y="{top - 26}" text-anchor="middle">{esc(f["label"])}</text>')
        p.append(f'<text class="ch-tick" x="{x:.1f}" y="{top - 10}" text-anchor="middle">{f["defined"]}</text>')
    p.append(f'<text class="ch-tick" x="{lw - 10}" y="{top - 10}" text-anchor="end">定义</text>')
    for i, (label, counts) in enumerate(rows):
        y = top + i * ch
        p.append(f'<text class="ch-tick ch-tick--lg" x="{lw - 10}" y="{y + ch / 2:.1f}" text-anchor="end" dominant-baseline="middle">{esc(label)}</text>')
        for j, f in enumerate(FAM):
            v = counts.get(f["key"], 0)
            x = lw + j * cw
            lvl = heat_level(v, vmax)
            if lvl:
                p.append(f'<rect class="hm-cell hm-{lvl}" x="{x + 1}" y="{y + 1}" width="{cw - 2}" height="{ch - 2}" rx="3"><title>{esc(label)} · {esc(f["label"])}：{v} 个类</title></rect>')
                p.append(f'<rect class="rv-chip" x="{x + cw / 2 - 14}" y="{y + ch / 2 - 9}" width="28" height="18" rx="4"/>')
                p.append(f'<text class="hm-label hm-label--light" x="{x + cw / 2:.1f}" y="{y + ch / 2:.1f}" text-anchor="middle" dominant-baseline="central">{v}</text>')
            else:
                p.append(f'<rect class="rv-empty" x="{x + 3}" y="{y + 3}" width="{cw - 6}" height="{ch - 6}" rx="3"/>')
                p.append(f'<text class="ch-tick" x="{x + cw / 2:.1f}" y="{y + ch / 2:.1f}" text-anchor="middle" dominant-baseline="central">0</text>')
    p.append("</svg>")
    return "".join(p), vmax


def heat_rows(review_counts=None):
    rows = [(name_of(s), PAGES[s]["by_family"]) for s in ORDER]
    if review_counts is not None:
        rows.append(("本页", review_counts))
    return rows


def heat_table(rows):
    head = "".join(f'<th scope="col" class="hs-num">{esc(f["label"])}</th>' for f in FAM)
    body = []
    for label, counts in rows:
        cells = "".join(f'<td class="hs-num">{counts.get(f["key"], 0)}</td>' for f in FAM)
        body.append(f'<tr><th scope="row">{esc(label)}</th>{cells}<td class="hs-num">{sum(counts.values())}</td></tr>')
    defined = "".join(f'<td class="hs-num">{f["defined"]}</td>' for f in FAM)
    used = "".join(f'<td class="hs-num">{f["used_anywhere"]}</td>' for f in FAM)
    return (f'<thead><tr><th scope="col">页面</th>{head}<th scope="col" class="hs-num">合计</th></tr></thead><tbody>{"".join(body)}</tbody>'
            f'<tfoot><tr><th scope="row">家族定义的类</th>{defined}<td class="hs-num">{D["classes_defined"]}</td></tr>'
            f'<tr><th scope="row">至少一个示例页用到</th>{used}<td class="hs-num">{D["classes_used_anywhere"]}</td></tr></tfoot>')


def statbar(rows, label, fmt_value, color=None):
    """rows: [(name, value, fraction)]"""
    out = [f'<div class="hs-statbar" role="list" aria-label="{esc(label)}">']
    for name, value, frac in rows:
        style = f"--hs-value: {frac:.4f}" + (f"; --hs-bar-color: {color}" if color else "")
        out.append(f'<div class="hs-statbar__row" role="listitem"><span>{name}</span><span class="hs-statbar__track"><span class="hs-statbar__fill" style="{style}"></span></span><span class="hs-statbar__value">{fmt_value(value)}</span></div>')
    out.append("</div>")
    return "".join(out)


def css_statbar():
    files = sorted(D["css"]["files"], key=lambda f: -f["bytes"])
    total = css_t["bytes"]
    top, rest = files[:7], files[7:]
    rows = [(esc(f["path"].rsplit("/", 1)[-1].replace(".css", "")), f["bytes"], f["bytes"] / total) for f in top]
    rest_b = sum(f["bytes"] for f in rest)
    rows.append((f"其余 {len(rest)} 个", rest_b, rest_b / total))
    return statbar(rows, "样式文件体积占比", lambda v: kb(v))


def js_statbar():
    files = sorted(D["js"]["files"], key=lambda f: -f["bytes"])
    total = js_t["bytes"]
    rows = [("核心" if f["path"].endswith("html-style.js") else esc(f["path"].rsplit("/", 1)[-1].replace("hs-", "").replace(".js", "")), f["bytes"], f["bytes"] / total) for f in files]
    return statbar(rows, "脚本文件体积占比", lambda v: kb(v), "var(--color-data-2)")


def gaps_statbar():
    files = sorted(D["gaps"]["files"], key=lambda g: (-g["items"], g["path"]))
    vmax = max(g["items"] for g in files)
    def short_doc(path):
        p = path.removeprefix("skills/html-style/references/").removeprefix("skills/html-style/")
        folder, name = (p.split("/", 1) + [""])[:2] if "/" in p else ("", p)
        label = {"components": "组件", "design": "系统", "tests": "测试"}.get(folder, folder)
        return f"{label} {name.replace('.md', '')}" if label else name.replace(".md", "")
    rows = [(f'<a href="../../{esc(g["path"])}">{esc(short_doc(g["path"]))}</a>', g["items"], g["items"] / vmax) for g in files]
    return statbar(rows, "每份文档记录的已知缺口条目数", lambda v: f"{v} 条", "var(--color-warning)")


def classes_statbar():
    rows = [(esc(name_of(s)), PAGES[s]["classes_used"], PAGES[s]["classes_used"] / D["classes_defined"]) for s in ORDER]
    return statbar(rows, "每页用到的组件类（占全部定义的比例）", lambda v: f"{v}")


# ---------------------------------------------------------------------------- media blocks
def media(key):
    return M["media"].get(key)


def img_tag(key, alt, cls="", lazy=False):
    m = media(key)
    if not m:
        return ""
    return (f'<img{(" class=" + chr(34) + cls + chr(34)) if cls else ""} src="{esc(m["file"])}" width="{m["width"]}" height="{m["height"]}" '
            f'alt="{esc(alt)}"{" loading=" + chr(34) + "lazy" + chr(34) if lazy else ""}>')


ALT = {
    "flagship": "温度页首屏：左侧是栏目“可操作的随笔”、超大的展示标题“温度”、副标题、衬线导语和元信息；右侧是一块夜色发光板，里面有六根概率柱、温度滑块、三个读数和三个预设按钮。",
    "essay": "随笔页首屏：居中的大号标题“把论文读成地图”，下面是衬线导语、作者与日期、阅读深度切换，再往下是一张等高线风格的论证地图。",
    "paper-notes": "论文笔记页首屏：左侧是目录栏，中间是论文标题 Adam: A Method for Stochastic Optimization、作者、衬线导语与笔记元信息，右侧边栏列出出处、版本与后续工作，下方是 TL;DR 速览与论证主线。",
    "tutorial": "教程页首屏：左侧是目录栏，中间是标题“从零写一个字节级 BPE 分词器”、导语和四项元信息，下面是一块夜色的分词面板，显示切分后的彩色 token。",
    "interaction-lab": "交互实验室首屏：左侧是标题“状态写在属性里，焦点总有去处”和导语，右侧是一块名为“状态探针”的夜色面板，里面有一个按钮示例和四个属性开关。",
    "motion-lab": "动效实验台首屏：左侧是大号标题“动效实验台”、副标题与导语，右侧是一块夜色面板，逐行列出系统偏好、站内覆盖、生效状态和环境动效。",
    "stress": "压力测试页首屏：眉题“压力测试 / 设计系统的边界条件”与标题“把最难排的真实内容交给 html-style，逐项记下它的表现”，下面是导语与元信息。",
}
ALT_MOBILE = "{name}页在 390 像素宽的手机视口下的首屏：页头收成品牌和三个图标按钮，标题与导语改为单列。"


def caption_time(key):
    return "capture.cjs 于 " + hm(M["captured_at"]) + " 捕获"


def facts(slug):
    p, mp = PAGES[slug], MP.get(slug, {})
    lay = "、".join(p["layouts"]) or "无"
    rows = [("内容", esc(p["kicker"][0] if p["kicker"] else "—")), ("构图", lay), ("组件类", str(p["classes_used"]))]
    if mp:
        rows.append(("axe 浅 / 深", f'{axe_of(slug, "light")} / {axe_of(slug, "dark")}'))
    return '<dl class="hs-meta">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows) + "</dl>"


def piece(slug, span, offset=None):
    key = f"{slug}-1440"
    if not media(key):
        return ""
    p = PAGES[slug]
    off = f' data-offset="{offset}"' if offset else ""
    return (f'<figure class="rv-piece" data-span="{span}"{off}>'
            f'<button class="hs-thumb rv-shot" type="button" data-caption="{esc(p["title"])}：首屏截图，1440×900，浅色。{caption_time(key)}。">'
            f'{img_tag(key, ALT.get(slug, p["title"] + "的首屏截图"))}</button>'
            f'<figcaption class="rv-label"><p class="rv-label__title"><a href="../{slug}/index.html">{esc(p["title"])}</a></p>{facts(slug)}'
            f'<p class="hs-source">截图：1440×900，浅色，{caption_time(key)}</p></figcaption></figure>')


CORE = set(shared["core"])


def core_phrase():
    """Name only the parts the measured core really contains."""
    parts = []
    if {"hs-header", "hs-footer"} <= CORE:
        parts.append("页头与页脚")
    if "hs-brand" in CORE:
        parts.append("品牌")
    if "hs-toggle" in CORE or "hs-command-trigger" in CORE:
        parts.append("查找与开关")
    extra = [n for c, n in (("hs-kicker", "栏目"), ("hs-dek", "导语"), ("hs-title", "标题"), ("hs-meta", "元信息")) if c in CORE]
    text = "、".join(parts) or "少数几个部件"
    return text + ("，加上" + "和".join(extra) if extra else "")


def presence_sentence():
    pr = shared["presence"]
    n = len(ORDER)
    names = {"hs-kicker": "栏目 <code>.hs-kicker</code>", "hs-dek": "导语 <code>.hs-dek</code>", "hs-title": "标题 <code>.hs-title</code>",
             "hs-meta": "元信息 <code>.hs-meta</code>", "hs-pager": "上一篇 / 下一篇 <code>.hs-pager</code>", "hs-toc": "目录 <code>.hs-toc</code>"}
    full = [names[c] for c in ("hs-kicker", "hs-dek", "hs-title", "hs-meta") if len(pr[c]) == n]
    part = [f"{names[c]}只有 {len(pr[c])} 页" for c in ("hs-title", "hs-meta", "hs-toc", "hs-pager") if 0 < len(pr[c]) < n]
    out = ""
    if full:
        out += "、".join(full) + f"在全部 {n} 页都有"
    if part:
        out += ("；" if out else "") + "、".join(part) + "在用，其余页面在 <code>@layer page</code> 里自己排，或者没有这一部分"
    return out + "。"


def poster():
    return (f'<div class="hs-poster rv-poster" data-span="5">'
            f'<p class="hs-poster__big">{len(shared["core"])}</p>'
            f'<p class="hs-poster__caption">个类出现在全部 {len(ORDER)} 个示例页里：{core_phrase()}。其余 {X["rest"]} 个类按内容各取所需。</p></div>')


def compare_piece(slug, span):
    a, b = media(f"{slug}-1440"), media(f"{slug}-1440-dark")
    if not (a and b):
        return ""
    alt = ALT.get(slug, "")
    return (f'<figure class="rv-piece" data-span="{span}">'
            f'<div class="hs-compare-media" data-hs="compare" data-label-a="浅色" data-label-b="深色">'
            f'{img_tag(slug + "-1440-dark", "深色主题下的" + alt)}'
            f'<div class="hs-compare-media__top">{img_tag(slug + "-1440", "浅色主题下的" + alt)}</div>'
            f'<div class="hs-compare-media__divider" aria-hidden="true"></div>'
            f'<span class="hs-compare-media__tag" data-side="a">浅色</span><span class="hs-compare-media__tag" data-side="b">深色</span>'
            f'<input type="range" min="0" max="100" value="50" aria-label="对比分界：左侧浅色主题，右侧深色主题"></div>'
            f'<figcaption class="rv-label"><p class="rv-label__title"><a href="../{slug}/index.html">{esc(PAGES[slug]["title"])}</a>：浅色与深色</p>'
            f'<p>同一视口、同一时刻的两张截图。拖动分界线或聚焦后用方向键比较：画布、纸面和文字整体换了一套值，夜色的分词面板几乎不变，因为它本来就是 <code>color-scheme: dark</code> 的发光板。{caption_time("")}。</p></figcaption></figure>')


def carousel_piece(span):
    items = []
    for s in ORDER:
        key = f"{s}-390"
        if not media(key):
            continue
        o = doc_overflow(s, 390)
        note = "没有横向溢出" if o == 0 else f"横向溢出 {o} px"
        items.append(f'<figure><button class="hs-thumb rv-phone" type="button" data-caption="{esc(PAGES[s]["title"])}：390×844 视口首屏。{caption_time(key)}，{note}。">'
                     f'{img_tag(key, ALT_MOBILE.format(name=name_of(s)))}</button><figcaption>{esc(name_of(s))}：{note}</figcaption></figure>')
    n = len(items)
    return (f'<figure class="rv-piece" data-span="{span}">'
            f'<section class="hs-carousel" data-hs="carousel" aria-label="390 像素宽的首屏截图">'
            f'<div class="hs-carousel__track">{"".join(items)}</div>'
            f'<div class="hs-carousel__nav"><button class="hs-icon-button" type="button" data-hs-prev aria-label="上一张"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m15 6-6 6 6 6"/></svg></button>'
            f'<button class="hs-icon-button" type="button" data-hs-next aria-label="下一张"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg></button>'
            f'<span class="hs-carousel__status">1 / {n}</span></div></section>'
            f'<figcaption class="rv-label"><p class="rv-label__title">手机宽度</p><p>{n} 个页面在 390×844 视口下的首屏，其中 {sum(1 for s in measured if doc_overflow(s, 390) == 0)} 个没有横向溢出。可以横向滑动或用按钮翻页。</p>'
            f'<p class="hs-source">截图：390×844，浅色，{caption_time("")}</p></figcaption></figure>')


def exhibit():
    """Rows of the wall always add up to 12 columns (no offsets): poster + lead piece, then pairs,
    one row of three when the count is odd, then the light/dark compare beside the phone carousel."""
    wall_pages = [s for s in ORDER if s not in ("flagship", "tutorial") and media(f"{s}-1440")]
    rows = [[poster()] + ([piece(wall_pages[0], 7)] if wall_pages else [])]
    rest = wall_pages[1:]
    pairs = [(5, 7), (7, 5), (6, 6)]
    body = []
    if len(rest) % 2 and len(rest) >= 3:
        body.append([piece(s, 4) for s in rest[:3]])
        rest = rest[3:]
    k = 0
    while len(rest) >= 2:
        a, b = pairs[k % len(pairs)]
        body.append([piece(rest[0], a), piece(rest[1], b)])
        rest, k = rest[2:], k + 1
    if rest:
        body.append([piece(rest[0], 12)])
    rows += body[:1] + [[compare_piece("tutorial", 8), carousel_piece(4)]] + body[1:]
    return "".join(i for r in rows for i in r if i)


def anatomy():
    b = MP.get("flagship", {}).get("boxes")
    if not b or not media("flagship-1440"):
        return ""
    head = b["nav"]["y"] + b["nav"]["h"]
    notes = [
        (b["kicker"]["x"], max(head + 3, b["kicker"]["y"] - 11), "栏目与展示标题：Outfit 拉丁字形加系统黑体，全页只出现一次"),
        (b["meta"]["x"], b["meta"]["y"] + b["meta"]["h"] + 2.5, "导语是 Newsreader 衬线声部；元信息写成 dl，而不是用点隔开的一串字"),
        (b["instrument"]["x"] + 2, max(head + 2, b["instrument"]["y"] - 9.5), "发光板：夜色只给可以操作的仪器"),
    ]
    spans = "".join(f'<p class="hs-annot" aria-hidden="true" style="inset-inline-start: {x:.1f}%; inset-block-start: {y:.1f}%">{esc(t)}</p>' for x, y, t in notes)
    return (f'<figure class="hs-fullmedia hs-lane-full rv-anatomy-fig" id="fig-anatomy">'
            f'<div class="rv-anatomy">{img_tag("flagship-1440", ALT["flagship"], lazy=False)}{spans}</div>'
            f'<figcaption><span class="hs-label">图 4</span>旗舰页“温度”的首屏，这套系统最完整的一张脸。图上三处标注：{"；".join(t for _, _, t in notes)}。标注的位置由 capture.cjs 在截图时量出的元素边框换算而来。<span class="hs-source">截图：1440×900，浅色，{caption_time("")}（Chromium {esc(X["chromium"])}）。</span></figcaption></figure>')


def masonry():
    out = []
    for s in ORDER:
        m = media(f"{s}-lit")
        if not m:
            continue
        title = m.get("plate_title") or ""
        out.append(f'<figure><button class="hs-thumb rv-lit" type="button" data-caption="{esc(name_of(s))}：{esc(title)}。{caption_time("")}。">'
                   f'{img_tag(s + "-lit", f"{name_of(s)}页的发光板“{title}”：夜色底上的控件与读数。")}</button>'
                   f'<figcaption><a href="../{s}/index.html">{esc(name_of(s))}</a>：{esc(title)}</figcaption></figure>')
    return "".join(out)


# ---------------------------------------------------------------------------- dashboard
def yesno(v, ok_text, bad_fmt):
    return f'<span class="hs-yes">{ok_text}</span>' if v == 0 else f'<span class="hs-no">{bad_fmt.format(v)}</span>'


def dash_rows():
    out = []
    for s in ORDER:
        if s not in MP:
            out.append(f'<tr><th scope="row">{esc(name_of(s))}</th><td colspan="7">本次捕获之后才出现，下次重跑时测量</td></tr>')
            continue
        c = MP[s]["checks"]
        o1, o3 = doc_overflow(s, 1440), doc_overflow(s, 390)
        err = errors(s)
        out.append(f'<tr><th scope="row"><a href="../{s}/index.html">{esc(name_of(s))}</a></th>'
                   f'<td class="hs-num">{o1}</td><td class="hs-num">{o3}</td><td class="hs-num">{err}</td>'
                   f'<td class="hs-num">{axe_of(s, "light")}</td><td class="hs-num">{axe_of(s, "dark")}</td>'
                   f'<td class="hs-num">{c["hsReady"]} / {c["hsElements"]}</td><td class="hs-num">{c["lightboxOrphans"]}</td></tr>')
    return "".join(out)


def dash_notes():
    notes = []
    for s in measured:
        o = MP[s]["overflow"]
        for w in ("1440", "390"):
            d = o[w]["scrollWidth"] - o[w]["clientWidth"]
            if d > 0:
                ex = f'，例如 <code>{esc(o[w]["sample"][0].split(" ")[0])}</code>' if o[w]["sample"] else ""
                notes.append(f'{esc(name_of(s))}在 {w} 宽度下页面宽出 {d} px{ex}')
        for e in MP[s]["console"].get("1440", {}).get("failed", [])[:1]:
            notes.append(f'{esc(name_of(s))}请求的 <code>{esc(e.split("/")[-1])}</code> 不存在')
        for r in MP[s]["axe"]["light"]["rules"][:2] + MP[s]["axe"]["dark"]["rules"][:2]:
            notes.append(f'{esc(name_of(s))}：axe 规则 <code>{esc(r["id"])}</code>（{r["nodes"]} 处）')
    if orphans:
        notes.append("灯箱孤儿指带放大触发器、却不在任何 <code>data-hs=\"lightbox\"</code> 作用域里的元素：" + "、".join(f"{esc(name_of(s))} {n} 个" for s, n in orphans.items()))
    return ("<ul>" + "".join(f"<li>{n}</li>" for n in notes) + "</ul>") if notes else "<p>本次捕获没有需要说明的异常。</p>"


def core_list():
    return "".join(f"<li><code>{esc(c)}</code></li>" for c in shared["core"])


# ---------------------------------------------------------------------------- contrast
RES = D["contrast"]["resolved"]
CT = D["contrast"]


def short(tok):
    return tok.replace("--color-", "")


def contrast_options(kind, default):
    return "".join(f'<option value="{esc(t)}"{" selected" if t == default else ""}>{esc(short(t))}</option>' for t in CT["explorer"][kind])


def verdict_badge(ok):
    return '<span class="hs-badge" data-tone="success">达到</span>' if ok else '<span class="hs-badge" data-tone="danger">不足</span>'


def contrast_rows():
    out = []
    for r in CT["table"]:
        l, d = r["light"], r["dark"]
        def cell(v):
            mark = "" if v >= 4.5 else (' <span class="rv-flag">仅大字</span>' if v >= 3 else ' <span class="rv-flag">不足 3</span>')
            return f'<td class="hs-num" data-value="{v:.2f}">{v:.2f}{mark}</td>'
        out.append(f'<tr><th scope="row"><code>{esc(short(r["fg"]))}</code></th><td><code>{esc(short(r["bg"]))}</code></td>{cell(l)}{cell(d)}</tr>')
    return "".join(out)


def pair_static(fg, bg, scheme):
    for r in CT["table"]:
        if r["fg"] == fg and r["bg"] == bg:
            return r[scheme]
    return None


X["default_ratio"] = pair_static("--color-text", "--color-surface", "light")
X["default_fg_hex"] = RES["--color-text"]["light"]
X["default_bg_hex"] = RES["--color-surface"]["light"]
X["media_low"] = round(X["media_budget"] * 0.75)
X["media_high"] = round(X["media_budget"] * 0.9)
X["media_budget"] = round(X["media_budget"])
X["fonts_n"] = len(D["fonts"]["files"])


# ---------------------------------------------------------------------------- layer stack (L10)
LAYER_LABEL = {"tokens": "Token", "reset": "重置", "base": "基础排印", "layout": "布局", "components": "组件",
               "patterns": "组合模式", "motion": "动效", "page": "页面层", "utilities": "工具类", "print": "打印"}
LAYERS = STACK["layers"]
FRAMES = len(LAYERS)


def stack_svg(upto=None, small=False, ident="rv-stack"):
    """A horizontal stack: one band per cascade layer, width ∝ bytes (page layer drawn as a thin
    marker because its size depends on the page). `upto` greys out the layers not yet applied."""
    w = 720
    lw = 0 if small else 96
    top, rh = (18, 22) if small else (30, 30)
    h = top + rh * len(LAYERS) + (6 if small else 26)
    x0, x1 = lw + 10, w - (16 if small else 96)   # room for the size label after the longest bar
    vmax = max(l["bytes"] for l in LAYERS) or 1
    attrs = f' id="{ident}"' if not small else ""
    label = "" if small else ' role="img" aria-labelledby="stack-title stack-desc"'
    p = [f'<svg viewBox="0 0 {w} {h}"{label}{attrs} class="rv-stack">']
    if not small:
        p.append('<title id="stack-title">一页样式按层叠层的顺序装配：每层的字节数</title>')
        total = sum(l["bytes"] for l in LAYERS)
        p.append(f'<desc id="stack-desc">{len(LAYERS)} 个层叠层，自上而下依次生效；条长与该层样式的字节数成正比，合计 {kb(total)}。页面层由每页自己的样式决定，这里只标位置。</desc>')
    for i, l in enumerate(LAYERS):
        y = top + i * rh
        on = upto is None or i <= upto
        width = 4 if l["name"] == "page" else max(4, (x1 - x0) * l["bytes"] / vmax)
        cls = "ch-bar ch-s1" if on else "ch-bar rv-off"
        if not small:
            p.append(f'<text class="ch-tick" x="{lw}" y="{y + rh / 2:.1f}" text-anchor="end" dominant-baseline="middle">{esc(LAYER_LABEL.get(l["name"], l["name"]))}</text>')
        p.append(f'<rect class="{cls}" x="{x0}" y="{y + 5:.1f}" width="{width:.1f}" height="{rh - 10}" rx="3" data-i="{i}"/>')
        if not small:
            val = "每页自定" if l["name"] == "page" else kb(l["bytes"])
            p.append(f'<text class="ch-label" x="{x0 + width + 8:.1f}" y="{y + rh / 2:.1f}" dominant-baseline="middle" data-i="{i}">{esc(val)}</text>')
    if upto is not None and small:
        p.append(f'<text class="ch-label" x="{x0}" y="{top - 6}">第 {upto + 1} 层：{esc(LAYER_LABEL.get(LAYERS[upto]["name"], LAYERS[upto]["name"]))}</text>')
    p.append("</svg>")
    return "".join(p)


def stack_items():
    out = []
    for i, l in enumerate(LAYERS):
        name = LAYER_LABEL.get(l["name"], l["name"])
        if l["name"] == "page":
            n = len(STACK["page_layer_blocks"])
            body = f'{esc(l["note"])}。{n} 个示例页各有一个这样的块；它排在组件之后、工具类之前，所以页面能覆盖组件的默认外观，却改不动工具类与打印。'
            size = "每页自定"
        else:
            files = "、".join(f'<code>{esc(f["path"].split("/")[-1])}</code>' for f in l["files"])
            body = (f'{esc(l["note"])}。{len(l["files"])} 个文件（{files}），{kb(l["bytes"])}，gzip 后 {kb(l["gzip"])}；'
                    f'{l["rules"]} 条规则' + (f'，{l["classes"]} 个 <code>hs-</code> 类' if l["classes"] else '') + '。')
            size = kb(l["bytes"], 0)
        major = ' data-major' if l["name"] in ("tokens", "components", "page") else ''
        out.append(f'<li{major}><span class="hs-timeline__date">第 {i + 1} 层</span><div>'
                   f'<p class="hs-timeline__title">{esc(name)} <code>@layer {esc(l["name"])}</code></p>'
                   f'<p class="hs-timeline__body">{body}</p>'
                   f'<p class="rv-jump" hidden><button class="hs-button hs-button--quiet hs-button--small" type="button" data-rv-frame="{i}">回放到这一层</button></p></div></li>')
    return "".join(out)


def storyboard():
    keys = [0, LAYER_NAMES.index("layout"), LAYER_NAMES.index("components"), len(LAYERS) - 1]
    out = []
    for i in keys:
        l = LAYERS[i]
        cum = sum(x["bytes"] for x in LAYERS[:i + 1])
        out.append(f'<li><div class="hs-storyboard__frame" data-hs-fit-scope>{stack_svg(upto=i, small=True)}</div>'
                   f'<span>到第 {i + 1} 层（{esc(LAYER_LABEL.get(l["name"], l["name"]))}）为止，已装配 {kb(cum)} 样式</span></li>')
    return "".join(out)


LAYER_NAMES = [l["name"] for l in LAYERS]


def js_line():
    mods = [j for j in STACK["js"] if not j["path"].endswith("/html-style.js")]
    return "、".join(f'<code>{esc(j["path"].split("/")[-1])}</code>（{len(j["registers"])} 个挂载名）' for j in mods)


# ---------------------------------------------------------------------------- traits, gaps, next
def mono_sentence():
    total = X["mono_total"]
    if not total:
        return "capture.cjs 按同一规则数小号等宽文字，各示例页一处也没有。"
    by_page = sorted(((s, t["monoSmall"], t.get("monoClasses", {})) for s, t in page_traits.items() if t["monoSmall"]), key=lambda x: -x[1])
    parts = []
    for s_, n, classes in by_page[:3]:
        top = sorted(classes.items(), key=lambda kv: -kv[1])[:2]
        where = "、".join(f"<code>{esc(k)}</code>" for k, _ in top)
        parts.append(f"{esc(name_of(s_))}页 {n} 处" + (f"（多在 {where}）" if where else ""))
    return f"capture.cjs 按同一规则数小号等宽文字，各示例页合计 {total} 处：" + "，".join(parts) + "。教程页那些是分词器里的十六进制字节与 Python repr，属于机器值而不是标签。"


def traits_phrase():
    n = len(page_traits)
    if X["caps"] == 0 and X["dots"] == 0 and X["arrows"] == 0:
        return f"capture.cjs 在 {n} 个示例页的可见文字里数模板痕迹：字距拉开的全大写标签、“A · B · C”式的元数据串、链接后追加的箭头，结果都是 0。"
    return f"capture.cjs 在 {n} 个示例页的可见文字里数模板痕迹：全大写标签 {X['caps']} 处、点分元数据串 {X['dots']} 处、链接后的箭头 {X['arrows']} 处。"


def traits_rows():
    out = []
    for s, tr in page_traits.items():
        out.append(f'<tr><th scope="row">{esc(name_of(s))}</th><td class="hs-num">{tr["capsLabels"]}</td><td class="hs-num">{tr["dotMeta"]}</td>'
                   f'<td class="hs-num">{tr["monoSmall"]}</td><td class="hs-num">{tr["arrowLinks"]}</td></tr>')
    return "".join(out)


def case_status(key):
    c = D["case_sources"].get(key)
    if not c:
        return ""
    href = f'../../skills/html-style/{c["path"]}'
    if c["present"]:
        return f'<a href="{esc(href)}"><code>{esc(c["path"])}</code></a> 有对应说明'
    return f'<a href="{esc(href)}"><code>{esc(c["path"])}</code></a> 中对应说明已变更，请以文档为准'


def breakpoints_note():
    got, doc = D["css"]["breakpoints"], D["css"]["breakpoints_doc"]
    if got == doc:
        return "与 layout.md §5 规定的五个宽度完全一致"
    return "layout.md §5 规定的是 " + " / ".join(map(str, doc)) + "，两者不一致"


def case_lightbox():
    n = X["orphans_flagship"]
    if n:
        return f"本次捕获在这一页数到 {n} 个这样的孤儿，其余页面为 0。"
    return "本次捕获数到 0 个孤儿触发器：所有放大触发器都在合法的 <code>data-hs=\"lightbox\"</code> 作用域内。"


def drift_count():
    return sum(1 for v in (X["tokens_md_missing"], X["drift_faint_fixed"], X["notice_missing"]) if v)


def case_drift():
    parts = []
    t = D["tokens"]
    if X["tokens_md_missing"]:
        names = "、".join(f"<code>{esc(n)}</code>" for n in D["drift"]["tokens_md_missing"][:3])
        parts.append(f'tokens.css 里有 {t["semantic"]} 个语义 token，tokens.md 的目录只数到 {t["md_catalogue_total"]} 个，{X["tokens_md_missing"]} 个新 token（如 {names}）还没有写进去')
    if X["drift_faint_fixed"]:
        which = f'这 {X["drift_faint_fixed"]} 个都' if X["drift_faint_fixed"] == X["drift_faint_listed"] else f'其中 {X["drift_faint_fixed"]} 个'
        parts.append(f'color.md §10 第 1 条说 {X["drift_faint_listed"]} 个必读文字的选择器还在用 <code>--color-text-faint</code>，代码里{which}已经改成 <code>--color-text-muted</code>')
    if X["notice_missing"]:
        parts.append(f'NOTICE.md 指向的 {X["notice_missing"]} 份字体许可文件已经改名，新的 {len(D["fonts"]["licenses"])} 份它没有列出')
    if not parts:
        return "本次运行没有发现文档与代码的对不上之处。"
    return "；".join(parts) + "。"


def case_check():
    if X["scripts_n"] == 0:
        return (f'tokens.css 的头注释说四条规则“由 <code>scripts/check.py</code> 强制”，但 <code>scripts/</code> 里现在有 0 个文件，<code>tests/</code> 里有 {X["tests_n"]} 个。'
                f'没有检查，上一个案例里的漂移只能靠人碰巧发现。本页的 compute.py 已经顺手做了其中三件事——原语泄漏（{len(D["tokens"]["primitive_leaks"])} 处）、颜色对重算（{X["contrast_rows"]} 行）、文档与 token 的对应——但它是一次性的复盘脚本，不是提交前的门禁。')
    return (f'<code>scripts/</code> 现有 {X["scripts_n"]} 个工具脚本（<code>check.py</code> 自动执行静态规则、<code>gen_token_catalog.py --check</code> 与 <code>contrast.py --verify</code>），<code>tests/</code> 有 {X["tests_n"]} 个测试脚本。'
            f'compute.py 另外复验了三项指标：原语泄漏（{len(D["tokens"]["primitive_leaks"])} 处）、颜色对重算（{X["contrast_rows"]} 行，最大差 {X["contrast_maxdiff"]}）以及文档与 token 目录的对应。')


def next_steps():
    items = []
    if orphans:
        items.append(f'给{"、".join(name_of(s) for s in orphans)}的放大触发器补上 <code>data-hs="lightbox"</code> 作用域（本次捕获共 {sum(orphans.values())} 个孤儿）。')
    if not D["repo_checks"]["scripts"]:
        items.append("把 compute.py 里已经写好的三项检查——原语泄漏、颜色对对比度、文档与 token 的对应——搬进 <code>scripts/check.py</code>，让 tokens.css 头注释里“由 scripts/check.py 强制”成为真的。")
    drift = []
    if X["tokens_md_missing"]:
        drift.append(f'tokens.md 补上 {X["tokens_md_missing"]} 个新 token')
    if X["drift_faint_fixed"]:
        drift.append(f'color.md §10 第 1 条删去已改为 text-muted 的 {X["drift_faint_fixed"]} 个选择器')
    if X["notice_missing"]:
        drift.append(f'NOTICE.md 改指现有的 {len(D["fonts"]["licenses"])} 份字体许可（现在指向 {X["notice_missing"]} 个已不存在的文件）')
    if drift:
        items.append("让文档追上代码：" + "；".join(drift) + "。")
    bad = [s for s in measured if s not in ovf_clean]
    if bad:
        items.append("修掉" + "、".join(f"{name_of(s)}的横向溢出" for s in bad) + "，再重跑本页的三个脚本。")
    errs = [s for s in measured if s not in con_clean]
    if errs:
        items.append("让" + "、".join(name_of(s) for s in errs) + "加载时控制台不再报错。")
    unused_l = [c for c, _, _ in [(m["code"], m["name"], m["classes"]) for m in D["layout_markers"]] if c not in layouts_used and c not in ("L7", "L8", "L9", "L10")]
    if unused_l:
        names = {m["code"]: m["name"] for m in D["layout_markers"]}
        items.append("、".join(f"{c} {names[c]}" for c in unused_l) + "还没有任何示例页使用；需要一份真实的内容来检验它。")
    return "".join(f"<li>{i}</li>" for i in items)


def tree():
    files = sorted(p.name for p in HERE.iterdir() if p.is_file() and p.suffix in (".py", ".cjs", ".json", ".html"))
    notes = {"compute.py": "读仓库", "capture.cjs": "截图与测量", "build.py": "生成页面",
             "index.src.html": "页面源文件", "data.json": "仓库事实", "measure.json": "测量结果", "index.html": "生成的页面"}
    order = ["compute.py", "capture.cjs", "build.py", "index.src.html", "data.json", "measure.json", "index.html"]
    li = "".join(f'<li><span>{f}</span><span class="hs-tree__note">{notes.get(f, "")}</span></li>' for f in order if f in files or f == "index.html")
    li += f'<li data-type="dir"><span>media</span><span class="hs-tree__note">{X["media_n"]} 张 WebP</span></li>'
    return li


def page_json():
    keep = {
        "resolved": RES,
        "table": [[r["fg"], r["bg"], r["light"], r["dark"]] for r in CT["table"]],
        "frames": FRAMES,
        "cumulative": [sum(x["bytes"] for x in LAYERS[:i + 1]) for i in range(FRAMES)],
        "labels": [LAYER_LABEL.get(l["name"], l["name"]) for l in LAYERS],
    }
    return '<script type="application/json" id="review-data">' + json.dumps(keep, ensure_ascii=False, separators=(",", ":")) + "</script>"


def adr(m):
    did, part = m.group(1), m.group(2)
    d = next(x for x in D["decisions"] if x["id"] == did)
    return md_inline(d[part])


# ============================================================================ build
def blocks(heat_svg_, heat_tab_):
    return {
        "heatmap": heat_svg_, "heatmap-table": heat_tab_,
        "css-statbar": css_statbar(), "js-statbar": js_statbar(), "gaps-statbar": gaps_statbar(), "classes-statbar": classes_statbar(),
        "anatomy": anatomy(), "exhibit": exhibit(), "masonry": masonry(),
        "dash-rows": dash_rows(), "dash-notes": dash_notes(), "core-list": core_list(),
        "fg-options": contrast_options("text", "--color-text"), "bg-options": contrast_options("surface", "--color-surface"),
        "contrast-rows": contrast_rows(),
        "stack": stack_svg(), "storyboard": storyboard(), "stack-items": stack_items(), "js-line": js_line(),
        "traits-rows": traits_rows(),
        "next": next_steps(), "tree": tree(), "json": page_json(),
        "case-lightbox": case_status("lightbox"), "case-check": case_status("check"),
        "verdict-lead": verdict_lead(), "breakpoints-note": breakpoints_note(),
        "core-phrase": core_phrase(), "presence": presence_sentence(),
        "traits-phrase": traits_phrase(), "mono-sentence": mono_sentence(),
        "case-lightbox-measure": case_lightbox(), "case-drift": case_drift(), "case-check-body": case_check(),
        "drift-count": f"{drift_count()} 处对不上的记录" if drift_count() else "本次没有发现对不上的记录",
        "fonts": fonts_line(),
        "licenses": licenses_line(),
        "families-list": "、".join(f'{esc(f["label"])} {f["defined"]}' for f in FAM),
        "token-cats": "、".join(f"{esc(k)} {v}" for k, v in D["tokens"]["semantic_by_category"].items()),
        "breakpoints": " / ".join(str(b) for b in D["css"]["breakpoints"]),
        "durations": str(len(D["tokens"]["durations"])),
    }


def fonts_line():
    fams = {}
    for fam, fl in D["fonts"]["faces"]:
        fams.setdefault(fam, []).append("意大利体" if "italic" in fl else "正体")
    parts = [f"{esc(f)}（{'与'.join(v)}）" if len(v) > 1 else esc(f) for f, v in fams.items()]
    return "、".join(parts) + f"，共 {len(D['fonts']['files'])} 个拉丁子集可变字体文件"


def licenses_line():
    lic = {l["license"] for l in D["fonts"]["licenses"]}
    holders = "、".join(re.sub(r"^Copyright \d{4} ", "", l["copyright"].split(" (")[0]) for l in D["fonts"]["licenses"])
    return f"{len(D['fonts']['licenses'])} 份许可都是 {esc('、'.join(sorted(lic)))}（{esc(holders)}）"


FIRST_NAMES = [("hs-briefing", "L7 结论先行"), ("hs-spec", "L8 规格表"), ("hs-exhibit", "L9 展墙"), ("hs-chronicle", "L10 编年"),
               ("hs-dash", "仪表盘"), ("hs-insight", "洞见句"), ("hs-statbar", "占比条"), ("hs-meter", "仪表"), ("hs-annot", "图上标注"),
               ("hs-adr", "决策记录"), ("hs-versus", "对照"), ("hs-case", "案例"), ("hs-poster", "海报"), ("hs-fullmedia", "满版图"),
               ("hs-masonry", "瀑布流"), ("hs-gallery", "图集"), ("hs-vtimeline", "图像时间线"), ("hs-storyboard", "故事板"),
               ("hs-sim", "模拟视图"), ("hs-carousel", "轮播"), ("hs-compare-media", "前后对比")]


def first_names(used):
    unused_before = {c for cs in D["family_unused"].values() for c in cs}
    names = [n for c, n in FIRST_NAMES if c in used and c in unused_before]
    return "、".join(names) if names else "无"


def verdict_lead():
    n = len(measured)
    if X["axe_clean"] == n and X["ovf_clean"] == n and X["con_clean"] == n:
        return "能。"
    return "能，但还没有全部过关。"


def render(src, review_counts):
    rows = heat_rows(review_counts)
    svg, _ = heatmap_svg(rows)
    B = blocks(svg, heat_table(rows))
    out = re.sub(r"<!--@adr:(D\d+):(decision|rationale)-->", adr, src)
    out = re.sub(r"<!--@([\w-]+)-->", lambda m: B[m.group(1)], out)
    out = re.sub(r"\{\{([\w.-]+)(?:\|(\w+))?\}\}", lambda m: fmt(lookup(m.group(1)), m.group(2) or "raw"), out)
    left = re.findall(r"\{\{[^}]*\}\}|<!--@[^>]*-->", out)
    if left:
        raise SystemExit(f"unresolved placeholders: {left[:5]}")
    return out


def own_counts(html_):
    used = set()
    for m in re.finditer(r'\sclass="([^"]*)"', html_):
        used.update(c for c in m.group(1).split() if c in CLASS_FAMILY)
    counts = {f["key"]: 0 for f in FAM}
    for c in used:
        counts[CLASS_FAMILY[c]] += 1
    return counts, used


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
    counts = {f["key"]: 0 for f in FAM}
    for _ in range(4):                       # iterate until the page's own row describes the page itself
        out = render(src, counts)
        new, used = own_counts(out)
        if new == counts:
            break
        counts = new
        unused_before = {c for cs in D["family_unused"].values() for c in cs}
        X["review_classes"] = len(used)
        X["review_first"] = len(used & unused_before)
        by_examples = set(CLASS_FAMILY) - unused_before
        X["union_after"] = len(by_examples | used)
        X["coverage_after"] = X["union_after"] / D["classes_defined"]
        lay = [m["code"] for m in D["layout_markers"] if any(re.search(r'class="[^"]*\b' + re.escape(k) + r'\b', out) for k in m["classes"])]
        X["review_layouts"] = "、".join(lay)
        X["review_first_names"] = first_names(used)
    banner = "<!-- GENERATED by examples/review/build.py from index.src.html + data.json + measure.json — edit the source, then rebuild. -->\n"
    page = out.replace("<!doctype html>\n", "<!doctype html>\n" + banner, 1)
    if check:
        return check_fresh(page)
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print(f"wrote index.html ({len(out) / 1024:.1f} KB); own classes {X.get('review_classes')}, first used here {X.get('review_first')}, media {kb(media_bytes, 0)}")


X.setdefault("review_classes", 0)
X.setdefault("review_first", 0)
X.setdefault("review_first_names", "")
X.setdefault("union_after", D["classes_used_anywhere"])
X.setdefault("coverage_after", D["classes_used_anywhere"] / D["classes_defined"])

if __name__ == "__main__":
    sys.exit(build(check="--check" in sys.argv[1:]))
