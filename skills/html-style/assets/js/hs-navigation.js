/* html-style · navigation module (load after html-style.js, with `defer`).
   toc · tabs · command · back-to-top · dialog openers · progress fallback · floatnav ·
   site menu (narrow screens) · docs tree */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) { if (window.console) console.warn('[html-style] load html-style.js before hs-navigation.js'); return; }
  var $ = HS.$, $$ = HS.$$, on = HS.on, doc = document, root = doc.documentElement;
  var ICON_SEARCH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/></svg>';
  var ICON_CLOSE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
  var ICON_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>';

  function whenReady(fn) {
    var run = function () { try { fn(); } catch (e) { HS.report(e, 'navigation'); } };
    if (doc.readyState === 'loading') on(doc, 'DOMContentLoaded', run); else run();
  }
  function headerOffset() {
    var h = $('.hs-header');
    return (h ? h.getBoundingClientRect().height : 0) + 24;
  }
  function editable(el) {
    return el && (el.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName));
  }
  function scrollToEl(el) {
    el.scrollIntoView({ behavior: HS.motion.allowed() ? 'smooth' : 'auto', block: 'start' });
  }
  function focusTarget(el) {
    if (!el) return;
    if (!el.hasAttribute('tabindex') && !/^(A|BUTTON|INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) el.setAttribute('tabindex', '-1');
    el.focus({ preventScroll: true });
  }
  /* every closed <details> around el opens (nested ones too) */
  function openAncestors(el, within) {
    for (var d = el.parentElement && el.parentElement.closest('details'); d && (!within || within.contains(d)); d = d.parentElement && d.parentElement.closest('details')) {
      if (!d.open) d.open = true;
    }
  }
  function byId(id) {
    try { id = decodeURIComponent(id); } catch (e) { return null; }
    return id ? doc.getElementById(id) : null;
  }

  /* ---- TOC scrollspy: exactly one aria-current="true", held still while the page jumps ------
     A TOC link, a command-menu result and back-to-top scroll the page (smoothly when motion is
     allowed) past every section in between. While that scroll runs every scrollspy holds still:
     an entry that points at the destination becomes current at once, and position tracking
     resumes when the scroll ends (`scrollend`; without it, 300 ms after the last scroll event, or
     500 ms when nothing scrolled). If the reader takes over during the jump (wheel, touch,
     pointer, scrolling keys), the spies read the position once at the end; otherwise the
     destination stays current, also where the page cannot bring it up to the reading line.
     A `scrollend` counts only once the page rests where the jump puts it (or the reader took
     over): a scroll already under way when the jump began (the reader's own, or a smooth scroll
     the jump interrupts) still ends with a `scrollend` of its own, often before ours starts. */
  var spies = [], jumping = null;
  var SCROLL_KEYS = /^(PageUp|PageDown|Home|End|ArrowUp|ArrowDown| |Spacebar)$/;
  function dropJump(j) { clearTimeout(j.timer); j.offs.forEach(function (off) { off(); }); }
  function endJump() {
    var j = jumping;
    if (!j) return;
    jumping = null;
    dropJump(j);
    spies.forEach(function (spy) { spy.release(j.taken); });
  }
  /* scrollY at which scrollIntoView({ block: 'start' }) leaves el (null: the top) */
  function restingY(el) {
    if (!el) return 0;
    var y = el.getBoundingClientRect().top + window.scrollY -
      (parseFloat(getComputedStyle(root).scrollPaddingTop) || 0) - (parseFloat(getComputedStyle(el).scrollMarginTop) || 0);
    return Math.max(0, Math.min(root.scrollHeight - window.innerHeight, y));
  }
  function jump(target, scroll) {
    if (jumping) dropJump(jumping);
    var j = jumping = { taken: false, offs: [], timer: 0 };
    var wait = function (ms) { clearTimeout(j.timer); j.timer = setTimeout(endJump, ms); };
    var take = function (ev) { if (ev.type !== 'keydown' || SCROLL_KEYS.test(ev.key)) j.taken = true; };
    j.offs.push(on(window, 'scrollend', function () { if (j.taken || Math.abs(window.scrollY - restingY(target)) <= 2) endJump(); }));
    j.offs.push(on(window, 'scroll', function () { wait(300); }, { passive: true }));
    ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(function (t) { j.offs.push(on(window, t, take, { capture: true, passive: true })); });
    spies.forEach(function (spy) { spy.hold(target); });
    wait(500);
    scroll();
  }

  /* the scrollspy itself (data-hs="toc") */
  HS.register('toc', function (nav) {
    var links = $$('a[href^="#"]', nav);
    var items = links.map(function (a) {
      return { link: a, target: byId(a.getAttribute('href').slice(1)) };
    }).filter(function (it) { return it.target; });
    if (!items.length) return;
    var offsets = [], current = null, frame = 0, holding = false, held = null;
    function measure() {
      var y = window.scrollY;
      offsets = items.map(function (it) { return it.target.getBoundingClientRect().top + y; });
    }
    function show(next) {
      if (next === current) return;
      if (current) current.link.removeAttribute('aria-current');
      current = next;
      if (current) {
        current.link.setAttribute('aria-current', 'true');
        var scroller = nav.closest('.hs-rail--sticky');
        if (scroller && scroller.scrollHeight > scroller.clientHeight) {
          var r = current.link.getBoundingClientRect(), s = scroller.getBoundingClientRect();
          if (r.top < s.top + 40 || r.bottom > s.bottom - 40) scroller.scrollTop += r.top - s.top - s.height / 3;
        }
      }
      doc.dispatchEvent(new CustomEvent('hs:section', { detail: { id: current ? current.target.id : null, title: current ? current.link.textContent.trim() : '' } }));
    }
    function update() {
      frame = 0;
      if (holding) return;
      var line = window.scrollY + headerOffset() + window.innerHeight * 0.18;
      var idx = 0;
      for (var i = 0; i < offsets.length; i++) if (offsets[i] <= line) idx = i;
      if (window.innerHeight + window.scrollY >= doc.documentElement.scrollHeight - 4) idx = offsets.length - 1;
      if (window.scrollY < offsets[0] - window.innerHeight * 0.5) idx = -1;
      show(idx >= 0 ? items[idx] : null);
    }
    function schedule() { if (!frame && !holding) frame = requestAnimationFrame(update); }
    spies.push({
      hold: function (target) {
        holding = true;
        held = null;
        for (var i = 0; i < items.length && !held; i++) if (items[i].target === target) held = items[i];
        if (held) show(held);
      },
      release: function (taken) {
        holding = false;
        if (taken || !held) { measure(); update(); }
        held = null;
      }
    });
    measure(); update();
    on(window, 'scroll', schedule, { passive: true });
    on(window, 'resize', function () { measure(); schedule(); });
    if (window.ResizeObserver) new ResizeObserver(function () { measure(); schedule(); }).observe(doc.body);
    on(nav, 'click', function (ev) {
      var a = ev.target.closest('a[href^="#"]');
      if (!a) return;
      var it = items.filter(function (x) { return x.link === a; })[0];
      if (!it) return;
      ev.preventDefault();
      /* A TOC inside a dialog (drawer) closes it first: close() hands focus back to the opener
         synchronously, and our close handler would do it again later. Clearing the stored return
         target and focusing the heading afterwards leaves focus on the heading. */
      var dlg = nav.closest('dialog');
      if (dlg && dlg.open) { dlg._hsReturn = null; dlg.close(); }
      history.pushState(null, '', a.getAttribute('href'));
      openAncestors(it.target);
      jump(it.target, function () { scrollToEl(it.target); });
      focusTarget(it.target);
    });
  });

  /* ---- Floating nav: mirrors the current section ------------------------------- */
  HS.register('floatnav', function (el) {
    var label = $('.hs-floatnav__current', el);
    if (!label) return;
    var initial = label.textContent;
    on(doc, 'hs:section', function (ev) { label.textContent = ev.detail.title || initial; });
  });

  /* ---- Tabs: roving tabindex, automatic activation, moving indicator -------------- */
  HS.register('tabs', function (el) {
    var list = $('[role="tablist"]', el);
    var tabs = $$('[role="tab"]', list);
    if (!tabs.length) return;
    function panelOf(tab) { return doc.getElementById(tab.getAttribute('aria-controls')); }
    function indicator(tab) {
      if (!tab) return;
      var lr = list.getBoundingClientRect(), tr = tab.getBoundingClientRect();
      if (!tr.width) return;
      list.style.setProperty('--hs-ind-x', (tr.left - lr.left + list.scrollLeft + 12) + 'px');
      list.style.setProperty('--hs-ind-w', Math.max(0, tr.width - 24));
    }
    function select(tab, focus, fromSync) {
      tabs.forEach(function (t) {
        var sel = t === tab;
        t.setAttribute('aria-selected', sel ? 'true' : 'false');
        t.tabIndex = sel ? 0 : -1;
        var p = panelOf(t); if (p) p.hidden = !sel;
      });
      if (focus) tab.focus();
      indicator(tab);
      var key = el.getAttribute('data-sync');
      if (key && !fromSync) {
        var value = tab.getAttribute('data-value') || tab.textContent.trim();
        HS.store.set('tabs:' + key, value);
        var escKey = window.CSS && CSS.escape ? CSS.escape(key) : key.replace(/["\\]/g, '\\$&');
        $$('[data-hs~="tabs"][data-sync="' + escKey + '"]').forEach(function (other) {
          if (other !== el && other._hsSelect) other._hsSelect(value);
        });
      }
    }
    el._hsSelect = function (value) {
      var t = tabs.filter(function (x) { return (x.getAttribute('data-value') || x.textContent.trim()) === value; })[0];
      if (t) select(t, false, true);
    };
    var initial = tabs.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0] || tabs[0];
    var synced = el.getAttribute('data-sync') && HS.store.get('tabs:' + el.getAttribute('data-sync'));
    select(initial, false, true);
    if (synced) el._hsSelect(synced);
    on(list, 'click', function (ev) { var t = ev.target.closest('[role="tab"]'); if (t) select(t, false); });
    on(list, 'keydown', function (ev) {
      var i = tabs.indexOf(doc.activeElement); if (i < 0) return;
      var n = null;
      if (ev.key === 'ArrowRight') n = tabs[(i + 1) % tabs.length];
      else if (ev.key === 'ArrowLeft') n = tabs[(i - 1 + tabs.length) % tabs.length];
      else if (ev.key === 'Home') n = tabs[0];
      else if (ev.key === 'End') n = tabs[tabs.length - 1];
      if (n) { ev.preventDefault(); select(n, true); }
    });
    function syncIndicator() {
      var s = tabs.filter(function (t) { return t.getAttribute('aria-selected') === 'true'; })[0];
      if (s) indicator(s);
    }
    on(window, 'resize', syncIndicator);
    if (window.ResizeObserver) new ResizeObserver(syncIndicator).observe(list);
    if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(syncIndicator);
  });

  /* ---- Back to top ----------------------------------------------------------------- */
  HS.register('back-to-top', function (btn) {
    var frame = 0;
    function update() { frame = 0; btn.setAttribute('data-state', window.scrollY > window.innerHeight * 1.5 ? 'visible' : 'hidden'); }
    on(window, 'scroll', function () { if (!frame) frame = requestAnimationFrame(update); }, { passive: true });
    update();
    on(btn, 'click', function () {
      jump(null, function () { window.scrollTo({ top: 0, behavior: HS.motion.allowed() ? 'smooth' : 'auto' }); });
      focusTarget($('main h1') || $('main') || doc.body);
    });
  });

  /* ---- Reading progress fallback (CSS scroll timelines do this natively) ---------------- */
  HS.register('progress', function (bar) {
    if (window.CSS && CSS.supports && CSS.supports('animation-timeline: scroll()')) return;
    var frame = 0;
    function update() {
      frame = 0;
      var max = doc.documentElement.scrollHeight - window.innerHeight;
      bar.style.setProperty('--hs-progress', max > 0 ? (window.scrollY / max).toFixed(4) : 0);
    }
    on(window, 'scroll', function () { if (!frame) frame = requestAnimationFrame(update); }, { passive: true });
    update();
  });

  /* ---- Generic dialog openers: [data-hs-open="#id"], [data-hs-close] ------------------- */
  on(doc, 'click', function (ev) {
    var opener = ev.target.closest && ev.target.closest('[data-hs-open]');
    if (opener) {
      var dlg = $(opener.getAttribute('data-hs-open'));
      if (dlg && dlg.showModal && !dlg.open) { ev.preventDefault(); dlg._hsReturn = opener; dlg.showModal(); }
      return;
    }
    var closer = ev.target.closest && ev.target.closest('[data-hs-close]');
    if (closer) { var d = closer.closest('dialog'); if (d) d.close(closer.getAttribute('data-hs-close') || ''); }
  });
  /* Drawers and dialogs with data-light-dismiss close on a click on the backdrop (outside the
     dialog box); HS.lightDismiss ignores a drag that only ends there. */
  function outsideBox(dlg) {
    return function (ev) {
      if (ev.target !== dlg) return false;
      var r = dlg.getBoundingClientRect();
      return ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom;
    };
  }
  function bindDismiss(dlg) { if (!dlg._hsDismiss) { dlg._hsDismiss = true; HS.lightDismiss(dlg, outsideBox(dlg)); } }
  $$('dialog.hs-drawer, dialog[data-light-dismiss]').forEach(bindDismiss);
  /* a drawer added to the page later is bound when it opens (the toggle event fires on showModal) */
  on(doc, 'toggle', function (ev) {
    var t = ev.target;
    if (t && t.tagName === 'DIALOG' && t.open && (t.classList.contains('hs-drawer') || t.hasAttribute('data-light-dismiss'))) bindDismiss(t);
  }, true);
  on(doc, 'close', function (ev) {
    var d = ev.target;
    if (d && d._hsReturn && doc.contains(d._hsReturn)) { d._hsReturn.focus(); d._hsReturn = null; }
  }, true);

  /* ---- Site menu on narrow screens ------------------------------------------------------------
     navigation.css hides .hs-nav below 768px. When .hs-header has one, a menu button
     (button.hs-icon-button.hs-nav-toggle, first in .hs-header__tools, shown only below 768px)
     opens a start-side drawer (dialog.hs-drawer.hs-nav-drawer, built on first use and kept) with
     the same links, aria-current="page" kept. The drawer closes on Esc, on a click on the backdrop
     (drag-safe) and when one of its links is followed; focus returns to the button. Below 480px
     the header's ambient toggle is hidden and a labelled copy sits at the end of the drawer. */
  function sameDocTarget(a) {
    if (!a.hash || a.origin + a.pathname + a.search !== location.origin + location.pathname + location.search) return null;
    return byId(a.hash.slice(1));
  }
  function siteDrawer(nav, tools) {
    var id = 'hs-nav-drawer', n = 2;
    while (doc.getElementById(id)) id = 'hs-nav-drawer-' + n++;
    var d = doc.createElement('dialog');
    d.className = 'hs-drawer hs-nav-drawer';
    d.id = id;
    d.setAttribute('data-side', 'start');
    d.setAttribute('aria-labelledby', id + '-title');
    d.innerHTML = '<div class="hs-drawer__head"><h2 id="' + id + '-title">站点导航</h2>' +
      '<button class="hs-icon-button" type="button" data-hs-close aria-label="关闭">' + ICON_CLOSE + '</button></div>' +
      '<div class="hs-drawer__body"><nav class="hs-nav-drawer__nav"><ul class="hs-nav-drawer__list"></ul></nav></div>';
    var list = $('ul', d), body = $('.hs-drawer__body', d);
    $('nav', d).setAttribute('aria-label', nav.getAttribute('aria-label') || '站点');
    $$('a[href], [aria-current="page"]', nav).forEach(function (a) {
      var li = doc.createElement('li'), c = a.cloneNode(true);
      c.removeAttribute('id');
      $$('[id]', c).forEach(function (x) { x.removeAttribute('id'); });
      li.appendChild(c);
      list.appendChild(li);
    });
    var amb = $('[data-hs-ambient-toggle]', tools);
    if (amb) {     /* the core keeps every [data-hs-ambient-toggle] in sync once it exists */
      var box = doc.createElement('div'), b = doc.createElement('button');
      box.className = 'hs-nav-drawer__tools';
      b.type = 'button';
      b.className = 'hs-button hs-button--quiet hs-toggle';
      b.setAttribute('data-hs-ambient-toggle', '');
      b.setAttribute('aria-pressed', amb.getAttribute('aria-pressed') || 'false');
      $$('svg', amb).forEach(function (s) { b.appendChild(s.cloneNode(true)); });
      b.appendChild(doc.createTextNode(amb.getAttribute('aria-label') || '暂停背景动态'));
      box.appendChild(b);
      body.appendChild(box);
    }
    doc.body.appendChild(d);
    bindDismiss(d);
    on(d, 'click', function (ev) {
      var a = ev.target.closest && ev.target.closest('a[href]');
      if (!a || ev.defaultPrevented || ev.button || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      var t = sameDocTarget(a);
      d._hsReturn = null;
      d.close();
      if (!t) return;     /* another page: the browser follows the link */
      ev.preventDefault();
      history.pushState(null, '', a.hash);
      openAncestors(t);
      jump(t, function () { scrollToEl(t); });
      focusTarget(t);
    });
    return d;
  }
  function siteMenu() {
    var header = $('.hs-header'), nav = header && $('.hs-nav', header);
    if (!nav || $('.hs-nav-toggle', header)) return;
    var tools = $('.hs-header__tools', header);
    if (!tools) { tools = doc.createElement('div'); tools.className = 'hs-header__tools'; nav.parentNode.insertBefore(tools, nav.nextSibling); }
    var btn = doc.createElement('button'), drawer = null;
    btn.type = 'button';
    btn.className = 'hs-icon-button hs-nav-toggle';
    btn.setAttribute('aria-label', '站点导航');
    btn.setAttribute('aria-haspopup', 'dialog');
    btn.innerHTML = ICON_MENU;
    tools.insertBefore(btn, tools.firstChild);
    on(btn, 'click', function () {
      if (!drawer) drawer = siteDrawer(nav, tools);
      if (!drawer.open) { drawer._hsReturn = btn; drawer.showModal(); }
    });
  }

  /* ---- Docs tree: the branch holding the current page starts open ----------------------------
     nav.hs-doctree: nested lists, <details> per section, a[aria-current="page"] for this page.
     Every <details> around the current link opens on load (native keyboard otherwise); in a
     scrolling sticky rail the rail itself scrolls to the link, the page does not move. */
  function doctrees() {
    $$('.hs-doctree').forEach(function (tree) {
      var cur = $('a[aria-current="page"]', tree);
      if (!cur) return;
      openAncestors(cur, tree);
      var rail = tree.closest('.hs-rail--sticky');
      if (rail && rail.scrollHeight > rail.clientHeight) {
        var r = cur.getBoundingClientRect(), s = rail.getBoundingClientRect();
        if (r.top < s.top || r.bottom > s.bottom) rail.scrollTop += r.top - s.top - s.height / 3;
      }
    });
  }
  whenReady(siteMenu);
  whenReady(doctrees);

  /* ---- Command menu -------------------------------------------------------------------- */
  /* Text of a caption or block head as the reader sees it. Raw textContent glues parts that only CSS
     separates (flex / grid items such as .hs-block__kind + .hs-block__name or .hs-code__file + __lang,
     the margin after .hs-label) and loses CSS-generated text such as the brackets around
     .hs-block__name ("定义 1带温度的 softmax"). Buttons, hidden parts and .hs-source are left out. */
  var TITLE_SKIP = 'button, [hidden], [aria-hidden="true"], script, style, svg, annotation, annotation-xml, .hs-anchor, .hs-source, .hs-code__actions, .hs-noteref';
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
  function captionOf(el) {
    return $(':scope > figcaption, :scope > caption, :scope > .hs-block__head', el) || $('figcaption, caption, .hs-block__head', el);
  }
  function buildCommandDialog() {
    var d = doc.createElement('dialog');
    d.className = 'hs-command';
    d.setAttribute('data-hs', 'command');
    d.setAttribute('aria-label', '搜索本页与命令');
    d.innerHTML =
      '<div class="hs-command__field">' + ICON_SEARCH +
      '<input class="hs-command__input" type="text" role="combobox" aria-expanded="true" aria-autocomplete="list" aria-controls="hs-command-list" placeholder="搜索章节、图表或命令" autocomplete="off" spellcheck="false"></div>' +
      '<div class="hs-command__list" id="hs-command-list" role="listbox" aria-label="结果"></div>' +
      '<p class="hs-command__empty" hidden></p>' +
      '<p class="hs-command__foot"><span><kbd>↑</kbd> <kbd>↓</kbd> 选择</span><span><kbd>Enter</kbd> 打开</span><span><kbd>Esc</kbd> 清空 / 关闭</span><span class="hs-visually-hidden" role="status" aria-live="polite" data-hs-command-status></span></p>';
    doc.body.appendChild(d);
    return d;
  }
  /* ---- Command menu: other pages of the site (window.HtmlStyleSiteIndex) ------------------------
     A classic script included by every page sets
       window.HtmlStyleSiteIndex = { base: document.currentScript.src, entries: [{ title, href, group?, hint?, keywords? }] }
     Each href is resolved against `base` (the index file's own URL, so one file serves pages in
     any folder); a bare array of entries is resolved against the page. Entries that point at this
     page are left out (its own headings are indexed live); only http(s) and file URLs count.
     Read on every opening, so the index script may load before or after this module. */
  var SITE_GROUP = '其他页面';
  function pageKey(u) { return u.origin + u.pathname.replace(/\/index\.html?$/i, '/') + u.search; }
  function siteEntries() {
    var idx = window.HtmlStyleSiteIndex, entries = Array.isArray(idx) ? idx : idx && idx.entries, base = doc.baseURI;
    if (!Array.isArray(entries)) return [];
    if (!Array.isArray(idx) && idx.base) { try { base = new URL(idx.base, doc.baseURI).href; } catch (e) { /* keep the page */ } }
    var here = pageKey(new URL(location.href)), out = [];
    entries.forEach(function (e) {
      if (!e || typeof e.title !== 'string' || !e.title.trim() || typeof e.href !== 'string') return;
      var u; try { u = new URL(e.href, base); } catch (err) { return; }
      if (!/^(https?|file):$/.test(u.protocol) || pageKey(u) === here) return;
      out.push({ title: e.title.trim(), group: e.group || SITE_GROUP, hint: e.hint || '', href: u.href, keywords: [].concat(e.keywords || []).join(' '), site: true });
    });
    return out;
  }
  function commandIndex() {
    var items = [];
    var main = $('main') || doc.body;
    $$('h2[id], h3[id]', main).forEach(function (h) {
      items.push({ title: readableText(h) || h.id, group: '本页章节', hint: h.tagName === 'H2' ? '章节' : '小节', href: '#' + h.id });
    });
    $$('figure[id], table[id], .hs-equation[id], .hs-block[id]', main).forEach(function (f) {
      var cap = captionOf(f);
      var name = f.getAttribute('aria-label') || (cap ? readableText(cap) : '');
      items.push({ title: name ? name.slice(0, 80) : f.id, group: '图表与公式', hint: f.tagName === 'TABLE' ? '表' : '跳转', href: '#' + f.id });
    });
    $$('script[type="application/json"][data-hs-command-index]').forEach(function (s) {
      try { JSON.parse(s.textContent).forEach(function (it) { items.push({ title: it.title, group: it.group || '页面', hint: it.hint || '', href: it.href, keywords: it.keywords || '' }); }); }
      catch (e) { HS.report(e, 'command index'); }
    });
    items.push({ title: '切换主题（跟随系统 / 浅色 / 深色）', group: '操作', hint: '主题', run: function () {
      var b = $('[data-hs-theme-toggle]');
      if (b) { b.click(); return; }
      var c = root.getAttribute('data-theme');
      var next = c === 'light' ? 'dark' : (c === 'dark' ? null : 'light');
      if (next) { root.setAttribute('data-theme', next); HS.store.set('theme', next); }
      else { root.removeAttribute('data-theme'); HS.store.set('theme', null); }
      HS.announce('已切换主题：' + (next === 'light' ? '浅色' : next === 'dark' ? '深色' : '跟随系统'));
    } });
    items.push({ title: '减少或恢复动态效果', group: '操作', hint: '动效', run: function () { var b = $('[data-hs-motion-toggle]'); if (b) b.click(); else HS.motion.setOverride(HS.motion.allowed() ? 'reduce' : null); } });
    items.push({ title: '暂停或继续背景动态', group: '操作', hint: '动效', run: function () { HS.motion.setAmbient(root.getAttribute('data-ambient') !== 'paused'); } });
    items.push({ title: '打印或另存为 PDF', group: '操作', hint: '打印', run: function () { window.print(); } });
    items.push({ title: '复制本页链接', group: '操作', hint: '链接', run: copyPageLink });
    if ($('[data-hs-command-open]')) {
      items.push({ title: slashOn() ? '关闭“/”快捷键' : '开启“/”快捷键', group: '操作', hint: '快捷键', keywords: 'slash shortcut keyboard 斜杠 单键 快捷键', run: function () {
        var now = setSlash(!slashOn());
        HS.announce(now ? '已开启“/”快捷键' : '已关闭“/”快捷键；⌘K 或 Ctrl+K 仍可打开查找');
      } });
    }
    items = items.concat(siteEntries());
    items.forEach(function (it) {
      it.title = String(it.title == null ? '' : it.title);
      it.pt = prep(it.title);
      it.pk = prep((it.keywords || '') + ' ' + (it.group || ''));
    });
    return items;
  }
  /* ---- Copy this page's link: clipboard, then the selection fallback (HS.copyText); when both
     are refused the link is shown, selected, in a small dialog to copy by hand. ---------------- */
  function copyPageLink() {
    var url = location.href;
    HS.copyText(url).then(function () { HS.announce('已复制本页链接'); }, function () { showLink(url); });
  }
  function showLink(url) {
    var d = $('#hs-copy-link');
    if (!d) {
      d = doc.createElement('dialog');
      d.className = 'hs-modal';
      d.id = 'hs-copy-link';
      d.setAttribute('aria-labelledby', 'hs-copy-link-title');
      d.setAttribute('aria-describedby', 'hs-copy-link-desc');
      d.innerHTML = '<div class="hs-modal__head"><h2 id="hs-copy-link-title">复制本页链接</h2>' +
        '<button class="hs-icon-button" type="button" data-hs-close aria-label="关闭">' + ICON_CLOSE + '</button></div>' +
        '<div class="hs-modal__body"><p id="hs-copy-link-desc">浏览器没有允许脚本写入剪贴板。链接已在下面选中：按 ⌘C 或 Ctrl+C 复制，按 Esc 关闭。</p>' +
        '<div class="hs-field"><label class="hs-field__label" for="hs-copy-link-url">本页链接</label>' +
        '<input class="hs-input" id="hs-copy-link-url" type="text" readonly spellcheck="false" autocomplete="off"></div></div>';
      doc.body.appendChild(d);
    }
    var input = $('input', d);
    input.value = url;
    if (!d.open) { d._hsReturn = doc.activeElement !== doc.body ? doc.activeElement : null; d.showModal(); }
    input.focus();
    input.select();
    HS.announce('无法访问剪贴板，链接已选中，请手动复制');
  }
  /* ---- Single-key "/" shortcut: on by default and can be switched off (WCAG 2.1.4) ----------
     Saved as localStorage 'html-style:slash' = 'off'. Command menu item "关闭 / 开启“/”快捷键" and
     HtmlStyle.slashShortcut() → boolean, HtmlStyle.slashShortcut(false | true) → sets and saves.
     ⌘K / Ctrl+K always work. aria-keyshortcuts on the triggers that declared "/" follows. */
  function slashOn() { return HS.store.get('slash') !== 'off'; }
  function syncSlash() {
    var enabled = slashOn();
    $$('[data-hs-command-open][aria-keyshortcuts]').forEach(function (b) {
      var keys = b.getAttribute('aria-keyshortcuts').split(/\s+/).filter(Boolean);
      if (keys.indexOf('/') >= 0) b.setAttribute('data-hs-slash-key', '');
      if (!b.hasAttribute('data-hs-slash-key')) return;
      keys = keys.filter(function (k) { return k !== '/'; });
      if (enabled) keys.push('/');
      b.setAttribute('aria-keyshortcuts', keys.join(' '));
    });
  }
  function setSlash(enabled) { HS.store.set('slash', enabled ? null : 'off'); syncSlash(); return slashOn(); }
  HS.slashShortcut = function (enabled) { return arguments.length ? setSlash(!!enabled) : slashOn(); };
  syncSlash();
  on(window, 'storage', function (ev) { if (ev.key === 'html-style:slash') syncSlash(); });

  /* ---- Command menu: matching ------------------------------------------------------------------
     Query and titles are compared folded: NFKC (full-width ↔ half-width, ligatures, compatibility
     ideographs), lower case, without whitespace, punctuation or format characters. A query of
     Latin letters and digits also matches Chinese titles by pinyin initials ("dx" → 动效): each
     Han character's initial is found with Intl.Collator('zh-Hans-CN-u-co-pinyin') against
     boundary strings, no dictionary. Ranking: whole title > title prefix > title substring
     (earlier is better) > keywords / group > initials (whole, prefix, then substring) > initials
     of keywords > the title's letters in order. Each fold keeps a map back to the original text,
     so <mark> wraps what the reader typed even when the title is written differently. */
  function unicodeRe(src, fallback) { try { return new RegExp(src, 'u'); } catch (e) { return fallback; } }
  var DROP = unicodeRe('[\\s\\p{P}\\p{Cf}]', /[\s!-\/:-@\[-`{-~\u00a1-\u00bf\u2000-\u206f\u3000-\u303f\ufe10-\ufe1f\ufe30-\ufe6f\uff01-\uff0f\uff1a-\uff20\uff3b-\uff40\uff5b-\uff65]/);
  var COMBINING = unicodeRe('\\p{M}', /[\u0300-\u036f\u1ab0-\u1aff\u1dc0-\u1dff\u20d0-\u20ff\u3099\u309a\ufe20-\ufe2f]/);
  function isHan(cp) { return (cp >= 0x3400 && cp <= 0x4dbf) || (cp >= 0x4e00 && cp <= 0x9fff) || (cp >= 0x20000 && cp <= 0x323af); }
  /* Pinyin initial of one Han character, or ''. ICU's pinyin collation carries index boundaries
     U+FDD0 + letter that sort just before the first character of each initial; where they are
     missing, the first character of each initial (current ICU data) serves instead. Either list
     is used only after it classifies a sample of common characters correctly. */
  var pinyin = null;
  function pinyinOf(ch) {
    if (!pinyin) {
      pinyin = function () { return ''; };
      var col = null;
      try { col = new Intl.Collator('zh-Hans-CN-u-co-pinyin'); if (col.resolvedOptions().collation !== 'pinyin') col = null; } catch (e) { col = null; }
      if (col) {
        var letters = 'abcdefghjklmnopqrstwxyz', sample = '啊八擦大鹅发嘎哈鸡开拉妈拿欧趴七然撒他挖西压杂';
        var build = function (bounds) {
          var cache = Object.create(null);
          var fn = function (c) {
            if (c in cache) return cache[c];
            var lo = 0, hi = bounds.length - 1, k = -1;
            while (lo <= hi) { var mid = (lo + hi) >> 1; if (col.compare(bounds[mid], c) <= 0) { k = mid; lo = mid + 1; } else hi = mid - 1; }
            return (cache[c] = k < 0 ? '' : letters.charAt(k));
          };
          for (var i = 0; i < sample.length; i++) if (fn(sample.charAt(i)) !== letters.charAt(i)) return null;
          return fn;
        };
        pinyin = build(letters.toUpperCase().split('').map(function (l) { return '\uFDD0' + l; })) ||
          build('吖丷嚓咑妸发旮哈丌咔垃呣拏喔妑七呥仨他屲夕丫帀'.split('')) || pinyin;
      }
    }
    return pinyin(ch);
  }
  /* text → { text, units: [[start, end]…] (a character with its combining marks), fold, fmap
     (fold index → unit), ini (initials: pinyin letter per Han character, a–z / 0–9 kept), imap } */
  function prep(text) {
    var p = { text: text, units: [], fold: '', fmap: [], ini: '', imap: [] };
    for (var i = 0; i < text.length;) {
      var j = i + (text.codePointAt(i) > 0xffff ? 2 : 1);
      while (j < text.length) { var w = text.codePointAt(j) > 0xffff ? 2 : 1; if (!COMBINING.test(text.substr(j, w))) break; j += w; }
      var u = p.units.length, unit = text.slice(i, j), f = (unit.normalize ? unit.normalize('NFKC') : unit).toLowerCase(), k, c;
      p.units.push([i, j]);
      for (k = 0; k < f.length; k++) { c = f.charAt(k); if (!DROP.test(c)) { p.fold += c; p.fmap.push(u); } }
      var head = f.length ? f.codePointAt(0) : 0;
      if (isHan(head)) { c = pinyinOf(String.fromCodePoint(head)); if (c) { p.ini += c; p.imap.push(u); } }
      else for (k = 0; k < f.length; k++) { c = f.charAt(k); if (/[a-z0-9]/.test(c)) { p.ini += c; p.imap.push(u); } }
      i = j;
    }
    return p;
  }
  function rank(it, q) {
    var n = q.fold.length;
    if (!n) return { s: 1 };
    var t = it.pt, i = t.fold.indexOf(q.fold);
    if (i === 0) return { s: t.fold.length === n ? 5000 : 4000, hl: [0, n, t.fmap] };
    if (i > 0) return { s: 3000 - Math.min(i, 99), hl: [i, i + n, t.fmap] };
    if (it.pk.fold.indexOf(q.fold) >= 0) return { s: 2500 };
    if (q.latin) {
      i = t.ini.indexOf(q.fold);
      if (i >= 0) return { s: i ? 2100 - Math.min(i, 99) : t.ini.length === n ? 2300 : 2200, hl: [i, i + n, t.imap] };
      if (it.pk.ini.indexOf(q.fold) >= 0) return { s: 1500 };
    }
    for (var k = 0, at = 0; k < n; k++) { at = t.fold.indexOf(q.fold.charAt(k), at); if (at < 0) return { s: 0 }; at++; }
    return { s: 1000 };
  }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function highlight(p, hl) {
    if (!hl || hl[0] >= hl[1]) return esc(p.text);
    var a = p.units[hl[2][hl[0]]][0], b = p.units[hl[2][hl[1] - 1]][1];
    return esc(p.text.slice(0, a)) + '<mark>' + esc(p.text.slice(a, b)) + '</mark>' + esc(p.text.slice(b));
  }
  var LIMIT = 50, SITE_IDLE = 12;    /* results while typing; other pages listed before typing */

  /* Listbox structure (APG "grouped listbox"): div[role=listbox] > ul[role=group]
     [aria-labelledby=its header] > li[role=presentation] header + li[role=option]. Groups appear
     in the order of their best result; ↑/↓ follow the visual order. With no results the listbox
     is hidden, the combobox says aria-expanded="false" and a plain paragraph explains. */
  function setupCommand(dlg) {
    if (dlg._hsCommand) return dlg._hsCommand;
    var input = $('.hs-command__input', dlg), list = $('.hs-command__list', dlg), status = $('[data-hs-command-status]', dlg);
    if (list.tagName !== 'DIV') {      /* an authored ul listbox cannot hold the group lists */
      var div = doc.createElement('div');
      Array.prototype.forEach.call(list.attributes, function (a) { div.setAttribute(a.name, a.value); });
      list.parentNode.replaceChild(div, list);
      list = div;
    }
    var empty = $('.hs-command__empty', dlg);
    if (!empty) { empty = doc.createElement('p'); empty.className = 'hs-command__empty'; empty.hidden = true; list.parentNode.insertBefore(empty, list.nextSibling); }
    var results = [], active = -1, statusTimer, index = null;
    function render() {
      var raw = input.value, q = prep(raw.trim()), all = index || (index = commandIndex()), scored = [], site = 0;
      q.latin = /^[a-z0-9]+$/.test(q.fold);
      all.forEach(function (it, n) { var r = rank(it, q); if (r.s > 0) scored.push({ it: it, s: r.s, hl: r.hl, n: n }); });
      if (q.fold) { scored.sort(function (a, b) { return b.s - a.s || a.n - b.n; }); scored.length = Math.min(scored.length, LIMIT); }
      else scored = scored.filter(function (r) { return !r.it.site || ++site <= SITE_IDLE; });
      var groups = [], byName = Object.create(null);
      scored.forEach(function (r) {
        var g = byName[r.it.group];
        if (!g) { g = byName[r.it.group] = { name: r.it.group, rows: [] }; groups.push(g); }
        g.rows.push(r);
      });
      results = [];
      list.textContent = '';
      groups.forEach(function (g, gi) {
        var ul = doc.createElement('ul'), head = doc.createElement('li');
        ul.className = 'hs-command__section'; ul.setAttribute('role', 'group'); ul.setAttribute('aria-labelledby', 'hs-cmd-g' + gi);
        head.className = 'hs-command__group'; head.id = 'hs-cmd-g' + gi; head.setAttribute('role', 'presentation'); head.textContent = g.name;
        ul.appendChild(head);
        g.rows.forEach(function (r) {
          var i = results.length, li = doc.createElement('li');
          results.push(r.it);
          li.className = 'hs-command__item'; li.id = 'hs-cmd-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
          li.innerHTML = '<span>' + highlight(r.it.pt, r.hl) + '</span><span class="hs-command__hint">' + esc(r.it.hint || '') + '</span>';
          on(li, 'click', function () { activate(i); });
          on(li, 'pointermove', function () { if (active !== i) setActive(i); });
          ul.appendChild(li);
        });
        list.appendChild(ul);
      });
      var none = !results.length;
      list.hidden = none;
      empty.hidden = !none;
      input.setAttribute('aria-expanded', none ? 'false' : 'true');
      if (none) empty.textContent = '没有匹配“' + raw.trim() + '”的章节或命令。试试更短的词，或按 Esc 清空。';
      active = -1;
      setActive(none ? -1 : 0);
      clearTimeout(statusTimer);
      statusTimer = setTimeout(function () { if (status) status.textContent = results.length ? results.length + ' 个结果' : '没有结果'; }, 400);
    }
    function setActive(i) {
      var prev = active >= 0 ? $('#hs-cmd-' + active, list) : null;
      if (prev) prev.setAttribute('aria-selected', 'false');
      active = i;
      var cur = i >= 0 ? $('#hs-cmd-' + i, list) : null;
      if (cur) {
        cur.setAttribute('aria-selected', 'true');
        input.setAttribute('aria-activedescendant', cur.id);
        var head = cur.previousElementSibling;   /* first option of a group: keep its header in view */
        if (head && head.classList.contains('hs-command__group')) head.scrollIntoView({ block: 'nearest' });
        cur.scrollIntoView({ block: 'nearest' });
      } else input.removeAttribute('aria-activedescendant');
    }
    function activate(i) {
      var it = results[i]; if (!it) return;
      dlg._hsReturn = null;
      dlg.close();
      if (it.run) { it.run(); return; }
      if (it.href && it.href.charAt(0) === '#') {
        var t = byId(it.href.slice(1));
        history.pushState(null, '', it.href);
        if (t) { openAncestors(t); jump(t, function () { scrollToEl(t); }); focusTarget(t); }
      } else if (it.href) { location.href = it.href; }
    }
    on(input, 'input', render);
    on(input, 'keydown', function (ev) {
      if (ev.isComposing || ev.keyCode === 229) return;
      if (ev.key === 'ArrowDown') { ev.preventDefault(); if (results.length) setActive((active + 1) % results.length); }
      else if (ev.key === 'ArrowUp') { ev.preventDefault(); if (results.length) setActive((active - 1 + results.length) % results.length); }
      else if (ev.key === 'Enter') { ev.preventDefault(); activate(active); }
      else if (ev.key === 'Escape') { if (input.value) { ev.preventDefault(); ev.stopPropagation(); input.value = ''; render(); } }
    });
    on(dlg, 'cancel', function (ev) { if (input.value) { ev.preventDefault(); input.value = ''; render(); } });
    HS.lightDismiss(dlg, outsideBox(dlg));
    var api = { open: function (from) { index = commandIndex(); input.value = ''; render(); dlg._hsReturn = from || doc.activeElement; dlg.showModal(); input.focus(); } };
    dlg._hsCommand = api;
    return api;
  }
  HS.register('command', function (dlg) { setupCommand(dlg); });
  function openCommand(from) {
    var dlg = $('dialog.hs-command') || buildCommandDialog();
    setupCommand(dlg).open(from);
  }
  HS.openCommand = openCommand;
  on(doc, 'click', function (ev) { var t = ev.target.closest && ev.target.closest('[data-hs-command-open]'); if (t) { ev.preventDefault(); openCommand(t); } });
  on(doc, 'keydown', function (ev) {
    if (ev.defaultPrevented || ev.isComposing) return;
    var k = (ev.key || '').toLowerCase();
    var anyOpen = $('dialog[open]');
    if ((ev.metaKey || ev.ctrlKey) && k === 'k') { ev.preventDefault(); if (!anyOpen) openCommand(doc.activeElement); return; }
    if (k === '/' && slashOn() && !editable(doc.activeElement) && !anyOpen && !ev.metaKey && !ev.ctrlKey && !ev.altKey && $('[data-hs-command-open]')) { ev.preventDefault(); openCommand(doc.activeElement); }
  });
})();
