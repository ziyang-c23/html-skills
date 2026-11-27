"""Minimal HTML tree and selector helper for the lint scripts of skills that build on html-style.

Standard library only (html.parser). Meant for authored pages and their built outputs, not for
arbitrary web pages: it closes void elements, recovers from a missing end tag by popping to the
nearest matching start tag, and ignores stray end tags.

    import pagelib
    doc = pagelib.load("page.src.html")
    for h in doc.select("main h2"):
        print(h.line, h.get("id"), h.text())
    report = pagelib.Report("html-paper/lint")
    report.error(h, "layout/main-chapters", "…")
    sys.exit(report.finish(path))

Selectors: tag, #id, .class, [attr], [attr=value], [attr~=value], [attr^=value], combined into
compound selectors (e.g. section.hs-block[data-kind=definition]), joined by descendant (space)
or child (>) combinators, and selector lists (a, b). No pseudo-classes.
"""
from html.parser import HTMLParser
from pathlib import Path
import re
import sys

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
RAW = {"script", "style"}


class Node:
    __slots__ = ("tag", "attrs", "children", "parent", "line", "data")

    def __init__(self, tag, attrs=None, parent=None, line=0, data=None):
        self.tag, self.attrs, self.parent, self.line, self.data = tag, attrs or {}, parent, line, data
        self.children = []

    # -- content
    def text(self):
        """Visible text, whitespace collapsed; script and style excluded."""
        parts = []

        def go(n):
            if n.tag == "#text":
                parts.append(n.data)
            elif n.tag not in RAW:
                for c in n.children:
                    go(c)
        go(self)
        return re.sub(r"\s+", " ", "".join(parts)).strip()

    def get(self, name, default=None):
        return self.attrs.get(name, default)

    @property
    def classes(self):
        return self.attrs.get("class", "").split()

    def iter(self):
        """This node and all element descendants, document order."""
        if self.tag != "#text":
            yield self
            for c in self.children:
                yield from c.iter()

    def ancestors(self):
        n = self.parent
        while n is not None:
            yield n
            n = n.parent

    def closest(self, selector):
        for a in self.ancestors():
            if a.tag != "#document" and a.matches(selector):
                return a
        return None

    # -- selectors
    def select(self, selector):
        groups = [_parse(s) for s in selector.split(",") if s.strip()]
        return [n for n in self.iter() if n is not self and n.tag != "#document" and any(_match_chain(n, g) for g in groups)]

    def select_one(self, selector):
        found = self.select(selector)
        return found[0] if found else None

    def matches(self, selector):
        return any(_match_chain(self, _parse(s)) for s in selector.split(",") if s.strip())

    def __repr__(self):
        return f"<{self.tag}{' #' + self.attrs['id'] if 'id' in self.attrs else ''} line {self.line}>"


_COMPOUND = re.compile(r"""([a-zA-Z][\w-]*|\*)?((?:[#.][\w-]+|\[[^\]]+\])*)""")
_PART = re.compile(r"""#([\w-]+)|\.([\w-]+)|\[\s*([\w:-]+)\s*(?:([~^]?=)\s*["']?([^"'\]]*)["']?)?\s*\]""")


def _parse(selector):
    tokens = re.findall(r">|[^\s>]+", selector.strip())
    chain, comb = [], " "
    for t in tokens:
        if t == ">":
            comb = ">"
            continue
        m = _COMPOUND.fullmatch(t)
        if not m:
            raise ValueError(f"unsupported selector: {t!r}")
        tag = m.group(1) if m.group(1) not in (None, "*") else None
        conds = []
        for p in _PART.finditer(m.group(2) or ""):
            if p.group(1):
                conds.append(("id", p.group(1)))
            elif p.group(2):
                conds.append(("class", p.group(2)))
            else:
                conds.append(("attr", p.group(3), p.group(4), p.group(5)))
        chain.append((comb, tag, conds))
        comb = " "
    return chain


def _match_one(n, tag, conds):
    if n.tag in ("#text", "#document") or (tag and n.tag != tag.lower()):
        return False
    for c in conds:
        if c[0] == "id" and n.attrs.get("id") != c[1]:
            return False
        if c[0] == "class" and c[1] not in n.classes:
            return False
        if c[0] == "attr":
            _, name, op, val = c
            if name not in n.attrs:
                return False
            v = n.attrs[name]
            if op == "=" and v != val or op == "~=" and val not in v.split() or op == "^=" and not v.startswith(val):
                return False
    return True


def _match_chain(n, chain):
    comb, tag, conds = chain[-1]
    if not _match_one(n, tag, conds):
        return False
    if len(chain) == 1:
        return True
    rest = chain[:-1]
    if comb == ">":
        return n.parent is not None and _match_chain(n.parent, rest)
    return any(_match_chain(a, rest) for a in n.ancestors())


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#document")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = Node(tag, {k: (v if v is not None else "") for k, v in attrs}, self.stack[-1], self.getpos()[0])
        self.stack[-1].children.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack[-1].tag == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].children.append(Node("#text", parent=self.stack[-1], line=self.getpos()[0], data=data))


def parse(text):
    b = _Builder()
    b.feed(text)
    b.close()
    return b.root


def load(path):
    return parse(Path(path).read_text(encoding="utf-8"))


class Report:
    """Findings in one format for every lint: `path:line  severity  rule  message`; exit 1 on errors."""

    def __init__(self, tool):
        self.tool, self.items = tool, []

    def _add(self, sev, node, rule, msg):
        self.items.append((sev, node.line if isinstance(node, Node) else (node or 0), rule, msg))

    def error(self, node, rule, msg):
        self._add("error", node, rule, msg)

    def warning(self, node, rule, msg):
        self._add("warning", node, rule, msg)

    def finish(self, path, stream=sys.stdout):
        errors = sum(1 for i in self.items if i[0] == "error")
        warnings = len(self.items) - errors
        for sev, line, rule, msg in sorted(self.items, key=lambda i: (i[1], i[2])):
            print(f"{path}:{line}  {sev:7}  {rule:28} {msg}", file=stream)
        print(f"{self.tool}: {'FAIL' if errors else 'PASS'} — {errors} error(s), {warnings} warning(s) · {path}", file=stream)
        return 1 if errors else 0
