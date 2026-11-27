#!/usr/bin/env python3
"""Print one or more sections of a Markdown file — so an agent reads the part it needs, not the whole file.

    python3 scripts/section.py FILE.md                 # list the headings (level, line, tokens ≈, name)
    python3 scripts/section.py FILE.md "数据表"         # print the section whose heading matches, with its subsections
    python3 scripts/section.py FILE.md "速查" "数据表"   # several sections, in the order asked

A name matches a heading when it equals the heading's name (numbers like "3." or "§3" ignored) or the part of it before
or after a separator ("取材" matches "取材：只用核实过的一手材料"; "Setup card" matches "实验设置卡 Setup card").
Exit 1 when a name matches no heading (the headings are listed so the agent can retry), 2 on usage errors.
"""
import re
import sys
from pathlib import Path

SEP = " （(：:·—–-，、/"


def name_of(h):
    h = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h)
    h = re.sub(r"[`*_]", "", h).strip()
    h = re.sub(r"^(§\s?)?\d+(\.\d+)*\.?\s+", "", h)
    return re.sub(r"\s+", " ", h).strip()


def matches(name, heading):
    x, h = name_of(name), name_of(heading)
    if h == x:
        return True
    return len(h) > len(x) and ((h.startswith(x) and h[len(x)] in SEP) or (h.endswith(x) and h[-len(x) - 1] in SEP))


def headings(lines):
    out, fence = [], None
    for i, line in enumerate(lines):
        m = re.match(r"^(`{3,}|~{3,})(.*)$", line)
        if m:
            if fence is None:
                fence = m.group(1)
            elif m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not m.group(2).strip():
                fence = None
            continue
        if fence:
            continue
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", line)
        if m:
            out.append((i, len(m.group(1)), m.group(2)))
    return out


def tokens(text):
    cjk = len(re.findall(r"[㐀-鿿豈-﫿]", text))
    return cjk + (len(text) - cjk) // 4


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0 if argv else 2
    path = Path(argv[0])
    if not path.is_file():
        print(f"section.py: not a file: {path}", file=sys.stderr)
        return 2
    lines = path.read_text(encoding="utf-8").split("\n")
    hs = headings(lines)
    if len(argv) == 1:
        for k, (i, level, h) in enumerate(hs):
            end = next((j for j, lv, _ in hs[k + 1:] if lv <= level), len(lines))
            print(f"{'#' * level:6} {i + 1:5}  ≈{tokens(chr(10).join(lines[i:end])):6}  {h}")
        return 0
    missing = []
    for name in argv[1:]:
        hit = next(((k, i, lv) for k, (i, lv, h) in enumerate(hs) if matches(name, h)), None)
        if not hit:
            missing.append(name)
            continue
        k, i, level = hit
        end = next((j for j, lv, _ in hs[k + 1:] if lv <= level), len(lines))
        print("\n".join(lines[i:end]).rstrip() + "\n")
    if missing:
        print(f"section.py: no heading matches {', '.join(repr(m) for m in missing)} in {path.name}; headings:", file=sys.stderr)
        for _, level, h in hs:
            print(f"  {'#' * level} {h}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
