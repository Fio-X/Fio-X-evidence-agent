"""slope_open layer: the opening picture of a story page whose lead is two periods of one measure across many members: each member's value
at the first period and at the last as two dots joined by a line (a slope chart, the axis from 0), the picture as wide as the content
box. Up to three members are the focus (data "focus", the first the largest note): a heavy line with a hollow start dot and a solid end
dot, a name and value at its start, and at its end a LARGE three-line note on a leader: the name (bold, with its role word), the change
(a big serif number) and one line of words. Every other member is a thin pale grey line with small pale dots (at least four of them: the
rest recedes). Two hues at most: the accent where the page gives it (data "accent_only", the members the page headline names; without it
the focus whose role is "rise"), the ink for every other focus. The notes stand in the right margin, in the order of their end dots, never
over a mark and never over each other (they move apart, a leader joins each to its dot); the start labels in the left margin the same.
The plot's height is a knob (the picture must fit the first screen under the header). Every printed number is a ledger entry printed
with FX.entry; the geometry reads the request's series cells, and the leaf refuses a printed value that is not the one its cell gives.

hero.data (the data shape this leaf eats; run.py leaf): {
  "unit": segs?,                                    # what the numbers are, once, small in the top left (none: no caption)
  "name_kind": "place" | <kind>?,                   # how a member's name is looked up (default place)
  "scale": number?,                                 # a printed value is the cell times scale (default 1)
  "how": segs?,                                     # the chart's reading line under the period names, over the picture (wbkit.reading_line, data-part how_to_read): the page prints no second one
  "periods": [ledger src, ledger src],              # period:<table>:<period> entries of the start and the end, over the two columns
  "rows": [{"code": code, "a": series src, "b": series src}],   # every member's cells at the start and the end (geometry only)
  "focus": [{"code": code, "role": "lead" | "rise" | "fall",    # at least two, at most three, distinct, all rows
             "a_val": ledger src, "b_val": ledger src,          # its value at the start and the end as printed
             "big": ledger src,                                 # the big number: ALWAYS the end value (the later period's), the same entry as b_val
             "delta": ledger src,                               # the change, bare (the larger of the two values less the smaller; its sign and unit are in "line")
             "head": segs,                                      # the first line of the note (the name and its role word)
             "line": segs}],                                    # the third line of the note (words and entries)
  "accent_only": [code, ...]?}                      # the focus members drawn in the accent (story.accent_only); the others in ink
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each focus member's value at the two
periods and the change between them (op minus, larger less smaller).
needs new wording: the role words and the third line come from the data as segments; the leaf holds no page wording.
Refuses: fewer than six rows, fewer than four rows that are not focus, a row twice, a code that is no code, two cells at one period or
rows on other periods than the first row's, a value that is not above zero, a focus that is no row or fewer than two or more than three or
a role that is none of the three, a printed value or change that is no number or not the cells', a period entry that is not the
start's or the end's, a digit in a literal word, a text that leaves the picture or overlaps another, a board too narrow."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "slope_open"
ROWS_MIN, GREY_MIN, FOCUS_MIN, FOCUS_MAX = 6, 4, 2, 3
ROLES = ("lead", "rise", "fall")
INK, ACCENT = "var(--t-title)", "var(--accent)"
prod.KNOBS[NODE] = dict(
    width=(1140, (700, 1400, 10), "picture width in px"), plot_h=(420, (240, 640, 10), "height of the plot in px (the first screen)"),
    note_w=(330, (240, 480, 10), "width of the right margin that holds the notes in px"),
    focus_w=(7, (3, 10, 0.5), "a focus line's width in px"), grey_w=(2, (1, 4, 0.5), "a grey line's width in px"),
    dot_r=(10, (5, 14, 0.5), "radius px of a focus line's dots"),
    big_size=(46, (32, 64, 1), "size px of the first focus note's number"), small_size=(32, (20, 46, 1), "size px of the other notes' numbers"),
    label_size=(18, (13, 24, 1), "size px of the start labels and the period names' small text"))
KNOB_MIN = {n: v[1][0] for n, v in prod.KNOBS[NODE].items()}   # each knob's lowest allowed value (the fit-down floors)

NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?")


def printed(text):
    """(number, decimals) of the number a printed text opens with (a unit may follow); None when it opens with none."""
    m = NUM.match(text.strip())
    if not m: return None
    return float(m.group(0).replace(",", "").replace("−", "-")), len(m.group(1) or "")


def check_text(src, v, scale, what):
    """The printed text opens with the value (times scale) as rounded to its own decimals; anything else refuses."""
    t = FX.text(src); p = printed(t)
    if p is None: raise Refused(f"slope_open: {what} prints {t!r} ({src}), no number")
    n, dec = p
    if abs(n - v * scale) > 0.5 * 10 ** -dec + 1e-9 * max(1.0, abs(v * scale)):
        raise Refused(f"slope_open: {what} prints {t!r} ({src}), its value is {v * scale:g}")


def paint(f, c, role):
    """The focus member's one paint: the accent where the page gives it (accent_only) else where its role is the rise; every other the ink."""
    only = f.d.get("accent_only")
    if only is None: return ACCENT if role == "rise" else INK
    if not isinstance(only, list) or not all(isinstance(a, str) for a in only): raise Refused("slope_open: accent_only is a list of codes")
    return ACCENT if c in only else K.mark_ink(NODE, f.d, c)   # the ink (the headline's other end: story ink_only, contrast_paint) or, on a story page, the mid grey


def text_fill(p):
    return "var(--accent-text,var(--accent))" if p == ACCENT else "var(--t-body)" if p == K.MARK_GREY else p


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.W = d, k, k("width")
        if d.get("unit") is not None: K.segs(d["unit"], "unit")   # no unit in the data: no caption
        kind = d.get("name_kind", "place")
        scale = d.get("scale", 1)
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"slope_open: scale {scale!r} is no number above 0")
        rows = d.get("rows")
        if not isinstance(rows, list) or len(rows) < ROWS_MIN: raise Refused(f"slope_open: the spec holds fewer than {ROWS_MIN} rows")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"slope_open: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"slope_open: the rows {twice} come twice")
        f.rows, pa, pb = [], set(), set()
        for r in rows:
            va, vb = K.val(r.get("a")), K.val(r.get("b"))
            if K.period_of(r["a"]) == K.period_of(r["b"]): raise Refused(f"slope_open: row {r['code']}'s two cells are at one period")
            if not (va > 0 and vb > 0 and math.isfinite(va) and math.isfinite(vb)): raise Refused(f"slope_open: row {r['code']}'s value is not above zero")
            pa.add(K.period_of(r["a"])); pb.add(K.period_of(r["b"]))
            f.rows.append(dict(code=r["code"], va=va, vb=vb, name=K.named(r["code"], kind)))
        if len(pa) != 1 or len(pb) != 1: raise Refused("slope_open: the rows are on other periods than the first row's")
        per = d.get("periods")
        if not isinstance(per, list) or len(per) != 2: raise Refused("slope_open: the columns need the start and the end period entries")
        for src, held in zip(per, (pa, pb)):
            if not isinstance(src, str) or not src.startswith("period:"): raise Refused(f"slope_open: the period entry {src!r} is no period:<table>:<period>")
            if src.rsplit(":", 1)[1] not in held: raise Refused(f"slope_open: the period entry {src} names a period no row's cell has")
        f.periods = [K.ent(src) for src in per]
        byc = {r["code"]: r for r in f.rows}
        foc = d.get("focus")
        if not isinstance(foc, list) or not FOCUS_MIN <= len(foc) <= FOCUS_MAX: raise Refused(f"slope_open: focus is {FOCUS_MIN} to {FOCUS_MAX} members")
        fc = [x.get("code") if isinstance(x, dict) else None for x in foc]
        if len(set(fc)) != len(fc) or any(c not in byc for c in fc): raise Refused(f"slope_open: focus names {fc!r}, not distinct rows")
        if len(rows) - len(foc) < GREY_MIN: raise Refused(f"slope_open: fewer than {GREY_MIN} rows are left grey")
        f.focus = []
        for x in foc:
            c, role = x["code"], x.get("role")
            if role not in ROLES: raise Refused(f"slope_open: focus {c}'s role {role!r} is none of {ROLES}")
            for key in ("a_val", "b_val", "big", "delta", "head", "line"):
                if not x.get(key): raise Refused(f"slope_open: focus {c} lacks {key}")
            r = byc[c]
            check_text(x["a_val"], r["va"], scale, f"{c}'s start value"); check_text(x["b_val"], r["vb"], scale, f"{c}'s end value")
            check_text(x["big"], r["vb"], scale, f"{c}'s big number (the end value)")
            check_text(x["delta"], abs(r["vb"] - r["va"]), scale, f"{c}'s change")
            K.segs(x["head"], f"{c}'s note head"); K.segs(x["line"], f"{c}'s note line")
            f.focus.append(dict(code=c, role=role, row=r, a=K.ent(x["a_val"]), head=x["head"], line=x["line"], big=x["big"], paint=paint(f, c, role)))
        only = d.get("accent_only")
        if only is not None: paint(f, fc[0], f.focus[0]["role"])   # a list of strings, or refuse
        f.hues = {x["paint"] for x in f.focus}
        f.H = 0


def block(f, x):
    """(heights of the note's three lines' boxes, baselines from its top, total height) for focus x (index in f.focus gives the big size)."""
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


def cl_slope_open(f, occ):
    d, W, k = f.d, f.W, f.k
    r0, size = k("dot_r"), k("label_size")
    B = K.Boxes(W, 10 ** 6); o = []
    cap = d.get("unit") is not None   # the unit caption is a line of its own over the period names (a long unit phrase must not meet them)
    ty = 46 if cap else 24
    how = d.get("how")   # the reading line stands under the period names, the plot under it
    top, PH = ty + 36 + (K.how_height(how, size - 4, W - 16) if how else 0), k("plot_h")
    vmax = max(max(r["va"], r["vb"]) for r in f.rows)
    yv = lambda v: top + PH * (1 - v / vmax)
    # a board too narrow for the knobs' note margin and label size steps down to the narrowest the knobs allow (the notes then wrap
    # in the narrower margin) instead of stopping the page: first the note margin to its minimum, then the label size to its minimum
    def fit(sz, nw):
        lw = max(tw(x["row"]["name"][1] + " ", sz) + tw(x["a"][1], sz) for x in f.focus)
        return lw, 8 + lw + 14 + r0, W - 8 - nw - 36 - r0
    note_w = k("note_w")
    left_w, x0, x1 = fit(size, note_w)
    while x1 - x0 < 240 and note_w > KNOB_MIN["note_w"]:
        note_w = max(KNOB_MIN["note_w"], note_w - 10); left_w, x0, x1 = fit(size, note_w)
    while x1 - x0 < 240 and size > KNOB_MIN["label_size"]:
        size -= 1; left_w, x0, x1 = fit(size, note_w)
    if x1 - x0 < 240: raise Refused("slope_open: the board is too narrow for the labels and the notes (plot under 240 px)")
    # the unit, small, top left
    if cap: o.append(K.words(B, d["unit"], "unit", 8, 18, size - 3, "var(--t-sec)", italic=True)[0])
    (a_svg, a_txt), (b_svg, b_txt) = f.periods
    o.append(K.txt(B, x0, ty, 22, "var(--t-title)", a_svg, tw(a_txt, 22), anchor="middle", weight=700, tag="column start"))
    o.append(K.txt(B, x1, ty, 22, "var(--t-title)", b_svg, tw(b_txt, 22), anchor="middle", weight=700, tag="column end"))
    if how: o.append(K.reading_line(B, how, 8, ty + 26, size - 4, W - 16))
    base = yv(0)
    o.append(f'<line x1="{x0 - 60:.1f}" y1="{base:.1f}" x2="{x1 + 60:.1f}" y2="{base:.1f}" stroke="var(--bar)" stroke-width="1" data-part="zero"/>')
    foc = {x["code"]: x for x in f.focus}
    for r in sorted(f.rows, key=lambda r: r["code"]):
        if r["code"] in foc: continue   # the grey field first, the focus over it
        ya, yb = yv(r["va"]), yv(r["vb"])
        o.append(f'<line x1="{x0:.1f}" y1="{ya:.1f}" x2="{x1:.1f}" y2="{yb:.1f}" stroke="var(--t-sec)" stroke-opacity="0.38" stroke-width="{k("grey_w")}" '
                 f'stroke-linecap="round" data-code="{esc(r["code"])}"/>'
                 f'<circle cx="{x0:.1f}" cy="{ya:.1f}" r="4" fill="var(--t-sec)" fill-opacity="0.38" data-code="{esc(r["code"])}"/>'
                 f'<circle cx="{x1:.1f}" cy="{yb:.1f}" r="4" fill="var(--t-sec)" fill-opacity="0.38" data-code="{esc(r["code"])}"/>')
    for x in reversed(f.focus):
        r, p = x["row"], x["paint"]
        ya, yb = yv(r["va"]), yv(r["vb"])
        o.append(f'<line x1="{x0:.1f}" y1="{ya:.1f}" x2="{x1:.1f}" y2="{yb:.1f}" stroke="{p}" stroke-width="{k("focus_w")}" stroke-linecap="round" data-code="{esc(r["code"])}" data-role="{x["role"]}"/>'
                 f'<circle cx="{x0:.1f}" cy="{ya:.1f}" r="{r0}" fill="var(--bg)" stroke="{p}" stroke-width="4" data-code="{esc(r["code"])}"/>'
                 f'<circle cx="{x1:.1f}" cy="{yb:.1f}" r="{r0}" fill="{p}" data-code="{esc(r["code"])}"/>')
    # the start labels in the left margin: name and value, right-aligned against the start dots, moved apart in the order of the dots
    order = sorted(f.focus, key=lambda x: yv(x["row"]["va"]))
    ys = K.spread([yv(x["row"]["va"]) + size * 0.35 for x in order], top - 6, base + size, size * 1.4)
    if ys is None: raise Refused("slope_open: the start labels do not fit the left margin")
    for x, y in zip(order, ys):
        a_svg_, a_t = x["a"]; nm_svg, nm = x["row"]["name"]
        fill = text_fill(x["paint"])
        o.append(K.txt(B, x0 - r0 - 10, y, size, fill, a_svg_, tw(a_t, size), anchor="end", weight=700, tag=f"start value {x['code']}"))
        o.append(K.txt(B, x0 - r0 - 10 - tw(a_t, size) - tw(" ", size), y, size, fill, nm_svg, tw(nm, size), anchor="end", weight=700, tag=f"start name {x['code']}"))
    # the notes in the right margin, in the order of the end dots
    nx = x1 + r0 + 36
    order = sorted(f.focus, key=lambda x: yv(x["row"]["vb"]))
    hs = [block(f, x)[2] for x in order]
    tops = pack([yv(x["row"]["vb"]) - h / 2 for x, h in zip(order, hs)], hs, 4, base + 40, 14)
    if tops is None: raise Refused("slope_open: the notes do not fit the right margin")
    for x, t in zip(order, tops):
        big, (b1, b2, b3), h = block(f, x)
        p, fill = x["paint"], text_fill(x["paint"])
        yb = yv(x["row"]["vb"])
        o.append(f'<line x1="{x1 + r0 + 3:.1f}" y1="{yb:.1f}" x2="{nx - 8:.1f}" y2="{t + b1 - 8:.1f}" stroke="{p}" stroke-width="2" data-role="leader" data-leader="{esc(x["code"])}"/>'
                 f'<circle cx="{nx - 8:.1f}" cy="{t + b1 - 8:.1f}" r="4" fill="var(--bg)" stroke="{p}" stroke-width="2" data-role="leader" data-leader-end="{esc(x["code"])}"/>')
        o.append(K.words(B, x["head"], f"note head {x['code']}", nx, t + b1, 24, fill, weight=700, max_w=note_w)[0])
        o.append(K.words(B, [{"src": x["big"]}], f"note number {x['code']}", nx, t + b2, big, fill, weight=700, serif=True, max_w=note_w)[0])
        o.append(K.words(B, x["line"], f"note line {x['code']}", nx, t + b3, 15, "var(--t-body)", max_w=note_w, max_lines=2)[0])
    f.H = int(max(base + 14, max(t + block(f, x)[2] for x, t in zip(order, tops)) + 8)); B.h = f.H
    for (bx0, by0, bx1, by1), tag in B.b:
        if by1 > f.H + 0.5 or bx0 < -0.5 or bx1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


SLOPE_OPEN_LAYERS = dict(slope_open=(cl_slope_open, None))
SLOPE_OPEN_SVG = ["slope_open"]


def draw(h):
    f = Frame(h)
    inner = cl_slope_open(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "slope_open"), f.W, f.H
