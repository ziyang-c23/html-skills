#!/usr/bin/env python3
"""Scaffold, build, lint, and extract talk drafts for an html-paper reading page.

    python3 scripts/build_paper.py --init DIR [--arxiv ID] [--shared-figures PATH | --no-figures-dir] [--force]
    python3 scripts/build_paper.py PAGE_OR_DIR [--check] [--no-fonts | --subset-fonts]
                                               [--no-lint] [--no-talk] [--strict]
                                               [--browser [--shots-dir DIR] [--no-shots]]

Orchestrates the full single-paper workflow on top of html-style (found via HTML_STYLE_ROOT,
else as the sibling directory ../html-style):
  1. Build:   node <html-style>/scripts/build.mjs X.src.html X.html
  2. Lint:    python3 <html-paper>/scripts/lint.py X.html
  3. Talk:    python3 <html-paper>/scripts/talk.py X.html -o talk.md (or --check)
  4. Browser: optional node <html-style>/scripts/run_browser.mjs --files X.html

In --check mode nothing is written: exit 1 if the built HTML or talk.md is stale, or if lint
reports errors (or warnings under --strict). Exit 2 on usage/input problems.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True   # no __pycache__ in html-paper or html-style

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent


def html_style_root():
    env = os.environ.get("HTML_STYLE_ROOT")
    return Path(env).resolve() if env else SKILL.parent / "html-style"


def resolve_source(target):
    """Accept a *.src.html file or a directory containing index.src.html (or a single *.src.html)."""
    p = Path(target).resolve()
    if p.is_dir():
        idx = p / "index.src.html"
        if idx.is_file():
            return idx
        cands = sorted(p.glob("*.src.html"))
        if len(cands) == 1:
            return cands[0]
        if len(cands) > 1:
            raise ValueError(f"multiple *.src.html files in {target}; pass one explicitly")
        raise ValueError(f"no *.src.html found in {target}")
    if p.is_file() and p.name.endswith(".src.html"):
        return p
    raise ValueError(f"expected a directory or *.src.html file: {target}")


def built_path(src):
    return src.with_name(src.name[: -len(".src.html")] + ".html")


def init_project(dest_dir, arxiv_id=None, force=False, figures_dir=True, shared_figures=None):
    dest = Path(dest_dir).resolve()
    src_out = dest / "index.src.html"
    if src_out.exists() and not force:
        print(f"build_paper.py: {src_out} already exists (pass --force to overwrite)", file=sys.stderr)
        return 2
    tpl_path = SKILL / "assets" / "paper.src.html"
    if not tpl_path.is_file():
        print(f"build_paper.py: template missing at {tpl_path}", file=sys.stderr)
        return 1
    text = tpl_path.read_text(encoding="utf-8")
    if arxiv_id:
        clean_id = re.sub(r"^arXiv:", "", arxiv_id.strip(), flags=re.IGNORECASE)
        text = text.replace("https://arxiv.org/abs/0000.00000", f"https://arxiv.org/abs/{clean_id}")
        text = text.replace(">arXiv 编号<", f">arXiv {clean_id}<")
    if shared_figures:
        shared_prefix = shared_figures.strip().rstrip("/\\")
        text = text.replace("figures/fig-1.png", f"{shared_prefix}/fig-1.png")
    dest.mkdir(parents=True, exist_ok=True)
    create_figs = figures_dir and not shared_figures
    if create_figs:
        (dest / "figures").mkdir(exist_ok=True)
    src_out.write_text(text, encoding="utf-8")
    fig_note = (
        f"reusing shared figures from {shared_figures.strip()}"
        if shared_figures
        else ("with figures/ directory" if create_figs else "without figures/ directory")
    )
    print(f"initialized {src_out} ({fig_note}; body keeps data-template until filled)")
    print("next:")
    print(f"  1. Edit {src_out} and remove data-template from <body>")
    print(f"  2. Run: python3 {HERE / 'build_paper.py'} {dest}")
    return 0


def run_step(label, cmd, env=None):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
    except FileNotFoundError as exc:
        print(f"  {label:8} FAIL  command not found: {cmd[0]} ({exc})", file=sys.stderr)
        return 1, ""
    out = r.stdout.strip()
    if out:
        for line in out.splitlines():
            print(f"  {label:8} {line}")
    return r.returncode, out


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Scaffold, build, lint, and extract talk drafts for an html-paper reading page.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python3 scripts/build_paper.py --init paper-note --arxiv 1706.03762v7\n"
            "  python3 scripts/build_paper.py --init paper-note --arxiv 1706.03762v7 --shared-figures ../figure-assets\n"
            "  python3 scripts/build_paper.py paper-note\n"
            "  python3 scripts/build_paper.py paper-note --check\n"
            "  python3 scripts/build_paper.py paper-note --browser --shots-dir tmp/paper-note/shots\n"
        ),
    )
    ap.add_argument("target", nargs="?", help="Paper directory (with index.src.html) or path to X.src.html")
    ap.add_argument("--init", metavar="DIR", help="Scaffold a new paper note directory from assets/paper.src.html")
    ap.add_argument("--arxiv", help="With --init: prefill the arXiv ID in template links")
    ap.add_argument("--shared-figures", metavar="PATH", help="With --init: relative path to an existing shared figure directory (skips creating empty figures/)")
    ap.add_argument("--no-figures-dir", action="store_true", help="With --init: do not create an empty figures/ subdirectory")
    ap.add_argument("--force", action="store_true", help="With --init: overwrite existing index.src.html")
    ap.add_argument("--check", action="store_true", help="Write nothing; fail if built HTML or talk.md is stale")
    ap.add_argument("--no-fonts", action="store_true", help="Pass --no-fonts to html-style build.mjs")
    ap.add_argument("--subset-fonts", action="store_true", help="Pass --subset-fonts to html-style build.mjs")
    ap.add_argument("--no-lint", action="store_true", help="Skip scripts/lint.py")
    ap.add_argument("--no-talk", action="store_true", help="Skip scripts/talk.py")
    ap.add_argument("--talk-out", metavar="FILE", help="Talk Markdown path (default: <dir>/talk.md)")
    ap.add_argument("--strict", action="store_true", help="Treat lint warnings as errors")
    ap.add_argument("--browser", action="store_true", help="Also run html-style scripts/run_browser.mjs")
    ap.add_argument("--shots-dir", metavar="DIR", help="With --browser: screenshot output directory (default: tmp/shots)")
    ap.add_argument("--no-shots", action="store_true", help="With --browser: skip saving PNG screenshots")
    args = ap.parse_args(argv)

    if args.init:
        return init_project(
            args.init,
            arxiv_id=args.arxiv,
            force=args.force,
            figures_dir=not args.no_figures_dir,
            shared_figures=args.shared_figures,
        )
    if not args.target:
        ap.error("provide a paper directory / *.src.html, or use --init DIR")
    if args.no_fonts and args.subset_fonts:
        ap.error("--no-fonts and --subset-fonts are mutually exclusive")

    try:
        src = resolve_source(args.target)
    except ValueError as exc:
        print(f"build_paper.py: {exc}", file=sys.stderr)
        return 2

    hs = html_style_root()
    build_mjs = hs / "scripts" / "build.mjs"
    if not build_mjs.is_file():
        print(
            f"build_paper.py: html-style build.mjs not found at {build_mjs}. "
            "Install html-style next to html-paper, or set HTML_STYLE_ROOT.",
            file=sys.stderr,
        )
        return 1

    out = built_path(src)
    talk_out = Path(args.talk_out).resolve() if args.talk_out else out.with_name("talk.md")

    # 1. Build (or check build freshness)
    bcmd = ["node", str(build_mjs), str(src), str(out)]
    if args.check:
        bcmd.append("--check")
    if args.no_fonts:
        bcmd.append("--no-fonts")
    if args.subset_fonts:
        bcmd.append("--subset-fonts")
    benv = dict(os.environ)
    benv.setdefault("PYTHON", sys.executable)
    rc, _ = run_step("build", bcmd, env=benv)
    if rc != 0:
        return 1

    # 2. Structural lint
    if not args.no_lint:
        lcmd = [sys.executable, "-B", str(HERE / "lint.py")]
        if args.strict:
            lcmd.append("--strict")
        lcmd.append(str(out))
        lrc, _ = run_step("lint", lcmd)
        if lrc != 0:
            return 1

    # 3. Talk draft extraction (or freshness check)
    if not args.no_talk:
        tcmd = [sys.executable, "-B", str(HERE / "talk.py"), str(out)]
        tcmd += ["--check", str(talk_out)] if args.check else ["-o", str(talk_out)]
        trc, _ = run_step("talk", tcmd)
        if trc != 0:
            return 1

    # 4. Optional Chromium verification
    if args.browser:
        browser_mjs = hs / "scripts" / "run_browser.mjs"
        shots = Path(args.shots_dir).resolve() if args.shots_dir else Path.cwd() / "tmp" / "shots"
        br_cmd = ["node", str(browser_mjs), "--files", str(out), "--out", str(shots)]
        if args.no_shots:
            br_cmd.append("--no-shots")
        brc, _ = run_step("browser", br_cmd)
        if brc != 0:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
