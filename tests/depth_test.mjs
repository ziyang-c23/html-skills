// Behaviour of the layered-reading module (hs-reading.js `depth`) on a page with two controls,
// a folded layer and a link into it. Real Chromium via Playwright.
//   node tests/depth_test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const REPO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ROOT = path.join(REPO, "skills", "html-style");
const { chromium } = createRequire(path.join(ROOT, "package.json"))("playwright");
const filler = (n, tag = "p") => Array.from({ length: n }, (_, i) => `<${tag}>段落 ${i + 1}：用来撑出滚动距离的正文。</${tag}>`).join("\n");
const radios = (name) => `<div class="hs-segmented"><label><input type="radio" name="${name}" value="skim"><span>先读主线</span></label>
  <label><input type="radio" name="${name}" value="deep" checked><span>完整笔记</span></label></div>`;
const PAGE = `<!doctype html><html lang="zh-Hans"><head><meta charset="utf-8">
<link rel="stylesheet" href="${pathToFileURL(path.join(ROOT, "assets/css/html-style.css")).href}">
<script src="${pathToFileURL(path.join(ROOT, "assets/js/html-style.js")).href}" defer></script>
<script src="${pathToFileURL(path.join(ROOT, "assets/js/hs-reading.js")).href}" defer></script>
<title>depth</title></head><body>
<main id="main" class="hs-article">
  <h1>读法切换</h1>
  <div data-hs="depth" data-target="#doc" id="c1" role="radiogroup" aria-label="读法一">${radios("a")}</div>
  <div data-hs="depth" data-target="#doc" id="c2" role="radiogroup" aria-label="读法二">${radios("b")}</div>
  <p><a id="to-proof" href="#proof">跳到证明</a></p>
  <article id="doc">
    ${filler(12)}
    <p id="anchor-para">主线里的一段，切换前后应停在同一位置。</p>
    <div data-layer="deep" data-fold id="layer">
      <div class="hs-block" data-kind="proof" id="proof"><p class="hs-block__head"><span class="hs-block__kind">证明</span> <span class="hs-block__name">范围</span></p><div class="hs-block__body">${filler(6)}</div></div>
    </div>
    ${filler(30)}
  </article>
</main></body></html>`;

let browser, file;
test.before(async () => {
  browser = await chromium.launch();
  file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "hs-depth-")), "page.html");
  fs.writeFileSync(file, PAGE);
});
test.after(async () => { await browser?.close(); });

async function open(hash = "") {
  const ctx = await browser.newContext({ viewport: { width: 1000, height: 700 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await page.addInitScript(() => localStorage.clear());
  await page.goto(pathToFileURL(file).href + hash);
  await page.waitForFunction(() => document.querySelector("#c2[data-hs-ready]"));
  await page.waitForTimeout(50);
  return { page, ctx, errors };
}
const depth = (page) => page.evaluate(() => document.getElementById("doc").getAttribute("data-depth"));
const visible = (page, sel) => page.evaluate((s) => document.querySelector(s).getClientRects().length > 0, sel);

test("two controls stay in step and the fold note appears only while folded", async () => {
  const { page, ctx, errors } = await open();
  assert.equal(await depth(page), "deep");
  assert.equal(await visible(page, ".hs-fold-note"), false);
  await page.click('#c2 label:has(input[value="skim"])');
  assert.equal(await depth(page), "skim");
  assert.equal(await page.isChecked('#c1 input[value="skim"]'), true);
  assert.equal(await visible(page, "#layer"), false);
  assert.equal(await visible(page, ".hs-fold-note"), true);
  assert.match(await page.textContent(".hs-fold-note"), /完整内容里还有：证明（范围）/);
  assert.deepEqual(errors, []);
  await ctx.close();
});

test("switching keeps the block at the reading line in place", async () => {
  const { page, ctx } = await open();
  await page.evaluate(() => { const el = document.getElementById("anchor-para"); window.scrollTo(0, el.getBoundingClientRect().top + scrollY - 120); });
  const before = await page.evaluate(() => document.getElementById("anchor-para").getBoundingClientRect().top);
  await page.evaluate(() => { const r = document.querySelector('#c1 input[value="skim"]'); r.checked = true; r.dispatchEvent(new Event("change", { bubbles: true })); });
  const after = await page.evaluate(() => document.getElementById("anchor-para").getBoundingClientRect().top);
  assert.ok(Math.abs(after - before) <= 1, `moved ${after - before}px`);
  await ctx.close();
});

test("the fold note's button opens the layer in place and focuses it", async () => {
  const { page, ctx } = await open();
  await page.click('#c1 label:has(input[value="skim"])');
  await page.click(".hs-fold-note button");
  assert.equal(await depth(page), "deep");
  assert.equal(await visible(page, "#layer"), true);
  assert.equal(await page.evaluate(() => document.activeElement.id), "layer");
  await ctx.close();
});

test("a link or an address into a hidden layer opens the depth it needs", async () => {
  const { page, ctx } = await open();
  await page.click('#c1 label:has(input[value="skim"])');
  await page.click("#to-proof");
  assert.equal(await depth(page), "deep");
  assert.equal(await visible(page, "#proof"), true);
  await ctx.close();
  const second = await open("#proof");
  await second.page.evaluate(() => { localStorage.setItem("html-style:depth", "skim"); });
  await second.page.reload();
  await second.page.waitForFunction(() => document.querySelector("#c2[data-hs-ready]"));
  await second.page.waitForTimeout(50);
  assert.equal(await depth(second.page), "deep", "address #proof must override the stored skim depth");
  await second.ctx.close();
});

test("print shows every layer and no fold note", async () => {
  const { page, ctx } = await open();
  await page.click('#c1 label:has(input[value="skim"])');
  await page.emulateMedia({ media: "print" });
  assert.equal(await visible(page, "#layer"), true);
  assert.equal(await visible(page, ".hs-fold-note"), false);
  await ctx.close();
});
