"""dumbbell_open layer: the opening picture of a story page whose lead is two periods of one measure across four to twelve members: one row a
member, the focus rows first and the rest ordered by their value at the last period (the highest first; a caption under the key says so), each row a dumbbell (a hollow dot at the first period,
a solid dot at the last, a line between them, the axis from 0), the picture as wide as the content box. Two members are the focus (data
"focus", the first the largest note): a bold name, a heavy line and big dots, and in the right margin, level with its row, a LARGE three-line
note on a leader: the name (bold, with its role word), the change (a big serif number) and one line of words; the focus members' two dumbbells
may be tied by a dashed guide at each end (data "gap"), so that a gap that narrows or widens is seen as the guides drawing
together or apart, and the gap's number at each end is printed between the two rows (the second focus row is pulled up under the first, and a little room opened between them). Every other member is a thin pale grey dumbbell with its name in grey and its last value small beside the dot. Two hues
at most: the accent where the page gives it (data "accent_only", the members the page headline names; without it the focus whose role is
"rise"), the ink for every other focus. A note moves down or up from its row only as far as it must not touch another (a leader joins it to
its row); nothing stands over a mark. Every printed number is a ledger entry printed with FX.entry; the geometry reads the request's series
cells, and the leaf refuses a printed value that is not the one its cell gives.

hero.data (the data shape this leaf eats; run.py leaf): {
  "unit": segs?,                                    # what the numbers are, once, small in the top right of the plot (none: no caption)
  "name_kind": "place" | <kind>?,                   # how a member's name is looked up (default place)
  "scale": number?,                                 # a printed value is the cell times scale (default 1)
  "how": segs?,                                     # the chart's reading line under the period names, over the picture (wbkit.reading_line, data-part how_to_read): the page prints no second one
  "periods": [ledger src, ledger src],              # period:<table>:<period> entries of the start and the end, in the key over the plot
  "rows": [{"code": code, "a": series src, "b": series src,     # every member's cells at the start and the end (geometry only)
            "b_val": ledger src}],                              # its value at the end as printed (read beside a grey dumbbell)
  "focus": [{"code": code, "role": "lead" | "rise" | "fall", "a_val": ledger src, "b_val": ledger src,
             "big": ledger src,                                 # the big number: ALWAYS the end value (the later period's), the same entry as b_val
             "delta": ledger src,                               # the change, bare (the larger of the two values less the smaller; its sign and unit are in "line")
             "head": segs, "line": segs}],                      # the note's first line (name and role word) and third line
  "gap": {"codes": [code, code],                    # the two focus members, their start dots and their end dots tied by dashed guides, the gap
          "a": ledger src, "b": ledger src,         # at the start and at the end (bare numbers, larger less smaller), checked against the cells
          "label_a": segs, "label_b": segs}?,       # what is printed between the two rows at each end (words, the entry, the unit's words)
  "accent_only": [code, ...]?}                      # the focus members drawn in the accent (story.accent_only); the others in ink
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): every member's value at the last period, each
focus member's value at the first and the change between the two (op minus, larger less smaller).
needs new wording: the role words and the third line come from the data as segments; the leaf holds no page wording.
Refuses: fewer than four or more than twelve rows, a row twice, a code that is no code, two cells at one period or rows on other periods than
the first row's, a value below zero, a row without its last value's entry, a focus that is no row or not two or a role that is none of
the three, a gap that names other than the two focus codes or lacks its numbers, a printed value or change that is no number or not the cells', a period entry that is not
the start's or the end's, a digit in a literal word, a text that leaves the picture or overlaps another, a board too narrow."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "dumbbell_open"
ROWS_MIN, ROWS_MAX, FOCUS_N = 4, 12, 2
FIT_H = 440   # px of rows the first screen leaves under the header and the key
GAP_ROOM = 26  # px opened between the two focus rows for the gap numbers
ROLES = ("lead", "rise", "fall")
INK, ACCENT = "var(--t-title)", "var(--accent)"
prod.KNOBS[NODE] = dict(
    width=(1140, (700, 1400, 10), "picture width in px"), row=(52, (34, 80, 1), "distance between two rows in px (the first screen)"),
    note_w=(330, (240, 480, 10), "width of the right margin that holds the notes in px"),
    focus_w=(8, (3, 12, 0.5), "a focus line's width in px"), grey_w=(3, (1, 5, 0.5), "a grey line's width in px"),
    dot_r=(11, (5, 15, 0.5), "radius px of a focus row's dots"),
    big_size=(46, (32, 64, 1), "size px of the first focus note's number"), small_size=(32, (20, 46, 1), "size px of the other note's number"),
    label_size=(14, (11, 20, 1), "size px of a grey row's last value"))


NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?")


def printed(text):
    """(number, decimals) of the number a printed text opens with (a unit may follow); None when it opens with none."""
    m = NUM.match(text.strip())
    if not m: return None
    return float(m.group(0).replace(",", "").replace("−", "-")), len(m.group(1) or "")


def check_text(src, v, scale, what):
    """The printed text opens with the value (times scale) as rounded to its own decimals; anything else refuses."""
    t = FX.text(src); p = printed(t)
    if p is None: raise Refused(f"dumbbell_open: {what} prints {t!r} ({src}), no number")
    n, dec = p
    if abs(n - v * scale) > 0.5 * 10 ** -dec + 1e-9 * max(1.0, abs(v * scale)):
        raise Refused(f"dumbbell_open: {what} prints {t!r} ({src}), its value is {v * scale:g}")


def paint(f, c, role):
    """The focus member's one paint: the accent where the page gives it (accent_only) else where its role is the rise; every other the ink."""
    only = f.d.get("accent_only")
    if only is None: return ACCENT if role == "rise" else INK
    if not isinstance(only, list) or not all(isinstance(a, str) for a in only): raise Refused("dumbbell_open: accent_only is a list of codes")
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
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"dumbbell_open: scale {scale!r} is no number above 0")
        rows = d.get("rows")
        if not isinstance(rows, list) or not ROWS_MIN <= len(rows) <= ROWS_MAX: raise Refused(f"dumbbell_open: the spec holds fewer than {ROWS_MIN} or more than {ROWS_MAX} rows")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"dumbbell_open: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"dumbbell_open: the rows {twice} come twice")
        f.rows, pa, pb = [], set(), set()
        for r in rows:
            va, vb = K.val(r.get("a")), K.val(r.get("b"))
            if K.period_of(r["a"]) == K.period_of(r["b"]): raise Refused(f"dumbbell_open: row {r['code']}'s two cells are at one period")
            if not (va >= 0 and vb >= 0 and math.isfinite(va) and math.isfinite(vb)): raise Refused(f"dumbbell_open: row {r['code']}'s value is below zero")
            if not r.get("b_val"): raise Refused(f"dumbbell_open: row {r['code']} lacks its last value's entry")
            check_text(r["b_val"], vb, scale, f"{r['code']}'s last value")
            pa.add(K.period_of(r["a"])); pb.add(K.period_of(r["b"]))
            f.rows.append(dict(code=r["code"], va=va, vb=vb, name=K.named(r["code"], kind), t=K.ent(r["b_val"])))
        if len(pa) != 1 or len(pb) != 1: raise Refused("dumbbell_open: the rows are on other periods than the first row's")
        per = d.get("periods")
        if not isinstance(per, list) or len(per) != 2: raise Refused("dumbbell_open: the key needs the start and the end period entries")
        for src, held in zip(per, (pa, pb)):
            if not isinstance(src, str) or not src.startswith("period:"): raise Refused(f"dumbbell_open: the period entry {src!r} is no period:<table>:<period>")
            if src.rsplit(":", 1)[1] not in held: raise Refused(f"dumbbell_open: the period entry {src} names a period no row's cell has")
        f.periods = [K.ent(src) for src in per]
        byc = {r["code"]: r for r in f.rows}
        foc = d.get("focus")
        if not isinstance(foc, list) or len(foc) != FOCUS_N: raise Refused(f"dumbbell_open: focus is {FOCUS_N} members")
        fc = [x.get("code") if isinstance(x, dict) else None for x in foc]
        if len(set(fc)) != len(fc) or any(c not in byc for c in fc): raise Refused(f"dumbbell_open: focus names {fc!r}, not distinct rows")
        f.focus = []
        for x in foc:
            c, role = x["code"], x.get("role")
            if role not in ROLES: raise Refused(f"dumbbell_open: focus {c}'s role {role!r} is none of {ROLES}")
            for key in ("a_val", "b_val", "big", "delta", "head", "line"):
                if not x.get(key): raise Refused(f"dumbbell_open: focus {c} lacks {key}")
            r = byc[c]
            check_text(x["a_val"], r["va"], scale, f"{c}'s start value"); check_text(x["b_val"], r["vb"], scale, f"{c}'s end value")
            check_text(x["big"], r["vb"], scale, f"{c}'s big number (the end value)")
            check_text(x["delta"], abs(r["vb"] - r["va"]), scale, f"{c}'s change")
            K.segs(x["head"], f"{c}'s note head"); K.segs(x["line"], f"{c}'s note line")
            f.focus.append(dict(code=c, role=role, row=r, head=x["head"], line=x["line"], big=x["big"], paint=paint(f, c, role)))
        gap = d.get("gap")
        f.gap = None
        if gap is not None:
            if not isinstance(gap, dict) or not isinstance(gap.get("codes"), list) or sorted(gap["codes"]) != sorted(fc): raise Refused(f"dumbbell_open: gap names the two focus codes {fc!r}")
            for key, i in (("a", 0), ("b", 1)):
                if not gap.get(key) or not gap.get("label_" + key): raise Refused(f"dumbbell_open: gap lacks {key} or its label")
                lo, hi = byc[gap["codes"][0]], byc[gap["codes"][1]]
                check_text(gap[key], abs((lo["va"] - hi["va"]) if i == 0 else (lo["vb"] - hi["vb"])), scale, f"the gap at the {'start' if i == 0 else 'end'}")
                K.segs(gap["label_" + key], f"the gap's {key} label")
            f.gap = gap
        only = d.get("accent_only")
        if only is not None: paint(f, fc[0], f.focus[0]["role"])
        f.hues = {x["paint"] for x in f.focus}
        f.order = sorted(f.rows, key=lambda r: (r["code"] not in fc, -r["vb"], r["code"]))   # the focus rows first, the rest from the highest at the last period down (the caption says so)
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


def cl_dumbbell_open(f, occ):
    d, W, k = f.d, f.W, f.k
    r0, size = k("dot_r"), k("label_size")
    B = K.Boxes(W, 10 ** 6); o = []
    foc = {x["code"]: x for x in f.focus}
    nsize = 20
    lw = max(tw(r["name"][1], nsize) for r in f.rows)
    x0 = 8 + lw + 16 + r0
    lbl = max(tw(r["t"][1], size) for r in f.rows if r["code"] not in foc) + 6 + 8
    note_w = k("note_w")
    gsz = 14
    gw = max(sum(tw(t, gsz) for t, _ in K.segs(f.gap["label_" + s], "gap label")) for s in "ab") if f.gap else 0
    reach = max(r0 + lbl, gw + 6)   # how far past the plot's right end a mark's label or a gap label may reach
    x1 = W - 8 - note_w - 24 - reach
    if x1 - x0 < 240: raise Refused("dumbbell_open: the board is too narrow for the names and the notes (plot under 240 px)")
    nx = x1 + reach + 24
    how = d.get("how")   # the reading line stands under the order caption, the rows under it
    top = 76 + (K.how_height(how, 14, W - 16) if how else 0)   # the key's line and, under it, the caption saying the order
    vmax = max(max(r["va"], r["vb"]) for r in f.rows) or 1.0
    xv = lambda v: x0 + (x1 - x0) * v / vmax
    order = list(f.order)
    room = 0
    if f.gap:   # the two focus rows stand together (the second pulled up under the first) with room between them for the gap's numbers
        a_, b_ = sorted(f.gap["codes"], key=lambda c: [r["code"] for r in order].index(c))
        order = [r for r in order if r["code"] != b_]
        order.insert([r["code"] for r in order].index(a_) + 1, next(r for r in f.order if r["code"] == b_))
        room = GAP_ROOM
    pitch = min(k("row"), max(34, (FIT_H - room) / len(f.rows)))
    yr, y_ = {}, top
    for r in order:
        yr[r["code"]] = y_ + pitch / 2
        y_ += pitch + (room if f.gap and r["code"] == a_ else 0)
    bottom = y_
    # the key over the plot: hollow = the first period, solid = the last; the unit at its right end
    (a_svg, a_txt), (b_svg, b_txt) = f.periods
    ky = 24
    o.append(f'<circle cx="{x0:.1f}" cy="{ky - 5:.1f}" r="6" fill="var(--bg)" stroke="var(--t-sec)" stroke-width="2"/>')
    o.append(K.txt(B, x0 + 12, ky, 15, "var(--t-sec)", a_svg, tw(a_txt, 15), weight=700, tag="key start"))
    kx = x0 + 12 + tw(a_txt, 15) + 28
    o.append(f'<circle cx="{kx:.1f}" cy="{ky - 5:.1f}" r="6" fill="var(--t-sec)"/>')
    o.append(K.txt(B, kx + 12, ky, 15, "var(--t-sec)", b_svg, tw(b_txt, 15), weight=700, tag="key end"))
    if d.get("unit") is not None: o.append(K.words(B, d["unit"], "unit", kx + 12 + tw(b_txt, 15) + 24, ky, 14, "var(--t-sec)", italic=True)[0])
    o.append(K.words(B, [{"word": "story.open.order_a"}, {"src": d["periods"][1]}, {"word": "story.year"}, {"word": "story.open.order_b"}], "order caption", x0, ky + 24, 14, "var(--t-sec)")[0])
    if how: o.append(K.reading_line(B, how, 8, ky + 48, 14, W - 16))
    o.append(f'<line x1="{x0:.1f}" y1="{top - 6:.1f}" x2="{x0:.1f}" y2="{bottom:.1f}" stroke="var(--bar)" stroke-width="1" data-part="zero"/>')
    # the dashed guides tying the two focus rows' start dots and their end dots
    if f.gap:
        for key in ("va", "vb"):
            xs = [xv(foc[c]["row"][key]) for c in f.gap["codes"]]
            ys = [yr[c] for c in f.gap["codes"]]
            o.append(f'<line x1="{xs[0]:.1f}" y1="{ys[0]:.1f}" x2="{xs[1]:.1f}" y2="{ys[1]:.1f}" stroke="var(--t-sec)" stroke-width="1.6" stroke-dasharray="4 4" stroke-opacity="0.8" data-part="gap"/>')
    for r in order:
        c, y = r["code"], yr[r["code"]]
        xa, xb = xv(r["va"]), xv(r["vb"])
        nm_svg, nm = r["name"]
        if c in foc:
            x = foc[c]; p = x["paint"]
            o.append(K.txt(B, x0 - r0 - 14, y + nsize * 0.35, nsize, text_fill(p), nm_svg, tw(nm, nsize), anchor="end", weight=700, tag=f"name {c}"))
            o.append(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="{p}" stroke-width="{k("focus_w")}" stroke-linecap="round" data-code="{esc(c)}" data-role="{x["role"]}"/>'
                     f'<circle cx="{xa:.1f}" cy="{y:.1f}" r="{r0}" fill="var(--bg)" stroke="{p}" stroke-width="4" data-code="{esc(c)}"/>'
                     f'<circle cx="{xb:.1f}" cy="{y:.1f}" r="{r0}" fill="{p}" data-code="{esc(c)}"/>')
        else:
            o.append(K.txt(B, x0 - r0 - 14, y + nsize * 0.35, nsize, "var(--t-sec)", nm_svg, tw(nm, nsize), anchor="end", tag=f"name {c}"))
            o.append(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="var(--t-sec)" stroke-opacity="0.4" stroke-width="{k("grey_w")}" stroke-linecap="round" data-code="{esc(c)}"/>'
                     f'<circle cx="{xa:.1f}" cy="{y:.1f}" r="6" fill="var(--bg)" stroke="var(--t-sec)" stroke-opacity="0.5" stroke-width="2" data-code="{esc(c)}"/>'
                     f'<circle cx="{xb:.1f}" cy="{y:.1f}" r="6" fill="var(--t-sec)" fill-opacity="0.5" data-code="{esc(c)}"/>')
            t_svg, t_txt = r["t"]
            o.append(K.txt(B, xb + 6 + 8, y + size * 0.35, size, "var(--t-sec)", t_svg, tw(t_txt, size), tag=f"last value {c}"))
    # the gap's number at each end, between the two focus rows beside its guide: the earlier end's to the left of its guide, the later end's to the right of its guide
    if f.gap:
        c0, c1 = f.gap["codes"]
        ends = []
        for key, lab in (("va", "label_a"), ("vb", "label_b")):
            xs = [xv(foc[c]["row"][key]) for c in (c0, c1)]
            ends.append((sum(xs) / 2, min(xs), max(xs), f.gap[lab]))
        ymid = (yr[c0] + yr[c1]) / 2 + gsz * 0.35
        for n, (_, lo, hi, segs_) in enumerate(sorted(ends, key=lambda e: e[0])):
            try: o.append(K.words(B, segs_, f"gap label {n}", lo - 8 if n == 0 else hi + 8, ymid, gsz, "var(--t-body)", weight=700, anchor="end" if n == 0 else "start")[0])
            except Refused: pass   # no room beside its guide: the guides alone show the gap
    # the notes level with their rows, moved only as far as they must not touch
    notes = sorted(f.focus, key=lambda x: yr[x["code"]])
    hs = [block(f, x)[2] for x in notes]
    tops = pack([yr[x["code"]] - (block(f, x)[1][1] - block(f, x)[0] * 0.32) for x in notes], hs, 4, bottom + 40, 14)   # the number's middle level with its row
    if tops is None: raise Refused("dumbbell_open: the notes do not fit the right margin")
    for x, t in zip(notes, tops):
        big, (b1, b2, b3), h = block(f, x)
        p, fill = x["paint"], text_fill(x["paint"])
        xe = xv(x["row"]["vb"])
        o.append(f'<line x1="{xe + r0 + 4:.1f}" y1="{yr[x["code"]]:.1f}" x2="{nx - 8:.1f}" y2="{t + b1 - 8:.1f}" stroke="{p}" stroke-width="2" data-role="leader" data-leader="{esc(x["code"])}"/>'
                 f'<circle cx="{nx - 8:.1f}" cy="{t + b1 - 8:.1f}" r="4" fill="var(--bg)" stroke="{p}" stroke-width="2" data-role="leader" data-leader-end="{esc(x["code"])}"/>')
        o.append(K.words(B, x["head"], f"note head {x['code']}", nx, t + b1, 24, fill, weight=700, max_w=note_w)[0])
        o.append(K.words(B, [{"src": x["big"]}], f"note number {x['code']}", nx, t + b2, big, fill, weight=700, serif=True, max_w=note_w)[0])
        o.append(K.words(B, x["line"], f"note line {x['code']}", nx, t + b3, 15, "var(--t-body)", max_w=note_w, max_lines=2)[0])
    f.H = int(max(bottom + 14, max(t + block(f, x)[2] for x, t in zip(notes, tops)) + 8)); B.h = f.H
    for (bx0, by0, bx1, by1), tag in B.b:
        if by1 > f.H + 0.5 or bx0 < -0.5 or bx1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


DUMBBELL_OPEN_LAYERS = dict(dumbbell_open=(cl_dumbbell_open, None))
DUMBBELL_OPEN_SVG = ["dumbbell_open"]


def draw(h):
    f = Frame(h)
    inner = cl_dumbbell_open(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "dumbbell_open"), f.W, f.H
