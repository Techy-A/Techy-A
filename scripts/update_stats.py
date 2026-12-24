"""Draws the live GitHub activity panel (assets/readme/stats*.svg) in the README's night-sky style:
public projects, contributions in the last year, active days, longest streak and the language mix.
Run daily by .github/workflows/update-banner.yml.

Usage:
  python scripts/update_stats.py                 # needs GITHUB_TOKEN for the contribution calendar
  python scripts/update_stats.py --offline       # redraw from the last saved numbers
"""
import argparse
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from universe import BODY, MUTED, WHITE, Canvas, measure  # noqa: E402

USER = 'Techy-A'
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'assets' / 'readme' / 'stats.json'
README = ROOT / 'README.md'
SHADES = ['#9fd3f5', '#6db8ec', '#3f8fcf', '#2a6aa8', '#1d4a78']   # one blue family, never a rainbow


def api(url, data=None):
    headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'stats-bot'}
    if os.environ.get('GITHUB_TOKEN'):
        headers['Authorization'] = f"Bearer {os.environ['GITHUB_TOKEN']}"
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
        for n in days:
            streak = streak + 1 if n else 0
            best = max(best, streak)
        stats.update(contributions=cal['totalContributions'], active_days=sum(1 for n in days if n), streak=best)
    except Exception as e:                  # keep the panel working without the calendar
        print(f'contribution calendar unavailable: {e}')
    return stats


def panel(c, s):
    w, m = c.w, (56 if c.w > 600 else 28)
    inner, desk = w - 2 * m, w > 600
    y = 52
    c.label(m, y, 'Journey  /  live from GitHub, updated daily', fill=MUTED, size=11.5)
    figures = [(s.get('projects'), 'public projects'), (s.get('contributions'), 'contributions this year'),
               (s.get('active_days'), 'active days this year'), (s.get('streak'), 'day longest streak')]
    figures = [f for f in figures if f[0] is not None]
    y += 58
    if desk:
        colw = inner / len(figures)
        for i, (n, lab) in enumerate(figures):
            fx = m + i * colw
            if i:
                c.hair(fx - 18, y - 38, fx - 18, y + 30, op=.14)
            c.text(fx, y, f'{n:,}', font='SG', wt=700, size=40, fill=WHITE)
            c.text(fx, y + 28, lab, font='IN', wt=500, size=14, fill=MUTED)
        y += 76
    else:
        for i, (n, lab) in enumerate(figures):
            fx, fy = m + (i % 2) * inner / 2, y + (i // 2) * 84
            c.text(fx, fy, f'{n:,}', font='SG', wt=700, size=34, fill=WHITE)
            c.text(fx, fy + 26, lab, font='IN', wt=500, size=13.5, fill=MUTED)
        y += ((len(figures) + 1) // 2) * 84 - 8
    langs = sorted(s.get('languages', {}).items(), key=lambda kv: -kv[1])[:5]
    total = sum(v for _, v in langs)
    if total:
        c.label(m, y, 'Languages across public projects', fill=MUTED, size=11.5)
        y += 20
        x = m
        for i, (lang, v) in enumerate(langs):            # one bar, segmented, drawn from left to right
            seg = inner * v / total
            c.add(f'<rect x="{x:.1f}" y="{y}" width="0" height="8" fill="{SHADES[i]}">'
                  f'<animate attributeName="width" from="0" to="{max(seg - 2, 1):.1f}" begin="{.3 + i * .18:.2f}s" dur=".9s" '
                  f'fill="freeze" calcMode="spline" keySplines=".2 .7 .2 1" keyTimes="0;1"/></rect>')
            x += seg
        y += 36
        lx, ly = m, y
        for i, (lang, v) in enumerate(langs):
            item = f'{lang}  {v / total:.0%}'
            iw = measure(item, 'IN', 400, 14) + 22
            if lx + iw > w - m:
                lx, ly = m, ly + 26
            c.add(f'<rect x="{lx:.1f}" y="{ly - 9}" width="9" height="9" rx="2" fill="{SHADES[i]}"/>')
            c.text(lx + 16, ly, item, font='IN', wt=400, size=14, fill=BODY)
            lx += iw + 22
        y = ly + 30
    return y + 30


def draw(s):
    parts = [f'{n:,} {k}' for k, n in [('public projects', s.get('projects')), ('contributions this year', s.get('contributions')),
                                         ('active days this year', s.get('active_days')), ('day longest streak', s.get('streak'))]
             if n is not None]
    langs = sorted(s.get('languages', {}), key=lambda k: -s['languages'][k])[:5]
    alt = 'Live from GitHub, updated daily: ' + ', '.join(parts) + ('. Languages: ' + ', '.join(langs) if langs else '') + '.'
    for w in (900, 480):
        for variant in ('dark', 'light'):
            c = Canvas(w)
            h = panel(c, s)
            c.save('stats', h, variant, alt, seed=7)


def bump_readme(s):
    key = f"{s.get('projects', 0)}-{s.get('contributions', 0)}-{s.get('active_days', 0)}-{s.get('streak', 0)}"
    text = README.read_text(encoding='utf-8')
    README.write_text(re.sub(r'(assets/readme/stats(?:-m)?-(?:dark|light)\.svg)\?v=[\w-]+', rf'\1?v={key}', text), encoding='utf-8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--offline', action='store_true')
    args = ap.parse_args()
    stats = json.loads(CACHE.read_text()) if args.offline else fetch()
    CACHE.write_text(json.dumps(stats, indent=1, sort_keys=True) + '\n')
    draw(stats)
    bump_readme(stats)
    print('stats drawn:', {k: v for k, v in stats.items() if k != 'languages'})
