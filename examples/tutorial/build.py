"""Build examples/tutorial/index.html from index.src.html.

    python3 examples/tutorial/build.py
    python3 examples/tutorial/build.py --check   # rebuild in a temporary copy, exit 1 if index.html differs

1. Runs every command shown on the page (cwd = this folder) and stores the real
   output in runs/<name>.txt, plus runs/stats.json from `run_steps.py stats`.
2. Fills index.src.html:
     {{key|fmt}}         value from the DATA dict below (fmt: int, f1, f2, pct, repr, tok, chars,
                         ids, pair, json, raw)
     <!--@code:NAME-->   code figure (slice of a real file, real line numbers, marks);
                         <!--@code:NAME|cls--> adds classes, e.g. hs-lane-wide
     <!--@term:NAME-->   terminal figure with the captured command(s) and output (same |cls)
     <!--@diff:merge-->  diff of buggy_merge.merge -> bpe.merge
     <!--@chips:N-->     token chips for SAMPLES[N] (static; the page script re-renders)
     <!--@chain:TEXT-->  table rows: the merges that built the token TEXT, in learning order
     <!--@sig:NAME-->    call signature of a bpe.py function, read from the source with ast
     <!--@svg:curve-->   compression curve; <!--@rows:merges--> merge table body
     <!--@rows:cli-->    CLI parameter rows, read from bpe.py's argparse calls with ast
     <!--@json:model-->  learned merges for the in-page tokenizer
     <!--@json:checks--> ids from tokenizers trained at several vocab sizes (page self-check)
Nothing on the page is typed in by hand that a script computed.
"""
import ast
import datetime
import difflib
import html
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
DEMO = "面包店七点开门，sourdough 九点出炉。"

COMMANDS = {
    "version": ["python3", "--version"],
    "bytes": ["python3", "run_steps.py", "bytes"],
    "pairs": ["python3", "run_steps.py", "pairs"],
    "merge": ["python3", "run_steps.py", "merge"],
    "train": ["python3", "run_steps.py", "train"],
    "codec": ["python3", "run_steps.py", "codec"],
    "unittest": ["python3", "-m", "unittest", "-v", "test_bpe"],
    "roundtrip": ["python3", "run_steps.py", "roundtrip"],
    "debug": ["python3", "run_steps.py", "debug"],
    "trace": ["python3", "run_steps.py", "trace"],
    "faq": ["python3", "run_steps.py", "faq"],
    "cli_train": ["python3", "bpe.py", "train", "corpus.txt", "--vocab-size", "512", "-o", "bpe-512.json"],
    "cli_encode": ["python3", "bpe.py", "encode", "bpe-512.json", DEMO],
    "demo_train": ["python3", "demo_train.py"],
    "demo_codec": ["python3", "demo_codec.py"],
}


def run(argv):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    p = subprocess.run([sys.executable] + argv[1:], cwd=HERE, env=env, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, encoding="utf-8")
    if p.returncode != 0:
        raise SystemExit(f"command failed ({p.returncode}): {shlex.join(argv)}\n{p.stdout}")
    return p.stdout.rstrip("\n")


def capture():
    RUNS.mkdir(exist_ok=True)
    runs = {}
    for name, argv in COMMANDS.items():
        runs[name] = {"argv": argv, "out": run(argv)}
    ids = runs["cli_encode"]["out"].split()
    argv = ["python3", "bpe.py", "decode", "bpe-512.json", *ids]
    runs["cli_decode"] = {"argv": argv, "out": run(argv)}
    for name, r in runs.items():
        (RUNS / f"{name}.txt").write_text("$ " + shlex.join(r["argv"]) + "\n" + r["out"] + "\n", encoding="utf-8")
    stats = json.loads(run(["python3", "run_steps.py", "stats"]))
    (RUNS / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    meta = {"python": sys.version.split()[0], "date": datetime.date.today().isoformat()}
    (RUNS / "meta.json").write_text(json.dumps(meta) + "\n", encoding="utf-8")
    return runs, stats, meta


def check_in_scratch_copy():
    """--check: rebuild in a scratch copy of this folder and compare it with the committed index.html.
    The build runs every command on the page, and those runs write runs/ and bpe-512.json, so the
    fresh build happens in a temporary copy and nothing here is written.

    Values that legitimately change from run to run are normalised on both sides before comparing:
    the unittest wall time ("Ran N tests in X.XXXs"), the build date, and the interpreter and
    platform strings (they are printed on the page as provenance of the captured output).
    Exit codes: 0 = same; 1 = stale (same interpreter, different page: a real defect);
    3 = different only where the interpreter or platform differs from the one that captured the
    committed page — an environment note, not a defect (re-run on that interpreter to verify)."""
    import shutil
    import tempfile
    root = HERE.parent.parent
    rel = (HERE / "index.html").relative_to(root)
    with tempfile.TemporaryDirectory(prefix="tutorial-check-") as tmp:
        copy = Path(tmp) / HERE.name
        shutil.copytree(HERE, copy, ignore=shutil.ignore_patterns("__pycache__"))
        p = subprocess.run([sys.executable, str(copy / "build.py")], cwd=copy, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, encoding="utf-8", env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        if p.returncode != 0:
            print(p.stdout.rstrip())
            print(f"FAILED: the fresh build of {rel} did not complete (exit {p.returncode})")
            return 1
        fresh = (copy / "index.html").read_text(encoding="utf-8")
        fresh_env = env_of(copy / "runs")
    path = HERE / "index.html"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    old_env = env_of(RUNS)

    def norm(text, env):
        text = re.sub(r"Ran (\d+) tests? in \d+\.\d+s", r"Ran \1 tests in <time>s", text)
        for key in ("impl", "version", "platform", "date"):     # longest first: "CPython 3.x" before "3.x"
            if env[key]:
                text = text.replace(env[key], f"<{key}>")
        return text
    a, b = norm(old, old_env).split("\n"), norm(fresh, fresh_env).split("\n")
    same_env = (old_env["impl"], old_env["platform"]) == (fresh_env["impl"], fresh_env["platform"])
    where = f"{old_env['impl']} on {old_env['platform']}"
    if not same_env:
        print(f"note: the committed page was captured with {where}; this check ran {fresh_env['impl']} on {fresh_env['platform']}")
    if a == b:
        print(f"ok: {rel} matches a fresh build (unittest time, build date, interpreter and platform normalised)")
        return 0
    line = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))) + 1
    if not same_env:
        print(f"ENV: {rel} differs from a fresh build at line {line}, and the interpreter or platform differs from "
              f"the one that captured it ({where}); the captured output may legitimately depend on it. "
              f"Re-run this check with {where} to tell a stale page from an environment difference.")
        return 3
    print(f"STALE: {rel} differs from a fresh build (first difference at line {line}); "
          f"run python3 {Path(__file__).resolve().relative_to(root)}")
    return 1


def env_of(runs):
    """Interpreter, platform and date that produced a runs/ folder (stats.json is written by
    run_steps.py, meta.json by capture())."""
    stats = json.loads((runs / "stats.json").read_text(encoding="utf-8"))
    meta = json.loads((runs / "meta.json").read_text(encoding="utf-8"))
    return {"impl": stats.get("python", ""), "version": meta.get("python", ""),
            "platform": stats.get("platform", ""), "date": meta.get("date", "")}


if __name__ == "__main__" and "--check" in sys.argv[1:]:
    sys.exit(check_in_scratch_copy())
RUN, S, META = capture()
esc = lambda s: html.escape(str(s), quote=True)


# ---------------------------------------------------------------- source slices
SRC_BPE = (HERE / "bpe.py").read_text(encoding="utf-8")
TREES = {p: ast.parse((HERE / p).read_text(encoding="utf-8")) for p in ["bpe.py", "test_bpe.py", "buggy_merge.py"]}


def spans(path):
    """{qualified name: (first line incl. decorators, last line)} for defs/classes in a file."""
    out = {}

    def walk(nodes, prefix=""):
        for n in nodes:
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                first = min([n.lineno] + [d.lineno for d in n.decorator_list])
                out[prefix + n.name] = (first, n.end_lineno)
                if isinstance(n, ast.ClassDef):
                    walk(n.body, prefix + n.name + ".")
    walk(TREES[path].body)
    return out


SPAN = spans("bpe.py")
TSPAN = spans("test_bpe.py")
BSPAN = spans("buggy_merge.py")
LINES = {p: (HERE / p).read_text(encoding="utf-8").rstrip("\n").split("\n")
         for p in ["bpe.py", "test_bpe.py", "buggy_merge.py", "demo_train.py", "demo_codec.py"]}


def line_of(path, needle):
    return next(i for i, l in enumerate(LINES[path], start=1) if needle in l)


def rng(a, b):
    return f"{a}–{b}" if a != b else str(a)


def step_slice(name, prev):
    """New code for a step (marked) plus the last line of the previous block as context.
    A block with no context lines is all new, so nothing is marked."""
    a, b = SPAN[name] if isinstance(name, str) else (SPAN[name[0]][0], SPAN[name[-1]][1])
    if isinstance(name, str) and name == "BPETokenizer.train":
        a = SPAN["BPETokenizer"][0]  # the class header and __init__ arrive with train()
    start = SPAN[prev][1] if prev else a
    return start, b, (f"{a}-{b}" if start < a else "")


MAIN_GUARD = line_of("bpe.py", 'if __name__ == "__main__":')
CODE = {
    "s1": ("bpe.py",) + step_slice("to_bytes", None),
    "s2": ("bpe.py",) + step_slice("pair_counts", "to_bytes"),
    "s3": ("bpe.py",) + step_slice("merge", "pair_counts"),
    "s4": ("bpe.py",) + step_slice("BPETokenizer.train", "merge"),
    "s5": ("bpe.py",) + step_slice(("BPETokenizer.encode", "BPETokenizer.decode"), "BPETokenizer.train"),
    "s6": ("test_bpe.py", 1, len(LINES["test_bpe.py"]),
           f'{line_of("test_bpe.py", "Hmm...")},{line_of("test_bpe.py", "self.tok.decode(self.tok.encode(text))")}'),
    "s7": ("bpe.py",) + step_slice(("BPETokenizer.save", "BPETokenizer.load"), "BPETokenizer.decode"),
    "cli": ("bpe.py", SPAN["main"][0], len(LINES["bpe.py"]), ""),
    "regress": ("test_bpe.py",) + TSPAN["RoundTripTest.test_merge_overlapping_run"] + ("",),
    "full": ("bpe.py", 1, len(LINES["bpe.py"]), ""),
    "demo_train": ("demo_train.py", 1, len(LINES["demo_train.py"]), ""),
    "demo_codec": ("demo_codec.py", 1, len(LINES["demo_codec.py"]), ""),
}


def code_figure(name, cls=""):
    # No id on code/terminal figures (the command menu would index their button labels);
    # the id sits on <pre> so the command index can still point at the code.
    path, a, b, marks = CODE[name]
    src = "\n".join(LINES[path][a - 1:b])
    attrs = f' data-lines data-start="{a}"' + (f' data-mark="{marks}"' if marks else "") + (" data-max" if name == "full" else "")
    where = f"第 {rng(a, b)} 行" if (a, b) != (1, len(LINES[path])) else f"共 {b} 行"
    return (f'<figure class="hs-code{cls}" data-name="{name}"{attrs} aria-label="{esc(path)}，{where}">'
            f'<figcaption class="hs-code__head"><span class="hs-code__file">{esc(path)}</span>'
            f'<span class="hs-code__lang">{where}</span><span class="hs-code__actions">'
            f'<button class="hs-copy" type="button" data-hs-copy><span class="hs-copy__label">复制</span></button>'
            f'</span></figcaption><pre id="code-{name}"><code class="language-python">{esc(src)}</code></pre></figure>')


# ---------------------------------------------------------------- terminals
TERM = {
    "version": ["version"], "t1": ["bytes"], "t2": ["pairs"], "t3": ["merge"], "t4": ["train"],
    "t5": ["codec"], "t6": ["unittest", "roundtrip"], "debug": ["debug"], "trace": ["trace"],
    "faq": ["faq"], "cli_train": ["cli_train"], "cli_codec": ["cli_encode", "cli_decode"],
    "demo_train": ["demo_train"], "demo_codec": ["demo_codec"],
}
OK_RE = re.compile(r"(\.\.\. ok$|^OK$|^ok\b|^\d+/\d+ 条往返一致$|: True$|：True$)")
ERR_RE = re.compile(r"(^\s*FAIL\b|^FAILED|^\w+Error: |^\w+Error\b|^Traceback)")


def out_line(line):
    s = line.strip()
    cls = "hs-err" if ERR_RE.search(s) else "hs-ok" if OK_RE.search(s) else "hs-out"
    return f'<span class="{cls}">{esc(line)}</span>'


def terminal(name, cls=""):
    parts, cmds = [], []
    for r in TERM[name]:
        cmd = shlex.join(RUN[r]["argv"])
        cmds.append(cmd)
        parts.append(f'<span class="hs-prompt">$ </span><span class="hs-cmd">{esc(cmd)}</span>')
        parts.extend(out_line(l) for l in RUN[r]["out"].split("\n"))
    label = "复制命令" if len(TERM[name]) == 1 else "复制全部命令"
    return (f'<figure class="hs-terminal{cls}" data-name="{name}" aria-label="终端：{esc("；".join(cmds))} 的输出">'
            f'<figcaption class="hs-terminal__head"><span class="hs-terminal__title">终端</span>'
            f'<button class="hs-copy" type="button" data-hs-copy><span class="hs-copy__label">{label}</span></button></figcaption>'
            f'<pre><code>{chr(10).join(parts)}</code></pre>'
            f'<p class="hs-terminal__meta">实际输出：{S["python"]}，{S["platform"]}，{META["date"]} 由 build.py 运行并原样收录。</p></figure>')


# ---------------------------------------------------------------- diff
def func_lines(lines, span):
    return lines[span[0] - 1:span[1]]


def diff_figure():
    old = func_lines(LINES["buggy_merge.py"], BSPAN["merge"])
    new = func_lines(LINES["bpe.py"], SPAN["merge"])
    body = list(difflib.unified_diff(old, new, lineterm="", n=len(old) + len(new)))[3:]
    a, b = BSPAN["merge"], SPAN["merge"]
    where = f"merge()，第 {rng(*a)} 行对第 {rng(*b)} 行"
    return (f'<figure class="hs-code tut-diff" data-name="diff" aria-label="buggy_merge.py 与 bpe.py 的差异，{where}">'
            f'<figcaption class="hs-code__head"><span class="hs-code__file">buggy_merge.py → bpe.py</span>'
            f'<span class="hs-code__lang">merge()</span><span class="hs-code__actions">'
            f'<button class="hs-copy" type="button" data-hs-copy><span class="hs-copy__label">复制</span></button>'
            f'</span></figcaption><pre id="code-diff"><code class="language-diff">{esc(chr(10).join(body))}</code></pre></figure>')


# ---------------------------------------------------------------- tokens
SPACE = '<span class="tok__ws" aria-hidden="true">{}</span><span class="hs-visually-hidden">{}</span>'


def token_html(text):
    out = []
    for ch in text:
        if ch == " ":
            out.append(SPACE.format("␣", "空格"))
        elif ch == "\n":
            out.append(SPACE.format("↵", "换行"))
        else:
            out.append(esc(ch))
    return "".join(out)


def chips(pieces):
    """Same markup as tokenChip() in the page script."""
    items = []
    for k, p in enumerate(pieces):
        if p["text"] is None:
            items.append(f'<li class="tok tok--bytes" data-id="{p["id"]}"><span class="tok__t">'
                         f'<span class="hs-visually-hidden">字节 </span>{p["hex"]}</span><span class="tok__id">{p["id"]}</span></li>')
        else:
            items.append(f'<li class="tok tok--{"ab"[k % 2]}" data-id="{p["id"]}"><span class="tok__t">'
                         f'{token_html(p["text"])}</span><span class="tok__id">{p["id"]}</span></li>')
    return "".join(items)


def repr_html(m):
    """Python's repr of the token text; partial UTF-8 shows what decode([id]) returns."""
    if m["text"] is None:
        shown = bytes.fromhex(m["hex"]).decode("utf-8", errors="replace")
        return f'<span class="tut-repr">{esc(repr(shown))}</span> <span class="tut-partial">不完整</span>'
    return f'<span class="tut-repr">{esc(repr(m["text"]))}</span>'


def merge_rows():
    rows = []
    for m in S["merges"]:
        a, b = m["pair"]
        rows.append(f'<tr><td class="hs-num">{m["rank"]}</td><td class="hs-num">{m["id"]}</td>'
                    f'<td class="hs-nowrap">{a} + {b}</td><td><span class="tut-hex">{m["hex"]}</span></td>'
                    f'<td>{repr_html(m)}</td><td class="hs-num">{m["count"]}</td><td class="hs-num">{m["nbytes"]}</td>'
                    f'<td class="hs-num">{m["len_after"]:,}</td></tr>')
    return "".join(rows)


# ---------------------------------------------------------------- curve
def curve_svg():
    total = S["corpus"]["bytes"]
    pts = [(0, 1.0)] + [(m["rank"], total / m["len_after"]) for m in S["merges"]]
    w, h = 640, 300
    m = {"l": 48, "r": 24, "t": 30, "b": 46}
    xs = lambda v: m["l"] + v / 256 * (w - m["l"] - m["r"])
    ys = lambda v: h - m["b"] - (v - 1.0) / 1.25 * (h - m["t"] - m["b"])
    p = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-labelledby="curve-title curve-desc">',
         '<title id="curve-title">压缩比随合并次数的变化</title>',
         f'<desc id="curve-desc">横轴是合并次数，从 0 到 {S["n_merges"]}；纵轴是训练文本的平均每个 token 字节数，'
         f'从 1.00 上升到 {pts[-1][1]:.2f}，前期上升快，后期变缓。</desc>']
    for v in (1.0, 1.25, 1.5, 1.75, 2.0, 2.25):
        p.append(f'<line class="ch-grid" x1="{m["l"]}" x2="{w - m["r"]}" y1="{ys(v):.1f}" y2="{ys(v):.1f}"/>')
        p.append(f'<text class="ch-tick" x="{m["l"] - 8}" y="{ys(v):.1f}" text-anchor="end" dominant-baseline="middle">{v:.2f}</text>')
    for v in (0, 64, 128, 192, 256):
        p.append(f'<line class="ch-axis" x1="{xs(v):.1f}" x2="{xs(v):.1f}" y1="{h - m["b"]}" y2="{h - m["b"] + 4}"/>')
        p.append(f'<text class="ch-tick" x="{xs(v):.1f}" y="{h - m["b"] + 19}" text-anchor="middle">{v}</text>')
    p.append(f'<line class="ch-axis" x1="{m["l"]}" x2="{w - m["r"]}" y1="{h - m["b"]}" y2="{h - m["b"]}"/>')
    p.append(f'<text class="ch-title" x="{w - m["r"]}" y="{h - 6}" text-anchor="end">合并次数</text>')
    p.append('<text class="ch-title" x="0" y="14">字节 / token</text>')
    d = "".join(("M" if i == 0 else "L") + f"{xs(x):.2f},{ys(y):.2f}" for i, (x, y) in enumerate(pts))
    p.append(f'<path class="ch-line ch-s1" d="{d}"/>')
    k = DATA["knee"]
    kx, ky = xs(k), ys(pts[k][1])
    p.append(f'<line class="ch-annot" x1="{kx:.1f}" x2="{kx:.1f}" y1="{ky:.1f}" y2="{h - m["b"]}"/>')
    p.append(f'<circle class="ch-marker" cx="{kx:.1f}" cy="{ky:.1f}" r="4.5"/>')
    p.append(f'<text class="ch-annot-text" x="{kx + 10:.1f}" y="{ky + 26:.1f}">前 {k} 次合并：{pts[k][1]:.2f}，'
             f'完成全部缩减的 {DATA["knee_share"]}</text>')
    ex, ey = xs(256), ys(pts[-1][1])
    p.append(f'<circle class="ch-marker" cx="{ex:.1f}" cy="{ey:.1f}" r="4.5"/>')
    p.append(f'<text class="ch-label" x="{ex:.1f}" y="{ey - 12:.1f}" text-anchor="end">{S["n_merges"]} 次：{pts[-1][1]:.2f}</text>')
    p.append("</svg>")
    return "".join(p)


# ---------------------------------------------------------------- numbers
def merge_by(**kw):
    return next(m for m in S["merges"] if all(m[k] == v for k, v in kw.items()))


def chain(token_id):
    """The merges that built a token, once each, in the order they were learned."""
    by_id = {m["id"]: m for m in S["merges"]}
    seen, stack = {}, [token_id]
    while stack:
        m = by_id.get(stack.pop())
        if m and m["id"] not in seen:
            seen[m["id"]] = m
            stack.extend(m["pair"])
    return sorted(seen.values(), key=lambda m: m["rank"])


def chain_rows(token_text):
    rows = []
    for m in chain(merge_by(text=token_text)["id"]):
        a, b = m["pair"]
        rows.append(f'<tr><td class="hs-num">{m["rank"]}</td><td class="hs-nowrap">{a} + {b} → {m["id"]}</td>'
                    f'<td><span class="tut-hex">{m["hex"]}</span></td><td>{repr_html(m)}</td></tr>')
    return "".join(rows)


# ---------------------------------------------------------------- API from the source (ast)
def _def(qual):
    nodes, node = TREES["bpe.py"].body, None
    for part in qual.split("."):
        node = next(n for n in nodes if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name == part)
        nodes = node.body
    return node


def _literal_html(node):
    """A default value exactly as written in bpe.py (ast.unparse would normalise the quotes)."""
    v = ast.literal_eval(node)
    cls = "t" if v is None or isinstance(v, bool) else "s" if isinstance(v, str) else "n"
    return f'<span class="tok-{cls}">{esc(ast.get_source_segment(SRC_BPE, node))}</span>'


def signature(qual):
    """`name(arg, arg=default)` for a function in bpe.py, without self / cls."""
    fn = _def(qual)
    args = [a.arg for a in fn.args.args]
    if args and args[0] in ("self", "cls"):
        args = args[1:]
    defaults = [None] * (len(args) - len(fn.args.defaults)) + list(fn.args.defaults)
    parts = [esc(a) if d is None else f"{esc(a)}={_literal_html(d)}" for a, d in zip(args, defaults)]
    return f'<span class="tok-f">{esc(fn.name)}</span>({", ".join(parts)})'


CLI_DOC = {  # (subcommand, dest) -> description; build fails if bpe.py gains an undocumented argument
    ("train", None): "从 UTF-8 文本学习合并，写出 JSON",
    ("train", "corpus"): "训练文本的路径，按 UTF-8 读入",
    ("train", "vocab_size"): "目标词表大小，包括 256 个单字节；小于 256 时报 ValueError",
    ("train", "out"): "写出合并表的 JSON 文件路径",
    ("encode", None): "打印一段文字的 token id",
    ("encode", "model"): "train 写出的 JSON 文件",
    ("encode", "text"): "要编码的文字；含空格时用引号括起来",
    ("decode", None): "把一串 id 还原成文字并打印",
    ("decode", "model"): "train 写出的 JSON 文件",
    ("decode", "ids"): "token id，用空格分隔",
}


def cli_spec():
    """Subcommands and their arguments, in source order, from main()'s argparse calls."""
    subs, var_of = [], {}
    for stmt in _def("main").body:
        call = stmt.value if isinstance(stmt, (ast.Assign, ast.Expr)) else None
        if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute):
            continue
        if call.func.attr == "add_parser":
            var_of[stmt.targets[0].id] = {"name": call.args[0].value, "args": []}
            subs.append(var_of[stmt.targets[0].id])
        elif call.func.attr == "add_argument" and call.func.value.id in var_of:
            flags = [a.value for a in call.args]
            kw = {k.arg: k.value for k in call.keywords}
            long = [f for f in flags if f.startswith("--")]
            dest = (long[0] if long else flags[-1]).lstrip("-").replace("-", "_")
            typ = kw["type"].id if "type" in kw else "str"
            if "nargs" in kw:
                typ = f"list[{typ}]"
            var_of[call.func.value.id]["args"].append({
                "flags": flags, "dest": dest, "type": typ,
                "default": ast.literal_eval(kw["default"]) if "default" in kw else None,
                "required": not flags[0].startswith("-") or ("required" in kw and ast.literal_eval(kw["required"]))})
    return subs


def usage(sub):
    """argparse-style usage line, e.g. `python3 bpe.py train CORPUS [--vocab-size VOCAB_SIZE] -o OUT`."""
    parts = ["python3 bpe.py", sub["name"]]
    for a in sub["args"]:
        meta = a["dest"].upper() + (" …" if a["type"].startswith("list") else "")
        if not a["flags"][0].startswith("-"):
            parts.append(meta)
        else:
            opt = f"{a['flags'][0]} {meta}"
            parts.append(opt if a["required"] else f"[{opt}]")
    return " ".join(parts)


def cli_rows():
    """One <tbody> per subcommand, headed by its usage line (a real row group)."""
    groups = []
    for sub in cli_spec():
        rows = [f'<tr class="tut-cli-group"><th scope="rowgroup" colspan="4"><code>{esc(usage(sub))}</code>'
                f'<span class="tut-cli-group__doc">{esc(CLI_DOC[(sub["name"], None)])}</span></th></tr>']
        for a in sub["args"]:
            names = "、".join(f"<code>{esc(f)}</code>" for f in a["flags"])
            req = '<span class="hs-required">必填</span>' if a["required"] else ""
            default = "—" if a["default"] is None else esc(a["default"])
            rows.append(f'<tr><th scope="row">{names}{req}</th><td><span class="hs-type">{esc(a["type"])}</span></td>'
                        f'<td><span class="hs-default">{default}</span></td><td>{esc(CLI_DOC[(sub["name"], a["dest"])])}</td></tr>')
        groups.append("<tbody>" + "".join(rows) + "</tbody>")
    return "".join(groups)


total = S["corpus"]["bytes"]


def drop(rank):
    """How many tokens merge number `rank` actually removed from the training text."""
    before = total if rank == 1 else S["merges"][rank - 2]["len_after"]
    return before - S["merges"][rank - 1]["len_after"]


knee = 64
len_knee = S["merges"][knee - 1]["len_after"]
longest = sorted(S["merges"], key=lambda m: (-m["nbytes"], m["rank"]))
spaced = [m for m in S["merges"] if m["text"] and " " in m["text"].strip()]
sample = S["samples"]
faq = RUN["faq"]["out"].split("\n")
DATA = {
    "py": S["python"], "plat": S["platform"], "date": META["date"],
    "corpus": S["corpus"], "pairs": S["pairs"],
    "n_merges": S["n_merges"], "vocab_len": S["vocab_len"], "vocab_size": S["vocab_size"],
    "final_len": S["final_len"], "ratio": total / S["final_len"], "saved": total - S["final_len"],
    "partial": S["partial_tokens"], "partial_share": S["partial_tokens"] / S["n_merges"],
    "emoji_merges": S["emoji_merges"],
    "knee": knee, "knee_ratio": total / len_knee,
    "knee_share": f"{(total - len_knee) / (total - S['final_len']) * 100:.0f}%",
    "m": {str(m["rank"]): m for m in S["merges"]},
    "longest": longest[0], "spaced": spaced, "spaced_n": len(spaced),
    "dots": {"dotdot": merge_by(pair=[46, 46]), "dotspace": merge_by(pair=[46, 32]),
             "space_t": merge_by(pair=[32, 116]), "dotdot_drop": drop(merge_by(pair=[46, 46])["rank"])},
    "tie": S["tie"], "four_byte": S["four_byte"],
    "pre": S["prefixes"],
    "s": {str(i): dict(x, ratio=(x["bytes"] / x["tokens"] if x["tokens"] else 0)) for i, x in enumerate(sample)},
    "lines": {k.replace(".", "_"): v["lines"] for k, v in S["files"].items()},
    "span": {k.replace("BPETokenizer.", ""): rng(*v) for k, v in SPAN.items()},
    "tspan": {k.replace("RoundTripTest.", ""): rng(*v) for k, v in TSPAN.items()},
    "core_end": SPAN["BPETokenizer"][1], "main_start": SPAN["main"][0], "main_guard": MAIN_GUARD,
    "imports": rng(line_of("bpe.py", "import argparse"), line_of("bpe.py", "import json")),
    "regress_line": line_of("test_bpe.py", "Hmm..."),
    "assert_line": line_of("test_bpe.py", "self.tok.decode(self.tok.encode(text))"),
    "once_line": line_of("bpe.py", "a pair seen once"),
    "n_nonempty": sum(1 for x in sample[:-1] if x["text"]),
    "n_tests": sum(1 for k in TSPAN if k.startswith("RoundTripTest.test_")),
    "u8": {"ascii": len("B".encode()), "han": len("分".encode()), "emoji": len("🙂".encode())},
    "faq": faq,
    "n_runs": len(RUN),
    "n_samples": len(sample) - 1,
    "held_out": S["held_out"], "debug": S["debug"], "emoji_pair": S["emoji_pair"],
    # merges looked up by their text, for tokens whose text is a plain word (usable as a {{t.WORD}} key)
    "t": {m["text"]: m for m in S["merges"] if m["text"] and re.fullmatch(r"\w+", m["text"])},
    "chain": {"一个": len(chain(merge_by(text="一个")["id"]))},
    "drop_first": drop(1), "drop_last": drop(S["n_merges"]),
    "unseen": {"min": min(sample[i]["bytes"] / sample[i]["tokens"] for i in range(1, len(sample) - 1)),
               "max": max(sample[i]["bytes"] / sample[i]["tokens"] for i in range(1, len(sample) - 1))},
    "checks": {"sizes": len(S["checks"]["runs"]), "texts": len(S["checks"]["texts"]),
               "prefix_ok": S["checks"]["prefix_ok"],
               "min": S["checks"]["runs"][0]["vocab_size"], "max": S["checks"]["runs"][-1]["vocab_size"]},
}


def get(path):
    cur = DATA
    for key in path.split("."):
        cur = cur[int(key)] if isinstance(cur, list) else cur[key]
    return cur


def fmt(v, spec):
    if spec == "int":
        return f"{int(v):,}"
    if spec == "pct":
        return f"{v * 100:.0f}%"
    if spec.startswith("f"):
        return f"{v:.{int(spec[1:])}f}"
    if spec == "repr":
        return esc(repr(v))
    if spec == "tok":
        return token_html(v)
    if spec == "chars":
        return "、".join(c for c, _ in v)
    if spec == "ids":
        return " ".join(str(i) for i in v)
    if spec == "pair":
        return "(" + ", ".join(str(i) for i in v) + ")"
    if spec == "json":
        return esc(json.dumps(v, ensure_ascii=False))
    return esc(v)


def script_json(value):
    """JSON for a <script type="application/json"> block (no "</" can end the element early)."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def extra_class(m):
    """Optional `|class names` suffix of a placeholder, e.g. <!--@code:full|hs-lane-wide-->."""
    return " " + m.group(2) if m.group(2) else ""


def check_claims():
    """Sentences on the page that state a script result as fact; fail the build if one turns false."""
    claims = {
        "smaller vocab sizes learn a prefix of the 512 merges": S["checks"]["prefix_ok"],
        "the test sentences do not occur in corpus.txt": S["held_out"],
        "every sample round-trips": all(x["ok"] for x in sample),
        "no learned token starts with an emoji lead byte": S["emoji_merges"] == 0,
        "every byte of the corpus's 4-byte characters is still its own token": S["four_byte"]["split"],
        "f0 9f is rarer than the last merge's pair": S["emoji_pair"] < S["merges"][-1]["count"],
        "a tie exists and max() kept the pair seen first": bool(S["tie"]) and S["tie"]["chosen"] == S["tie"]["pairs"][0],
        "the embedded model is exactly bpe-512.json (written by the step-7 CLI run)":
            json.loads((HERE / "bpe-512.json").read_text(encoding="utf-8"))["merges"] == S["model"],
        "面包店, 七点 and ourdough share one count ('各出现了 N 次')":
            len({DATA["t"][w]["count"] for w in ("面包店", "七点", "ourdough")}) == 1,
    }
    false = [k for k, ok in claims.items() if not ok]
    if false:
        raise SystemExit("page claims no longer hold: " + "; ".join(false))


def build():
    check_claims()
    src = (HERE / "index.src.html").read_text(encoding="utf-8")
    src = re.sub(r"<!--@code:([\w-]+)(?:\|([\w -]+))?-->", lambda m: code_figure(m.group(1), extra_class(m)), src)
    src = re.sub(r"<!--@chain:(.+?)-->", lambda m: chain_rows(m.group(1)), src)
    src = re.sub(r"<!--@sig:([\w.]+)-->", lambda m: signature(m.group(1)), src)
    src = re.sub(r"<!--@term:([\w-]+)(?:\|([\w -]+))?-->", lambda m: terminal(m.group(1), extra_class(m)), src)
    src = src.replace("<!--@diff:merge-->", diff_figure())
    src = re.sub(r"<!--@chips:(\d+)-->", lambda m: chips(sample[int(m.group(1))]["pieces"]), src)
    src = src.replace("<!--@svg:curve-->", curve_svg())
    src = src.replace("<!--@rows:merges-->", merge_rows())
    src = src.replace("<!--@rows:cli-->", cli_rows())
    src = src.replace("<!--@json:model-->", script_json(S["model"]))
    src = src.replace("<!--@json:checks-->", script_json({"texts": S["checks"]["texts"], "runs": S["checks"]["runs"]}))
    src = re.sub(r"\{\{([\w.]+)(?:\|(\w+))?\}\}", lambda m: fmt(get(m.group(1)), m.group(2) or "raw"), src)
    left = re.findall(r"\{\{[^}]*\}\}|<!--@[^>]*-->", src)
    if left:
        raise SystemExit(f"unresolved placeholders: {left[:5]}")
    banner = "<!-- GENERATED by examples/tutorial/build.py from index.src.html + real runs (runs/) — edit the source, then rebuild. -->\n"
    (HERE / "index.html").write_text(src.replace("<!doctype html>\n", "<!doctype html>\n" + banner, 1), encoding="utf-8")
    print(f"wrote index.html ({len(src) / 1024:.1f} KB) with {len(RUN)} captured runs on Python {META['python']}")


if __name__ == "__main__":
    build()
