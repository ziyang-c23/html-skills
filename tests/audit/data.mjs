// html-style audit · data group (loaded by tests/audit.mjs; see its header for what each group asserts).
/* eslint-disable no-unused-vars */

const DEGENERATE = {
  'constant series': { type: 'line', series: [{ id: 'a', values: [1, 2, 3, 4].map((x) => ({ x, y: 5 })) }] },
  'all zero': { type: 'line', series: [{ id: 'a', values: [1, 2, 3].map((x) => ({ x, y: 0 })) }] },
  'one point': { type: 'line', series: [{ id: 'a', values: [{ x: 3, y: 7 }] }] },
  'no values': { type: 'line', series: [{ id: 'a', values: [] }] },
  'no series': { type: 'line', series: [] },
  'null / undefined / NaN gaps': { type: 'line', series: [{ id: 'a', values: [{ x: 1, y: 1 }, { x: 2, y: null }, { x: 3, y: 3 }, { x: 4 }, { x: 5, y: 'NaN' }, { x: 6, y: 2 }] }] },
  'area with a gap': { type: 'line', series: [{ id: 'a', area: true, values: [{ x: 1, y: 1 }, { x: 2, y: null }, { x: 3, y: 3 }, { x: 4, y: 2 }] }] },
  'constant band': { type: 'line', series: [{ id: 'a', band: true, values: [1, 2].map((x) => ({ x, y: 1, y0: 1, y1: 1 })) }] },
  'scatter, one point at 0': { type: 'scatter', series: [{ id: 'a', values: [{ x: 0, y: 0 }] }] },
  'scatter with ±Infinity': { type: 'scatter', series: [{ id: 'a', values: [{ x: 1, y: 1 }, { x: 2, y: 'Infinity' }, { x: 3, y: '-Infinity' }] }] },
  'bars all zero': { type: 'bar', series: [{ id: 'a', labels: true, values: ['a', 'b'].map((x) => ({ x, y: 0 })) }] },
  'bars with missing y': { type: 'bar', series: [{ id: 'a', labels: true, values: [{ x: 'a', y: 2 }, { x: 'b' }, { x: 'c', y: null }] }] },
  'stacked zeros': { type: 'bar', stacked: true, series: [{ id: 'a', labels: true, values: [{ x: 'a', y: 0 }] }, { id: 'b', labels: true, values: [{ x: 'a', y: 0 }] }] },
  '1e-12 … 1e15': { type: 'line', series: [{ id: 'a', values: [{ x: 0, y: 1e-12 }, { x: 1, y: 1e15 }] }] },
  'span 1e-10 at 1e6': { type: 'line', series: [{ id: 'a', values: [{ x: 0, y: 1e6 }, { x: 1, y: 1e6 + 1e-10 }] }] },
  'span 1e-15 at 1': { type: 'line', series: [{ id: 'a', values: [{ x: 0, y: 1 }, { x: 1, y: 1 + 1e-15 }] }] },
  'x span 1e-7 at 1e9': { type: 'line', series: [{ id: 'a', values: [{ x: 1e9, y: 1 }, { x: 1e9 + 1e-7, y: 2 }] }] },
  'explicit domain [2, 2]': { type: 'line', y: { domain: [2, 2] }, series: [{ id: 'a', values: [{ x: 0, y: 2 }, { x: 1, y: 2 }] }] },
  'heatmap constant': { type: 'heatmap', heat: { rows: ['r1', 'r2'], cols: ['c1', 'c2'], values: [[3, 3], [3, 3]] } },
  'heatmap null and Infinity': { type: 'heatmap', heat: { rows: ['r1'], cols: ['c1', 'c2', 'c3'], values: [[1, null, 'Infinity']] } },
  'heatmap empty': { type: 'heatmap', heat: { rows: [], cols: [], values: [] } },
};
export default async function run(T) {
  const { ROOT, OUT, PAGES, open, check, sleep, browser, pageErrors, url } = T;
  const { ctx, pg } = await open(PAGES['motion-lab']);
  for (const [name, spec] of Object.entries(DEGENERATE)) {
    const before = pageErrors.length;
    const r = await Promise.race([
      pg.evaluate(async ([name, spec]) => {
        const HS = window.HtmlStyle;
        const num = (v) => (v === 'Infinity' ? Infinity : v === '-Infinity' ? -Infinity : v === 'NaN' ? NaN : v);
        const revive = (s) => JSON.parse(JSON.stringify(s), (k, v) => (['x', 'y', 'y0', 'y1'].includes(k) ? num(v) : v));
        const make = () => { const fig = document.createElement('figure'); fig.className = 'hs-chart'; const host = document.createElement('div'); fig.appendChild(host); document.querySelector('main').appendChild(fig); return [fig, host]; };
        const scan = (fig) => {
          const bad = [];
          for (const n of fig.querySelectorAll('svg *')) for (const a of n.attributes) if (/NaN|Infinity/.test(a.value)) bad.push(`${n.tagName}@${a.name}`);
          for (const td of fig.querySelectorAll('td')) if (/NaN|undefined|Infinity/.test(td.textContent)) bad.push('td ' + td.textContent);
          return bad;
        };
        const s = revive(spec);
        if (s.heat) s.heat.values = s.heat.values.map((row) => row.map(num));
        s.title = name;
        // first draw
        let [fig, host] = make(), bad = [];
        try { HS.chart(host, s); bad = scan(fig); } catch (e) { bad = ['throw ' + e.message]; }
        fig.remove();
        // animated update from ordinary data into the degenerate input
        [fig, host] = make();
        const base = s.type === 'heatmap' ? { type: 'heatmap', heat: { rows: ['a', 'b'], cols: ['x', 'y'], values: [[1, 2], [3, 4]] } }
          : s.type === 'bar' ? { type: 'bar', stacked: !!s.stacked, series: [{ id: 'a', labels: true, values: [{ x: 'a', y: 3 }, { x: 'b', y: 5 }] }] }
            : { type: s.type, series: [{ id: 'a', values: [{ x: 1, y: 2 }, { x: 2, y: 4 }, { x: 3, y: 3 }] }] };
        let mid = [], end = [];
        try {
          const c = HS.chart(host, Object.assign({ title: 'base' }, base));
          c.update(s);
          await new Promise((r) => setTimeout(r, 120)); mid = scan(fig);
          await new Promise((r) => setTimeout(r, 900)); end = scan(fig);
        } catch (e) { end = ['throw ' + e.message]; }
        fig.remove();
        return { bad, mid, end };
      }, [name, spec]),
      sleep(5000).then(() => ({ hang: true })),
    ]);
    if (r.hang) { check(false, `chart · ${name}`, 'no result within 5 s (hang)'); break; }
    const errs = pageErrors.length - before;
    check(!r.bad.length && !r.mid.length && !r.end.length && !errs, `chart · ${name}: draw and animated update stay finite`,
      [...r.bad, ...r.mid.map((x) => 'mid ' + x), ...r.end.map((x) => 'end ' + x), errs ? `${errs} console error(s)` : ''].filter(Boolean).join('; '));
  }
  await ctx.close();
}
