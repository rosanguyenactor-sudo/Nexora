"""Rubik AI brand mark: an isometric 3x3 cube on a night-blue squircle with a neon-green rim.
python3 make_logo.py && python3 render_logo.py  ->  rubik_icon.svg, rubik_icon_512.png, ../assets/rubik_logo.js"""
import math
S = 512; a = 104; cx, cy = 256, 334
c30 = math.cos(math.pi / 6)
def P(x, y, z): return (cx + (x - y) * a * c30, cy + (x + y) * a * .5 - z * a)
E = 1.5; n = 3; g = .08; st = E / n; X0 = Y0 = -E / 2
def quad(pts, fill, extra=''):
    return f'<path d="M{" L".join(f"{x:.1f},{y:.1f}" for x, y in pts)}Z" fill="{fill}" {extra}/>'
TOP = ['#ffffff', '#facc15', '#ffffff', '#22c55e', '#ffffff', '#facc15', '#ffffff', '#14f195', '#ffffff']
LEFT = ['#ef4444', '#f97316', '#ef4444', '#f97316', '#ef4444', '#ef4444', '#f97316', '#ef4444', '#f97316']
RIGHT = ['#2563eb', '#14f195', '#2563eb', '#2563eb', '#3b82f6', '#14f195', '#2563eb', '#2563eb', '#3b82f6']
faces = [[P(X0, Y0, E), P(X0 + E, Y0, E), P(X0 + E, Y0 + E, E), P(X0, Y0 + E, E)],
         [P(X0, Y0 + E, E), P(X0 + E, Y0 + E, E), P(X0 + E, Y0 + E, 0), P(X0, Y0 + E, 0)],
         [P(X0 + E, Y0, E), P(X0 + E, Y0 + E, E), P(X0 + E, Y0 + E, 0), P(X0 + E, Y0, 0)]]
out = [quad(f, '#0b0f1a', 'stroke="#0b0f1a" stroke-width="14" stroke-linejoin="round"') for f in faces]
k = 0
for i in range(n):
    for j in range(n):
        u0, u1 = i * st + g * st, (i + 1) * st - g * st; v0, v1 = j * st + g * st, (j + 1) * st - g * st
        out.append(quad([P(X0 + u0, Y0 + v0, E), P(X0 + u1, Y0 + v0, E), P(X0 + u1, Y0 + v1, E), P(X0 + u0, Y0 + v1, E)], TOP[k]))
        out.append(quad([P(X0 + u0, Y0 + E, E - v0), P(X0 + u1, Y0 + E, E - v0), P(X0 + u1, Y0 + E, E - v1), P(X0 + u0, Y0 + E, E - v1)], LEFT[k], 'filter="url(#dl)"'))
        out.append(quad([P(X0 + E, Y0 + u0, E - v0), P(X0 + E, Y0 + u1, E - v0), P(X0 + E, Y0 + u1, E - v1), P(X0 + E, Y0 + u0, E - v1)], RIGHT[k], 'filter="url(#dr)"'))
        k += 1
dim = lambda i, s: f'<filter id="{i}"><feComponentTransfer>' + ''.join(f'<feFunc{c} type="linear" slope="{s}"/>' for c in 'RGB') + '</feComponentTransfer></filter>'
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{S}" height="{S}" viewBox="0 0 {S} {S}"><defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1e3a8a"/><stop offset=".55" stop-color="#0f172a"/><stop offset="1" stop-color="#020617"/></linearGradient>
<radialGradient id="gl" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#14f195" stop-opacity=".32"/><stop offset="1" stop-color="#14f195" stop-opacity="0"/></radialGradient>
{dim('dl', .82)}{dim('dr', .66)}</defs>
<rect x="8" y="8" width="496" height="496" rx="118" fill="url(#bg)"/><rect x="8" y="8" width="496" height="496" rx="118" fill="url(#gl)"/>
<rect x="10" y="10" width="492" height="492" rx="116" fill="none" stroke="#14f195" stroke-opacity=".55" stroke-width="4"/>
{"".join(out)}</svg>'''
open(__file__.replace('make_logo.py', 'rubik_icon.svg'), 'w').write(svg)
print('svg ok')
