// examples/stress/measure.mjs — measure the built stress page (index.html) in headless Chromium
// and write measure.json, which build.py turns into the "实测" columns of the page.
//
// Usage, from the repository root (Node 22.12+):
//     node examples/stress/measure.mjs
// Node resolves `playwright` from skills/html-style/node_modules
// (`(cd skills/html-style && npm ci && npx playwright install chromium)`).
//
// For each condition (1440 / 1280 / 768 / 390 light, 390 dark, and an A4 print approximation)
// it records, per test case ([data-case] boxes): page horizontal overflow, overflow outside the
// case's own box, the box's rendered width, intended scroll containers, clipped content, and the
// case-specific checks below. Console errors and failed/external requests are recorded per page.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO = path.resolve(HERE, '..', '..');
const PAGE = path.join(HERE, 'index.html');
const OUT = path.join(HERE, 'measure.json');
const PDF = path.join(REPO, 'tmp', 'stress', 'print.pdf');
const require = createRequire(path.join(REPO, 'skills', 'html-style', 'package.json'));
const { chromium } = require('playwright');

const CONFIGS = [
  { id: '1440', width: 1440, height: 900, scheme: 'light' },
  { id: '1280', width: 1280, height: 900, scheme: 'light' },
  { id: '768', width: 768, height: 1024, scheme: 'light' },
  { id: '390', width: 390, height: 844, scheme: 'light' },
  { id: '390d', width: 390, height: 844, scheme: 'dark' },
  // A4 is 210 mm wide; print.css uses 16 mm side margins → 178 mm ≈ 673 CSS px printable width.
  { id: 'print', width: 673, height: 950, scheme: 'light', media: 'print' }
];

/* WCAG 2.x relative luminance of an 8-bit sRGB hex colour (used for the colour cross-check). */
function relLum(hex) {
  const lin = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(c => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
}
const ratio = (a, b) => { const x = relLum(a), y = relLum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
const r1 = v => Math.round(v * 10) / 10;

/* ---- In-page: generic measurement of every [data-case] box --------------------------------- */
function measureBoxes() {
  const vw = document.documentElement.clientWidth;
  const ox = el => getComputedStyle(el).overflowX;
  const isScroll = el => { const o = ox(el); return o === 'auto' || o === 'scroll'; };
  const isClip = el => { const o = ox(el); return o === 'hidden' || o === 'clip'; };
  const label = el => el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') +
    ([...el.classList].filter(c => !c.startsWith('st-')).slice(0, 1).map(c => '.' + c).join(''));
  const focusable = el => (el.hasAttribute('tabindex') && el.tabIndex >= 0) ||
    !!el.querySelector('a[href], button, input, select, textarea, [tabindex]:not([tabindex="-1"])');
  const containerOf = (node, box) => {
    for (let p = node.parentElement; p; p = p.parentElement) {
      if (isScroll(p) || isClip(p)) return p;
      if (p === box) return null;
    }
    return null;
  };
  const r1 = v => Math.round(v * 10) / 10;
  const out = {};
  for (const box of document.querySelectorAll('[data-case]')) {
    const cid = box.dataset.case;
    const res = out[cid] || (out[cid] = { boxes: [], pageOverflow: 0 });
    const cs = getComputedStyle(box);
    const br = box.getBoundingClientRect();
    if (cs.display === 'none' || br.width === 0) { res.boxes.push({ label: box.dataset.box, hidden: true }); continue; }
    const L = br.left + parseFloat(cs.borderLeftWidth) + parseFloat(cs.paddingLeft);
    const R = br.right - parseFloat(cs.borderRightWidth) - parseFloat(cs.paddingRight);
    let over = 0, pageOver = 0, worst = '';
    const consider = (rc, what) => {
      if (rc.width <= 0 || rc.height <= 0) return;
      const o = Math.max(0, rc.right - R, L - rc.left);
      if (o > over + 0.05) { over = o; worst = what; }
      pageOver = Math.max(pageOver, rc.right - vw, -rc.left);
    };
    const els = [...box.querySelectorAll('*')];
    const shown = e => e.checkVisibility({ visibilityProperty: true });
    for (const e of els) {
      if (e.closest('.hs-visually-hidden') || !shown(e)) continue;
      const ecs = getComputedStyle(e);
      if (ecs.position === 'fixed') continue;
      if (containerOf(e, box)) continue;
      consider(e.getBoundingClientRect(), label(e));
    }
    const tw = document.createTreeWalker(box, NodeFilter.SHOW_TEXT);
    for (let t; (t = tw.nextNode());) {
      const text = t.textContent.trim();
      if (!text) continue;
      const pe = t.parentElement;
      if (pe.closest('.hs-visually-hidden') || !shown(pe)) continue;
      if (containerOf(t, box)) continue;
      const rg = document.createRange(); rg.selectNodeContents(t);
      for (const rc of rg.getClientRects()) consider(rc, label(pe) + ' 中的文字“' + text.slice(0, 18) + (text.length > 18 ? '…' : '') + '”');
    }
    const scrollers = [], clipped = [];
    for (const e of [box, ...els]) {
      if (!shown(e) || e.closest('.hs-visually-hidden') || e.getBoundingClientRect().width <= 1) continue;
      const dx = e.scrollWidth - e.clientWidth;
      if (dx <= 1) continue;
      if (isScroll(e)) scrollers.push({ label: label(e), overflow: r1(dx), focusable: focusable(e) });
      else if (isClip(e)) clipped.push({ label: label(e), overflow: r1(dx) });
    }
    res.boxes.push({ label: box.dataset.box, width: r1(br.width), overflow: r1(over), pageOverflow: r1(Math.max(0, pageOver)), worst: over > 0.5 ? worst : '', scrollers, clipped });
    res.pageOverflow = Math.max(res.pageOverflow, r1(Math.max(0, pageOver)));
  }
  const de = document.documentElement;
  return { cases: out, global: { scrollWidth: de.scrollWidth, clientWidth: de.clientWidth, overflow: de.scrollWidth - de.clientWidth, height: de.scrollHeight, nodes: document.getElementsByTagName('*').length } };
}

/* ---- In-page probes (pure measurement, no interaction) ------------------------------------- */
const INPAGE = {
  titles: function () {
    const lines = ['t-cjk', 't-en', 't-mixed'].map(id => { const e = document.getElementById(id); return Math.round(e.getBoundingClientRect().height / parseFloat(getComputedStyle(e).lineHeight)); });
    const word = document.querySelector('#t-en .st-longword');
    const pairs = [...document.querySelectorAll('#t-mixed .st-nu')];
    const split = pairs.filter(p => p.getClientRects().length > 1).map(p => p.textContent);
    return { facts: { lines, longWordLines: word.getClientRects().length },
      checks: [{ id: 'nu-together', label: '数字与单位留在同一行', ok: split.length === 0, severity: 'defect', detail: split.length ? '被拆开：' + split.join('、') : '' }] };
  },
  mixed: function () {
    const box = document.querySelector('[data-case="mixed"]');
    const host = box.querySelector('p');
    const fs = parseFloat(getComputedStyle(host).fontSize);
    const w = (txt, style = '') => { const s = document.createElement('span'); s.textContent = txt; s.style.cssText = 'white-space:nowrap;' + style; host.appendChild(s); const v = s.getBoundingClientRect().width; s.remove(); return v; };
    const off = 'text-autospace:no-autospace;';
    const base = w('汉字English汉字', off);
    const autospaceGap = (w('汉字English汉字') - base) / 2;
    const manualGap = (w('汉字 English 汉字', off) - base) / 2;
    const bothGap = (w('汉字 English 汉字') - base) / 2;
    const punct = {};
    for (const ch of ['——', '……', '“', '”', '·']) punct[ch] = Math.round(w(ch) / fs * 100) / 100;
    const ok = punct['——'] >= 1.8 && punct['……'] >= 1.8;
    return { facts: { autospaceSupported: CSS.supports('text-autospace', 'normal'), autospaceGap, manualGap, bothGap, fontSize: fs, punct },
      checks: [
        { id: 'autospace', label: '中西文之间自动加间距', ok: CSS.supports('text-autospace', 'normal') && autospaceGap > 0.5, severity: 'defect', detail: '' },
        { id: 'cjk-punct', label: '中文破折号与省略号占两个汉字宽', ok, severity: 'defect', detail: ok ? '' : `破折号 ${punct['——']} em，省略号 ${punct['……']} em` }] };
  },
  url: function () {
    const t = id => { const wrap = document.getElementById(id); const tbl = wrap.querySelector('table'); return { table: tbl.getBoundingClientRect().width, wrap: wrap.clientWidth }; };
    const a = t('url-wrap-link'), b = t('url-wrap-plain');
    const wrap = document.getElementById('url-wrap-plain'), cap = wrap.querySelector('caption');
    const rg = document.createRange(); rg.selectNodeContents(cap);
    const right = Math.max(...[...rg.getClientRects()].map(r => r.right));
    const wr = wrap.getBoundingClientRect();
    const capInfo = { lines: Math.round(cap.getBoundingClientRect().height / parseFloat(getComputedStyle(cap).lineHeight)), beyond: Math.max(0, right - (wr.left + wrap.clientWidth)) };
    return { facts: { tableLink: a, tablePlain: b, caption: capInfo },
      checks: [
        { id: 'link-url', label: '链接形式的 URL 在单元格内换行', ok: a.table <= a.wrap + 1, severity: 'fail', detail: a.table > a.wrap + 1 ? `表格 ${Math.round(a.table)} px > 容器 ${Math.round(a.wrap)} px` : '' },
        { id: 'plain-url', label: '纯文本 URL 不撑宽表格', ok: b.table <= b.wrap + 1, severity: 'defect', detail: b.table > b.wrap + 1 ? `表格被撑到 ${Math.round(b.table)} px，容器 ${Math.round(b.wrap)} px` : '' },
        { id: 'caption-url', label: '表题不越出容器可见区', ok: capInfo.beyond <= 0.5, severity: 'defect', detail: capInfo.beyond > 0.5 ? `越出 ${Math.round(capInfo.beyond)} px` : '' }] };
  },
  code: function () {
    const pre = document.querySelector('#code-long pre');
    const wrapLine = document.querySelector('#code-wrap .hs-line:nth-child(2)') || document.querySelector('#code-wrap code');
    const lh = parseFloat(getComputedStyle(document.querySelector('#code-wrap pre')).lineHeight);
    const sha = document.querySelector('#code-inline code.st-sha');
    const over = pre.scrollWidth > pre.clientWidth + 1;
    const para = document.getElementById('code-inline'), pr = para.getBoundingClientRect();
    const overhang = Math.max(0, ...[...para.querySelectorAll('code')].flatMap(c => [...c.getClientRects()].map(r => r.right - pr.right)));
    return { facts: { pre: { scrollWidth: pre.scrollWidth, clientWidth: pre.clientWidth, focusable: pre.tabIndex >= 0 && pre.hasAttribute('tabindex'), role: pre.getAttribute('role'), wrapLines: Math.round(wrapLine.getBoundingClientRect().height / lh) }, inlineLines: sha.getClientRects().length },
      checks: [{ id: 'inline-code-fit', label: '行内代码的背景不越出段落', ok: overhang <= 0.5, severity: 'defect', detail: overhang > 0.5 ? `越出 ${overhang.toFixed(1)} px` : '' },
        { id: 'pre-focusable', label: '溢出的代码块可用键盘聚焦', ok: !over || (pre.hasAttribute('tabindex') && pre.tabIndex >= 0), severity: 'fail', detail: '' }] };
  },
  words: function () {
    const words = {};
    for (const s of document.querySelectorAll('[data-case="words"] .st-w')) words[s.dataset.w] = s.getClientRects().length;
    const emo = document.querySelector('[data-case="words"] .st-emoji').textContent;
    const seg = new Intl.Segmenter('zh', { granularity: 'grapheme' });
    return { facts: { words, graphemes: { units: emo.length, clusters: [...seg.segment(emo)].length } }, checks: [] };
  },
  math: function () {
    const fit = sel => { const m = document.querySelector(sel); if (!m) return null; const c = m.closest('p, aside, li, div'); const cs = getComputedStyle(c); const cw = c.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight) - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth); return { width: m.getBoundingClientRect().width, container: cw }; };
    const side = fit('#m-inline-side math'), text = fit('#m-inline-text math');
    const lefts = [...document.querySelectorAll('#m-align mtr')].map(tr => { const mo = [...tr.querySelectorAll('mo')].find(m => m.textContent.trim() === '='); return mo ? mo.getBoundingClientRect().left : null; }).filter(v => v != null);
    const spread = lefts.length ? Math.max(...lefts) - Math.min(...lefts) : null;
    const bad = [side, text].filter(x => x && x.width > x.container + 0.5);
    return { facts: { inline: side, inlineText: text, alignSpread: spread },
      checks: [
        { id: 'inline-fit', label: '行内公式不越出所在栏', ok: bad.length === 0, severity: 'fail', detail: bad.length ? bad.map(x => `${Math.round(x.width)} px > ${Math.round(x.container)} px`).join('；') : '' },
        { id: 'align', label: '多行推导按等号对齐', ok: spread != null && spread <= 1, severity: 'defect', detail: spread != null && spread > 1 ? `等号水平位置相差 ${spread.toFixed(1)} px` : '' }] };
  },
  table: function () {
    // Scroll-shadow covers of .hs-table-wrap are painted in --color-canvas; on any other surface
    // (paper plate, lit plate, callout) they show as a band of the wrong colour at the edges.
    if (matchMedia('print').matches) return { facts: {}, checks: [] };
    const bgOf = el => { for (let p = el.parentElement; p; p = p.parentElement) { const c = getComputedStyle(p).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; } return getComputedStyle(document.documentElement).backgroundColor; };
    const bad = [];
    let n = 0;
    for (const w of document.querySelectorAll('.hs-table-wrap')) {
      if (!w.checkVisibility()) continue;
      n++;
      const m = getComputedStyle(w).backgroundImage.match(/linear-gradient\(to right, (rgba?\([^)]*\)|oklab\([^)]*\)|color\([^)]*\))/);
      const cover = m ? m[1] : null, under = bgOf(w);
      if (cover && cover.replace(/\s/g, '') !== under.replace(/\s/g, '')) bad.push({ id: w.id || (w.closest('[id]') || {}).id || 'wrap', cover, under });
    }
    return { facts: { covers: { total: n, mismatched: bad.length, examples: bad.slice(0, 4) } },
      checks: [{ id: 'cover-color', label: '表格滚动阴影的遮罩色与所在表面一致', ok: bad.length === 0, severity: 'defect', detail: bad.length ? `${n} 个表格包裹层中有 ${bad.length} 个放在非画布表面上，遮罩仍画成画布色` : '' }] };
  },
  charts: function () {
    const svg = document.getElementById('heatmap-svg');
    const labels = [...svg.querySelectorAll('.hm-label')];
    const scale = svg.getBoundingClientRect().width / svg.viewBox.baseVal.width;
    const font = parseFloat(getComputedStyle(labels[0]).fontSize) * scale;
    const rows = new Map();
    for (const t of labels) { const y = t.getAttribute('y'); if (!rows.has(y)) rows.set(y, []); rows.get(y).push(t.getBoundingClientRect()); }
    let collisions = 0;
    for (const rs of rows.values()) { rs.sort((a, b) => a.left - b.left); for (let i = 1; i < rs.length; i++) if (rs[i - 1].right > rs[i].left + 0.5) collisions++; }
    const k = parseFloat(svg.style.getPropertyValue('--hs-k')) || 1;
    const panels = [...document.querySelectorAll('#fig-multiples .hs-panel')];
    const top0 = panels[0].getBoundingClientRect().top;
    const panelCols = panels.filter(p => Math.abs(p.getBoundingClientRect().top - top0) < 2).length;
    const scope = [...document.querySelectorAll('[data-case="charts"]')];
    const count = sel => scope.reduce((n, b) => n + b.querySelectorAll(sel).length, 0);
    return { facts: { heatmap: { font, collisions, k, cells: labels.length }, panelCols, nodes: { svg: count('svg'), circles: count('circle'), text: count('text') } },
      checks: [
        { id: 'heatmap-collide', label: '热图格内数字互不重叠', ok: collisions === 0, severity: 'defect', detail: collisions ? `${collisions} 处重叠` : '' },
        { id: 'heatmap-font', label: '热图数字不小于设计字号 11 px', ok: font >= 10.95, severity: 'defect', detail: font < 10.95 ? `渲染为 ${font.toFixed(1)} px` : '' }] };
  },
  degenerate: function () {
    const specs = JSON.parse(document.getElementById('degen-specs').textContent);
    const panels = specs.map(c => {
      const host = document.getElementById('degen-' + c.id);
      const svg = host && host.querySelector(':scope > svg');
      const bad = [];
      if (svg) for (const n of svg.querySelectorAll('*')) for (const a of n.attributes) if (/NaN|Infinity/.test(a.value)) bad.push(n.tagName + '@' + a.name);
      const marks = svg ? svg.querySelectorAll('.ch-line, .ch-dot, .ch-bar, .ch-area, .ch-band, .hm-cell').length : 0;
      const subpaths = svg ? [...svg.querySelectorAll('.ch-line')].reduce((n, l) => n + ((l.getAttribute('d') || '').match(/M/g) || []).length, 0) : 0;
      const dots = svg ? svg.querySelectorAll('.ch-dot').length : 0;
      const vb = svg && svg.viewBox.baseVal, out = [];
      if (svg && vb) for (const t of svg.querySelectorAll('text')) { const b = t.getBBox(); if (b.width && (b.x < -0.5 || b.x + b.width > vb.width + 0.5)) out.push(t.textContent); }
      /* value-axis ticks only: the y axis is drawn with text-anchor end (x ticks are centred) */
      const ticks = svg ? [...svg.querySelectorAll('.ch-tick[text-anchor="end"]')].map(t => t.textContent) : [];
      const table = host ? [...host.closest('.hs-chart').querySelectorAll('.hs-chart__data td')].map(t => t.textContent) : [];
      return { id: c.id, drawn: !!svg, bad: bad.length, firstBad: bad[0] || '', marks, subpaths, dots, textOut: out.slice(0, 3), ticks: ticks.length,
        tickText: ticks.slice(0, 3).join(' '), tableDash: table.filter(t => t === '—').length, tableBad: table.filter(t => /NaN|Infinity|undefined/.test(t)).length,
        expect: c.expect || {} };
    });
    const missing = panels.filter(x => !x.drawn), nan = panels.filter(x => x.bad || x.tableBad);
    const gaps = panels.filter(x => x.expect.subpaths != null && x.subpaths !== x.expect.subpaths);
    const dashes = panels.filter(x => x.expect.dashes != null && x.tableDash !== x.expect.dashes);
    const dotsOff = panels.filter(x => x.expect.dots != null && x.dots !== x.expect.dots);
    const textOut = panels.filter(x => x.textOut.length);
    const ticks = panels.filter(x => x.expect.ticks && x.ticks < 2);
    return { facts: { degenerate: panels },
      checks: [
        { id: 'degen-drawn', label: '每组退化数据都画出了图', ok: !missing.length, severity: 'fail', detail: missing.map(x => x.id).join('、') },
        { id: 'degen-nan', label: 'SVG 属性与数据表里没有 NaN 或 Infinity', ok: !nan.length, severity: 'fail', detail: nan.map(x => `${x.id}（${x.firstBad || '表格'}）`).join('、') },
        { id: 'degen-gap', label: '空值把折线断开，而不是连过去', ok: !gaps.length, severity: 'fail', detail: gaps.map(x => `${x.id} ${x.subpaths} 段`).join('、') },
        { id: 'degen-dots', label: '孤立的点画成圆点', ok: !dotsOff.length, severity: 'fail', detail: dotsOff.map(x => `${x.id} ${x.dots} 个`).join('、') },
        { id: 'degen-text', label: '刻度文字留在图内', ok: !textOut.length, severity: 'fail', detail: textOut.map(x => `${x.id}：${x.textOut.join(' ')}`).join('、') },
        { id: 'degen-dash', label: '数据表把缺失值写成“—”', ok: !dashes.length, severity: 'defect', detail: dashes.map(x => `${x.id} ${x.tableDash} 处`).join('、') },
        { id: 'degen-axis', label: '单一取值时坐标轴仍有刻度', ok: !ticks.length, severity: 'defect', detail: ticks.map(x => x.id).join('、') }] };
  },
  combo: function () {
    const p = document.querySelector('.hs-article > p');
    const outer = document.getElementById('cb-quote');
    const inner = outer.querySelector('blockquote');
    return { facts: { quoteSizes: [p, outer, inner].map(e => parseFloat(getComputedStyle(e).fontSize)) }, checks: [] };
  },
  nesting: function () {
    const root = document.getElementById('nest');
    const deep = document.getElementById('nest-5');
    const chain = []; for (let e = deep; e && e !== root.parentElement; e = e.parentElement) if (e.tagName === 'LI') chain.unshift(e);
    const left0 = root.getBoundingClientRect().left;
    const indent = chain.map(li => li.getBoundingClientRect().left - left0);
    const cs = getComputedStyle(deep);
    return { facts: { levels: { indent, width5: deep.getBoundingClientRect().width - parseFloat(cs.paddingLeft) } }, checks: [] };
  },
  empty: function () {
    return { facts: { rawHeight: document.querySelector('#em-raw table').getBoundingClientRect().height }, checks: [] };
  },
  numbers: function () {
    const xs = [];
    for (const td of document.querySelectorAll('#nm-table td.st-dec')) {
      const t = td.firstChild; if (!t || t.nodeType !== 3) continue;
      const s = t.textContent; if (!/\d/.test(s)) continue;
      const i = s.indexOf('.'); const rg = document.createRange();
      if (i >= 0) { rg.setStart(t, i); rg.setEnd(t, i + 1); xs.push(rg.getBoundingClientRect().left); }
      else { rg.selectNodeContents(t); xs.push(rg.getBoundingClientRect().right); }
    }
    const spread = Math.max(...xs) - Math.min(...xs);
    const mk = (host, txt) => { const s = document.createElement('span'); s.textContent = txt; host.appendChild(s); const v = s.getBoundingClientRect().width; s.remove(); return v; };
    const bodyP = document.getElementById('nm-fact'), cell = document.querySelector('#nm-table td.st-dec');
    const tabular = { bodyOnes: mk(bodyP, '1111111111'), bodyZeros: mk(bodyP, '0000000000'), tableOnes: mk(cell, '1111111111'), tableZeros: mk(cell, '0000000000') };
    const kpiLines = [...document.querySelectorAll('#nm-kpis .hs-kpi__value')].map(v => Math.round(v.getBoundingClientRect().height / parseFloat(getComputedStyle(v).lineHeight)));
    const kpiOver = [...document.querySelectorAll('#nm-kpis .hs-kpi')].map(k => { const cs = getComputedStyle(k); const right = k.getBoundingClientRect().right - parseFloat(cs.paddingRight); const rg = document.createRange(); rg.selectNodeContents(k.querySelector('.hs-kpi__value')); return Math.max(0, Math.max(...[...rg.getClientRects()].map(r => r.right)) - right); });
    return { facts: { decimalSpread: spread, tabular, kpiLines, kpiOver },
      checks: [
        { id: 'kpi-overlap', label: 'KPI 数值留在自己的格子里', ok: kpiOver.every(v => v <= 0.5), severity: 'fail', detail: kpiOver.some(v => v > 0.5) ? '越出 ' + kpiOver.map(v => Math.round(v)).join('、') + ' px，压到相邻一格' : '' },
        { id: 'decimal-align', label: '小数点上下对齐', ok: spread <= 1, severity: 'defect', detail: spread > 1 ? `相差 ${Math.round(spread)} px` : '' },
        { id: 'kpi-split', label: 'KPI 数字不拆行', ok: kpiLines.every(n => n === 1), severity: 'defect', detail: kpiLines.some(n => n > 1) ? '行数 ' + kpiLines.join('、') : '' }] };
  },
  rtl: function () {
    const digitLeft = id => {
      const w = document.getElementById(id), t = w.nextSibling;
      const i = t.textContent.search(/\d/); const rg = document.createRange(); rg.setStart(t, i); rg.setEnd(t, i + 1);
      return rg.getBoundingClientRect().right <= w.getBoundingClientRect().left + 0.5;
    };
    const order = { plainDigitLeft: digitLeft('rtl-he-plain'), bdiDigitLeft: digitLeft('rtl-he-bdi'), arPlainDigitLeft: digitLeft('rtl-ar-plain'), arBdiDigitLeft: digitLeft('rtl-ar-bdi') };
    return { facts: { order }, checks: [{ id: 'bdi-order', label: '<bdi> 隔离后数字留在 RTL 词之后', ok: !order.bdiDigitLeft && !order.arBdiDigitLeft, severity: 'fail', detail: '' }] };
  },
  print: function () {
    if (!matchMedia('print').matches) return { facts: {}, checks: [] };
    const cs = (sel, prop, pseudo) => { const e = document.querySelector(sel); return e ? getComputedStyle(e, pseudo).getPropertyValue(prop) : '（无）'; };
    const link = document.querySelector('.hs-article a[href^="http"]:not(.hs-cite)');
    const f = {
      onlyPrint: cs('#print-only', 'display'), rail: cs('nav.hs-rail', 'display'), header: cs('.hs-header', 'display'),
      litBg: cs('#board', 'background-color'), litScheme: cs('#board', 'color-scheme'),
      preWs: cs('#code-long pre', 'white-space'), linkAfter: link ? (getComputedStyle(link, '::after').content.includes('http') ? '打出 URL' : '未打出') : '（无外链）'
    };
    const paper = document.documentElement.clientWidth;
    const tables = [...document.querySelectorAll('.hs-article table')].filter(t => t.checkVisibility()).map(t => ({ id: t.id || (t.caption ? t.caption.textContent.trim().slice(0, 14) : 'table'), over: Math.round(t.getBoundingClientRect().right - paper) })).filter(t => t.over > 0);
    const codes = [...document.querySelectorAll('.hs-code')].filter(c => c.checkVisibility() && c.scrollWidth > c.clientWidth + 1).map(c => ({ id: c.id || 'hs-code', cut: c.scrollWidth - c.clientWidth }));
    const maths = [...document.querySelectorAll('math[display="block"]')].filter(m => m.checkVisibility() && ['auto', 'scroll'].includes(getComputedStyle(m).overflowX) && m.scrollWidth > m.clientWidth + 1).map(m => ({ id: m.id || (m.closest('[id]') || {}).id || 'math', cut: m.scrollWidth - m.clientWidth }));
    f.tables = tables; f.codes = codes; f.maths = maths;
    return { facts: { printFacts: f },
      checks: [
        { id: 'print-tables', label: '表格完整印在纸面内', ok: tables.length === 0, severity: 'fail', detail: tables.length ? `${tables.length} 张表越出纸面，最多 ${Math.max(...tables.map(t => t.over))} px` : '' },
        { id: 'print-math', label: '块级公式打印时不被裁切', ok: maths.length === 0, severity: 'fail', detail: maths.length ? `${maths.length} 个公式仍是滚动容器，最多 ${Math.max(...maths.map(m => m.cut))} px 印不出来` : '' },
        { id: 'print-code', label: '代码块打印时不被裁切', ok: codes.length === 0, severity: 'fail', detail: codes.length ? `${codes.length} 个代码块被裁掉，最多 ${Math.max(...codes.map(c => c.cut))} px` : '' },
        { id: 'only-print', label: '.hs-only-print 在打印时显示', ok: f.onlyPrint !== 'none', severity: 'fail', detail: f.onlyPrint === 'none' ? 'display 仍为 none' : '' },
        { id: 'lit-paper', label: '发光板按纸面打印', ok: f.litScheme.includes('light'), severity: 'fail', detail: '' },
        { id: 'rail-hidden', label: '目录栏与页眉不打印', ok: f.rail === 'none' && f.header === 'none', severity: 'fail', detail: '' },
        { id: 'pre-wrap', label: '代码在打印时折行', ok: f.preWs.startsWith('pre-wrap'), severity: 'fail', detail: '' },
        { id: 'link-url', label: '外链后打出 URL', ok: f.linkAfter === '打出 URL', severity: 'defect', detail: '' }] };
  }
};

/* ---- Probes that need interaction (run after the in-page pass, each restores state) ---------- */
async function interact(page, cfg, res) {
  const add = (cid, facts, checks) => { const r = res[cid] || (res[cid] = { boxes: [], pageOverflow: 0 }); r.facts = { ...(r.facts || {}), ...facts }; r.checks = [...(r.checks || []), ...checks]; };
  if (cfg.media === 'print') return;
  // Wide table: two-row sticky header, frozen first column, numeric alignment, filter empty state.
  const table = await page.evaluate(async () => {
    const wrap = document.getElementById('ct-wrap');
    const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    wrap.scrollTop = 200; await frame();
    const wr = wrap.getBoundingClientRect();
    const th1 = wrap.querySelector('thead tr:nth-child(1) th:nth-child(2)').getBoundingClientRect();
    const th2 = wrap.querySelector('thead tr:nth-child(2) th:nth-child(1)').getBoundingClientRect();
    const overlap = Math.max(0, Math.min(th1.bottom, th2.bottom) - Math.max(th1.top, th2.top));
    const sticky = { scrolled: wrap.scrollTop, row1: th1.top - wr.top, row2: th2.top - wr.top, overlap };
    wrap.scrollTop = 0; wrap.scrollLeft = 600; await frame();
    const rh = wrap.querySelector('tbody tr th').getBoundingClientRect();
    const frozen = rh.left >= wrap.getBoundingClientRect().left - 1;
    const canScrollX = wrap.scrollLeft > 0;
    wrap.scrollLeft = 0; await frame();
    let spread = 0;
    const cols = wrap.querySelectorAll('thead tr:nth-child(2) th').length;
    for (let c = 2; c <= cols + 1; c++) {
      const xs = [...wrap.querySelectorAll(`tbody tr td:nth-child(${c})`)].map(td => { const rg = document.createRange(); rg.selectNodeContents(td.firstChild); return rg.getBoundingClientRect().right; });
      spread = Math.max(spread, Math.max(...xs) - Math.min(...xs));
    }
    return { sticky, frozen, canScrollX, spread };
  });
  await page.fill('#ct-filter', '不存在的令牌');
  await page.waitForTimeout(150);
  const filter = await page.evaluate(() => {
    const wrap = document.getElementById('ct-wrap'), tbl = wrap.querySelector('table');
    const row = tbl.querySelector('tr.hs-table-empty:not([hidden])');
    if (!row) return null;
    const td = row.cells[0], rg = document.createRange(); rg.selectNodeContents(td);
    const tr = rg.getBoundingClientRect(), tb = tbl.getBoundingClientRect(), wr = wrap.getBoundingClientRect();
    const columns = tbl.querySelectorAll('thead tr:nth-child(2) th').length + 1;
    const visible = tr.left >= wr.left - 1 && tr.right <= wr.left + wrap.clientWidth + 1;
    return { colspan: td.colSpan, columns, textLeft: tr.left - tb.left, textRight: tr.right - tb.left, visible: wrap.clientWidth, shown: visible };
  });
  await page.fill('#ct-filter', '');
  await page.waitForTimeout(100);
  add('table', { sticky: table.sticky, numSpread: table.spread, filter }, [
    { id: 'sticky-rows', label: '两行表头吸顶后都可见', ok: table.sticky.overlap <= 1, severity: 'fail', detail: table.sticky.overlap > 1 ? `第二行盖住第一行 ${Math.round(table.sticky.overlap)} px` : '' },
    { id: 'num-align', label: '数值列右缘对齐', ok: table.spread <= 1, severity: 'fail', detail: table.spread > 1 ? `偏差 ${table.spread.toFixed(1)} px` : '' },
    { id: 'freeze', label: '横滚时行头保持可见', ok: !table.canScrollX || table.frozen, severity: 'defect', detail: table.canScrollX && !table.frozen ? '行头随表格滚出容器' : '' },
    { id: 'filter-visible', label: '筛选无结果的提示在可见区内', ok: !!(filter && filter.shown), severity: 'fail', detail: filter && !filter.shown ? `提示位于表格内 ${Math.round(filter.textLeft)}–${Math.round(filter.textRight)} px，可见宽 ${filter.visible} px` : (filter ? '' : '没有出现提示行') },
    { id: 'filter-colspan', label: '提示行的 colspan 等于列数', ok: !!(filter && filter.colspan === filter.columns), severity: 'defect', detail: filter && filter.colspan !== filter.columns ? `colspan ${filter.colspan}，实际 ${filter.columns} 列` : '' }
  ]);

  // Combo: tabs keyboard + footnote preview popover.
  await page.focus('#cb-tabs [role="tab"][aria-selected="true"]');
  await page.keyboard.press('ArrowRight');
  const tabs = await page.evaluate(() => {
    const t = document.querySelector('#cb-tabs [role="tab"][aria-selected="true"]');
    return { after: t.textContent.trim(), panel: !document.getElementById(t.getAttribute('aria-controls')).hidden, focused: document.activeElement === t };
  });
  await page.keyboard.press('ArrowLeft');
  await page.locator('#fnref-1').scrollIntoViewIfNeeded();
  await page.click('#fnref-1');
  await page.waitForTimeout(350);
  const pop = await page.evaluate(() => {
    const p = document.getElementById('hs-preview');
    if (!p || !p.matches(':popover-open')) return null;
    const r = p.getBoundingClientRect(), vw = document.documentElement.clientWidth;
    return { width: r.width, left: r.left, rightGap: vw - r.right, scrollHeight: p.scrollHeight, clientHeight: p.clientHeight, focusInside: p.contains(document.activeElement) };
  });
  await page.keyboard.press('Escape');
  add('combo', { tabs, popover: pop }, [
    { id: 'tabs-keyboard', label: '标签页可用方向键切换', ok: tabs.panel && tabs.focused && !tabs.after.startsWith('Python'), severity: 'fail', detail: '' },
    { id: 'popover-in-viewport', label: '脚注预览完整位于视口内', ok: !!(pop && pop.left >= 0 && pop.rightGap >= 0), severity: 'fail', detail: pop ? '' : '预览没有打开' }
  ]);

  // TOC: rail overflow, inline TOC overflow, command menu with long titles.
  const toc = await page.evaluate(() => {
    const rail = document.querySelector('nav.hs-rail');
    const vis = getComputedStyle(rail).display !== 'none';
    const out = { rail: null, inline: null };
    if (vis) {
      const links = [...rail.querySelectorAll('.hs-toc a')];
      const maxLines = Math.max(...links.map(a => { const cs = getComputedStyle(a); return Math.round((a.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom)) / parseFloat(cs.lineHeight)); }));
      out.rail = { width: rail.getBoundingClientRect().width, overflowX: rail.scrollWidth - rail.clientWidth, maxLines };
    }
    const d = document.querySelector('details.hs-toc--inline');
    if (getComputedStyle(d).display !== 'none') { d.open = true; out.inline = { overflowX: d.scrollWidth - d.clientWidth }; d.open = false; }
    return out;
  });
  await page.evaluate(() => { document.activeElement && document.activeElement.blur(); window.scrollTo(0, 0); });
  await page.keyboard.press('/');
  await page.waitForTimeout(250);
  await page.keyboard.type('Pneumono');
  await page.waitForTimeout(500);
  const command = await page.evaluate(() => {
    const d = document.querySelector('dialog.hs-command[open]');
    if (!d) return null;
    return { results: d.querySelectorAll('.hs-command__item').length, overflowX: d.scrollWidth - d.clientWidth, listOverflowX: d.querySelector('.hs-command__list').scrollWidth - d.querySelector('.hs-command__list').clientWidth };
  });
  await page.keyboard.press('Escape');
  await page.keyboard.press('Escape');
  add('toc', { rail: toc.rail, inline: toc.inline, command }, [
    { id: 'rail-no-x', label: '目录栏没有横向滚动', ok: !toc.rail || toc.rail.overflowX <= 1, severity: 'fail', detail: toc.rail && toc.rail.overflowX > 1 ? `横向溢出 ${Math.round(toc.rail.overflowX)} px` : '' },
    { id: 'inline-toc-no-x', label: '行内目录没有横向溢出', ok: !toc.inline || toc.inline.overflowX <= 1, severity: 'fail', detail: '' },
    { id: 'command-no-x', label: '命令菜单中的长标题不越界', ok: !!command && command.overflowX <= 1 && command.listOverflowX <= 1, severity: 'fail', detail: command ? '' : '命令菜单没有打开' }
  ]);

  // Empty: the scoreboard filter with a category that has no case.
  await page.locator('#board [data-filter="motion"]').scrollIntoViewIfNeeded();
  await page.click('#board [data-filter="motion"]');
  await page.waitForTimeout(250);
  const chip = await page.evaluate(() => {
    const e = document.querySelector('#board .hs-filter-empty');
    return { count: document.querySelector('#board [data-hs-filter-count]').textContent.trim(), visible: !!e && !e.hidden && e.getBoundingClientRect().height > 0 };
  });
  await page.click('#board [data-hs-filter-clear]');
  await page.waitForTimeout(250);
  chip.restored = await page.evaluate(() => [...document.querySelectorAll('#board-rows > tr[data-tags]')].filter(r => !r.hidden).length);
  chip.total = await page.evaluate(() => document.querySelectorAll('#board-rows > tr[data-tags]').length);
  add('empty', { chip }, [
    { id: 'chip-empty', label: '筛选为空时显示空状态与“0 / 全部”计数', ok: chip.visible && chip.count.startsWith('0'), severity: 'fail', detail: chip.visible ? '' : '空状态没有出现' },
    { id: 'chip-restore', label: '清除筛选后复原全部行', ok: chip.restored === chip.total, severity: 'fail', detail: chip.restored === chip.total ? '' : `${chip.restored} / ${chip.total} 行` }
  ]);
}

/* ---- Colour cross-check: build.py's resolved hex vs the pixels Chromium paints -------------- */
async function colourCheck(page) {
  const data = await page.evaluate(() => {
    const d = JSON.parse(document.getElementById('stress-data').textContent);
    const cv = document.createElement('canvas'); cv.width = cv.height = 1;
    const ctx = cv.getContext('2d', { willReadFrequently: true });
    const out = {};
    for (const [name, byScheme] of Object.entries(d.colors)) {
      out[name] = {};
      for (const scheme of Object.keys(byScheme)) {
        const el = document.createElement('div');
        el.style.cssText = `color-scheme:${scheme};background:var(${name});position:absolute;inline-size:1px;block-size:1px`;
        document.body.appendChild(el);
        const css = getComputedStyle(el).backgroundColor; el.remove();
        ctx.clearRect(0, 0, 1, 1); ctx.fillStyle = '#000'; ctx.fillStyle = css; ctx.fillRect(0, 0, 1, 1);
        const [r, g, b] = ctx.getImageData(0, 0, 1, 1).data;
        out[name][scheme] = '#' + [r, g, b].map(v => v.toString(16).padStart(2, '0')).join('');
      }
    }
    return { browser: out, build: d.colors, surfaces: d.surfaces, text: d.text };
  });
  let maxChannel = 0, worst = null, n = 0;
  for (const [name, byScheme] of Object.entries(data.build)) for (const [sc, hex] of Object.entries(byScheme)) {
    n++;
    const a = data.browser[name][sc];
    const diff = Math.max(...[1, 3, 5].map(i => Math.abs(parseInt(hex.slice(i, i + 2), 16) - parseInt(a.slice(i, i + 2), 16))));
    if (diff > maxChannel) { maxChannel = diff; worst = { token: name, scheme: sc, build: hex, browser: a }; }
  }
  let maxRatio = 0;
  for (const t of data.text) for (const s of data.surfaces) for (const sc of ['light', 'dark']) {
    maxRatio = Math.max(maxRatio, Math.abs(ratio(data.build[t][sc], data.build[s][sc]) - ratio(data.browser[t][sc], data.browser[s][sc])));
  }
  return { tokens: n, maxChannelDiff: maxChannel, maxContrastDiff: Math.round(maxRatio * 1000) / 1000, worst };
}

/* ---- Run ------------------------------------------------------------------------------------- */
const browser = await chromium.launch();
const results = {};
let contrastCheck = null, printInfo = {};
for (const cfg of CONFIGS) {
  const ctx = await browser.newContext({ viewport: { width: cfg.width, height: cfg.height }, colorScheme: cfg.scheme, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  const consoleMsgs = [], pageErrors = [], external = [], failed = [];
  page.on('console', m => { if (['error', 'warning'].includes(m.type())) consoleMsgs.push(m.type() + ': ' + m.text()); });
  page.on('pageerror', e => pageErrors.push(e.message));
  page.on('request', r => { if (!r.url().startsWith('file:') && !r.url().startsWith('data:')) external.push(r.url()); });
  page.on('requestfailed', r => failed.push(r.url()));
  if (cfg.media) await page.emulateMedia({ media: cfg.media });
  await page.goto('file://' + PAGE);
  await page.waitForLoadState('load');
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(500);
  const base = await page.evaluate(measureBoxes);
  for (const [cid, fn] of Object.entries(INPAGE)) {
    let r;
    try { r = await page.evaluate(fn); }
    catch (e) { r = { facts: {}, checks: [{ id: 'probe-error', label: '探针脚本出错', ok: false, severity: 'fail', detail: String(e.message).split('\n')[0] }] }; }
    const c = base.cases[cid] || (base.cases[cid] = { boxes: [], pageOverflow: 0 });
    c.facts = { ...(c.facts || {}), ...r.facts };
    c.checks = [...(c.checks || []), ...r.checks];
  }
  try { await interact(page, cfg, base.cases); }
  catch (e) { process.stdout.write(`  interaction probe failed at ${cfg.id}: ${String(e.message).split('\n')[0]}\n`); throw e; }
  if (cfg.id === '1440') contrastCheck = await colourCheck(page);
  if (cfg.media === 'print') {
    mkdirSync(path.dirname(PDF), { recursive: true });
    const buf = await page.pdf({ path: PDF, preferCSSPageSize: true, printBackground: true });
    const counts = [...buf.toString('latin1').matchAll(/\/Type\s*\/Pages\b[^>]*?\/Count\s+(\d+)/g)].map(m => +m[1]);
    printInfo = { pages: counts.length ? Math.max(...counts) : null, bytes: buf.length };
  }
  base.global.console = consoleMsgs; base.global.pageErrors = pageErrors; base.global.external = [...new Set(external)]; base.global.failed = failed;
  results[cfg.id] = base;
  await ctx.close();
  process.stdout.write(`${cfg.id}: page overflow ${base.global.overflow}px, console ${consoleMsgs.length}, errors ${pageErrors.length}\n`);
}
const version = browser.version();
await browser.close();

const out = {
  schema: 1,
  measuredAt: new Date().toISOString(),
  browser: `Chromium ${version}（Playwright ${require('playwright/package.json').version} 自带，无头模式）`,
  playwright: require('playwright/package.json').version,
  page: 'examples/stress/index.html',
  pageSha256: createHash('sha256').update(readFileSync(PAGE)).digest('hex'),
  configs: CONFIGS,
  contrastCheck,
  print: printInfo,
  results
};
writeFileSync(OUT, JSON.stringify(out, null, 1) + '\n');
const digest = createHash('sha256').update(JSON.stringify({ results, contrastCheck, print: { pages: printInfo.pages } })).digest('hex').slice(0, 12);
console.log(`wrote ${path.relative(REPO, OUT)} — results digest ${digest}`);
