"""scatter_diag layer: every member of one set as a dot at (its start value, its end value) on two axes that share ONE value range,
with the diagonal drawn (a member on it is unchanged), in dot_strip.py's layer style. It answers "who rose from a low start, who
fell from a high one, and did the field spread or close": a dot above the diagonal rose, one below fell, and its distance from the
diagonal is the size of the change. The range is the values' own (wbkit.nice_range over every start and end value and the ticks),
never from zero unless the data reaches it; the plot is square, so the diagonal is the picture's true 45 degrees. The members are
grey dots, so the whole field shows; the lead members (data "accent", at most two: the first in --accent, the second in --accent2)
are larger and carry a leader and a label, their name and both printed values. Every printed number is a ledger entry printed with
FX.entry; every name is the request's label marked with its name row; every word (the title, the unit, the axes' names, the
diagonal's label, the footnote) comes from the data's segments, the leaf holds no page wording. The label's one mark is an arrow
between the two values (start, then end).

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs,                      # the measure's name and unit, once, in the head
  "name_kind": "place" | <kind>?,                   # how a member's name is looked up from its code (default place)
  "rows": [{"code": code,                           # a member; its name is the request's label for the code
            "x": series src | fact src,             # its start value (geometry only): a cell of the request's rows, or a derived
            "y": series src | fact src,             # fact's bare number in the ledger (fact:<k>.n); likewise the end value
            "x_text": ledger src, "y_text": ledger src}],   # the two values as printed
  "axes": {"x": segs, "y": segs},                   # what each axis is (the start period, the end period), in the data's words
  "diag": segs,                                     # the diagonal's label (the words for "unchanged"), in the data's words
  "ticks": [ledger src, ...],                       # the end values printed on both axes, ascending, each a number (printed = raw * scale)
  "scale": number?,                                 # a printed number is the value times scale (default 1)
  "accent": [code, ...]?,                           # the lead members (at most two)
  "footnote": segs?}                                # layer 1's line under the picture
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each member's two values as printed
(a derived value is a fact whose bare number is fact:<k>.n); the axis ticks.
needs new wording: none fixed; every word comes from the data as segments.
Placement: each lead label is tried at the points of a fixed list (right and up, right and down, left and up, left and down, each
further out in turn) and taken at the first where its box is inside the picture and over no tick, no other label and no lead
dot, and covers the fewest grey dots; its leader joins the dot's edge to the label.
Refuses: fewer than five members or more than forty, a member twice, a code that is no code, a member lacking a value or a printed
text, a value src that is neither a series of the request nor a fact whose ledger text is a number, a negative scale, a printed
text that is no number or not the value (as rounded), ticks that are not ascending numbers, an accent that is no member or more
than two, every point on the diagonal, a digit in a literal word, a text that leaves the picture or overlaps another, a lead label
that finds no place, a board too narrow (plot under 200 px)."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "scatter_diag"
ROWS_MIN, ROWS_MAX, LEAD_MAX = 5, 40, 2
PLOT_MIN = 200
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (360, 1400, 10), "picture width in px"), height=(520, (300, 900, 10), "the square plot's side in px (less when the board is narrower)"),
    dot_r=(3.5, (2, 7, 0.5), "a grey dot's radius px (a lead dot is half as large again)"),
    line_w=(1.2, (0.8, 3, 0.1), "the diagonal's width in px"), mark_w=(1, (0.6, 3, 0.1), "a leader's width in px"))

NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?%?")


def printed(text):
    """(number, decimals) of a printed value text; None when the text is no plain number."""
    m = NUM.fullmatch(text.strip())
    if not m: return None
    return float(text.strip().replace(",", "").replace("−", "-").rstrip("%")), len(m.group(1) or "")


def value_of(src, what):
    """A value: a series cell of the request (wbkit.val), or a fact whose ledger text is a plain number (the derived fact's bare number)."""
    if isinstance(src, str) and src.startswith("series:"): return K.val(src)
    if isinstance(src, str) and src.startswith("fact:"):
        p = printed(FX.text(src))
        if p is None: raise Refused(f"scatter_diag: {what}'s value {src} prints {FX.text(src)!r}, no number")
        return p[0]
    raise Refused(f"scatter_diag: {what}'s value {src!r} is neither a series of the request nor a fact")


def check_text(src, v, scale, what):
    """The printed text is the value (times scale) as rounded to its own decimals; anything else refuses."""
    t = FX.text(src); p = printed(t)
    if p is None: raise Refused(f"scatter_diag: {what}'s printed value {t!r} ({src}) is no number")
    n, dec = p
    if abs(n - v * scale) > 0.5 * 10 ** -dec + 1e-9 * max(1.0, abs(v * scale)):
        raise Refused(f"scatter_diag: {what} prints {t!r} ({src}), its value is {v * scale:g}")


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        K.segs(d.get("title"), "title"); K.segs(d.get("unit"), "unit")
        kind = d.get("name_kind", "place")
        ax = d.get("axes")
        if not isinstance(ax, dict) or not ax.get("x") or not ax.get("y"): raise Refused("scatter_diag: axes needs the words of the x and the y axis")
        K.segs(ax["x"], "x axis"); K.segs(ax["y"], "y axis")
        K.segs(d.get("diag"), "diag")
        rows = d.get("rows")
        if not isinstance(rows, list) or not ROWS_MIN <= len(rows) <= ROWS_MAX:
            raise Refused(f"scatter_diag: the spec holds {len(rows) if isinstance(rows, list) else 'no'} rows; it draws {ROWS_MIN} to {ROWS_MAX}")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"scatter_diag: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"scatter_diag: the rows {twice} come twice")
        scale = d.get("scale", 1)
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"scatter_diag: scale {scale!r} is no number above 0")
        f.rows = []
        for r in rows:
            c = r["code"]
            if not all(r.get(x) for x in ("x", "y", "x_text", "y_text")): raise Refused(f"scatter_diag: row {c} lacks a value or its printed text")
            vx, vy = value_of(r["x"], f"row {c}'s x"), value_of(r["y"], f"row {c}'s y")
            for v, w in ((vx, "x"), (vy, "y")):
                if not math.isfinite(v): raise Refused(f"scatter_diag: row {c}'s {w} value is no finite number")
            check_text(r["x_text"], vx, scale, f"row {c}'s x"); check_text(r["y_text"], vy, scale, f"row {c}'s y")
            f.rows.append(dict(code=c, x=vx, y=vy, xt=K.ent(r["x_text"]), yt=K.ent(r["y_text"]), name=K.named(c, kind)))
        if all(r["x"] == r["y"] for r in f.rows): raise Refused("scatter_diag: every point lies on the diagonal; nothing changed")
        acc = d.get("accent") or []
        if isinstance(acc, str): acc = [acc]
        if not isinstance(acc, list) or len(acc) > LEAD_MAX or not all(isinstance(a, str) for a in acc) or len(set(acc)) != len(acc):
            raise Refused(f"scatter_diag: accent is at most {LEAD_MAX} distinct codes")
        if any(a not in codes for a in acc): raise Refused(f"scatter_diag: accent names {[a for a in acc if a not in codes]}, no row")
        f.acc = list(acc)
        f.ticks = []
        for src in d.get("ticks") or []:
            t = FX.text(src); p = printed(t)
            if p is None: raise Refused(f"scatter_diag: the tick {t!r} ({src}) is no number")
            v = p[0] / scale
            if f.ticks and v <= f.ticks[-1][0]: raise Refused(f"scatter_diag: the ticks are not ascending at {src}")
            f.ticks.append((v, K.ent(src)))
        vals = [r[a] for r in f.rows for a in "xy"] + [t[0] for t in f.ticks]
        f.base, f.top = K.nice_range(min(vals), max(vals))
        size = f.size
        f.tickw = max([tw(t[1][1], size) for t in f.ticks] or [0])
        f.S = min(k("height"), f.W - 16 - f.tickw - 8)
        if f.S < PLOT_MIN: raise Refused(f"scatter_diag: the board is too narrow for a plot (side {f.S:.0f} px, under {PLOT_MIN} px)")
        f.H = 0


def cl_scatter_diag(f, occ):
    d, size, W, S = f.d, f.size, f.W, f.S
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, d["title"], d["unit"], size, f.k("title_size"))]
    r0 = f.k("dot_r")
    x0 = (W - S) / 2 + f.tickw / 2 + 4
    y0 = 22 + size * 2.4
    x1, y1 = x0 + S, y0 + S
    span = f.top - f.base
    px = lambda v: x0 + S * (v - f.base) / span
    py = lambda v: y1 - S * (v - f.base) / span
    # the frame: the plot's two axes, the ticks on both, the diagonal
    o.append(K.line(x0, y1, x1, y1, stroke="var(--bar)", w=1, op=1)); o.append(K.line(x0, y0, x0, y1, stroke="var(--bar)", w=1, op=1))
    for v, (svg_t, text) in f.ticks:
        if not f.base - 1e-9 <= v <= f.top + 1e-9: raise Refused(f"scatter_diag: the tick {text!r} lies off the range")
        o.append(K.line(px(v), y1, px(v), y1 + 4, stroke="var(--bar)", w=1, op=1))
        o.append(K.txt(B, px(v), y1 + 6 + size * 0.8, size, "var(--t-sec)", svg_t, tw(text, size), anchor="middle", tag=f"tick x {text}"))
        o.append(K.line(x0 - 4, py(v), x0, py(v), stroke="var(--bar)", w=1, op=1))
        o.append(K.txt(B, x0 - 7, py(v) + size * 0.35, size, "var(--t-sec)", svg_t, tw(text, size), anchor="end", tag=f"tick y {text}"))
    o.append(f'<line x1="{x0:.1f}" y1="{y1:.1f}" x2="{x1:.1f}" y2="{y0:.1f}" stroke="var(--t-sec)" stroke-width="{f.k("line_w")}" stroke-dasharray="5 4" data-part="diagonal"/>')
    # the axes' words and the diagonal's label (outside the plot, so no dot stands under a word)
    ytxt = K.words(B, d["axes"]["y"], "y axis", x0, y0 - 6, size, "var(--t-sec)", italic=True)
    o.append(ytxt[0])
    xy = y1 + 6 + size * 2.0
    o.append(K.words(B, d["axes"]["x"], "x axis", x1, xy, size, "var(--t-sec)", anchor="end", italic=True)[0])
    o.append(K.words(B, d["diag"], "diag", x1 + 8, y0 + size * 0.35, size, "var(--t-sec)")[0])
    # the dots: the grey field first, then the lead dots over it
    grey = [r for r in f.rows if r["code"] not in f.acc]
    for r in grey:
        o.append(f'<circle cx="{px(r["x"]):.1f}" cy="{py(r["y"]):.1f}" r="{r0}" fill="var(--t-sec)" fill-opacity="0.5" stroke="var(--bg)" stroke-width="0.8" data-code="{esc(r["code"])}"/>')
    inks = ("var(--accent)", "var(--accent2)")
    leads = [next(r for r in f.rows if r["code"] == c) for c in f.acc]
    rl = r0 * 1.5
    pts = [(px(r["x"]), py(r["y"])) for r in grey]
    placed = [b for b, _ in B.b]
    dots = [(px(r["x"]), py(r["y"]), rl) for r in leads]
    for n, r in enumerate(leads):
        cx, cy = px(r["x"]), py(r["y"])
        o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rl}" fill="{inks[n]}" stroke="var(--bg)" stroke-width="1" data-code="{esc(r["code"])}" data-lead="{n}"/>')
        nm_svg, nm = r["name"]
        (xs, xt), (ys, yt) = r["xt"], r["yt"]
        ink_t = "var(--accent-text,var(--accent))" if n == 0 else inks[1]
        inner = nm_svg.replace("<tspan ", f'<tspan fill="{ink_t}" font-weight="700" ', 1) + "  " + xs + " → " + ys
        w = tw(nm + "  " + xt + " → " + yt, size)
        pick = None
        for dist in (16, 30, 48, 70, 100):
            for sx, sy in ((1, -1), (1, 1), (-1, -1), (-1, 1)):
                lx = cx + sx * dist * 0.8; ly = cy + sy * dist * 0.6
                box = K.text_box(lx + 4 * sx, ly + size * 0.35, size, w, "start" if sx > 0 else "end")
                if box[0] < 0 or box[2] > W or box[1] < 0: continue
                if any(box[0] < b[2] + 2 and b[0] < box[2] + 2 and box[1] < b[3] + 2 and b[1] < box[3] + 2 for b in placed): continue
                if any(box[0] - 2 < ox + orr and ox - orr < box[2] + 2 and box[1] - 2 < oy + orr and oy - orr < box[3] + 2 for ox, oy, orr in dots): continue
                cover = sum(1 for gx, gy in pts if box[0] <= gx <= box[2] and box[1] <= gy <= box[3])
                if pick is None or cover < pick[0]: pick = (cover, lx, ly, sx, box)
            if pick is not None and pick[0] == 0: break
        if pick is None: raise Refused(f"scatter_diag: the label of {r['code']} finds no free place")
        _, lx, ly, sx, box = pick
        ang = math.atan2(ly - cy, lx - cx)
        o.append(f'<line x1="{cx + rl * math.cos(ang):.1f}" y1="{cy + rl * math.sin(ang):.1f}" x2="{lx:.1f}" y2="{ly:.1f}" stroke="var(--t-sec)" stroke-width="{f.k("mark_w")}" data-leader="{esc(r["code"])}"/>')
        o.append(K.txt(B, lx + 4 * sx, ly + size * 0.35, size, "var(--t-body)", inner, w, anchor="start" if sx > 0 else "end", tag=f"lead {r['code']}"))
        placed.append(box)
    y = xy
    if d.get("footnote"):
        y += size * 1.6
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (bx0, by0, bx1, by1), tag in B.b:
        if by1 > f.H + 0.5 or bx0 < -0.5 or bx1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


SCATTER_DIAG_LAYERS = dict(scatter_diag=(cl_scatter_diag, None))
SCATTER_DIAG_SVG = ["scatter_diag"]


def draw(h):
    f = Frame(h)
    inner = cl_scatter_diag(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "scatter_diag"), f.W, f.H
