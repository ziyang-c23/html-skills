// html-style audit · dismiss group (loaded by tests/audit.mjs; see its header for what each group asserts).
/* eslint-disable no-unused-vars */

export default async function run(T) {
  const { ROOT, OUT, PAGES, open, check, sleep, browser, pageErrors, url } = T;
  const LB = [PAGES.review, async (pg) => { const t = pg.locator('.hs-thumb').first(); await t.scrollIntoViewIfNeeded(); await t.click(); }, 'dialog.hs-lightbox'];
  const DR = [PAGES['interaction-lab'], async (pg) => { await pg.locator('[data-hs-open="#toc-drawer"]').first().click(); }, 'dialog.hs-drawer'];
  const CM = [PAGES.essay, async (pg) => { await pg.keyboard.press('Control+k'); }, 'dialog.hs-command'];
  const drag = async (pg, from, to) => { await pg.mouse.move(...from); await pg.mouse.down(); await pg.mouse.move(...to, { steps: 10 }); await pg.mouse.up(); };
  const mid = (r) => [r.x + r.width / 2, r.y + r.height / 2];
  const cases = [
    ['lightbox: pan a zoomed image, release on the image', LB, true, async (s) => { await s.pg.keyboard.press('+'); await s.pg.keyboard.press('+'); const [x, y] = mid(s.img); await drag(s.pg, [x, y], [x + 120, y + 60]); }],
    ['lightbox: short drag on the image', LB, true, async (s) => { const [x, y] = mid(s.img); await drag(s.pg, [x, y], [x + 30, y + 10]); }],
    ['lightbox: press on the image, release on the empty stage', LB, true, async (s) => { await drag(s.pg, mid(s.img), [s.stage.x + 6, s.stage.y + s.stage.height - 6]); }],
    ['lightbox: zoomed pan, release on the empty stage', LB, true, async (s) => { await s.pg.keyboard.press('+'); await drag(s.pg, mid(s.img), [s.stage.x + 6, s.stage.y + s.stage.height - 6]); }],
    ['lightbox: press on the image, release on the toolbar', LB, true, async (s) => { await drag(s.pg, mid(s.img), [mid(s.img)[0], s.stage.y - 20]); }],
    ['lightbox: drag across the empty stage', LB, true, async (s) => { const x = s.stage.x + 6, y = s.stage.y + s.stage.height - 6; await drag(s.pg, [x, y], [x + 40, y - 4]); }],
    ['lightbox: swipe to the next image', LB, true, async (s) => { const [x, y] = mid(s.img); await drag(s.pg, [x + 100, y], [x - 100, y]); }],
    ['lightbox: plain click on the image keeps it open', LB, true, async (s) => { await s.pg.mouse.click(...mid(s.img)); }],
    ['lightbox: plain click on the empty stage closes', LB, false, async (s) => { await s.pg.mouse.click(s.stage.x + 6, s.stage.y + s.stage.height - 6); }],
    ['lightbox: Esc closes', LB, false, async (s) => { await s.pg.keyboard.press('Escape'); }],
    ['drawer: press inside, release on the backdrop', DR, true, async (s) => { const r = s.box; await drag(s.pg, [r.x + 40, r.y + 200], [r.x + r.width + 200, r.y + 200]); }],
    ['drawer: plain click on the backdrop closes', DR, false, async (s) => { const r = s.box; await s.pg.mouse.click(r.x + r.width + 200, r.y + 300); }],
    ['drawer: plain click inside keeps it open', DR, true, async (s) => { const r = s.box; await s.pg.mouse.click(r.x + 30, r.y + r.height - 30); }],
    ['command menu: select text in the input, release on the backdrop', CM, true, async (s) => { const r = s.box; await s.pg.keyboard.type('softmax'); await drag(s.pg, [r.x + 60, r.y + 28], [r.x + r.width + 120, r.y + 28]); }],
    ['command menu: plain click on the backdrop closes', CM, false, async (s) => { const r = s.box; await s.pg.mouse.click(r.x + r.width + 120, r.y + r.height + 60); }],
  ];
  for (const [label, [rel, openIt, sel], expectOpen, act] of cases) {
    const { ctx, pg } = await open(rel);
    await openIt(pg); await sleep(700);
    const s = { pg, box: await pg.locator(sel).boundingBox() };
    if (sel === 'dialog.hs-lightbox') { s.img = await pg.locator('.hs-lightbox__stage > *').boundingBox(); s.stage = await pg.locator('.hs-lightbox__stage').boundingBox(); }
    await act(s); await sleep(250);
    const isOpen = await pg.evaluate((q) => !!document.querySelector(q + '[open]'), sel);
    check(isOpen === expectOpen, label, `dialog is ${isOpen ? 'open' : 'closed'}`);
    await ctx.close();
  }
}
