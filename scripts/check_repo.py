#!/usr/bin/env python3
"""Repository gate for html-skills: one Git repo, one foundation skill (html-style), domain skills built on it.

    python3 scripts/check_repo.py              # every rule below, then every skill's gates
    python3 scripts/check_repo.py --browser    # also Chromium: html-style depth_test and each domain example (run.mjs)
    python3 scripts/check_repo.py --no-gates   # every rule below, no gates
    python3 scripts/check_repo.py --fast       # like --no-gates, without boundary/install and repo/scripts
    python3 scripts/check_repo.py --self-test  # plant one defect per rule in a scratch copy and require it to be caught
    python3 scripts/check_repo.py --json       # also print the findings and gate results as JSON
    (--no-scripts skips repo/scripts.) Needs Python 3.8+ with PyYAML for frontmatter.

What it checks (errors fail; warnings only report):
  repo/single-git      no .git below the root (no nested repositories or submodules)
  repo/skill-layout    every skills/<name>/ has a SKILL.md whose frontmatter parses as YAML and follows the Agent
                       Skills spec: name = folder (lowercase letters, digits, single hyphens, ≤ 64), description
                       1–1024 characters, compatibility ≤ 500, metadata a map of strings with a version, only the
                       spec's fields, a LICENSE in the skill; no SKILL.md anywhere else (tmp/ included)
  repo/scripts         every agent-facing script prints its usage for --help with exit 0
  boundary/foundation  domain skills ship no CSS, fonts, package.json or node_modules — those live in html-style
  boundary/depends     each domain SKILL.md links ../html-style/SKILL.md and the shared content-system;
                       html-style links to no sibling skill's files (dependencies point one way)
  boundary/install     a domain skill copied next to html-style alone (no other sibling) still runs its lint
                       on its own example with exit 0
  dup/files            no file (> 512 bytes) with the same content in two skills (LICENSE excepted)
  dup/scripts          warning: an inline script of 20+ lines repeated across source pages
  repo/links           relative links in the root README.md and AGENTS.md resolve
  hygiene/root         root files, scripts, docs and the CI workflow carry no local paths, process residue or
                       deny-listed names
  gate/*               html-style check.py and unit tests; for each domain skill check.py --root, lint.py on its
                       built examples, and the lint's own tests (lint_test.py or --self-test)
Exit codes: 0 pass, 1 errors found, 2 usage.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
HS = SKILLS / "html-style"
SKIP = {".git", "node_modules", "tmp", "__pycache__", "results"}
FOUNDATION_ONLY = {".css", ".woff2", ".woff", ".ttf", ".otf"}
SPEC_FIELDS = {"name", "description", "license", "allowed-tools", "metadata", "compatibility", "disable-model-invocation"}
# agent-facing scripts whose --help must work (relative to the repo root; per domain skill: its scripts/*.py)
HELP_SCRIPTS = ["skills/html-style/scripts/build.mjs", "skills/html-style/scripts/export.py", "skills/html-style/scripts/check.py",
                "skills/html-style/scripts/datafill.py", "skills/html-style/scripts/section.py", "scripts/check_repo.py"]

findings = []   # (severity, rule, where, message)


def add(sev, rule, where, msg):
    findings.append((sev, rule, str(where), msg))


def rel(p):
    try:
        return Path(p).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(p).name


def files_under(base, skip=SKIP):
    for d, dirs, fs in os.walk(base):
        dirs[:] = sorted(x for x in dirs if x not in skip)
        for f in sorted(fs):
            yield Path(d) / f


def skill_dirs():
    return sorted(p for p in SKILLS.iterdir() if p.is_dir() and p.name not in SKIP)


def load_yaml(text):
    try:
        import yaml
    except ImportError:
        return None, "PyYAML is not installed (python3 -m pip install pyyaml); frontmatter was not parsed"
    try:
        return yaml.safe_load(text), None
    except yaml.YAMLError as e:
        return None, str(e).splitlines()[0]


def frontmatter(path):
    m = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", path.read_text(encoding="utf-8"), re.S)
    if not m:
        return None, "no frontmatter block"
    return load_yaml(m.group(1))


# ----------------------------------------------------------------------------------- structure
def check_structure():
    for d, dirs, fs in os.walk(ROOT):
        if Path(d) != ROOT and ".git" in dirs + fs:
            add("error", "repo/single-git", rel(Path(d) / ".git"), "nested Git repository; the root is the only one")
        dirs[:] = [x for x in dirs if x not in {".git", "node_modules"}]
        if "SKILL.md" in fs:
            p = Path(d) / "SKILL.md"
            if p.parent.parent != SKILLS:
                add("error", "repo/skill-layout", rel(p), "SKILL.md outside skills/<name>/ — agents would discover it as another skill; delete it")
    for s in skill_dirs():
        sk = s / "SKILL.md"
        if not sk.exists():
            add("error", "repo/skill-layout", rel(s), "no SKILL.md")
            continue
        fm, err = frontmatter(sk)
        if err:
            add("error", "repo/skill-layout", rel(sk), f"frontmatter: {err}")
            continue
        if not isinstance(fm, dict):
            add("error", "repo/skill-layout", rel(sk), "frontmatter is not a mapping")
            continue
        extra = set(fm) - SPEC_FIELDS
        if extra:
            add("error", "repo/skill-layout", rel(sk), f"fields outside the Agent Skills spec: {', '.join(sorted(extra))}")
        name = fm.get("name")
        if name != s.name:
            add("error", "repo/skill-layout", rel(sk), f"name {name!r} ≠ folder {s.name!r}")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name or "") or len(name) > 64:
            add("error", "repo/skill-layout", rel(sk), f"name {name!r}: lowercase letters, digits and single hyphens, ≤ 64")
        desc = fm.get("description")
        if not isinstance(desc, str) or not desc.strip() or len(desc) > 1024:
            add("error", "repo/skill-layout", rel(sk), f"description must be 1–1024 characters (has {len(desc) if isinstance(desc, str) else 0})")
        comp = fm.get("compatibility")
        if comp is not None and (not isinstance(comp, str) or len(comp) > 500):
            add("error", "repo/skill-layout", rel(sk), "compatibility must be a string of ≤ 500 characters")
        dmi = fm.get("disable-model-invocation")
        if dmi is not None and not isinstance(dmi, bool):
            add("error", "repo/skill-layout", rel(sk), "disable-model-invocation must be a boolean")
        meta = fm.get("metadata")
        if not isinstance(meta, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in meta.items()):
            add("error", "repo/skill-layout", rel(sk), "metadata must map strings to strings (quote numbers such as the version)")
        elif "version" not in meta:
            add("error", "repo/skill-layout", rel(sk), "metadata.version missing")
        if not (s / "LICENSE").exists() and not fm.get("license"):
            add("error", "repo/skill-layout", rel(s), "no LICENSE file and no license field: a standalone copy would carry no terms")


# ----------------------------------------------------------------------------------- boundaries
LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?|(?:href|src)=\"([^\"]+)\"")


def check_boundaries():
    siblings = [s.name for s in skill_dirs() if s != HS]
    for s in skill_dirs():
        if s == HS:
            continue
        for p in files_under(s, skip=SKIP - {"node_modules"}):
            if "node_modules" in p.parts:
                add("error", "boundary/foundation", rel(p.parent), "node_modules in a domain skill; Node dependencies live in html-style")
                break
            if p.suffix.lower() in FOUNDATION_ONLY:
                add("error", "boundary/foundation", rel(p), f"{p.suffix} file in a domain skill; styles and fonts come from html-style")
            if p.name in ("package.json", "package-lock.json"):
                add("error", "boundary/foundation", rel(p), "package.json in a domain skill; build tooling comes from html-style")
        text = (s / "SKILL.md").read_text(encoding="utf-8") if (s / "SKILL.md").exists() else ""
        for need in ("../html-style/SKILL.md", "../html-style/references/content-system.md"):
            if need not in text:
                add("error", "boundary/depends", rel(s / "SKILL.md"), f"SKILL.md does not link {need}")
    for p in files_under(HS):
        if p.suffix not in (".md", ".html", ".mjs", ".js", ".py"):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for m in LINK.finditer(text):
            url = m.group(1) or m.group(2) or ""
            if any(f"../{n}/" in url or url.startswith(f"{n}/") for n in siblings) and "html-style:" not in url:
                target = (p.parent / url.split("#")[0]).resolve()
                if str(target).startswith(str(SKILLS)) and not str(target).startswith(str(HS)):
                    add("error", "boundary/depends", rel(p), f"html-style links into a sibling skill: {url}")


def check_install():
    """Each domain skill, copied next to html-style alone, still finds its foundation."""
    for s in skill_dirs():
        if s == HS or not (s / "scripts" / "lint.py").exists():
            continue
        with tempfile.TemporaryDirectory() as d:
            for skill in (HS, s):
                shutil.copytree(skill, Path(d) / skill.name, ignore=shutil.ignore_patterns("node_modules", "tmp", "__pycache__", "results"))
            env = {k: v for k, v in os.environ.items() if k != "HTML_STYLE_ROOT"}
            tpl = next(iter(sorted((Path(d) / s.name / "assets").glob("*.src.html"))), None)
            ex = next(iter(sorted((Path(d) / s.name / "examples").rglob("*.html"))), None) if (Path(d) / s.name / "examples").is_dir() else None
            page = next((p for p in sorted((Path(d) / s.name / "examples").rglob("*.html")) if not p.name.endswith(".src.html")), ex) if ex else tpl
            if page is None:
                continue
            r = subprocess.run([sys.executable, "-B", str(Path(d) / s.name / "scripts" / "lint.py"), str(page)],
                               capture_output=True, text=True, env=env, cwd=d)
            if r.returncode != 0:
                tail = (r.stderr or r.stdout).strip().splitlines()[-1:] or [""]
                add("error", "boundary/install", rel(s), f"copied next to html-style alone, lint.py on {page.name} exits {r.returncode}: {tail[0][:160]}")


# ----------------------------------------------------------------------------------- duplication
def check_duplication():
    seen = {}
    for s in skill_dirs():
        for p in files_under(s):
            if p.stat().st_size <= 512 or p.name == "LICENSE":
                continue
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            seen.setdefault(h, []).append(p)
    for h, ps in seen.items():
        owners = {p.relative_to(SKILLS).parts[0] for p in ps}
        if len(owners) > 1:
            add("error", "dup/files", ", ".join(rel(p) for p in ps), "identical file in several skills; keep one owner (shared things belong in html-style)")
    scripts = {}
    pat = re.compile(r"<script(?![^>]*\bsrc=)(?![^>]*type=\"application/json\")[^>]*>(.*?)</script>", re.S)
    for s in skill_dirs():
        for p in files_under(s):
            if not p.name.endswith(".src.html"):
                continue
            for m in pat.finditer(p.read_text(encoding="utf-8", errors="replace")):
                lines = [ln.strip() for ln in m.group(1).splitlines() if ln.strip() and not ln.strip().startswith(("//", "/*", "*"))]
                if len(lines) < 20:
                    continue
                h = hashlib.sha256("\n".join(lines).encode()).hexdigest()
                scripts.setdefault(h, set()).add(rel(p))
    for h, ps in scripts.items():
        if len(ps) > 1:
            add("warning", "dup/scripts", ", ".join(sorted(ps)), "the same inline script in several pages; shared behaviour belongs in an html-style module")


# ----------------------------------------------------------------------------------- hygiene (root files)
def check_root_links():
    """Relative links in the root README.md and AGENTS.md resolve (skill docs: check.py)."""
    for name in ("README.md", "AGENTS.md"):
        p = ROOT / name
        if not p.exists():
            add("error", "repo/skill-layout", name, "missing")
            continue
        text = re.sub(r"(?ms)^```.*?^```", "", p.read_text(encoding="utf-8"))
        for m in re.finditer(r"\]\(\s*<?([^)\s>]+)>?\)", text):
            url = m.group(1)
            if re.match(r"^[a-z][a-z0-9+.-]*:|^#", url):
                continue
            if not (p.parent / url.split("#")[0]).exists():
                add("error", "repo/links", name, f"link {url!r} does not resolve")


def check_root_hygiene():
    sys.path.insert(0, str(HS / "scripts"))
    import check as hscheck  # html-style's rules: one source for the patterns and the deny-list
    deny = {ln.strip().lower() for ln in (HS / "scripts" / "release-denylist.txt").read_text().splitlines() if ln.strip() and not ln.startswith("#")}
    word = re.compile(r"[a-z0-9][a-z0-9._-]*[a-z0-9]|[a-z0-9]")
    targets = [p for p in ROOT.iterdir() if p.is_file() and p.suffix in (".md", ".py", "") and p.name != ".DS_Store"]
    targets += [p for p in (ROOT / "scripts").glob("*.py")] + [ROOT / ".gitignore"]
    targets += [p for p in files_under(ROOT / "docs") if p.suffix == ".md"] if (ROOT / "docs").is_dir() else []
    targets += sorted((ROOT / ".github").rglob("*.yml"))
    for p in sorted(set(targets)):
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        if p.resolve() != Path(__file__).resolve():
            for m in hscheck.Checker.LOCAL_PATH.finditer(text):
                add("error", "hygiene/root", rel(p), f"local path {m.group(0)!r}")
            for m in hscheck.Checker.PROCESS.finditer(text):
                add("error", "hygiene/root", rel(p), f"process residue {m.group(0)!r}")
        for m in word.finditer(text.lower()):
            for c in {m.group(0)} | set(re.split(r"[._-]", m.group(0))):
                if c and hashlib.sha256(c.encode()).hexdigest() in deny:
                    add("error", "hygiene/root", rel(p), "a name from html-style's private deny-list appears here")


# ----------------------------------------------------------------------------------- scripts
def check_script_help():
    scripts = list(HELP_SCRIPTS)
    for s in skill_dirs():
        if s != HS:
            scripts += [rel(p) for p in sorted((s / "scripts").glob("*.py")) if not p.name.endswith("_test.py")]
    for sc in scripts:
        p = ROOT / sc
        if not p.exists():
            add("error", "repo/scripts", sc, "listed script is missing")
            continue
        cmd = ["node", str(p), "--help"] if p.suffix == ".mjs" else [sys.executable, "-B", str(p), "--help"]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            add("error", "repo/scripts", sc, "--help did not return within 60 s (it should print usage and stop)")
            continue
        if r.returncode != 0 or not (r.stdout or r.stderr).strip():
            add("error", "repo/scripts", sc, f"--help exited {r.returncode}; it should print usage and exit 0")


# ----------------------------------------------------------------------------------- gates
def run(cmd, cwd=ROOT, env=None):
    r = subprocess.run(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return r.returncode, r.stdout


def built_examples(skill):
    out = []
    for src in sorted((skill / "examples").rglob("*.src.html")) if (skill / "examples").is_dir() else []:
        page = src.with_name(src.name.replace(".src.html", ".html"))
        if page.exists() and "tmp" not in page.relative_to(skill).parts:
            out.append(page)
    return out


def check_gates(browser):
    py, results = sys.executable, []

    def gate(name, cmd, cwd=ROOT):
        code, out = run(cmd, cwd=cwd)
        last = [ln for ln in out.splitlines() if ln.strip()]
        summary = next((ln for ln in reversed(last) if re.search(r"Result:|PASS|FAIL|^OK|pass \d|tests? \d|pages pass|^# (pass|fail)", ln)), last[-1] if last else "")
        results.append((name, "ok" if code == 0 else "FAIL", summary.strip()[:150]))
        if code != 0:
            add("error", "gate/" + name.split()[0], name, (summary or "failed").strip()[:200])

    gate("html-style check.py", [py, "-B", str(HS / "scripts" / "check.py")])
    gate("html-style build_test", ["node", "--test", str(ROOT / "tests" / "build_test.mjs")])
    gate("html-style pagelib_test", [py, "-B", str(ROOT / "tests" / "pagelib_test.py")])
    gate("html-style datafill_test", [py, "-B", str(ROOT / "tests" / "datafill_test.py")])
    gate("html-style export_test", [py, "-B", str(ROOT / "tests" / "export_test.py")])
    pages = []
    for s in skill_dirs():
        if s == HS:
            continue
        gate(f"{s.name} check.py --root", [py, "-B", str(HS / "scripts" / "check.py"), "--root", str(s)])
        lint = s / "scripts" / "lint.py"
        ex = built_examples(s)
        pages += ex
        if lint.exists() and ex:
            gate(f"{s.name} lint.py", [py, "-B", str(lint)] + [str(p) for p in ex])
        elif not lint.exists():
            add("error", "gate/lint", rel(s), "no scripts/lint.py")
        else:
            add("error", "gate/lint", rel(s), "no built example (examples/**/X.src.html with its X.html) for lint.py to check")
        if (s / "scripts" / "lint_test.py").exists():
            gate(f"{s.name} lint_test.py", [py, "-B", str(s / "scripts" / "lint_test.py")])
        elif lint.exists() and "--self-test" in lint.read_text(encoding="utf-8"):
            gate(f"{s.name} lint.py --self-test", [py, "-B", str(lint), "--self-test"])
    if browser:
        gate("html-style depth_test (Chromium)", ["node", "--test", str(ROOT / "tests" / "depth_test.mjs")])
    if browser and pages:
        gate("browser run_browser.mjs (domain examples)", ["node", str(HS / "scripts" / "run_browser.mjs"), "--files", ",".join(str(p) for p in pages),
                                                            "--out", str(ROOT / "tmp" / "shots")])
    return results


# ----------------------------------------------------------------------------------- self-test
def self_test():
    """Plant one defect per rule in a scratch copy of the repository and require check_repo (--no-gates) to catch it."""
    def edit(path, old, new):
        def plant(r):
            text = (r / path).read_text(encoding="utf-8")
            if old not in text:
                raise SystemExit(f"self-test: anchor {old[:40]!r} not found in {path}; update the plant")
            (r / path).write_text(text.replace(old, new, 1), encoding="utf-8")
        return plant

    def write(path, text):
        def plant(r):
            (r / path).parent.mkdir(parents=True, exist_ok=True)
            (r / path).write_text(text, encoding="utf-8")
        return plant

    plants = [
        # an unquoted version that YAML reads as a number — metadata values must be strings
        ("repo/skill-layout", lambda r: (r / "skills/html-paper/SKILL.md").write_text(
            re.sub(r'version: "[^"]*"', "version: 1.0", (r / "skills/html-paper/SKILL.md").read_text(encoding="utf-8"), count=1), encoding="utf-8")),
        ("repo/skill-layout", edit("skills/html-style/SKILL.md", "\nlicense: MIT\n", "\nlicense: MIT\nauthor: x\n")),
        ("repo/skill-layout", write("tmp/stray/SKILL.md", "---\nname: x\n---\n")),
        ("repo/single-git", lambda r: (r / "skills/html-paper/.git").mkdir()),
        ("repo/scripts", write("skills/html-paper/scripts/broken.py", "import sys\nsys.exit(4)\n")),
        ("boundary/foundation", write("skills/html-paper/assets/x.css", "a{}")),
        ("boundary/depends", lambda r: (r / "skills/html-style/README.md").write_text(
            (r / "skills/html-style/README.md").read_text(encoding="utf-8") + "\n[x](../html-paper/SKILL.md)\n", encoding="utf-8")),
        # a domain lint that reaches into another domain skill fails when copied next to html-style alone
        ("boundary/install", lambda r: (
            (r / "skills/html-sibling/scripts").mkdir(parents=True, exist_ok=True),
            (r / "skills/html-sibling/scripts/sibling_helper.py").write_text("X = 1\n", encoding="utf-8"),
            edit("skills/html-paper/scripts/lint.py", '\nTOOL = "html-paper/lint"',
                 '\nsys.path.insert(0, str(Path(__file__).resolve().parents[2] / "html-sibling" / "scripts"))\n'
                 'import sibling_helper  # noqa: E402,F401\nTOOL = "html-paper/lint"')(r),
        )),
        ("dup/files", lambda r: shutil.copy(r / "skills/html-style/scripts/pagelib.py", r / "skills/html-paper/scripts/pagelib.py")),
        ("repo/links", lambda r: (r / "README.md").write_text((r / "README.md").read_text(encoding="utf-8") + "\n[x](missing.md)\n", encoding="utf-8")),
        ("hygiene/root", lambda r: (r / "README.md").write_text(
            (r / "README.md").read_text(encoding="utf-8") + "\n/Users/someone/x\n", encoding="utf-8")),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as d:
        base = Path(d) / "base"
        shutil.copytree(ROOT, base, ignore=shutil.ignore_patterns(".git", "node_modules", "tmp", "__pycache__", "results"))
        clean = subprocess.run([sys.executable, "-B", str(base / "scripts/check_repo.py"), "--no-gates"], capture_output=True, text=True)
        if clean.returncode != 0:
            print("self-test: the unmodified copy does not pass --no-gates:\n" + clean.stdout[-1500:])
            return 1
        for i, (rule, plant) in enumerate(plants):
            work = Path(d) / f"case{i}"
            shutil.copytree(base, work)
            plant(work)
            r = subprocess.run([sys.executable, "-B", str(work / "scripts/check_repo.py"), "--no-gates"], capture_output=True, text=True)
            caught = r.returncode == 1 and re.search(rf"error\s+{re.escape(rule)}\b", r.stdout)
            print(f"  {'ok  ' if caught else 'MISS'} {rule}")
            failed += not caught
            shutil.rmtree(work)
    rules = sorted({rule for rule, _ in plants})
    print(f"check_repo self-test: {'PASS' if not failed else 'FAIL'} — {len(plants) - failed}/{len(plants)} planted defects caught "
          f"({len(rules)} rules; dup/scripts is a warning and gate/* runs other tools, so neither is planted)")
    return 1 if failed else 0


def main(argv):
    known = {"--browser", "--fast", "--no-gates", "--json", "--self-test", "--no-scripts", "-h", "--help"}
    if any(a in ("-h", "--help") for a in argv):
        print(__doc__.strip())
        return 0
    if set(argv) - known:
        print(f"usage: check_repo.py [--fast | --no-gates | --browser] [--no-scripts] [--json] | --self-test | --help   (unknown: {' '.join(sorted(set(argv) - known))})", file=sys.stderr)
        return 2
    if "--self-test" in argv:
        return self_test()
    browser, fast = "--browser" in argv, "--fast" in argv
    check_structure()
    check_boundaries()
    check_duplication()
    check_root_links()
    check_root_hygiene()
    if not fast:
        check_install()
    if "--no-scripts" not in argv and not fast:
        check_script_help()
    results = [] if fast or "--no-gates" in argv else check_gates(browser)
    skills = [s.name for s in skill_dirs()]
    print(f"html-skills check · {len(skills)} skills: {', '.join(skills)}")
    for name, status, summary in results:
        print(f"  {status:4} {name:38} {summary}")
    errors = [f for f in findings if f[0] == "error"]
    warnings = [f for f in findings if f[0] == "warning"]
    for sev, rule, where, msg in errors + warnings:
        print(f"  {sev:7} {rule:20} {where}  {msg}")
    print(f"Result: {'FAIL' if errors else 'PASS'} — {len(errors)} error(s), {len(warnings)} warning(s)")
    if "--json" in argv:
        print(json.dumps({"errors": errors, "warnings": warnings, "gates": results}, ensure_ascii=False, indent=1))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
