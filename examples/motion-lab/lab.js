/* html-style · examples/motion-lab/lab.js
   Page script for the Motion Lab (classic script, `defer`, after html-style.js and its modules).

   Browser  Wires every bench. Durations, easings, distances and stagger values are read live
            from CSS with HtmlStyle.token(); this file never hard-codes a motion value.
   Build    node examples/motion-lab/build.mjs (evaluates this file's pure builders in Node)
            Regenerates the static fallbacks in index.html (everything between <!--@gen:NAME-->
            markers, every [data-token] value and the playback frame count) from
            skills/html-style/assets/css/tokens.css, so the page without JavaScript shows the same
            curves and numbers. `--check` only reports whether index.html is up to date. */
(function () {
  'use strict';

  /* ======================================================================================
     1. Pure helpers (browser + node)
     ====================================================================================== */
  var EASINGS = ['--ease-standard', '--ease-enter', '--ease-exit', '--ease-in-out', '--ease-linear', '--ease-spring', '--ease-spring-expressive'];
  /* Usage notes paraphrased from docs/research/motion-research.md (repository) §5.2 */
  var EASE_USE = {
    '--ease-standard': ['起止都在屏内的界面变化；可逆的 transition', ''],
    '--ease-enter': ['进入视图：浮层、对话框、通知、次要内容揭示', '退出'],
    '--ease-exit': ['永久离开：关闭、删除', '暂时离开、随后会回来的元素'],
    '--ease-in-out': ['需要被追踪的对象与数据标记；View Transition 的 group', ''],
    '--ease-linear': ['滚动时间线、进度、环境循环', '有起止的界面位移'],
    '--ease-spring': ['读者触发的空间变化：开关拇指、抽屉、浮层定位', '透明度与颜色'],
    '--ease-spring-expressive': ['场景级空间强调：共享元素落位', '透明度、颜色、反复交互']
  };
  /* Roles paraphrased from docs/research/motion-research.md (repository) §5.1 */
  var LADDER = [
    ['--duration-feedback', 'L1：按压、复制成功、勾选'],
    ['--duration-fast', 'L1 悬停；L2 的退出'],
    ['--duration-state', 'L2：展开、标签、浮层与通知进入'],
    ['--duration-scene', 'L3：View Transition、大图、重排'],
    ['--duration-narrative', 'L4：数据转场或叙事中的一段'],
    ['--duration-story', 'L4：一次不间断序列的上限']
  ];
  var SPRINGS = [
    ['--duration-spring-fast', 'ζ 0.9、k 1400：开关、小浮层'],
    ['--duration-spring', 'ζ 0.9、k 700：抽屉、落位'],
    ['--duration-spring-expressive', 'ζ 0.8、k 380：场景级强调'],
    ['--duration-spring-slow', 'ζ 0.9、k 300：大面板']
  ];
  /* Not rungs of the ladder: pointer-follow smoothing and loop periods (tokens.css comments,
     references/motion.md §4). */
  var LOOPS = [
    ['--duration-follow', 'L0：指针跟随的平滑，用于倾斜卡片'],
    ['--duration-spin', '忙碌指示转一圈：功能性提示，不算环境动效'],
    ['--duration-shimmer', '骨架屏扫光一次，内容加载期间循环'],
    ['--duration-loop', 'L5 小循环的最短周期：实时圆点、流动连线'],
    ['--duration-ambient', 'L5 默认周期：漂移与明暗']
  ];
  var STROBES = [
    ['--ease-enter', '进入'],
    ['--ease-exit', '退出'],
    ['--ease-spring-expressive', '回弹']
  ];
  var SORT_INPUT = [6, 2, 7, 4, 1, 8, 3, 5];          /* 示例输入 */
  var STAGGER_N = 30;

  function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }
  function r2(v) { return Math.round(v * 100) / 100; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function msOf(v) { v = String(v || '').trim(); if (!v) return 0; return /ms$/.test(v) ? parseFloat(v) : /s$/.test(v) ? parseFloat(v) * 1000 : parseFloat(v) || 0; }
  function pct(x, d) { return (x * 100).toFixed(d == null ? 0 : d).replace(/\.0+$/, '') + '%'; }

  /* Easing parser for the CSS values the tokens use: keywords, cubic-bezier(), linear(). */
  function cubic(x1, y1, x2, y2) {
    function bx(t) { var u = 1 - t; return 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t; }
    function by(t) { var u = 1 - t; return 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t; }
    return function (x) {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      var lo = 0, hi = 1;
      for (var i = 0; i < 50; i++) { var mid = (lo + hi) / 2; if (bx(mid) < x) lo = mid; else hi = mid; }
      return by((lo + hi) / 2);
    };
  }
  /* CSS Easing 2 linear(): optional input percentages, two-percentage stops, fix-ups. */
  function parseLinearStops(body) {
    var pts = [];
    body.split(',').forEach(function (entry) {
      var parts = entry.trim().split(/\s+/).filter(Boolean);
      if (!parts.length) return;
      var y = parseFloat(parts[0]);
      var xs = parts.slice(1).map(function (p) { return parseFloat(p) / 100; });
      if (!xs.length) pts.push({ y: y, x: null });
      else xs.forEach(function (x) { pts.push({ y: y, x: x }); });
    });
    if (pts.length < 2 || pts.some(function (p) { return !isFinite(p.y); })) return null;
    if (pts[0].x == null) pts[0].x = 0;
    if (pts[pts.length - 1].x == null) pts[pts.length - 1].x = 1;
    var max = -Infinity;
    pts.forEach(function (p) { if (p.x != null) { if (p.x < max) p.x = max; max = p.x; } });
    for (var i = 1; i < pts.length; i++) {
      if (pts[i].x != null) continue;
      var j = i; while (pts[j].x == null) j++;
      var a = pts[i - 1].x, b = pts[j].x, n = j - i + 1;
      for (var k = i; k < j; k++) pts[k].x = a + (b - a) * (k - i + 1) / n;
      i = j;
    }
    return pts.map(function (p) { return [p.x, p.y]; });
  }
  function piecewise(stops) {
    return function (x) {
      if (x <= stops[0][0]) return stops[0][1];
      for (var i = 1; i < stops.length; i++) {
        if (x <= stops[i][0]) {
          var a = stops[i - 1], b = stops[i];
          return b[0] === a[0] ? b[1] : a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]);
        }
      }
      return stops[stops.length - 1][1];
    };
  }
  var KEYWORDS = { ease: [0.25, 0.1, 0.25, 1], 'ease-in': [0.42, 0, 1, 1], 'ease-out': [0, 0, 0.58, 1], 'ease-in-out': [0.42, 0, 0.58, 1] };
  function parseEasing(raw) {
    var s = String(raw || '').trim(), m;
    if (s === 'linear') return { kind: 'linear', fn: function (x) { return clamp(x, 0, 1); }, stops: [[0, 0], [1, 1]] };
    if (KEYWORDS[s]) { var k = KEYWORDS[s]; return { kind: 'cubic', params: k, fn: cubic(k[0], k[1], k[2], k[3]) }; }
    m = s.match(/^cubic-bezier\(([^)]*)\)$/);
    if (m) {
      var p = m[1].split(',').map(parseFloat);
      if (p.length === 4 && p.every(isFinite)) return { kind: 'cubic', params: p, fn: cubic(p[0], p[1], p[2], p[3]) };
    }
    m = s.match(/^linear\((.*)\)$/);
    if (m) { var st = parseLinearStops(m[1]); if (st) return { kind: 'linear()', stops: st, fn: piecewise(st) }; }
    return null;
  }
  /* 90%-progress time and peak, sampled at 1/4000 of the duration. */
  function metrics(e) {
    var n = 4000, t90 = null, peak = -Infinity, peakAt = 0;
    for (var i = 0; i <= n; i++) {
      var x = i / n, y = e.fn(x);
      if (t90 == null && y >= 0.9) t90 = x;
      if (y > peak + 1e-9) { peak = y; peakAt = x; }
    }
    return { t90: t90, peak: peak, peakAt: peakAt };
  }
  /* Short display form of a token value (long linear() lists keep first, second and last stop). */
  function shortToken(v) {
    v = String(v || '').trim().replace(/\s+/g, ' ');
    var m = v.match(/^linear\((.*)\)$/);
    if (m) {
      var parts = m[1].split(',').map(function (p) { return p.trim(); });
      if (parts.length > 4) return 'linear(' + parts[0] + ', ' + parts[1] + ', …, ' + parts[parts.length - 1] + ')';
    }
    return v;
  }
  /* Text shown for a [data-token] element; data-token-as="s" prints a duration in seconds,
     data-token-div="n" divides a duration first (e.g. the pulse runs at ambient / 3). */
  function tokenText(v, as, div) {
    var d = parseFloat(div) || 1;
    if (as === 's') return String(Math.round(msOf(v) / d) / 1000) + 's';
    if (d !== 1) return Math.round(msOf(v) / d) + 'ms';
    return shortToken(v);
  }

  /* ---- Markup builders (used live and by the node generator) ------------------------- */
  function curvePlot(e, name) {
    var W = 200, H = 150, L = 10, R = 194, T = 10, B = 140, YMAX = 1.1;
    function X(x) { return r2(L + x * (R - L)); }
    function Y(y) { return r2(B - y / YMAX * (B - T)); }
    var pts = [];
    for (var i = 0; i <= 200; i++) pts.push([i / 200, e.fn(i / 200)]);
    if (e.stops) e.stops.forEach(function (s) { pts.push([s[0], s[1]]); });
    pts.sort(function (a, b) { return a[0] - b[0]; });
    var d = pts.map(function (p, i) { return (i ? 'L' : 'M') + X(p[0]) + ' ' + Y(p[1]); }).join('');
    var m = metrics(e), s = '';
    s += '<line class="lab-curve__grid" x1="' + L + '" y1="' + Y(1) + '" x2="' + R + '" y2="' + Y(1) + '"/>';
    s += '<line class="lab-curve__ref" x1="' + X(0) + '" y1="' + Y(0) + '" x2="' + X(1) + '" y2="' + Y(1) + '"/>';
    s += '<path class="lab-curve__axis" d="M' + L + ' ' + T + 'V' + B + 'H' + R + '"/>';
    if (m.t90 != null) s += '<path class="lab-curve__mark" d="M' + L + ' ' + Y(0.9) + 'H' + X(m.t90) + 'V' + B + '"/><circle class="lab-curve__dot" cx="' + X(m.t90) + '" cy="' + Y(0.9) + '" r="3"/>';
    s += '<path class="lab-curve__line" d="' + d + '"/>';
    if (m.peak > 1.0005) s += '<circle class="lab-curve__peak" cx="' + X(m.peakAt) + '" cy="' + Y(m.peak) + '" r="3.5"/>';
    var label = '缓动曲线 ' + name + '：横轴是时间，纵轴是进度' + (m.t90 != null ? '；在 ' + pct(m.t90, 1) + ' 的时长处达到 90% 进度' : '') + (m.peak > 1.0005 ? '；最高到 ' + m.peak.toFixed(3) : '') + '。';
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(label) + '">' + s + '</svg>';
  }
  function curveMetrics(e) {
    var m = metrics(e);
    var out = '90% 进度在 <b>' + (m.t90 == null ? '—' : pct(m.t90, 1)) + '</b> 时长处';
    out += m.peak > 1.0005 ? '；峰值 <b>' + m.peak.toFixed(3) + '</b>，出现在 ' + pct(m.peakAt, 1) + ' 处' : '；不越界';
    return out;
  }
  function atlasHTML(tok) {
    return EASINGS.map(function (name) {
      var v = tok(name), e = parseEasing(v), use = EASE_USE[name];
      return '<figure class="lab-curve" data-lab-curve="' + name + '">\n' +
        '  <div class="lab-curve__plot">' + curvePlot(e, name) + '</div>\n' +
        '  <figcaption><code>' + name + '</code><span class="lab-curve__value" data-token="' + name + '">' + esc(shortToken(v)) + '</span>' +
        '<span class="lab-curve__metrics">' + curveMetrics(e) + '</span>' +
        '<span class="lab-curve__use">用于' + use[0] + (use[1] ? '；不用于' + use[1] : '') + '。</span></figcaption>\n' +
        '</figure>';
    }).join('\n');
  }
  function ladderRung(name, role, v, prev, max) {
    var ratio = prev ? '×' + (v / prev).toFixed(2) : '';
    var bar = max ? '<span class="lab-rung__track" aria-hidden="true"><span class="lab-rung__bar" style="--hs-lab-v: ' + r2(v / max) + '"></span></span>' : '';
    return '<li class="lab-rung" data-key="' + name + '"><code class="lab-rung__name">' + name + '</code>' + bar +
      '<span class="lab-rung__value" data-token="' + name + '">' + v + 'ms</span>' +
      '<span class="lab-rung__ratio">' + ratio + '</span>' +
      '<span class="lab-rung__role">' + role + '</span></li>';
  }
  function ladderHTML(tok) {
    var max = msOf(tok('--duration-story')) || 1000, prev = 0, main = '', spr = '', loops = '';
    LADDER.forEach(function (r) { var v = msOf(tok(r[0])); main += ladderRung(r[0], r[1], v, prev, max) + '\n'; prev = v; });
    SPRINGS.forEach(function (r) { spr += ladderRung(r[0], r[1], msOf(tok(r[0])), 0, max) + '\n'; });
    LOOPS.forEach(function (r) { loops += ladderRung(r[0], r[1], msOf(tok(r[0])), 0, 0) + '\n'; });
    return '<div class="lab-ladder-group">\n<p class="lab-ladder__group" id="ladder-main">单次过渡<small>约 1.6 倍一档</small></p>\n' +
      '<ol class="lab-ladder lab-ladder--main" aria-labelledby="ladder-main">\n' + main + '</ol>\n</div>\n' +
      '<div class="lab-ladder-side">\n<div class="lab-ladder-group">\n<p class="lab-ladder__group" id="ladder-spring">spring 时长<small>静止时刻，与两条 spring 曲线配对</small></p>\n' +
      '<ol class="lab-ladder lab-ladder--spring" aria-labelledby="ladder-spring">\n' + spr + '</ol>\n</div>\n' +
      '<div class="lab-ladder-group">\n<p class="lab-ladder__group" id="ladder-loops">跟随与循环<small>不在阶梯上，不画条</small></p>\n' +
      '<ol class="lab-ladder lab-ladder--loops" aria-labelledby="ladder-loops">\n' + loops + '</ol>\n</div>\n</div>';
  }
  function raceHTML(tok) {
    return EASINGS.map(function (name) {
      var e = parseEasing(tok(name));
      var ghosts = [0.25, 0.5, 0.75].map(function (t) {
        return '<span class="lab-lane__ghost" data-t="' + t + '" style="--hs-lab-p: ' + e.fn(t).toFixed(4) + '"></span>';
      }).join('');
      return '<div class="lab-lane" data-ease="' + name + '" style="--hs-lab-ease: var(' + name + ')">' +
        '<code class="lab-lane__name">' + name.replace('--ease-', '') + '</code>' +
        '<div class="lab-lane__track">' + ghosts + '<span class="lab-lane__dot"></span></div>' +
        '<span class="lab-lane__rev" data-lab-rev></span></div>';
    }).join('\n');
  }
  function strobeSVG(e, name, word) {
    var W = 640, H = 172, x0 = 40, x1 = 590, s = '';
    var rows = [{ y: 62, fn: e.fn, cls: 'ch-dot ch-s1', label: name }, { y: 132, fn: function (x) { return x; }, cls: 'ch-dot ch-context', label: 'linear（参照）' }];
    rows.forEach(function (r) {
      s += '<text class="ch-tick" x="' + x0 + '" y="' + (r.y - 22) + '">' + esc(r.label) + '</text>';
      s += '<line class="lab-strobe__track" x1="' + x0 + '" y1="' + r.y + '" x2="' + x1 + '" y2="' + r.y + '"/>';
      for (var i = 0; i <= 12; i++) s += '<circle class="' + r.cls + '" cx="' + r2(x0 + r.fn(i / 12) * (x1 - x0)) + '" cy="' + r.y + '" r="6"/>';
    });
    s += '<line class="ch-rule" x1="' + x1 + '" y1="26" x2="' + x1 + '" y2="' + (H - 18) + '"/>';
    s += '<text class="ch-tick" x="' + x1 + '" y="' + (H - 4) + '" text-anchor="middle">终点</text>';
    s += '<text class="ch-tick" x="' + x0 + '" y="' + (H - 4) + '" text-anchor="middle">起点</text>';
    var label = word + '曲线 ' + name + ' 的频闪图：13 个点是等时间间隔的位置，下面一行是匀速参照。';
    return '<svg class="lab-strobe" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(label) + '">' + s + '</svg>';
  }
  function strobesHTML(tok) {
    var caps = {
      '--ease-enter': '进入（--ease-enter）：前几帧就跨过大半段距离，之后一路减速，最后几帧几乎贴在一起。',
      '--ease-exit': '退出（--ease-exit）：起步很慢，越走越快，离开时没有减速。',
      '--ease-spring-expressive': '回弹（--ease-spring-expressive）：最后几个点略微越过终点线，再退回，越界幅度只有 1.5%。'
    };
    return STROBES.map(function (r) {
      return '<figure class="lab-strobe-fig">\n  <button class="hs-thumb lab-thumb" type="button">' + strobeSVG(parseEasing(tok(r[0])), r[0], r[1]) + '</button>\n  <figcaption>' + caps[r[0]] + '</figcaption>\n</figure>';
    }).join('\n');
  }
  function bubbleFrames(input) {
    var a = input.slice(), n = a.length, frames = [], comps = 0, swaps = 0, sortedFrom = n, pass = 0;
    frames.push({ arr: a.slice(), i: -1, pair: null, swapped: false, sortedFrom: n, comps: 0, swaps: 0, pass: 0, kind: 'start' });
    for (pass = 1; pass < n; pass++) {
      var any = false, last = n - 1 - pass;
      for (var j = 0; j <= last; j++) {
        comps++;
        var pair = [a[j], a[j + 1]], sw = a[j] > a[j + 1];
        if (sw) { a[j] = pair[1]; a[j + 1] = pair[0]; swaps++; any = true; }
        if (j === last) sortedFrom = last + 1;
        frames.push({ arr: a.slice(), i: j, pair: pair, swapped: sw, sortedFrom: sortedFrom, comps: comps, swaps: swaps, pass: pass, kind: 'compare' });
      }
      if (!any) break;
    }
    frames.push({ arr: a.slice(), i: -1, pair: null, swapped: false, sortedFrom: 0, comps: comps, swaps: swaps, pass: Math.min(pass, n - 1), kind: 'done' });
    return frames;
  }
  function frameText(f, total, index) {
    var head = '第 ' + (index + 1) + ' 帧，共 ' + total + ' 帧。';
    if (f.kind === 'start') return head + '初始顺序 ' + f.arr.join(' ') + '。';
    if (f.kind === 'done') return head + '完成：' + f.arr.join(' ') + '。共比较 ' + f.comps + ' 次，交换 ' + f.swaps + ' 次。';
    return head + '第 ' + f.pass + ' 趟：比较 ' + f.pair[0] + ' 与 ' + f.pair[1] + '，' + (f.swapped ? f.pair[0] + ' 较大，交换。' : '顺序正确，不交换。');
  }
  function storyboardHTML() {
    var frames = bubbleFrames(SORT_INPUT), out = [], lastPass = 0;
    frames.forEach(function (f, i) {
      var endOfPass = f.kind === 'start' || f.kind === 'done' || (frames[i + 1] && frames[i + 1].pass !== f.pass);
      if (!endOfPass || f.kind === 'done' && lastPass === f.pass && frames[i - 1].kind !== 'compare') return;
      lastPass = f.pass;
      var cap = f.kind === 'start' ? '初始' : f.kind === 'done' ? '完成' : '第 ' + f.pass + ' 趟后';
      var bars = f.arr.map(function (v, k) { return '<span style="--hs-lab-v: ' + r2(v / 8) + '"' + (k >= f.sortedFrom ? ' data-sorted' : '') + '></span>'; }).join('');
      out.push('<li><div class="hs-storyboard__frame lab-mini" aria-hidden="true">' + bars + '</div><span>' + cap + '：' + f.arr.join(' ') + (f.kind === 'start' ? '' : '（累计比较 ' + f.comps + ' 次，交换 ' + f.swaps + ' 次）') + '</span></li>');
    });
    return '<ol class="hs-storyboard lab-storyboard">\n' + out.join('\n') + '\n</ol>';
  }
  function staggerPlan(n, step, win, dur, capped) {
    var rows = [];
    for (var i = 0; i < n; i++) { var d = capped ? Math.min(i * step, win) : i * step; rows.push([d, d + dur]); }
    return rows;
  }
  function staggerSummary(rows, step, win, capped) {
    var last = rows[rows.length - 1];
    if (!step) return '错开为 0：' + rows.length + ' 项同时开始，' + last[1] + 'ms 内全部完成。';
    var first = -1;
    if (capped) for (var i = 0; i < rows.length; i++) if (rows[i][0] >= win) { first = i; break; }
    var s = '最后一项在 ' + last[0] + 'ms 开始，' + last[1] + 'ms 结束';
    if (capped && first >= 0) s += '；从第 ' + (first + 1) + ' 项起同时开始';
    s += last[1] <= 500 ? '，在 500ms 预算之内。' : '，超出 500ms 预算 ' + (last[1] - 500) + 'ms。';
    return s;
  }
  function staggerSVG(rows, win, budget) {
    var W = 640, x0 = 70, x1 = 620, top = 18, rowH = 5, D = 1500, s = '';
    var H = top + rows.length * rowH + 44;
    function X(ms) { return r2(x0 + Math.min(ms, D) / D * (x1 - x0)); }
    for (var t = 0; t <= D; t += 250) {
      s += '<line class="lab-gantt__grid" x1="' + X(t) + '" y1="' + top + '" x2="' + X(t) + '" y2="' + (top + rows.length * rowH + 4) + '"/>';
      s += '<text class="ch-tick" x="' + X(t) + '" y="' + (H - 8) + '" text-anchor="middle">' + t + (t === D ? 'ms' : '') + '</text>';
    }
    rows.forEach(function (r, i) {
      var capped = win > 0 && r[0] >= win && i > 0;
      s += '<rect class="lab-gantt__bar' + (capped ? ' lab-gantt__bar--capped' : '') + '" x="' + X(r[0]) + '" y="' + (top + i * rowH + 1) + '" width="' + r2(Math.max(1, X(r[1]) - X(r[0]))) + '" height="' + (rowH - 1.5) + '" rx="1"/>';
    });
    s += '<text class="ch-tick" x="' + (x0 - 8) + '" y="' + (top + 4) + '" text-anchor="end">第 1 项</text>';
    s += '<text class="ch-tick" x="' + (x0 - 8) + '" y="' + (top + rows.length * rowH) + '" text-anchor="end">第 ' + rows.length + ' 项</text>';
    s += '<line class="lab-gantt__budget" x1="' + X(budget) + '" y1="' + (top - 6) + '" x2="' + X(budget) + '" y2="' + (top + rows.length * rowH + 4) + '"/>';
    s += '<line class="ch-rule" x1="' + X(win) + '" y1="' + (top - 6) + '" x2="' + X(win) + '" y2="' + (top + rows.length * rowH + 4) + '"/>';
    var lastStart = rows[rows.length - 1][0], lastEnd = rows[rows.length - 1][1];
    var label = rows.length + ' 项的开始与结束时间：错开窗口 ' + win + 'ms，最后一项在 ' + lastStart + 'ms 开始、' + lastEnd + 'ms 结束；虚线为 500ms 预算。';
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(label) + '">' + s + '</svg>';
  }
  function staggerStaticHTML(tok) {
    var step = msOf(tok('--stagger-dense')), win = msOf(tok('--stagger-window')), dur = msOf(tok('--duration-state'));
    var rows = staggerPlan(STAGGER_N, step, win, dur, true);
    return '<div class="lab-gantt" data-lab-stagger-plot>' + staggerSVG(rows, win, 500) + '</div>\n<p class="lab-gantt__sum" data-lab-stagger-sum>' + staggerSummary(rows, step, win, true) + '</p>';
  }
  /* The curve drawn by scrolling in the L4 bench (static: the shape of the full-motion token). */
  function scrollPathHTML(tok) {
    var e = parseEasing(tok('--ease-spring-expressive')), L = 30, R = 580, T = 20, B = 270, YMAX = 1.1, d = '';
    for (var i = 0; i <= 240; i++) { var x = i / 240; d += (i ? 'L' : 'M') + r2(L + x * (R - L)) + ' ' + r2(B - e.fn(x) / YMAX * (B - T)); }
    return '<path class="lab-curve__grid" d="M' + L + ' ' + r2(B - 1 / YMAX * (B - T)) + 'H' + R + '"/>\n<path class="lab-scroll__curve" pathLength="1" d="' + d + '"/>';
  }
  function mulberry32(a) {
    return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  }

  var LAB = {
    EASINGS: EASINGS, SORT_INPUT: SORT_INPUT, STAGGER_N: STAGGER_N,
    esc: esc, msOf: msOf, parseEasing: parseEasing, metrics: metrics, shortToken: shortToken, tokenText: tokenText,
    bubbleFrames: bubbleFrames, staggerPlan: staggerPlan, staggerSummary: staggerSummary,
    ladderHTML: ladderHTML, atlasHTML: atlasHTML, raceHTML: raceHTML, strobesHTML: strobesHTML,
    storyboardHTML: storyboardHTML, staggerStaticHTML: staggerStaticHTML, scrollPathHTML: scrollPathHTML
  };

  /* ======================================================================================
     2. Outside a browser: hand the pure builders to build.mjs (which evaluates this file
        in a vm context that provides `module`). Nothing below runs there.
     ====================================================================================== */
  if (typeof document === 'undefined') {
    if (typeof module !== 'undefined' && module) module.exports = LAB;
    return;
  }

  /* ======================================================================================
     3. Browser
     ====================================================================================== */
  var doc = document, root = doc.documentElement, HS, $, $$, on;
  var refreshers = [];
  function guard(name, fn) { try { var r = fn(); if (typeof r === 'function') refreshers.push(r); } catch (e) { if (HS) HS.report(e, 'motion-lab ' + name); } }
  function tok(name) { return HS.token(name); }
  function ms(name) { return HS.ms(name); }
  function frames2(fn) { requestAnimationFrame(function () { requestAnimationFrame(fn); }); }
  function setFill(input) {
    var min = parseFloat(input.min || 0), max = parseFloat(input.max || 100);
    input.style.setProperty('--hs-fill', ((parseFloat(input.value) - min) / ((max - min) || 1) * 100).toFixed(2) + '%');
  }

  /* ---- Measure: list the animations that are actually running in a scope ------------- */
  function easeName(str) {
    if (!str) return '';
    if (str === 'linear') return '--ease-linear';
    var e = parseEasing(str);
    if (!e) return shortToken(str);
    for (var i = 0; i < EASINGS.length; i++) {
      var t = parseEasing(tok(EASINGS[i]));
      if (!t) continue;
      var d = 0;
      for (var k = 1; k < 24; k++) d = Math.max(d, Math.abs(t.fn(k / 24) - e.fn(k / 24)));
      if (d < 0.004) return EASINGS[i];
    }
    return shortToken(str);
  }
  /* A transition between two values that look the same (e.g. scale: none → 1 when the reduce
     tokens set --scale-press to 1) moves nothing; leave it out of the readout. */
  var IDENTITY = { scale: /^(none|1( 1)?( 1)?)$/, translate: /^(none|0(px)?( 0(px)?)?( 0(px)?)?)$/, rotate: /^(none|0(deg)?)$/ };
  function isNoop(a) {
    var prop = a.transitionProperty, kf = a.effect && a.effect.getKeyframes ? a.effect.getKeyframes() : [];
    if (!prop || kf.length < 2) return false;
    var key = prop.replace(/-([a-z])/g, function (m, c) { return c.toUpperCase(); });
    var v0 = String(kf[0][key] == null ? '' : kf[0][key]).trim(), v1 = String(kf[kf.length - 1][key] == null ? '' : kf[kf.length - 1][key]).trim();
    if (v0 === v1) return true;
    var id = IDENTITY[prop];
    return !!(id && id.test(v0) && id.test(v1));
  }
  function describe(anims) {
    var groups = [], index = {};
    anims.forEach(function (a) {
      var eff = a.effect; if (!eff || !eff.getTiming || isNoop(a)) return;
      var timing = eff.getTiming(), kf = eff.getKeyframes ? eff.getKeyframes() : [];
      var what;
      if (a.transitionProperty) what = a.transitionProperty.replace(/^border-(top|right|bottom|left)-color$/, 'border-color');
      else if (a.animationName) what = /^-ua-/.test(a.animationName) ? '' : a.animationName;
      else what = (kf[0] ? Object.keys(kf[0]).filter(function (k) { return ['offset', 'easing', 'composite', 'computedOffset'].indexOf(k) < 0; }).join('、') : '') || 'WAAPI';
      var pseudo = eff.pseudoElement ? eff.pseudoElement.replace(/\(.*\)$/, '') : '';
      if (pseudo) what = what ? pseudo + ' ' + what : pseudo;
      var easing = timing.easing && timing.easing !== 'linear' ? timing.easing : (kf[0] && kf[0].easing && kf[0].easing !== 'linear' ? kf[0].easing : (timing.easing || 'linear'));
      var dur = typeof timing.duration === 'number' ? Math.round(timing.duration) : timing.duration;
      var key = what + '|' + dur + '|' + easing;
      var g = index[key];
      if (!g) { g = index[key] = { what: what, dur: dur, ease: easeName(easing), n: 0, d0: Infinity, d1: -Infinity }; groups.push(g); }
      g.n++; g.d0 = Math.min(g.d0, timing.delay || 0); g.d1 = Math.max(g.d1, timing.delay || 0);
    });
    return groups.map(function (g) {
      return g.what + ' ' + g.dur + 'ms ' + g.ease + (g.n > 1 ? ' ×' + g.n : '') + (g.d1 > 0 ? '（延迟 ' + Math.round(g.d0) + '–' + Math.round(g.d1) + 'ms）' : '');
    });
  }
  function report(out, parts, empty) {
    if (!out) return;
    out.innerHTML = '<span class="hs-claim" data-claim="measured">实测</span>';
    out.appendChild(doc.createTextNode(parts.length ? parts.join('；') : (empty || '没有运行中的动画：状态瞬时改变。')));
  }
  function measure(scope, out, opts) {
    opts = opts || {};
    var run = function () {
      var list = [];
      (Array.isArray(scope) ? scope : [scope]).forEach(function (s) { if (s && s.getAnimations) list = list.concat(s.getAnimations({ subtree: true })); });
      if (opts.vt) list = list.concat(doc.getAnimations().filter(function (a) { return a.effect && a.effect.pseudoElement && /view-transition/.test(a.effect.pseudoElement); }));
      list = list.filter(function (a) { return a.playState === 'running' || a.playState === 'pending'; });
      if (opts.filter) list = list.filter(opts.filter);
      report(out, describe(list), opts.empty);
      if (opts.after) opts.after(list);
    };
    if (opts.now) run(); else frames2(run);
  }

  /* ---- Live token values ---------------------------------------------------------------- */
  function fillTokens() {
    $$('[data-token]').forEach(function (el) {
      var v = tok(el.getAttribute('data-token'));
      if (v) el.textContent = tokenText(v, el.getAttribute('data-token-as'), el.getAttribute('data-token-div'));
    });
  }

  /* ---- Opening: title replay + motion state panel ---------------------------------------- */
  function initOpening() {
    var title = $('#lab-title'), replay = $('#lab-title-replay'), out = $('#lab-title-measure');
    /* What a screen reader gets: the phrases themselves (no aria-hidden, no aria-label stand-in). */
    function a11yNote() {
      var hidden = $$('[aria-hidden="true"]', title).length, label = title.hasAttribute('aria-label');
      return hidden || label ? '标题的短语带有 aria-hidden 或由 aria-label 代读（' + hidden + ' 个短语隐藏）' : '短语没有 aria-hidden，标题也没有 aria-label 代读：读屏软件读到的就是这些文字';
    }
    if (title && replay) on(replay, 'click', function () {
      title.removeAttribute('data-play');
      void title.offsetWidth;
      title.setAttribute('data-play', '');
      measure(title, out, {
        empty: '没有动画：当前为减少动态效果，标题保持静止。',
        after: function () { var t = out.textContent; out.appendChild(doc.createTextNode((/[。；]$/.test(t) ? '' : '。') + a11yNote() + '。')); }
      });
    });
    var mq = window.matchMedia('(prefers-reduced-motion: reduce)');
    var radios = $$('input[name="lab-override"]'), amb = $('#lab-amb-switch');
    var rows = { pref: $('[data-lab-state="pref"]'), override: $('[data-lab-state="override"]'), state: $('[data-lab-state="state"]'), ambient: $('[data-lab-state="ambient"]') };
    function sync() {
      var o = root.getAttribute('data-motion'), st = root.getAttribute('data-motion-state'), paused = root.getAttribute('data-ambient') === 'paused';
      if (rows.pref) rows.pref.textContent = mq.matches ? 'reduce：要求减少动态' : 'no-preference：未要求';
      if (rows.override) rows.override.textContent = o === 'reduce' ? 'reduce：总是减少' : o === 'full' ? 'full：总是完整' : '无：跟随系统';
      if (rows.state) { rows.state.textContent = st === 'reduce' ? 'reduce：减少动态' : 'full：完整动态'; rows.state.setAttribute('data-value', st); }
      if (rows.ambient) rows.ambient.textContent = paused ? '已暂停' : (st === 'reduce' ? '关闭（随减少动态）' : '运行');
      radios.forEach(function (r) { r.checked = r.value === (o || 'auto'); });
      if (amb) amb.checked = paused;
    }
    radios.forEach(function (r) {
      on(r, 'change', function () {
        if (!r.checked) return;
        HS.motion.setOverride(r.value === 'auto' ? null : r.value);
        HS.announce(r.value === 'auto' ? '动态效果：跟随系统设置' : r.value === 'reduce' ? '动态效果：总是减少' : '动态效果：总是完整');
      });
    });
    if (amb) on(amb, 'change', function () { HS.motion.setAmbient(amb.checked); HS.announce(amb.checked ? '环境动效已暂停' : '环境动效已继续'); });
    if (mq.addEventListener) mq.addEventListener('change', sync);
    sync();
    return sync;
  }

  /* ---- Time & curves: ladder, atlas, race ------------------------------------------------ */
  function initLadder() {
    var max;
    function draw() {
      max = ms('--duration-story') || 1000;
      var prev = 0;
      $$('.lab-ladder--main .lab-rung').forEach(function (li) {
        var v = ms(li.getAttribute('data-key'));
        $('.lab-rung__bar', li).style.setProperty('--hs-lab-v', r2(v / max));
        $('.lab-rung__ratio', li).textContent = prev ? '×' + (v / prev).toFixed(2) : '';
        prev = v;
      });
      $$('.lab-ladder--spring .lab-rung').forEach(function (li) { $('.lab-rung__bar', li).style.setProperty('--hs-lab-v', r2(ms(li.getAttribute('data-key')) / max)); });
    }
    draw();
    return draw;
  }
  function initAtlas() {
    function draw() {
      $$('[data-lab-curve]').forEach(function (fig) {
        var name = fig.getAttribute('data-lab-curve'), v = tok(name), e = parseEasing(v);
        if (!e) return;
        $('.lab-curve__plot', fig).innerHTML = curvePlot(e, name);
        $('.lab-curve__metrics', fig).innerHTML = curveMetrics(e);
        fig.toggleAttribute('data-replaced', root.getAttribute('data-motion-state') === 'reduce' && /spring/.test(name));
      });
      if (HS.fitText) HS.fitText($('#atlas'));
    }
    draw();
    return draw;
  }
  function initRace() {
    var race = $('#lab-race'); if (!race) return;
    var go = $('#lab-race-go'), scrub = $('#lab-race-time'), tOut = $('#lab-race-t'), out = $('#lab-race-measure');
    var lanes = $$('.lab-lane', race), started = 0;
    function fns() { return lanes.map(function (l) { return parseEasing(tok(l.getAttribute('data-ease'))); }); }
    function ghosts() {
      var f = fns();
      lanes.forEach(function (l, i) { $$('.lab-lane__ghost', l).forEach(function (g) { if (f[i]) g.style.setProperty('--hs-lab-p', f[i].fn(+g.getAttribute('data-t')).toFixed(4)); }); });
    }
    function dots() { return lanes.map(function (l) { return $('.lab-lane__dot', l); }); }
    $$('input[name="lab-race-dur"]').forEach(function (r) {
      on(r, 'change', function () { if (r.checked) race.style.setProperty('--hs-lab-dur', 'var(' + r.value + ')'); });
    });
    on(go, 'click', function () {
      var ds = dots();
      var running = ds.some(function (d) { return d.getAnimations().some(function (a) { return a.playState === 'running'; }); });
      var elapsed = Math.round(performance.now() - started);
      var toEnd = race.getAttribute('data-at') !== 'end';
      race.removeAttribute('data-scrub');
      ds.forEach(function (d) { d.style.removeProperty('--hs-lab-p'); });
      race.setAttribute('data-at', toEnd ? 'end' : 'start');
      go.textContent = toEnd ? '返回' : '出发';
      started = performance.now();
      $$('[data-lab-rev]', race).forEach(function (s) { s.textContent = ''; });
      if (!HS.motion.allowed()) { report(out, [], '减少动态：小球直接到达' + (toEnd ? '终点' : '起点') + '；灰色刻度标出 25%、50%、75% 时刻的位置。'); return; }
      var full = ms(($('input[name="lab-race-dur"]:checked') || {}).value || '--duration-story');
      frames2(function () {
        var durs = ds.map(function (d) { var a = d.getAnimations()[0]; return a ? Math.round(a.effect.getTiming().duration) : 0; });
        if (running) {
          durs.forEach(function (v, i) { $('[data-lab-rev]', lanes[i]).textContent = v ? v + 'ms' : ''; });
          var vals = durs.filter(Boolean);
          report(out, ['第二次点击发生在出发后约 ' + elapsed + 'ms；各跑道从当前位置折返，用时按已走过的路程缩短：' + Math.min.apply(null, vals) + '–' + Math.max.apply(null, vals) + 'ms（完整时长 ' + full + 'ms）']);
        } else measure(race, out, { now: true });
      });
    });
    on(scrub, 'input', function () {
      var x = parseFloat(scrub.value) / 100, f = fns();
      race.setAttribute('data-scrub', '');
      dots().forEach(function (d, i) { if (f[i]) d.style.setProperty('--hs-lab-p', f[i].fn(x).toFixed(4)); });
      tOut.textContent = Math.round(x * 100) + '%';
      setFill(scrub);
    });
    setFill(scrub);
    ghosts();
    return ghosts;
  }

  /* ---- L1 ------------------------------------------------------------------------------ */
  function initL1() {
    var pad = $('#lab-pad'), padOut = $('#lab-pad-measure');
    if (pad) {
      var count = 0, cOut = $('#lab-pad-count');
      var padEmpty = '按下时没有运行中的动画：--scale-press 为 1，只有底色变化。';
      on(pad, 'pointerdown', function () { measure(pad, padOut, { empty: padEmpty }); });
      /* Space holds :active on a button just like a pointer does; measure that path too. */
      on(pad, 'keydown', function (ev) { if (ev.key === ' ' && !ev.repeat) measure(pad, padOut, { empty: padEmpty }); });
      on(pad, 'click', function () { count++; if (cOut) cOut.textContent = '已按 ' + count + ' 次'; });
    }
    var sw = $('#lab-switch'), swOut = $('#lab-switch-measure'), swState = $('#lab-switch-state');
    if (sw) on(sw, 'change', function () { if (swState) swState.textContent = sw.checked ? '已开启' : '已关闭'; measure(sw, swOut); });
    var copy = $('#lab-copy'), copyOut = $('#lab-copy-measure');
    if (copy) on(copy, 'click', function () { setTimeout(function () { measure(copy, copyOut, { empty: '标签已经换成新文字；颜色过渡已结束或没有发生。' }); }, 30); });
    var chips = $$('#lab-chips .hs-chip'), chipOut = $('#lab-chips-measure'), chipSel = $('#lab-chips-sel');
    chips.forEach(function (c) {
      on(c, 'click', function () {
        c.setAttribute('aria-pressed', c.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
        var sel = chips.filter(function (x) { return x.getAttribute('aria-pressed') === 'true'; }).map(function (x) { return x.textContent.trim(); });
        if (chipSel) chipSel.textContent = sel.length ? '已选：' + sel.join('、') : '未选择';
        measure(c, chipOut);
      });
    });
  }

  /* ---- L2 ------------------------------------------------------------------------------ */
  function initL2() {
    var acc = $('#lab-acc'), accOut = $('#lab-acc-measure');
    if (acc) $$('details', acc).forEach(function (d) { on(d, 'toggle', function () { measure(d, accOut); }); });
    var tabs = $('#lab-tabs'), tabsOut = $('#lab-tabs-measure');
    if (tabs) on($('[role="tablist"]', tabs), 'click', function (ev) { if (ev.target.closest('[role="tab"]')) measure(tabs, tabsOut); });
    if (tabs) on($('[role="tablist"]', tabs), 'keydown', function (ev) { if (/^(Arrow|Home|End)/.test(ev.key)) measure(tabs, tabsOut); });
    var pop = $('#lab-pop'), popBtn = $('#lab-pop-btn'), popOut = $('#lab-pop-measure');
    if (pop && popBtn) {
      var anchored = window.CSS && CSS.supports && CSS.supports('anchor-name: --a') && CSS.supports('position-anchor: --a');
      on(pop, 'beforetoggle', function (ev) {
        if (ev.newState !== 'open' || anchored) return;
        var r = popBtn.getBoundingClientRect();
        pop.style.left = Math.max(8, Math.min(r.left, window.innerWidth - Math.min(384, window.innerWidth - 16) - 8)) + 'px';
        pop.style.top = (r.bottom + 8) + 'px';
      });
      on(pop, 'toggle', function (ev) { measure(pop, popOut, { empty: ev.newState === 'open' ? '浮层已打开，没有运行中的动画。' : '浮层已关闭，没有运行中的动画。' }); });
    }
    var toastBtn = $('#lab-toast-btn');
    if (toastBtn) on(toastBtn, 'click', function () { setTimeout(function () { measure($('.hs-toaster'), popOut, { empty: '通知已出现，没有运行中的动画（减少动态时直接出现）。' }); }, 0); });
    var form = $('#lab-form'), formOut = $('#lab-form-measure');
    if (form) on(form, 'submit', function () { setTimeout(function () { measure(form, formOut, { empty: '没有运行中的动画。' }); }, 0); });
  }

  /* ---- L3 ------------------------------------------------------------------------------ */
  /* Visual position of every keyed child (includes any running translate). */
  function positions(container) {
    var m = {};
    Array.prototype.forEach.call(container.children, function (k) { var r = k.getBoundingClientRect(); m[k.getAttribute('data-key')] = [r.left, r.top]; });
    return m;
  }
  function maxShift(a, b) {
    var d = 0;
    Object.keys(a).forEach(function (k) { if (b[k]) d = Math.max(d, Math.abs(a[k][0] - b[k][0]), Math.abs(a[k][1] - b[k][1])); });
    return d;
  }
  /* Resolve once no child of `container` is animating any more (re-checks after cancellations). */
  function whenSettled(container, fn) {
    var anims = [];
    Array.prototype.forEach.call(container.children, function (k) { anims = anims.concat(k.getAnimations()); });
    if (!anims.length) { fn(); return; }
    Promise.all(anims.map(function (a) { return a.finished.catch(function () {}); })).then(function () { frames2(function () { whenSettled(container, fn); }); });
  }
  function initVT() {
    var box = $('#lab-vt-items'), btn = $('#lab-vt-btn'), out = $('#lab-vt-measure');
    if (!box || !btn) return;
    var items = $$('.lab-vt__item', box), latest = null;
    /* Shared-element names exist only while this bench's transition runs (references/motion.md §9). */
    function name(onOff) { items.forEach(function (el, i) { el.style.viewTransitionName = onOff ? 'lab-vt-' + i : ''; }); }
    on(btn, 'click', function () {
      var interrupting = !!doc.activeViewTransition;
      var next = box.getAttribute('data-layout') === 'stair' ? 'grid' : 'stair';
      var willRun = !!doc.startViewTransition && HS.motion.allowed();
      if (willRun) name(true);
      HS.transition(function () {
        box.setAttribute('data-layout', next);
        btn.textContent = next === 'stair' ? '换成矩阵' : '换成阶梯';
      });
      HS.announce(next === 'stair' ? '已换成阶梯布局' : '已换成矩阵布局');
      if (!willRun) { report(out, [], '减少动态：没有发起 View Transition，布局直接切换。'); return; }
      var vt = doc.activeViewTransition || null, prefix = interrupting ? ['上一个转场被直接推到终点，新的转场从那里出发'] : [];
      latest = vt;
      if (!vt) { measure([], out, { vt: true }); return; }
      var clear = function () { if (latest === vt) { name(false); latest = null; } };
      vt.finished.then(clear, clear);
      vt.ready.then(function () {
        var list = doc.getAnimations().filter(function (a) { return a.effect && a.effect.pseudoElement && /view-transition-group/.test(a.effect.pseudoElement); });
        report(out, prefix.concat(describe(list)));
      }, function () { report(out, prefix, '转场被跳过，布局已直接更新。'); });
    });
  }
  function initFlip() {
    var list = $('#lab-flip'), out = $('#lab-flip-measure'); if (!list) return;
    var seed = 7, seq = 0;
    function rows() { return $$('li', list); }
    function keys(arr) { return arr.map(function (li) { return li.getAttribute('data-key'); }).join(); }
    function apply(order, message) {
      var before = keys(rows()), mine = ++seq;
      var interrupting = rows().some(function (li) { return li.getAnimations().length > 0; });
      var p0 = positions(list);
      HS.flip(list, function () { order.forEach(function (li) { list.appendChild(li); }); });
      var jump = maxShift(p0, positions(list));
      var moved = keys(rows()) !== before;
      HS.announce(message);
      measure(list, out, {
        now: true,
        empty: moved ? '减少动态：顺序已立即改变，没有位移动画。' : '顺序没有变化。',
        after: function (anims) {
          if (!anims.length) return;
          if (interrupting) out.appendChild(doc.createTextNode('；打断时最大跳变 ' + jump.toFixed(1) + 'px'));
          whenSettled(list, function () {
            if (mine !== seq) return;
            var left = rows().filter(function (li) { return li.style.translate || getComputedStyle(li).translate !== 'none'; }).length;
            out.appendChild(doc.createTextNode('；结束后残留位移 ' + left + ' 行'));
          });
        }
      });
    }
    $$('[data-flip]', list.closest('.lab-bench')).forEach(function (b) {
      on(b, 'click', function () {
        var k = b.getAttribute('data-flip'), items = rows();
        if (k === 'shuffle') {
          var rnd = mulberry32(seed++), next = items.slice();
          for (var tries = 0; tries < 5 && keys(next) === keys(items); tries++) {
            for (var i = next.length - 1; i > 0; i--) { var j = Math.floor(rnd() * (i + 1)), t = next[i]; next[i] = next[j]; next[j] = t; }
          }
          apply(next, '已打乱顺序');
        } else if (k === 'value') {
          apply(items.slice().sort(function (a, b) { return ms(a.getAttribute('data-key')) - ms(b.getAttribute('data-key')); }), '已按时长从短到长排列');
        } else if (k === 'name') {
          apply(items.slice().sort(function (a, b) { return a.getAttribute('data-key') < b.getAttribute('data-key') ? -1 : 1; }), '已按名称排列');
        } else if (k === 'reverse') {
          apply(items.slice().reverse(), '已反转顺序');
        }
      });
    });
    function values() {
      var max = ms('--duration-story') || 1000;
      rows().forEach(function (li) { var v = ms(li.getAttribute('data-key')); li.style.setProperty('--hs-lab-v', r2(v / max)); });
    }
    values();
    return values;
  }

  /* ---- L4 ------------------------------------------------------------------------------ */
  var CATS = ['甲', '乙', '丙', '丁', '戊'];
  var DATA = {
    A: { name: '示例 A', domain: [0, 40], values: { 甲: 18, 乙: 32, 丙: 25, 丁: 12, 戊: 27 } },
    B: { name: '示例 B', domain: [0, 40], values: { 甲: 30, 乙: 14, 丙: 28, 丁: 22, 戊: 9 } },
    C: { name: '示例 C', domain: [0, 400], values: { 甲: 180, 乙: 320, 丙: 260, 丁: 120, 戊: 350 } }
  };
  function initChart() {
    var host = $('#lab-chart'); if (!host || !HS.chart) return;
    var status = $('#lab-chart-status'), staged = $('#lab-chart-staged'), out = $('#lab-chart-measure');
    var Y = function (domain) { return { domain: domain, format: 'int', ticks: 4, label: '读数（示例）' }; };
    function series(ds, mark) {
      return [{ id: 'v', name: '读数（示例）', labels: true, values: CATS.map(function (c) { return { x: c, y: ds.values[c], className: mark && mark[c] ? 'lab-changed' : '' }; }) }];
    }
    var spec = { type: 'bar', width: 640, height: 300, margin: { top: 26, right: 16, bottom: 36, left: 44 }, title: '五组示例读数', describe: '柱子按甲、乙、丙、丁、戊标识；切换示例数据时同一根柱子移动到新的读数。', x: { label: '组别' }, y: Y(DATA.A.domain), series: series(DATA.A), table: { caption: '当前示例数据（示例，非真实测量）' } };
    var chart = HS.chart(host, spec);
    var fallback = $('[data-lab-static]', host.closest('.hs-chart')); if (fallback) fallback.remove();
    var applied = { key: 'A', domain: DATA.A.domain[1] }, timers = [], mseq = 0;
    /* Rendered bar heights in CSS px: these include any CSS transition, not just the attribute. */
    function heights() { return $$('rect.ch-bar', host).map(function (r) { return r.getBoundingClientRect().height; }); }
    /* First render must already be the end state (references/motion.md §10: no growing from zero). */
    var first = heights();
    setTimeout(function () {
      if (mseq) return;
      var d = maxDiff(first, heights());
      report(out, [d < 0.5 ? '首次渲染：创建时的柱高就是终值，' + (ms('--duration-narrative') + 100) + 'ms 后没有变化，没有从 0 长出来' : '首次渲染后柱子还在变化，最多 ' + d.toFixed(1) + 'px：图表在“生长”']);
    }, ms('--duration-narrative') + 100);
    function maxDiff(a, b) { var d = 0; a.forEach(function (v, i) { d = Math.max(d, Math.abs(v - (b[i] || 0))); }); return d; }
    /* Sample every frame until nothing has moved for 300ms, then report when each bar reached
       (and stayed within 0.1px of) its final height. */
    function measureUpdate(label) {
      var mine = ++mseq, t0 = performance.now(), samples = [], still = t0, last = heights();
      if (out) report(out, [], '测量中…');
      (function tick(now) {
        if (mine !== mseq) return;
        var h = heights(); samples.push([now - t0, h]);
        if (maxDiff(h, last) > 0.01) still = now;
        last = h;
        if (now - still < 300 && now - t0 < 4000) { requestAnimationFrame(tick); return; }
        var end = 0;
        h.forEach(function (fin, i) {
          for (var k = samples.length - 1; k >= 0; k--) if (Math.abs(samples[k][1][i] - fin) > 0.1) { end = Math.max(end, k + 1 < samples.length ? samples[k + 1][0] : samples[k][0]); break; }
        });
        report(out, [label + '：柱子的可见高度在 ' + Math.round(end) + 'ms 时到达终值（每段 --duration-narrative ' + ms('--duration-narrative') + 'ms）']);
      })(t0);
    }
    function fadeAxes() {
      [chart.gAxes, chart.gGrid].forEach(function (g) { if (g) HS.animate(g, [{ opacity: 0 }, { opacity: 1 }], { duration: '--duration-state', easing: '--ease-standard' }, 'axes'); });
    }
    function setStatus(t) { if (status) status.textContent = t; }
    function go(key) {
      timers.forEach(clearTimeout); timers = [];
      var ds = DATA[key], prev = DATA[applied.key], changed = {};
      CATS.forEach(function (c) { if (ds.values[c] !== prev.values[c]) changed[c] = true; });
      var motion = HS.motion.allowed(), newMax = ds.domain[1];
      HS.announce('已切换到' + ds.name + '：' + CATS.map(function (c) { return c + ' ' + ds.values[c]; }).join('，'));
      if (!motion) {
        mseq++;
        chart.update({ y: Y(ds.domain), series: series(ds, changed) });
        applied = { key: key, domain: newMax };
        setStatus('减少动态：一步到位；读数变化的柱子加了描边，保留到下一次切换。');
        report(out, [], '没有运行中的动画：数据立即更新。');
        return;
      }
      if (!staged.checked || newMax === applied.domain) {
        chart.update({ y: Y(ds.domain), series: series(ds) });
        if (newMax !== applied.domain) fadeAxes();
        var single = newMax === applied.domain;
        applied = { key: key, domain: newMax };
        setStatus(single ? '同一坐标轴：只有柱子移动（一段）。' : '不分段：坐标轴与柱子同时变化。');
        measureUpdate('一段');
        return;
      }
      var step = ms('--duration-narrative');
      if (newMax > applied.domain) {
        chart.update({ y: Y(ds.domain) }); fadeAxes();
        applied.domain = newMax;
        setStatus('第 1 段：坐标轴先放大到 0–' + newMax + '，柱子按新比例缩短。');
        timers.push(setTimeout(function () { chart.update({ series: series(ds) }); applied.key = key; setStatus('第 2 段：柱子移动到新的读数。'); }, step));
      } else {
        chart.update({ series: series(ds) });
        applied.key = key;
        setStatus('第 1 段：柱子先在旧坐标轴内移动到新读数。');
        timers.push(setTimeout(function () { chart.update({ y: Y(ds.domain) }); fadeAxes(); applied.domain = newMax; setStatus('第 2 段：坐标轴收缩到 0–' + newMax + '，柱子随之放大。'); }, step));
      }
      measureUpdate('两段合计');
    }
    $$('input[name="lab-ds"]').forEach(function (r) { on(r, 'change', function () { if (r.checked) go(r.value); }); });
    /* Reduced motion turned on between the two stages: the pending stage must not run later
       under the new setting. Drop it and show the selected data set at once. */
    HS.motion.onChange(function (state) {
      if (state !== 'reduce' || !timers.length) return;
      timers.forEach(clearTimeout); timers = [];
      var sel = $('input[name="lab-ds"]:checked'), key = sel ? sel.value : applied.key, ds = DATA[key];
      mseq++;
      chart.update({ y: Y(ds.domain), series: series(ds) });
      applied = { key: key, domain: ds.domain[1] };
      setStatus('减少动态已开启：剩下的一段直接到位。');
      report(out, [], '没有运行中的动画：数据立即更新。');
    });
  }
  function initPlayback() {
    var el = $('#lab-sort'), bars = $('#lab-sort-bars'), desc = $('#lab-sort-desc'), cnt = $('#lab-sort-count');
    if (!el || !bars) return;
    var input = JSON.parse(el.getAttribute('data-input')), frames = bubbleFrames(input), byKey = {};
    $$('li', bars).forEach(function (li) { byKey[li.getAttribute('data-key')] = li; });
    if (frames.length !== parseInt(el.getAttribute('data-frames'), 10)) desc.textContent = '帧数与页面声明不一致，请运行 node examples/motion-lab/build.mjs。';
    var lastIndex = -1;
    function render(i, playing) {
      var f = frames[i]; if (!f) return;
      var order = f.arr.map(function (v) { return byKey[v]; });
      var same = $$('li', bars).every(function (li, k) { return li === order[k]; });
      if (!same) HS.flip(bars, function () { order.forEach(function (li) { bars.appendChild(li); }); });
      f.arr.forEach(function (v, k) {
        var li = byKey[v];
        if (f.i >= 0 && (k === f.i || k === f.i + 1)) li.setAttribute('data-state', f.swapped ? 'swap' : 'compare'); else li.removeAttribute('data-state');
        if (k >= f.sortedFrom) li.setAttribute('data-sorted', ''); else li.removeAttribute('data-sorted');
      });
      var text = frameText(f, frames.length, i);
      desc.textContent = text;
      if (cnt) cnt.textContent = '比较 ' + f.comps + ' 次，交换 ' + f.swaps + ' 次';
      if (!playing && i !== lastIndex) HS.announce(text);
      if (playing && f.kind === 'done') HS.announce('排序完成：' + f.arr.join(' '));
      lastIndex = i;
    }
    on(el, 'hs:frame', function (ev) { render(ev.detail.index, ev.detail.playing); });
    render(el._hsPlayback ? el._hsPlayback.index : 0, true);
  }
  function initRoll() {
    var num = $('#lab-roll-num'), live = $('#lab-roll-live'), out = $('#lab-roll-out');
    if (!num) return;
    var value = parseFloat(num.getAttribute('data-value')) || 0;
    var fmt = function (v) { return Math.round(v).toLocaleString('en-US'); };
    $$('[data-roll]', num.closest('.lab-bench')).forEach(function (b) {
      on(b, 'click', function () {
        var op = b.getAttribute('data-roll'), shown = parseFloat(num.textContent.replace(/,/g, ''));
        var next = op === 'x10' ? value * 10 : op === 'd10' ? value / 10 : value + parseFloat(op);
        next = clamp(Math.round(next), 0, 999999);
        if (next === value) { out.textContent = '已经是 ' + fmt(value) + '，没有变化，也就不滚动。'; return; }
        var midway = HS.motion.allowed() && shown !== value;
        HS.roll(num, next, fmt);
        live.textContent = '当前值 ' + fmt(next);
        out.textContent = !HS.motion.allowed() ? '减少动态：直接显示 ' + fmt(next) + '。'
          : (midway ? '滚动途中再次点击：从屏幕上的中间值 ' + fmt(shown) : '从旧值 ' + fmt(value)) + ' 滚到 ' + fmt(next) + '，用时 ' + ms('--duration-scene') + 'ms。';
        value = next;
      });
    });
  }

  /* ---- L5 ------------------------------------------------------------------------------ */
  function initAmbient() {
    var plate = $('#lab-ambient'), status = $('#lab-field-status'), out = $('#lab-field-measure');
    if (!plate || !status) return;
    var offscreen = null, pauses = 0;   /* null until the first observation: starting offscreen is not a pause */
    function sync() {
      var s, paused = root.getAttribute('data-ambient') === 'paused';
      if (!HS.motion.allowed()) s = '已关闭：当前为减少动态效果。';
      else if (paused) s = '已暂停：“暂停环境动效”开关已打开。';
      else if (doc.hidden) s = '已暂停：页面不在前台。';
      else if (offscreen) s = '已暂停：不在视口内。';
      else s = '运行中。';
      if (pauses) s += '本次浏览中因离开视口暂停过 ' + pauses + ' 次。';
      status.textContent = s;
      var anims = plate.getAnimations({ subtree: true }).filter(function (a) { return a.animationName; });
      var running = anims.filter(function (a) { return a.playState === 'running'; });
      if (!anims.length) report(out, [], !HS.motion.allowed() ? '没有动画：减少动态时这些循环根本不启动。' : paused ? '没有动画：暂停后循环被移除，元素停在静止样式上。' : '没有动画。');
      else if (!running.length) report(out, ['循环都已停住（animation-play-state: paused）：' + describe(anims).join('；')]);
      else report(out, describe(running));
    }
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        es.forEach(function (e) {
          var was = offscreen; offscreen = !e.isIntersecting;
          if (offscreen && was === false && HS.motion.ambientAllowed()) pauses++;
          frames2(sync);
        });
      }).observe(plate);
    }
    /* The shared runtime pauses each loop offscreen (data-hs-offscreen); this only keeps the status line honest. */
    on(doc, 'visibilitychange', function () { frames2(sync); });
    sync();
    return function () { frames2(sync); };
  }
  function init3D() {
    var obj = $('#lab-3d-obj'), tilt = $('#lab-3d-angle'), gap = $('#lab-3d-gap');
    if (!obj || !tilt || !gap) return;
    var oa = $('#lab-3d-angle-out'), og = $('#lab-3d-gap-out');
    function upd() {
      obj.style.setProperty('--hs-rx', tilt.value + 'deg');
      obj.style.setProperty('--hs-lab-gap', gap.value);
      oa.textContent = String(tilt.value).replace('-', '−') + '°'; og.textContent = gap.value;
      tilt.setAttribute('aria-valuetext', '俯仰 ' + tilt.value + ' 度'); gap.setAttribute('aria-valuetext', '层间距 ' + gap.value);
      setFill(tilt); setFill(gap);
    }
    on(tilt, 'input', upd); on(gap, 'input', upd);
    upd();
  }

  /* ---- Stagger budget ------------------------------------------------------------------- */
  function initStagger() {
    var grid = $('#lab-stagger-grid'), play = $('#lab-stagger-play'), uncap = $('#lab-stagger-uncap'), out = $('#lab-stagger-measure');
    if (!grid) return;
    var plot = $('[data-lab-stagger-plot]'), sum = $('[data-lab-stagger-sum]'), items = $$('li', grid);
    function plan() {
      var stepTok = ($('input[name="lab-stagger-step"]:checked') || {}).value || '--stagger-dense';
      var step = ms(stepTok), win = ms('--stagger-window'), dur = ms('--duration-state'), capped = !uncap.checked;
      return { rows: staggerPlan(items.length, step, win, dur, capped), step: step, win: win, capped: capped };
    }
    function draw() {
      var p = plan();
      plot.innerHTML = staggerSVG(p.rows, p.capped ? p.win : 0, 500);
      sum.textContent = (p.capped ? '' : '反例，不封顶：') + staggerSummary(p.rows, p.step, p.win, p.capped);
      if (HS.fitText) HS.fitText(plot.parentElement);
    }
    on(play, 'click', function () {
      var p = plan();
      items.forEach(function (li, i) { li.style.transitionDelay = p.rows[i][0] + 'ms'; });
      grid.setAttribute('data-prep', '');
      void grid.offsetWidth;
      grid.removeAttribute('data-prep');
      measure(grid, out, { empty: '没有运行中的动画。' });
    });
    $$('input[name="lab-stagger-step"]').forEach(function (r) { on(r, 'change', draw); });
    on(uncap, 'change', draw);
    draw();
    return draw;
  }

  /* ---- Boot ------------------------------------------------------------------------------ */
  function init() {
    HS = window.HtmlStyle; if (!HS || init.done) return;
    init.done = true;
    $ = HS.$; $$ = HS.$$; on = HS.on;
    guard('tokens', function () { fillTokens(); return fillTokens; });
    guard('opening', initOpening);
    guard('ladder', initLadder);
    guard('atlas', initAtlas);
    guard('race', initRace);
    guard('l1', initL1);
    guard('l2', initL2);
    guard('vt', initVT);
    guard('flip', initFlip);
    guard('chart', initChart);
    guard('playback', initPlayback);
    guard('roll', initRoll);
    guard('ambient', initAmbient);
    guard('3d', init3D);
    guard('stagger', initStagger);
    var queued = false;
    new MutationObserver(function () {
      if (queued) return;
      queued = true;
      requestAnimationFrame(function () { queued = false; refreshers.forEach(function (fn) { try { fn(); } catch (e) { HS.report(e, 'motion-lab refresh'); } }); });
    }).observe(root, { attributes: true, attributeFilter: ['data-motion', 'data-motion-state', 'data-ambient'] });
  }
  doc.addEventListener('hs:ready', init);
  if (window.HtmlStyle && doc.readyState === 'complete') init();
})();
