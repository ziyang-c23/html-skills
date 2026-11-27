/* html-style · spatial module (after html-style.js; hs-motion.js for FLIP).
   [data-hs~="panzoom"]  infinite canvas: drag pan, pinch & ctrl/⌘+wheel zoom (plain wheel
                         scrolls the page), arrows / + − / 0 on the focused stage, buttons.
   [data-hs~="viewer3d"] canvas point-cloud / wireframe viewer: drag or arrows rotate,
                         + − zoom, optional user-started spin (never under reduced motion or
                         the global pause).
   [data-hs~="graph"]    deterministic force layout sized to the stage, labels placed clear of
                         each other, focusable nodes, neighbour highlight, drag, detail panel
                         and a generated adjacency list.
   [data-hs~="reorder"]  sortable list: pointer drag, keyboard grab mode, up/down buttons.
   Every drag on a pan/zoom canvas or a 3D viewer has a single-pointer alternative (WCAG 2.5.7):
   the module adds the standard on-screen buttons unless the viewport says data-controls="none". */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) return;
  var $ = HS.$, $$ = HS.$$, on = HS.on, doc = document;
  var NS = 'http://www.w3.org/2000/svg';

  /* Viewport furniture shared by the viewers. The overlays (controls, readout, hint, legend)
     sit on the stage from 480px up; below that the CSS stacks them under the stage, and then
     none of them is reported here. Rects are in stage coordinates (px). */
  var OVERLAYS = '.hs-viewport__controls, .hs-viewport__readout, .hs-viewport__hint, .hs-map-legend';
  function overlayRects(vp, stage) {
    var s = stage.getBoundingClientRect(), out = [];
    Array.prototype.forEach.call(vp.children, function (el) {
      if (el === stage || !el.matches(OVERLAYS)) return;
      var o = el.getBoundingClientRect();
      if (!o.width || !o.height || o.right <= s.left || o.left >= s.right || o.bottom <= s.top || o.top >= s.bottom) return;
      out.push({ l: o.left - s.left, t: o.top - s.top, r: o.right - s.left, b: o.bottom - s.top });
    });
    return out;
  }
  /* Free area: every overlay claims a band along the stage edge it hugs (in a corner, the
     cheaper of the two bands). Returns insets { t, r, b, l }; bands never take more than
     60 % of a side. */
  function freeInsets(vp, stage) {
    var s = stage.getBoundingClientRect(), W = s.width, H = s.height, ins = { t: 0, r: 0, b: 0, l: 0 };
    overlayRects(vp, stage).forEach(function (o) {
      var gap = { t: o.t, b: H - o.b, l: o.l, r: W - o.r }, band = { t: o.b, b: H - o.t, l: o.r, r: W - o.l };
      var cost = function (k) { return band[k] * (k === 't' || k === 'b' ? W : H); }, best = 't';
      ['b', 'l', 'r'].forEach(function (k) { if (gap[k] < gap[best] - 1 || (Math.abs(gap[k] - gap[best]) <= 1 && cost(k) < cost(best))) best = k; });
      ins[best] = Math.max(ins[best], band[best]);
    });
    if (H - ins.t - ins.b < H * 0.4) ins.t = ins.b = 0;
    if (W - ins.l - ins.r < W * 0.4) ins.l = ins.r = 0;
    return ins;
  }
  function overlaps(q, o) { return q.l < o.r && q.r > o.l && q.t < o.b && q.b > o.t; }

  /* The control a click inside the viewport belongs to (event delegation on the viewport, so
     buttons added after init work too): the nearest [attr] ancestor of the target that lies in
     this viewport and not inside a nested viewer of the same kind (marked by vp[own]). */
  function control(vp, ev, attr, own) {
    var b = ev.target.closest && ev.target.closest('[' + attr + ']');
    if (!b || !vp.contains(b)) return null;
    for (var p = b.parentElement; p && p !== vp; p = p.parentElement) if (p[own]) return null;
    return b;
  }

  /* Standard on-screen controls: a button for each drag direction, zoom out / in, and fit or
     reset. Buttons the author already wrote (same data-pz / data-v3 value anywhere in the
     viewport) are kept; the missing ones are added to the viewport's own .hs-viewport__controls,
     which is created when there is none. */
  var ICON = {
    left: 'm15 6-6 6 6 6', up: 'm6 15 6-6 6 6', down: 'm6 9 6 6 6-6', right: 'm9 6 6 6-6 6',
    out: 'M5 12h14', 'in': 'M12 5v14M5 12h14', fit: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5',
    reset: 'M4 12a8 8 0 1 0 2.34-5.66M4 4v4h4'
  };
  var PZ_SET = [['left', '向左平移', 0], ['up', '向上平移', 0], ['down', '向下平移', 0], ['right', '向右平移', 0], ['out', '缩小', 1], ['in', '放大', 1], ['fit', '适应窗口', 2]];
  var V3_SET = [['left', '向左转', 0], ['up', '向上转', 0], ['down', '向下转', 0], ['right', '向右转', 0], ['out', '缩小', 1], ['in', '放大', 1], ['reset', '复位视角', 2]];
  function ensureControls(vp, attr, set, label) {
    if (vp.getAttribute('data-controls') === 'none') return;
    var missing = set.filter(function (c) { return !$('[' + attr + '="' + c[0] + '"]', vp); });
    if (!missing.length) return;
    var bar = null;
    Array.prototype.forEach.call(vp.children, function (el) { if (!bar && el.classList.contains('hs-viewport__controls')) bar = el; });
    if (!bar) {
      bar = doc.createElement('div');
      bar.className = 'hs-viewport__controls';
      bar.setAttribute('role', 'group');
      bar.setAttribute('aria-label', label);
      vp.appendChild(bar);
    }
    var group = function (b) { for (var i = 0; i < set.length; i++) if (set[i][0] === b.getAttribute(attr)) return set[i][2]; return -1; };
    missing.forEach(function (c) {
      var b = doc.createElement('button');
      b.type = 'button'; b.className = 'hs-icon-button';
      b.setAttribute(attr, c[0]); b.setAttribute('aria-label', c[1]);
      b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + ICON[c[0]] + '"/></svg>';
      /* Next to the last button of the same group (directions · zoom · fit / reset); a new group
         starts after a divider. */
      var mates = $$('[' + attr + ']', bar).filter(function (x) { return group(x) === c[2]; });
      if (mates.length) { mates[mates.length - 1].insertAdjacentElement('afterend', b); return; }
      if (bar.children.length) { var sep = doc.createElement('span'); sep.className = 'hs-viewport__sep'; sep.setAttribute('aria-hidden', 'true'); bar.appendChild(sep); }
      bar.appendChild(b);
    });
  }

  /* ---- Pan / zoom ------------------------------------------------------------ */
  HS.register('panzoom', function (vp) {
    var stage = $('.hs-viewport__stage', vp) || vp, world = $('.hs-world', vp);
    var readout = function () { return $('[data-pz-readout]', vp); }; /* looked up when used: a readout may be added later */
    var s = { x: 0, y: 0, z: 1 }, min = parseFloat(vp.getAttribute('data-min')) || 0.3, max = parseFloat(vp.getAttribute('data-max')) || 3;
    var touched = false; /* becomes true once the reader pans or zooms; an explicit fit clears it */
    stage.tabIndex = 0;
    stage.setAttribute('role', 'group');
    stage.setAttribute('aria-roledescription', '可平移缩放的画布');
    if (!stage.hasAttribute('aria-label')) stage.setAttribute('aria-label', '画布。方向键平移，加号与减号缩放，0 复位。');
    ensureControls(vp, 'data-pz', PZ_SET, '画布控制');
    function apply(announceIt) {
      vp.style.setProperty('--hs-pan-x', s.x.toFixed(1) + 'px');
      vp.style.setProperty('--hs-pan-y', s.y.toFixed(1) + 'px');
      vp.style.setProperty('--hs-zoom', s.z.toFixed(3));
      var text = '缩放 ' + Math.round(s.z * 100) + '%，偏移 ' + Math.round(s.x) + ', ' + Math.round(s.y), ro = readout();
      if (ro) ro.textContent = text;
      if (announceIt) HS.announce(text);
    }
    function zoomAt(f, cx, cy) {
      var nz = HS.clamp(s.z * f, min, max); f = nz / s.z;
      s.x = cx - (cx - s.x) * f; s.y = cy - (cy - s.y) * f; s.z = nz;
      apply();
    }
    /* Keys and buttons zoom about the centre of the free area (the stage minus overlay bands). */
    function center() {
      if (stage === vp) { var q = stage.getBoundingClientRect(); return [q.width / 2, q.height / 2]; }
      var r = stage.getBoundingClientRect(), i = freeInsets(vp, stage);
      return [i.l + (r.width - i.l - i.r) / 2, i.t + (r.height - i.t - i.b) / 2];
    }
    /* World-space boxes of the world's direct children. Measured with getBoundingClientRect, so
       HTML and SVG children both work, then mapped back through the current pan / zoom. */
    function boxes() {
      var kids = world.children, wr = world.getBoundingClientRect(), z = s.z || 1, out = [];
      for (var i = 0; i < kids.length; i++) {
        var q = kids[i].getBoundingClientRect();
        if (!q.width && !q.height) continue;
        var l = (q.left - wr.left) / z, t = (q.top - wr.top) / z;
        out.push({ l: l, t: t, r: l + q.width / z, b: t + q.height / z });
      }
      return out;
    }
    /* Fit: the largest zoom (≤ 1, within data-min / data-max) at which the content, centred,
       keeps `pad` from the stage edges and stays clear of every overlay on the stage. Tried
       centred in the whole stage and centred in the free area beside the overlay bands; the
       bigger zoom wins (the whole stage on a tie, which is the plain centred fit when no overlay
       is in the way). announceIt === false for automatic fits (initial layout, resize). */
    function fit(announceIt) {
      var speak = announceIt !== false;
      if (!world) { s.x = 0; s.y = 0; s.z = 1; apply(speak); return; }
      /* Two passes when overlays are present: the first writes the readout, whose new size the
         second respects. */
      for (var pass = 0; pass < 2; pass++) {
        var more = fitOnce();
        if (more === null) { apply(false); return; } /* hidden or empty: nothing to fit yet */
        apply(false);
        if (!more) break;
      }
      if (speak) apply(true);
    }
    function fitOnce() {
      var rects = boxes(), r = stage.getBoundingClientRect();
      if (!rects.length || !r.width || !r.height) return null;
      var x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
      rects.forEach(function (q) { x0 = Math.min(x0, q.l); y0 = Math.min(y0, q.t); x1 = Math.max(x1, q.r); y1 = Math.max(y1, q.b); });
      var w = x1 - x0, h = y1 - y0, pad = Math.min(32, Math.min(r.width, r.height) / 8);
      if (!(w > 0 && h > 0)) return null;
      /* Overlays with an 8px breathing gap, so content never touches the controls or the readout. */
      var obs = stage === vp ? [] : overlayRects(vp, stage).map(function (o) { return { l: o.l - 8, t: o.t - 8, r: o.r + 8, b: o.b + 8 }; });
      function attempt(a, force) {
        var aw = a.r - a.l, ah = a.b - a.t;
        var at = function (z) { return [a.l + (aw - w * z) / 2 - x0 * z, a.t + (ah - h * z) / 2 - y0 * z]; };
        var clear = function (z) {
          var p = at(z);
          return rects.every(function (q) { var t = { l: p[0] + q.l * z, t: p[1] + q.t * z, r: p[0] + q.r * z, b: p[1] + q.b * z }; return obs.every(function (o) { return !overlaps(t, o); }); });
        };
        var hi = HS.clamp(Math.min((aw - pad * 2) / w, (ah - pad * 2) / h), min, Math.min(1, max)), lo = min;
        if (force || clear(hi)) return { z: hi, p: at(hi) };
        if (!clear(lo)) return null;
        for (var k = 0; k < 24; k++) { var m = (lo + hi) / 2; if (clear(m)) lo = m; else hi = m; }
        return { z: lo, p: at(lo) };
      }
      var whole = { l: 0, t: 0, r: r.width, b: r.height }, best = attempt(whole, !obs.length);
      if (obs.length) {
        var ins = freeInsets(vp, stage), free = { l: ins.l, t: ins.t, r: r.width - ins.r, b: r.height - ins.b };
        var alt = attempt(free, false);
        if (!best || (alt && alt.z > best.z + 1e-3)) best = alt;
        if (!best) best = attempt(free, true); /* nothing clears the overlays: fit the free area */
      }
      s.z = best.z; s.x = best.p[0]; s.y = best.p[1];
      return obs.length > 0 && !!readout();
    }
    var pts = new Map(), start = null;
    on(stage, 'pointerdown', function (ev) {
      if (ev.target.closest('a, button, input, [data-pz-ignore]')) return;
      try { stage.setPointerCapture(ev.pointerId); } catch (e) { /* synthetic pointer */ }
      pts.set(ev.pointerId, [ev.clientX, ev.clientY]);
      start = snapshot();
      touched = true;
    });
    function snapshot() {
      var p = Array.from(pts.values()), r = stage.getBoundingClientRect();
      var mid = p.length === 2 ? [(p[0][0] + p[1][0]) / 2 - r.left, (p[0][1] + p[1][1]) / 2 - r.top] : p.length ? [p[0][0] - r.left, p[0][1] - r.top] : [0, 0];
      return { s: { x: s.x, y: s.y, z: s.z }, mid: mid, d: p.length === 2 ? Math.hypot(p[0][0] - p[1][0], p[0][1] - p[1][1]) : 0 };
    }
    on(stage, 'pointermove', function (ev) {
      if (!pts.has(ev.pointerId)) return;
      pts.set(ev.pointerId, [ev.clientX, ev.clientY]);
      var now = snapshot();
      if (pts.size === 2 && start.d) {
        var nz = HS.clamp(start.s.z * now.d / start.d, min, max), f = nz / start.s.z;
        s.z = nz; s.x = now.mid[0] - (start.mid[0] - start.s.x) * f; s.y = now.mid[1] - (start.mid[1] - start.s.y) * f;
      } else if (pts.size === 1) {
        s.x = start.s.x + now.mid[0] - start.mid[0]; s.y = start.s.y + now.mid[1] - start.mid[1];
      }
      apply();
    });
    function up(ev) { pts.delete(ev.pointerId); start = pts.size ? snapshot() : null; if (!pts.size) apply(false); }
    on(stage, 'pointerup', up); on(stage, 'pointercancel', up);
    on(stage, 'wheel', function (ev) {
      if (!(ev.ctrlKey || ev.metaKey)) return; /* plain wheel scrolls the page: no scroll-jacking */
      ev.preventDefault();
      touched = true;
      var r = stage.getBoundingClientRect();
      zoomAt(Math.exp(-ev.deltaY * 0.0022), ev.clientX - r.left, ev.clientY - r.top);
    }, { passive: false });
    /* Keys and on-screen buttons share one path: `ev` is a keydown event or a { key } literal. */
    function act(ev) {
      var step = ev.shiftKey ? 160 : 40, c = center(), handled = true;
      if (ev.key === 'ArrowLeft') s.x += step; else if (ev.key === 'ArrowRight') s.x -= step;
      else if (ev.key === 'ArrowUp') s.y += step; else if (ev.key === 'ArrowDown') s.y -= step;
      else if (ev.key === '+' || ev.key === '=') { zoomAt(1.25, c[0], c[1]); handled = 'zoom'; }
      else if (ev.key === '-' || ev.key === '_') { zoomAt(0.8, c[0], c[1]); handled = 'zoom'; }
      else if (ev.key === '0' || ev.key === 'Home') { fit(false); handled = 'fit'; }
      else handled = false;
      if (handled) { touched = handled !== 'fit'; if (handled === true) apply(); }
      return handled;
    }
    on(stage, 'keydown', function (ev) {
      if (act(ev)) { ev.preventDefault(); clearTimeout(stage._t); stage._t = setTimeout(function () { apply(true); }, 450); }
    });
    var KEYS = { left: 'ArrowLeft', right: 'ArrowRight', up: 'ArrowUp', down: 'ArrowDown', 'in': '+', out: '-', fit: '0' };
    on(vp, 'click', function (ev) {
      var b = control(vp, ev, 'data-pz', '_hsPanzoom');
      if (b) { act({ key: KEYS[b.getAttribute('data-pz')] || '0' }); apply(true); }
    });
    /* Fit silently once laid out, and again when the stage changes size or fonts arrive, until the
       reader pans or zooms (a canvas that starts hidden, e.g. in a closed tab, fits when shown). */
    var autoFit = function () { if (!touched) fit(false); };
    if (window.ResizeObserver) new ResizeObserver(autoFit).observe(stage); else requestAnimationFrame(autoFit);
    if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(autoFit);
    vp._hsPanzoom = { fit: fit, state: s };
  });

  /* ---- 3D viewer (canvas) ------------------------------------------------------------- */
  var GEN = {
    torus: function (n) { var p = []; for (var i = 0; i < n; i++) { var u = (i / n) * Math.PI * 2 * 1, v = ((i * 0.6180339887) % 1) * Math.PI * 2, R = 1, r = 0.38; p.push([(R + r * Math.cos(v)) * Math.cos(u * 1), r * Math.sin(v), (R + r * Math.cos(v)) * Math.sin(u)]); } return p; },
    sphere: function (n) { var p = [], g = Math.PI * (3 - Math.sqrt(5)); for (var i = 0; i < n; i++) { var y = n > 1 ? 1 - (i / (n - 1)) * 2 : 0, rad = Math.sqrt(1 - y * y), th = g * i; p.push([Math.cos(th) * rad, y, Math.sin(th) * rad]); } return p; },
    helix: function (n) { var p = []; for (var i = 0; i < n; i++) { var t = i / n * Math.PI * 8; p.push([Math.cos(t) * 0.7, (i / n) * 2 - 1, Math.sin(t) * 0.7]); } return p; },
    /* Lorenz system, σ=10 ρ=28 β=8/3, RK4 dt=0.005 from (1,1,1); 1 000 transient steps are
       discarded, then n points are sampled evenly from 12 000 steps (60 time units) so both
       wings appear. Coordinates are centred and scaled to the unit box for display only. */
    lorenz: function (n) {
      var s = 10, r = 28, b = 8 / 3, dt = 0.005, x = 1, y = 1, z = 1, raw = [], total = 12000, skip = 1000;
      function f(x, y, z) { return [s * (y - x), x * (r - z) - y, x * y - b * z]; }
      for (var i = 0; i < total + skip; i++) {
        var k1 = f(x, y, z), k2 = f(x + dt / 2 * k1[0], y + dt / 2 * k1[1], z + dt / 2 * k1[2]), k3 = f(x + dt / 2 * k2[0], y + dt / 2 * k2[1], z + dt / 2 * k2[2]), k4 = f(x + dt * k3[0], y + dt * k3[1], z + dt * k3[2]);
        x += dt / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]); y += dt / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]); z += dt / 6 * (k1[2] + 2 * k2[2] + 2 * k3[2] + k4[2]);
        if (i >= skip) raw.push([x, z, y]);
      }
      var stride = Math.max(1, Math.floor(raw.length / n)), pts = [];
      for (i = 0; i < raw.length && pts.length < n; i += stride) pts.push(raw[i]);
      var lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
      pts.forEach(function (p) { for (var k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]); } });
      var half = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2;
      return pts.map(function (p) { return [0, 1, 2].map(function (k) { return (p[k] - (lo[k] + hi[k]) / 2) / half; }); });
    },
    icosahedron: function () {
      var t = (1 + Math.sqrt(5)) / 2, v = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]];
      var k = Math.hypot(1, t); return v.map(function (p) { return [p[0] / k, p[1] / k, p[2] / k]; });
    }
  };
  function icoEdges(pts) {
    var e = [], d0 = Infinity;
    for (var i = 0; i < pts.length; i++) for (var j = i + 1; j < pts.length; j++) { var d = Math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1], pts[i][2] - pts[j][2]); if (d < d0 - 1e-6) d0 = d; }
    for (i = 0; i < pts.length; i++) for (j = i + 1; j < pts.length; j++) { var dd = Math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1], pts[i][2] - pts[j][2]); if (Math.abs(dd - d0) < 1e-3) e.push([i, j]); }
    return e;
  }
  HS.viewer3d = function (vp, opts) {
    vp = typeof vp === 'string' ? $(vp) : vp;
    opts = opts || {};
    var stage = $('.hs-viewport__stage', vp);
    if (!stage) return;
    var canvas = $('canvas', stage);
    var readout = function () { return $('[data-v3-readout]', vp); }; /* looked up when used: a readout may be added later */
    if (!canvas) { canvas = doc.createElement('canvas'); stage.appendChild(canvas); }
    canvas.setAttribute('aria-hidden', 'true');
    var ctx = canvas.getContext('2d');
    var gen = vp.getAttribute('data-generator') || opts.generator, n = parseInt(vp.getAttribute('data-count'), 10) || opts.count || 2400;
    var pts = opts.points || (GEN[gen] ? GEN[gen](n) : GEN.sphere(n));
    var edges = opts.edges || (gen === 'icosahedron' ? icoEdges(pts) : []);
    var num = function (v, d) { var x = parseFloat(v); return isFinite(x) ? x : d; }; /* 0 is a valid angle */
    var view = { yaw: num(vp.getAttribute('data-yaw'), -0.6), pitch: num(vp.getAttribute('data-pitch'), 0.35), zoom: 1 };
    var initial = { yaw: view.yaw, pitch: view.pitch, zoom: 1 };
    var spinning = false, raf = 0, visible = true, dpr = 1, W = 0, H = 0;
    var cx = 0, cy = 0, base = 1; /* where the cloud is centred and its scale at zoom 1 (see frame) */
    var palette = [];
    function colors() { palette = ['--color-seq-3', '--color-seq-4', '--color-seq-5', '--color-seq-6', '--color-seq-7'].map(function (c) { return HS.color(c, vp); }); vp._edge = HS.color('--color-accent', vp); }
    stage.tabIndex = 0;
    stage.setAttribute('role', 'img');
    stage.setAttribute('aria-roledescription', '可旋转的三维视图');
    if (!stage.hasAttribute('aria-label')) stage.setAttribute('aria-label', (vp.getAttribute('data-label') || '三维点云') + '，共 ' + pts.length + ' 个点。拖动或方向键旋转，加号与减号缩放，0 复位。');
    ensureControls(vp, 'data-v3', V3_SET, '视图控制');
    var ys = pts.map(function (p) { return p[1]; }), ymin = Math.min.apply(null, ys), ymax = Math.max.apply(null, ys);
    /* Centre and scale at zoom 1: 0.36 × the shorter side, as large as that and still clear of
       the overlays on the stage (a projected point lies within about 1.15 × scale of the centre).
       Tried at the stage centre and at the centre of the free area; the larger cloud wins. */
    function frame() {
      var obs = overlayRects(vp, stage), ins = freeInsets(vp, stage);
      var room = function (x, y, cap) {
        obs.forEach(function (o) { var dx = Math.max(o.l - x, 0, x - o.r), dy = Math.max(o.t - y, 0, y - o.b); cap = Math.min(cap, Math.sqrt(dx * dx + dy * dy) / 1.15); });
        return cap;
      };
      var fw = W - ins.l - ins.r, fh = H - ins.t - ins.b, fx = ins.l + fw / 2, fy = ins.t + fh / 2;
      var a = room(W / 2, H / 2, Math.min(W, H) * 0.36), b = room(fx, fy, Math.min(fw, fh) * 0.36);
      if (a >= b - 0.5) { cx = W / 2; cy = H / 2; base = a; } else { cx = fx; cy = fy; base = b; }
      base = Math.max(base, Math.min(W, H) * 0.12);
    }
    function resize() {
      var r = stage.getBoundingClientRect(); dpr = Math.min(2, window.devicePixelRatio || 1);
      W = Math.max(1, r.width); H = Math.max(1, r.height);
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      draw(); /* fills the readout first: its size is part of the frame */
      frame(); draw();
    }
    function draw() {
      if (!palette.length) colors();
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);
      var cy0 = Math.cos(view.yaw), sy = Math.sin(view.yaw), cp = Math.cos(view.pitch), sp = Math.sin(view.pitch);
      var scale = base * view.zoom, cam = 3.2;
      var proj = pts.map(function (p, i) {
        var x = p[0] * cy0 - p[2] * sy, z = p[0] * sy + p[2] * cy0, y = p[1] * cp - z * sp; z = p[1] * sp + z * cp;
        var k = cam / (cam + z);
        return { x: cx + x * scale * k, y: cy - y * scale * k, z: z, k: k, i: i };
      });
      if (edges.length) {
        ctx.strokeStyle = vp._edge; ctx.lineWidth = 1.25; ctx.globalAlpha = 0.7;
        ctx.beginPath(); edges.forEach(function (e) { ctx.moveTo(proj[e[0]].x, proj[e[0]].y); ctx.lineTo(proj[e[1]].x, proj[e[1]].y); }); ctx.stroke();
      }
      proj.sort(function (a, b) { return b.z - a.z; });
      proj.forEach(function (q) {
        var t = (pts[q.i][1] - ymin) / ((ymax - ymin) || 1), c = palette[Math.min(palette.length - 1, Math.floor(t * palette.length))];
        ctx.globalAlpha = HS.clamp(0.35 + (1 - (q.z + 1) / 2) * 0.65, 0.2, 1);
        ctx.fillStyle = c;
        var rad = (edges.length ? 4 : 1.6) * q.k;
        ctx.beginPath(); ctx.arc(q.x, q.y, rad, 0, Math.PI * 2); ctx.fill();
      });
      ctx.globalAlpha = 1;
      var ro = readout();
      if (ro) ro.innerHTML = '偏航 <b>' + Math.round(view.yaw * 180 / Math.PI) + '°</b>，俯仰 <b>' + Math.round(view.pitch * 180 / Math.PI) + '°</b>，缩放 <b>' + Math.round(view.zoom * 100) + '%</b>';
    }
    function spinTick() { if (!spinning || !visible) { raf = 0; return; } view.yaw += 0.006; draw(); raf = requestAnimationFrame(spinTick); }
    function setSpin(v) {
      spinning = v && HS.motion.ambientAllowed();
      $$('[data-v3="spin"]', vp).forEach(function (b) { b.setAttribute('aria-pressed', spinning ? 'true' : 'false'); });
      if (spinning && !raf) raf = requestAnimationFrame(spinTick);
    }
    /* One drag at a time, bound to the pointer that started it; it ends on up, cancel
       (the system took the touch over) or lost capture. */
    var drag = null;
    on(stage, 'pointerdown', function (ev) {
      try { stage.setPointerCapture(ev.pointerId); } catch (e) { /* synthetic pointer */ }
      drag = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, yaw: view.yaw, pitch: view.pitch };
      setSpin(false);
    });
    on(stage, 'pointermove', function (ev) {
      if (!drag || ev.pointerId !== drag.id) return;
      view.yaw = drag.yaw + (ev.clientX - drag.x) * 0.008;
      view.pitch = HS.clamp(drag.pitch + (ev.clientY - drag.y) * 0.008, -1.45, 1.45);
      draw();
    });
    var endDrag = function (ev) { if (drag && ev.pointerId === drag.id) drag = null; };
    on(stage, 'pointerup', endDrag); on(stage, 'pointercancel', endDrag); on(stage, 'lostpointercapture', endDrag);
    on(stage, 'wheel', function (ev) { if (!(ev.ctrlKey || ev.metaKey)) return; ev.preventDefault(); view.zoom = HS.clamp(view.zoom * Math.exp(-ev.deltaY * 0.002), 0.4, 3); draw(); }, { passive: false });
    /* Keys and on-screen buttons share one path: `ev` is a keydown event or a { key } literal.
       Any of them stops the spin; the readout is announced once the reader pauses. */
    function act(ev) {
      var st = ev.shiftKey ? 0.26 : 0.087, ok = true;
      if (ev.key === 'ArrowLeft') view.yaw -= st; else if (ev.key === 'ArrowRight') view.yaw += st;
      else if (ev.key === 'ArrowUp') view.pitch = HS.clamp(view.pitch - st, -1.45, 1.45); else if (ev.key === 'ArrowDown') view.pitch = HS.clamp(view.pitch + st, -1.45, 1.45);
      else if (ev.key === '+' || ev.key === '=') view.zoom = HS.clamp(view.zoom * 1.2, 0.4, 3); else if (ev.key === '-') view.zoom = HS.clamp(view.zoom / 1.2, 0.4, 3);
      else if (ev.key === '0' || ev.key === 'Home') { view.yaw = initial.yaw; view.pitch = initial.pitch; view.zoom = 1; }
      else ok = false;
      if (ok) { setSpin(false); draw(); clearTimeout(stage._t); stage._t = setTimeout(function () { var ro = readout(); if (ro) HS.announce(ro.textContent); }, 500); }
      return ok;
    }
    on(stage, 'keydown', function (ev) { if (act(ev)) ev.preventDefault(); });
    var KEYS = { left: 'ArrowLeft', right: 'ArrowRight', up: 'ArrowUp', down: 'ArrowDown', 'in': '+', out: '-', reset: '0' };
    on(vp, 'click', function (ev) {
      var b = control(vp, ev, 'data-v3', '_hsViewer3d');
      if (!b) return;
      var k = b.getAttribute('data-v3');
      if (k === 'spin') setSpin(!spinning); else if (KEYS[k]) act({ key: KEYS[k] });
    });
    if (window.ResizeObserver) new ResizeObserver(resize).observe(stage); else on(window, 'resize', resize);
    if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { if (W) { frame(); draw(); } });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { visible = es[0].isIntersecting; if (visible && spinning && !raf) raf = requestAnimationFrame(spinTick); }).observe(vp);
    on(doc, 'visibilitychange', function () { if (doc.hidden) setSpin(false); });
    /* reduced motion and the global pause both stop the spin; neither restarts it */
    HS.motion.onChange(function () { if (!HS.motion.ambientAllowed()) setSpin(false); colors(); draw(); });
    /* Colours are resolved in the viewport's own scheme, which follows the system scheme and any
       data-theme, class or data-surface on the viewport or one of its ancestors (a page that
       switches a section's theme or toggles a lit plate around it). One MutationObserver per viewer
       watches only that chain of elements (re-attached when the viewport moves); the system scheme
       has its own listener. A redraw happens only when a resolved colour actually changed. */
    function recolor() {
      var before = palette.join('|') + '|' + vp._edge;
      colors();
      if (palette.join('|') + '|' + vp._edge !== before) draw();
    }
    var chain = [], themeMo = window.MutationObserver ? new MutationObserver(function () { watchChain(); recolor(); }) : null;
    function watchChain() {
      if (!themeMo) return;
      var now = [];
      for (var el = vp; el; el = el.parentElement) now.push(el);
      if (now.length === chain.length && now.every(function (el, k) { return el === chain[k]; })) return;
      themeMo.disconnect();
      chain = now;
      chain.forEach(function (el) { themeMo.observe(el, { attributes: true, attributeFilter: ['data-theme', 'class', 'data-surface'] }); });
    }
    watchChain();
    var schemeMq = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)');
    if (schemeMq && schemeMq.addEventListener) schemeMq.addEventListener('change', recolor);
    else if (schemeMq && schemeMq.addListener) schemeMq.addListener(recolor);
    resize();
    var api = { draw: draw, view: view, setSpin: setSpin, recolor: function () { watchChain(); colors(); draw(); } };
    vp._hsViewer3d = api;
    return api;
  };
  HS.register('viewer3d', function (vp) { HS.viewer3d(vp); });

  /* ---- Graph explorer ------------------------------------------------------------------ */
  /* Layout in the stage's own pixels (the SVG viewBox is the stage size, so a radius or a
     label width in px is what the reader sees). Nothing random: the same data at the same
     size always gives the same picture.
     1 start   nodes on a circle in depth-first order from the best connected node, so
               neighbours start side by side (a ring starts as a polygon, a branch together);
     2 shape   d3-force style springs (weighted by degree), all-pairs repulsion, weak gravity,
               300 cooling ticks, in link units;
     3 fit     each axis scaled so the footprints (node + label) fill the area, at most 2:1,
               and links no longer than 150px on average, so a small graph stays compact;
     4 relax   footprints stop overlapping, an edge keeps clear of nodes it does not join, every
               footprint stays inside the area (only nodes that would leave it are held back);
     5 labels  highest degree first, each label takes the spot around its node (above, below,
               right, left, diagonals) that covers the fewest labels, nodes and edges; then up to
               three rounds in which every label re-picks against all the others.
     R: node radii, LW: label widths, LH: label line height (px); returns { x, y, lab }, where
     lab[i] = { rect, anchor, k } and k is the spot (0 above … 7 lower left, see LABEL_SPOTS).
     The labels the reader finally sees are decided after this, by placeLabels in the explorer:
     there overlaps are not a cost but a reason to move or hide a label. */
  var LABEL_GAP = 3; /* px between a dot's edge and its label */
  /* Liang–Barsky: does the segment (x1, y1)–(x2, y2) enter the rect r = [l, t, r, b]? */
  function crosses(x1, y1, x2, y2, r) {
    var t0 = 0, t1 = 1, ddx = x2 - x1, ddy = y2 - y1, P = [-ddx, ddx, -ddy, ddy], Q = [x1 - r[0], r[2] - x1, y1 - r[1], r[3] - y1];
    for (var m = 0; m < 4; m++) {
      if (P[m] === 0) { if (Q[m] < 0) return false; continue; }
      var tt = Q[m] / P[m];
      if (P[m] < 0) { if (tt > t1) return false; if (tt > t0) t0 = tt; } else { if (tt < t0) return false; if (tt < t1) t1 = tt; }
    }
    return true;
  }
  /* The eight label spots around a dot of radius r at (x, y), for a label h px tall: text anchor
     point, text-anchor and preference rank (above and below first, then the sides, then the
     diagonals). */
  function labelSpots(x, y, r, h) {
    var dd = r + LABEL_GAP, dg = r * 0.72 + LABEL_GAP;
    return [
      [x, y - dd - h / 2, 'middle', 0], [x, y + dd + h / 2, 'middle', 1],
      [x + dd + 1, y, 'start', 2], [x - dd - 1, y, 'end', 2],
      [x + dg, y - dg - h / 2, 'start', 3], [x - dg, y - dg - h / 2, 'end', 3],
      [x + dg, y + dg + h / 2, 'start', 4], [x - dg, y + dg + h / 2, 'end', 4]
    ];
  }
  function layout(n, pairs, box, R, LW, LH) {
    var i, j, k, it, X = new Float64Array(n), Y = new Float64Array(n), VX = new Float64Array(n), VY = new Float64Array(n);
    var deg = new Float64Array(n), adj = [];
    for (i = 0; i < n; i++) adj.push([]);
    pairs.forEach(function (p) { deg[p[0]]++; deg[p[1]]++; adj[p[0]].push(p[1]); adj[p[1]].push(p[0]); });
    var W = Math.max(1, box.x1 - box.x0), H = Math.max(1, box.y1 - box.y0), GAP = 4, LG = LABEL_GAP, LMAX = 150;
    var HW = [], UP = [], DN = [];
    for (i = 0; i < n; i++) { HW[i] = Math.max(R[i], LW[i] / 2) + GAP / 2; UP[i] = R[i] + LG + LH + GAP / 2; DN[i] = R[i] + GAP / 2; }
    var byDeg = function (a, b) { return deg[b] - deg[a] || a - b; };
    var roots = [], order = [], seen = new Uint8Array(n);
    for (i = 0; i < n; i++) roots.push(i);
    roots.sort(byDeg);
    roots.forEach(function (r0) {
      var stack = [r0];
      while (stack.length) {
        var v = stack.pop();
        if (seen[v]) continue;
        seen[v] = 1; order.push(v);
        adj[v].slice().sort(byDeg).reverse().forEach(function (u) { if (!seen[u]) stack.push(u); });
      }
    });
    var rad = Math.max(10, 30 * n / (2 * Math.PI));
    order.forEach(function (v, q) { var a = q / n * 2 * Math.PI; X[v] = rad * Math.cos(a); Y[v] = rad * Math.sin(a); });

    var str = pairs.map(function (p) { return 1 / Math.max(1, Math.min(deg[p[0]], deg[p[1]])); });
    var bias = pairs.map(function (p) { return deg[p[0]] / ((deg[p[0]] + deg[p[1]]) || 1); });
    var alpha = 1, decay = 1 - Math.pow(0.001, 1 / 300);
    for (it = 0; it < 300; it++) {
      alpha -= alpha * decay;
      for (k = 0; k < pairs.length; k++) {
        var a = pairs[k][0], b = pairs[k][1];
        var dx = X[b] + VX[b] - X[a] - VX[a] || 1e-6, dy = Y[b] + VY[b] - Y[a] - VY[a] || 1e-6;
        var l = Math.sqrt(dx * dx + dy * dy); l = (l - 30) / l * alpha * str[k]; dx *= l; dy *= l;
        VX[b] -= dx * bias[k]; VY[b] -= dy * bias[k]; VX[a] += dx * (1 - bias[k]); VY[a] += dy * (1 - bias[k]);
      }
      for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) {
        var ex = X[j] - X[i] || 1e-6, ey = Y[j] - Y[i], l2 = ex * ex + ey * ey;
        if (l2 < 1) l2 = Math.sqrt(l2);
        var w = -30 * alpha / l2;
        VX[i] += ex * w; VY[i] += ey * w; VX[j] -= ex * w; VY[j] -= ey * w;
      }
      for (i = 0; i < n; i++) { VX[i] -= X[i] * 0.05 * alpha; VY[i] -= Y[i] * 0.05 * alpha; X[i] += (VX[i] *= 0.6); Y[i] += (VY[i] *= 0.6); }
    }

    var span = function (P, sc, lo, hi) { var a = Infinity, b = -Infinity; for (var i = 0; i < n; i++) { a = Math.min(a, P[i] * sc - lo[i]); b = Math.max(b, P[i] * sc + hi[i]); } return [a, b]; };
    var maxScale = function (P, lo, hi, room) {
      var s0 = 0, s1 = 1, sp;
      while ((sp = span(P, s1, lo, hi))[1] - sp[0] < room && s1 < 1e6) s1 *= 2;
      for (var q = 0; q < 50; q++) { var m = (s0 + s1) / 2; sp = span(P, m, lo, hi); if (sp[1] - sp[0] <= room) s0 = m; else s1 = m; }
      return s0;
    };
    var sx = maxScale(X, HW, HW, W), sy = maxScale(Y, UP, DN, H);
    if (sx > 2 * sy) sx = 2 * sy; else if (sy > 2 * sx) sy = 2 * sx;
    if (pairs.length) {
      var mean = 0;
      pairs.forEach(function (p) { mean += Math.sqrt(Math.pow((X[p[0]] - X[p[1]]) * sx, 2) + Math.pow((Y[p[0]] - Y[p[1]]) * sy, 2)); });
      mean /= pairs.length;
      if (mean > LMAX) { sx *= LMAX / mean; sy *= LMAX / mean; }
    }
    var spx = span(X, sx, HW, HW), spy = span(Y, sy, UP, DN);
    var ox = box.x0 + (W - (spx[1] - spx[0])) / 2 - spx[0], oy = box.y0 + (H - (spy[1] - spy[0])) / 2 - spy[0];
    for (i = 0; i < n; i++) { X[i] = X[i] * sx + ox; Y[i] = Y[i] * sy + oy; }

    for (it = 0; it < 240; it++) {
      var moved = 0;
      for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) {
        var ovx = Math.min(X[i] + HW[i], X[j] + HW[j]) - Math.max(X[i] - HW[i], X[j] - HW[j]);
        var ovy = Math.min(Y[i] + DN[i], Y[j] + DN[j]) - Math.max(Y[i] - UP[i], Y[j] - UP[j]);
        if (ovx <= 0 || ovy <= 0) continue;
        var wi = (deg[j] + 1) / (deg[i] + deg[j] + 2), wj = 1 - wi; /* the better connected node moves less */
        if (ovx * (H / W) < ovy) { var sg = X[i] < X[j] || (X[i] === X[j] && i < j) ? -1 : 1; X[i] += sg * ovx * wi; X[j] -= sg * ovx * wj; }
        else { var sv = Y[i] < Y[j] || (Y[i] === Y[j] && i < j) ? -1 : 1; Y[i] += sv * ovy * wi; Y[j] -= sv * ovy * wj; }
        moved++;
      }
      for (k = 0; k < pairs.length; k++) {
        var p0 = pairs[k][0], p1 = pairs[k][1], qx = X[p1] - X[p0], qy = Y[p1] - Y[p0], qq = qx * qx + qy * qy || 1;
        for (j = 0; j < n; j++) {
          if (j === p0 || j === p1) continue;
          var t = ((X[j] - X[p0]) * qx + (Y[j] - Y[p0]) * qy) / qq;
          if (t <= 0 || t >= 1) continue;
          var nx = X[j] - X[p0] - t * qx, ny = Y[j] - Y[p0] - t * qy, d = Math.sqrt(nx * nx + ny * ny), need = R[j] + 6;
          if (d >= need) continue;
          if (d < 1e-6) { nx = -qy; ny = qx; d = Math.sqrt(qq); }
          var push = (need - d) / d;
          X[j] += nx * push * 0.5; Y[j] += ny * push * 0.5;
          X[p0] -= nx * push * 0.25 * (1 - t); Y[p0] -= ny * push * 0.25 * (1 - t); X[p1] -= nx * push * 0.25 * t; Y[p1] -= ny * push * 0.25 * t;
          moved++;
        }
      }
      for (i = 0; i < n; i++) {
        X[i] = Math.min(box.x1 - HW[i], Math.max(box.x0 + HW[i], X[i]));
        Y[i] = Math.min(box.y1 - DN[i], Math.max(box.y0 + UP[i], Y[i]));
      }
      if (!moved) break;
    }

    var lab = new Array(n);
    var area = function (a, b) { var w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]); return w > 0 && h > 0 ? w * h : 0; };
    var pick = function (v) {
      var w = LW[v], h = LH;
      var best = null, bc = Infinity;
      labelSpots(X[v], Y[v], R[v], h).forEach(function (c, k) {
        var x0 = c[2] === 'middle' ? c[0] - w / 2 : c[2] === 'end' ? c[0] - w : c[0];
        var rc = [x0, c[1] - h / 2, x0 + w, c[1] + h / 2], cost = c[3] * 2, q;
        for (q = 0; q < n; q++) {
          if (q === v) continue;
          if (lab[q]) cost += area(rc, lab[q].rect) * 10;
          cost += area(rc, [X[q] - R[q] - 2, Y[q] - R[q] - 2, X[q] + R[q] + 2, Y[q] + R[q] + 2]) * 10;
        }
        cost += (Math.max(0, box.x0 - rc[0]) + Math.max(0, rc[2] - box.x1)) * h * 6 + (Math.max(0, box.y0 - rc[1]) + Math.max(0, rc[3] - box.y1)) * w * 6;
        for (q = 0; q < pairs.length; q++) { var e0 = pairs[q][0], e1 = pairs[q][1]; if (crosses(X[e0], Y[e0], X[e1], Y[e1], rc)) cost += e0 === v || e1 === v ? 40 : 25; }
        if (cost < bc) { bc = cost; best = { rect: rc, anchor: c[2], k: k }; }
      });
      return best;
    };
    /* Greedy pass, then up to three repair rounds in which every label re-picks against all others. */
    roots.forEach(function (v) { lab[v] = pick(v); });
    for (it = 0; it < 3; it++) {
      var changed = 0;
      roots.forEach(function (v) { var b = pick(v); if (b.rect[0] !== lab[v].rect[0] || b.rect[1] !== lab[v].rect[1]) { lab[v] = b; changed++; } });
      if (!changed) break;
    }
    return { x: X, y: Y, lab: lab };
  }
  HS.register('graph', function (vp) {
    var src = $('script[type="application/json"][data-graph]', vp) || $('script[type="application/json"][data-graph]', vp.parentElement);
    if (!src) return;
    var data; try { data = JSON.parse(src.textContent); } catch (e) { HS.report(e, 'graph'); return; }
    var stage = $('.hs-viewport__stage', vp);
    if (!stage) return;
    var dsel = vp.getAttribute('data-detail');
    var detail = (dsel ? ($(dsel, vp.parentElement) || $(dsel)) : $('[data-graph-detail]', vp.parentElement)) || null;
    var nodes = data.nodes || [], links = data.links || [], idx = {};
    nodes.forEach(function (d, i) { idx[d.id] = i; });
    /* Links to unknown ids and self-links are ignored. */
    var pairs = links.map(function (l) { return [idx[l.source], idx[l.target]]; }).filter(function (p) { return p[0] != null && p[1] != null && p[0] !== p[1]; });
    var W = 760, H = 460; /* until the stage has a size */
    var svg = doc.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('role', 'group');
    svg.setAttribute('aria-label', (vp.getAttribute('data-label') || '关系图') + '：' + nodes.length + ' 个节点，' + pairs.length + ' 条关系。Tab 进入节点，Enter 选中，方向键在相邻节点间移动。');
    var gE = doc.createElementNS(NS, 'g'), gN = doc.createElementNS(NS, 'g');
    svg.appendChild(gE); svg.appendChild(gN); stage.appendChild(svg);
    stage.setAttribute('data-static', '');
    var nb = nodes.map(function () { return []; });
    var edgeEls = pairs.map(function (p) {
      nb[p[0]].push(p[1]); nb[p[1]].push(p[0]);
      var l = doc.createElementNS(NS, 'line'); l.setAttribute('class', 'gx-edge'); gE.appendChild(l); return l;
    });
    var R = nb.map(function (a) { return 7 + Math.min(8, a.length * 1.5); });
    /* The focus ring keeps the system's ring geometry: --focus-offset outside the dot's edge
       (r + half its 1.5px stroke), --focus-width wide. */
    var fw = parseFloat(HS.token('--focus-width')) || 2, fo = parseFloat(HS.token('--focus-offset')) || 2;
    var circle = function (cls, r) { var c = doc.createElementNS(NS, 'circle'); if (cls) c.setAttribute('class', cls); c.setAttribute('r', r); return c; };
    var labels = [];
    var nodeEls = nodes.map(function (d, i) {
      var g = doc.createElementNS(NS, 'g');
      g.setAttribute('class', 'gx-node'); g.setAttribute('tabindex', '0'); g.setAttribute('role', 'button');
      if (d.group) g.setAttribute('data-group', d.group);
      g.setAttribute('aria-label', d.label + '，' + nb[i].length + ' 个相邻节点');
      var t = doc.createElementNS(NS, 'text'); t.setAttribute('dominant-baseline', 'central'); t.textContent = d.label;
      g.appendChild(circle('gx-hit', Math.max(R[i], 12))); /* ≥ 24px pointer target */
      g.appendChild(circle('gx-ring', R[i] + 0.75 + fo + fw / 2));
      g.appendChild(circle(null, R[i]));
      g.appendChild(t); gN.appendChild(g);
      labels.push(t);
      return g;
    });
    function place() {
      pairs.forEach(function (p, k) { var a = nodes[p[0]], b = nodes[p[1]]; edgeEls[k].setAttribute('x1', a.x); edgeEls[k].setAttribute('y1', a.y); edgeEls[k].setAttribute('x2', b.x); edgeEls[k].setAttribute('y2', b.y); });
      nodes.forEach(function (d, i) { nodeEls[i].setAttribute('transform', 'translate(' + d.x.toFixed(1) + ' ' + d.y.toFixed(1) + ')'); });
      placeLabels();
    }
    /* Label widths as rendered; before the fonts or the stage are ready, an estimate. */
    var used = [], size = '';
    function widths(fs) {
      return labels.map(function (t, i) {
        var w = 0;
        try { w = t.getComputedTextLength(); } catch (e) { /* not rendered */ }
        return w || Array.prototype.reduce.call(String(nodes[i].label), function (s, ch) { return s + (/[\u2e80-\uffef]/.test(ch) ? 1.05 : 0.6) * fs; }, 0);
      });
    }

    /* ---- The labels the reader sees: placed greedily, never overlapping ----------------------
       Runs after every layout, drag step, selection, hover and focus change. Order: the selected,
       focused and hovered nodes (pinned), then the selected node's neighbours, then by number of
       neighbours (ties: data order). Each label tries the eight spots around its dot (above and
       below may slide sideways, the sides up or down, while the label still reaches past the
       dot's centre). A spot is free when the label's rendered glyph box (getBBox) lies inside the
       stage, clear of the overlays on it, LABEL_PAD px clear of every label already shown and
       clear of every other dot; among free spots the layout's choice wins, then the preferred
       side and the fewest edges crossed. A label with no free spot is hidden (text[data-hidden];
       svg[data-hidden-labels] = how many) until its node is hovered, focused or selected. A pinned
       label is always shown, at its least bad spot, and the labels it would cover give way. */
    var LABEL_PAD = 2, EDGE_PAD = 2;
    var pref = [], met = [], obsRects = [], pinHover = -1, pinFocus = -1, selected = -1;
    /* Glyph box of each label relative to its text anchor point (getBBox, at the current anchor). */
    function metrics(fs) {
      var lh = fs * 1.25;
      met = labels.map(function (t, i) {
        var adv = used[i], bb = null;
        try { bb = t.getBBox(); } catch (e) { /* not rendered */ }
        if (!bb || !bb.width || !bb.height) return { adv: adv, bx: 0, by: -lh / 2, bw: adv, bh: lh };
        var a = t.getAttribute('text-anchor') || 'start', tx = parseFloat(t.getAttribute('x')) || 0, ty = parseFloat(t.getAttribute('y')) || 0;
        return { adv: adv, bx: bb.x - tx + (a === 'middle' ? adv / 2 : a === 'end' ? adv : 0), by: bb.y - ty, bw: bb.width, bh: bb.height };
      });
    }
    function spots(i) {
      var x = nodes[i].x, y = nodes[i].y, m = met[i], dd = R[i] + LABEL_GAP, dg = R[i] * 0.72 + LABEL_GAP;
      var above = function (edge) { return edge - m.by - m.bh; }, below = function (edge) { return edge - m.by; }, mid = y - m.by - m.bh / 2;
      var list = [
        [x, above(y - dd), 'middle', 0], [x, below(y + dd), 'middle', 1],
        [x + dd + 1, mid, 'start', 2], [x - dd - 1, mid, 'end', 2],
        [x + dg, above(y - dg), 'start', 3], [x - dg, above(y - dg), 'end', 3],
        [x + dg, below(y + dg), 'start', 4], [x - dg, below(y + dg), 'end', 4]
      ];
      /* above and below, pushed to one side while the label still spans the dot's centre */
      var off = m.bw / 2 - 4;
      if (off > 2) list.push([x + off, above(y - dd), 'middle', 3], [x - off, above(y - dd), 'middle', 3], [x + off, below(y + dd), 'middle', 4], [x - off, below(y + dd), 'middle', 4]);
      return list;
    }
    function placeLabels() {
      var n = nodes.length, i, k, q;
      if (!n || met.length !== n || nodes[0].x == null) return;
      var pinned = {}, order = [];
      [selected, pinFocus, pinHover].forEach(function (p) { if (p >= 0 && !pinned[p]) { pinned[p] = 1; order.push(p); } });
      var near = {};
      if (selected >= 0) nb[selected].forEach(function (k2) { near[k2] = 1; });
      var rest = [];
      for (i = 0; i < n; i++) if (!pinned[i]) rest.push(i);
      rest.sort(function (a, b) { return (near[b] || 0) - (near[a] || 0) || nb[b].length - nb[a].length || a - b; });
      order = order.concat(rest);
      var shown = [], hidden = 0;
      order.forEach(function (v) {
        var m = met[v], best = null;
        spots(v).forEach(function (c, idx) {
          var ax = c[0], ay = c[1], shift = c[2] === 'middle' ? -m.adv / 2 : c[2] === 'end' ? -m.adv : 0;
          var l = ax + shift + m.bx, t = ay + m.by, d;
          /* slide into the stage, keeping the label beside its dot */
          if (idx < 2) {
            d = l < EDGE_PAD ? EDGE_PAD - l : l + m.bw > W - EDGE_PAD ? W - EDGE_PAD - l - m.bw : 0;
            if (d && Math.abs(d) <= m.bw / 2 - 2) { ax += d; l += d; }
          } else if (idx < 4) {
            d = t < EDGE_PAD ? EDGE_PAD - t : t + m.bh > H - EDGE_PAD ? H - EDGE_PAD - t - m.bh : 0;
            if (d && Math.abs(d) <= m.bh / 2) { ay += d; t += d; }
          }
          var b = [l, t, l + m.bw, t + m.bh];
          var out = Math.max(0, EDGE_PAD - b[0]) + Math.max(0, b[2] - W + EDGE_PAD) + Math.max(0, EDGE_PAD - b[1]) + Math.max(0, b[3] - H + EDGE_PAD);
          var blocked = out > 0.01;
          for (q = 0; q < obsRects.length && !blocked; q++) { var o = obsRects[q]; if (b[0] < o.r && b[2] > o.l && b[1] < o.b && b[3] > o.t) blocked = true; }
          for (q = 0; q < shown.length && !blocked; q++) { var s2 = shown[q]; if (b[0] < s2[2] + LABEL_PAD && b[2] > s2[0] - LABEL_PAD && b[1] < s2[3] + LABEL_PAD && b[3] > s2[1] - LABEL_PAD) blocked = true; }
          var dots = 0;
          for (q = 0; q < n; q++) {
            if (q === v) continue;
            var cx = nodes[q].x, cy = nodes[q].y, rr = R[q] + 1;
            if (b[0] < cx + rr && b[2] > cx - rr && b[1] < cy + rr && b[3] > cy - rr) dots++;
          }
          var cost = c[3] * 2 + (idx === pref[v] ? -1000 : 0);
          for (q = 0; q < pairs.length; q++) { var e0 = pairs[q][0], e1 = pairs[q][1]; if (crosses(nodes[e0].x, nodes[e0].y, nodes[e1].x, nodes[e1].y, b)) cost += e0 === v || e1 === v ? 40 : 25; }
          var tier = blocked ? 2 : dots ? 1 : 0, key = tier * 1e7 + out * 1e4 + cost;
          if (!best || key < best.key) best = { key: key, tier: tier, x: ax, y: ay, anchor: c[2], box: b };
        });
        var t = labels[v];
        if (best.tier && !pinned[v]) {
          if (!t.hasAttribute('data-hidden')) t.setAttribute('data-hidden', '');
          hidden++;
          return;
        }
        t.removeAttribute('data-hidden');
        shown.push(best.box);
        var pos = best.anchor + ' ' + (best.x - nodes[v].x).toFixed(1) + ' ' + (best.y - nodes[v].y).toFixed(1);
        if (t._hsPos !== pos) {
          t._hsPos = pos;
          t.setAttribute('text-anchor', best.anchor);
          t.setAttribute('x', (best.x - nodes[v].x).toFixed(1));
          t.setAttribute('y', (best.y - nodes[v].y).toFixed(1));
        }
      });
      if (hidden) svg.setAttribute('data-hidden-labels', hidden); else svg.removeAttribute('data-hidden-labels');
    }
    function relayout(force) {
      if (!nodes.length) return;
      var r = stage.getBoundingClientRect(), shown = r.width > 0 && r.height > 0;
      var key = shown ? Math.round(r.width) + 'x' + Math.round(r.height) : 'hidden';
      if (!force && key === size) return;
      if (!shown && size) return; /* hidden after a layout: keep it until shown again */
      size = key;
      /* viewBox = stage px, so the scale is 1 and labels render at their designed size. HS.fitText
         also tracks this svg; on a resize its observer runs first, against the old viewBox, so the
         scale is set here again after the new viewBox. */
      if (shown) { W = r.width; H = r.height; svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H); svg.style.setProperty('--hs-k', '1'); }
      var fs = parseFloat(getComputedStyle(labels[0]).fontSize) || 12;
      used = widths(fs);
      var ins = shown ? freeInsets(vp, stage) : { t: 0, r: 0, b: 0, l: 0 }, pad = 8;
      var res = layout(nodes.length, pairs, { x0: ins.l + pad, y0: ins.t + pad, x1: W - ins.r - pad, y1: H - ins.b - pad }, R, used, fs * 1.25);
      nodes.forEach(function (d, i) { d.x = res.x[i]; d.y = res.y[i]; pref[i] = res.lab[i].k; });
      metrics(fs);
      obsRects = shown ? overlayRects(vp, stage) : [];
      place();
    }
    function select(i, focus) {
      selected = i;
      nodeEls.forEach(function (g, k) {
        var on1 = k === i, near = i >= 0 && nb[i].indexOf(k) >= 0;
        if (on1) g.setAttribute('data-active', ''); else g.removeAttribute('data-active');
        if (i >= 0 && !on1 && !near) g.setAttribute('data-dim', ''); else g.removeAttribute('data-dim');
        g.setAttribute('aria-pressed', on1 ? 'true' : 'false');
      });
      pairs.forEach(function (p, k) { if (i >= 0 && (p[0] === i || p[1] === i)) edgeEls[k].setAttribute('data-active', ''); else edgeEls[k].removeAttribute('data-active'); });
      placeLabels();
      if (detail) {
        if (i < 0) detail.innerHTML = detail.getAttribute('data-empty') || '<p class="hs-muted">选择一个节点查看它的关系。</p>';
        else {
          var d = nodes[i];
          detail.innerHTML = '<p class="hs-chart__title"></p><p class="hs-small hs-muted"></p><ul class="hs-list-plain hs-small"></ul>';
          detail.children[0].textContent = d.label;
          detail.children[1].textContent = d.note || '';
          nb[i].forEach(function (k) { var li = doc.createElement('li'); var b = doc.createElement('button'); b.type = 'button'; b.className = 'hs-button hs-button--ghost hs-button--small'; b.textContent = nodes[k].label; on(b, 'click', function () { select(k, true); }); li.appendChild(b); detail.children[2].appendChild(li); });
        }
      }
      if (focus && i >= 0) nodeEls[i].focus();
      if (i >= 0) HS.announce(nodes[i].label + '：相邻 ' + nb[i].map(function (k) { return nodes[k].label; }).join('、'));
    }
    nodeEls.forEach(function (g, i) {
      /* A drag that moved the node ends with a click event too; that click must not toggle selection. */
      var drag = null, dragged = false;
      on(g, 'click', function () { if (dragged) { dragged = false; return; } select(selected === i ? -1 : i); });
      on(g, 'keydown', function (ev) {
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); select(selected === i ? -1 : i); }
        else if (/^Arrow/.test(ev.key) && nb[i].length) {
          ev.preventDefault();
          var dir = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key], best = -1, bs = -Infinity;
          nb[i].forEach(function (k) { var dx = nodes[k].x - nodes[i].x, dy = nodes[k].y - nodes[i].y, d = Math.hypot(dx, dy) || 1, sc = (dx * dir[0] + dy * dir[1]) / d - d / 2000; if (sc > bs) { bs = sc; best = k; } });
          if (best >= 0) select(best, true);
        } else if (ev.key === 'Escape') select(-1);
      });
      on(g, 'pointerdown', function (ev) {
        dragged = false;
        drag = { id: ev.pointerId, x: ev.clientX, y: ev.clientY, nx: nodes[i].x, ny: nodes[i].y, moved: false };
        try { g.setPointerCapture(ev.pointerId); } catch (e) { /* synthetic pointer */ }
      });
      on(g, 'pointermove', function (ev) {
        if (!drag || ev.pointerId !== drag.id) return;
        var r = svg.getBoundingClientRect(), k = W / r.width;
        nodes[i].x = HS.clamp(drag.nx + (ev.clientX - drag.x) * k, R[i], W - R[i]); nodes[i].y = HS.clamp(drag.ny + (ev.clientY - drag.y) * k, R[i], H - R[i]);
        if (Math.abs(ev.clientX - drag.x) + Math.abs(ev.clientY - drag.y) > 3) drag.moved = true;
        place();
      });
      on(g, 'pointerup', function (ev) {
        if (!drag || ev.pointerId !== drag.id) return;
        var moved = drag.moved;
        drag = null;
        if (ev.pointerType === 'touch') { if (!moved) select(selected === i ? -1 : i); } /* no click after a cancelled touchstart */
        else dragged = moved;
      });
      on(g, 'pointercancel', function (ev) { if (drag && ev.pointerId === drag.id) drag = null; });
      /* A hidden label shows while its node is hovered or focused (the labels it covers give way). */
      on(g, 'pointerenter', function () { pinHover = i; placeLabels(); });
      on(g, 'pointerleave', function () { if (pinHover === i) { pinHover = -1; placeLabels(); } });
      on(g, 'focus', function () { pinFocus = i; placeLabels(); });
      on(g, 'blur', function () { if (pinFocus === i) { pinFocus = -1; placeLabels(); } });
      /* A touch that starts on a node drags the node instead of scrolling the page (Chrome ignores
         touch-action on inner SVG elements); touches elsewhere on the stage still scroll. */
      on(g, 'touchstart', function (ev) { if (ev.touches.length === 1) ev.preventDefault(); }, { passive: false });
    });
    relayout();
    select(-1);
    /* Lay out again when the stage changes size (a new layout for the new size; dragged positions
       are not kept) and when web fonts change the label widths. */
    if (window.ResizeObserver) new ResizeObserver(function () { relayout(false); }).observe(stage);
    if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () {
      if (!labels.length || !size || size === 'hidden') return;
      var fs = parseFloat(getComputedStyle(labels[0]).fontSize) || 12, now = widths(fs);
      if (now.some(function (w, i) { return Math.abs(w - used[i]) > 0.5; })) relayout(true);
    });
    /* Equivalent adjacency list for non-visual and print reading */
    var list = doc.createElement('details');
    list.className = 'hs-chart__data';
    list.innerHTML = '<summary>以列表查看关系</summary>';
    var ul = doc.createElement('ul'); ul.className = 'hs-small';
    nodes.forEach(function (d, i) { var li = doc.createElement('li'); li.textContent = d.label + ' — ' + nb[i].map(function (k) { return nodes[k].label; }).join('、'); ul.appendChild(li); });
    list.appendChild(ul);
    vp.insertAdjacentElement('afterend', list);
  });

  /* ---- Reorderable list ------------------------------------------------------------------ */
  HS.register('reorder', function (list) {
    var label = function (li) { return (li.getAttribute('data-label') || li.textContent).trim().replace(/\s+/g, ' ').slice(0, 40); };
    var items = function () { return Array.prototype.slice.call(list.children); };
    /* Layout top of an item relative to the list's border box, ignoring transforms (FLIP offsets). */
    var layoutTop = function (el) { return el.offsetParent === list ? el.offsetTop + list.clientTop : el.offsetTop - list.offsetTop; };
    /* Final index for the dragged item at clientY = how many other items have their midpoint above it. */
    function slotAt(li, clientY) {
      var y = clientY - list.getBoundingClientRect().top, n = 0;
      items().forEach(function (it) { if (it !== li && !it.hidden && layoutTop(it) + it.offsetHeight / 2 < y) n++; });
      return n;
    }
    function moveTo(li, index, speak) {
      var arr = items(), from = arr.indexOf(li);
      index = HS.clamp(index, 0, arr.length - 1);
      if (from === index) return;
      /* Move the neighbours across the item rather than the item itself: it never leaves the DOM, so it
         keeps focus (removing a focused node fires blur, which would end keyboard grab mode) and pointer capture. */
      var go = function () {
        var others = arr.filter(function (x) { return x !== li; });
        if (index > from) others.slice(from, index).forEach(function (n) { list.insertBefore(n, li); });
        else { var ref = li.nextSibling; others.slice(index, from).forEach(function (n) { list.insertBefore(n, ref); }); }
      };
      if (HS.flip) HS.flip(list, go); else go();
      if (speak) HS.announce(label(li) + ' 移到第 ' + (index + 1) + ' 位，共 ' + arr.length + ' 项');
      list.dispatchEvent(new CustomEvent('hs:reorder', { detail: { order: items().map(function (x) { return x.getAttribute('data-key') || label(x); }) } }));
    }
    items().forEach(function (li) {
      var handle = $('.hs-reorder__handle', li);
      if (!handle) return;
      handle.setAttribute('aria-label', '移动：' + label(li) + '。空格抓起，上下方向键移动，空格放下，Esc 取消');
      handle.setAttribute('aria-pressed', 'false');
      var grabbed = false, origin = 0;
      on(handle, 'keydown', function (ev) {
        var idx = items().indexOf(li);
        if (ev.key === ' ' || ev.key === 'Enter') {
          ev.preventDefault();
          grabbed = !grabbed;
          handle.setAttribute('aria-pressed', grabbed ? 'true' : 'false');
          if (grabbed) { origin = idx; li.setAttribute('data-grabbed', ''); HS.announce('已抓起 ' + label(li) + '，当前第 ' + (idx + 1) + ' 位。'); }
          else { li.removeAttribute('data-grabbed'); HS.announce('已放下 ' + label(li) + '，第 ' + (idx + 1) + ' 位。'); }
        } else if (grabbed && (ev.key === 'ArrowUp' || ev.key === 'ArrowDown')) {
          ev.preventDefault(); moveTo(li, idx + (ev.key === 'ArrowUp' ? -1 : 1), true); handle.focus();
        } else if (grabbed && ev.key === 'Escape') {
          ev.preventDefault(); grabbed = false; handle.setAttribute('aria-pressed', 'false'); li.removeAttribute('data-grabbed'); moveTo(li, origin, false); handle.focus(); HS.announce('已取消移动，' + label(li) + ' 回到第 ' + (origin + 1) + ' 位');
        }
      });
      on(handle, 'blur', function () { if (grabbed) { grabbed = false; handle.setAttribute('aria-pressed', 'false'); li.removeAttribute('data-grabbed'); } });
      on(handle, 'pointerdown', function (ev) {
        if (ev.button !== 0) return;
        ev.preventDefault();
        try { handle.setPointerCapture(ev.pointerId); } catch (e) { /* synthetic pointer */ }
        li.setAttribute('data-grabbed', '');
        var id = ev.pointerId;
        var move = function (e) {
          if (e.pointerId !== id) return;
          var target = slotAt(li, e.clientY);
          if (target !== items().indexOf(li)) moveTo(li, target, false);
        };
        /* Followed on the document, so the drag never depends on pointer capture surviving DOM changes. */
        var upFn = function (e) {
          if (e.pointerId !== id) return;
          li.removeAttribute('data-grabbed');
          doc.removeEventListener('pointermove', move); doc.removeEventListener('pointerup', upFn); doc.removeEventListener('pointercancel', upFn);
          HS.announce(label(li) + ' 位于第 ' + (items().indexOf(li) + 1) + ' 位');
        };
        doc.addEventListener('pointermove', move);
        doc.addEventListener('pointerup', upFn);
        doc.addEventListener('pointercancel', upFn);
      });
      $$('[data-move]', li).forEach(function (b) {
        on(b, 'click', function () {
          var dir = b.getAttribute('data-move');
          moveTo(li, items().indexOf(li) + (dir === 'up' ? -1 : 1), true);
          /* At either end the used button is hidden by CSS and would drop focus to <body>: keep it in the item. */
          (getComputedStyle(b).visibility === 'hidden' ? ($('[data-move]:not([data-move="' + dir + '"])', li) || handle) : b).focus();
        });
      });
    });
  });
})();
