"""Nexora AI logo set: vector SVGs (text converted to paths), rendered to PNG by render_logo.mjs."""
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)

VIOLET, GREEN, INK = '#6d28d9', '#14f195', '#140b2e'
GREEN_ON_LIGHT = '#059669'


# ---------- text → SVG path ----------
class Font:
    def __init__(self, path):
        self.f = TTFont(path)
        self.gs = self.f.getGlyphSet()
        self.cmap = self.f.getBestCmap()
        self.upm = self.f['head'].unitsPerEm
        self.cap = self.f['OS/2'].sCapHeight or self.upm * .7

    def path(self, text, size, x, y, track=0.0):
        """Path for `text` with baseline at y, starting at x. track is letter spacing in em. Returns (d, width)."""
        s = size / self.upm
        d, cx = [], 0.0
        for i, ch in enumerate(text):
            g = self.cmap[ord(ch)]
            pen = SVGPathPen(self.gs)
            self.gs[g].draw(TransformPen(pen, (s, 0, 0, -s, x + cx, y)))
            d.append(pen.getCommands())
            cx += self.gs[g].width * s + (track * size if i < len(text) - 1 else 0)
        return ' '.join(d), cx

    def ink_bounds(self, text, size, track=0.0):
        s, cx, xs = size / self.upm, 0.0, []
        for i, ch in enumerate(text):
            g = self.cmap[ord(ch)]
            bp = BoundsPen(self.gs); self.gs[g].draw(bp)
            if bp.bounds: xs += [cx + bp.bounds[0] * s, cx + bp.bounds[2] * s]
            cx += self.gs[g].width * s + (track * size if i < len(text) - 1 else 0)
        return min(xs), max(xs)


SORA = Font(os.path.join(HERE, 'fonts/Sora-800.ttf'))
INTER = Font(os.path.join(HERE, 'fonts/Inter-700.ttf'))


# ---------- the mark (1024 x 1024 design grid) ----------
def mark_defs(p):
    return f'''
  <linearGradient id="{p}bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#5b21b6"/><stop offset=".5" stop-color="#2a0b6b"/><stop offset="1" stop-color="#0b1633"/>
  </linearGradient>
  <radialGradient id="{p}g1" cx=".82" cy=".16" r=".62"><stop offset="0" stop-color="{GREEN}" stop-opacity=".30"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>
  <radialGradient id="{p}g2" cx=".12" cy=".9" r=".7"><stop offset="0" stop-color="#8b5cf6" stop-opacity=".55"/><stop offset="1" stop-color="#8b5cf6" stop-opacity="0"/></radialGradient>
  <linearGradient id="{p}gloss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
  <linearGradient id="{p}st" gradientUnits="userSpaceOnUse" x1="268" y1="756" x2="700" y2="236">
    <stop offset="0" stop-color="#c4b5fd"/><stop offset=".45" stop-color="#ffffff"/><stop offset="1" stop-color="{GREEN}"/>
  </linearGradient>
  <filter id="{p}blur" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="26"/></filter>
  <filter id="{p}sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="14" stdDeviation="16" flood-color="#05010f" flood-opacity=".55"/></filter>'''


# N drawn as a price line: up the left stem, dip down the diagonal, rally up the right stem into an arrow.
N_PATH = 'M268 756 L268 320 L700 736 L700 372'
ARROW = '700,224 600,384 800,384'


def mark_body(p, radius=232, full_bleed=False):
    clip = f'<clipPath id="{p}clip"><rect width="1024" height="1024" rx="{0 if full_bleed else radius}"/></clipPath>'
    grid = ''.join(f'<line x1="0" x2="1024" y1="{y}" y2="{y}" stroke="#fff" stroke-opacity=".06" stroke-width="4"/>' for y in (300, 512, 724))
    rim = '' if full_bleed else f'<rect x="4" y="4" width="1016" height="1016" rx="{radius - 4}" fill="none" stroke="#fff" stroke-opacity=".16" stroke-width="8"/>'
    return f'''{clip}
<g clip-path="url(#{p}clip)">
  <rect width="1024" height="1024" fill="url(#{p}bg)"/>
  <rect width="1024" height="1024" fill="url(#{p}g2)"/>
  <rect width="1024" height="1024" fill="url(#{p}g1)"/>
  {grid}
  <rect width="1024" height="470" fill="url(#{p}gloss)"/>
</g>
{rim}
<g transform="translate(28 4)">
  <path d="{N_PATH}" fill="none" stroke="{GREEN}" stroke-opacity=".38" stroke-width="112" stroke-linecap="round" stroke-linejoin="round" filter="url(#{p}blur)"/>
  <g filter="url(#{p}sh)">
    <path d="{N_PATH}" fill="none" stroke="url(#{p}st)" stroke-width="112" stroke-linecap="round" stroke-linejoin="round"/>
    <polygon points="{ARROW}" fill="{GREEN}" stroke="{GREEN}" stroke-width="24" stroke-linejoin="round"/>
    <circle cx="268" cy="320" r="40" fill="#8b5cf6" stroke="#ffffff" stroke-width="18"/>
    <circle cx="700" cy="736" r="40" fill="#8b5cf6" stroke="#ffffff" stroke-width="18"/>
  </g>
</g>'''


def svg(w, h, body, defs, bg=None):
    bgr = f'<rect width="{w}" height="{h}" fill="{bg}"/>' if bg else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">\n<defs>{defs}\n</defs>\n{bgr}\n{body}\n</svg>\n'


def icon(full_bleed=False):
    return svg(1024, 1024, mark_body('m', full_bleed=full_bleed), mark_defs('m'))


# ---------- wordmark ----------
def wordmark(x, baseline, size, theme, tagline=True):
    """Returns (svg body, right edge, cap top). theme: dark | light."""
    ink = '#ffffff' if theme == 'dark' else INK
    ai = GREEN if theme == 'dark' else GREEN_ON_LIGHT
    sub = '#a99bd6' if theme == 'dark' else '#6b5f8f'
    d1, w1 = SORA.path('NEXORA', size, x, baseline, track=.05)
    gap = size * .30
    d2, w2 = SORA.path('AI', size, x + w1 + gap, baseline, track=.03)
    body = f'<path d="{d1}" fill="{ink}"/>\n<path d="{d2}" fill="{ai}"/>'
    right = x + w1 + gap + w2
    if tagline:
        ts = size * .25
        tag = 'AI MEME HUNTER · SOLANA'
        # stretch the tagline's letter spacing so it spans the wordmark
        n = len(tag) - 1
        _, wt0 = INTER.path(tag, ts, 0, 0, 0)
        track = min(.42, max(.08, (right - x - wt0) / (n * ts)))
        dt, _ = INTER.path(tag, ts, x + size * .02, baseline + size * .62, track)
        body += f'\n<path d="{dt}" fill="{sub}"/>'
    return body, right


def horizontal(theme, tagline=True, transparent=False):
    H = 400                       # icon height
    pad, gap, size = 80, 84, 210
    cap = SORA.cap * size / SORA.upm
    th = size * .62 if tagline else 0
    block = cap + th
    top = pad + (H - block) / 2
    baseline = top + cap
    wm, right = wordmark(pad + H + gap, baseline, size, theme, tagline)
    W, Hh = int(right + pad), H + 2 * pad
    s = H / 1024
    body = f'<g transform="translate({pad} {pad}) scale({s})">{mark_body("h")}</g>\n{wm}'
    bg = None if transparent else ('#0d0820' if theme == 'dark' else '#ffffff')
    return svg(W, Hh, body, mark_defs('h'), bg)


def stacked(theme, transparent=False):
    W = 1200
    icon_s = 520
    size = 150
    _, w1 = SORA.path('NEXORA', size, 0, 0, .05)
    _, w2 = SORA.path('AI', size, 0, 0, .03)
    tw = w1 + size * .30 + w2
    cap = SORA.cap * size / SORA.upm
    y_icon = 120
    baseline = y_icon + icon_s + 110 + cap
    wm, _ = wordmark((W - tw) / 2, baseline, size, theme, tagline=True)
    H = int(baseline + size * .62 + 120)
    body = f'<g transform="translate({(W - icon_s) / 2} {y_icon}) scale({icon_s / 1024})">{mark_body("s")}</g>\n{wm}'
    bg = None if transparent else ('#0d0820' if theme == 'dark' else '#ffffff')
    return svg(W, H, body, mark_defs('s'), bg)


files = {
    'nexora_icon.svg': icon(),
    'nexora_avatar.svg': icon(full_bleed=True),
    'nexora_logo_horizontal_dark.svg': horizontal('dark'),
    'nexora_logo_horizontal_light.svg': horizontal('light'),
    'nexora_logo_horizontal_transparent_light-text.svg': horizontal('dark', transparent=True),
    'nexora_logo_horizontal_transparent_dark-text.svg': horizontal('light', transparent=True),
    'nexora_logo_stacked_dark.svg': stacked('dark'),
    'nexora_logo_stacked_light.svg': stacked('light'),
}
for name, content in files.items():
    open(os.path.join(OUT, name), 'w').write(content)
    print(name, len(content))
