#!/usr/bin/env python3
"""Extract the talk draft (分享文字稿) from an html-paper reading page, as Markdown.

    python3 scripts/talk.py PAGE.html                  # print the draft
    python3 scripts/talk.py PAGE.html -o talk.md       # write it
    python3 scripts/talk.py PAGE.html --check talk.md  # exit 1 if talk.md differs from a fresh extraction

PAGE may be the source (X.src.html) or the built page (X.html); both give the same text: formulas
become $TeX$, citations, anchors and screen-reader-only text are dropped, claim labels stay as
〔引述〕-style markers so the speaker keeps the paper's claims apart from the note's inferences.

Slides, in order: 标题, TL;DR, 背景与动机, 全篇主线, one per method unit (= map item), one per
experiment (= experiment-map row), the 总结与讨论 sections, 结语. Each slide has a title, the
spoken lines (the sentences of the unit's lead paragraph), its key numbers, and the figures and
tables of the unit (label + first sentence of the caption). The output is deterministic: no dates,
no paths. It reads the page with the same model as lint.py; run the lint first.
"""
import argparse
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True   # no __pycache__ next to the scripts or in html-style
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lint  # noqa: E402  (shared page model: chapters, units, leads, text rendering)

LABELS = {
    "zh": {
        "intro": "分享文字稿，由 html-paper 的 scripts/talk.py 从阅读页提取：讲稿取自每个单元的导语段，数字与图表编号与阅读页一致。改阅读页之后重新提取，不直接改这份文件。",
        "title": "标题", "overview": "TL;DR", "background": "背景与动机", "map": "全篇主线", "closing": "结语",
        "spoken": "讲稿", "key": "关键数字", "gist": "一句话", "setup": "设置与对照", "result": "关键结果",
        "figures": "图表", "points": "要点", "original": "原题", "basis": "条件与依据",
        "claim": "〔{}〕", "colon": "：",
    },
    "en": {
        "intro": "Talk draft extracted by html-paper's scripts/talk.py from the reading page: the spoken lines are each unit's lead paragraph; numbers and figure labels match the page. Re-extract after editing the page instead of editing this file.",
        "title": "Title", "overview": "TL;DR", "background": "Background and motivation", "map": "Whole-paper map", "closing": "Closing",
        "spoken": "Spoken", "key": "Key number", "gist": "In one sentence", "setup": "Setup and comparison", "result": "Key result",
        "figures": "Figures and tables", "points": "Points", "original": "Original title", "basis": "Conditions and basis",
        "claim": "[{}]", "colon": ": ",
    },
}
SPOKEN_DROP = ("hs-anchor", "hs-cite", "hs-noteref", "hs-visually-hidden")


def clean_spoken_spaces(text):
    """Remove stray spaces left behind when inline citations are stripped from CJK/mixed text."""
    # Space before closing brackets or CJK punctuation (e.g. 'SciCite ）' -> 'SciCite）', '规范 、AI' -> '规范、AI')
    text = re.sub(r"\s+([，。、；：！？》」』）】])", r"\1", text)
    # Space right after opening CJK brackets
    text = re.sub(r"([（《「『【])\s+", r"\1", text)
    # Space directly between two CJK characters left by a dropped inline citation (e.g. '建议 及官方' -> '建议及官方')
    text = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", text)
    # Space before ASCII punctuation
    text = re.sub(r"\s+([.,;:!?\)])", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_caption_ui(text):
    """Strip interactive UI hints (e.g. '点击列头可排序') that do not belong in a talk script."""
    text = re.sub(r"（\s*点击列头可排序\s*）", "", text)
    text = re.sub(r"（\s*点击列头可排序[；;，,]\s*", "（", text)
    text = re.sub(r"[；;，,]\s*点击列头可排序\s*）", "）", text)
    text = re.sub(r"\s*\(\s*click column headers? to sort\s*\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"[;,]\s*click column headers? to sort\s*\)", ")", text, flags=re.IGNORECASE)
    return clean_spoken_spaces(text)


EN_ABBREV_RE = re.compile(
    r"(?:\b(?:Fig|Tab|Eq|Eqs|Sec|Secs|App|Ref|Refs|No|Vol|Ch|al|vs|etc|Dr|Prof|Mr|Ms|p|pp)|"
    r"\b(?:e\.g|i\.e))\.$",
    re.IGNORECASE,
)


def sentences(text):
    """Split into sentences while respecting parentheses, quotes, and English academic abbreviations."""
    text = clean_spoken_spaces(text)
    if re.search(r"[㐀-鿿]", text):
        text = re.sub(r"([。！？])\s*(〔[^〕]*〕)", r"\2\1", text)
        openers = {"（": "）", "(": ")", "“": "”", "「": "」", "『": "』", "【": "】"}
        closers = set(openers.values())
        trail = set("”’」』）)】")
        parts, buf, stack = [], [], []
        i, n = 0, len(text)
        while i < n:
            ch = text[i]
            buf.append(ch)
            if ch in openers:
                stack.append(openers[ch])
            elif stack and ch == stack[-1]:
                stack.pop()
            elif not stack and ch in "。！？":
                while i + 1 < n and text[i + 1] in "。！？":
                    i += 1
                    buf.append(text[i])
                while i + 1 < n and text[i + 1] in trail:
                    i += 1
                    buf.append(text[i])
                part = "".join(buf).strip()
                if part:
                    parts.append(part)
                buf = []
            i += 1
        tail = "".join(buf).strip()
        if tail:
            parts.append(tail)
        return parts
    text = re.sub(r"([.!?])\s*(\[[^\]]+\])", r" \2\1", text)
    raw = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9“\"(\[])", text)
    parts = []
    for seg in raw:
        seg = seg.strip()
        if not seg:
            continue
        if parts and EN_ABBREV_RE.search(parts[-1]):
            parts[-1] = f"{parts[-1]} {seg}"
        else:
            parts.append(seg)
    return parts


class Talk:
    def __init__(self, path):
        self.page = lint.Page(path)
        self.L = LABELS["zh" if self.page.zh else "en"]
        self.slides = []

    # -- text helpers
    def spoken(self, node):
        return sentences(lint.render(node, drop=SPOKEN_DROP, claims=self.L["claim"])) if node is not None else []

    def plain(self, node, drop=SPOKEN_DROP):
        return clean_spoken_spaces(lint.render(node, drop=drop)) if node is not None else ""

    def refs(self, rng):
        """Figures and tables in a document-order range: '图 1：first sentence of the caption'."""
        out, page = [], self.page
        for n in page.article.iter():
            if not page.in_range(n, rng):
                continue
            if n.tag == "figure" and not set(n.classes) & {"hs-code", "hs-terminal", "hs-panel"}:
                cap = next((c for c in lint.element_children(n) if c.tag == "figcaption"), None)
            elif n.tag == "table":
                cap = n.select_one("caption")
            else:
                continue
            label = cap.select_one(".hs-label") if cap is not None else None
            if label is None:
                continue
            first = sentences(clean_caption_ui(lint.render(cap, drop=SPOKEN_DROP + ("hs-label", "hs-source"))))
            out.append(f"{self.plain(label)}{self.L['colon']}{first[0] if first else ''}".rstrip(self.L["colon"]))
        return out

    def add(self, title, fields=(), spoken=(), points=(), figures=()):
        self.slides.append((title, [f for f in fields if f[1]], list(spoken), list(points), list(figures)))

    # -- slides
    def build(self):
        page, L = self.page, self.L
        art = page.article
        head = art.select_one("header")
        h1 = page.doc.select_one("h1")
        self.h1 = self.plain(h1) if h1 is not None else ""

        fields = []
        if head is not None:
            dek = head.select_one(".hs-dek")
            if dek is not None:
                fields.append((L["original"], self.plain(dek)))
            for dl in head.select("dl"):
                for div in lint.element_children(dl):
                    dt, dd = div.select_one("dt"), div.select_one("dd")
                    if dt is not None and dd is not None:
                        fields.append((self.plain(dt), lint.render(dd, drop=SPOKEN_DROP, links=True)))
        self.add(L["title"], fields=fields)

        ab = art.select_one(".hs-abstract p")
        self.add(L["overview"], spoken=self.spoken(ab))

        bg = page.ids.get("background")
        if bg is not None:
            self.add(self.plain(bg) or L["background"], spoken=self.spoken(page.lead(bg)), figures=self.refs(page.unit_range(bg)))

        spine = page.spine()
        units = page.chapter_units("method")
        by_id = {h.get("id"): h for h in units}
        points = []
        for li in spine:
            role, key, gist = self.spine_parts(li)
            points.append(f"{role}（{key}）{L['colon']}{gist}" if page.zh else f"{role} ({key}){L['colon']}{gist}")
        method = page.ids.get("method")
        self.add(L["map"], spoken=self.spoken(page.lead(method)) if method is not None else [], points=points)

        for i, li in enumerate(spine):
            role, key, gist = self.spine_parts(li)
            target = next((by_id[a.get("href")[1:]] for a in li.select("a[href^=#]") if a.get("href")[1:] in by_id), None)
            if target is None and i < len(units):
                target = units[i]
            if target is None:
                print(f"talk.py: map item {role!r} has no method section", file=sys.stderr)
            self.add(role, fields=[(L["key"], key), (L["gist"], gist)],
                     spoken=self.spoken(page.lead(target)) if target is not None else [],
                     figures=self.refs(page.unit_range(target)) if target is not None else [])

        for tr in page.map_rows():
            cells = [c for c in lint.element_children(tr) if c.tag in ("th", "td")]
            a = tr.select_one("a[href^=#]")
            target = page.ids.get(a.get("href")[1:]) if a is not None else None
            self.add(self.plain(a or cells[0]),
                     fields=[(L["setup"], self.plain(cells[1]) if len(cells) > 1 else ""),
                             (L["result"], self.plain(cells[2]) if len(cells) > 2 else "")],
                     spoken=self.spoken(page.lead(target)) if target is not None else [],
                     figures=self.refs(page.unit_range(target)) if target is not None else [])

        for h in page.chapter_units("value"):
            rng = page.unit_range(h)
            pts = []
            for n in art.iter():
                if not page.in_range(n, rng):
                    continue
                if "hs-claim-card__claim" in n.classes:
                    pts.append(self.plain(n))
                elif n.tag == "div" and "hs-block" in n.classes:
                    kind_attr = n.get("data-kind", "")
                    body = n.select_one(".hs-block__body")
                    lis = body.select("ul > li, ol > li") if body is not None else []
                    slots = [d for d in lint.element_children(body.select_one("dl.hs-slots")) if d.tag == "div"] if (body is not None and body.select_one("dl.hs-slots")) else []
                    if kind_attr in ("limitation", "failure") and lis:
                        for li in lis:
                            txt = self.plain(li)
                            if txt:
                                pts.append(txt)
                    elif slots:
                        for div in slots:
                            dt, dd = div.select_one("dt"), div.select_one("dd")
                            if dt is not None and dd is not None:
                                val = self.plain(dd)
                                if val:
                                    pts.append(f"{self.plain(dt)}{L['colon']}{val}")
                    else:
                        head_ = n.select_one(".hs-block__head")
                        if head_ is not None:
                            kind, name = head_.select_one(".hs-block__kind"), head_.select_one(".hs-block__name")
                            pts.append(f"{self.plain(kind)}{L['colon']}{self.plain(name)}" if name is not None else self.plain(head_))
                elif n.tag == "li" and n.parent is not None and "hs-timeline" in n.parent.classes:
                    when, title = n.select_one("time, .hs-timeline__date"), n.select_one(".hs-timeline__title")
                    body = n.select_one(".hs-timeline__body")
                    badge = title.select_one(".hs-badge") if title is not None else None
                    title_txt = self.plain(title, drop=SPOKEN_DROP + ("hs-badge",)) if title is not None else ""
                    badge_txt = self.plain(badge) if badge is not None else ""
                    if badge_txt:
                        badge_fmt = L["claim"].format(badge_txt)
                        sep = "" if page.zh else " "
                        title_txt = f"{title_txt}{sep}{badge_fmt}" if title_txt else badge_txt
                    head_txt = f"{self.plain(when)} · {title_txt}" if (when is not None and title_txt) else (title_txt or self.plain(when))
                    body_txt = self.plain(body) if body is not None else ""
                    pts.append(f"{head_txt}{L['colon']}{body_txt}" if (head_txt and body_txt) else (head_txt or body_txt))
            self.add(self.plain(h), spoken=self.spoken(page.lead(h)), points=pts, figures=self.refs(rng))

        ins = art.select_one("#map .hs-insight")
        fields = []
        if ins is not None:
            fig, text = ins.select_one(".hs-insight__figure"), ins.select_one(".hs-insight__text")
            fields.append((L["result"], self.plain(fig)))
            fields.append((L["gist"], lint.render(text, drop=SPOKEN_DROP + ("hs-claim",)) if text is not None else ""))
            fields.append((L["basis"], self.plain(ins.select_one(".hs-insight__basis"))))
        value = page.ids.get("value")
        self.add(L["closing"], fields=fields, spoken=self.spoken(page.lead(value)) if value is not None else [])
        return self

    def spine_parts(self, li):
        role = self.plain(li.select_one(".hs-spine__role"))
        text = li.select_one(".hs-spine__text")
        kids = lint.element_children(text) if text is not None else []
        key = self.plain(kids[0]) if kids and kids[0].tag in ("strong", "b") else ""
        whole = lint.render(text, drop=SPOKEN_DROP + ("hs-claim",)) if text is not None else ""
        gist = whole[len(key):] if key and whole.startswith(key) else whole
        gist = re.sub(r"\s*§\s*\d+(?:\.\d+)?\s*$", "", gist)
        return role, key, gist.strip(" ：:　")

    # -- output
    def markdown(self):
        L = self.L
        out = [f"# {self.h1}", "", L["intro"]]
        for n, (title, fields, spoken, points, figures) in enumerate(self.slides, 1):
            out += ["", f"## {n}. {title}"]
            if fields:
                out.append("")
                out += [f"- **{k}**{L['colon']}{v}" for k, v in fields]
            if spoken:
                out += ["", f"**{L['spoken']}**", ""]
                out += [f"- {s}" for s in spoken]
            if points:
                out += ["", f"**{L['points']}**", ""]
                out += [f"- {p}" for p in points]
            if figures:
                out += ["", f"**{L['figures']}**", ""]
                out += [f"- {f}" for f in figures]
        return "\n".join(out) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description="Extract the talk draft (Markdown) from an html-paper page.")
    ap.add_argument("page", help="X.src.html or the built X.html")
    ap.add_argument("-o", "--out", metavar="OUT.md", help="write the draft here (default: stdout)")
    ap.add_argument("--check", metavar="OUT.md", help="compare with an existing draft; exit 1 if it is stale")
    args = ap.parse_args(argv)
    if not Path(args.page).is_file():
        print(f"talk.py: {args.page}: not a file", file=sys.stderr)
        return 2
    text = Talk(args.page).build().markdown()
    if args.check:
        current = Path(args.check).read_text(encoding="utf-8") if Path(args.check).is_file() else ""
        if current == text:
            print(f"ok: {args.check} matches a fresh extraction of {args.page}")
            return 0
        a, b = text.splitlines(), current.splitlines()
        i = next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        print(f"STALE: {args.check} differs from a fresh extraction of {args.page} (first difference at line {i + 1})")
        return 1
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out} ({len(text.splitlines())} lines)")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
