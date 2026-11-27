/* html-style · motion module (after html-style.js).
   reveal (secondary content, once) · text reveal · SVG draw on view ·
   playback controller (play/pause/step/scrub/speed; never autoplays) ·
   HS.flip() · HS.transition() · HS.tween() · tilt (fine pointers only) */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) return;
  var $ = HS.$, $$ = HS.$$, on = HS.on, doc = document;

  doc.documentElement.classList.add('hs-motion-ready');

  /* Run fn once when `threshold` of el is inside the (optionally inset) viewport. An element too
     tall to ever reach that ratio fires as soon as it enters. */
  function onceVisible(el, fn, opts) {
    opts = opts || {};
    var t = opts.threshold != null ? opts.threshold : 0.12;
    if (!('IntersectionObserver' in window)) { fn(); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        var rootH = e.rootBounds ? e.rootBounds.height : window.innerHeight;
        if (e.intersectionRatio >= t || e.boundingClientRect.height * t >= rootH) { io.disconnect(); fn(); }
      });
    }, { rootMargin: opts.rootMargin || '0px', threshold: [0, t] });
    io.observe(el);
  }

  /* ---- Reveal: secondary content inside / on [data-hs~="reveal"] ----------------------
     motion.css hides .hs-reveal only under that hook and only after this file ran, so an
     unhooked .hs-reveal (or a failed script) never stays invisible. */
  HS.register('reveal', function (scope) {
    var els = scope.matches('.hs-reveal') ? [scope] : $$('.hs-reveal', scope);
    els.forEach(function (el) {
      if (el.parentElement && el.parentElement.classList.contains('hs-stagger')) el.style.setProperty('--i', Array.prototype.indexOf.call(el.parentElement.children, el));
      if (!HS.motion.allowed()) { el.setAttribute('data-revealed', ''); return; }
      onceVisible(el, function () { el.setAttribute('data-revealed', ''); }, { rootMargin: '0px 0px -12% 0px', threshold: 0.12 });
    });
  });
  HS.motion.onChange(function (state) { if (state === 'reduce') $$('.hs-reveal:not([data-revealed])').forEach(function (el) { el.setAttribute('data-revealed', ''); }); });

  /* ---- Text reveal: phrases are authored as spans; we index and trigger ------------
     The phrases stay real text in reading order (no aria-hidden, no aria-label copy), so the
     element reads the same in the accessibility tree whatever its tag. */
  HS.register('text-reveal', function (el) {
    $$(':scope > span', el).forEach(function (s, i) { s.style.setProperty('--i', i); });
    if (el.hasAttribute('data-hs-immediate')) el.setAttribute('data-play', '');
    else onceVisible(el, function () { el.setAttribute('data-play', ''); }, { threshold: 0.3 });
  });

  /* ---- SVG draw-on-view: [data-hs~="draw"] containing path.hs-draw ------------------- */
  HS.register('draw', function (el) {
    $$('.hs-draw', el).forEach(function (p) { if (!p.hasAttribute('pathLength')) p.setAttribute('pathLength', '1'); });
    onceVisible(el, function () { el.setAttribute('data-drawn', ''); }, { threshold: 0.35 });
  });

  /* ---- Tween numeric attributes (interruptible; reduce → instant) ------------------
     The curve comes from the motion tokens, the same ones CSS uses: ease 'in-out' (default) →
     --ease-in-out, 'out' → --ease-enter (decelerate), 'linear' → --ease-linear; a token name
     ('--ease-standard'), a CSS easing string or a function also work. The built-in cubic
     curves are the fallback when the token is missing or cannot be parsed. */
  var tweens = new WeakMap(), live = new Set();
  /* Switching to reduced motion ends every running tween at its target (a tween is not left
     to finish under the new setting); a running roll ends on its value. */
  HS.motion.onChange(function (state) {
    if (state !== 'reduce') return;
    live.forEach(function (fin) { fin(); });
    live.clear();
  });
  var easeFns = {
    'in-out': function (t) { return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; },
    'out': function (t) { return 1 - Math.pow(1 - t, 3); },
    'linear': function (t) { return t; }
  };
  var easeTokens = { 'in-out': '--ease-in-out', 'out': '--ease-enter', 'linear': '--ease-linear' };
  function easeOf(name) {
    name = name || 'in-out';
    if (typeof name === 'function') return name;
    var fallback = easeFns[name] || easeFns['in-out'];
    return HS.easing ? HS.easing(easeTokens[name] || name, fallback) : fallback;
  }
  var NUM = /-?[\d.]+(?:e-?\d+)?/g;
  function tween(el, attrs, opts) {
    opts = opts || {};
    var prev = tweens.get(el);
    if (prev) {
      cancelAnimationFrame(prev.raf);
      if (prev.finish) live.delete(prev.finish);
      /* attributes the new tween does not mention finish at their previous target */
      Object.keys(prev.to).forEach(function (k) { if (!(k in attrs)) el.setAttribute(k, prev.to[k]); });
    }
    var keys = Object.keys(attrs);
    var from = {}, to = {};
    keys.forEach(function (k) {
      to[k] = attrs[k];
      var cur = prev && prev.current && prev.current[k] != null ? prev.current[k] : el.getAttribute(k);
      from[k] = cur == null ? attrs[k] : cur;
      /* strings that cannot be interpolated number-by-number (different command count) switch now */
      if (typeof to[k] !== 'number' && !/^-?[\d.]+$/.test(String(to[k]))) {
        var na = String(from[k]).match(NUM), nb = String(to[k]).match(NUM);
        if (!na || !nb || na.length !== nb.length) from[k] = to[k];
      }
    });
    var dur = opts.duration != null ? opts.duration : HS.ms('--duration-narrative');
    if (!HS.motion.allowed() || dur <= 0) { keys.forEach(function (k) { el.setAttribute(k, to[k]); }); tweens.delete(el); if (opts.done) opts.done(); return; }
    var ease = easeOf(opts.ease), t0 = performance.now() + (opts.delay || 0);
    var state = { raf: 0, current: {}, to: to };
    var finish = function () {
      cancelAnimationFrame(state.raf);
      keys.forEach(function (k) { el.setAttribute(k, to[k]); });
      if (tweens.get(el) === state) tweens.delete(el);
      live.delete(finish);
      if (opts.done) opts.done();
    };
    state.finish = finish;
    function interp(a, b, t) {
      if (typeof b === 'number' || /^-?[\d.]+$/.test(String(b))) return (+a) + ((+b) - (+a)) * t;
      if (t >= 1 || a === b) return b;
      var na = String(a).match(NUM), i = 0;
      return String(b).replace(NUM, function (s) { var v = (+na[i]) + ((+s) - (+na[i])) * t; i++; return Math.round(v * 100) / 100; });
    }
    function frame(now) {
      var t = HS.clamp((now - t0) / dur, 0, 1), e = ease(t);
      keys.forEach(function (k) { var v = t < 1 ? interp(from[k], to[k], e) : to[k]; state.current[k] = v; el.setAttribute(k, v); });
      if (t < 1) state.raf = requestAnimationFrame(frame); else { tweens.delete(el); live.delete(finish); if (opts.done) opts.done(); }
    }
    state.raf = requestAnimationFrame(frame);
    tweens.set(el, state);
    live.add(finish);
  }
  HS.tween = tween;

  /* Roll a displayed number from its current value to a new one (never from zero).
     Curve: --ease-enter (decelerate, fallback cubic ease-out). It starts fast on purpose:
     every input event restarts the roll from the shown value, and a curve that starts at
     zero speed (in-out) would leave the number stalled while a slider is being dragged. */
  var rolls = new WeakMap();
  HS.roll = function (el, value, format) {
    format = format || function (v) { return String(v); };
    var prev = rolls.get(el), from = prev ? prev.value : parseFloat(el.getAttribute('data-value'));
    el.setAttribute('data-value', value);
    if (prev && prev.raf) cancelAnimationFrame(prev.raf);
    if (prev && prev.finish) live.delete(prev.finish);
    if (!HS.motion.allowed() || isNaN(from) || from === value) { el.textContent = format(value); rolls.set(el, { value: value }); return; }
    var t0 = performance.now(), dur = HS.ms('--duration-scene'), st = { value: from, raf: 0 }, ease = easeOf('out');
    var finish = function () { cancelAnimationFrame(st.raf); st.value = value; el.textContent = format(value); live.delete(finish); };
    st.finish = finish;
    rolls.set(el, st);
    live.add(finish);
    (function step(now) {
      var t = HS.clamp((now - t0) / dur, 0, 1), e = ease(t);
      st.value = from + (value - from) * e;
      el.textContent = format(t < 1 ? st.value : value);
      if (t < 1) st.raf = requestAnimationFrame(step); else { st.value = value; live.delete(finish); }
    })(t0);
  };

  /* ---- FLIP: animate layout changes of keyed children --------------------------------
     `first` is where each child is drawn now, including an unfinished FLIP. Those animations
     are then cancelled (nothing committed), so `last` is the pure layout box and the new
     animation starts exactly where the child was drawn: interruption is continuous and no
     inline translate is ever left behind. */
  HS.flip = function (container, mutate, keyAttr) {
    keyAttr = keyAttr || 'data-key';
    var kids = function () { return Array.prototype.slice.call(container.children); };
    var first = new Map();
    kids().forEach(function (k) { first.set(k.getAttribute(keyAttr) || k, k.getBoundingClientRect()); });
    if (HS.animate.cancel) kids().forEach(function (k) { HS.animate.cancel(k, 'flip'); });
    mutate();
    if (!HS.motion.allowed()) return;
    kids().forEach(function (k) {
      var f = first.get(k.getAttribute(keyAttr) || k); if (!f || k.hidden) return;
      var l = k.getBoundingClientRect(), dx = f.left - l.left, dy = f.top - l.top;
      if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) return;
      HS.animate(k, [{ translate: dx + 'px ' + dy + 'px' }, { translate: '0 0' }], { duration: '--duration-scene', easing: '--ease-in-out' }, 'flip');
    });
  };

  /* ---- View transition helper (one at a time; rapid input updates immediately) --------- */
  var running = null;
  HS.transition = function (update, opts) {
    if (!doc.startViewTransition || !HS.motion.allowed()) { update(); return Promise.resolve(); }
    if (running) {
      try { running.skipTransition(); } catch (e) {}
      running = null;
      update();
      return Promise.resolve();
    }
    var vt;
    if (opts && opts.types && opts.types.length) {
      try { vt = doc.startViewTransition({ update: update, types: opts.types }); }
      catch (e) { vt = doc.startViewTransition(update); }
    } else {
      vt = doc.startViewTransition(update);
    }
    running = vt;
    vt.finished.then(function () { if (running === vt) running = null; }, function () { if (running === vt) running = null; });
    return vt.updateCallbackDone;
  };

  /* ---- Playback controller ---------------------------------------------------------------
     <div data-hs="playback" data-frames="24" data-fps="4">
       <button data-hs-play>播放</button> <button data-hs-step="-1">上一步</button>
       <button data-hs-step="1">下一步</button> <button data-hs-reset>重置</button>
       <input type="range" data-hs-scrub> <select data-hs-speed>…</select> <span data-hs-frame-label></span>
     </div>
     Emits `hs:frame` {index, frames, playing} on the element. Never autoplays; pauses when
     offscreen or when the tab is hidden; every frame must also be reachable by step/scrub. */
  HS.register('playback', function (el) {
    var frames = parseInt(el.getAttribute('data-frames'), 10) || 2;
    var fps = parseFloat(el.getAttribute('data-fps')) || 2;
    var loop = el.hasAttribute('data-loop');
    var index = parseInt(el.getAttribute('data-start'), 10) || 0;
    var playBtn = $('[data-hs-play]', el), scrub = $('[data-hs-scrub]', el), speed = $('[data-hs-speed]', el), label = $('[data-hs-frame-label]', el);
    var playing = false, timer = 0, last = 0;
    var playText = playBtn ? (playBtn.getAttribute('data-label-play') || playBtn.textContent.trim() || '播放') : '';
    var pauseText = playBtn ? (playBtn.getAttribute('data-label-pause') || '暂停') : '';
    if (scrub) { scrub.min = 0; scrub.max = frames - 1; scrub.step = 1; }
    function emit() {
      if (scrub) { scrub.value = index; scrub.style.setProperty('--hs-fill', (frames > 1 ? index / (frames - 1) * 100 : 0) + '%'); scrub.setAttribute('aria-valuetext', '第 ' + (index + 1) + ' 步，共 ' + frames + ' 步'); }
      if (label) label.textContent = (index + 1) + ' / ' + frames;
      el.setAttribute('data-frame', index);
      el.dispatchEvent(new CustomEvent('hs:frame', { detail: { index: index, frames: frames, playing: playing } }));
    }
    function set(i) {
      if (loop) i = (i + frames) % frames; else i = HS.clamp(i, 0, frames - 1);
      if (i === index && arguments[1] !== 'force') return;
      index = i; emit();
    }
    function tick(now) {
      if (!playing) return;
      var rate = fps * (speed ? parseFloat(speed.value) || 1 : 1);
      if (now - last >= 1000 / rate) {
        last = now;
        if (!loop && index >= frames - 1) { pause(); return; }
        set(index + 1);
      }
      timer = requestAnimationFrame(tick);
    }
    function play() {
      if (playing) return;
      if (!loop && index >= frames - 1) set(0);
      playing = true; last = performance.now();
      if (playBtn) { playBtn.textContent = pauseText; playBtn.setAttribute('aria-label', pauseText); }
      el.setAttribute('data-playing', '');
      timer = requestAnimationFrame(tick);
      emit();
    }
    function pause() {
      if (!playing) return;
      playing = false; cancelAnimationFrame(timer);
      if (playBtn) { playBtn.textContent = playText; playBtn.setAttribute('aria-label', playText); }
      el.removeAttribute('data-playing');
      emit();
    }
    if (playBtn) on(playBtn, 'click', function () { playing ? pause() : play(); });
    $$('[data-hs-step]', el).forEach(function (b) { on(b, 'click', function () { pause(); set(index + parseInt(b.getAttribute('data-hs-step'), 10)); }); });
    $$('[data-hs-reset]', el).forEach(function (b) { on(b, 'click', function () { pause(); set(parseInt(el.getAttribute('data-start'), 10) || 0, 'force'); }); });
    if (scrub) on(scrub, 'input', function () { pause(); set(parseInt(scrub.value, 10)); });
    on(doc, 'visibilitychange', function () { if (doc.hidden) pause(); });
    if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { es.forEach(function (e) { if (!e.isIntersecting) pause(); }); }).observe(el);
    el._hsPlayback = { play: play, pause: pause, set: function (i) { pause(); set(i, 'force'); }, get index() { return index; }, frames: frames };
    emit();
  });

  /* ---- Tilt: restrained 3D response to a fine pointer --------------------------------------- */
  HS.register('tilt', function (el) {
    if (!window.matchMedia('(pointer: fine)').matches) return;
    var max = parseFloat(el.getAttribute('data-max')) || 6;
    on(el, 'pointermove', function (ev) {
      if (!HS.motion.allowed()) return;
      var r = el.getBoundingClientRect();
      var x = (ev.clientX - r.left) / r.width - 0.5, y = (ev.clientY - r.top) / r.height - 0.5;
      var mag = Math.hypot(x, y) * 2;
      el.style.setProperty('--hs-tilt-axis', (-y).toFixed(3) + ', ' + x.toFixed(3) + ', 0');
      el.style.setProperty('--hs-tilt', (HS.clamp(mag, 0, 1) * max).toFixed(2) + 'deg');
      el.setAttribute('data-tilting', '');
    });
    on(el, 'pointerleave', function () { el.removeAttribute('data-tilting'); el.style.removeProperty('--hs-tilt'); });
  });

  /* ---- Scrollytelling step activation ([data-hs~="scrolly"]) --------------------------- */
  HS.register('scrolly', function (el) {
    var steps = $$('.hs-scrolly__step, [data-hs-step-panel]', el);
    if (!steps.length) return;
    var active = -1;
    function activate(i) {
      if (i === active || i < 0 || i >= steps.length) return;
      active = i;
      steps.forEach(function (s, idx) {
        if (idx === i) s.setAttribute('data-active', ''); else s.removeAttribute('data-active');
      });
      el.dispatchEvent(new CustomEvent('hs:step', { detail: { index: i, step: steps[i], id: steps[i].id || null } }));
    }
    activate(0);
    if (!('IntersectionObserver' in window)) return;
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) activate(steps.indexOf(e.target));
      });
    }, { rootMargin: '-45% 0px -45% 0px' });
    steps.forEach(function (s) { io.observe(s); });
  });

  /* ---- CSS ambient loops stop painting work while offscreen ----------------------------------
     motion.css pauses (animation-play-state) any loop marked data-hs-offscreen. A MutationObserver
     registers loops inserted after load as well; global pause and reduced motion are in CSS. */
  if ('IntersectionObserver' in window) {
    var AMBIENT_SEL = '.hs-ambient, .hs-ambient--spin, .hs-ambient--pulse, .hs-live-dot, .dg-edge--flow';
    var ambientIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) e.target.removeAttribute('data-hs-offscreen'); else e.target.setAttribute('data-hs-offscreen', '');
      });
    });
    var watchAmbient = function (rootNode) {
      if (rootNode.nodeType !== 1) return;
      if (rootNode.matches && rootNode.matches(AMBIENT_SEL)) ambientIO.observe(rootNode);
      $$(AMBIENT_SEL, rootNode).forEach(function (el) { ambientIO.observe(el); });
    };
    $$(AMBIENT_SEL).forEach(function (el) { ambientIO.observe(el); });
    if (window.MutationObserver && doc.body) {
      new MutationObserver(function (recs) {
        recs.forEach(function (r) { Array.prototype.forEach.call(r.addedNodes, watchAmbient); });
      }).observe(doc.body, { childList: true, subtree: true });
    }
  }
})();
