#!/usr/bin/env python3
"""Export an html-style page as ONE self-contained HTML file (offline, file://, no network).

    python3 scripts/export.py PAGE.html OUT.html            # fonts embedded
    python3 scripts/export.py PAGE.html OUT.html --no-fonts # system fallback fonts, much smaller
    python3 scripts/export.py PAGE.html OUT.html --subset-fonts  # embed only the glyphs the page can show
                                                                 # (needs fontTools + brotli; see below)
    python3 scripts/export.py PAGE.html OUT.html --json     # also print the report as JSON

How the page is read: a small tokenizer that follows the WHATWG HTML tokenizer for everything that
decides what a browser would load — comments (including `<!-->` and `--!>`), raw-text elements
(script with its escape states, style, textarea, title, …), start tags with double-, single- or
unquoted attributes, spaces around `=`, any letter case, character references in attribute values.
Only the values and elements listed below are rewritten; every other character of the page is
copied unchanged, so nothing inside a comment, a textarea or an inline script is touched. Python's
html.parser is not used: its comment handling differs from browsers and between Python versions.

What is rewritten (the source page is never modified):
  - <link rel=stylesheet href> becomes <style> (media kept). Each @import at the top of a sheet is
    inlined in place and wrapped in @layer / @supports / @media as the import said; url() values and
    image-set() strings become data: URIs resolved against the file that wrote them; comments go.
  - <style> blocks and style="" attributes that load anything: the same, relative to the page.
  - <script src> becomes an inline <script>. Deferred, async and module scripts move, in order, to
    the end of <body> (they still run before DOMContentLoaded, when the html-style core boots);
    classic blocking scripts stay where they are. `</script` and `<!--` in the inlined code are
    escaped so the HTML parser can neither end nor re-enter the script early.
  - src / srcset / poster / data / href of img, source, video, audio, track, input type=image,
    embed, object, SVG image and feImage (href and xlink:href), link rel=icon and the lightbox's
    data-full attribute (a full-size image the runtime loads on demand) → data: URIs.
    Query strings are dropped, #fragments kept, %-escapes decoded before the file is looked up.
  - preload / prefetch / modulepreload / preconnect / dns-prefetch / prerender / manifest links
    are removed (everything they point at is inline now, or must not be fetched).
  - Links to other pages (a, area, form) are kept and listed: a single file cannot carry its
    siblings, so they only work if the target exists next to OUT.html.
  - Inlined CSS loses its comments and its whitespace runs shrink to one character.
Font subsetting (--subset-fonts): every embedded WOFF2/WOFF/TTF/OTF font is cut to the characters that can appear
on the page — the text outside <script>/<style>/comments, attribute values that become text (alt, title, aria-label,
placeholder, value, data-caption), quoted strings in the page's own and inlined scripts (they may write text at run
time), CSS content: strings — plus printable ASCII, so form input and copied code keep their font. Layout features and
variation axes are kept. Text that a script builds from parts not on the page (rare) falls back to the system font.
It needs the fontTools and brotli Python packages; without them the export stops with an install hint (exit 1).
The result is deterministic: the same page gives the same bytes.

Refused — exit 1 and nothing is written: a missing local file; a remote resource (http:, https:,
//host, any other fetchable scheme); an external SVG <use> or an <iframe>/<frame> page, which a
data: URI cannot replace. Exit 2: usage.
After rewriting, the output is scanned again with the same tokenizer and must not reference any
local or remote resource. Exporting an export gives the same bytes.
"""
import base64
import json
import mimetypes
import os
import re
import sys
from html import unescape as html_unescape
from html.entities import html5 as ENTITIES
from pathlib import Path
from urllib.parse import unquote, unquote_to_bytes

MIME = {
    ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".otf": "font/otf",
    ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".avif": "image/avif", ".gif": "image/gif", ".ico": "image/x-icon",
    ".json": "application/json", ".mp4": "video/mp4", ".webm": "video/webm", ".mp3": "audio/mpeg",
    ".ogg": "audio/ogg", ".wav": "audio/wav", ".vtt": "text/vtt", ".css": "text/css", ".js": "text/javascript",
}
FONT_EXT = {".woff2", ".woff", ".ttf", ".otf"}
WS = " \t\n\f\r"
SCHEME = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*):")
INERT_SCHEMES = {"data", "blob", "mailto", "tel", "javascript", "about", "sms"}
RAWTEXT = {"script", "style", "xmp", "iframe", "noembed", "noframes"}
RCDATA = {"textarea", "title"}
RESOURCE_ATTRS = {
    "img": ("src", "srcset"), "source": ("src", "srcset"), "video": ("src", "poster"), "audio": ("src",),
    "track": ("src",), "embed": ("src",), "object": ("data",), "input": ("src",),
    "image": ("href", "xlink:href"), "feimage": ("href", "xlink:href"),
}
DROP_LINK_RELS = {"preload", "prefetch", "modulepreload", "preconnect", "dns-prefetch", "prerender", "manifest"}
ICON_RELS = {"icon", "apple-touch-icon", "apple-touch-icon-precomposed", "mask-icon"}
SCRIPT_DROP_ATTRS = {"src", "defer", "async", "integrity", "crossorigin", "referrerpolicy", "fetchpriority", "charset", "blocking"}
BANNER_PREFIX = "<!-- Single-file export by html-style scripts/export.py"


class ExportError(Exception):
    pass


# ============================================================================== HTML tokenizer
class Attr:
    __slots__ = ("name", "value", "span")

    def __init__(self, name, raw, span):
        self.name = name
        self.value = None if raw is None else unescape_attr(raw)
        self.span = span            # (start, end) of the raw value incl. quotes; None for a bare name


class Tag:
    __slots__ = ("name", "attrs", "closing", "self_closing")

    def __init__(self, name, attrs, closing, self_closing):
        self.name, self.attrs, self.closing, self.self_closing = name, attrs, closing, self_closing

    def get(self, name):
        return next((a for a in self.attrs if a.name == name), None)

    def value(self, name, default=None):
        a = self.get(name)
        return default if a is None or a.value is None else a.value


class Token:
    __slots__ = ("kind", "start", "end", "tag", "name")

    def __init__(self, kind, start, end, tag=None, name=None):
        self.kind, self.start, self.end, self.tag, self.name = kind, start, end, tag, name


CHARREF = re.compile(r"&(#[0-9]+;?|#[xX][0-9a-fA-F]+;?|[A-Za-z][A-Za-z0-9]*;?)")


def unescape_attr(s):
    """Character references in an attribute value, decoded as browsers do: a legacy named
    reference without ';' (e.g. &copy) stays literal when followed by '=' or an alphanumeric."""
    if "&" not in s:
        return s

    def rep(m):
        ref = m.group(1)
        if ref[0] == "#":
            return html_unescape("&" + (ref if ref.endswith(";") else ref + ";"))
        if ref.endswith(";") and ref in ENTITIES:
            return ENTITIES[ref]
        name = ref[:-1] if ref.endswith(";") else ref
        for k in range(len(name), 0, -1):
            if name[:k] in ENTITIES:                       # keys without ';' are the legacy names
                after = (ref[k:] or m.string[m.end():m.end() + 1])[:1]
                if after and (after == "=" or after.isalnum()):
                    return m.group(0)
                return ENTITIES[name[:k]] + ref[k:]
        return m.group(0)
    return CHARREF.sub(rep, s)


def attr_escape(v):
    return v.replace("&", "&amp;").replace('"', "&quot;")


def _comment_end(text, j):
    """End of a comment whose '<!--' ends at j (spec: '<!-->' and '<!--->' close at once; '-->'
    and '--!>' close; EOF closes)."""
    if text.startswith(">", j):
        return j + 1
    if text.startswith("->", j):
        return j + 2
    k = j
    while True:
        a = text.find("--", k)
        if a < 0:
            return len(text)
        if text.startswith("-->", a):
            return a + 3
        if text.startswith("--!>", a):
            return a + 4
        k = a + 1


def _read_attrs(text, i, n):
    attrs, seen = [], set()
    while True:
        while i < n and (text[i] in WS or (text[i] == "/" and not text.startswith("/>", i))):
            i += 1
        if i >= n:
            return attrs, n, False                       # EOF inside a tag
        if text[i] == ">":
            return attrs, i + 1, False
        if text.startswith("/>", i):
            return attrs, i + 2, True
        j = i + 1                                         # the first character may be '='
        while j < n and text[j] not in WS and text[j] not in "/>=":
            j += 1
        name = text[i:j].lower()
        k = j
        while k < n and text[k] in WS:
            k += 1
        raw, span = None, None
        if k < n and text[k] == "=":
            k += 1
            while k < n and text[k] in WS:
                k += 1
            if k < n and text[k] in "\"'":
                e = text.find(text[k], k + 1)
                e = n if e < 0 else e
                raw, span = text[k + 1:e], (k, min(e + 1, n))
                i = e + 1
            elif k < n and text[k] == ">":
                raw, span, i = "", (k, k), k                 # missing value
            else:
                e = k
                while e < n and text[e] not in WS and text[e] != ">":
                    e += 1
                raw, span, i = text[k:e], (k, e), e
        else:
            i = j
        if name not in seen:                              # a repeated attribute is ignored
            seen.add(name)
            attrs.append(Attr(name, raw, span))


def _read_tag(text, j, n, closing):
    k = j
    while k < n and text[k] not in WS and text[k] not in "/>":
        k += 1
    attrs, end, sc = _read_attrs(text, k, n)
    return Tag(text[j:k].lower(), attrs, closing, sc), end


_SCRIPT_TOKENS = re.compile(r"<!--|-->|</script(?=[\t\n\f\r />])|<script(?=[\t\n\f\r />])", re.I)


def _raw_end(text, i, n, name):
    """Start of the end tag that closes the raw text of <name>; for <script> this follows the
    script-data escaped and double-escaped states (`<!--` … `<script>` … `</script>` … `-->`)."""
    if name != "script":
        m = re.compile(r"</" + re.escape(name) + r"(?=[\t\n\f\r />])", re.I).search(text, i)
        return m.start() if m else n
    state = 0                                             # 0 data, 1 escaped, 2 double-escaped
    while True:
        m = _SCRIPT_TOKENS.search(text, i)
        if not m:
            return n
        t = m.group(0).lower()
        if t == "<!--":
            if state == 0:
                state, i = 1, m.start() + 2               # the '--' may also close: '<!-->'
            else:
                i = m.start() + 1
        elif t == "-->":
            state, i = (0 if state else 0), m.end()
        elif t == "</script":
            if state == 2:
                state, i = 1, m.end()
            else:
                return m.start()
        else:                                             # '<script' + delimiter
            if state == 1:
                state = 2
            i = m.end()


def tokenize(text):
    """The page as a list of Tokens: text, comment, doctype, tag (start or end) and raw (the
    content of script / style / textarea / …)."""
    out, i, n, foreign = [], 0, len(text), 0
    while i < n:
        lt = text.find("<", i)
        if lt < 0:
            out.append(Token("text", i, n))
            break
        if lt > i:
            out.append(Token("text", i, lt))
        i = lt
        if text.startswith("<!--", i):
            e = _comment_end(text, i + 4)
            out.append(Token("comment", i, e))
            i = e
            continue
        if text.startswith("<!", i):
            if foreign and text.startswith("<![CDATA[", i):
                j = text.find("]]>", i + 9)
                e = n if j < 0 else j + 3
                out.append(Token("text", i, e))
            else:
                j = text.find(">", i + 2)
                e = n if j < 0 else j + 1
                out.append(Token("doctype" if text[i + 2:i + 9].lower() == "doctype" else "comment", i, e))
            i = e
            continue
        if text.startswith("<?", i):
            j = text.find(">", i + 2)
            e = n if j < 0 else j + 1
            out.append(Token("comment", i, e))
            i = e
            continue
        if text.startswith("</", i):
            if i + 2 < n and text[i + 2].isascii() and text[i + 2].isalpha():
                tag, e = _read_tag(text, i + 2, n, True)
                out.append(Token("tag", i, e, tag))
                if tag.name in ("svg", "math") and foreign:
                    foreign -= 1
                i = e
                continue
            j = text.find(">", i + 2)                     # '</>' is ignored; '</ …>' is a bogus comment
            e = n if j < 0 else j + 1
            out.append(Token("comment", i, e))
            i = e
            continue
        if i + 1 < n and text[i + 1].isascii() and text[i + 1].isalpha():
            tag, e = _read_tag(text, i + 1, n, False)
            out.append(Token("tag", i, e, tag))
            i = e
            if tag.name in ("svg", "math") and not tag.self_closing:
                foreign += 1
                continue
            if foreign:
                raw = tag.name in ("style", "script") and not tag.self_closing
            else:
                raw = tag.name in RAWTEXT or tag.name in RCDATA or tag.name == "plaintext"
            if raw:
                end = n if tag.name == "plaintext" else _raw_end(text, i, n, tag.name)
                out.append(Token("raw", i, end, name=tag.name))
                i = end
            continue
        out.append(Token("text", i, i + 1))               # a '<' that starts nothing
        i += 1
    return out


# ================================================================================ CSS helpers
def string_end(css, i):
    """Index just after the CSS string that starts at i (unterminated: end of line or text)."""
    q, j, n = css[i], i + 1, len(css)
    while j < n:
        c = css[j]
        if c == "\\":
            j += 2
            continue
        if c == q:
            return j + 1
        if c == "\n":
            return j
        j += 1
    return n


def css_unescape(s):
    def rep(m):
        if m.group(1):
            cp = int(m.group(1), 16)
            return chr(cp) if 0 < cp <= 0x10FFFF and not 0xD800 <= cp <= 0xDFFF else "\ufffd"
        return "" if m.group(2) == "\n" else m.group(2)
    return re.sub(r"\\(?:([0-9a-fA-F]{1,6})[ \t\n\r\f]?|([\s\S]))", rep, s)


def css_quote(v):
    return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\a ") + '"'


def strip_comments(css):
    """Remove /* comments */ outside strings and unquoted url() tokens, and collapse whitespace runs
    (one newline or space). Applying it twice gives the same text."""
    out, i, n = [], 0, len(css)
    while i < n:
        c = css[i]
        if c in "\"'":
            j = string_end(css, i)
            out.append(css[i:j])
            i = j
        elif c in "uU" and css[i:i + 4].lower() == "url(" and not _ident_before(css, i):
            j, k = i + 4, i + 4                                 # '/*' inside an unquoted url( is part of the URL
            while k < n and css[k] in WS:
                k += 1
            if k < n and css[k] in "\"'":
                out.append(css[i:k])
                i = k
                continue
            j, _ = parse_url(css, i)
            out.append(css[i:j])
            i = j
        elif css.startswith("/*", i):
            j = css.find("*/", i + 2)
            i = n if j < 0 else j + 2
        elif c in WS:
            j = i
            while j < n and css[j] in WS:
                j += 1
            ws = "\n" if "\n" in css[i:j] else " "
            if out and out[-1] in (" ", "\n"):                  # whitespace on both sides of a removed comment
                out[-1] = "\n" if "\n" in (ws, out[-1]) else " "
            else:
                out.append(ws)
            i = j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _ident_before(css, i):
    return i > 0 and (css[i - 1].isalnum() or css[i - 1] in "-_\\")


def _block_end(css, i):
    """Index after the '}' matching the '{' at i (strings respected)."""
    depth, n = 0, len(css)
    while i < n:
        c = css[i]
        if c in "\"'":
            i = string_end(css, i)
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return n


def _statement_end(css, i):
    """Index after the ';' that ends the at-rule statement starting at i (or at a '{' / EOF)."""
    depth, n = 0, len(css)
    while i < n:
        c = css[i]
        if c in "\"'":
            i = string_end(css, i)
            continue
        if c in "([":
            depth += 1
        elif c in ")]":
            depth = max(0, depth - 1)
        elif c == ";" and depth == 0:
            return i + 1
        elif c == "{" and depth == 0:
            return i
        i += 1
    return n


def _paren_end(s, i):
    """Index after the ')' matching the '(' at i."""
    depth, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in "\"'":
            i = string_end(s, i)
            continue
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return n


def parse_url(css, i):
    """css[i:] starts with 'url(' → (index after ')', decoded URL or None when malformed)."""
    n, j = len(css), i + 4
    while j < n and css[j] in WS:
        j += 1
    if j < n and css[j] in "\"'":
        k = string_end(css, j)
        val = css_unescape(css[j + 1:k - 1] if k - 1 > j and css[k - 1] == css[j] else css[j + 1:k])
        m = k
        while m < n and css[m] in WS:
            m += 1
        if m < n and css[m] == ")":
            return m + 1, val
        e = css.find(")", m)
        return (n if e < 0 else e + 1), None
    k, buf = j, []
    while k < n:
        c = css[k]
        if c == "\\" and k + 1 < n:
            buf.append(css[k:k + 2])
            k += 2
            continue
        if c == ")":
            return k + 1, css_unescape("".join(buf))
        if c in "\"'(":
            break
        if c in WS:
            m = k
            while m < n and css[m] in WS:
                m += 1
            if m < n and css[m] == ")":
                return m + 1, css_unescape("".join(buf))
            break
        buf.append(c)
        k += 1
    e = css.find(")", k)
    return (n if e < 0 else e + 1), None


IMAGE_SET = re.compile(r"(?:-webkit-)?image-set\(", re.I)


def rewrite_css(css, fn, on_late_import=None):
    """Replace every url() and every URL string directly inside image-set() with fn(url) when fn
    returns a string. An @import met here (after other rules) is ignored by browsers, so it is
    removed and reported through on_late_import."""
    out, i, n, stack = [], 0, len(css), []
    while i < n:
        c = css[i]
        if c in "\"'":
            j = string_end(css, i)
            if stack and stack[-1]:
                new = fn(css_unescape(css[i + 1:j - 1]))
                out.append(css_quote(new) if new is not None else css[i:j])
            else:
                out.append(css[i:j])
            i = j
            continue
        if c == "(":
            stack.append(False)
        elif c == ")":
            if stack:
                stack.pop()
        elif c in "uU" and css[i:i + 4].lower() == "url(" and not _ident_before(css, i):
            j, val = parse_url(css, i)
            new = fn(val) if val is not None else None
            out.append(f"url({css_quote(new)})" if new is not None else css[i:j])
            i = j
            continue
        elif c in "iI-" and not _ident_before(css, i):
            m = IMAGE_SET.match(css, i)
            if m:
                out.append(m.group(0))
                stack.append(True)
                i = m.end()
                continue
        elif c == "@" and css[i:i + 7].lower() == "@import" and not (i + 7 < n and (css[i + 7].isalnum() or css[i + 7] in "-_")):
            j = _statement_end(css, i)
            if on_late_import:
                on_late_import(css[i:j].strip())
            i = j
            continue
        out.append(c)
        i += 1
    return "".join(out)


def split_head(css):
    """Leading statements a sheet may start with (@charset, @layer statements, @import) and the rest."""
    head, i, n = [], 0, len(css)
    while True:
        while i < n and css[i] in WS:
            i += 1
        for cdo in ("<!--", "-->"):
            if css.startswith(cdo, i):
                i += len(cdo)
                break
        else:
            low = css[i:i + 8].lower()
            if low.startswith("@charset"):
                i = _statement_end(css, i)
                continue
            if low.startswith("@import") and (i + 7 >= n or not (css[i + 7].isalnum() or css[i + 7] in "-_")):
                j = _statement_end(css, i)
                head.append(("import", css[i:j]))
                i = j
                continue
            if low.startswith("@layer") and (i + 6 >= n or not (css[i + 6].isalnum() or css[i + 6] in "-_")):
                j = _statement_end(css, i)
                if j <= n and css[j - 1:j] == ";":
                    head.append(("layer", css[i:j]))
                    i = j
                    continue
            return head, css[i:]
        continue


def parse_import(stmt):
    """'@import …;' → (url, layer or None ('' = anonymous), supports or None, media) or None."""
    s = stmt.strip().rstrip(";").strip()
    i, n = 7, len(s)
    while i < n and s[i] in WS:
        i += 1
    if i < n and s[i] in "\"'":
        j = string_end(s, i)
        url = css_unescape(s[i + 1:j - 1])
    elif s[i:i + 4].lower() == "url(":
        j, url = parse_url(s, i)
        if url is None:
            return None
    else:
        return None
    rest = s[j:].strip()
    layer = supports = None
    if re.match(r"layer\(", rest, re.I):
        e = _paren_end(rest, 5)
        layer, rest = rest[6:e - 1].strip(), rest[e:].strip()
    elif re.match(r"layer(?![\w(-])", rest, re.I):
        layer, rest = "", rest[5:].strip()
    if re.match(r"supports\(", rest, re.I):
        e = _paren_end(rest, 8)
        supports, rest = rest[9:e - 1].strip(), rest[e:].strip()
    return url, layer, supports, rest


def drop_font_faces(css):
    """Remove @font-face rules that load a file (used by --no-fonts)."""
    out, i = [], 0
    for m in re.finditer(r"@font-face\b", css, re.I):
        if m.start() < i:
            continue
        b = css.find("{", m.end())
        if b < 0:
            break
        e = _block_end(css, b)
        if "url(" in css[b:e].lower():
            out.append(css[i:m.start()])
            i = e
    out.append(css[i:])
    return "".join(out)


def classify(ref):
    """empty | fragment | inert (data:, blob:, mailto: …) | remote | file | local."""
    r = (ref or "").strip(WS)
    if not r:
        return "empty"
    if r.startswith("#"):
        return "fragment"
    if r.startswith("//") or r.startswith("\\\\"):
        return "remote"
    m = SCHEME.match(r)
    if m and len(m.group(1)) > 1:                         # one letter = a Windows drive, not a scheme
        s = m.group(1).lower()
        if s == "file":
            return "file"
        return "inert" if s in INERT_SCHEMES else "remote"
    return "local"


def decode_data_url(u):
    head, _, data = u.partition(",")
    raw = base64.b64decode(unquote(data)) if head.lower().endswith(";base64") else unquote_to_bytes(data)
    return raw.decode("utf-8", "replace")


def srcset_candidates(value):
    """[(start, end)] spans of the URLs in a srcset value (WHATWG 'parse a srcset attribute')."""
    spans, i, n = [], 0, len(value)
    while i < n:
        while i < n and (value[i] in WS or value[i] == ","):
            i += 1
        if i >= n:
            break
        j = i
        while j < n and value[j] not in WS:
            j += 1
        url_end = j
        while url_end > i and value[url_end - 1] == ",":
            url_end -= 1
        spans.append((i, url_end))
        if url_end < j:                                   # URL ended with ',': no descriptors
            i = j
            continue
        depth = 0
        while j < n:
            c = value[j]
            if c == "(":
                depth += 1
            elif c == ")":
                depth = max(0, depth - 1)
            elif c == "," and depth == 0:
                break
            j += 1
        i = j
    return spans


# ==================================================================================== exporter
class Exporter:
    def __init__(self, page, fonts=True, subset=False):
        self.page = Path(page).resolve()
        self.base = self.page.parent
        self.fonts = fonts
        self.subset = subset and fonts
        self.subset_text = None          # set by export() before any CSS is inlined
        self.subset_saved = 0
        self.errors, self.notes = [], []
        self.sizes = {"source_html": 0, "html": 0, "css": 0, "js": 0, "fonts": 0, "images": 0, "other": 0}
        self.inlined = {"css": [], "js": [], "assets": []}
        self.page_links = []

    # ---- files ------------------------------------------------------------------------------
    def show(self, path):
        try:
            return os.path.relpath(path, self.base).replace(os.sep, "/")
        except ValueError:
            return str(path)

    def locate(self, ref, base):
        r = ref.strip(WS).replace("\\", "/")
        frag = ""
        if "#" in r:
            r, frag = r.split("#", 1)
            frag = "#" + frag
        r = r.split("?", 1)[0]
        if r[:7].lower() == "file://":
            r = r[7:]
            if not r.startswith("/"):
                r = "/" + r.split("/", 1)[1] if "/" in r else "/"
            return Path(unquote(r)).resolve(), frag
        if r.startswith("/"):
            return Path(unquote(r)).resolve(), frag
        return (base / unquote(r)).resolve(), frag

    def asset(self, ref, base, where):
        """A data: URI for the local file `ref` (relative to `base`), or None to keep the reference
        (fragment, data:, blob: …). Missing files and remote URLs are recorded as errors."""
        kind = classify(ref)
        if kind in ("empty", "fragment", "inert"):
            return None
        if kind == "remote":
            self.errors.append(f"remote resource refused: {ref.strip(WS)} ({where})")
            return None
        path, frag = self.locate(ref, base)
        if not path.is_file():
            self.errors.append(f"missing file: {self.show(path)} ({where})")
            return None
        data = path.read_bytes()
        ext = path.suffix.lower()
        if self.subset and ext in FONT_EXT and self.subset_text is not None:
            before = len(data)
            data = subset_font(data, self.subset_text, ext)
            self.subset_saved += before - len(data)
        mime = MIME.get(ext) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        bucket = "fonts" if ext in FONT_EXT else ("images" if mime.startswith("image/") else "other")
        self.sizes[bucket] += len(data)
        self.inlined["assets"].append(self.show(path))
        return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}{frag}"

    # ---- CSS --------------------------------------------------------------------------------
    def css(self, text, base, where, seen=()):
        text = strip_comments(text.lstrip("\ufeff"))
        if not self.fonts:
            text = drop_font_faces(text)
        head, rest = split_head(text)
        out = []
        for kind, stmt in head:
            out.append(self.import_rule(stmt, base, where, seen) if kind == "import" else stmt)

        def late(stmt):
            self.notes.append(f"ignored @import after other rules (browsers ignore it too): {stmt[:80]} ({where})")
        out.append(rewrite_css(rest, lambda ref: self.asset(ref, base, where), late))
        return "".join(out)

    def import_rule(self, stmt, base, where, seen):
        parsed = parse_import(stmt)
        if not parsed:
            self.notes.append(f"unreadable @import kept as is: {stmt[:80]} ({where})")
            return stmt
        url, layer, supports, media = parsed
        kind = classify(url)
        if kind == "remote":
            self.errors.append(f"remote resource refused: {url} (@import in {where})")
            return ""
        if kind == "inert" and url[:5].lower() == "data:":
            body = self.css(decode_data_url(url), base, where, seen)
        elif kind in ("local", "file"):
            path, _ = self.locate(url, base)
            if path in seen:
                raise ExportError(f"@import cycle at {self.show(path)}")
            if not path.is_file():
                self.errors.append(f"missing file: {self.show(path)} (@import in {where})")
                return ""
            self.inlined["css"].append(self.show(path))
            body = self.css(path.read_text(encoding="utf-8"), path.parent, self.show(path), seen + (path,))
        else:
            return ""
        body = body.strip(WS)
        if layer is not None:
            body = f"@layer {layer} {{\n{body}\n}}" if layer else f"@layer {{\n{body}\n}}"
        if supports:
            cond = supports if supports.startswith("(") or re.match(r"(not|selector|font-tech|font-format)\b", supports, re.I) else f"({supports})"
            body = f"@supports {cond} {{\n{body}\n}}"
        if media and media.lower() != "all":
            body = f"@media {media} {{\n{body}\n}}"
        return body + "\n"

    @staticmethod
    def style_element(css, attrs=""):
        return f"<style{attrs}>\n" + re.sub(r"</(style)", r"<\\/\1", css.strip(WS), flags=re.I) + "\n</style>"

    # ---- HTML -------------------------------------------------------------------------------
    def export(self):
        raw = self.page.read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ExportError("the page is not UTF-8")
        self.sizes["source_html"] = len(raw)
        toks = tokenize(text)
        doc_base = self.base
        for t in toks:
            if t.kind == "tag" and not t.tag.closing and t.tag.name == "base":
                href = t.tag.value("href")
                if href and classify(href) in ("local", "file"):
                    p, _ = self.locate(href if href.endswith("/") else href.rsplit("/", 1)[0] + "/" if "/" in href else "./", self.base)
                    doc_base = p
                    self.notes.append(f"<base href={href!r}>: relative URLs resolve against {self.show(p) or '.'}")
                break
        if self.subset:
            # Characters the page can show, known before any font is inlined: the page itself, the local
            # scripts it loads (their strings may become text at run time) and the local stylesheets it links
            # (content: strings and attr()).
            extra, sheets, seen = [], [], set()
            for t in toks:
                if t.kind != "tag" or t.tag.closing:
                    continue
                if t.tag.name == "script" and t.tag.value("src"):
                    src = t.tag.value("src")
                    if classify(src) in ("local", "file"):
                        path, _ = self.locate(src, doc_base)
                        if path.is_file():
                            extra.append(path.read_text(encoding="utf-8", errors="replace"))
                elif t.tag.name == "link" and "stylesheet" in (t.tag.value("rel") or "").lower().split() and t.tag.value("href"):
                    href = t.tag.value("href")
                    if classify(href) in ("local", "file"):
                        path, _ = self.locate(href, doc_base)
                        sheets += _stylesheet_closure(path, self.locate, seen)
            for css in re.findall(r"<style\b[^>]*>(.*?)</style\s*>", text, flags=re.S | re.I):     # @import in <style>
                for m in re.finditer(r"""@import\s+(?:url\(\s*)?["']?([^"')\s;]+)""", css, flags=re.I):
                    if classify(m.group(1)) in ("local", "file"):
                        sheets += _stylesheet_closure(self.locate(m.group(1), doc_base)[0], self.locate, seen)
            self.subset_text = page_characters(text, extra, sheets)
        page_name = self.page.name
        edits, moved = [], []
        i = 0
        while i < len(toks):
            t = toks[i]
            i += 1
            if t.kind != "tag" or t.tag.closing:
                continue
            tag, name = t.tag, t.tag.name
            where = f"<{name}> in {page_name}"
            if name == "script":
                end = t.end
                if i < len(toks) and toks[i].kind == "raw":
                    end = toks[i].end
                    i += 1
                if i < len(toks) and toks[i].kind == "tag" and toks[i].tag.closing and toks[i].tag.name == "script":
                    end = toks[i].end
                    i += 1
                src = tag.value("src")
                if src is None or not src.strip(WS):
                    self.style_attr(tag, doc_base, where, edits)
                    continue
                block, deferred = self.script(tag, src, doc_base)
                if block is None:
                    continue
                if deferred:
                    moved.append(block)
                    edits.append((t.start, end, ""))
                else:
                    edits.append((t.start, end, block))
                continue
            if name == "style":
                if i < len(toks) and toks[i].kind == "raw":
                    r = toks[i]
                    css = text[r.start:r.end]
                    loads = re.search(r"url\(|@import|image-set\(", css, re.I) or (not self.fonts and re.search(r"@font-face", css, re.I))
                    if loads:
                        new = self.css(css, doc_base, f"<style> in {page_name}")
                        self.sizes["css"] += len(new.encode("utf-8"))
                        new = "\n" + re.sub(r"</(style)", r"<\\/\1", new.strip(WS), flags=re.I) + "\n"
                        if new != css:
                            edits.append((r.start, r.end, new))
                    i += 1
                self.style_attr(tag, doc_base, where, edits)
                continue
            if name == "link":
                self.link(t, tag, doc_base, edits)
                continue
            if name in RESOURCE_ATTRS and not (name == "input" and tag.value("type", "").strip(WS).lower() != "image"):
                for an in RESOURCE_ATTRS[name]:
                    a = tag.get(an)
                    if a is None or a.value is None or a.span is None:
                        continue
                    if an == "srcset":
                        val, parts, cur = a.value, [], 0
                        for s, e in srcset_candidates(a.value):
                            uri = self.asset(val[s:e], doc_base, f"{an} of {where}")
                            parts.append(val[cur:s] + (uri if uri is not None else val[s:e]))
                            cur = e
                        new = "".join(parts) + val[cur:]
                    else:
                        uri = self.asset(a.value, doc_base, f"{an} of {where}")
                        new = uri if uri is not None else a.value
                    if new != a.value:
                        edits.append((a.span[0], a.span[1], '"' + attr_escape(new) + '"'))
            elif name == "use":
                for an in ("href", "xlink:href"):
                    v = tag.value(an)
                    if v is not None and classify(v) in ("local", "file", "remote"):
                        self.errors.append(f"cannot inline an external SVG <use> reference: {v} — put the symbol into the page ({where})")
            elif name in ("iframe", "frame"):
                v = tag.value("src")
                if v is not None and classify(v) in ("local", "file", "remote"):
                    self.errors.append(f"cannot inline <{name} src={v}>: a single file cannot embed another page ({where})")
            if tag.get("data-full") is not None and tag.value("data-full"):
                a = tag.get("data-full")                      # lightbox full-size image (hs-media.js)
                uri = self.asset(a.value, doc_base, f"data-full of {where}")
                if uri is not None and a.span is not None:
                    edits.append((a.span[0], a.span[1], '"' + attr_escape(uri) + '"'))
            if name in ("a", "area", "form"):
                for an in (("action",) if name == "form" else ("href", "xlink:href")):
                    v = tag.value(an)
                    if v is not None and classify(v) in ("local", "file"):
                        self.page_links.append(v.strip(WS))
            self.style_attr(tag, doc_base, where, edits)

        if moved:
            body_end = next((t.start for t in reversed(toks) if t.kind == "tag" and t.tag.closing and t.tag.name == "body"), None)
            if body_end is None:
                body_end = next((t.start for t in reversed(toks) if t.kind == "tag" and t.tag.closing and t.tag.name == "html"), len(text))
            edits.append((body_end, body_end, "\n".join(moved) + "\n"))
        self.banner(text, toks, edits)

        edits.sort(key=lambda e: (e[0], e[1]))
        out, cur = [], 0
        for s, e, rep in edits:
            if s < cur:
                raise ExportError(f"internal error: overlapping rewrites at offset {s}")
            out.append(text[cur:s])
            out.append(rep)
            cur = e
        out.append(text[cur:])
        doc = "".join(out)
        self.sizes["html"] = len(doc.encode("utf-8"))
        if not self.errors:
            left = [r for r in resource_refs(doc) if classify(r[1]) in ("local", "file", "remote")]
            for where, ref in left:
                self.errors.append(f"internal error: the export still references {ref} ({where})")
        return doc

    def banner(self, text, toks, edits):
        line = (f"{BANNER_PREFIX}: styles, scripts{', fonts' if self.fonts else ''} and media are inlined"
                f"{'' if self.fonts else '; text uses system fonts'}; opens offline from file://. -->")
        k = 0
        while k < len(toks) and (toks[k].kind == "text" and not text[toks[k].start:toks[k].end].strip(WS)):
            k += 1
        pos = 0
        if k < len(toks) and toks[k].kind == "doctype":
            pos = toks[k].end
            k += 1
        while k < len(toks) and toks[k].kind == "text" and not text[toks[k].start:toks[k].end].strip(WS):
            k += 1
        if k < len(toks) and toks[k].kind == "comment" and text.startswith(BANNER_PREFIX, toks[k].start):
            edits.append((toks[k].start, toks[k].end, line))           # an export of an export
        else:
            edits.append((pos, pos, ("\n" if pos else "") + line + ("" if pos else "\n")))

    def style_attr(self, tag, base, where, edits):
        a = tag.get("style")
        if a is None or a.value is None or a.span is None or not re.search(r"url\(|image-set\(", a.value, re.I):
            return
        new = rewrite_css(a.value, lambda ref: self.asset(ref, base, f"style of {where}"))
        if new != a.value:
            edits.append((a.span[0], a.span[1], '"' + attr_escape(new) + '"'))

    def link(self, t, tag, base, edits):
        rel = set(tag.value("rel", "").lower().split())
        href = tag.value("href")
        where = f"<link rel={' '.join(sorted(rel))}>"
        if "stylesheet" in rel:
            if href is None:
                return
            if "alternate" in rel or tag.get("disabled") is not None:
                self.notes.append(f"dropped an alternate or disabled stylesheet: {href}")
                edits.append((t.start, t.end, ""))
                return
            kind = classify(href)
            if kind == "remote":
                self.errors.append(f"remote resource refused: {href} ({where})")
                return
            if kind == "inert" and href[:5].lower() == "data:":
                css = self.css(decode_data_url(href), base, where)
            elif kind in ("local", "file"):
                path, _ = self.locate(href, base)
                if not path.is_file():
                    self.errors.append(f"missing file: {self.show(path)} ({where})")
                    return
                self.inlined["css"].append(self.show(path))
                css = self.css(path.read_text(encoding="utf-8"), path.parent, self.show(path), (path,))
            else:
                return
            self.sizes["css"] += len(css.encode("utf-8"))
            keep = "".join(f' {k}="{attr_escape(tag.value(k))}"' for k in ("media", "id", "nonce") if tag.value(k))
            edits.append((t.start, t.end, self.style_element(css, keep)))
        elif rel & ICON_RELS:
            a = tag.get("href")
            if a is not None and a.value is not None and a.span is not None:
                uri = self.asset(a.value, base, where)
                if uri is not None:
                    edits.append((a.span[0], a.span[1], '"' + attr_escape(uri) + '"'))
        elif rel & DROP_LINK_RELS:
            edits.append((t.start, t.end, ""))

    def script(self, tag, src, base):
        """(inline <script> element, deferred?) or (None, False) after recording an error."""
        kind = classify(src)
        if kind == "remote":
            self.errors.append(f"remote resource refused: {src} (<script src>)")
            return None, False
        if kind == "inert" and src[:5].lower() == "data:":
            code = decode_data_url(src)
            label = "data: URL"
        elif kind in ("local", "file"):
            path, _ = self.locate(src, base)
            if not path.is_file():
                self.errors.append(f"missing file: {self.show(path)} (<script src>)")
                return None, False
            code = path.read_text(encoding="utf-8").lstrip("\ufeff")
            label = self.show(path)
            self.inlined["js"].append(label)
        else:
            return None, False
        # '</script' would end the element; '<!--' could start the script-data escape states.
        code = re.sub(r"</(script)", r"<\\/\1", code, flags=re.I).replace("<!--", "\\x3C!--")
        self.sizes["js"] += len(code.encode("utf-8"))
        attrs = "".join(f' {a.name}="{attr_escape(a.value)}"' if a.value else f" {a.name}"
                        for a in tag.attrs if a.name not in SCRIPT_DROP_ATTRS)
        is_module = tag.value("type", "").strip(WS).lower() == "module"
        deferred = is_module or tag.get("defer") is not None or tag.get("async") is not None
        if is_module:
            self.notes.append(f"module script inlined as is; any import inside it is not followed: {label}")
        label = label.replace("*/", "* /")
        return f"<script{attrs}>/* {label} */\n{code}\n</script>", deferred


def css_refs(css):
    """URLs a stylesheet loads: its leading @imports, url() values and image-set() strings."""
    refs = []
    head, rest = split_head(strip_comments(css))
    for kind, stmt in head:
        p = parse_import(stmt) if kind == "import" else None
        if p:
            refs.append(p[0])
    rewrite_css(rest, lambda ref: refs.append(ref))
    return refs


def resource_refs(text):
    """Every (where, url) the page would load: stylesheets, scripts, icons, media, SVG images and
    uses, frames, and the URLs inside <style> blocks and style attributes."""
    toks, refs = tokenize(text), []
    for i, t in enumerate(toks):
        if t.kind != "tag" or t.tag.closing:
            continue
        tag, name = t.tag, t.tag.name
        if name == "script" and tag.value("src") is not None:
            refs.append(("<script src>", tag.value("src")))
        elif name == "style" and i + 1 < len(toks) and toks[i + 1].kind == "raw":
            refs += [("<style>", r) for r in css_refs(text[toks[i + 1].start:toks[i + 1].end])]
        elif name == "link":
            rel = set(tag.value("rel", "").lower().split())
            if rel & ({"stylesheet"} | ICON_RELS | DROP_LINK_RELS) and tag.value("href") is not None:
                refs.append((f"<link rel={' '.join(sorted(rel))}>", tag.value("href")))
        elif name in RESOURCE_ATTRS and not (name == "input" and tag.value("type", "").strip(WS).lower() != "image"):
            for an in RESOURCE_ATTRS[name]:
                v = tag.value(an)
                if v is None:
                    continue
                if an == "srcset":
                    refs += [(f"<{name} srcset>", v[s:e]) for s, e in srcset_candidates(v)]
                else:
                    refs.append((f"<{name} {an}>", v))
        elif name in ("use", "iframe", "frame"):
            for an in ("href", "xlink:href", "src"):
                if tag.value(an) is not None:
                    refs.append((f"<{name} {an}>", tag.value(an)))
        if tag.value("data-full"):
            refs.append((f"<{name} data-full>", tag.value("data-full")))
        s = tag.value("style")
        if s:
            refs += [(f"<{name} style>", r) for r in css_refs(s)]
    return refs


# ==================================================================================== font subsetting
PRINTABLE_ASCII = "".join(chr(c) for c in range(0x20, 0x7F))
TEXT_ATTRS = ("alt", "title", "aria-label", "placeholder", "value", "data-caption", "data-label-play", "data-label-pause",
              "data-right", "data-wrong", "label", "content")


def _js_unescape(s):
    r"""\uXXXX, \u{…} and \xXX escapes in a script string → the characters they stand for."""
    def char(m):
        try:
            return chr(int(m.group(1) or m.group(2) or m.group(3), 16))
        except (ValueError, OverflowError):
            return ""
    return re.sub(r"\\u\{([0-9a-fA-F]{1,6})\}|\\u([0-9a-fA-F]{4})|\\x([0-9a-fA-F]{2})", char, s)


def _css_unescape(s):
    """CSS string escapes: a backslash and 1–6 hex digits (plus one optional space) is a code point; a backslash
    before any other character is that character."""
    def char(m):
        if m.group(1):
            n = int(m.group(1), 16)
            return chr(n) if 0 < n <= 0x10FFFF and not 0xD800 <= n <= 0xDFFF else "\ufffd"
        return m.group(2)
    return re.sub(r"\\([0-9a-fA-F]{1,6})[ \t\n]?|\\(.)", char, s, flags=re.S)


def page_characters(text, extra_sources=(), css_sources=()):
    """Every character the page could display: visible text, text-bearing attributes, quoted strings in scripts (the
    page's and the local scripts it loads, escapes decoded), CSS content: strings and the attributes CSS shows
    through attr() (the page's styles and its local stylesheets), and printable ASCII."""
    chars = set(PRINTABLE_ASCII)
    body = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    scripts = re.findall(r"<script\b[^>]*>(.*?)</script\s*>", body, flags=re.S | re.I)
    styles = re.findall(r"<style\b[^>]*>(.*?)</style\s*>", body, flags=re.S | re.I)
    visible = re.sub(r"<(script|style)\b[^>]*>.*?</\1\s*>", " ", body, flags=re.S | re.I)
    shown_attrs = set(TEXT_ATTRS)
    for css in list(styles) + list(css_sources):
        css = re.sub(r"/\*.*?\*/", " ", css, flags=re.S)
        for decl in re.finditer(r"(?<![\w-])content\s*:([^;}]*)", css):
            for m in re.finditer(r'"((?:\\.|[^"\\])*)"|\'((?:\\.|[^\'\\])*)\'', decl.group(1), flags=re.S):
                chars.update(_css_unescape(m.group(1) if m.group(1) is not None else m.group(2)))
            shown_attrs.update(a.lower() for a in re.findall(r"attr\(\s*([\w-]+)", decl.group(1)))
    names = "|".join(re.escape(a) for a in sorted(shown_attrs))
    for m in re.finditer(r"""\s(%s)\s*=\s*(?:"([^"]*)"|'([^']*)')""" % names, visible, flags=re.I):
        chars.update(html_unescape(m.group(2) or m.group(3) or ""))
    visible = re.sub(r"<[^>]*>", " ", visible)
    chars.update(html_unescape(visible))
    for code in list(scripts) + list(extra_sources):
        for m in re.finditer(r"""'((?:\\.|[^'\\\n])*)'|"((?:\\.|[^"\\\n])*)"|`((?:\\.|[^`\\])*)`""", code):
            chars.update(_js_unescape(m.group(1) or m.group(2) or m.group(3) or ""))
    return "".join(sorted(c for c in chars if c.isprintable() or c == " "))


def _stylesheet_closure(path, locate, seen):
    """The text of a local stylesheet and of every local sheet it @imports, each once."""
    if path in seen or not path.is_file():
        return []
    seen.add(path)
    css = path.read_text(encoding="utf-8", errors="replace")
    out = [css]
    for m in re.finditer(r"""@import\s+(?:url\(\s*)?["']?([^"')\s;]+)""", re.sub(r"/\*.*?\*/", " ", css, flags=re.S), flags=re.I):
        if classify(m.group(1)) in ("local", "file"):
            target, _ = locate(m.group(1), path.parent)
            out += _stylesheet_closure(target, locate, seen)
    return out


def subset_font(data, text, ext):
    try:
        from fontTools import subset as ft_subset
        from fontTools.ttLib import TTFont
        import io
        if ext == ".woff2":
            import brotli  # noqa: F401  (fontTools needs it for WOFF2)
    except ImportError:
        raise ExportError("--subset-fonts needs the fontTools and brotli Python packages "
                          "(python3 -m pip install fonttools brotli), or export without --subset-fonts")
    opts = ft_subset.Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.glyph_names = False
    opts.flavor = {".woff2": "woff2", ".woff": "woff"}.get(ext)
    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    sub = ft_subset.Subsetter(opts)
    sub.populate(text=text)
    sub.subset(font)
    out = io.BytesIO()
    font.flavor = opts.flavor
    font.save(out, reorderTables=True)
    return out.getvalue()


def export_page(page, fonts=True, subset=False):
    """(html, exporter) — the exporter carries errors, notes, sizes, inlined files, page links."""
    ex = Exporter(page, fonts, subset)
    return ex.export(), ex


def main(argv):
    args = [a for a in argv if not a.startswith("-")]
    flags = {a for a in argv if a.startswith("-")}
    if "--help" in flags or "-h" in flags:
        print(__doc__.strip())
        return 0
    if len(args) != 2 or flags - {"--no-fonts", "--subset-fonts", "--json"} or {"--no-fonts", "--subset-fonts"} <= flags:
        print("usage: export.py PAGE.html OUT.html [--no-fonts | --subset-fonts] [--json]   (--help for details)", file=sys.stderr)
        return 2
    page, dest = Path(args[0]), Path(args[1])
    if not page.is_file():
        print(f"not a file: {page}", file=sys.stderr)
        return 2
    if dest.resolve() == page.resolve():
        print("refusing to overwrite the source page", file=sys.stderr)
        return 2
    try:
        doc, ex = export_page(page, fonts="--no-fonts" not in flags, subset="--subset-fonts" in flags)
    except ExportError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if ex.errors:
        for e in dict.fromkeys(ex.errors):
            print(f"  {e}", file=sys.stderr)
        print(f"not written: {len(set(ex.errors))} problem(s) above", file=sys.stderr)
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc, encoding="utf-8")
    s = ex.sizes
    kb = lambda n: f"{n / 1024:.1f} KB"
    print(f"wrote {dest} ({kb(s['html'])})")
    print(f"  source page {kb(s['source_html'])} · CSS {kb(s['css'])} from {len(ex.inlined['css'])} file(s) · "
          f"JS {kb(s['js'])} from {len(ex.inlined['js'])} file(s) · fonts {kb(s['fonts'])} · images {kb(s['images'])}"
          f"{' · other ' + kb(s['other']) if s['other'] else ''} (fonts, images and other files are counted as binary; base64 adds a third)")
    if ex.subset:
        print(f"  fonts subset to {len(ex.subset_text or '')} characters: {kb(ex.subset_saved)} smaller before base64")
    links = sorted(set(ex.page_links))
    if links:
        print(f"  {len(links)} link(s) to other local files stay relative (they work only next to the original files): "
              + ", ".join(links[:8]) + (" …" if len(links) > 8 else ""))
    for n in dict.fromkeys(ex.notes):
        print(f"  note: {n}")
    if s["html"] > 1024 * 1024:
        print("  warning: larger than 1 MB — consider --no-fonts or fewer modules", file=sys.stderr)
    if "--json" in flags:
        inlined = {k: list(dict.fromkeys(v)) for k, v in ex.inlined.items()}
        print(json.dumps({"out": str(dest), "sizes": s, "inlined": inlined, "page_links": links,
                          "subset": {"characters": len(ex.subset_text or ""), "saved_bytes": ex.subset_saved} if ex.subset else None,
                          "notes": list(dict.fromkeys(ex.notes))}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
