/* html-style · code module (after html-style.js).
   Lightweight, line-safe highlighting for python · js/ts · bash · json · css · html · diff.
   Only touches <code> that has no element children (hand-tokenised code is respected).
   Figure attributes: data-lines (numbers), data-start="41", data-mark="2,4-6", data-wrap.
   Copy buttons in line-wrapped code copy the exact source as it is at click time.
   Scrollable blocks become keyboard-focusable regions only while they actually overflow
   (the scan is in html-style.js, so it also works on pages without this file). */
(function () {
  'use strict';
  var HS = window.HtmlStyle;
  if (!HS) return;
  var $ = HS.$, $$ = HS.$$, doc = document;

  function words(list) { return new RegExp('(?:' + list.split(' ').join('|') + ')(?![\\w$])', 'y'); }
  var LANG = {
    python: [
      [/#[^\n]*/y, 'c'],
      [/[rRbBfFuU]{0,2}("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')/y, 's'],
      [/@[A-Za-z_][\w.]*/y, 'a'],
      [/\b(?:def|class)\b/y, 'k', 'defname'],
      [words('and as assert async await break case continue del elif else except finally for from global if import in is lambda match nonlocal not or pass raise return try while with yield'), 'k'],
      [words('None True False self'), 't'],
      [/\b\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?j?\b/y, 'n'],
      [/[A-Za-z_]\w*(?=\s*\()/y, 'f'],
      [/[A-Za-z_]\w*/y, null],
      [/[+\-*/%=<>!&|^~:]+/y, 'o']
    ],
    js: [
      [/\/\/[^\n]*/y, 'c'],
      [/\/\*[\s\S]*?\*\//y, 'c'],
      [/`(?:\\.|[^`\\])*`|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'/y, 's'],
      [words('async await break case catch class const continue debugger default delete do else export extends finally for from function if import in instanceof let new of return static super switch this throw try typeof var void while with yield'), 'k'],
      [words('true false null undefined NaN Infinity'), 't'],
      [/\b(?:0x[\da-fA-F]+|\d[\d_]*(?:\.\d+)?(?:[eE][+-]?\d+)?)n?\b/y, 'n'],
      [/[A-Za-z_$][\w$]*(?=\s*\()/y, 'f'],
      [/[A-Za-z_$][\w$]*/y, null],
      [/[+\-*/%=<>!&|^~?:]+/y, 'o']
    ],
    bash: [
      [/#[^\n]*/y, 'c'],
      [/"(?:\\.|[^"\\])*"|'[^']*'/y, 's'],
      [/\$\{[^}]*\}|\$[A-Za-z_]\w*|\$[0-9@#?*!-]/y, 'v'],
      [words('if then else elif fi for while until do done case esac function in export local return set unset source'), 'k'],
      [/(?:^|(?<=[|;&]\s*))[A-Za-z_./][\w./-]*/my, 'f'],
      [/\s--?[A-Za-z][\w-]*/y, 'a'],
      [/\b\d+\b/y, 'n'],
      [/[A-Za-z_][\w-]*/y, null]
    ],
    json: [
      [/"(?:\\.|[^"\\])*"(?=\s*:)/y, 'a'],
      [/"(?:\\.|[^"\\])*"/y, 's'],
      [words('true false null'), 'k'],
      [/-?\b\d+(?:\.\d+)?(?:[eE][+-]?\d+)?\b/y, 'n']
    ],
    css: [
      [/\/\*[\s\S]*?\*\//y, 'c'],
      [/"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'/y, 's'],
      [/@[\w-]+/y, 'k'],
      [/--[\w-]+/y, 'v'],
      [/[\w-]+(?=\s*:(?!:))/y, 'a'],
      [/#[\da-fA-F]{3,8}\b/y, 'n'],
      [/-?\d*\.?\d+(?:px|rem|em|ms|s|deg|%|vh|vw|fr|ch|dvh)?/y, 'n'],
      [/[\w-]+(?=\()/y, 'f']
    ],
    html: [
      [/<!--[\s\S]*?-->/y, 'c'],
      [/<\/?[A-Za-z][\w-]*/y, 'k'],
      [/\s[A-Za-z_:][\w:.-]*(?==)/y, 'a'],
      [/"[^"]*"|'[^']*'/y, 's'],
      [/\/?>/y, 'k']
    ]
  };
  LANG.ts = LANG.javascript = LANG.typescript = LANG.js;
  LANG.sh = LANG.shell = LANG.zsh = LANG.console = LANG.bash;
  LANG.py = LANG.python;
  LANG.xml = LANG.svg = LANG.html;

  function tokenize(src, rules) {
    var out = [], i = 0, plain = '', expectName = false;
    while (i < src.length) {
      var matched = false;
      for (var r = 0; r < rules.length; r++) {
        var re = rules[r][0];
        re.lastIndex = i;
        var m = re.exec(src);
        if (m && m.index === i && m[0].length) {
          if (plain) { out.push([plain, null]); plain = ''; }
          var cls = rules[r][1];
          if (expectName && cls === null) { cls = 'f'; expectName = false; }
          else if (expectName && cls === 'f') expectName = false;
          out.push([m[0], cls]);
          if (rules[r][2] === 'defname') expectName = true;
          i += m[0].length; matched = true; break;
        }
      }
      if (!matched) { plain += src[i]; i++; }
    }
    if (plain) out.push([plain, null]);
    return out;
  }
  function esc(s) { return s.replace(/[&<>]/g, function (c) { return c === '&' ? '&amp;' : c === '<' ? '&lt;' : '&gt;'; }); }
  function toLines(tokens) {
    var lines = [''];
    tokens.forEach(function (t) {
      t[0].split('\n').forEach(function (part, k) {
        if (k > 0) lines.push('');
        if (!part) return;
        lines[lines.length - 1] += t[1] ? '<span class="tok-' + t[1] + '">' + esc(part) + '</span>' : esc(part);
      });
    });
    if (lines.length > 1 && lines[lines.length - 1] === '') lines.pop();
    return lines;
  }
  function parseMarks(spec) {
    var set = {};
    (spec || '').split(',').forEach(function (p) {
      var m = p.trim().match(/^(\d+)(?:-(\d+))?$/); if (!m) return;
      for (var k = +m[1]; k <= +(m[2] || m[1]); k++) set[k] = true;
    });
    return set;
  }
  function langOf(code, fig) {
    var c = (code.className.match(/language-([\w-]+)/) || [])[1] || (fig && fig.getAttribute('data-lang')) || '';
    return c.toLowerCase();
  }

  function enhance(fig) {
    var code = $('pre > code', fig), pre = code && code.parentElement;
    if (!code) return;
    var lang = langOf(code, fig);
    var wantsLines = fig.hasAttribute('data-lines') || fig.hasAttribute('data-mark') || lang === 'diff';
    var hand = code.children.length > 0;
    if (!hand) {
      var src = code.textContent.replace(/\n$/, '');
      var rules = LANG[lang];
      var lines = rules ? toLines(tokenize(src, rules)) : src.split('\n').map(esc);
      if (wantsLines || rules) {
        var marks = parseMarks(fig.getAttribute('data-mark'));
        var start = parseInt(fig.getAttribute('data-start'), 10) || 1;
        if (start !== 1) code.style.setProperty('--hs-line-start', start - 1);
        code.innerHTML = lines.map(function (l, i) {
          var n = i + start, attrs = '';
          if (marks[n]) attrs += ' data-mark';
          if (lang === 'diff') {
            var ch = l.replace(/<[^>]+>/g, '').charAt(0);
            if (ch === '+' || ch === '-') {
              attrs += ' data-diff="' + ch + '"';
              // the marker stays real (copyable) text; wrap it so CSS can colour it
              l = l.replace(/^((?:<[^>]+>)*)([+-])/, '$1<span class="hs-diff-mark">$2</span>');
            }
          }
          return '<span class="hs-line"' + attrs + '>' + (l || '\n') + '</span>';
        }).join('');
        /* A blank line holds a newline rather than a space: one line tall, and a manual selection
           copies it as an empty line. The copy button gets the exact source at click time (see
           lendCopy below), so nothing is written here that could go stale. */
      }
    }
    if (pre && !pre.hasAttribute('data-hs-label')) {
      // Remembered for when the block becomes a focusable scroll region (aria-label is
      // not allowed on a plain <pre>, so it is only applied together with role="region").
      var file = $('.hs-code__file', fig), lab = $('.hs-code__lang', fig);
      pre.setAttribute('data-hs-label', '代码：' + ((file && file.textContent.trim()) || (lab && lab.textContent.trim()) || lang || '片段'));
    }
  }
  /* Overflowing blocks become keyboard-reachable regions through the core scan
     (HtmlStyle.scanOverflow in html-style.js: code, terminal, output, table wraps, trees, math).
     It runs again here because highlighting and line numbers change the widths. */
  function scan(scope) {
    $$('.hs-code', scope).forEach(function (fig) { if (!fig.hasAttribute('data-hs-highlighted')) { enhance(fig); fig.setAttribute('data-hs-highlighted', ''); } });
    if (HS.scanOverflow) HS.scanOverflow(scope);
  }

  /* Copy reads the code as it is when the button is pressed, so a page script may change the code
     at any time. The core copy button (html-style.js) copies the source element's data-copy when
     there is one, otherwise its innerText; innerText of line-wrapped code adds or drops newlines
     around blank lines (the line spans are blocks). So in the capture phase of the same click,
     before the core handler runs, the exact current source is read from the line spans and lent
     to the core as data-copy, then removed again: no copy text is ever left in the DOM to go stale.
     A data-copy that is already there is the author's (written in the HTML or set later by a page
     script) and wins. Code without line spans (plain or only highlighted) is left to the core. */
  function currentSource(code) {
    var lined = false, text = '';
    Array.prototype.forEach.call(code.childNodes, function (n) {
      if (n.nodeType === 1 && n.classList.contains('hs-line')) { lined = true; text += (n.textContent === '\n' ? '' : n.textContent) + '\n'; }
      else text += n.textContent;
    });
    return lined ? text.replace(/\n$/, '') : null;
  }
  function lendCopy(ev) {
    var b = ev.target.closest && ev.target.closest('[data-hs-copy]');
    if (!b) return;
    var sel = b.getAttribute('data-hs-copy'), box = b.closest('.hs-code, .hs-terminal'), src = null;
    try { src = sel ? $(sel) : box && $('pre', box); } catch (e) { return; } /* the same lookup as the core */
    if (!src || src.hasAttribute('data-copy')) return;
    var code = src.matches('code') ? src : $('code', src), text = code && currentSource(code);
    if (text == null) return;
    src.setAttribute('data-copy', text);
    setTimeout(function () { if (src.getAttribute('data-copy') === text) src.removeAttribute('data-copy'); }, 0);
  }
  doc.addEventListener('click', lendCopy, true);
  HS.highlight = function (code, lang) { var r = LANG[String(lang || '').toLowerCase()]; return r ? toLines(tokenize(code, r)).join('\n') : esc(code); };
  doc.addEventListener('hs:ready', function () { scan(doc); });
  if (doc.readyState !== 'loading' && HS.initAll) scan(doc);
})();
