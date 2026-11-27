// Tests for skills/html-style/scripts/build.mjs (node:test, no browser).
//   node --test tests/build_test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = path.join(REPO, "skills", "html-style");
const BUILD = path.join(ROOT, "scripts", "build.mjs");

function page(body, { head = "", h1 = "<h1>标题</h1>" } = {}) {
  return `<!doctype html><html lang="zh-Hans"><head><meta charset="utf-8"><script data-hs-boot></script><title>t</title>
<link rel="stylesheet" href="html-style:assets/css/html-style.css"><script src="html-style:assets/js/html-style.js" defer></script>${head}</head>
<body><main id="main" class="hs-article">${h1}${body}</main></body></html>`;
}
function run(html, ...flags) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "hs-build-test-"));
  const src = path.join(dir, "p.src.html");
  const out = path.join(dir, "out", "p.html");
  fs.writeFileSync(src, html);
  const r = spawnSync(process.execPath, [BUILD, src, out, ...flags], { encoding: "utf8" });
  const result = { status: r.status, stdout: r.stdout, stderr: r.stderr, dir, src, out, html: fs.existsSync(out) ? fs.readFileSync(out, "utf8") : "" };
  result.left = fs.readdirSync(dir).filter((f) => f.startsWith("."));
  return result;
}

test("resolves html-style: references, injects the boot script, leaves no intermediate file", () => {
  const r = run(page("<h2 id='a'>A</h2><p>x</p>"));
  assert.equal(r.status, 0, r.stderr);
  assert.doesNotMatch(r.html, /(href|src)="html-style:/);
  assert.match(r.html, /localStorage,t=s\.getItem\('html-style:theme'\)/);
  assert.match(r.html, /<style[^>]*>/);
  assert.deepEqual(r.left, []);
});

test("TeX becomes MathML Core with the TeX kept as annotation (inline and block, CJK in \\text)", () => {
  const r = run(page(`<h2 id="a">A</h2><p><span class="m" data-tex="x^2"></span></p><div data-tex="\\frac{a}{b}=\\text{比值}" data-display="true"></div>`));
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.html, /<span class="m"><math[^>]*><semantics>/);
  assert.match(r.html, /<math[^>]*display="block"/);
  assert.match(r.html, /<annotation encoding="application\/x-tex">\\frac\{a\}\{b\}=\\text\{比值\}<\/annotation>/);
  assert.doesNotMatch(r.html, /data-tex=/);
  assert.doesNotMatch(r.html, /class="katex-html"/); // MathML only, no KaTeX HTML/CSS/fonts
});

test("math alphabets become Unicode math letters (MathML Core ignores mathvariant)", () => {
  const r = run(page(`<h2 id="a">A</h2><span data-tex="\\mathbf{x}+\\mathbb{R}^n+\\mathcal{L}+\\mathfrak{g}+\\boldsymbol{\\theta}+\\mathrm{d}t+\\mathbb{1}"></span>`));
  assert.equal(r.status, 0, r.stderr);
  for (const ch of ["𝐱", "ℝ", "ℒ", "𝔤", "𝜽", "𝟙"]) assert.ok(r.html.includes(ch), `missing ${ch}`);
  assert.doesNotMatch(r.html, /mathvariant="(bold|double-struck|script|fraktur|bold-italic)"/);
  assert.match(r.html, /<mi mathvariant="normal">d<\/mi>/);   // \mathrm stays "normal"
  assert.match(r.html, /\\mathbb\{R\}\^n/);                   // the TeX annotation is untouched
});

test("data-toc fills h2 (and h3 with data-toc=3), skipping component-internal headings", () => {
  const body = `<nav><ol data-toc="3"></ol></nav><details class="hs-toc"><summary>目录</summary><ol data-toc></ol></details>
<h2 id="a">甲</h2><h3>甲一</h3><div class="hs-block"><h3>块内</h3></div><figure><h3>图内</h3></figure><h3 data-toc-skip>跳过</h3><h2 id="b" data-toc-label="乙（短名）">乙 很长的标题</h2>`;
  const r = run(page(body));
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.html, /<ol><li><a href="#a">甲<\/a><ol><li><a href="#a-1">甲一<\/a><\/li><\/ol><\/li><li><a href="#b">乙（短名）<\/a><\/li><\/ol>/);
  assert.match(r.html, /<ol><li><a href="#a">甲<\/a><\/li><li><a href="#b">乙（短名）<\/a><\/li><\/ol>/);
  assert.doesNotMatch(r.html, /块内<\/a>|图内<\/a>|跳过<\/a>/);
});

test("h2 without an id gets sec-N and a warning", () => {
  const r = run(page("<ol data-toc></ol><h2>无 id</h2>"));
  assert.equal(r.status, 0, r.stderr);
  assert.match(r.html, /<h2 id="sec-1">/);
  assert.match(r.stderr, /had no id/);
});

for (const [name, html, pattern] of [
  ["duplicate id", page("<h2 id='a'>A</h2><p id='a'>x</p>"), /duplicate id "a"/],
  ["fragment without target", page("<h2 id='a'>A</h2><a href='#nope'>x</a>"), /href="#nope" has no target id/],
  ["unfilled template", page("<h2 id='a'>A</h2>").replace("<body>", "<body data-template>"), /unfilled template/],
  ["TeX error", page("<h2 id='a'>A</h2><span data-tex='\\frac{a'></span>"), /TeX error/],
  ["missing html-style target", page("<h2 id='a'>A</h2>", { head: "<script src='html-style:assets/js/nope.js' defer></script>" }), /nope\.js does not exist/],
  ["two h1", page("<h1>二</h1>"), /exactly one h1, found 2/],
  ["data-toc on a non-list", page("<div data-toc></div><h2 id='a'>A</h2>"), /data-toc belongs on an empty <ol>/],
  ["missing local image (export.py)", page("<h2 id='a'>A</h2><img src='none.png' alt='x'>"), /export\.py refused/],
]) {
  test(`refuses: ${name} — writes nothing`, () => {
    const r = run(html);
    assert.equal(r.status, 1, r.stdout);
    assert.match(r.stderr, pattern);
    assert.equal(r.html, "");
    assert.deepEqual(r.left, []);
  });
}

test("--check: fresh after a build, stale after the source changes; writes nothing", () => {
  const r = run(page("<h2 id='a'>A</h2><p>一</p>"));
  assert.equal(r.status, 0, r.stderr);
  const check = () => spawnSync(process.execPath, [BUILD, r.src, r.out, "--check"], { encoding: "utf8" });
  assert.equal(check().status, 0);
  const before = fs.readFileSync(r.out);
  fs.writeFileSync(r.src, fs.readFileSync(r.src, "utf8").replace("一", "二"));
  const stale = check();
  assert.equal(stale.status, 1);
  assert.match(stale.stdout, /STALE/);
  assert.ok(fs.readFileSync(r.out).equals(before));
});

test("--no-fonts embeds no font files", () => {
  const withFonts = run(page("<h2 id='a'>A</h2>"));
  const without = run(page("<h2 id='a'>A</h2>"), "--no-fonts");
  assert.equal(without.status, 0, without.stderr);
  assert.match(withFonts.html, /font\/woff2;base64/);
  assert.doesNotMatch(without.html, /font\/woff2;base64/);
  assert.ok(without.html.length < withFonts.html.length);
});

test("refuses to overwrite the source", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "hs-build-test-"));
  const src = path.join(dir, "p.html");
  fs.writeFileSync(src, page("<h2 id='a'>A</h2>"));
  const r = spawnSync(process.execPath, [BUILD, src, src], { encoding: "utf8" });
  assert.equal(r.status, 1);
  assert.match(r.stderr, /different files/);
});

test("--help prints usage and exits 0; conflicting font flags are refused", () => {
  const help = spawnSync(process.execPath, [BUILD, "--help"], { encoding: "utf8" });
  assert.equal(help.status, 0);
  assert.match(help.stdout, /--subset-fonts/);
  const both = spawnSync(process.execPath, [BUILD, "a.html", "b.html", "--no-fonts", "--subset-fonts"], { encoding: "utf8" });
  assert.equal(both.status, 2);
});
