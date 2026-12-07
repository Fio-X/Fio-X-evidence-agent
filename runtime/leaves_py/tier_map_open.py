"""tier_map_open layer: the opening picture of a story page whose lead is one period of one measure across twelve members or more that a map
can place: the members' countries filled in three tiers (one hue in three steps, the page's class greys) at two cuts, with the members
the story rests on called out in large type and the three tiers' member counts as big numbers beside the map, the picture as wide as the
content box. Two or three members are the focus (data "focus", the first the largest note): the highest, the lowest and, where the data
holds an earlier period for every member, the one that moved most. A focus country keeps its tier fill and gains an outline and a dot in its
paint; a LARGE three-line note stands in the column on the side of the map its dot lies on, on a leader that ends in a hollow circle: the name
(bold, with its role word), the member's value (a big serif number: the same thing in every note, the level) and one line of words (the
tier it stands in with the tier's member count, or, for the mover, its change with sign and unit). The tier counts stand under the notes in
the right column, each a swatch, a big number and the tier named by its cuts. A member the data has no value for is grey with a dashed
outline, never filled and never guessed. Two hues at most: the accent where the page gives it (data "accent_only", the members the page
headline names; without it the focus whose role is "rise"), the ink for every other focus. Every printed number is a ledger entry printed
with FX.entry; the geometry reads the request's series cells, and the leaf refuses a printed value that is not the one its cell gives.

hero.data (the data shape this leaf eats; run.py leaf): {
  "unit": segs?,                                    # what the numbers are, once, small in the top left (none: no caption)
  "name_kind": "place" | <kind>?,                   # how a member's name is looked up (default place)
  "scale": number?,                                 # a printed value is the cell times scale (default 1)
  "how": segs?,                                     # the chart's reading line under the period, over the picture (wbkit.reading_line, data-part how_to_read): the page prints no second one
  "period": ledger src,                             # the period:<table>:<period> entry of the period drawn
  "cells": [{"code": code, "at": [lon, lat],        # a member and one point inside its country (layer 1 reads it from the attributes table)
             "value": series src}                   # its value (the tier); none with "missing": true for a member the data has no value for
           | {"code": code, "at": [lon, lat], "missing": true}],
  "cuts": [ledger src, ledger src], "cut_scale": number,   # the two tier cuts, fact:<key>.tick<i> entries, ascending; a cut's printed number over its raw value
  "counts": {"lo": src, "mid": src, "hi": src}?,    # the members per tier as ledger entries (the leaf checks them against the cells); none: the tiers by their cuts alone
  "focus": [{"code": code, "role": "lead" | "low" | "rise" | "fall",
             "val": ledger src,                     # the big number: ALWAYS the member's value in the period drawn
             "head": segs, "line": segs,            # the note's first line (name and role word) and third line
             "a": series src?, "a_val": ledger src?, "delta": ledger src?}],   # a mover's earlier cell, its value and the change, bare (checked against the cells)
  "accent_only": [code, ...]?}                      # the focus members drawn in the accent (story.accent_only); the others in ink
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each focus member's value, the two cuts (axis
ticks), the three tier counts, a mover's earlier value and change (op minus, larger less smaller).
needs new wording: the role words, the tier words and the third line come from the data as segments; the leaf holds no page wording.
Refuses: fewer than twelve members with a value, a cell twice, a code that is no code, a point off the globe, a missing member that holds a
value, a value that is no series cell, fewer than two or more than three focus members, a focus that is no valued member, a role that is none
of the four, a printed value, change or count that is not the cells', cuts that are not two ascending tick entries, a period entry that is not
a period, a digit in a literal word, a text that leaves the picture or overlaps another, a board too narrow, no Natural Earth file."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)
import member_map as MM  # the map's own reader of the countries' outlines (geo.NE): the one file read of the map code

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "tier_map_open"
CELLS_MIN, FOCUS_MIN, FOCUS_MAX = 12, 2, 3
ROLES = ("lead", "low", "rise", "fall")
INK, ACCENT = "var(--t-title)", "var(--accent)"
CUT_ID = re.compile(r"fact:[A-Za-z0-9_]+\.tick[0-9]+")
CLASS_KEYS = ("lo", "mid", "hi")
FILLS = K.STORY_CLASS_FILLS   # the three tiers lowest first: one hue in three steps (the page's class greys)
EMPTY = K.STORY_EMPTY         # the land of no member
prod.KNOBS[NODE] = dict(
    width=(1140, (700, 1400, 10), "picture width in px"), plot_h=(520, (300, 640, 10), "height of the map in px (the first screen)"),
    note_w=(300, (240, 420, 10), "width of each note column in px"),
    outline_w=(3, (1.5, 6, 0.5), "a focus country's outline width in px"), dot_r=(6, (3, 10, 0.5), "radius px of a focus country's dot"),
    big_size=(46, (32, 64, 1), "size px of the first focus note's number"), small_size=(32, (20, 46, 1), "size px of the other notes' numbers and of the tier counts"),
    label_size=(15, (11, 22, 1), "size px of the tier names and the caption"),
    simplify=(2, (1, 8, 1), "keep every n-th point of a coastline"))

NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?")


def printed(text):
    """(number, decimals) of the number a printed text opens with (a unit may follow); None when it opens with none."""
    m = NUM.match(text.strip())
    if not m: return None
    return float(m.group(0).replace(",", "").replace("−", "-")), len(m.group(1) or "")


def check_text(src, v, scale, what):
    """The printed text opens with the value (times scale) as rounded to its own decimals; anything else refuses."""
    t = FX.text(src); p = printed(t)
    if p is None: raise Refused(f"tier_map_open: {what} prints {t!r} ({src}), no number")
    n, dec = p
    if abs(n - v * scale) > 0.5 * 10 ** -dec + 1e-9 * max(1.0, abs(v * scale)):
        raise Refused(f"tier_map_open: {what} prints {t!r} ({src}), its value is {v * scale:g}")


def paint(f, c, role):
    """The focus member's one paint: the accent where the page gives it (accent_only) else where its role is the rise; every other the ink."""
    only = f.d.get("accent_only")
    if only is None: return ACCENT if role == "rise" else INK
    if not isinstance(only, list) or not all(isinstance(a, str) for a in only): raise Refused("tier_map_open: accent_only is a list of codes")
    return ACCENT if c in only else K.mark_ink(NODE, f.d, c)   # the ink (the headline's other end: story ink_only, contrast_paint) or, on a story page, the mid grey


def text_fill(p):
    return "var(--accent-text,var(--accent))" if p == ACCENT else "var(--t-body)" if p == K.MARK_GREY else p


def tier_label(f, i):
    """The segments naming tier i by its cuts' entries (the map's own words)."""
    a, b = f.cuts
    return ([{"word": "map.class.under"}, {"src": a}] if i == 0 else [{"src": a}, {"word": "map.class.span"}, {"src": b}] if i == 1
            else [{"src": b}, {"word": "map.class.up"}])


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.W = d, k, k("width")
        if d.get("unit") is not None: K.segs(d["unit"], "unit")   # no unit in the data: no caption
        kind = d.get("name_kind", "place")
        scale = d.get("scale", 1)
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"tier_map_open: scale {scale!r} is no number above 0")
        f.scale = scale
        cells = d.get("cells")
        if not isinstance(cells, list): raise Refused("tier_map_open: cells is a list")
        codes = [c.get("code") if isinstance(c, dict) else None for c in cells]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"tier_map_open: the cells' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"tier_map_open: the cells {twice} come twice")
        f.cells = []
        for c in cells:
            at = c.get("at")
            if not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in at) and -180 <= at[0] <= 180 and -90 <= at[1] <= 90):
                raise Refused(f"tier_map_open: cell {c['code']}'s point {at!r} is no [lon, lat] on the globe")
            miss = c.get("missing") is True
            if miss and c.get("value") is not None: raise Refused(f"tier_map_open: member {c['code']} is missing and holds a value")
            v = None if miss else K.val(c.get("value"))
            if v is not None and not math.isfinite(v): raise Refused(f"tier_map_open: member {c['code']}'s value is no number")
            f.cells.append(dict(code=c["code"], at=tuple(at), v=v, miss=miss, name=K.named(c["code"], kind)))
        f.valued = [c for c in f.cells if not c["miss"]]
        if len(f.valued) < CELLS_MIN: raise Refused(f"tier_map_open: fewer than {CELLS_MIN} members with a value")
        per = d.get("period")
        if not isinstance(per, str) or not per.startswith("period:"): raise Refused(f"tier_map_open: the period entry {per!r} is no period:<table>:<period>")
        f.period = K.ent(per)
        # the two cuts, ascending, as tick entries; each member's tier
        cuts = d.get("cuts"); cs = d.get("cut_scale")
        if not (isinstance(cuts, list) and len(cuts) == 2 and all(isinstance(x, str) and CUT_ID.fullmatch(x) for x in cuts)): raise Refused("tier_map_open: cuts is two axis tick entries (fact:<key>.tick<i>)")
        if isinstance(cs, bool) or not isinstance(cs, (int, float)) or not cs > 0: raise Refused(f"tier_map_open: cut_scale {cs!r} is no number above 0")
        raw = []
        for src in cuts:
            text = FX.text(src)
            try: raw.append(float(text.replace(",", "").replace("−", "-").rstrip("%")) / cs)
            except ValueError: raise Refused(f"tier_map_open: the cut {text!r} ({src}) is no number")
        if not raw[0] < raw[1]: raise Refused(f"tier_map_open: the cuts are not ascending: {cuts}")
        f.cuts = cuts
        for c in f.valued: c["tier"] = (c["v"] >= raw[0]) + (c["v"] >= raw[1])
        ct = d.get("counts")   # optional: layer 1 counts members only where every member has a value (a missing one: no counts, the tiers named by their cuts alone)
        if ct is not None:
            if not (isinstance(ct, dict) and set(ct) == set(CLASS_KEYS)): raise Refused("tier_map_open: counts needs lo, mid and hi entries")
            for i, key in enumerate(CLASS_KEYS):
                text = FX.text(ct[key]).strip()
                if not text.isdigit() or int(text) != sum(1 for c in f.valued if c["tier"] == i):
                    raise Refused(f"tier_map_open: the {key} tier count {text!r} is not the number of members in that tier")
        f.counts = ct
        byc = {c["code"]: c for c in f.cells}
        foc = d.get("focus")
        if not isinstance(foc, list) or not FOCUS_MIN <= len(foc) <= FOCUS_MAX: raise Refused(f"tier_map_open: focus is {FOCUS_MIN} to {FOCUS_MAX} members")
        fc = [x.get("code") if isinstance(x, dict) else None for x in foc]
        if len(set(fc)) != len(fc) or any(c not in byc or byc[c]["miss"] for c in fc): raise Refused(f"tier_map_open: focus names {fc!r}, not distinct valued members")
        f.focus = []
        for x in foc:
            c, role = x["code"], x.get("role")
            if role not in ROLES: raise Refused(f"tier_map_open: focus {c}'s role {role!r} is none of {ROLES}")
            for key in ("val", "head", "line"):
                if not x.get(key): raise Refused(f"tier_map_open: focus {c} lacks {key}")
            r = byc[c]
            check_text(x["val"], r["v"], scale, f"{c}'s value")
            if x.get("a") is not None or x.get("delta") is not None:   # a mover: its earlier value and the change are the cells'
                for key in ("a", "a_val", "delta"):
                    if not x.get(key): raise Refused(f"tier_map_open: focus {c} lacks {key}")
                va = K.val(x["a"])
                if K.period_of(x["a"]) == K.period_of(d["cells"][codes.index(c)]["value"]): raise Refused(f"tier_map_open: focus {c}'s two cells are at one period")
                check_text(x["a_val"], va, scale, f"{c}'s earlier value"); check_text(x["delta"], abs(r["v"] - va), scale, f"{c}'s change")
            K.segs(x["head"], f"{c}'s note head"); K.segs(x["line"], f"{c}'s note line")
            f.focus.append(dict(code=c, role=role, cell=r, head=x["head"], line=x["line"], val=x["val"], paint=paint(f, c, role)))
        only = d.get("accent_only")
        if only is not None: paint(f, fc[0], f.focus[0]["role"])
        f.hues = {x["paint"] for x in f.focus}
        f.H = 0

    def xy(f, c):
        lon, lat = c["at"] if isinstance(c, dict) else c
        return f.ox + (lon - f.ext[0]) * f.kx * f.s, f.top + (f.ext[3] - lat) * f.s


def block(f, x):
    """(size of the note's number, baselines of its three lines from its top, total height) for focus x (the first focus has the big size)."""
    big = f.k("big_size") if x is f.focus[0] else f.k("small_size")
    b1 = 24 * 0.9
    b2 = b1 + 24 * 0.25 + 4 + big * 1.1   # (the bake measures the serif number's glyphs: room above and under it)
    b3 = b2 + big * 0.45 + 2 + 15 * 1.0
    return big, (b1, b2, b3), b3 + 15 * 0.25 + 15 * 1.3   # room for a second line of words


def pack(wants, heights, lo, hi, gap):
    """Tops as near the wanted ones as they can be, in the given order, each `gap` under the block above, all within [lo, hi - height]; None when they do not fit."""
    out = []
    for w, h in zip(wants, heights):
        out.append(max(min(max(w, lo), hi - h), (out[-1] + heights[len(out) - 1] + gap) if out else lo))
    for i in range(len(out) - 1, -1, -1):
        cap = hi - heights[i] if i == len(out) - 1 else out[i + 1] - gap - heights[i]
        out[i] = min(out[i], cap)
    return out if not out or out[0] >= lo - 1e-9 else None


NEAR = 10.0   # degrees past the points' box within which a piece of a member's country counts as part of the region (an overseas piece does not)


def frame_map(f, fs, owned, left=True):
    """The map's extent over every cell's point and the pieces of the members' countries near them (so no member is cut at the edge), with a margin,
    never wider than the globe, one scale for both axes, centred between the two note columns; sets f.ext, f.kx, f.s, f.ox, f.dw, f.mh."""
    lons = [c["at"][0] for c in f.cells]; lats = [c["at"][1] for c in f.cells]
    for i in owned:
        for poly in MM.polys(fs[i]["geometry"]):
            ring = poly[0]
            bx0, bx1, by0, by1 = min(p[0] for p in ring), max(p[0] for p in ring), min(p[1] for p in ring), max(p[1] for p in ring)
            if min(lons) - NEAR <= (bx0 + bx1) / 2 <= max(lons) + NEAR and min(lats) - NEAR <= (by0 + by1) / 2 <= max(lats) + NEAR:
                lons += [bx0, bx1]; lats += [by0, by1]
    pad_x, pad_y = max(2.0, 0.05 * (max(lons) - min(lons))), max(2.0, 0.05 * (max(lats) - min(lats)))
    lon0, lon1 = max(-180.0, min(lons) - pad_x), min(180.0, max(lons) + pad_x)
    lat0, lat1 = max(-85.0, min(lats) - pad_y), min(85.0, max(lats) + pad_y)
    if lon1 - lon0 < 30: mid = (lon0 + lon1) / 2; lon0, lon1 = mid - 15, mid + 15
    if lat1 - lat0 < 20: mid = (lat0 + lat1) / 2; lat0, lat1 = mid - 10, mid + 10
    f.ext = (lon0, lat0, max(lon1, lon0 + 1), min(85.0, lat1))
    f.kx = math.cos(math.radians((f.ext[1] + f.ext[3]) / 2))
    room = f.W - (2 if left else 1) * (f.k("note_w") + 44) - (0 if left else 8)   # no note on the left: the map stands at the left edge and the column is the right one's
    if room < 200: raise Refused("tier_map_open: the board is too narrow for the notes and the map (map under 200 px)")
    f.s = min(room / ((f.ext[2] - f.ext[0]) * f.kx), f.k("plot_h") / (f.ext[3] - f.ext[1]))
    f.dw = (f.ext[2] - f.ext[0]) * f.kx * f.s
    f.mh = (f.ext[3] - f.ext[1]) * f.s
    f.ox = (f.W - f.dw) / 2 if left else 8.0


def cl_tier_map_open(f, occ):
    d, W, k = f.d, f.W, f.k
    label = k("label_size")
    B = K.Boxes(W, 10 ** 6); o = []
    cap = d.get("unit") is not None
    ty = 46 if cap else 24
    how = d.get("how")   # the reading line stands under the period, the map under it
    f.top = ty + 24 + (K.how_height(how, label, W - 16) if how else 0)
    fs = MM.features()
    owned = {}
    for c in f.cells:
        i = MM.owner(c["at"], fs)
        if i is not None and i not in owned: owned[i] = c
    frame_map(f, fs, owned)
    if not any((c["at"][0] - f.ext[0]) * f.kx * f.s < f.dw / 2 for c in (x["cell"] for x in f.focus)): frame_map(f, fs, owned, left=False)
    # the unit, small, top left; the period under it
    if cap: o.append(K.words(B, d["unit"], "unit", 8, 18, label - 2, "var(--t-sec)", italic=True)[0])
    p_svg, p_txt = f.period
    o.append(K.txt(B, 8, ty, 22, "var(--t-title)", p_svg, tw(p_txt, 22), weight=700, tag="period"))
    if how: o.append(K.reading_line(B, how, 8, ty + 24, label, W - 16))
    # the countries: the land of no member, then each member by its tier (a missing one grey with a dashed outline); a member whose country
    # the point does not single out (or a city state) is a ringed circle at its point in its tier colour
    st = int(k("simplify")); lon0, lat0, lon1, lat1 = f.ext
    land, filled, rings = [], [], []
    for i, ft in enumerate(fs):
        parts = []
        for poly in MM.polys(ft["geometry"]):
            ring = poly[0]
            if max(p[0] for p in ring) < lon0 or min(p[0] for p in ring) > lon1 or max(p[1] for p in ring) < lat0 or min(p[1] for p in ring) > lat1: continue
            pts = [f.xy((max(lon0 - 2, min(lon1 + 2, lo)), max(lat0 - 2, min(lat1 + 2, la)))) for lo, la in ring[::st] + [ring[-1]]]
            parts.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z")
        if not parts: continue
        dpath = "".join(parts)
        if i in owned:
            filled.append((owned[i], dpath))
            if not owned[i]["miss"] and MM.tiny(ft, f): rings.append(owned[i])
        else: land.append(dpath)
    rings += [c for c in f.valued if c not in owned.values()]
    x0, y0 = f.ox, f.top
    o.append(f'<clipPath id="tm-clip"><rect x="{x0:.1f}" y="{y0:.1f}" width="{f.dw:.1f}" height="{f.mh:.1f}"/></clipPath>')
    o.append(f'<g clip-path="url(#tm-clip)"><path d="{"".join(land)}" fill="{EMPTY}" stroke="var(--bg)" stroke-width="0.5" data-part="land" data-role="land"/>')
    for c, dpath in filled:
        if c["miss"]:
            o.append(f'<path d="{dpath}" fill="{EMPTY}" stroke="var(--t-sec)" stroke-width="1.2" stroke-dasharray="4 3" data-code="{esc(c["code"])}" data-missing="1"/>')
        else:
            o.append(f'<path d="{dpath}" fill="{FILLS[c["tier"]]}" stroke="var(--bg)" stroke-width="0.6" data-code="{esc(c["code"])}" data-class="{CLASS_KEYS[c["tier"]]}" data-tier="1"/>')
    foc = {x["code"]: x for x in f.focus}
    for x in reversed(f.focus):   # the focus outline over every fill
        dp = next((dpath for c, dpath in filled if c["code"] == x["code"]), None)
        if dp: o.append(f'<path d="{dp}" fill="none" stroke="{x["paint"]}" stroke-width="{k("outline_w")}" stroke-linejoin="round" data-code="{esc(x["code"])}" data-role="{x["role"]}"/>')
    for c in rings:
        px, py = f.xy(c)
        o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="{FILLS[c["tier"]]}" stroke="var(--t-title)" stroke-width="0.8" data-part="marker" data-code="{esc(c["code"])}" data-tier="1"/>')
    o.append("</g>")
    # the focus dots (after the clip so a small country's dot is whole)
    for x in f.focus:
        px, py = f.xy(x["cell"])
        o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{k("dot_r")}" fill="{x["paint"]}" stroke="var(--bg)" stroke-width="2" data-code="{esc(x["code"])}" data-dot="1"/>')
    # the notes: each in the column on the side of the map its dot lies on, level with its dot as far as the others allow
    mid = f.ox + f.dw / 2
    side = {x["code"]: ("L" if f.xy(x["cell"])[0] < mid else "R") for x in f.focus}
    nw = k("note_w")
    # the right column's tier counts, bottom-aligned with the map's bottom (the column grows when its notes need the room)
    tiers = [(i, tier_label(f, i)) for i in (2, 1, 0)]
    big_c = k("small_size")
    row_h = big_c * 1.5 if f.counts else label * 2.2
    miss = [c for c in f.cells if c["miss"]]
    leg_n = 3 + (1 if miss else 0)
    leg_h = leg_n * row_h + 8
    right = sorted([x for x in f.focus if side[x["code"]] == "R"], key=lambda x: f.xy(x["cell"])[1])
    left = sorted([x for x in f.focus if side[x["code"]] == "L"], key=lambda x: f.xy(x["cell"])[1])
    need_r = sum(block(f, x)[2] for x in right) + 14 * len(right) + 10
    bottom = max(f.top + f.mh, f.top + need_r + leg_h)
    nxr, nxl = f.ox + f.dw + 36, f.ox - 36
    for col, xs in (("L", left), ("R", right)):
        if not xs: continue
        hs = [block(f, x)[2] for x in xs]
        hi = bottom - (leg_h + 14 if col == "R" else 0)
        tops = pack([f.xy(x["cell"])[1] - h / 2 for x, h in zip(xs, hs)], hs, f.top - 6, hi, 14)
        if tops is None: raise Refused(f"tier_map_open: the notes do not fit the {'left' if col == 'L' else 'right'} column")
        for x, t in zip(xs, tops):
            big, (b1, b2, b3), h = block(f, x)
            p, fill = x["paint"], text_fill(x["paint"])
            px, py = f.xy(x["cell"])
            nx = nxr if col == "R" else nxl
            ex = nx - 8 if col == "R" else nx + 8
            an = "start" if col == "R" else "end"
            o.append(f'<line x1="{px:.1f}" y1="{py:.1f}" x2="{ex:.1f}" y2="{t + b1 - 8:.1f}" stroke="{p}" stroke-width="2" data-role="leader" data-leader="{esc(x["code"])}"/>'
                     f'<circle cx="{ex:.1f}" cy="{t + b1 - 8:.1f}" r="4" fill="var(--bg)" stroke="{p}" stroke-width="2" data-role="leader" data-leader-end="{esc(x["code"])}"/>')
            o.append(K.words(B, x["head"], f"note head {x['code']}", nx, t + b1, 24, fill, weight=700, max_w=nw, anchor=an)[0])
            o.append(K.words(B, [{"src": x["val"]}], f"note number {x['code']}", nx, t + b2, big, fill, weight=700, serif=True, max_w=nw, anchor=an)[0])
            o.append(K.words(B, x["line"], f"note line {x['code']}", nx, t + b3, 15, "var(--t-body)", max_w=nw, max_lines=2, anchor=an)[0])
    # the tier counts: swatch, big number, the tier named by its cuts
    ly = bottom - leg_h + 4
    for n, (i, lab) in enumerate(tiers):
        y = ly + n * row_h + big_c * 0.9
        o.append(f'<rect x="{nxr:.1f}" y="{y - big_c * 0.7:.1f}" width="{big_c * 0.7:.1f}" height="{big_c * 0.7:.1f}" rx="3" fill="{FILLS[i]}" data-part="legend" data-class="{CLASS_KEYS[i]}" data-role="legend"/>')
        cx = nxr + big_c * 0.7 + 10
        if not f.counts:   # no counts: the tier named by its cuts alone, beside its swatch
            o.append(K.words(B, lab, f"tier name {CLASS_KEYS[i]}", cx, y - big_c * 0.15, label + 1, "var(--t-title)", weight=700, max_w=nw - (cx - nxr))[0])
            continue
        cnt = f.counts[CLASS_KEYS[i]]
        o.append(K.words(B, [{"src": cnt}], f"tier count {CLASS_KEYS[i]}", cx, y, big_c, "var(--t-title)", weight=700, serif=True)[0])
        cw = tw(FX.text(cnt), big_c)
        o.append(K.words(B, [{"word": "map.class.members"}, {"word": "map.class.dot"}, *lab], f"tier name {CLASS_KEYS[i]}", cx + cw + 6, y, label, "var(--t-sec)", max_w=nw - (cx - nxr) - cw - 6)[0])
    if miss:
        y = ly + 3 * row_h + big_c * 0.9
        o.append(f'<rect x="{nxr:.1f}" y="{y - big_c * 0.7:.1f}" width="{big_c * 0.7:.1f}" height="{big_c * 0.7:.1f}" rx="3" fill="{EMPTY}" stroke="var(--t-sec)" stroke-width="1.2" stroke-dasharray="4 3" data-part="legend" data-missing="1" data-role="legend"/>')
        o.append(K.words(B, [{"word": "story.open.no_data"}], "no data", nxr + big_c * 0.7 + 10, y, label, "var(--t-sec)", max_w=nw)[0])
    f.H = int(bottom + 12); B.h = f.H
    for (bx0, by0, bx1, by1), tag in B.b:
        if by1 > f.H + 0.5 or bx0 < -0.5 or bx1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


TIER_MAP_OPEN_LAYERS = dict(tier_map_open=(cl_tier_map_open, None))
TIER_MAP_OPEN_SVG = ["tier_map_open"]


def draw(h):
    f = Frame(h)
    inner = cl_tier_map_open(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "tier_map_open"), f.W, f.H
