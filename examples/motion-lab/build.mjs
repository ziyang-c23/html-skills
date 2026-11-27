// html-style · examples/motion-lab/build.mjs
// Regenerates the static fallbacks inside index.html from skills/html-style/assets/css/tokens.css, so the page
// shows the same curves, bars and numbers without JavaScript:
//   - every block between <!--@gen:NAME--> and <!--/@gen:NAME--> (including the recording's
//     captions, copied from media/sort-playback.vtt)
//   - the text of every element with data-token="--name" (optional data-token-as="s")
//   - the frame count / input of the bubble-sort playback
// The markup builders live in lab.js (the same functions redraw the figures live in the
// browser); this script evaluates lab.js in a vm context and only does file I/O.
//
//   node examples/motion-lab/build.mjs           write index.html, print the computed values
//   node examples/motion-lab/build.mjs --check   exit 1 if index.html is out of date
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const htmlPath = path.join(here, 'index.html');
const tokensPath = path.join(here, '..', '..', 'skills', 'html-style', 'assets', 'css', 'tokens.css');

const mod = { exports: {} };
vm.runInNewContext(fs.readFileSync(path.join(here, 'lab.js'), 'utf8'), { module: mod, console }, { filename: 'lab.js' });
const LAB = mod.exports;
if (!LAB || !LAB.ladderHTML) throw new Error('lab.js did not export its builders');

/* Token table: the first declaration wins, i.e. the semantic :root block, which precedes the
   reduced-motion overrides and the print block. */
const css = fs.readFileSync(tokensPath, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const T = {};
css.replace(/(--[\w-]+)\s*:\s*([^;{}]+);/g, (all, n, v) => { if (!(n in T)) T[n] = v.trim().replace(/\s+/g, ' '); return all; });
const tok = (n) => { if (!(n in T)) throw new Error('token not found in tokens.css: ' + n); return T[n]; };

const gen = {
  'ladder': LAB.ladderHTML(tok),
  'easing-atlas': LAB.atlasHTML(tok),
  'race-lanes': LAB.raceHTML(tok),
  'strobes': LAB.strobesHTML(tok),
  'sort-storyboard': LAB.storyboardHTML(),
  'stagger-plot': LAB.staggerStaticHTML(tok),
  'scroll-path': LAB.scrollPathHTML(tok),
  // The recording's captions, copied verbatim from media/sort-playback.vtt (written by record.mjs):
  // a <track src> cannot load from file://, so hs-media.js plays them from this inline block.
  'sort-captions': (() => {
    const vtt = fs.readFileSync(path.join(here, 'media', 'sort-playback.vtt'), 'utf8').replace(/\r\n/g, '\n').trimEnd();
    if (/<\/script/i.test(vtt)) throw new Error('media/sort-playback.vtt contains </script');
    return '<script type="text/vtt" id="sort-playback-vtt">\n' + vtt + '\n</script>';
  })()
};

const html = fs.readFileSync(htmlPath, 'utf8');
const seen = new Set();
let out = html.replace(/(<!--@gen:([\w-]+)-->)[\s\S]*?(<!--\/@gen:\2-->)/g, (m, open, name, close) => {
  if (!(name in gen)) return m;
  seen.add(name);
  return open + '\n' + gen[name] + '\n' + close;
});
const unknown = new Set();
out = out.replace(/(<([a-z0-9]+)\b[^>]*\bdata-token="(--[\w-]+)"[^>]*>)([^<]*)(<\/\2>)/g, (m, open, tag, name, text, close) => {
  if (!(name in T)) { unknown.add(name); return m; }
  const as = (open.match(/\bdata-token-as="(\w+)"/) || [])[1];
  const div = (open.match(/\bdata-token-div="([\d.]+)"/) || [])[1];
  return open + LAB.esc(LAB.tokenText(T[name], as, div)) + close;
});
const frames = LAB.bubbleFrames(LAB.SORT_INPUT);
out = out.replace(/(id="lab-sort"[^>]*?data-frames=")\d+(")/, '$1' + frames.length + '$2');
out = out.replace(/(id="lab-sort"[^>]*?data-input=")[^"]*(")/, '$1[' + LAB.SORT_INPUT.join(',') + ']$2');
out = out.replace(/(data-hs-frame-label>)[^<]*(<)/, (m, a, b) => a + '1 / ' + frames.length + b);

const missing = Object.keys(gen).filter((k) => !seen.has(k));
if (missing.length) { console.error('markers not found: ' + missing.join(', ')); process.exitCode = 1; }
if (unknown.size) { console.error('data-token names not in tokens.css: ' + [...unknown].join(', ')); process.exitCode = 1; }

if (process.argv.includes('--check')) {
  console.log(out === html ? 'index.html is up to date with tokens.css' : 'index.html differs from tokens.css: run node examples/motion-lab/build.mjs');
  if (out !== html) process.exitCode = 1;
} else {
  if (out !== html) fs.writeFileSync(htmlPath, out);
  const f = frames[frames.length - 1];
  console.log((out === html ? 'unchanged' : 'wrote') + ' index.html: ' + seen.size + ' generated blocks');
  console.log('bubble sort of ' + LAB.SORT_INPUT.join(',') + ': ' + frames.length + ' frames, ' + f.comps + ' comparisons, ' + f.swaps + ' swaps');
  LAB.EASINGS.forEach((n) => {
    const m = LAB.metrics(LAB.parseEasing(T[n]));
    console.log(n + ': 90% progress at ' + (m.t90 * 100).toFixed(1) + '% of the duration, peak ' + m.peak.toFixed(4) + ' at ' + (m.peakAt * 100).toFixed(1) + '%');
  });
  const step = LAB.msOf(T['--stagger-dense']), win = LAB.msOf(T['--stagger-window']), dur = LAB.msOf(T['--duration-state']);
  console.log('stagger, ' + LAB.STAGGER_N + ' items (dense, capped): ' + LAB.staggerSummary(LAB.staggerPlan(LAB.STAGGER_N, step, win, dur, true), step, win, true));
}
