/* html-style · feedback module (after html-style.js).
   HS.toast() · HS.undoable() · tooltips ([data-hs-tooltip]) ·
   form validation (form[data-hs~="validate"]) · filter chips ([data-hs~="filter"]) ·
   number stepper ([data-hs~="stepper"]) */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) return;
  var $ = HS.$, $$ = HS.$$, on = HS.on, doc = document;

  /* Run fn after the current frame has been rendered, so what fn changes is a change to something
     already in the page (and in the accessibility tree), not part of an insertion. Hidden tabs get
     no frames: a timer takes over. Runs once. */
  function afterFrame(fn) {
    var done = false;
    var run = function () { if (!done) { done = true; fn(); } };
    if (window.requestAnimationFrame) requestAnimationFrame(function () { setTimeout(run, 0); });
    setTimeout(run, 150);
  }
  /* Focus the first candidate that can take focus; returns it (or null). */
  function refocus(list) {
    for (var i = 0; i < list.length; i++) {
      var el = list[i];
      if (!el || !el.isConnected || el.disabled || typeof el.focus !== 'function') continue;
      try { el.focus({ preventScroll: true }); } catch (e) { continue; }
      if (doc.activeElement === el) return el;
    }
    return null;
  }

  /* ---- Toasts: polite, never steal focus, actions never auto-dismiss -----------
     One live region for every toast: section.hs-toaster[role="status"] (polite, aria-atomic false)
     is created with this module, before any message. A toast element is added to it first and its
     text is written one frame later, so the text arrives as a change to a region that already
     exists and is announced once; toasts have no live region of their own. Buttons sit in
     aria-live="off" wrappers: their names are not part of the announcement.
     Tones info / success / warning / danger: an icon of its own shape on the tone's surface, and a
     visually hidden word before the message (提示 / 成功 / 注意 / 错误, or opts.toneLabel), so the
     tone never rests on colour alone.
     At most toast.limit (3) toasts are visible: a new one first dismisses the oldest visible toast
     that has no action. Toasts with an action are never removed by the limit (nor by a timer), so
     a stack of them can exceed it; the reader closes them. From two visible toasts on, "全部关闭"
     at the top of the stack closes them all.
     One countdown per toast. Every countdown stops while the pointer is over the stack, focus is
     inside it or the window is in the background; it resumes with the time that was left (never
     less than MIN_RESUME, so a toast does not vanish the instant the pointer leaves). */
  var MIN_RESUME = 1000;
  var TONES = { info: '提示：', success: '成功：', warning: '注意：', danger: '错误：' };
  var toaster = null, clearBar = null, clearAll = null, stack = [], hover = false, away = false, lastOutside = null;
  function held() { return hover || away || (!!toaster && toaster.contains(doc.activeElement)); }
  function visible() { return stack.filter(function (x) { return !x.leaving; }); }
  function each(what) { stack.slice().forEach(function (x) { x[what](); }); }
  function region() {
    if (toaster && toaster.isConnected) return toaster;
    stack = [];   /* a toaster removed by the page took its toasts with it */
    toaster = doc.createElement('section');
    toaster.className = 'hs-toaster';
    toaster.setAttribute('role', 'status');
    toaster.setAttribute('aria-live', 'polite');
    toaster.setAttribute('aria-atomic', 'false');
    toaster.setAttribute('aria-label', '通知');
    clearBar = doc.createElement('div');
    clearBar.className = 'hs-toaster__bar';
    clearBar.setAttribute('aria-live', 'off');
    clearBar.hidden = true;
    clearAll = doc.createElement('button');
    clearAll.type = 'button';
    clearAll.className = 'hs-button hs-button--quiet hs-button--small hs-toaster__clear';
    clearAll.textContent = '全部关闭';
    on(clearAll, 'click', function () { dismissAll(); });
    clearBar.appendChild(clearAll);
    toaster.appendChild(clearBar);
    on(toaster, 'pointerenter', function () { hover = true; each('pause'); });
    on(toaster, 'pointerleave', function () { hover = false; each('arm'); });
    on(toaster, 'focusin', function (ev) {
      var from = ev.relatedTarget;
      if (from && from.nodeType === 1 && !toaster.contains(from)) lastOutside = from;
      each('pause');
    });
    on(toaster, 'focusout', function () { setTimeout(function () { each('arm'); }, 0); });
    doc.body.appendChild(toaster);
    return toaster;
  }
  on(window, 'blur', function () { away = true; each('pause'); });
  on(window, 'focus', function () { away = false; each('arm'); });
  /* "全部关闭" is shown from two visible toasts on; if it had focus when it goes, focus moves to the
     remaining toast (or back to where it was before the stack). */
  function syncClear() {
    if (!clearAll) return;
    var many = visible().length >= 2;
    if (!many && doc.activeElement === clearAll) {
      var rest = visible()[0];
      refocus([rest && $('.hs-toast__actions button:last-child', rest.el), lastOutside]);
    }
    clearAll.hidden = !many;
    clearBar.hidden = !many;
  }
  function dismissAll() {
    var had = !!toaster && toaster.contains(doc.activeElement), newest = visible().pop();
    stack.slice().forEach(function (x) { x.dismiss(true); });
    if (had) refocus([newest && newest.returnFocus, lastOutside]);
  }
  function toast(opts) {
    if (typeof opts === 'string') opts = { message: opts };
    opts = opts || {};
    var host = region();
    var tone = Object.prototype.hasOwnProperty.call(TONES, opts.tone) ? opts.tone : null;
    var t = doc.createElement('div');
    t.className = 'hs-toast';
    if (opts.tone) t.setAttribute('data-tone', opts.tone);
    if (tone) {
      var icon = doc.createElement('span');
      icon.className = 'hs-toast__icon';
      icon.setAttribute('aria-hidden', 'true');
      t.appendChild(icon);
    }
    var msg = doc.createElement('p');
    msg.className = 'hs-toast__message';
    t.appendChild(msg);
    var actions = doc.createElement('div');
    actions.className = 'hs-toast__actions';
    actions.setAttribute('aria-live', 'off');
    if (opts.action) {
      var b = doc.createElement('button');
      b.type = 'button'; b.className = 'hs-button hs-button--ghost hs-button--small';
      b.textContent = opts.action.label;
      on(b, 'click', function () { dismiss(); try { opts.action.run(); } catch (e) { HS.report(e, 'toast action'); } });
      actions.appendChild(b);
    }
    var x = doc.createElement('button');
    x.type = 'button'; x.className = 'hs-button hs-button--ghost hs-button--small';
    x.setAttribute('aria-label', '关闭通知'); x.textContent = '✕';
    on(x, 'click', dismiss);
    actions.appendChild(x);
    t.appendChild(actions);

    var remaining = opts.action ? 0 : (opts.timeout == null ? 5000 : opts.timeout);
    var timer = null, started = 0;
    var entry = { el: t, actionable: !!opts.action, returnFocus: opts.returnFocus, leaving: false };
    entry.arm = function () {
      if (timer || remaining <= 0 || entry.leaving || !t.isConnected || held()) return;
      started = Date.now();
      timer = setTimeout(dismiss, remaining);
    };
    entry.pause = function () {
      if (!timer) return;
      clearTimeout(timer); timer = null;
      remaining = Math.max(MIN_RESUME, remaining - (Date.now() - started));
    };
    entry.dismiss = dismiss;
    /* Make room: the oldest visible toasts without an action leave first (never the one the
       reader is in: focus would be lost with it). */
    var limit = toast.limit >= 1 ? Math.floor(toast.limit) : 3, over = visible().length - (limit - 1);
    visible().forEach(function (o) { if (over > 0 && !o.actionable && !o.el.contains(doc.activeElement)) { o.dismiss(true); over--; } });
    host.appendChild(t);
    stack.push(entry);
    syncClear();
    var label = opts.toneLabel != null ? String(opts.toneLabel) : tone ? TONES[tone] : '';
    afterFrame(function () {
      if (entry.leaving) return;
      if (label) { var s = doc.createElement('span'); s.className = 'hs-visually-hidden'; s.textContent = label; msg.appendChild(s); }
      msg.appendChild(doc.createTextNode(opts.message == null ? '' : String(opts.message)));
    });
    entry.arm();
    /* quiet === true: closed together with others (全部关闭, the limit); focus is handled there. */
    function dismiss(quiet) {
      if (entry.leaving || !t.isConnected) return;
      entry.leaving = true;
      clearTimeout(timer); timer = null; remaining = 0;
      var hadFocus = t.contains(doc.activeElement);
      t.setAttribute('data-state', 'leaving');
      syncClear();
      var remove = function () {
        if (t.isConnected) t.remove();
        var k = stack.indexOf(entry);
        if (k >= 0) stack.splice(k, 1);
        syncClear();
        if (hadFocus && quiet !== true) refocus([opts.returnFocus, lastOutside]);
        each('arm');
      };
      if (HS.motion.allowed() && t.getAnimations && t.getAnimations().length) Promise.all(t.getAnimations().map(function (a) { return a.finished; })).then(remove, remove);
      else remove();
    }
    return { element: t, dismiss: function () { dismiss(); } };
  }
  toast.limit = 3;
  toast.dismissAll = dismissAll;
  /* Undo instead of confirm: apply now, offer one-click revert. */
  function undoable(opts) {
    opts.apply();
    return toast({
      message: opts.message,
      action: { label: opts.undoLabel || '撤销', run: function () { opts.revert(); HS.announce(opts.revertedMessage || '已撤销'); } },
      returnFocus: opts.returnFocus
    });
  }
  HS.toast = toast;
  HS.undoable = undoable;
  if (doc.body) region(); else on(doc, 'DOMContentLoaded', region);
  on(doc, 'click', function (ev) {
    var b = ev.target.closest && ev.target.closest('[data-hs-toast]');
    if (b) toast({ message: b.getAttribute('data-hs-toast'), tone: b.getAttribute('data-tone') || undefined, returnFocus: b });
  });

  /* ---- Tooltips: supplementary text only; shown on hover (delay) and focus -------
     Delegated: every [data-hs-tooltip] inside an element with data-hs="tooltips" (or carrying it
     itself) works, including triggers inserted after load. A registered scope names its triggers
     at once and is watched (MutationObserver), so a trigger added later — or a changed
     data-hs-tooltip — gets its name / description before anyone reaches it; a trigger outside a
     watched scope is named on its first hover or focus.
     WCAG 1.4.13: hoverable — leaving the trigger starts a --duration-fast hide delay, and the
     tooltip stays while the pointer is on the trigger or on the tooltip itself; persistent —
     a keyboard-focused trigger keeps it; dismissible — Esc hides it (and only it: the Esc does
     not also close a dialog or popover underneath). */
  var tip, tipFor = null, showTimer, hideTimer, overTrigger = null, overTip = false, tipSeq = 0, tipBound = new WeakMap();
  function tipOpen() { return !!tip && tip.matches(':popover-open'); }
  function ensureTip() {
    if (tip) return tip;
    tip = doc.createElement('div');
    tip.className = 'hs-tooltip';
    tip.id = 'hs-tooltip';
    tip.setAttribute('role', 'tooltip');
    tip.setAttribute('popover', 'manual');
    doc.body.appendChild(tip);
    on(tip, 'pointerenter', function () { overTip = true; clearTimeout(hideTimer); });
    on(tip, 'pointerleave', function () { overTip = false; scheduleHide(); });
    return tip;
  }
  function showTip(el) {
    var t = ensureTip();
    clearTimeout(hideTimer);
    tipFor = el;
    t.textContent = el.getAttribute('data-hs-tooltip');
    if (!t.matches(':popover-open')) t.showPopover();
    var r = el.getBoundingClientRect(), w = t.offsetWidth, h = t.offsetHeight;
    var left = HS.clamp(r.left + r.width / 2 - w / 2, 8, window.innerWidth - w - 8);
    var top = r.top - h - 8;
    if (top < 8) top = r.bottom + 8;
    t.style.left = left + 'px'; t.style.top = top + 'px';
  }
  function hideTip() {
    clearTimeout(showTimer); clearTimeout(hideTimer);
    if (tipOpen()) tip.hidePopover();
    tipFor = null; overTip = false;
  }
  function keyboardHeld() { var a = doc.activeElement; return !!tipFor && !!a && tipFor.contains(a) && a.matches(':focus-visible'); }
  function scheduleHide() {
    clearTimeout(hideTimer);
    hideTimer = setTimeout(function () { if (!overTip && !overTrigger && !keyboardHeld()) hideTip(); }, HS.ms('--duration-fast') || 160);
  }
  function tipTrigger(node) {
    var el = node && node.nodeType === 1 && node.closest ? node.closest('[data-hs-tooltip]') : null;
    return el && el.closest('[data-hs~="tooltips"]') ? el : null;
  }
  var tipDescs = null;
  function ensureTipDescs() {
    if (tipDescs && tipDescs.isConnected) return tipDescs;
    tipDescs = doc.createElement('div');
    tipDescs.id = 'hs-tip-descs';
    tipDescs.className = 'hs-visually-hidden';
    doc.body.appendChild(tipDescs);
    return tipDescs;
  }
  /* Name or describe the trigger once; later calls keep it in step with data-hs-tooltip. */
  function bindTip(el) {
    var text = el.getAttribute('data-hs-tooltip') || '', b = tipBound.get(el);
    if (b) {
      if (b.text === text) return;
      if (b.label && el.getAttribute('aria-label') === b.text) el.setAttribute('aria-label', text);
      if (b.desc) b.desc.textContent = text;
      b.text = text;
      if (tipFor === el && tipOpen()) tip.textContent = text;
      return;
    }
    b = { text: text, label: false, desc: null };
    if (!el.getAttribute('aria-label') && !el.textContent.trim()) { el.setAttribute('aria-label', text); b.label = true; }
    else if (!el.hasAttribute('aria-describedby')) {
      var d = doc.createElement('span'); d.id = 'hs-tip-desc-' + (++tipSeq) + '-' + Math.random().toString(36).slice(2, 6); d.textContent = text;
      ensureTipDescs().appendChild(d); el.setAttribute('aria-describedby', d.id);
      b.desc = d;
    }
    tipBound.set(el, b);
  }
  var tipWatch = window.MutationObserver ? new MutationObserver(function (records) {
    records.forEach(function (r) {
      if (r.type === 'attributes') { if (tipTrigger(r.target) === r.target) bindTip(r.target); return; }
      Array.prototype.forEach.call(r.addedNodes, function (n) {
        if (n.nodeType !== 1) return;
        if (tipTrigger(n) === n) bindTip(n);
        $$('[data-hs-tooltip]', n).forEach(function (el) { if (tipTrigger(el) === el) bindTip(el); });
      });
    });
    if (tipFor && !tipFor.isConnected) { overTrigger = null; hideTip(); }
  }) : null;
  HS.register('tooltips', function (scope) {
    var els = $$('[data-hs-tooltip]', scope);
    if (scope.hasAttribute('data-hs-tooltip')) els.unshift(scope);
    els.forEach(bindTip);
    if (tipWatch) tipWatch.observe(scope, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-hs-tooltip'] });
  });
  on(doc, 'pointerover', function (ev) {
    if (ev.pointerType === 'touch') return;
    var el = tipTrigger(ev.target);
    if (!el || el === overTrigger) return;
    bindTip(el);
    overTrigger = el;
    clearTimeout(hideTimer);
    if (tipFor === el && tipOpen()) return;
    clearTimeout(showTimer);
    showTimer = setTimeout(function () { if (overTrigger === el) showTip(el); }, tipFor ? 120 : 500);
  });
  on(doc, 'pointerout', function (ev) {
    var el = tipTrigger(ev.target);
    if (!el || (ev.relatedTarget && el.contains(ev.relatedTarget))) return;
    if (overTrigger === el) overTrigger = null;
    clearTimeout(showTimer);
    if (tipFor === el) scheduleHide();
  });
  on(doc, 'focusin', function (ev) {
    var el = tipTrigger(ev.target);
    if (!el) return;
    bindTip(el);
    if (ev.target.matches(':focus-visible')) showTip(el);
  });
  on(doc, 'focusout', function (ev) {
    var el = tipTrigger(ev.target);
    if (el && tipFor === el && !(ev.relatedTarget && el.contains(ev.relatedTarget))) scheduleHide();
  });
  on(doc, 'keydown', function (ev) {
    if (ev.key !== 'Escape' || !tipOpen()) return;
    hideTip();
    ev.preventDefault(); /* the first Esc only dismisses the tooltip */
    ev.stopPropagation();
  }, true);
  on(window, 'scroll', function () { if (tipOpen()) hideTip(); }, { passive: true });

  /* ---- Form validation: native constraints, accessible errors, summary on submit ---
     Listeners sit on the form (focusout and input bubble), so a field added after load is checked
     on blur and while it is being corrected exactly like the first ones. */
  function messageFor(input) {
    var v = input.validity;
    if (v.valueMissing) return input.getAttribute('data-error-required') || '请填写此项。';
    if (v.typeMismatch) return input.getAttribute('data-error-type') || '格式不正确，请检查。';
    if (v.patternMismatch) return input.getAttribute('data-error-pattern') || '格式不符合要求。';
    if (v.tooShort) return '至少需要 ' + input.minLength + ' 个字符（当前 ' + input.value.length + '）。';
    if (v.rangeUnderflow) return '不能小于 ' + input.min + '。';
    if (v.rangeOverflow) return '不能大于 ' + input.max + '。';
    if (v.stepMismatch) return '请输入步长为 ' + (input.step || '1') + ' 的数值。';
    return input.validationMessage;
  }
  function errorOf(input) {
    var field = input.closest('.hs-field');
    return field && $('.hs-field__error', field);
  }
  function check(input) {
    var err = errorOf(input);
    if (err && !err.id) err.id = (input.id || input.name || 'f') + '-error';
    var ok = input.checkValidity();
    if (ok) {
      input.removeAttribute('aria-invalid');
      if (err) err.textContent = '';
    } else {
      input.setAttribute('aria-invalid', 'true');
      if (err) {
        err.textContent = messageFor(input);
        var ids = (input.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
        if (ids.indexOf(err.id) < 0) { ids.push(err.id); input.setAttribute('aria-describedby', ids.join(' ')); }
      }
    }
    return ok;
  }
  function filled(input) { return input.type === 'checkbox' || input.type === 'radio' ? input.checked : input.value !== ''; }
  function liveRegion(el) {
    return /^(status|alert|log)$/.test(el.getAttribute('role') || '') || /^(polite|assertive)$/.test(el.getAttribute('aria-live') || '');
  }
  /* Show the success region as the one announcement of a successful submit. A live region shown
     with its text already inside is not reliably announced, so its content is put back one frame
     after the region appears (the toaster's order); [data-hs-reveal] keeps it transparent for that
     frame. A region that is not live is announced with HS.announce instead. */
  function reveal(el) {
    if (!liveRegion(el)) { el.hidden = false; HS.announce(el.textContent.replace(/\s+/g, ' ').trim()); return; }
    if (!el._hsHeld) {
      el._hsHeld = Array.prototype.slice.call(el.childNodes);
      el._hsHeld.forEach(function (n) { el.removeChild(n); });
    }
    el.setAttribute('data-hs-reveal', '');
    el.hidden = false;
    afterFrame(function () {
      var kids = el._hsHeld;
      el._hsHeld = null;
      if (kids) kids.forEach(function (n) { el.appendChild(n); });
      el.removeAttribute('data-hs-reveal');
    });
  }
  HS.register('validate', function (form) {
    form.setAttribute('novalidate', '');
    var summary = $('.hs-form-summary', form);
    if (summary && !summary.hasAttribute('tabindex')) summary.tabIndex = -1;
    var pending = null;
    var inputs = function () { return $$('input, select, textarea', form).filter(function (i) { return i.willValidate; }); };
    var successEl = function () { return $('.hs-form-success', form); };
    function fieldOf(el) { return el && el.nodeType === 1 && el.matches('input, select, textarea') && el.willValidate && form.contains(el) ? el : null; }
    function ownButton(el) { return !!el && el.form === form && (el.type === 'submit' || el.type === 'reset'); }
    on(form, 'focusout', function (ev) {
      var i = fieldOf(ev.target);
      /* Moving to this form's submit / reset button: submit re-checks every field and reset clears
         them, and an error inserted now would shift that button under the pointer mid-click. */
      if (!i || ownButton(ev.relatedTarget)) return;
      if (filled(i) || i.hasAttribute('data-touched')) { i.setAttribute('data-touched', ''); check(i); }
    });
    on(form, 'input', function (ev) { var i = fieldOf(ev.target); if (i && i.getAttribute('aria-invalid') === 'true') check(i); });
    function fillSummary(bad) {
      summary.textContent = '';
      var title = doc.createElement('p');
      title.className = 'hs-alert__title';
      title.textContent = '有 ' + bad.length + ' 项需要修改';
      var ul = doc.createElement('ul');
      bad.forEach(function (i) {
        var label = i.labels && i.labels[0];
        var li = doc.createElement('li'), a = doc.createElement('a');
        if (i.id) { a.href = '#' + i.id; }
        else { a.href = '#'; on(a, 'click', function (ev) { ev.preventDefault(); i.focus(); }); }
        a.textContent = (label ? label.textContent.trim() : i.name) + '：' + messageFor(i);
        li.appendChild(a); ul.appendChild(li);
      });
      summary.appendChild(title); summary.appendChild(ul);
    }
    /* The status text that holds focus while the submit button is disabled:
       an author element [data-hs-form-status], or one created next to the button. */
    function statusFor(btn) {
      var el = $('[data-hs-form-status]', form);
      if (!el) {
        el = doc.createElement('span');
        el.className = 'hs-form-status';
        el.setAttribute('data-hs-form-status', '');
        el.hidden = true;
        if (btn && btn.parentElement && btn.parentElement !== form) btn.parentElement.appendChild(el);
        else if (btn) btn.insertAdjacentElement('afterend', el);
        else form.appendChild(el);
      }
      if (!el.hasAttribute('tabindex')) el.tabIndex = -1;
      if (!el.hasAttribute('role')) el.setAttribute('role', 'status');
      var text = el.textContent, hidden = el.hidden;
      return { el: el, busy: el.getAttribute('data-busy-text') || '正在提交……', restore: function () { el.textContent = text; el.hidden = hidden; } };
    }
    /* One announcement per successful submit: the form's .hs-form-success when it has one,
       otherwise a success toast. */
    function finish(succeeded) {
      var p = pending;
      if (!p) return;
      pending = null;
      clearTimeout(p.timer);
      if (p.btn) { p.btn.removeAttribute('aria-busy'); p.btn.disabled = false; }
      if (p.btn && doc.activeElement === p.st.el) p.btn.focus({ preventScroll: true });
      p.st.restore();
      if (succeeded) {
        var ok = successEl();
        if (ok) reveal(ok);
        else toast({ message: form.getAttribute('data-hs-demo') || '已提交', tone: 'success' });
      }
    }
    on(form, 'submit', function (ev) {
      var bad = inputs().filter(function (i) { i.setAttribute('data-touched', ''); return !check(i); });
      var ok = successEl();
      if (bad.length) {
        ev.preventDefault();
        if (ok) ok.hidden = true;      /* an earlier success no longer describes the form */
        if (summary) { fillSummary(bad); summary.hidden = false; summary.focus(); }
        else bad[0].focus();
        return;
      }
      if (summary) { summary.hidden = true; summary.textContent = ''; }
      if (form.hasAttribute('data-hs-demo')) {
        ev.preventDefault();
        if (pending) return;
        if (ok) ok.hidden = true;
        var btn = ev.submitter || $('button[type="submit"], input[type="submit"], button:not([type])', form);
        var st = statusFor(btn);
        st.el.textContent = st.busy;
        st.el.hidden = false;
        /* Move focus before disabling: a disabled button drops focus to <body>. */
        if (btn && doc.activeElement === btn) st.el.focus({ preventScroll: true });
        if (btn) { btn.setAttribute('aria-busy', 'true'); btn.disabled = true; }
        pending = { btn: btn, st: st, timer: setTimeout(function () { finish(true); }, 900) };
      }
    });
    on(form, 'reset', function () {
      finish(false);
      inputs().forEach(function (i) {
        i.removeAttribute('aria-invalid'); i.removeAttribute('data-touched');
        var err = errorOf(i); if (err) err.textContent = '';
      });
      if (summary) { summary.hidden = true; summary.textContent = ''; }
      var ok = successEl(); if (ok) ok.hidden = true;
    });
  });

  /* ---- Filter chips: OR within a group, AND across multiple groups on the same target -----
     Items (direct children of the target with data-tags) and chips are read on every run. A
     MutationObserver on the target re-runs when items are added, removed or re-tagged (new items
     are filtered at once), and one on the box picks up chips added later; clicks are delegated.
     When several [data-hs="filter"] groups share one data-target, their conditions intersect
     (AND across groups, OR within each group) and each chip's [data-hs-filter-count] reflects
     the items matching the other active groups plus that chip's tag. */
  HS.register('filter', function (box) {
    var target = $(box.getAttribute('data-target'));
    if (!target) return;
    var emptySel = box.getAttribute('data-empty');
    var empty = emptySel ? ($(emptySel, target.parentElement || doc) || $(emptySel)) : $('.hs-filter-empty', target.parentElement || doc);
    var groups = target._hsFilterGroups || (target._hsFilterGroups = []);
    function chipsOf(el) { return $$('[data-filter]', el); }
    function chips() { return chipsOf(box); }
    function activeOf(el) {
      return chipsOf(el).filter(function (c) { return c.getAttribute('aria-pressed') === 'true'; }).map(function (c) { return c.getAttribute('data-filter'); });
    }
    function setText(el, s) { if (el && el.textContent !== s) el.textContent = s; }
    function chipCount(c) {
      var el = $('[data-hs-filter-count]', c);
      if (el || !c.hasAttribute('data-hs-filter-count')) return el;
      el = $('.hs-chip__count', c);
      if (!el) { el = doc.createElement('span'); el.className = 'hs-chip__count'; c.appendChild(el); }
      return el;
    }
    var entry = { box: box, empty: empty };
    groups.push(entry);
    /* announceIt: only reader actions are announced (and transitioned), never the initial state
       or a change made by a script. */
    function run(announceIt) {
      var items = Array.prototype.filter.call(target.children, function (n) { return n.hasAttribute('data-tags'); });
      var tags = items.map(function (it) { return it.getAttribute('data-tags').split(/\s+/); });
      var activeList = groups.map(function (g) {
        chipsOf(g.box).forEach(function (c) { if (!c.hasAttribute('aria-pressed')) c.setAttribute('aria-pressed', 'false'); });
        return activeOf(g.box);
      });
      var shown = 0;
      var update = function () {
        shown = 0;
        items.forEach(function (it, k) {
          var ok = activeList.every(function (act) {
            return !act.length || act.some(function (a) { return tags[k].indexOf(a) >= 0; });
          });
          if (it.hidden !== !ok) it.hidden = !ok;
          if (ok) shown++;
        });
        groups.forEach(function (g, gi) {
          var cs = chipsOf(g.box);
          var count = $$('[data-hs-filter-count]', g.box).filter(function (el) { return !el.closest('[data-filter]'); })[0];
          var clear = $('[data-hs-filter-clear]', g.box);
          setText(count, shown + ' / ' + items.length);
          cs.forEach(function (c) {
            var tag = c.getAttribute('data-filter');
            var n = tags.filter(function (t) {
              if (t.indexOf(tag) < 0) return false;
              return activeList.every(function (act, oi) {
                return oi === gi || !act.length || act.some(function (a) { return t.indexOf(a) >= 0; });
              });
            }).length;
            setText(chipCount(c), String(n));
          });
          if (g.empty) g.empty.hidden = shown !== 0;
          if (clear) clear.hidden = !activeList[gi].length;
        });
      };
      var speak = function () { HS.announce(shown + ' 项符合筛选'); };
      if (!announceIt) { update(); return; }
      if (HS.transition) Promise.resolve(HS.transition(update)).then(speak, speak);
      else { update(); speak(); }
    }
    on(box, 'click', function (ev) {
      var c = ev.target.closest && ev.target.closest('[data-filter], [data-hs-filter-clear]');
      if (!c || !box.contains(c)) return;
      if (c.hasAttribute('data-filter')) { c.setAttribute('aria-pressed', c.getAttribute('aria-pressed') === 'true' ? 'false' : 'true'); run(true); return; }
      chips().forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
      run(true);
      (chips()[0] || box).focus();
    });
    if (window.MutationObserver) {
      /* run() writes only text that changed and only the hidden attribute of items, so the
         observers do not feed themselves. */
      var again = function () { run(false); };
      new MutationObserver(again).observe(target, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-tags'] });
      new MutationObserver(again).observe(box, { childList: true, subtree: true, attributes: true, attributeFilter: ['data-filter', 'data-hs-filter-count'] });
    }
    run(false);
  });

  /* ---- Number stepper: − / + around input[type=number] ([data-hs~="stepper"]) -------
     The script adds the two buttons; without it the native number input (its own arrows, ↑ / ↓)
     is the control. The buttons call stepDown() / stepUp(), so min, max and step work exactly as
     when typing, then dispatch input and change like an edit by the reader. Each button is
     disabled at its end of the range (and both while the input is disabled or read-only); focus
     never stays on a button that becomes disabled. The new value is announced (HS.announce) unless
     focus is in the input, where the screen reader reads the value itself. The buttons are out of
     the Tab order — the input already takes ↑ / ↓ — and a press does not move focus. */
  var STEP_PATH = { down: 'M5 12h14', up: 'M12 5v14M5 12h14' };
  function nameOf(input) {
    var t = (input.labels && input.labels[0] && input.labels[0].textContent) || input.getAttribute('aria-label') || '';
    if (!t && input.hasAttribute('aria-labelledby')) {
      t = input.getAttribute('aria-labelledby').split(/\s+/).map(function (id) { var n = doc.getElementById(id); return n ? n.textContent : ''; }).join(' ');
    }
    return t.replace(/\s+/g, ' ').trim();
  }
  HS.register('stepper', function (box) {
    var input = $('input[type="number"]', box);
    if (!input) return;
    var name = nameOf(input);
    function num(v) { var x = parseFloat(v); return isNaN(x) ? null : x; }
    function button(dir) {
      var b = doc.createElement('button');
      b.type = 'button';
      b.className = 'hs-stepper__button';
      b.tabIndex = -1;
      b.setAttribute('data-step', dir);
      b.setAttribute('aria-label', (dir === 'up' ? '增加' : '减少') + (name ? '：' + name : ''));
      if (input.id) b.setAttribute('aria-controls', input.id);
      b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" aria-hidden="true"><path d="' + STEP_PATH[dir] + '"/></svg>';
      on(b, 'mousedown', function (ev) { ev.preventDefault(); });   /* keep focus where it is */
      on(b, 'click', function () { step(dir); });
      return b;
    }
    var down = button('down'), up = button('up');
    input.insertAdjacentElement('beforebegin', down);
    input.insertAdjacentElement('afterend', up);
    function setDisabled(b, off) {
      if (b.disabled === off) return;
      if (off && doc.activeElement === b) refocus([input]);
      b.disabled = off;
    }
    function sync() {
      var v = num(input.value), lo = num(input.min), hi = num(input.max), off = input.disabled || input.readOnly;
      setDisabled(down, off || (v !== null && lo !== null && v <= lo));
      setDisabled(up, off || (v !== null && hi !== null && v >= hi));
    }
    function step(dir) {
      if (input.disabled || input.readOnly) return;
      var before = input.value;
      try { if (dir === 'up') input.stepUp(); else input.stepDown(); }
      catch (e) {   /* step="any": one unit, kept within min / max */
        var v = (num(input.value) || 0) + (dir === 'up' ? 1 : -1), lo = num(input.min), hi = num(input.max);
        if (lo !== null) v = Math.max(lo, v);
        if (hi !== null) v = Math.min(hi, v);
        input.value = v;
      }
      sync();
      if (input.value === before) return;
      input.dispatchEvent(new Event('input', { bubbles: true }));
      input.dispatchEvent(new Event('change', { bubbles: true }));
      if (doc.activeElement !== input) {
        var now = num(input.value), edge = now === null ? '' : now === num(input.min) ? '（最小值）' : now === num(input.max) ? '（最大值）' : '';
        HS.announce(input.value + (input.getAttribute('data-unit') || '') + edge);
      }
    }
    on(input, 'input', sync);
    on(input, 'change', sync);
    on(box, 'focusin', sync);
    on(box, 'pointerenter', sync);
    if (input.form) on(input.form, 'reset', function () { setTimeout(sync, 0); });
    if (window.MutationObserver) new MutationObserver(sync).observe(input, { attributes: true, attributeFilter: ['min', 'max', 'step', 'value', 'disabled', 'readonly'] });
    sync();
  });
})();
