#!/usr/bin/env python3
"""html-style quality gate (Python 3.8+, standard library only).

    python3 skills/html-style/scripts/check.py                  # every check, compact summary, exit 1 on errors
    python3 skills/html-style/scripts/check.py --root DIR       # check a domain skill built on html-style
    python3 skills/html-style/scripts/check.py --no-builds      # static checks only (skips build freshness, ~1 s)
    python3 skills/html-style/scripts/check.py --json [FILE]    # machine-readable results to FILE, or to stdout
    python3 skills/html-style/scripts/check.py --verbose        # list every finding, not only the first few per rule
    python3 skills/html-style/scripts/check.py --strict         # warnings fail as well

The rules, their severities and the reasons for them are in RULES below and in tests/README.md.
The checker only reads files and runs the examples' own read-only `--check` modes (plus the two
data scripts that print to stdout); it never writes into the repository.
"""
import argparse
import hashlib
import bisect
import gzip
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

HS_ROOT = Path(__file__).resolve().parent.parent   # html-style itself: tokens, deny-list, build.mjs
ROOT = HS_ROOT                                      # the checked root; --root points it at another skill
FAMILY = HS_ROOT.parent                             # sibling skills that build on html-style
IN_MONOREPO = FAMILY.name == "skills" and (FAMILY.parent / "scripts" / "check_repo.py").is_file()
REPO_ROOT = FAMILY.parent if IN_MONOREPO else HS_ROOT
REPO_DOCS = REPO_ROOT / "docs"                      # repository-level docs (research notes): links may point here
REPO_EXAMPLES = REPO_ROOT / "examples"              # repository-level showcase examples (when running inside the repo)
SKILL_MODE = False                                  # True when ROOT is a skill that builds on html-style
TOKENS = HS_ROOT / "assets" / "css" / "tokens.css"
SKIP_DIRS = {"tmp", "node_modules", ".git", "__pycache__"}
TEMPLATE_DIR = HS_ROOT / "assets" / "templates"

# id: (severity, what it checks). Severity is the highest a finding of this rule can have; a few
# rules grade their findings (see the notes) and say so in each message.
RULES = {
    "tokens/single-source": ("error", "custom properties named like design tokens (a tokens.css name or namespace) are declared only in tokens.css"),
    "tokens/component-local": ("error", "custom properties declared in shared CSS are --hs-* (page-local names without --hs-: warning; --i/--x/--y are documented inputs)"),
    "tokens/primitive-private": ("error", "primitive tier --scheme-/--palette-/--hue-/--data-cat-/--data-cool-/--shadow-ink-/--scrim- appears only in tokens.css"),
    "color/raw": ("error", "no hex/rgb()/hsl()/hwb()/lab()/lch()/oklab()/oklch()/color()/named colours in CSS outside tokens.css, page <style> or style="),
    "color/svg-attr": ("warning", "raw colours in SVG presentation attributes (fill, stroke, stop-color …) of pages"),
    "motion/raw-duration": ("error", "no ms/s duration literals outside tokens.css (0s / 0ms allowed)"),
    "motion/raw-easing": ("error", "no cubic-bezier() / linear() easing outside tokens.css"),
    "layout/breakpoint": ("error", "media queries use only 480/768/1024/1200/1440 px; max-width as N−0.02 (x.98)"),
    "type/font-size": ("error", "font-size: px literal = error; rem/clamp literal = warning (scales with the reader's font size but bypasses --text-*); px as a var() fallback = warning; em/% allowed"),
    "layout/z-index": ("error", "z-index literal (not 0/-1/auto) ≥ --z-sticky = error (competes with global layers); smaller = warning (local order; prefer var(--z-raised))"),
    "css/page-layer": ("error", "every page <style> block is exactly one @layer page { … } (unlayered page CSS would override utilities and print)"),
    "offline/resources": ("error", "file:// offline: no remote runtime resources, no module scripts, external scripts are classic + defer"),
    "offline/js-api": ("error", "no fetch()/import()/XMLHttpRequest/importScripts/WebSocket/EventSource in runtime JS (fail under file://)"),
    "links/missing": ("error", "every relative href/src/srcset/url()/@import and Markdown link resolves to an existing file"),
    "links/outside-repo": ("warning", "relative link that leaves the skill (will not resolve when the skill is installed alone); links to the repository's docs/*.md research notes are allowed"),
    "links/fragment": ("error", "in-page #fragment links and page.html#id links resolve to an id (Markdown heading slugs: warning)"),
    "links/section": ("error", "a Markdown link followed by 「节名」 or §N names a heading of the linked file; content-system 「节名」 without a link names a heading of html-style's content-system"),
    "html/duplicate-id": ("error", "no duplicate id in a page"),
    "html/idref": ("warning", "aria-labelledby/-describedby/-controls, for, headers … point to an id in the static HTML (JS may create some at runtime)"),
    "build/placeholder": ("error", "no leftover {{…}}, [[…]], unmatched <!--@…--> or <!--x:…--> in built pages"),
    "build/fresh": ("error", "each example's own --check (fresh build == committed index.html), generated docs, deterministic data scripts"),
    "version/consistent": ("error", "the release version is written only where it belongs and agrees there: SKILL.md metadata.version, package.json version, CHANGELOG top entry, HtmlStyle.version"),
    "version/restraint": ("error", "no product version strings (vN.N, 版本 N.N) in page text or prose docs; CHANGELOG, metadata, code literals and tool/dependency versions are exempt"),
    "release/private-name": ("error", "no private name from scripts/release-denylist.txt (stored as SHA-256 of lowercase tokens) in any text file of the repository"),
    "release/local-path": ("error", "no absolute local paths (/Users/…, /home/…, /sessions/…, C:\\Users\\…) or sandbox markers (~/tools, env.sh) in any text file"),
    "release/process": ("error", "no process residue (round N, 本轮, orchestrator, sub-agent, worker names) outside CHANGELOG; docs carry no change narration (\"2026-11-23 修复\", \"此前的…\")"),
    "release/skill-conflict": ("error", "exactly one SKILL.md in the checked tree (node_modules/ excepted): nested copies confuse skill discovery"),
    "budget/bytes": ("info", "sizes of CSS / JS / fonts / pages, raw and gzip -9"),
}

ALLOWED_INPUTS = {"--i", "--x", "--y"}      # documented author/runtime inputs (stagger index, hotspot position)
PRIMITIVE = re.compile(r"(?<![\w-])--(?:scheme|palette|hue|data-cat|data-cool|shadow-ink|scrim)-[\w-]*")
BREAK_MIN = {480, 768, 1024, 1200, 1440}
BREAK_MAX = {round(b - 0.02, 2) for b in BREAK_MIN}
NAMED_COLORS = set("""aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet
brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan
darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred
darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue
dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green
greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon
lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon
lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta
maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen
mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab
orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum
powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna
silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet
wheat white whitesmoke yellow yellowgreen""".split())
# transparent / currentColor and the CSS system colours (Canvas, CanvasText, Highlight …) adapt to the
# reader's settings and forced-colors mode, so they are not "raw" brand values.
MASK_PROPS = {"mask", "mask-image", "-webkit-mask", "-webkit-mask-image"}   # alpha only, colour is invisible

HEX = re.compile(r"(?<![\w&-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])")
COLOR_FN = re.compile(r"(?<![\w-])(rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(", re.I)
IDENT = re.compile(r"(?<![\w-])([a-zA-Z][a-zA-Z-]*)(?![\w(-])")
DURATION = re.compile(r"(?<![\w.#-])-?(\d*\.?\d+)(ms|s)(?![\w-])")
EASING_FN = re.compile(r"(?<![\w-])(cubic-bezier|linear)\(")
LENGTH = re.compile(r"(?<![\w.#-])(\d*\.?\d+)(px|rem)(?![\w-])")
DECL = re.compile(r"^\s*(--[\w-]+|-?[a-zA-Z][\w-]*)\s*:(.*)$", re.S)


# ------------------------------------------------------------------------------------------ util
def rel(p):
    """Path for messages: relative to the checked root, else to the skill family (never absolute)."""
    for base in (ROOT, FAMILY.parent):
        try:
            return Path(p).resolve().relative_to(base.resolve()).as_posix()
        except ValueError:
            continue
    return Path(p).name


def walk(suffixes, base=None):
    out = []
    for d, dirs, files in os.walk(ROOT if base is None else base):   # ROOT read at call time (--root rebinds it)
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in sorted(files):
            if f.endswith(suffixes):
                out.append(Path(d) / f)
    return out


def read(p):
    return Path(p).read_text(encoding="utf-8", errors="replace")


class Lines:
    """offset -> 1-based line number."""
    def __init__(self, text, first=1):
        self.nl = [i for i, c in enumerate(text) if c == "\n"]
        self.first = first

    def __call__(self, offset):
        return self.first + bisect.bisect_left(self.nl, offset)


def blank(m):
    return re.sub(r"[^\n]", " ", m.group(0))


def css_views(text):
    """(code, bare): comments blanked; additionally string and url() contents blanked. Offsets kept."""
    code = re.sub(r"/\*.*?\*/", blank, text, flags=re.S)
    bare = re.sub(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', lambda m: m.group(0)[0] + " " * (len(m.group(0)) - 2) + m.group(0)[-1], code)
    bare = re.sub(r"url\([^)]*\)", lambda m: "url(" + " " * (len(m.group(0)) - 5) + ")", bare, flags=re.I)
    return code, bare


def css_walk(bare):
    """Yield ('prelude', text, offset, stack) and ('decl', prop, value, value_offset, stack)."""
    stack, start = [], 0
    for i, ch in enumerate(bare):
        if ch == "{":
            seg = bare[start:i]
            lead = len(seg) - len(seg.lstrip())
            yield ("prelude", seg.strip(), start + lead, tuple(stack))
            stack.append(seg.strip())
            start = i + 1
        elif ch in ";}":
            seg = bare[start:i]
            m = DECL.match(seg)
            if m and not seg.lstrip().startswith("@"):
                yield ("decl", m.group(1), m.group(2), start + m.start(2), tuple(stack))
            elif seg.strip().startswith("@"):
                lead = len(seg) - len(seg.lstrip())
                yield ("statement", seg.strip(), start + lead, tuple(stack))
            if ch == "}" and stack:
                stack.pop()
            start = i + 1


def inline_decls(style):
    """Declarations of a style="" attribute: [(prop, value with strings/url() blanked, offset)]."""
    _, bare = css_views(style)
    out, start = [], 0
    for part in bare.split(";"):
        m = DECL.match(part)
        if m:
            out.append((m.group(1), m.group(2), start + m.start(2)))
        start += len(part) + 1
    return out


def enclosing_fn(value, pos):
    depth = 0
    for i in range(pos - 1, -1, -1):
        c = value[i]
        if c == ")":
            depth += 1
        elif c == "(":
            if depth == 0:
                m = re.search(r"([\w-]+)\s*$", value[:i])
                return m.group(1).lower() if m else ""
            depth -= 1
    return None


def strip_js_comments(src):
    src = re.sub(r"/\*.*?\*/", blank, src, flags=re.S)
    return re.sub(r"(?<![:\\'\"/])//[^\n]*", blank, src)


# ------------------------------------------------------------------------------------------ HTML
class Page(HTMLParser):
    """Collects what the checks need from one HTML file."""
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.elements, self.ids, self.styles, self.scripts, self.comments = [], [], [], [], []
        self._raw = None
        self.feed(text)
        self.close()

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        a = {k: (v if v is not None else "") for k, v in attrs}
        self.elements.append((tag, a, line))
        if "id" in a:
            self.ids.append((a["id"], line))
        if tag == "a" and a.get("name"):
            self.ids.append((a["name"], line))
        if tag in ("style", "script"):
            self._raw = (tag, a, line)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in ("style", "script"):
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self._raw:
            tag, a, line = self._raw
            (self.styles if tag == "style" else self.scripts).append((a, data, self.getpos()[0]))
            self._raw = None

    def handle_endtag(self, tag):
        if self._raw and self._raw[0] == tag:          # empty element: <script src=…></script>
            t, a, line = self._raw
            (self.styles if t == "style" else self.scripts).append((a, "", line))
            self._raw = None

    def handle_comment(self, data):
        self.comments.append((data, self.getpos()[0]))


# ------------------------------------------------------------------------------------------ checker
class Checker:
    def __init__(self):
        self.findings = []
        self.scope = {}
        self.tokens_text = read(TOKENS)
        names = re.findall(r"(?<![\w-])(--[\w-]+)\s*:", css_views(self.tokens_text)[0])
        self.token_names = set(names)
        self.token_ns = {re.match(r"--([a-z0-9]+)", n).group(1) for n in names}
        z = {n: v for n, v in re.findall(r"(--z-[\w-]+)\s*:\s*(-?\d+)\s*;", self.tokens_text)}
        self.z_threshold = int(z.get("--z-sticky", 20))
        self.parsed = {}
        if SKILL_MODE:
            # A skill that builds on html-style: its pages are sources (*.src.html — templates and the
            # sources of its examples) that link html-style:… and are turned into single files by
            # scripts/build.mjs. The built files are checked for freshness, not re-linted (they carry
            # html-style's inlined CSS). A skill ships no CSS of its own; any found is held to the
            # shared-CSS rules.
            self.examples_dir = ROOT / "examples"
            self.shared_css = sorted(walk((".css",), ROOT))
            self.pages = []
            self.src_pages = []
            self.template = sorted(walk((".src.html",), ROOT))
            self.runtime_js = sorted(walk((".js",), ROOT))
            return
        self.shared_css = [p for p in walk((".css",), ROOT / "assets" / "css") if p != TOKENS]
        self.examples_dir = REPO_EXAMPLES if REPO_EXAMPLES.is_dir() else (ROOT / "examples")
        self.pages = sorted(p for p in walk((".html",), self.examples_dir) if not p.name.endswith(".src.html"))
        self.src_pages = sorted(p for p in walk((".src.html",), self.examples_dir))
        self.template = sorted(walk((".html",), TEMPLATE_DIR))
        self.runtime_js = sorted(walk((".js",), ROOT / "assets" / "js")) + sorted(walk((".js",), self.examples_dir))

    def add(self, rule, path, line, message, severity=None):
        self.findings.append({"rule": rule, "severity": severity or RULES[rule][0], "path": rel(path),
                              "line": line, "message": message})

    def page(self, p):
        if p not in self.parsed:
            self.parsed[p] = Page(read(p))
        return self.parsed[p]

    # -------------------------------------------------------------- CSS value rules (shared + pages)
    def css_value_rules(self, path, prop, value, line, where):
        """Colour, duration, easing, font-size, z-index and custom-property naming for one declaration."""
        p = prop.lower() if not prop.startswith("--") else prop
        v = value.strip()
        if not v:
            return
        # custom properties
        if prop.startswith("--"):
            ns = re.match(r"--([a-z0-9]+)", prop)
            if prop in self.token_names or (ns and ns.group(1) in self.token_ns):
                self.add("tokens/single-source", path, line, f"{prop} is a design-token name (defined or namespaced in tokens.css); declare it there, or use --hs-* for a local variable")
            elif not prop.startswith("--hs-") and prop not in ALLOWED_INPUTS:
                sev = "error" if where == "shared" else "warning"
                self.add("tokens/component-local", path, line, f"{prop}: local custom properties should be --hs-<component>-*" + ("" if where == "shared" else " (page-local)"), sev)
        # colours (one finding per declaration, listing every raw value in it)
        if p not in MASK_PROPS:
            raw = [m.group(0) for m in HEX.finditer(v)] + [m.group(1) + "()" for m in COLOR_FN.finditer(v)]
            raw += [m.group(1) for m in IDENT.finditer(v) if m.group(1).lower() in NAMED_COLORS]
            if raw:
                self.add("color/raw", path, line, f"{prop}: raw colour {', '.join(raw)}; use a --color-* token")
        # motion
        durs = [m.group(0).strip() for m in DURATION.finditer(v) if float(m.group(1)) != 0]
        if durs:
            self.add("motion/raw-duration", path, line, f"{prop}: raw duration {', '.join(durs)}; use a --duration-* / --stagger-* token")
        eases = [m.group(1) + "()" for m in EASING_FN.finditer(v)]
        if eases:
            self.add("motion/raw-easing", path, line, f"{prop}: raw easing {', '.join(eases)}; use an --ease-* token")
        # font size: px outside var() = error; px as a var() fallback, rem or clamp() = warning
        if p in ("font-size", "font"):
            px, fallback, other = [], [], []
            for m in LENGTH.finditer(v):
                if float(m.group(1)) == 0:
                    continue
                fn = enclosing_fn(v, m.start())
                (fallback if fn == "var" else px if m.group(2) == "px" else other).append(m.group(0))
            if px:
                self.add("type/font-size", path, line, f"{prop}: raw px size {', '.join(px)} ignores the reader's font-size setting; use a --text-* token or em", "error")
            elif other:
                self.add("type/font-size", path, line, f"{prop}: raw size {', '.join(other)} bypasses the --text-* scale", "warning")
            elif fallback:
                self.add("type/font-size", path, line, f"{prop}: {', '.join(fallback)} as a var() fallback (SVG text in user units) — prefer a --text-* token", "warning")
        # z-index
        if p == "z-index" and re.fullmatch(r"-?\d+", v.replace("!important", "").strip()):
            n = int(v.replace("!important", "").strip())
            if n not in (0, -1):
                if n >= self.z_threshold:
                    self.add("layout/z-index", path, line, f"z-index: {n} competes with the global layers (--z-sticky = {self.z_threshold} …); use a --z-* token", "error")
                else:
                    self.add("layout/z-index", path, line, f"z-index: {n} literal (local stacking order); prefer var(--z-raised) or calc() on a --z-* token", "warning")

    def media_rule(self, path, line, cond):
        for m in re.finditer(r"\(\s*(min|max)-(width|height|device-width|device-height)\s*:\s*([\d.]+)\s*([a-z%]+)\s*\)", cond, re.I):
            kind, feat, num, unit = m.group(1).lower(), m.group(2).lower(), float(m.group(3)), m.group(4).lower()
            if "height" in feat:
                self.add("layout/breakpoint", path, line, f"@media ({kind}-{feat}: {m.group(3)}{unit}) — height query, outside the width breakpoint set", "warning")
                continue
            if unit != "px":
                self.add("layout/breakpoint", path, line, f"@media ({kind}-{feat}: {m.group(3)}{unit}) — breakpoints are px: 480/768/1024/1200/1440")
            elif kind == "min" and num not in BREAK_MIN:
                self.add("layout/breakpoint", path, line, f"@media (min-width: {m.group(3)}px) — not one of 480/768/1024/1200/1440")
            elif kind == "max" and round(num, 2) not in BREAK_MAX:
                hint = f"; use {num - 0.02:.2f}px" if num in BREAK_MIN else ""
                self.add("layout/breakpoint", path, line, f"@media (max-width: {m.group(3)}px) — max-width must be a .98 form (479.98/767.98/1023.98/1199.98/1439.98){hint}")
        for m in re.finditer(r"\(\s*(?:(width|height)\s*(<=|>=|<|>)\s*([\d.]+)([a-z]+)|([\d.]+)([a-z]+)\s*(<=|>=|<|>)\s*(width|height))", cond, re.I):
            feat = (m.group(1) or m.group(8)).lower()
            num, unit = float(m.group(3) or m.group(5)), (m.group(4) or m.group(6)).lower()
            if feat == "height":
                self.add("layout/breakpoint", path, line, f"@media range on height ({m.group(0).strip('( ')}) — outside the width breakpoint set", "warning")
            elif unit != "px" or (num not in BREAK_MIN and round(num, 2) not in BREAK_MAX):
                self.add("layout/breakpoint", path, line, f"@media range {m.group(0).strip('( ')} — use 480/768/1024/1200/1440 px")

    def scan_css(self, path, text, first_line=1, where="shared"):
        code, bare = css_views(text)
        line_of = Lines(text, first_line)
        for item in css_walk(bare):
            if item[0] == "decl":
                _, prop, value, off, _stack = item
                self.css_value_rules(path, prop, value, line_of(off), where)
            elif item[0] == "prelude":
                _, prelude, off, _stack = item
                pl = prelude.lower()
                if pl.startswith("@media"):
                    self.media_rule(path, line_of(off), prelude)
                elif pl.startswith("@property") and re.search(r"--color-[\w-]+", prelude):
                    self.add("tokens/single-source", path, line_of(off), f"{prelude}: never register theme colour tokens with @property (breaks light-dark() local dark islands)")
            elif item[0] == "statement":
                _, stmt, off, _stack = item
                if stmt.lower().startswith("@import") and re.search(r"\b(screen|print|and|\()", stmt[7:].split(")", 1)[-1]):
                    self.media_rule(path, line_of(off), stmt)
        for m in PRIMITIVE.finditer(code):
            self.add("tokens/primitive-private", path, line_of(m.start()), f"primitive {m.group(0)} used outside tokens.css; use the semantic token")
        return code

    # -------------------------------------------------------------- rules
    def check_css(self):
        for p in self.shared_css:
            self.scan_css(p, read(p), 1, "shared")
        self.scope["shared CSS files"] = len(self.shared_css)

    def check_pages(self):
        n_style = n_inline = 0
        for p in self.pages + self.template:
            pg = self.page(p)
            for attrs, css, line in pg.styles:
                n_style += 1
                self.scan_css(p, css, line, "page")
                stripped = re.sub(r"/\*.*?\*/", "", css, flags=re.S).strip()
                _, bare = css_views(stripped)
                top, depth, start = [], 0, 0
                for i, ch in enumerate(bare):
                    if ch == "{":
                        if depth == 0:
                            top.append(bare[start:i].strip())
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if depth == 0:
                            start = i + 1
                trailing = bare[start:].strip() if depth == 0 else ""
                if top != ["@layer page"] or trailing:
                    self.add("css/page-layer", p, line, f"<style> must contain exactly one '@layer page {{ … }}' block (found top-level: {top or ['(none)']}{', plus ' + repr(trailing[:30]) if trailing else ''})")
            for tag, a, line in pg.elements:
                if "style" in a and a["style"].strip():
                    n_inline += 1
                    for prop, value, _ in inline_decls(a["style"]):
                        self.css_value_rules(p, prop, value, line, "page")
                    for m in PRIMITIVE.finditer(a["style"]):
                        self.add("tokens/primitive-private", p, line, f"primitive {m.group(0)} in style=\"\"; use the semantic token")
                for attr in ("fill", "stroke", "stop-color", "flood-color", "lighting-color", "color"):
                    v = a.get(attr, "").strip()
                    if not v or attr == "color" and tag not in ("svg", "g", "path", "text", "rect", "circle", "line", "polyline", "polygon", "ellipse", "use", "tspan"):
                        continue
                    if HEX.search(v) or COLOR_FN.search(v) or v.lower() in NAMED_COLORS:
                        self.add("color/svg-attr", p, line, f"<{tag} {attr}=\"{v}\">: raw colour in an SVG attribute; use a .ch-* class or currentColor")
                if "media" in a and tag in ("link", "source", "style"):
                    self.media_rule(p, line, a["media"])
        self.scope["page <style> blocks"] = n_style
        self.scope["style= attributes"] = n_inline

    def check_offline(self):
        remote = re.compile(r"^\s*(?:https?:)?//", re.I)
        for p in self.pages + self.template:
            pg = self.page(p)
            for tag, a, line in pg.elements:
                attrs = {"script": ["src"], "img": ["src", "srcset"], "source": ["src", "srcset"], "video": ["src", "poster"],
                         "audio": ["src"], "iframe": ["src"], "embed": ["src"], "object": ["data"], "track": ["src"],
                         "image": ["href", "xlink:href"], "use": ["href", "xlink:href"]}.get(tag, [])
                if tag == "link" and set(a.get("rel", "").lower().split()) & {"stylesheet", "preload", "modulepreload", "icon", "manifest", "prefetch"}:
                    attrs = ["href"]
                for at in attrs:
                    if remote.match(a.get(at, "")):
                        self.add("offline/resources", p, line, f"<{tag} {at}=\"{a[at][:80]}\"> loads a remote resource; pages must work offline from file://")
                if tag == "script":
                    if a.get("type", "").lower() == "module":
                        self.add("offline/resources", p, line, "<script type=\"module\"> fails under file:// (CORS); use a classic script")
                    if a.get("src") and "defer" not in a:
                        self.add("offline/resources", p, line, f"<script src=\"{a['src']}\"> without defer; external scripts are classic + defer")
            for attrs, css, line in pg.styles:
                for m in re.finditer(r"(?:@import\s+(?:url\()?|url\()\s*['\"]?((?:https?:)?//[^'\")\s]+)", css, re.I):
                    self.add("offline/resources", p, line, f"CSS loads a remote resource: {m.group(1)[:80]}")
        for p in self.shared_css:
            text = read(p)
            for m in re.finditer(r"(?:@import\s+(?:url\()?|url\()\s*['\"]?((?:https?:)?//[^'\")\s]+)", text, re.I):
                self.add("offline/resources", p, Lines(text)(m.start()), f"CSS loads a remote resource: {m.group(1)[:80]}")
        api = re.compile(r"(?<![\w$.])(fetch\s*\(|import\s*\(|XMLHttpRequest|importScripts\s*\(|new\s+WebSocket\s*\(|new\s+EventSource\s*\(|navigator\.serviceWorker)")
        sources = [(p, read(p), 1) for p in self.runtime_js]
        for p in self.pages + self.template:
            for a, code, line in self.page(p).scripts:
                if code.strip() and a.get("type", "text/javascript").lower() in ("", "text/javascript", "application/javascript", "module"):
                    sources.append((p, code, line))
        for p, code, first in sources:
            stripped = strip_js_comments(code)
            for m in api.finditer(stripped):
                self.add("offline/js-api", p, Lines(code, first)(m.start()), f"{m.group(1).strip()} … does not work from file://")
            for m in PRIMITIVE.finditer(stripped):
                self.add("tokens/primitive-private", p, Lines(code, first)(m.start()), f"primitive {m.group(0)} read in JS; use the semantic token")
        self.scope["runtime JS files"] = len(self.runtime_js)

    # -------------------------------------------------------------- links
    def link_targets_html(self, p, pg):
        out = []
        for tag, a, line in pg.elements:
            for at in ("href", "src", "poster", "data", "xlink:href", "action"):
                if a.get(at):
                    out.append((a[at], line, tag, at))
            for at in ("srcset", "imagesrcset"):
                if a.get(at):
                    for part in a[at].split(","):
                        u = part.strip().split()
                        if u:
                            out.append((u[0], line, tag, at))
            if a.get("data-hs-open", "").startswith("#"):
                out.append((a["data-hs-open"], line, tag, "data-hs-open"))
        for attrs, css, line in pg.styles:
            for m in re.finditer(r"url\(\s*['\"]?([^'\")]+)", css):
                out.append((m.group(1).strip(), line, "style", "url()"))
        return out

    def md_links(self, text):
        t = re.sub(r"(?ms)^(```|~~~).*?^\1[^\n]*$", blank, text)
        t = re.sub(r"`[^`\n]*`", blank, t)
        line_of = Lines(t)
        out = []
        for m in re.finditer(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+[\"'(][^)]*)?\)", t):
            out.append((m.group(1), line_of(m.start())))
        for m in re.finditer(r"(?m)^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)", t):
            out.append((m.group(1), line_of(m.start())))
        for m in re.finditer(r"\s(?:href|src)=\"([^\"]+)\"", t):
            out.append((m.group(1), line_of(m.start())))
        return out

    def md_slugs(self, path):
        slugs, seen = set(), {}
        text = read(path)
        text = re.sub(r"(?ms)^(```|~~~).*?^\1[^\n]*$", "", text)
        for m in re.finditer(r"(?m)^#{1,6}\s+(.*?)\s*#*\s*$", text):
            h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m.group(1))
            h = re.sub(r"[`*_~]|<[^>]+>", "", h).strip().lower()
            s = re.sub(r"[^\w\- ]", "", h).replace(" ", "-")
            n = seen.get(s, 0)
            seen[s] = n + 1
            slugs.add(s if n == 0 else f"{s}-{n}")
        slugs.update(re.findall(r"<a\s+(?:id|name)=\"([^\"]+)\"", text))
        return slugs

    # ---- section references: [file.md](…)「节名」, [file.md](…) §N, and content-system 「节名」
    SEC_SEP = " （(：:·—–-，、/"
    LINK_SEC = re.compile(r"\]\(\s*<?([^)\s>#]+\.md)(?:#[^)\s>]*)?>?\)((?:「[^」\n]+」)+)")
    LINK_NUM = re.compile(r"\]\(\s*<?([^)\s>#]+\.md)(?:#[^)\s>]*)?>?\)\s?(§\s?\d+(?:\.\d+)?(?:\s?[–\-、,，]\s?§?\s?\d+(?:\.\d+)?)*)")
    CS_ALIAS = re.compile(r"content-system\s?((?:「[^」\n]+」)+)")

    @staticmethod
    def heading_name(h):
        h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
        h = re.sub(r"[`*_]", "", h).strip()
        h = re.sub(r"^(§\s?)?\d+(\.\d+)*\.?\s+", "", h)              # "4. 论断与证据" / "§3 颜色" → the name
        return re.sub(r"\s+", " ", h).strip()

    def md_headings(self, path):
        text = re.sub(r"(?ms)^(```|~~~).*?^\1[^\n]*$", "", read(path))
        raw = re.findall(r"(?m)^#{1,6}\s+(.*?)\s*#*\s*$", text)
        return raw, [self.heading_name(h) for h in raw]

    def section_ok(self, name, names):
        """A cited name matches a heading exactly, or a heading's lead/tail part before/after a separator
        ("取材" matches "取材：只用核实过的一手材料"; "实验设置卡" matches "实验设置卡 Setup card")."""
        x = self.heading_name(name)
        for h in names:
            if h == x:
                return True
            if len(h) > len(x) and ((h.startswith(x) and h[len(x)] in self.SEC_SEP) or (h.endswith(x) and h[-len(x) - 1] in self.SEC_SEP)):
                return True
        return False

    def check_sections(self):
        n = 0
        cs = HS_ROOT / "references" / "content-system.md"
        for p in walk((".md",)):
            text = read(p)
            code = re.sub(r"(?ms)^(```|~~~).*?^\1[^\n]*$", lambda m: "\n" * m.group(0).count("\n"), text)
            code = re.sub(r"`[^`\n]*`", lambda m: " " * len(m.group(0)), code)
            refs = []
            for m in self.LINK_SEC.finditer(code):
                refs.append((m, p.parent / m.group(1), re.findall(r"「([^」]+)」", m.group(2)), []))
            for m in self.LINK_NUM.finditer(code):
                refs.append((m, p.parent / m.group(1), [], re.findall(r"\d+(?:\.\d+)?", m.group(2))))
            for m in self.CS_ALIAS.finditer(code):
                if code[max(0, m.start() - 1):m.start()] == "/" or "](" in code[m.start():m.start() + 40].split("「")[0]:
                    continue                                       # part of a link path; LINK_SEC handles it
                refs.append((m, cs, re.findall(r"「([^」]+)」", m.group(1)), []))
            for m, target, names, nums in refs:
                target = Path(os.path.normpath(target))
                if not target.is_file():
                    continue                                       # a missing file is links/missing's finding
                raw, heads = self.md_headings(target)
                line = Lines(code)(m.start())
                for x in names:
                    n += 1
                    if not self.section_ok(x, heads):
                        self.add("links/section", p, line, f"「{x}」 is not a heading of {rel(target)}")
                for num in nums:
                    n += 1
                    if not any(re.match(rf"^(§\s?)?{re.escape(num)}(\.|\s|$)", h.strip()) for h in raw):
                        self.add("links/section", p, line, f"§{num} is not a numbered heading of {rel(target)}")
        self.scope["section references"] = n

    def ids_of(self, p):
        return {i for i, _ in self.page(p).ids}

    def check_links(self):
        skip = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//|\{\{|<)")
        n_links = 0
        checked_files = []

        def resolve(origin_dir, url, path, line, built, check_fragment=True):
            nonlocal n_links
            url = url.strip()
            if url.startswith("html-style:"):
                n_links += 1
                hs_path = urllib.parse.unquote(url[len("html-style:"):].split("#", 1)[0].split("?", 1)[0]).lstrip("/")
                if not (HS_ROOT / hs_path).exists():
                    self.add("links/missing", path, line, f"{url!r} → html-style/{hs_path} does not exist")
                return
            if not url or skip.match(url):
                return
            n_links += 1
            file_part, _, frag = url.partition("#")
            file_part = urllib.parse.unquote(file_part.split("?", 1)[0])
            if file_part.startswith("/"):
                self.add("links/missing", path, line, f"absolute path {url!r} does not resolve under file://; use a relative path")
                return
            if not file_part:                                     # in-page fragment
                if not (built and check_fragment and frag):
                    return
                if path.suffix == ".md":
                    if urllib.parse.unquote(frag).lower() not in self.md_slugs(path):
                        self.add("links/fragment", path, line, f"#{frag}: no heading slug '{frag}' in this file (GitHub-style slugs)", "warning")
                elif urllib.parse.unquote(frag) not in self.ids_of(path):
                    self.add("links/fragment", path, line, f"#{frag} has no matching id in this page")
                return
            target = Path(os.path.normpath(os.path.join(origin_dir, file_part)))
            try:
                target.relative_to(ROOT)
                shown = rel(target)
            except ValueError:
                shown = os.path.relpath(target, ROOT)
                inside_family = SKILL_MODE and str(target).startswith(str(FAMILY) + os.sep)
                inside_repo = (not SKILL_MODE) and REPO_ROOT != HS_ROOT and (
                    str(target).startswith(str(REPO_ROOT) + os.sep) or target == REPO_ROOT
                ) and not str(target).startswith(str(FAMILY) + os.sep)
                repo_docs = str(target).startswith(str(REPO_DOCS) + os.sep)
                if (repo_docs and target.suffix == ".md") or inside_repo:
                    pass        # repository-level docs, examples, tests, CHANGELOG: resolve in a repo clone
                elif not inside_family:
                    self.add("links/outside-repo", path, line, f"{url!r} leaves the repository")
            if not os.path.lexists(target):
                self.add("links/missing", path, line, f"{url!r} → {shown} does not exist")
                return
            if frag and check_fragment and target.is_file():
                if target.suffix == ".html" and not target.name.endswith(".src.html"):
                    if urllib.parse.unquote(frag) not in self.ids_of(target):
                        self.add("links/fragment", path, line, f"{url!r}: no id=\"{frag}\" in {rel(target)}")
                elif target.suffix == ".md":
                    if urllib.parse.unquote(frag).lower() not in self.md_slugs(target):
                        self.add("links/fragment", path, line, f"{url!r}: no heading slug '{frag}' in {rel(target)} (GitHub-style slugs)", "warning")

        for p in self.pages + self.src_pages + self.template:
            pg = self.page(p)
            origin = p.parent
            built = not p.name.endswith(".src.html")
            for url, line, tag, at in self.link_targets_html(p, pg):
                if at == "data-hs-open":
                    if built and url[1:] not in self.ids_of(p):
                        self.add("links/fragment", p, line, f"data-hs-open=\"{url}\" has no matching id in this page")
                    continue
                resolve(str(origin), url, p, line, built)
            checked_files.append(p)
        for p in self.shared_css:
            text = read(p)
            code = css_views(text)[0]
            for m in re.finditer(r"(?:@import\s+(?:url\()?|url\()\s*['\"]?([^'\")\s;]+)", code):
                resolve(str(p.parent), m.group(1), p, Lines(text)(m.start()), True, False)
            checked_files.append(p)
        for p in walk((".md",)):
            for url, line in self.md_links(read(p)):
                resolve(str(p.parent), url, p, line, True)
            checked_files.append(p)
        self.check_sections()
        self.scope["files checked for links"] = len(checked_files)
        self.scope["relative links"] = n_links

    def check_ids(self):
        refs = ("aria-labelledby", "aria-describedby", "aria-controls", "aria-owns", "aria-activedescendant",
                "aria-details", "aria-errormessage", "aria-flowto", "for", "headers", "list", "form")
        for p in self.pages + self.template:
            pg = self.page(p)
            seen = {}
            for i, line in pg.ids:
                if i in seen:
                    self.add("html/duplicate-id", p, line, f"id=\"{i}\" already used on line {seen[i]}")
                else:
                    seen[i] = line
            for tag, a, line in pg.elements:
                for at in refs:
                    if at in a and not (at == "for" and tag == "output"):
                        for ref in a[at].split():
                            if ref not in seen:
                                self.add("html/idref", p, line, f"<{tag} {at}=\"{ref}\">: no element with this id in the static HTML")
                if tag == "output" and "for" in a:
                    for ref in a["for"].split():
                        if ref not in seen:
                            self.add("html/idref", p, line, f"<output for=\"{ref}\">: no element with this id in the static HTML")

    def check_placeholders(self):
        for p in self.pages:
            text = read(p)
            line_of = Lines(text)
            for m in re.finditer(r"\{\{\s*[=@]?[\w.+-]+(?:\|\w+)?\s*\}\}", text):
                self.add("build/placeholder", p, line_of(m.start()), f"unresolved placeholder {m.group(0)}")
            for m in re.finditer(r"\[\[\w+\]\]", text):
                self.add("build/placeholder", p, line_of(m.start()), f"unresolved placeholder {m.group(0)}")
            for opener, closer in (("<!--@", "<!--/@"), ("<!--x:", "<!--/x:")):
                opens = re.findall(re.escape(opener) + r"([^>]*?)-->", text)
                closes = re.findall(re.escape(closer) + r"([^>]*?)-->", text)
                for name in set(opens) | set(closes):
                    if opens.count(name) != closes.count(name):
                        i = text.find(opener + name) if name in opens else text.find(closer + name)
                        self.add("build/placeholder", p, line_of(max(i, 0)), f"{opener}{name}--> opened {opens.count(name)}× / closed {closes.count(name)}× (unmatched marker)")
        self.scope["built pages"] = len(self.pages)

    # -------------------------------------------------------------- versions
    def check_versions(self):
        """The release version lives in SKILL.md metadata, package.json and the CHANGELOG top entry,
        plus HtmlStyle.version for page scripts; all four must agree. Elsewhere a version number would
        be noise in the prose (version/restraint), so code headers carry none."""
        found = {}
        skill = read(ROOT / "SKILL.md") if (ROOT / "SKILL.md").exists() else ""
        fm = re.match(r"---\n(.*?)\n---", skill, re.S)
        m = re.search(r"^\s+version:\s*['\"]?([^'\"\s]+)", fm.group(1), re.M) if fm else None
        found["SKILL.md metadata.version"] = {"path": "SKILL.md", "version": m.group(1) if m else None}
        if SKILL_MODE:
            if not m:
                self.add("version/consistent", ROOT / "SKILL.md", None, "SKILL.md metadata.version is missing")
            self.versions = {"status": "ok" if m else "fail", "sources": found}
            return
        try:
            pkg = json.loads(read(ROOT / "package.json"))
            found["package.json version"] = {"path": "package.json", "version": pkg.get("version")}
        except (OSError, ValueError):
            found["package.json version"] = {"path": "package.json", "version": None}
        changelog = (ROOT / "CHANGELOG.md") if (ROOT / "CHANGELOG.md").exists() else (REPO_ROOT / "CHANGELOG.md")
        if changelog.exists() or REPO_ROOT != HS_ROOT:
            m = re.search(r"^##\s+\[?(v?\d+\.\d+(?:\.\d+)?)", read(changelog), re.M) if changelog.exists() else None
            found["CHANGELOG top entry"] = {"path": rel(changelog) if changelog.exists() else "CHANGELOG.md", "version": m.group(1) if m else None}
        core = ROOT / "assets" / "js" / "html-style.js"
        m = re.search(r"^\s*version:\s*'([^']+)'", read(core), re.M) if core.exists() else None
        found["HtmlStyle.version"] = {"path": "assets/js/html-style.js", "version": m.group(1) if m else None}

        def norm(v):
            if not v:
                return None
            parts = [int(x) for x in re.findall(r"\d+", v)[:3]]
            return tuple(parts + [0] * (3 - len(parts)))

        values = {k: norm(v["version"]) for k, v in found.items()}
        status = "ok"
        for k, v in values.items():
            if v is None:
                status = "fail"
                target_path = changelog if k == "CHANGELOG top entry" else (ROOT / found[k]["path"])
                self.add("version/consistent", target_path, None, f"{k}: no version found")
        if len({v for v in values.values() if v}) > 1:
            status = "fail"
            self.add("version/consistent", ROOT / "SKILL.md", None, "versions disagree: " + "; ".join(f"{k} = {v['version']}" for k, v in found.items()))
        self.versions = {"status": status, "sources": found}

    # -------------------------------------------------------------- release hygiene
    VERSION_IN_TEXT = re.compile(r"(?<![\w.@/-])v\d+\.\d+(?:\.\d+)?(?![\w.])|版本\s*\d+\.\d+")
    LOCAL_PATH = re.compile(r"(?<![\w])(?:/Users/[A-Za-z]|/home/[A-Za-z]|/sessions/[a-z]|[A-Za-z]:\\\\?Users\\\\?)|~/tools\b|\benv\.sh\b")
    # Docs describe the system as it is; when something changed belongs in CHANGELOG.md.
    NARRATION = re.compile(r"20\d\d-\d\d-\d\d\s?(?:修复|修正|起|改为|改成|补上)|此前(?:的|会|只|是|在)|修复前|曾经的")
    PROCESS = re.compile(r"本轮|\bround[ -]?\d+\b|\borchestrator\b|子代理|\bsub-?agents?\b|\bjs-core2\b|\bjs-ui\b|\bjs-spatial\b|\bdocs-sync\b|\bcore-audit\b|\bui-audit\b", re.I)
    TEXT_EXT = (".md", ".html", ".css", ".js", ".mjs", ".cjs", ".py", ".json", ".yaml", ".yml", ".txt", ".svg", ".toml")

    def release_files(self):
        """Every text file in the tree that a clone would contain (tmp/ is ignored by git and is
        excluded; node_modules/ and .git/ are not part of the source)."""
        out = []
        roots = [ROOT] + ([self.examples_dir] if (not SKILL_MODE and self.examples_dir == REPO_EXAMPLES and self.examples_dir.is_dir()) else [])
        for base in roots:
            for d, dirs, files in os.walk(base):
                dirs[:] = sorted(x for x in dirs if x not in {"node_modules", ".git", "tmp", "__pycache__"})
                for f in sorted(files):
                    if f.endswith(self.TEXT_EXT) or f in ("LICENSE", "NOTICE", ".gitignore"):
                        out.append(Path(d) / f)
        return out

    def check_release(self):
        deny = set()
        dl = HS_ROOT / "scripts" / "release-denylist.txt"
        if dl.exists():
            for line in read(dl).splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    deny.add(line.lower())
        word = re.compile(r"[a-z0-9][a-z0-9._-]*[a-z0-9]|[a-z0-9]")
        n = 0
        for p in self.release_files():
            if p == dl or p == Path(__file__).resolve():
                continue  # the deny-list and this checker's own patterns
            text = read(p)
            n += 1
            low = text.lower()
            r = rel(p)
            if deny:
                seen = set()
                for m in word.finditer(low):
                    tok = m.group(0)
                    cands = {tok} | set(re.split(r"[._-]", tok))
                    for c in cands:
                        if c and c not in seen and hashlib.sha256(c.encode()).hexdigest() in deny:
                            seen.add(c)
                            self.add("release/private-name", p, Lines(text)(m.start()), "a name from the private deny-list appears here (see scripts/release-denylist.txt)")
            for m in self.LOCAL_PATH.finditer(text):
                self.add("release/local-path", p, Lines(text)(m.start()), f"local path or sandbox marker {m.group(0)!r}")
            if r != "CHANGELOG.md":
                for m in self.PROCESS.finditer(text):
                    self.add("release/process", p, Lines(text)(m.start()), f"process residue {m.group(0)!r}")
                if p.suffix == ".md" and "examples" not in Path(r).parts and r != "tests/results.md":
                    for m in self.NARRATION.finditer(text):
                        self.add("release/process", p, Lines(text)(m.start()), f"change narration {m.group(0)!r}: describe the current state; history goes in CHANGELOG.md")
            # version numbers: prose docs and page text only
            if r in ("CHANGELOG.md", "package.json", "package-lock.json"):
                continue
            if p.suffix in (".md", ".html"):
                body = text
                if p.suffix == ".html":
                    body = re.sub(r"(?s)<(script|style)\b.*?</\1>", lambda mm: " " * len(mm.group(0)), body)
                    body = re.sub(r"<[^>]+>", lambda mm: " " * len(mm.group(0)), body)
                else:
                    body = re.sub(r"(?ms)^(```|~~~).*?^\1[^\n]*$", lambda mm: " " * len(mm.group(0)), body)
                    body = re.sub(r"`[^`\n]*`", lambda mm: " " * len(mm.group(0)), body)
                    body = re.sub(r"(?s)\A---\n.*?\n---\n", lambda mm: " " * len(mm.group(0)), body)
                for m in self.VERSION_IN_TEXT.finditer(body):
                    ctx = body[max(0, m.start() - 40):m.start()]
                    # tool / dependency / standard versions are provenance, not product versions
                    if re.search(r"(?i)(chromium|chrome|firefox|safari|playwright|axe|node|python|katex|temml|wcag|css|html|mathml|unicode|fonttools|pillow|npm|playwright-core|baseline)\W{0,12}$", ctx):
                        continue
                    self.add("version/restraint", p, Lines(text)(m.start()), f"version string {m.group(0)!r} in prose or page text; keep versions in SKILL.md metadata, package.json and CHANGELOG")
        skills = []
        for d, dirs, files in os.walk(ROOT):
            dirs[:] = [x for x in dirs if x not in {"node_modules", ".git"}]
            if "SKILL.md" in files:
                skills.append(Path(d) / "SKILL.md")
        for s in skills:
            if s != ROOT / "SKILL.md":
                self.add("release/skill-conflict", s, None, "nested SKILL.md (including under ignored tmp/): agents may discover it as a second skill; delete it")
        self.scope["release-scanned files"] = n

    # -------------------------------------------------------------- budget
    def budget(self):
        def gz(b):
            return len(gzip.compress(b, compresslevel=9, mtime=0))

        def entry(p):
            b = Path(p).read_bytes()
            return {"path": rel(p), "bytes": len(b), "gzip": gz(b)}
        if SKILL_MODE:
            built = [entry(o) for s in walk((".src.html",), ROOT / "examples") if (o := s.with_name(s.name.replace(".src.html", ".html"))).exists()]
            self.bytes = {"css": {"files": len(self.shared_css), "bytes": 0, "gzip": 0, "each": []},
                          "js": {"files": 0, "bytes": 0, "gzip": 0, "each": []},
                          "fonts": {"files": 0, "bytes": 0, "each": []},
                          "pages": [dict(x, scripts=0, js_bytes=0, js_gzip=0) for x in built],
                          "note": "built single-file pages (CSS, JS and fonts inlined by scripts/build.mjs)"}
            return
        css = [entry(TOKENS)] + [entry(p) for p in self.shared_css]
        js = [entry(p) for p in sorted(walk((".js",), ROOT / "assets" / "js"))]
        fonts = [{"path": rel(p), "bytes": p.stat().st_size} for p in sorted((ROOT / "assets" / "fonts").glob("*.woff2"))]
        pages = []
        for p in self.pages:
            pg = self.page(p)
            scripts = [os.path.normpath(os.path.join(p.parent, a["src"])) for a, _, _ in pg.scripts if a.get("src")]
            jsb = sum(Path(s).stat().st_size for s in scripts if os.path.exists(s))
            jsg = sum(gz(Path(s).read_bytes()) for s in scripts if os.path.exists(s))
            e = entry(p)
            e.update(scripts=len(scripts), js_bytes=jsb, js_gzip=jsg)
            pages.append(e)
        self.bytes = {
            "css": {"files": len(css), "bytes": sum(x["bytes"] for x in css), "gzip": sum(x["gzip"] for x in css), "each": css},
            "js": {"files": len(js), "bytes": sum(x["bytes"] for x in js), "gzip": sum(x["gzip"] for x in js), "each": js},
            "fonts": {"files": len(fonts), "bytes": sum(x["bytes"] for x in fonts), "each": fonts},
            "pages": pages,
            "note": "guideline (not enforced): keep core JS compact and load optional modules only when used",
        }

    # -------------------------------------------------------------- build freshness
    def build_jobs(self):
        py = sys.executable
        jobs = []
        if SKILL_MODE:
            for s in walk((".src.html",), ROOT / "examples"):
                out = s.with_name(s.name.replace(".src.html", ".html"))
                if out.exists():
                    jobs.append({"name": rel(out), "cmd": ["node", str(HS_ROOT / "scripts" / "build.mjs"), rel(s), rel(out), "--check"]})
                else:
                    jobs.append({"name": rel(s), "cmd": None, "note": f"no built {out.name} next to the source"})
            # data scripts of the examples (numbers on the page come from them): each with a --check mode
            for d in sorted((ROOT / "examples").iterdir()) if (ROOT / "examples").is_dir() else []:
                for script in ("build.py", "capture.py", "compute.py"):
                    f = d / script
                    if d.is_dir() and f.exists():
                        if "--check" in read(f):
                            jobs.append({"name": rel(f), "cmd": [py, "-B", rel(f), "--check"]})
                        else:
                            jobs.append({"name": rel(f), "cmd": None, "note": f"{rel(f)} has no --check mode"})
            return jobs
        ex_dir = self.examples_dir
        ex_cwd = REPO_ROOT if ex_dir == REPO_EXAMPLES else ROOT
        for d in sorted(ex_dir.iterdir()) if ex_dir.is_dir() else []:
            if not d.is_dir() or d.name in SKIP_DIRS:
                continue
            for script, cmd in (("build.py", [py, "-B"]), ("extract.py", [py, "-B"]), ("build.mjs", ["node"])):
                f = d / script
                if f.exists():
                    if "--check" not in read(f):
                        jobs.append({"name": f"{d.name}", "cmd": None, "note": f"{f.relative_to(ex_cwd).as_posix()} has no --check mode"})
                    else:
                        jobs.append({"name": d.name, "cmd": cmd + [f.relative_to(ex_cwd).as_posix(), "--check"], "cwd": ex_cwd})
                    break
        gen = ROOT / "scripts" / "gen_token_catalog.py"
        if gen.exists() and not SKILL_MODE:
            jobs.append({"name": "tokens.md (gen_token_catalog.py)", "cmd": [py, "-B", rel(gen), "--check"], "cwd": ROOT})
        contrast = ROOT / "scripts" / "contrast.py"
        color_md = ROOT / "references" / "design" / "color.md"
        if contrast.exists() and color_md.exists() and not SKILL_MODE:
            jobs.append({"name": "color.md (contrast.py)", "cmd": [py, "-B", rel(contrast), "--verify", rel(color_md)], "cwd": ROOT})
        # Deterministic data scripts that only print JSON to stdout (documented: no clock, no file I/O).
        for script, data in (("examples/flagship/compute.py", "examples/flagship/data.json"),
                             ("examples/paper-notes/experiment.py", "examples/paper-notes/experiment.json")):
            if (ex_cwd / script).exists() and (ex_cwd / data).exists():
                jobs.append({"name": f"{data} (from {Path(script).name})", "cmd": [py, "-B", script], "expect": data, "cwd": ex_cwd})
        return jobs

    def run_job(self, job):
        if not job.get("cmd"):
            return dict(job, status="skipped", seconds=0, output=job.get("note", ""))
        t = time.time()
        cwd = job.get("cwd", ROOT)
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.setdefault("PYTHON", sys.executable)
        try:
            p = subprocess.run(job["cmd"], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=600)
        except FileNotFoundError as e:
            return dict(job, status="skipped", seconds=0, output=f"cannot run {job['cmd'][0]}: {e}")
        except subprocess.TimeoutExpired:
            return dict(job, status="error", seconds=round(time.time() - t, 1), output="timed out after 600 s")
        out = p.stdout.decode("utf-8", "replace")
        sec = round(time.time() - t, 1)
        if "expect" in job:
            same = p.returncode == 0 and p.stdout == (cwd / job["expect"]).read_bytes()
            return dict(job, status="ok" if same else "stale", seconds=sec,
                        output=f"stdout {'==' if same else '!='} {job['expect']}" + ("" if p.returncode == 0 else f" (exit {p.returncode}): " + out[-400:]))
        # Exit 3 = the difference is explained by the environment (e.g. another Python than the one that
        # captured the page's output): reported as an env note, not as a defect.
        status = "ok" if p.returncode == 0 else ("env" if p.returncode == 3 else "stale")
        return dict(job, status=status, seconds=sec, output=out.strip()[-600:])

    def check_builds(self):
        jobs = self.build_jobs()
        with ThreadPoolExecutor(max_workers=3) as ex:
            self.builds = list(ex.map(self.run_job, jobs))
        for b in self.builds:
            target = (ROOT / "references/design/tokens.md") if b["name"].startswith("tokens.md") else ((ROOT / "references/design/color.md") if b["name"].startswith("color.md") else self.examples_dir)
            if b["status"] in ("stale", "error"):
                last = [l for l in b["output"].splitlines() if l.strip()]
                self.add("build/fresh", target, None, f"{b['name']}: {b['status']} — {last[-1] if last else ''}")
            elif b["status"] == "skipped":
                self.add("build/fresh", target, None, f"{b['name']}: skipped — {b['output']}", "warning")
            elif b["status"] == "env":
                last = [l for l in b["output"].splitlines() if l.strip()]
                self.add("build/fresh", target, None, f"{b['name']}: environment — {last[-1] if last else ''}", "warning")


# ------------------------------------------------------------------------------------------ report
def kb(n):
    return f"{n / 1024:.1f} KB"


def main():
    ap = argparse.ArgumentParser(description="html-style quality gate")
    ap.add_argument("--json", nargs="?", const="-", metavar="FILE", help="write machine-readable results to FILE (default stdout)")
    ap.add_argument("--no-builds", action="store_true", help="skip build freshness")
    ap.add_argument("--verbose", action="store_true", help="list every finding")
    ap.add_argument("--strict", action="store_true", help="warnings fail too")
    ap.add_argument("--root", metavar="DIR", help="check a skill that builds on html-style instead of html-style itself: "
                    "its *.src.html sources, Markdown links (html-style:… and sibling skills resolve), release hygiene, "
                    "SKILL.md version, and every examples/**/X.src.html against its built X.html (scripts/build.mjs --check)")
    args = ap.parse_args()
    if args.root:
        global ROOT, SKILL_MODE
        ROOT = Path(args.root).resolve()
        SKILL_MODE = ROOT != HS_ROOT
        if not (ROOT / "SKILL.md").exists():
            print(f"--root {args.root}: no SKILL.md there", file=sys.stderr)
            return 2
    t0 = time.time()
    c = Checker()
    c.check_css()
    c.check_pages()
    c.check_offline()
    c.check_links()
    c.check_ids()
    c.check_placeholders()
    c.check_versions()
    c.check_release()
    c.budget()
    c.builds = []
    if not args.no_builds:
        c.check_builds()

    # de-duplicate identical findings (same rule/path/line/message)
    seen, findings = set(), []
    for f in c.findings:
        k = (f["rule"], f["path"], f["line"], f["message"])
        if k not in seen:
            seen.add(k)
            findings.append(f)
    errors = [f for f in findings if f["severity"] == "error"]
    warnings = [f for f in findings if f["severity"] == "warning"]
    failed = bool(errors) or (args.strict and bool(warnings))
    per_rule = {}
    for rid, (sev, desc) in RULES.items():
        e = sum(1 for f in errors if f["rule"] == rid)
        w = sum(1 for f in warnings if f["rule"] == rid)
        status = "fail" if e else ("warn" if w else "ok")
        if rid == "build/fresh" and args.no_builds:
            status = "skipped"
        if rid == "budget/bytes":
            status = "info"
        per_rule[rid] = {"severity": sev, "status": status, "errors": e, "warnings": w, "description": desc}

    result = {
        "tool": "scripts/check.py", "generated": datetime.now().astimezone().isoformat(timespec="seconds"),
        "seconds": round(time.time() - t0, 1), "result": "fail" if failed else "pass",
        "errors": len(errors), "warnings": len(warnings), "scope": c.scope, "rules": per_rule,
        "findings": findings, "builds": c.builds, "versions": c.versions, "budget": c.bytes,
    }
    if args.json:
        text = json.dumps(result, ensure_ascii=False, indent=1)
        if args.json == "-":
            print(text)
            return 1 if failed else 0
        Path(args.json).write_text(text + "\n", encoding="utf-8")

    print(f"html-style check{' (root: ' + ROOT.name + ')' if SKILL_MODE else ''} · {result['generated']} · {', '.join(f'{v} {k}' for k, v in c.scope.items())}")
    print(f"{'rule':26} {'status':8} {'err':>4} {'warn':>5}")
    for rid, r in per_rule.items():
        print(f"{rid:26} {r['status']:8} {r['errors']:>4} {r['warnings']:>5}")
    limit = None if args.verbose else 4
    for title, group in (("Errors", errors), ("Warnings", warnings)):
        if not group:
            continue
        print(f"\n{title} ({len(group)}{'' if args.verbose else '; first ' + str(limit) + ' per rule, --verbose for all'}):")
        by_rule = {}
        for f in group:
            by_rule.setdefault(f["rule"], []).append(f)
        for rid, fs in by_rule.items():
            for f in fs[:limit]:
                where = f"{f['path']}:{f['line']}" if f["line"] else f["path"]
                print(f"  {rid:24} {where}  {f['message']}")
            if limit and len(fs) > limit:
                print(f"  {rid:24} … {len(fs) - limit} more")
    if c.builds:
        print("\nBuild freshness:")
        for b in c.builds:
            last = [l for l in b["output"].splitlines() if l.strip()]
            print(f"  {b['status']:7} {b['name']:44} {b['seconds']:5.1f} s  {last[-1][:110] if last else ''}")
    v = c.versions
    print("\nVersions (" + v["status"] + "): " + "; ".join(f"{k} = {s['version']}" for k, s in v["sources"].items()))
    bud = c.bytes
    core = next((x for x in bud["js"]["each"] if x["path"].endswith("/html-style.js")), None)
    print(f"Bytes: CSS {bud['css']['files']} files {kb(bud['css']['bytes'])} (gzip {kb(bud['css']['gzip'])}) · "
          f"JS {bud['js']['files']} files {kb(bud['js']['bytes'])} (gzip {kb(bud['js']['gzip'])}; core {kb(core['bytes']) if core else '?'}) · "
          f"fonts {bud['fonts']['files']} woff2 {kb(bud['fonts']['bytes'])}")
    def page_name(p):
        p = Path(p)
        return "hub" if p.as_posix() == "examples/index.html" else (p.parent.name if p.name == "index.html" else p.as_posix())
    print("       pages: " + ", ".join(f"{page_name(x['path'])} {kb(x['bytes'])} (gz {kb(x['gzip'])}) + JS {kb(x['js_bytes'])}" for x in bud["pages"]))
    print(f"\nResult: {'FAIL' if failed else 'PASS'} — {len(errors)} errors, {len(warnings)} warnings ({result['seconds']} s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
