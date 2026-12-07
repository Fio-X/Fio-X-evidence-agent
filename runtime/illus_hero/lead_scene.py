"""The lead scene: the top picture of a story page, drawn from a request's `subject` alone (layer 2, no Blender, standard library only; started by run_hero.py
as the renderer `scene`, subject.look = "scene"). Moved here from the critic window's prototype (12-03).
  draw(subject, width, accent, ground) -> {"svg": '<g transform="scale(k)">...</g>' over a 1440 x h viewBox (no outer svg, no text), "w", "h", "scene": "<template>[/<variant>]", "caption": ""}
                                         | {"none": why}      the subject is well formed but this template has no picture for it (run_hero: unavailable, not_drawn)
                                         | {"refused": [why]}  the subject is malformed (the caller's fault)
  subject = {"look": "scene", "template": event_up_down | island_plant | refinery | aerial_intake | cooling_towers | identity_row | lead_chart,
             "lit": [ISO codes of the page-red objects], "others": [ISO codes drawn, not red], "contrast"?: [the headline's second named object, one of others],
             "family": id | null, "direction": "up" | "down" | null, "seed": int, "identity": "landmarks" (default: the countries' landmarks) | "none", "accent"?: "#rrggbb",
             "columns"?: {"max", "sides": [{"code", "end": "fact:<k>", "change": "fact:<k>", "levels", "moved"}: the falling side, then the rising]} (event_up_down only)}
  lead_chart is no picture (12-04): the page opens on its lead chart (story.py), so draw gives {"none"} and run_hero says not_drawn, with no name row.
  No flags (user 12-03 22:40): a country is its name, its landmark where identity.json has one, and ONE colour: the page-red object the accent, the headline's
  second named object (contrast, the two-subject page) the ink, every other object the grey. identity_row is the name row: one tile a code, its landmark (or a
  dot) in its colour and the page's name beside it (row_layout gives story.py where); no bar, no frame, no ground of its own. fell_back(subject) is the name
  row a template with no picture gives way to (run_hero): the red object and the two-subject page's second only, at most name_row.MAX_TILES (12-04).
Rules (the prototype's): the accent only on the page-red subject; NOTHING is scaled or counted from a fact value (the subject carries none: any key it does not
name is refused, and every count in a template is a constant here), but for event_up_down's columns (12-04): their level counts are the subject's own whole
numbers, which findings.scene_columns counts from the facts it names beside them (layer 2 never sees the values); no <image>, no data: URI, no <text> (a name or a number is the page's own text, never the
picture's). No flag is drawn (user 12-03 22:40), so there is no real-colour exception: one colour one meaning holds in the picture too. The colours: the page's colour set (runtime/leaves_py/palette.py:
porcelain, palm, wire; the set whose highlight is `accent`; any other accent keeps the greys) maps the grey parts by lightness; the accent replaces the red.
The markup the templates build (rect, polygon, circle, clip path, dash, rgb(), CSS variables) is rewritten by scene_gate.flatten into the hero's own markup
(g, path, mask) before it leaves draw: src/next_leaf.rs hero_faults passes it. The sketch parts are runtime/illus_hero/scene_parts/<name>.svg.
build(subject, accent, ground, palette) -> the unflattened pictures and the scene (the self-checks of scripts/test_lead_scene.py render them)."""
import importlib.util
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)      # (python -I puts no script directory on the path)
import identity as ID  # noqa: E402
import scene_gate as GATE  # noqa: E402

PD = os.path.join(HERE, "scene_parts")
with open(os.path.join(HERE, "identity.json"), encoding="utf-8") as _f:
    IDENT = json.load(_f)           # ISO code -> {skyline}: the identity pieces (data file); no flags
TEMPLATES = ("event_up_down", "island_plant", "refinery", "aerial_intake", "cooling_towers", "identity_row", "lead_chart")
IDENTITIES = ("landmarks", "none")
KEYS = {"look", "template", "lit", "others", "contrast", "family", "direction", "seed", "identity", "accent", "columns"}
COL_MAX = 12      # the most levels a column may be asked (findings scene_pick.json columns max is under it)
FACT = r"fact:[a-z][a-z0-9_]*"
WIDTH = (600, 2000)
CODE = r"[A-Za-z0-9_]{1,24}"      # a code of the page's own name slots ({name.<code>}): an ISO 3166 one (DE, DEU), an aggregate (EU27_2020, WLD) or a category (fossil)
ALIAS = {"EU": "EU", **IDENT.get("_alias", {})}      # identity.json _alias: the Union's codes (EU27_2020 ...), Eurostat's EL, and ISO 3166 alpha-3 codes (CHN, USA ...) onto their entry
CW = 1440
MAX_BYTES = 1048576
GREY = "--ac:#9a958b;--ac2:#86817a"; LIT = "--ac:#c8102e;--ac2:#8f0b20"; INK2 = "--ac:#3b3732;--ac2:#2b2824"      # INK2: the contrast object's one colour (the page's ink)
TONE = {"target": "#c8102e", "contrast": "#3b3732", "other": "#a39d92"}      # a country's one colour by its role (the red is the accent's stand-in: recolor)
PAPER = "#f7f6f2"
DARK_FROM = 0.35      # lightness under which a grey part stays grey (ink, outlines, shadows)
DEFBB = (60, 40, 540, 560)
BB = {"tower_crane": (210, 45, 475, 530), "distillation": (95, 40, 510, 540), "oil_tank": (35, 104, 562, 531), "tanker_ship": (29, 94, 571, 490), "wind_turbine": (117, 104, 481, 573)}
N_FR, N_REST = 4, 3    # template constants (RULE 00: no fact is read, nothing is counted from data): one big plant for the page-red country, a few small pale towers for the rest
MAX_PENS = 5
_nr = importlib.util.spec_from_file_location("leaves_name_row", os.path.join(HERE, "..", "leaves_py", "name_row.py"))
NR = importlib.util.module_from_spec(_nr); _nr.loader.exec_module(NR)      # the name row's geometry (runtime/leaves_py/name_row.py): the page prints its names from the same module
MAX_TILES, ROW_DOT = NR.MAX_TILES, NR.ROW_DOT
row_codes, role_of, fell_back = NR.row_codes, NR.role_of, NR.fell_back


class NotDrawn(Exception):
    """well formed, but this template has no picture for it."""


def inner(name):
    with open(os.path.join(PD, name + ".svg"), encoding="utf8") as f: s = f.read()
    s = re.sub(r"^<svg[^>]*>", "", s.strip()); s = re.sub(r"</svg>\s*$", "", s)
    s = re.sub(r'<rect width="600" height="600" fill="[^"]*"/>', "", s, count=1)
    p = name[:3] + str(sum(map(ord, name)) % 997)          # deterministic id prefix
    s = re.sub(r'id="([^"]+)"', lambda m: f'id="{p}_{m.group(1)}"' if m.group(1) != "accent" else 'id="accent"', s)
    s = re.sub(r'url\(#([^)]+)\)', lambda m: f'url(#{p}_{m.group(1)})', s)
    return s


class Scene:
    """pieces: list of dict(order, svg, role 'target'|'other', name, bbox(x0,y0,x1,y1 in canvas px, estimated))"""
    def __init__(s, W, H): s.W, s.H, s.bg, s.pieces, s.over, s.under, s.sky_ids = W, H, "", [], "", "", ""; s.ground = True
    def add(s, order, name, tx, ty, k, lit, role=None, sy=None, tr=None):
        bb = BB.get(name, DEFBB); sy = k if sy is None else sy
        x0, y0, x1, y1 = bb; role = role or ("target" if lit else "other")
        s.pieces.append(dict(order=order, name=name, role=role, bbox=(tx + x0 * k, ty + y0 * sy, tx + x1 * k, ty + y1 * sy),
            svg=f'<g transform="translate({tx:.1f},{ty:.1f}) scale({k:.4f},{sy:.4f})" style="{LIT if lit else INK2 if role == "contrast" else GREY}">{inner(name)}</g>'))
    def add_raw(s, order, svg, role, bbox, name, identity=True): s.pieces.append(dict(order=order, name=name, role=role, bbox=bbox, svg=svg, identity=identity))
    def svg(s, mode="scene"):
        """modes: scene | focus (target only) | bg ; identity removed: noid | core | bgnoid ; flagsonly (the scene's identity pieces only: its landmarks; no flag is drawn)"""
        head = f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.W}" height="{s.H}" viewBox="0 0 {s.W} {s.H}">' + (f'<rect width="{s.W}" height="{s.H}" fill="__GROUND__"/>' if s.ground else "")
        if mode == "bgsky":      # background with the skyline (no flag backdrop is drawn any more: bgsky is the scene's backdrop)
            return head + s.bg.replace("<!--IDSKY-->", s.sky_ids).replace("<!--IDFLAGBG-->", "") + s.under + '</svg>'
        flagsonly = mode == "flagsonly"
        noid = mode in ("noid", "core", "bgnoid", "flagsonly"); base = {"noid": "scene", "core": "focus", "bgnoid": "bg", "flagsonly": "scene"}.get(mode, mode)
        ps = sorted(s.pieces, key=lambda p: p["order"])
        ps = [p for p in ps if p.get("identity")] if flagsonly else ([p for p in ps if not p.get("identity")] if noid else ps)
        bg = s.bg.replace("<!--IDSKY-->", "" if noid else s.sky_ids).replace("<!--IDFLAGBG-->", "")
        if base == "bg": ps, ov, un = [], "", s.under
        elif base == "focus": ps, ov, un = [p for p in ps if p["role"] == "target"], "", s.under
        elif flagsonly: ov, un = "", s.under
        else: ov, un = s.over, s.under
        body = un + "".join(f'<g data-role="{p["role"]}" data-part="{p["name"]}">{p["svg"]}</g>' for p in ps) + ov
        return head + f'{bg}{body}</svg>'


def ident(code):
    """The identity entry of a code (its alias's), None for a code with none (the name row prints its name only)."""
    k = ALIAS.get(code, code)
    return None if k.startswith("_") else IDENT.get(k)


def id_side(code, on): return ident(code) if on else None


# ---------- event_up_down, variant harbour: two quays ----------
def tpl_harbour(sub):
    """Falling subject (left): a crane standing idle, a dashed berth where a ship used to lie, one tank. Rising subject (right, page red): crane lifting a new tank,
    a ship alongside, two tanks. All counts are template constants."""
    W, H = 1440, 560; sc = Scene(W, H)
    sky = "".join(f'<rect y="{i*50}" width="1440" height="52" fill="{c}"/>' for i, c in enumerate(["#f1ebe0", "#ece6db", "#e6e1d8", "#e0ddd5", "#dad8d1"]))
    sea = '<rect y="250" width="1440" height="310" fill="#cfd6da"/>' + "".join(f'<rect x="{x}" y="{y}" width="{w}" height="3" fill="#e4e9eb"/>' for x, y, w in ((60, 300, 140), (520, 330, 120), (860, 290, 150), (1250, 320, 110), (300, 520, 200), (980, 500, 180)))
    def quay(x0, x1): return (f'<polygon points="{x0},330 {x1},330 {x1+40},372 {x0+40},372" fill="#e3dfd6" stroke="#b9b3a7" stroke-width="2"/><polygon points="{x0+40},372 {x1+40},372 {x1+40},392 {x0+40},392" fill="#a39d92"/>'
                              f'<polygon points="{x0},330 {x0+40},372 {x0+40},392 {x0},350" fill="#7f7a70"/>')
    sc.bg = sky + sea + '<rect y="246" width="1440" height="4" fill="#b9b3a7"/>' + quay(40, 640) + quay(800, 1400)
    def place(name, cx, bottom, s, lit=False):
        x0, y0, x1, y1 = BB[name]; sc.add(bottom, name, cx - (x0 + x1) / 2 * s, bottom - y1 * s, s, lit)
    place("oil_tank", 190, 372, .42); place("tower_crane", 500, 372, .56)
    sc.under = ('<g fill="none" stroke="#3b3732" stroke-width="2" stroke-dasharray="7 5" opacity=".75"><path d="M110,470 L420,470 L470,500 L170,520 Z"/><path d="M140,445 L300,445 L330,470"/></g>')
    place("oil_tank", 880, 372, .42, True); place("oil_tank", 1010, 392, .42, True); place("tower_crane", 1290, 380, .56, True)
    place("tanker_ship", 1130, 530, .5, True)
    return sc


# ---------- event_up_down, variant plant (from q4 compose2) ----------
GROUND = [(-70, 400), (-10, 430), (-110, 440), (-40, 470), (-150, 470), (20, 465), (-100, 500), (-30, 505), (-170, 505), (40, 500), (-60, 535), (-130, 540)]   # where the levels taken down lie (COL_MAX)


def tpl_event(sub, landmarks):
    W, H, S = 1440, 560, 1.5; O = (720, 150); RING, BASE = 18, 24
    sc = Scene(W, H)
    def Pw(u, v, z=0): return (O[0] + u * 0.866 * S, O[1] + v * 0.5 * S - z * S)
    def put(name, u, v, z=0, lit=False, K=3.0, scale=1.0, role=None):
        px, py = Pw(u, v, z); k = S / K * scale; sc.add(v + z * 1e-3, name, px - 300 * k, py - 330 * k, k, lit, role)
    def ln(p, q, w=3): return f'<line x1="{p[0]:.1f}" y1="{p[1]:.1f}" x2="{q[0]:.1f}" y2="{q[1]:.1f}" stroke="#3b3732" stroke-width="{w}" stroke-linecap="round"/>'
    sky = "".join(f'<rect y="{i*55}" width="1440" height="57" fill="{c}"/>' for i, c in enumerate(["#f1ebe0", "#ece6db", "#e6e1d8", "#e0ddd5", "#dad8d1", "#d6d4cc"]))
    sc.bg = sky + '<!--IDFLAGBG--><path d="M0,250 C200,225 400,240 640,243 C880,246 1100,222 1300,232 L1440,218 L1440,560 L0,560Z" fill="#d2d7da"/><!--IDSKY--><rect y="270" width="1440" height="290" fill="#dedbd0"/><rect y="270" width="1440" height="3" fill="#b9b3a7"/><line x1="720" y1="274" x2="720" y2="560" stroke="#a39d92" stroke-width="3" stroke-dasharray="10 7"/>'
    left_code, right_code = sub["others"][0], sub["lit"][0]      # the falling subject sits left, the rising (page-red) subject right; layout is a constant of the template
    cols = sub.get("columns")      # the two columns' levels, counted from the facts (findings.scene_columns); none: the building and the taking down alone
    (nl, ml), (nr, mr) = ((x["levels"], x["moved"]) for x in cols["sides"]) if cols else ((0, 3), (0, 1))
    SLOTS = {"L": [90, 165, 690], "R": [790, 1290, 1350, 1410]}
    for side, (x0, x1, fx) in (("L", (0, 750, 395)), ("R", (690, 1440, 1085))):
        ent = id_side(left_code if side == "L" else right_code, landmarks)
        if not ent: continue
        if ent.get("skyline"): sc.sky_ids += f'<g>{ID.skyline(ent["skyline"], SLOTS[side], 262, 1.45, x0, x1)}</g>'
    put("thermal_plant", -300, 170, 0, False, 1.6, 0.75)
    two = "contrast" if left_code in (sub.get("contrast") or []) else None      # the two-subject page: the falling stack (being taken down) in the second object's one colour
    ux, uv = -110, 280; put("chimney_base", ux, uv, role=two); z = BASE
    for _ in range(nl): put("chimney_ring", ux, uv, z, role=two); z += RING
    if nl: put("chimney_cap", ux, uv, z, role=two)
    cx_, cy_ = Pw(ux, uv, z + (ml * RING if cols else 2 * RING)); a, b = 15 * 1.2247 * S, 15 * 0.7071 * S      # the outline where the levels taken down stood
    sc.under = f'<ellipse cx="{cx_:.1f}" cy="{cy_:.1f}" rx="{a+6:.1f}" ry="{b+3:.1f}" fill="none" stroke="#3b3732" stroke-width="1.6" stroke-dasharray="5 4" opacity=".75"/>'
    for du, dv in GROUND[:ml]: put("chimney_ring", du, dv, 0, role=two)      # the levels taken down, on the ground
    put("thermal_plant", 300, 170, 0, False, 1.6, 0.75)
    cx, cv = 140, 330; put("chimney_base", cx, cv, 0, True); z = BASE
    for _ in range(max(0, nr - 1)): put("chimney_ring", cx, cv, z, True); z += RING      # the column, its newest level still on the hook
    put("chimney_ring", cx, cv, z + 22, True)
    if not cols: put("chimney_ring", cx + 80, cv + 80, 0, True)      # a level waiting to go up (no column counts it)
    p0, p1, bm = Pw(cx + 34, cv, z + 4), Pw(cx + 34, cv, z + 88), Pw(cx + 4, cv, z + 88)
    sc.over = ln(p0, p1, 5) + ln(p1, bm, 4) + ln(bm, Pw(cx - 10, cv + 8, z + 38), 1.6) + ln(bm, Pw(cx + 10, cv - 8, z + 38), 1.6)
    return sc


# ---------- island_plant ----------
def tpl_island(sub):
    W, H, S = 1440, 560, 1.12; sc = Scene(W, H); o = (720, 300)
    def P(x, y, z=0): return (o[0] + (x - y) * 0.866 * S, o[1] + (x + y) * 0.5 * S - z * S)
    def poly(ps, fill, stroke="none", sw=0): return f'<polygon points="{" ".join(f"{a:.1f},{b:.1f}" for a,b in ps)}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
    KP = {"thermal_plant": 1.6, "solar_array": 3.0, "wind_turbine": 1.0, "tanker_ship": 1.0}
    def put(name, wx, wy, lit=False, scale=1.0):
        px, py = P(wx, wy); k = S / KP[name] * scale; sc.add(wx + wy, name, px - 300 * k, py - 330 * k, k, lit)
    sea = '<rect width="1440" height="560" fill="#cfd6da"/>' + "".join(f'<rect x="{x}" y="{y}" width="{w}" height="3" fill="#e4e9eb"/>' for x, y, w in ((80, 90, 160), (1180, 120, 200), (200, 480, 220), (1010, 500, 170), (60, 300, 120), (1290, 330, 100)))
    sky = "".join(f'<rect y="{i*40}" width="1440" height="42" fill="{c}"/>' for i, c in enumerate(["#f1ebe0", "#ece6db", "#e6e1d8"]))
    ring = [(-250, -60), (-200, -170), (-60, -220), (120, -200), (260, -150), (330, -20), (300, 100), (190, 190), (30, 230), (-130, 200), (-240, 110)]
    sc.bg = sky + sea + poly([P(x, y, -14) for x, y in ring], "#a39d92") + poly([P(x * 1.06, y * 1.06) for x, y in ring], "#e6e1d8") + poly([P(x, y) for x, y in ring], "#dedbd0", "#a9a395", 2)
    put("tanker_ship", -20, 285, scale=0.62)
    put("thermal_plant", 20, -20, True, 1.45); put("solar_array", -130, 90, scale=0.9); put("solar_array", 160, 90, scale=0.9); put("wind_turbine", -190, 10, scale=0.5)
    return sc


# ---------- refinery ----------
def tpl_refinery(sub):
    W, H = 1440, 400; sc = Scene(W, H)
    sky = "".join(f'<rect y="{i*60}" width="{W}" height="62" fill="{c}"/>' for i, c in enumerate(["#f1ebe0", "#ece6db", "#e6e1d8", "#e0ddd5", "#dad8d1"]))
    hills = '<path d="M0,250 C200,225 380,238 560,244 C780,252 960,222 1160,230 C1290,236 1380,222 1440,218 L1440,400 L0,400Z" fill="#cdd3d8"/><path d="M0,268 C240,252 480,262 760,258 C1000,254 1240,262 1440,256 L1440,400 L0,400Z" fill="#dcdad4"/>'
    sc.bg = sky + hills + '<circle cx="120" cy="150" r="46" fill="#f6efe3" opacity=".9"/><rect y="262" width="1440" height="138" fill="#dcdad4"/>' \
        '<polygon points="880,244 1440,244 1440,562 900,250" fill="#c3c9ce"/><polygon points="900,250 1440,562 1440,574 900,262" fill="#6f6b64"/><polygon points="900,250 1440,562 1440,566 900,254" fill="#e9e5dc"/>'
    def place(name, cx, bottom, s, lit=False):
        x0, y0, x1, y1 = BB[name]; sc.add(bottom, name, cx - (x0 + x1) / 2 * s, bottom - y1 * s, s, lit)
    for x, s in ((740, .17), (800, .14), (1395, .17)): place("wind_turbine", x, 238, s)
    place("oil_tank", 190, 396, .56); place("distillation", 540, 404, .80, True); place("tanker_ship", 1170, 368, .74)
    d = f'M600,372 L{600+0.866*150:.1f},{372-75:.1f} L897,254'
    sc.over = f'<path d="{d}" fill="none" stroke="#3b3732" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/><path d="{d}" fill="none" stroke="#5e5a54" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
    return sc


# ---------- cooling_towers: side elevation (flat) ----------
def tpl_cooling(sub, landmarks):
    """Right half: one big plant of the page-red country (N_FR big towers + domes, >=55% of picture height), its landmarks in the free gaps beside the plant.
    Left half: the other objects (small pale towers). No flag (user 12-03 22:40)."""
    W, H = 1440, 560; sc = Scene(W, H); GY = 430
    sky = "".join(f'<rect y="{i*60}" width="1440" height="62" fill="{c}"/>' for i, c in enumerate(["#f1ebe0", "#ece6db", "#e6e1d8", "#e0ddd5", "#dad8d1", "#d6d4cc", "#d6d4cc", "#d6d4cc"]))
    sc.bg = sky + f'<!--IDFLAGBG--><!--IDSKY--><rect y="{GY}" width="1440" height="{H-GY}" fill="#dedbd0"/><rect y="{GY}" width="1440" height="3" fill="#b9b3a7"/><line x1="720" y1="{GY+6}" x2="720" y2="{H}" stroke="#a39d92" stroke-width="3" stroke-dasharray="10 7"/>'
    code_s = sub["lit"][0]; ent = id_side(code_s, landmarks)
    def tower(cx, k, lit, uid):
        prof = []
        for i in range(25):                                   # hyperboloid profile: half-width(y) = a*sqrt(1+((y-yt)/b)^2)
            y = 250 * i / 24; w = 38 * math.sqrt(1 + ((y - 165) / 120) ** 2) + (4 if y > 235 else 0); prof.append((w, y))
        L_ = [(cx - w * k, GY - y * k) for w, y in prof]; R_ = [(cx + w * k, GY - y * k) for w, y in prof]
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in L_ + R_[::-1]) + "Z"
        base = "#c8102e" if lit else "#d6d1c7"
        def band(f0, f1, fill, op):                           # vertical band between fractions of the half width, following the profile
            pl = [(cx + (-1 + 2 * f0) * w * k, GY - y * k) for w, y in prof] + [(cx + (-1 + 2 * f1) * w * k, GY - y * k) for w, y in prof][::-1]
            return f'<path d="M{" L".join(f"{x:.1f},{y:.1f}" for x, y in pl)}Z" fill="{fill}" fill-opacity="{op}"/>'
        shade = band(0.10, 0.32, "#ffffff", .30) + band(0.62, 1.0, "#000000", .30) + band(0.84, 1.0, "#000000", .18)      # lit face / back face / edge, as iso.py's HI / BASE / DARK
        ribs = "".join(f'<path d="M{cx-60*k:.1f},{GY-yy*k:.1f} L{cx+60*k:.1f},{GY-yy*k:.1f}" stroke="#3b3732" stroke-opacity=".30" stroke-width="1" clip-path="url(#tw{uid})"/>' for yy in range(18, 250, 16))
        rim = f'<ellipse cx="{cx:.1f}" cy="{GY-250*k:.1f}" rx="{prof[-1][0]*k:.1f}" ry="{prof[-1][0]*k*.16:.1f}" fill="{"#8f0b20" if lit else "#a39d92"}" stroke="#3b3732" stroke-width="1.6"/>'
        tops = GY - 250 * k
        steam = "".join(f'<ellipse cx="{cx+dx*k:.1f}" cy="{tops-dy*k:.1f}" rx="{rx*k:.1f}" ry="{ry*k:.1f}" transform="rotate({rot} {cx+dx*k:.1f} {tops-dy*k:.1f})" fill="#ffffff" fill-opacity=".93" stroke="#a39d92" stroke-width="1.2"/>'
                        for dx, dy, rx, ry, rot in ((0, 10, 30, 16, -8), (16, 30, 34, 20, 12), (30, 54, 40, 22, -14), (54, 76, 36, 20, 20), (84, 94, 30, 16, 8)))
        svg = f'<clipPath id="tw{uid}"><path d="{d}"/></clipPath><path d="{d}" fill="{base}"/>{shade}{ribs}<path d="{d}" fill="none" stroke="#3b3732" stroke-width="2.2" stroke-linejoin="round"/>{rim}{steam}'
        return svg, (cx - 62 * k, tops - 100 * k, cx + 62 * k, GY)
    def dome(cx, k, lit):
        HI, DA = ("#c8102e", "#8f0b20") if lit else ("#f1eee7", "#a39d92")
        d = f"M{cx-46*k:.1f},{GY} L{cx-46*k:.1f},{GY-62*k:.1f} A{46*k:.1f},{46*k:.1f} 0 0 1 {cx+46*k:.1f},{GY-62*k:.1f} L{cx+46*k:.1f},{GY}Z"
        return (f'<path d="{d}" fill="{HI}"/><rect x="{cx+10*k:.1f}" y="{GY-62*k:.1f}" width="{36*k:.1f}" height="{62*k:.1f}" fill="#000" fill-opacity=".28"/><path d="{d}" fill="none" stroke="#3b3732" stroke-width="2.2"/>', (cx - 46 * k, GY - 108 * k, cx + 46 * k, GY))
    K, KS = 1.05, 0.50
    for i in range(N_FR):                                      # page-red country, right half
        svg, bb = tower(884 + i * 108, K, True, f"f{i}"); sc.add_raw(10 + i, svg, "target", bb, "cooling_tower_side", identity=False)
    for i, cx in enumerate((1318, 1356)):                      # domes stand beside the row, not in front of tower feet
        svg, bb = dome(cx, .40, True); sc.add_raw(30 + i, svg, "target", bb, "reactor_dome", identity=False)
    for i in range(N_REST):                                    # the other objects, left half, pale
        svg, bb = tower(160 + i * 170, KS, False, f"o{i}"); sc.add_raw(10 + i, svg, "other", bb, "cooling_tower_side", identity=False)
    if ent and ent.get("skyline"): sc.sky_ids += f'<g>{ID.skyline(ent["skyline"], [760, 1412], GY, 0.85, 720, 1440)}</g>'
    sc.meta = {"fact_driven": [], "n_fr": N_FR, "n_rest": N_REST}
    return sc


def tpl_aerial(sub, landmarks):
    """Straight-down view of a registration hall. One floor pen per origin (no flag on its floor: user 12-03 22:40); the page-red origin's pen is overfull
    and its boxes spill into the aisle (state, not quantity: every pen's box count is a constant, nothing is read from facts, RULE 00)."""
    W, H = 1440, 540; sc = Scene(W, H)
    sc.bg = ('<rect width="1440" height="540" fill="#e9e5db"/>' + "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="540" stroke="#d8d3c7" stroke-width="2"/>' for x in range(0, 1441, 120))
             + "".join(f'<line x1="0" y1="{y}" x2="1440" y2="{y}" stroke="#d8d3c7" stroke-width="2"/>' for y in range(20, 541, 120)) + '<!--IDFLAGBG--><!--IDSKY-->')
    codes = [sub["lit"][0]] + list(sub["others"])[:MAX_PENS - 1]
    PW, PH, GAP, X0, Y0 = 250, 210, 28, 40, 105
    def box(x, y, rot, lit, k=1.0):
        w, h = 48 * k, 33 * k
        lid, strap, edge = ("#c8102e", "#8f0b20", "#8f0b20") if lit else ("#e3dfd5", "#a39d92", "#6f6b64")
        return (f'<g transform="translate({x:.1f},{y:.1f}) rotate({rot})"><rect x="{-w/2+6:.1f}" y="{-h/2+7:.1f}" width="{w}" height="{h}" rx="3" fill="#000" opacity=".16"/>'
                f'<rect x="{-w/2:.1f}" y="{-h/2:.1f}" width="{w}" height="{h}" rx="3" fill="{lid}" stroke="#3b3732" stroke-width="2"/>'
                f'<rect x="{-3}" y="{-h/2:.1f}" width="6" height="{h}" fill="{strap}"/><rect x="{w/2-20:.1f}" y="{-h/2+6:.1f}" width="14" height="9" fill="#f7f6f2" stroke="{edge}" stroke-width="1"/></g>')
    full = [(c, r) for c in range(4) for r in range(3)]
    sparse = [(0, 0), (1, 0), (0, 1), (2, 1), (3, 2)]
    for i, code in enumerate(codes):
        x = X0 + i * (PW + GAP); y = Y0; lit = i == 0
        sc.under += f'<rect x="{x}" y="{y}" width="{PW}" height="{PH}" rx="8" fill="none" stroke="#6f6b64" stroke-width="7"/><rect x="{x}" y="{y}" width="{PW}" height="{PH}" rx="8" fill="none" stroke="#f7f6f2" stroke-width="2" stroke-dasharray="14 10"/>'
        for (c, r) in (full if i <= 1 else sparse):
            bx, by = x + 36 + c * 59, y + 40 + r * 64
            sc.add_raw(20 + i * 2, box(bx, by, 0, lit), "target" if lit else "other", (bx - 27, by - 20, bx + 33, by + 28), "box_top", identity=False)
    x = X0           # spill: red boxes out of the first pen across its front rail into the aisle (fixed, hand-placed)
    spill = [(70, 345, 12), (140, 365, -8), (205, 340, 18), (110, 410, -20), (185, 420, 6), (255, 388, -14), (50, 450, 9), (235, 460, -5), (320, 430, 14), (300, 485, -9)]
    for j, (dx, dy, rot) in enumerate(spill):
        sc.add_raw(40 + j, box(x + dx, dy, rot, True, 1.0), "target", (x + dx - 36, dy - 30, x + dx + 36, dy + 34), "box_top", identity=False)
    sc.under += ('<rect x="560" y="440" width="780" height="46" rx="5" fill="#d6d1c7" stroke="#3b3732" stroke-width="2.5"/>'     # reception desks along the bottom-right (top view)
                 + "".join(f'<rect x="{610+k*250}" y="450" width="64" height="26" rx="3" fill="#a39d92" stroke="#3b3732" stroke-width="2"/><circle cx="{642+k*250}" cy="506" r="14" fill="#a39d92" stroke="#3b3732" stroke-width="2"/>' for k in range(3)))
    return sc


# ---------- identity_row: the name row (quantity conclusions, and the opening every scene falls back to: run_hero build_lead_scene) ----------
def row_layout(sub):
    """The name row's geometry (runtime/leaves_py/name_row.py row_layout) with each code's landmark: identity.json's skyline kind, none when the subject's
    identity is "none". Where each name starts and ends does not depend on the landmark, so the page (story.py) prints it in the same place."""
    on = sub.get("identity", "landmarks") != "none"
    return NR.row_layout(sub, lambda code: ((ident(code) or {}).get("skyline") if on else None))


def tpl_identity_row(sub, landmarks):
    """One tile per code, on the page's own paper (the picture paints no ground): its landmark where identity.json has one, else a small dot, all in the code's ONE
    colour (TONE by role_of: the accent for the page-red object, the ink for the headline's second named object, the grey for the rest), and the page's name
    of the code beside it (story.py: row_layout's "text"). No flag, no frame, no bar, no band: a list of who, not a gauge."""
    lay = row_layout(sub); sc = Scene(lay["W"], lay["H"]); sc.ground = False      # no ground of its own: the page's paper shows through (12-03: a coloured band read as a gauge)
    for i, t in enumerate(lay["tiles"]):
        x0, y0, x1, y1 = t["mark"]; tone = TONE[t["role"]]
        if t["landmark"]:
            sc.add_raw(10 + i, ID.landmark(t["landmark"], (x0 + x1) / 2, y1, y1 - y0, tone), t["role"], (x0, y0, x1, y1), "landmark", identity=False)
        else:
            sc.add_raw(10 + i, f'<circle cx="{(x0 + x1) / 2:.1f}" cy="{(y0 + y1) / 2:.1f}" r="{ROW_DOT}" fill="{tone}"/>', t["role"], (x0, y0, x1, y1), "name_dot", identity=False)
    return sc


# ------------------------------------------------------------------ the page's colour set (runtime/leaves_py/palette.py; no second palette)
_PAL = None


def leaves_palette():
    global _PAL
    if _PAL is None:
        spec = importlib.util.spec_from_file_location("leaves_palette", os.path.join(HERE, "..", "leaves_py", "palette.py"))
        _PAL = importlib.util.module_from_spec(spec); spec.loader.exec_module(_PAL)
    return _PAL


def preset_of(accent):
    """The name of the colour set whose highlight is `accent`, else None (the greys stay, the accent still replaces the red)."""
    P = leaves_palette()
    for n in P.NAMES:
        if P.tokens(n)["accent"].lower() == accent.lower(): return n
    return None


def _rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def _hex(c): return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in c)
def _lum(c): return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255


def declared(name):
    """The colours of the page's set a picture may paint in besides its accent and its greys (runtime/leaves_py/palette.py tokens, color_presets.json): its
    value classes and its empty class, as declared, never a step made up here. [] where the set declares none (palm: its classes stay neutral greys)."""
    t = leaves_palette().tokens(name)
    return [c.lower() for c in ([t["empty"]] + list(t["cls"]) if t["cls"] else [])]


def accent_dark(name, accent):
    """The accent's declared darker form (the set's HERO_TEXT), else the accent itself: no shade is made up."""
    return leaves_palette().tokens(name)["accent_text"].lower() if name else accent.lower()


def recolor(svg, name, accent):
    """The prototype's reds (#c8102e, #8f0b20) become the accent and its declared dark form (accent_dark); every other colour stays (the greys are taken onto the set's
    declared classes later, at scene_gate.flatten, where a paint's opacity is known: snapper)."""
    hero, hero2 = accent.lower(), accent_dark(name, accent)
    red = {"#c8102e": hero, "#8f0b20": hero2, "#c8392b": hero, "#a3071b": hero2}
    return re.sub(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", lambda m: red.get((m.group(0).lower() if len(m.group(0)) == 7 else "#" + "".join(ch * 2 for ch in m.group(0).lower()[1:])), m.group(0)), svg)


def snapper(name):
    """hex -> hex: a grey (chroma up to .14, lightness DARK_FROM or more, not pure white or black) onto the nearest class the set declares by lightness; None where the set
    declares no class (palm) or there is no set."""
    cls = [(_lum(_rgb(c)), c) for c in declared(name)] if name else []
    if not cls: return None
    def snap(h):
        c = _rgb(h)
        if h in ("#ffffff", "#000000") or max(c) - min(c) > 0.14 * 255 or _lum(c) < DARK_FROM: return h
        return min(cls, key=lambda lc: abs(lc[0] - _lum(c)))[1]
    return snap


# ------------------------------------------------------------------ the subject
def problems(subject, width=None, accent=None, ground=None):
    """Why a request is malformed (empty: well formed). Unknown keys are refused: a picture reads nothing the contract does not name (no fact value gets in)."""
    out = []
    if not isinstance(subject, dict): return ["subject: an object required"]
    extra = sorted(set(subject) - KEYS)
    if extra: out.append(f"subject: unknown keys {extra}; the scene reads {sorted(KEYS)} and no value of the page")
    if subject.get("look") != "scene": out.append("subject.look must be 'scene'")
    if subject.get("template") not in TEMPLATES: out.append(f"subject.template must be one of {list(TEMPLATES)}")
    codes = []
    for k in ("lit", "others"):
        v = subject.get(k)
        if not isinstance(v, list) or not all(isinstance(c, str) and re.fullmatch(CODE, c) for c in v): out.append(f"subject.{k}: a list of codes (letters, digits and _, 1 to 24 characters)")
        else: codes += v
    if len(set(codes)) != len(codes): out.append("subject: a code is named twice (lit and others)")
    if subject.get("direction") not in ("up", "down", None): out.append("subject.direction must be 'up', 'down' or null")
    if not (subject.get("family") is None or (isinstance(subject.get("family"), str) and subject["family"])): out.append("subject.family must be an id or null")
    sd = subject.get("seed", 0)
    if isinstance(sd, bool) or not isinstance(sd, int) or sd < 0: out.append("subject.seed must be a whole number >= 0")
    if subject.get("identity", "landmarks") not in IDENTITIES: out.append(f"subject.identity must be one of {list(IDENTITIES)}")
    cols = subject.get("columns")
    if cols is not None:
        sides = cols.get("sides") if isinstance(cols, dict) else None
        whole = lambda v, lo, hi: isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi
        if (subject.get("template") != "event_up_down" or not isinstance(cols, dict) or set(cols) != {"max", "sides"} or not whole(cols.get("max"), 1, COL_MAX)
                or not isinstance(sides, list) or len(sides) != 2
                or not all(isinstance(x, dict) and set(x) == {"code", "end", "change", "levels", "moved"} and re.fullmatch(FACT, str(x["end"])) and re.fullmatch(FACT, str(x["change"]))
                           and whole(x["levels"], 1, cols["max"]) and whole(x["moved"], 1, COL_MAX) for x in sides)
                or [x["code"] for x in sides] != [(subject.get("others") or [None])[0], (subject.get("lit") or [None])[0]] or sides[1]["moved"] > sides[1]["levels"]):
            out.append("subject.columns: event_up_down's {max, sides: [the falling other, the rising lit]}, each {code, end, change (fact: entries), levels 1..max, moved 1.., the riser's moved <= its levels}")
    con = subject.get("contrast", [])
    if not isinstance(con, list) or len(con) > 1 or not all(isinstance(c, str) and c in (subject.get("others") or []) for c in con): out.append("subject.contrast: at most one code, one of others")
    if width is not None and (isinstance(width, bool) or not isinstance(width, int) or not WIDTH[0] <= width <= WIDTH[1]): out.append(f"width: {width!r} is not a whole number on {WIDTH[0]}..{WIDTH[1]}")
    for what, c in (("accent", accent), ("ground", ground)):
        if c is not None and not (isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c)): out.append(f"{what}: #rrggbb required")
    return out


def pick(subject):
    """(template builder name, variant) from a well formed subject; NotDrawn when this template has no picture for it."""
    t, lit, others = subject["template"], subject["lit"], subject["others"]
    if t == "lead_chart": raise NotDrawn("lead_chart: the page opens on its lead chart, no picture (12-04)")
    if not lit: raise NotDrawn("no page-red object: nothing is lit (RULE 0)")
    if t == "identity_row" and len(set(lit) | set(others)) > MAX_TILES: raise NotDrawn(f"the name row names at most {MAX_TILES} places the headline names, not {len(set(lit) | set(others))} (12-04)")
    if t != "identity_row" and len(lit) != 1: raise NotDrawn(f"{t} draws one page-red object, not {len(lit)}")
    if t == "event_up_down":
        if subject.get("direction") is None: raise NotDrawn("event_up_down needs a direction")
        if subject["direction"] != "up": raise NotDrawn("the page-red object must be the rising one in this template")
        if not others: raise NotDrawn("event_up_down draws one other object (the falling one)")      # of several, the first (the page's own order)
        # the plant (one side building, one side taken down: the q4 sample) carries the two sides' identity and the contrast object's colour; the harbour has
        # neither, so it is drawn only where no identity is asked (else the seed's parity picks)
        named = subject.get("identity", "landmarks") != "none" or bool(subject.get("contrast")) or bool(subject.get("columns"))      # the columns stand in the plant only
        return t, ("plant" if named else "harbour" if subject.get("seed", 0) % 2 else "plant")
    if t == "aerial_intake":
        if not others: raise NotDrawn(f"aerial_intake draws 2 to {MAX_PENS} origins")      # of more, the first MAX_PENS - 1 others (the page's own order)
    # identity_row: drawn for any page-red code; identity none gives dots and names (no landmark), a code with no landmark is a name tile (12-03): never an empty tile
    return t, None


def build(subject, accent="#c8102e", ground=None, palette="auto"):
    """The scene as its modes' markup (before scene_gate): {"svgs": {mode: svg}, "scene": Scene, "template", "palette", "meta"}. subject is checked (ValueError) and may be NotDrawn."""
    bad = problems(subject, None, accent, ground)
    if bad: raise ValueError("; ".join(bad))
    t, variant = pick(subject); marks = subject.get("identity", "landmarks") != "none"
    if t == "event_up_down": sc = tpl_harbour(subject) if variant == "harbour" else tpl_event(subject, marks)
    elif t == "island_plant": sc = tpl_island(subject)
    elif t == "refinery": sc = tpl_refinery(subject)
    elif t == "aerial_intake": sc = tpl_aerial(subject, marks)
    elif t == "cooling_towers": sc = tpl_cooling(subject, marks)
    else: sc = tpl_identity_row(subject, marks)
    name = preset_of(accent) if palette == "auto" else palette
    if name in (None, "grey"): name = None
    gr = ground or (leaves_palette().preset(name)["BG"] if name else PAPER)
    svgs = {m: recolor(sc.svg(m), name, accent).replace("__GROUND__", gr) for m in ("scene", "focus", "bg", "noid", "core", "bgnoid", "flagsonly", "bgsky")}
    tpl = t + ("/" + variant if variant else "")
    return {"svgs": svgs, "scene": sc, "template": tpl, "palette": name,
            "meta": {"fact_driven": getattr(sc, "meta", {}).get("fact_driven", []), "targets": [p["name"] for p in sc.pieces if p["role"] == "target"], "W": sc.W, "H": sc.H}}


def draw(subject, width, accent, ground):
    """See the module docstring. ground may be None (the colour set's paper, else the prototype's)."""
    bad = problems(subject, width, accent, ground) + (["width: required"] if width is None else []) + (["accent: #rrggbb required"] if accent is None else [])
    if bad: return {"refused": bad}
    try: r = build(subject, accent, ground)
    except NotDrawn as e: return {"none": str(e)}
    W, H = r["meta"]["W"], r["meta"]["H"]
    try: inner_svg = GATE.flatten(r["svgs"]["scene"], W, H, snapper(r["palette"]))
    except ValueError as e: return {"none": f"the picture cannot be said in a hero's markup: {e}"}
    k = width / float(CW); svg = f'<g transform="scale({k:.5f})">{inner_svg}</g>'
    if len(svg) > MAX_BYTES: return {"none": f"{len(svg)} bytes, over the {MAX_BYTES} a scene may be"}
    return {"svg": svg, "w": float(width), "h": round(H * k, 2), "scene": r["template"], "caption": ""}


if __name__ == "__main__":
    out = draw(json.loads(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 1440, sys.argv[3] if len(sys.argv) > 3 else "#d4a017", None)
    print({k: (v if k != "svg" else f"{len(v)} bytes") for k, v in out.items()})
