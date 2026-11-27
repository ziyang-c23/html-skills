/* html-style · media module (after html-style.js).
   lightbox (gallery, keyboard, swipe, pinch/wheel zoom, pan, shared-element VT) ·
   carousel (scroll-snap + buttons + status) · compare (before/after) · hotspots ·
   media (poster + play link → native <video> with captions, on request) */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) return;
  var $ = HS.$, $$ = HS.$$, on = HS.on, doc = document;

  /* ---- Lightbox ----------------------------------------------------------------- */
  var lb, lbState = null;
  function icon(path) { return '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + path + '</svg>'; }
  function buildLightbox() {
    lb = doc.createElement('dialog');
    lb.className = 'hs-lightbox';
    lb.setAttribute('aria-label', '查看大图');
    lb.innerHTML =
      '<div class="hs-lightbox__bar"><span class="hs-lightbox__count" aria-live="polite"></span>' +
      '<button type="button" class="hs-icon-button" data-lb="zoom-out" aria-label="缩小">' + icon('<path d="M5 12h14"/>') + '</button>' +
      '<button type="button" class="hs-icon-button" data-lb="zoom-in" aria-label="放大">' + icon('<path d="M12 5v14M5 12h14"/>') + '</button>' +
      '<button type="button" class="hs-icon-button hs-lightbox__close" data-lb="close" aria-label="关闭（Esc）">' + icon('<path d="M6 6l12 12M18 6 6 18"/>') + '</button></div>' +
      '<div class="hs-lightbox__stage" data-hs-fit-scope data-hs-fit-min="0.1"></div>' +
      '<p class="hs-lightbox__caption"></p>' +
      '<button type="button" class="hs-icon-button hs-lightbox__prev" data-lb="prev" aria-label="上一张">' + icon('<path d="m15 6-6 6 6 6"/>') + '</button>' +
      '<button type="button" class="hs-icon-button hs-lightbox__next" data-lb="next" aria-label="下一张">' + icon('<path d="m9 6 6 6-6 6"/>') + '</button>';
    doc.body.appendChild(lb);
    var stage = $('.hs-lightbox__stage', lb);
    on(lb, 'click', function (ev) {
      var b = ev.target.closest('[data-lb]');
      if (b) {
        var k = b.getAttribute('data-lb');
        if (k === 'close') lb.close();
        else if (k === 'prev') show(lbState.index - 1);
        else if (k === 'next') show(lbState.index + 1);
        else if (k === 'zoom-in') zoomBy(1.5);
        else if (k === 'zoom-out') zoomBy(1 / 1.5);
        return;
      }
    });
    /* a click on the backdrop or the empty stage closes; a drag that ends there does not */
    HS.lightDismiss(lb, function (ev) {
      if (ev.target !== lb && ev.target !== stage) return false;
      var m = media(), r = m && m.getBoundingClientRect();
      return !r || ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom;
    });
    on(lb, 'keydown', function (ev) {
      if (ev.key === 'ArrowRight') { ev.preventDefault(); show(lbState.index + 1); }
      else if (ev.key === 'ArrowLeft') { ev.preventDefault(); show(lbState.index - 1); }
      else if (ev.key === '+' || ev.key === '=') { ev.preventDefault(); zoomBy(1.5); }
      else if (ev.key === '-') { ev.preventDefault(); zoomBy(1 / 1.5); }
      else if (ev.key === '0') { ev.preventDefault(); resetZoom(); }
    });
    on(lb, 'close', function () {
      // Focus returns to the thumbnail of the image the reader was looking at (the natural
      // place to continue); if it is off-screen, bring it into view instead of focusing blind.
      var t = lbState && lbState.items[lbState.index] && lbState.items[lbState.index].trigger;
      if (stage.firstElementChild && HS.fitText && HS.fitText.release) HS.fitText.release(stage.firstElementChild);
      stage.innerHTML = '';
      if (t && doc.contains(t)) {
        var r = t.getBoundingClientRect();
        var visible = r.bottom > 0 && r.top < (window.innerHeight || doc.documentElement.clientHeight);
        t.focus({ preventScroll: visible });
        if (!visible && t.scrollIntoView) t.scrollIntoView({ block: 'nearest' });
      }
      lbState = null;
    });
    /* Pointer: pinch zoom, pan when zoomed, swipe to navigate when not zoomed. */
    var pointers = new Map(), start = null;
    on(stage, 'pointerdown', function (ev) {
      if (!lbState) return;
      try { stage.setPointerCapture(ev.pointerId); } catch (e) { /* synthetic pointer */ }
      pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
      start = { x: ev.clientX, y: ev.clientY, tx: lbState.tx, ty: lbState.ty, z: lbState.z, d: dist() };
    });
    on(stage, 'pointermove', function (ev) {
      if (!lbState || !pointers.has(ev.pointerId)) return;
      pointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });
      if (pointers.size === 2 && start && start.d) { setZoom(start.z * dist() / start.d); return; }
      if (lbState.z > 1.01) { lbState.tx = start.tx + ev.clientX - start.x; lbState.ty = start.ty + ev.clientY - start.y; apply(); }
    });
    function end(ev) {
      if (!lbState || !pointers.has(ev.pointerId)) return;
      pointers.delete(ev.pointerId);
      if (pointers.size === 0 && start && lbState.z <= 1.01) {
        var dx = ev.clientX - start.x;
        if (Math.abs(dx) > 60 && Math.abs(ev.clientY - start.y) < 80) show(lbState.index + (dx < 0 ? 1 : -1));
      }
      if (pointers.size < 2) start = pointers.size ? Object.assign({}, start, { d: 0 }) : null;
    }
    on(stage, 'pointerup', end); on(stage, 'pointercancel', end);
    on(stage, 'wheel', function (ev) { if (!lbState) return; ev.preventDefault(); zoomBy(ev.deltaY < 0 ? 1.12 : 1 / 1.12); }, { passive: false });
    on(stage, 'dblclick', function () { if (lbState) { if (lbState.z > 1.01) resetZoom(); else setZoom(2); } });
    function dist() { var p = Array.from(pointers.values()); return p.length < 2 ? 0 : Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y); }
    return lb;
  }
  function media() { return lb && $('.hs-lightbox__stage > *', lb); }
  function apply() { var m = media(); if (m) m.style.transform = 'translate(' + lbState.tx + 'px,' + lbState.ty + 'px) scale(' + lbState.z + ')'; }
  function setZoom(z) {
    if (!lbState) return;
    lbState.z = HS.clamp(z, 1, 5);
    if (lbState.z <= 1.01) { lbState.tx = 0; lbState.ty = 0; }
    var m = media();
    if (m) m.style.transformOrigin = '50% 50%';
    apply();
  }
  function zoomBy(f) { if (lbState) setZoom(lbState.z * f); }
  function resetZoom() { if (lbState) { lbState.z = 1; lbState.tx = 0; lbState.ty = 0; apply(); } }
  function show(i) {
    if (!lbState) return;
    var n = lbState.items.length;
    i = (i + n) % n;
    lbState.index = i; lbState.z = 1; lbState.tx = 0; lbState.ty = 0;
    var it = lbState.items[i], stage = $('.hs-lightbox__stage', lb);
    var node;
    if (it.src) { node = doc.createElement('img'); node.src = it.src; node.alt = it.alt || ''; }
    else {
      node = it.source.cloneNode(true);
      node.removeAttribute('id');
      if (node.tagName.toLowerCase() === 'svg') {
        /* The copy must be fitted at its own (large) size: drop the thumbnail's text scale and
           fit marker, and the inner ids that would duplicate the original's (references such as
           aria-labelledby or url(#…) then resolve to the original, which stays in the page). */
        node.style.removeProperty('--hs-k');
        node.removeAttribute('data-hs-fit');
        $$('[id]', node).forEach(function (n) { n.removeAttribute('id'); });
      }
    }
    node.setAttribute('draggable', 'false');
    if (stage.firstElementChild && HS.fitText && HS.fitText.release) HS.fitText.release(stage.firstElementChild);
    stage.innerHTML = '';
    stage.appendChild(node);
    if (node.tagName.toLowerCase() === 'svg' && HS.fitText) HS.fitText(stage);
    $('.hs-lightbox__caption', lb).textContent = it.caption || '';
    $('.hs-lightbox__count', lb).textContent = n > 1 ? (i + 1) + ' / ' + n : '';
    $$('[data-lb="prev"], [data-lb="next"]', lb).forEach(function (b) { b.hidden = n < 2; });
  }
  function collect(scope) {
    return $$('[data-hs-lightbox], .hs-thumb', scope).map(function (t) {
      var img = $('img', t), svg = $('svg', t), fig = t.closest('figure');
      var cap = fig && $('figcaption', fig);
      return {
        trigger: t,
        src: t.getAttribute('data-full') || (img && (img.currentSrc || img.src)) || null,
        source: img || svg || t,
        alt: img ? img.alt : (svg && svg.getAttribute('aria-label')) || '',
        caption: t.getAttribute('data-caption') || (cap ? cap.textContent.trim().replace(/\s+/g, ' ') : '')
      };
    });
  }
  function openLightbox(scope, trigger) {
    buildLightboxOnce();
    var items = collect(scope);
    var index = Math.max(0, items.map(function (x) { return x.trigger; }).indexOf(trigger));
    var go = function () { lbState = { items: items, index: index, z: 1, tx: 0, ty: 0 }; show(index); lb.showModal(); $('[data-lb="close"]', lb).focus(); };
    var thumbMedia = $('img, svg', trigger);
    if (doc.startViewTransition && HS.motion.allowed() && thumbMedia) {
      thumbMedia.style.viewTransitionName = 'hs-lightbox-media';
      var vt = doc.startViewTransition(function () {
        thumbMedia.style.viewTransitionName = '';
        go();
        var m = media(); if (m) m.style.viewTransitionName = 'hs-lightbox-media';
      });
      vt.finished.then(function () { var m = media(); if (m) m.style.viewTransitionName = ''; }, function () {});
    } else go();
  }
  function buildLightboxOnce() { if (!lb) buildLightbox(); }
  HS.register('lightbox', function (scope) {
    $$('[data-hs-lightbox], .hs-thumb', scope).forEach(function (t) {
      if (t.tagName !== 'BUTTON' && t.tagName !== 'A') { t.setAttribute('role', 'button'); t.tabIndex = 0; }
      if (!t.hasAttribute('aria-label') && !t.textContent.trim()) {
        var img = $('img', t), svg = $('svg', t), title = svg && $('title', svg);
        var label = (img && img.alt) || (svg && svg.getAttribute('aria-label')) || (title && title.textContent.trim()) || t.getAttribute('data-caption') || '图片';
        t.setAttribute('aria-label', '放大查看：' + label);
      }
      t.setAttribute('aria-haspopup', 'dialog');
      on(t, 'click', function (ev) { ev.preventDefault(); openLightbox(scope, t); });
      on(t, 'keydown', function (ev) { if ((ev.key === 'Enter' || ev.key === ' ') && t.tagName !== 'BUTTON') { ev.preventDefault(); openLightbox(scope, t); } });
    });
  });

  /* ---- Carousel ------------------------------------------------------------------ */
  HS.register('carousel', function (el) {
    var track = $('.hs-carousel__track', el);
    if (!track) return;
    var slides = Array.prototype.slice.call(track.children);
    if (!slides.length) return;
    var prev = $('[data-hs-prev]', el), next = $('[data-hs-next]', el), status = $('.hs-carousel__status', el);
    var current = 0;
    track.setAttribute('tabindex', '0');
    /* a labelled, focusable scroller needs a role for its name to count (aria-label on a plain div is prohibited) */
    if (!track.hasAttribute('role')) track.setAttribute('role', 'group');
    if (!track.hasAttribute('aria-label') && !track.hasAttribute('aria-labelledby')) track.setAttribute('aria-label', el.getAttribute('aria-label') || '轮播内容，可用方向键滚动');
    /* Slides (APG carousel): role group only where it replaces no native role (div, span,
       section); a figure, article or li keeps its own. Every slide gets the roledescription and,
       unless it already has a name (author label, figure caption), its position as name. */
    slides.forEach(function (s, i) {
      if (/^(DIV|SPAN|SECTION)$/.test(s.tagName) && !s.hasAttribute('role')) s.setAttribute('role', 'group');
      s.setAttribute('aria-roledescription', '幻灯片');
      var named = s.hasAttribute('aria-label') || s.hasAttribute('aria-labelledby') || (s.tagName === 'FIGURE' && $(':scope > figcaption', s));
      if (!named || s.hasAttribute('data-hs-slide-label')) { s.setAttribute('aria-label', (i + 1) + ' / ' + slides.length); s.setAttribute('data-hs-slide-label', ''); }
    });
    function sync() {
      var tr = track.getBoundingClientRect(), rtl = getComputedStyle(track).direction === 'rtl', best = 0, bestD = Infinity;
      slides.forEach(function (s, i) {
        var sr = s.getBoundingClientRect();
        var d = Math.abs(rtl ? (sr.right - tr.right) : (sr.left - tr.left));
        if (d < bestD) { bestD = d; best = i; }
      });
      current = best;
      if (status) status.textContent = (current + 1) + ' / ' + slides.length;
      var pos = Math.abs(track.scrollLeft);
      var atStart = pos <= 2, atEnd = pos + track.clientWidth >= track.scrollWidth - 2;
      if (prev) prev.setAttribute('aria-disabled', atStart ? 'true' : 'false');
      if (next) next.setAttribute('aria-disabled', atEnd ? 'true' : 'false');
    }
    function go(i) {
      i = HS.clamp(i, 0, slides.length - 1);
      var tr = track.getBoundingClientRect(), sr = slides[i].getBoundingClientRect(), rtl = getComputedStyle(track).direction === 'rtl';
      var delta = rtl ? (sr.right - tr.right) : (sr.left - tr.left);
      track.scrollTo({ left: track.scrollLeft + delta, behavior: HS.motion.allowed() ? 'smooth' : 'auto' });
    }
    if (prev) on(prev, 'click', function () { if (prev.getAttribute('aria-disabled') !== 'true') go(current - 1); });
    if (next) on(next, 'click', function () { if (next.getAttribute('aria-disabled') !== 'true') go(current + 1); });
    var t; on(track, 'scroll', function () { clearTimeout(t); t = setTimeout(sync, 60); }, { passive: true });
    on(window, 'resize', sync);
    sync();
  });

  /* ---- Before / after comparison ------------------------------------------------------ */
  HS.register('compare', function (el) {
    var range = $('input[type="range"]', el);
    if (!range) return;
    var a = el.getAttribute('data-label-a') || '前', b = el.getAttribute('data-label-b') || '后';
    function update() {
      el.style.setProperty('--hs-split', range.value + '%');
      range.setAttribute('aria-valuetext', a + ' ' + range.value + '%，' + b + ' ' + (100 - range.value) + '%');
    }
    on(range, 'input', update);
    update();
  });

  /* ---- Hotspots: buttons on the image ↔ the same notes as a list ----------------------- */
  HS.register('hotspots', function (el) {
    var spots = $$('.hs-hotspot', el), items = $$('.hs-hotspot-list > li', el.closest('figure') || el);
    var pinned = -1; /* the spot the reader clicked; hovering the list previews others, leaving restores it */
    function activate(i, announceIt) {
      spots.forEach(function (s, k) { s.setAttribute('aria-expanded', k === i ? 'true' : 'false'); if (k === i) s.setAttribute('data-active', ''); else s.removeAttribute('data-active'); });
      items.forEach(function (li, k) { if (k === i) li.setAttribute('data-active', ''); else li.removeAttribute('data-active'); });
      if (announceIt && items[i]) HS.announce((i + 1) + '：' + items[i].textContent.trim());
    }
    spots.forEach(function (s, i) {
      if (items[i] && !items[i].id) items[i].id = (el.id || 'hs-hot') + '-note-' + (i + 1);
      if (items[i]) s.setAttribute('aria-controls', items[i].id);
      s.setAttribute('aria-expanded', 'false');
      on(s, 'click', function () { pinned = pinned === i ? -1 : i; activate(pinned, true); });
    });
    items.forEach(function (li, i) {
      on(li, 'pointerenter', function () { activate(i, false); });
      on(li, 'pointerleave', function () { activate(pinned, false); });
    });
  });

  /* ---- Media: a poster that becomes a native video when the reader asks -----------------
     .hs-media[data-hs="media"] holds a poster <img> and a .hs-media__play control. In the markup
     the control is a link to the video file, so without JS the browser opens and plays the file
     itself. The script makes it a button (an <a> gets role="button" and answers Space as well as
     Enter) that swaps poster and control for <video controls playsinline>: the same file, the
     poster image as the video's poster, a default captions <track>. It starts playing at once:
     the reader asked for it, so play() is allowed, and reduced motion changes nothing. Focus moves
     to the video (its native controls take the keyboard) and the start is announced; Esc does
     nothing special. Control attributes: data-src (else the href), data-type, data-captions
     (WebVTT path, used over http(s)), data-captions-inline (id of a <script type="text/vtt">
     holding the same captions, used everywhere, also from file://), data-captions-lang
     (default zh-Hans), data-captions-label (default 中文字幕),
     data-label (the video's name; else the poster's alt). The box gets data-state="video", or
     data-state="error" plus a note with a link to the file when the browser cannot play it. */
  HS.register('media', function (box) {
    var play = $('.hs-media__play', box);
    var src = play && (play.getAttribute('data-src') || play.getAttribute('href'));
    if (!src) return;
    var poster = $(':scope > img', box) || $('img', box);
    var name = play.getAttribute('data-label') || (poster && poster.alt) || '视频';
    if (play.tagName === 'A') {
      play.setAttribute('role', 'button');
      on(play, 'keydown', function (ev) { if (ev.key === ' ') { ev.preventDefault(); start(); } });
    }
    if (!play.hasAttribute('aria-label') && !play.textContent.trim()) play.setAttribute('aria-label', '播放：' + name);
    on(play, 'click', function (ev) { ev.preventDefault(); start(); });
    function start() {
      if (box.hasAttribute('data-state')) return;
      var v = doc.createElement('video'), s = doc.createElement('source'), cap = play.getAttribute('data-captions');
      v.controls = true; v.playsInline = true; v.preload = 'auto';
      if (poster) v.poster = poster.currentSrc || poster.src;
      v.setAttribute('aria-label', name);
      s.src = src;
      if (play.getAttribute('data-type')) s.type = play.getAttribute('data-type');
      v.appendChild(s);
      /* Captions. A <track src> cannot load from file:// in Chromium (every file is its own
         origin), so an offline page carries the WebVTT text in a
         <script type="text/vtt" id="…"> block named by data-captions-inline; it becomes a blob:
         URL, which the same-origin rule allows. data-captions (a .vtt path) is used as given
         only over http(s), and is the fallback when no inline block is given. */
      var inlineCap = play.getAttribute('data-captions-inline'), capBlock = inlineCap && doc.getElementById(inlineCap);
      var capSrc = null;
      if (capBlock && window.Blob && window.URL && URL.createObjectURL) capSrc = URL.createObjectURL(new Blob([capBlock.textContent.replace(/^\s+/, '')], { type: 'text/vtt' }));
      else if (cap && location.protocol !== 'file:') capSrc = cap;
      if (capSrc) {
        var t = doc.createElement('track');
        t.kind = 'captions'; t.src = capSrc; t.default = true;
        t.srclang = play.getAttribute('data-captions-lang') || 'zh-Hans';
        t.label = play.getAttribute('data-captions-label') || '中文字幕';
        v.appendChild(t);
      }
      var failed = false;
      var fail = function () {
        if (failed) return;
        failed = true;
        box.setAttribute('data-state', 'error');
        var note = doc.createElement('p'), a = doc.createElement('a');
        note.className = 'hs-media__fallback';
        note.textContent = '这段视频无法在这里播放。';
        a.href = src; a.textContent = '打开视频文件';
        note.appendChild(a); box.appendChild(note);
        if (doc.activeElement === v) a.focus();
        HS.announce('视频无法播放：' + name, 'assertive');
      };
      on(s, 'error', fail); /* a <source> that cannot be fetched or decoded reports on itself */
      on(v, 'error', fail);
      var ref = poster && poster.parentNode === box ? poster : play.parentNode === box ? play : box.firstChild;
      box.insertBefore(v, ref);
      if (poster) { var pic = poster.closest('picture'); (pic && box.contains(pic) ? pic : poster).remove(); }
      play.remove();
      box.setAttribute('data-state', 'video');
      if (v.tabIndex < 0) v.tabIndex = 0;
      v.focus({ preventScroll: true });
      var p = v.play();
      if (p && p.catch) p.catch(function () { /* refused or not playable: the native controls and fail() take over */ });
      HS.announce('开始播放：' + name);
    }
  });
})();
