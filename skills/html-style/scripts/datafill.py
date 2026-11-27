#!/usr/bin/env python3
"""Write computed values into a page source, so every number on the page comes from one JSON file.

    python3 scripts/datafill.py PAGE.src.html DATA.json             # fill in place
    python3 scripts/datafill.py PAGE.src.html DATA.json --check     # exit 1 if a fill would change the page; writes nothing
    python3 scripts/datafill.py PAGE.src.html DATA.json --list      # print the keys the page uses, one per line

Markup (any element; the element keeps its tag and other attributes):

    <span data-value="ch01.mean">5</span>                       text ← format(value)
    <span data-value="ratio" data-format="pct1">12.5%</span>     formats: raw (default), int, f0…f6, pct, pct0…pct3,
                                                                 thousands (12,345), bytes-kb (255.6 KB), sig3 (12345 → 12300)
    <data data-value="cost.bytes" value="261759">255.6 KB</data> the value= attribute gets the raw number, the text
    <time data-value="measured" datetime="…">…</time>           the formatted value (datetime= for <time>)
    <tbody data-html="tables.sizes">…</tbody>                    content ← the HTML string stored at that key, as is
    <span data-tex="10\\times 2 = 20" data-check="ch.a ch.b">    checked, not written: each listed value (formatted with
                                                                 data-format if given) must appear in the element as a whole
                                                                 number — in its data-tex when it has one, else in its text.
                                                                 For numbers inside formulas and prose the page writes itself.

Keys are dotted paths into DATA.json ("a.b.0.c"); a key present as-is at the top level ("ch01.mean") wins. A key that is missing, a value of the wrong kind for its format, or
a format name that does not exist stops the run (exit 1) and nothing is written. Text written by hand inside a marked
element is replaced; put words around the element, not inside it. Nested marked elements are refused. Attribute values
may contain ">"; the end tag is found by counting nested elements of the same name. Numbers round half away from zero.

As a library (data scripts that compute and fill in one go):

    import datafill
    text, changed = datafill.fill(text, data)          # raises datafill.FillError
    datafill.keys(text)                                # → ["ch01.mean", …]  (data-value, data-html and data-check)
    datafill.verify(text, data)                        # → problems of data-check elements (list of strings)

Exit codes: 0 ok, 1 problems (missing keys, stale page with --check, bad formats), 2 usage.
"""
import html
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

# A start tag: name, then attributes whose values may be quoted (and contain ">") — not a "[^>]*" guess.
START = re.compile(r"""<(?P<tag>[a-zA-Z][a-zA-Z0-9-]*)(?P<attrs>(?:\s+[^\s"'<>/=]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)*)\s*(?P<selfclose>/?)>""")
ATTR_ALL = re.compile(r"""\s([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
KINDS = ("data-value", "data-html", "data-check")


class FillError(ValueError):
    pass


def attributes(attrs):
    out = {}
    for m in ATTR_ALL.finditer(attrs):
        out.setdefault(m.group(1).lower(), html.unescape(next((g for g in m.groups()[1:] if g is not None), "")))
    return out


def marks(text):
    """Every element carrying data-value, data-html or data-check: dicts with tag, attrs (parsed), the spans of the
    start tag, body and end tag, and the line. The end tag is found by counting nested elements of the same name."""
    masked = re.sub(r"<!--[\s\S]*?-->", lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)
    out = []
    for m in START.finditer(masked):
        tag = m.group("tag").lower()
        a = attributes(m.group("attrs"))
        kind = next((k for k in KINDS if k in a), None)
        if not kind:
            continue
        line = text.count("\n", 0, m.start()) + 1
        if tag in VOID or m.group("selfclose"):
            raise FillError(f"line {line}: <{tag} {kind}> has no content to fill")
        depth, pos = 1, m.end()
        pat = re.compile(r'<(/?)%s(?=[\s/>])(?:[^>"\']|"[^"]*"|\'[^\']*\')*?(/?)>' % re.escape(tag), re.I)
        while depth:
            n = pat.search(masked, pos)
            if not n:
                raise FillError(f"line {line}: <{tag} {kind}=\"{a[kind]}\"> is never closed")
            if n.group(1):
                depth -= 1
            elif not n.group(2):
                depth += 1
            pos = n.end()
        out.append({"tag": tag, "attrs": a, "kind": kind, "key": a[kind], "line": line,
                    "start": m.start(), "open_end": m.end(), "body_end": n.start(), "end": n.end(),
                    "open": text[m.start():m.end()], "close": text[n.start():n.end()]})
    for i, outer in enumerate(out):                                   # nested marks: refuse, any tag
        for inner in out[i + 1:]:
            if outer["open_end"] <= inner["start"] < outer["body_end"]:
                raise FillError(f"line {inner['line']}: a {inner['kind']} element inside the {outer['kind']} element of line {outer['line']}; nesting is not supported")
    return out


def lookup(data, key):
    if isinstance(data, dict) and key in data:          # a flat key that itself contains dots ("ch01.mean")
        return data[key]
    node = data
    for part in key.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.lstrip("-").isdigit() and -len(node) <= int(part) < len(node):
            node = node[int(part)]
        else:
            raise FillError(f"key {key!r}: no {part!r} in the data")
    return node


def _num(value, key, fmt):
    """The value as a Decimal of its shortest repr (0.1 → 0.1, not 0.1000000000000000055…)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FillError(f"key {key!r}: format {fmt!r} needs a number, got {type(value).__name__} {value!r}")
    if value != value or value in (float("inf"), float("-inf")):
        raise FillError(f"key {key!r}: {value!r} cannot be shown as a number")
    return Decimal(repr(value)) if isinstance(value, float) else Decimal(value)


def _round(d, places, key):
    """Round half away from zero (2.5 → 3, 0.125 → 0.13 at 2 places), as people round by hand; −0 becomes 0."""
    try:
        r = d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise FillError(f"key {key!r}: {d} is too large to show with {places} decimal places") from None
    return abs(r) if r == 0 else r


def format_value(value, fmt, key="?"):
    fmt = fmt or "raw"
    if fmt == "raw":
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        if isinstance(value, (dict, list)):
            raise FillError(f"key {key!r}: is a {type(value).__name__}; point at a single value")
        return str(value)
    if fmt == "int":
        return f"{_round(_num(value, key, fmt), 0, key):f}"
    m = re.fullmatch(r"f([0-6])", fmt)
    if m:
        return f"{_round(_num(value, key, fmt), int(m.group(1)), key):f}"
    m = re.fullmatch(r"pct([0-3])?", fmt)
    if m:
        return f"{_round(_num(value, key, fmt) * 100, int(m.group(1) or 0), key):f}%"
    if fmt == "thousands":
        d = _num(value, key, fmt)
        return f"{_round(d, 0 if d == d.to_integral_value() else 2, key):,f}"
    if fmt == "bytes-kb":
        return f"{_round(_num(value, key, fmt) / 1024, 1, key):f} KB"
    if fmt == "sig3":                                    # three significant digits, never an exponent: 12345 → 12300
        d = _num(value, key, fmt)
        if d == 0:
            return "0"
        places = 2 - d.adjusted()
        if places >= 0:
            return f"{_round(d, places, key):f}"
        return f"{_round(d.scaleb(places), 0, key).scaleb(-places):f}"
    raise FillError(f"key {key!r}: unknown data-format {fmt!r}")


def keys(text):
    out = []
    for m in marks(text):
        out += m["key"].split() if m["kind"] == "data-check" else [m["key"]]
    return out


def _as_token(value):
    """'−1' and '-1' are the same sign; TeX's '\\%' is a percent sign; compare in one form."""
    return value.replace("−", "-").replace("\\%", "%")


def contains_number(haystack, number):
    """number occurs in haystack as a whole number: not inside a longer number, not as a sub/superscript, and with
    its sign — 5 is not found in "−5" or "(-5)", but is found in "10-5" and "x - 5", where the dash is a minus
    between two terms; −5 is found in "= −5" but not in "10-5"."""
    h, n = _as_token(haystack), _as_token(number)
    if n.startswith("-"):
        before = r"(?<![\w.^)\]}])"                        # the sign is unary: nothing term-like right before it
    else:
        before = r"(?<![\d.^_])(?<!(?<![\w)\]}])-)"         # no unary minus right before the digits
    return re.search(before + re.escape(n) + r"(?![\d])(?!\.\d)", h) is not None


def verify(text, data, found=None):
    """Problems (strings) of data-check elements: each listed key's formatted value must occur in the element."""
    problems = []
    for m in found if found is not None else marks(text):
        if m["kind"] != "data-check":
            continue
        fmt = m["attrs"].get("data-format")
        tex = m["attrs"].get("data-tex")
        hay = tex if tex is not None else " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text[m["open_end"]:m["body_end"]])).split())
        for key in m["key"].split():
            try:
                want = format_value(lookup(data, key), fmt, key)
            except FillError as e:
                problems.append(f"line {m['line']}: {e}")
                continue
            if not contains_number(hay, want):
                where = "its data-tex" if tex is not None else "its text"
                problems.append(f"line {m['line']}: key {key!r} = {want} does not appear in {where}: {hay[:80]!r}")
    return problems


def fill(text, data):
    """Return (new_text, [changed keys]). Raises FillError listing every problem found; nothing is half-written."""
    problems, changed, parts, pos = [], [], [], 0
    found = marks(text)
    for m in found:
        if m["kind"] == "data-check":
            continue
        key = m["key"]
        try:
            value = lookup(data, key)
            if m["kind"] == "data-html":
                if not isinstance(value, str):
                    raise FillError(f"key {key!r}: data-html needs an HTML string, got {type(value).__name__}")
                new_body, new_open = value, m["open"]
            else:
                new_body = html.escape(format_value(value, m["attrs"].get("data-format"), key), quote=False)
                raw = html.escape(format_value(value, "raw", key), quote=True)
                new_open = m["open"]
                for name in ("value", "datetime"):
                    if name in m["attrs"]:
                        new_open = re.sub(r'(\s%s\s*=\s*)(?:"[^"]*"|\'[^\']*\'|[^\s>]+)' % name,
                                          lambda mm: f'{mm.group(1)}"{raw}"', new_open, count=1)
        except FillError as e:
            problems.append(f"line {m['line']}: {e}")
            continue
        body = text[m["open_end"]:m["body_end"]]
        if new_body != body or new_open != m["open"]:
            changed.append(key)
        parts += [text[pos:m["start"]], new_open, new_body]
        pos = m["body_end"]
    parts.append(text[pos:])
    out = "".join(parts)
    problems += verify(out, data)
    if problems:
        raise FillError("; ".join(dict.fromkeys(problems)))
    return out, changed


def main(argv):
    if any(a in ("-h", "--help") for a in argv):
        print(__doc__.strip())
        return 0
    flags = {a for a in argv if a.startswith("-")}
    files = [a for a in argv if not a.startswith("-")]
    if flags - {"--check", "--list"} or {"--check", "--list"} <= flags:
        print("usage: datafill.py PAGE.src.html DATA.json [--check | --list]   (--help for the markup)", file=sys.stderr)
        return 2
    if "--list" in flags:
        if len(files) not in (1, 2):
            print("usage: datafill.py PAGE.src.html [DATA.json] --list   (--help for the markup)", file=sys.stderr)
            return 2
        page = Path(files[0])
        if not page.is_file():
            print(f"datafill: not a file: {page}", file=sys.stderr)
            return 2
        try:
            print("\n".join(dict.fromkeys(keys(page.read_text(encoding="utf-8")))))
        except FillError as e:
            print(f"datafill: {page.name}: {e}", file=sys.stderr)
            return 1
        return 0
    if len(files) != 2:
        print("usage: datafill.py PAGE.src.html DATA.json [--check | --list]   (--help for the markup)", file=sys.stderr)
        return 2
    page, data_path = Path(files[0]), Path(files[1])
    for f in (page, data_path):
        if not f.is_file():
            print(f"datafill: not a file: {f}", file=sys.stderr)
            return 2
    text = page.read_text(encoding="utf-8")
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
        out, changed = fill(text, data)
    except (FillError, json.JSONDecodeError) as e:
        print(f"datafill: {page.name}: {e}", file=sys.stderr)
        return 1
    n = len(keys(text))
    if "--check" in flags:
        if out != text:
            print(f"STALE: {page.name}: {len(set(changed))} key(s) differ from {data_path.name}: {', '.join(sorted(set(changed))[:8])}")
            return 1
        print(f"ok: {page.name}: {n} marked value(s) match {data_path.name}")
        return 0
    if out != text:
        page.write_text(out, encoding="utf-8")
    print(f"{'wrote' if out != text else 'unchanged'}: {page.name}: {n} marked value(s), {len(set(changed))} changed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
