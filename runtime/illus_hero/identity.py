"""Country identity pieces (stdlib): simplified landmark silhouettes, hand-drawn polygons/paths (no photos, no third-party art). No flags (user 12-03 22:40:
no flag is drawn any more, so the real-colour exception to one colour one meaning is gone; a country is its name, its landmark where one is drawn, and one colour).
Landmarks are grey tones of the iso parts, so palette.recolor maps them onto the page palette.
skyline(kind, slots, base, scale, x0, x1) -> svg drawn behind the yard; landmark(kind, cx, base, height, colour) -> one landmark in one colour (the name row)."""
import math
FAR, NEAR, LIGHT, INK = "#bdb8ad", "#a39d92", "#f1eee7", "#3b3732"
def P(pts, fill, ex=""): return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="{fill}" {ex}/>'
def R(x, y, w, h, fill): return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{fill}"/>'
def C(x, y, r, fill): return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}"/>'
def E(x, y, rx, ry, fill): return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}"/>'
def PATH(d, fill, ex=""): return f'<path d="{d}" fill="{fill}" {ex}/>'
def star(cx, cy, r, fill, rot=-90):
    return P([(cx + (r if i % 2 == 0 else r * .4) * math.cos(math.radians(rot + i * 36)), cy + (r if i % 2 == 0 else r * .4) * math.sin(math.radians(rot + i * 36))) for i in range(10)], fill)
# ---- landmarks: origin (0,0) = ground centre, y up is negative, height <= ~150 units
def empire():
    return "".join(R(-23 + dx, -h, 46 - 2 * dx, h, NEAR) for dx, h in ((0, 64), (8, 86), (16, 100))) + R(-2, -116, 4, 16, NEAR) + R(-.8, -136, 1.6, 20, NEAR)
def wtc(): return P([(-15, 0), (-12, -110), (0, -124), (12, -110), (15, 0)], NEAR) + R(-.8, -152, 1.6, 28, NEAR)
def chrysler():
    s = R(-15, -92, 30, 92, NEAR); y = -92
    for w, h in ((26, 12), (20, 10), (14, 9), (8, 8)): s += E(0, y - h / 2, w / 2, h / 2 + 3, NEAR); y -= h
    return s + R(-.8, -142, 1.6, 22, NEAR)
def pearl(): return (P([(-14, 0), (-3, -58), (3, -58), (14, 0)], NEAR) + R(-1.5, -120, 3, 62, NEAR) + C(0, -44, 15, NEAR) + C(0, -82, 9, NEAR) + P([(-3, -104), (0, -124), (3, -104)], NEAR))
def jinmao():
    s = ""; w = 30
    for k in range(7): s += R(-w / 2, -16 * (k + 1), w, 16, NEAR); w -= 3.6
    return s + R(-1, -126, 2, 14, NEAR)
def swfc(): return PATH("M-17,0 L-17,-108 L-5,-118 L17,-118 L17,0 Z M0,-100 m-6,0 a6,6 0 1,0 12,0 a6,6 0 1,0 -12,0 Z", NEAR, 'fill-rule="evenodd"')
def shtower(): return P([(-12, 0), (-8, -70), (0, -128), (8, -70), (12, 0)], NEAR)
def monas(): return R(-26, -6, 52, 6, NEAR) + P([(-5, -6), (-3, -104), (3, -104), (5, -6)], NEAR) + R(-12, -108, 24, 5, NEAR) + P([(-4, -108), (0, -138), (4, -108)], NEAR) + C(0, -112, 4, NEAR)
def taj():
    s = R(-34, -40, 68, 40, NEAR) + E(0, -62, 18, 26, NEAR) + R(-1, -98, 2, 14, NEAR) + C(0, -100, 2.2, NEAR)
    for x in (-24, 24): s += E(x, -46, 7, 9, NEAR)
    for x in (-52, 52): s += R(x - 3.5, -74, 7, 74, NEAR) + E(x, -76, 5, 6, NEAR)
    return s
def indiagate(): return PATH("M-28,0 L-28,-64 L28,-64 L28,0 L13,0 L13,-30 A13,13 0 0 0 -13,-30 L-13,0 Z", NEAR, 'fill-rule="evenodd"') + R(-34, -70, 68, 6, NEAR)
def christ(): return PATH("M-70,0 Q-34,-56 0,-58 Q34,-56 70,0 Z", FAR) + R(-2.5, -112, 5, 54, NEAR) + R(-24, -104, 48, 5, NEAR) + C(0, -116, 5, NEAR)
def sugarloaf(): return PATH("M-60,0 Q-62,-70 -22,-92 Q18,-96 40,-60 Q62,-30 62,0 Z", NEAR)
def faisal():
    s = P([(-36, 0), (-36, -30), (0, -66), (36, -30), (36, 0)], NEAR)
    for x in (-54, 54, -72, 72): s += R(x - 2.5, -100 + (14 if abs(x) > 60 else 0), 5, 100 - (14 if abs(x) > 60 else 0), NEAR) + P([(x - 3.5, -100 + (14 if abs(x) > 60 else 0)), (x, -112 + (14 if abs(x) > 60 else 0)), (x + 3.5, -100 + (14 if abs(x) > 60 else 0))], NEAR)
    return s
def bdparl(): return (PATH("M-44,0 L-44,-60 L-22,-76 L22,-76 L44,-60 L44,0 Z M-18,-40 m-13,0 a13,13 0 1,0 26,0 a13,13 0 1,0 -26,0 Z M6,-14 L26,-14 L16,-44 Z M24,-60 l14,0 l0,14 l-14,0 Z", NEAR, 'fill-rule="evenodd"'))
def zuma(): return PATH("M-60,0 Q-66,-64 -32,-104 Q0,-128 34,-102 Q66,-62 60,0 Z", NEAR) + "".join(f'<line x1="{x}" y1="-30" x2="{x*1.05}" y2="-96" stroke="{FAR}" stroke-width="2" stroke-opacity=".7"/>' for x in (-30, -12, 8, 28))
def eiffel():
    s = P([(-34, 0), (-28, 0), (-6, -86), (-3, -118), (-1.2, -150), (1.2, -150), (3, -118), (6, -86), (28, 0), (34, 0), (24, -34), (-24, -34)], NEAR)
    s += R(-22, -36, 44, 5, NEAR) + R(-12, -88, 24, 4, NEAR)
    return s + PATH("M-17,0 Q0,-44 17,0 L11,0 Q0,-30 -11,0 Z", "#f7f6f2")
def arc():     return R(-30, -52, 60, 52, NEAR) + PATH("M-12,0 L-12,-26 A12,12 0 0 1 12,-26 L12,0 Z", "#f7f6f2") + R(-34, -58, 68, 6, NEAR)
SKY = {"paris": [eiffel, arc], "manhattan": [empire, wtc, chrysler], "pudong": [pearl, jinmao, swfc, shtower], "jakarta": [monas], "agra": [taj, indiagate], "rio": [christ, sugarloaf],
       "islamabad": [faisal], "dhaka": [bdparl], "zuma": [zuma]}
def skyline(kind, slots, base, scale, x0, x1):
    """fillers (deterministic blocks) across [x0,x1], then landmarks of `kind` at the given slot x-centres, scaled; landmark i -> slot i."""
    s = ""; x = x0; k = 0
    while x < x1:
        w = 30 + (k * 7) % 14; h = 38 + (k * 13) % 34; s += R(x, base - h, w, h, FAR); x += w + 6 + (k * 5) % 8; k += 1
    for fn, sx in zip(SKY[kind], slots): s += f'<g transform="translate({sx},{base}) scale({scale})">{fn()}</g>'
    return f'<g data-role="identity" data-id="skyline:{kind}">{s}</g>'
# ---- one landmark of a kind, in one colour (the name row's tile: a country is one colour, 12-03 22:40)
LANDMARK_BB = 150.0      # a landmark's height in its own units (ground at 0, up to about -150)
def landmark(kind, cx, base, height, colour):
    """The first landmark of `kind` (SKY), its ground centre at (cx, base), scaled to `height` units tall, every part painted `colour` (one colour a country:
    no flag, no second tone; the paper-coloured cut-outs of a landmark, as the Eiffel tower's arch, stay paper)."""
    body = SKY[kind][0]()
    body = body.replace(f'fill="{NEAR}"', f'fill="{colour}"').replace(f'fill="{FAR}"', f'fill="{colour}"').replace(f'stroke="{FAR}"', f'stroke="{colour}"')
    return f'<g data-role="identity" data-id="landmark:{kind}" transform="translate({cx:.1f},{base:.1f}) scale({height / LANDMARK_BB:.4f})">{body}</g>'
