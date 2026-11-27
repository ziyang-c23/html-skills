/* html-style · reading module (after html-style.js).
   Click-to-preview for footnotes, citations and definitions (never hover-only) ·
   evidence trace · colour-keyed prose ↔ figure marks · layered reading depth ·
   predict-then-reveal. Without JS every link still jumps to its target. */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) return;
  var $ = HS.$, $$ = HS.$$, on = HS.on, doc = document;

  /* ---- Shared preview popover ------------------------------------------------ */
  var pop, popTrigger = null;
  function ensurePop() {
    if (pop) return pop;
    pop = doc.createElement('div');
    pop.className = 'hs-popover';
    pop.id = 'hs-preview';
    pop.setAttribute('popover', 'auto');
    pop.setAttribute('role', 'dialog');
    pop.setAttribute('aria-modal', 'false');
    doc.body.appendChild(pop);
    on(pop, 'toggle', function (ev) {
      if (ev.newState === 'closed' && popTrigger) {
        if (pop.contains(doc.activeElement) || doc.activeElement === doc.body) popTrigger.focus({ preventScroll: true });
        popTrigger.setAttribute('aria-expanded', 'false');
        popTrigger = null;
      }
    });
    return pop;
  }
  function place(el, trigger) {
    var r = trigger.getBoundingClientRect();
    var w = el.offsetWidth, h = el.offsetHeight, vw = window.innerWidth, vh = window.innerHeight, gap = 8;
    var left = Math.min(Math.max(8, r.left + r.width / 2 - w / 2), vw - w - 8);
    var top = r.bottom + gap;
    if (top + h > vh - 8 && r.top - gap - h > 8) top = r.top - gap - h;
    el.style.left = left + 'px';
    el.style.top = Math.max(8, top) + 'px';
  }
  function preview(trigger, title, nodes, jumpHref, jumpLabel) {
    var p = ensurePop();
    if (p.matches(':popover-open')) p.hidePopover();
    p.innerHTML = '';
    var head = doc.createElement('p');
    head.className = 'hs-popover__title';
    head.textContent = title;
    head.tabIndex = -1;
    p.appendChild(head);
    nodes.forEach(function (n) { p.appendChild(n); });
    if (jumpHref) {
      var a = doc.createElement('a');
      a.href = jumpHref; a.textContent = jumpLabel || '跳到原处';
      a.className = 'hs-small';
      on(a, 'click', function () { p.hidePopover(); });
      var wrap = doc.createElement('p'); wrap.appendChild(a); p.appendChild(wrap);
    }
    p.setAttribute('aria-label', title);
    popTrigger = trigger;
    trigger.setAttribute('aria-expanded', 'true');
    trigger.setAttribute('aria-controls', 'hs-preview');
    p.showPopover();
    place(p, trigger);
    head.focus({ preventScroll: true });
  }
  function cloneContent(el, dropSel) {
    var c = el.cloneNode(true);
    c.removeAttribute('id');
    $$('[id]', c).forEach(function (n) { n.removeAttribute('id'); });
    if (dropSel) $$(dropSel, c).forEach(function (n) { n.remove(); });
    var frag = doc.createElement('div');
    while (c.firstChild) frag.appendChild(c.firstChild);
    return frag;
  }
  function targetOf(a) {
    var href = a.getAttribute('href') || '';
    if (href.charAt(0) !== '#') return null;
    try { return doc.getElementById(decodeURIComponent(href.slice(1))); } catch (e) { return null; }
  }
  /* Text of a block head as the reader sees it (same rule as the command menu in hs-navigation.js):
     flex / grid items and block children are separated, .hs-label is followed by a space and
     CSS-generated strings (the brackets around .hs-block__name) are kept, so a head written as
     <span class="hs-block__kind">定义 1</span><span class="hs-block__name">…</span> reads
     "定义 1（…）" instead of "定义 1…". Buttons, hidden parts and .hs-source are left out. */
  var TITLE_SKIP = 'button, [hidden], [aria-hidden="true"], script, style, svg, .hs-source, .hs-code__actions, .hs-noteref';
  function generated(el, pseudo) {
    var c = getComputedStyle(el, pseudo).content, s = '';
    if (c && c !== 'none' && c !== 'normal') c.replace(/"((?:\\.|[^"\\])*)"/g, function (m, t) { s += t.replace(/\\(.)/g, '$1'); });
    return s;
  }
  function readableText(root) {
    var out = '';
    var gap = function () { if (out && !/\s$/.test(out)) out += ' '; };
    (function walk(node, display) {
      for (var c = node.firstChild; c; c = c.nextSibling) {
        if (c.nodeType === 3) { out += c.nodeValue; continue; }
        if (c.nodeType !== 1 || c.matches(TITLE_SKIP)) continue;
        var cs = getComputedStyle(c);
        if (cs.display === 'none') continue;
        var apart = /flex|grid/.test(display) || !/^inline/.test(cs.display) || c.classList.contains('hs-label');
        if (apart) gap();
        out += generated(c, '::before');
        walk(c, cs.display);
        out += generated(c, '::after');
        if (apart) gap();
      }
    })(root, getComputedStyle(root).display);
    return out.replace(/\s+/g, ' ').replace(/ (?=[（【「『《〈])/g, '').trim();
  }

  on(doc, 'click', function (ev) {
    if (ev.defaultPrevented || ev.button !== 0 || ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
    var a = ev.target.closest && ev.target.closest('a.hs-noteref, a.hs-cite, [data-hs-def]');
    if (!a) return;
    var sel = a.hasAttribute('data-hs-def') ? a.getAttribute('data-hs-def') : null;
    var t = null;
    if (sel != null) { try { t = sel ? $(sel) : null; } catch (e) { t = null; } }
    else t = targetOf(a);
    if (!t) return;
    /* Sidenotes are already beside the text: highlight instead of preview. */
    if (t.matches('.hs-sidenote, .hs-margin')) {
      ev.preventDefault();
      t.setAttribute('data-active', '');
      t.scrollIntoView({ block: 'nearest', behavior: HS.motion.allowed() ? 'smooth' : 'auto' });
      setTimeout(function () { t.removeAttribute('data-active'); }, 1600);
      return;
    }
    ev.preventDefault();
    if (a.matches('.hs-cite')) preview(a, '参考文献', [cloneContent(t)], '#' + t.id, '查看完整参考文献');
    else if (a.hasAttribute('data-hs-def')) {
      var head = t.querySelector('.hs-block__head');
      preview(a, (head && readableText(head)) || '定义', [cloneContent(t.querySelector('.hs-block__body') || t)], '#' + t.id, '查看定义原文');
    }
    else preview(a, '注释 ' + a.textContent.trim(), [cloneContent(t, '.hs-backref')], '#' + t.id, '跳到注释列表');
  });
  on(window, 'resize', function () { if (pop && popTrigger && pop.matches(':popover-open')) place(pop, popTrigger); });
  on(window, 'scroll', function () { if (pop && popTrigger && pop.matches(':popover-open')) place(pop, popTrigger); }, { passive: true });

  /* ---- Evidence trace: data-hs-trace="#fig-2, #tab-1" ------------------------------
     Pointer hover uses short open/close intent delays so sweeping across prose does not flash;
     keyboard focus responds immediately. Reconciling from the active-trigger set prevents a
     leaving trigger's close timer from clearing a target shared with a newly entered trigger. */
  var HOVER_ENTER_MS = 90, HOVER_LEAVE_MS = 120;
  var traceTimers = new WeakMap(), traceHover = new Set(), traceFocus = new Set();
  function traceTargets(el) {
    return (el.getAttribute('data-hs-trace') || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean)
      .map(function (s) { try { return $(s); } catch (e) { return null; } }).filter(Boolean);
  }
  function syncTrace() {
    var wanted = new Set();
    traceHover.forEach(function (el) {
      if (!el.isConnected) { traceHover.delete(el); return; }
      traceTargets(el).forEach(function (t) { wanted.add(t); });
    });
    traceFocus.forEach(function (el) {
      if (!el.isConnected) { traceFocus.delete(el); return; }
      traceTargets(el).forEach(function (t) { wanted.add(t); });
    });
    $$('[data-hs-traced]').forEach(function (t) { if (!wanted.has(t)) t.removeAttribute('data-hs-traced'); });
    wanted.forEach(function (t) { t.setAttribute('data-hs-traced', ''); });
  }
  function scheduleTraceHover(el, onState, delay) {
    var prev = traceTimers.get(el);
    if (prev) clearTimeout(prev);
    traceTimers.set(el, setTimeout(function () {
      traceTimers.delete(el);
      if (onState) traceHover.add(el); else traceHover.delete(el);
      syncTrace();
    }, delay));
  }
  on(doc, 'pointerover', function (ev) {
    if (ev.pointerType === 'touch') return;
    var el = ev.target.closest && ev.target.closest('[data-hs-trace]');
    if (el && !(ev.relatedTarget && el.contains(ev.relatedTarget))) scheduleTraceHover(el, true, HOVER_ENTER_MS);
  });
  on(doc, 'pointerout', function (ev) {
    if (ev.pointerType === 'touch') return;
    var el = ev.target.closest && ev.target.closest('[data-hs-trace]');
    if (el && !(ev.relatedTarget && el.contains(ev.relatedTarget))) scheduleTraceHover(el, false, HOVER_LEAVE_MS);
  });
  on(doc, 'focusin', function (ev) {
    var el = ev.target.closest && ev.target.closest('[data-hs-trace]');
    if (!el) return;
    traceFocus.add(el);
    syncTrace();
  });
  on(doc, 'focusout', function (ev) {
    var el = ev.target.closest && ev.target.closest('[data-hs-trace]');
    if (!el || (ev.relatedTarget && el.contains(ev.relatedTarget))) return;
    traceFocus.delete(el);
    syncTrace();
  });

  /* ---- Colour-keyed prose: .hs-key[data-hs-target="selector"] -------------------- */
  var keyHover = new Set(), keyFocus = new Set(), keyBound = new Set();
  function syncKeys() {
    var activeMarks = new Set(), dimSvgs = new Set();
    keyBound.forEach(function (entry) {
      var k = entry.el;
      if (!k.isConnected) { keyBound.delete(entry); keyHover.delete(k); keyFocus.delete(k); return; }
      var active = keyHover.has(k) || keyFocus.has(k);
      if (active) {
        k.setAttribute('data-active', '');
        $$(entry.sel).forEach(function (m) {
          activeMarks.add(m);
          var svg = m.closest('svg');
          if (svg) dimSvgs.add(svg);
        });
      } else {
        k.removeAttribute('data-active');
      }
    });
    keyBound.forEach(function (entry) {
      $$(entry.sel).forEach(function (m) {
        if (activeMarks.has(m)) m.setAttribute('data-active', ''); else m.removeAttribute('data-active');
        var svg = m.closest('svg');
        if (svg && !dimSvgs.has(svg)) svg.removeAttribute('data-hs-series-dim');
      });
    });
    dimSvgs.forEach(function (svg) { svg.setAttribute('data-hs-series-dim', ''); });
  }
  HS.register('keys', function (scope) {
    $$('.hs-key[data-hs-target]', scope).forEach(function (k) {
      var sel = k.getAttribute('data-hs-target');
      if (!k.hasAttribute('tabindex')) k.tabIndex = 0;
      keyBound.add({ el: k, sel: sel });
      var timer = null;
      function scheduleHover(state, delay) {
        clearTimeout(timer);
        timer = setTimeout(function () {
          if (state) keyHover.add(k); else keyHover.delete(k);
          syncKeys();
        }, delay);
      }
      on(k, 'pointerenter', function (ev) { if (ev.pointerType !== 'touch') scheduleHover(true, HOVER_ENTER_MS); });
      on(k, 'pointerleave', function (ev) { if (ev.pointerType !== 'touch') scheduleHover(false, HOVER_LEAVE_MS); });
      on(k, 'focus', function () { keyFocus.add(k); syncKeys(); });
      on(k, 'blur', function () { keyFocus.delete(k); syncKeys(); });
    });
  });

  /* ---- Layered reading: control sets data-depth on its target ---------------------- */
  /* Several controls may drive one target (e.g. one in the page head, one in the sticky rail);
     they stay in step. Switching keeps the block at the reading line where it was. A link, a
     command-menu result or an address that points into a hidden layer opens the depth it needs
     first, so no jump lands on nothing. A layer marked data-fold gets a one-line note while it is
     hidden, saying what is folded there and opening it in place. */
  var RANK = { skim: 0, read: 1, deep: 2 };
  var BLOCKS = 'h2, h3, h4, p, li, figure, table, pre, blockquote, .hs-block, .hs-exercise, .hs-predict, .hs-equation, details, .hs-fold-note';
  function shown(el) { return !!el && el.getClientRects().length > 0; }
  function readingLine() { return parseFloat(getComputedStyle(doc.documentElement).scrollPaddingTop) || 0; }
  function focusOn(el) {
    if (!el.hasAttribute('tabindex') && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA|SUMMARY)$/.test(el.tagName)) el.setAttribute('tabindex', '-1');
    el.focus({ preventScroll: true });
  }
  function setupDepthTarget(target) {
    var state = { ctrls: [] };
    target._hsDepth = state;
    var zh = /^zh/i.test((target.closest('[lang]') || doc.documentElement).getAttribute('lang') || '');
    function values() {
      var v = [];
      state.ctrls.forEach(function (c) { $$('input[type="radio"]', c).forEach(function (r) { if (v.indexOf(r.value) < 0) v.push(r.value); }); });
      return v;
    }
    function current() { return target.getAttribute('data-depth') || ''; }
    function atLine() {
      var y = readingLine(), best = null, next = null;
      $$(BLOCKS, target).forEach(function (el) {
        if (!shown(el)) return;
        var r = el.getBoundingClientRect();
        if (r.top <= y + 1 && r.bottom > y) { if (!best || r.height < best.getBoundingClientRect().height) best = el; }
        else if (r.top > y && !next) next = el;
      });
      var el = best || next;
      return el ? { el: el, top: el.getBoundingClientRect().top } : null;
    }
    function restore(a) {
      if (!a) return;
      var el = a.el, top = a.top;
      if (!shown(el)) {                       /* its block was folded away: land on its note or what follows */
        var fold = el;
        while (fold.parentElement && fold.parentElement !== target && !shown(fold.parentElement)) fold = fold.parentElement;
        var note = fold.previousElementSibling;
        el = note && note.classList.contains('hs-fold-note') && shown(note) ? note
          : $$(BLOCKS, target).filter(function (b) { return shown(b) && !fold.contains(b) && (fold.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING); })[0];
        top = readingLine();
        if (!el) return;
      }
      window.scrollBy({ top: el.getBoundingClientRect().top - top, behavior: 'instant' });
    }
    state.set = function (v, opts) {
      opts = opts || {};
      if (!v || v === current()) { state.ctrls.forEach(sync); return; }
      var anchor = opts.keep ? atLine() : null;
      target.setAttribute('data-depth', v);
      HS.store.set('depth', v);
      state.ctrls.forEach(sync);
      if (anchor) restore(anchor);
      if (opts.announce) {
        var r = $('input[type="radio"][value="' + v + '"]', state.ctrls[0]);
        HS.announce((zh ? '阅读深度：' : 'Reading depth: ') + (r && r.nextElementSibling ? r.nextElementSibling.textContent : v));
      }
    };
    function sync(c) { $$('input[type="radio"]', c).forEach(function (r) { r.checked = r.value === current(); }); }
    /* the shallowest offered depth that shows an element inside hidden layers */
    function depthFor(el) {
      var need = 0;
      for (var p = el; p && p !== target; p = p.parentElement) {
        var l = p.getAttribute && p.getAttribute('data-layer');
        if (l && RANK[l] > need) need = RANK[l];
      }
      var offered = values().filter(function (v) { return RANK[v] >= need; }).sort(function (a, b) { return RANK[a] - RANK[b]; });
      return offered[0] || null;
    }
    function reveal(el, how) {
      if (!el || !target.contains(el) || shown(el) || !el.closest('[data-layer]')) return;
      var v = depthFor(el);
      if (!v || RANK[v] <= RANK[current()]) return;
      state.set(v, { announce: true });
      if (!how) return;
      el.scrollIntoView({ block: 'start', behavior: how === 'load' || !HS.motion.allowed() ? 'instant' : 'smooth' });
      focusOn(el);
    }
    function byHash(hash) {
      if (!hash || hash.length < 2) return null;
      try { return doc.getElementById(decodeURIComponent(hash.slice(1))); } catch (err) { return null; }
    }
    on(doc, 'click', function (ev) {
      var a = ev.target.closest && ev.target.closest('a[href*="#"]');
      if (a && a.origin === location.origin && a.pathname === location.pathname && a.search === location.search) reveal(byHash(a.hash), null);   /* the browser then jumps */
    }, true);
    on(window, 'hashchange', function () { reveal(byHash(location.hash), 'jump'); });
    on(doc, 'close', function (ev) {                                              /* ⌘K result chosen */
      if (ev.target.matches && ev.target.matches('dialog.hs-command')) setTimeout(function () { reveal(byHash(location.hash), 'jump'); }, 0);
    }, true);
    /* opt-in notes for folded layers */
    $$('[data-layer][data-fold]', target).forEach(function (layer) {
      var label = layer.getAttribute('data-fold');
      if (!label) {
        var names = $$('.hs-block__head, .hs-exercise__label, figure.hs-code, caption .hs-label', layer).map(function (n) {
          if (n.matches('figure')) return zh ? '代码' : 'code';
          if (n.matches('.hs-block__head')) {
            var k = $('.hs-block__kind', n), m = $('.hs-block__name', n);
            return (k ? k.textContent.trim() : '') + (m ? (zh ? '（' + m.textContent.trim() + '）' : ' (' + m.textContent.trim() + ')') : '');
          }
          return n.textContent.trim().split(/\s+/).slice(0, 2).join(' ');
        }).filter(Boolean);
        label = zh ? '完整内容里还有' + (names.length ? '：' + names.join('、') : '补充内容')
                   : 'Also in the full reading' + (names.length ? ': ' + names.join(', ') : '');
      }
      var note = doc.createElement('p'), text = doc.createElement('span'), open = doc.createElement('button');
      note.className = 'hs-fold-note';
      note.setAttribute('data-for-layer', layer.getAttribute('data-layer'));
      text.textContent = label;
      open.type = 'button';
      open.className = 'hs-button hs-button--ghost hs-button--small';
      open.textContent = zh ? '在这里展开' : 'Show here';
      note.appendChild(text);
      note.appendChild(open);
      layer.parentNode.insertBefore(note, layer);
      on(open, 'click', function () {
        var top = note.getBoundingClientRect().top, v = depthFor(layer.firstElementChild || layer) || depthFor(layer);
        if (!v) return;
        state.set(v, { announce: true });
        window.scrollBy({ top: layer.getBoundingClientRect().top - top, behavior: 'instant' });
        focusOn(layer);
      });
    });
    /* an address that already points into a hidden layer */
    setTimeout(function () { reveal(byHash(location.hash), 'load'); }, 0);
    return state;
  }
  HS.register('depth', function (ctrl) {
    var target = $(ctrl.getAttribute('data-target') || 'main');
    if (!target) return;
    var state = target._hsDepth || setupDepthTarget(target);
    state.ctrls.push(ctrl);
    var saved = HS.store.get('depth');
    var offered = $$('input[type="radio"]', ctrl).map(function (r) { return r.value; });
    var first = state.ctrls.length === 1;
    $$('input[type="radio"]', ctrl).forEach(function (r) {
      on(r, 'change', function () { if (r.checked) state.set(r.value, { keep: true, announce: true }); });
    });
    if (first) {
      var initial = saved && offered.indexOf(saved) >= 0 ? saved : (($('input[type="radio"]:checked', ctrl) || {}).value);
      if (initial) { target.setAttribute('data-depth', ''); state.set(initial); }
    } else {
      $$('input[type="radio"]', ctrl).forEach(function (r) { r.checked = r.value === target.getAttribute('data-depth'); });
    }
  });

  /* ---- Predict, then reveal ------------------------------------------------------------ */
  HS.register('predict', function (box) {
    var options = $$('[data-option]', box);
    var reveal = $('.hs-predict__reveal', box);
    var verdict = $('.hs-predict__verdict', box);
    options.forEach(function (b) {
      b.setAttribute('aria-pressed', 'false');
      on(b, 'click', function () {
        options.forEach(function (o) { o.setAttribute('aria-pressed', o === b ? 'true' : 'false'); });
        var correct = b.hasAttribute('data-correct');
        box.setAttribute('data-state', 'revealed');
        if (verdict) {
          verdict.setAttribute('data-correct', correct ? 'true' : 'false');
          verdict.textContent = correct ? (box.getAttribute('data-right') || '预测正确。') : (box.getAttribute('data-wrong') || '和数据不一致，看看下面的解释。');
        }
        if (reveal) reveal.hidden = false;
        HS.announce(verdict ? verdict.textContent : '已显示答案');
        box.dispatchEvent(new CustomEvent('hs:predict', { detail: { value: b.getAttribute('data-option'), correct: correct } }));
      });
    });
  });
})();
