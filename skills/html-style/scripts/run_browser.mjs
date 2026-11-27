#!/usr/bin/env node
// html-style browser suite: `node scripts/run_browser.mjs --files PAGE.html` (standalone),
// or `node skills/html-style/scripts/run_browser.mjs [options]` (in the html-skills repository).
//
//   --pages a,b      only these pages (slugs: flagship, essay, …, hub); partial runs write to tmp/tests/
//   --files x,y      test these HTML files instead (paths relative to the current directory); partial run
//   --out DIR        screenshots and partial results go to DIR (default <repo>/tmp/tests/);
//                    use it for pages outside html-style so nothing is written into the skill
//   --no-shots       no screenshots (default: one viewport PNG per configuration in --out)
//   --full           also save full-page PNGs at light 1440 / 390
//   --timeout S      per-step timeout in seconds (default 150)
//   --help, -h       print this usage message and exit 0
//
// For every example page (and the hub examples/index.html when it exists):
//   render   1440/1280/768/390 light, 1280 dark, 1440/390 dark, 1440/390 reduced motion:
//            document horizontal overflow (+ the innermost elements that cause it), console errors/
//            warnings, page errors, failed requests; under reduced motion: no running infinite
//            animation (the aria-busy spinner is the one documented exception: reported, not failed)
//   axe      WCAG 2.x A/AA + 2.1 + 2.2 AA rules at 1280 and 390, light and dark
//   no-JS    javaScriptEnabled false at 1440 and 390: <main> has content, nothing with text is left
//            invisible (opacity ~0 / visibility hidden) by pre-JS states, no overflow
//   keyboard first Tab lands on the skip link and it is visible; Ctrl/⌘+K opens the command menu with
//            focus inside; Esc closes it and focus returns to where it was
//   print    print media at the A4 printable width (210 mm minus the @page side margins in
//            assets/css/print.css): no document overflow; clipped scroll containers are listed
// Writes tests/results.json and tests/results.md (full runs only); screenshots go to --out (default <repo>/tmp/tests/).
// Needs skills/html-style devDependencies (`cd skills/html-style && npm ci && npx playwright install chromium`).
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HS_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const IN_MONOREPO = path.basename(path.dirname(HS_ROOT)) === 'skills' && fs.existsSync(path.join(HS_ROOT, '..', '..', 'scripts', 'check_repo.py'));
const REPO_ROOT = IN_MONOREPO ? path.resolve(HS_ROOT, '..', '..') : HS_ROOT;
const CWD = path.resolve(process.cwd());
const CWD_IN_MONOREPO = IN_MONOREPO && (CWD === REPO_ROOT || CWD.startsWith(REPO_ROOT + path.sep));
const ROOT = CWD_IN_MONOREPO ? REPO_ROOT : CWD;
const require = createRequire(import.meta.url);
const args = process.argv.slice(2);
if (args.includes('--help') || args.includes('-h')) {
  const own = fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n');
  console.log(own.slice(1, own.findIndex((l, i) => i > 0 && !l.startsWith('//'))).map((l) => l.replace(/^\/\/ ?/, '')).join('\n'));
  process.exit(0);
}
let chromium, AxeBuilder;
try {
  ({ chromium } = await import('playwright'));
  ({ default: AxeBuilder } = await import('@axe-core/playwright'));
} catch (err) {
  console.error('run_browser.mjs requires playwright and @axe-core/playwright.');
  console.error('Install once inside html-style: npm ci && npx playwright install chromium');
  process.exit(2);
}
const opt = (name, dflt) => {
  const i = args.indexOf(name);
  if (i < 0) return dflt;
  const v = args[i + 1];
  if (!v || v.startsWith('-')) { console.error(`missing value for ${name}`); process.exit(2); }
  return v;
};
const SHOTS = opt('--out', null)
  ? path.resolve(process.cwd(), opt('--out', null))
  : path.join(CWD_IN_MONOREPO ? REPO_ROOT : process.cwd(), 'tmp', 'tests');
const ONLY = opt('--pages', null);
const FILES = opt('--files', null);
const SHOT = !args.includes('--no-shots');
const FULL = args.includes('--full');
const STEP_MS = Number(opt('--timeout', 150)) * 1000;
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const RENDERS = [
  { id: 'light-1440', width: 1440, scheme: 'light' },
  { id: 'light-1280', width: 1280, scheme: 'light', axe: true },
  { id: 'light-768', width: 768, scheme: 'light' },
  { id: 'light-390', width: 390, scheme: 'light', axe: true },
  { id: 'dark-1280', width: 1280, scheme: 'dark', axe: true },
  { id: 'dark-1440', width: 1440, scheme: 'dark' },
  { id: 'dark-390', width: 390, scheme: 'dark', axe: true },
  { id: 'reduced-1440', width: 1440, scheme: 'light', motion: 'reduce' },
  { id: 'reduced-390', width: 390, scheme: 'light', motion: 'reduce' },
];
const height = (w) => (w < 600 ? 844 : 900);

// ------------------------------------------------------------------------------------- helpers
function discoverPages() {
  if (FILES) {
    // Paths are relative to the current directory (like any CLI); slugs drop leading ../ segments.
    return String(FILES).split(',').map((f) => path.resolve(process.cwd(), f.trim())).map((file) => ({
      slug: path.relative(ROOT, file).replace(/^(\.\.[\/\\])+/, '').replace(/\/index\.html$/, '').replace(/\.html$/, '').replace(/[\/\\]/g, '_'), file }));
  }
  const ex = path.join(ROOT, 'examples');
  const out = [];
  if (!fs.existsSync(ex)) return out;
  if (fs.existsSync(path.join(ex, 'index.html'))) out.push({ slug: 'hub', file: path.join(ex, 'index.html') });
  for (const d of fs.readdirSync(ex, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name).sort()) {
    const f = path.join(ex, d, 'index.html');
    if (fs.existsSync(f)) out.push({ slug: out.some((p) => p.slug === d) ? `${d}-dir` : d, file: f });
  }
  return ONLY ? out.filter((p) => String(ONLY).split(',').includes(p.slug)) : out;
}

function a4PrintableWidth() {
  // A4 is 210 mm wide; subtract the left/right @page margins declared in print.css.
  let side = [16, 16], src = 'fallback 16 mm';
  try {
    const css = fs.readFileSync(path.join(HS_ROOT, 'assets/css/print.css'), 'utf8');
    const m = css.match(/@page\s*\{[^}]*margin\s*:\s*([^;}]+)/);
    if (m) {
      const v = m[1].trim().split(/\s+/).map((x) => (x.endsWith('mm') ? parseFloat(x) : x.endsWith('cm') ? parseFloat(x) * 10 : x.endsWith('in') ? parseFloat(x) * 25.4 : NaN));
      const lr = v.length === 1 ? [v[0], v[0]] : v.length === 2 || v.length === 3 ? [v[1], v[1]] : [v[3], v[1]];
      if (lr.every((x) => Number.isFinite(x))) { side = lr; src = `assets/css/print.css @page margin: ${m[1].trim()}`; }
    }
  } catch { /* keep fallback */ }
  const mm = 210 - side[0] - side[1];
  return { px: Math.round((mm * 96) / 25.4), mm, source: src };
}

const clean = (s) => String(s).split(pathToFileURL(ROOT).href).join('<repo>').split(ROOT).join('<repo>').replace(/\s+/g, ' ').slice(0, 300);

async function withTimeout(promise, ms, label) {
  let t;
  const timeout = new Promise((_, rej) => { t = setTimeout(() => rej(new Error(`timeout after ${ms / 1000} s: ${label}`)), ms); });
  try { return await Promise.race([promise, timeout]); } finally { clearTimeout(t); }
}

async function settle(page) {
  await page.evaluate(() => (document.fonts ? document.fonts.ready.then(() => true) : true)).catch(() => {});
  await page.waitForTimeout(800);
}

function listen(page) {
  const log = { errors: [], warnings: [], failedRequests: [] };
  page.on('console', (m) => {
    if (m.type() === 'error') log.errors.push(clean(m.text()));
    else if (m.type() === 'warning') log.warnings.push(clean(m.text()));
  });
  page.on('pageerror', (e) => log.errors.push('pageerror: ' + clean(e.message)));
  page.on('requestfailed', (r) => log.failedRequests.push(clean(r.url()) + ' ' + ((r.failure() && r.failure().errorText) || '')));
  return log;
}

// In-page probes (run in the browser) ------------------------------------------------------------
function probeOverflow() {
  const de = document.documentElement;
  const cw = de.clientWidth, sw = de.scrollWidth;
  const describe = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + [...el.classList].slice(0, 3).map((c) => '.' + c).join('');
  let offenders = [];
  if (sw > cw) {
    // Elements whose box, or whose own content (text, pseudo-elements), ends past the viewport and is
    // not inside a clipping/scrolling ancestor; only the innermost ones are reported.
    const hits = new Set();
    for (const el of document.body.querySelectorAll('*')) {
      if (el.closest('svg') && el.tagName.toLowerCase() !== 'svg') continue;
      const r = el.getBoundingClientRect();
      if (r.width === 0) continue;
      const cs = getComputedStyle(el);
      const contentRight = cs.overflowX === 'visible' && el.tagName.toLowerCase() !== 'svg' ? r.left + el.scrollWidth : r.right;
      if (Math.max(r.right, contentRight) <= cw + 1 || cs.position === 'fixed') continue;
      let clipped = false;
      for (let a = el.parentElement; a && a !== document.body && a !== de; a = a.parentElement) {
        if (getComputedStyle(a).overflowX !== 'visible') { clipped = true; break; }
      }
      if (!clipped) hits.add(el);
    }
    const leaves = [...hits].filter((el) => ![...hits].some((o) => o !== el && el.contains(o)));
    const context = (el) => {
      for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) {
        if (a.id || [...a.classList].some((c) => !c.startsWith('hs-lane'))) return ' in ' + describe(a);
      }
      return '';
    };
    offenders = leaves.slice(0, 8).map((el) => {
      const r = el.getBoundingClientRect();
      const own = r.right <= cw + 1;
      return describe(el) + context(el) + (own ? ` (content/pseudo-element to ${Math.round(r.left + el.scrollWidth)})` : ` (right ${Math.round(r.right)})`);
    });
  }
  return { clientWidth: cw, scrollWidth: sw, overflow: sw > cw, offenders };
}

function probeAnimations() {
  // The motion contract (references/motion.md): under reduced motion nothing loops, except the
  // aria-busy spinner, which slows to 4× its period but keeps turning as the only sign of progress.
  const running = document.getAnimations().filter((a) => {
    const t = a.effect && a.effect.getTiming ? a.effect.getTiming() : {};
    return a.playState === 'running' && t.iterations === Infinity;
  });
  const describe = (a) => {
    const el = a.effect && a.effect.target;
    const name = a.animationName || a.transitionProperty || (a.constructor && a.constructor.name) || 'animation';
    return name + ' on ' + (el ? el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + [...(el.classList || [])].slice(0, 2).map((c) => '.' + c).join('') : '?') + (a.effect && a.effect.pseudoElement ? a.effect.pseudoElement : '');
  };
  const busy = running.filter((a) => a.effect && a.effect.target && a.effect.target.closest && a.effect.target.closest('[aria-busy="true"]'));
  const other = running.filter((a) => !busy.includes(a));
  return {
    motionState: document.documentElement.getAttribute('data-motion-state'),
    infinite: other.map(describe).slice(0, 10), infiniteCount: other.length,
    busyIndicators: busy.length,
    running: document.getAnimations().filter((a) => a.playState === 'running').length,
  };
}

function probeNoJs() {
  // Pre-JS motion states hide content with opacity (motion.css gates them on .hs-motion-ready, which
  // only hs-motion.js sets), so text at ~0 opacity without JS is the failure. visibility:hidden is a
  // structural state (e.g. the reorder list's first "up" arrow) and is only listed.
  const describe = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + [...el.classList].slice(0, 3).map((c) => '.' + c).join('');
  const main = document.querySelector('main');
  const invisible = [], hiddenByVisibility = [];
  const seen = new Set();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (!node.nodeValue.trim()) continue;
    const el = node.parentElement;
    if (!el || seen.has(el)) continue;
    seen.add(el);
    if (el.closest('[hidden], template, script, style, noscript, .hs-anchor')) continue;   // .hs-anchor: hover/focus affordance by design
    if (!el.getClientRects().length) continue;                                               // display: none → deliberately absent
    const cs = getComputedStyle(el);
    let opacity = 1;
    for (let a = el; a; a = a.parentElement) opacity *= parseFloat(getComputedStyle(a).opacity);
    const label = ' “' + node.nodeValue.trim().slice(0, 24) + '”';
    if (cs.visibility === 'hidden') hiddenByVisibility.push(describe(el) + label);
    else if (opacity < 0.05) invisible.push(describe(el) + ' opacity ' + opacity.toFixed(2) + label);
  }
  const de = document.documentElement;
  return {
    mainChars: main ? main.innerText.trim().length : 0, h1: !!document.querySelector('h1'),
    invisible: invisible.slice(0, 10), invisibleCount: invisible.length, hiddenByVisibility: hiddenByVisibility.slice(0, 10),
    clientWidth: de.clientWidth, scrollWidth: de.scrollWidth, overflow: de.scrollWidth > de.clientWidth,
  };
}

function probePrintClipped() {
  const describe = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + [...el.classList].slice(0, 3).map((c) => '.' + c).join('');
  const out = [];
  for (const el of document.body.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || !['auto', 'scroll', 'hidden', 'clip'].includes(cs.overflowX)) continue;
    if (el.clientWidth <= 2 || el.scrollWidth <= el.clientWidth + 1) continue;
    out.push(describe(el) + ' (' + el.scrollWidth + ' > ' + el.clientWidth + ')');
  }
  return out;
}

// ------------------------------------------------------------------------------------- steps

// Content that a build should have finished: images that did not load, math left as TeX, Markdown
// syntax in visible text, and text rendered below 12px (the --text-2xs floor). Code, terminal output,
// math and form fields are excluded — showing syntax there is legitimate.
function probeContent() {
  const SKIP = 'script,style,code,pre,kbd,samp,math,textarea,.hs-code,.hs-terminal,.hs-visually-hidden,[aria-hidden="true"],template';
  const SMALL_OK = 'sup,sub,.hs-noteref'; // typographic convention: superscripts, subscripts and note calls sit below the floor
  const describe = (el) => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/).slice(0, 2).join('.') : '');
  const brokenImages = [...document.images].filter((i) => i.complete && i.naturalWidth === 0 && i.getAttribute('src')).map((i) => (i.getAttribute('src') || '').slice(0, 60));
  const leftoverTex = [...document.querySelectorAll('[data-tex]')].slice(0, 5).map(describe);
  const residue = [], small = [];
  const patterns = [
    [/\$\$?[^$\n]{1,80}?\\[a-zA-Z]+[^$\n]*?\$\$?/, 'raw TeX between $'],
    [/\\(?:frac|sum|int|alpha|beta|gamma|theta|lambda|mathbf|mathrm|mathcal|left|right|begin|end)\b/, 'raw TeX command'],
    [/\*\*[^*\s][^*\n]{0,60}\*\*/, 'Markdown **bold**'],
    [/\]\((?:https?:\/\/|\.{0,2}\/)[^)\s]{1,80}\)/, 'Markdown link'],
    [/^\s{0,3}#{1,6}\s+\S/m, 'Markdown heading'],
  ];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seenSmall = new Set();
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const el = n.parentElement;
    if (!el || el.closest(SKIP) || !n.data.trim()) continue;
    for (const [re, label] of patterns) {
      const m = n.data.match(re);
      if (m && residue.length < 8) residue.push(`${label} in ${describe(el)}: "${m[0].slice(0, 50)}"`);
    }
    if (seenSmall.has(el) || el.closest('svg') || el.closest(SMALL_OK)) continue;
    seenSmall.add(el);
    const cs = getComputedStyle(el), r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && parseFloat(cs.fontSize) < 11.5 && small.length < 8) small.push(`${describe(el)} ${cs.fontSize}`);
  }
  return { brokenImages, leftoverTex, residue, small };
}

async function stepRender(browser, pg, cfg, res) {
  const ctx = await browser.newContext({ viewport: { width: cfg.width, height: height(cfg.width) }, colorScheme: cfg.scheme, reducedMotion: cfg.motion || 'no-preference' });
  try {
    const page = await ctx.newPage();
    const log = listen(page);
    await page.goto(pathToFileURL(pg.file).href, { waitUntil: 'load' });
    await settle(page);
    const r = { ...(await page.evaluate(probeOverflow)) };
    if (cfg.motion === 'reduce') Object.assign(r, await page.evaluate(probeAnimations));
    if (cfg.id === 'light-1440' || cfg.id === 'light-390') r.content = await page.evaluate(probeContent);
    if (SHOT) {
      const shot = path.join(SHOTS, `${pg.slug}-${cfg.id}.png`);
      await page.screenshot({ path: shot });
      r.shot = path.relative(ROOT, shot);
      if (FULL && (cfg.id === 'light-1440' || cfg.id === 'light-390')) await page.screenshot({ path: shot.replace('.png', '-full.png'), fullPage: true });
    }
    // The page's own log ends here. axe-core's CSSOM preload re-requests the stylesheets with
    // XMLHttpRequest, which file:// always blocks (CORS, origin "null"); that noise is kept apart.
    Object.assign(r, { errors: [...log.errors], warnings: [...log.warnings], failedRequests: [...log.failedRequests] });
    if (cfg.axe) {
      const n = { e: log.errors.length, r: log.failedRequests.length };
      const a = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
      res.axe[cfg.id] = {
        violations: a.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, help: v.help, targets: v.nodes.slice(0, 5).map((x) => clean(x.target.join(' '))) })),
        incomplete: a.incomplete.map((v) => v.id), passes: a.passes.length,
        axeNoise: { consoleErrors: log.errors.length - n.e, failedRequests: log.failedRequests.length - n.r },
      };
    }
    res.renders[cfg.id] = r;
  } finally { await ctx.close(); }
}

async function stepNoJs(browser, pg, width, res) {
  const ctx = await browser.newContext({ viewport: { width, height: height(width) }, javaScriptEnabled: false });
  try {
    const page = await ctx.newPage();
    const log = listen(page);
    await page.goto(pathToFileURL(pg.file).href, { waitUntil: 'load' });
    await page.waitForTimeout(500);
    res.nojs[width] = { ...(await page.evaluate(probeNoJs)), offenders: (await page.evaluate(probeOverflow)).offenders, errors: log.errors, failedRequests: log.failedRequests };
    if (SHOT) await page.screenshot({ path: path.join(SHOTS, `${pg.slug}-nojs-${width}.png`) });
  } finally { await ctx.close(); }
}

async function stepKeyboard(browser, pg, res) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  try {
    const page = await ctx.newPage();
    await page.goto(pathToFileURL(pg.file).href, { waitUntil: 'load' });
    await settle(page);
    await page.keyboard.press('Tab');
    await page.waitForTimeout(600);            // the skip link slides in (--duration-state transition)
    const first = await page.evaluate(() => {
      const a = document.activeElement;
      if (!a || a === document.body) return { tag: 'body' };
      const r = a.getBoundingClientRect();
      a.setAttribute('data-qa-focus-before', '');
      return { tag: a.tagName.toLowerCase(), cls: a.className || '', href: a.getAttribute('href'), text: (a.textContent || '').trim().slice(0, 30),
        isSkip: a.matches('.hs-skip') || (a.matches('a[href^="#"]') && /跳|skip/i.test(a.textContent || '')),
        visible: r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < innerHeight };
    });
    await page.keyboard.press('ControlOrMeta+k');
    await page.waitForTimeout(500);
    const opened = await page.evaluate(() => {
      const d = document.querySelector('dialog.hs-command');
      return { exists: !!d, open: !!(d && d.open), focusInside: !!(d && d.contains(document.activeElement)) };
    });
    await page.keyboard.press('Escape');
    await page.waitForTimeout(500);
    const closed = await page.evaluate(() => {
      const d = document.querySelector('dialog.hs-command');
      const a = document.activeElement;
      return { open: !!(d && d.open), focusReturned: !!(a && a.hasAttribute('data-qa-focus-before')),
        focusNow: a ? a.tagName.toLowerCase() + (a.className ? '.' + String(a.className).split(' ')[0] : '') : 'none' };
    });
    res.keyboard = { firstTab: first, commandOpen: opened, afterEscape: closed,
      pass: !!(first.isSkip && first.visible && opened.open && opened.focusInside && !closed.open && closed.focusReturned) };
  } finally { await ctx.close(); }
}

async function stepPrint(browser, pg, a4, res) {
  const ctx = await browser.newContext({ viewport: { width: a4.px, height: 1123 } });
  try {
    const page = await ctx.newPage();
    const log = listen(page);
    await page.goto(pathToFileURL(pg.file).href, { waitUntil: 'load' });
    await settle(page);
    await page.emulateMedia({ media: 'print' });
    await page.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
    await page.waitForTimeout(400);
    const o = await page.evaluate(probeOverflow);
    const clipped = await page.evaluate(probePrintClipped);
    if (SHOT) await page.screenshot({ path: path.join(SHOTS, `${pg.slug}-print.png`) });
    res.print = { width: a4.px, ...o, clippedScrollContainers: clipped.slice(0, 10), clippedCount: clipped.length, errors: log.errors };
  } finally { await ctx.close(); }
}

// ------------------------------------------------------------------------------------- verdicts
function judge(res) {
  const fail = [], warn = [];
  for (const [id, r] of Object.entries(res.renders)) {
    if (r.error) { fail.push(`${id}: ${r.error}`); continue; }
    if (r.overflow) fail.push(`${id}: horizontal overflow ${r.scrollWidth} > ${r.clientWidth}${r.offenders.length ? ' (' + r.offenders.slice(0, 2).join('; ') + ')' : ''}`);
    if (r.errors.length) fail.push(`${id}: ${r.errors.length} console error(s): ${r.errors[0]}`);
    if (r.failedRequests.length) fail.push(`${id}: ${r.failedRequests.length} failed request(s): ${r.failedRequests[0]}`);
    const hsWarn = r.warnings.filter((w) => w.startsWith('[html-style]'));
    if (hsWarn.length) fail.push(`${id}: html-style reported ${hsWarn.length} problem(s): ${hsWarn[0]}`);
    if (r.content) {
      if (r.content.brokenImages.length) fail.push(`${id}: ${r.content.brokenImages.length} image(s) did not load: ${r.content.brokenImages.slice(0, 3).join(', ')}`);
      if (r.content.leftoverTex.length) fail.push(`${id}: unrendered data-tex left in the page: ${r.content.leftoverTex.join(', ')}`);
      if (r.content.residue.length) fail.push(`${id}: ${r.content.residue.length} raw-markup residue(s) in visible text: ${r.content.residue[0]}`);
      if (r.content.small.length) warn.push(`${id}: text below 12px: ${r.content.small.slice(0, 3).join('; ')}`);
    }
    const other = r.warnings.filter((w) => !w.startsWith('[html-style]'));
    if (other.length) warn.push(`${id}: ${other.length} console warning(s): ${other[0]}`);
    if (id.startsWith('reduced')) {
      if (r.motionState !== 'reduce') fail.push(`${id}: data-motion-state is "${r.motionState}", expected "reduce"`);
      if (r.infiniteCount) fail.push(`${id}: ${r.infiniteCount} infinite animation(s) running under reduced motion: ${r.infinite.slice(0, 3).join('; ')}`);
      if (r.busyIndicators) warn.push(`${id}: ${r.busyIndicators} aria-busy spinner(s) keep turning under reduced motion (documented exception: 4× slower, only progress cue)`);
    }
  }
  for (const [id, a] of Object.entries(res.axe)) {
    if (a.error) { fail.push(`axe ${id}: ${a.error}`); continue; }
    for (const v of a.violations) fail.push(`axe ${id}: ${v.id} (${v.impact}, ${v.nodes} node${v.nodes > 1 ? 's' : ''}) ${v.targets[0] || ''}`);
  }
  for (const [w, n] of Object.entries(res.nojs)) {
    if (n.error) { fail.push(`no-JS ${w}: ${n.error}`); continue; }
    if (!n.h1 || n.mainChars < 200) fail.push(`no-JS ${w}: main content missing (h1 ${n.h1}, ${n.mainChars} characters in <main>)`);
    if (n.invisibleCount) fail.push(`no-JS ${w}: ${n.invisibleCount} element(s) with text left invisible: ${n.invisible.slice(0, 2).join('; ')}`);
    if (n.overflow) fail.push(`no-JS ${w}: horizontal overflow ${n.scrollWidth} > ${n.clientWidth}${n.offenders && n.offenders.length ? ' (' + n.offenders.slice(0, 2).join('; ') + ')' : ''}`);
    if (n.errors.length || n.failedRequests.length) fail.push(`no-JS ${w}: ${n.errors.length} error(s), ${n.failedRequests.length} failed request(s)`);
  }
  const k = res.keyboard;
  if (k && k.error) fail.push(`keyboard: ${k.error}`);
  else if (k && !k.pass) {
    if (!k.firstTab.isSkip) fail.push(`keyboard: first Tab reached ${k.firstTab.tag}${k.firstTab.cls ? '.' + String(k.firstTab.cls).split(' ')[0] : ''}, not the skip link`);
    else if (!k.firstTab.visible) fail.push('keyboard: the focused skip link is not visible in the viewport');
    if (!k.commandOpen.open) fail.push('keyboard: Ctrl/⌘+K did not open the command menu' + (k.commandOpen.exists ? '' : ' (no dialog.hs-command)'));
    else if (!k.commandOpen.focusInside) fail.push('keyboard: command menu opened without focus inside');
    if (k.afterEscape.open) fail.push('keyboard: Esc did not close the command menu');
    else if (k.commandOpen.open && !k.afterEscape.focusReturned) fail.push(`keyboard: focus did not return after Esc (now on ${k.afterEscape.focusNow})`);
  }
  const p = res.print;
  if (p && p.error) fail.push(`print: ${p.error}`);
  else if (p) {
    if (p.overflow) fail.push(`print: horizontal overflow ${p.scrollWidth} > ${p.clientWidth} at A4 width${p.offenders.length ? ' (' + p.offenders.slice(0, 2).join('; ') + ')' : ''}`);
    if (p.clippedCount) warn.push(`print: ${p.clippedCount} scroll container(s) wider than the page (cut on paper): ${p.clippedScrollContainers.slice(0, 3).join('; ')}`);
  }
  return { fail, warn };
}

function markdown(out) {
  const L = [];
  const yes = (b) => (b ? '✓' : '✗');
  const shotsRel = path.relative(ROOT, SHOTS);
  const shotsDisp = shotsRel && !shotsRel.startsWith('..') ? shotsRel.replace(/\/?$/, '/') : SHOTS;
  L.push('# 浏览器测试结果', '');
  L.push(`由 \`${out.tool}\` 生成于 ${out.generated}，用时 ${Math.round(out.seconds)} s；${out.environment.browser}，Playwright ${out.environment.playwright}，axe-core ${out.environment.axe}，${out.environment.os}。`);
  L.push(`配置：渲染 ${RENDERS.map((r) => r.id).join('、')}；axe（${AXE_TAGS.join(', ')}）在 1280 / 390 浅色与深色；无 JS 1440 / 390；键盘冒烟；打印模拟宽 ${out.configs.print.px} px（A4 可印宽度 ${out.configs.print.mm} mm）。${SHOT ? `截图在 \`${shotsDisp}\`（不入库）。` : '未保存截图（`--no-shots`）。'}`, '');
  L.push('| 页面 | 结论 | 横向溢出 | 控制台错误 / 请求失败 | axe 违规（浅 1280 · 浅 390 · 深 1280 · 深 390） | 无 JS | 键盘 | 减少动态 | 打印 |');
  L.push('|---|---|---|---|---|---|---|---|---|');
  for (const [slug, r] of Object.entries(out.pages)) {
    const rs = Object.values(r.renders);
    const over = Object.entries(r.renders).filter(([, x]) => x.overflow).map(([id]) => id);
    const errs = rs.reduce((n, x) => n + (x.errors ? x.errors.length : 0), 0), reqs = rs.reduce((n, x) => n + (x.failedRequests ? x.failedRequests.length : 0), 0);
    const ax = ['light-1280', 'light-390', 'dark-1280', 'dark-390'].map((id) => (r.axe[id] ? (r.axe[id].error ? '?' : r.axe[id].violations.length) : '–')).join(' · ');
    const nj = Object.values(r.nojs);
    const njOk = nj.length && nj.every((n) => !n.error && n.h1 && n.mainChars >= 200 && !n.invisibleCount && !n.overflow);
    const red = ['reduced-1440', 'reduced-390'].map((id) => r.renders[id]).filter(Boolean);
    const redOk = red.length && red.every((x) => !x.error && x.motionState === 'reduce' && !x.infiniteCount);
    const pr = r.print && !r.print.error ? (r.print.overflow ? '✗ 溢出' : '✓' + (r.print.clippedCount ? `（${r.print.clippedCount} 处裁切）` : '')) : '✗';
    L.push(`| ${slug} | ${r.failures.length ? '✗ ' + r.failures.length + ' 项' : '✓'} | ${over.length ? '✗ ' + over.join('、') : '✓'} | ${errs} / ${reqs} | ${ax} | ${yes(njOk)} | ${yes(r.keyboard && r.keyboard.pass)} | ${yes(redOk)} | ${pr} |`);
  }
  L.push('', `合计：${out.summary.pages} 页，通过 ${out.summary.passed}，未通过 ${out.summary.failed}；失败项 ${out.summary.failures}，警告 ${out.summary.warnings}。${SHOT ? '自动化通过后仍须目检真实截图中的对齐、换行、留白与遮挡。' : ''}`, '');
  for (const [slug, r] of Object.entries(out.pages)) {
    if (!r.failures.length && !r.warnings.length) continue;
    L.push(`## ${slug}`, '');
    for (const f of r.failures) L.push(`- ✗ ${f.replace(/\|/g, '\\|')}`);
    for (const w of r.warnings) L.push(`- 注意：${w.replace(/\|/g, '\\|')}`);
    L.push('');
  }
  return L.join('\n');
}

// ------------------------------------------------------------------------------------- main
const t0 = Date.now();
const pages = discoverPages();
if (!pages.length) {
  if (!FILES && !ONLY && !CWD_IN_MONOREPO) {
    console.error('no examples/ directory found in standalone mode; pass --files path/to/page.html');
    process.exit(2);
  }
  console.error('no pages found' + (ONLY ? ` for --pages ${ONLY}` : ''));
  process.exit(2);
}
const missingFiles = pages.filter((p) => !fs.existsSync(p.file));
if (missingFiles.length) { console.error('not found: ' + missingFiles.map((p) => path.relative(ROOT, p.file)).join(', ')); process.exit(2); }
fs.mkdirSync(SHOTS, { recursive: true });
const a4 = a4PrintableWidth();
let browser;
try { browser = await chromium.launch(); } catch (e) {
  console.error('Chromium did not start: ' + e.message.split('\n')[0]);
  console.error('Install it with `npx playwright install chromium` (on Linux also `npx playwright install-deps chromium`, or provide the missing shared libraries via LD_LIBRARY_PATH).');
  process.exit(2);
}
const out = {
  tool: 'skills/html-style/scripts/run_browser.mjs', generated: new Date().toISOString().replace(/\.\d+Z$/, 'Z'), seconds: 0,
  environment: { browser: 'Chromium ' + browser.version(), playwright: require('playwright/package.json').version,
    axe: require('axe-core/package.json').version, node: process.version, os: `${process.platform} ${process.arch}` },
  configs: { renders: RENDERS, axeTags: AXE_TAGS, nojs: [1440, 390], keyboard: 1280, print: a4 },
  pages: {}, summary: {},
};
console.log(`html-style browser suite · ${pages.length} pages · ${out.environment.browser} · print width ${a4.px} px (${a4.source})`);
for (const [i, pg] of pages.entries()) {
  const res = { file: path.relative(ROOT, pg.file), renders: {}, axe: {}, nojs: {}, keyboard: null, print: null };
  const tp = Date.now();
  process.stdout.write(`[${i + 1}/${pages.length}] ${pg.slug} `);
  const steps = [
    ...RENDERS.map((cfg) => [cfg.id, () => stepRender(browser, pg, cfg, res), (e) => { res.renders[cfg.id] = { error: e }; if (cfg.axe) res.axe[cfg.id] = { error: e }; }]),
    ...[1440, 390].map((w) => [`nojs-${w}`, () => stepNoJs(browser, pg, w, res), (e) => { res.nojs[w] = { error: e }; }]),
    ['keyboard', () => stepKeyboard(browser, pg, res), (e) => { res.keyboard = { error: e }; }],
    ['print', () => stepPrint(browser, pg, a4, res), (e) => { res.print = { error: e }; }],
  ];
  for (const [label, run, onError] of steps) {
    try { await withTimeout(run(), STEP_MS, `${pg.slug} ${label}`); process.stdout.write('.'); }
    catch (e) {
      onError(clean(e.message.split('\n')[0]));
      process.stdout.write('x');
      if (!browser.isConnected()) { try { browser = await chromium.launch(); } catch { /* next step fails too */ } }
    }
  }
  const { fail, warn } = judge(res);
  res.failures = fail;
  res.warnings = warn;
  res.status = fail.length ? 'fail' : 'pass';
  res.seconds = Math.round((Date.now() - tp) / 100) / 10;
  out.pages[pg.slug] = res;
  console.log(` ${res.status.toUpperCase()} ${fail.length} failure(s), ${warn.length} warning(s), ${res.seconds} s`);
  for (const f of fail.slice(0, 6)) console.log('    ✗ ' + f);
  if (fail.length > 6) console.log(`    … ${fail.length - 6} more (see results)`);
}
await browser.close().catch(() => {});
const list = Object.values(out.pages);
out.summary = { pages: list.length, passed: list.filter((p) => p.status === 'pass').length, failed: list.filter((p) => p.status === 'fail').length,
  failures: list.reduce((n, p) => n + p.failures.length, 0), warnings: list.reduce((n, p) => n + p.warnings.length, 0) };
out.seconds = Math.round((Date.now() - t0) / 1000);
const partial = !!(ONLY || FILES);
const jsonPath = partial ? path.join(SHOTS, 'results-partial.json') : path.join(ROOT, 'tests', 'results.json');
const mdPath = partial ? path.join(SHOTS, 'results-partial.md') : path.join(ROOT, 'tests', 'results.md');
fs.mkdirSync(path.dirname(jsonPath), { recursive: true });
fs.writeFileSync(jsonPath, JSON.stringify(out, null, 1) + '\n');
fs.writeFileSync(mdPath, markdown(out) + '\n');
const shotsRel = path.relative(ROOT, SHOTS);
const shotsDisp = shotsRel && !shotsRel.startsWith('..') ? shotsRel.replace(/\/?$/, '/') : SHOTS;
console.log(`\n${out.summary.passed}/${out.summary.pages} pages pass · ${out.summary.failures} failure(s) · ${out.summary.warnings} warning(s) · ${out.seconds} s`);
console.log(`wrote ${path.relative(ROOT, jsonPath)} and ${path.relative(ROOT, mdPath)}${SHOT ? `; screenshots in ${shotsDisp}` : ''}`);
if (SHOT) console.log('visual check: inspect rendered screenshots for alignment, wrapping, spacing, and occlusion');
process.exit(out.summary.failed ? 1 : 0);
