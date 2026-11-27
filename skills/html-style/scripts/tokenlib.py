"""tokenlib — parse assets/css/tokens.css and resolve colour tokens per scheme.

Pure standard library; read-only. Used by scripts/contrast.py.

parse()      -> list of Decl(name, value, comment, line, tier, context, media)
               tier: 'primitive' | 'semantic' | 'theme' (from the `@tier X` comment markers)
               context: selector chain, e.g. ':root' or '@media print » :root'
Resolver(scheme) resolves var() / light-dark() / color-mix(in oklab …) / oklch() / hex / transparent
to (r, g, b, a) floats in sRGB-encoded space, the way Chromium does for these forms.
"""
import math, os, re
from collections import OrderedDict, namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..'))
TOKENS = os.path.join(REPO, 'assets', 'css', 'tokens.css')

Decl = namedtuple('Decl', 'name value comment line tier context media')


def _blank_comments(src):
    return re.sub(r'/\*.*?\*/', lambda m: re.sub(r'[^\n]', ' ', m.group(0)), src, flags=re.S)


def parse(path=TOKENS):
    raw = open(path, encoding='utf8').read()
    src = _blank_comments(raw)
    raw_lines = raw.split('\n')
    tiers = [(raw.count('\n', 0, m.start()) + 1, m.group(1)) for m in re.finditer(r'@tier (\w+)', raw)]
    out, stack, start = [], [], 0
    for i, ch in enumerate(src):
        if ch == '{':
            stack.append(re.sub(r'\s+', ' ', src[start:i]).strip())
            start = i + 1
        elif ch in ';}':
            seg = src[start:i]
            m = re.match(r'(\s*)(--[A-Za-z0-9_-]+)\s*:(.*)$', seg, flags=re.S)
            if m:
                line = src.count('\n', 0, start + len(m.group(1))) + 1
                tier = None
                for tl, tn in tiers:
                    if tl <= line:
                        tier = tn
                cm = re.search(r'/\*\s*(.*?)\s*\*/\s*$', raw_lines[line - 1])
                ctx = ' » '.join(s for s in stack if not s.startswith('@layer'))
                media = next((s for s in stack if s.startswith('@media')), None)
                out.append(Decl(m.group(2), re.sub(r'\s+', ' ', m.group(3)).strip(), cm.group(1) if cm else '',
                                line, tier, ctx, media))
            if ch == '}' and stack:
                stack.pop()
            start = i + 1
    return out


def base_definitions(decls=None):
    """First declaration of every name (the default value), in file order."""
    d = OrderedDict()
    for x in decls or parse():
        d.setdefault(x.name, x)
    return d


# ---- colour maths ---------------------------------------------------------------------------
def hex2rgb(h):
    h = h.lstrip('#')
    if len(h) in (3, 4):
        h = ''.join(c * 2 for c in h)
    rgb = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    return rgb + (a,)


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def enc(c):
    c = min(max(c, 0.0), 1.0)
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def rgb2oklab(rgb):
    r, g, b = (lin(x) for x in rgb[:3])
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l, m, s = (math.copysign(abs(x) ** (1 / 3), x) for x in (l, m, s))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def oklab2rgb(lab):
    L, a, b = lab
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    r = 4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bb = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return tuple(enc(x) for x in (r, g, bb))


def oklch(rgb):
    L, a, b = rgb2oklab(rgb)
    return L, math.hypot(a, b), (math.degrees(math.atan2(b, a)) + 360) % 360


def q8(rgb):
    return tuple(round(min(max(c, 0), 1) * 255) / 255 for c in rgb[:3])


def tohex(rgb):
    return '#%02x%02x%02x' % tuple(round(min(max(c, 0), 1) * 255) for c in rgb[:3])


def luminance(rgb):
    r, g, b = (lin(c) for c in rgb[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def over(fg, bg):
    """Composite RGBA fg over opaque bg in sRGB-encoded space (as browsers paint)."""
    r, g, b, a = fg
    return tuple(c * a + d * (1 - a) for c, d in zip((r, g, b), bg[:3]))


# Machado et al. 2009, severity 1.0, applied to linear RGB
CVD = {'protan': [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
       'deutan': [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
       'tritan': [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]}


def simulate(rgb, kind):
    if kind == 'normal':
        return rgb[:3]
    v = [lin(c) for c in rgb[:3]]
    w = [max(0.0, min(1.0, sum(CVD[kind][i][j] * v[j] for j in range(3)))) for i in range(3)]
    return tuple(enc(x) for x in w)


# ---- resolver ----------------------------------------------------------------------------------
def split_args(s):
    out, depth, cur = [], 0, ''
    for ch in s:
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur.strip()); cur = ''
        else:
            cur += ch
    out.append(cur.strip())
    return out


class Resolver:
    """Resolve colour expressions of tokens.css for one scheme ('light' | 'dark')."""

    def __init__(self, decls=None):
        self.defs = base_definitions(decls)

    def value(self, name):
        return self.defs[name].value

    def color(self, expr, scheme):
        e = expr.strip()
        if e.startswith('--'):
            e = 'var(%s)' % e
        if e.startswith('#'):
            return hex2rgb(e)
        if e == 'transparent':
            return (0.0, 0.0, 0.0, 0.0)
        m = re.fullmatch(r'var\((--[\w-]+)\)', e)
        if m:
            return self.color(self.value(m.group(1)), scheme)
        if e.startswith('light-dark('):
            a, b = split_args(e[len('light-dark('):-1])
            return self.color(a if scheme == 'light' else b, scheme)
        if e.startswith('color-mix('):
            args = split_args(e[len('color-mix('):-1])
            if args[0] != 'in oklab':
                raise ValueError('only `in oklab` is supported: ' + e)

            def part(p):
                mm = re.fullmatch(r'(.*?)\s+([\d.]+)%', p)
                return (mm.group(1), float(mm.group(2)) / 100) if mm else (p, None)
            (c1, p1), (c2, p2) = part(args[1]), part(args[2])
            if p1 is None and p2 is None:
                p1 = p2 = 0.5
            elif p1 is None:
                p1 = 1 - p2
            elif p2 is None:
                p2 = 1 - p1
            total = p1 + p2
            mult = min(total, 1.0)          # alpha multiplier when the percentages sum below 100 %
            p1, p2 = p1 / total, p2 / total
            A, B = self.color(c1, scheme), self.color(c2, scheme)
            la, lb = rgb2oklab(A), rgb2oklab(B)
            alpha = A[3] * p1 + B[3] * p2
            if alpha == 0:
                return (0.0, 0.0, 0.0, 0.0)
            lab = tuple((x * A[3] * p1 + y * B[3] * p2) / alpha for x, y in zip(la, lb))
            return oklab2rgb(lab) + (alpha * mult,)
        m = re.fullmatch(r'oklch\(([\d.]+)%\s+([\d.]+)\s+([\d.]+)(?:\s*/\s*([\d.]+))?\)', e)
        if m:
            L, C, H = float(m.group(1)) / 100, float(m.group(2)), float(m.group(3))
            return oklab2rgb((L, C * math.cos(math.radians(H)), C * math.sin(math.radians(H)))) + (float(m.group(4) or 1),)
        raise ValueError('cannot resolve colour ' + expr)

    def is_color(self, name):
        try:
            self.color(name, 'light'); self.color(name, 'dark')
            return True
        except (ValueError, KeyError):
            return False

    def opaque(self, name, scheme, backdrop=None):
        """8-bit sRGB of a token as painted: translucent tokens are composited over `backdrop`."""
        c = self.color(name, scheme)
        if c[3] >= 0.999:
            return q8(c)
        if backdrop is None:
            raise ValueError(name + ' is translucent; pass a backdrop')
        return q8(over(c, backdrop))
