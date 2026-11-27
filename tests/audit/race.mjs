// html-style audit · race group (loaded by tests/audit.mjs; see its header for what each group asserts).
/* eslint-disable no-unused-vars */

export default async function run(T) {
  const { ROOT, OUT, PAGES, open, check, sleep, browser, pageErrors, url } = T;
  // Units: tween and roll interrupted by reduced motion.
  {
    const { ctx, pg } = await open(PAGES['motion-lab']);
    const tw = await pg.evaluate(() => new Promise((res) => {
      const HS = window.HtmlStyle, NS = 'http://www.w3.org/2000/svg', svg = document.createElementNS(NS, 'svg'), r = document.createElementNS(NS, 'rect');
      r.setAttribute('height', '0'); svg.appendChild(r); document.body.appendChild(svg);
      let done = 0;
      HS.tween(r, { height: 100 }, { duration: 2000, done: () => done++ });
      setTimeout(() => { HS.motion.setOverride('reduce'); const at = +r.getAttribute('height'); setTimeout(() => { res({ at, after: +r.getAttribute('height'), done }); HS.motion.setOverride(null); svg.remove(); }, 400); }, 200);
    }));
    check(tw.at === 100 && tw.after === 100 && tw.done === 1, 'HS.tween: reduced motion mid-tween writes the target at once and calls done once', JSON.stringify(tw));
    const rl = await pg.evaluate(() => new Promise((res) => {
      const HS = window.HtmlStyle, el = document.createElement('span'); el.setAttribute('data-value', '0'); document.body.appendChild(el);
      HS.roll(el, 500);
      setTimeout(() => { HS.motion.setOverride('reduce'); const at = el.textContent; setTimeout(() => { res({ at, after: el.textContent }); HS.motion.setOverride(null); el.remove(); }, 1000); }, 60);
    }));
    check(rl.at === '500' && rl.after === '500', 'HS.roll: reduced motion mid-roll shows the final value at once', JSON.stringify(rl));
    await ctx.close();
  }
  // The staged bar-chart transition of the motion lab.
  {
    const { ctx, pg } = await open(PAGES['motion-lab']);
    await pg.locator('#lab-chart').scrollIntoViewIfNeeded();
    const state = () => pg.evaluate(() => ({ h: [...document.querySelectorAll('#lab-chart rect.ch-bar')].map((r) => +(+r.getAttribute('height')).toFixed(2)), ticks: [...document.querySelectorAll('#lab-chart .ch-tick')].map((t) => t.textContent).join(' ') }));
    const pick = (k) => pg.check(`input[name="lab-ds"][value="${k}"]`);
    const settled = {};
    await pg.evaluate(() => window.HtmlStyle.motion.setOverride('reduce'));
    for (const k of ['C', 'B', 'A']) { await pick(k); await sleep(120); settled[k] = JSON.stringify(await state()); }
    await pg.evaluate(() => window.HtmlStyle.motion.setOverride(null)); await sleep(100);
    for (const k of ['C', 'B', 'C', 'A', 'C']) { await pick(k); await sleep(60); }
    await sleep(2200);
    check(JSON.stringify(await state()) === settled.C, 'motion lab chart: five switches 60 ms apart end exactly on the last data set');
    await pick('A'); await sleep(90);
    await pg.evaluate(() => window.HtmlStyle.motion.setOverride('reduce')); await sleep(30);
    const s0 = JSON.stringify(await state()); await sleep(1500); const s1 = JSON.stringify(await state());
    check(s0 === settled.A && s1 === settled.A, 'motion lab chart: reduced motion between the two stages shows the final state at once and nothing moves later', `${s0} → ${s1}`);
    await ctx.close();
  }
  // 3D auto-rotation.
  {
    const { ctx, pg } = await open(PAGES['interaction-lab']);
    const spin = pg.locator('[data-v3="spin"]').first();
    await spin.scrollIntoViewIfNeeded();
    const yaw = () => pg.evaluate(() => (document.querySelector('[data-v3-readout]') || {}).textContent || '');
    const turning = async () => { const a = await yaw(); await sleep(450); return a !== (await yaw()); };
    await spin.click(); await sleep(200);
    check(await turning(), '3D viewer: the reader-started rotation runs');
    await pg.evaluate(() => window.HtmlStyle.motion.setOverride('reduce')); await sleep(100);
    check(!(await turning()), '3D viewer: reduced motion stops it at once');
    await pg.evaluate(() => window.HtmlStyle.motion.setOverride(null)); await sleep(300);
    check(!(await turning()) && (await spin.getAttribute('aria-pressed')) === 'false', '3D viewer: turning motion back on does not restart it');
    await spin.click(); await sleep(200);
    await pg.evaluate(() => window.HtmlStyle.motion.setAmbient(true)); await sleep(100);
    check(!(await turning()), '3D viewer: the global pause stops it');
    await pg.evaluate(() => window.HtmlStyle.motion.setAmbient(false)); await sleep(300);
    check(!(await turning()), '3D viewer: lifting the pause does not restart it');
    await ctx.close();
  }
  // The global pause on every page.
  for (const [slug, rel] of Object.entries(PAGES)) {
    const { ctx, pg } = await open(rel);
    await pg.evaluate(() => window.HtmlStyle && window.HtmlStyle.motion.setAmbient(true)); await sleep(400);
    const loops = await pg.evaluate(() => document.getAnimations().filter((a) => a.playState === 'running' && a.effect && a.effect.getTiming().iterations === Infinity
      && !(a.effect.target && a.effect.target.closest && a.effect.target.closest('[aria-busy="true"]'))).map((a) => (a.animationName || 'animation') + ' on ' + (a.effect.target ? a.effect.target.tagName.toLowerCase() : '?')));
    const redraw = await pg.evaluate(() => new Promise((res) => {
      const cs = [...document.querySelectorAll('canvas')].filter((c) => c.width && c.height && c.getBoundingClientRect().height > 0);
      const snap = () => cs.map((c) => { try { return c.toDataURL(); } catch (e) { return ''; } });
      const a = snap(); setTimeout(() => { const b = snap(); res(cs.filter((c, i) => a[i] !== b[i]).length); }, 500);
    }));
    check(!loops.length && !redraw, `global pause on ${slug}: no looping animation, no canvas redrawing`, `${loops.slice(0, 3).join('; ')}${redraw ? `; ${redraw} canvas(es) redrawing` : ''}`);
    await ctx.close();
  }
}
