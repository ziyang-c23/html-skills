// html-style · examples/motion-lab/record.mjs
// Records the screen video shown under the bubble-sort playback instrument of this page, so the
// clip is a real recording of the page itself, made by this script, and can be made again:
//   media/sort-playback.webm   VP9 WebM, 960 × 540, no audio: the instrument played once at 2×
//   media/sort-playback.webp   poster: one frame of that video (PNG from ffmpeg → WebP with Pillow)
//   media/sort-playback.vtt    captions: the page's own storyboard text, one cue per pass, timed
//                              by the instrument's hs:frame events during the recording
// How: Playwright opens index.html at 960 × 540 (light scheme, full motion) with recordVideo on,
// scrolls the instrument just under the sticky header, sets the speed to 2× and clicks 播放 the
// way a reader would, waits until the playback stops by itself and closes the page. Playwright's
// own ffmpeg build then cuts the clip from shortly before the click to shortly after the last
// frame and re-encodes it; a frame of the cut clip becomes the poster. Nothing on the page is
// staged or edited.
//
//   node examples/motion-lab/record.mjs    from the repository root, after `(cd skills/html-style && npm ci
//                                          && npx playwright install chromium)`; needs python3 with Pillow
// FFMPEG=<path> overrides the ffmpeg lookup (Playwright's browser cache, then ffmpeg on PATH).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..');
const { chromium } = createRequire(path.join(REPO, 'skills', 'html-style', 'package.json'))('playwright');
const MEDIA = path.join(HERE, 'media');
const NAME = 'sort-playback';
const SIZE = { width: 960, height: 540 };
const LEAD_MS = 500;      // kept before the click
const HOLD_MS = 800;      // kept after the last frame appears
const MAX_S = 8;          // the clip never runs longer
const CRF = 38;           // VP9 constant quality (lower = larger file)
const WEBP_Q = 80;

function findFfmpeg() {
  if (process.env.FFMPEG) return process.env.FFMPEG;
  const roots = [process.env.PLAYWRIGHT_BROWSERS_PATH, path.join(os.homedir(), '.cache', 'ms-playwright'),
    path.join(os.homedir(), 'Library', 'Caches', 'ms-playwright'), process.env.LOCALAPPDATA && path.join(process.env.LOCALAPPDATA, 'ms-playwright')];
  for (const root of roots.filter((r) => r && fs.existsSync(r))) {
    const dirs = fs.readdirSync(root).filter((d) => /^ffmpeg[-_]\d+$/.test(d)).sort().reverse();
    for (const d of dirs) for (const f of ['ffmpeg-linux', 'ffmpeg-mac', 'ffmpeg-win64.exe', 'ffmpeg.exe', 'ffmpeg']) {
      if (fs.existsSync(path.join(root, d, f))) return path.join(root, d, f);
    }
  }
  return 'ffmpeg';
}
const ffmpeg = (args) => execFileSync(findFfmpeg(), ['-hide_banner', '-loglevel', 'error', '-y', ...args], { stdio: ['ignore', 'inherit', 'inherit'] });
const sec = (ms) => (Math.max(0, ms) / 1000).toFixed(3);
const vttTime = (ms) => { const t = Math.max(0, Math.round(ms)), h = Math.floor(t / 3600000), m = Math.floor(t / 60000) % 60, s = Math.floor(t / 1000) % 60; return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}.${String(t % 1000).padStart(3, '0')}`; };

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'html-style-record-'));
fs.mkdirSync(MEDIA, { recursive: true });
const browser = await chromium.launch();
let raw, rec;
try {
  const ctx = await browser.newContext({ viewport: SIZE, deviceScaleFactor: 1, colorScheme: 'light', reducedMotion: 'no-preference', recordVideo: { dir: tmp, size: SIZE } });
  const page = await ctx.newPage();
  const t0 = Date.now(); // the recording starts with the page
  await page.goto(pathToFileURL(path.join(HERE, 'index.html')).href, { waitUntil: 'load' });
  await page.evaluate(() => document.fonts.ready);
  // the instrument's plate just under the sticky header
  await page.evaluate(() => {
    const plate = document.querySelector('#bench-sort .lab-live'), head = document.querySelector('.hs-header');
    window.scrollTo(0, plate.getBoundingClientRect().top + window.scrollY - (head ? head.getBoundingClientRect().bottom : 0) - 16);
  });
  await page.selectOption('#lab-sort [data-hs-speed]', '2');
  // every frame the instrument shows, with the page's own text for it
  await page.evaluate(() => {
    window.__frames = [];
    document.getElementById('lab-sort').addEventListener('hs:frame', (ev) => {
      window.__frames.push({ index: ev.detail.index, playing: ev.detail.playing, t: Date.now(), text: document.getElementById('lab-sort-desc').textContent });
    });
  });
  await page.waitForTimeout(1200);
  const tClick = Date.now();
  await page.click('#lab-sort [data-hs-play]');
  await page.waitForFunction(() => !document.getElementById('lab-sort').hasAttribute('data-playing'), null, { timeout: 30000 });
  await page.waitForTimeout(HOLD_MS + 400);
  rec = await page.evaluate(() => ({
    frames: window.__frames,
    story: [...document.querySelectorAll('#sort-storyboard .hs-storyboard > li > span')].map((s) => s.textContent.trim()),
    stops: document.querySelector('#sort-storyboard figcaption').textContent.trim(),
  }));
  rec.t0 = t0; rec.tClick = tClick;
  await ctx.close();
  raw = await page.video().path();
} finally {
  await browser.close();
}

// ---- cut and encode -------------------------------------------------------------------------
const shown = rec.frames.filter((f) => f.t >= rec.tClick);
const last = shown.find((f) => /完成/.test(f.text)) || shown[shown.length - 1];
const startMs = rec.tClick - LEAD_MS - rec.t0;                     // in the raw recording
const durMs = Math.min(MAX_S * 1000, last.t + HOLD_MS - (rec.tClick - LEAD_MS));
const webm = path.join(MEDIA, NAME + '.webm');
ffmpeg(['-ss', sec(startMs), '-i', raw, '-t', sec(durMs), '-an', '-c:v', 'libvpx-vp9', '-b:v', '0', '-crf', String(CRF),
  '-deadline', 'good', '-cpu-used', '2', '-g', '50', '-pix_fmt', 'yuv420p', webm]);

// ---- captions: one cue per pass, the storyboard's words ---------------------------------------
const clip = (t) => t - (rec.tClick - LEAD_MS);                    // page time → clip time
const passOf = (f) => { const m = f.text.match(/第 (\d+) 趟/); return /完成/.test(f.text) ? 'done' : m ? +m[1] : 0; };
const groups = [];
for (const f of [rec.frames.filter((x) => x.t < rec.tClick).pop() || shown[0], ...shown.filter((f) => f.index > 0)]) {
  const p = passOf(f);
  if (!groups.length || groups[groups.length - 1].pass !== p) groups.push({ pass: p, t: f === shown[0] ? rec.tClick : f.t });
}
groups[0].t = rec.tClick - LEAD_MS;
const lastPass = Math.max(...groups.filter((g) => typeof g.pass === 'number').map((g) => g.pass));
const after = (p) => rec.story.find((s) => s.startsWith(`第 ${p} 趟后`));
const cueText = (g) => {
  if (g.pass === 0) return rec.story[0] + '（2× 速度播放）';
  if (g.pass === 'done') return rec.story[rec.story.length - 1];
  if (after(g.pass)) return `第 ${g.pass} 趟：把剩余部分里最大的数送到末尾\n${after(g.pass)}`;
  return `第 ${g.pass} 趟：` + (rec.stops.match(/第 \d+ 趟没有发生交换，算法据此停止/) || ['没有发生交换'])[0].replace(/^第 \d+ 趟/, '');
};
const cues = groups.map((g, i) => ({ from: clip(g.t), to: i + 1 < groups.length ? clip(groups[i + 1].t) : durMs, text: cueText(g) }));
fs.writeFileSync(path.join(MEDIA, NAME + '.vtt'), 'WEBVTT\n\n' + cues.map((c, i) => `${i + 1}\n${vttTime(c.from)} --> ${vttTime(c.to)}\n${c.text}\n`).join('\n'));

// ---- poster: a frame of the clip, early in the last pass (sorted bars, a pair being compared) ---
const pf = shown.find((f) => passOf(f) === lastPass);
const png = path.join(tmp, 'poster.png');
ffmpeg(['-ss', sec(clip(pf.t) + 150), '-i', webm, '-frames:v', '1', png]);
const info = JSON.parse(execFileSync('python3', ['-c', [
  'import sys, json, os', 'from PIL import Image',
  'im = Image.open(sys.argv[1]).convert("RGB")', 'im.save(sys.argv[2], "WEBP", quality=int(sys.argv[3]), method=6)',
  'print(json.dumps({"width": im.width, "height": im.height, "bytes": os.path.getsize(sys.argv[2])}))'].join('\n'),
  png, path.join(MEDIA, NAME + '.webp'), String(WEBP_Q)]).toString());
fs.rmSync(tmp, { recursive: true, force: true });

console.log(`${NAME}.webm  ${(durMs / 1000).toFixed(2)} s, ${fs.statSync(webm).size} bytes (cut from ${(startMs / 1000).toFixed(2)} s of the raw recording)`);
console.log(`${NAME}.webp  ${info.width} × ${info.height}, ${info.bytes} bytes (frame at ${((clip(pf.t) + 150) / 1000).toFixed(2)} s)`);
console.log(`${NAME}.vtt   ${cues.length} cues`);
console.log(`frames seen: ${rec.frames.length} (${shown.length} after the click), last at ${((last.t - rec.tClick) / 1000).toFixed(2)} s after the click`);
