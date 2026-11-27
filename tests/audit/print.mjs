// html-style audit · print group (loaded by tests/audit.mjs; see its header for what each group asserts).
/* eslint-disable no-unused-vars */
import fs from 'node:fs';
import path from 'node:path';

const pdfPages = (buf) => { const m = [...buf.toString('latin1').matchAll(/\/Type\s*\/Pages\b[^>]*?\/Count\s+(\d+)/g)].map((x) => +x[1]); return m.length ? Math.max(...m) : 0; };
export default async function run(T) {
  const { ROOT, OUT, PAGES, open, check, sleep, browser, pageErrors, url } = T;
  const overlays = [
    ['lightbox', PAGES.review, async (pg) => { const t = pg.locator('.hs-thumb').first(); await t.scrollIntoViewIfNeeded(); await t.click(); }],
    ['modal dialog', PAGES['interaction-lab'], async (pg) => { await pg.locator('[data-hs-open="#dlg-rename"]').first().click(); }],
    ['drawer', PAGES['interaction-lab'], async (pg) => { await pg.locator('[data-hs-open="#toc-drawer"]').first().click(); }],
    ['command menu', PAGES.essay, async (pg) => { await pg.keyboard.press('Control+k'); }],
    ['footnote preview', PAGES.stress, async (pg) => { const n = pg.locator('a.hs-noteref').first(); await n.scrollIntoViewIfNeeded(); await n.click(); }],
  ];
  const plain = {};
  for (const [name, rel, openIt] of overlays) {
    if (!(rel in plain)) {
      const { ctx, pg } = await open(rel);
      plain[rel] = pdfPages(await pg.pdf({ preferCSSPageSize: true, printBackground: true }));
      await ctx.close();
    }
    const { ctx, pg } = await open(rel);
    await openIt(pg); await sleep(600);
    const opened = await pg.evaluate(() => document.querySelectorAll(':modal, :popover-open').length);
    const pdf = await pg.pdf({ preferCSSPageSize: true, printBackground: true });
    fs.writeFileSync(path.join(OUT, `print-${name.replace(/\s+/g, '-')}.pdf`), pdf);
    await pg.emulateMedia({ media: 'print' });
    await pg.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
    await sleep(250);
    const shown = await pg.evaluate(() => {
      const vis = (el) => { const cs = getComputedStyle(el), r = el.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
      return [...document.querySelectorAll('dialog, [popover]')].filter(vis).map((d) => d.tagName.toLowerCase() + '.' + ([...d.classList][0] || ''))
        .concat([...document.querySelectorAll('dialog[open]')].filter((d) => getComputedStyle(d, '::backdrop').display !== 'none').map(() => '::backdrop'));
    });
    check(opened > 0 && !shown.length, `print with the ${name} open: no overlay or backdrop on paper`, opened ? shown.join(', ') : 'the overlay did not open');
    check(pdfPages(pdf) === plain[rel], `print with the ${name} open: ${pdfPages(pdf)} PDF pages, same as with nothing open`, `${pdfPages(pdf)} vs ${plain[rel]}`);
    await ctx.close();
  }
  for (const rel of [PAGES.review, PAGES['interaction-lab']]) {
    const { ctx, pg } = await open(rel, { width: 673, height: 950 });
    await pg.emulateMedia({ media: 'print' });
    await pg.evaluate(() => window.dispatchEvent(new Event('beforeprint')));
    await sleep(250);
    const tracks = await pg.evaluate(() => [...document.querySelectorAll('.hs-carousel__track, .hs-vtimeline')].map((t) => {
      const r = t.getBoundingClientRect(), kids = [...t.children];
      return { kind: t.className.split(' ')[0], items: kids.length, cut: kids.filter((k) => { const b = k.getBoundingClientRect(); return b.width === 0 || b.right > r.right + 1 || b.left < r.left - 1; }).length, scrolls: t.scrollWidth > t.clientWidth + 1 };
    }));
    for (const t of tracks) check(!t.cut && !t.scrolls, `print ${path.basename(path.dirname(rel))}: ${t.kind} prints all ${t.items} items uncut`, `${t.cut} cut, scrolls ${t.scrolls}`);
    if (!tracks.length) check(false, `print ${rel}: expected a carousel or timeline`, 'none found');
    await ctx.close();
  }
}
