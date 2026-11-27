#!/usr/bin/env python3
"""Build this example via html-paper's scripts/build_paper.py.

    python3 build.py           # index.src.html → index.html, lint, and talk.md
    python3 build.py --check   # exit 1 if index.html or talk.md is stale or lint fails; writes nothing

Run from anywhere. html-style is found through HTML_STYLE_ROOT, else as this skill's sibling.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD_PAPER = HERE.parents[1] / "scripts" / "build_paper.py"


def main(argv):
    cmd = [sys.executable, "-B", str(BUILD_PAPER), str(HERE)] + [a for a in argv if a in ("--check", "--no-fonts", "--subset-fonts", "--strict")]
    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
