"""ladder_open layer: the opening picture of a story page whose lead is one period of one measure across twelve members or more that no map
places and whose total is a fact of the page: a ranking ladder. One row a member, the members from the highest share at the top down (grey
dots on pale stems, the axis from 0, each member's name on its row and its value small beside its dot), the total's value a dashed vertical
line over every row with its label over the top row, the picture as wide as the content box. Two or three members are the focus (data
"focus", the first the largest note): the highest and the lowest; a focus row has a bold name, a heavy stem and a big dot, and in the right
margin, level with its row, a LARGE three-line note on a leader that ends in a hollow circle: the name (bold, with its role word), the
member's value (a big serif number: the same thing in every note, the level) and one line of words. A member's value label never stands over
the total's line (a label that would meet it moves to the line's far side). Past thirty members the data brings the first eight and the
last eight only and says so ("broken"): a break of three small dots stands between them (it prints no number) and the total's line crosses
every row. Two hues at most: the accent where the page gives it (data "accent_only", the members the page headline names; without it the
focus whose role is "lead"), the ink for every other focus. Every printed number is a ledger entry printed with FX.entry; the geometry reads
the request's series cells, and the leaf refuses a printed value that is not the one its cell gives.

hero.data (the data shape this leaf eats; run.py leaf): {
  "unit": segs?,                                    # what the numbers are, once, small in the top left (none: no caption)
  "name_kind": "place" | <kind>?,                   # how a member's name is looked up (default place)
  "scale": number?,                                 # a printed value is the cell times scale (default 1)
  "how": segs?,                                     # the chart's reading line under the period, over the picture (wbkit.reading_line, data-part how_to_read): the page prints no second one
  "period": ledger src,                             # the period:<table>:<period> entry of the period drawn
  "rows": [{"code": code, "v": series src,          # the members drawn, from the highest down (geometry: the dot)
            "t": ledger src}],                      # its value as printed (read beside a grey dot)
  "broken": true?,                                  # members stand between the first eight rows and the last eight that are not drawn
  "total": {"v": series src, "t": ledger src,       # the total's value (the dashed line) and as printed
            "label": segs},                         # what is printed over the line (its name, its entry)
  "focus": [{"code": code, "role": "lead" | "low", "val": ledger src,    # the big number: ALWAYS the member's value (the same entry as its "t")
             "head": segs, "line": segs}],          # the note's first line (name and role word) and third line
  "accent_only": [code, ...]?}                      # the focus members drawn in the accent (story.accent_only); the others in ink
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): every drawn member's value, the total's value,
and for a note's line the highest as a multiple of the total (op times) or the total as a multiple of the lowest.
needs new wording: the role words, the total's label and the third line come from the data as segments; the leaf holds no page wording.
Refuses: fewer than twelve rows (sixteen when broken) or more than thirty (sixteen when broken), a row twice, a code that is no code, rows
not from the highest down, a value below zero, a total that is no series cell or not the one its entry prints, a printed value that is no
number or not the cell's, a focus that is no row or fewer than two or more than three or a role that is neither, a period entry that is no
period, a digit in a literal word, a text that leaves the picture or overlaps another, a board too narrow."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "ladder_open"
ROWS_MIN, ROWS_MAX, BROKEN_N = 12, 30, 16
FOCUS_MIN, FOCUS_MAX = 2, 3
FIT_H = 560   # px of rows the first screen leaves under the header
ROLES = ("lead", "low")
INK, ACCENT = "var(--t-title)", "var(--accent)"
prod.KNOBS[NODE] = dict(
    width=(1140, (700, 1400, 10), "picture width in px"), row=(24, (18, 40, 1), "distance between two rows in px (the first screen)"),
    note_w=(300, (240, 420, 10), "width of the right margin that holds the notes in px"),
    focus_w=(3, (1.5, 6, 0.5), "a focus stem's width in px"), grey_w=(1.6, (1, 3, 0.2), "a grey stem's width in px"),
    dot_r=(9, (5, 14, 0.5), "radius px of a focus row's dot"),
    big_size=(46, (32, 64, 1), "size px of the first focus note's number"), small_size=(32, (20, 46, 1), "size px of the other notes' numbers"),
    label_size=(14, (11, 20, 1), "size px of a grey row's name and value"))

NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?")


def printed(text):
    """(number, decimals) of the number a printed text opens with (a unit may follow); None when it opens with none."""
    m = NUM.match(text.strip())
    if not m: return None
    return float(m.group(0).replace(",", "").replace("−", "-")), len(m.group(1) or "")


def check_text(src, v, scale, what):
    """The printed text opens with the value (times scale) as rounded to its own decimals; anything else refuses."""
    t = FX.text(src); p = printed(t)
    if p is None: raise Refused(f"ladder_open: {what} prints {t!r} ({src}), no number")
    n, dec = p
    if abs(n - v * scale) > 0.5 * 10 ** -dec + 1e-9 * max(1.0, abs(v * scale)):
        raise Refused(f"ladder_open: {what} prints {t!r} ({src}), its value is {v * scale:g}")


def paint(f, c, role):
    """The focus member's one paint: the accent where the page gives it (accent_only) else where its role is the lead; every other the ink."""
    only = f.d.get("accent_only")
    if only is None: return ACCENT if role == "lead" else INK
    if not isinstance(only, list) or not all(isinstance(a, str) for a in only): raise Refused("ladder_open: accent_only is a list of codes")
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
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"ladder_open: scale {scale!r} is no number above 0")
        per = d.get("period")
        if not isinstance(per, str) or not per.startswith("period:"): raise Refused(f"ladder_open: the period entry {per!r} is no period:<table>:<period>")
        f.period = K.ent(per)
        f.broken = d.get("broken") is True
        rows = d.get("rows")
        lo, hi = (BROKEN_N, BROKEN_N) if f.broken else (ROWS_MIN, ROWS_MAX)
        if not isinstance(rows, list) or not lo <= len(rows) <= hi:
            raise Refused(f"ladder_open: the spec holds {'sixteen rows when broken' if f.broken else f'fewer than {ROWS_MIN} or more than {ROWS_MAX} rows'}")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"ladder_open: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"ladder_open: the rows {twice} come twice")
        f.rows = []
        for r in rows:
            v = K.val(r.get("v"))
            if not (v >= 0 and math.isfinite(v)): raise Refused(f"ladder_open: row {r['code']}'s value is below zero")
            if not r.get("t"): raise Refused(f"ladder_open: row {r['code']} lacks its value's entry")
            check_text(r["t"], v, scale, f"{r['code']}'s value")
            f.rows.append(dict(code=r["code"], v=v, name=K.named(r["code"], kind), t=K.ent(r["t"])))
        if any(a["v"] < b["v"] for a, b in zip(f.rows, f.rows[1:])): raise Refused("ladder_open: the rows are not from the highest down")
        tot = d.get("total")
        if not isinstance(tot, dict) or not tot.get("t") or not tot.get("label"): raise Refused("ladder_open: the total needs its value, its entry and its label")
        f.total = K.val(tot.get("v"))
        if not (f.total >= 0 and math.isfinite(f.total)): raise Refused("ladder_open: the total's value is below zero")
        check_text(tot["t"], f.total, scale, "the total")
        K.segs(tot["label"], "the total's label")
        f.total_label = tot["label"]
        byc = {r["code"]: r for r in f.rows}
        foc = d.get("focus")
        if not isinstance(foc, list) or not FOCUS_MIN <= len(foc) <= FOCUS_MAX: raise Refused(f"ladder_open: focus is {FOCUS_MIN} to {FOCUS_MAX} members")
        fc = [x.get("code") if isinstance(x, dict) else None for x in foc]
        if len(set(fc)) != len(fc) or any(c not in byc for c in fc): raise Refused(f"ladder_open: focus names {fc!r}, not distinct rows")
        f.focus = []
        for x in foc:
            c, role = x["code"], x.get("role")
            if role not in ROLES: raise Refused(f"ladder_open: focus {c}'s role {role!r} is none of {ROLES}")
            for key in ("val", "head", "line"):
                if not x.get(key): raise Refused(f"ladder_open: focus {c} lacks {key}")
            check_text(x["val"], byc[c]["v"], scale, f"{c}'s value")
            K.segs(x["head"], f"{c}'s note head"); K.segs(x["line"], f"{c}'s note line")
            f.focus.append(dict(code=c, role=role, row=byc[c], head=x["head"], line=x["line"], val=x["val"], paint=paint(f, c, role)))
        only = d.get("accent_only")
        if only is not None: paint(f, fc[0], f.focus[0]["role"])
        f.hues = {x["paint"] for x in f.focus}
        f.H = 0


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


def cl_ladder_open(f, occ):
    d, W, k = f.d, f.W, f.k
    size = k("label_size")
    B = K.Boxes(W, 10 ** 6); o = []
    foc = {x["code"]: x for x in f.focus}
    nsize, fsize = size, size + 2
    lw = max(tw(r["name"][1], fsize if r["code"] in foc else nsize) for r in f.rows)
    x0 = 8 + lw + 16 + k("dot_r")
    lbl = max(tw(r["t"][1], size) for r in f.rows if r["code"] not in foc) + 6 + 11 if any(r["code"] not in foc for r in f.rows) else 0
    note_w = k("note_w")
    x1 = W - 8 - note_w - 24 - lbl
    if x1 - x0 < 240: raise Refused("ladder_open: the board is too narrow for the names and the notes (plot under 240 px)")
    nx = x1 + lbl + 24
    cap = d.get("unit") is not None
    ty = 46 if cap else 24
    how = d.get("how")   # the reading line stands under the period, the rows under it
    top = ty + 40 + (K.how_height(how, size, W - 16) if how else 0)
    vmax = max(max(r["v"] for r in f.rows), f.total) or 1.0
    xv = lambda v: x0 + (x1 - x0) * v / vmax
    tx = xv(f.total)
    slots = len(f.rows) + (1 if f.broken else 0)
    pitch = max(18.0, min(float(k("row")), FIT_H / slots))
    yr, y_ = {}, top
    for n, r in enumerate(f.rows):
        if f.broken and n == len(f.rows) // 2: y_ += pitch   # the break's own slot
        yr[r["code"]] = y_ + pitch / 2
        y_ += pitch
    bottom = y_
    # the unit, small, top left; the period under it; the total's label over the top row, centred on its line (which it never meets: it stands above the rows)
    if cap: o.append(K.words(B, d["unit"], "unit", 8, 18, size - 2, "var(--t-sec)", italic=True)[0])
    p_svg, p_txt = f.period
    o.append(K.txt(B, 8, ty, 22, "var(--t-title)", p_svg, tw(p_txt, 22), weight=700, tag="period"))
    if how: o.append(K.reading_line(B, how, 8, ty + 24, size, W - 16))
    o.append(K.words(B, f.total_label, "the total's label", tx, top - 10, size + 2, "var(--t-title)", weight=700, anchor="middle")[0])
    o.append(f'<line x1="{x0:.1f}" y1="{top - 4:.1f}" x2="{x0:.1f}" y2="{bottom:.1f}" stroke="var(--bar)" stroke-width="1" data-part="zero"/>')
    if f.broken:
        by = top + pitch * (len(f.rows) // 2) + pitch / 2
        o.append("".join(f'<circle cx="{x0 + 14:.1f}" cy="{by + dy:.1f}" r="2" fill="var(--t-sec)" fill-opacity="0.6" data-part="break"/>' for dy in (-6, 0, 6)))
    o.append(f'<line x1="{tx:.1f}" y1="{top - 4:.1f}" x2="{tx:.1f}" y2="{bottom:.1f}" stroke="var(--t-title)" stroke-width="2" stroke-dasharray="6 5" data-part="total"/>')
    for r in f.rows:
        c, y = r["code"], yr[r["code"]]
        xe = xv(r["v"])
        nm_svg, nm = r["name"]
        if c in foc:
            x = foc[c]; p = x["paint"]
            o.append(K.txt(B, x0 - k("dot_r") - 14, y + fsize * 0.35, fsize, text_fill(p), nm_svg, tw(nm, fsize), anchor="end", weight=700, tag=f"name {c}"))
            o.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{xe:.1f}" y2="{y:.1f}" stroke="{p}" stroke-opacity="0.55" stroke-width="{k("focus_w")}" stroke-linecap="round" data-code="{esc(c)}" data-role="{x["role"]}"/>'
                     f'<circle cx="{xe:.1f}" cy="{y:.1f}" r="{k("dot_r")}" fill="{p}" data-code="{esc(c)}"/>')
        else:
            o.append(K.txt(B, x0 - k("dot_r") - 14, y + nsize * 0.35, nsize, "var(--t-sec)", nm_svg, tw(nm, nsize), anchor="end", tag=f"name {c}"))
            o.append(f'<line x1="{x0:.1f}" y1="{y:.1f}" x2="{xe:.1f}" y2="{y:.1f}" stroke="var(--t-sec)" stroke-opacity="0.3" stroke-width="{k("grey_w")}" stroke-linecap="round" data-code="{esc(c)}"/>'
                     f'<circle cx="{xe:.1f}" cy="{y:.1f}" r="5" fill="var(--t-sec)" fill-opacity="0.45" data-code="{esc(c)}"/>')
            t_svg, t_txt = r["t"]
            lx, w = xe + 11, tw(t_txt, size)
            if lx - 4 < tx < lx + w + 4: lx = tx + 8   # a label that would meet the total's line stands on its far side
            o.append(K.txt(B, lx, y + size * 0.35, size, "var(--t-sec)", t_svg, w, tag=f"value {c}"))
    # the notes level with their rows, moved only as far as they must not touch
    notes = sorted(f.focus, key=lambda x: yr[x["code"]])
    hs = [block(f, x)[2] for x in notes]
    mid = lambda x: block(f, x)[1][1] - block(f, x)[0] * 0.32   # the number's middle from the note's top: the leader ends there, level with its row
    hi = max(bottom + 40, top + sum(hs) + 14 * len(hs))
    tops = pack([yr[x["code"]] - mid(x) for x in notes], hs, 4, hi, 14)
    if tops is None: raise Refused("ladder_open: the notes do not fit the right margin")
    for x, t in zip(notes, tops):
        big, (b1, b2, b3), h = block(f, x)
        p, fill = x["paint"], text_fill(x["paint"])
        xe = xv(x["row"]["v"])
        o.append(f'<line x1="{xe + k("dot_r") + 4:.1f}" y1="{yr[x["code"]]:.1f}" x2="{nx - 8:.1f}" y2="{t + mid(x):.1f}" stroke="{p}" stroke-width="2" data-role="leader" data-leader="{esc(x["code"])}"/>'
                 f'<circle cx="{nx - 8:.1f}" cy="{t + mid(x):.1f}" r="4" fill="var(--bg)" stroke="{p}" stroke-width="2" data-role="leader" data-leader-end="{esc(x["code"])}"/>')
        o.append(K.words(B, x["head"], f"note head {x['code']}", nx, t + b1, 24, fill, weight=700, max_w=note_w)[0])
        o.append(K.words(B, [{"src": x["val"]}], f"note number {x['code']}", nx, t + b2, big, fill, weight=700, serif=True, max_w=note_w)[0])
        o.append(K.words(B, x["line"], f"note line {x['code']}", nx, t + b3, 15, "var(--t-body)", max_w=note_w, max_lines=2)[0])
    f.H = int(max(bottom + 14, max(t + block(f, x)[2] for x, t in zip(notes, tops)) + 8)); B.h = f.H
    for (bx0, by0, bx1, by1), tag in B.b:
        if by1 > f.H + 0.5 or bx0 < -0.5 or bx1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


LADDER_OPEN_LAYERS = dict(ladder_open=(cl_ladder_open, None))
LADDER_OPEN_SVG = ["ladder_open"]


def draw(h):
    f = Frame(h)
    inner = cl_ladder_open(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "ladder_open"), f.W, f.H
