// html-style audit · export group (loaded by tests/audit.mjs; see its header for what each group asserts).
/* eslint-disable no-unused-vars */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';

export default async function run(T) {
  const { ROOT, HS_ROOT, OUT, PAGES, open, check, sleep, browser, pageErrors, url } = T;
  const dir = path.join(OUT, 'export');
  fs.mkdirSync(dir, { recursive: true });
  const jobs = Object.entries(PAGES).map(([slug, rel]) => [slug, rel, []]).concat([['essay (--no-fonts)', PAGES.essay, ['--no-fonts']]]);
  const probe = async (file, single) => {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
    const pg = await ctx.newPage();
    const log = { errors: 0, external: 0, fileReqs: 0 };
    pg.on('console', (m) => { if (m.type() === 'error') log.errors++; });
    pg.on('pageerror', () => log.errors++);
    const self = pathToFileURL(file).href;
    await ctx.route('**/*', (r) => {
      const u = r.request().url();
      if (u.startsWith('data:') || u.startsWith('blob:')) return r.continue();
      if (u.split('#')[0] === self) return r.continue();
      if (u.startsWith('file:')) { log.fileReqs++; return single ? r.abort() : r.continue(); }
      log.external++; return r.abort();
    });
    await pg.goto(self, { waitUntil: 'load' });
    await pg.evaluate(() => document.fonts.ready);
    await sleep(800);
    const s = await pg.evaluate(() => ({
      boot: !!window.HtmlStyle && document.documentElement.classList.contains('hs-js'),
      mounted: document.querySelectorAll('[data-hs-ready]').length,
      fonts: [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family).sort().join(','),
      height: document.documentElement.scrollHeight,
      broken: [...document.images].filter((i) => i.complete && i.naturalWidth === 0).length,
    }));
    await pg.keyboard.press('ControlOrMeta+k'); await sleep(350);
    s.cmdk = await pg.evaluate(() => !!document.querySelector('dialog.hs-command[open]'));
    await ctx.close();
    return { ...s, ...log };
  };
  for (const [slug, rel, flags] of jobs) {
    const outFile = path.join(dir, slug.replace(/[^\w-]+/g, '_') + '.html');
    try { execFileSync('python3', [path.join(HS_ROOT, 'scripts', 'export.py'), path.join(ROOT, rel), outFile, ...flags], { stdio: 'pipe' }); }
    catch (e) { check(false, `export ${slug}`, (e.stderr || e.message).toString().trim().split('\n').slice(-1)[0]); continue; }
    const a = await probe(path.join(ROOT, rel), false), b = await probe(outFile, true);
    const fontsOk = flags.includes('--no-fonts') ? !/Outfit|Newsreader|JetBrains/.test(b.fonts) : b.fonts === a.fonts;
    const heightOk = flags.includes('--no-fonts') ? true : b.height === a.height;
    check(!b.errors && !b.external && !b.fileReqs && b.boot && b.mounted === a.mounted && fontsOk && heightOk && !b.broken && b.cmdk,
      `export ${slug}: offline single file (${Math.round(fs.statSync(outFile).size / 1024)} KB) behaves like the page`,
      JSON.stringify({ errors: b.errors, external: b.external, fileReqs: b.fileReqs, boot: b.boot, mounted: `${b.mounted}/${a.mounted}`, fonts: fontsOk, height: `${b.height}/${a.height}`, broken: b.broken, cmdk: b.cmdk }));
  }
}
