#!/usr/bin/env python3
"""Fetch arXiv paper source / PDF and initialize structured intake manifests for html-paper.

    python3 scripts/fetch_source.py 2103.00020v1 --output tmp/clip --pdf --plan-figures
    python3 scripts/fetch_source.py https://arxiv.org/abs/1706.03762v7 --output tmp/attention
    python3 scripts/fetch_source.py --init-manifest --output tmp/my-paper --src path/to/tex --pdf path/to/paper.pdf --figures-dir path/to/shared-figures

Standard library only (Python 3.8+). Safely classifies arXiv e-print payloads (tar.gz, tar,
gzipped single TeX, plain TeX, or PDF-only), extracts tar archives while rejecting path traversal
and symlinks, flattens a single wrapper directory, auto-extracts paper title and verbatim abstract
from main TeX when available, computes SHA-256 digests, and writes:
  - <output>/source.json       multi-source intake manifest (paper, verbatim abstract, code, review, commentary, media, gaps)
  - <output>/figure-plan.json  optional full-paper figure extraction checklist (--plan-figures)

Keep downloaded scratch archives under your project's tmp/<task>/ directory, never inside the skill.
"""
import argparse
import gzip
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True

USER_AGENT = "html-paper-fetch-source/1.1 (+https://arxiv.org/help/api/tou)"
FIGURE_EXTS = {".png", ".jpg", ".jpeg", ".pdf", ".eps", ".svg", ".webp"}
RASTER_OR_SVG_EXTS = {".png", ".jpg", ".jpeg", ".svg", ".webp"}
SCHEMA_MANIFEST = "html-paper/source-manifest/1"
SCHEMA_FIGURE_PLAN = "html-paper/figure-plan/1"
ARXIV_NEW_RE = re.compile(r"^(?:arXiv:)?(\d{4}\.\d{4,5})(v\d+)?$", re.IGNORECASE)
ARXIV_OLD_RE = re.compile(r"^(?:arXiv:)?([a-z\-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?$", re.IGNORECASE)
ARXIV_URL_RE = re.compile(
    r"https?://(?:www\.)?arxiv\.org/(?:abs|pdf|e-print|src|html)/([^?#]+)",
    re.IGNORECASE,
)


def parse_arxiv_id(raw):
    """Parse an arXiv URL or identifier into (full_id, base_id, version_or_none)."""
    s = raw.strip()
    m = ARXIV_URL_RE.match(s)
    if m:
        s = m.group(1).strip("/")
        if s.lower().endswith(".pdf"):
            s = s[:-4]
    for pat in (ARXIV_NEW_RE, ARXIV_OLD_RE):
        mm = pat.match(s)
        if mm:
            base = mm.group(1)
            ver = mm.group(2).lower() if mm.group(2) else None
            return f"{base}{ver or ''}", base, ver
    raise ValueError(f"Unrecognized arXiv ID or URL: {raw!r}")


def sha256_file(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def is_tar_bytes(data):
    if len(data) < 512:
        return False
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:*") as tf:
            return len(tf.getmembers()) > 0
    except tarfile.TarError:
        return False


def classify_payload(data):
    """Return one of: 'pdf', 'tar.gz', 'tex.gz', 'tar', 'tex', 'unknown'."""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data[:2] == b"\x1f\x8b":
        try:
            inner = gzip.decompress(data)
        except OSError:
            return "unknown"
        if inner.startswith(b"%PDF-"):
            return "pdf"
        if is_tar_bytes(inner):
            return "tar.gz"
        return "tex.gz"
    if is_tar_bytes(data):
        return "tar"
    head = data[:4096].decode("utf-8", errors="ignore")
    if any(tok in head for tok in ("\\documentclass", "\\documentstyle", "\\section", "\\begin{document}")):
        return "tex"
    return "unknown"


def safe_extract_tar(tar_bytes, dest_dir):
    """Safely extract tar bytes to dest_dir, rejecting traversal, absolute paths, links, and special files."""
    dest = Path(dest_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:*") as tf:
        members = tf.getmembers()
        for m in members:
            name = m.name
            if not name or name.startswith("/") or name.startswith("\\"):
                raise ValueError(f"Unsafe tar member path (absolute): {name!r}")
            norm = Path(os.path.normpath(name))
            if ".." in norm.parts:
                raise ValueError(f"Unsafe tar member path (traversal): {name!r}")
            if m.issym() or m.islnk() or m.isdev():
                raise ValueError(f"Refusing unsafe tar link/device member: {name!r}")
            target = (dest / norm).resolve()
            try:
                target.relative_to(dest)
            except ValueError as exc:
                raise ValueError(f"Tar member escapes destination: {name!r}") from exc
        for m in members:
            norm = Path(os.path.normpath(m.name))
            if norm == Path("."):
                continue
            target = dest / norm
            if m.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif m.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(m)
                if src is not None:
                    with src, target.open("wb") as out:
                        shutil.copyfileobj(src, out)


def flatten_single_dir(dest_dir):
    """If dest_dir contains only one subdirectory (ignoring macOS metadata), move its contents up."""
    dest = Path(dest_dir)
    entries = [p for p in dest.iterdir() if p.name not in ("__MACOSX", ".DS_Store")]
    if len(entries) == 1 and entries[0].is_dir():
        only = entries[0]
        for child in list(only.iterdir()):
            target = dest / child.name
            if target.exists():
                return
            shutil.move(str(child), str(target))
        only.rmdir()


def download_bytes(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"HTTP {exc.code} downloading {url}: {exc.reason}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error downloading {url}: {exc.reason}") from exc


def discover_sources(src_dir):
    """Scan a source tree for TeX files, main TeX entrypoints, BibTeX files, and figure assets."""
    root = Path(src_dir)
    if not root.is_dir():
        return [], [], [], []
    tex_files, main_tex, bib_files, fig_assets = [], [], [], []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        ext = p.suffix.lower()
        if ext == ".tex":
            tex_files.append(rel)
            try:
                head = p.read_text(encoding="utf-8", errors="ignore")[:8192]
            except OSError:
                head = ""
            if "\\documentclass" in head or "\\documentstyle" in head:
                main_tex.append(rel)
        elif ext in (".bib", ".bbl"):
            bib_files.append(rel)
        elif ext in FIGURE_EXTS:
            fig_assets.append(rel)
    return main_tex, tex_files, bib_files, fig_assets


def strip_tex_comments(text):
    lines = []
    for line in text.splitlines():
        out = []
        escaped = False
        for ch in line:
            if ch == "\\" and not escaped:
                escaped = True
                out.append(ch)
                continue
            if ch == "%" and not escaped:
                break
            escaped = False
            out.append(ch)
        lines.append("".join(out))
    return "\n".join(lines)


def extract_braced(text, start_idx):
    """Extract balanced {...} starting at start_idx (pointing to '{')."""
    if start_idx >= len(text) or text[start_idx] != "{":
        return "", start_idx
    depth = 0
    buf = []
    i = start_idx
    while i < len(text):
        ch = text[i]
        if ch == "\\" and i + 1 < len(text):
            buf.append(text[i : i + 2])
            i += 2
            continue
        if ch == "{":
            depth += 1
            if depth > 1:
                buf.append(ch)
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return "".join(buf).strip(), i + 1
            buf.append(ch)
        else:
            buf.append(ch)
        i += 1
    return "".join(buf).strip(), i


def clean_tex_prose(text):
    """Lightly clean inline TeX formatting for human-readable snippets while preserving verbatim wording."""
    s = text
    # Strip footnote/thanks notes inside titles or captions
    for macro in ("\\thanks{", "\\footnote{"):
        while macro in s:
            pos = s.find(macro)
            _, end = extract_braced(s, pos + len(macro) - 1)
            s = s[:pos] + " " + s[end:]
    for _ in range(3):
        s = re.sub(r"\\(?:textbf|textit|emph|texttt|text|mathrm|url)\{([^{}]*)\}", r"\1", s)
    s = re.sub(r"\\cite[a-z]*\*?(?:\[[^\]]*\])*\{[^}]*\}", "", s)
    s = re.sub(r"\\ref\{([^}]*)\}", r"[\1]", s)
    s = re.sub(r"\\\\(?:\[[^\]]*\])?", " ", s)
    s = s.replace("\\%", "%").replace("\\&", "&").replace("\\_", "_").replace("~", " ")
    s = s.replace("``", '"').replace("''", '"')
    return re.sub(r"\s+", " ", s).strip()


def extract_tex_metadata(src_dir, main_tex, tex_files=()):
    """Extract paper title, verbatim abstract, section outline, table count, and discovered URLs from TeX."""
    if not src_dir:
        return None, None, [], 0, []
    root = Path(src_dir)
    title = abstract = None
    title_re = re.compile(r"\\(?:icmltitle|title)(?:\[[^\]]*\])?\{")
    abs_re = re.compile(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", re.DOTALL)
    abs_cmd_re = re.compile(r"\\abstract\{")
    sec_re = re.compile(r"\\(section|subsection)\*?(?:\[[^\]]*\])?\{")
    tab_re = re.compile(r"\\begin\{table\*?\}")
    url_re = re.compile(r"https?://[^\s\}\)\]>\"'\\]+")

    def expand_inputs(text, seen=()):
        """Safely expand simple \\input{...} / \\include{...} inside root (used for multi-file abstracts)."""
        inc_re = re.compile(r"\\(?:input|include)\{([^}]+)\}")

        def repl(m):
            ref = m.group(1).strip()
            if not ref or ref.startswith("/") or ref.startswith("\\") or ".." in Path(ref).parts:
                return m.group(0)
            cands = [root / ref] if Path(ref).suffix else [root / f"{ref}.tex", root / ref]
            for cand in cands:
                try:
                    resolved = cand.resolve()
                    resolved.relative_to(root.resolve())
                except ValueError:
                    continue
                if resolved.is_file() and resolved not in seen:
                    sub = strip_tex_comments(resolved.read_text(encoding="utf-8", errors="ignore"))
                    return expand_inputs(sub, seen + (resolved,))
            return m.group(0)

        return inc_re.sub(repl, text)

    def find_abstract(clean):
        am = abs_re.search(clean)
        if am:
            cand = clean_tex_prose(expand_inputs(am.group(1)))
            if cand:
                return cand
        acm = abs_cmd_re.search(clean)
        if acm:
            raw_abs, _ = extract_braced(clean, acm.end() - 1)
            cand = clean_tex_prose(expand_inputs(raw_abs))
            if cand:
                return cand
        return None

    for rel in main_tex:
        p = root / rel
        if not p.is_file():
            continue
        clean = strip_tex_comments(p.read_text(encoding="utf-8", errors="ignore"))
        if title is None:
            tm = title_re.search(clean)
            if tm:
                raw_title, _ = extract_braced(clean, tm.end() - 1)
                cand = clean_tex_prose(raw_title)
                if cand:
                    title = cand
        if abstract is None:
            abstract = find_abstract(clean)

    scan_order = list(main_tex) + [f for f in tex_files if f not in main_tex]
    if abstract is None:
        # Multi-file TeX bundles often place the abstract in an \input'd file (e.g. sections/abstract.tex)
        abs_cands = sorted(
            [f for f in tex_files if f not in main_tex],
            key=lambda f: (0 if "abstract" in Path(f).stem.lower() else 1, f),
        )
        for rel in abs_cands:
            p = root / rel
            if not p.is_file():
                continue
            clean = strip_tex_comments(p.read_text(encoding="utf-8", errors="ignore"))
            abstract = find_abstract(clean)
            if abstract is not None:
                break
    sections = []
    table_count = 0
    seen_urls = []
    seen_set = set()
    for rel in scan_order:
        p = root / rel
        if not p.is_file():
            continue
        clean = strip_tex_comments(p.read_text(encoding="utf-8", errors="ignore"))
        table_count += len(tab_re.findall(clean))
        for sm in sec_re.finditer(clean):
            raw_sec, _ = extract_braced(clean, sm.end() - 1)
            sec_title = clean_tex_prose(raw_sec)
            if sec_title:
                sections.append({"level": 1 if sm.group(1) == "section" else 2, "title": sec_title, "tex_file": rel})
        for um in url_re.finditer(clean):
            u = um.group(0).rstrip(".,;:")
            if u not in seen_set:
                seen_set.add(u)
                seen_urls.append(u)
    return title, abstract, sections[:80], table_count, seen_urls[:40]


def build_figure_plan(src_dir, tex_files, fig_assets, pdf_sha256, src_label="src"):
    """Parse figure environments from TeX files and build a figure-plan.json payload."""
    root = Path(src_dir) if src_dir else None
    src_prefix = (src_label or "src").rstrip("/")
    asset_lookup = {}
    for a in fig_assets:
        p = Path(a)
        asset_lookup.setdefault(a, a)
        asset_lookup.setdefault(p.with_suffix("").as_posix(), a)
        asset_lookup.setdefault(p.name, a)
        asset_lookup.setdefault(p.stem, a)

    figures = []
    fig_env_re = re.compile(r"\\begin\{figure\*?\}(.*?)\\end\{figure\*?\}", re.DOTALL)
    inc_re = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}")
    label_re = re.compile(r"\\label\{([^}]+)\}")
    cap_re = re.compile(r"\\caption(?:\[[^\]]*\])?\{")

    idx = 0
    if root and root.is_dir():
        for rel in tex_files:
            raw = (root / rel).read_text(encoding="utf-8", errors="ignore")
            clean = strip_tex_comments(raw)
            for m in fig_env_re.finditer(clean):
                idx += 1
                body = m.group(1)
                graphics = [g.strip() for g in inc_re.findall(body)]
                resolved = [asset_lookup.get(g) or asset_lookup.get(Path(g).name) or g for g in graphics]
                labels = label_re.findall(body)
                cm = cap_re.search(body)
                caption = ""
                if cm:
                    raw_cap, _ = extract_braced(body, cm.end() - 1)
                    caption = clean_tex_prose(raw_cap)
                exts = {Path(r).suffix.lower() for r in resolved if Path(r).suffix}
                render_hint = None
                if resolved and exts and exts <= {".png", ".jpg", ".jpeg", ".svg", ".webp"}:
                    mode = "source_file"
                elif resolved and exts & {".pdf", ".eps"}:
                    mode = "render_source_vector_or_pdf_crop"
                    if len(resolved) == 1 and resolved[0].lower().endswith(".pdf"):
                        render_hint = f"pdftoppm -png -r 200 -singlefile {src_prefix}/{resolved[0]} figures/fig-{idx}"
                else:
                    mode = "pdf_crop"
                figures.append({
                    "index": idx,
                    "id": f"fig-{idx}",
                    "tex_file": rel,
                    "tex_label": labels[0] if labels else None,
                    "graphics": resolved,
                    "caption_snippet": caption[:240],
                    "recommended_mode": mode,
                    "render_hint": render_hint,
                    "background_normalization": "white",
                    "crop_margin_only": True,
                    "pdf_page": None,
                    "output_file": f"figures/fig-{idx}.png",
                    "license_checked": False,
                    "visual_review_done": False,
                    "notes": "",
                })

    return {
        "schema": SCHEMA_FIGURE_PLAN,
        "reviewed_pdf_sha256": pdf_sha256,
        "expected_figures": len(figures),
        "discovered_figure_assets": fig_assets,
        "figures": figures,
    }


def discover_shared_figures(fig_dir):
    """List pre-prepared raster/SVG figure files inside a shared figures directory (read-only)."""
    root = Path(fig_dir)
    if not root.is_dir():
        return []
    return [
        p.relative_to(root).as_posix()
        for p in sorted(root.rglob("*"))
        if p.is_file() and p.suffix.lower() in RASTER_OR_SVG_EXTS
    ]


def check_foreign_schema(path, expected_schema, force=False):
    """Refuse to overwrite an existing JSON file owned by a different schema unless --force is passed."""
    p = Path(path)
    if force or not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return f"refusing to overwrite non-html-paper file {p} (write fetch_source output to tmp/<task>/ or pass --force)"
    got = data.get("schema") if isinstance(data, dict) else None
    if got != expected_schema:
        return (
            f"refusing to overwrite existing {p.name} with schema {got!r} (expected {expected_schema!r}); "
            "keep upstream manifests intact by writing fetch_source.py --output to tmp/<task>/ (or pass --force)"
        )
    return None


def make_manifest(
    *,
    arxiv_id=None,
    version=None,
    title=None,
    abstract=None,
    venue=None,
    doi=None,
    url=None,
    source_kind="local",
    archive_rel=None,
    archive_sha=None,
    pdf_rel=None,
    pdf_sha=None,
    src_rel=None,
    main_tex=(),
    tex_files=(),
    bib_files=(),
    fig_assets=(),
    shared_figures_dir=None,
    shared_figures=(),
    sections=(),
    table_count=0,
    discovered_urls=(),
    figure_plan_rel=None,
):
    urls = {}
    if arxiv_id:
        urls["arxiv_abs"] = f"https://arxiv.org/abs/{arxiv_id}"
        urls["arxiv_pdf"] = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        urls["arxiv_eprint"] = f"https://arxiv.org/e-print/{arxiv_id}"
    if url:
        urls["primary"] = url
    return {
        "schema": SCHEMA_MANIFEST,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "paper": {
            "title": title,
            "abstract_verbatim": abstract,
            "arxiv_id": arxiv_id,
            "version": version,
            "venue": venue,
            "doi": doi,
            "urls": urls,
            "source_kind": source_kind,
            "archive_path": archive_rel,
            "archive_sha256": archive_sha,
            "pdf_path": pdf_rel,
            "pdf_sha256": pdf_sha,
            "src_dir": src_rel,
            "main_tex": list(main_tex),
            "tex_files": list(tex_files),
            "bib_files": list(bib_files),
            "sections": list(sections),
            "table_count": table_count,
            "figure_assets": list(fig_assets),
            "shared_figures_dir": shared_figures_dir,
            "shared_figures": list(shared_figures),
            "figure_plan": figure_plan_rel,
        },
        "official_artifacts": {
            "project_page": None,
            "code_repos": [],
            "models_or_datasets": [],
            "discovered_urls": list(discovered_urls),
            "code_vs_paper_notes": [],
        },
        "peer_review": {
            "proceedings_url": None,
            "openreview_url": None,
            "rebuttal_or_errata_notes": [],
        },
        "author_commentary": {
            "blogs_or_posts": [],
            "slides_or_talks": [],
        },
        "community_and_media": {
            "context_only_never_primary_proof": True,
            "reproductions": [],
            "followups": [],
            "technical_media": [],
        },
        "license_and_gaps": {
            "figure_reuse_license": "待核对（检查论文首页版权声明、arXiv 许可或出版方条款）",
            "read_scope": "待填写（记录精读章节、略读范围与未核对附录）",
            "known_gaps": [],
        },
    }


def extract_eprint_to_dir(raw_bytes, src_dir, pdf_fallback_path):
    """Unpack e-print payload into src_dir (or pdf_fallback_path if PDF-only). Returns source_kind."""
    kind = classify_payload(raw_bytes)
    src_path = Path(src_dir)
    if kind == "pdf":
        data = gzip.decompress(raw_bytes) if raw_bytes[:2] == b"\x1f\x8b" else raw_bytes
        pdf_fallback_path.parent.mkdir(parents=True, exist_ok=True)
        pdf_fallback_path.write_bytes(data)
        return "pdf_only"
    if src_path.exists():
        shutil.rmtree(src_path)
    src_path.mkdir(parents=True, exist_ok=True)
    if kind == "tar.gz":
        safe_extract_tar(gzip.decompress(raw_bytes), src_path)
        flatten_single_dir(src_path)
        return "tex_bundle"
    if kind == "tar":
        safe_extract_tar(raw_bytes, src_path)
        flatten_single_dir(src_path)
        return "tex_bundle"
    if kind == "tex.gz":
        (src_path / "main.tex").write_bytes(gzip.decompress(raw_bytes))
        return "single_tex"
    if kind == "tex":
        (src_path / "main.tex").write_bytes(raw_bytes)
        return "single_tex"
    raise ValueError("Unsupported or unrecognizable arXiv e-print payload format")


def rel_or_str(path, base):
    if path is None:
        return None
    p, b = Path(path).resolve(), Path(base).resolve()
    try:
        return p.relative_to(b).as_posix()
    except ValueError:
        return p.as_posix()


def main(argv):
    ap = argparse.ArgumentParser(
        description="Fetch arXiv source/PDF and initialize source.json + optional figure-plan.json for html-paper.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python3 scripts/fetch_source.py 2103.00020v1 --output tmp/clip --pdf --plan-figures\n"
            "  python3 scripts/fetch_source.py --init-manifest --output tmp/paper --src ./tex --pdf ./paper.pdf --plan-figures\n"
        ),
    )
    ap.add_argument("source", nargs="?", help="arXiv ID (e.g. 2103.00020v1) or arXiv URL (omit with --init-manifest)")
    ap.add_argument("-o", "--output", required=True, help="Output directory (recommended: tmp/<task> under your project)")
    ap.add_argument("--pdf", nargs="?", const="__DOWNLOAD__", default=None,
                    help="With arXiv source: also download paper.pdf. With --init-manifest: path to existing local PDF.")
    ap.add_argument("--src", help="With --init-manifest: path to existing local TeX source directory.")
    ap.add_argument("--figures-dir", help="Path to an existing shared figure directory (read-only reuse).")
    ap.add_argument("--init-manifest", action="store_true",
                    help="Offline mode: build source.json (and optional figure-plan.json) from local files without network access.")
    ap.add_argument("--plan-figures", action="store_true",
                    help="Generate figure-plan.json by scanning TeX figure environments and discovered figure assets.")
    ap.add_argument("--force", action="store_true", help="Re-download, re-extract, or overwrite existing non-html-paper manifests.")
    ap.add_argument("--title", help="Optional paper title override (otherwise auto-extracted from main TeX).")
    ap.add_argument("--venue", help="Optional venue/year to record in source.json.")
    ap.add_argument("--doi", help="Optional DOI to record in source.json.")
    ap.add_argument("--url", help="Optional primary paper URL (non-arXiv).")
    args = ap.parse_args(argv)

    out_dir = Path(args.output).resolve()
    manifest_target = out_dir / "source.json"
    plan_target = out_dir / "figure-plan.json"
    for target, schema in (
        (manifest_target, SCHEMA_MANIFEST),
        *(([(plan_target, SCHEMA_FIGURE_PLAN)] if args.plan_figures else [])),
    ):
        guard = check_foreign_schema(target, schema, force=args.force)
        if guard:
            print(f"fetch_source.py: {guard}", file=sys.stderr)
            return 2

    out_dir.mkdir(parents=True, exist_ok=True)

    arxiv_id = version = None
    archive_path = pdf_path = src_dir = shared_fig_dir = None
    archive_sha = pdf_sha = None
    source_kind = "local"

    if args.figures_dir:
        shared_fig_dir = Path(args.figures_dir).resolve()
        if not shared_fig_dir.is_dir():
            print(f"fetch_source.py: --figures-dir is not a directory: {args.figures_dir}", file=sys.stderr)
            return 2

    if args.init_manifest:
        if args.source:
            try:
                arxiv_id, _, version = parse_arxiv_id(args.source)
            except ValueError:
                arxiv_id = args.source
        if args.src:
            src_dir = Path(args.src).resolve()
            if not src_dir.is_dir():
                print(f"fetch_source.py: --src is not a directory: {args.src}", file=sys.stderr)
                return 2
        if args.pdf and args.pdf != "__DOWNLOAD__":
            pdf_path = Path(args.pdf).resolve()
            if not pdf_path.is_file():
                print(f"fetch_source.py: --pdf is not a file: {args.pdf}", file=sys.stderr)
                return 2
            pdf_sha = sha256_file(pdf_path)
    else:
        if not args.source:
            ap.error("provide an arXiv ID/URL, or pass --init-manifest for local offline mode")
        try:
            arxiv_id, _, version = parse_arxiv_id(args.source)
        except ValueError as exc:
            print(f"fetch_source.py: {exc}", file=sys.stderr)
            return 2

        raw_dir = out_dir / "raw"
        raw_dir.mkdir(parents=True, exist_ok=True)
        safe_name = arxiv_id.replace("/", "_")
        archive_path = raw_dir / f"{safe_name}.eprint"
        src_dir = out_dir / "src"
        pdf_target = out_dir / "paper.pdf"

        if args.force or not archive_path.is_file():
            eprint_url = f"https://arxiv.org/e-print/{arxiv_id}"
            try:
                raw_bytes = download_bytes(eprint_url)
            except RuntimeError as exc:
                print(f"fetch_source.py: {exc}", file=sys.stderr)
                return 1
            archive_path.write_bytes(raw_bytes)
        else:
            raw_bytes = archive_path.read_bytes()

        archive_sha = sha256_file(archive_path)
        if args.force or not src_dir.is_dir() or not any(src_dir.iterdir()):
            try:
                source_kind = extract_eprint_to_dir(raw_bytes, src_dir, pdf_target)
            except ValueError as exc:
                print(f"fetch_source.py: {exc}", file=sys.stderr)
                return 1
            if source_kind == "pdf_only":
                pdf_path = pdf_target
                src_dir = None
        else:
            source_kind = "tex_bundle"

        if args.pdf == "__DOWNLOAD__":
            if args.force or not pdf_target.is_file():
                pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
                try:
                    pdf_target.write_bytes(download_bytes(pdf_url))
                except RuntimeError as exc:
                    print(f"fetch_source.py: {exc}", file=sys.stderr)
                    return 1
            pdf_path = pdf_target
        elif pdf_target.is_file():
            pdf_path = pdf_target

        if pdf_path and pdf_path.is_file():
            pdf_sha = sha256_file(pdf_path)

    main_tex, tex_files, bib_files, fig_assets = discover_sources(src_dir) if src_dir else ([], [], [], [])
    shared_figures = discover_shared_figures(shared_fig_dir) if shared_fig_dir else []
    if args.init_manifest or source_kind == "local":
        if tex_files:
            source_kind = "single_tex" if len(tex_files) == 1 else "tex_bundle"
        elif pdf_path:
            source_kind = "pdf_only"

    auto_title, auto_abstract, sections, table_count, discovered_urls = extract_tex_metadata(src_dir, main_tex, tex_files)
    final_title = args.title or auto_title

    src_rel = rel_or_str(src_dir, out_dir)
    figure_plan_path = None
    if args.plan_figures:
        figure_plan_path = out_dir / "figure-plan.json"
        plan = build_figure_plan(src_dir, tex_files, fig_assets, pdf_sha, src_label=src_rel or "src")
        figure_plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    manifest = make_manifest(
        arxiv_id=arxiv_id,
        version=version,
        title=final_title,
        abstract=auto_abstract,
        venue=args.venue,
        doi=args.doi,
        url=args.url,
        source_kind=source_kind,
        archive_rel=rel_or_str(archive_path, out_dir),
        archive_sha=archive_sha,
        pdf_rel=rel_or_str(pdf_path, out_dir),
        pdf_sha=pdf_sha,
        src_rel=rel_or_str(src_dir, out_dir),
        main_tex=main_tex,
        tex_files=tex_files,
        bib_files=bib_files,
        fig_assets=fig_assets,
        shared_figures_dir=rel_or_str(shared_fig_dir, out_dir),
        shared_figures=shared_figures,
        sections=sections,
        table_count=table_count,
        discovered_urls=discovered_urls,
        figure_plan_rel=rel_or_str(figure_plan_path, out_dir),
    )
    manifest_path = out_dir / "source.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"SOURCE_KIND: {source_kind}")
    if final_title:
        print(f"TITLE: {final_title}")
    if main_tex:
        print(f"MAIN_TEX: {', '.join(main_tex)}")
    print(f"TEX_COUNT: {len(tex_files)}")
    if sections:
        print(f"SECTIONS: {len(sections)} (TABLES: {table_count})")
    if discovered_urls:
        print(f"DISCOVERED_URLS: {len(discovered_urls)}")
    print(f"FIGURE_ASSETS: {len(fig_assets)}")
    if shared_fig_dir:
        print(f"SHARED_FIGURES: {len(shared_figures)} ({shared_fig_dir})")
    if pdf_path:
        print(f"PDF: {pdf_path}")
    if figure_plan_path:
        print(f"FIGURE_PLAN: {figure_plan_path}")
    print(f"MANIFEST: {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
