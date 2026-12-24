"""Draws the animated cards of the profile README into assets/readme/.

Every image is a self-contained SVG: no fonts, scripts or images are loaded from anywhere else, so GitHub
shows them exactly as drawn. Run it again after changing any text below:

  python scripts/readme_art.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[1] / 'assets' / 'readme'

SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', SFMono-Regular, Consolas, 'Liberation Mono', Menlo, monospace"
ACCENT, ACCENT2, GOLD, GREEN = '#6db8ec', '#9fd3f5', '#f2b84b', '#3fb950'
TEXT, MUTED, DIM = '#ffffff', '#a9c7e4', '#6f8aa6'

BASE_CSS = (
    ".s{font-family:" + SANS + "}.m{font-family:" + MONO + "}"
    "@keyframes up{from{opacity:0;transform:translateY(12px)}to{opacity:1;transform:none}}"
    "@keyframes fade{from{opacity:0}to{opacity:1}}"
    "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.25}}"
    ".up{animation:up .9s cubic-bezier(.2,.7,.2,1) both}"
    ".fade{animation:fade 1s ease both}"
    ".pulse{animation:pulse 1.6s ease-in-out infinite}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def x(s):
    return escape(str(s), {'"': '&quot;'})


def text_w(s, size, mono=False):
    """Rough rendered width, used only for layout."""
    return len(s) * size * (0.6 if mono else 0.55)


def wrap(s, max_chars):
    lines, cur = [], ''
    for word in s.split():
        if len(cur) + len(word) + (1 if cur else 0) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = f'{cur} {word}' if cur else word
    return lines + ([cur] if cur else [])


def frame(w, h, uid, sweep=True):
    """Dark rounded card with a soft gradient and a highlight that travels around the border."""
    per = 2 * (w + h - 4)
    defs = (f'<linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#0d1a2e"/><stop offset="1" stop-color="#05080f"/></linearGradient>'
            f'<radialGradient id="gl{uid}" cx=".15" cy="0" r=".9">'
            f'<stop offset="0" stop-color="{ACCENT}" stop-opacity=".16"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient>')
    body = (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="url(#bg{uid})"/>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="url(#gl{uid})"/>'
            f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="none" stroke="{ACCENT}" stroke-opacity=".22"/>')
    if sweep:
        body += (f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="18" fill="none" stroke="{ACCENT2}" stroke-width="1.6" '
                 f'stroke-linecap="round" stroke-dasharray="{per*0.12:.0f} {per*0.88:.0f}" opacity=".85">'
                 f'<animate attributeName="stroke-dashoffset" from="0" to="{-per:.0f}" dur="9s" repeatCount="indefinite"/></rect>')
    return defs, body


def svg(w, h, label, defs, body, css=''):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{x(label)}"><defs>{defs}<style>{BASE_CSS}{css}</style></defs>{body}</svg>\n')


def save(name, content):
    OUT.mkdir(parents=True, exist_ok=True)
    bad = [c for c in content if ord(c) > 127]
    assert not bad, f'{name}: non-ASCII characters {set(bad)}'
    (OUT / name).write_text(content, encoding='utf-8')
    print(f'{name:28s} {len(content) // 1024:3d} KB')


# ---------------------------------------------------------------- about: a terminal that types itself
def about():
    w, rows = 880, [
        ('cmd', 'whoami'),
        ('out', 'Aryan Awasthi, ENC @ Thapar Institute of Engineering and Technology (2023 to 2027)'),
        ('cmd', 'cat focus.txt'),
        ('out', 'speech and audio ML / RAG / model evaluation / data analytics'),
        ('cmd', 'ls ./live'),
        ('out', 'INTUITY (Hugging Face) / CollegeBot (Streamlit)'),
        ('cmd', 'cat motto.txt'),
        ('gold', '"I try every reasonable answer, then prove which one is better."'),
    ]
    step, top = 29, 74
    h = top + step * len(rows) + 34
    defs, body = frame(w, h, 'a', sweep=False)
    body += ''.join(f'<circle cx="{26 + i * 20}" cy="24" r="6" fill="{c}"/>' for i, c in enumerate(['#ff5f57', '#febc2e', '#28c840']))
    body += f'<text x="{w/2}" y="29" text-anchor="middle" class="m" font-size="12" fill="{DIM}">aryan@thapar: ~</text>'
    body += f'<line x1="1" y1="46" x2="{w-1}" y2="46" stroke="{ACCENT}" stroke-opacity=".15"/>'
    t = 0.4
    for i, (kind, s) in enumerate(rows):
        y = top + i * step
        dur = 0.045 * len(s) + 0.1 if kind == 'cmd' else 0.55
        defs += (f'<clipPath id="ln{i}"><rect x="20" y="{y - 20}" height="28" width="0">'
                 f'<animate attributeName="width" from="0" to="{w - 40}" begin="{t:.2f}s" dur="{dur:.2f}s" fill="freeze"/></rect></clipPath>')
        if kind == 'cmd':
            body += (f'<g clip-path="url(#ln{i})"><text x="28" y="{y}" class="m" font-size="15">'
                     f'<tspan fill="{GREEN}">$</tspan><tspan fill="{TEXT}" dx="10">{x(s)}</tspan></text></g>')
        else:
            body += (f'<g clip-path="url(#ln{i})"><text x="28" y="{y}" class="m" font-size="15" '
                     f'fill="{GOLD if kind == "gold" else MUTED}">{x(s)}</text></g>')
        t += dur + (0.25 if kind == 'cmd' else 0.45)
    y = top + len(rows) * step
    body += (f'<text x="28" y="{y}" class="m" font-size="15" fill="{GREEN}" opacity="0">$'
             f'<set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></text>'
             f'<rect x="46" y="{y - 14}" width="9" height="17" fill="{ACCENT}" opacity="0">'
             f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" begin="{t:.2f}s" repeatCount="indefinite"/></rect>')
    label = ('Terminal: whoami, Aryan Awasthi, ENC at Thapar Institute of Engineering and Technology, 2023 to 2027. '
             'Focus: speech and audio ML, RAG, model evaluation, data analytics. Live: INTUITY and CollegeBot. '
             'Motto: I try every reasonable answer, then prove which one is better.')
    save('about.svg', svg(w, h, label, defs, body))


# ---------------------------------------------------------------- project cards
CARDS = [
    dict(id='intuity', tags=['LIVE', 'SPEECH'], title='INTUITY', corner='live demo',
         line='Speak for a minute and get a grammar score from 0 to 5, like a trained examiner would give.',
         metric='Seconds', unit='on an ordinary CPU, where the research model needs hours on a GPU', chips=['Whisper', 'WavLM', 'ridge blend', 'Hugging Face']),
    dict(id='collegebot', tags=['LIVE', 'RAG'], title='CollegeBot', corner='live demo',
         line='Ask about Thapar Institute. Every answer cites its source, or says it does not know.',
         metric='3 / 3', unit='jailbreak and misuse attempts blocked in testing', chips=['FAISS + BM25', 'RRF', '161 tests', 'Streamlit']),
    dict(id='grammar', tags=['SPEECH', 'KAGGLE'], title='Spoken grammar scoring', corner='repo',
         line='Grades spontaneous spoken English from 0 to 5 by listening to each clip three different ways.',
         metric='0.5', unit='points of typical error vs trained human raters, on a 0 to 5 scale', chips=['Whisper', 'DeBERTa-v3', 'WavLM', 'Voxtral']),
    dict(id='arena', tags=['EVALUATION'], title='Text-to-image arena', corner='repo',
         line='Fair rankings for AI image generators: each image only competes with images of the same prompt.',
         metric='5x', unit='fewer comparisons (225 instead of 1,225), every one like for like', chips=['Elo', 'Bradley-Terry', '5 AI judges', 'runs locally']),
    dict(id='reporter', tags=['IN PROGRESS', 'RAG'], title='Reporter', corner='repo',
         line="An HR assistant that books interviews and answers staff questions from HR's own policies.",
         metric='Rs 0', unit='to run, and the data never leaves your own server', chips=['tool-calling agent', 'MCP', 'Ollama', 'Telegram']),
    dict(id='saaans', tags=['IOT', 'CAPSTONE'], title='SAAANS', corner='repo',
         line='Indoor air-quality monitor: ESP32 sensors, a live dashboard and a 30-minute pollution forecast.',
         metric='1,224', unit='ug/m3 of PM2.5 caught on Diwali night, 2.4x past where the AQI scale stops', chips=['ESP32', 'Flask', 'scikit-learn', 'nightly retrain']),
]


def card(c):
    w, h, uid = 440, 236, c['id']
    defs, body = frame(w, h, uid)
    tx = 26
    for i, tag in enumerate(c['tags']):
        live = tag == 'LIVE'
        tw = text_w(tag, 10.5, mono=True) + (34 if live else 20)
        col = GREEN if live else (GOLD if tag == 'IN PROGRESS' else ACCENT)
        body += (f'<g class="fade" style="animation-delay:{.1 + i * .1:.1f}s">'
                 f'<rect x="{tx}" y="20" width="{tw:.0f}" height="22" rx="11" fill="{col}" fill-opacity=".12" stroke="{col}" stroke-opacity=".5"/>')
        if live:
            body += f'<circle class="pulse" cx="{tx + 13}" cy="31" r="4" fill="{GREEN}"/>'
        body += (f'<text x="{tx + (24 if live else 10)}" y="35" class="m" font-size="10.5" font-weight="700" fill="{col}" '
                 f'letter-spacing="1">{x(tag)}</text></g>')
        tx += tw + 8
    # corner link hint with a small arrow
    cw = text_w(c['corner'], 11, mono=True)
    body += (f'<text x="{w - 44 - cw:.0f}" y="35" class="m" font-size="11" fill="{DIM}">{x(c["corner"])}</text>'
             f'<path d="M{w-36} 37 L{w-26} 27 M{w-33} 27 L{w-26} 27 L{w-26} 34" stroke="{ACCENT}" stroke-width="1.6" fill="none" stroke-linecap="round"/>')
    body += f'<text x="26" y="78" class="s up" font-size="23" font-weight="800" fill="{TEXT}" style="animation-delay:.15s">{x(c["title"])}</text>'
    for i, ln in enumerate(wrap(c['line'], 52)[:2]):
        body += f'<text x="26" y="{106 + i * 20}" class="s up" font-size="14" fill="{MUTED}" style="animation-delay:.25s">{x(ln)}</text>'
    mw = len(c['metric']) * 32 * 0.6 + 2
    ul = wrap(c['unit'], int((440 - 26 - mw - 10 - 22) / (12.5 * 0.52)))[:2]
    body += (f'<g class="up" style="animation-delay:.45s"><text x="26" y="180" class="s" font-size="32" font-weight="800" fill="{ACCENT}">{x(c["metric"])}</text>'
             + ''.join(f'<text x="{26 + mw + 10:.0f}" y="{(178 if len(ul) == 1 else 166) + k * 16}" class="s" font-size="12.5" fill="{MUTED}">{x(u)}</text>'
                       for k, u in enumerate(ul)) + '</g>')
    cx = 26
    for i, chip in enumerate(c['chips']):
        cw = text_w(chip, 11, mono=True) + 18
        body += (f'<g class="fade" style="animation-delay:{.6 + i * .08:.2f}s"><rect x="{cx:.0f}" y="198" width="{cw:.0f}" height="22" rx="6" '
                 f'fill="#ffffff" fill-opacity=".05" stroke="{ACCENT}" stroke-opacity=".18"/>'
                 f'<text x="{cx + 9:.0f}" y="213" class="m" font-size="11" fill="{ACCENT2}">{x(chip)}</text></g>')
        cx += cw + 7
    label = f'{c["title"]}: {c["line"]} {c["metric"]} {c["unit"]}. Built with {", ".join(c["chips"])}.'
    save(f'card-{uid}.svg', svg(w, h, label, defs, body))


# ---------------------------------------------------------------- Kaggle: two progress charts that draw themselves
def chart(x0, y0, w, h, values, lower_better, uid, delay):
    lo, hi = min(values), max(values)
    pad = (hi - lo) * 0.18
    lo, hi = lo - pad, hi + pad
    pts = [(x0 + i * w / (len(values) - 1), y0 + h - (v - lo) / (hi - lo) * h) for i, v in enumerate(values)]
    d = 'M' + ' L'.join(f'{px:.1f} {py:.1f}' for px, py in pts)
    area = d + f' L{pts[-1][0]:.1f} {y0 + h} L{pts[0][0]:.1f} {y0 + h} Z'
    defs = (f'<linearGradient id="ar{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ACCENT}" stop-opacity=".28"/>'
            f'<stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></linearGradient>')
    body = ''.join(f'<line x1="{x0}" y1="{y0 + h * k / 3:.1f}" x2="{x0 + w}" y2="{y0 + h * k / 3:.1f}" stroke="{ACCENT}" stroke-opacity=".08"/>'
                   for k in range(4))
    body += f'<path d="{area}" fill="url(#ar{uid})" class="fade" style="animation-delay:{delay + 1.6:.1f}s"/>'
    body += (f'<path d="{d}" fill="none" stroke="{ACCENT}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round" '
             f'pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">'
             f'<animate attributeName="stroke-dashoffset" from="1" to="0" begin="{delay:.1f}s" dur="2s" fill="freeze" '
             f'calcMode="spline" keySplines=".4 0 .2 1" keyTimes="0;1"/></path>')
    for i, (px, py) in enumerate(pts):
        last = i == len(pts) - 1
        t = delay + 2 * i / (len(pts) - 1)
        body += (f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{6 if last else 3.6}" fill="{GOLD if last else ACCENT}" '
                 f'stroke="#05080f" stroke-width="2" opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/></circle>')
    return defs, body, pts


def kaggle():
    w, h = 880, 384
    defs, body = frame(w, h, 'k')
    panels = [
        dict(x=28, name='Enveda CASMI 2026', sub='naming unknown molecules from their mass spectra',
             values=[0.150, 0.176, 0.221, 0.245, 0.256, 0.272], lower=False, fmt='{:.3f}',
             head='+81%', head_tail='better at naming the molecule', note='my own pipeline, public score 0.150 to 0.272, built from scratch'),
        dict(x=452, name='SHL Hiring Assessment 2026', sub='grading spoken English the way a human examiner does',
             values=[0.3463, 0.3454, 0.3350, 0.3262, 0.3241, 0.3207, 0.3178], lower=True, fmt='{:.4f}',
             head='8%', head_tail='less error, version after version', note='public score 0.3463 to 0.3178, lower is better'),
    ]
    for k, p in enumerate(panels):
        px = p['x']
        body += (f'<g class="up" style="animation-delay:{.1 + k * .15:.2f}s">'
                 f'<text x="{px}" y="44" class="m" font-size="11" fill="{GOLD}" letter-spacing="1.5">KAGGLE</text>'
                 f'<text x="{px}" y="70" class="s" font-size="19" font-weight="800" fill="{TEXT}">{x(p["name"])}</text>'
                 f'<text x="{px}" y="90" class="s" font-size="12.5" fill="{MUTED}">{x(p["sub"])}</text></g>')
        d, b, pts = chart(px + 8, 112, 384, 140, p['values'], p['lower'], f'k{k}', 0.6 + k * 0.4)
        defs += d
        body += b
        body += (f'<g class="up" style="animation-delay:{2.6 + k * .4:.1f}s">'
                 f'<text x="{px}" y="292" class="s" font-size="30" font-weight="800" fill="{GOLD}">{x(p["head"])}'
                 f'<tspan fill="{TEXT}" font-size="15" font-weight="600" dx="10">{x(p["head_tail"])}</tspan></text>'
                 f'<text x="{px}" y="311" class="s" font-size="11.5" fill="{DIM}">{x(p["note"])}</text></g>')
    body += f'<line x1="28" y1="334" x2="{w - 28}" y2="334" stroke="{ACCENT}" stroke-opacity=".14"/>'
    body += (f'<g class="up" style="animation-delay:3.4s"><text x="28" y="362" class="s" font-size="13" fill="{MUTED}">'
             f'<tspan fill="{TEXT}" font-weight="700">Name That LLM</tspan>: given a text, which of 18 AI models wrote it? My method picks the right one</text>'
             f'<text x="28" y="380" class="s" font-size="13" fill="{MUTED}">43% of the time, where guessing gets 6%: '
             f'<tspan fill="{GOLD}" font-weight="700">7.8x better than chance</tspan> (balanced accuracy, cross-validated).</text></g>')
    h_label = ('Kaggle progress. Enveda CASMI 2026, naming unknown molecules from mass spectra: my own pipeline became 81 percent '
               'better, public score 0.150 to 0.272. SHL Hiring Assessment 2026, grading spoken English: 8 percent less error, public '
               'score 0.3463 to 0.3178. Name That LLM: picks which of 18 AI models wrote a text 43 percent of the time, 7.8 times better than chance.')
    save('kaggle.svg', svg(w, h + 14, h_label, defs, body.replace(f'height="{h-2}"', f'height="{h+12}"')))


# ---------------------------------------------------------------- experience: numbers that count up
def experience():
    w, h = 880, 262
    defs, body = frame(w, h, 'e')
    body += (f'<g class="up"><text x="28" y="44" class="m" font-size="11" fill="{GOLD}" letter-spacing="1.5">EXPERIENCE  /  JUN TO JUL 2026</text>'
             f'<text x="28" y="74" class="s" font-size="21" font-weight="800" fill="{TEXT}">AI Research Intern, Data and Model Evaluation</text>'
             f'<text x="28" y="96" class="s" font-size="14" fill="{MUTED}">Appy Pie (Pixazo), Noida</text></g>')
    stats = [(15, 'AI models', 'ranked head to head'), (1050, 'matchups', 'judged with statistics'),
             (3, 'scoring bugs', 'caught before launch'), (6, 'media types', 'in an automated cost tracker')]
    tw = (w - 56 - 3 * 16) / 4
    for i, (n, l1, l2) in enumerate(stats):
        tx = 28 + i * (tw + 16)
        t0 = 0.5 + i * 0.25
        body += (f'<g class="up" style="animation-delay:{t0 - .2:.2f}s"><rect x="{tx:.0f}" y="120" width="{tw:.0f}" height="96" rx="12" '
                 f'fill="#ffffff" fill-opacity=".035" stroke="{ACCENT}" stroke-opacity=".2"/>'
                 f'<text x="{tx + 16:.0f}" y="190" class="s" font-size="13" fill="{TEXT}" font-weight="600">{x(l1)}</text>'
                 f'<text x="{tx + 16:.0f}" y="206" class="s" font-size="12" fill="{DIM}">{x(l2)}</text></g>')
        frames = 12
        for f in range(1, frames + 1):
            v = round(n * f / frames)
            shown = f'{v:,}'
            last = f == frames
            body += (f'<text x="{tx + 16:.0f}" y="166" class="s" font-size="34" font-weight="800" fill="{GOLD if last else ACCENT}" opacity="0">{shown}'
                     f'<set attributeName="opacity" to="1" begin="{t0 + f * .07:.2f}s" fill="freeze"/>'
                     + ('' if last else f'<set attributeName="opacity" to="0" begin="{t0 + (f + 1) * .07:.2f}s" fill="freeze"/>')
                     + '</text>')
    body += (f'<text x="28" y="244" class="s fade" font-size="12.5" fill="{MUTED}" style="animation-delay:1.8s">'
             f'Built the leaderboard maths, the cost dashboard the team now uses to choose which models to buy, and fixed the public API docs</text>')
    label = ('Experience: AI Research Intern, Data and Model Evaluation, Appy Pie (Pixazo), Noida, June to July 2026. '
             '15 AI models ranked head to head over 1,050 matchups, 3 scoring bugs caught before launch, 6 media types in an '
             'automated cost tracker. Built the leaderboard maths, the cost dashboard used to choose models, and fixed the public API docs.')
    save('experience.svg', svg(w, h, label, defs, body))


# ---------------------------------------------------------------- journey: a timeline that draws itself
def journey():
    w, h = 880, 236
    defs, body = frame(w, h, 'j', sweep=False)
    nodes = [(90, '2023', ['Started ENC at Thapar', 'Team Fateh']), (250, '2024', ['Stock direction with', 'ML and BiLSTM']),
             (410, '2025', ['CollegeBot', 'live on Streamlit']),
             (600, '2026', ['Appy Pie internship', 'SHL and CASMI on Kaggle', 'INTUITY live', 'SAAANS capstone']),
             (790, '2027', ['Graduating'])]
    ly = 104
    body += f'<line x1="60" y1="{ly}" x2="{w - 60}" y2="{ly}" stroke="{ACCENT}" stroke-opacity=".12" stroke-width="3"/>'
    body += (f'<line x1="60" y1="{ly}" x2="{w - 60}" y2="{ly}" stroke="{ACCENT}" stroke-width="3" stroke-linecap="round" '
             f'pathLength="1" stroke-dasharray="1" stroke-dashoffset="1">'
             f'<animate attributeName="stroke-dashoffset" from="1" to="0" begin=".3s" dur="2.4s" fill="freeze"/></line>')
    for i, (nx, year, lines) in enumerate(nodes):
        t = 0.3 + 2.4 * (nx - 60) / (w - 120)
        now = year == '2026'
        body += (f'<g opacity="0"><set attributeName="opacity" to="1" begin="{t:.2f}s" fill="freeze"/>'
                 f'<circle cx="{nx}" cy="{ly}" r="{9 if now else 7}" fill="#05080f" stroke="{GOLD if now else ACCENT}" stroke-width="3"/>'
                 f'<text x="{nx}" y="{ly - 24}" text-anchor="middle" class="s" font-size="17" font-weight="800" fill="{GOLD if now else TEXT}">{year}</text>'
                 + ''.join(f'<text x="{nx}" y="{ly + 36 + k * 20}" text-anchor="middle" class="s" font-size="13" fill="{MUTED}">{x(s)}</text>'
                           for k, s in enumerate(lines)) + '</g>')
        if now:
            body += (f'<circle cx="{nx}" cy="{ly}" r="9" fill="none" stroke="{GOLD}" stroke-width="2" opacity="0">'
                     f'<animate attributeName="r" values="9;22" dur="2s" begin="{t:.2f}s" repeatCount="indefinite"/>'
                     f'<animate attributeName="opacity" values=".8;0" dur="2s" begin="{t:.2f}s" repeatCount="indefinite"/></circle>')
    label = ('Journey: 2023 started ENC at Thapar and joined Team Fateh. 2024 stock direction with ML and BiLSTM. 2025 CollegeBot, '
             'live on Streamlit. 2026 Appy Pie internship, SHL and CASMI on Kaggle, INTUITY live, SAAANS capstone. 2027 graduating.')
    save('journey.svg', svg(w, h, label, defs, body))


# ---------------------------------------------------------------- toolbox: two rows that scroll in opposite directions
def stack():
    w, h = 880, 132
    rows = [['PyTorch', 'TensorFlow', 'scikit-learn', 'XGBoost', 'LightGBM', 'Hugging Face', 'LangChain', 'FAISS', 'Whisper',
             'WavLM', 'QLoRA / PEFT', 'Elo + Bradley-Terry'],
            ['Python', 'SQL', 'PostgreSQL', 'BigQuery', 'Power BI', 'pandas', 'FastAPI', 'Streamlit', 'React', 'Docker',
             'ESP32', 'Git']]
    defs, body = frame(w, h, 's', sweep=False)
    defs += ('<linearGradient id="edge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
             '<stop offset=".08" stop-color="#fff"/><stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
             f'<mask id="fadeedge"><rect width="{w}" height="{h}" fill="url(#edge)"/></mask>')
    css = ''
    for r, items in enumerate(rows):
        y = 30 + r * 50
        pills, cx = '', 0
        for item in items:
            pw = text_w(item, 13) + 30
            pills += (f'<rect x="{cx:.0f}" y="{y}" width="{pw:.0f}" height="32" rx="16" fill="#ffffff" fill-opacity=".05" stroke="{ACCENT}" stroke-opacity=".25"/>'
                      f'<circle cx="{cx + 15:.0f}" cy="{y + 16}" r="3" fill="{GOLD if r else ACCENT}"/>'
                      f'<text x="{cx + 24:.0f}" y="{y + 21}" class="s" font-size="13" fill="{TEXT}">{x(item)}</text>')
            cx += pw + 12
        total = cx
        css += (f'@keyframes mq{r}{{from{{transform:translateX({0 if r == 0 else -total:.0f}px)}}to{{transform:translateX({-total if r == 0 else 0:.0f}px)}}}}'
                f'.mq{r}{{animation:mq{r} {total / 28:.0f}s linear infinite}}')
        body += f'<g mask="url(#fadeedge)"><g class="mq{r}">{pills}<g transform="translate({total:.0f} 0)">{pills}</g></g></g>'
    label = 'Toolbox: ' + ', '.join(rows[0] + rows[1]) + '.'
    save('stack.svg', svg(w, h, label, defs, body, css))


# ---------------------------------------------------------------- footer: a waveform that breathes
def footer():
    import math
    import random
    random.seed(3)
    w, h = 1200, 90
    css = '@keyframes wv{0%,100%{transform:scaleY(.35)}50%{transform:scaleY(1)}}.wv{transform-box:fill-box;transform-origin:center;animation:wv 1.8s ease-in-out infinite}'
    defs = ('<linearGradient id="wf" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2f7fcf" stop-opacity="0"/>'
            '<stop offset=".2" stop-color="#2f7fcf"/><stop offset=".5" stop-color="#6db8ec"/><stop offset=".8" stop-color="#2f7fcf"/>'
            '<stop offset="1" stop-color="#2f7fcf" stop-opacity="0"/></linearGradient>')
    bars = ''
    for i in range(120):
        bx = 10 + i * 10
        bh = max(6, 34 * abs(math.sin(i * 0.21)) * random.uniform(.55, 1))
        bars += (f'<rect class="wv" x="{bx}" y="{45 - bh / 2:.1f}" width="4" height="{bh:.1f}" rx="2" '
                 f'style="animation-delay:{-(i % 24) * 0.075:.2f}s"/>')
    save('footer.svg', svg(w, h, '', defs, f'<g fill="url(#wf)">{bars}</g>', css))


if __name__ == '__main__':
    about()
    for c in CARDS:
        card(c)
    kaggle()
    experience()
    journey()
    stack()
    footer()
