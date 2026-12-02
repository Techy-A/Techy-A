"""Redraws the Earth and its satellites in the profile banner.

One satellite per public repository Techy-A owns (forks excluded). The GitHub Action in
.github/workflows/banner.yml runs this daily and commits the banner only when the count changes.

Usage:
  python scripts/update_banner.py              # count repositories through the GitHub API
  python scripts/update_banner.py --count 12   # draw a fixed number (for testing)
"""
import argparse
import json
import math
import os
import re
import urllib.request
from pathlib import Path

USER = 'Techy-A'
ASSETS = Path(__file__).resolve().parents[1] / 'assets'
BANNERS = [ASSETS / 'header-dark.svg', ASSETS / 'header-light.svg']
CX, CY, R = 935, 205, 104                     # Earth centre and radius in the 1200 x 400 banner

# Rough continent outlines as (longitude, latitude) points
CONTINENTS = {
    'north_america': [(-165, 65), (-140, 70), (-95, 72), (-75, 62), (-55, 52), (-65, 45), (-80, 30), (-82, 25),
                      (-97, 18), (-90, 15), (-83, 9), (-105, 22), (-115, 32), (-125, 42), (-130, 55), (-150, 60)],
    'greenland':     [(-55, 60), (-45, 60), (-20, 70), (-25, 82), (-60, 82), (-70, 76)],
    'south_america': [(-80, 10), (-62, 10), (-50, 0), (-35, -6), (-40, -22), (-58, -38), (-68, -55), (-74, -45),
                      (-71, -20), (-81, -5)],
    'europe':        [(-10, 36), (-9, 44), (-2, 50), (5, 58), (12, 66), (28, 71), (40, 66), (42, 48), (30, 42),
                      (20, 40), (10, 44), (3, 43)],
    'africa':        [(-17, 21), (-5, 36), (10, 37), (32, 31), (43, 12), (51, 12), (40, -15), (32, -28), (20, -35),
                      (12, -18), (9, 4), (-8, 5), (-17, 14)],
    'asia':          [(40, 66), (60, 70), (100, 77), (140, 72), (170, 66), (160, 58), (140, 52), (130, 42),
                      (122, 30), (110, 20), (105, 10), (100, 2), (95, 16), (80, 8), (72, 20), (60, 25), (50, 30),
                      (42, 48)],
    'australia':     [(114, -22), (122, -17), (131, -12), (142, -11), (146, -19), (153, -28), (147, -38),
                      (138, -34), (130, -31), (115, -34)],
}
# Orbits: (x radius, y radius, tilt in degrees, seconds per lap)
ORBITS = [(R + 30, 34, -18, 16), (R + 52, 48, 14, 24), (R + 74, 30, -34, 32), (R + 96, 58, 26, 42)]


def count_repositories():
    req = urllib.request.Request(f'https://api.github.com/users/{USER}/repos?per_page=100&type=owner',
                                 headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'banner-bot'})
    token = os.environ.get('GITHUB_TOKEN')
    if token:
        req.add_header('Authorization', f'Bearer {token}')
    with urllib.request.urlopen(req, timeout=30) as resp:
        repos = json.load(resp)
    return sum(1 for r in repos if not r['fork'] and not r.get('private'))


def map_path(points, width, height, x0):
    xy = [(x0 + (lon + 180) / 360 * width, (90 - lat) / 180 * height) for lon, lat in points]
    return 'M' + ' L'.join(f'{x:.1f} {y:.1f}' for x, y in xy) + ' Z'


def earth_defs():
    return f'''    <!-- earth-defs:start -->
    <clipPath id="earthclip"><circle cx="{CX}" cy="{CY}" r="{R}"/></clipPath>
    <radialGradient id="ocean" cx=".38" cy=".32" r=".8">
      <stop offset="0" stop-color="#2f8fe0"/><stop offset=".55" stop-color="#145ea8"/><stop offset="1" stop-color="#0a2a5c"/>
    </radialGradient>
    <linearGradient id="land" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#e8f1f7"/><stop offset=".18" stop-color="#5fae6b"/>
      <stop offset=".5" stop-color="#3f8f4f"/><stop offset=".82" stop-color="#5fae6b"/><stop offset="1" stop-color="#e8f1f7"/>
    </linearGradient>
    <radialGradient id="shade" cx=".36" cy=".3" r=".78">
      <stop offset="0" stop-color="#ffffff" stop-opacity=".18"/><stop offset=".55" stop-color="#000814" stop-opacity="0"/>
      <stop offset="1" stop-color="#000814" stop-opacity=".72"/>
    </radialGradient>
    <radialGradient id="atmo" cx=".5" cy=".5" r=".5">
      <stop offset=".8" stop-color="#6db8ec" stop-opacity=".45"/><stop offset="1" stop-color="#6db8ec" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="nearhalf"><rect x="{CX - 400}" y="{CY}" width="800" height="400"/></clipPath>
    <!-- earth-defs:end -->'''


def satellite(n_index, total, near_side=False):
    """One satellite, assigned round-robin to the orbits and spread evenly along its orbit.
    Every satellite is drawn twice: once behind the Earth, and once in front of it but clipped to the near
    half of its orbit, so it appears to pass behind the planet on the far side."""
    orbit = n_index % len(ORBITS)
    on_orbit = [i for i in range(total) if i % len(ORBITS) == orbit]
    rx, ry, tilt, period = ORBITS[orbit]
    phase = on_orbit.index(n_index) / len(on_orbit)
    path = f'M{CX + rx} {CY} A{rx} {ry} 0 1 1 {CX - rx} {CY} A{rx} {ry} 0 1 1 {CX + rx} {CY}'
    clip = ' clip-path="url(#nearhalf)"' if near_side else ''
    return (f'<g transform="rotate({tilt} {CX} {CY})"><g{clip}><g>'
            f'<rect x="-7" y="-2" width="5" height="4" fill="#6db8ec"/><rect x="2" y="-2" width="5" height="4" fill="#6db8ec"/>'
            f'<rect x="-2" y="-2.5" width="4" height="5" rx="1" fill="#e6f3ff"/>'
            f'<animateMotion dur="{period}s" begin="{-phase * period:.2f}s" repeatCount="indefinite" path="{path}"/>'
            f'</g></g></g>')


def earth_body(n):
    width, height = 4 * R, 2 * R                               # one full turn of the globe spans 4R
    land = ''.join(f'<path d="{map_path(pts, width, height, x0)}"/>'
                   for x0 in (0, width) for pts in CONTINENTS.values())
    orbits = ''.join(f'<ellipse cx="{CX}" cy="{CY}" rx="{rx}" ry="{ry}" transform="rotate({tilt} {CX} {CY})" '
                     f'fill="none" stroke="#6db8ec" stroke-opacity=".22" stroke-width="1" stroke-dasharray="2 7"/>'
                     for rx, ry, tilt, _ in ORBITS)
    far = ''.join(satellite(i, n) for i in range(n))
    near = ''.join(satellite(i, n, near_side=True) for i in range(n))
    label = f'{n} repositor{"y" if n == 1 else "ies"} in orbit'
    return f'''  <!-- earth:start -->
  <circle cx="{CX}" cy="{CY}" r="{R + 16}" fill="url(#atmo)"/>
  {orbits}
  {far}
  <g clip-path="url(#earthclip)">
    <circle cx="{CX}" cy="{CY}" r="{R}" fill="url(#ocean)"/>
    <g transform="translate({CX - R} {CY - R})"><g fill="url(#land)" opacity=".95">{land}
      <animateTransform attributeName="transform" type="translate" from="0 0" to="{-width} 0" dur="60s" repeatCount="indefinite"/></g></g>
    <circle cx="{CX}" cy="{CY}" r="{R}" fill="url(#shade)"/>
  </g>
  <circle cx="{CX}" cy="{CY}" r="{R}" fill="none" stroke="#9fd3f5" stroke-opacity=".5" stroke-width="1.5"/>
  {near}
  <text x="{CX}" y="{CY + R + 78}" text-anchor="middle" font-family="JetBrains Mono, Consolas, monospace" font-size="13" fill="#8fb0cf" letter-spacing="1">{label}</text>
  <!-- earth:end -->'''


README = ASSETS.parent / 'README.md'


def render(n):
    # A new image address whenever the count changes, so GitHub's image cache cannot show an old banner
    readme = README.read_text(encoding='utf-8')
    readme = re.sub(r'(assets/header-(?:dark|light)\.svg)\?v=[\w-]+', rf'\1?v=repos{n}', readme)
    readme = re.sub(r'public%20repos-\d+', f'public%20repos-{n}', readme)      # the "GitHub in numbers" badge
    README.write_text(readme, encoding='utf-8')
    for f in BANNERS:
        s = f.read_text(encoding='utf-8')
        s = re.sub(r'    <!-- earth-defs:start -->.*?<!-- earth-defs:end -->', lambda _: earth_defs(), s, flags=re.S)
        s = re.sub(r'  <!-- earth:start -->.*?<!-- earth:end -->', lambda _: earth_body(n), s, flags=re.S)
        f.write_text(s, encoding='utf-8')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--count', type=int, help='draw this many satellites instead of asking the API')
    args = ap.parse_args()
    n = args.count if args.count is not None else count_repositories()
    render(n)
    print(f'{n} satellites')
