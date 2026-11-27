#!/usr/bin/env node
// html-style adversarial audit: `node tests/audit.mjs [--only data,dismiss,…]`.
//
// The page suite (skills/html-style/scripts/run_browser.mjs) loads each page and looks at it. These checks drive the shared layer
// into the states where it used to break, and assert what must hold there:
//
//   data      HS.chart with degenerate input (constant, all zero, one point, empty, null / NaN gaps,
//             ±Infinity, zero stacks, 27 orders of magnitude, a 1e-10 span at 1e6, equal explicit
//             domain, heatmap holes) — first draw and an animated update into it: no NaN or
//             Infinity in any SVG attribute or data-table cell, no console error, no hang (5 s)
//   dismiss   lightbox, drawer, command menu: a drag that ends outside the content (panning a
//             zoomed image, swiping, selecting text) never closes; a plain click outside does
//   print     with a lightbox, modal, drawer, command menu or footnote preview open, print media
//             shows no dialog, popover or backdrop over the page and the PDF has as many pages as
//             with nothing open; carousels and horizontal timelines print every item uncut
//   race      reduced motion switched on mid-tween / mid-roll / between the two stages of a staged
//             chart transition ends on the target and nothing moves afterwards; rapid switching
//             ends on the last data set; the 3D auto-rotation stops under reduced motion and under
//             the global pause and does not restart by itself; with the global pause on, no page
//             keeps a looping animation (the aria-busy spinner excepted) or a canvas redrawing
//   export    skills/html-style/scripts/export.py on every example page; each export opened with every request but
//             its own file blocked: no error, no request, same hooks mounted, same fonts, same
//             height, no broken image, ⌘K works
//
// Writes only under tmp/audit/ (exports, PDFs, audit.json). Exit 0 all pass, 1 any failure, 2 setup.
// Needs skills/html-style devDependencies (`cd skills/html-style && npm ci`), Playwright's Chromium and python3 (for the export group).
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const HS_ROOT = path.join(ROOT, 'skills', 'html-style');
const { chromium } = createRequire(path.join(HS_ROOT, 'package.json'))('playwright');
const OUT = path.join(ROOT, 'tmp', 'audit');
const args = process.argv.slice(2);
const oi = args.indexOf('--only');
const ONLY = oi >= 0 && args[oi + 1] ? args[oi + 1].split(',') : null;
const GROUPS = ['data', 'dismiss', 'print', 'race', 'export'];
const PAGES = { hub: 'examples/index.html' };
for (const d of fs.readdirSync(path.join(ROOT, 'examples'), { withFileTypes: true })) {
  if (d.isDirectory() && fs.existsSync(path.join(ROOT, 'examples', d.name, 'index.html'))) PAGES[d.name] = `examples/${d.name}/index.html`;
}
const url = (rel) => pathToFileURL(path.join(ROOT, rel)).href;
const results = [];
const pageErrors = [];
let group = '';
const check = (ok, label, detail = '') => {
  results.push({ group, ok: !!ok, label, detail: ok ? '' : String(detail).slice(0, 300) });
  console.log(`  ${ok ? 'ok  ' : 'FAIL'}  ${label}${ok || !detail ? '' : '  — ' + String(detail).slice(0, 200)}`);
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

let browser;
try { browser = await chromium.launch(); } catch (e) {
  console.error('Chromium did not start: ' + e.message.split('\n')[0]);
  process.exit(2);
}
async function open(rel, opts = {}) {
  const ctx = await browser.newContext({ viewport: { width: opts.width || 1280, height: opts.height || 900 }, reducedMotion: opts.reduce ? 'reduce' : 'no-preference' });
  const pg = await ctx.newPage();
  pg.on('pageerror', (e) => pageErrors.push(`${group} ${rel}: ${e.message}`));
  pg.on('console', (m) => { if (m.type() === 'error') pageErrors.push(`${group} ${rel}: console ${m.text().slice(0, 160)}`); });
  await pg.goto(url(rel), { waitUntil: 'load' });
  await pg.evaluate(() => document.fonts.ready);
  await sleep(700);
  return { ctx, pg };
}
fs.mkdirSync(OUT, { recursive: true });

// Each group is a module tests/audit/<group>.mjs exporting `default async function run(T)`; T holds
// the shared helpers (ROOT, OUT, PAGES, url, open, check, sleep, browser, pageErrors). A new group
// is a new file plus its name in GROUPS (the order the groups run in).

// ------------------------------------------------------------------------------------------- main
const t0 = Date.now();
const T = { ROOT, HS_ROOT, OUT, PAGES, url, open, check, sleep, get browser() { return browser; }, pageErrors };
const available = fs.readdirSync(path.join(ROOT, 'tests', 'audit')).filter((f) => f.endsWith('.mjs')).map((f) => f.replace(/\.mjs$/, ''));
for (const g of available) if (!GROUPS.includes(g)) GROUPS.push(g);
console.log(`html-style audit · ${browser.version()} · ${Object.keys(PAGES).length} example pages`);
for (const g of GROUPS) {
  if (ONLY && !ONLY.includes(g)) continue;
  group = g;
  console.log(`\n[${g}]`);
  try {
    const mod = await import(pathToFileURL(path.join(ROOT, 'tests', 'audit', g + '.mjs')).href);
    await mod.default(T);
  } catch (e) { check(false, `${g}: the check itself failed`, e.message.split('\n')[0]); }
}
await browser.close();
const failed = results.filter((r) => !r.ok);
const summary = { generated: new Date().toISOString().replace(/\.\d+Z$/, 'Z'), seconds: Math.round((Date.now() - t0) / 1000),
  browser: 'Chromium', checks: results.length, failed: failed.length, pageErrors: pageErrors.length,
  byGroup: Object.fromEntries(GROUPS.filter((g) => results.some((r) => r.group === g)).map((g) => [g, { checks: results.filter((r) => r.group === g).length, failed: results.filter((r) => r.group === g && !r.ok).length }])) };
fs.writeFileSync(path.join(OUT, 'audit.json'), JSON.stringify({ summary, results, pageErrors }, null, 1) + '\n');
console.log(`\n${results.length - failed.length}/${results.length} checks pass · ${pageErrors.length} page error(s) · ${summary.seconds} s · tmp/audit/audit.json`);
for (const e of pageErrors.slice(0, 5)) console.log('  page error: ' + e.split(pathToFileURL(ROOT).href).join('<repo>').slice(0, 200));
process.exit(failed.length || pageErrors.length ? 1 : 0);
