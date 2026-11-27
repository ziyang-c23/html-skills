"""Every contrast / lightness / ΔE number the references/design/ docs state, recomputed from tokens.css.

Usage: python3 skills/html-style/scripts/contrast.py [--json out.json] [--verify [doc.md ...]]

Method: WCAG 2.x relative luminance on 8-bit sRGB. color-mix(in oklab) results are quantised to
8 bits as painted; translucent layers are composited in sRGB over the surface they sit on, then
quantised. Night surfaces (lit plate, viewport, terminal, lightbox) use the dark values.
--verify extracts every decimal number like 4.07 / 11.6 from the given docs (default:
references/design/color.md) and exits 1 if any do not appear among the computed values.
"""
import argparse, itertools, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tokenlib import Resolver, contrast, luminance, oklch, rgb2oklab, over, q8, tohex, simulate, REPO

R = Resolver()
L, D = 'light', 'dark'
OUT = {}            # key -> value (floats); used by --verify
LINES = []


def put(key, val):
    OUT[key] = val
    return val


def op(name, s, backdrop=None):
    if not name.startswith('--'):
        return name
    return R.opaque(name, s, backdrop)


def C(fg, bg, s):
    b = op(bg, s)
    return contrast(op(fg, s, b), b)


def row(label, fg, bg):
    vals = [put(f'{fg}|{bg}|{s}', C(fg, bg, s)) for s in (L, D)]
    LINES.append(f'{label:58s} {vals[0]:6.2f} | {vals[1]:6.2f}')
    return vals


def section(t):
    LINES.append('\n== ' + t + ' ==')


section('Resolved colours (light | dark)')
for n in R.defs:
    if n.startswith('--color-'):
        c = [R.color(n, s) for s in (L, D)]
        f = lambda x: tohex(x) + ('' if x[3] >= .999 else ' a=%.2f' % x[3])
        LINES.append(f'{n:34s} {f(c[0]):16s} {f(c[1])}')

section('color.md §2.1 surface steps')
for a, b in [('--color-surface', '--color-canvas'), ('--color-surface-band', '--color-surface')]:
    row(f'{a} vs {b}', a, b)

section('color.md §3 contrast table')
pairs = [
    ('--color-text', '--color-canvas'), ('--color-text', '--color-surface'), ('--color-text', '--color-surface-well'),
    ('--color-text', '--color-surface-band'), ('--color-text-strong', '--color-canvas'),
    ('--color-text-muted', '--color-canvas'), ('--color-text-muted', '--color-surface'), ('--color-text-muted', '--color-surface-band'),
    ('--color-text-faint', '--color-canvas'), ('--color-text-faint', '--color-surface'),
    ('--color-text-inverse', '--color-surface-inverse'),
    ('--color-accent', '--color-canvas'), ('--color-accent', '--color-surface'), ('--color-accent-strong', '--color-canvas'),
    ('--color-text-on-accent', '--color-accent'), ('--color-text-on-accent', '--color-accent-strong'),
    ('--color-on-accent-container', '--color-accent-container'), ('--color-on-accent-quiet', '--color-accent-quiet'),
    ('--color-rose', '--color-surface'), ('--color-on-rose-container', '--color-rose-container'),
    ('--color-link-visited', '--color-canvas'), ('--color-link-underline', '--color-canvas'),
    ('--color-line-strong', '--color-canvas'), ('--color-line-strong', '--color-surface'),
    ('--color-line', '--color-surface'), ('--color-line-subtle', '--color-surface'),
    ('--color-text-strong', '--color-selection'), ('--color-text', '--color-mark'),
]
for fg, bg in pairs:
    row(f'{fg} on {bg}', fg, bg)
for st in ('info', 'success', 'warning', 'danger'):
    row(f'{st} on canvas', f'--color-{st}', '--color-canvas')
for st in ('info', 'success', 'warning', 'danger'):
    row(f'{st} on own surface', f'--color-{st}', f'--color-{st}-surface')
for st in ('info', 'success', 'warning', 'danger'):
    row(f'text on {st}-surface', '--color-text', f'--color-{st}-surface')
for st in ('info', 'success', 'warning', 'danger'):
    row(f'{st}-line on canvas', f'--color-{st}-line', '--color-canvas')
# hover layer: accent-wash composited on canvas, text-strong on it
for s in (L, D):
    cv = op('--color-canvas', s)
    w = R.opaque('--color-accent-wash', s, cv); ws = R.opaque('--color-accent-wash-strong', s, cv)
    OUT[f'text-strong|wash@canvas|{s}'] = contrast(op('--color-text-strong', s), w)
    OUT[f'text|wash@canvas|{s}'] = contrast(op('--color-text', s), w)
    OUT[f'text|washstrong@canvas|{s}'] = contrast(op('--color-text', s), ws)
    LINES.append(f'[{s}] accent-wash over canvas {tohex(w)}  text-strong {OUT[f"text-strong|wash@canvas|{s}"]:.2f}  text {OUT[f"text|wash@canvas|{s}"]:.2f};'
                 f' wash-strong over canvas {tohex(ws)} text {OUT[f"text|washstrong@canvas|{s}"]:.2f}')
# focus ring & field outline
row('focus (accent) on canvas', '--color-focus', '--color-canvas')
row('focus (accent) on surface', '--color-focus', '--color-surface')

section('color.md §5 data')
for i in range(1, 6):
    row(f'data-{i} on surface', f'--color-data-{i}', '--color-surface')
for i in range(1, 6):
    row(f'data-{i} on canvas', f'--color-data-{i}', '--color-canvas')
row('data-context on surface', '--color-data-context', '--color-surface')
for i in range(1, 8):
    row(f'seq-{i} on surface', f'--color-seq-{i}', '--color-surface')
for s in (L, D):
    Ls = [oklch(op(f'--color-seq-{i}', s))[0] * 100 for i in range(1, 8)]
    OUT[f'seqL|{s}'] = Ls
    LINES.append(f'[{s}] seq OKLCH L%: ' + ' '.join(f'{x:.1f}' for x in Ls))
    for a, b in [('n3', 'p3'), ('n2', 'p2'), ('n1', 'p1')]:
        x, y = op(f'--color-div-{a}', s), op(f'--color-div-{b}', s)
        OUT[f'divL|{a}|{s}'] = oklch(x)[0] * 100; OUT[f'divL|{b}|{s}'] = oklch(y)[0] * 100
        LINES.append(f'[{s}] div {a} L={oklch(x)[0]*100:.1f}  {b} L={oklch(y)[0]*100:.1f}')
row('div-0 on surface', '--color-div-0', '--color-surface')
for i in range(1, 6):
    row(f'data-hc-{i} on canvas', f'--color-data-hc-{i}', '--color-canvas')
# CVD worst case
for s in (L, D):
    cols = [op(f'--color-data-{i}', s) for i in range(1, 6)]
    worst = (1e9, None)
    for k in ('normal', 'protan', 'deutan', 'tritan'):
        for (i, a), (j, b) in itertools.combinations(enumerate(cols, 1), 2):
            dE = math.dist(rgb2oklab(simulate(a, k)), rgb2oklab(simulate(b, k))) * 100
            if dE < worst[0]:
                worst = (dE, (k, i, j))
    OUT[f'cvd|{s}'] = worst[0]
    LINES.append(f'[{s}] worst ΔE_ok×100 {worst[0]:.1f} at {worst[1]}')
    for i, c in enumerate(cols, 1):
        l_, c_, h_ = oklch(c)
        LINES.append(f'     data-{i} {tohex(c)} oklch({l_*100:.1f}% {c_:.3f} {h_:.0f})')
# status hues
for st in ('info', 'success', 'warning'):
    for s in (L, D):
        l_, c_, h_ = oklch(op(f'--color-{st}', s))
        OUT[f'statusL|{st}|{s}'] = l_ * 100
        LINES.append(f'[{s}] {st} oklch({l_*100:.1f}% {c_:.3f} {h_:.0f})')
for i in range(1, 4):
    l_, c_, h_ = oklch(R.opaque(f'--data-cool-{i}', L))
    LINES.append(f'data-cool-{i} oklch({l_*100:.1f}% {c_:.3f} {h_:.0f})')

section('heatmap / in-mark labels (HS.chart picks the higher of text-strong / text-inverse; halo when both < 4.5)')
for s in (L, D):
    strong, inv = op('--color-text-strong', s), op('--color-text-inverse', s)
    for i in range(1, 8):
        f = op(f'--color-seq-{i}', s)
        cs, ci = contrast(strong, f), contrast(inv, f)
        pick = 'halo' if max(cs, ci) < 4.5 else ('inverse' if ci > cs else 'strong')
        OUT[f'hm|{i}|{s}|strong'] = cs; OUT[f'hm|{i}|{s}|inverse'] = ci; OUT[f'hm|{i}|{s}|lum'] = luminance(f)
        OUT[f'hm|{i}|{s}|surface'] = contrast(op('--color-surface', s), f)
        LINES.append(f'[{s}] seq-{i} {tohex(f)} lum={luminance(f):.3f}  strong {cs:5.2f}  inverse {ci:5.2f}  surface {OUT[f"hm|{i}|{s}|surface"]:.2f} → {pick}')
    OUT[f'halo|{s}'] = contrast(strong, inv)
    LINES.append(f'[{s}] digits (text-strong) on halo (text-inverse): {contrast(strong, inv):.2f}')

section('color.md §6 code')
for tok in ('text', 'comment', 'keyword', 'string', 'number', 'function', 'type', 'line-number'):
    row(f'code-{tok} on code-surface', f'--color-code-{tok}', '--color-code-surface')
for tok in ('text', 'comment', 'keyword'):
    row(f'code-{tok} on code-highlight', f'--color-code-{tok}', '--color-code-highlight')
row('code-text on inserted', '--color-code-text', '--color-code-inserted')
row('code-text on deleted', '--color-code-text', '--color-code-deleted')
for tok in ('string', 'number', 'function', 'type'):
    row(f'code-{tok} on code-highlight', f'--color-code-{tok}', '--color-code-highlight')

section('color.md §7 night surfaces (dark values)')
tint = op('--color-surface-tint', D)
acc = R.color('--color-accent', D)
glow = q8(over((acc[0], acc[1], acc[2], 0.17), tint))
LINES.append(f'lit plate base {tohex(tint)}; gradient start (accent 17% over tint, outside the plate) {tohex(glow)}')
# Measured in Chromium 159 (screenshot pixel readback of a lit plate rendered with the real CSS): brightest pixel
# inside a lit plate = top-centre texture dot over the glow.
MEASURED = {'glow_max': '#322b34', 'glow_edge': '#2f2832',
            'wash_l': '#f0e6f0', 'washs_l': '#e8dce9', 'wash_d': '#1d191f', 'washs_d': '#29232c'}
hx = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
gm = hx(MEASURED['glow_max'])
for fg in ('text', 'text-strong', 'text-muted', 'text-faint', 'accent', 'success', 'info', 'warning', 'danger'):
    f = op(f'--color-{fg}', D)
    OUT[f'night|{fg}|tint'] = contrast(f, tint); OUT[f'night|{fg}|glow17'] = contrast(f, glow); OUT[f'night|{fg}|measured'] = contrast(f, gm)
    LINES.append(f'  {fg:12s} on tint {contrast(f, tint):5.2f}  on measured max {contrast(f, gm):5.2f}  on 17% start {contrast(f, glow):5.2f}')
section('painted hover layers (measured)')
for s, w, ws in ((L, MEASURED['wash_l'], MEASURED['washs_l']), (D, MEASURED['wash_d'], MEASURED['washs_d'])):
    for fg in ('text', 'text-strong'):
        OUT[f'{fg}|wash-painted|{s}'] = contrast(op(f'--color-{fg}', s), hx(w))
        OUT[f'{fg}|washs-painted|{s}'] = contrast(op(f'--color-{fg}', s), hx(ws))
    LINES.append(f'[{s}] text on wash {OUT[f"text|wash-painted|{s}"]:.2f}  text-strong on wash {OUT[f"text-strong|wash-painted|{s}"]:.2f}')
section('range track, diff marks, heatmap dead zone')
for s in (L, D):
    OUT[f'range|{s}'] = contrast(op('--color-accent', s), op('--color-line', s))
    OUT[f'diff+|{s}'] = contrast(op('--color-success', s), op('--color-code-inserted', s))
    OUT[f'diff-|{s}'] = contrast(op('--color-danger', s), op('--color-code-deleted', s))
    ls, li = luminance(op('--color-text-strong', s)), luminance(op('--color-text-inverse', s))
    dark_ink, light_ink = min(ls, li), max(ls, li)
    OUT[f'dead|{s}'] = [(light_ink + 0.05) / 4.5 - 0.05, 4.5 * (dark_ink + 0.05) - 0.05]
    LINES.append(f'[{s}] range accent/line {OUT[f"range|{s}"]:.2f}  diff+ {OUT[f"diff+|{s}"]:.2f}  diff- {OUT[f"diff-|{s}"]:.2f}  dead zone {OUT[f"dead|{s}"][0]:.3f}–{OUT[f"dead|{s}"][1]:.3f}')
for i in range(1, 6):
    OUT[f'cool-L|{i}'] = oklch(R.opaque(f'--data-cool-{i}', L))[0] * 100
    OUT[f'cool-C|{i}'] = oklch(R.opaque(f'--data-cool-{i}', L))[1]
OUT['cool-C|6'] = oklch(R.opaque('--data-cool-6', L))[1]
for st in ('info', 'success', 'warning'):
    OUT[f'statusC|{st}'] = oklch(op(f'--color-{st}', L))[1]


def verify(paths):
    vals = []
    for v in OUT.values():
        if isinstance(v, (int, float)):
            vals.append(float(v))
        elif isinstance(v, list):
            vals += [float(x) for x in v]
    bad = 0
    for p in paths:
        with open(p, encoding='utf8') as fh:
            content = fh.read()
        for n, line in enumerate(content.split('\n'), 1):
            for m in re.finditer(r'(?<![\w.#-])(\d{1,2}\.\d{1,2})(?![\d%]|\.\d|em|rem|px|fr|pt|s\b)', line):
                before = line[max(0, m.start() - 16):m.start()]
                if re.search(r'(?:a=|opacity\s*[:=]?\s*|不透明度\s*)$', before, re.I):
                    continue
                x = m.group(1)
                nd = len(x.split('.')[1])
                if not any(abs(round(v, nd) - float(x)) < 1e-9 for v in vals):
                    bad += 1
                    print(f'{os.path.relpath(p, REPO)}:{n}: {x}   …{line[max(0, m.start() - 40):m.end() + 20]}…')
    print('numbers not found among computed values:', bad)
    return bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Recompute contrast / lightness / ΔE figures from tokens.css')
    ap.add_argument('--verify', nargs='*', metavar='DOC', help='verify decimal figures in DOC(s) (default: references/design/color.md)')
    ap.add_argument('--json', metavar='FILE', help='write computed values as JSON to FILE')
    ns = ap.parse_args()
    rc = 0
    if ns.verify is not None:
        docs = ns.verify if ns.verify else [os.path.join(REPO, 'references', 'design', 'color.md')]
        rc = 1 if verify(docs) else 0
    else:
        print('\n'.join(LINES))
    if ns.json:
        with open(ns.json, 'w', encoding='utf8') as fh:
            json.dump({k: v for k, v in OUT.items()}, fh, indent=1)
    sys.exit(rc)
