#!/usr/bin/env python3
"""Structural lint for html-paper reading pages (a source X.src.html or its built X.html).

    python3 scripts/lint.py [--strict] PAGE.html [PAGE.html …]

Checks the page contract of references/page.md — the parts a paper page must have and the
consistency between them. Writing quality, numbers and figure provenance are judged by the author
against html-style's content-system; source hygiene and freshness belong to html-style's check.py,
rendering to its scripts/run_browser.mjs. Python 3.8+, standard library plus html-style's scripts/pagelib.py
(found through HTML_STYLE_ROOT, else the sibling directory ../html-style). Exit 1 on errors
(or warnings as well under --strict).

talk.py imports the helpers below (chapter ranges, unit lists, text rendering), so both tools read
a page the same way.
"""
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True   # importing html-style's pagelib must not leave __pycache__ in either skill


def html_style_root():
    env = os.environ.get("HTML_STYLE_ROOT")
    return Path(env).resolve() if env else Path(__file__).resolve().parents[2] / "html-style"


sys.path.insert(0, str(html_style_root() / "scripts"))
try:
    import pagelib  # noqa: E402
except ImportError:  # pragma: no cover - environment problem, reported plainly
    sys.exit(
        f"html-paper: html-style was not found at {html_style_root()}. "
        "The html-* domain skills need html-style installed in the same skills directory "
        "(next to this skill), or HTML_STYLE_ROOT set to it."
    )

TOOL = "html-paper/lint"
CHAPTERS = [("background", "背景与动机"), ("method", "方法与机制"), ("experiments", "实验与分析"),
            ("value", "总结与讨论"), ("authors", "作者与团队"), ("sources", "原始来源")]
MAIN_CHAPTERS = ("background", "method", "experiments", "value")
VALUE_SECTIONS = [
    ("value-contribution", "贡献边界与可复现性"),
    ("value-review", "创新模式与审稿评估"),
    ("value-writing", "叙事结构与写作分析"),
    ("value-lineage", "研究脉络与后续演进"),
]
PROTECTED_DEPTH_IDS = ("overview", "map", "key-result", "rq", "experiment-map", "value-contribution", "sources")
# A unit of the page (a method unit, an experiment, a discussion section) is an h3 the paper itself
# writes as a section: a direct child of the article, as page.md §1 requires (chapters are flat, not
# wrapped). Headings anywhere deeper belong to a component (a theorem block, a figure, a folded
# details, a profile card …), so the lint never needs to know which components exist; it only
# relies on the flat article that the page contract asks for. data-toc-skip opts a direct h3 out.
LEAD_WARN_CHARS = 260          # a lead paragraph is one slide's spoken text (zh)
LEAD_WARN_CHARS_EN = 650       # equivalent ~100-word spoken budget for English/Latin pages
OVERVIEW_CHARS = (80, 420)     # the one-paragraph overview, in characters (zh pages)
OVERVIEW_CHARS_EN = (250, 1800)  # generous ~40–280 word range for English/Latin TL;DR
VALID_DATA_LAYERS = ("read", "deep")
VALID_BLOCK_KINDS = frozenset({
    "question", "motivation", "hypothesis", "insight", "method", "definition",
    "assumption", "theorem", "lemma", "corollary", "proposition", "proof",
    "example", "counterexample", "limitation", "failure", "case",
})
TEMPLATE_SENTINELS = (
    "写明本页依据的论文版本",
    "论文简称：准确的研究主题",
    "原题写在这里",
    "一句话写清这篇论文解决什么问题",
    "Paste the verbatim original Abstract",
    "Verbatim excerpt from the paper's key motivation",
    "第一作者 等 N 人",
    "arXiv vN，日期",
    "换成原文图（取最高分辨率的原件）",
)
_PLAIN_NUM = re.compile(r"^[+-−]?\d+(?:,\d{3})*(?:\.\d+)?%?$")
_UI_CHATTER = re.compile(
    r"点击列头可排序|点击排序|点按可放大|点按放大|点击可放大|点击放大|点击查看大图|"
    r"click column headers? to sort|click to (?:zoom|enlarge)",
    re.I,
)
BOX_CONTAINERS = frozenset({"hs-plate", "hs-summary"})
BOX_CHILDREN = frozenset({"hs-plate", "hs-summary", "hs-case"})
TOC_UNIT_WARN_WIDTH = 10.5     # keep h3 TOC labels to one clean line inside the sticky rail (~10 CJK chars)


# ------------------------------------------------------------------------------ reading a page
def element_children(node):
    return [c for c in node.children if c.tag != "#text"]


def next_element(node):
    sibs = node.parent.children if node.parent is not None else []
    seen = False
    for s in sibs:
        if s is node:
            seen = True
        elif seen and s.tag != "#text":
            return s
    return None


def is_ancestor(anc, node):
    return any(a is anc for a in node.ancestors())


def visual_cjk_width(text):
    """Approximate width in CJK em units (CJK = 1.0, ASCII/Latin = 0.55) to keep TOC items single-line."""
    return sum(1.0 if ord(ch) > 0x2E80 else 0.55 for ch in text.strip())


def in_data_layer(node):
    return "data-layer" in node.attrs or any("data-layer" in a.attrs for a in node.ancestors())


def parse_plain_number(text):
    s = text.strip()
    if not _PLAIN_NUM.fullmatch(s):
        return None
    return float(s.replace(",", "").replace("−", "-").rstrip("%"))


def _span_int(node, attr):
    try:
        return max(1, int(node.get(attr) or 1))
    except ValueError:
        return 1


def _table_section_rows(section):
    """Yield (tr, [(grid_col, cell, colspan)]) honoring colspan and rowspan."""
    taken = []
    rows = [c for c in element_children(section) if c.tag == "tr"]
    for r, tr in enumerate(rows):
        while len(taken) <= r:
            taken.append([])
        line = taken[r]
        c = 0
        placed = []
        for cell in element_children(tr):
            if cell.tag not in ("th", "td"):
                continue
            while c < len(line) and line[c]:
                c += 1
            cs, rs = _span_int(cell, "colspan"), _span_int(cell, "rowspan")
            for dr in range(rs):
                while len(taken) <= r + dr:
                    taken.append([])
                row_taken = taken[r + dr]
                while len(row_taken) < c + cs:
                    row_taken.append(False)
                for dc in range(cs):
                    row_taken[c + dc] = True
            placed.append((c, cell, cs))
            c += cs
        yield tr, placed


def _thead_col_dirs(table):
    """Map grid column index → 'max' ('↑') or 'min' ('↓') from thead cells."""
    thead = table.select_one("thead")
    if thead is None:
        return {}
    dirs = {}
    for _, placed in _table_section_rows(thead):
        for col, cell, cs in placed:
            txt = render(cell)
            up, down = "↑" in txt, "↓" in txt
            if up and not down:
                for dc in range(cs):
                    dirs[col + dc] = "max"
            elif down and not up:
                for dc in range(cs):
                    dirs[col + dc] = "min"
    return dirs


def render(node, drop=("hs-anchor",), claims=None, links=False):
    """Visible text with formulas as $TeX$ ($$TeX$$ for display), identical for a source page
    (data-tex) and a built page (MathML with a TeX annotation). `drop`: classes whose subtree is
    left out; `claims`: a format string for .hs-claim labels (None keeps them as plain text);
    `links`: external links as Markdown [text](url)."""
    parts = []

    def tex(t, display):
        t = re.sub(r"\s+", " ", t).strip()
        return f"$${t}$$" if display else f"${t}$"

    def go(n):
        if n.tag == "#text":
            parts.append(n.data)
            return
        if n.tag in ("script", "style", "template"):
            return
        if n.tag == "math":
            ann = next((a for a in n.iter() if a.tag == "annotation" and a.get("encoding") == "application/x-tex"), None)
            parts.append(tex(ann.text() if ann else n.text(), n.get("display") == "block"))
            return
        if "data-tex" in n.attrs:
            parts.append(tex(n.get("data-tex"), n.get("data-display") == "true"))
            return
        cls = set(n.classes)
        if cls & set(drop):
            return
        if claims is not None and "hs-claim" in cls:
            parts.append(claims.format(n.text()))
            return
        if links and n.tag == "a" and re.match(r"https?://", n.get("href", "")):
            parts.append(f"[{render(n, drop, claims)}]({n.get('href')})")
            return
        for c in n.children:
            go(c)
    go(node)
    return re.sub(r"\s+", " ", "".join(parts)).strip()


class Page:
    """One parsed paper page: the article, its chapters, units and their document-order ranges."""

    def __init__(self, path):
        self.path = Path(path)
        self.doc = pagelib.load(self.path)
        html = self.doc.select_one("html")
        self.lang = (html.get("lang", "") if html else "").lower()
        self.zh = self.lang.startswith("zh") or not self.lang
        self.order = {id(n): i for i, n in enumerate(self.doc.iter())}
        self.ids = {}
        for n in self.doc.iter():
            if n.get("id") and n.get("id") not in self.ids:
                self.ids[n.get("id")] = n
        self.main = self.doc.select_one("main")
        self.article = self.doc.select_one("main article.hs-article") or self.main
        self.end = len(self.order)
        heads = [n for n in (self.article.iter() if self.article else []) if n.tag in ("h2", "h3")]
        self.h2 = [h for h in heads if h.tag == "h2" and not self._inside(h, ("hs-summary", "hs-footnotes"))]
        self.chapter_h2 = [h for h in self.h2 if h.get("id") in dict(CHAPTERS)]
        self.units = [h for h in heads if h.tag == "h3" and self.counted(h)]

    def idx(self, node):
        return self.order[id(node)]

    def _inside(self, node, classes):
        return any(set(a.classes) & set(classes) for a in node.ancestors())

    def counted(self, h):
        """A heading that is a unit of the page: written flat in the article (see the note at the top)."""
        return h.parent is self.article and "data-toc-skip" not in h.attrs

    def chapter_range(self, cid):
        h = self.ids.get(cid)
        if h is None or h not in self.h2:
            return None
        later = [x for x in self.h2 if self.idx(x) > self.idx(h)]
        return (self.idx(h), self.idx(later[0]) if later else self.end)

    def in_range(self, node, rng):
        return rng is not None and rng[0] <= self.idx(node) < rng[1]

    def within(self, selector, rng):
        return [n for n in self.doc.select(selector) if self.in_range(n, rng)]

    def chapter_units(self, cid):
        rng = self.chapter_range(cid)
        return [h for h in self.units if self.in_range(h, rng)]

    def unit_range(self, h):
        """From a counted heading to the next counted h2/h3."""
        later = [x for x in self.h2 + self.units if self.idx(x) > self.idx(h)]
        return (self.idx(h), min(self.idx(x) for x in later) if later else self.end)

    def lead(self, h):
        """The lead paragraph: the first block after the heading, looking into .hs-annotated wrappers."""
        n = next_element(h)
        while n is not None and n.tag == "div" and ("hs-annotated" in n.classes or not n.classes):
            kids = element_children(n)
            n = kids[0] if kids else None
        return n if n is not None and n.tag == "p" and render(n) else None

    def spine(self):
        return self.doc.select("#map ol.hs-spine > li")

    def map_rows(self):
        table = self.ids.get("experiment-map")
        if table is None:
            return []
        return [tr for tr in table.select("tr") if tr.select_one("th, td") and not tr.closest("thead")]

    def section_numbers(self):
        """{id(h): '2' | '2.1'} as editorial.css numbers h2/h3 inside [data-numbered]."""
        root = next((n for n in self.doc.iter() if "data-numbered" in n.attrs), None)
        if root is None:
            return {}
        nums, h2n, instances, counts = {}, 0, [], {}
        for h in (n for n in root.iter() if n.tag in ("h2", "h3")):
            unnumbered = "data-unnumbered" in h.attrs or any(
                "data-unnumbered" in a.attrs or {"hs-footnotes", "hs-bibliography"} & set(a.classes)
                for a in h.ancestors() if a is not root and is_ancestor(root, a))
            if h.tag == "h2":
                instances.append(h)               # every h2 resets the h3 counter (counter-reset)
                counts[id(h)] = 0
                if not unnumbered:
                    h2n += 1
                    nums[id(h)] = str(h2n)
            elif not unnumbered:
                inst = next((x for x in reversed(instances) if x.parent is not None and is_ancestor(x.parent, h)), None)
                key = id(inst) if inst is not None else 0
                counts[key] = counts.get(key, 0) + 1
                nums[id(h)] = f"{h2n}.{counts[key]}"
        return nums


# ------------------------------------------------------------------------------ the checks
def lint(path):
    page = Page(path)
    r = pagelib.Report(TOOL)
    err, warn = r.error, r.warning
    doc, art = page.doc, page.article

    body = doc.select_one("body")
    is_template = body is not None and "data-template" in body.attrs
    if is_template:
        warn(body, "page/template", "body still has data-template: an unfilled template (build.mjs refuses it)")
    if art is None or art.tag != "article":
        err(page.main, "page/shell", "no article.hs-article inside <main>: the page is an L2 longform article")
        return r, page
    if not art.closest(".hs-shell--longform"):
        err(art, "page/shell", "the article is not inside .hs-shell--longform (rail + article)")
    if "data-numbered" not in art.attrs:
        warn(art, "page/shell", "article without data-numbered: §-references and chapter numbers need it")
    for sel, what in ((".hs-rail .hs-toc", "the sticky rail"), ("details.hs-toc--inline", "the inline table of contents")):
        toc = doc.select_one(sel)
        if toc is None:
            err(art, "page/toc", f"{what} ({sel}) is missing")
        elif not toc.select("ol[data-toc]") and not all(toc.select(f"a[href=#{c}]") for c, _ in CHAPTERS):
            err(toc, "page/toc", f"{what} has neither <ol data-toc> nor links to all six chapters")

    # -- leftover template placeholders (only checked once data-template is removed)
    if not is_template:
        for a in doc.select("a"):
            href = a.get("href", "")
            if re.search(r"arxiv\.org/(?:abs|pdf|e-print|src)/0000\.00000", href, re.IGNORECASE):
                err(a, "page/placeholder", f"leftover template arXiv placeholder link: {href}")
        scopes = [("article", art), ("footer", doc.select_one("footer")), ("title", doc.select_one("title"))]
        for scope_name, scope_node in scopes:
            if scope_node is None:
                continue
            scope_text = render(scope_node)
            m = re.search(r"\{\{[^{}\n]{1,60}\}\}", scope_text)
            if m:
                err(scope_node, "page/placeholder", f"leftover template marker {m.group(0)!r} in {scope_name} text")
            for sentinel in TEMPLATE_SENTINELS:
                if sentinel in scope_text:
                    err(scope_node, "page/placeholder", f"leftover template placeholder {sentinel!r} in {scope_name}")
                    break
        meta_desc = doc.select_one("meta[name=description]")
        if meta_desc is not None:
            desc_val = meta_desc.get("content", "")
            m = re.search(r"\{\{[^{}\n]{1,60}\}\}", desc_val)
            if m:
                err(meta_desc, "page/placeholder", f"leftover template marker {m.group(0)!r} in meta description")
            for sentinel in TEMPLATE_SENTINELS:
                if sentinel in desc_val:
                    err(meta_desc, "page/placeholder", f"leftover template placeholder {sentinel!r} in meta description")
                    break
        # Catch accidental raw $TeX$ in HTML text nodes (outside <pre>/<code>/<math> and [data-tex])
        raw_tex_found = False
        for el in art.iter():
            if raw_tex_found:
                break
            if el.tag in ("pre", "code", "math", "script", "style") or "data-tex" in el.attrs:
                continue
            if any(a.tag in ("pre", "code", "math", "script", "style") or "data-tex" in a.attrs for a in el.ancestors()):
                continue
            for ch in el.children:
                if ch.tag != "#text" or not ch.data or "$" not in ch.data:
                    continue
                rm = re.search(r"(?<![\\$])\$(?!\s)(?=[^$\n]*[\\_^a-zA-Z])[^$\n]{1,40}(?<!\s)\$", ch.data)
                if rm:
                    warn(el, "page/raw-tex", f"possible raw TeX {rm.group(0)!r} in HTML text; use <span data-tex='...'>")
                    raw_tex_found = True
                    break
        # Check numbered sidenotes have a matching .hs-noteref link
        noterefs = {a.get("href", "")[1:] for a in art.select(".hs-noteref") if a.get("href", "").startswith("#")}
        for sn in art.select(".hs-sidenote"):
            if sn.get("data-n") and sn.get("id") and sn.get("id") not in noterefs:
                warn(sn, "editorial/sidenote-ref", f"numbered sidenote #{sn.get('id')} has no matching .hs-noteref link in prose")

    first = page.ids.get("background")
    before_body = (lambda n: first is None or page.idx(n) < page.idx(first))

    # -- quick layer: head
    head = art.select_one("header")
    h1 = doc.select("h1")
    if len(h1) != 1:
        err(art, "quick/head", f"expected exactly one h1, found {len(h1)}")
    if head is None or not head.select_one("h1"):
        err(art, "quick/head", "the article does not open with a <header> holding the h1")
    else:
        title = render(head.select_one("h1"))
        if page.zh and not re.fullmatch(r"[^：]+：[^：]+", title):
            err(head.select_one("h1"), "quick/head", f"title {title!r} is not '简称：准确的研究主题' (one full-width colon)")
        if not head.select_one(".hs-kicker"):
            warn(head, "quick/head", "no .hs-kicker (栏目) above the title")
        if not head.select_one("dl.hs-meta"):
            warn(head, "quick/head", "no dl.hs-meta (作者、发表、依据版本、阅读状态)")
        margin = head.select_one(".hs-margin, aside")
        if margin is None or not [a for a in margin.select("a") if re.match(r"https?://", a.get("href", ""))]:
            err(head, "quick/head", "the head's .hs-margin has no external link to the paper")

    # -- quick layer: overview (TL;DR)
    ab = art.select_one(".hs-abstract")
    if ab is None or not before_body(ab):
        err(ab or art, "quick/overview", "no .hs-abstract (TL;DR) before the first chapter")
    else:
        paras = [p for p in ab.select("p")]
        if len(paras) != 1:
            err(ab, "quick/overview", f"the TL;DR is one paragraph; found {len(paras)} <p>")
        label = ab.select_one(".hs-abstract__label")
        if label is None or render(label) != "TL;DR":
            err(ab, "quick/overview", "the overview's .hs-abstract__label should read 'TL;DR'")
        if not ab.select(".hs-claim"):
            err(ab, "quick/overview", "the TL;DR carries no .hs-claim label (html-style: 摘要与首屏结论必须标注)")
        if paras:
            n = len(render(paras[0], drop=("hs-anchor", "hs-claim", "hs-cite")))
            if page.zh and not OVERVIEW_CHARS[0] <= n <= OVERVIEW_CHARS[1]:
                warn(paras[0], "quick/overview", f"TL;DR is {n} characters; aim for about 150–250 (4–6 sentences)")
            elif not page.zh and not OVERVIEW_CHARS_EN[0] <= n <= OVERVIEW_CHARS_EN[1]:
                warn(paras[0], "quick/overview", f"TL;DR is {n} characters; aim for a concise 4–6 sentence synthesis")

    # -- quick layer: whole-paper map and key result
    spine = page.spine()
    mp = page.ids.get("map")
    if mp is None or not spine or not before_body(mp):
        err(mp or art, "quick/map", "no #map with an ol.hs-spine before the first chapter")
    for li in spine:
        role, text = li.select_one(".hs-spine__role"), li.select_one(".hs-spine__text")
        if role is None or not render(role):
            err(li, "quick/map", "map item without a .hs-spine__role (the method unit's name)")
        if text is None:
            err(li, "quick/map", "map item without .hs-spine__text")
            continue
        kids = element_children(text)
        if not kids or kids[0].tag not in ("strong", "b") or not render(kids[0]):
            err(li, "quick/map", "map item does not start with <strong> holding a key number or feature")
        if not text.select("a[href^=#]"):
            err(li, "quick/map", "map item has no link to its section")
        rest = render(text, drop=("hs-anchor", "hs-claim", "hs-cite"))
        if kids and kids[0].tag in ("strong", "b"):
            rest = rest[len(render(kids[0])):]
        if len(re.sub(r"§[\d.]+|\s", "", rest)) < 8:
            err(li, "quick/map", "map item needs one sentence after the key number")
    ins = mp.select_one(".hs-insight") if mp is not None else None
    if ins is None:
        err(mp or art, "quick/key-result", "no .hs-insight closing the map with the key result")
    else:
        for part in ("hs-insight__figure", "hs-insight__text", "hs-insight__basis"):
            if not ins.select_one("." + part):
                err(ins, "quick/key-result", f"key result lacks .{part}")
        if not ins.select(".hs-claim"):
            err(ins, "quick/key-result", "key result carries no .hs-claim label")
        exp = page.chapter_range("experiments")
        targets = [page.ids.get(a.get("href", "")[1:]) for a in ins.select("a[href^=#]")]
        if not any(t is not None and page.in_range(t, exp) for t in targets):
            err(ins, "quick/key-result", "key result does not link to its evidence in #experiments")

    # -- chapters
    got = [h.get("id") for h in page.h2]
    want = [c for c, _ in CHAPTERS]
    if got != want:
        err(page.h2[0] if page.h2 else art, "chapters/order", f"chapter h2 ids are {got}; expected {want}")
    for cid, name in CHAPTERS:
        h = page.ids.get(cid)
        if h is None or h.tag != "h2":
            continue
        if page.zh and render(h) != name:
            err(h, "chapters/name", f"#{cid} reads {render(h)!r}; the fixed name is {name!r}")
        if cid in MAIN_CHAPTERS and "data-unnumbered" in h.attrs:
            warn(h, "chapters/numbering", f"#{cid} is a numbered chapter; remove data-unnumbered")
        if cid == "authors" and "data-unnumbered" not in h.attrs:
            warn(h, "chapters/numbering", "#authors is a resource, not a numbered chapter: add data-unnumbered")
        if cid == "sources" and not h.closest(".hs-bibliography"):
            err(h, "chapters/sources", "#sources must be the heading of a section.hs-bibliography")

    # -- method units == map items
    units = page.chapter_units("method")
    if not units:
        err(page.ids.get("method") or art, "method/units", "#method has no h3 method units")
    names = [render(h) for h in units]
    roles = [render(li.select_one(".hs-spine__role")) if li.select_one(".hs-spine__role") else "" for li in spine]
    if spine and names != roles:
        err(spine[0], "method/spine-sync", f"map items {roles} differ from the method h3 {names} (same names, same order)")
    for li, h in zip(spine, units):
        links = [a.get("href") for a in li.select("a[href^=#]")]
        if f"#{h.get('id')}" not in links:
            err(li, "method/spine-sync", f"map item {render(li.select_one('.hs-spine__role') or li)!r} does not link to #{h.get('id')}")

    # -- experiment map == experiment units
    exps = page.chapter_units("experiments")
    table = page.ids.get("experiment-map")
    erng = page.chapter_range("experiments")
    if table is None or not page.in_range(table, erng):
        err(page.ids.get("experiments") or art, "experiments/map", "no #experiment-map table inside #experiments")
    else:
        if exps and page.idx(table) > page.idx(exps[0]):
            err(table, "experiments/map", "the experiment map comes after the first experiment section; put it first")
        rows = page.map_rows()
        links = []
        for tr in rows:
            a = tr.select_one("a[href^=#]")
            links.append((a.get("href")[1:], render(a)) if a is not None else (None, ""))
            if len([c for c in element_children(tr) if c.tag in ("th", "td")]) < 3:
                warn(tr, "experiments/map", "a map row has fewer than 3 cells (问题 / 设置与对照 / 关键结果)")
        want_e = [(h.get("id"), render(h)) for h in exps]
        if links != want_e:
            err(table, "experiments/map", f"map rows {links} differ from the experiment h3 {want_e} (same targets, names, order)")
    if not exps:
        err(page.ids.get("experiments") or art, "experiments/units", "#experiments has no h3 sections")

    # -- value: four orthogonal core sections in order (optional extra #value-* discussion angles allowed after them)
    vals = page.chapter_units("value")
    got_v = [h.get("id") for h in vals]
    want_v = [i for i, _ in VALUE_SECTIONS]
    if got_v[:len(want_v)] != want_v:
        err(page.ids.get("value") or art, "value/sections", f"#value sections start with {got_v}; expected {want_v} (optional extra #value-* angles allowed after)")
    for h in vals[len(want_v):]:
        hid = h.get("id") or ""
        if not hid.startswith("value-"):
            err(h, "value/sections", f"extra discussion section #{hid} in #value should use a 'value-*' id")
    if page.zh:
        for h in vals[:len(want_v)]:
            fixed = dict(VALUE_SECTIONS).get(h.get("id"))
            if fixed and render(h) != fixed:
                err(h, "value/sections", f"#{h.get('id')} reads {render(h)!r}; the fixed name is {fixed!r}")

    # -- layered reading (data-hs="depth" + data-layer): never hide core claims, evidence maps, leads, or limitations
    layers = [n for n in art.iter() if "data-layer" in n.attrs]
    depth_controls = [n for n in doc.iter() if "depth" in n.get("data-hs", "").split()]
    art_id = art.get("id")
    seen_radio_names = {}
    for ctl in depth_controls:
        if "data-hs-target" in ctl.attrs:
            err(ctl, "reading/depth", "use data-target (not data-hs-target) on [data-hs~='depth'] controls")
        target = (ctl.get("data-target") or "").strip()
        targets_art = (target == f"#{art_id}" if art_id and target else (not target and is_ancestor(art, ctl)))
        if not targets_art:
            want_t = f"data-target='#{art_id}'" if art_id else "an article id and matching data-target"
            err(ctl, "reading/depth", f"[data-hs~='depth'] control does not target the article ({want_t})")
        if "hs-segmented" not in ctl.classes and not ctl.select_one(".hs-segmented"):
            err(ctl, "reading/depth", "[data-hs~='depth'] control must wrap its radio options in .hs-segmented")
        radios = [inp for inp in ctl.select("input") if inp.get("type") == "radio"]
        names_here = {inp.get("name") for inp in radios if inp.get("name")}
        for rname in sorted(names_here):
            if rname in seen_radio_names:
                err(ctl, "reading/depth", f"duplicate radio name={rname!r} across multiple [data-hs~='depth'] controls (give each control a distinct name)")
            else:
                seen_radio_names[rname] = ctl
    if layers:
        for ln in layers:
            lv = (ln.get("data-layer") or "").strip()
            if lv not in VALID_DATA_LAYERS:
                err(ln, "reading/depth", f"invalid data-layer={lv!r}; use 'read' or 'deep'")
        has_read_layer = any(n.get("data-layer") == "read" for n in layers)
        need = {"skim", "read", "deep"} if has_read_layer else {"skim", "deep"}
        need_txt = "skim, read, and deep" if has_read_layer else "skim and deep"
        if not depth_controls:
            err(art, "reading/depth", f"page uses [data-layer] without a [data-hs~='depth'] control targeting the article with {need_txt} options")
        else:
            for ctl in depth_controls:
                vals_ctl = {inp.get("value") for inp in ctl.select("input") if inp.get("type") == "radio"}
                if not (need <= vals_ctl):
                    err(ctl, "reading/depth", f"[data-hs~='depth'] control is missing required options ({need_txt})")
        if not is_template:
            if len(layers) < 2:
                warn(art, "reading/depth", "page enables layered reading with fewer than 2 [data-layer] blocks; skim vs deep will look nearly identical")
            else:
                declared_opts = set()
                for ctl in depth_controls:
                    declared_opts |= {inp.get("value") for inp in ctl.select("input") if inp.get("type") == "radio"}
                layer_vals = {n.get("data-layer") for n in layers}
                if "read" in declared_opts and "read" not in layer_vals:
                    warn(art, "reading/depth", "depth control offers 'read' (通读) but no block has data-layer='read'; skim and read will be identical")
                if "deep" in declared_opts and "deep" not in layer_vals:
                    warn(art, "reading/depth", "depth control offers 'deep' (细读) but no block has data-layer='deep'; read and deep will be identical")
        for pid in PROTECTED_DEPTH_IDS:
            node = page.ids.get(pid)
            if node is not None and in_data_layer(node):
                err(node, "reading/depth", f"#{pid} is core reading-page structure and must not be placed inside [data-layer]")
        for blk in art.select(".hs-block"):
            if blk.get("data-kind") in ("limitation", "failure") and in_data_layer(blk):
                err(blk, "reading/depth", f".hs-block[data-kind={blk.get('data-kind')!r}] must stay in the main line, not inside [data-layer]")
            if blk.get("data-layer") == "deep":
                warn(blk, "reading/depth-wrap", "put data-layer='deep' on a wrapper <div class='hs-flow'> around .hs-block so the left border does not flatten the card's rounded corners")
    elif depth_controls and not is_template:
        warn(art, "reading/depth", "page declares a [data-hs~='depth'] control but marks no blocks with [data-layer]")

    # -- shared component contracts: details, .hs-block, grouped dl, interactive selectors
    for det in (page.main or doc).select("details"):
        summary = next((c for c in element_children(det) if c.tag == "summary"), None)
        if summary is None or not render(summary):
            err(det, "components/details", "<details> must contain a non-empty direct <summary> child")
    for blk in art.select(".hs-block"):
        if not blk.select_one(".hs-block__body"):
            err(blk, "components/block", ".hs-block must wrap its content inside .hs-block__body")
        kind = (blk.get("data-kind") or "").strip()
        if kind and kind not in VALID_BLOCK_KINDS:
            err(blk, "components/block", f"unknown .hs-block data-kind={kind!r}")
    for dl in (page.main or doc).select("dl.hs-slots, dl.hs-meta, dl.hs-setup"):
        dl_kind = next(c for c in ("hs-slots", "hs-meta", "hs-setup") if c in dl.classes)
        kids = element_children(dl)
        if any(c.tag in ("dt", "dd") for c in kids):
            err(dl, "components/dl-groups", f"dl.{dl_kind} must wrap each <dt>/<dd> pair in a direct <div> child")
        else:
            for grp in kids:
                if grp.tag == "div" and (not grp.select_one("dt") or not grp.select_one("dd")):
                    err(grp, "components/dl-groups", f"dl.{dl_kind} > div must contain both <dt> and <dd>")
    for el in art.select("[data-hs-def]"):
        sel = (el.get("data-hs-def") or "").strip()
        if not sel:
            err(el, "links/interactive-target", "empty data-hs-def selector")
        elif sel.startswith("#") and sel[1:] not in page.ids:
            err(el, "links/interactive-target", f"data-hs-def={sel!r} points to missing id")
    for el in art.select("[data-hs-trace]"):
        parts = [p.strip() for p in (el.get("data-hs-trace") or "").split(",") if p.strip()]
        if not parts:
            err(el, "links/interactive-target", "empty data-hs-trace selector")
        for sel in parts:
            if sel.startswith("#") and sel[1:] not in page.ids:
                err(el, "links/interactive-target", f"data-hs-trace target {sel!r} points to missing id")
    # Single-framing discipline: avoid nesting card/plate containers inside .hs-plate or .hs-summary
    for node in art.iter():
        cls = set(node.classes)
        if cls & BOX_CHILDREN and any(set(a.classes) & BOX_CONTAINERS for a in node.ancestors() if a is not art):
            warn(node, "layout/nested-box", f"nested box ({' '.join(sorted(cls & BOX_CHILDREN))}) inside .hs-plate/.hs-summary; use single framing")
    # Avoid interface-explaining filler copy in captions (sort arrows and zoom buttons speak for themselves)
    for cap in art.select("caption, figcaption"):
        if set(cap.classes) & {"hs-code__head", "hs-terminal__head"}:
            continue
        m = _UI_CHATTER.search(render(cap))
        if m:
            warn(cap, "editorial/ui-chatter", f"caption contains interface-explaining filler {m.group(0)!r}; let controls speak for themselves")

    # -- predict-then-reveal blocks: never hide the answer from print/no-JS, and keep options valid
    for box in art.select(".hs-predict"):
        opts = box.select("[data-option]")
        if len(opts) < 2:
            err(box, "predict/structure", f".hs-predict has {len(opts)} [data-option] button(s); need at least 2")
        correct = [o for o in opts if "data-correct" in o.attrs]
        if len(correct) != 1:
            err(box, "predict/structure", f".hs-predict has {len(correct)} [data-correct] option(s); need exactly 1")
        rev = box.select_one(".hs-predict__reveal")
        if rev is None or not render(rev):
            err(box, "predict/structure", ".hs-predict lacks a .hs-predict__reveal block with explanation text")
        elif "hidden" in rev.attrs:
            err(rev, "predict/structure", "do not put `hidden` on .hs-predict__reveal (it hides the answer in print and no-JS)")

    # -- every chapter and unit opens with a lead paragraph (the talk draft is built from them)
    for cid in MAIN_CHAPTERS:
        h = page.ids.get(cid)
        for x in ([h] if h is not None else []) + page.chapter_units(cid):
            if in_data_layer(x):
                err(x, "reading/depth", f"{x.tag}#{x.get('id')} must not be placed inside [data-layer]")
            lead = page.lead(x)
            if lead is None:
                err(x, "talk/lead", f"{x.tag}#{x.get('id')} does not open with a lead paragraph")
            else:
                if in_data_layer(lead):
                    err(lead, "reading/depth", f"lead paragraph of #{x.get('id')} must stay in the main line, not inside [data-layer]")
                lead_limit = LEAD_WARN_CHARS if page.zh else LEAD_WARN_CHARS_EN
                if len(render(lead, drop=("hs-anchor", "hs-claim", "hs-cite"))) > lead_limit:
                    warn(lead, "talk/lead", f"lead of #{x.get('id')} is long for one slide's spoken text (> {lead_limit} characters)")
            if x.tag == "h3" and page.zh and not is_template:
                title_txt = render(x)
                if visual_cjk_width(title_txt) > TOC_UNIT_WARN_WIDTH:
                    warn(x, "toc/heading-length", f"h3 {title_txt!r} is wide for the sticky TOC rail; keep to ≤ 10 CJK chars for one line")

    # -- figures and tables
    for fig in art.select("figure"):
        cls = set(fig.classes)
        if cls & {"hs-code", "hs-terminal", "hs-panel"}:
            continue
        cap = next((c for c in element_children(fig) if c.tag == "figcaption"), None)
        if cap is None:
            err(fig, "figures/caption", "figure without a figcaption")
            continue
        if not cap.select_one(".hs-label"):
            err(cap, "figures/caption", "figcaption without .hs-label (图 n / 算法 n)")
        if "hs-algorithm" not in cls and not cap.select_one(".hs-source"):
            err(cap, "figures/source", "figure caption without .hs-source (图源 / 据……重绘 / 示意 / 脚本)")
        for img in fig.select("img"):
            if not img.get("alt", "").strip():
                err(img, "figures/alt", "image without alt text (write what the figure shows)")
        if "hs-figure" in cls and len(fig.select("img")) >= 2:
            if not fig.select_one(".hs-panels, .hs-compare-media, .hs-gallery, .hs-carousel"):
                warn(fig, "figures/multi-image", "figure holds multiple images without .hs-panels; wrap panels in .hs-panels > figure.hs-panel for side-by-side layout")
        for btn in fig.select("button.hs-thumb"):
            if "lightbox" not in fig.get("data-hs", "").split() and not btn.closest("[data-hs~=lightbox]"):
                err(btn, "figures/lightbox", "button.hs-thumb needs data-hs='lightbox' on its enclosing figure")
        for a in fig.select("a"):
            href = (a.get("href") or "").strip()
            if not href or href.startswith("#") or re.match(r"^(?:https?:|mailto:|data:|javascript:)", href, re.I):
                continue
            if re.search(r"\.(?:png|jpe?g|webp|gif|svg|pdf)(?:[?#].*)?$", href, re.I):
                err(a, "figures/local-link", f"figure links directly to local media {href!r} (breaks in standalone HTML); use <button class='hs-thumb'><img></button> for lightbox zoom")
    for t in art.select("table"):
        if not t.select_one("caption"):
            err(t, "figures/caption", "table without a caption")
        sortable = ("table" in t.get("data-hs", "").split() or bool(t.closest("[data-hs~=table]"))) and bool(t.select("thead th[data-sort]"))
        if sortable:
            for tb in [c for c in element_children(t) if c.tag == "tbody"]:
                if any(_span_int(cell, "colspan") > 1 for cell in tb.select("td, th")):
                    err(t, "figures/table-sort-colspan", "sortable table (data-hs='table' + data-sort) must not contain tbody cells with colspan > 1")
                    break
        if "hs-results" in t.classes:
            col_dirs = _thead_col_dirs(t)
            if col_dirs:
                for tb in [c for c in element_children(t) if c.tag == "tbody"]:
                    groups = [[]]
                    for tr, placed in _table_section_rows(tb):
                        if "data-group-start" in tr.attrs and groups[-1]:
                            groups.append([])
                        if len(placed) == 1 and placed[0][2] > 1:
                            if groups[-1]:
                                groups.append([])
                            continue
                        groups[-1].append(placed)
                    for grp in groups:
                        if not grp:
                            continue
                        by_col = {}
                        for placed in grp:
                            for col, cell, cs in placed:
                                if cs == 1 and col in col_dirs:
                                    by_col.setdefault(col, []).append(cell)
                        for col, cells in by_col.items():
                            best_cells = [c for c in cells if "data-best" in c.attrs]
                            if not best_cells:
                                continue
                            best_keys = []
                            for bc in best_cells:
                                btxt = render(bc)
                                bnum = parse_plain_number(btxt)
                                best_keys.append(bnum if bnum is not None else btxt)
                            if len(set(best_keys)) > 1:
                                err(best_cells[1], "figures/results-best",
                                    f"multiple distinct values marked data-best in the same column/group ({[render(c) for c in best_cells]}); separate groups with tr[data-group-start] or mark only the optimal value")
                                continue
                            all_plain = True
                            parsed = []
                            for cell in cells:
                                txt = render(cell)
                                num = parse_plain_number(txt)
                                if num is not None:
                                    parsed.append((cell, num, txt))
                                elif re.search(r"\d", txt):
                                    all_plain = False
                                    break
                            if all_plain and parsed:
                                want_dir = col_dirs[col]
                                opt = max(parsed, key=lambda x: x[1]) if want_dir == "max" else min(parsed, key=lambda x: x[1])
                                for bc in best_cells:
                                    btxt = render(bc)
                                    bnum = parse_plain_number(btxt)
                                    if bnum is not None and bnum != opt[1]:
                                        arrow = "↑" if want_dir == "max" else "↓"
                                        err(bc, "figures/results-best",
                                            f"cell {btxt!r} marked data-best in a {arrow} column, but the group's optimal value is {opt[2]!r}")

    # -- references: §n.m links and citation numbers
    nums = page.section_numbers()
    for a in (page.main or doc).select("a[href^=#]"):
        m = re.fullmatch(r"§\s*(\d+(?:\.\d+)?)", render(a))
        if not m:
            continue
        target = page.ids.get(a.get("href")[1:])
        if target is None:
            continue  # build.mjs reports dangling fragments
        have = nums.get(id(target))
        if have != m.group(1):
            err(a, "links/section-number", f"link text {render(a)!r} points to #{target.get('id')}, which is numbered {have or 'not at all'}")
    bib = doc.select_one(".hs-bibliography ol")
    entries = [li for li in element_children(bib) if li.tag == "li"] if bib is not None else []
    pos = {li.get("id"): i + 1 for i, li in enumerate(entries) if li.get("id")}
    for c in (page.main or doc).select(".hs-cite"):
        ctext = render(c)
        if "hs-cite--author" not in c.classes and (ctext.startswith(("[", "［")) or ctext.endswith(("]", "］"))):
            err(c, "cite/brackets", f"citation {ctext!r} includes literal brackets; .hs-cite adds [...] via CSS")
        ref = c.get("href", "")[1:]
        if ref not in pos:
            err(c, "cite/target", f"citation {ctext!r} → #{ref} is not an entry of the bibliography")
            continue
        m = re.match(r"^\s*[\[［]*\s*(\d+)", ctext)
        if m and int(m.group(1)) != pos[ref]:
            err(c, "cite/number", f"citation {ctext!r} → #{ref} is entry {pos[ref]} of the bibliography")

    # -- resources
    arng = page.chapter_range("authors")
    cases = page.within(".hs-case", arng)
    if not cases:
        err(page.ids.get("authors") or art, "authors/profiles", "#authors has no .hs-case profile")
    for case in cases:
        if not case.select_one(".hs-case__meta strong"):
            err(case, "authors/profiles", "profile without a name (.hs-case__meta strong)")
        src = case.select_one(".hs-source")
        if src is None:
            err(case, "authors/profiles", "profile without a .hs-source line")
        elif not [a for a in src.select("a") if a.get("href")]:
            warn(src, "authors/profiles", "profile source line has no link")
    if not entries:
        err(page.ids.get("sources") or art, "sources/bibliography", "the bibliography has no entries")
    else:
        if not all(li.get("id") for li in entries):
            err(bib, "sources/bibliography", "every bibliography entry needs an id (citations point to it)")
        if not [a for a in entries[0].select("a") if re.match(r"https?://", a.get("href", ""))]:
            err(entries[0], "sources/bibliography", "the first entry is the paper itself, with a link to the version used")
    return r, page


def main(argv):
    if any(a in ("-h", "--help") for a in argv):
        print((__doc__ or "").strip())
        return 0
    strict = False
    files = []
    for a in argv:
        if a == "--strict":
            strict = True
        elif a.startswith("-"):
            print(f"lint.py: unknown option {a!r} (use --strict or --help)", file=sys.stderr)
            return 2
        else:
            files.append(a)
    if not files:
        print(__doc__.split("\n\n")[1] if __doc__ else "usage: lint.py [--strict] PAGE.html …")
        return 2
    status = 0
    for f in files:
        if not Path(f).is_file():
            print(f"{f}: not a file", file=sys.stderr)
            status = 1
            continue
        report, _ = lint(f)
        rc = report.finish(f, stream=sys.stdout)
        warnings = sum(1 for item in report.items if item[0] == "warning")
        if rc != 0:
            status = 1
        elif strict and warnings:
            print(f"{TOOL}: FAIL (--strict: {warnings} warning(s)) · {f}", file=sys.stdout)
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
