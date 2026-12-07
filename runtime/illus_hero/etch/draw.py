"""The etch version of the opening picture (standard library only, no pixel work, no Blender): draw(...) -> {"inner", "composition", "seconds"}.
One big dark backlit hero against a grey sun disc, rows of small units on ridges (every member one unit, the hero one of them: the lit members larger, in the
accent, on the nearest ridge, the hero the first lit one; the others small and dark in depth rows behind), dark irregular foreground hills, etched hatch strokes, edges
that fade to the page's ground colour. The unit is a shape by name (UNITS: turbine, stack, post, pylon; and the band-only solar, cooling, house; the caller's topic table picks it): its small
unit, its far-ridge texture (the band's only: the opening's far ridge is plain hatch, so no shape there can be counted as a member) and its hero (a turbine; a chimney under a hatched smoke plume; a plain obelisk under thin cloud streaks; a lattice transmission tower whose line runs off the picture). It is the hand-built sample's geometry (a PIL drawing) ported to SVG paths: a hatch
stroke is a path (one path per width/opacity class), a fill is a polygon, a mist is a vertical gradient of the ground colour, the edge fade is a
stack of ground-coloured rings with ragged inner edges (no filter, no image, no text), the paper grain is a few hundred specks.
The picture makes no number and no word: the caller decides how many members are lit (lit_codes); here a member is one `<g fill="...">` (MEMBER)
holding its own paths, its fill the unit colour or the hero's grey (unlit) or the accent (lit), and no other group carries a fill, so the picture's
count is the count of those groups (the hero gate, next_leaf.rs hero_faults, allows no data attribute, so the group's fill is the marker). The drawing frame is the 1440x560 viewBox of the
other renderers; the sample's coordinates (1000x440) are scaled by S and centred, the terrain and the fade run on to the frame's edges."""
import math
import random
import re
import time

CW, CH = 1440, 560
S = CH / 440.0                      # sample px -> frame px
OX = (CW - 1000 * S) / 2.0          # the sample's left edge in the frame
XL, XR = -OX / S - 4.0, (CW - OX) / S + 4.0       # the frame's edges in sample px
MIN_GAP = 11.0                      # the unlit units' spacing (sample px) below which they would overlap: more members is `unavailable`
HUB, BASE, SUN = (618.0, 196.0), (590.0, 404.0), (672.0, 240.0, 128.0)
LIT_ZONE = (150.0, 570.0)           # the lit row's span on the nearest ridge (sample: 6 units at 66 px, x 215..545)
LIT_STEP, LIT_BASE, LIT_H = 66.0, 405.0, 28.0
GAP_X = (688.0, 768.0)              # no unit stands here: the hero's lower blade passes (unit centres)
TOWER_X = (576.0, 624.0)            # nor beside the hero's tower
ROWS_OUT = ((-4.0, 24.0), (12.0, 30.0), (-14.0, 18.0))       # depth rows of the unlit units off the lit zone: (base below the crest, height)
ROWS_IN = ((318.0, 24.0), (300.0, 18.0), (309.0, 21.0))      # and over the lit zone: (base y, height), behind the lit row
# shares of the way from the paper to the ink for each tone (the sample's greys, as shares of its ink on its paper)
T = dict(sky=0.47, far_fill=0.14, far_hatch=0.62, mid_fill=0.59, mid_hatch=1.0, unit=0.96, hero=0.70, hero_light=0.36,
         fg=0.89, sun=0.13, sun_hatch=0.35, halo=0.24, ring=0.5, facet=0.73, speck=1.0)


# The etching's darkest ink, as a share of the way from the page's ground to its ink (--t-title): every tone, hatch stroke and outline of the
# opening picture and of its band is drawn between the ground and this ink, so the pictures stay quieter than the page's one focal point (the
# headline's number and its accent). It is one value for every unit and both drawings, so the shapes keep their weights against each other.
# ETCH_GATE is what it must hold, measured on SCMP's own in-page ink illustrations (their median): the picture's 5th-percentile L* no darker
# than p5_min, and the share of its pixels darker than L* dark_l no more than dark_max (scripts/test_illus_hero.py rasterises and checks).
INK_SHARE = 0.69
ETCH_GATE = dict(p5_min=37.8, dark_l=50.0, dark_max=0.076)
# A whole-picture share hides a dark side: the gate holds in each ninth of the picture too (a 3x3 grid of the box the whole-picture numbers
# use) -- no ninth's share darker than dark_l above region_max, the median over the nine SCMP pictures of each one's darkest ninth (their
# darkest ninths: 0.072 0.094 0.095 0.097 0.098 0.187 0.246 0.252 0.26).
ETCH_GATE["region_max"] = 0.098

# A dark mass (the opening's foreground hills, the knoll and the near ridge; the band's slopes and ridges) darkens the way an etching does,
# by its lines, not by a slab: every ground fill (far and mid ridge, foreground, knoll, facets; the band's far ridge, ridges, slopes and
# facets) is the sample's share times MASS_K, one factor, so the masses keep their weights against each other and the line work (hatch
# strokes, units, hero) is untouched; and one hatch stroke over a fill is only as opaque as keeps it at L* dark_l or lighter (stroke_cap),
# so only where two strokes cross does a mass reach under dark_l.
MASS_K = 0.62

# The opening is a tally: every member is one unit and nothing else in the picture has a member's shape (11-29: reviews counted the far ridge's tiny
# units and the hero as members, "claims one chimney per economy but show far more than 8"). The hero is the Nth member (the rows draw n - 1), the
# first lit one when any is lit: its body keeps the etched greys (a body in the accent competed with the headline's number) and the accent marks it
# on one small part of its shape, each hero naming its own (the turbine's nacelle and hub, the chimney's cap, the obelisk's capstone, the tower's
# head): on q1's opening about 1 600 accent pixels of 1440 x 560, against 13 300 for a body in the tint and 5 800 for a thin lit outline, and still
# the marked one at 0.3x. Each member is wrapped in MEMBER (a group whose fill is the member's colour; the page counts the groups).
MEMBER = '<g fill="{}">'


def lum(h):
    """Relative luminance Y of a #rrggbb colour (sRGB)."""
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return sum(w * f(int(h[i:i + 2], 16) / 255) for w, i in ((0.2126, 1), (0.7152, 3), (0.0722, 5)))


def stroke_cap(fill, ink, dark_l=ETCH_GATE["dark_l"] + 2.0):
    """The opacity of one `ink` stroke over `fill` that leaves it at L* dark_l (1 when the ink itself is no darker than dark_l, 0 when
    the fill already is); dark_l is the gate's plus 2, so a stroke's 8-bit rounding and its blend in the browser stay on the light side."""
    y = ((dark_l + 16) / 116) ** 3; yf, yi = lum(fill), lum(ink)
    if yi >= y: return 1.0
    return max(0.0, min(1.0, (yf - y) / (yf - yi)))


def etch_ink(ground, ink):
    """The ink the etching draws with: INK_SHARE of the way from the page's ground to its ink."""
    return mix(ground, ink, INK_SHARE)


def n1(v):
    s = f"{v:.1f}"
    if s.endswith(".0"): s = s[:-2]
    return "0" if s == "-0" else s


def r1(v): return round(v, 1)


def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mix(paper, ink, s):
    p = [int(paper[i:i + 2], 16) for i in (1, 3, 5)]; k = [int(ink[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(a + (b - a) * s)))) for a, b in zip(p, k))


def d_line(pts, prec=1):
    """An open polyline as a path: the first point absolute, the others relative (rounded once, so no drift); prec 0 = whole pixels."""
    f = (lambda v: str(int(round(v)))) if prec == 0 else n1
    rd = (lambda v: round(v)) if prec == 0 else r1
    cx, cy = rd(pts[0][0]), rd(pts[0][1]); out = []
    for x, y in pts[1:]:
        rx, ry = rd(x), rd(y)
        if (rx, ry) != (cx, cy): out.append(f"{f(rx - cx)},{f(ry - cy)}")
        cx, cy = rx, ry
    return f"M{f(rd(pts[0][0]))},{f(rd(pts[0][1]))}l" + " ".join(out) if out else ""


def simplify(pts, tol):
    """The polyline pts with every point within `tol` px of the line its kept neighbours draw left out (Ramer-Douglas-Peucker); tol 0 keeps
    every point. A stroke so simplified is drawn within tol of where it was: under a pixel at the band's 0.8 scale, no change in tone."""
    if tol <= 0 or len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop(); (ax, ay), (bx, by) = pts[i], pts[j]; dx, dy = bx - ax, by - ay; ln = math.hypot(dx, dy) or 1e-9
        far, at = -1.0, -1
        for k in range(i + 1, j):
            dd = abs((pts[k][0] - ax) * dy - (pts[k][1] - ay) * dx) / ln
            if dd > far: far, at = dd, k
        if far > tol: keep[at] = True; stack += [(i, at), (at, j)]
    return [q for q, kq in zip(pts, keep) if kq]


def d_poly(pts):
    return "M" + "L".join(f"{n1(x)},{n1(y)}" for x, y in pts) + "Z"


def d_circle(cx, cy, r):
    k = 0.5523 * r
    return (f"M{n1(cx + r)},{n1(cy)}C{n1(cx + r)},{n1(cy + k)} {n1(cx + k)},{n1(cy + r)} {n1(cx)},{n1(cy + r)}"
            f"C{n1(cx - k)},{n1(cy + r)} {n1(cx - r)},{n1(cy + k)} {n1(cx - r)},{n1(cy)}"
            f"C{n1(cx - r)},{n1(cy - k)} {n1(cx - k)},{n1(cy - r)} {n1(cx)},{n1(cy - r)}"
            f"C{n1(cx + k)},{n1(cy - r)} {n1(cx + r)},{n1(cy - k)} {n1(cx + r)},{n1(cy)}Z")


def pip(pts, x, y):
    c = False; j = len(pts) - 1
    for i in range(len(pts)):
        xi, yi = pts[i]; xj, yj = pts[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: c = not c
        j = i
    return c


def region(polys):
    """(inside(x, y), bbox) of the union of polygons."""
    boxes = [(min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)) for q in polys]
    def inside(x, y):
        for q, b in zip(polys, boxes):
            if b[0] <= x <= b[2] and b[1] <= y <= b[3] and pip(q, x, y): return True
        return False
    return inside, (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def ridge_fn(rng, base, amp, octs=((300, 1), (110, .5), (40, .22), (14, .08))):
    ph = [(rng.uniform(0, 6.28), rng.uniform(.6, 1.0)) for _ in octs]
    def f(x): return base + sum(amp * a * math.sin(x / wl * 6.283 + p) * k for (wl, a), (p, k) in zip(octs, ph))
    return f


def blade_poly(cx, cy, ang, length, root=6.0, chord=11.0, tip=1.2, lean=0.0, n=14):
    c, s = math.cos(ang), math.sin(ang); lead, trail = [], []
    for i in range(n + 1):
        u = i / n; r = 0.04 * length + u * 0.96 * length
        w = tip + (chord - tip) * (math.sin(min(1, u / 0.22) * math.pi / 2) * (1 - u) ** 0.8)
        if u < 0.04: w = max(w, root)
        lead.append((r, -w * 0.28)); trail.append((r, w * 0.72))
    return [(cx + r * c - (t + lean * (r / length) ** 2) * s, cy + r * s + (t + lean * (r / length) ** 2) * c) for r, t in lead + trail[::-1]]


def turbine_d(x, yb, h, a0, blade=0.46, detail=8):
    """One turbine, tower + three blades + hub, as one path."""
    hx, hy = x, yb - h; tw = max(1.0, h * 0.04)
    subs = [d_poly([(x - tw, yb + 0.6), (x + tw, yb + 0.6), (hx + tw * 0.5, hy), (hx - tw * 0.5, hy)])]
    for k in range(3):
        subs.append(d_poly(blade_poly(hx, hy, a0 + k * 2 * math.pi / 3, h * blade, root=h * 0.03, chord=max(1.6, h * 0.1), tip=max(0.7, h * 0.02), n=detail)))
    subs.append(d_circle(hx, hy, max(1.4, h * 0.04)))
    return "".join(subs)


def tiny_turbine_d(x, yb, h, a0):
    """A far turbine: tower and three plain blades (no hub), as few points as read."""
    hx, hy = x, yb - h; tw = max(0.6, h * 0.035); subs = [d_poly([(x - tw, yb + 0.6), (x + tw, yb + 0.6), (hx, hy)])]
    for k in range(3):
        a = a0 + k * 2 * math.pi / 3; c, s = math.cos(a), math.sin(a); L = h * 0.5; w = max(0.9, h * 0.07)
        subs.append(d_poly([(hx, hy), (hx + L * 0.25 * c - w * s, hy + L * 0.25 * s + w * c), (hx + L * c, hy + L * s)]))
    return "".join(subs)


def stack_d(x, yb, h, a0):
    """One chimney, a tapered shaft and a rim (the shaft cut by two thin painted bands when tall enough to read them), as one path."""
    H = h * 1.3; wb = max(1.1, H * 0.075) * (0.92 + 0.16 * (0.5 + 0.5 * math.sin(a0))); wt = wb * 0.62; top = yb - H
    w_at = lambda y: wt + (wb - wt) * (y - top) / H
    cuts = [top + H * 0.13, top + H * 0.2] if H > 30 else []
    ys = [yb + 0.6] + [c for c in sorted(cuts, reverse=True) for _ in (0, 1)] + [top + max(1.0, H * 0.05)]
    subs = []; gap = max(0.8, H * 0.018)
    for i in range(0, len(ys), 2):
        y0, y1 = ys[i], ys[i + 1] + (gap if i + 2 < len(ys) else 0)
        subs.append(d_poly([(x - w_at(y0), y0), (x + w_at(y0), y0), (x + w_at(y1), y1), (x - w_at(y1), y1)]))
    rw = wt * 1.32; subs.append(d_poly([(x - rw, top + max(1.0, H * 0.05)), (x + rw, top + max(1.0, H * 0.05)), (x + rw * 0.94, top), (x - rw * 0.94, top)]))
    return "".join(subs)


def stack_puff_d(x, yb, h, a0, n=4):
    """The small pale smoke over a chimney (not the unit: its own path, never the unit colour or the accent): a few round puffs drifting right."""
    H = h * 1.3; top = yb - H; r0 = max(1.0, H * 0.06); d = ""
    for i in range(n):
        r = r0 * (1 + 0.55 * i); d += d_circle(x + H * 0.11 * i * (1 + 0.15 * math.sin(a0 + i)), top - r0 * 0.8 - H * 0.07 * i - r * 0.3, r)
    return d


def tiny_stack_d(x, yb, h, a0):
    """A far chimney: a thin tapered spike with a lip."""
    w = max(0.55, h * 0.05); return d_poly([(x - w, yb + 0.6), (x + w, yb + 0.6), (x + w * 0.7, yb - h), (x - w * 0.7, yb - h)])


def post_d(x, yb, h, a0):
    """One plain etched pillar: a two-step plinth, a tapering shaft and a pointed cap (an obelisk; no topic meaning), as one path."""
    H = h * 1.15; p1, p2 = max(1.6, H * 0.15), max(1.2, H * 0.11); s0, s1 = max(0.9, H * 0.07), max(0.6, H * 0.045)
    y1, y2, y3 = yb - H * 0.06, yb - H * 0.11, yb - H * 0.86
    return (d_poly([(x - p1, yb + 0.6), (x + p1, yb + 0.6), (x + p1, y1), (x - p1, y1)]) + d_poly([(x - p2, y1 + 0.3), (x + p2, y1 + 0.3), (x + p2, y2), (x - p2, y2)])
            + d_poly([(x - s0, y2 + 0.3), (x + s0, y2 + 0.3), (x + s1, y3), (x + s1 * 0.2, yb - H), (x - s1, y3)]))


def tiny_post_d(x, yb, h, a0):
    """A far pillar: a narrow spike."""
    w = max(0.6, h * 0.07); return d_poly([(x - w, yb + 0.6), (x + w, yb + 0.6), (x + w * 0.55, yb - h * 0.85), (x, yb - h), (x - w * 0.55, yb - h * 0.85)])


# the pylon's proportions, as fractions of its height (line/units.py pylon, line.json pylon_unit): the legs' half-width at the ground and at the top,
# the three cross-arms' heights and half-widths, and the X-braced panels between the ground and the lowest arm
PY_BW, PY_TW, PY_ARMS, PY_ARM_W, PY_BRACES, PY_PEAK = 0.17, 0.03, (0.62, 0.80, 0.93), (0.24, 0.20, 0.13), 6, 1.05


def bar_poly(x0, y0, x1, y1, w0, w1=None):
    """A straight member from (x0, y0) to (x1, y1), w0 wide at its start and w1 at its end, as a quad wound one way (counter-clockwise on the
    page), so the members of one path overlap as a union under the nonzero fill and no crossing cuts a hole."""
    w1 = w0 if w1 is None else w1; dx, dy = x1 - x0, y1 - y0; ln = math.hypot(dx, dy) or 1.0; nx, ny = -dy / ln, dx / ln
    q = [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2), (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]
    area = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
    return q if area < 0 else q[::-1]


def pylon_members(x, yb, h, leg, strut, brace, arm, panels=PY_BRACES, arms=PY_ARMS, trusses=True):
    """A lattice tower's members [(x0, y0, x1, y1, w0, w1)] standing at (x, yb), h tall (the peak a little higher): two splayed legs to a narrow
    top, `panels` X-braced panels with struts up to the lowest arm, X-braces between the arms, the cross-arms (each a lower chord and, with
    trusses, an upper chord from the body to its tip) and the peak."""
    Y = lambda f: yb - f * h
    half = lambda f: (PY_BW + (PY_TW - PY_BW) * f) * h
    m = [(x - half(0), yb + 0.6, x - half(1), Y(1), leg, leg * 0.6), (x + half(0), yb + 0.6, x + half(1), Y(1), leg, leg * 0.6)]
    m += [(x - half(1), Y(1), x, Y(PY_PEAK), leg * 0.55, leg * 0.4), (x + half(1), Y(1), x, Y(PY_PEAK), leg * 0.55, leg * 0.4)]
    ys = [0.02 + (arms[0] - 0.02) * j / panels for j in range(panels + 1)] + list(arms[1:])
    for a, b in zip(ys, ys[1:]):
        m += [(x - half(a), Y(a), x + half(b), Y(b), brace), (x + half(a), Y(a), x - half(b), Y(b), brace)]
        m.append((x - half(b), Y(b), x + half(b), Y(b), strut))
    for f, w in zip(arms, PY_ARM_W[:len(arms)]):
        m.append((x - w * h, Y(f), x + w * h, Y(f), arm))
        if trusses:
            for sg in (-1, 1): m.append((x + sg * half(f + 0.045), Y(f + 0.045), x + sg * w * h, Y(f), arm * 0.8))
    return m


def pylon_d(x, yb, h, a0):
    """One transmission tower, as one path: splayed legs, three X-braced panels, three cross-arms with a short insulator at each tip, the peak."""
    H = h * 1.25; leg = max(0.7, H * 0.045); thin = max(0.45, H * 0.022)
    m = pylon_members(x, yb, H, leg, thin, thin, max(0.55, H * 0.03), panels=3, trusses=H > 30)
    if H > 30: m += [(x + sg * w * H, yb - f * H, x + sg * w * H, yb - f * H + H * 0.06, thin * 1.6) for f, w in zip(PY_ARMS, PY_ARM_W) for sg in (-1, 1)]
    return "".join(d_poly(bar_poly(*b)) for b in m)


def tiny_pylon_d(x, yb, h, a0):
    """A far tower: two legs to a point and two arms."""
    w = max(0.45, h * 0.05); hb = h * PY_BW; a1, a2 = yb - h * 0.62, yb - h * 0.85
    return "".join(d_poly(bar_poly(*b)) for b in [(x - hb, yb + 0.6, x, yb - h, w, w * 0.6), (x + hb, yb + 0.6, x, yb - h, w, w * 0.6),
                                                     (x - h * 0.24, a1, x + h * 0.24, a1, w * 0.8), (x - h * 0.17, a2, x + h * 0.17, a2, w * 0.8)])


# The band-only pieces (a band between two sections draws one over the section that names its part: run_hero.py band_pick, node.json
# etch_renderer band_motifs): drawn as the units above are, one filled silhouette a unit in the unit tone (no stroke of their own, no accent),
# a small one for the far ridge, their proportions here as fractions of the unit's height h. None of them has an opening hero yet (UNITS hero
# None: draw() says unavailable for it; no topic's row names one).
SOLAR = dict(w=1.15, top=0.62, low=0.24, lean=0.14, cols=3, rows=2, gap=0.035, leg=0.045)       # a tilted panel table: width, top and low edge heights, the top edge's lean back, its cells
COOL = dict(H=1.0, base=0.34, waist=0.21, waist_at=0.72, top=0.235, rim=0.05)                  # a hyperbolic cooling tower: half-widths at the base, the waist, the lip
HOUSE = dict(w=0.92, wall=0.5, ridge=0.86, eave=0.08, gap=0.035, chim=(0.22, 0.09, 0.82))      # a house: width, wall and ridge heights, the eaves' overhang, the gap under the roof, the chimney (x off centre, width, top)


def quad_at(c, u0, u1, v0, v1):
    """The cell u0..u1 x v0..v1 of the quad c = (bottom left, bottom right, top right, top left), bilinear."""
    (ax, ay), (bx, by), (cx, cy), (dx, dy) = c
    at = lambda u, v: (ax + (bx - ax) * u + (dx - ax) * v + (ax - bx + cx - dx) * u * v, ay + (by - ay) * u + (dy - ay) * v + (ay - by + cy - dy) * u * v)
    return [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]


# The panel table in perspective (seen from a little above, as the band's eye is): the panel's plane tilts up toward the sky, its front
# edge low and wide, its back edge high on its frame and narrower (farther), its rows foreshortened (each row farther back drawn shorter)
SOLAR_TILT = dict(front=0.36, back=0.86, w=1.0, narrow=0.82, k=0.5)     # the front and back edges' heights, the front's width, the back's share of it, the rows' foreshortening


def solar_panel(cx, yb, H):
    """(the panel's corners (front left, front right, back right, back left), the rows' bounds as fractions 0 (front) .. 1 (back)) of a
    panel table H tall standing at (cx, yb): a row at depth v of the panel stands at (1 + k) v / (1 + k v) of its height on the page."""
    T_ = SOLAR_TILT; wf = H * T_["w"]; wb = wf * T_["narrow"]; y_lo, y_hi = yb - H * T_["front"], yb - H * T_["back"]
    c = [(cx - wf / 2, y_lo), (cx + wf / 2, y_lo), (cx + wb / 2, y_hi), (cx - wb / 2, y_hi)]
    rows = 4 if H > 120 else 3 if H > 60 else 2
    return c, [(1 + T_["k"]) * (j / rows) / (1 + T_["k"] * j / rows) for j in range(rows + 1)]


def solar_d(x, yb, h, a0):
    """One solar panel table, as one path: the tilted panel (solar_panel) cut into cells by thin gaps, on its short front and tall back legs."""
    H = h * (0.9 + 0.2 * (0.5 + 0.5 * math.sin(a0))); c, rows = solar_panel(x, yb, H); cols = 3
    g = 0.03 if h > 14 else 0.0; subs = []
    for i in range(cols):
        for v0, v1 in zip(rows, rows[1:]):
            subs.append(d_poly(quad_at(c, i / cols + (g if i else 0), (i + 1) / cols - (g if i + 1 < cols else 0), v0 + (g if v0 else 0), v1 - (g if v1 < 1 else 0))))
    lw = max(0.6, h * SOLAR["leg"])
    for u, v in ((0.2, 0.0), (0.8, 0.0), (0.2, 0.9), (0.8, 0.9)):
        lx, top = quad_at(c, u, u, v, v)[0]
        subs.append(d_poly([(lx - lw / 2, yb + 0.6), (lx + lw / 2, yb + 0.6), (lx + lw / 2, top), (lx - lw / 2, top)]))
    return "".join(subs)


def tiny_solar_d(x, yb, h, a0):
    """A far panel table: its tilted panel on a stub."""
    c, _ = solar_panel(x, yb, h); lw = max(0.5, h * 0.05)
    return d_poly(c) + d_poly([(x - lw, yb + 0.6), (x + lw, yb + 0.6), (x + lw, c[0][1]), (x - lw, c[0][1])])


def cooling_profile(h):
    """The cooling tower's half-width at a height f of it (0 the ground, 1 the lip): a hyperbola-like curve through base, waist and lip."""
    C = COOL; wa, fa = C["waist"] * h, C["waist_at"]
    def half(f):
        if f <= fa: t = f / fa; return wa + (C["base"] * h - wa) * (1 - t) ** 1.8
        t = (f - fa) / (1 - fa); return wa + (C["top"] * h - wa) * t ** 1.6
    return half


def cooling_d(x, yb, h, a0):
    """One cooling tower, as one path: the waisted shell (its sides a smooth curve) and, when tall enough to read, its lip cut off by a gap."""
    H = h * COOL["H"]; half = cooling_profile(H); fs = [i / 16 for i in range(17)]
    lip = COOL["rim"] if H > 26 else 0.0; top_f = 1 - lip
    left = [(x - half(f * top_f), yb + 0.6 - f * top_f * H) for f in fs]; right = [(x + half(f * top_f), yb + 0.6 - f * top_f * H) for f in fs]
    subs = [d_poly(right + left[::-1])]
    if lip:
        g = max(0.8, H * 0.02); y0, y1 = yb - H * top_f + g, yb - H
        subs.append(d_poly([(x + half(1 - lip / 2) + 0.4, y0), (x + half(1) + 0.4, y1), (x - half(1) - 0.4, y1), (x - half(1 - lip / 2) - 0.4, y0)][::-1]))
    return "".join(subs)


def cooling_puff_d(x, yb, h, a0, n=4):
    """The steam over a cooling tower (its own pale path, never the unit tone or the accent): a few wide round puffs rising, drifting right."""
    H = h * COOL["H"]; r0 = COOL["top"] * H * 0.9; d = ""
    for i in range(n):
        r = r0 * (1 + 0.35 * i); d += d_circle(x + H * 0.16 * i * (1 + 0.15 * math.sin(a0 + i)), yb - H - r0 * 0.5 - H * 0.16 * i, r)
    return d


def tiny_cooling_d(x, yb, h, a0):
    """A far cooling tower: a waisted slab."""
    half = cooling_profile(h); return d_poly([(x - half(0), yb + 0.6), (x + half(0), yb + 0.6), (x + half(0.72), yb - h * 0.72), (x + half(1), yb - h), (x - half(1), yb - h), (x - half(0.72), yb - h * 0.72)])


def house_d(x, yb, h, a0):
    """One house, as one path: the walls, a gable roof over them past the eaves (a thin gap under it), a chimney on the roof's slope."""
    C = HOUSE; w = h * C["w"] * (0.9 + 0.2 * (0.5 + 0.5 * math.sin(a0 * 1.7))); wall, ridge = yb - h * C["wall"], yb - h * C["ridge"] * (0.92 + 0.1 * (0.5 + 0.5 * math.cos(a0)))
    g = max(0.5, h * C["gap"]) if h > 12 else 0.0; e = w * C["eave"]
    subs = [d_poly([(x - w / 2, yb + 0.6), (x + w / 2, yb + 0.6), (x + w / 2, wall + g), (x - w / 2, wall + g)]),
            d_poly([(x - w / 2 - e, wall), (x + w / 2 + e, wall), (x, ridge)])]
    side = 1 if math.sin(a0) >= 0 else -1; cx, cw, ct = x + side * w * C["chim"][0], max(0.6, w * C["chim"][1]), yb - h * C["chim"][2]
    slope_y = wall + (ridge - wall) * (1 - abs(cx - x) / (w / 2 + e))
    subs.append(d_poly([(cx - cw / 2, slope_y + 1.0), (cx + cw / 2, slope_y + 1.0), (cx + cw / 2, min(ct, slope_y - cw)), (cx - cw / 2, min(ct, slope_y - cw))]))
    return "".join(subs)


def tiny_house_d(x, yb, h, a0):
    """A far house: a block under a pitched roof, one outline."""
    w = h * HOUSE["w"]; wall = yb - h * HOUSE["wall"]
    return d_poly([(x - w / 2, yb + 0.6), (x + w / 2, yb + 0.6), (x + w / 2, wall), (x, yb - h * HOUSE["ridge"]), (x - w / 2, wall)])


# ---- the band's own pieces (a band-only unit's: solar, cooling, house), drawn as the band's slopes and dam are drawn: no body of its own
# tone, only the paper under it (so what stands behind does not show through), its tones in etched hatch strokes of the band's ink, its
# outlines and detail in ink lines. BIG_AT: where they stand, mirrored about the valley (720) as the band's two ridges are: one MEDIUM
# piece on each slope (BIG_AT's first row, MEDIUM of the band's height), then two nearer the valley a step smaller each, standing on the
# ridges' slopes clear of the river, so the scale steps down to the crest rows. (dx from the valley's middle, foot y, height as a share of BH)
BIG_AT = ((390.0, 372.0, 0.46), (250.0, 322.0, 0.27), (130.0, 284.0, 0.17))
BIG_MID = 720.0


def big_places():
    """[(x, foot y, height px, side)] of a band piece's own pieces, far to near (the nearest drawn last), side -1 the left slope, 1 the right."""
    return [(BIG_MID + sd * dx, yb, BH * f, sd) for dx, yb, f in BIG_AT[::-1] for sd in (-1, 1)]


def big_outline(P, pts, ink, width=1.5, alpha=0.85, closed=True):
    P.out.append(f'<path d="{d_line(pts + ([pts[0]] if closed else []))}" fill="none" stroke="{ink}" stroke-width="{n1(width)}" opacity="{alpha:.2f}" stroke-linejoin="round"/>')


def polys_of(d):
    """The polygons of a unit's path (d_poly subpaths: M x,y L x,y ... Z)."""
    return [[tuple(float(v) for v in p.split(",")) for p in sub.split("L")] for sub in re.findall(r"M([^MZ]+)Z", d)]


def region_many(polys, cell=24.0):
    """region() for many small polygons (a row of units): each looked up only in the columns of `cell` px its box spans."""
    boxes = [(min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)) for q in polys]; grid = {}
    for i, b in enumerate(boxes):
        for k in range(int(b[0] // cell), int(b[2] // cell) + 1): grid.setdefault(k, []).append(i)
    def inside(x, y):
        return any(boxes[i][0] <= x <= boxes[i][2] and boxes[i][1] <= y <= boxes[i][3] and pip(polys[i], x, y) for i in grid.get(int(x // cell), ()))
    return inside, (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def etched_row(P, d, ground, ink, layers, outline, width, tag):
    """A row of a band piece's units (one path `d`) drawn as its own pieces are: the paper under them, the hatch `layers` [(tone, angle,
    spacing, weight)] of `ink` over all of them at once, their outlines in `outline`."""
    polys = polys_of(d)
    if not polys: return
    P.path(d, ground)
    inn, box = region_many(polys)
    for i, (tv, ang, sp, wt) in enumerate(layers):
        P.hatch(inn, box, lambda x, y, tv=tv: tv, ang, sp, wt, ink, wob=(30, 0.4), thr=0.05, tag=tag + i, step=1.0)
    P.out.append(f'<path d="{d}" fill="none" stroke="{outline}" stroke-width="{width}" opacity="0.8" stroke-linejoin="round"/>')


def etched(P, polys, ink, tone, angle, spacing=2.4, w=1.3, tag=0, alpha=1.0):
    """Hatch strokes of the ink over the union of `polys`, their weight following tone(x, y) (the band's slope hatching), sampled finely
    enough that a small face (a panel's cell, a window's pane) keeps whole strokes."""
    inn, box = region(polys)
    P.hatch(inn, box, tone, angle, spacing, w, ink, wob=(30, 0.6), thr=0.05, alpha=alpha, tag=tag, step=1.5)


def big_shadow(P, ink, x0, x1, yb, side, tag):
    """The piece's shadow on the slope, cast to its outer side: a low hatched wedge."""
    q = [(x0, yb), (x1, yb), (x1 + side * (x1 - x0) * 0.25, yb + 6), (x0 + side * (x1 - x0) * 0.25, yb + 6)]
    etched(P, [q], ink, lambda x, y: 0.75, 0, 1.8, 1.0, tag=tag)


def cooling_steam(cx, yb, H, seed):
    """The steam lobes [(x, y, r)] over a cooling tower: rising straight from its lip into the open sky over the ridge (the crest rows keep a
    gap there, steam_gap), each a little wider than the one under it."""
    half = cooling_profile(H); top = yb - H; sr = random.Random(seed * 97 + int(cx)); out = []
    for i in range(7):
        u = i / 6; r = half(1) * (0.55 + 0.3 * u)
        out.append((cx + sr.uniform(-6, 6) + 10 * u, top - 10 - (H * 0.72) * u, r))      # (its highest lobe inside the frame)
    return out


def steam_gap(cx, yb, H):
    """The x span the crest rows leave open over a tower's steam."""
    w = cooling_profile(H)(1) * 0.85 + 22; return (cx - w, cx + w + 10)


def big_cooling(P, ground, ink, seed, cx, yb, H, side):
    """A cooling tower: its waisted shell hatched upright, densest on the side away from the valley and cross-hatched at its darkest, its
    courses as rings, its lip's dark mouth cross-hatched, the columns at its foot; the medium ones under a steam cloud drawn in outline and
    a few light strokes, rising into the sky."""
    tn = P.tone; half = cooling_profile(H); top = yb - H; t = int(cx)
    if H >= BH * BIG_AT[0][2] * 0.9:
        lobes = cooling_steam(cx, yb, H, seed); steam = "".join(d_circle(x, y, r) for x, y, r in lobes)
        P.path(steam, "none", stroke=tn(0.5), sw="1.6"); P.path(steam, ground)      # (only the cloud's outer edge is left of the strokes)
        etched(P, [[(x + r * math.cos(a * math.pi / 8), y + r * math.sin(a * math.pi / 8)) for a in range(16)] for x, y, r in lobes], tn(0.5),
               lambda x, y: 0.3, 4, 4.4, 0.9, tag=t + 1)
    fs = [i / 24 for i in range(25)]
    shell = [(cx + half(f), yb - f * H) for f in fs] + [(cx - half(f), yb - f * H) for f in fs[::-1]]
    P.poly(shell, ground)
    away = lambda x: smooth(-half(0), half(0), (x - cx) * side)      # 0 on the valley's side, 1 on the outer side
    etched(P, [shell], ink, lambda x, y: 0.5 + 0.45 * away(x), 88, 2.4, 1.3, tag=t + 3)
    etched(P, [shell], ink, lambda x, y: 0.3 + 0.55 * smooth(0.4, 1.0, away(x)), 30 * side, 3.0, 1.1, tag=t + 5)
    rings = []
    for f in [0.08 + 0.085 * i for i in range(11)]:
        y = yb - f * H; w = half(f); rings.append((cx - w, y, cx + w, y))
    P.lines(rings, ink, 0.6, 0.35)
    big_outline(P, shell, ink, max(0.9, H / 140))
    rx, ry = half(1), half(1) * 0.16
    mouth = [(cx + rx * math.cos(a * math.pi / 24), top + ry * math.sin(a * math.pi / 24)) for a in range(48)]
    P.poly(mouth, ground); etched(P, [mouth], ink, lambda x, y: 0.95, 10, 1.8, 1.2, tag=t + 7); etched(P, [mouth], ink, lambda x, y: 0.9, 80, 2.2, 1.0, tag=t + 9)
    big_outline(P, mouth, ink, max(0.8, H / 160))
    fh = H * 0.05; w0 = half(0); cols = []
    for i in range(14):
        x0 = cx - w0 + 2 * w0 * i / 13; cols += [(x0, yb, x0 + 2 * w0 / 13, yb - fh), (x0 + 2 * w0 / 13, yb, x0, yb - fh)]
    foot = [(cx - w0, yb), (cx + w0, yb), (cx + w0, yb - fh), (cx - w0, yb - fh)]
    P.poly(foot, ground); etched(P, [foot], ink, lambda x, y: 0.55, 0, 2.0, 1.0, tag=t + 11)
    P.lines(cols, ink, max(0.7, H / 180), 0.8)
    big_shadow(P, ink, cx - w0, cx + w0, yb, side, t + 13)


def big_solar(P, ground, ink, seed, cx, yb, H, side):
    """A solar panel table standing on the slope, its panel tilted up toward the sky in perspective (solar_panel: the front edge low and
    wide, the back edge high on its frame and narrower, the rows foreshortened): each cell hatched dark (the paper between the cells is its
    grid), the panel's frame and its thickness under the front edge in ink, short front and tall back legs with braces in ink lines, its
    shadow under it."""
    c, vs = solar_panel(cx, yb, H); y_lo = c[0][1]
    t = int(cx); lw = max(0.8, H / 90); legs = []
    for u in (0.12, 0.5, 0.88):
        fx, fy = quad_at(c, u, u, 0.03, 0.03)[0]; bx, by = quad_at(c, u, u, 0.92, 0.92)[0]
        legs += [(fx, yb, fx, fy + 2), (bx, yb - H * 0.03, bx, by), (fx, yb - (yb - fy) * 0.4, bx, by + (yb - by) * 0.45), (bx, yb - (yb - by) * 0.15, fx, fy + (yb - fy) * 0.1)]
    big_shadow(P, ink, c[0][0], c[1][0], yb, side, t + 1)
    P.lines(legs, ink, lw, 0.85)
    P.lines([(quad_at(c, 0.1, 0.1, 0.92, 0.92)[0][0], yb - H * 0.03, quad_at(c, 0.9, 0.9, 0.92, 0.92)[0][0], yb - H * 0.03)], ink, lw * 0.8, 0.6)
    edge = [c[0], c[1], (c[1][0], c[1][1] + H * 0.035), (c[0][0], c[0][1] + H * 0.035)]
    P.poly(c, ground); P.poly(edge, ground)
    etched(P, [edge], ink, lambda x, y: 0.85, 0, 1.6, 1.0, tag=t + 7)
    cols = 8 if H > 120 else 6 if H > 80 else 4
    g = 0.012 if H > 80 else 0.02; cells = []
    for i in range(cols):
        for v0, v1 in zip(vs, vs[1:]):
            cells.append(quad_at(c, i / cols + g, (i + 1) / cols - g, v0 + g * 1.5, v1 - g * 1.5))
    etched(P, cells, ink, lambda x, y: 0.7 + 0.25 * smooth(c[2][1], y_lo, y), 8, 1.9, 1.1, tag=t + 3)
    etched(P, cells, ink, lambda x, y: 0.45, 70, 2.8, 0.9, tag=t + 5)
    big_outline(P, c, ink, max(0.9, H / 120)); big_outline(P, edge, ink, max(0.7, H / 160))


def big_house(P, ground, ink, seed, cx, yb, H, side):
    """A house: its gable end facing us, its long side running back away from the valley; the side wall hatched in shade and the gable
    lighter, both with clapboard lines; the roof hatched along its fall with its tile courses and a dark ridge; windows cross-hatched dark
    with their glazing bars left in paper, a panelled door, a brick chimney; its shadow on the slope."""
    t = int(cx); gw = H * 0.56; wall = yb - H * 0.52; ridge = yb - H * 0.9; dep = (side * H * 0.42, -H * 0.08)
    g0, g1 = cx - gw / 2, cx + gw / 2; near = g1 if side > 0 else g0        # the gable's edge on the side the long wall runs back from
    gable = [(g0, yb), (g1, yb), (g1, wall), (cx, ridge), (g0, wall)]
    sidew = [(near, yb), (near + dep[0], yb + dep[1]), (near + dep[0], wall + dep[1]), (near, wall)]
    e = gw * 0.06
    roof = [(near + side * e * 0.5, wall + 2), (cx, ridge - 3), (cx + dep[0], ridge - 3 + dep[1]), (near + side * e * 0.5 + dep[0], wall + 2 + dep[1])]
    chx = cx + dep[0] * 0.6; cw = H * 0.05; cb = ridge + dep[1] * 0.6 + H * 0.08; ct = ridge + dep[1] * 0.6 - H * 0.14
    chim = [(chx - cw, cb), (chx + cw, cb), (chx + cw, ct), (chx - cw, ct)]
    lw = max(0.8, H / 120)
    big_shadow(P, ink, min(g0, near + dep[0]), max(g1, near + dep[0]), yb, side, t + 1)
    P.poly(chim, ground); etched(P, [chim], ink, lambda x, y: 0.6, 0, 2.4, 1.1, tag=t + 3)
    P.lines([(chx - cw, y, chx + cw, y) for y in [ct + 5 + 5 * i for i in range(int((cb - ct - 6) / 5))]], ink, 0.6, 0.5)
    big_outline(P, chim, ink, lw)
    P.poly(sidew, ground); etched(P, [sidew], ink, lambda x, y: 0.85, 84, 2.2, 1.2, tag=t + 5); etched(P, [sidew], ink, lambda x, y: 0.5, 20, 3.0, 1.0, tag=t + 6)
    P.poly(gable, ground); etched(P, [gable], ink, lambda x, y: 0.55, 84, 2.6, 1.1, tag=t + 7); etched(P, [gable], ink, lambda x, y: 0.25, 0, 3.4, 0.9, tag=t + 8)
    boards = []
    for i in range(1, 14):
        y = yb - (yb - wall) * i / 14; boards += [(g0, y, g1, y), (near, y, near + dep[0], y + dep[1])]
    for i in range(1, 7):
        y = wall - (wall - ridge) * i / 7; hw = gw / 2 * (1 - i / 7); boards.append((cx - hw, y, cx + hw, y))
    P.lines(boards, ink, 0.55, 0.45)
    P.poly(roof, ground); etched(P, [roof], ink, lambda x, y: 0.85, 62 if side > 0 else 118, 2.0, 1.2, tag=t + 9)
    etched(P, [roof], ink, lambda x, y: 0.4, 152 if side > 0 else 28, 3.0, 1.0, tag=t + 10)
    tiles = [(roof[0][0] + (roof[1][0] - roof[0][0]) * u, roof[0][1] + (roof[1][1] - roof[0][1]) * u) for u in [i / 9 for i in range(1, 9)]]
    P.lines([(x, y, x + dep[0], y + dep[1]) for x, y in tiles], ink, 0.7, 0.55)
    big_outline(P, roof, ink, lw)
    P.lines([(cx, ridge - 3, cx + dep[0], ridge - 3 + dep[1])], ink, lw * 1.5, 0.9)
    P.lines([(g0 - e * 0.4, wall + 2, cx, ridge - 3), (cx, ridge - 3, g1 + e * 0.4, wall + 2)], ink, lw * 1.4, 0.9)
    big_outline(P, gable, ink, lw); big_outline(P, sidew, ink, lw * 0.9)
    def window(x0, y0, ww, wh, tag):
        panes = [[(x0 + a * ww / 2 + 1, y0 + b * wh / 2 + 1), (x0 + (a + 1) * ww / 2 - 1, y0 + b * wh / 2 + 1), (x0 + (a + 1) * ww / 2 - 1, y0 + (b + 1) * wh / 2 - 1),
                  (x0 + a * ww / 2 + 1, y0 + (b + 1) * wh / 2 - 1)] for a in (0, 1) for b in (0, 1)]
        q = [(x0, y0), (x0 + ww, y0), (x0 + ww, y0 + wh), (x0, y0 + wh)]
        P.poly(q, ground); etched(P, panes, ink, lambda x, y: 0.95, 45, 1.8, 1.1, tag=tag); etched(P, panes, ink, lambda x, y: 0.8, -45, 2.4, 0.9, tag=tag + 1)
        big_outline(P, q, ink, lw); P.lines([(x0 - 2, y0 + wh + 1.5, x0 + ww + 2, y0 + wh + 1.5)], ink, lw * 1.3, 0.85)
    ww, wh = gw * 0.2, H * 0.13
    window(g0 + gw * 0.1, wall + H * 0.07, ww, wh, t + 21); window(g1 - gw * 0.1 - ww, wall + H * 0.07, ww, wh, t + 23)
    window(cx - ww * 0.35, ridge + (wall - ridge) * 0.45, ww * 0.7, wh * 0.6, t + 25)
    sx = near + dep[0] * 0.5 - side * ww * 0.4; sy = wall + dep[1] * 0.5 + H * 0.08
    window(sx - ww * 0.4, sy, ww * 0.8, wh, t + 27)
    dw, dh = gw * 0.2, H * 0.27; d0 = cx - dw / 2
    door = [(d0, yb), (d0 + dw, yb), (d0 + dw, yb - dh), (d0, yb - dh)]
    P.poly(door, ground); etched(P, [door], ink, lambda x, y: 0.7, 90, 2.2, 1.1, tag=t + 29)
    big_outline(P, door, ink, lw)
    P.lines([(d0 + 3, yb - dh + 5, d0 + dw - 3, yb - dh + 5), (d0 + 3, yb - dh * 0.55, d0 + dw - 3, yb - dh * 0.55)], ink, 0.8, 0.7)
    P.lines([(d0 - 5, yb + 1, d0 + dw + 5, yb + 1)], ink, lw * 1.6, 0.85)


def house_windows_d(x, yb, h, a0):
    """A crest row house's windows and door, cut in the ground colour (its own path), where the house is tall enough to read them."""
    if h < 14: return ""
    C = HOUSE; w = h * C["w"] * (0.9 + 0.2 * (0.5 + 0.5 * math.sin(a0 * 1.7))); wall = yb - h * C["wall"]; ww, wh = w * 0.16, h * 0.13
    d = ""
    for wx in (x - w * 0.3, x + w * 0.14):
        d += d_poly([(wx, wall + h * 0.1), (wx + ww, wall + h * 0.1), (wx + ww, wall + h * 0.1 + wh), (wx, wall + h * 0.1 + wh)])
    d += d_poly([(x - w * 0.06, yb), (x + w * 0.06, yb), (x + w * 0.06, yb - h * 0.26), (x - w * 0.06, yb - h * 0.26)])
    return d


class Pic:
    def __init__(self, paper, ink, accent, seed, hatch_k):
        self.paper, self.ink, self.accent = paper, ink, accent
        self.seed, self.hk = seed, hatch_k
        self.out = []; self.defs = []; self.nrng = 0
        self.simp = 0.0      # a hatch stroke's points within this many px of the straight line between their neighbours are left out (simplify)
        self.lit = None      # the hero is a lit member: its mark in this colour (hero_mark)

    def rng(self, tag):
        self.nrng += 1
        return random.Random(self.seed * 100003 + tag * 7919 + 17)

    def tone(self, s): return mix(self.paper, self.ink, s)

    # ---- plain shapes
    def poly(self, pts, colour, opacity=None):
        self.out.append(f'<path d="{d_poly(pts)}" fill="{colour}"' + (f' opacity="{n1(opacity) if opacity >= 0.1 else f"{opacity:.2f}"}"' if opacity is not None and opacity < 1 else "") + "/>")

    def path(self, d, colour, opacity=None, stroke=None, sw=None):
        a = f'<path d="{d}" fill="{colour}"'
        if stroke: a += f' stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"'
        if opacity is not None and opacity < 1: a += f' opacity="{opacity:.2f}"'
        self.out.append(a + "/>")

    def lines(self, segs, colour, width, opacity):
        """Straight strokes (x0, y0, x1, y1), one path."""
        d = "".join(f"M{n1(a)},{n1(b)}l{n1(r1(c) - r1(a))},{n1(r1(e) - r1(b))}" for a, b, c, e in segs)
        if d: self.out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{n1(width) if width >= .1 else width}" opacity="{opacity:.2f}"/>')

    def gradient(self, gid, y0, y1, fn, colour):
        """A band of `colour` over y0..y1 whose opacity is fn(y) (a vertical gradient: nine stops)."""
        stops = "".join(f'<stop offset="{i / 8:.3f}" stop-color="{colour}" stop-opacity="{fn(y0 + (y1 - y0) * i / 8):.3f}"/>' for i in range(9))
        self.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1">{stops}</linearGradient>')
        self.out.append(f'<path d="{d_poly([(XL, y0), (XR, y0), (XR, y1), (XL, y1)])}" fill="url(#{gid})"/>')

    # ---- tone-modulated hatching (the sample's engine.hatch: stroke width follows tone, clipped to a region)
    def hatch(self, inside, bbox, tone, angle, spacing, wmax, colour, wob=(40, 3.0), jitter=0.25, step=9.0, thr=0.04, gamma=1.0,
              alpha=1.0, wmin=0.5, tag=0, prec=0):
        k = self.hk
        if k <= 0: return
        wmax, wmin = wmax * (0.35 + 0.65 * k), wmin * (0.35 + 0.65 * k)
        rng = self.rng(tag + 1000); sc, amp = wob; p = [rng.uniform(0, 6.28) for _ in range(4)]
        th = math.radians(angle); dx, dy = math.cos(th), math.sin(th); nx, ny = -dy, dx
        x0, y0, x1, y1 = bbox; cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        om = [c[0] * nx + c[1] * ny for c in cs]; tm = [c[0] * dx + c[1] * dy for c in cs]
        groups = {}

        def at(o, t):
            x, y = o * nx + t * dx, o * ny + t * dy
            if amp: return x + amp * math.sin(6.283 * (x * .7 + y * .3) / sc + p[0]), y + amp * math.sin(6.283 * (y * .8 - x * .25) / sc + p[1])
            return x, y

        def ev(o, t):
            x, y = at(o, t)
            if not inside(x, y): return 0.0
            v = tone(x, y)
            return v if v > thr else 0.0

        def bound(o, ta, tb):      # the edge between an off sample ta and an on sample tb
            for _ in range(4):
                tm_ = (ta + tb) / 2
                if ev(o, tm_) > 0: tb = tm_
                else: ta = tm_
            return tb

        def flush(run):
            if len(run) < 2: return
            cur = [run[0]]; key = None
            for pt in run[1:]:
                t = pt[2]; w = max(wmin, wmax * min(1.0, t) ** gamma); a = max(0.12, min(1.0, 0.10 + 1.35 * t) * alpha)
                kk = (max(0.2, round(w / 0.2) * 0.2), round(a * 8) / 8)
                if key is None: key = kk
                if kk != key:
                    cur.append(pt)
                    if len(cur) > 1: groups.setdefault(key, []).append(cur)
                    cur = [pt]; key = kk
                else: cur.append(pt)
            if len(cur) > 1 and key: groups.setdefault(key, []).append(cur)

        o = min(om)
        while o < max(om):
            o += spacing * (1 + rng.uniform(-jitter, jitter))
            run = []; prev_t = None; prev_v = 0.0; t = min(tm)
            while t <= max(tm) + step:
                v = ev(o, t)
                if v > 0:
                    if not run and prev_t is not None:
                        tb = bound(o, prev_t, t); bx, by = at(o, tb); run.append((bx, by, v))
                    x, y = at(o, t); run.append((x, y, v))
                elif run:
                    ta, te = prev_t, t
                    for _ in range(4):
                        tm_ = (ta + te) / 2
                        if ev(o, tm_) > 0: ta = tm_
                        else: te = tm_
                    bx, by = at(o, ta); run.append((bx, by, prev_v)); flush(run); run = []
                prev_t, prev_v = t, v; t += step
            if run: flush(run)
        for (w, a), runs in sorted(groups.items()):
            d = "".join(d_line(simplify([(x, y) for x, y, _ in r], self.simp), prec) for r in runs)
            if d: self.out.append(f'<path d="{d}" fill="none" stroke="{colour}" stroke-width="{n1(w) if w >= 1 else f"{w:.1f}"}" opacity="{a:.2f}"/>')


def layout(n, k, rows, lit_scale, rng, x_lo=60.0, x_hi=960.0, keep_out=(GAP_X, TOWER_X)):
    """The members as units: [(kind, x, base_y, h, angle, row)] in sample px, the lit ones first (their own row on the nearest ridge) then the
    unlit ones spread evenly over the width (the spans in keep_out, beside the hero, skipped) in `rows` depth rows."""
    units = []
    zl, zr = LIT_ZONE
    if k:
        step = min(LIT_STEP, (zr - zl) / (k - 1)) if k > 1 else 0.0
        h = min(LIT_H * lit_scale, step * 0.95) if k > 1 else LIT_H * lit_scale
        cz = (zl + zr) / 2
        for j in range(k): units.append(("lit", cz + (j - (k - 1) / 2) * step, LIT_BASE, h, -math.pi / 2, 0))
    m = n - k
    if m:
        bad = list(keep_out)
        free = [(x_lo, x_hi)]
        for a, b in bad:
            nxt = []
            for lo, hi in free:
                if b <= lo or a >= hi: nxt.append((lo, hi)); continue
                if a > lo: nxt.append((lo, a))
                if b < hi: nxt.append((b, hi))
            free = nxt
        total = sum(hi - lo for lo, hi in free); d = total / m
        if d < MIN_GAP: return None, d
        sc = min(1.0, max(0.45, d / 22.0))
        for j in range(m):
            u = (j + 0.5) * d; x = None
            for lo, hi in free:
                if u <= hi - lo: x = lo + u; break
                u -= hi - lo
            units.append(("dark", x, None, sc, rng.uniform(0, 2 * math.pi), j % rows))
    return units, (zr - zl)


def rim_light(P, polys, ground, width=1.3):
    """The edges that face the sun, where the glow is, as thin ground-coloured strokes."""
    rim = []
    for q in polys:
        area = sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
        sgn = 1.0 if area > 0 else -1.0
        for i in range(len(q)):
            a, b = q[i], q[(i + 1) % len(q)]; ex, ey = b[0] - a[0], b[1] - a[1]; ln = math.hypot(ex, ey)
            if ln < 3: continue
            nx_, ny_ = sgn * ey / ln, -sgn * ex / ln; mxp, myp = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            sx, sy = SUN[0] - mxp, SUN[1] - myp; sd = math.hypot(sx, sy)
            if sd < SUN[2] + 80 and (nx_ * sx + ny_ * sy) / (sd + 1e-6) > 0.3: rim.append((a[0], a[1], b[0], b[1]))
    P.lines(rim, ground, width, 0.8)


def hero_hatch(P, polys, ink, tone=lambda x, y: 1.0, tag=5):
    """The hero's three hatch layers (steep, flat, a pale diagonal), clipped to its polygons; tone(x, y) scales them (a lighter face)."""
    hin, hbox = region(polys)
    P.hatch(hin, hbox, lambda x, y: 0.95 * tone(x, y), 84, 2.6, 1.55, ink, wob=(30, 1.2), thr=0.05, tag=tag)
    P.hatch(hin, hbox, lambda x, y: 0.76 * tone(x, y), 12, 3.2, 1.3, ink, wob=(30, 1.2), thr=0.05, tag=tag + 50)
    P.hatch(hin, hbox, lambda x, y: 0.4, 28, 4.6, 0.9, P.tone(T["hero_light"]), wob=(24, 1.0), thr=0.05, alpha=0.55, tag=tag + 52)


def hero_mark(P, part):
    """The accent on a lit hero (P.lit; nothing when it is unlit): the small part its drawing named (polygons), one flat fill over its hatch,
    edged in a thin ink line so it sits in the etching rather than on it."""
    if P.lit: P.path("".join(d_poly(q) for q in part), P.lit, stroke=P.ink, sw="1.1")


def courses(P, x0b, x1b, x0t, x1t, yb, yt, n):
    """Faint horizontal rings across a tapered shaft (its courses), one path."""
    segs = []
    for j in range(1, n):
        t = j / n; y = yt + (yb - yt) * t
        segs.append((x0t + (x0b - x0t) * t, y, x1t + (x1b - x1t) * t, y + 0.8))
    if P.hk > 0: P.lines(segs, P.tone(0.52), 0.8, 0.45)


def hero_turbine(P, ground, ink, seed):
    tn = P.tone
    tw0, tw1 = 11.0, 5.2
    tower = [(BASE[0] - tw0, BASE[1]), (BASE[0] + tw0, BASE[1]), (HUB[0] + tw1, HUB[1] + 6), (HUB[0] - tw1, HUB[1] + 6)]
    nacelle = [(HUB[0] - 18, HUB[1] - 8), (HUB[0] + 34, HUB[1] - 7), (HUB[0] + 38, HUB[1] + 6), (HUB[0] - 14, HUB[1] + 9)]
    blades = [blade_poly(HUB[0] - 14, HUB[1], math.radians(a), 182, root=9, chord=26, tip=2.2, lean=-4.0, n=16) for a in (-78, 42, 163)]
    hubc = [(HUB[0] - 14 + 12 * math.cos(i * math.pi / 8), HUB[1] + 12 * math.sin(i * math.pi / 8)) for i in range(16)]
    hero_polys = [tower, nacelle, hubc] + blades
    P.path("".join(d_poly(q) for q in hero_polys[:2]) + d_circle(HUB[0] - 14, HUB[1], 12) + "".join(d_poly(q) for q in blades), tn(T["hero"]))
    hero_hatch(P, hero_polys, ink)
    courses(P, BASE[0] - tw0, BASE[0] + tw0, HUB[0] - tw1, HUB[0] + tw1, BASE[1], HUB[1] + 6, 9)
    rim_light(P, [tower] + blades, ground)
    return [nacelle, hubc]      # the mark: the nacelle and the hub


def plume(P, ink, ground, x0, y0, length, rise, r0, r1, tone, alpha, tag, wave=14.0, lobes=True, parts=3):
    """A hatch-drawn smoke wisp: overlapping billows along a drifting line (filled paths, never the unit colour or the accent; paler toward the
    tail, which breaks into loose puffs), hatched along the drift and darker on its underside, its lobes' upper edges etched in thin ink and its top
    caught by the backlight."""
    rng = random.Random(P.seed * 53 + tag); ph = rng.uniform(0, 6.28); cs = []; t = 0.0
    while t < 1.0:
        r = (r0 + (r1 - r0) * t ** 0.8) * rng.uniform(0.7, 1.2)
        if not (t > 0.62 and rng.random() < 0.28 * t):          # the tail thins out into separate puffs
            side = rng.uniform(-0.45, 0.45) * r * (0.4 + t)
            cs.append((x0 + length * t + rng.uniform(-0.2, 0.2) * r, y0 - rise * t + wave * math.sin(t * 4.2 + ph) * t + side, r))
        t += max(0.004, r * rng.uniform(0.35, 0.6) / length)
    polys = [[(x + r * math.cos(i * math.pi / 10), y + r * math.sin(i * math.pi / 10)) for i in range(20)] for x, y, r in cs]
    for j in range(parts):      # paler toward the tail (each part its own path, one tone, falling opacity)
        sel = [c for c in cs if j / parts <= (c[0] - x0) / length < (j + 1) / parts or (j == parts - 1 and (c[0] - x0) / length >= 1)]
        if sel: P.path("".join(d_circle(x, y, r) for x, y, r in sel), P.tone(tone), alpha * (1 - 0.32 * j / max(1, parts - 1)))
    inn, box = region(polys)
    cy = lambda x: y0 - rise * min(1, max(0, (x - x0) / length))
    def tf(x, y):
        u = min(1.0, max(0.0, (x - x0) / length)); rr = r0 + (r1 - r0) * u ** 0.8
        return (0.16 + 0.66 * smooth(cy(x) - rr * 0.4, cy(x) + rr * 0.9, y)) * (1 - 0.6 * u)
    ang = -math.degrees(math.atan2(rise, length))
    P.hatch(inn, box, tf, ang, 2.7, 1.0, ink, wob=(26, 1.6), thr=0.06, alpha=0.8, tag=tag)
    P.hatch(inn, box, lambda x, y: tf(x, y) - 0.25, ang + 62, 3.4, 0.8, ink, wob=(26, 1.6), thr=0.05, alpha=0.6, tag=tag + 1)
    if not lobes: return
    arcs, glow = [], []
    for i, (x, y, r) in enumerate(cs):
        a_run, g_run = [], []
        for j in range(15):
            th = math.pi * (1.05 + 0.9 * j / 14); px, py = x + r * math.cos(th), y + r * math.sin(th)
            hid_later = any((px - xx) ** 2 + (py - yy) ** 2 < (rr * 0.97) ** 2 for xx, yy, rr in cs[i + 1:i + 6])
            hid_any = hid_later or any((px - xx) ** 2 + (py - yy) ** 2 < (rr * 0.97) ** 2 for xx, yy, rr in cs[max(0, i - 6):i])
            if hid_later:
                if len(a_run) > 1: arcs.append(a_run)
                a_run = []
            else: a_run.append((px, py))
            if hid_any:
                if len(g_run) > 1: glow.append(g_run)
                g_run = []
            else: g_run.append((px, py))
        if len(a_run) > 1: arcs.append(a_run)
        if len(g_run) > 1: glow.append(g_run)
    if arcs: P.out.append(f'<path d="{"".join(d_line(r_) for r_ in arcs)}" fill="none" stroke="{ink}" stroke-width="0.7" opacity="{0.4 * alpha:.2f}"/>')
    if glow: P.out.append(f'<path d="{"".join(d_line(r_) for r_ in glow)}" fill="none" stroke="{ground}" stroke-width="1.2" opacity="0.70"/>')


def streak(P, ink, ground, x0, x1, y, th, tone, alpha, tag, tilt=0.0):
    """A thin cloud bank: a lens across the sky whose top rolls in a few low billows, hatched flat and darker underneath (no topic meaning)."""
    rng = random.Random(P.seed * 59 + tag); n = 80; top, bot = [], []; ph = rng.uniform(0, 6.28)
    bumps = [(rng.uniform(0.08, 0.92), rng.uniform(0.04, 0.11), rng.uniform(0.35, 1.0)) for _ in range(rng.randint(5, 8))]     # (centre, width, height) of each billow
    for i in range(n + 1):
        u = i / n; x = x0 + (x1 - x0) * u; yc = y + tilt * u; env = math.sin(math.pi * u) ** 0.6
        bump = max([0.0] + [hh * math.sqrt(max(0.0, 1 - ((u - c) / w) ** 2)) for c, w, hh in bumps])
        top.append((x, yc - th * env * (0.22 + 0.78 * bump))); bot.append((x, yc + th * 0.35 * env * (1 + 0.2 * math.sin(u * 17 + ph))))
    q = top + bot[::-1]; P.poly(q, P.tone(tone), alpha)
    inn, box = region([q])
    P.hatch(inn, box, lambda x_, y_: 0.2 + 0.5 * smooth(y - th * 0.5, y + th * 0.35, y_ - tilt * (x_ - x0) / (x1 - x0)), math.degrees(math.atan2(tilt, x1 - x0)), 2.3, 0.9, ink,
            wob=(60, 0.8), thr=0.05, alpha=0.65, tag=tag)
    P.lines([(top[i][0], top[i][1], top[i + 1][0], top[i + 1][1]) for i in range(n)], ground, 1.0, 0.6)


STACK_X, STACK_TOP, STACK_W = 598.0, 118.0, (27.0, 16.0)


def hero_stack(P, ground, ink, seed):
    """The big chimney, backlit, under a pale hatched plume that drifts right across the sun (where the turbine's blades were) and two thinner wisps."""
    tn = P.tone; cx, top = STACK_X, STACK_TOP; wb, wt = STACK_W; yb = BASE[1]
    plume(P, ink, ground, cx + 40, top - 26, 520, 58, 12, 44, 0.34, 0.8, 301, wave=18)        # the main plume, older and paler toward its tail
    plume(P, ink, ground, cx + 2, top - 6, 170, 24, 12, 24, 0.42, 0.92, 311, wave=6, parts=1)   # where it leaves the rim
    plume(P, ink, ground, cx + 230, top - 84, 420, 18, 4, 10, 0.24, 0.55, 321, wave=8, lobes=False)    # a thin high wisp
    plume(P, ink, ground, cx + 140, top + 74, 360, -20, 4, 8, 0.2, 0.45, 331, wave=5, lobes=False)      # and a low one across the sun
    lip = top + 14
    shaft = [(cx - wb, yb), (cx + wb, yb), (cx + wt, lip), (cx - wt, lip)]
    rim = [(cx - wt - 6, lip + 1), (cx + wt + 6, lip + 1), (cx + wt + 4.5, top), (cx - wt - 4.5, top)]
    under = [(cx - wt - 3, lip + 7), (cx + wt + 3, lip + 7), (cx + wt + 3, lip), (cx - wt - 3, lip)]
    polys = [shaft, rim, under]
    P.path("".join(d_poly(q) for q in polys), tn(T["hero"]))
    w_at = lambda y: wt + (wb - wt) * (y - lip) / (yb - lip)
    bands = [(lip + 26, lip + 38), (lip + 52, lip + 60)]
    for y0, y1 in bands: P.poly([(cx - w_at(y0), y0), (cx + w_at(y0), y0), (cx + w_at(y1), y1), (cx - w_at(y1), y1)], tn(0.46), 0.75)
    inband = lambda y: any(y0 <= y <= y1 for y0, y1 in bands)
    hero_hatch(P, polys, ink, tone=lambda x, y: (0.55 if inband(y) else 1.0) * (0.75 + 0.25 * smooth(cx - wb, cx + wb * 0.3, x)))
    courses(P, cx - wb, cx + wb, cx - wt, cx + wt, yb, lip, 22)
    rim_light(P, [shaft, rim], ground)
    ladder = [(cx + w_at(y) - 5, y, cx + w_at(y) - 1.5, y) for y in [lip + 70 + 7 * i for i in range(30)] if y < yb - 20]
    if P.hk > 0: P.lines(ladder + [(cx + w_at(lip + 70) - 5, lip + 70, cx + w_at(yb - 20) - 5, yb - 20)], tn(0.5), 0.7, 0.6)
    return [rim, under]      # the mark: the cap (the rim and its collar)


POST_X = 598.0


def hero_post(P, ground, ink, seed):
    """A plain obelisk on a stepped plinth, backlit (its sun-side face a shade lighter), with two thin cloud streaks across the sun: no topic meaning."""
    tn = P.tone; cx = POST_X
    streak(P, ink, ground, 480, 990, 200, 26, 0.28, 0.8, 401, tilt=-10)
    streak(P, ink, ground, 640, 1050, 270, 15, 0.22, 0.65, 411, tilt=6)
    streak(P, ink, ground, 300, 620, 150, 14, 0.2, 0.6, 421, tilt=-4)
    p1 = [(cx - 52, 406), (cx + 52, 406), (cx + 52, 384), (cx - 52, 384)]
    p2 = [(cx - 40, 385), (cx + 40, 385), (cx + 40, 366), (cx - 40, 366)]
    yb, yt, apex = 366.0, 136.0, (cx + 3, 98.0); sb, st = 23.0, 14.5; rb, rt = cx + 6, cx + 4
    left = [(cx - sb, yb + 0.5), (rb, yb + 0.5), (rt, yt), apex, (cx - st, yt)]
    right = [(rb, yb + 0.5), (cx + sb, yb + 0.5), (cx + st, yt), apex, (rt, yt)]
    P.path(d_poly(p1) + d_poly(p2) + d_poly(left), tn(T["hero"]))
    P.path(d_poly(right), tn(0.56))
    ridge = lambda y: rb + (rt - rb) * (yb - y) / (yb - yt)
    hero_hatch(P, [p1, p2, left, right], ink, tone=lambda x, y: 0.62 if (x > ridge(y) and y > yt) or (y <= yt and x > apex[0]) else 1.0)
    courses(P, cx - sb, cx + sb, cx - st, cx + st, yb, yt, 14)
    rim_light(P, [right, p1, p2], ground)
    if P.hk > 0: P.lines([(cx - 52, 384.4, cx + 52, 384.4), (cx - 40, 366.4, cx + 40, 366.4), (cx - st, yt, cx + st, yt)], ground, 1.0, 0.55)
    return [[(cx - st, yt), (cx + st, yt), apex]]      # the mark: the capstone


PYLON_X, PYLON_H = 598.0, 300.0                 # the near tower: centre and height (its peak at about y 89, its legs over the sun's left half)
PYLON_FAR = ((845.0, 0.45),)                    # the span the small units keep clear of, right of the near tower, where its wires fall away (no far tower is drawn: it would be counted as a member)
PYLON_RUN = 0.42                                # the wires leave the right edge this share of the way down from their insulator to the mid ridge
PYLON_BODY = (0.36, 0.55, 0.75, 0.62)          # the near tower's shaded body: fill tone, its opacity, the hatch's tone, the sun-side face's share of it


def catenary(x0, y0, x1, y1, sag, n=24):
    """A hanging wire from (x0, y0) to (x1, y1): the chord lowered by `sag` at its middle (a parabola, close enough to the catenary at these sags)."""
    return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + 4 * sag * t * (1 - t)) for t in (i / n for i in range(n + 1))]


def hero_pylon(P, ground, ink, seed):
    """A lattice transmission tower, backlit against the sun (the sun shows through its open panels), its wires sagging off the left edge toward
    the viewer and away to the right, down toward the far ridge, where the line runs on unseen (no far tower: the opening is a tally and a far
    tower would be one more member to count); each arm tip carries an insulator string of beads. The legs carry the hero's hatch and rim light;
    the hairline members carry none. A lit hero's shaded body is the lit colour."""
    tn = P.tone; cx, yb, h = PYLON_X, BASE[1], PYLON_H
    ridge = getattr(P, "ridge", None) or (lambda x: 340.0)
    m = pylon_members(cx, yb, h, 7.0, 2.4, 1.8, 2.8)
    legs = [bar_poly(*b) for b in m[:2]]
    drops = [(cx + sg * w * h, yb - f * h) for f, w in zip(PY_ARMS, PY_ARM_W) for sg in (-1, 1)]
    beads = "".join(d_circle(px, py + 5 + 3.6 * j, 2.3 - 0.15 * j) for px, py in drops for j in range(5))
    strings = [(px, py, px, py + 22.0, 1.3) for px, py in drops]
    # the body's far faces and the lattice behind the near one, read through its panels: a shaded mass between the legs (a pale fill and the
    # hero's hatch, the face toward the sun lighter, as the obelisk's), so the tower carries the turbine shaft's weight; the near lattice over it
    hb, ht = PY_BW * h, PY_TW * h; body = [(cx - hb, yb + 0.5), (cx + hb, yb + 0.5), (cx + ht, yb - h), (cx - ht, yb - h)]
    P.poly(body, tn(PYLON_BODY[0]), PYLON_BODY[1])
    hero_hatch(P, [body], ink, tone=lambda x, y: PYLON_BODY[2] * (PYLON_BODY[3] if x > cx else 1.0), tag=541)
    P.path("".join(d_poly(bar_poly(*b)) for b in m + strings) + beads, tn(T["fg"]))      # near-black: hairline members hold no hatch to darken them
    hero_hatch(P, legs, ink)
    rim_light(P, legs, ground, width=1.0)
    # the wires: from each string's foot to the next tower's matching tip and on; toward the viewer off the left edge, higher and slacker
    ends = [(px, py + 22.0) for px, py in drops]
    near = [d_line(catenary(XL, py - 70 - 18 * (j % 2), px, py, 26)) for j, (px, py) in enumerate(ends)]
    away = [d_line(catenary(px, py, XR, py + PYLON_RUN * (ridge(XR) - py), 22)) for px, py in ends]
    for ds, w, a in ((near, 1.1, 0.9), (away, 0.8, 0.8)):
        P.out.append(f'<path d="{"".join(ds)}" fill="none" stroke="{ink}" stroke-width="{w}" opacity="{a:.2f}"/>')
    half = lambda f: (PY_BW + (PY_TW - PY_BW) * f) * h; Y = lambda f: yb - f * h; f0 = PY_ARMS[1]      # the mark: the head, from the middle cross-arm to the peak
    return [[(cx - half(f0), Y(f0)), (cx + half(f0), Y(f0)), (cx + half(1), Y(1)), (cx, Y(PY_PEAK)), (cx - half(1), Y(1))]]


# the unit shapes by name (the caller's topic table names one): its small unit, its far unit (the band's far hills; the opening's far ridge has none), its hero (it draws itself and returns the small part the accent marks when it is lit), the spans no
# small unit stands in (beside the hero), and the pale smoke over each unit (none for most)
UNITS = {
    "turbine": dict(unit=turbine_d, tiny=tiny_turbine_d, hero=hero_turbine, keep_out=(GAP_X, TOWER_X), puff=None),
    "stack": dict(unit=stack_d, tiny=tiny_stack_d, hero=hero_stack, keep_out=((STACK_X - 36.0, STACK_X + 36.0),), puff=stack_puff_d),
    "post": dict(unit=post_d, tiny=tiny_post_d, hero=hero_post, keep_out=((POST_X - 56.0, POST_X + 56.0),), puff=None),
    "pylon": dict(unit=pylon_d, tiny=tiny_pylon_d, hero=hero_pylon, keep_out=((PYLON_X - 80.0, PYLON_X + 80.0), (PYLON_FAR[0][0] - 26.0, PYLON_FAR[0][0] + 26.0)), puff=None),
    # the band-only pieces: no opening hero yet (draw() says unavailable for them)
    # (each with its band's foreground piece, big, and the house its rows' windows cut in the ground colour, detail)
    "solar": dict(unit=solar_d, tiny=tiny_solar_d, hero=None, keep_out=(), puff=None, big=big_solar),
    "cooling": dict(unit=cooling_d, tiny=tiny_cooling_d, hero=None, keep_out=(), puff=cooling_puff_d, big=big_cooling),
    "house": dict(unit=house_d, tiny=tiny_house_d, hero=None, keep_out=(), puff=None, big=big_house, detail=house_windows_d),
}


def noise2(rng, amp, scale):
    p = [rng.uniform(0, 6.28) for _ in range(4)]
    return lambda x, y: amp * (0.6 * math.sin(6.283 * x / scale + p[0] + 0.6 * math.sin(6.283 * y / (1.3 * scale) + p[1])) + 0.4 * math.sin(6.283 * y / (0.8 * scale) + p[2] + 0.5 * math.sin(6.283 * x / (1.7 * scale) + p[3])))


def edge_rings(cover, w, h, ground, step=None):
    """The edge fade over a w x h frame: ground-coloured rings with ragged inner edges, each the frame less the region where cover(x, y)
    stays under its level (found along 320 rays from the centre at equal angles, or, with `step`, along rays to points `step` px apart on
    the frame's edge, which keeps a wide frame's long edges as finely cut as its short ones), so the picture fades into the page's ground
    (no filter, no image). The rays run counter-clockwise from the right edge's middle."""
    levels = [round(1 - (1 - i / 27.0) ** 1.7, 4) for i in range(1, 27)] + [0.999]
    cx, cy = w / 2, h / 2; rmax = math.hypot(cx, cy) + 5; prev = 0.0; ringp = []
    if step:
        edge = [(w, h / 2), (w, 0), (0, 0), (0, h), (w, h), (w, h / 2)]; dirs = []
        for (x0, y0), (x1, y1) in zip(edge[:-1], edge[1:]):
            m = max(1, int(round(math.hypot(x1 - x0, y1 - y0) / step)))
            for j in range(m):
                ex, ey = x0 + (x1 - x0) * j / m - cx, y0 + (y1 - y0) * j / m - cy; r = math.hypot(ex, ey); dirs.append((ex / r, ey / r))
    else:
        dirs = [(math.cos(-2 * math.pi * i / 320), math.sin(-2 * math.pi * i / 320)) for i in range(320)]
    for lv in levels:
        pts = []
        for c, s in dirs:
            lo, hi = 0.0, rmax
            for _ in range(11):
                mid_ = (lo + hi) / 2
                if cover(cx + mid_ * c, cy + mid_ * s) < lv: lo = mid_
                else: hi = mid_
            pts.append((min(w, max(0, cx + hi * c)), min(h, max(0, cy + hi * s))))
        a = (lv - prev) / (1 - prev); prev = lv
        ringp.append(f'<path d="M0,0L{w},0L{w},{h}L0,{h}Z{d_line(pts, 0)}Z" fill="{ground}"' + (f' opacity="{a:.2f}"' if a < 0.995 else "") + "/>")
    return ringp


def draw(n, k, accent, ground, ink, knobs, seed=21, max_lit=14, unit="turbine"):
    """n units, k of them lit (the caller's recounted numbers); ground and ink are the page's hex colours; knobs: sun (grey|none), rows (1-3),
    lit_scale (1-2), outline (on|off), hatch (0-1); unit: a shape of UNITS (turbine, stack, post, pylon). Returns {"inner", "composition", "seconds"},
    or {"unavailable": why}."""
    t0 = time.time()
    if unit not in UNITS: return {"unavailable": f"etch: no {unit!r} unit (the etching draws {', '.join(UNITS)})"}
    U = UNITS[unit]
    if U["hero"] is None: return {"unavailable": f"etch: the {unit!r} unit is a band piece and has no opening hero"}
    if k > max_lit: return {"unavailable": f"etch: {k} lit units, the nearest ridge holds {max_lit}"}
    ink = etch_ink(ground, ink)
    P = Pic(ground, ink, accent, seed, float(knobs["hatch"]))
    rng = P.rng(1)
    rows, ls = int(knobs["rows"]), float(knobs["lit_scale"])
    P.lit = accent if k else None      # the hero is a member: the first lit one when any is lit, so the rows draw n - 1 units, k - 1 of them lit
    units, info = layout(n - 1, max(k - 1, 0), rows, ls, random.Random(seed * 31 + 5), keep_out=U["keep_out"])
    if units is None: return {"unavailable": f"etch: {n - 1 - max(k - 1, 0)} unlit units would stand {info:.1f} px apart, the least is {MIN_GAP}"}
    tn = P.tone
    far = ridge_fn(random.Random(seed * 13 + 11), 300, 16); mid = ridge_fn(random.Random(seed * 13 + 33), 338, 22)
    xs = [XL + 4 * i for i in range(int((XR - XL) / 4) + 2)]
    BOT = 470.0
    fx = [(x, far(x)) for x in xs]; mx = [(x, mid(x)) for x in xs]
    under = lambda pts: pts + [(pts[-1][0], BOT), (pts[0][0], BOT)]
    far_in = lambda x, y: y > far(x)
    mid_in = lambda x, y: y > mid(x)
    full = (XL, 0, XR, 440)

    # ---- sky: faint horizontal haze lines, denser toward the horizon
    P.hatch(lambda x, y: True, (XL, 20, XR, 345), lambda x, y: smooth(20, 305, y) ** 2.0 * 0.62, 0.0, 3.4, 1.25, tn(T["sky"]), wob=(70, 1.2), thr=0.02, step=24.0, tag=1)

    # ---- sun: halo strokes, grey disc, etched bands (paper gaps widening toward the bottom)
    if knobs["sun"] == "grey":
        sr = random.Random(seed * 17 + 5); segs = []
        for _ in range(620):
            a = sr.uniform(math.pi * 1.0, math.pi * 2.0 + 0.4) if sr.random() < 0.8 else sr.uniform(0, math.pi)
            r0 = SUN[2] + sr.uniform(3, 14); ln = sr.uniform(3, 38) * sr.uniform(0.1, 1) ** 2.2
            if SUN[1] + r0 * math.sin(a) > 330: continue
            segs.append((SUN[0] + r0 * math.cos(a), SUN[1] + r0 * math.sin(a), SUN[0] + (r0 + ln) * math.cos(a), SUN[1] + (r0 + ln) * math.sin(a)))
        P.lines(segs, tn(T["halo"]), 0.7, 0.55)
        P.path(d_circle(SUN[0], SUN[1], SUN[2]), tn(T["sun"]), 0.95)
        inside_sun = lambda x, y: (x - SUN[0]) ** 2 + (y - SUN[1]) ** 2 < SUN[2] ** 2
        P.hatch(inside_sun, (SUN[0] - SUN[2], SUN[1] - SUN[2], SUN[0] + SUN[2], SUN[1] + SUN[2]), lambda x, y: 0.4, -38, 2.6, 0.9, tn(T["sun_hatch"]), wob=(30, 1.5), thr=0.01, alpha=0.7, tag=2)
        gr = random.Random(seed * 19 + 1)
        for kk in range(26):
            yy = 215 + (kk ** 1.35) * 4.2; w = 0.7 + kk * 0.17; y0, y1 = yy - w / 2, yy + w / 2
            if y0 > SUN[1] + SUN[2]: break
            def chord(y):
                dy = y - SUN[1]
                if abs(dy) >= SUN[2]: return None
                hw = math.sqrt(SUN[2] ** 2 - dy * dy); return SUN[0] - hw, SUN[0] + hw
            c0, c1 = chord(max(y0, SUN[1] - SUN[2] + 1)), chord(min(y1, SUN[1] + SUN[2] - 1))
            if c0 and c1: P.poly([(c0[0], y0), (c0[1], y0), (c1[1], y1), (c1[0], y1)], ground, 0.9)

    # ---- far ridge: a haze mass in plain hatch (no tiny units: the opening is a tally, a shape there would be counted as a member)
    P.poly(under(fx), tn(T["far_fill"] * MASS_K))
    P.hatch(far_in, (XL, 280, XR, 395), lambda x, y: 0.45 + 0.2 * smooth(300, 360, y), 14, 2.8, 1.3, tn(T["far_hatch"]), wob=(40, 1.5), thr=0.05, tag=3)
    P.gradient("etch-m1", 300, 395, lambda y: smooth(300, 345, y) * (1 - smooth(345, 395, y)) * 0.55 * 0.8, ground)

    # ---- mid ridge: dark mass; the unlit units stand on and behind it
    P.poly(under(mx), tn(T["mid_fill"] * MASS_K)); cap = stroke_cap(tn(T["mid_fill"] * MASS_K), tn(T["mid_hatch"]))
    P.hatch(mid_in, (XL, 290, XR, 440), lambda x, y: 0.75 + 0.2 * smooth(340, 400, y), -12, 2.8, 1.7, tn(T["mid_hatch"]), wob=(36, 1.8), thr=0.05, alpha=cap, tag=4)
    P.hatch(mid_in, (XL, 330, XR, 440), lambda x, y: 0.5 * smooth(350, 410, y), 68, 3.2, 1.3, tn(T["mid_hatch"]), wob=(36, 1.8), thr=0.05, alpha=cap, tag=44)
    lit_zone = (LIT_ZONE[0] - 30, LIT_ZONE[1] + 30); puffs = ""
    for kind, x, yb, h, a0, row in units:
        if kind != "dark": continue
        crest = mid(x); inz = lit_zone[0] < x < lit_zone[1]
        if inz: base, hh = ROWS_IN[row]
        else: off, hh = ROWS_OUT[row]; base = crest + off
        hh *= h        # for an unlit unit h is its size factor
        base += rng.uniform(-2, 2)
        P.out.append(MEMBER.format(tn(T["unit"]))); P.path(U["unit"](x, base, hh, a0), tn(T["unit"])); P.out.append("</g>")
        if U["puff"]: puffs += U["puff"](x, base, hh, a0, n=3)
    if puffs: P.path(puffs, tn(0.30), 0.55)
    P.gradient("etch-m2", 335, 410, lambda y: smooth(335, 372, y) * (1 - smooth(372, 410, y)) * 0.35 * 0.8, ground)
    # the lit units are drawn over the mist so the accent stays the accent
    for kind, x, yb, h, a0, row in units:
        if kind != "lit": continue
        d = U["unit"](x, yb, h, a0)
        if U["puff"]: P.path(U["puff"](x, yb, h, a0), tn(0.26), 0.7)
        P.out.append(MEMBER.format(accent))
        if knobs["outline"] == "on": P.path(d, "none", stroke=ink, sw="1.4")
        P.path(d, accent); P.out.append("</g>")

    # ---- the hero, backlit: one member (the first lit one when any is lit), its own paths in one member group
    P.ridge, P.far = mid, far      # a hero that runs things on to the ridges (the pylon's wires) reads them here
    P.out.append(MEMBER.format(P.lit or tn(T["hero"]))); hero_mark(P, U["hero"](P, ground, ink, seed)); P.out.append("</g>")

    # ---- the knoll under the hero and the dark foreground masses (jagged)
    fill, facet = tn(T["fg"] * MASS_K), tn(T["facet"] * MASS_K); cap = stroke_cap(fill, ink)

    def foreground(pts, tag, base=0.9):
        P.poly(pts, fill)
        inn, box = region([pts]); tf = lambda x, y: base * (0.65 + 0.35 * smooth(300, 430, y))
        P.hatch(inn, box, tf, -20, 2.9, 1.7, ink, wob=(25, 2.0), thr=0.05, alpha=cap, tag=tag)
        P.hatch(inn, box, lambda x, y: tf(x, y) * 0.85, 55, 3.4, 1.5, ink, wob=(25, 2.0), thr=0.05, alpha=cap, tag=tag + 1)
        return inn, box

    def jagged(x0, x1, ytop, bottom, cnt, tag, jit=9):
        jr = random.Random(seed * 29 + tag); xs_ = [x0 + (x1 - x0) * i / (cnt - 1) for i in range(cnt)]
        ys_ = [ytop(x) + jr.uniform(-jit, jit) for x in xs_]
        return xs_, ys_, list(zip(xs_, ys_)) + [(x1, bottom), (x0, bottom)]

    kx = [430 + 5 * i for i in range(75)]; ky = [388 + 24 * ((x - 590) / 200) ** 2 + 3 * math.sin(x / 17) for x in kx]
    foreground(list(zip(kx, ky)) + [(800, 460), (430, 460)], 61)
    lx, ly, lp = jagged(XL, 360, lambda x: 330 + 0.26 * x - 70 * math.exp(-((x - 20) / 130) ** 2), 460, 34, 71, jit=7)
    foreground(lp, 72, 1.0)
    fr2 = random.Random(seed * 37 + 8); lin, _ = region([lp])
    for i in range(7):
        j = fr2.randrange(2, len(lx) - 3)
        tri = [(lx[j], ly[j]), (lx[j + 2], ly[j + 2]), (lx[j + 1] + fr2.uniform(-8, 12), ly[j + 1] + fr2.uniform(24, 55))]
        P.poly(tri, facet, 0.6)
        tin, tbox = region([tri]); ang = 40 + fr2.uniform(-15, 15)
        P.hatch(tin, tbox, lambda x, y: 0.55, ang, 2.6, 1.3, ink, wob=(18, 1.5), thr=0.02, alpha=stroke_cap(facet, ink), tag=90 + i)
    rx, ry, rp = jagged(780, XR, lambda x: 392 - 55 * math.exp(-((x - 1000) / 90) ** 2), 460, 24, 73, jit=9)
    foreground(rp, 74, 1.0)
    bx = [XL + 6 * i for i in range(int((XR - XL) / 6) + 2)]; by = [418 + 8 * math.sin(x / 55) + 5 * math.sin(x / 17 + 1) for x in bx]
    foreground(list(zip(bx, by)) + [(bx[-1], 470), (bx[0], 470)], 75)

    # ---- paper grain: specks, dark ones everywhere, pale ones over the dark masses
    sr = random.Random(seed * 41 + 9)
    dark = "".join(f"M{n1(sr.uniform(XL, XR))},{n1(sr.uniform(0, 440))}l{n1(sr.uniform(0.6, 1.8))},{n1(sr.uniform(-0.3, 0.3))}" for _ in range(520))
    pale = "".join(f"M{n1(sr.uniform(XL, XR))},{n1(sr.uniform(330, 440))}l{n1(sr.uniform(0.6, 1.6))},{n1(sr.uniform(-0.3, 0.3))}" for _ in range(260))
    P.out.append(f'<path d="{dark}" fill="none" stroke="{ink}" stroke-width="0.7" opacity="0.14"/>')
    P.out.append(f'<path d="{pale}" fill="none" stroke="{ground}" stroke-width="0.7" opacity="0.30"/>')
    inner = f'<g transform="translate({n1(OX)},0) scale({S:.5f})"><defs>{"".join(P.defs)}</defs>' + "".join(P.out) + "</g>"

    # ---- edges fade to the ground: ground-coloured rings with ragged inner edges (cover = 1 - fade, the sample's four smoothsteps and noise)
    nr = random.Random(seed * 43 + 2); na, nb = noise2(nr, 16 * S, 50 * S), noise2(nr, 3 * S, 22 * S)
    def cover(x, y):
        z = na(x, y) + nb(x, y)
        return 1.0 - smooth(12 * S, 120 * S, x + z) * smooth(12 * S, 120 * S, CW - x + z) * smooth(0, 55 * S, y + 0.6 * z) * smooth(6 * S, 42 * S, CH - y + 0.6 * z)
    ringp = edge_rings(cover, CW, CH, ground)
    inner += "".join(ringp)
    return {"inner": inner, "seconds": round(time.time() - t0, 2),
            "composition": dict(layout=f"etch-{n}of{k}", unit=unit, objects=n, lit=k, rows=rows, lit_scale=ls, sun=knobs["sun"], outline=knobs["outline"], hatch=float(knobs["hatch"]))}


# ---------------------------------------------------------------------------------------------------------------------------------
# The mid-page band: a full-width landscape in the same craft and palette as the opening (hatching, ridges, mist, specks, edges fading to
# the ground), with no hero, no accent and no count. A valley closes at the centre between two ridges; rows of the topic's unit stand
# along both crests in perspective (taller toward the edges), tiny far ones on a pale far ridge; in the valley the topic's second motif:
# the turbine's a dam across the valley holding a reservoir, any other unit's a plain river. It is the hand-made sample's band (a PIL
# drawing, 1440 x 400) ported to SVG paths in its own coordinates. Its units are scenery: their number is fixed by the layout, never by a
# finding, and they are one path per tone, so nothing in the band is counted. Its colours are the page's ground and ink and greys between.
BW, BH = 1440, 400
BAND_SIMP = 0.5     # the band's hatch strokes simplified to within half a frame px (simplify): it stands at 0.79 of its frame on the page
BVX, BVY = 752.0, 214.0            # where the valley closes (the river's vanishing point)
DAM0, DAM1 = 252.0, 302.0          # the dam's crest and foot
B_ROWS = ((110.0, 690.0, 17), (830.0, 1330.0, 15))     # the two crest rows: (first x, last x, units), fixed (scenery, not data)
B_UNIT_H = dict(turbine=1.0, stack=0.62, post=0.72, pylon=0.62, solar=0.5, cooling=0.62, house=0.46)    # a unit's height on the crest as a share of a turbine's (a chimney, pillar or tower reads taller; a panel table or a house lower)
# shares of the way from the paper to the ink of each tone (the sample band's greys on its paper)
BT = dict(sky=0.49, far_fill=0.13, far_hatch=0.58, far_unit=0.49, ridge=0.46, ridge_hatch=1.0, unit=0.96, water=0.68, river=0.72, river2=0.77,
          dam=0.23, dam_hatch=0.86, dam_cross=0.91, dam_shade=1.0, abut=0.74, fg=0.9, facet=0.4, puff=0.3)


def crest_l(x): return 96 + 0.19 * min(x, 700) + 10 * math.sin(x / 90) + 5 * math.sin(x / 31 + 1)
def crest_r(x): return 220 - 0.2 * max(x - 800, 0) + 9 * math.sin(x / 80 + 2) + 5 * math.sin(x / 27)
def crest_far(x): return 178 + 14 * math.sin(x / 120 + 1) + 6 * math.sin(x / 41) + 8 * math.sin(x / 300)


def river_mid(y):
    u = max(0.0, (y - BVY) / (BH - BVY)); return BVX - 70 * math.sin(u * 2.6) * u + 40 * u


def river_half(y):
    u = max(0.0, (y - BVY) / (BH - BVY)); return 5 + 175 * u ** 1.35


def band_grad(P, gid, box, fn, colour, horizontal=False):
    """A box (x0, y0, x1, y1) of `colour` whose opacity is fn(t) along y (or x), t from 0 to 1: a linear gradient of nine stops."""
    x0, y0, x1, y1 = box
    stops = "".join(f'<stop offset="{i / 8:.3f}" stop-color="{colour}" stop-opacity="{max(0.0, min(1.0, fn(i / 8))):.3f}"/>' for i in range(9))
    P.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="{1 if horizontal else 0}" y2="{0 if horizontal else 1}">{stops}</linearGradient>')
    P.out.append(f'<path d="{d_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])}" fill="url(#{gid})"/>')


def wobbly(rng, pts, jx=1.4, jy=1.0, step=6.0):
    """A hand-drawn bank line through pts: the segments cut every `step` px, each point jittered."""
    out = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(1, n + 1):
            t = k / n; out.append((x0 + (x1 - x0) * t + rng.uniform(-jx, jx), y0 + (y1 - y0) * t + rng.uniform(-jy, jy)))
    return out


def band_rows(seed, unit):
    """[(x, foot y, height, angle)] of the units on the two crest rows, in perspective (taller away from the valley); a unit whose pieces
    steam (the cooling tower) leaves the crest open over each medium piece's steam (steam_gap)."""
    hl = lambda x: 16 + 62 * min(1.0, max(0.0, (700 - x) / 450)) ** 1.15
    hr = lambda x: 13 + 66 * min(1.0, max(0.0, (x - 800) / 400)) ** 1.15
    ur = random.Random(seed * 67 + 21); out = []
    for (xa, xb, cnt), crest, hfn in zip(B_ROWS, (crest_l, crest_r), (hl, hr)):
        for j in range(cnt):
            x = xa + (xb - xa) * j / (cnt - 1) + ur.uniform(-6, 6); out.append((x, crest(x) + 2, hfn(x) * ur.uniform(0.9, 1.08) * B_UNIT_H[unit], ur.uniform(0, 6.28)))
    if UNITS[unit].get("big") is big_cooling:
        gaps = [steam_gap(x, yb, H) for x, yb, H, _ in big_places() if H >= BH * BIG_AT[0][2] * 0.9]
        out = [u for u in out if not any(g0 <= u[0] <= g1 for g0, g1 in gaps)]
    return out


def band(ground, ink, seed=21, unit="turbine", hatch=1.0):
    """The band of `unit` (a shape of UNITS) in the page's ground and ink: {"inner" (the 1440 x 400 frame's markup), "composition", "seconds"},
    or {"unavailable": why}. The same seed gives the same band."""
    t0 = time.time()
    if unit not in UNITS: return {"unavailable": f"etch band: no {unit!r} unit (the etching draws {', '.join(UNITS)})"}
    U = UNITS[unit]; dam = unit == "turbine"
    ink = etch_ink(ground, ink)
    P = Pic(ground, ink, ground, seed, float(hatch)); tn = P.tone; P.simp = BAND_SIMP
    full = lambda x, y: True

    # ---- sky: haze lines, strongest at the horizon behind the valley
    P.hatch(full, (-4, 8, BW + 4, 222), lambda x, y: smooth(10, 215, y) ** 2.0 * 0.55 * (0.55 + 0.45 * math.exp(-((x - BVX) / 420) ** 2)), 0.0, 3.4, 1.0,
            tn(BT["sky"]), wob=(90, 1.0), thr=0.02, step=24.0, tag=201)

    # ---- far hills (very light) with tiny units
    fx = [(x, crest_far(x)) for x in range(-10, BW + 14, 4)]
    P.poly(fx + [(fx[-1][0], 330), (fx[0][0], 330)], tn(BT["far_fill"] * MASS_K))
    P.hatch(lambda x, y: y > crest_far(x), (-10, 150, BW + 10, 330), lambda x, y: 0.35, 5, 2.9, 1.1, tn(BT["far_hatch"]), wob=(50, 1.3), thr=0.04, tag=203)
    fr = random.Random(seed * 61 + 5); d = ""
    for j in range(70):
        x = 40 + (BW - 80) * j / 69 + fr.uniform(-6, 6); d += U["tiny"](x, crest_far(x) + 2, (15 + 5 * math.sin(x / 70)) * fr.uniform(0.9, 1.08) * B_UNIT_H[unit], fr.uniform(0, 6.28))
    if U.get("big"): etched_row(P, d, ground, tn(BT["far_hatch"]), [(0.55, 80, 1.8, 0.8)], tn(BT["far_unit"]), 0.5, 601)   # a band piece's far row, etched
    else: P.path(d, tn(BT["far_unit"]), 0.85)
    band_grad(P, "etch-band-m1", (-4, 170, BW + 4, 250), lambda t: (smooth(0, 0.55, t) * (1 - smooth(0.55, 1, t))) * 0.6 * 0.9, ground)

    # ---- the two ridges, hatched along their slope, and their rows of units in perspective (taller away from the valley)
    for crest, x0, x1, ang, tag in ((crest_l, -10, 760, 10, 211), (crest_r, 740, BW + 10, -10, 212)):
        pts = [(x, crest(x)) for x in range(x0, x1 + 4, 4)]
        P.poly(pts + [(pts[-1][0], BH + 20), (pts[0][0], BH + 20)], tn(BT["ridge"] * MASS_K)); cap = stroke_cap(tn(BT["ridge"] * MASS_K), ink)
        inside = lambda x, y, crest=crest, x0=x0, x1=x1: x0 <= x <= x1 and y > crest(x)
        P.hatch(inside, (x0, 90, x1, BH + 4), lambda x, y, crest=crest: 0.4 + 0.5 * smooth(0, 90, y - crest(x)), ang, 2.4, 1.6, ink, wob=(34, 1.6), thr=0.04, alpha=cap, tag=tag)
        P.hatch(inside, (x0, 90, x1, BH + 4), lambda x, y, crest=crest: 0.55 * smooth(25, 120, y - crest(x)), ang + 62, 3.0, 1.3, ink, wob=(34, 1.6), thr=0.04, alpha=cap, tag=tag + 5)
    d = ""; puffs = ""; det = ""
    for x, yb, h, a0 in band_rows(seed, unit):
        d += turbine_d(x, yb, h, a0, blade=0.52) if unit == "turbine" else U["unit"](x, yb, h, a0)
        if U["puff"]: puffs += U["puff"](x, yb, h, a0, n=3)
        if U.get("detail"): det += U["detail"](x, yb, h, a0)
    if U.get("big"):      # a band piece's crest rows, etched as its own pieces are (hatching of the band's ink, ink outlines), its steam in outline
        etched_row(P, d, ground, ink, [(0.85, 82, 1.7, 1.0), (0.5, 20, 2.4, 0.8)], ink, 0.6, 611)
        if puffs: P.path(puffs, "none", stroke=tn(0.45), sw="1.0"); P.path(puffs, ground)
    else:
        if puffs: P.path(puffs, tn(BT["puff"]), 0.5)
        P.path(d, tn(BT["unit"]), 0.96)
    if det: P.path(det, ground, 0.9)
    band_grad(P, "etch-band-m2", (-4, 190, BW + 4, 280), lambda t: (smooth(0, 0.47, t) * (1 - smooth(0.47, 1, t))) * 0.38 * 0.8, ground)

    br = random.Random(seed * 71 + 3)
    water_top = DAM0 if dam else BVY
    # ---- the water: a reservoir held by the dam (turbine) or one river from the valley's end (any other unit); fine level lines, glints of paper
    if dam:
        res = [(BVX - 38, BVY), (BVX + 38, BVY), (950, DAM0 + 2), (572, DAM0 + 2)]
        P.poly(res, ground)
        P.hatch(region([res])[0], (572, BVY, 950, DAM0 + 2), lambda x, y: (0.3 + 0.6 * smooth(BVY, DAM0, y)) * smooth(BVY, BVY + 10, y), 0.0, 2.6, 1.0, tn(BT["water"]),
                wob=(40, 0.7), thr=0.02, step=6.0, tag=231)
        riv = [(600, DAM1 - 1), (920, DAM1 - 1), (1070, BH + 10), (430, BH + 10)]; top = DAM1
    else:      # one river winding toward the viewer, widening in perspective
        ys = [BVY + (BH + 10 - BVY) * i / 40 for i in range(41)]
        left = [(river_mid(y) - river_half(y), y) for y in ys]; right = [(river_mid(y) + river_half(y), y) for y in ys]
        riv = left + right[::-1]; top = BVY
    P.poly(riv, ground)
    rin = region([riv])[0]
    rb = region([riv])[1]; wob = (40, 1.2)      # (the sample's raster wobble, 26 px by 2.6, beats into a moire as vector lines at 0.8 scale)
    P.hatch(rin, rb, lambda x, y: (0.45 + 0.5 * smooth(top, BH, y)) * smooth(top, top + 10, y), 1.5, 2.9, 1.2, tn(BT["river"]), wob=wob, thr=0.02, step=6.0, tag=241)
    P.hatch(rin, rb, lambda x, y: 0.5 * smooth(top + 30, BH, y), -2.0, 4.4, 1.0, tn(BT["river2"]), wob=wob, thr=0.02, step=6.0, tag=242)

    # ---- the dam: a concrete face hatched upright, darker toward its shaded right end and its foot, a railing, piers, gate slots, spill
    if dam:
        face = [(572, DAM0 - 1), (760, DAM0 - 3), (950, DAM0 - 1), (952, DAM1), (568, DAM1)]
        P.poly(face, tn(BT["dam"]))
        fin = region([face])[0]
        P.hatch(fin, (568, DAM0 - 3, 952, DAM1), lambda x, y: 0.5 + 0.35 * smooth(DAM0, DAM1, y), 90, 2.4, 1.2, tn(BT["dam_hatch"]), wob=(14, 0.7), thr=0.03, step=5.0, tag=251)
        P.hatch(fin, (568, DAM0 - 3, 952, DAM1), lambda x, y: 0.5 * smooth(DAM0 + 10, DAM1, y), 0, 3.2, 1.0, tn(BT["dam_cross"]), wob=(30, 0.6), thr=0.03, step=5.0, tag=252)
        band_grad(P, "etch-band-d1", (760, DAM0 - 1, 952, DAM1), lambda t: 0.45 * 0.45 * smooth(0, 1, t), tn(BT["dam_shade"]), horizontal=True)
        band_grad(P, "etch-band-d2", (568, DAM1 - 10, 952, DAM1), lambda t: 0.5 * smooth(0, 1, t), tn(BT["dam_shade"]))
        P.lines([(572 + j * 6.3, DAM0 - 8, 572 + j * 6.3, DAM0 - 1) for j in range(61)] + [(572, DAM0 - 8, 760, DAM0 - 10), (760, DAM0 - 10, 950, DAM0 - 8)], ink, 0.9, 0.7)
        P.lines([(585 + j * 26.4, DAM0 + 1, 585.4 + j * 26.4, DAM1) for j in range(15)], tn(BT["dam_hatch"]), 1.1, 0.55)
        P.path("".join(d_poly([(646 + j * 48, DAM0 + 8), (654 + j * 48, DAM0 + 8), (654 + j * 48, DAM0 + 34), (646 + j * 48, DAM0 + 34)]) for j in range(6)), ink, 0.88)
        P.lines([(572, DAM0 - 1, 760, DAM0 - 3), (760, DAM0 - 3, 950, DAM0 - 1)], ink, 1.5, 0.9)
        P.lines([(650 + j * 48 + br.uniform(-2.5, 2.5), DAM0 + 28, 650 + j * 48 + br.uniform(-3, 3), DAM1 + br.uniform(-2, 3)) for j in range(6) for _ in range(3)], ground, 0.9, 0.9)
        band_grad(P, "etch-band-f1", (600, DAM1, 920, DAM1 + 30), lambda t: smooth(0, 0.4, t) * (1 - smooth(0.4, 1, t)) * 0.8, ground)

    # ---- the banks: wobbly dark lines where the water meets the slopes, and the dam's abutments
    if dam:
        banks = [wobbly(br, [(BVX - 38, BVY), (572, DAM0)]), wobbly(br, [(BVX + 38, BVY), (950, DAM0)])]
        P.out.append(f'<path d="{"".join(d_line(b) for b in banks)}" fill="none" stroke="{ink}" stroke-width="1.6" opacity="0.75"/>')
        low = [wobbly(br, [(600, DAM1), (430, BH)]), wobbly(br, [(920, DAM1), (1070, BH)])]
    else:
        low = [wobbly(br, left[:-1], step=6.0), wobbly(br, right[:-1], step=6.0)]
    P.out.append(f'<path d="{"".join(d_line(b) for b in low)}" fill="none" stroke="{ink}" stroke-width="1.9" opacity="0.8"/>')
    if dam:
        for q, tag in (([(548, DAM0 - 3), (574, DAM0 - 3), (572, DAM1 + 3), (540, DAM1 + 12)], 261), ([(948, DAM0 - 3), (980, DAM0 - 3), (984, DAM1 + 12), (950, DAM1 + 3)], 262)):
            P.poly(q, tn(BT["abut"]), 0.95); qi, qb = region([q]); P.hatch(qi, (qb[0], qb[1], qb[2], qb[3]), lambda x, y: 0.85, 80, 2.2, 1.5, ink, wob=(12, 0.8), thr=0.05, step=4.0, tag=tag)

    # ---- the glint: paper strokes cutting the water's lines, widening toward the viewer
    gr = random.Random(seed * 73 + 7); segs = []
    if dam:
        y = BVY + 3
        while y < DAM0 - 1:
            u = (y - BVY) / (DAM0 - BVY); half = 6 + u * 30
            for _ in range(3 + int(u * 6)):
                xx = BVX + gr.gauss(0, half * 0.5); ln = 3 + u * 18 * gr.uniform(0.3, 1); segs.append((xx - ln / 2, y, xx + ln / 2, y + gr.uniform(-.3, .3)))
            y += 1.5 + u * 1.3
    y = (DAM1 + 7) if dam else BVY + 4
    while y < BH - 4:
        u = (y - top) / (BH - top); half = 14 + u * 75 if dam else river_half(y) * 0.8; mid = BVX if dam else river_mid(y)
        for _ in range(3 + int(u * 9)):
            xx = mid + gr.gauss(0, half * 0.45); ln = 4 + u * 40 * gr.uniform(0.1, 1) ** 1.5; segs.append((xx - ln / 2, y, xx + ln / 2, y + gr.uniform(-.5, .5)))
        y += 2.4 + u * 3.0
    P.lines(segs, ground, 1.4, 1.0)

    # ---- the foreground slopes, dark and jagged, bottom left and right, with a few facets
    def fg(x0, x1, top_fn, cnt, tag, jit=8):
        jr = random.Random(seed * 79 + tag); xs = [x0 + (x1 - x0) * i / (cnt - 1) for i in range(cnt)]; ys = [top_fn(x) + jr.uniform(-jit, jit) for x in xs]
        pts = list(zip(xs, ys)) + [(x1, BH + 20), (x0, BH + 20)]
        fill, facet = tn(BT["fg"] * MASS_K), tn(BT["facet"] * MASS_K); cap = stroke_cap(fill, ink)
        P.poly(pts, fill); inn, box = region([pts]); tf = lambda x, y: 0.75 + 0.25 * smooth(310, 400, y)
        P.hatch(inn, box, tf, -25, 2.3, 1.7, ink, wob=(22, 1.8), thr=0.05, alpha=cap, tag=tag)
        P.hatch(inn, box, lambda x, y: tf(x, y) * 0.85, 50, 2.9, 1.5, ink, wob=(22, 1.8), thr=0.05, alpha=cap, tag=tag + 1)
        for i in range(6):
            j = jr.randrange(2, len(xs) - 3)
            tri = [(xs[j], ys[j]), (xs[j + 2], ys[j + 2]), (xs[j + 1] + jr.uniform(-8, 12), ys[j + 1] + jr.uniform(22, 48))]
            P.poly(tri, facet, 0.55); ti, tb = region([tri])
            P.hatch(ti, tb, lambda x, y: 0.5, 35 + jr.uniform(-15, 15), 2.6, 1.2, ink, wob=(16, 1.4), thr=0.02, alpha=stroke_cap(facet, ink), tag=tag + 10 + i)
    fg(-10, 470, lambda x: 318 + 0.2 * x - 50 * math.exp(-((x - 60) / 150) ** 2), 34, 271)
    fg(980, BW + 10, lambda x: 392 - 80 * math.exp(-((x - 1420) / 160) ** 2), 30, 273)
    for x, yb, H, sd in (big_places() if U.get("big") else []):      # a band piece's own pieces on both slopes, far to near
        U["big"](P, ground, ink, seed, x, yb, H, sd)

    # ---- paper grain
    sr = random.Random(seed * 83 + 9)
    dark = "".join(f"M{n1(sr.uniform(0, BW))},{n1(sr.uniform(0, BH))}l{n1(sr.uniform(0.6, 1.8))},{n1(sr.uniform(-0.3, 0.3))}" for _ in range(700))
    pale = "".join(f"M{n1(sr.uniform(0, BW))},{n1(sr.uniform(240, BH))}l{n1(sr.uniform(0.6, 1.6))},{n1(sr.uniform(-0.3, 0.3))}" for _ in range(320))
    P.out.append(f'<path d="{dark}" fill="none" stroke="{ink}" stroke-width="0.7" opacity="0.14"/>')
    P.out.append(f'<path d="{pale}" fill="none" stroke="{ground}" stroke-width="0.7" opacity="0.30"/>')

    # ---- the edges fade to the ground: fully at the left and right ends (the sample's 250 px), softly at the top and the bottom
    nr = random.Random(seed * 89 + 2); na, nb = noise2(nr, 16, 50), noise2(nr, 5, 13)
    def cover(x, y):
        z = na(x, y) + nb(x, y)
        return 1.0 - smooth(6, 250, x + z) * smooth(6, 250, BW - x + z) * smooth(0, 40, y + 0.5 * z) * smooth(6, 56, BH - y + 0.5 * z)
    inner = f'<defs>{"".join(P.defs)}</defs>' + "".join(P.out) + "".join(edge_rings(cover, BW, BH, ground, step=8))
    return {"inner": inner, "seconds": round(time.time() - t0, 2), "composition": dict(unit=unit, motif="dam" if dam else "river", hatch=float(hatch))}
