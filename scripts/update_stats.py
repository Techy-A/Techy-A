"""Draws assets/readme/stats.svg from live GitHub data: public projects, contributions in the last year,
active days, longest streak and top languages. Run daily by .github/workflows/update-banner.yml.

Usage:
  python scripts/update_stats.py                 # needs GITHUB_TOKEN for the contribution calendar
  python scripts/update_stats.py --offline       # redraw from the last saved numbers (for testing)
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from readme_art import ACCENT, ACCENT2, DIM, GOLD, MUTED, TEXT, frame, save, svg, x  # noqa: E402

USER = 'Techy-A'
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'assets' / 'readme' / 'stats.json'
README = ROOT / 'README.md'
LANG_COLORS = {'Python': '#3572A5', 'Jupyter Notebook': '#DA5B0B', 'JavaScript': '#f1e05a', 'TypeScript': '#3178c6',
               'C++': '#f34b7d', 'HTML': '#e34c26', 'CSS': '#663399', 'Shell': '#89e051', 'C': '#555555'}


def api(url, data=None):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'stats-bot'}
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fetch():
    repos = [r for r in api(f'https://api.github.com/users/{USER}/repos?per_page=100&type=owner') if not r['fork']]
    langs = {}
    for r in repos:
        for lang, size in api(r['languages_url']).items():
            langs[lang] = langs.get(lang, 0) + size
    stats = {'projects': len(repos), 'languages': langs}
    try:                                   # the contribution calendar is only in the GraphQL API
        q = ('query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions '
             'weeks{contributionDays{contributionCount}}}}}}')
        cal = api('https://api.github.com/graphql', {'query': q, 'variables': {'u': USER}})
        cal = cal['data']['user']['contributionsCollection']['contributionCalendar']
        days = [d['contributionCount'] for w in cal['weeks'] for d in w['contributionDays']]
        streak = best = 0
        for c in days:
            streak = streak + 1 if c else 0
            best = max(best, streak)
        stats.update(contributions=cal['totalContributions'], active_days=sum(1 for c in days if c), streak=best)
    except Exception as e:                  # keep the card working without the calendar
        print(f'contribution calendar unavailable: {e}')
    return stats


def draw(s):
    w, h = 880, 236
    defs, body = frame(w, h, 'st')
    tiles = [(s.get('projects'), 'public projects', 'and counting'),
             (s.get('contributions'), 'contributions', 'past 12 months'),
             (s.get('active_days'), 'active days', 'past 12 months'),
             (s.get('streak'), 'day streak', 'longest run')]
    tiles = [t for t in tiles if t[0] is not None]
    body += f'<text x="28" y="44" class="m" font-size="11" fill="{GOLD}" letter-spacing="1.5">ON GITHUB  /  UPDATED DAILY</text>'
    tw = 126
    for i, (n, l1, l2) in enumerate(tiles):
        tx = 28 + i * (tw + 12)
        t0 = 0.3 + i * 0.2
        body += (f'<g class="up" style="animation-delay:{t0:.1f}s"><rect x="{tx}" y="62" width="{tw}" height="144" rx="12" fill="#ffffff" '
                 f'fill-opacity=".035" stroke="{ACCENT}" stroke-opacity=".2"/>'
                 f'<text x="{tx + 14}" y="164" class="s" font-size="13" font-weight="600" fill="{TEXT}">{x(l1)}</text>'
                 f'<text x="{tx + 14}" y="182" class="s" font-size="11.5" fill="{DIM}">{x(l2)}</text></g>')
        for f in range(1, 11):              # counts up
            v = round(n * f / 10)
            last = f == 10
            body += (f'<text x="{tx + 14}" y="130" class="s" font-size="34" font-weight="800" fill="{GOLD if last else ACCENT}" opacity="0">{v:,}'
                     f'<set attributeName="opacity" to="1" begin="{t0 + .2 + f * .07:.2f}s" fill="freeze"/>'
                     + ('' if last else f'<set attributeName="opacity" to="0" begin="{t0 + .2 + (f + 1) * .07:.2f}s" fill="freeze"/>')
                     + '</text>')
    # top languages
    langs = sorted(s.get('languages', {}).items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in langs) or 1
    lx = 28 + len(tiles) * (tw + 12) + 16
    lw = w - 28 - lx
    body += f'<text x="{lx}" y="76" class="s" font-size="13" font-weight="600" fill="{TEXT}">Top languages</text>'
    for i, (lang, size) in enumerate(langs):
        y = 98 + i * 24
        share = size / total
        col = LANG_COLORS.get(lang, ACCENT2)
        body += (f'<text x="{lx}" y="{y + 9}" class="s" font-size="11.5" fill="{MUTED}">{x(lang)}</text>'
                 f'<text x="{lx + lw}" y="{y + 9}" text-anchor="end" class="m" font-size="11" fill="{DIM}">{share:.0%}</text>'
                 f'<rect x="{lx}" y="{y + 14}" width="{lw}" height="5" rx="2.5" fill="#ffffff" fill-opacity=".06"/>'
                 f'<rect x="{lx}" y="{y + 14}" width="0" height="5" rx="2.5" fill="{col}">'
                 f'<animate attributeName="width" from="0" to="{lw * share:.1f}" begin="{.6 + i * .15:.2f}s" dur="1.2s" fill="freeze" '
                 f'calcMode="spline" keySplines=".2 .7 .2 1" keyTimes="0;1"/></rect>')
    parts = [f'{n:,} {l1}' for n, l1, _ in tiles]
    label = 'On GitHub, updated daily: ' + ', '.join(parts) + '. Top languages: ' + ', '.join(l for l, _ in langs) + '.'
    save('stats.svg', svg(w, h, label, defs, body))


def bump_readme(s):
    key = f"{s.get('projects', 0)}-{s.get('contributions', 0)}-{s.get('active_days', 0)}-{s.get('streak', 0)}"
    text = README.read_text(encoding='utf-8')
    README.write_text(re.sub(r'(assets/readme/stats\.svg)\?v=[\w-]+', rf'\1?v={key}', text), encoding='utf-8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--offline', action='store_true')
    args = ap.parse_args()
    stats = json.loads(CACHE.read_text()) if args.offline else fetch()
    CACHE.write_text(json.dumps(stats, indent=1, sort_keys=True) + '\n')
    draw(stats)
    bump_readme(stats)
