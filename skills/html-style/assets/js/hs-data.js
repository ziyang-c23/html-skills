/* html-style · data module (after html-style.js; hs-motion.js recommended for tweened updates).
   [data-hs~="table"]   sort (th[data-sort]) + filter (input[data-hs-table-filter]) + count; matches
                        highlighted (CSS Custom Highlight "hs-match"); opt-in query in the URL
                        (#q=…, data-hs-table-url)
   table.hs-table       decimal alignment of th[data-align="decimal"] columns, on every table;
                        HS.alignDecimals(scope) after a script changed or added tables
   HS.chart(el, spec)   SVG line / area / band / error bars / bar (grouped or stacked) / scatter /
                        heatmap with axes, direct labels, rules, annotations, keyboard crosshair
                        readout and a generated data table. Margins and tick labels are fitted to
                        the rendered size. First render = final geometry; update(spec) tweens the
                        marks that already exist, keyed by datum (object constancy); entering marks
                        fade in, leaving ones fade out.
   HS.explorable(el, {compute, render})  inputs → one model → outputs ([data-hs-out]) everywhere.
   HS.rangeFill(input)  keeps .hs-range's --hs-fill in sync (automatic on load and on input).
   HS.format(value, spec)  '0.00' | 'pct' | 'pct1' | 'int' | 'sci' */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) return;
  var $ = HS.$, $$ = HS.$$, on = HS.on, doc = document;
  var NS = 'http://www.w3.org/2000/svg';

  /* ---- Formatting -------------------------------------------------------------- */
  function format(v, spec) {
    if (v == null || isNaN(v)) return '—';
    if (typeof spec === 'function') return spec(v);
    if (!isFinite(v)) return v > 0 ? '∞' : '-∞'; /* every built-in format, not only 'auto' / 'int' */
    spec = spec == null ? 'auto' : String(spec);
    if (spec === 'int') return Math.round(v).toLocaleString('en-US');
    if (spec === 'pct') return (v * 100).toFixed(0) + '%';
    if (/^pct\d$/.test(spec)) return (v * 100).toFixed(+spec.slice(3)) + '%';
    if (spec === 'sci') return v.toExponential(2);
    var m = spec.match(/^0\.(0+)$/); if (m) return v.toFixed(m[1].length);
    if (spec === '0') return v.toFixed(0);
    var a = Math.abs(v);
    return a >= 1000 ? Math.round(v).toLocaleString('en-US') : a >= 10 ? v.toFixed(1).replace(/\.0$/, '') : a >= 1 ? v.toFixed(2).replace(/0$/, '') : v.toPrecision(2);
  }
  HS.format = format;
  /* Tick labels of one axis share one notation. A format other than 'auto' is used as given.
     With 'auto':
     - largest tick of 10⁹ or more, or a step below 10⁻⁶: every tick as a coefficient and a power
       of ten (2.5e14, 2e-8), not as a 19-digit grouped integer or a run of zeros;
     - otherwise fixed notation with en-US grouping and the same number of decimals on every tick,
       read off the step (d3's precisionFixed: 2 → 0, 0.2 → 1, 0.05 → 2), so an axis reads
       "0, 2, …, 10" or "0.0, 0.2, …, 1.0", never "0.0, 2.0, …, 10".
     Steps are 1, 2 or 5 × 10^k (tickStep), so the exponent of the step is the exact decimal
     count; the 1e-9 nudge keeps log10(0.001) = -2.9999… from rounding the wrong way. */
  function axisFormat(ticks, spec) {
    if (spec !== 'auto' || !ticks.length) return spec;
    var step = ticks.step || (ticks.length > 1 ? Math.abs(ticks[1] - ticks[0]) : 0);
    var dec = step > 0 && isFinite(step) ? Math.max(0, -Math.floor(Math.log10(step) + 1e-9)) : null;
    if (ticks.some(function (t) { return Math.abs(t) >= 1e9; }) || dec > 6) {
      return function (v) { return v === 0 ? '0' : v.toExponential(2).replace(/\.?0+e/, 'e').replace('e+', 'e'); };
    }
    if (dec == null) return spec;
    return function (v) { return v.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec }); };
  }

  /* ---- Tables: sort + filter ------------------------------------------------------- */
  function cellValue(td, type) {
    if (!td) return type === 'num' ? -Infinity : '';
    var raw = td.hasAttribute('data-value') ? td.getAttribute('data-value') : td.textContent.trim();
    if (type === 'num') { var n = parseFloat(String(raw).replace(/[^\d.eE+\-−]/g, '').replace('−', '-')); return isNaN(n) ? -Infinity : n; }
    return raw.toLowerCase();
  }
  /* The table's real column grid: the column each cell starts at and the number of columns,
     honouring colspan and rowspan per row group (multi-row headers, merged cells). */
  function tableGrid(table) {
    var start = new Map(), width = 0;
    var groups = [table.tHead].concat(Array.prototype.slice.call(table.tBodies), [table.tFoot]).filter(Boolean);
    groups.forEach(function (g) {
      var taken = [];
      Array.prototype.forEach.call(g.rows, function (row, r) {
        if (row.classList.contains('hs-table-empty')) return;
        var line = taken[r] = taken[r] || [], c = 0;
        Array.prototype.forEach.call(row.cells, function (cell) {
          while (line[c]) c++;
          start.set(cell, c);
          var cs = Math.max(1, cell.colSpan || 1), rs = Math.max(1, cell.rowSpan || 1);
          for (var dr = 0; dr < rs && r + dr < g.rows.length; dr++) {
            var l = taken[r + dr] = taken[r + dr] || [];
            for (var dc = 0; dc < cs; dc++) l[c + dc] = true;
          }
          c += cs;
        });
        width = Math.max(width, line.length);
      });
    });
    return { width: width, start: function (cell) { return start.has(cell) ? start.get(cell) : cell.cellIndex; } };
  }
  /* the cell of a body row that covers grid column `col` */
  function cellAt(row, col) {
    for (var i = 0, c = 0; i < row.cells.length; i++) {
      var span = Math.max(1, row.cells[i].colSpan || 1);
      if (col < c + span) return row.cells[i];
      c += span;
    }
    return null;
  }
  function scrollerOf(el) {
    for (var p = el.parentElement; p && p !== doc.body; p = p.parentElement) if (/auto|scroll/.test(getComputedStyle(p).overflowX)) return p;
    return null;
  }
  /* Match highlight. The filter's matches in the visible rows are painted with the CSS Custom
     Highlight API: one Highlight registered as "hs-match" (::highlight(hs-match) in data.css)
     holding ranges over the existing text nodes. No element is inserted, so sorting, copying,
     the decimal tails and assistive technology see the table unchanged. Matching runs on the
     row's joined text (textContent, as the filter does), so a match may cross element borders
     (12<span>.5</span>). StaticRanges keep pointing at the same text nodes when a sort moves
     the rows. All tables share the one Highlight; each replaces only its own ranges. */
  var matchHL = null;
  function textRanges(root, q, out) {
    var walk = doc.createTreeWalker(root, NodeFilter.SHOW_TEXT), nodes = [], starts = [], text = '', n;
    while ((n = walk.nextNode())) { nodes.push(n); starts.push(text.length); text += n.nodeValue; }
    var low = text.toLowerCase();
    if (!nodes.length || low.length !== text.length) return; /* a case mapping that changes length (İ): offsets would drift */
    var at = function (pos, isEnd) {
      for (var i = nodes.length - 1; i > 0; i--) if (isEnd ? starts[i] < pos : starts[i] <= pos) return [nodes[i], pos - starts[i]];
      return [nodes[0], pos];
    };
    for (var i = low.indexOf(q); i >= 0; i = low.indexOf(q, i + q.length)) {
      var a = at(i, false), b = at(i + q.length, true), r;
      if (window.StaticRange) r = new StaticRange({ startContainer: a[0], startOffset: a[1], endContainer: b[0], endOffset: b[1] });
      else { r = doc.createRange(); r.setStart(a[0], a[1]); r.setEnd(b[0], b[1]); }
      out.push(r);
    }
  }
  function paintMatches(own, rows, q) {
    if (!(window.CSS && CSS.highlights && window.Highlight)) return;
    if (!matchHL) { matchHL = CSS.highlights.get('hs-match') || new Highlight(); CSS.highlights.set('hs-match', matchHL); }
    own.forEach(function (r) { matchHL.delete(r); });
    own.length = 0;
    if (q) rows.forEach(function (r) { if (!r.hidden) textRanges(r, q, own); });
    own.forEach(function (r) { matchHL.add(r); });
  }
  function sortLabel(el) {
    var c = el.cloneNode(true);
    $$('annotation, annotation-xml', c).forEach(function (n) { n.remove(); });
    var t = c.textContent.replace(/\s+/g, ' ').trim();
    if (t) return t;
    var ann = $('annotation', el);
    return (ann && ann.textContent.trim()) || el.getAttribute('aria-label') || '此列';
  }
  HS.register('table', function (box) {
    var table = box.tagName === 'TABLE' ? box : $('table', box);
    if (!table) return;
    var tbody = table.tBodies[0];
    if (!tbody) return;
    var scopeEl = box.closest('[data-hs-table-scope]');
    var parent = box.parentElement;
    var scope = scopeEl || (parent && $$('[data-hs~="table"]', parent).length === 1 ? parent : box);
    var filter = $('[data-hs-table-filter]', scope), count = $('[data-hs-table-count]', scope);
    var rows = function () { return Array.prototype.slice.call(tbody.rows).filter(function (r) { return !r.classList.contains('hs-table-empty'); }); };
    var all = rows();
    var heads = $$('thead th', table);
    var grid = tableGrid(table);
    var ranges = [], query = '';
    heads.forEach(function (th) {
      var type = th.getAttribute('data-sort');
      if (!type) return;
      var col = grid.start(th);
      var btn = $('button', th);
      if (!btn) { btn = doc.createElement('button'); btn.type = 'button'; while (th.firstChild) btn.appendChild(th.firstChild); th.appendChild(btn); }
      if ($('math', btn) && !btn.hasAttribute('aria-label')) btn.setAttribute('aria-label', sortLabel(btn));
      on(btn, 'click', function () {
        var dir = th.getAttribute('aria-sort') === 'ascending' ? 'descending' : 'ascending';
        heads.forEach(function (h) { h.removeAttribute('aria-sort'); });
        th.setAttribute('aria-sort', dir);
        var sorted = rows().sort(function (a, b) {
          var va = cellValue(cellAt(a, col), type), vb = cellValue(cellAt(b, col), type);
          return (va < vb ? -1 : va > vb ? 1 : 0) * (dir === 'ascending' ? 1 : -1);
        });
        var apply = function () { sorted.forEach(function (r) { tbody.appendChild(r); }); };
        if (HS.flip) HS.flip(tbody, apply); else apply();
        if (query) paintMatches(ranges, all, query); /* live Ranges (no StaticRange) do not survive the move */
        HS.announce('已按“' + (btn.getAttribute('aria-label') || sortLabel(btn)) + '”' + (dir === 'ascending' ? '升序' : '降序') + '排列');
      });
    });
    if (filter) {
      /* No-result row: one cell across the real number of columns. In a table wider than its
         scroll box the message is pinned (position: sticky) to the box's visible width, so it
         is in view wherever the table has been scrolled to. */
      var empty = doc.createElement('tr'), cell = doc.createElement('td'), msg = doc.createElement('span');
      empty.className = 'hs-table-empty'; empty.hidden = true;
      cell.colSpan = grid.width || heads.length || 1;
      msg.className = 'hs-table-empty__msg';
      cell.appendChild(msg); empty.appendChild(cell);
      tbody.appendChild(empty);
      var scroller = scrollerOf(table), pinFrame = 0;
      var pin = function () {
        pinFrame = 0;
        if (empty.hidden || !scroller || scroller.scrollWidth <= scroller.clientWidth + 1) { msg.removeAttribute('style'); return; }
        var cs = getComputedStyle(cell), s = parseFloat(cs.paddingInlineStart) || 0, e = parseFloat(cs.paddingInlineEnd) || 0;
        /* content that overhangs the table's end (e.g. the last sort button's negative margin) widens
           the scroll range past the cell, and a sticky box cannot leave its cell: shorten by that much */
        var spill = 0;
        if (getComputedStyle(scroller).direction !== 'rtl') {
          var sr = scroller.getBoundingClientRect(), cr = cell.getBoundingClientRect();
          spill = Math.max(0, scroller.scrollWidth - (cr.right - sr.left - scroller.clientLeft + scroller.scrollLeft));
        }
        msg.style.cssText = 'display:block;position:sticky;inset-inline-start:' + s + 'px;inline-size:' + Math.max(0, scroller.clientWidth - s - e - spill) + 'px;max-inline-size:100%';
      };
      on(window, 'resize', function () { if (!empty.hidden && !pinFrame) pinFrame = requestAnimationFrame(pin); });
      /* Query in the URL (opt-in: data-hs-table-url on the wrapper, the table or the
         [data-hs-table-scope]). Written as #q=<encoded> with history.replaceState: no history
         entry, no scroll, no hashchange; read back on load and whenever the hash becomes #q=…, so
         a link to "#q=alpha" filters the table. Any other hash is an in-page anchor: it is never
         read as a query, and the anchor that was in the URL before the first query is put back
         when the filter is emptied. Writes are debounced (Chrome throttles rapid history calls).
         The fragment is page-wide: opt in one table per page. */
      var useUrl = [box, table, scopeEl].some(function (n) { return n && n.hasAttribute('data-hs-table-url'); });
      var anchor = '', urlTimer;
      var readQ = function () {
        var m = /^#q=(.*)$/.exec(location.hash);
        if (!m) return null;
        try { return decodeURIComponent(m[1]); } catch (e) { return m[1]; }
      };
      var writeQ = function (q) {
        var cur = location.hash, ours = /^#q=/.test(cur), next = q ? '#q=' + encodeURIComponent(q) : ours ? anchor : cur;
        if (q && !ours) anchor = cur;
        if (next === cur) return;
        try { history.replaceState(history.state, '', location.href.replace(/#.*$/, '') + next); } catch (e) { HS.report(e, 'table url'); }
      };
      var timer;
      var run = function (silent) {
        var raw = filter.value.trim(), q = raw.toLowerCase(), shown = 0;
        all.forEach(function (r) { var ok = !q || r.textContent.toLowerCase().indexOf(q) >= 0; r.hidden = !ok; if (ok) shown++; });
        empty.hidden = shown > 0;
        msg.textContent = '没有包含“' + raw + '”的行。清空搜索框可查看全部 ' + all.length + ' 行。';
        pin();
        query = q;
        paintMatches(ranges, all, q);
        if (table._hsDec) alignTable(table); /* rows shown again are measured now */
        if (count) count.textContent = shown + ' / ' + all.length + ' 行';
        if (useUrl) { clearTimeout(urlTimer); urlTimer = setTimeout(function () { writeQ(filter.value.trim()); }, 150); }
        clearTimeout(timer);
        if (silent !== true) timer = setTimeout(function () { HS.announce(shown + ' 行符合“' + raw + '”'); }, 500);
      };
      on(filter, 'input', function () { run(); });
      on(filter, 'keydown', function (ev) { if (ev.key === 'Escape' && filter.value) { ev.preventDefault(); filter.value = ''; run(); } });
      if (count) count.textContent = all.length + ' / ' + all.length + ' 行';
      if (useUrl) {
        var q0 = readQ();
        if (q0 != null) filter.value = q0;
        on(window, 'hashchange', function () {
          var q = readQ();
          if (q == null) { anchor = location.hash; return; } /* the reader followed an in-page anchor */
          if (q !== filter.value.trim()) { filter.value = q; run(); }
        });
      }
      /* a query restored from the URL, or by the browser's form restoration on reload, applies at
         once (silently: the count and the field show it) */
      if (filter.value.trim()) run(true);
    }
  });

  /* ---- Decimal alignment ----------------------------------------------------------------
     CSS cannot line up decimal points. In a column marked by th[data-align="decimal"] (in the
     head; a th spanning several columns marks each) and in any cell marked
     td[data-align="decimal"], every body and foot cell gets the part of its text from the first
     "." on wrapped in span.hs-dec__tail (an empty tail when there is no "."). The tails of one
     column then all get the min-inline-size of the widest one, and since the cell is
     right-aligned every decimal point falls on one vertical line (integers end where the points
     are). Widths are taken from the text itself (a Range ignores the min-inline-size set last
     time) and written in em, so they scale with the font (print). The wrapper adds no
     characters: textContent, copying, sorting and filtering see the original text.
     Runs on every table.hs-table when this file loads; again once web fonts are ready, when a
     <details> or <dialog> around it opens (also when printing opens them), when a table's box
     changes size (a tab shown, a resize), after filtering, after a chart rewrites its data
     table, and on HS.alignDecimals(scope) for tables a script changed or added. Cells hidden at
     measuring time keep their last measured width. Without JS the cells are right-aligned only. */
  var decQueue = new Set(), decFrame = 0;
  var decRO = window.ResizeObserver ? new ResizeObserver(function (entries) {
    /* re-measure in the next frame: writing sizes inside the callback could re-trigger it */
    entries.forEach(function (e) { decQueue.add(e.target); });
    if (!decFrame) decFrame = requestAnimationFrame(function () { decFrame = 0; var q = Array.from(decQueue); decQueue.clear(); q.forEach(function (t) { try { alignTable(t); } catch (e) { HS.report(e, 'decimal'); } }); });
  }) : null;
  function decimalColumns(table) {
    var grid = tableGrid(table), marked = {}, cols = {};
    if (table.tHead) $$('[data-align="decimal"]', table.tHead).forEach(function (h) {
      for (var c = grid.start(h), e = c + Math.max(1, h.colSpan || 1); c < e; c++) marked[c] = true;
    });
    Array.prototype.slice.call(table.tBodies).concat(table.tFoot ? [table.tFoot] : []).forEach(function (g) {
      Array.prototype.forEach.call(g.rows, function (row) {
        if (row.classList.contains('hs-table-empty')) return;
        Array.prototype.forEach.call(row.cells, function (cell) {
          var c = grid.start(cell);
          if ((marked[c] && (cell.colSpan || 1) === 1) || cell.getAttribute('data-align') === 'decimal') (cols[c] = cols[c] || []).push(cell);
        });
      });
    });
    return Object.keys(cols).map(function (c) { return cols[c]; });
  }
  function tailOf(cell) {
    var done = cell.querySelector('.hs-dec__tail');   /* wrapped earlier (a script that rewrites the cell's text removes it) */
    if (done) return done;
    var tail = doc.createElement('span'), walk = doc.createTreeWalker(cell, NodeFilter.SHOW_TEXT), n, at = -1;
    tail.className = 'hs-dec__tail';
    while ((n = walk.nextNode()) && (at = n.nodeValue.indexOf('.')) < 0);
    if (n && at >= 0) {
      /* from the first "." to the end of the cell; an element that is only partly inside the
         range (<b>12.5</b>) is split, and its copy in the tail must not repeat an id */
      var r = doc.createRange();
      r.setStart(n, at); r.setEnd(cell, cell.childNodes.length);
      var frag = r.extractContents();
      Array.prototype.forEach.call(frag.querySelectorAll('[id]'), function (e) { if (doc.getElementById(e.id)) e.removeAttribute('id'); });
      tail.appendChild(frag);
    }
    cell.appendChild(tail);
    cell.classList.add('hs-dec');
    return tail;
  }
  function alignTable(table) {
    if (!table.isConnected) { if (decRO) decRO.unobserve(table); table._hsDec = false; return; }
    if (!table.querySelector('[data-align="decimal"]')) return;
    if (!table._hsDec) { table._hsDec = true; if (decRO) decRO.observe(table); }
    /* a table that is not rendered (closed <details>, hidden tab panel) is wrapped and measured
       when it shows: the observer fires then. A chart that rewrites its data table on every
       update therefore pays nothing while the table is closed. (checkVisibility also sees the
       content-visibility: hidden slot of a closed <details>, where measuring would force a layout.) */
    if (table.checkVisibility ? !table.checkVisibility() : !table.getClientRects().length) return;
    var cols = decimalColumns(table);
    if (!cols.length) return;
    var tails = cols.map(function (cells) { return cells.map(tailOf); });
    var rg = doc.createRange();
    var widths = tails.map(function (list) {          /* read everything first … */
      var max = 0;
      list.forEach(function (t) {
        if (t.getClientRects().length) {
          rg.selectNodeContents(t);
          t._hsDecEm = rg.getBoundingClientRect().width / (parseFloat(getComputedStyle(t).fontSize) || 16);
        }
        if (t._hsDecEm > max) max = t._hsDecEm;
      });
      return max ? Math.ceil(max * 1000) / 1000 + 'em' : '';
    });
    tails.forEach(function (list, i) {                /* … then write (one layout) */
      list.forEach(function (t) { if (t.style.minInlineSize !== widths[i]) t.style.minInlineSize = widths[i]; });
    });
  }
  function alignDecimals(scope) {
    scope = scope || doc;
    var tables = scope.matches && scope.matches('table.hs-table') ? [scope] : $$('table.hs-table', scope);
    tables.forEach(function (t) { try { alignTable(t); } catch (e) { HS.report(e, 'decimal'); } });
  }
  HS.alignDecimals = alignDecimals;
  if (doc.readyState === 'loading') on(doc, 'DOMContentLoaded', function () { alignDecimals(doc); });
  else alignDecimals(doc);
  if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { alignDecimals(doc); }, function () {});

  /* ---- KPI single-line fit ------------------------------------------------------------
     Short KPIs stay at --text-figure in their default columns. When an extreme figure
     (e.g. 2^64 or 6.022 × 10^23) is wider than its cell, scale --hs-kpi-size down so the
     number stays on one line (>= 12px); if narrow columns still cannot hold it at 12px,
     set data-kpi-wide on .hs-kpis so the grid switches to wider auto-fit tracks. */
  var kpiQueue = new Set(), kpiFrame = 0;
  var kpiRO = window.ResizeObserver ? new ResizeObserver(function (entries) {
    entries.forEach(function (e) { kpiQueue.add(e.target); });
    if (!kpiFrame) kpiFrame = requestAnimationFrame(function () {
      kpiFrame = 0;
      var q = Array.from(kpiQueue); kpiQueue.clear();
      q.forEach(function (g) { try { fitKpiStrip(g); } catch (e) { HS.report(e, 'kpi'); } });
    });
  }) : null;
  function fitKpiStrip(strip) {
    if (!strip.isConnected) { if (kpiRO) kpiRO.unobserve(strip); strip._hsKpi = false; return; }
    if (!strip._hsKpi) { strip._hsKpi = true; if (kpiRO) kpiRO.observe(strip); }
    if (strip.checkVisibility ? !strip.checkVisibility() : !strip.getClientRects().length) return;
    var items = $$('.hs-kpi', strip);
    if (!items.length) return;
    var measure = function () {
      var minSize = 12, worstRatio = 1, anyOverflow = false, results = [];
      items.forEach(function (cell) {
        var val = $('.hs-kpi__value', cell);
        if (!val) return;
        val.style.removeProperty('--hs-kpi-size');
        cell.removeAttribute('data-kpi-fit');
        var basePx = parseFloat(getComputedStyle(val).fontSize) || 28;
        var cs = getComputedStyle(cell);
        var avail = cell.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
        if (avail <= 0) return;
        cell.setAttribute('data-kpi-fit', '');
        var needed = val.scrollWidth;
        if (needed > avail + 0.5) {
          anyOverflow = true;
          var target = Math.floor((basePx * (avail - 1) / needed) * 2) / 2;
          results.push({ cell: cell, val: val, basePx: basePx, avail: avail, target: target });
          if (target / basePx < worstRatio) worstRatio = target / basePx;
        } else {
          cell.removeAttribute('data-kpi-fit');
        }
      });
      return { minSize: minSize, anyOverflow: anyOverflow, results: results };
    };
    strip.removeAttribute('data-kpi-wide');
    var m = measure();
    if (!m.anyOverflow) return;
    if (m.results.some(function (r) { return r.target < m.minSize; })) {
      strip.setAttribute('data-kpi-wide', '');
      m = measure();
    }
    m.results.forEach(function (r) {
      var size = r.target;
      if (size >= m.minSize) {
        r.cell.setAttribute('data-kpi-fit', '');
        for (var tries = 0; tries < 4; tries++) {
          r.val.style.setProperty('--hs-kpi-size', size + 'px');
          var sw = r.val.scrollWidth;
          if (sw <= r.avail + 0.25) break;
          var next = Math.floor((size * (r.avail - 1) / sw) * 2) / 2;
          size = Math.min(size - 0.5, next);
          if (size < m.minSize) break;
        }
      }
      if (size < m.minSize || r.val.scrollWidth > r.avail + 0.5) {
        r.val.style.removeProperty('--hs-kpi-size');
        r.cell.removeAttribute('data-kpi-fit');
      }
    });
  }
  function fitKpis(scope) {
    scope = scope || doc;
    var strips = scope.matches && scope.matches('.hs-kpis') ? [scope] : $$('.hs-kpis', scope);
    strips.forEach(function (s) { try { fitKpiStrip(s); } catch (e) { HS.report(e, 'kpi'); } });
  }
  HS.fitKpis = fitKpis;
  if (doc.readyState === 'loading') on(doc, 'DOMContentLoaded', function () { fitKpis(doc); });
  else fitKpis(doc);
  if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { fitKpis(doc); }, function () {});
  on(window, 'beforeprint', function () { fitKpis(doc); alignDecimals(doc); });

  /* ---- Scales ------------------------------------------------------------------------ */
  /* A "nice" step (1, 2 or 5 × 10^k) for about `count` ticks. Never below what the doubles near
     the domain can resolve (~1e-12 of its magnitude), so a tick loop always ends. */
  function tickStep(min, max, count) {
    var floor = Math.max(Math.abs(min), Math.abs(max)) * 1e-12 || 1e-300;
    var step0 = Math.max(Math.abs(max - min) / Math.max(1, count), floor), step1 = Math.pow(10, Math.floor(Math.log10(step0))), err = step0 / step1;
    if (err >= 7.07) step1 *= 10; else if (err >= 3.16) step1 *= 5; else if (err >= 1.41) step1 *= 2;
    return step1;
  }
  /* Degenerate domains are widened so that every finite value maps to a finite pixel: no data →
     [0, 1]; a single value v (constant series, one point, all zeros) → v ± max(|v| · 10 %, 1);
     a span below what doubles resolve at v's magnitude → v ± that resolution. */
  function usableDomain(domain) {
    var d0 = +domain[0], d1 = +domain[1];
    if (!isFinite(d0) && !isFinite(d1)) return [0, 1];
    if (!isFinite(d0)) d0 = d1;
    if (!isFinite(d1)) d1 = d0;
    if (d0 > d1) { var t = d0; d0 = d1; d1 = t; }
    var mag = Math.max(Math.abs(d0), Math.abs(d1));
    if (d1 - d0 <= mag * 1e-12) {
      var pad = Math.max(mag * 0.1, 1);
      d0 -= pad; d1 += pad;
    }
    return [d0, d1];
  }
  function linear(domain, range, opts) {
    opts = opts || {};
    var dd = usableDomain(domain), d0 = dd[0], d1 = dd[1];
    if (opts.nice !== false) { var s = tickStep(d0, d1, opts.ticks || 5); d0 = Math.floor(d0 / s + 1e-9) * s; d1 = Math.ceil(d1 / s - 1e-9) * s; }
    var f = function (v) { return range[0] + (v - d0) / (d1 - d0) * (range[1] - range[0]); };
    f.domain = [d0, d1];
    f.ticks = function (n) {
      var s = tickStep(d0, d1, n || opts.ticks || 5), out = [], k0 = Math.ceil(d0 / s), k1 = Math.floor(d1 / s + 1e-9);
      for (var k = k0; k <= k1 && out.length < 1000; k++) { var v = k * s; out.push(Math.abs(v) < s * 1e-9 ? 0 : +v.toPrecision(12)); }
      out.step = s;
      return out;
    };
    f.invert = function (px) { return d0 + (px - range[0]) / (range[1] - range[0]) * (d1 - d0); };
    return f;
  }
  function band(cats, range, pad) {
    pad = pad == null ? 0.22 : pad;
    var n = cats.length, step = (range[1] - range[0]) / Math.max(1, n), bw = step * (1 - pad);
    var f = function (c) { var i = cats.indexOf(c); return range[0] + i * step + (step - bw) / 2; };
    f.bandwidth = bw; f.step = step; f.domain = cats;
    return f;
  }
  /* [min, max] of the finite values; [Infinity, -Infinity] when there are none (linear() then
     falls back to [0, 1]) */
  function extent(arr, acc) {
    var lo = Infinity, hi = -Infinity;
    arr.forEach(function (d) { var v = acc(d); if (v == null || typeof v === 'boolean' || !isFinite(v)) return; v = +v; if (v < lo) lo = v; if (v > hi) hi = v; });
    return [lo, hi];
  }
  function finite(v) { return v != null && typeof v !== 'boolean' && isFinite(v); }

  /* ---- SVG helpers ---------------------------------------------------------------------- */
  function el(tag, attrs, parent) {
    var n = doc.createElementNS(NS, tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { if (attrs[k] != null) n.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(n);
    return n;
  }
  /* Geometry goes through HS.tween only: one mechanism, keyed per node, --duration-narrative,
     instant under reduced motion. An instant write also stops a tween still running on the node.
     Without hs-motion.js every change is instant. */
  function setAttrs(node, attrs, animate) {
    if (HS.tween) HS.tween(node, attrs, animate ? null : { duration: 0 });
    else Object.keys(attrs).forEach(function (k) { node.setAttribute(k, attrs[k]); });
  }
  /* A missing point (null) starts a new sub-path: the line breaks across a gap instead of
     bridging it. Runs of fewer than two points draw nothing. */
  function pathD(points) {
    var d = '', run = [];
    var flush = function () {
      if (run.length > 1) d += run.map(function (p, i) { return (i ? 'L' : 'M') + p[0].toFixed(2) + ',' + p[1].toFixed(2); }).join('');
      run = [];
    };
    points.forEach(function (p) { if (p && isFinite(p[0]) && isFinite(p[1])) run.push(p); else flush(); });
    flush();
    return d;
  }

  /* ---- Label ink picked by contrast ------------------------------------------------------
     A label drawn on a filled mark (heatmap cell, stacked segment) uses whichever of
     --color-text-strong / --color-text-inverse has the higher WCAG contrast with the mark's
     computed fill. Any CSS colour syntax is resolved to sRGB through a 1×1 canvas. Labels are
     re-inked when the colours around a chart can have changed: the system colour scheme, and
     class / data-theme / data-surface on <html> or on any ancestor of the chart (a page that
     toggles .hs-plate--lit, a [data-theme] wrapper, a viewport's data-surface). */
  var inkCtx = null, rgbCache = Object.create(null);
  function rgb(c) {
    if (rgbCache[c]) return rgbCache[c];
    if (!inkCtx) { var cv = doc.createElement('canvas'); cv.width = cv.height = 1; inkCtx = cv.getContext('2d', { willReadFrequently: true }); }
    if (!inkCtx) return [0, 0, 0];
    inkCtx.clearRect(0, 0, 1, 1);
    inkCtx.fillStyle = '#000'; inkCtx.fillStyle = c; inkCtx.fillRect(0, 0, 1, 1);
    var d = inkCtx.getImageData(0, 0, 1, 1).data;
    return (rgbCache[c] = [d[0], d[1], d[2]]);
  }
  function luminance(c) {
    var v = rgb(c).map(function (x) { x /= 255; return x <= 0.04045 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); });
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2];
  }
  function contrast(a, b) { var la = luminance(a), lb = luminance(b); return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05); }
  var inkCharts = new Set();
  function reink() { inkCharts.forEach(function (c) { if (c.svg && c.svg.isConnected) c.paintInk(); else inkCharts.delete(c); }); }
  /* One observer for the whole document (attributes only, so it stays cheap):
     - class / data-theme / data-surface: re-ink the charts whose svg lies inside the changed
       element. Records on SVG elements are skipped: the class toggles paintInk makes on labels,
       and anything else inside a drawing, cannot change the colours around a chart, so painting
       never feeds back into the observer.
     - open (a <details> or <dialog> opening, also the core's opening of every <details> before
       printing): align the decimal columns inside it now, in this microtask, so the first frame
       that shows the table is already aligned (the resize observer would only run a frame
       later). */
  if (window.MutationObserver) new MutationObserver(function (records) {
    var hit = new Set();
    records.forEach(function (r) {
      var t = r.target;
      if (t.namespaceURI === NS) return;
      if (r.attributeName === 'open') { if (t.open) alignDecimals(t); return; }
      inkCharts.forEach(function (c) { if (c.svg && t.contains(c.svg)) hit.add(c); });
    });
    hit.forEach(function (c) { if (c.svg.isConnected) c.paintInk(); else inkCharts.delete(c); });
  }).observe(doc.documentElement, { attributes: true, attributeFilter: ['class', 'data-theme', 'data-surface', 'open'], subtree: true });
  if (window.matchMedia) { var schemeMQ = window.matchMedia('(prefers-color-scheme: dark)'); if (schemeMQ.addEventListener) schemeMQ.addEventListener('change', reink); }

  /* ---- Chart ------------------------------------------------------------------------------ */
  var uid = 0;
  var MARGIN = { top: 18, right: 28, bottom: 38, left: 48 };
  var labelRO = window.ResizeObserver ? new ResizeObserver(function (entries) { entries.forEach(function (e) { var c = e.target._hsChart; if (c) { c.fitMargin(); c.fitLabels(); } }); }) : null;
  function Chart(host, spec) {
    this.host = host;
    this.id = 'hs-chart-' + (++uid);
    this.nodes = new Map();      /* key → mark on screen */
    this.leaving = new Map();    /* key → mark fading out after an update (taken back if the key returns) */
    this.ticksX = []; this.ticksY = [];
    host.classList.add('hs-chart__canvas');
    this.render(spec, false);
    this.fitMargin();
    var self = this;
    if (labelRO) { this.svg._hsChart = this; labelRO.observe(this.svg); }
    if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { self.fitMargin(); }, function () {});
  }
  Chart.prototype.update = function (spec) { this.render(Object.assign({}, this.spec, spec), true); this.fitMargin(true); };
  /* Margins are in viewBox units but chart text keeps its designed px size (--hs-k), so on a
     narrow screen the labels take more units than the default margins hold. After each render the
     tick labels and axis titles are measured (font boxes, getBBox) and the plot is drawn again
     when the room they need has changed:
     - left: widest y tick / heatmap row name + 12 (at least 48);
     - top: the upper half of the top y tick; with a y title, the title line above that tick with
       a 2-unit gap (at least 18);
     - bottom: tick mark and gap + one x tick line; with an x title, a 2-unit gap and the title
       line below it (at least 38).
     The x tick labels hang below the axis by their measured ascent and the titles are placed from
     the same measurements, so at any width the titles stay clear of the ticks and inside the
     viewBox. A margin the spec sets is kept (the titles are then placed as well as it allows).
     Re-checked on resize and once web fonts are ready; then the tick labels are thinned
     (fitTicks). */
  function tickBox(t) { try { var b = t.getBBox(); return b && b.height ? b : null; } catch (e) { return null; } }
  function textMetrics(list) {
    var r = null;
    list.forEach(function (t) {
      var b = t && tickBox(t); if (!b) return;
      var y = +t.getAttribute('y');
      r = r || { above: 0, below: 0, width: 0 };
      r.above = Math.max(r.above, y - b.y); r.below = Math.max(r.below, b.y + b.height - y); r.width = Math.max(r.width, b.width);
    });
    return r;
  }
  function showTicks(list) {
    list.forEach(function (t) { if (t.hasAttribute('data-hs-fit-hidden')) { t.style.removeProperty('display'); t.removeAttribute('data-hs-fit-hidden'); } });
  }
  function hideTick(t) { t.style.display = 'none'; t.setAttribute('data-hs-fit-hidden', ''); }
  Chart.prototype.fitMargin = function (animate) {
    var spec = this.spec, svg = this.svg;
    if (!svg || !svg.isConnected) return;
    showTicks(this.ticksX.concat(this.ticksY));   /* measure every label, also those thinned last time */
    var my = textMetrics(this.ticksY), mx = textMetrics(this.ticksX), mt = textMetrics([this.titleY, this.titleX]);
    if (!my && !mx) return;                        /* not rendered (display: none): fitted when it shows */
    var fixed = spec.margin || {}, heat = spec.type === 'heatmap', old = this.metrics;
    var fit = { yAbove: my ? my.above : 0, xAsc: mx ? mx.above : 0, xDesc: mx ? mx.below : 0, tAsc: mt ? mt.above : 0, tDesc: mt ? mt.below : 0 };
    var titleRoom = 2 + fit.tAsc + fit.tDesc;
    var want = {
      left: fixed.left != null || !my ? null : Math.max(MARGIN.left, Math.ceil(my.width + 12)),
      top: fixed.top != null ? null : Math.max(MARGIN.top, Math.ceil(fit.yAbove + 1 + (this.titleY ? titleRoom : 0))),
      bottom: fixed.bottom != null ? null : Math.max(MARGIN.bottom, Math.ceil((mx ? (heat ? 4 : 6) + fit.xAsc + fit.xDesc : 0) + 1 + (this.titleX ? titleRoom + Math.max(0, 3 - fit.tDesc) : 0)))
    };
    var off = function (a, b, tol) { return Math.abs((a || 0) - (b || 0)) >= tol; };
    var redraw = !old || off(fit.xAsc, old.xAsc, 0.5) || off(fit.yAbove, old.yAbove, 0.5) || off(fit.tAsc, old.tAsc, 0.5) || off(fit.tDesc, old.tDesc, 0.5) ||
      (want.left != null && off(want.left, this.m.left, 2)) || (want.top != null && off(want.top, this.m.top, 1)) || (want.bottom != null && off(want.bottom, this.m.bottom, 1));
    this.metrics = fit;
    this.auto = want;
    if (redraw) this.render(spec, !!animate, true);
    this.fitTicks();
  };
  /* Tick labels never overlap at the rendered size. An x label that would reach past the drawing
     is anchored inward first. Then each axis is thinned uniformly: every k-th label stays, for the
     smallest k at which the kept ones are clear of each other (a quarter em apart across, touching
     boxes allowed down a column); on a categorical axis (band x, heatmap rows and columns) the
     last label is kept too when it fits, if need be in place of the last kept one. Where the first
     x label meets a y label at the origin, the y label gives way on a categorical axis and the x
     label otherwise. Hidden labels get display: none + data-hs-fit-hidden (the core's convention
     for cell labels; svg[data-hs-hidden-ticks] = count) and come back when the chart is wide
     enough. Every value stays in the data table. */
  function thinLabels(list, across, keepLast) {
    var n = list.length;
    if (n < 2) return 0;
    var boxes = list.map(tickBox);
    if (boxes.some(function (b) { return !b; })) return 0;
    var lo = across ? 'x' : 'y', size = across ? 'width' : 'height';
    var gap = across ? 0.25 * (parseFloat(getComputedStyle(list[0]).fontSize) || 12) : 0;
    var clear = function (keep) {
      var s = keep.slice().sort(function (a, b) { return boxes[a][lo] - boxes[b][lo]; });
      for (var i = 1; i < s.length; i++) if (boxes[s[i - 1]][lo] + boxes[s[i - 1]][size] + gap > boxes[s[i]][lo] + 0.01) return false;
      return true;
    };
    var keep = [0];
    for (var k = 1; k <= n; k++) {
      var pick = [];
      for (var i = 0; i < n; i += k) pick.push(i);
      if (!clear(pick)) continue;
      if (keepLast && pick[pick.length - 1] !== n - 1) {
        var plus = pick.concat([n - 1]), swap = pick.slice(0, -1).concat([n - 1]);
        if (clear(plus)) pick = plus; else if (pick.length > 1 && clear(swap)) pick = swap;
      }
      keep = pick;
      break;
    }
    var kept = {};
    keep.forEach(function (i) { kept[i] = true; });
    list.forEach(function (t, i) { if (!kept[i]) hideTick(t); });
    return n - keep.length;
  }
  Chart.prototype.fitTicks = function () {
    var svg = this.svg, vb = svg.viewBox.baseVal, W = vb ? vb.width : 0;
    var xs = this.ticksX, ys = this.ticksY;
    showTicks(xs.concat(ys));
    xs.forEach(function (t) { t.setAttribute('text-anchor', 'middle'); });
    xs.map(tickBox).forEach(function (b, i) {
      if (!b || !b.width) return;
      if (b.x < 0) xs[i].setAttribute('text-anchor', 'start');
      else if (W && b.x + b.width > W) xs[i].setAttribute('text-anchor', 'end');
    });
    var hidden = thinLabels(xs, true, this.xCat) + thinLabels(ys, false, this.yCat);
    var visible = function (t) { return !t.hasAttribute('data-hs-fit-hidden'); };
    var first = null, fb = null;
    xs.filter(visible).forEach(function (t) { var b = tickBox(t); if (b && (!fb || b.x < fb.x)) { first = t; fb = b; } });
    if (first) {
      var meets = ys.filter(visible).filter(function (t) { var b = tickBox(t); return b && b.x < fb.x + fb.width && fb.x < b.x + b.width && b.y < fb.y + fb.height && fb.y < b.y + b.height; });
      if (meets.length) {
        if (this.xCat) meets.forEach(function (t) { hideTick(t); hidden++; });
        else { hideTick(first); hidden++; }
      }
    }
    if (hidden) svg.setAttribute('data-hs-hidden-ticks', hidden); else svg.removeAttribute('data-hs-hidden-ticks');
  };
  /* Update transitions. Marks that stay tween their geometry (setAttrs → HS.tween). A mark that
     enters fades in at its final place; one that leaves fades out and is then removed. Both use
     HS.animate on one channel per mark ('fade'), so a fade that is interrupted (the key leaves
     while still fading in, or comes back while fading out) continues from the opacity on screen;
     a key that comes back takes its fading node back from this.leaving, so a mark is never lost or
     drawn twice. The fade-in has only a from-keyframe: it ends on the mark's own CSS opacity
     (areas and bands are translucent, dimmed series 25 %). --duration-state; instant under
     reduced motion and without hs-motion.js (no tween there either), and never on a first render. */
  function fadeAllowed() { return !!HS.tween && HS.motion.allowed(); }
  /* Reduced motion switched on mid-fade ends every running fade at once (a leaving mark is then
     removed), as hs-motion.js does with tweens. */
  var liveFades = new Set();
  function trackFade(a) {
    if (!a) return a;
    var done = function () { liveFades.delete(a); };
    liveFades.add(a);
    a.finished.then(done, done);
    return a;
  }
  HS.motion.onChange(function (state) {
    if (state === 'reduce') liveFades.forEach(function (a) { try { a.finish(); } catch (e) { /* already settled */ } });
  });
  function fadeIn(n, from) {
    trackFade(HS.animate(n, [{ opacity: from, offset: 0 }], { duration: '--duration-state', easing: '--ease-enter' }, 'fade'));
  }
  Chart.prototype.drop = function (key, n, fade) {
    var self = this;
    var a = fade && n.animate ? trackFade(HS.animate(n, [{ opacity: getComputedStyle(n).opacity }, { opacity: 0 }], { duration: '--duration-state', easing: '--ease-exit' }, 'fade')) : null;
    if (!a) { if (HS.animate.cancel) HS.animate.cancel(n, 'fade'); n.remove(); return; }
    this.leaving.set(key, n);
    a.finished.then(function () { if (self.leaving.get(key) === n) { self.leaving.delete(key); n.remove(); } }, function () { /* interrupted: the node came back */ });
  };
  /* animate=false (first render): every mark is drawn at its final geometry, so a comparison
     chart is readable at once. animate=true (update): marks that already exist tween from where
     they are; entering marks fade in in place; leaving marks fade out. layoutOnly (a re-fit of
     margins / label positions): the data are unchanged, so the data table is not rewritten. */
  Chart.prototype.render = function (spec, animate, layoutOnly) {
    var self = this;
    this.spec = spec;
    var W = spec.width || 640, H = spec.height || 320, auto = this.auto || {}, fit = this.metrics;
    var m = Object.assign({ top: auto.top || MARGIN.top, right: MARGIN.right, bottom: auto.bottom || MARGIN.bottom, left: auto.left || MARGIN.left }, spec.margin || {});
    var iw = W - m.left - m.right, ih = H - m.top - m.bottom;
    var svg = this.svg;
    if (!svg) {
      svg = this.svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-labelledby': this.id + '-t ' + this.id + '-d' });
      el('title', { id: this.id + '-t' }, svg);
      el('desc', { id: this.id + '-d' }, svg);
      this.gGrid = el('g', { class: 'ch-grid', 'aria-hidden': 'true' }, svg);
      this.gAxes = el('g', { class: 'ch-axis', 'aria-hidden': 'true' }, svg);
      this.gMarks = el('g', { 'aria-hidden': 'true' }, svg);
      this.gLabels = el('g', { 'aria-hidden': 'true' }, svg);
      this.gOver = el('g', { 'aria-hidden': 'true' }, svg);
      this.host.insertBefore(svg, this.host.firstChild);
      if (HS.fitText) HS.fitText(this.host.parentElement || this.host);
      if (spec.readout !== false && spec.type !== 'heatmap') this.bindReadout();
    }
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.querySelector('title').textContent = spec.title || '';
    svg.querySelector('desc').textContent = spec.describe || '';
    this.m = m; this.iw = iw; this.ih = ih;
    this.ticksX = []; this.ticksY = []; this.titleX = this.titleY = null;

    if (spec.type === 'heatmap') { this.renderHeat(spec); if (!layoutOnly) this.renderTable(spec); return; }

    var series = spec.series || [];
    var isBar = spec.type === 'bar', stacked = isBar && !!spec.stacked;
    var allPts = [];
    series.forEach(function (s) { s.values.forEach(function (v) { allPts.push(v); }); });
    var xs;
    if (isBar || (spec.x && spec.x.type === 'band')) {
      var cats = (spec.x && spec.x.domain) || Array.from(new Set(allPts.map(function (p) { return p.x; })));
      xs = band(cats, [m.left, m.left + iw], spec.x && spec.x.padding);
    } else {
      var xd = (spec.x && spec.x.domain) || extent(allPts, function (p) { return p.x; });
      xs = linear(xd, [m.left, m.left + iw], spec.x);
    }
    /* centre of a datum along x: the band centre on a band scale (ticks, lines, points, rules,
       annotations and the readout all use it; bars span the band) */
    var cx = xs.bandwidth != null ? function (v) { return xs(v) + xs.bandwidth / 2; } : xs;
    /* stacked bars: [base, top] per datum, positives stacking up from 0, negatives down */
    var stack = null;
    if (stacked) {
      stack = new Map();
      var up = Object.create(null), down = Object.create(null);
      series.forEach(function (s) {
        s.values.forEach(function (p) {
          var k = String(p.x), v = finite(p.y) ? +p.y : 0, acc = v >= 0 ? up : down, base = acc[k] || 0;
          acc[k] = base + v;
          stack.set(p, [base, base + v]);
        });
      });
    }
    var yd;
    if (spec.y && spec.y.domain) yd = spec.y.domain;
    else if (stacked) {
      yd = [0, 0];
      stack.forEach(function (seg) { yd[0] = Math.min(yd[0], seg[1]); yd[1] = Math.max(yd[1], seg[1]); });
    } else {
      yd = extent(allPts.concat(allPts.filter(function (p) { return p.y1 != null; }).map(function (p) { return { y: p.y1 }; }), allPts.filter(function (p) { return p.y0 != null; }).map(function (p) { return { y: p.y0 }; })), function (p) { return p.y; });
      if (isBar || (spec.y && spec.y.zero)) yd = [Math.min(0, yd[0]), Math.max(0, yd[1])];
    }
    var ysc = linear(yd, [m.top + ih, m.top], spec.y);
    this.xs = xs; this.ys = ysc; this.cx = cx;
    this.xCat = xs.bandwidth != null; this.yCat = false;

    /* grid + axes (re-drawn; cheap). Positions come from the measured text (this.metrics, see
       fitMargin); before the first measurement they are the defaults for 12px labels. */
    this.gGrid.innerHTML = ''; this.gAxes.innerHTML = '';
    var yfmt = (spec.y && spec.y.format) || 'auto', xfmt = (spec.x && spec.x.format) || 'auto';
    var yticks = ysc.ticks((spec.y && spec.y.ticks) || 5), ytf = axisFormat(yticks, yfmt);
    var xBase = m.top + ih + (fit ? 6 + fit.xAsc : 18);
    yticks.forEach(function (t) {
      var y = ysc(t);
      el('line', { x1: m.left, x2: m.left + iw, y1: y, y2: y }, self.gGrid);
      var tx = el('text', { x: m.left - 8, y: y, 'text-anchor': 'end', 'dominant-baseline': 'middle', class: 'ch-tick' }, self.gAxes);
      tx.textContent = format(t, ytf);
      self.ticksY.push(tx);
    });
    el('line', { x1: m.left, x2: m.left + iw, y1: m.top + ih, y2: m.top + ih }, this.gAxes);
    if (xs.bandwidth != null) {
      xs.domain.forEach(function (c) {
        var tx = el('text', { x: cx(c), y: xBase, 'text-anchor': 'middle', class: 'ch-tick' }, self.gAxes);
        tx.textContent = typeof xfmt === 'function' ? xfmt(c) : c;
        self.ticksX.push(tx);
      });
    } else {
      var xticks = xs.ticks((spec.x && spec.x.ticks) || 6), xtf = axisFormat(xticks, xfmt);
      xticks.forEach(function (t) {
        var x = xs(t);
        el('line', { x1: x, x2: x, y1: m.top + ih, y2: m.top + ih + 4 }, self.gAxes);
        var tx = el('text', { x: x, y: xBase, 'text-anchor': 'middle', class: 'ch-tick' }, self.gAxes);
        tx.textContent = format(t, xtf);
        self.ticksX.push(tx);
      });
    }
    /* x title: bottom right, its line below the x tick labels; y title: top left, above the top
       y tick label (never above the viewBox) */
    if (spec.x && spec.x.label) {
      this.titleX = el('text', { x: m.left + iw, y: H - (fit ? Math.max(4, fit.tDesc + 1) : 4), 'text-anchor': 'end', class: 'ch-title' }, this.gAxes);
      this.titleX.textContent = spec.x.label;
    }
    if (spec.y && spec.y.label) {
      var yb = m.top - 6;
      if (fit) {
        var topTick = yticks.length ? Math.min.apply(null, yticks.map(ysc)) : m.top;
        yb = Math.max(fit.tAsc + 1, Math.min(yb, topTick - fit.yAbove - 2 - fit.tDesc));
      }
      this.titleY = el('text', { x: 2, y: yb, 'text-anchor': 'start', class: 'ch-title' }, this.gAxes);
      this.titleY.textContent = spec.y.label;
    }

    /* marks, keyed for object constancy */
    var seen = new Set(), fades = animate && fadeAllowed(), entering = [];
    var keep = function (key, factory) {
      seen.add(key);
      var n = self.nodes.get(key), fresh = false;
      if (!n && self.leaving.has(key)) {
        /* left in an earlier update and still fading out: the same node comes back */
        n = self.leaving.get(key); self.leaving.delete(key); self.nodes.set(key, n);
        if (fades) entering.push([n, getComputedStyle(n).opacity]);
        else if (HS.animate.cancel) HS.animate.cancel(n, 'fade');
      }
      if (!n) { n = factory(); self.nodes.set(key, n); fresh = true; if (fades) entering.push([n, 0]); }
      return { node: n, fresh: fresh };
    };
    var moves = function (r) { return animate && !r.fresh; };
    /* error bar: a vertical line from y0 to y1 with a cap at each end. Drawn only when x, y0 and
       y1 are all finite, so no NaN or Infinity reaches the path. */
    var f2 = function (v) { return v.toFixed(2); };
    var whisker = function (s, cls, key, X, p, cap) {
      var a = finite(p.y0) ? ysc(+p.y0) : NaN, b = finite(p.y1) ? ysc(+p.y1) : NaN;
      if (!isFinite(X) || !isFinite(a) || !isFinite(b)) return;
      var r = keep('err:' + s.id + ':' + key, function () { return el('path', null, self.gMarks); });
      r.node.setAttribute('class', cls);
      setAttrs(r.node, { d: 'M' + f2(X) + ',' + f2(a) + 'V' + f2(b) + 'M' + f2(X - cap) + ',' + f2(a) + 'H' + f2(X + cap) + 'M' + f2(X - cap) + ',' + f2(b) + 'H' + f2(X + cap) }, moves(r));
    };
    var nSeries = Math.max(1, series.length), inked = false;
    series.forEach(function (s, si) {
      var cls = s.className || ('ch-s' + ((si % 5) + 1));
      if (isBar) {
        var sub = xs.bandwidth / (stacked ? 1 : nSeries);
        s.values.forEach(function (p) {
          var id = p.key != null ? p.key : p.x;
          var x = xs(p.x) + (stacked ? 0 : si * sub), y, h;
          if (stacked) { var seg = stack.get(p); y = ysc(Math.max(seg[0], seg[1])); h = Math.abs(ysc(seg[0]) - ysc(seg[1])); }
          else { var yb = ysc(HS.clamp(0, ysc.domain[0], ysc.domain[1])), yv = finite(p.y) ? +p.y : 0; y = Math.min(ysc(yv), yb); h = Math.abs(yb - ysc(yv)); }
          var r = keep('bar:' + s.id + ':' + id, function () { return el('rect', { rx: 2 }, self.gMarks); });
          r.node.setAttribute('class', 'ch-bar ' + cls + (p.className ? ' ' + p.className : ''));
          setAttrs(r.node, { x: x, width: Math.max(0, sub - 1), y: y, height: h }, moves(r));
          /* whiskers on grouped bars (a stack has no single value to bracket) */
          var top = y;
          if (s.errorbars && !stacked) {
            whisker(s, 'ch-err ch-err--bar', id, x + sub / 2, p, Math.min(4, sub / 4));
            [p.y0, p.y1].forEach(function (v) { if (finite(v)) top = Math.min(top, ysc(+v)); });
          }
          if (!s.labels) return;
          var lab = keep('barlab:' + s.id + ':' + id, function () { return el('text', { class: 'ch-label', 'text-anchor': 'middle' }, self.gLabels); });
          lab.node.textContent = format(p.y, s.labelFormat || yfmt);
          if (stacked) {
            /* inside the segment, ink by contrast; hidden when the segment is shorter than a line */
            lab.node.setAttribute('dominant-baseline', 'middle');
            lab.node.setAttribute('data-hs-ink', 'ch');
            lab.node._hsInkOn = r.node;
            lab.node._hsSegH = h;
            setAttrs(lab.node, { x: x + sub / 2, y: y + h / 2 }, moves(lab));
            inked = true;
          } else setAttrs(lab.node, { x: x + sub / 2, y: top - 6 }, moves(lab));
        });
        return;
      }
      /* a point with a non-finite x or y is a gap: lines break there, dots and labels skip it */
      var at = function (p, key) { var X = cx(p.x), Y = finite(p[key]) ? ysc(+p[key]) : NaN; return isFinite(X) && isFinite(Y) ? [X, Y] : null; };
      var pts = s.values.map(function (p) { return at(p, 'y'); });
      var drawn = pts.filter(Boolean);
      if (s.band) {
        var bandOk = s.values.filter(function (p) { return at(p, 'y0') && at(p, 'y1'); });
        var upper = bandOk.map(function (p) { return at(p, 'y1'); }), lower = bandOk.map(function (p) { return at(p, 'y0'); }).reverse();
        var b = keep('band:' + s.id, function () { return el('path', null, self.gMarks); });
        b.node.setAttribute('class', 'ch-band ' + cls);
        setAttrs(b.node, { d: bandOk.length > 1 ? pathD(upper.concat(lower)) + 'Z' : '' }, moves(b));
      }
      if (s.area && drawn.length > 1) {
        var base = ysc(HS.clamp(0, ysc.domain[0], ysc.domain[1]));
        var a = keep('area:' + s.id, function () { return el('path', null, self.gMarks); });
        a.node.setAttribute('class', 'ch-area ' + cls);
        setAttrs(a.node, { d: pathD([[drawn[0][0], base]].concat(drawn, [[drawn[drawn.length - 1][0], base]])) + 'Z' }, moves(a));
      }
      if (spec.type !== 'scatter') {
        var l = keep('line:' + s.id, function () { return el('path', null, self.gMarks); });
        l.node.setAttribute('class', 'ch-line ' + cls + (s.dashed ? ' ch-dash' : ''));
        l.node.setAttribute('data-series', s.id);
        setAttrs(l.node, { d: pathD(pts) }, moves(l));
      }
      /* whiskers under the dots: caps 4 units wide each side (at most a quarter of a band) */
      if (s.errorbars) {
        var cap = xs.bandwidth != null ? Math.min(4, xs.bandwidth / 4) : 4;
        s.values.forEach(function (p, i) { whisker(s, 'ch-err ' + cls, p.key != null ? p.key : i, cx(p.x), p, cap); });
      }
      /* dots: scatter, `dots: true`, and any point no line segment can show (a lone point) */
      s.values.forEach(function (p, i) {
        var q = pts[i];
        var lone = q && spec.type !== 'scatter' && !s.dots && !pts[i - 1] && !pts[i + 1];
        if (!q || !(spec.type === 'scatter' || s.dots || lone)) return;
        var d = keep('dot:' + s.id + ':' + (p.key != null ? p.key : i), function () { return el('circle', null, self.gMarks); });
        d.node.setAttribute('class', 'ch-dot ' + cls);
        setAttrs(d.node, { cx: q[0], cy: q[1], r: p.r || s.r || 3.5 }, moves(d));
      });
      if (s.label && drawn.length) {
        var last = drawn[drawn.length - 1];
        var t = keep('lab:' + s.id, function () { return el('text', { class: 'ch-label', 'dominant-baseline': 'middle' }, self.gLabels); });
        t.node.textContent = typeof s.label === 'string' ? s.label : s.name;
        setAttrs(t.node, { x: last[0] + 8, y: last[1] + (s.labelDy || 0) }, moves(t));
      }
    });
    this.nodes.forEach(function (n, key) { if (!seen.has(key)) { self.nodes.delete(key); self.drop(key, n, fades); } });
    entering.forEach(function (e) { fadeIn(e[0], e[1]); });

    /* rules + annotations (overlay) */
    this.gOver.innerHTML = '';
    (spec.rules || []).forEach(function (r) {
      if (!isFinite(r.axis === 'x' ? cx(r.value) : ysc(r.value))) return;
      if (r.axis === 'x') {
        var x = cx(r.value);
        el('line', { class: 'ch-rule', x1: x, x2: x, y1: m.top, y2: m.top + ih }, self.gOver);
        if (r.label) { var t = el('text', { class: 'ch-annot-text', x: x + 6, y: m.top + 12 }, self.gOver); t.textContent = r.label; }
      } else {
        var y = ysc(r.value);
        el('line', { class: 'ch-rule', x1: m.left, x2: m.left + iw, y1: y, y2: y }, self.gOver);
        if (r.label) { var t2 = el('text', { class: 'ch-annot-text', x: m.left + iw, y: y - 6, 'text-anchor': 'end' }, self.gOver); t2.textContent = r.label; }
      }
    });
    (spec.annotations || []).forEach(function (a) {
      var x = cx(a.x), y = ysc(a.y), dx = a.dx || 30, dy = a.dy || -30;
      if (!isFinite(x) || !isFinite(y)) return;
      el('path', { class: 'ch-annot', d: 'M' + x + ',' + y + 'L' + (x + dx * 0.8) + ',' + (y + dy * 0.8) }, self.gOver);
      el('circle', { class: 'ch-marker', cx: x, cy: y, r: 4 }, self.gOver);
      var t = el('text', { class: 'ch-annot-text', x: x + dx, y: y + dy, 'text-anchor': dx < 0 ? 'end' : 'start' }, self.gOver);
      t.textContent = a.text;
    });
    if (inked) {
      this.paintInk();
      this.fitLabels();
    } else inkCharts.delete(this);
    if (!layoutOnly) this.renderTable(spec);
  };
  /* Heatmap updates reuse cells and labels by row / column position with the geometry written at
     once (no tween, no fades: a matrix that changes shape is redrawn in place). */
  Chart.prototype.renderHeat = function (spec) {
    var h = spec.heat, self = this, m = this.m, fit = this.metrics;
    var cw = this.iw / Math.max(1, h.cols.length), rh = this.ih / Math.max(1, h.rows.length);
    var ext = extent([].concat.apply([], h.values), function (v) { return v; }), lo = ext[0], hi = ext[1];
    this.gGrid.innerHTML = ''; this.gAxes.innerHTML = ''; this.gOver.innerHTML = '';
    this.xCat = this.yCat = true;
    h.rows.forEach(function (r, i) { var t = el('text', { x: m.left - 8, y: m.top + i * rh + rh / 2, 'text-anchor': 'end', 'dominant-baseline': 'middle', class: 'ch-tick' }, self.gAxes); t.textContent = r; self.ticksY.push(t); });
    h.cols.forEach(function (c, j) { var t = el('text', { x: m.left + j * cw + cw / 2, y: m.top + self.ih + (fit ? 4 + fit.xAsc : 16), 'text-anchor': 'middle', class: 'ch-tick' }, self.gAxes); t.textContent = c; self.ticksX.push(t); });
    var seen = new Set();
    h.values.forEach(function (row, i) {
      row.forEach(function (v, j) {
        /* a missing value (null, NaN, ±Infinity) gets the empty cell style and a dash */
        var key = 'hm:' + i + ':' + j, level = !finite(v) ? 'none' : hi > lo ? Math.min(7, 1 + Math.floor((v - lo) / (hi - lo) * 6.999)) : 4;
        seen.add(key);
        var n = self.nodes.get(key);
        if (!n) { n = el('rect', null, self.gMarks); self.nodes.set(key, n); }
        setAttrs(n, { x: m.left + j * cw, y: m.top + i * rh, width: cw, height: rh }, false);
        n.setAttribute('class', 'hm-cell hm-' + level);
        if (h.labels === false) return;
        var lk = 'hml:' + i + ':' + j;
        seen.add(lk);
        var t = self.nodes.get(lk);
        if (!t) { t = el('text', { 'text-anchor': 'middle', 'dominant-baseline': 'middle', class: 'hm-label', 'data-hs-ink': 'hm' }, self.gLabels); self.nodes.set(lk, t); }
        t._hsInkOn = n;
        setAttrs(t, { x: m.left + j * cw + cw / 2, y: m.top + i * rh + rh / 2 }, false);
        t.textContent = format(v, h.format || 'auto');
      });
    });
    this.nodes.forEach(function (n, key) { if (!seen.has(key)) { self.nodes.delete(key); self.drop(key, n, false); } });
    this.paintInk();
    /* labels that cannot fit their cell at the rendered size are hidden by the core fit
       (HtmlStyle.fitText); the values stay in the data table */
    if (HS.fitText) HS.fitText(this.host);
  };
  /* Pick the label ink for every [data-hs-ink] label from its mark's computed fill. When neither
     ink reaches 4.5:1 (mid-tone fills), the label keeps body-text polarity (--color-text-strong)
     and gets a halo in --color-text-inverse, so the digits are read against the halo. */
  Chart.prototype.paintInk = function () {
    var labels = this.svg.querySelectorAll('[data-hs-ink]');
    if (!labels.length) { inkCharts.delete(this); return; }
    inkCharts.add(this);
    var strong = HS.color('--color-text-strong', this.host), inverse = HS.color('--color-text-inverse', this.host), memo = {};
    Array.prototype.forEach.call(labels, function (t) {
      var bg = t._hsInkOn; if (!bg) return;
      var fill = getComputedStyle(bg).fill, pick = memo[fill];
      if (!pick) {
        var ci = contrast(fill, inverse), cs = contrast(fill, strong), halo = Math.max(ci, cs) < 4.5;
        pick = memo[fill] = { inv: !halo && ci > cs, halo: halo };
      }
      if (t.getAttribute('data-hs-ink') === 'hm') { t.classList.toggle('hm-label--dark', pick.inv); t.classList.toggle('hm-label--light', !pick.inv); t.classList.toggle('hm-label--halo', pick.halo); }
      else { t.classList.toggle('ch-label--inverse', pick.inv); t.classList.toggle('ch-label--halo', pick.halo); }
    });
  };
  /* Labels inside stacked segments show only when the segment is at least ~1.15 lines tall at
     the current rendered size (re-checked on resize, since label px stay constant). */
  Chart.prototype.fitLabels = function () {
    Array.prototype.forEach.call(this.svg.querySelectorAll('[data-hs-ink="ch"]'), function (t) {
      var fs = parseFloat(getComputedStyle(t).fontSize) || 12;
      t.setAttribute('visibility', (t._hsSegH || 0) >= fs * 1.15 ? 'visible' : 'hidden');
    });
  };
  Chart.prototype.renderTable = function (spec) {
    if (spec.table === false) { if (this.tableEl) { this.tableEl.remove(); this.tableEl = null; } return; }
    var host = this.host.closest('.hs-chart') || this.host.parentElement;
    var det = this.tableEl;
    if (!det) {
      det = this.tableEl = doc.createElement('details');
      det.className = 'hs-chart__data';
      det.innerHTML = '<summary>查看数据表</summary><div class="hs-table-wrap"><table class="hs-table hs-table--dense"></table></div>';
      on(det, 'toggle', function () { if (det.open && HS.scanOverflow) HS.scanOverflow(det); });
      host.appendChild(det);
    }
    var t = $('table', det), html = '';
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var cap = (spec.table && spec.table.caption) || spec.title || '图表数据';
    /* value columns are decimal-aligned (see alignTable) */
    var num = function (head) { return '<th scope="col" class="hs-num" data-align="decimal">' + esc(head) + '</th>'; };
    if (spec.type === 'heatmap') {
      var h = spec.heat;
      html = '<caption>' + esc(cap) + '</caption><thead><tr><th scope="col"></th>' + h.cols.map(num).join('') + '</tr></thead><tbody>' +
        h.values.map(function (row, i) { return '<tr><th scope="row">' + esc(h.rows[i]) + '</th>' + row.map(function (v) { return '<td class="hs-num">' + esc(format(v, h.format || 'auto')) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody>';
    } else {
      var series = spec.series || [];
      var xsAll = [];
      series.forEach(function (s) { s.values.forEach(function (p) { if (xsAll.indexOf(p.x) < 0) xsAll.push(p.x); }); });
      if (this.xs && this.xs.bandwidth != null) { var dom = this.xs.domain; xsAll.sort(function (a, b) { return dom.indexOf(a) - dom.indexOf(b); }); }
      var maxRows = (spec.table && spec.table.maxRows) || 60, stride = Math.max(1, Math.ceil(xsAll.length / maxRows));
      var xlab = (spec.x && spec.x.label) || 'x', yf = (spec.y && spec.y.format) || 'auto', xf = (spec.x && spec.x.format) || 'auto';
      /* one column per series; a series with error bars adds its lower and upper bound */
      var cols = [];
      series.forEach(function (s) {
        var name = s.name || s.id;
        cols.push({ s: s, head: name, key: 'y' });
        if (s.errorbars) { cols.push({ s: s, head: name + ' 下界', key: 'y0' }); cols.push({ s: s, head: name + ' 上界', key: 'y1' }); }
      });
      html = '<caption>' + esc(cap) + (stride > 1 ? '（每 ' + stride + ' 个点取 1 个）' : '') + '</caption><thead><tr><th scope="col">' + esc(xlab) + '</th>' +
        cols.map(function (c) { return num(c.head); }).join('') + '</tr></thead><tbody>' +
        xsAll.filter(function (_, i) { return i % stride === 0 || i === xsAll.length - 1; }).map(function (x) {
          return '<tr><th scope="row">' + esc(typeof x === 'number' ? format(x, xf) : x) + '</th>' + cols.map(function (c) {
            var p = c.s.values.filter(function (q) { return q.x === x; })[0];
            return '<td class="hs-num">' + (p ? esc(format(p[c.key], yf)) : '') + '</td>';
          }).join('') + '</tr>';
        }).join('') + '</tbody>';
    }
    t.innerHTML = html;
    $('.hs-table-wrap', det).setAttribute('aria-label', '数据表：' + (t.caption ? t.caption.textContent.trim() : cap));
    alignTable(t);
  };
  Chart.prototype.bindReadout = function () {
    var self = this, host = this.host;
    var out = host.parentElement && $('.hs-chart__readout', host.closest('.hs-chart') || host.parentElement);
    host.tabIndex = 0;
    host.setAttribute('role', 'group');
    host.setAttribute('aria-label', (this.spec.title || '图表') + '。可用左右方向键逐点读取数值。');
    var cross = el('line', { class: 'ch-rule', y1: 0, y2: 0, 'aria-hidden': 'true', visibility: 'hidden' }, this.svg);
    var idx = -1;
    /* x values in visual order: the band domain order on a band scale, ascending otherwise */
    function xsList() {
      var s = self.spec.series || [], set = [];
      s.forEach(function (ser) { ser.values.forEach(function (p) { if (set.indexOf(p.x) < 0) set.push(p.x); }); });
      if (self.xs && self.xs.bandwidth != null) return self.xs.domain.filter(function (c) { return set.indexOf(c) >= 0; });
      return set.sort(function (a, b) { return a - b; });
    }
    function show(i, speak) {
      var list = xsList(); if (!list.length) return;
      idx = HS.clamp(i, 0, list.length - 1);
      var x = list[idx], px = self.cx(x);
      cross.setAttribute('x1', px); cross.setAttribute('x2', px); cross.setAttribute('y1', self.m.top); cross.setAttribute('y2', self.m.top + self.ih); cross.setAttribute('visibility', 'visible');
      var yf = (self.spec.y && self.spec.y.format) || 'auto';
      var parts = (self.spec.series || []).map(function (s) {
        var p = s.values.filter(function (q) { return q.x === x; })[0];
        if (!p) return null;
        /* with error bars the interval is read out too: "均值 2.0（1.5–2.5）" */
        return (s.name || s.id) + ' ' + format(p.y, yf) + (s.errorbars && finite(p.y0) && finite(p.y1) ? '（' + format(p.y0, yf) + '–' + format(p.y1, yf) + '）' : '');
      }).filter(Boolean);
      var text = ((self.spec.x && self.spec.x.label) || 'x') + ' = ' + (typeof x === 'number' ? format(x, (self.spec.x && self.spec.x.format) || 'auto') : x) + '：' + parts.join('，');
      if (out) out.textContent = text;
      if (speak) HS.announce(text);
    }
    function hide() { cross.setAttribute('visibility', 'hidden'); if (out) out.textContent = out.getAttribute('data-default') || ''; }
    if (out && !out.hasAttribute('data-default')) out.setAttribute('data-default', out.textContent);
    on(host, 'pointermove', function (ev) {
      var r = self.svg.getBoundingClientRect(), vb = self.svg.viewBox.baseVal, px = (ev.clientX - r.left) / r.width * vb.width;
      var list = xsList(), best = 0, bd = Infinity;
      list.forEach(function (x, i) { var d = Math.abs(self.cx(x) - px); if (d < bd) { bd = d; best = i; } });
      show(best, false);
    });
    on(host, 'pointerleave', hide);
    on(host, 'blur', hide);
    on(host, 'keydown', function (ev) {
      var list = xsList();
      if (ev.key === 'ArrowRight') { ev.preventDefault(); show(idx < 0 ? 0 : idx + 1, true); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); show(idx < 0 ? list.length - 1 : idx - 1, true); }
      else if (ev.key === 'Home') { ev.preventDefault(); show(0, true); }
      else if (ev.key === 'End') { ev.preventDefault(); show(list.length - 1, true); }
      else if (ev.key === 'Escape') hide();
    });
  };
  HS.chart = function (host, spec) { host = typeof host === 'string' ? $(host) : host; return new Chart(host, spec); };

  /* ---- Range fill ---------------------------------------------------------------------------
     .hs-range paints its track from --hs-fill. It is kept in sync for every .hs-range: at load,
     on every input event, and by HS.explorable / the playback controller. After setting .value
     from a script, call HS.rangeFill(input) (or dispatch an input event). aria-valuetext is
     written only when the input has data-format or data-unit (explorables always write it). */
  function rangeFill(i, valuetext) {
    if (!i || i.type !== 'range') return;
    var min = parseFloat(i.min), max = parseFloat(i.max), v = parseFloat(i.value);
    if (isNaN(min)) min = 0;
    if (isNaN(max)) max = 100;
    var p = max > min ? HS.clamp((v - min) / (max - min), 0, 1) : 0;
    i.style.setProperty('--hs-fill', (p * 100).toFixed(2) + '%');
    if (valuetext || i.hasAttribute('data-format') || i.hasAttribute('data-unit')) i.setAttribute('aria-valuetext', format(v, i.getAttribute('data-format') || 'auto') + (i.getAttribute('data-unit') || ''));
  }
  HS.rangeFill = function (i) { rangeFill(i); };
  function ownRange(t) { return t && t.matches && t.matches('input[type="range"].hs-range') && !t.closest('[data-hs~="playback"]'); }
  $$('input[type="range"].hs-range').forEach(function (i) { if (ownRange(i)) rangeFill(i); });
  on(doc, 'input', function (ev) { if (ownRange(ev.target)) rangeFill(ev.target); });

  /* ---- Explorable: one model, many views --------------------------------------------- */
  function byName(name, scope) { return $$('[name="' + (window.CSS && CSS.escape ? CSS.escape(name) : name) + '"]', scope); }
  function readInputs(el) {
    var state = {};
    $$('input[name], select[name], textarea[name]', el).forEach(function (i) {
      if (i.type === 'radio') { if (i.checked) state[i.name] = isNaN(+i.value) ? i.value : +i.value; }
      else if (i.type === 'checkbox') state[i.name] = i.checked;
      else if (i.type === 'range' || i.type === 'number') state[i.name] = parseFloat(i.value);
      else state[i.name] = i.value;
    });
    return state;
  }
  function writeInputs(el, values) {
    Object.keys(values).forEach(function (k) {
      byName(k, el).forEach(function (i) {
        if (i.type === 'radio') i.checked = String(i.value) === String(values[k]);
        else if (i.type === 'checkbox') i.checked = !!values[k];
        else i.value = values[k];
      });
    });
  }
  HS.explorable = function (el, model) {
    el = typeof el === 'string' ? $(el) : el;
    var initial = readInputs(el), lastDerived = null;
    /* An element that names a model (data-hs-model on itself or an ancestor) belongs to that
       model only; otherwise it belongs to the explorable that contains it. */
    function owns(node) {
      var named = node.closest('[data-hs-model]');
      if (named && named !== el && !named.contains(el)) return !!el.id && named.getAttribute('data-hs-model') === el.id;
      return el.contains(node);
    }
    function scoped(attr) { return $$('[' + attr + ']', el.id ? doc : el).filter(owns); }
    function update(source) {
      var state = readInputs(el);
      $$('input[type="range"]', el).forEach(function (i) { rangeFill(i, true); });
      var derived = model.compute ? model.compute(state) : {};
      var all = Object.assign({}, state, derived);
      scoped('data-hs-out').forEach(function (o) {
        var key = o.getAttribute('data-hs-out'), v = all[key];
        if (v === undefined) return;
        var f = o.getAttribute('data-format');
        if (typeof v === 'number') {
          if (o.hasAttribute('data-hs-roll') && HS.roll && source !== 'init') HS.roll(o, v, function (x) { return format(x, f || 'auto'); });
          else o.textContent = format(v, f || 'auto');
        } else o.textContent = v;
      });
      if (model.render) model.render(state, derived, { source: source, previous: lastDerived });
      lastDerived = derived;
      el.dispatchEvent(new CustomEvent('hs:change', { detail: { state: state, derived: derived, source: source } }));
      return all;
    }
    on(el, 'input', function (ev) { if (ev.target.name) update('input'); });
    on(el, 'change', function (ev) { if (ev.target.name && ev.target.type !== 'range') update('change'); });
    scoped('data-hs-preset').forEach(function (b) {
      on(b, 'click', function () { try { writeInputs(el, JSON.parse(b.getAttribute('data-hs-preset'))); } catch (e) { HS.report(e, 'preset'); } update('preset'); HS.announce('已应用：' + b.textContent.trim()); });
    });
    scoped('data-hs-reset').forEach(function (b) { on(b, 'click', function () { writeInputs(el, initial); update('reset'); HS.announce('已恢复默认值'); }); });
    /* Scrubbable inline numbers: drag horizontally or use the keyboard. Bound only to the input
       of the model the number belongs to. */
    scoped('data-hs-scrub').forEach(function (v) {
      var name = v.getAttribute('data-hs-scrub');
      if (!name || /^(INPUT|SELECT|TEXTAREA)$/.test(v.tagName)) return;
      var input = byName(name, el)[0];
      if (!input) return;
      v.tabIndex = 0; v.setAttribute('role', 'slider');
      v.setAttribute('aria-label', v.getAttribute('aria-label') || v.getAttribute('data-label') || name);
      /* range inputs default to 0–100 when min / max are not written */
      var lo = function () { var x = parseFloat(input.min); return isNaN(x) ? (input.type === 'range' ? 0 : -Infinity) : x; };
      var hi = function () { var x = parseFloat(input.max); return isNaN(x) ? (input.type === 'range' ? 100 : Infinity) : x; };
      var sync = function () {
        v.setAttribute('aria-valuenow', input.value);
        if (isFinite(lo())) v.setAttribute('aria-valuemin', lo());
        if (isFinite(hi())) v.setAttribute('aria-valuemax', hi());
        v.setAttribute('aria-valuetext', input.getAttribute('aria-valuetext') || v.textContent.trim());
      };
      sync(); on(el, 'hs:change', sync);
      var startX = 0, startV = 0, dragging = false;
      var stepTo = function (val) { var st = parseFloat(input.step) || 1; val = HS.clamp(Math.round(val / st) * st, lo(), hi()); input.value = +val.toFixed(6); update('scrub'); };
      on(v, 'pointerdown', function (ev) { if (ev.button > 0) return; dragging = true; startX = ev.clientX; startV = parseFloat(input.value); try { v.setPointerCapture(ev.pointerId); } catch (e) { /* synthetic pointer */ } ev.preventDefault(); });
      on(v, 'pointermove', function (ev) { if (!dragging) return; var range = isFinite(hi() - lo()) ? hi() - lo() : 100; stepTo(startV + (ev.clientX - startX) / 240 * range); });
      var end = function () { dragging = false; };
      on(v, 'pointerup', end); on(v, 'pointercancel', end); on(v, 'lostpointercapture', end);
      on(v, 'keydown', function (ev) {
        var st = parseFloat(input.step) || 1, cur = parseFloat(input.value), key = ev.key;
        if (key === 'ArrowRight' || key === 'ArrowUp') stepTo(cur + st);
        else if (key === 'ArrowLeft' || key === 'ArrowDown') stepTo(cur - st);
        else if (key === 'PageUp') stepTo(cur + st * 10);
        else if (key === 'PageDown') stepTo(cur - st * 10);
        else if (key === 'Home' && isFinite(lo())) stepTo(lo());
        else if (key === 'End' && isFinite(hi())) stepTo(hi());
        else return;
        ev.preventDefault();
      });
    });
    var api = { update: function () { return update('api'); }, set: function (values) { writeInputs(el, values); return update('api'); }, get state() { return readInputs(el); } };
    el._hsExplorable = api;
    update('init');
    return api;
  };
})();
