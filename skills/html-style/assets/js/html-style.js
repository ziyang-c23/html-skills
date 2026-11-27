/* html-style · core runtime (classic script, load with `defer`).
   - Registry: HtmlStyle.register(name, init) → auto-inits every [data-hs~="name"].
     Idempotent per element; one failing instance never breaks the others.
   - Motion: one resolved state on <html data-motion-state="full|reduce">,
     reader override in data-motion, ambient pause in data-ambient.
   - Built-ins: theme / motion / ambient toggles, copy buttons, heading anchors,
     print preparation, hidden=until-found support, live announcements, drag-safe light
     dismiss for dialogs, constant-size SVG
     text (+ cell labels that hide instead of overlapping), keyboard-reachable scroll
     regions (+ inline math that scrolls in its own box), token easing for rAF motion.
   No modules, no fetch, no network: works from file:// and in single-file exports. */
(function () {
  'use strict';
  var doc = document;
  var root = doc.documentElement;
  var STORE = 'html-style:';
  var registry = Object.create(null);
  var done = new WeakMap();

  function $(sel, ctx) { return (ctx || doc).querySelector(sel); }
  function $$(sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); }
  function on(el, type, fn, opts) { el.addEventListener(type, fn, opts); return function () { el.removeEventListener(type, fn, opts); }; }
  function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }

  var store = {
    get: function (k) { try { return localStorage.getItem(STORE + k); } catch (e) { return null; } },
    set: function (k, v) { try { if (v == null) localStorage.removeItem(STORE + k); else localStorage.setItem(STORE + k, v); } catch (e) { /* storage unavailable */ } }
  };

  /* ---- Tokens ------------------------------------------------------------- */
  function token(name, el) {
    return getComputedStyle(el || root).getPropertyValue(name.indexOf('--') === 0 ? name : '--' + name).trim();
  }
  function ms(name, el) {
    var v = token(name, el);
    if (!v) return 0;
    return v.slice(-2) === 'ms' ? parseFloat(v) : parseFloat(v) * 1000;
  }
  /* Easing for rAF-driven motion (HS.tween, HS.roll, page scripts), so it follows the same
     curves as CSS. easing('--ease-in-out') reads the token; a CSS easing string works too
     (keywords, cubic-bezier(), linear() as used by the spring tokens). Returns a function
     progress → eased progress; unknown or unparsable values give `fallback` (or linear).
     A token is read once per synchronous burst (a chart update tweens many nodes in one go);
     parsed curves are cached per value. */
  var EASE_KEYWORDS = { ease: [0.25, 0.1, 0.25, 1], 'ease-in': [0.42, 0, 1, 1], 'ease-out': [0, 0, 0.58, 1], 'ease-in-out': [0.42, 0, 0.58, 1] };
  var easeCurves = Object.create(null), easeReads = null;
  function linearEase(t) { return t; }
  function bezier(x1, y1, x2, y2) {
    var cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx;
    var cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
    function curveX(t) { return ((ax * t + bx) * t + cx) * t; }
    function curveY(t) { return ((ay * t + by) * t + cy) * t; }
    function slopeX(t) { return (3 * ax * t + 2 * bx) * t + cx; }
    return function (x) {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      var t = x, i, e, d, lo = 0, hi = 1;
      for (i = 0; i < 8; i++) {           /* Newton–Raphson from t = x … */
        e = curveX(t) - x;
        if (Math.abs(e) < 1e-7) return curveY(t);
        d = slopeX(t);
        if (Math.abs(d) < 1e-6) break;
        t -= e / d;
      }
      for (t = x, i = 0; i < 48; i++) {   /* … bisection when it does not converge */
        e = curveX(t);
        if (Math.abs(e - x) < 1e-7) break;
        if (x > e) lo = t; else hi = t;
        t = (lo + hi) / 2;
      }
      return curveY(t);
    };
  }
  /* linear(0, 0.25 40%, 1): stops with optional input percentages (CSS Easing 2 rules for
     missing and decreasing inputs). */
  function linearStops(body) {
    var parts = body.split(','), pts = [], i, j, k, max;
    for (i = 0; i < parts.length; i++) {
      var bits = parts[i].trim().split(/\s+/), y = parseFloat(bits[0]);
      if (!isFinite(y) || bits.length > 3) return null;
      if (bits.length === 1) pts.push({ y: y, x: null });
      for (j = 1; j < bits.length; j++) {
        if (!/^-?[\d.]+%$/.test(bits[j])) return null;
        pts.push({ y: y, x: parseFloat(bits[j]) / 100 });
      }
    }
    if (pts.length < 2) return null;
    if (pts[0].x == null) pts[0].x = 0;
    for (i = 0, max = 0; i < pts.length - 1; i++) if (pts[i].x != null) max = Math.max(max, pts[i].x);
    if (pts[pts.length - 1].x == null) pts[pts.length - 1].x = Math.max(1, max);
    for (i = 1, max = pts[0].x; i < pts.length; i++) if (pts[i].x != null) { if (pts[i].x < max) pts[i].x = max; max = pts[i].x; }
    for (i = 1; i < pts.length; i++) {
      if (pts[i].x != null) continue;
      for (j = i; pts[j].x == null; j++);
      for (k = i; k < j; k++) pts[k].x = pts[i - 1].x + (pts[j].x - pts[i - 1].x) * (k - i + 1) / (j - i + 1);
      i = j;
    }
    return function (x) {
      if (x <= pts[0].x) return pts[0].y;
      for (var n = 1; n < pts.length; n++) {
        var a = pts[n - 1], b = pts[n];
        if (x <= b.x) return b.x === a.x ? b.y : a.y + (b.y - a.y) * (x - a.x) / (b.x - a.x);
      }
      return pts[pts.length - 1].y;
    };
  }
  function parseEasing(css) {
    css = String(css || '').trim().toLowerCase();
    if (!css) return null;
    if (css in easeCurves) return easeCurves[css];
    var fn = null, m, p;
    if (css === 'linear') fn = linearEase;
    else if (EASE_KEYWORDS[css]) fn = bezier.apply(null, EASE_KEYWORDS[css]);
    else if ((m = css.match(/^cubic-bezier\(([^)]*)\)$/))) {
      p = m[1].split(',').map(function (s) { return s.trim() === '' ? NaN : Number(s); });
      if (p.length === 4 && p.every(isFinite) && p[0] >= 0 && p[0] <= 1 && p[2] >= 0 && p[2] <= 1) fn = bezier(p[0], p[1], p[2], p[3]);
    } else if ((m = css.match(/^linear\((.*)\)$/))) fn = linearStops(m[1]);
    return (easeCurves[css] = fn);
  }
  function easing(name, fallback) {
    var css = name;
    if (typeof name === 'function') return name;
    if (typeof name === 'string' && name.indexOf('--') === 0) {
      if (!easeReads) {
        easeReads = Object.create(null);
        Promise.resolve().then(function () { easeReads = null; }); /* one read per synchronous burst */
      }
      css = name in easeReads ? easeReads[name] : (easeReads[name] = token(name));
    }
    return parseEasing(css) || fallback || linearEase;
  }
  /* Resolve a colour token to a concrete colour string for canvas / JS, in the
     colour scheme of `el` (light-dark() and color-mix() are resolved by the browser). */
  var probe = null;
  function color(name, el) {
    var host = el || root;
    if (!probe) { probe = doc.createElement('span'); probe.setAttribute('aria-hidden', 'true'); probe.style.cssText = 'position:absolute;inline-size:0;block-size:0;overflow:hidden;pointer-events:none'; }
    (host === root ? doc.body : host).appendChild(probe);
    probe.style.color = 'var(' + (name.indexOf('--') === 0 ? name : '--' + name) + ')';
    var c = getComputedStyle(probe).color;
    probe.remove();
    return c;
  }

  /* ---- Motion state --------------------------------------------------------- */
  var mq = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : { matches: false, addEventListener: function () {} };
  var motionListeners = [];
  function resolveMotion() {
    var override = root.getAttribute('data-motion');
    var state = override === 'reduce' || override === 'full' ? override : (mq.matches ? 'reduce' : 'full');
    if (root.getAttribute('data-motion-state') !== state) {
      root.setAttribute('data-motion-state', state);
      motionListeners.forEach(function (fn) { try { fn(state); } catch (e) { report(e); } });
    }
    return state;
  }
  var motion = {
    allowed: function () { return root.getAttribute('data-motion-state') !== 'reduce'; },
    ambientAllowed: function () { return motion.allowed() && root.getAttribute('data-ambient') !== 'paused'; },
    onChange: function (fn) { motionListeners.push(fn); },
    setOverride: function (v) {
      if (v) root.setAttribute('data-motion', v); else root.removeAttribute('data-motion');
      store.set('motion', v || null);
      resolveMotion();
    },
    setAmbient: function (paused) {
      if (paused) root.setAttribute('data-ambient', 'paused'); else root.removeAttribute('data-ambient');
      store.set('ambient', paused ? 'paused' : null);
      motionListeners.forEach(function (fn) { try { fn(root.getAttribute('data-motion-state')); } catch (e) { report(e); } });
    }
  };
  if (mq.addEventListener) mq.addEventListener('change', resolveMotion);

  /* WAAPI wrapper: one animation per element and channel.
     - Interrupting a running (or paused) animation on the same channel starts the new one from
       the current computed value of the animated properties, then cancels the old one. Nothing
       is committed to inline style, so nothing is left behind once the new animation settles.
     - fill 'none' (default): the base style is the end state. fill 'forwards' / 'both': when the
       animation finishes, its end state is written inline and the animation is released.
     - Reduced motion (or no WAAPI): no animation, returns null; with fill 'forwards' / 'both' the
       last keyframe is written inline (jump to the end state).
     Keyframes are an array of objects (camelCase or --custom property names). */
  var channels = new WeakMap();
  var KF_META = { offset: 1, easing: 1, composite: 1 };
  function kfProps(frames) {
    var out = [];
    frames.forEach(function (f) { Object.keys(f).forEach(function (k) { if (!KF_META[k] && out.indexOf(k) < 0) out.push(k); }); });
    return out;
  }
  function writeFrame(el, frame) {
    Object.keys(frame).forEach(function (k) {
      if (KF_META[k]) return;
      if (k.indexOf('--') === 0) el.style.setProperty(k, frame[k]); else el.style[k] = frame[k];
    });
  }
  function cancelChannel(el, channel) {
    var map = channels.get(el), key = channel || 'default', a = map && map[key];
    if (!a) return false;
    delete map[key];
    a.cancel();
    return true;
  }
  function animate(el, keyframes, options, channel) {
    options = options || {};
    channel = channel || 'default';
    var map = channels.get(el);
    if (!map) { map = Object.create(null); channels.set(el, map); }
    var frames = Array.isArray(keyframes) && keyframes.length ? keyframes : null;
    var fill = options.fill || 'none', holdsEnd = fill === 'forwards' || fill === 'both';
    var prev = map[channel], from = null;
    if (prev) {
      if (frames && (prev.playState === 'running' || prev.playState === 'paused')) {
        var cs = getComputedStyle(el);
        from = {};
        kfProps(frames).forEach(function (k) { var v = k.indexOf('--') === 0 ? cs.getPropertyValue(k) : cs[k]; if (v != null && v !== '') from[k] = v; });
      }
      cancelChannel(el, channel);
    }
    var last = frames ? frames[frames.length - 1] : null;
    if (!motion.allowed() || !el.animate) {
      if (last && holdsEnd) writeFrame(el, last);
      return null;
    }
    if (from && Object.keys(from).length) {
      frames = frames.slice();
      if (frames.length > 1 && !frames[0].offset) frames[0] = Object.assign({}, frames[0], from);
      else frames.unshift(Object.assign({ offset: 0 }, from));
    }
    var a = el.animate(frames || keyframes, {
      duration: typeof options.duration === 'string' ? ms(options.duration) : (options.duration || ms('--duration-state')),
      easing: options.easing ? (options.easing.indexOf('--') === 0 ? token(options.easing) : options.easing) : token('--ease-standard'),
      delay: options.delay || 0,
      fill: fill
    });
    a.id = 'hs-' + channel;
    map[channel] = a;
    a.finished.then(function () {
      if (map[channel] !== a) return;
      delete map[channel];
      if (!holdsEnd || !last) return;
      try { a.commitStyles(); } catch (e) { writeFrame(el, last); }
      a.cancel();
    }, function () { /* cancelled or interrupted: the caller or the next animation owns the state */ });
    return a;
  }
  /* Stop the channel's animation without committing anything (the element returns to its base style). */
  animate.cancel = cancelChannel;

  /* ---- Announcements (one polite + one assertive region per page) ------------ */
  var regions = {};
  function region(kind) {
    if (regions[kind]) return regions[kind];
    var r = doc.createElement('div');
    r.className = 'hs-visually-hidden';
    r.setAttribute('role', kind === 'assertive' ? 'alert' : 'status');
    r.setAttribute('aria-atomic', 'true');
    doc.body.appendChild(r);
    regions[kind] = r;
    return r;
  }
  var announceTimer;
  function announce(message, politeness) {
    var r = region(politeness === 'assertive' ? 'assertive' : 'polite');
    clearTimeout(announceTimer);
    announceTimer = setTimeout(function () { r.textContent = ''; r.textContent = message; }, 120);
  }

  /* ---- Errors never break the page ------------------------------------------- */
  function report(e, where) {
    if (window.console && console.warn) console.warn('[html-style]' + (where ? ' ' + where : ''), e);
  }

  /* ---- Registry ---------------------------------------------------------------- */
  function register(name, init) { registry[name] = init; if (ready) initAll(doc, name); }
  function initAll(scope, only) {
    var names = only ? [only] : Object.keys(registry);
    names.forEach(function (name) {
      $$('[data-hs~="' + name + '"]', scope).forEach(function (el) {
        var set = done.get(el) || {};
        if (set[name]) return;
        set[name] = true;
        done.set(el, set);
        try { registry[name](el, api); el.setAttribute('data-hs-ready', ''); }
        catch (e) { report(e, name); }
      });
    });
  }

  /* ---- Built-in: theme toggle (auto → light → dark) ----------------------------- */
  function themeLabel(t) { return t === 'light' ? '浅色' : t === 'dark' ? '深色' : '跟随系统'; }
  function applyTheme(t) {
    if (t === 'light' || t === 'dark') root.setAttribute('data-theme', t); else root.removeAttribute('data-theme');
    store.set('theme', t === 'light' || t === 'dark' ? t : null);
    $$('[data-hs-theme-toggle]').forEach(function (b) {
      b.setAttribute('data-value', t || 'auto');
      b.setAttribute('aria-label', '主题：' + themeLabel(t) + '（点击切换）');
      var label = $('.hs-toggle__value', b); if (label) label.textContent = themeLabel(t);
    });
  }
  function initToggles() {
    applyTheme(root.getAttribute('data-theme'));
    on(doc, 'click', function (ev) {
      var t = ev.target.closest && ev.target.closest('[data-hs-theme-toggle]');
      if (t) {
        var cur = root.getAttribute('data-theme');
        var next = !cur ? 'light' : cur === 'light' ? 'dark' : null;
        applyTheme(next);
        announce('主题：' + themeLabel(next));
        return;
      }
      var m = ev.target.closest && ev.target.closest('[data-hs-motion-toggle]');
      if (m) {
        var reduce = root.getAttribute('data-motion-state') !== 'reduce';
        motion.setOverride(reduce ? 'reduce' : (mq.matches ? 'full' : null));
        syncMotionButtons();
        announce(reduce ? '已减少动态效果' : '已恢复动态效果');
        return;
      }
      var a = ev.target.closest && ev.target.closest('[data-hs-ambient-toggle]');
      if (a) {
        var paused = root.getAttribute('data-ambient') !== 'paused';
        motion.setAmbient(paused);
        syncMotionButtons();
        announce(paused ? '背景动态已暂停' : '背景动态已继续');
      }
    });
    syncMotionButtons();
    motion.onChange(syncMotionButtons);
  }
  function syncMotionButtons() {
    var reduce = root.getAttribute('data-motion-state') === 'reduce';
    $$('[data-hs-motion-toggle]').forEach(function (b) {
      b.setAttribute('aria-pressed', reduce ? 'true' : 'false');
      var label = $('.hs-toggle__value', b); if (label) label.textContent = reduce ? '已减少' : '完整';
    });
    var paused = root.getAttribute('data-ambient') === 'paused';
    $$('[data-hs-ambient-toggle]').forEach(function (b) {
      b.setAttribute('aria-pressed', paused ? 'true' : 'false');
      var label = $('.hs-toggle__value', b); if (label) label.textContent = paused ? '已暂停' : '运行中';
    });
  }

  /* ---- Built-in: copy -----------------------------------------------------------
     copyText(text) → Promise. The async Clipboard API first; when it is missing or refuses
     (permission denied, document not focused, insecure context) the text is put in a temporary
     selected textarea and copied with execCommand. Rejects only when both fail; callers show
     the text for manual copying then. Focus is handed back after the temporary selection. */
  function execCopy(text) {
    var active = doc.activeElement;
    var host = (active && active.closest && active.closest('dialog[open]')) || doc.body; /* outside an open modal everything is inert */
    var ta = doc.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', ''); ta.setAttribute('aria-hidden', 'true');
    ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;pointer-events:none';
    host.appendChild(ta);
    var ok = false;
    try { ta.focus({ preventScroll: true }); ta.select(); ok = doc.execCommand('copy'); } catch (e) { ok = false; }
    ta.remove();
    if (active && active !== doc.activeElement && active.focus) { try { active.focus({ preventScroll: true }); } catch (e) { /* gone */ } }
    return ok;
  }
  function copyText(text) {
    return new Promise(function (resolve, reject) {
      var fallback = function () { if (execCopy(text)) resolve(); else reject(new Error('copy failed')); };
      if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
        try { navigator.clipboard.writeText(text).then(resolve, fallback); } catch (e) { fallback(); }
      } else fallback();
    });
  }
  function initCopy() {
    on(doc, 'click', function (ev) {
      var b = ev.target.closest && ev.target.closest('[data-hs-copy]');
      if (!b) return;
      var sel = b.getAttribute('data-hs-copy');
      var src = sel ? $(sel) : (b.closest('.hs-code, .hs-terminal') && $('pre', b.closest('.hs-code, .hs-terminal')));
      if (!src) return;
      var text = src.getAttribute('data-copy') || src.innerText.replace(/\n$/, '');
      if (src.closest('.hs-terminal')) text = text.split('\n').filter(function (l) { return /^\s*\$\s/.test(l); }).map(function (l) { return l.replace(/^\s*\$\s/, ''); }).join('\n') || text;
      var label = $('.hs-copy__label', b) || b;
      var original = b.getAttribute('data-label') || label.textContent;
      b.setAttribute('data-label', original);
      copyText(text).then(function () {
        b.setAttribute('data-state', 'done'); label.textContent = '已复制'; announce('已复制到剪贴板');
      }, function () {
        b.setAttribute('data-state', 'error'); label.textContent = '请手动复制';
        var range = doc.createRange(); range.selectNodeContents(src); var s = getSelection(); s.removeAllRanges(); s.addRange(range);
        announce('无法访问剪贴板，内容已选中，请手动复制', 'assertive');
      }).then(function () {
        setTimeout(function () { b.removeAttribute('data-state'); label.textContent = original; }, 1800);
      });
    });
  }

  /* ---- Light dismiss ----------------------------------------------------------------
     lightDismiss(dialog, isOutside): close the dialog on a click outside its content. A click
     counts only when the press also started outside and the pointer stayed within 6 px: a drag
     (panning a zoomed image, swiping, selecting text) that ends outside the content is not a
     dismissal — after pointer capture the browser aims that click at the dialog itself. */
  function lightDismiss(dlg, isOutside) {
    var down = null;
    on(dlg, 'pointerdown', function (ev) { down = ev.isPrimary && isOutside(ev) ? { x: ev.clientX, y: ev.clientY } : null; });
    on(dlg, 'click', function (ev) {
      var d = down; down = null;
      if (!d || !dlg.open || !isOutside(ev)) return;
      if (Math.abs(ev.clientX - d.x) > 6 || Math.abs(ev.clientY - d.y) > 6) return;
      dlg.close();
    });
  }

  /* ---- Built-in: heading anchors ------------------------------------------------- */
  function headingText(h) {
    var c = h.cloneNode(true);
    $$('annotation, annotation-xml, .hs-anchor', c).forEach(function (n) { n.remove(); });
    return c.textContent.replace(/\s+/g, ' ').trim();
  }
  function slug(text) {
    return text.trim().toLowerCase().replace(/[\s　]+/g, '-').replace(/[^\w一-鿿-]/g, '').replace(/-+/g, '-').slice(0, 64) || 'section';
  }
  function initAnchors() {
    $$('[data-hs-anchors]').forEach(function (scope) {
      var used = {};
      $$('h2, h3', scope).forEach(function (h) {
        if (h.closest('[data-hs-no-anchor]')) return;
        var label = headingText(h);
        if (!h.id) { var base = slug(label); var id = base, n = 2; while (doc.getElementById(id) || used[id]) id = base + '-' + n++; h.id = id; }
        used[h.id] = true;
        if ($('.hs-anchor', h)) return;
        var a = doc.createElement('a');
        a.className = 'hs-anchor'; a.href = '#' + h.id; a.textContent = '#';
        a.setAttribute('aria-label', '链接到本节：' + label);
        h.appendChild(a);
      });
    });
  }

  /* ---- Built-in: overflowing scroll containers are keyboard-reachable regions ------------
     WCAG 2.1.1. While a scroll container (code / terminal / output pre, .hs-table-wrap, .hs-tree,
     block math, inline math with .hs-math-scroll) can actually scroll, it gets tabindex="0";
     <pre> and <div> also get role="region" and a name (an author label is kept). <math> keeps
     its own role so the formula is still read as maths. When it stops overflowing, only what
     was added is removed (never while it has focus); an author-written tabindex is left alone.
     Inline math wider than its line box gets .hs-math-scroll (base.css: capped at the line width,
     scrolls inside its own box; it keeps display: math, see setMathScroll) and loses it again
     when the line is wide enough.
     Re-scanned on resize (window or an observed box: a <details> opening, a tab panel shown),
     after fonts load, and by HtmlStyle.scanOverflow(scope) (hs-code.js calls it after
     highlighting). */
  var SCROLLERS = '.hs-code pre, .hs-terminal pre, .hs-output pre, .hs-table-wrap, .hs-tree, .hs-chart__canvas--scroll, .hs-algorithm ol, .hs-equation__body, .hs-vtimeline, math[display="block"]';
  function scrollLabel(el) {
    var own = el.getAttribute('data-hs-label');
    if (own) return own;
    var box, t;
    if ((box = el.closest('.hs-code'))) {
      var file = $('.hs-code__file', box), lang = $('.hs-code__lang', box), code = $('code', el);
      var cls = ((code && code.className.match(/language-([\w-]+)/)) || [])[1] || box.getAttribute('data-lang') || '';
      return '代码：' + ((file && file.textContent.trim()) || (lang && lang.textContent.trim()) || cls.toLowerCase() || '片段');
    }
    if ((box = el.closest('.hs-terminal'))) { t = $('.hs-terminal__title', box); t = t && t.textContent.trim(); return '终端' + (t ? '：' + t : ''); }
    if ((box = el.closest('.hs-output'))) { t = $('.hs-output__label', box); return (t && t.textContent.trim()) || '输出'; }
    if ((box = el.closest('.hs-algorithm'))) { t = $('> figcaption', box); t = t && t.textContent.trim(); return '伪代码' + (t ? '：' + t.slice(0, 40) : ''); }
    if (el.classList.contains('hs-equation__body')) return '公式';
    if (el.classList.contains('hs-vtimeline')) return '时间线';
    if (el.classList.contains('hs-chart__canvas--scroll')) {
      var svg = $('svg', el), title = svg && $('title', svg), fig = el.closest('figure'), lab = fig && $('.hs-label', fig);
      return '可横向滚动的图' + ((lab && lab.textContent.trim()) ? '：' + lab.textContent.trim() : (title && title.textContent.trim()) ? '：' + title.textContent.trim() : '');
    }
    if (el.classList.contains('hs-table-wrap')) return '可横向滚动的表格';
    if (el.classList.contains('hs-tree')) return '文件树';
    return '可滚动的内容';
  }
  function scrollRegion(el, over) {
    if (over) {
      if (el.hasAttribute('tabindex') && !el.hasAttribute('data-hs-scroll-focus')) return; /* the author's */
      if (!el.hasAttribute('data-hs-scroll-focus')) { el.tabIndex = 0; el.setAttribute('data-hs-scroll-focus', ''); }
      if (!el.hasAttribute('role') && /^(PRE|DIV)$/.test(el.tagName)) { el.setAttribute('role', 'region'); el.setAttribute('data-hs-added-role', ''); }
      if (el.getAttribute('role') && (el.hasAttribute('data-hs-added-label') || !(el.hasAttribute('aria-label') || el.hasAttribute('aria-labelledby')))) {
        el.setAttribute('aria-label', scrollLabel(el));
        el.setAttribute('data-hs-added-label', '');
      }
    } else if (el.hasAttribute('data-hs-scroll-focus') && doc.activeElement !== el) {
      el.removeAttribute('tabindex'); el.removeAttribute('data-hs-scroll-focus');
      if (el.hasAttribute('data-hs-added-role')) { el.removeAttribute('role'); el.removeAttribute('data-hs-added-role'); }
      if (el.hasAttribute('data-hs-added-label')) { el.removeAttribute('aria-label'); el.removeAttribute('data-hs-added-label'); }
    }
  }
  function scrolls(el) {
    var cs = getComputedStyle(el);
    return (el.scrollWidth > el.clientWidth + 1 && /auto|scroll/.test(cs.overflowX)) ||
      (el.scrollHeight > el.clientHeight + 1 && /auto|scroll/.test(cs.overflowY));
  }
  function lineBoxOf(m) {
    for (var p = m.parentElement; p; p = p.parentElement) { var d = getComputedStyle(p).display; if (d !== 'inline' && d !== 'contents') return p; }
    return null;
  }
  function mathTooWide(m, host) {
    if (!host || !host.clientWidth) return false;
    var cs = getComputedStyle(host), avail = host.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
    /* base.css caps every inline formula at its line width, so the box never exceeds avail; the
       content width (scrollWidth) is what tells. Hysteresis: scrollWidth is rounded to whole
       pixels, so a scrolling formula only gives the class back once it clearly fits. */
    if (m.classList.contains('hs-math-scroll')) return m.scrollWidth > avail - 1;
    return m.scrollWidth > Math.max(m.clientWidth, avail) + 0.5;
  }
  /* The formula must stay in MathML layout (display: math) while it scrolls: any other display
     value lays its children out as CSS boxes, one under the other. base.css therefore only adds
     overflow behaviour to .hs-math-scroll and never changes display. Where MathML layout is not
     supported the formula is left as it is. */
  var mathDisplay = !!(window.CSS && CSS.supports && CSS.supports('display', 'math'));
  function setMathScroll(m, wide) {
    if (wide && !mathDisplay) wide = false;
    m.classList.toggle('hs-math-scroll', wide);
  }
  var overflowRO = window.ResizeObserver ? new ResizeObserver(function () { scheduleScan(); }) : null;
  var overflowWatched = new WeakSet(), scanFrame = 0;
  function watch(el) { if (overflowRO && el && !overflowWatched.has(el)) { overflowWatched.add(el); overflowRO.observe(el); } }
  /* RO callbacks only schedule: classes and attributes are written in the next frame, so a size
     change caused by the scan itself never trips the ResizeObserver loop limit. */
  function scheduleScan() { if (!scanFrame) scanFrame = requestAnimationFrame(function () { scanFrame = 0; scanOverflow(doc); }); }
  function scanOverflow(scope) {
    scope = scope || doc;
    /* inline math: read every box first, then write (one layout) */
    var maths = $$('math', scope).filter(function (m) { return m.getAttribute('display') !== 'block'; });
    var hosts = maths.map(lineBoxOf);
    var wide = maths.map(function (m, i) { return mathTooWide(m, hosts[i]); });
    maths.forEach(function (m, i) { setMathScroll(m, wide[i]); wide[i] = m.classList.contains('hs-math-scroll'); watch(hosts[i]); });
    var els = $$(SCROLLERS, scope).concat(maths.filter(function (m, i) { return wide[i]; }));
    var over = els.map(scrolls);
    els.forEach(function (el, i) { scrollRegion(el, over[i]); watch(el); });
    /* formulas that lost .hs-math-scroll also lose the focus stop added with it */
    maths.forEach(function (m, i) { if (!wide[i]) scrollRegion(m, false); });
  }

  /* ---- Built-in: constant-size SVG text -------------------------------------------
     Figures are drawn in viewBox units, but their labels should render at the designed
     px size at every width. --hs-k = viewBoxWidth / renderedWidth (clamped); chart text
     uses font-size: calc(var(--hs-fs) * var(--hs-k, 1)). Without JS, text simply scales.
     fitText(scope) fits (and from then on tracks) every eligible svg in scope; calling it
     again re-fits, e.g. after a script changed the figure. */
  var FIT_SCOPE = '.hs-figure, .hs-plate, .hs-chart, .hs-panel, .hs-viewport, .hs-diagram, [data-hs-fit-scope]';
  var fitTracked = new WeakSet();
  var fitRO = window.ResizeObserver ? new ResizeObserver(function (entries) { entries.forEach(function (e) { fitSvg(e.target); }); }) : null;
  /* viewBox units per CSS px of the drawing (0 when not rendered). With the default
     preserveAspectRatio (meet) a box whose shape differs from the viewBox letterboxes it, so the
     smaller scale applies (slice: the larger). */
  function unitsPerPx(svg) {
    var vb = svg.viewBox && svg.viewBox.baseVal;
    if (!vb || !vb.width) return 0;
    var r = svg.getBoundingClientRect(), w = r.width, h = r.height;
    if (!w) return 0;
    var k = vb.width / w, par = svg.getAttribute('preserveAspectRatio') || '';
    if (h && vb.height && !/^\s*none/.test(par)) k = /slice/.test(par) ? Math.min(k, vb.height / h) : Math.max(k, vb.height / h);
    return k;
  }
  function setK(svg) {
    var k = unitsPerPx(svg);
    if (!k) return false;
    /* k is kept within 0.5–2.6; a scope may lower the floor (the lightbox shows small figures
       several times larger and still wants labels at their designed size) */
    var floor = svg.closest('[data-hs-fit-min]'), lo = floor ? parseFloat(floor.getAttribute('data-hs-fit-min')) : NaN;
    svg.style.setProperty('--hs-k', clamp(k, isFinite(lo) && lo > 0 ? lo : 0.5, 2.6).toFixed(3));
    return true;
  }
  /* Cell labels never overlap. A label on a cell (.hm-label, or any [data-hs-cell-label]) that
     cannot fit inside its cell at the size it renders at (the designed size, at least
     --text-2xs) is hidden — display: none plus data-hs-fit-hidden — and shown again once the
     figure is wide enough. Its cell is the mark HS.chart linked to it, otherwise the .hm-cell /
     [data-hs-cell] whose box contains the label's anchor (label and cells share one coordinate
     system). The value stays in the figure's data table. svg[data-hs-hidden-labels] = count. */
  var CELL_LABEL = '.hm-label, [data-hs-cell-label]', CELL = '.hm-cell, [data-hs-cell]';
  function boxOf(el) {
    if (el.width && el.width.baseVal && el.x && el.x.baseVal && typeof el.x.baseVal.value === 'number') {
      return { x: el.x.baseVal.value, y: el.y.baseVal.value, width: el.width.baseVal.value, height: el.height.baseVal.value };
    }
    try { return el.getBBox(); } catch (e) { return null; }
  }
  function anchorOf(t) {
    var xs = t.x && t.x.baseVal, ys = t.y && t.y.baseVal;
    return [xs && xs.numberOfItems ? xs.getItem(0).value : NaN, ys && ys.numberOfItems ? ys.getItem(0).value : NaN];
  }
  function cellOf(t, svg, cache) {
    if (t._hsCell && t._hsCell.isConnected) return t._hsCell;
    var c = t._hsInkOn && t._hsInkOn.isConnected ? t._hsInkOn : null;
    if (!c) {
      if (!cache.boxes) cache.boxes = Array.prototype.map.call(svg.querySelectorAll(CELL), function (n) { return [n, boxOf(n)]; });
      var p = anchorOf(t), list = cache.boxes;
      for (var i = 0; i < list.length && !c; i++) {
        var b = list[i][1];
        if (b && p[0] >= b.x && p[0] <= b.x + b.width && p[1] >= b.y && p[1] <= b.y + b.height) c = list[i][0];
      }
    }
    return (t._hsCell = c);
  }
  function fitCells(svg) {
    var labels = svg.querySelectorAll(CELL_LABEL);
    if (!labels.length) return;
    var cache = {}, plan = [], celled = [], hidden = 0, i, t;
    var upx = unitsPerPx(svg) || 1; /* user units per CSS px */
    /* measure every label at its current size: show the ones hidden by an earlier pass first
       (all in one synchronous pass, so nothing flickers) */
    for (i = 0; i < labels.length; i++) {
      if (!labels[i].hasAttribute('data-hs-fit-hidden')) continue;
      labels[i].style.removeProperty('display');
      labels[i].removeAttribute('data-hs-fit-hidden');
    }
    for (i = 0; i < labels.length; i++) {
      t = labels[i];
      var c = cellOf(t, svg, cache), cb = c && boxOf(c);
      if (!cb) continue;
      celled.push(t);
      var b = t.getBBox(), fs = parseFloat(getComputedStyle(t).fontSize) || 0;
      /* inside its cell with at least 1px on either side, so neighbouring numbers never touch;
         digits need about 1em of cell height */
      if (b.width + 2 * upx > cb.width || fs > cb.height) plan.push(t);
    }
    /* svg[data-hs-cell-labels="together"]: all cell labels or none, never a partly labelled figure */
    if (plan.length && svg.getAttribute('data-hs-cell-labels') === 'together') plan = celled;
    plan.forEach(function (lab) { lab.style.display = 'none'; lab.setAttribute('data-hs-fit-hidden', ''); hidden++; });
    if (hidden) svg.setAttribute('data-hs-hidden-labels', hidden); else svg.removeAttribute('data-hs-hidden-labels');
  }
  function fitSvg(svg) {
    if (setK(svg)) fitCells(svg);
  }
  function fitText(scope) {
    $$('svg[viewBox]', scope).forEach(function (svg) {
      if (svg.parentElement && svg.parentElement.closest('svg')) return;
      if (!svg.closest(FIT_SCOPE)) return;
      if (!fitTracked.has(svg)) {
        fitTracked.add(svg);
        svg.setAttribute('data-hs-fit', '');
        if (fitRO) fitRO.observe(svg);
      }
      fitSvg(svg);
    });
  }
  /* Stop tracking an svg that is about to be thrown away (e.g. the lightbox copy). */
  fitText.release = function (svg) { if (fitRO) fitRO.unobserve(svg); fitTracked.delete(svg); };

  /* ---- Built-in: print & find-in-page ------------------------------------------- */
  function initPrint() {
    var opened = [], scaled = [];
    on(window, 'beforeprint', function () {
      $$('details:not([open])').forEach(function (d) { d.setAttribute('open', ''); opened.push(d); });
      $$('[hidden="until-found"]').forEach(function (el) { el.setAttribute('data-hs-was-hidden', ''); el.removeAttribute('hidden'); });
      $$('math[display="block"]').forEach(function (m) {
        var avail = m.parentElement ? m.parentElement.clientWidth : m.clientWidth;
        if (avail > 0 && m.scrollWidth > avail + 2) {
          var ratio = Math.max(0.65, avail / m.scrollWidth);
          scaled.push([m, m.style.fontSize]);
          m.style.fontSize = (ratio * 100).toFixed(1) + '%';
        }
      });
    });
    on(window, 'afterprint', function () {
      opened.forEach(function (d) { d.removeAttribute('open'); }); opened = [];
      scaled.forEach(function (p) { if (p[1]) p[0].style.fontSize = p[1]; else p[0].style.removeProperty('font-size'); }); scaled = [];
      $$('[data-hs-was-hidden]').forEach(function (el) { el.setAttribute('hidden', 'until-found'); el.removeAttribute('data-hs-was-hidden'); });
    });
    on(doc, 'beforematch', function (ev) {
      var d = ev.target.closest && ev.target.closest('details:not([open])');
      if (d) d.setAttribute('open', '');
    }, true);
    /* Jumping to a fragment inside a closed <details> opens it first. */
    function openTarget() {
      if (!location.hash) return;
      var t; try { t = doc.getElementById(decodeURIComponent(location.hash.slice(1))); } catch (e) { return; }
      if (!t) return;
      var d = t.closest('details:not([open])');
      while (d) { d.setAttribute('open', ''); d = d.parentElement && d.parentElement.closest('details:not([open])'); }
    }
    on(window, 'hashchange', openTarget);
    openTarget();
  }

  /* ---- Boot ----------------------------------------------------------------------- */
  var ready = false;
  var api = {
    version: '0.3.0',
    $: $, $$: $$, on: on, clamp: clamp, store: store,
    token: token, ms: ms, easing: easing, color: color, motion: motion, animate: animate, announce: announce,
    register: register, initAll: initAll, report: report, slug: slug, copyText: copyText, fitText: fitText, lightDismiss: lightDismiss,
    scanOverflow: scanOverflow
  };
  window.HtmlStyle = api;

  (function restore() {
    var m = store.get('motion'); if ((m === 'reduce' || m === 'full') && !root.hasAttribute('data-motion')) root.setAttribute('data-motion', m);
    var a = store.get('ambient'); if (a === 'paused') root.setAttribute('data-ambient', 'paused');
    var t = store.get('theme'); if ((t === 'light' || t === 'dark') && !root.hasAttribute('data-theme')) root.setAttribute('data-theme', t);
    root.classList.add('hs-js');
    resolveMotion();
  })();

  function boot() {
    if (ready) return;
    ready = true;
    initToggles(); initCopy(); initAnchors(); initPrint();
    var hdr = $('.hs-header');
    if (hdr && window.ResizeObserver) {
      var syncHdr = function () {
        var h = Math.round(hdr.getBoundingClientRect().height);
        if (h > 0 && Math.abs(h - 60) > 1) root.style.setProperty('--header-height', h + 'px');
        else root.style.removeProperty('--header-height');
      };
      new ResizeObserver(syncHdr).observe(hdr);
      syncHdr();
    }
    initAll(doc);
    fitText(doc);
    scanOverflow(doc);
    doc.dispatchEvent(new CustomEvent('hs:ready', { detail: api }));
    var settle = function () { fitText(doc); scanOverflow(doc); };
    on(window, 'load', settle);
    /* web fonts change label and line widths */
    if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(settle, function () {});
    var resizeTimer;
    on(window, 'resize', function () { clearTimeout(resizeTimer); resizeTimer = setTimeout(function () { scanOverflow(doc); }, 150); });
  }
  /* Deferred scripts run while readyState is already "interactive" but before
     DOMContentLoaded, so booting on DCL lets every later `defer` module register
     first. If this file is injected after DCL, `load` (or "complete") still boots. */
  if (doc.readyState === 'complete') boot();
  else { on(doc, 'DOMContentLoaded', boot); on(window, 'load', boot); }
})();
