"""change_dots layer: each member's value at two periods as two dots on one row joined by a line, the rows ordered by change
(the largest rise on top, the largest fall at the bottom), in small_multiples.py's layer style. It answers "who moved most":
the line's length is the change, its direction (the filled end dot right or left of the hollow start dot) the sign. One shared
value scale for every row, over the values' own range taken out to whole steps (never from 0: wbkit.nice_range); the start value is printed left of the row's left dot and the end value right of its right dot, so no
value sits on a line and no row has an axis number of its own (the picture holds no axis number: both ends of every row are
printed). One accent: the rows the data names (data "accent", at most two); the row of the whole (data "ref") is drawn bold in
ink. A picture of many members keeps the largest rises and the largest falls (layer 1 chooses the members, the leaf draws the
rows it is given); the words that say others are not drawn are the data's own line (data "omit"). Every printed number is a ledger
entry printed with FX.entry; every name is the request's label marked with its name row.

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs,                      # the measure's name and unit, once, in the head
  "name_kind": "place" | <kind>?,                   # how a row's name is looked up (default place)
  "rows": [{"code": code,                           # a member (or the whole); its name is the request's label for the code
            "a": series src, "b": series src,       # its cells at the start and the end period (geometry only)
            "a_text": ledger src, "b_text": ledger src}],   # its two values as printed
  "periods": [ledger src, ledger src],              # period:<table>:<period> entries of the start and the end, for the key
  "accent": [code, ...]?,                           # rows drawn in the accent (at most two)
  "ref": code?,                                     # the row of the whole, drawn bold in ink
  "omit": segs?, "footnote": segs?,                 # layer 1's lines under the picture, one line each
  "omit_cmp": {"rel": "times"|"diff", "a": src, "b": src}?,   # the omit line's quantity relation (wbkit.cmp_mark)
  "end_notes": [{"code": code, "head": segs, "text": segs,       # knob end_notes: a note per extreme row (at most two), its words and ledger entries
                 "change": {"head": segs, "a": fact src}?,       # the head said as the row's change (a column page): printed instead of head where it fits
                 "cmp": {"rel": "times"|"diff", "a": src, "b": src}?}]?}   # the sentence's quantity relation (wbkit.cmp_mark)
rows may also hold "d_text": ledger src  # the row's change as printed (a ring's own label prints it; the legend example prints no number)
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each row's two values.
needs new wording: none fixed; the names, the key's words and the lines come from the data as segments.
Knobs that reshape the picture (all default to today's look): highlight_one "auto" draws the one row of the largest change (the whole's
row excepted) in the accent and every other row grey, instead of the data's accent rows; legend_example "on" puts one reading line and one key row first:
the reading line (the chart's one "how to read" line, marked data-part how_to_read so the page prints no second one) says that a longer
line is a larger change and that a dot left of its ring is a fall (when a row fell); under it, where the chart's rows start, the key: the start's ring followed by the start period's entry and the
end's dot followed by the end period's ("○ 2016  ● 2025", the marks as a chart row draws them, no member and no value), and the ring-and-dot
glyph followed by the word for hardly changed (dots.legend.same_key) when the chart draws one; marks and what names them from one table (DOT), each said once; row_guides "on" draws a
faint dotted guide from each name to its row;
ring_when_close (px, 0 = off; at most two dot radii) draws a row whose two dots lie closer than that as one filled dot at the end value
with a thin ring of two dot radii around it (the start value lies inside the ring: the ring's radius is at least the rule), no line, and the
end value printed once right of the ring and, beside it, the ring's own label in grey (direct labelling before a key): the row's change
as printed (d_text) when the data gives it, else the word for hardly changed (dots.same_label), right of the value, else left of the ring; a
row with an end note is labelled by its note; whenever a ring is drawn the key names the ring-and-dot glyph too; end_notes "on" prints the data's notes of the extreme rows in a column right of the
plot (note_w px wide) on a dashed leader from the row's last value; a note with a "change" prints that head instead, on one line (the
notes' column widened to it while the plot keeps 200 px, else the note as before), the leader and that head in a g[data-notes="change"], the
head's <text> marked data-cmp="change" data-a=<its fact as printed> (layer 1's change check judges it: one series between two periods, the
start period and the member's name printed, the direction's words), the sentence under it outside the group. The leaf picks a row by its cells (a selection) and prints only ledger
entries; it computes no number.
Refuses: fewer than four rows, a row twice, a code that is no code, a row whose two cells are at one period or lack a ledger
entry, rows on other periods than the first row's, a period entry that is not the start's or the end's, an accent that is no row
or more than two, a ref that is no row, end_notes asked for and the data has none (or a code that is no row, more than two),
two cells of one row equal for every row (nothing moved), a digit in a literal word, a
text that leaves the picture or overlaps another, a board too narrow (plot under 200 px)."""
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw
nice_range = K.nice_range  # the dots' scale over the values' own range, whole steps (wbkit; the same as findings.nice_range)

NODE = "change_dots"
ROWS_MIN = 4
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"), row=(22, (18, 48, 1), "distance between two rows in px"),
    dot_r=(4.5, (3, 8, 0.5), "dot radius px"), line_w=(3, (1.5, 6, 0.5), "connector width px"),
    sort=("change", ("change", "given"), "row order: the change from the start to the end, largest rise first, or as given"),
    legend_example=("off", ("off", "on"), "on: the chart's one reading line (what a line's length and a dot left of its ring mean) over a key row: the ring followed by the start period, the dot by the end period"),
    ring_when_close=(0, (0, 24, 1), "a row whose two dots lie closer than this many px (at most two dot radii) is one filled dot inside a thin ring, no line, its end value once (0 = off)"),
    end_notes=("off", ("off", "on"), "on: the data's notes of the two extreme rows stand in a column right of the plot, each on a dashed leader from the row's last value"),
    highlight_one=("data", ("data", "auto"), "data: the accent rows the data names; auto: only the row of the largest change in the accent, every other row grey"),
    note_w=(240, (160, 420, 10), "width of the end notes' column in px (read when end_notes is on)"),
    row_guides=("off", ("off", "on"), "on: a faint dotted guide on each row from its name to its first value, so a name far from its dots stays tied to them"))


# The one table of the marks and what names them. The chart's rows, the key (with or without the reading line) and the reading line all
# draw from it, so the key cannot say other than the marks show, whichever way a row went: the start period's mark is a ring (a hollow dot)
# at the start value, named in the key by the start period's entry (data "periods"[0]); the end period's a filled dot at the end value,
# named by the end period's entry ("periods"[1]); a row that fell has its dot left of its ring. A row whose two values nearly meet is the
# end's dot inside a wider ring ("same": ring and dot in one place, hardly changed), named by a word.
DOT = {"start": ("hollow", 0), "end": ("filled", 1), "same": ("ring", "dots.legend.same")}
SAME_LABEL = "dots.same_label"   # the word beside a ring with no change entry of its own: hardly changed
SAME_KEY = "dots.legend.same_key"   # the word after the glyph in the key row (legend_example on): hardly changed
LABEL_GAP = 8                    # px between a ring's value (or the ring) and its own label


def dot_svg(which, x, y, r, ink, edge="var(--t-sec)", code=None):
    """The dot of the start or the end period (DOT): hollow (the background inside an edge) or filled with ink."""
    tail = f' data-code="{esc(code)}"/>' if code is not None else ' data-role="legend"/>'   # a member's dot names its code; the key's glyph is no member
    if DOT[which][0] == "hollow": return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="var(--bg)" stroke="{edge}" stroke-width="1.5"' + tail
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{ink}"' + tail


def period_pair(src):
    """The period a series src names (series:<table>/<codes>:<period>:<column>)."""
    return K.period_of(src)


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W, f.h = d, k, k("size"), k("width"), h
        K.segs(d.get("title"), "title"); K.segs(d.get("unit"), "unit")
        kind = d.get("name_kind", "place")
        rows = d.get("rows")
        if not isinstance(rows, list) or len(rows) < ROWS_MIN: raise Refused(f"change_dots: the spec holds fewer than {ROWS_MIN} rows")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"change_dots: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"change_dots: the rows {twice} come twice")
        f.rows, pa, pb = [], set(), set()
        for r in rows:
            a, b = K.val(r.get("a")), K.val(r.get("b"))
            if period_pair(r["a"]) == period_pair(r["b"]): raise Refused(f"change_dots: row {r['code']}'s two cells are at one period")
            if not r.get("a_text") or not r.get("b_text"): raise Refused(f"change_dots: row {r['code']} lacks a value's ledger entry")
            pa.add(period_pair(r["a"])); pb.add(period_pair(r["b"]))
            f.rows.append(dict(code=r["code"], a=a, b=b, at=K.ent(r["a_text"]), bt=K.ent(r["b_text"]), name=K.named_or_blank(r["code"], kind),
                               dt=K.ent(r["d_text"]) if r.get("d_text") else None))
        if len(pa) != 1 or len(pb) != 1: raise Refused("change_dots: the rows are on other periods than the first row's")
        if all(r["a"] == r["b"] for r in f.rows): raise Refused("change_dots: no row moved between the two periods")
        per = d.get("periods")
        if not isinstance(per, list) or len(per) != 2: raise Refused("change_dots: the key needs the start and the end period entries")
        for src, held in zip(per, (pa, pb)):
            if not isinstance(src, str) or not src.startswith("period:"): raise Refused(f"change_dots: the period entry {src!r} is no period:<table>:<period>")
            if src.rsplit(":", 1)[1] not in held: raise Refused(f"change_dots: the period entry {src} names a period no row's cell has")
        f.periods = [K.ent(src) for src in per]
        acc = d.get("accent") or []
        if not isinstance(acc, list) or len(acc) > 2 or not all(isinstance(a, str) for a in acc): raise Refused("change_dots: accent is a list of at most two codes")
        if any(a not in codes for a in acc): raise Refused(f"change_dots: accent names {[a for a in acc if a not in codes]}, no row")
        f.acc = set(acc)
        f.ref = d.get("ref")
        if f.ref is not None and f.ref not in codes: raise Refused(f"change_dots: ref {f.ref!r} is no row")
        # the row of the largest change (a selection by the cells; the whole's row is not a member's mover)
        movers = [r for r in f.rows if r["code"] != f.ref]
        f.big = min(movers, key=lambda r: (-abs(r["b"] - r["a"]), r["code"]))["code"] if movers else None
        f.grey = k("highlight_one") == "auto"
        # on a story page (data accent_only) the page's subject, which the page adds to accent, keeps the accent beside the largest change
        if f.grey: f.acc = {f.big} | (f.acc if d.get("accent_only") is not None else set())
        f.acc = K.accent_only(NODE, d, f.acc)        # a story page: only the member its page's one focal point names keeps the accent (story.accent_only)
        f.ring_r = 2 * k("dot_r")                    # the ring of a row whose values nearly meet: two dot radii, around the end's dot
        f.ring = min(k("ring_when_close"), f.ring_r)  # the rule never exceeds the ring's radius: the start value always lies inside its ring
        f.notes = []
        if k("end_notes") == "on":
            en = d.get("end_notes")
            if not isinstance(en, list) or not en or len(en) > 2: raise Refused("change_dots: end_notes is on and the data holds none (or more than two)")
            for n in en:
                if not isinstance(n, dict) or n.get("code") not in codes or not n.get("head") or not n.get("text"): raise Refused(f"change_dots: an end note is no {{code (a row), head, text}}: {n!r}")
                K.segs(n["head"], "end note head"); K.segs(n["text"], "end note text")
            if len({n["code"] for n in en}) != len(en): raise Refused("change_dots: two end notes on one row")
            for n in en:
                ch = n.get("change")
                if ch is None: continue
                if not isinstance(ch, dict) or not isinstance(ch.get("a"), str) or not ch["a"].startswith("fact:") or not ch.get("head"): raise Refused(f"change_dots: an end note's change is no {{head, a (a fact src)}}: {ch!r}")
                if ch["a"] not in [src for _, src in K.segs(ch["head"], "end note change")]: raise Refused(f"change_dots: an end note's change head does not print its fact {ch['a']}")
            f.notes = en
        f.example = k("legend_example") == "on"
        if k("sort") == "change": f.rows.sort(key=lambda r: (-(r["b"] - r["a"]), r["code"]))
        vals = [v for r in f.rows for v in (r["a"], r["b"])]
        # the scale over the values' own range, taken out to whole steps (wbkit.nice_range), never from 0: a dot chart's dots are read
        # against each other, not as lengths (Cleveland), so a row's change shows at the width of the values drawn; the picture prints
        # no axis number (both ends of every row are printed), so the scale is geometry only
        f.base, f.hi_v = nice_range(min(vals), max(vals))
        size = f.size
        name_w = max(tw(r["name"][1], size) for r in f.rows)
        val_w = max(tw(t, size) for r in f.rows for _, t in (r["at"], r["bt"]))
        r0 = k("dot_r")
        ex = f.ring_r - r0 + 0.75 if f.ring else 0    # the ring's extra reach (radius and stroke) when there is one
        f.x0 = 8 + name_w + 12 + val_w + 8 + r0 + ex  # names, then room for the start value left of a dot at the scale's foot
        f.val_w = val_w
        f.nw = k("note_w") if f.notes else 0
        if f.notes:   # an entry never breaks (a value with a long unit): the notes' column is at least as wide as the widest one
            f.nw = max(f.nw, max(tw(t, size) for n in f.notes for part in ("head", "text") for t, src in K.segs(n[part], "end note") if src) + 2)
        # an end note said as a change (data "change", a column page): its head on one line, marked for the page's comparison check, the
        # notes' column as wide as that line where the plot keeps its 200 px; else the note as before (unmarked)
        f.marked = {}
        for n in f.notes:
            ch = n.get("change")
            if not ch: continue
            shown = FX.wide(ch["a"])
            if not re.fullmatch(r"fact:\w+(\.n|\.r)?", shown): continue   # a src the check reads as its fact only bare, .n or .r
            f.marked[n["code"]] = (ch["head"], shown, tw(K.plain(ch["head"], "end note change"), size))
        plot = lambda nw: (f.W - 8 - (nw + 28 if f.notes else 0) - val_w - 8 - r0 - ex) - f.x0
        if f.marked and plot(max([f.nw] + [w + 2 for _, _, w in f.marked.values()])) >= 200: f.nw = max([f.nw] + [w + 2 for _, _, w in f.marked.values()])
        elif f.marked: f.marked = {c: m for c, m in f.marked.items() if m[2] <= f.nw}
        f.nx = f.W - 8 - f.nw                         # where the end notes' column starts
        f.x1 = f.W - 8 - (f.nw + 28 if f.notes else 0) - val_w - 8 - r0 - ex   # room for an end value right of a dot at its top (and the notes' column)
        if f.x1 - f.x0 < 200: raise Refused("change_dots: the board is too narrow for the names, the values and the plot (plot under 200 px)")
        f.name_x = 8 + name_w
        f.closes = f.ring > 0 and any(abs(f.x(r["b"]) - f.x(r["a"])) < f.ring for r in f.rows)   # a ring is drawn
        # each ring is labelled where it stands (direct labelling: a reader missed a key alone): the row's change as printed (its d_text, a
        # ledger entry), else the word for hardly changed, right of its value, else left of the ring; a row with an end note is labelled by its
        # note. The legend names the ring-and-dot glyph too whenever the chart draws a ring (q1 q4 1129: image reviews read the labelled rings,
        # and the one labelled by an end note, as double rings with no legend)
        noted = {n["code"] for n in f.notes}
        f.ring_label = {r["code"]: lab for r in f.rows if f.ring > 0 and abs(f.x(r["b"]) - f.x(r["a"])) < f.ring and r["code"] not in noted
                        for lab in [ring_label(f, r)]}
        f.same_key = f.closes
        f.H = 0

    def x(f, v):
        return f.x0 + (f.x1 - f.x0) * (v - f.base) / (f.hi_v - f.base)


def ring_label_text(f, r):
    """(svg or None, plain text) of a ring's own label: the row's change entry when it has one, else the word for hardly changed."""
    if r["dt"]: return r["dt"]
    return None, K.plain([{"word": SAME_LABEL}], "ring label")


def ring_label(f, r):
    """Where a ring's own label stands: ("right", x) after the end value, ("left", x) before the ring (anchored at its end), or None when
    neither side has room inside the plot's band (the notes' column, the names' column and the picture's edge kept clear)."""
    size, xb = f.size, f.x(r["b"])
    w = tw(ring_label_text(f, r)[1], size)
    rx = xb + f.ring_r + 0.75 + 5 + tw(r["bt"][1], size) + LABEL_GAP
    right = f.W - 8 - (f.nw + 28 if f.notes else 0)
    if rx + w <= right: return ("right", rx)
    lx = xb - f.ring_r - 0.75 - LABEL_GAP
    if lx - w >= f.name_x + 8: return ("left", lx)
    return None


def row_svg(f, B, o, r, y):
    """One row as the chart draws it: the name, the line, the two dots and the two values; a row whose dots lie closer than the
    ring_when_close rule is one filled dot at the end value inside a thin ring (DOT "same"), no line, the end value printed once right
    of the ring. Returns (x of the right edge of the last value, hot)."""
    size, r0 = f.size, f.k("dot_r")
    hot, whole = r["code"] in f.acc, r["code"] == f.ref
    xa, xb = f.x(r["a"]), f.x(r["b"])
    ink = "var(--accent)" if hot else "var(--t-title)" if whole else "var(--t-sec)" if f.grey else "var(--t-title)"
    close = f.ring > 0 and abs(xb - xa) < f.ring
    nm_svg, nm = r["name"]
    if nm: o.append(K.txt(B, f.name_x, y + size * 0.35, size, "var(--accent)" if hot else "var(--t-title)" if whole else "var(--t-body)", nm_svg, tw(nm, size),
                          anchor="end", weight=700 if hot or whole else 400, tag=f"name {r['code']}"))   # (a place with no reviewed name keeps its dots and values, no name)
    if not close:
        o.append(f'<line x1="{xa:.1f}" y1="{y:.1f}" x2="{xb:.1f}" y2="{y:.1f}" stroke="{"var(--accent)" if hot else "var(--t-body)" if whole else "var(--bar)"}" '
                 f'stroke-width="{f.k("line_w")}" stroke-linecap="round" data-code="{esc(r["code"])}"/>')
    hollow = ink if (f.grey and (hot or whole)) else "var(--t-sec)"
    if close:   # ring and dot in one place: the ring centred on the end's dot (the start value lies within the ring's radius of it)
        o.append(dot_svg("start", xb, y, f.ring_r, ink, edge=hollow, code=r["code"]))
        o.append(dot_svg("end", xb, y, r0, ink, code=r["code"]))
        rx = xb + f.ring_r + 0.75 + 5
        g0, g1 = f.name_x + 8, xb - f.ring_r - 8
        if f.k("row_guides") == "on" and g1 - g0 >= 12:
            o.append(f'<line x1="{g0:.1f}" y1="{y:.1f}" x2="{g1:.1f}" y2="{y:.1f}" stroke="var(--t-sec)" stroke-width="0.6" stroke-dasharray="1,3" opacity="0.6"/>')
        b_svg, b_txt = r["bt"]   # the value once: the end's, in the row's ink
        o.append(K.txt(B, rx, y + size * 0.35, size, ink if hot else "var(--t-body)", b_svg, tw(b_txt, size), weight=700 if hot or whole else 400, tag=f"value {r['code']} right"))
        end = rx + tw(b_txt, size)
        place = f.ring_label.get(r["code"])
        if place:   # the ring's own label in grey: its change as printed, else the word
            side, lx = place
            l_svg, l_txt = ring_label_text(f, r)
            anchor = "start" if side == "right" else "end"
            if l_svg is not None: o.append(K.txt(B, lx, y + size * 0.35, size, "var(--t-sec)", l_svg, tw(l_txt, size), anchor=anchor, tag=f"ring label {r['code']}"))
            else: o.append(K.words(B, [{"word": SAME_LABEL}], f"ring label {r['code']}", lx, y + size * 0.35, size, "var(--t-sec)", anchor=anchor)[0])
            if side == "right": end = lx + tw(l_txt, size)
        return end, hot
    o.append(dot_svg("start", xa, y, r0, ink, edge=hollow, code=r["code"]))   # at the start value, whichever side it lies
    o.append(dot_svg("end", xb, y, r0, ink, code=r["code"]))
    # the values: the left dot's left of it, the right dot's right of it
    (l_svg, l_txt), (r_svg, r_txt) = (r["at"], r["bt"]) if xa <= xb else (r["bt"], r["at"])
    e = r0 + 5
    lx, rx = min(xa, xb) - e, max(xa, xb) + e
    g0, g1 = f.name_x + 8, lx - tw(l_txt, size) - 8
    if f.k("row_guides") == "on" and g1 - g0 >= 12:
        o.append(f'<line x1="{g0:.1f}" y1="{y:.1f}" x2="{g1:.1f}" y2="{y:.1f}" stroke="var(--t-sec)" stroke-width="0.6" stroke-dasharray="1,3" opacity="0.6"/>')
    # the end value in the row's ink (bold on the accent or the whole's row), the start value grey, whichever side each stands: a row that fell
    # has its end value on the left, and the start value next to the hollow dot is never the stressed one
    end_left = xb < xa
    st = lambda end: dict(fill=ink if hot else "var(--t-body)", weight=700 if hot or whole else 400) if end else dict(fill="var(--t-sec)", weight=400)
    o.append(K.txt(B, lx, y + size * 0.35, size, st(end_left)["fill"], l_svg, tw(l_txt, size), anchor="end", weight=st(end_left)["weight"], tag=f"value {r['code']} left"))
    o.append(K.txt(B, rx, y + size * 0.35, size, st(not end_left)["fill"], r_svg, tw(r_txt, size), weight=st(not end_left)["weight"], tag=f"value {r['code']} right"))
    return rx + tw(r_txt, size), hot


def same_glyph(f, o, x, y):
    """The glyph of a row whose values nearly meet as a chart row draws it: the end's filled dot inside the ring, one centre."""
    o.append(dot_svg("start", x, y, f.ring_r, None))
    o.append(dot_svg("end", x, y, f.k("dot_r"), "var(--t-sec)" if f.grey else "var(--t-title)"))


def period_key(f, B, o, x, y, ink, tag):
    """The key of the two periods at text baseline y from x: each period's mark (DOT: the start's ring, the end's dot, in ink) followed by
    its period entry in grey, "○ 2016  ● 2025". Returns the x right of the last entry."""
    r0, size = f.k("dot_r"), f.size
    for which in ("start", "end"):
        svg, txt = f.periods[DOT[which][1]]
        o.append(dot_svg(which, x, y - size * 0.35, r0, ink))
        o.append(K.txt(B, x + r0 + 5, y, size, "var(--t-sec)", svg, tw(txt, size), tag=f"{tag} {which}"))
        x += r0 + 5 + tw(txt, size) + 18
    return x - 18


def ring_key(f, B, o, x, y, word=DOT["same"][1], ink="var(--t-body)"):
    """The key's entry for that glyph (DOT "same"): the glyph at (x, y) and its words right of it (the key row of legend_example on: the
    word for hardly changed, SAME_KEY)."""
    same_glyph(f, o, x, y)
    gx = x + f.ring_r + 8.75
    o.append(K.words(B, [{"word": word}], "legend ring", gx, y + f.size * 0.35, f.size, ink, max_w=f.W - 8 - gx)[0])


def cl_change_dots(f, occ):
    d, size, W, r0 = f.d, f.size, f.W, f.k("dot_r")
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, d["title"], d["unit"], size, f.k("title_size"))]
    ky = 22 + size * 2.0
    if f.example:
        # the reading line right of the tag, the chart's one "how to read" line: ring and dot in one place when the chart draws such a row,
        # a longer line a larger change, a dot left of its ring a fall when a row fell. Under it, where the chart's rows start, the key: the
        # ring followed by the start period's entry, the dot by the end period's (reviewers of a made-up row named only by a one-character placeholder could not tell
        # which year each mark is), the marks as the chart's rows draw them, no member and no value; then the ring-and-dot glyph when the
        # chart draws one, which the line names. Each thing said once: the periods in the key, the rest in the line, from DOT
        ey = ky + size * 0.65 + f.ring_r + 8 if f.same_key else ky + size * 0.65 + r0 + 10
        # (12-01) no "how to read" tag before the line (an editor's word); the line marked how_to_read, also where it goes over the picture
        # as words alone (wbkit OVERLAY): the page reads the chart's line by its part
        read = [{"word": "dots.legend.line"}]   # the ring-and-dot glyph is named in the key row by its own word (each thing said once)
        if any(r["b"] < r["a"] for r in f.rows): read.append({"word": "dots.legend.fell_ring"})   # a row that fell has its dot left of its ring
        gx = 8
        o.append('<g data-part="how_to_read">' + K.words(B, read, "legend reading", gx, ky, size, "var(--t-body)", max_w=W - 8 - gx, part="how_to_read")[0] + "</g>")
        kend = period_key(f, B, o, f.x0, ey + size * 0.35, "var(--t-sec)" if f.grey else "var(--t-title)", "legend key")
        if f.same_key: ring_key(f, B, o, kend + 18 + f.ring_r, ey, SAME_KEY)
        sep = ey + (f.ring_r if f.same_key else r0) + 10
        o.append(K.line(0, sep, W, sep))
        top = sep + 6
    else:
        # the key: a hollow grey dot names the start period, a filled one the end
        kend = period_key(f, B, o, f.x0, ky, "var(--t-title)", "key")
        top = ky + size * 1.5
        if f.same_key:
            ring_key(f, B, o, kend + 18 + f.ring_r, ky - size * 0.35)
    tail = size * 1.5 * sum(1 for key in ("omit", "footnote") if d.get(key)) + 12   # the lines under the rows
    pitch = K.row_pitch(f.h, NODE, len(f.rows), top + tail, W)   # rows from the data: the band's floor, between the knob's default and K.ROW_PITCH_MAX
    bottom, ends = top + pitch * len(f.rows), {}
    for i, r in enumerate(f.rows):
        y = top + pitch * (i + 0.5)
        ends[r["code"]] = (y, row_svg(f, B, o, r, y)[0])
    # the end notes: the head (name and change) on the row, the sentence under it, a dashed leader from the row's last value
    for n in f.notes:
        y, end = ends[n["code"]]
        hot = n["code"] in f.acc
        lead_to = f.nx - 8
        mark = f.marked.get(n["code"])
        if mark: o.append('<g data-notes="change">')   # the leader and the head: one note the page's notes check reads (every text marked)
        if lead_to - (end + 8) >= 12:
            o.append(f'<line x1="{end + 8:.1f}" y1="{y:.1f}" x2="{lead_to:.1f}" y2="{y:.1f}" stroke="var(--t-sec)" stroke-width="1" stroke-dasharray="2,2" data-role="leader"/>')
        lh = size * 1.4
        ink = "var(--accent)" if hot else "var(--t-title)"
        if mark:   # the head said as the change (name, the start period, the size), one <text> marked data-cmp change on its fact
            segs, shown, w = mark
            inner = "".join(FX.entry(src, "tspan", None) if src else esc(t) for t, src in K.segs(segs, "end note change"))
            o.append(K.txt(B, f.nx, y + size * 0.35, size, ink, inner, w, weight=700, tag=f"end note {n['code']} head",
                           style=f' data-cmp="change" data-a="{esc(shown)}"') + "</g>")
            hl = 1
        else:
            # the head (name and change) on up to two lines, the sentence under it on up to four, each line its own text at its own y
            head, _, hl = K.words(B, n["head"], f"end note {n['code']} head", f.nx, y + size * 0.35, size, ink, weight=700,
                                  max_w=f.nw, line_h=lh, max_lines=2, per_line=True)
            o.append(head)
        txt, first, lines = K.words(B, n["text"], f"end note {n['code']}", f.nx, y + size * 0.35 + lh * hl, size, "var(--t-body)", max_w=f.nw, line_h=lh, max_lines=4, per_line=True)
        bottom = max(bottom, y + size * 0.35 + lh * (hl + lines - 1) + size * 0.25)
        o.append(K.cmp_mark(txt, K.cmp_of(n.get("cmp"), f"end note {n['code']}"), at=n["code"]))   # a sentence stating a multiple, at its row: marked for layer 1's check
    y = bottom
    for key, what, italic in (("omit", "omit", True), ("footnote", "footnote", True)):
        if d.get(key):
            y += size * 1.5
            o.append(K.cmp_mark(K.words(B, d[key], what, 8, y, size, "var(--t-sec)", italic=italic, max_w=W - 16)[0], K.cmp_of(d.get(f"{key}_cmp"), what)))
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:  # the final height: every text inside the picture
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


CHANGE_DOTS_LAYERS = dict(change_dots=(cl_change_dots, None))
CHANGE_DOTS_SVG = ["change_dots"]


def draw(h):
    f = Frame(h)
    inner = cl_change_dots(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "change_dots"), f.W, f.H
