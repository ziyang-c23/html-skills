#!/usr/bin/env node
// Build an authored html-style page into ONE self-contained offline HTML file.
//
//   node scripts/build.mjs SRC.html OUT.html            # build (fonts embedded)
//   node scripts/build.mjs SRC.html OUT.html --no-fonts # system fonts, much smaller
//   node scripts/build.mjs SRC.html OUT.html --subset-fonts  # embed only the glyphs the page can show
//                                                       (export.py --subset-fonts; needs fontTools + brotli —
//                                                        set PYTHON to an interpreter that has them)
//   node scripts/build.mjs SRC.html OUT.html --check    # exit 1 if OUT differs from a fresh build; OUT is not written
//                                                       (a hidden intermediate next to SRC exists only while it runs)
//   node scripts/build.mjs SRC.html OUT.html --json     # print the report as JSON
//
// For pages that live OUTSIDE this skill (a paper note, a course chapter, a report in some
// project). html-style's own examples link the assets relatively and need no build.
//
// What the source may use, and what the build does with it:
//   html-style:PATH         in href / src / poster / data — resolved against this skill's root, so a
//                           source works wherever it lives. Missing targets are errors.
//   <script data-hs-boot></script>
//                           replaced by the canonical boot script of assets/templates/page.html
//                           (theme and motion restored before first paint).
//   data-tex="TeX"          any element: its content becomes MathML Core rendered by KaTeX, with the
//                           TeX kept in <annotation>; data-display="true" makes it a block formula.
//                           \mathbf, \mathbb, \mathcal, \mathfrak, \boldsymbol … become Unicode math
//                           letters (MathML Core ignores mathvariant other than "normal").
//                           A TeX error stops the build and shows the expression.
//   <ol data-toc>           an empty list filled with the h2 of <main> (data-toc="3": with their h3).
//                           h2 without an id get sec-N (warning); h3 without an id get <h2 id>-N.
//                           Skipped: [data-toc-skip], and headings inside .hs-block, .hs-adr,
//                           .hs-plate, .hs-predict, figure, details, dialog, nav, aside.
// Exit codes: 0 built (or fresh with --check); 1 refused or stale; 2 usage; 3 Node dependencies not installed.
// Refused (exit 1, nothing written): not exactly one h1; duplicate id; #fragment without target;
// a leftover data-template attribute (unfilled template); a missing html-style: target; TeX errors;
// anything scripts/export.py refuses (missing local file, remote resource).
// Then scripts/export.py inlines CSS, JS, fonts and images. The output is deterministic.

import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
// parse5 and KaTeX come from html-style's own package.json (`npm ci` in the html-style folder). A plugin or skills
// install copies the files but not node_modules, so a missing dependency gets a one-line fix, not a stack trace.
let parse, parseFragment, serialize, katex;
try {
  ({ parse, parseFragment, serialize } = await import("parse5"));
  ({ default: katex } = await import("katex"));
} catch (e) {
  if (e && e.code === "ERR_MODULE_NOT_FOUND" && !process.argv.includes("--help") && !process.argv.includes("-h")) {
    const hs = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
    console.error(`build.mjs needs html-style's Node dependencies (parse5, KaTeX), which are not installed yet. Run once:\n  npm ci --prefix "${hs}" --omit=dev --no-audit --no-fund\n(--omit=dev skips Playwright, which only the browser tests need.)`);
    process.exit(3);
  }
  if (!(e && e.code === "ERR_MODULE_NOT_FOUND")) throw e;
}

// Real paths: export.py resolves symlinks, so a relative path computed across one (macOS /var →
// /private/var for os.tmpdir(), a symlinked skill directory) would point at the wrong place.
const HS_ROOT = fs.realpathSync(path.resolve(path.dirname(fileURLToPath(import.meta.url)), ".."));
const PREFIX = "html-style:";
const URL_ATTRS = ["href", "src", "poster", "data"];
const TOC_EXCLUDE_CLASSES = ["hs-block", "hs-adr", "hs-plate", "hs-predict"];
const TOC_EXCLUDE_TAGS = new Set(["figure", "details", "dialog", "nav", "aside"]);

const argv = process.argv.slice(2);
const flags = new Set(argv.filter((a) => a.startsWith("-")));
const files = argv.filter((a) => !a.startsWith("-"));
const KNOWN = new Set(["--no-fonts", "--subset-fonts", "--check", "--json"]);
if (flags.has("--help") || flags.has("-h")) {
  const own = fs.readFileSync(fileURLToPath(import.meta.url), "utf8").split("\n");
  console.log(own.slice(1, own.findIndex((l, i) => i > 0 && !l.startsWith("//"))).map((l) => l.replace(/^\/\/ ?/, "")).join("\n"));
  process.exit(0);
}
if (files.length !== 2 || [...flags].some((f) => !KNOWN.has(f)) || (flags.has("--no-fonts") && flags.has("--subset-fonts"))) {
  console.error("usage: node scripts/build.mjs SRC.html OUT.html [--no-fonts | --subset-fonts] [--check] [--json]   (--help for details)");
  process.exit(2);
}
const [srcArg, outArg] = files;
const SRC = path.resolve(srcArg);
const OUT = path.resolve(outArg);

const attr = (n, name) => n.attrs?.find((a) => a.name === name)?.value;
const has = (n, name) => !!n.attrs?.some((a) => a.name === name);
const drop = (n, name) => { n.attrs = (n.attrs || []).filter((a) => a.name !== name); };
const put = (n, name, value) => { drop(n, name); n.attrs.push({ name, value: String(value) }); };
const classes = (n) => (attr(n, "class") || "").split(/\s+/).filter(Boolean);
const text = (n) => {
  if (n.nodeName === "#text") return n.value;
  if (n.tagName === "annotation" || n.tagName === "annotation-xml") return "";
  return (n.childNodes || []).map(text).join("");
};
const esc = (s) => s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
function walk(root, out = []) {
  out.push(root);
  for (const c of root.childNodes || []) walk(c, out);
  if (root.content) walk(root.content, out); // <template>
  return out;
}
function setChildren(node, html) {
  node.childNodes = parseFragment(html).childNodes;
  for (const c of node.childNodes) c.parentNode = node;
}

// MathML Core renders mathvariant only as "normal"; Chromium ignores bold, double-struck, script …
// So the characters themselves become Unicode Mathematical Alphanumeric Symbols (with the
// Letterlike-Symbols holes such as ℝ ℒ ℭ), and the ignored attribute is dropped.
const MATH_ALNUM = (() => {
  const cp = (n) => String.fromCodePoint(n);
  const run = (map, from, to, start, holes = {}) => {
    for (let c = from.codePointAt(0), i = 0; c <= to.codePointAt(0); c++, i++) {
      const ch = String.fromCodePoint(c);
      map[ch] = holes[ch] ? cp(holes[ch]) : cp(start + i);
    }
  };
  const latin = (map, upper, lower, holes) => { run(map, "A", "Z", upper, holes); run(map, "a", "z", lower, holes); };
  const greek = (map, upper, lower) => { run(map, "Α", "Ω", upper); run(map, "α", "ω", lower); };
  const digits = (map, start) => run(map, "0", "9", start);
  const v = {};
  v.bold = {}; latin(v.bold, 0x1D400, 0x1D41A); greek(v.bold, 0x1D6A8, 0x1D6C2); digits(v.bold, 0x1D7CE);
  v.italic = {}; latin(v.italic, 0x1D434, 0x1D44E, { h: 0x210E }); greek(v.italic, 0x1D6E2, 0x1D6FC);
  v["bold-italic"] = {}; latin(v["bold-italic"], 0x1D468, 0x1D482); greek(v["bold-italic"], 0x1D71C, 0x1D736);
  v.script = {}; latin(v.script, 0x1D49C, 0x1D4B6, { B: 0x212C, E: 0x2130, F: 0x2131, H: 0x210B, I: 0x2110, L: 0x2112, M: 0x2133, R: 0x211B, e: 0x212F, g: 0x210A, o: 0x2134 });
  v["bold-script"] = {}; latin(v["bold-script"], 0x1D4D0, 0x1D4EA);
  v.fraktur = {}; latin(v.fraktur, 0x1D504, 0x1D51E, { C: 0x212D, H: 0x210C, I: 0x2111, R: 0x211C, Z: 0x2128 });
  v["bold-fraktur"] = {}; latin(v["bold-fraktur"], 0x1D56C, 0x1D586);
  v["double-struck"] = {}; latin(v["double-struck"], 0x1D538, 0x1D552, { C: 0x2102, H: 0x210D, N: 0x2115, P: 0x2119, Q: 0x211A, R: 0x211D, Z: 0x2124 }); digits(v["double-struck"], 0x1D7D8);
  v["sans-serif"] = {}; latin(v["sans-serif"], 0x1D5A0, 0x1D5BA); digits(v["sans-serif"], 0x1D7E2);
  v["bold-sans-serif"] = {}; latin(v["bold-sans-serif"], 0x1D5D4, 0x1D5EE); greek(v["bold-sans-serif"], 0x1D756, 0x1D770); digits(v["bold-sans-serif"], 0x1D7EC);
  v["sans-serif-italic"] = {}; latin(v["sans-serif-italic"], 0x1D608, 0x1D622);
  v["sans-serif-bold-italic"] = {}; latin(v["sans-serif-bold-italic"], 0x1D63C, 0x1D656); greek(v["sans-serif-bold-italic"], 0x1D790, 0x1D7AA);
  v.monospace = {}; latin(v.monospace, 0x1D670, 0x1D68A); digits(v.monospace, 0x1D7F6);
  return v;
})();
function mathVariantsToUnicode(mathml) {
  return mathml.replace(/<(mi|mn|mo|mtext)(\s[^>]*?)?\smathvariant="([a-z-]+)"([^>]*)>([^<]*)<\/\1>/g, (whole, tag, pre = "", variant, post, body) => {
    const table = MATH_ALNUM[variant];
    if (!table) return whole;                       // "normal" and unknown variants stay as they are
    const mapped = [...body].map((ch) => table[ch] || ch).join("");
    // a single mapped letter must not be auto-italicised again
    const keepNormal = tag === "mi" && [...mapped].length === 1 && mapped !== body ? ' mathvariant="normal"' : "";
    return `<${tag}${pre}${keepNormal}${post}>${mapped}</${tag}>`;
  });
}

function bootScript() {
  const page = fs.readFileSync(path.join(HS_ROOT, "assets", "templates", "page.html"), "utf8");
  const m = page.match(/<!--\s*hs-boot:[^>]*-->\s*<script>([\s\S]*?)<\/script>/);
  if (!m) throw new Error("assets/templates/page.html: hs-boot script not found");
  return m[1];
}

function build() {
  const problems = [];
  const warnings = [];
  if (!fs.existsSync(SRC)) throw new Error(`not a file: ${srcArg}`);
  if (fs.existsSync(OUT) && fs.realpathSync(OUT) === fs.realpathSync(SRC)) throw new Error("source and output must be different files");
  const doc = parse(fs.readFileSync(SRC, "utf8"));
  const all = walk(doc);
  const srcDir = fs.realpathSync(path.dirname(SRC));
  const rel = path.relative(srcDir, HS_ROOT).split(path.sep).join("/") || ".";

  // 1. html-style: references
  let resolved = 0;
  for (const n of all) {
    for (const name of URL_ATTRS) {
      const v = attr(n, name);
      if (v === undefined || !v.startsWith(PREFIX)) continue;
      const rest = v.slice(PREFIX.length).replace(/^\/+/, "");
      const target = path.join(HS_ROOT, rest.split(/[?#]/)[0]);
      if (!fs.existsSync(target)) problems.push(`${name}="${v}": ${path.relative(HS_ROOT, target)} does not exist in html-style`);
      put(n, name, `${rel}/${rest}`);
      resolved++;
    }
  }

  // 2. boot script
  let boot = 0;
  for (const n of all.filter((x) => x.tagName === "script" && has(x, "data-hs-boot"))) {
    drop(n, "data-hs-boot");
    n.childNodes = [{ nodeName: "#text", value: bootScript(), parentNode: n }];
    boot++;
  }

  // 3. TeX → MathML Core
  let formulas = 0;
  for (const n of all.filter((x) => has(x, "data-tex"))) {
    const tex = attr(n, "data-tex");
    const displayMode = attr(n, "data-display") === "true";
    try {
      const html = katex.renderToString(tex, {
        displayMode, output: "mathml", throwOnError: true, trust: false,
        strict: (code, msg) => { warnings.push(`TeX (${code}): ${msg} — in: ${tex.slice(0, 80)}`); return "ignore"; },
      });
      setChildren(n, mathVariantsToUnicode(html.slice(html.indexOf("<math"), html.lastIndexOf("</math>") + 7)));
      drop(n, "data-tex");
      drop(n, "data-display");
      formulas++;
    } catch (e) {
      problems.push(`TeX error: ${e.message.replace(/\s+/g, " ")} — in: ${tex}`);
    }
  }

  // 4. heading ids and tables of contents
  const main = all.find((x) => x.tagName === "main") || all.find((x) => x.tagName === "body");
  const excluded = (h) => {
    if (has(h, "data-toc-skip")) return true;
    for (let p = h.parentNode; p && p !== main; p = p.parentNode) {
      if (TOC_EXCLUDE_TAGS.has(p.tagName) || has(p, "data-toc-skip") || classes(p).some((c) => TOC_EXCLUDE_CLASSES.includes(c))) return true;
    }
    return false;
  };
  const heads = main ? walk(main).filter((x) => (x.tagName === "h2" || x.tagName === "h3") && !excluded(x)) : [];
  const tree = [];
  let h2n = 0;
  for (const h of heads) {
    if (h.tagName === "h2") {
      h2n++;
      if (!attr(h, "id")) { put(h, "id", `sec-${h2n}`); warnings.push(`h2 "${text(h).trim().slice(0, 40)}" had no id; gave it sec-${h2n} (give it a stable id)`); }
      tree.push({ h, kids: [] });
    } else if (tree.length) {
      const parent = tree[tree.length - 1];
      if (!attr(h, "id")) put(h, "id", `${attr(parent.h, "id")}-${parent.kids.length + 1}`);
      parent.kids.push(h);
    }
  }
  const label = (h) => (attr(h, "data-toc-label") || text(h)).replace(/\s+/g, " ").trim();
  let tocs = 0;
  for (const n of all.filter((x) => has(x, "data-toc"))) {
    const depth = attr(n, "data-toc") === "3" ? 3 : 2;
    if (n.tagName !== "ol") { problems.push(`data-toc belongs on an empty <ol>, found <${n.tagName}>`); continue; }
    const items = tree.map(({ h, kids }) => {
      const sub = depth === 3 && kids.length ? `<ol>${kids.map((k) => `<li><a href="#${esc(attr(k, "id"))}">${esc(label(k))}</a></li>`).join("")}</ol>` : "";
      return `<li><a href="#${esc(attr(h, "id"))}">${esc(label(h))}</a>${sub}</li>`;
    });
    setChildren(n, items.join(""));
    drop(n, "data-toc");
    tocs++;
  }

  // 5. validation
  const after = walk(doc);
  const h1 = after.filter((x) => x.tagName === "h1").length;
  if (h1 !== 1) problems.push(`expected exactly one h1, found ${h1}`);
  const ids = new Map();
  for (const n of after) {
    const id = attr(n, "id");
    if (id) ids.set(id, (ids.get(id) || 0) + 1);
    if (has(n, "data-template")) problems.push("unfilled template: remove data-template once the page is written");
    if (n.tagName === "img" && !has(n, "alt")) warnings.push(`<img src="${(attr(n, "src") || "").slice(0, 60)}"> has no alt`);
  }
  for (const [id, count] of ids) if (count > 1) problems.push(`duplicate id "${id}" (${count}×)`);
  for (const n of after) {
    for (const name of ["href", "data-hs-open"]) {
      const v = attr(n, name);
      if (!v || !v.startsWith("#") || v === "#") continue;
      let id;
      try { id = decodeURIComponent(v.slice(1)); }
      catch { problems.push(`${name}="${v}" has invalid percent-encoding`); continue; }
      if (!ids.has(id)) problems.push(`${name}="${v}" has no target id`);
    }
  }
  if (!boot && !after.some((x) => x.tagName === "script" && /html-style:theme/.test(text(x)))) {
    warnings.push("no boot script: add <script data-hs-boot></script> first in <head> (theme and motion before first paint)");
  }
  if (problems.length) {
    const e = new Error(`${problems.length} problem(s):\n  ` + [...new Set(problems)].join("\n  "));
    e.problems = problems;
    throw e;
  }

  // 6. inline everything with export.py (intermediate page next to the source so relative assets resolve)
  // unique per run: two builds of one source (e.g. a --check and a data script's build) may run at once
  const mid = path.join(srcDir, `.${path.basename(SRC, path.extname(SRC))}.hs-build-${process.pid}-${Date.now().toString(36)}.html`);
  const dest = flags.has("--check") ? path.join(fs.mkdtempSync(path.join(os.tmpdir(), "hs-build-")), "out.html") : OUT;
  const python = process.env.PYTHON || "python3";
  try {
    fs.writeFileSync(mid, serialize(doc), "utf8");
    const args = [path.join(HS_ROOT, "scripts", "export.py"), mid, dest, "--json"];
    if (flags.has("--no-fonts")) args.push("--no-fonts");
    if (flags.has("--subset-fonts")) args.push("--subset-fonts");
    const r = spawnSync(python, args, { encoding: "utf8", maxBuffer: 256 * 1024 * 1024 });
    if (r.status !== 0) throw new Error(`export.py refused the page:\n${(r.stderr || r.stdout || r.error?.message || "").trim()}`);
    const jsonStart = r.stdout.search(/^\{$/m); // export.py prints its JSON report last, starting with a bare "{" line
    const exported = jsonStart >= 0 ? JSON.parse(r.stdout.slice(jsonStart)) : {};
    const report = {
      source: path.relative(process.cwd(), SRC), output: path.relative(process.cwd(), OUT),
      bytes: fs.statSync(dest).size, formulas, tocs, sections: tree.length, htmlStyleRefs: resolved, boot,
      pageLinks: exported.page_links || [], warnings: [...new Set(warnings)],
    };
    if (flags.has("--check")) {
      const fresh = fs.readFileSync(dest);
      const current = fs.existsSync(OUT) ? fs.readFileSync(OUT) : Buffer.alloc(0);
      report.fresh = fresh.equals(current);
      if (!report.fresh) {
        const a = fresh.toString("utf8").split("\n"), b = current.toString("utf8").split("\n");
        let i = 0; while (i < a.length && a[i] === b[i]) i++;
        report.firstDifferenceLine = i + 1;
      }
    }
    return report;
  } finally {
    fs.rmSync(mid, { force: true });
    if (flags.has("--check")) fs.rmSync(path.dirname(dest), { recursive: true, force: true });
  }
}

try {
  const r = build();
  if (flags.has("--json")) console.log(JSON.stringify(r, null, 1));
  else if (flags.has("--check")) {
    console.log(r.fresh ? `ok: ${r.output} matches a fresh build of ${r.source}` : `STALE: ${r.output} differs from a fresh build of ${r.source} (first difference at line ${r.firstDifferenceLine})`);
  } else {
    console.log(`wrote ${r.output} (${(r.bytes / 1024).toFixed(1)} KB) · ${r.formulas} formula(s) · ${r.sections} section(s) in ${r.tocs} TOC(s) · ${r.htmlStyleRefs} html-style reference(s)`);
    if (r.pageLinks.length) console.log(`  ${r.pageLinks.length} link(s) to other local pages stay relative: ${r.pageLinks.slice(0, 6).join(", ")}${r.pageLinks.length > 6 ? " …" : ""}`);
  }
  for (const w of r.warnings) console.error(`  warning: ${w}`);
  process.exit(flags.has("--check") && !r.fresh ? 1 : 0);
} catch (e) {
  console.error(`build failed: ${e.message}`);
  process.exit(1);
}
