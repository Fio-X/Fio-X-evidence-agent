"""member_map layer: a map in which every member the data places is filled by its value, in line.py's layer style: the
countries' outlines in light grey (the request's Natural Earth file, geo.NE), each member's country filled in one of five
steps of the accent (lowest to highest of the members drawn; equal bins over that range), a legend of the five steps with
the lowest and the highest value printed at its ends, and a short call-out for each member that carries a value text: a dot
at its point, a leader to the left or right margin, its name and its value. A member is matched to the country whose outline
holds its point. The map keeps the frame's aspect: the extent is the members' points with a margin, never wider than the globe.
Every printed number is a ledger entry printed with FX.entry; every word comes with the request as segments or is a name
row; the picture holds no number of its own (the bins' edges are not printed: the legend names its two ends only).

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs,                      # the measure's name and unit, once, in the head
  "name_kind": "place" | <kind>?,                   # how a name is looked up (default place)
  "cells": [{"code": code,                          # a member; its name is the request's label for the code
             "at": [lon, lat],                      # one point inside the member's country (layer 1 reads it from the attributes table)
             "value": series src,                   # its value (geometry only: the colour step)
             "text": ledger src?}],                 # its value as printed; the member gets a call-out only with one
  "ends": {"lo": ledger src, "hi": ledger src},     # the lowest and the highest member's value as printed (the legend's ends)
  "footnote": segs?,                                # layer 1's line under the picture
  "how": segs?,                                     # the chart's reading line under the head, over the legend (wbkit.reading_line)
  "classes": {"cuts": [ledger src, ledger src],     # style classes=cuts: the two class cuts, fact:<key>.tick<i> entries, ascending
              "scale": number,                       # a cut's printed number over its value in the rows' own unit (the value format's scale)
              "counts": {"lo": src, "mid": src, "hi": src}?}}  # the members per class as ledger entries (the leaf checks them against the cells)
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
Style classes=cuts (default ramp, the five steps above, unchanged): three classes, a value at or above the upper cut in the accent, from the
lower cut up to the upper cut in a lighter step of the accent, below the lower cut in grey; the legend names each class by its cuts' printed
entries (never a number of its own). legend_first=on: one legend row tight above the map, one cell per class (the highest first): its swatch,
the class named by its cuts (its range) and, when the data gives counts, " · n members"; on a story page with a member in the accent, the
accent's swatch and the words saying it marks the members the section's headline names close the same row (or, when the row has no room for
them, stand over it as words alone); and one member of each class that holds a value text (class_example) is called out with its name and
value only (the row names the class, so the call-out does not say it again). off: one compact row of the three. small_marker=on: a member
whose country is smaller than MARKER_PX in its narrower side gets a ringed circle (marker_r px) at its point, in its colour. callout_ends=on:
only the highest and the lowest member are called out (with legend_first=on also each class's example).
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each called-out member's value.
needs new wording: none fixed; the names, the head and the footnote come from the data as segments.
Refuses: fewer than four cells, a cell twice, a code that is no code, a point off the globe, a point inside no country (or two
cells in one country), no Natural Earth file, a value that is no series cell, a call-out with no value text, ends that are no
ledger entries or are not the lowest and the highest called-out values' texts of a member, a call-out column too full for the
picture's height, a digit in a literal word, a text that leaves the picture or overlaps another, a board too narrow (under 480 px)."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "member_map"
CELLS_MIN = 4
BINS = 5
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"), margin=(150, (100, 260, 10), "width of each call-out column in px"),
    simplify=(2, (1, 8, 1), "keep every n-th point of a coastline"), line_h=(40, (30, 70, 2), "distance between two call-outs in px"),
    max_h=(0.6, (0.3, 1.0, 0.05), "the map's tallest height as a share of the picture's width"),
    classes=("ramp", ("ramp", "cuts"), "colour: five equal steps of the accent, or three classes at two cuts (needs data.classes)"),
    legend_first=("off", ("on", "off"), "with classes=cuts: one legend row tight above the map (each class's range and count) and each class's example called out, or one compact row"),
    small_marker=("off", ("on", "off"), "a ringed circle at the point of a member whose country is too small to see its fill"),
    callout_ends=("off", ("on", "off"), "call out only the highest and the lowest member"),
    marker_r=(4.2, (3, 7, 0.2), "radius of a small member's circle in px"))
MARKER_PX = 14        # a country whose narrower side is under this many px is "small" (drawing size, no data)
CUT_ID = re.compile(r"fact:[A-Za-z0-9_]+\.tick[0-9]+")
# the three classes' fills, lowest first: grey, a lighter step of the accent, the accent
CLASS_FILLS = (K.GREY_RAMP[0], "color-mix(in srgb, var(--accent) 32%, #ffffff)", "var(--accent)")
# on a story page (the data gives accent_only: the members the section's headline names) the accent is only theirs: the highest class
# is then a warm grey, the middle class a lighter neutral grey, the lowest a pale neutral grey (no red but the named members),
# and the land of no member paler still (wbkit.STORY_CLASS_FILLS, STORY_EMPTY; rankbar's class bars use the same three)
STORY_FILLS = K.STORY_CLASS_FILLS
CLASS_KEYS = ("lo", "mid", "hi")
ROW_GAP = 28          # between two cells of the one-row class legend, in px
def features():
    """The Natural Earth features the request names (geo.NE), read by geo's own reader (the one file read of the map code)."""
    import geo as G
    if not G.NE: raise Refused("member_map: the request names no Natural Earth file")
    try: return G.features()[0]
    except OSError: raise Refused("member_map: the request names no Natural Earth file")


def polys(g):
    if not g: return []
    return g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]] if g["type"] == "Polygon" else []


def inside(pt, ring):
    x, y = pt; c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def owner(pt, fs):
    """The index of the feature one of whose outer rings holds the point, else None."""
    for i, f in enumerate(fs):
        for poly in polys(f["geometry"]):
            ring = poly[0]
            if min(p[0] for p in ring) <= pt[0] <= max(p[0] for p in ring) and min(p[1] for p in ring) <= pt[1] <= max(p[1] for p in ring) and inside(pt, ring):
                return i
    return None


def classes(d, cells):
    """The three classes of style classes=cuts: ({"cuts": [raw, raw], "src": [src, src], "counts": {lo, mid, hi: src}?}), each cell given
    its class number (0 lowest .. 2 highest) as "_c". A cut is a tick entry of layer 1 (fact:<key>.tick<i>) whose printed number over the
    data's scale is its raw value; the cuts ascend; a count the data gives must be the cells' own count of that class."""
    c = d.get("classes")
    if not isinstance(c, dict): raise Refused("member_map: classes=cuts needs data.classes")
    cuts, scale = c.get("cuts"), c.get("scale")
    if not (isinstance(cuts, list) and len(cuts) == 2 and all(isinstance(x, str) and CUT_ID.fullmatch(x) for x in cuts)):
        raise Refused("member_map: classes.cuts is two axis tick entries (fact:<key>.tick<i>)")
    if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"member_map: classes.scale {scale!r} is no number above 0")
    raw = []
    for src in cuts:
        text = FX.text(src)
        try: raw.append(float(text.replace(",", "").replace("\u2212", "-").rstrip("%")) / scale)
        except ValueError: raise Refused(f"member_map: the cut {text!r} ({src}) is no number")
    if not raw[0] < raw[1]: raise Refused(f"member_map: the cuts are not ascending: {cuts}")
    for cell in cells: cell["_c"] = (cell["_v"] >= raw[0]) + (cell["_v"] >= raw[1])
    out = {"cuts": raw, "src": cuts}
    if c.get("counts") is not None:
        ct = c["counts"]
        if not (isinstance(ct, dict) and set(ct) == set(CLASS_KEYS)): raise Refused("member_map: classes.counts needs lo, mid and hi entries")
        for i, key in enumerate(CLASS_KEYS):
            text = FX.text(ct[key]).strip()
            if not text.isdigit() or int(text) != sum(1 for cell in cells if cell["_c"] == i):
                raise Refused(f"member_map: the {key} class count {text!r} is not the number of cells in that class")
        out["counts"] = ct
    return out


def class_label(f, i):
    """The segments naming class i by its cuts' entries."""
    a, b = f.cuts["src"]
    return ([{"word": "map.class.under"}, {"src": a}] if i == 0 else [{"src": a}, {"word": "map.class.span"}, {"src": b}] if i == 1
            else [{"src": b}, {"word": "map.class.up"}])


def class_example(f, i):
    """The cell that stands for class i in the legend: of the cells with a value text in it, the highest (lowest class: the lowest, middle:
    the one nearest the middle of its cuts); None when no cell of the class has a text."""
    own = [c for c in f.cells if c["_c"] == i and c.get("text")]
    if not own: return None
    if i == 0: return min(own, key=lambda c: (c["_v"], c["code"]))
    if i == 2: return max(own, key=lambda c: (c["_v"], c["code"]))
    mid = sum(f.cuts["cuts"]) / 2
    return min(own, key=lambda c: (abs(c["_v"] - mid), c["code"]))


def legend_cuts(f, B, size, ly):
    """The three classes' compact legend over the map (style classes=cuts, legend_first=off): columns of equal width, the highest class first,
    each a swatch and the class named by its cuts; the accent's own line under it when a member is named. Returns the svg."""
    col = (f.W - 16) / 3; o = []
    for n, i in enumerate((2, 1, 0)):     # the highest class first, as the sample reads
        x = 8 + n * col
        o.append(f'<rect x="{x:.1f}" y="{ly - size * 0.8:.1f}" width="{size:.1f}" height="{size:.1f}" fill="{f.fills[i]}" data-part="legend" data-class="{CLASS_KEYS[i]}" data-role="legend"/>')
        o.append(K.words(B, class_label(f, i), "class legend", x + size + 8, ly, size, "var(--t-title)", weight=700, max_w=col - size - 16)[0])
    if f.named: o.append(K.map_named_key(B, 8, ly + size * 2.3, size, f.hot)[0])   # the accent's own line, when a member in it is not called out
    return "".join(o)


def cell_text(B, lab, cnt, x, y, size, tag):
    """One legend cell's words as one <text> (one run, so the count follows the range with no gap of its own): the range bold in ink, the
    count (when given) plain in the secondary grey; every number a ledger entry. Its box is checked."""
    run = lambda sg: "".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in K.segs(sg, tag))
    w = tw(K.plain(lab, tag) + (K.plain(cnt, tag) if cnt else ""), size)
    B.add(x, y - size * 0.8, x + w, y + size * 0.25, tag)
    body = f'<tspan font-weight="700">{run(lab)}</tspan>' + (f'<tspan fill="var(--t-sec)">{run(cnt)}</tspan>' if cnt else "")
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="start" fill="var(--t-title)">{body}</text>'


def legend_row(f, B, size, ly, plan=False):
    """legend_first=on: the classes' one legend row tight above the map, the highest class first, each cell a swatch, the class named by its
    cuts (bold) and, when the data gives counts, " · n members" (ledger entries only); the accent's swatch and words close the row when a
    member is named and the row has room. plan=True only measures: (the three cells fit the picture's width, the accent's cell fits after
    them). Returns the svg (or the fit)."""
    cells = []
    for i in (2, 1, 0):
        lab = class_label(f, i)
        cnt = [{"word": "map.class.dot"}, {"src": f.cuts["counts"][CLASS_KEYS[i]]}, {"word": "map.class.members"}] if f.cuts.get("counts") else None
        cells.append((i, lab, cnt, size + 6 + tw(K.plain(lab, "class legend"), size) + (tw(K.plain(cnt, "class legend count"), size) if cnt else 0)))
    named_w = size + 6 + tw(K.plain(K.named_key_segs(f.hot), "map legend"), size)
    used = 8 + sum(c[3] for c in cells) + ROW_GAP * len(cells)
    fits = used + named_w <= f.W - 8
    if plan: return used - ROW_GAP <= f.W - 8, fits
    o, x = [], 8.0
    for i, lab, cnt, w in cells:
        o.append(f'<rect x="{x:.1f}" y="{ly - size * 0.8:.1f}" width="{size}" height="{size}" fill="{f.fills[i]}" data-part="legend" data-class="{CLASS_KEYS[i]}" data-role="legend"/>')
        o.append(cell_text(B, lab, cnt, x + size + 6, ly, size, f"class {CLASS_KEYS[i]} legend"))
        x += w + ROW_GAP
    if f.named:
        if fits: o.append(K.map_named_key(B, x, ly, size, f.hot)[0])
        else: o.append(K.words(B, K.named_key_segs(f.hot), "map legend", 8, ly - size * 1.5, size, "var(--t-sec)")[0])
    return "".join(o)


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        kind = d.get("name_kind", "place")
        K.segs(d.get("title"), "title"); K.segs(d.get("unit"), "unit")
        cells = d.get("cells")
        if not isinstance(cells, list) or len(cells) < CELLS_MIN: raise Refused(f"member_map: the spec holds fewer than {CELLS_MIN} cells")
        codes = [c.get("code") if isinstance(c, dict) else None for c in cells]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"member_map: the cells' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"member_map: the cells {twice} come twice")
        fs = features()
        f.cells, owned = [], {}
        for c in cells:
            at = c.get("at")
            if not (isinstance(at, list) and len(at) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in at) and -180 <= at[0] <= 180 and -90 <= at[1] <= 90):
                raise Refused(f"member_map: cell {c['code']}'s point {at!r} is no [lon, lat] on the globe")
            i = owner(tuple(at), fs)
            if i is None: raise Refused(f"member_map: cell {c['code']}'s point {at} lies inside no country of the map")
            if i in owned: raise Refused(f"member_map: cells {owned[i]} and {c['code']} lie in one country")
            owned[i] = c["code"]
            v = K.val(c.get("value"))
            if c.get("text") is not None: FX.text(c["text"])
            f.cells.append(dict(c, _i=i, _v=v, _n=K.named(c["code"], kind), at=tuple(at)))
        f.lo_v, f.hi_v = min(c["_v"] for c in f.cells), max(c["_v"] for c in f.cells)
        ends = d.get("ends")
        if not (isinstance(ends, dict) and ends.get("lo") and ends.get("hi")): raise Refused("member_map: ends needs the lowest's and the highest's value entries")
        for key in ("lo", "hi"): FX.text(ends[key])
        for key, v in (("lo", f.lo_v), ("hi", f.hi_v)):
            if not any(c.get("text") == ends[key] and c["_v"] == v for c in f.cells):
                raise Refused(f"member_map: the {key} end {ends[key]!r} is not the text of the member holding the {key}est value")
        f.called = [c for c in f.cells if c.get("text")]
        f.cuts = classes(d, f.cells) if k("classes") == "cuts" else None
        f.story = d.get("accent_only") is not None
        f.hot = K.accent_only(NODE, d, [c["code"] for c in f.cells]) if f.cuts and f.story else set()   # the members drawn in the accent
        f.fills = STORY_FILLS if f.story else CLASS_FILLS
        if k("callout_ends") == "on":
            f.called = [c for c in f.called if (c["text"] == ends["hi"] and c["_v"] == f.hi_v) or (c["text"] == ends["lo"] and c["_v"] == f.lo_v)]
        # legend_first=on: the class row over the map names each class; each class's example is called out too (name and value only)
        f.row = bool(f.cuts) and k("legend_first") == "on"
        if f.row:   # (cells fit, the accent's cell fits after them); a row wider than the picture: the compact legend instead
            fit = legend_row(f, None, f.size, 0, plan=True); f.row = fit if fit[0] else False
        if f.row:
            keep = {c["code"] for c in f.called} | {e["code"] for e in (class_example(f, i) for i in range(3)) if e}
            f.called = [c for c in f.cells if c["code"] in keep and c.get("text")]
        # the accent's own line (wbkit.named_row): only where some member in the accent is not called out with its name and value
        f.named = K.named_row(f.hot, K.key_labelled(NODE, d, {c["code"] for c in f.called}))
        if f.W < 480: raise Refused("member_map: the board is too narrow")
        f.margin = min(k("margin"), 0.2 * f.W) if f.called else 0
        lons = [c["at"][0] for c in f.cells]; lats = [c["at"][1] for c in f.cells]
        pad_x, pad_y = max(4.0, 0.12 * (max(lons) - min(lons))), max(3.0, 0.12 * (max(lats) - min(lats)))
        lon0, lon1 = max(-180.0, min(lons) - pad_x), min(180.0, max(lons) + pad_x)
        lat0, lat1 = max(-85.0, min(lats) - pad_y), min(85.0, max(lats) + pad_y)
        if lon1 - lon0 < 30: mid = (lon0 + lon1) / 2; lon0, lon1 = mid - 15, mid + 15
        if lat1 - lat0 < 20: mid = (lat0 + lat1) / 2; lat0, lat1 = mid - 10, mid + 10
        f.ext = (lon0, lat0, max(lon1, lon0 + 1), min(85.0, lat1))
        f.kx = math.cos(math.radians((f.ext[1] + f.ext[3]) / 2))
        f.mw = f.W - 2 * f.margin                      # the room for the map between the call-out columns
        # one scale for both axes: the room's width, or the height cap (the picture is never taller than the knob's share of its width)
        f.s = min(f.mw / ((f.ext[2] - f.ext[0]) * f.kx), f.k("max_h") * f.W / (f.ext[3] - f.ext[1]))
        f.dw = (f.ext[2] - f.ext[0]) * f.kx * f.s       # the map's drawn width, centred in the room
        f.ox = f.margin + (f.mw - f.dw) / 2
        f.mh = (f.ext[3] - f.ext[1]) * f.s
        # the chart's reading line (data "how", wbkit.reading_line) under the head, the legend and the map below it
        f.how_h = K.how_height(d.get("how"), f.size, f.W - 16)
        f.top = 22 + f.size * 4.2 + f.how_h            # the head and the legend over the map
        if f.cuts: f.top = 22 + f.size * (3.4 + (1.5 if f.named else 0)) + f.how_h
        # the one class row: its baseline (under the accent's words when they take a line of their own), the map right under it
        if f.row:
            f.row_y = 22 + f.size * (2.3 + (0 if not f.named or f.row[1] else 1.5)) + f.how_h
            f.top = f.row_y + f.size * 0.9
        left = [c for c in f.called if f.xy(c)[0] < f.W / 2]; right = [c for c in f.called if f.xy(c)[0] >= f.W / 2]
        need = max(len(left), len(right)) * k("line_h") + 12
        f.mh = max(f.mh, need)
        f.H = 0

    def xy(f, c):
        lon, lat = c["at"] if isinstance(c, dict) else c
        return f.ox + (lon - f.ext[0]) * f.kx * f.s, f.top + (f.ext[3] - lat) * f.s


def tiny(ft, f):
    """True when the country's largest piece is narrower than MARKER_PX on either side as drawn (a city state, an island)."""
    best = None
    for poly in polys(ft["geometry"]):
        ring = poly[0]
        pts = [f.xy((max(f.ext[0] - 2, min(f.ext[2] + 2, lo)), max(f.ext[1] - 2, min(f.ext[3] + 2, la)))) for lo, la in ring]
        w, h = max(p[0] for p in pts) - min(p[0] for p in pts), max(p[1] for p in pts) - min(p[1] for p in pts)
        if best is None or w * h > best[0] * best[1]: best = (w, h)
    return best is not None and min(best) < MARKER_PX


def cl_member_map(f, occ):
    d, size, W = f.d, f.size, f.W
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, d["title"], d["unit"], size + 1, f.k("title_size"))]
    ramp, hot = K.map_fills(NODE, d, [c["code"] for c in f.cells], [f"color-mix(in srgb, var(--accent) {p}%, #eeeeec)" for p in (10, 30, 52, 76)] + ["var(--accent)"])
    if f.cuts: hot = f.hot    # classes=cuts: the accent is the named members' (story page), or the highest class's (no accent_only)
    span = (f.hi_v - f.lo_v) or 1.0
    step = lambda v: max(0, min(BINS - 1, int((v - f.lo_v) / span * BINS)))
    by = {c["_i"]: c for c in f.cells}
    fs = features(); st = int(f.k("simplify")); lon0, lat0, lon1, lat1 = f.ext
    x0, y0 = f.ox, f.top
    land, filled, small = [], [], set()
    for i, ft in enumerate(fs):
        parts = []
        for poly in polys(ft["geometry"]):
            ring = poly[0]
            if max(p[0] for p in ring) < lon0 or min(p[0] for p in ring) > lon1 or max(p[1] for p in ring) < lat0 or min(p[1] for p in ring) > lat1: continue
            pts = [f.xy((max(lon0 - 2, min(lon1 + 2, lo)), max(lat0 - 2, min(lat1 + 2, la)))) for lo, la in ring[::st] + [ring[-1]]]
            parts.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z")
        if not parts: continue
        dpath = "".join(parts)
        if i in by:
            filled.append((i, dpath))
            if f.k("small_marker") == "on" and tiny(ft, f): small.add(i)
        else: land.append(dpath)
    o.append(f'<clipPath id="mm-clip"><rect x="{x0:.1f}" y="{y0:.1f}" width="{f.dw:.1f}" height="{f.mh:.1f}"/></clipPath>')
    o.append(f'<g clip-path="url(#mm-clip)"><rect x="{x0:.1f}" y="{y0:.1f}" width="{f.dw:.1f}" height="{f.mh:.1f}" fill="var(--bg)" data-role="frame"/>'
             f'<path d="{"".join(land)}" fill="{K.STORY_EMPTY if f.cuts and f.story else "var(--empty)"}" stroke="var(--bg)" stroke-width="0.5" data-part="land" data-role="land"/>')
    for i, dpath in filled:
        c = by[i]
        fill = "var(--accent)" if c["code"] in hot else f.fills[c["_c"]] if f.cuts else ramp[step(c["_v"])]
        mark = f'data-class="{CLASS_KEYS[c["_c"]]}"' if f.cuts else f'data-step="{step(c["_v"])}"'
        if c["code"] not in hot: mark += ' data-tier="1"'   # coloured by value class or step; the highlighted subject's path is not
        o.append(f'<path d="{dpath}" fill="{fill}" stroke="var(--bg)" stroke-width="0.6" data-code="{esc(c["code"])}" {mark}/>')
    for i in sorted(small):    # a country too small to see its fill: a ringed circle in the member's colour at its point
        c = by[i]; px, py = f.xy(c)
        fill = "var(--accent)" if c["code"] in hot else f.fills[c["_c"]] if f.cuts else ramp[step(c["_v"])]
        tier = "" if c["code"] in hot else ' data-tier="1"'   # the small member's ring in its value class colour is a tiered mark too; the highlighted subject's is not
        o.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{f.k("marker_r")}" fill="{fill}" stroke="var(--t-title)" stroke-width="0.8" data-part="marker" data-code="{esc(c["code"])}"{tier}/>')
    o.append("</g>")
    # the reading line, then the legend: five steps, the lowest value at the left end and the highest at the right, over the map's top-left
    if d.get("how"): o.append(K.reading_line(B, d["how"], 8, 22 + size * 1.9, size, W - 16))
    ly = 22 + size * 1.9 + f.how_h
    if f.row: o.append(legend_row(f, B, size, f.row_y))   # the classes' one row, tight above the map
    elif f.cuts: o.append(legend_cuts(f, B, size, ly + size * 0.8))
    else:
        lo_t, hi_t = K.ent(d["ends"]["lo"]), K.ent(d["ends"]["hi"])
        sw = 28; lx = 8
        o.append(K.txt(B, lx, ly + size * 0.8, size, "var(--t-sec)", lo_t[0], tw(lo_t[1], size), tag="legend low"))
        sx = lx + tw(lo_t[1], size) + 8
        for b in range(BINS): o.append(f'<rect x="{sx + b * sw:.1f}" y="{ly - 2:.1f}" width="{sw}" height="{size}" fill="{ramp[b]}" data-part="legend" data-role="legend"/>')
        o.append(K.txt(B, sx + BINS * sw + 8, ly + size * 0.8, size, "var(--t-sec)", hi_t[0], tw(hi_t[1], size), tag="legend high"))
        # on a story page, the red's line: beside the steps when it fits the picture, else under them (above the map's top)
        nx = sx + BINS * sw + 8 + tw(hi_t[1], size) + 18
        fits = nx + size + 6 + tw(K.plain(K.named_key_segs(hot), "map legend"), size) <= W - 8
        o.append(K.map_named_key(B, nx if fits else lx, ly + size * (0.8 if fits else 2.3), size, hot, K.key_labelled(NODE, d, {c["code"] for c in f.called}))[0])
    # the call-outs: each side's labels in the order of their points' heights, spread so none overlaps; a leader from the dot
    gap = f.k("line_h")
    for side in ("L", "R"):
        group = sorted([c for c in f.called if (f.xy(c)[0] < W / 2) == (side == "L")], key=lambda c: f.xy(c)[1])
        prev = f.top - gap + 8
        placed = []
        for c in group:
            px, py = f.xy(c); ty = max(py, prev + gap); prev = ty; placed.append((c, px, py, ty))
        over = placed[-1][3] - (f.top + f.mh - 14) if placed else 0
        if over > 0:  # pushed past the bottom: move the whole column up by what it overshoots, as far as the top allows
            placed = [(c, px, py, ty - over) for c, px, py, ty in placed]
        for c, px, py, ty in placed:
            if ty < f.top - 4: raise Refused(f"member_map: the {len(group)} call-outs on the {'left' if side == 'L' else 'right'} do not fit the map's height")
            tx = f.ox - 10 if side == "L" else f.ox + f.dw + 10   # the columns stand against the map's own edges
            ex = tx + 4 if side == "L" else tx - 4
            o.append(f'<path d="M{px:.1f},{py:.1f} L{ex:.1f},{ty:.1f}" stroke="var(--t-title)" stroke-width="0.8" fill="none" stroke-opacity="0.7" data-part="leader" data-role="leader"/>'
                     # a member in the accent (story page: the headline names it) has its dot in the accent, ringed so it shows on its own red
                     # fill and on a country too small to see its fill (a city state)
                     + (f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" fill="var(--accent)" stroke="var(--bg)" stroke-width="1.2" data-code="{esc(c["code"])}"/>' if c["code"] in hot else
                        f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{K.mark_ink(NODE, f.d, c["code"])}" data-code="{esc(c["code"])}"/>'))
            t = K.ent(c["text"])
            nm_w, v_w = tw(c["_n"][1], size), tw(t[1], size + 1)
            anchor = "end" if side == "L" else "start"
            o.append(K.txt(B, tx, ty, size, "var(--t-title)", c["_n"][0], nm_w, anchor=anchor, weight=700, tag=f"call-out {c['code']} name"))
            o.append(K.txt(B, tx, ty + size * 1.3, size + 1, "var(--t-title)", t[0], v_w, anchor=anchor, tag=f"call-out {c['code']} value"))
    y = f.top + f.mh + 8
    if d.get("footnote"):
        y += size * 1.2
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 10); B.h = f.H
    for (bx0, by0, bx1, by1), tag in B.b:
        if by1 > f.H + 0.5 or bx0 < -0.5 or bx1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


MEMBER_MAP_LAYERS = dict(member_map=(cl_member_map, None))
MEMBER_MAP_SVG = ["member_map"]


def draw(h):
    f = Frame(h)
    inner = cl_member_map(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "member_map"), f.W, f.H
