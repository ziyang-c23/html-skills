'use strict';
/* examples/review/capture.cjs — real screenshots and per-page measurements for the review page.

   Run from the repository root (after `(cd skills/html-style && npm ci && npx playwright install chromium)`):
     node examples/review/capture.cjs [slug …]
   Node resolves playwright and @axe-core/playwright from skills/html-style/node_modules.

   With slugs, only those pages are re-measured and merged into the existing measure.json.
   Writes
     examples/review/media/<slug>-1440.webp        first viewport, 1440×900, light
     examples/review/media/<slug>-1440-dark.webp   same, dark (pages in DARK only)
     examples/review/media/<slug>-390.webp         first viewport, 390×844, light
     examples/review/measure.json                  overflow, console, axe, checks, element boxes, media list
   PNGs go to a temporary directory (os.tmpdir()) and are converted to WebP with Python Pillow;
   nothing but media/ and measure.json is written inside the repository. */

const path = require('path');
const fs = require('fs');
const cp = require('child_process');
const os = require('os');
const { createRequire } = require('module');

const HERE = __dirname;
const ROOT = path.resolve(HERE, '..', '..');
const hsRequire = createRequire(path.join(ROOT, 'skills', 'html-style', 'package.json'));
const { chromium } = hsRequire('playwright');
const AxeBuilder = hsRequire('@axe-core/playwright').default;
const MEDIA = path.join(HERE, 'media');
const PNG = fs.mkdtempSync(path.join(os.tmpdir(), 'html-style-review-'));
const OUT = path.join(HERE, 'measure.json');

const DESKTOP = { width: 1440, height: 900 };
const MOBILE = { width: 390, height: 844 };
const DARK = ['tutorial'];                              // pages also captured in dark
const LIT = ['flagship', 'tutorial', 'interaction-lab', 'motion-lab'];  // first lit plate cropped for the masonry
const AXE_TAGS = ['wcag2a', 'wcag2aa', 'wcag21aa', 'wcag22aa'];
const WEBP_Q = 72;
const SETTLE_MS = 1200;

/* Element boxes measured in the 1440 light screenshot (used to place .hs-annot labels). */
const BOXES = {
  flagship: { kicker: '.hs-cover .hs-kicker', title: '.hs-cover .hs-title', dek: '.hs-cover .hs-dek', meta: '.hs-cover .hs-meta', instrument: '.hs-cover .hs-plate--lit', nav: '.hs-header .hs-nav' },
};

const only = process.argv.slice(2);
fs.mkdirSync(MEDIA, { recursive: true });
fs.mkdirSync(PNG, { recursive: true });

function isoNow() {
  const d = new Date(), off = -d.getTimezoneOffset(), sign = off >= 0 ? '+' : '-';
  const pad = n => String(Math.abs(n)).padStart(2, '0');
  const local = new Date(d.getTime() + off * 60000).toISOString().slice(0, 19);
  return `${local}${sign}${pad(Math.trunc(off / 60))}:${pad(off % 60)}`;
}

function pages() {
  const dir = path.join(ROOT, 'examples');
  return fs.readdirSync(dir, { withFileTypes: true })
    .filter(d => d.isDirectory() && d.name !== 'review' && fs.existsSync(path.join(dir, d.name, 'index.html')))
    .map(d => d.name).sort();
}

/* PNG → WebP via cwebp (or PIL fallback); returns {bytes, width, height}. */
function toWebp(png, webp, maxW) {
  const buf = fs.readFileSync(png);
  let w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  try {
    const args = ['-q', String(WEBP_Q), '-m', '6', '-quiet'];
    if (w > maxW) { h = Math.round(h * maxW / w); w = maxW; args.push('-resize', String(w), String(h)); }
    args.push(png, '-o', webp);
    cp.execFileSync('cwebp', args);
    return { bytes: fs.statSync(webp).size, width: w, height: h };
  } catch (e) {
    if (e.code !== 'ENOENT') throw e;
  }
  const code = [
    'import sys, json', 'from PIL import Image',
    'src, dst, maxw, q = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])',
    'im = Image.open(src).convert("RGB")',
    'if im.width > maxw: im = im.resize((maxw, round(im.height * maxw / im.width)), Image.LANCZOS)',
    'im.save(dst, "WEBP", quality=q, method=6)',
    'import os; print(json.dumps({"bytes": os.path.getsize(dst), "width": im.width, "height": im.height}))',
  ].join('\n');
  return JSON.parse(cp.execFileSync('python3', ['-c', code, png, webp, String(maxW), String(WEBP_Q)]).toString());
}


async function settle(page) {
  await page.evaluate(() => document.fonts && document.fonts.ready);
  await page.waitForTimeout(SETTLE_MS);
}

function listen(page) {
  const log = { errors: [], warnings: [], failed: [] };
  page.on('console', m => {
    if (m.type() === 'error') log.errors.push(m.text().slice(0, 240));
    else if (m.type() === 'warning') log.warnings.push(m.text().slice(0, 240));
  });
  page.on('pageerror', e => log.errors.push('pageerror: ' + String(e.message).slice(0, 240)));
  page.on('requestfailed', r => log.failed.push(r.url().replace('file://' + ROOT, '')));
  return log;
}

/* Same rule as skills/html-style/scripts/run_browser.mjs: elements sticking out of the viewport, ignoring
   containers that are meant to scroll horizontally. */
function measureOverflow(page) {
  return page.evaluate(() => {
    const de = document.documentElement, over = [];
    document.querySelectorAll('body *').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && (r.right > de.clientWidth + 1 || r.left < -1)) {
        const cs = getComputedStyle(el);
        if (cs.position !== 'fixed' && !el.closest('.hs-table-wrap, pre, .hs-carousel__track, .hs-vtimeline, .hs-chart__canvas--scroll, [aria-hidden="true"], .hs-skip, math'))
          over.push(el.tagName.toLowerCase() + (el.classList.length ? '.' + [...el.classList].join('.') : '') + ' right=' + Math.round(r.right));
      }
    });
    return { scrollWidth: de.scrollWidth, clientWidth: de.clientWidth, height: de.scrollHeight, elements: over.length, sample: over.slice(0, 5) };
  });
}

function checks(page) {
  return page.evaluate(() => {
    const q = s => [...document.querySelectorAll(s)];
    const triggers = q('.hs-thumb, [data-hs-lightbox]');
    return {
      title: document.title,
      h1: q('h1').length,
      img: q('img').length,
      imgNoAlt: q('img:not([alt])').length,
      lightboxTriggers: triggers.length,
      lightboxOrphans: triggers.filter(t => !t.closest('[data-hs~="lightbox"]')).length,
      hsElements: q('[data-hs]').length,
      hsReady: q('[data-hs-ready]').length,
      hsBooted: !!(window.HtmlStyle && document.documentElement.classList.contains('hs-js')),
    };
  });
}

/* Template traits that skills/html-style/references/design/philosophy.md §7 rules out, counted on visible text:
   tracked all-caps labels, "A · B · C" meta strings, mono for small non-code labels,
   arrows appended to link/button text. */
function traits(page) {
  return page.evaluate(() => {
    const CODE = 'code, pre, kbd, samp, .hs-code, .hs-terminal, .hs-tree, .hs-api__sig, .hs-algorithm, script, style, math';
    const els = new Set();
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    let node;
    while ((node = walker.nextNode())) {
      const el = node.parentElement;
      if (!el || !node.textContent.trim() || el.closest('svg, [aria-hidden="true"], .hs-visually-hidden, template, noscript')) continue;
      const r = el.getBoundingClientRect();
      if (r.width && r.height && getComputedStyle(el).visibility !== 'hidden') els.add(el);
    }
    const out = { capsLabels: 0, dotMeta: 0, monoSmall: 0, arrowLinks: 0, textElements: els.size, monoClasses: {}, examples: { caps: [], dots: [], mono: [], arrows: [] } };
    const note = (k, t) => { if (out.examples[k].length < 4) out.examples[k].push(t.slice(0, 48)); };
    els.forEach(el => {
      const cs = getComputedStyle(el), fs = parseFloat(cs.fontSize), ls = parseFloat(cs.letterSpacing) || 0;
      const txt = [...el.childNodes].filter(c => c.nodeType === 3).map(c => c.textContent).join(' ').replace(/\s+/g, ' ').trim();
      if (!txt || el.closest(CODE)) return;
      const latin = txt.replace(/[^A-Za-z]/g, '');
      const upper = cs.textTransform === 'uppercase' || latin === latin.toUpperCase();
      if (latin.length >= 3 && upper && ls >= 0.04 * fs) { out.capsLabels++; note('caps', txt); }
      if (/\S\s+[·•]\s+\S/.test(txt)) { out.dotMeta++; note('dots', txt); }
      if (/mono/i.test(cs.fontFamily.split(',')[0]) && fs < 14) { out.monoSmall++; note('mono', txt); const k = el.classList.length ? '.' + [...el.classList].join('.') : el.tagName.toLowerCase(); out.monoClasses[k] = (out.monoClasses[k] || 0) + 1; }
    });
    document.querySelectorAll('a, button').forEach(a => { const t = a.textContent.trim(); if (/(→|->)$/.test(t)) { out.arrowLinks++; note('arrows', t); } });
    return out;
  });
}

async function axe(page) {
  const r = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
  return {
    violations: r.violations.length,
    nodes: r.violations.reduce((a, v) => a + v.nodes.length, 0),
    rules: r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length })),
    incomplete: r.incomplete.length,
  };
}

async function boxes(page, map) {
  return page.evaluate(m => {
    const out = {}, W = innerWidth, H = innerHeight;
    Object.entries(m).forEach(([k, sel]) => {
      const el = document.querySelector(sel);
      if (!el) return;
      const r = el.getBoundingClientRect();
      out[k] = { x: +(r.left / W * 100).toFixed(2), y: +(r.top / H * 100).toFixed(2), w: +(r.width / W * 100).toFixed(2), h: +(r.height / H * 100).toFixed(2) };
    });
    return out;
  }, map);
}

async function shot(page, name, maxW) {
  const png = path.join(PNG, name + '.png');
  await page.screenshot({ path: png });
  const info = toWebp(png, path.join(MEDIA, name + '.webp'), maxW);
  return { file: 'media/' + name + '.webp', ...info };
}

async function visit(browser, url, viewport, scheme) {
  const ctx = await browser.newContext({ viewport, colorScheme: scheme, reducedMotion: 'no-preference' });
  const page = await ctx.newPage();
  const log = listen(page);
  await page.goto(url);
  await settle(page);
  return { ctx, page, log };
}

/* Freeze the page's own console log before axe runs: axe preloads stylesheets with
   XHR, which file:// blocks, and that noise belongs to the measuring tool, not the page. */
function freeze(log) { return { errors: log.errors.slice(), warnings: log.warnings.slice(), failed: log.failed.slice() }; }

(async () => {
  const startedAt = isoNow();
  const all = pages();
  const todo = only.length ? all.filter(s => only.includes(s)) : all;
  const prev = fs.existsSync(OUT) ? JSON.parse(fs.readFileSync(OUT, 'utf8')) : null;
  const browser = await chromium.launch();
  const result = {
    captured_at: startedAt,
    tool: { chromium: browser.version(), playwright: hsRequire('playwright/package.json').version, axe_core: hsRequire('axe-core/package.json').version, axe_tags: AXE_TAGS },
    viewports: { desktop: DESKTOP, mobile: MOBILE }, settle_ms: SETTLE_MS, webp_quality: WEBP_Q,
    pages: {}, media: {},
  };
  if (prev && only.length) { result.pages = prev.pages || {}; result.media = prev.media || {}; }

  for (const slug of todo) {
    const url = 'file://' + path.join(ROOT, 'examples', slug, 'index.html');
    const rec = { slug, captured_at: isoNow() };
    process.stdout.write(`· ${slug} `);

    let v = await visit(browser, url, DESKTOP, 'light');
    rec.overflow = { 1440: await measureOverflow(v.page) };
    rec.checks = await checks(v.page);
    rec.traits = await traits(v.page);
    if (BOXES[slug]) rec.boxes = await boxes(v.page, BOXES[slug]);
    result.media[`${slug}-1440`] = await shot(v.page, `${slug}-1440`, 1440);
    rec.console = { 1440: freeze(v.log) };
    rec.axe = { light: await axe(v.page) };
    if (LIT.includes(slug) && await v.page.locator('.hs-plate--lit').count()) {
      // a tall viewport so the whole plate is painted in place (sticky columns would clip it)
      await v.page.setViewportSize({ width: DESKTOP.width, height: 1800 });
      await v.page.evaluate(() => window.scrollTo(0, 0));
      await v.page.waitForTimeout(400);
      const plate = v.page.locator('.hs-plate--lit').first();
      const png = path.join(PNG, `${slug}-lit.png`);
      await plate.screenshot({ path: png });
      const title = await plate.evaluate(el => { const t = el.querySelector('.hs-plate__title'); return t ? t.textContent.trim() : ''; });
      result.media[`${slug}-lit`] = { file: `media/${slug}-lit.webp`, plate_title: title, ...toWebp(png, path.join(MEDIA, `${slug}-lit.webp`), 720) };
    }
    await v.ctx.close();
    process.stdout.write('L ');

    v = await visit(browser, url, DESKTOP, 'dark');
    rec.overflow.dark = await measureOverflow(v.page);
    if (DARK.includes(slug)) result.media[`${slug}-1440-dark`] = await shot(v.page, `${slug}-1440-dark`, 1440);
    rec.console.dark = freeze(v.log);
    rec.axe.dark = await axe(v.page);
    await v.ctx.close();
    process.stdout.write('D ');

    v = await visit(browser, url, MOBILE, 'light');
    rec.overflow[390] = await measureOverflow(v.page);
    result.media[`${slug}-390`] = await shot(v.page, `${slug}-390`, 390);
    rec.console[390] = freeze(v.log);
    await v.ctx.close();
    process.stdout.write('M\n');

    result.pages[slug] = rec;
  }


  await browser.close();
  fs.rmSync(PNG, { recursive: true, force: true });
  result.finished_at = isoNow();
  if (!only.length) {   // a full run owns the folder: drop images it no longer produces
    const keep = new Set(Object.values(result.media).map(m => path.basename(m.file)));
    fs.readdirSync(MEDIA).filter(f => f.endsWith('.webp') && !keep.has(f)).forEach(f => fs.unlinkSync(path.join(MEDIA, f)));
  }
  const files = fs.readdirSync(MEDIA).filter(f => f.endsWith('.webp'));
  result.media_total_bytes = files.reduce((a, f) => a + fs.statSync(path.join(MEDIA, f)).size, 0);
  fs.writeFileSync(OUT, JSON.stringify(result, null, 1) + '\n');
  console.log(`wrote measure.json — ${Object.keys(result.pages).length} pages, media ${(result.media_total_bytes / 1024).toFixed(0)} KB in ${files.length} files`);
})().catch(e => { console.error(e); process.exit(1); });
