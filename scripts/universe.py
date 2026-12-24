"""Draws every section of the profile README as part of the banner's night sky.

Each section is rendered four times: desktop (900 wide) and phone (480 wide), each for GitHub's dark theme
(the sky continues the page background, so the page reads as one space) and light theme (a rounded panel,
like the banner's light version). Fonts are embedded as subsets, so every viewer sees the same type.

  python scripts/universe.py          # writes assets/readme/*.svg
"""
import base64
import io
import math
import random
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'readme'
FONT_DIR = ROOT / 'scripts' / 'fonts'
FONT_FILES = {('SG', 500): 'space-grotesk-latin-500-normal.woff2', ('SG', 700): 'space-grotesk-latin-700-normal.woff2',
              ('IN', 400): 'inter-latin-400-normal.woff2', ('IN', 500): 'inter-latin-500-normal.woff2',
              ('IN', 600): 'inter-latin-600-normal.woff2', ('JB', 500): 'jetbrains-mono-latin-500-normal.woff2'}
STACK = {'SG': "SG, 'Segoe UI', Helvetica, Arial, sans-serif", 'IN': "IN, 'Segoe UI', Helvetica, Arial, sans-serif",
         'JB': "JB, Consolas, 'Liberation Mono', Menlo, monospace"}

# The banner's palette, plus two accents with one job each
PAGE = '#0d1117'          # GitHub dark page: sections fade into it at their edges, like the banner
SPACE = '#000000'         # space is pitch black; blue is only ever atmosphere
BLUE = '#6db8ec'          # the banner's labels: structure, labels, lines
BLUE_SOFT = '#9fd3f5'
WHITE = '#ffffff'
BODY = '#c9d6e3'
MUTED = '#8ea6bd'
FAINT = '#5d7489'
GOLD = '#f2c46d'          # starlight: the one key result in a section
GREEN = '#5fbf72'         # Earth: live status only

_fonts, _metrics = {}, {}


def _font(key):
    if key not in _fonts:
        _fonts[key] = TTFont(FONT_DIR / FONT_FILES[key])
        f = _fonts[key]
        _metrics[key] = (f.getBestCmap(), f['hmtx'].metrics, f['head'].unitsPerEm)
    return _fonts[key]


def measure(s, font, wt, size, ls=0.0):
    _font((font, wt))
    cmap, hmtx, upm = _metrics[(font, wt)]
    units = sum(hmtx.get(cmap.get(ord(c), '.notdef'), (upm // 2, 0))[0] for c in s)
    return units * size / upm + ls * max(len(s) - 1, 0)


class Canvas:
    def __init__(self, w):
        self.w, self.parts, self.defs, self.used, self.n = w, [], [], defaultdict(set), 0

    def uid(self, p='u'):
        self.n += 1
        return f'{p}{self.n}'

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, font='IN', wt=400, size=17, fill=BODY, anchor='start', ls=0, extra=''):
        self.used[(font, wt)].update(s)
        a = f' text-anchor="{anchor}"' if anchor != 'start' else ''
        l = f' letter-spacing="{ls}"' if ls else ''
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{STACK[font]}" font-weight="{wt}" font-size="{size}" '
                 f'fill="{fill}"{a}{l}{extra}>{escape(s)}</text>')

    def label(self, x, y, s, fill=BLUE, size=12.5, anchor='start'):
        """Small uppercase technical label, like the banner's 'HI, I AM'."""
        self.text(x, y, s.upper(), font='JB', wt=500, size=size, fill=fill, ls=2.2, anchor=anchor)

    def rich(self, x, y, spans, width, size=17, lh=1.58, anchor='start'):
        """Wrap runs of (text, font, weight, colour) to a width. Returns the baseline of the last line."""
        words = []
        for txt, font, wt, fill in spans:
            for i, wd in enumerate(txt.split(' ')):
                if wd:
                    words.append((wd, font, wt, fill))
        lines, cur, cur_w = [], [], 0.0
        for wd in words:
            ww = measure(wd[0], wd[1], wd[2], size)
            sp = measure(' ', wd[1], wd[2], size) if cur else 0
            if cur and cur_w + sp + ww > width:
                lines.append(cur)
                cur, cur_w = [wd], ww
            else:
                cur.append(wd)
                cur_w += sp + ww
        if cur:
            lines.append(cur)
        for k, line in enumerate(lines):
            yy = y + k * size * lh
            tsp = []
            for j, (wd, font, wt, fill) in enumerate(line):
                self.used[(font, wt)].update(wd + ' ')
                sep = ' ' if j else ''
                tsp.append(f'<tspan font-family="{STACK[font]}" font-weight="{wt}" fill="{fill}">{escape(sep + wd)}</tspan>')
            a = f' text-anchor="{anchor}"' if anchor != 'start' else ''
            self.add(f'<text x="{x:.1f}" y="{yy:.1f}" font-size="{size}" xml:space="preserve"{a}>{"".join(tsp)}</text>')
        return y + (len(lines) - 1) * size * lh

    def para(self, x, y, s, width, size=17, lh=1.58, font='IN', wt=400, fill=BODY, anchor='start'):
        return self.rich(x, y, [(s, font, wt, fill)], width, size, lh, anchor)

    def hair(self, x1, y1, x2, y2, op=.16, col=BLUE, dash=''):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-opacity="{op}"{d}/>')

    def panel(self, x, y, w, h, op=.16):
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="14" fill="#ffffff" fill-opacity=".025" '
                 f'stroke="{BLUE}" stroke-opacity="{op}"/>')

    def header(self, x, y, num, name, title, width, sub=None):
        """Section opening: a node on a hairline, the numbered label, then the heading."""
        self.add(f'<circle cx="{x + 4}" cy="{y - 4}" r="4" fill="none" stroke="{BLUE}" stroke-width="1.5"/>')
        self.label(x + 18, y, f'{num}  /  {name}')
        lw = measure(f'{num}  /  {name}'.upper(), 'JB', 500, 12.5, 2.2)
        self.hair(x + 30 + lw, y - 4, x + width, y - 4, op=.14)
        size = 34 if self.w > 600 else 28
        for s_try in [size - k for k in range(0, 7)]:
            if measure(title, 'SG', 700, s_try) <= width:
                size = s_try
                break
        y = self.rich(x, y + 50, [(title, 'SG', 700, WHITE)], width, size=size, lh=1.18)
        if sub:
            y = self.para(x, y + 32, sub, width, size=17 if self.w > 600 else 16, fill=MUTED)
        return y

    def save(self, name, h, variant, alt, seed=1, glows=()):
        w, h = self.w, math.ceil(h)
        bg = _background(w, h, variant, seed, glows)
        faces = ''.join(_face(k, chars) for k, chars in sorted(self.used.items()) if chars)
        css = (faces + '@keyframes tw{0%,100%{opacity:var(--o)}50%{opacity:.12}}.tw{animation:tw 4s ease-in-out infinite}'
               '@keyframes pulse{0%,100%{opacity:1}50%{opacity:.3}}.pulse{animation:pulse 2s ease-in-out infinite}'
               '@media (prefers-reduced-motion:reduce){*{animation:none!important}}')
        clip = f' clip-path="url(#card)"' if variant == 'light' else ''
        doc = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" '
               f'aria-label="{escape(alt, {chr(34): "&quot;"})}"><defs><style>{css}</style>{bg[0]}{"".join(self.defs)}</defs>'
               f'<g{clip}>{bg[1]}{"".join(self.parts)}</g></svg>\n')
        bad = [c for c in doc if ord(c) > 127]
        assert not bad, f'{name}: non-ASCII {set(bad)}'
        import xml.dom.minidom
        xml.dom.minidom.parseString(doc)            # refuse to write an invalid file
        suffix = ('' if w > 600 else '-m') + ('-dark' if variant == 'dark' else '-light')
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f'{name}{suffix}.svg').write_text(doc, encoding='utf-8')
        return len(doc)


def _face(key, chars):
    font, wt = key
    sub = subset.Subsetter(subset.Options(flavor='woff2', layout_features=['kern', 'liga', 'tnum'], name_IDs=[]))
    f = TTFont(FONT_DIR / FONT_FILES[key])
    sub.populate(text=''.join(sorted(chars)) + ' ')
    sub.subset(f)
    f.flavor = 'woff2'
    buf = io.BytesIO()
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"@font-face{{font-family:{font};font-weight:{wt};src:url(data:font/woff2;base64,{b64}) format('woff2')}}"


def _background(w, h, variant, seed, glows):
    rnd = random.Random(seed * 7919 + w)
    ex, ey = 40 / w, 44 / h                     # fixed-width soft edges, so content never fades
    defs = (f'<linearGradient id="fx" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="{ex:.4f}" stop-color="#fff"/><stop offset="{1 - ex:.4f}" stop-color="#fff"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="fy" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset="{ey:.4f}" stop-color="#fff"/><stop offset="{1 - ey:.4f}" stop-color="#fff"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
            f'<mask id="mx"><rect width="{w}" height="{h}" fill="url(#fx)"/></mask>'
            f'<mask id="my"><rect width="{w}" height="{h}" fill="url(#fy)"/></mask>')
    stars = ''
    for _ in range(int(w * h / 3200)):
        x, y = rnd.uniform(4, w - 4), rnd.uniform(4, h - 4)
        r = rnd.choice([.55, .7, .8, .9, 1.0, 1.2, 1.5])
        o = rnd.uniform(.2, .7)
        if rnd.random() < .25:
            stars += (f'<circle class="tw" cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#e6efff" style="--o:{o:.2f};opacity:{o:.2f};'
                      f'animation-duration:{rnd.uniform(3, 7):.1f}s;animation-delay:-{rnd.uniform(0, 7):.1f}s"/>')
        else:
            stars += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#e6efff" opacity="{o:.2f}"/>'
    # shooting stars, drawn like the banner's: a fading trail and a bright head, on their own schedule
    defs += ('<linearGradient id="trail" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
             '<stop offset="1" stop-color="#fff" stop-opacity=".9"/></linearGradient>'
             '<filter id="sglow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="1.6"/></filter>')
    for k in range(1 if h < 900 else 2):
        sx, sy = rnd.uniform(.1, .6) * w, rnd.uniform(.05, .45) * h
        ang = rnd.uniform(18, 32)
        dist = rnd.uniform(.3, .45) * w
        dx, dy = dist * math.cos(math.radians(ang)), dist * math.sin(math.radians(ang))
        first, every = rnd.uniform(1.5, 8), rnd.uniform(9, 15)
        sid = f'shoot{k}'
        stars += (f'<g opacity="0"><g transform="rotate({ang:.1f})">'
                  f'<line x1="-110" y1="0" x2="0" y2="0" stroke="url(#trail)" stroke-width="1.6" stroke-linecap="round"/>'
                  f'<circle r="2.2" fill="#fff" filter="url(#sglow)"/><circle r="1.1" fill="#fff"/></g>'
                  f'<animateTransform attributeName="transform" type="translate" values="{sx:.0f} {sy:.0f};{sx + dx:.0f} {sy + dy:.0f}" '
                  f'dur="1.1s" begin="{first:.1f}s;{sid}.end+{every:.1f}s" id="{sid}" fill="freeze"/>'
                  f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.15;.7;1" dur="1.1s" begin="{first:.1f}s;{sid}.end+{every:.1f}s"/></g>')
    if variant == 'light':
        defs += f'<clipPath id="card"><rect width="{w}" height="{h}" rx="22"/></clipPath>'
        body = f'<rect width="{w}" height="{h}" fill="{SPACE}"/>{stars}'
    else:
        body = f'<g mask="url(#mx)"><g mask="url(#my)"><rect width="{w}" height="{h}" fill="{SPACE}"/>{stars}</g></g>'
    return defs, body


def both(builder, name, alt, **kw):
    """Render a section for desktop and phone, dark and light."""
    sizes = []
    for w in (900, 480):
        for variant in ('dark', 'light'):
            c = Canvas(w)
            h = builder(c, **kw)
            sizes.append(c.save(name, h, variant, alt, seed=sum(map(ord, name)), glows=()))
    print(f'{name:22s} {max(sizes) // 1024:3d} KB max')


GLOWS = {}


# ------------------------------------------------------------------------------------------------- sections
def about(c):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner = w - 2 * m
    y = c.header(m, 56, '01', 'About', 'Building intelligent systems, then proving they work.', inner)
    desk = w > 600
    colw = inner * 0.56 if desk else inner
    y0 = y + 46
    yl = c.rich(m, y0, [('I study ', 'IN', 400, BODY), ('Electronics and Computer Engineering', 'IN', 600, WHITE),
                        (' at Thapar Institute of Engineering and Technology. My work sits where ', 'IN', 400, BODY),
                        ('AI/ML, data science and applied research', 'IN', 600, WHITE),
                        (' meet: models that grade spoken English, retrieval systems that cite their sources, and statistics '
                         'that rank AI models fairly.', 'IN', 400, BODY)], colw, size=17)
    yl = c.para(m, yl + 40, 'Most of it starts with a measurement: a validation set that behaves like the real test, a baseline '
                'to beat, and a written record of what failed.', colw, size=17)
    principles = [('01', 'Build the test before trusting the model.'),
                  ('02', 'Try every reasonable answer, then prove which one is better.'),
                  ('03', 'Ship it where people can use it.')]
    if desk:
        px, py, pw = m + colw + 48, y0 - 18, inner - colw - 48
        c.hair(px - 24, py - 8, px - 24, yl + 8, op=.14)
    else:
        px, py, pw = m, yl + 48, inner
    c.label(px, py, 'How I work', fill=MUTED, size=12)
    py += 34
    for k, s in principles:
        c.text(px, py, k, font='JB', wt=500, size=13, fill=BLUE)
        py = c.para(px + 34, py, s, pw - 34, size=16.5, fill=WHITE, wt=500) + 34
    y = max(yl, py - 34) + 52
    c.hair(m, y - 22, w - m, y - 22, op=.12)
    meta = ['ENC  /  2023 to 2027', 'New Delhi, India', 'Open to ML, data and analytics roles']
    if desk:
        x = m
        for s in meta:
            c.label(x, y + 6, s, fill=MUTED, size=11.5)
            x += measure(s.upper(), 'JB', 500, 11.5, 2.2) + 40
        return y + 40
    for k, s in enumerate(meta):
        c.label(m, y + 6 + k * 24, s, fill=MUTED, size=11.5)
    return y + 6 + 2 * 24 + 34


def project(c, num_label, name, status, status_live, line, does, facts, built, links, key, key_unit, header=None):
    """A 'currently building' panel: the project, what it does, its key figure, how it is built, where it lives."""
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = 56
    if header:
        y = c.header(m, y, *header, inner) + 64
    # status line
    if status_live:
        c.add(f'<circle class="pulse" cx="{m + 5}" cy="{y - 4.5}" r="4.5" fill="{GREEN}"/>')
        c.label(m + 20, y, status, fill=GREEN)
    else:
        c.label(m, y, status, fill=GOLD)
    c.label(w - m, y, num_label, fill=FAINT, anchor='end')
    y = c.rich(m, y + 46, [(name, 'SG', 700, WHITE)], inner, size=30, lh=1.15)
    y = c.para(m, y + 34, line, inner if not desk else inner * 0.8, size=17.5, fill=BODY)
    y += 34
    c.hair(m, y, w - m, y, op=.12)
    y += 38
    if desk:
        cw = (inner - 40) / 2
        ly = c.rich(m, y, [(key, 'SG', 700, GOLD)], cw, size=44, lh=1.1)
        ly = c.para(m, ly + 28, key_unit, cw - 20, size=15.5, fill=MUTED)
        ly = c.para(m, ly + 34, does, cw - 20, size=15.5, fill=BODY)
        rx, ry = m + cw + 40, y - 14
        c.hair(rx - 20, y - 22, rx - 20, ly + 6, op=.12)
        for lab, val in facts + [('Built with', built)]:
            c.label(rx, ry, lab, fill=MUTED, size=11.5)
            ry = c.para(rx, ry + 24, val, cw, size=15.5, fill=WHITE if lab != 'Built with' else BODY) + 30
        y = max(ly, ry - 30) + 40
    else:
        y = c.rich(m, y, [(key, 'SG', 700, GOLD)], inner, size=40, lh=1.1)
        y = c.para(m, y + 26, key_unit, inner, size=15.5, fill=MUTED)
        y = c.para(m, y + 32, does, inner, size=15.5, fill=BODY) + 40
        for lab, val in facts + [('Built with', built)]:
            c.label(m, y, lab, fill=MUTED, size=11.5)
            y = c.para(m, y + 24, val, inner, size=15.5, fill=WHITE if lab != 'Built with' else BODY) + 32
        y += 6
    c.hair(m, y - 6, w - m, y - 6, op=.12)
    lx = m
    for k, s in enumerate(links):
        if desk:
            c.text(lx, y + 26, s, font='JB', wt=500, size=13, fill=BLUE_SOFT)
            lx += measure(s, 'JB', 500, 13) + 36
        else:
            c.text(m, y + 26 + k * 24, s, font='JB', wt=500, size=12.5, fill=BLUE_SOFT)
    return y + 26 + (0 if desk else (len(links) - 1) * 24) + 40


def flow(c, x, y, width, stages, mobile):
    """Architecture strip: boxes per stage, parallel boxes stacked, thin connectors. Returns the bottom y."""
    size, pad, bh, gap = 12.5, 12, 30, 10
    if mobile:
        for i, st in enumerate(stages):
            bh_m = len(st) * 22 + 16
            c.add(f'<rect x="{x}" y="{y}" width="{width}" height="{bh_m}" rx="8" fill="#ffffff" fill-opacity=".03" stroke="{BLUE}" stroke-opacity=".3"/>')
            for k, s in enumerate(st):
                c.text(x + 14, y + 26 + k * 22, s, font='JB', wt=500, size=size, fill=BODY if len(st) > 1 else WHITE)
            y += bh_m
            if i < len(stages) - 1:
                c.add(f'<path d="M{x + 20} {y + 2} L{x + 20} {y + 18} M{x + 15} {y + 13} L{x + 20} {y + 18} L{x + 25} {y + 13}" '
                      f'stroke="{BLUE}" stroke-opacity=".6" fill="none" stroke-width="1.3"/>')
                y += 20
        return y
    widths = [max(measure(s, 'JB', 500, size) for s in st) + 2 * pad for st in stages]
    total = sum(widths)
    space = (width - total) / (len(stages) - 1)
    if space < 22:                                    # too tight: shrink type uniformly
        size *= (width - 22 * (len(stages) - 1)) / total
        widths = [max(measure(s, 'JB', 500, size) for s in st) + 2 * pad for st in stages]
        space = (width - sum(widths)) / (len(stages) - 1)
    hmax = max(len(st) for st in stages) * (bh + gap) - gap
    xs, boxes = x, []
    for st, bw in zip(stages, widths):
        sh = len(st) * (bh + gap) - gap
        top = y + (hmax - sh) / 2
        col = []
        for k, s in enumerate(st):
            by = top + k * (bh + gap)
            c.add(f'<rect x="{xs:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh}" rx="7" fill="#ffffff" fill-opacity=".03" '
                  f'stroke="{BLUE}" stroke-opacity=".32"/>')
            c.text(xs + bw / 2, by + bh / 2 + size * .36, s, font='JB', wt=500, size=round(size, 1),
                   fill=WHITE if len(st) == 1 else BODY, anchor='middle')
            col.append((xs, by + bh / 2, xs + bw))
        boxes.append(col)
        xs += bw + space
    for a, b in zip(boxes, boxes[1:]):
        pairs = list(zip(a, b)) if len(a) == len(b) else [(p, q) for p in a for q in b]
        for p, q in pairs:
            x1, y1, x2, y2 = p[2] + 2, p[1], q[0] - 2, q[1]
            mx = (x1 + x2) / 2
            c.add(f'<path d="M{x1:.1f} {y1:.1f} C{mx:.1f} {y1:.1f} {mx:.1f} {y2:.1f} {x2:.1f} {y2:.1f}" stroke="{BLUE}" '
                  f'stroke-opacity=".45" fill="none" stroke-width="1.2"/>')
        for q in {id(q): q for _, q in pairs}.values():
            c.add(f'<circle cx="{q[0] - 2:.1f}" cy="{q[1]:.1f}" r="2.2" fill="{BLUE}"/>')
    return y + hmax


def case(c, idx, tags, title, framing, problem, approach, key, key_unit, tech, stages, links, header=None):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = 56
    if header:
        y = c.header(m, y, *header, inner) + 64
    c.label(m, y, f'Case study {idx}', fill=BLUE)
    c.label(w - m, y, tags, fill=FAINT, anchor='end', size=11.5)
    y = c.rich(m, y + 46, [(title, 'SG', 700, WHITE)], inner, size=30, lh=1.15)
    y = c.para(m, y + 32, framing, inner, size=18, fill=BODY, lh=1.45)
    y += 34
    c.hair(m, y, w - m, y, op=.12)
    y += 36
    if desk:
        c1, c2 = inner * .5 - 20, inner * .5 - 20
        x2 = m + inner * .5 + 20
        c.label(m, y, 'Problem', fill=MUTED, size=11.5)
        ya = c.para(m, y + 28, problem, c1, size=15.5)
        c.label(m, ya + 44, 'Approach', fill=MUTED, size=11.5)
        yb = ya + 72
        for s in approach:
            c.add(f'<circle cx="{m + 3}" cy="{yb - 5}" r="2.2" fill="{BLUE}"/>')
            yb = c.para(m + 16, yb, s, c1 - 16, size=15.5) + 30
        c.hair(x2 - 20, y - 12, x2 - 20, yb - 20, op=.12)
        c.label(x2, y, 'Result', fill=MUTED, size=11.5)
        yr = c.rich(x2, y + 52, [(key, 'SG', 700, GOLD)], c2, size=48, lh=1.05)
        yr = c.para(x2, yr + 30, key_unit, c2, size=15.5, fill=WHITE, wt=500)
        yr = c.para(x2, yr + 34, tech, c2, size=13, font='JB', wt=500, fill=MUTED, lh=1.7)
        y = max(yb - 30, yr) + 48
    else:
        c.label(m, y, 'Problem', fill=MUTED, size=11.5)
        y = c.para(m, y + 28, problem, inner, size=15.5) + 44
        c.label(m, y, 'Approach', fill=MUTED, size=11.5)
        y += 28
        for s in approach:
            c.add(f'<circle cx="{m + 3}" cy="{y - 5}" r="2.2" fill="{BLUE}"/>')
            y = c.para(m + 16, y, s, inner - 16, size=15.5) + 30
        c.label(m, y + 6, 'Result', fill=MUTED, size=11.5)
        y = c.rich(m, y + 56, [(key, 'SG', 700, GOLD)], inner, size=44, lh=1.05)
        y = c.para(m, y + 28, key_unit, inner, size=15.5, fill=WHITE, wt=500)
        y = c.para(m, y + 32, tech, inner, size=12.5, font='JB', wt=500, fill=MUTED, lh=1.7) + 44
    c.label(m, y, 'Architecture', fill=MUTED, size=11.5)
    y = flow(c, m, y + 22, inner, stages, not desk) + 40
    c.hair(m, y - 6, w - m, y - 6, op=.12)
    for k, s in enumerate(links):
        c.text(m, y + 26 + k * 24, s, font='JB', wt=500, size=13, fill=BLUE_SOFT)
    return y + 26 + (len(links) - 1) * 24 + 40


def chart(c, x, y, w, h, values, labels, lower_better, delay, fmt):
    lo, hi = min(values), max(values)
    pad = (hi - lo) * .2
    lo, hi = lo - pad, hi + pad
    ticks = [lo + (hi - lo) * k / 3 for k in range(4)]
    pw = w - 54
    px0 = x + 54
    for t in ticks:
        ty = y + h - (t - lo) / (hi - lo) * h
        c.hair(px0, ty, x + w, ty, op=.09)
        c.text(x + 44, ty + 4, fmt.format(t), font='JB', wt=500, size=11, fill=FAINT, anchor='end')
    pts = [(px0 + 8 + i * (pw - 16) / (len(values) - 1), y + h - (v - lo) / (hi - lo) * h) for i, v in enumerate(values)]
    d = 'M' + ' L'.join(f'{a:.1f} {b:.1f}' for a, b in pts)
    gid = c.uid('ar')
    c.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BLUE}" stop-opacity=".18"/>'
                  f'<stop offset="1" stop-color="{BLUE}" stop-opacity="0"/></linearGradient>')
    c.add(f'<path d="{d} L{pts[-1][0]:.1f} {y + h} L{pts[0][0]:.1f} {y + h} Z" fill="url(#{gid})" opacity="0">'
          f'<set attributeName="opacity" to="1" begin="{delay + 2:.1f}s" fill="freeze"/></path>')
    c.add(f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="2.2" stroke-linejoin="round" pathLength="1" '
          f'stroke-dasharray="1" stroke-dashoffset="1"><animate attributeName="stroke-dashoffset" from="1" to="0" '
          f'begin="{delay:.1f}s" dur="2s" fill="freeze" calcMode="spline" keySplines=".4 0 .2 1" keyTimes="0;1"/></path>')
    for i, ((a, b), lab) in enumerate(zip(pts, labels)):
        last = i == len(pts) - 1
        t = delay + 2 * i / (len(pts) - 1)
        c.add(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{5 if last else 3.2}" fill="{GOLD if last else BLUE}" stroke="{SPACE}" '
              f'stroke-width="2" opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></circle>')
        c.hair(a, y + h, a, y + h + 5, op=.35)
        if lab:
            ly = y + h + 20 + (i % 2) * 15
            c.text(a, ly, lab, font='JB', wt=500, size=10.5, fill=MUTED if not last else GOLD, anchor='middle')
    c.hair(px0, y + h, x + w, y + h, op=.25)
    return pts


def kaggle(c):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = c.header(m, 56, '04', 'Kaggle and research', 'Research, measured in the open.', inner,
                 sub='Public leaderboards are unforgiving: every idea below was scored by someone else\'s test set.')
    y += 60
    panels = [
        dict(name='Enveda CASMI 2026', task='Naming unknown molecules from their mass spectra',
             values=[0.150, 0.176, 0.221, 0.245, 0.256, 0.272], fmt='{:.2f}', lower=False,
             labels=['cosine', 'fingerprint', 'prior', 'fragments', 'analogs', 'GPU model'],
             key='+81%', key_unit='better at naming the molecule, with a pipeline built from scratch',
             axis='Public score, MRR@25 (higher is better)  /  0.150 to 0.272'),
        dict(name='SHL Hiring Assessment 2026', task='Grading spoken English the way a trained examiner does',
             values=[0.3463, 0.3454, 0.3350, 0.3262, 0.3241, 0.3207, 0.3178], fmt='{:.3f}', lower=True,
             labels=['first blend', '', 'crops', 'bias fix', '', 'audio LLM', 'text model'],
             key='8%', key_unit='less error, version after version',
             axis='Public score, RMSE-based (lower is better)  /  0.3463 to 0.3178'),
    ]
    cols = 2 if desk else 1
    pw = (inner - 48) / 2 if desk else inner
    ybase = y
    for k, p in enumerate(panels):
        px = m + (k % cols) * (pw + 48)
        py = ybase if desk else y
        c.label(px, py, 'Kaggle', fill=BLUE, size=11.5)
        yy = c.rich(px, py + 34, [(p['name'], 'SG', 700, WHITE)], pw, size=21, lh=1.2)
        yy = c.para(px, yy + 26, p['task'], pw, size=15, fill=MUTED)
        chart(c, px, yy + 30, pw, 150, p['values'], p['labels'], p['lower'], .6 + .5 * k, p['fmt'])
        yy += 30 + 150 + 62
        c.text(px, yy, p['axis'], font='JB', wt=500, size=10.5, fill=FAINT)
        yy = c.rich(px, yy + 50, [(p['key'], 'SG', 700, GOLD)], pw, size=38, lh=1.1)
        yy = c.para(px, yy + 26, p['key_unit'], pw, size=15.5, fill=WHITE, wt=500)
        y = yy + 56
        if desk and k == 0:
            c.hair(m + pw + 24, ybase - 12, m + pw + 24, yy + 4, op=.12)
    c.hair(m, y - 16, w - m, y - 16, op=.12)
    y += 24
    c.label(m, y, 'Kaggle  /  Name That LLM', fill=BLUE, size=11.5)
    y = c.rich(m, y + 34, [('Which of 18 AI models wrote this text?', 'SG', 700, WHITE)], inner, size=21, lh=1.2)
    y = c.para(m, y + 26, 'Regrouping passages by the prompt they answer, then using each model once per prompt, lifts the same '
               'classifier far above guessing. Balanced accuracy, prompt-grouped cross-validation.', inner, size=15, fill=MUTED)
    y += 40
    bars = [('Random guess', 1 / 18, FAINT), ('Classifier alone', .342, BLUE), ('With prompt grouping', .433, GOLD)]
    lab_w = 190 if desk else inner
    bw = inner - lab_w - 70 if desk else inner - 60
    for i, (lab, v, col) in enumerate(bars):
        if desk:
            c.text(m, y + 12, lab, font='IN', wt=500, size=15, fill=WHITE if col == GOLD else BODY)
            bx, by = m + lab_w, y
        else:
            c.text(m, y + 12, lab, font='IN', wt=500, size=14.5, fill=WHITE if col == GOLD else BODY)
            bx, by = m, y + 24
        c.add(f'<rect x="{bx}" y="{by}" width="{bw}" height="14" rx="3" fill="#ffffff" fill-opacity=".04"/>')
        c.add(f'<rect x="{bx}" y="{by}" width="0" height="14" rx="3" fill="{col}" fill-opacity="{1 if col != FAINT else .7}">'
              f'<animate attributeName="width" from="0" to="{bw * v / .5:.1f}" begin="{1.2 + i * .25:.2f}s" dur="1.2s" fill="freeze" '
              f'calcMode="spline" keySplines=".2 .7 .2 1" keyTimes="0;1"/></rect>')
        c.text(bx + bw + 14, by + 12, f'{v:.1%}', font='JB', wt=500, size=13, fill=GOLD if col == GOLD else MUTED)
        y += 40 if desk else 62
    y = c.rich(m, y + 30, [('7.8x', 'SG', 700, GOLD), (' better than chance', 'IN', 500, WHITE)], inner, size=26, lh=1.2)
    y += 40
    c.hair(m, y - 6, w - m, y - 6, op=.12)
    links = ['github.com/Techy-A/Kaggle', 'kaggle.com/aryanawasthiteykik']
    for k, s in enumerate(links):
        if desk:
            c.text(m + k * (measure(links[0], 'JB', 500, 13) + 36), y + 26, s, font='JB', wt=500, size=13, fill=BLUE_SOFT)
        else:
            c.text(m, y + 26 + k * 24, s, font='JB', wt=500, size=12.5, fill=BLUE_SOFT)
    return y + 26 + (0 if desk else 24) + 40


def experience(c):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = c.header(m, 56, '05', 'Experience', 'Where I have worked.', inner) + 64
    roles = [
        dict(when='Jun to Jul 2026', role='AI Research Intern, Data and Model Evaluation', org='Appy Pie (Pixazo), Noida',
             figures=[('15', 'AI models ranked'), ('1,050', 'match-ups judged'), ('3', 'broken scores caught pre-launch')],
             items=[('Model leaderboard. ', 'A statistical evaluation system using Elo, Bradley-Terry MLE and bootstrap confidence '
                     'intervals over 1,050 match-ups across 15 models. It caught three broken scoring signals and a leaderboard '
                     'discrepancy before launch.'),
                    ('Cost analytics. ', 'A 22-panel React dashboard with live per-model cost, an Elo-per-dollar ranking and a '
                     'quality-versus-cost Pareto frontier, now the team\'s reference for model purchasing.'),
                    ('API forensics. ', 'Probed more than six production model endpoints, documented hidden behaviour such as a '
                     '14-image input limit, and corrected the public API reference.'),
                    ('Docs audit. ', 'Audited the 73-model catalog across image, video, audio and 3D, surfacing a rendering bug on '
                     'every model page and fixing pricing inconsistencies.'),
                    ('Process. ', 'Replaced manual reporting with an automated cost pipeline covering 15+ models across 6 modalities.')]),
        dict(when='Aug 2023 to Jul 2024', role='Low Voltage Systems, Team Fateh', org='Extracurricular team',
             figures=[],
             items=[('Sensor integration. ', 'Built an MPU-6050 gyroscope system that generates driver indications for direction, '
                     'speed and temperature-based signals.'),
                    ('Hardware. ', 'Hands-on PCB design, component-level understanding and system-level debugging.')]),
    ]
    tx = m + 8                                   # timeline spine
    cx = m + (48 if desk else 32)
    cwid = w - m - cx
    for i, r in enumerate(roles):
        top = y
        c.add(f'<circle cx="{tx}" cy="{y - 5}" r="6" fill="{SPACE}" stroke="{GOLD if i == 0 else BLUE}" stroke-width="2"/>')
        c.label(cx, y, r['when'], fill=GOLD if i == 0 else BLUE)
        y = c.rich(cx, y + 40, [(r['role'], 'SG', 700, WHITE)], cwid, size=23 if desk else 21, lh=1.2)
        y = c.para(cx, y + 28, r['org'], cwid, size=16, fill=MUTED) + 44
        if r['figures']:
            fx = cx
            for k, (n, lab) in enumerate(r['figures']):
                if desk:
                    c.text(fx, y + 4, n, font='SG', wt=700, size=32, fill=WHITE)
                    c.text(fx, y + 30, lab, font='IN', wt=500, size=14, fill=MUTED)
                    fx += max(measure(n, 'SG', 700, 32), measure(lab, 'IN', 500, 14)) + 48
                else:
                    c.text(cx, y + 4 + k * 58, n, font='SG', wt=700, size=28, fill=WHITE)
                    c.text(cx, y + 28 + k * 58, lab, font='IN', wt=500, size=14, fill=MUTED)
            y += (30 if desk else 28 + 2 * 58) + 44
        for lead, rest in r['items']:
            y = c.rich(cx, y, [(lead, 'IN', 600, WHITE), (rest, 'IN', 400, BODY)], cwid, size=15.5, lh=1.6) + 34
        y += 30
        c.add(f'<line x1="{tx}" y1="{top + 4}" x2="{tx}" y2="{y - 50 if i == len(roles) - 1 else y - 12}" stroke="{BLUE}" '
              f'stroke-opacity=".28" stroke-width="1.5"/>')
    return y - 20


def arsenal(c):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = c.header(m, 56, '06', 'Technical arsenal', 'Tools I reach for, and what for.', inner) + 64
    groups = [
        ('Programming and data', 'Python, C++, JavaScript, SQL, PostgreSQL, MongoDB, BigQuery, pandas, NumPy'),
        ('Machine learning', 'PyTorch, TensorFlow and Keras, scikit-learn, XGBoost, LightGBM, speech models (Whisper, WavLM), DeBERTa, BiLSTM'),
        ('Generative AI', 'Hugging Face, LangChain, RAG with FAISS and BM25, QLoRA and PEFT, audio LLMs (Voxtral), tool-calling agents, MCP, Ollama'),
        ('Analytics and visualisation', 'Elo and Bradley-Terry ratings, bootstrap intervals, hypothesis testing, Power BI, Matplotlib, '
         'Seaborn, Google Analytics, Mixpanel'),
        ('Development tools', 'Git, GitHub Actions, Docker, Kubernetes, AWS, FastAPI, Flask, Django, Streamlit, React, Jupyter, ESP32'),
    ]
    if desk:
        colw, gapx = (inner - 2 * 40) / 3, 40
        rows = [groups[:3], groups[3:]]
        for r, row in enumerate(rows):
            ytop, ybot = y, y
            for k, (name, items) in enumerate(row):
                gx = m + k * (colw + gapx) if r == 0 else m + k * ((inner - gapx) / 2 + gapx)
                gw = colw if r == 0 else (inner - gapx) / 2
                c.hair(gx, ytop - 30, gx + gw, ytop - 30, op=.22)
                c.add(f'<rect x="{gx}" y="{ytop - 31.5}" width="22" height="3" fill="{BLUE}"/>')
                yy = c.rich(gx, ytop, [(name, 'SG', 700, WHITE)], gw, size=19, lh=1.2)
                yy = c.para(gx, yy + 30, items, gw, size=15, fill=BODY, lh=1.65)
                ybot = max(ybot, yy)
            y = ybot + 80
        return y - 40
    for name, items in groups:
        c.hair(m, y - 30, w - m, y - 30, op=.22)
        c.add(f'<rect x="{m}" y="{y - 31.5}" width="22" height="3" fill="{BLUE}"/>')
        y = c.rich(m, y, [(name, 'SG', 700, WHITE)], inner, size=19, lh=1.2)
        y = c.para(m, y + 30, items, inner, size=15, fill=BODY, lh=1.65) + 74
    return y - 34


def journey(c):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = c.header(m, 56, '07', 'Journey', 'From circuits to research.', inner) + 70
    stops = [('2023', ['Started ENC at Thapar', 'Team Fateh: sensors and PCBs']),
             ('2024', ['Stock direction with', 'ML and BiLSTM']),
             ('2025', ['Classic ML foundations', 'CollegeBot: grounded RAG']),
             ('2026', ['AI Research Intern at Appy Pie', 'Three Kaggle competitions', 'INTUITY and CollegeBot live',
                       'SAAANS capstone']),
             ('2027', ['Graduating, B.E. ENC'])]
    now = '2026'
    if desk:
        ay = y + 40
        xs = [m + 40 + i * (inner - 80) / (len(stops) - 1) for i in range(len(stops))]
        # a gentle orbital arc through the years
        d = f'M{m} {ay + 26} Q{w / 2} {ay - 54} {w - m} {ay + 26}'
        c.add(f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-opacity=".14" stroke-width="1.5"/>')
        c.add(f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="1.8" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">'
              f'<animate attributeName="stroke-dashoffset" from="1" to="0" begin=".3s" dur="2.6s" fill="freeze"/></path>')
        def arc_y(x):
            t = (x - m) / (w - 2 * m)
            return (1 - t) ** 2 * (ay + 26) + 2 * (1 - t) * t * (ay - 54) + t ** 2 * (ay + 26)
        bottom = ay
        for x, (yr, lines) in zip(xs, stops):
            py = arc_y(x)
            t = .3 + 2.6 * (x - m) / (w - 2 * m)
            hl = yr == now
            c.add(f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
                  f'<circle cx="{x:.1f}" cy="{py:.1f}" r="{7 if hl else 5.5}" fill="{SPACE}" stroke="{GOLD if hl else BLUE}" stroke-width="2"/></g>')
            if hl:
                c.add(f'<circle cx="{x:.1f}" cy="{py:.1f}" r="7" fill="none" stroke="{GOLD}" stroke-width="1.5" opacity="0">'
                      f'<animate attributeName="r" values="7;20" dur="2.4s" begin="{t:.2f}s" repeatCount="indefinite"/>'
                      f'<animate attributeName="opacity" values=".7;0" dur="2.4s" begin="{t:.2f}s" repeatCount="indefinite"/></circle>')
            c.text(x, py - 22, yr, font='SG', wt=700, size=19, fill=GOLD if hl else WHITE, anchor='middle')
            colw = (inner - 80) / (len(stops) - 1) - 18
            ly = ay + 74
            for k, s in enumerate(lines):
                ly = c.para(x, ly, s, colw, size=14, lh=1.32, fill=WHITE if k == 0 else BODY, wt=500 if k == 0 else 400,
                            anchor='middle') + 32
            bottom = max(bottom, ly - 32)
        return bottom + 56
    tx = m + 8
    top = y
    for yr, lines in stops:
        hl = yr == now
        c.add(f'<circle cx="{tx}" cy="{y - 6}" r="{7 if hl else 5.5}" fill="{SPACE}" stroke="{GOLD if hl else BLUE}" stroke-width="2"/>')
        c.text(m + 32, y, yr, font='SG', wt=700, size=19, fill=GOLD if hl else WHITE)
        for k, s in enumerate(lines):
            c.text(m + 32, y + 28 + k * 22, s, font='IN', wt=400, size=14.5, fill=WHITE if k == 0 else BODY)
        y += 28 + len(lines) * 22 + 30
    c.add(f'<line x1="{tx}" y1="{top + 2}" x2="{tx}" y2="{y - 30 - 22 * len(stops[-1][1]) - 4}" stroke="{BLUE}" stroke-opacity=".28" stroke-width="1.5"/>')
    return y - 10


def connect(c):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = c.header(m, 56, '08', 'Connect', "Let's build something.", inner,
                 sub='Open to ML, data and analytics internships and new-grad roles.') + 54
    links = [('GitHub', 'github.com/Techy-A'), ('LinkedIn', 'linkedin.com/in/aryan--awasthi'),
             ('Kaggle', 'kaggle.com/aryanawasthiteykik'), ('Email', 'aryanawasthi017@gmail.com')]
    if desk:
        colw = inner / 2
        for i, (lab, val) in enumerate(links):
            lx, ly = m + (i % 2) * colw, y + (i // 2) * 70
            c.label(lx, ly, lab, fill=MUTED, size=11.5)
            c.text(lx, ly + 28, val, font='JB', wt=500, size=15, fill=BLUE_SOFT)
        y += 2 * 70 + 30
    else:
        for lab, val in links:
            c.label(m, y, lab, fill=MUTED, size=11.5)
            c.text(m, y + 26, val, font='JB', wt=500, size=14, fill=BLUE_SOFT)
            y += 64
        y += 10
    # the Moon's surface on the horizon: grey, airless (no blue), lit from above, cratered
    h = y + 190
    R = w * 1.45
    cx, cy = w / 2, h - 118 + R                  # horizon peaks 118 px above the bottom edge
    sid, cid = c.uid('moon'), c.uid('mclip')
    c.defs.append(f'<linearGradient id="{sid}" x1="0" y1="0" x2="0" y2="{h}" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="{(h - 122) / h:.3f}" stop-color="#9a9ca1"/><stop offset="{(h - 96) / h:.3f}" stop-color="#5d6065"/>'
                  f'<stop offset="1" stop-color="#1d1e21"/></linearGradient>'
                  f'<clipPath id="{cid}"><circle cx="{cx:.0f}" cy="{cy:.0f}" r="{R:.0f}"/></clipPath>')
    rnd = random.Random(42 + w)
    craters, specks = '', ''
    for _ in range(int(w / 14)):
        x = rnd.uniform(0, w)
        top = cy - math.sqrt(max(R * R - (x - cx) ** 2, 0))
        if top > h:
            continue
        yy = rnd.uniform(top + 6, h)
        depth = (yy - top) / max(h - top, 1)          # 0 at the horizon, 1 at the bottom edge
        rx = rnd.uniform(4, 10) + depth * rnd.uniform(8, 34)
        ry = rx * (0.18 + 0.32 * depth)              # foreshortened near the horizon
        # sunlight from above: the bowl is shadowed, its lower (far-facing) rim catches the light
        craters += (f'<ellipse cx="{x:.1f}" cy="{yy + ry * .18:.1f}" rx="{rx * 1.06:.1f}" ry="{ry * 1.1:.1f}" fill="#c4c7cd" fill-opacity=".14"/>'
                    f'<ellipse cx="{x:.1f}" cy="{yy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#111214" fill-opacity=".42"/>'
                    f'<ellipse cx="{x:.1f}" cy="{yy + ry * .3:.1f}" rx="{rx * .78:.1f}" ry="{ry * .62:.1f}" fill="#2a2c30" fill-opacity=".35"/>')
    for _ in range(5):                                  # a few darker plains (maria) for texture
        x = rnd.uniform(.1 * w, .9 * w)
        top = cy - math.sqrt(max(R * R - (x - cx) ** 2, 0))
        yy = rnd.uniform(top + 8, top + 40)
        craters = (f'<ellipse cx="{x:.1f}" cy="{yy:.1f}" rx="{rnd.uniform(60, 150):.1f}" ry="{rnd.uniform(8, 16):.1f}" '
                   f'fill="#2c2e32" fill-opacity=".35"/>') + craters
    for _ in range(int(w / 3)):
        x = rnd.uniform(0, w)
        top = cy - math.sqrt(max(R * R - (x - cx) ** 2, 0))
        if top > h:
            continue
        yy = rnd.uniform(top + 2, h)
        specks += f'<circle cx="{x:.1f}" cy="{yy:.1f}" r="{rnd.uniform(.4, 1.1):.1f}" fill="#d7dae0" opacity="{rnd.uniform(.08, .3):.2f}"/>'
    c.add(f'<g mask="url(#mx)"><g mask="url(#my)">'
          f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{R:.0f}" fill="url(#{sid})"/>'
          f'<g clip-path="url(#{cid})">{craters}{specks}</g>'
          f'<circle cx="{cx:.0f}" cy="{cy:.0f}" r="{R:.0f}" fill="none" stroke="#eef0f3" stroke-opacity=".35" stroke-width="1"/></g></g>')
    return h


# ------------------------------------------------------------------------------------------------- content
INTUITY = dict(num_label='Project 01', name='INTUITY', status='Live on Hugging Face Spaces', status_live=True,
               line='Speak for a minute and get a grammar score from 0 to 5, the way a trained examiner would grade it.',
               does='Whisper with a verbatim prompt keeps the mistakes, WavLM hears how it was said, and two ridge models are '
                    'blended into a score with its rubric band. It also includes a voice practice partner and a spoken-interview coach.',
               facts=[('Agreement with human raters', 'Pearson r 0.90 and RMSE 0.55, cross-validated on 769 clips')],
               built='Whisper, WavLM-base-plus, ridge regression, Hugging Face Spaces',
               links=['huggingface.co/spaces/Teykik/intuity'],
               key='Seconds', key_unit='on an ordinary CPU, where the research model behind it needs hours on a GPU',
               header=('02', 'Currently building', 'Two systems people can use today.'))
COLLEGEBOT = dict(num_label='Project 02', name='CollegeBot', status='Live on Streamlit', status_live=True,
                  line='Ask about Thapar Institute: admissions, fees, hostels, placements. Every answer cites its source, or says it does not know.',
                  does='Hybrid search (dense FAISS plus BM25, fused by reciprocal rank fusion) finds the passages, the model answers only '
                       'from them, and five safety layers stop injections and harmful requests before retrieval.',
                  facts=[('Measured', 'The right fact reaches the model 88.6% of the time, up from 77.1%; 0 of 3 attacks answered')],
                  built='FAISS, BM25, sentence-transformers, Groq, Streamlit, 161 offline tests',
                  links=['collegebot-thapar.streamlit.app', 'github.com/Techy-A/collegebot-rag'],
                  key='2,210', key_unit='passages from 27 documents, searched for every question, each answer with its page cited')

CASES = [
    dict(name='case-grammar', idx='01', tags='Speech  /  Kaggle', title='Spoken grammar scoring',
         framing='A model that hears the grammar mistakes speech recognisers are built to hide.',
         problem='Grade 45 to 60 seconds of spontaneous English from 0 to 5, the way a trained rater would. Speech recognisers '
                 'quietly fix errors such as "he don\'t", which erases exactly what has to be scored.',
         approach=['Whisper with a verbatim prompt keeps the spoken errors in the transcript',
                   'Speech encoders and the Voxtral audio LLM judge how it was said',
                   'Speaker-grouped folds and test-length crops keep validation honest',
                   'A non-negative blend combines all three readings'],
         key='0.5 points', key_unit='typical error against trained human raters, on a 0 to 5 scale',
         tech='Out-of-fold RMSE 0.500  /  Pearson r 0.915  /  public score 0.3463 to 0.3178',
         stages=[['audio clip'], ['Whisper, verbatim', 'WavLM + Whisper encoder', 'Voxtral-Mini-3B'],
                 ['DeBERTa-v3-large', 'ridge and SVR', 'attention pooling'], ['non-negative blend'], ['score 0 to 5']],
         links=['github.com/Techy-A/shl-grammar-scoring'],
         header=('03', 'Featured work', 'Case studies.')),
    dict(name='case-arena', idx='02', tags='Evaluation', title='Text-to-image arena',
         framing='Fair rankings for AI image generators, run on your own machine.',
         problem='Rank images from text-to-image models fairly. An image should only ever be compared with images made from '
                 'the same prompt, and the judging should not depend on a single scorer.',
         approach=['Round-robin matches inside each prompt group',
                   'Five independent judges: PickScore, HPSv2, ImageReward, VQAScore and a VLM judge',
                   'Elo and Bradley-Terry MLE turn wins into ratings',
                   'Runs locally on Apple Silicon or CUDA, at zero API cost'],
         key='5x fewer', key_unit='matches for 50 images: 225 instead of 1,225, every one like for like',
         tech='Elo + Bradley-Terry MLE  /  weighted 5-judge ensemble  /  resumable runs',
         stages=[['prompt group'], ['round-robin pairs'], ['PickScore', 'HPSv2', 'ImageReward', 'VQAScore', 'VLM judge'],
                 ['Elo + Bradley-Terry'], ['ranking']],
         links=['github.com/Techy-A/IMAGE-LLP-VISION']),
    dict(name='case-reporter', idx='03', tags='RAG  /  in progress', title='Reporter',
         framing='An HR assistant that never invents a number.',
         problem='A free, self-hosted HR assistant for Indian organisations: book interviews over WhatsApp or Telegram, and '
                 'answer employee questions in English or Hinglish from HR\'s own policies.',
         approach=['The safest step runs first: sensitive topics such as POSH go straight to a person',
                   'HR\'s own FAQ answers come next, word for word',
                   'Leave balances come from code, never from a model',
                   'Any AI answer must cite real policy sections, and every number must appear in the cited text'],
         key='Rs 0', key_unit='to run, and the data never leaves your own server',
         tech='81 backend tests  /  tool-calling agent  /  MCP server  /  optional local model via Ollama',
         stages=[['question'], ['sensitive topic?', 'HR FAQ match?', 'leave balance?'], ['AI agent + citation check'],
                 ['cited answer, or Ask HR']],
         links=['github.com/Techy-A/Reporter']),
    dict(name='case-saaans', idx='04', tags='IoT  /  capstone', title='SAAANS',
         framing='The air in your room, measured and forecast. Capstone, Department of ECE, Thapar, 2026.',
         problem='Outdoor air-quality stations can be kilometres away, and indoor air behaves differently. Low-cost sensors drift '
                 'and over-read in humid air, so the system has to be honest about its uncertainty.',
         approach=['Three sensors on an ESP32: particulates, climate and gas',
                   'A live dashboard that refreshes about every 10 seconds',
                   'An AQI that keeps counting past 500',
                   'A 30-minute PM2.5 forecast, shown only when it beats a naive baseline'],
         key='1,224', key_unit='micrograms of PM2.5 per cubic metre caught on Diwali night, 2.4x past where the AQI scale stops',
         tech='Forecast 15.3% better than the baseline  /  R2 0.951  /  retrained every night',
         stages=[['PM sensor', 'BME280', 'MQ-135'], ['ESP32'], ['Flask dashboard'], ['beats baseline?'], ['AQI + 30-min forecast']],
         links=['github.com/Techy-A/SAAANS']),
]


def build():
    both(about, 'about', 'About: Aryan Awasthi studies Electronics and Computer Engineering at Thapar Institute of Engineering and '
         'Technology and works across AI/ML, data science and applied research. How I work: build the test before trusting the '
         'model, try every reasonable answer then prove which one is better, ship it where people can use it.')
    both(lambda c: project(c, **INTUITY), 'build-intuity', 'Currently building, INTUITY, live on Hugging Face Spaces: speak for a '
         'minute and get a grammar score from 0 to 5 in seconds on an ordinary CPU. Pearson r 0.90 and RMSE 0.55 against human raters.')
    both(lambda c: project(c, **COLLEGEBOT), 'build-collegebot', 'Currently building, CollegeBot, live on Streamlit: answers '
         'questions about Thapar Institute from 27 documents with cited sources. The right fact reaches the model 88.6% of the time.')
    for cs in CASES:
        kw = {k: v for k, v in cs.items() if k != 'name'}
        both(lambda c, kw=kw: case(c, **kw), cs['name'],
             f'Case study {cs["idx"]}, {cs["title"]}: {cs["framing"]} Result: {cs["key"]} {cs["key_unit"]}.')
    both(kaggle, 'kaggle', 'Kaggle and research. Enveda CASMI 2026: 81 percent better at naming unknown molecules, public score '
         '0.150 to 0.272. SHL Hiring Assessment 2026: 8 percent less error, public score 0.3463 to 0.3178. Name That LLM: '
         'balanced accuracy 43.3 percent against 5.6 percent for guessing, 7.8 times better than chance.')
    both(experience, 'experience', 'Experience. AI Research Intern, Data and Model Evaluation, Appy Pie (Pixazo), June to July '
         '2026: 15 AI models ranked over 1,050 match-ups, 3 broken scoring signals caught before launch, a 22-panel cost '
         'dashboard, API forensics, a 73-model docs audit. Low Voltage Systems, Team Fateh, August 2023 to July 2024.')
    both(arsenal, 'arsenal', 'Technical arsenal: programming and data, machine learning, generative AI, analytics and '
         'visualisation, development tools.')
    both(journey, 'journey', 'Journey: 2023 started ENC at Thapar and Team Fateh; 2024 stock direction with ML and BiLSTM; 2025 '
         'classic ML foundations and CollegeBot; 2026 AI Research Intern at Appy Pie, Kaggle, INTUITY and CollegeBot live, '
         'SAAANS capstone; 2027 graduating.')
    both(connect, 'connect', 'Connect: GitHub Techy-A, LinkedIn aryan--awasthi, Kaggle aryanawasthiteykik, email '
         'aryanawasthi017@gmail.com.')


if __name__ == '__main__':
    build()
