'use strict';
/* examples/hub/capture.cjs — the one screenshot the hub cannot reuse.

   examples/review/capture.cjs screenshots every example page except review itself (it would
   measure itself), so the hub's entry for review needs its own first-screen image. Same viewport,
   theme, settle time and WebP quality as review/capture.cjs, so the eight images match.

   Run from the repository root (after `(cd skills/html-style && npm ci && npx playwright install chromium)`):
     node examples/hub/capture.cjs
   Writes
     examples/hub/media/review-1440.webp   first viewport of examples/review/index.html, 1440×900, light
     examples/hub/media.json               size, bytes, capture time and browser version of that image
   The PNG goes to a temporary directory (os.tmpdir()) and is converted to WebP with Python Pillow;
   nothing but media/ and media.json is written inside the repository.
   Nothing on the hub page prints these values; build.py only uses width/height for the <img>. */

const path = require('path');
const fs = require('fs');
const cp = require('child_process');
const os = require('os');
const { createRequire } = require('module');

const HERE = __dirname;
const ROOT = path.resolve(HERE, '..', '..');
const hsRequire = createRequire(path.join(ROOT, 'skills', 'html-style', 'package.json'));
const { chromium } = hsRequire('playwright');
const MEDIA = path.join(HERE, 'media');
const VIEWPORT = { width: 1440, height: 900 };
const SETTLE_MS = 1200;   // as review/capture.cjs
const WEBP_Q = 72;        // as review/capture.cjs

function isoNow() {
  const d = new Date(), off = -d.getTimezoneOffset(), sign = off >= 0 ? '+' : '-';
  const pad = n => String(Math.abs(n)).padStart(2, '0');
  const local = new Date(d.getTime() + off * 60000).toISOString().slice(0, 19);
  return `${local}${sign}${pad(Math.trunc(off / 60))}:${pad(off % 60)}`;
}

function toWebp(png, webp) {
  const buf = fs.readFileSync(png);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  try {
    cp.execFileSync('cwebp', ['-q', String(WEBP_Q), '-m', '6', '-quiet', png, '-o', webp]);
    return { bytes: fs.statSync(webp).size, width: w, height: h };
  } catch (e) {
    if (e.code !== 'ENOENT') throw e;
  }
  const code = [
    'import sys, json, os', 'from PIL import Image',
    'src, dst, q = sys.argv[1], sys.argv[2], int(sys.argv[3])',
    'im = Image.open(src).convert("RGB")',
    'im.save(dst, "WEBP", quality=q, method=6)',
    'print(json.dumps({"bytes": os.path.getsize(dst), "width": im.width, "height": im.height}))',
  ].join('\n');
  return JSON.parse(cp.execFileSync('python3', ['-c', code, png, webp, String(WEBP_Q)]).toString());
}

(async () => {
  fs.mkdirSync(MEDIA, { recursive: true });
  const PNG = fs.mkdtempSync(path.join(os.tmpdir(), 'html-style-hub-'));
  const browser = await chromium.launch();
  try {
    const ctx = await browser.newContext({ viewport: VIEWPORT, colorScheme: 'light', reducedMotion: 'no-preference' });
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(String(e.message)));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await page.goto('file://' + path.join(ROOT, 'examples', 'review', 'index.html'));
    await page.evaluate(() => document.fonts && document.fonts.ready);
    await page.waitForTimeout(SETTLE_MS);
    const png = path.join(PNG, 'review-1440.png');
    await page.screenshot({ path: png });
    const info = toWebp(png, path.join(MEDIA, 'review-1440.webp'));
    const out = {
      file: 'media/review-1440.webp', page: 'examples/review/index.html', ...info,
      viewport: VIEWPORT, scheme: 'light', settle_ms: SETTLE_MS, webp_quality: WEBP_Q,
      captured_at: isoNow(), chromium: browser.version(), playwright: hsRequire('playwright/package.json').version,
      page_errors: errors,
    };
    fs.writeFileSync(path.join(HERE, 'media.json'), JSON.stringify(out, null, 1) + '\n');
    console.log(`wrote media/review-1440.webp (${info.width}×${info.height}, ${(info.bytes / 1024).toFixed(1)} KB); page errors: ${errors.length}`);
    await ctx.close();
  } finally {
    await browser.close();
    fs.rmSync(PNG, { recursive: true, force: true });
  }
})().catch(e => { console.error(e); process.exit(1); });
