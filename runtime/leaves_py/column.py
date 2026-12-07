"""The column page's leaf nodes (knobs.py RECIPES column): the big numbers, an html layer in the page's header, and one bar
per ranked place, an svg layer that is the page's picture; both over one frame (ColumnFrame). With a map panel (the hero's
leaves.bubbles) the hero is two columns in one panel: the map (MAP_W wide, the map leaves' shared frame) on the left, the
bars on the right of it (MAP_GAP after), each drawn where the panel places it. A column page prints from a
ledger only: every number is an entry (facts.entry), the bars' values the family hero.data.family (<family>.<code>), the
big numbers the facts hero.data names (hi, lo, gap, times), each name the request's label marked with its name row. Raw
row values drive the bars' lengths only. With the knob bars.measure change (a page with two ends, hero.data.t0 and year) each
bar is its place's change between the two years, a signed bar from 0, its value the family member with its unit."""
import html, math, os, re, sys, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facts as FX
import prod
from words import word, WORDS


PAGE_W, MAP_W, MAP_GAP = 1140, 560, 40  # the hero's width, the map panel's width beside the bars and the gap between them


class ColumnFrame:
    """What the column layers share: the ranked places (layer 1's order, kept as given) with their raw values at the year,
    the marked ones, and the panel's size: the page's width and the taller of the bars' rows and the map (`mv`, the map
    leaves' mapkit.View, when the page has one: the bars then start at x0 after it, bw wide). A place with no row at the
    year, or none above 0, refuses; a value below 0 is a bar left of the zero line (11-07: growth rates, net migration, a
    current account; published bars hang negatives from one zero line in the bars' own colour). With bars.measure change each value is the place's
    change from hero.data.t0 to the year (the later row less the earlier): a place with no row at either, or no place that
    changed, refuses.
    The page's main layer is its recipe's (run.MAIN): the bars, or a chart leaf of run.LEAF_LAYERS drawn across the page in
    the bars' place, which reads only hero.data's year (and table) for the unit and year line; its picture's size is the
    leaf's own, settled by sized once the leaf has drawn (a leaf settles its height while it draws). Such a page has no map
    panel (the map stands beside the bars)."""
    def __init__(f, c, h, mv=None, main="bars"):
        if FX.LEDGER is None: raise FX.Refused("column: the page prints from a ledger only")
        d = h["data"]; K = lambda k: prod.knob(h, "bars", k)
        f.c, f.h, f.d, f.main = c, h, d, main
        f.table = d.get("table") or next(iter(c.spec["tables"]))
        if main != "bars":
            if mv: raise FX.Refused(f"column: the map panel stands beside the bars; a {main} page has none")
            f.year, f.change, f.marks, f.mv, f.W, f.x0 = str(prod.need(d, "year")), False, set(), None, PAGE_W, 0
            f.focus, f.noted, f.map_h = set(), set(), 0  # the accent marks bars only: a main leaf's page has no focus
            f.bw = f.bh = f.H = None
            if d.get("threshold") is not None: raise FX.Refused(f"column: a threshold is drawn on the bars only; a {main} page has none")
            return
        by, year = prod.need(d, "by"), str(prod.need(d, "year"))
        f.change = K("measure") == "change"
        at = lambda t: {r[by]: float(r["OBS_VALUE"]) for r in c.T[f.table] if r["TIME_PERIOD"] == t and by in r}
        ends = [str(prod.need(d, "t0")), year] if f.change else [year]
        rows = {t: at(t) for t in ends}
        for t in ends:
            off = [k for k in d["ranked"] if k not in rows[t]]
            if off: raise FX.Refused(f"bars: no row at {t} for {', '.join(off)}")
        f.vals = [(k, rows[year][k] - rows[ends[0]][k] if f.change else rows[year][k]) for k in d["ranked"]]
        if f.change:
            if not f.vals or all(v == 0 for _, v in f.vals): raise FX.Refused("bars: no place changed between the two years")
        elif not f.vals or max(v for _, v in f.vals) <= 0:
            raise FX.Refused("bars: the values are not all 0 or more with one above 0")
        f.year, f.marks, f.size, f.rh = year, set(d.get("marks") or []), K("size"), K("row")
        f.focus, f.noted = set(focus(h)), set(noted(h))
        f.thr = threshold(d, f.vals, f.change) if d.get("threshold") is not None else None
        if f.thr:  # a threshold page: the members past the line are the accent (and bold), every other bar the page's grey
            f.focus, f.noted, f.marks = set(f.thr["above"]), set(), set(f.thr["above"])
        elif f.focus or f.noted:
            # a page with marked inks sets in the title ink and bold exactly the places those inks mark:
            # B6 (11-04): the q1 stand-in read the bold title-ink names of layer 1's marks (Sweden, Belgium) as the dark grey the
            # legend gives the notes, whose own place (Croatia) printed plain beside its dark bar
            f.marks = f.focus | f.noted
        off = sorted(f.focus - set(d["ranked"]))
        if off: raise FX.Refused(f"column: the accent names {', '.join(off)}, no place the page ranks")
        f.mv, f.W = mv, PAGE_W
        f.map_h = mv.H if mv else 0  # the map's svg height: the map's, or more when the bubbles' key stands under it (bubbles.cl_bubble_key)
        f.x0 = mv.W + MAP_GAP if mv else 0; f.bw = f.W - f.x0
        f.lw = max(prod.tw(prod.NAME(k), f.size) for k, _ in f.vals) + 12  # the names' column, right-aligned to the bars
        f.vw = max(prod.tw(FX.text(val_src(d, k, f.change)), f.size) for k, _ in f.vals) + 8  # room after the longest bar for its value
        f.top = K("top")
        f.bh = f.top + f.rh * len(f.vals) + 4
        f.extra = bar_extras(mean_ref(h, d, f.change), f)
        if f.extra: f.bh += f.size * EXTRA_ROOM  # the line under the bars the reference labels and the projection key stand on
        f.H = max(f.bh, mv.H if mv else 0)

    def sized(f, w, h):
        """The main leaf's picture size (its Frame's W and H): the panel's height, and the svg the page places it in; a
        picture wider than the page refuses."""
        if w > f.W: raise FX.Refused(f"column: the {f.main} picture is {w} px wide, the page {f.W}")
        f.bw, f.bh = w, h; f.H = h


def focus(h):
    """The page's focus, the one place its accent marks in the bars and on the map: the place the page's dek names, as layer 1
    gives it (hero.data.accent: the dek finding's subject); none when it gives none, as with the frame's dek, which names no
    place. The program's, never a model's: every other bar and circle takes the page's greys."""
    a = (h.get("data") or {}).get("accent")
    return [a] if isinstance(a, str) and a else []


def noted(h):
    """The other places the map's leader notes name (the extremes the program put a note at, hero.leaves.leader_notes) besides
    the focus, in their order: each keeps its note, its bar and circle in the dark grey NOTED, never the accent."""
    notes = ((h.get("leaves") or {}).get("leader_notes") or {}).get("notes") or []
    named = [n["name"] for n in notes if isinstance(n, dict) and isinstance(n.get("name"), str)]
    return [c for c in dict.fromkeys(named) if c not in focus(h)]


def val_src(d, code, change=False):
    """The ledger entry a bar's value prints: the family's member's bare number, under the unit line; a change with its own
    unit (percentage points of a share), which the unit line does not name."""
    return f"fact:{prod.need(d, 'family')}.{code}" + ("" if change else ".n")


def html_named(code):
    """A place's name in html, marked with its name row (as prod.named marks it in svg)."""
    return f'<span data-src="{html.escape(prod.name_src(code))}">{html.escape(prod.NAME(code))}</span>'


def cl_bars(f, occ):
    """The bars a page lays out itself: the change bars (bars.measure change, cl_change_bars). A level page's bars are laid
    out by the bars node and drawn from the core's placed geometry (cl_bars_placed, the column recipe's external bars);
    asked here, they refuse."""
    if not f.change: raise FX.Refused("bars: a level page's bars are drawn from their placed geometry only (cl_bars_placed)")
    return cl_change_bars(f)


def cl_bars_placed(f, occ, placed):
    """The bars where the core placed them (knobs.placed.bars: the external bars node's reply, every number checked by the
    core, B0-B7): one item per ranked place in the core's order, its bar (mark x, y, w, h) and its texts (in the core's
    order: the name, then the value, each at its x, y). Printed in cl_bars's own words, number for number: the axis at the
    bars' left edge, the name before the bar and the value after it, a marked place's in bold, the focus's bar in the
    accent and a noted one's in the dark grey; the name is the place's (prod.named), the value the ledger entry the core
    names (its src, through FX.entry). Nothing is laid out here; an item with no bar or with other texts refuses."""
    items = placed.get("items") if isinstance(placed, dict) else None
    if not items: raise FX.Refused("bars: the placed geometry holds no item")
    o = []; f.bar_ends = {}
    for i, it in enumerate(items):
        m, texts = it.get("mark") or {}, it.get("texts") or []
        if not all(isinstance(m.get(k), (int, float)) for k in ("x", "y", "w", "h")):
            raise FX.Refused(f"bars: placed item {i} has no bar x, y, w, h")
        if [t.get("name") for t in texts] != ["label", "value_text"] or not isinstance(texts[1].get("src"), str):
            raise FX.Refused(f"bars: placed item {i} has not the name and the value (with its src) as its texts")
        if i == 0:  # the axis at the zero line (the core's placed axis when it gives one): a bar of 0 or more starts there, a bar
            # below 0 ends there (bars_node)
            ax = (placed.get("axis") or {}).get("x")
            z = ax if isinstance(ax, (int, float)) else zero_x(f, items)
            o.append(f'<line x1="{z:.1f}" x2="{z:.1f}" y1="{f.top}" y2="{f.top + f.rh * len(items)}" stroke="var(--t-sec)" stroke-width="0.8"/>')
            axis_room(f, occ, z, len(items))
        k, (lab, val) = it.get("code"), texts
        hi = k in f.marks
        end = ' text-anchor="end"' if val.get("anchor") == "end" else ""  # a bar below 0: its value left of its end, as placed
        ink, weight = ("var(--t-title)", 700) if hi else ("var(--t-body)", 400)
        row_room(f, occ, k, lab, m, val, bool(end))
        o.append(f'<text x="{lab["x"]:.1f}" y="{lab["y"]:.1f}" text-anchor="end" dominant-baseline="middle" font-size="{f.size}" fill="{ink}" font-weight="{weight}">{prod.named(k)}</text>'
                 f'<rect x="{m["x"]:.1f}" y="{m["y"]:.1f}" width="{m["w"]:.1f}" height="{m["h"]}" fill="{FOCUS if k in f.focus else NOTED if k in f.noted else "var(--bar)"}" data-code="{html.escape(str(k))}"/>'
                 f'<text x="{val["x"]:.1f}" y="{val["y"]:.1f}"{end} dominant-baseline="middle" font-size="{f.size}" fill="{ink if hi else "var(--t-sec)"}" font-weight="{weight}">{FX.entry(val["src"], "tspan", None)}</text>')
    if getattr(f, "extra", None) or placed.get("refs"): o.append(cl_bar_extras(f, occ, items, z, placed.get("refs") or []))
    return "".join(o)


def zero_x(f, items):
    """The zero line's x in placed bars: the left edge of a bar whose value is 0 or more (on values of 0 or more, the bars'
    left edge, as before), else the right edge of the first bar (every value below 0)."""
    val = dict(f.vals)
    for it in items:
        if val.get(it.get("code"), 0) >= 0: return it["mark"]["x"]
    m = items[0]["mark"]; return m["x"] + m["w"]


def axis_room(f, occ, z, n):
    """No map beside the bars (f.mv None): the notes stand in the bars' picture (run.bar_notes), off the zero line too (bake's
    line check), which this claims in the occupancy table."""
    if getattr(f, "mv", False) is None:
        y1 = f.top + f.rh * n; steps = max(2, math.ceil((y1 - f.top) / 4))
        occ.add_line([(z, f.top + (y1 - f.top) * j / steps) for j in range(steps + 1)], "bars", "axis")


def row_room(f, occ, k, lab, m, val, end):
    """No map beside the bars (f.mv None): one row's name, bar and printed value claimed in the occupancy table, so the notes
    stand off every one of them (run.bar_notes), and the row's end (f.bar_ends) the note's leader points at: just past the
    outer end of the printed value, on the side the value stands (end: anchored at its end, left of a bar below 0), inside
    the picture (the longest bar's value ends at its edge: the point then stands in the value's own box, which the note's
    leader may end in) and off the row's name (11-22: a fall's value printed up to its name, its point then stands in the
    value's box too, its dot clear of the name)."""
    if getattr(f, "mv", False) is not None: return
    nw, vw = prod.tw(prod.NAME(k), f.size), prod.tw(FX.text(val["src"]), f.size) * 1.06 + 2
    half = f.size * 0.6
    occ.add((lab["x"] - nw - 1, lab["y"] - half, lab["x"] + 1, lab["y"] + half), "bars")
    occ.add((m["x"], m["y"], m["x"] + m["w"], m["y"] + m["h"]), "bars")
    vx = (val["x"] - vw, val["x"]) if end else (val["x"], val["x"] + vw)
    occ.add((vx[0], val["y"] - half, vx[1], val["y"] + half), "bars")
    if not end and vx[1] + 5 > f.x0 + f.bw - 1:  # the longest bar: its value's box ends at the picture's edge, and a point out there
        # stands in empty space, off the chart; the leader points at the number itself, from under its middle (the box's bottom edge)
        f.bar_ends[k] = ((vx[0] + prod.tw(FX.text(val["src"]), f.size) / 2), val["y"] + half)
        return
    f.bar_ends[k] = (max(vx[0] - 5, 1, lab["x"] + 5) if end else vx[1] + 5, val["y"])


def cl_change_bars_placed(f, occ, placed):
    """The change bars where the core placed them (knobs.placed.bars: the external bars node's reply, every number checked by
    the core, K2 and K11): the zero line at the core's axis, one item per ranked place in the core's order, its bar (mark x,
    y, w, h) and its texts (the name, then the value with its src, each at its x, y with its anchor). Printed in
    cl_change_bars's own words, number for number; the colours by the place and its change's sign as there. With no map
    (11-22: the change recipe draws none) each row is claimed and its value's outer end kept for the notes, as cl_bars_placed
    does (row_room): a rise's at the right of its value, a fall's at the left."""
    items = placed.get("items") if isinstance(placed, dict) else None
    if not items or not isinstance((placed.get("axis") or {}).get("x"), (int, float)): raise FX.Refused("bars: the placed geometry holds no item or no axis")
    vals = dict(f.vals)
    if [it.get("code") for it in items] != [k for k, _ in f.vals]: raise FX.Refused("bars: the placed items are not the ranked places")
    z = placed["axis"]["x"]; f.bar_ends = {}
    o = [f'<line x1="{z:.1f}" x2="{z:.1f}" y1="{f.top}" y2="{f.top + f.rh * len(items)}" stroke="var(--t-sec)" stroke-width="0.8"/>']
    axis_room(f, occ, z, len(items))
    for i, it in enumerate(items):
        m, texts = it.get("mark") or {}, it.get("texts") or []
        if not all(isinstance(m.get(k), (int, float)) for k in ("x", "y", "w", "h")):
            raise FX.Refused(f"bars: placed item {i} has no bar x, y, w, h")
        if [t.get("name") for t in texts] != ["label", "value_text"] or not isinstance(texts[1].get("src"), str):
            raise FX.Refused(f"bars: placed item {i} has not the name and the value (with its src) as its texts")
        k, (lab, val), v = it["code"], texts, vals[it["code"]]
        row_room(f, occ, k, lab, m, val, val.get("anchor") == "end")
        hi_ = k in f.marks
        ink, weight = ("var(--t-title)", 700) if hi_ else ("var(--t-body)", 400)
        o.append(f'<text x="{lab["x"]:.1f}" y="{lab["y"]:.1f}" text-anchor="end" dominant-baseline="middle" font-size="{f.size}" fill="{ink}" font-weight="{weight}">{prod.named(k)}</text>'
                 f'<rect x="{m["x"]:.1f}" y="{m["y"]:.1f}" width="{m["w"]:.1f}" height="{m["h"]}" fill="{FOCUS if k in f.focus else NOTED if k in f.noted else RISE if v > 0 else FALL if v < 0 else "var(--bar)"}" data-code="{html.escape(str(k))}"/>'
                 f'<text x="{val["x"]:.1f}" y="{val["y"]:.1f}" text-anchor="{val["anchor"]}" dominant-baseline="middle" font-size="{f.size}" fill="{ink if hi_ else "var(--t-sec)"}" font-weight="{weight}">{FX.entry(val["src"], "tspan", None)}</text>')
    if getattr(f, "extra", None) or placed.get("refs"): o.append(cl_bar_extras(f, occ, items, z, placed.get("refs") or []))
    return "".join(o)


# A threshold question (hero.data.threshold, set by layer 1 from the question; absent on every other page): the line the
# members are held against and the head that counts them. The page invents no number: the threshold, N (members past it) and M
# (members with data) are layer 1's facts, read from the ledger; the bars only decide which bar is past the line by comparing the
# data values with the threshold, and the count that comparison gives must be the ledger's N, or the page refuses.
#   hero.data.threshold: {"thr": fact key of the request constant, "op": "gt"|"ge"|"lt"|"le", "n": fact key of N,
#                         "m": fact key of M (required with "missing"), "missing": [place codes asked and without data]?}
# The threshold prints as layer 1's entries give it (fact:<thr>, fact:<thr>.n: the form the question writes, verified by layer 1);
# fact:<thr>.v is the same number in plain digits, which only places the line.
THR_OPS = {"gt": lambda v, t: v > t, "ge": lambda v, t: v >= t, "lt": lambda v, t: v < t, "le": lambda v, t: v <= t}


def _whole(src, what):
    """A ledger entry's bare number as a whole number (a count layer 1 gives); anything else refuses."""
    t = FX.text(src)
    try: v = float(t.replace(",", ""))
    except ValueError: raise FX.Refused(f"column: the {what} entry {t!r} ({src}) is no number")
    if v != int(v) or v < 0: raise FX.Refused(f"column: the {what} entry {t!r} ({src}) is no count")
    return int(v)


def threshold(d, vals, change):
    """The threshold the page holds its bars against, read and checked: {"value", "op", "src" (the line's printed number),
    "text_src" (the number with its unit), "n_src", "m_src", "missing", "above": the codes past the line}. A change page, a
    key that is not a fact the ledger has, an op outside THR_OPS, a missing member the labels do not name, a missing member
    with no M, an N that differs from the bars' own count, or an M that differs from the bars drawn refuses."""
    t = d["threshold"]
    if change: raise FX.Refused("column: a threshold is drawn on level bars only")
    if not isinstance(t, dict) or not all(isinstance(t.get(k), str) and t.get(k) for k in ("thr", "op", "n")):
        raise FX.Refused(f"column: threshold is {t!r}; it names the facts thr, op and n")
    if t["op"] not in THR_OPS: raise FX.Refused(f"column: the threshold op {t['op']!r} is none of {', '.join(THR_OPS)}")
    missing = t.get("missing") or []
    if not isinstance(missing, list) or not all(isinstance(k, str) for k in missing): raise FX.Refused("column: threshold.missing is not a list of place codes")
    src = f"fact:{t['thr']}.n"  # the number as the question writes it: what the line's label prints
    plain = FX.text(f"fact:{t['thr']}.v")  # the same number for the geometry: digits and one point, no separator or word
    if not re.fullmatch(r"\d+(\.\d+)?", plain): raise FX.Refused(f"column: the threshold's plain number {plain!r} (fact:{t['thr']}.v) is not digits with at most one point")
    value = float(plain)
    above = [k for k, v in vals if THR_OPS[t["op"]](v, value)]
    n = _whole(f"fact:{t['n']}.n", "threshold count")
    if n != len(above): raise FX.Refused(f"column: the ledger counts {n} past the threshold, the bars' data {len(above)}")
    out = dict(value=value, op=t["op"], src=src, text_src=f"fact:{t['thr']}", n_src=f"fact:{t['n']}.n", m_src=None, missing=missing, above=above)
    if missing:
        if not isinstance(t.get("m"), str) or not t["m"]: raise FX.Refused("column: members with no data are named and the threshold gives no m (their count)")
        out["m_src"] = f"fact:{t['m']}.n"
        if _whole(out["m_src"], "members with data") != len(vals): raise FX.Refused(f"column: the ledger counts {_whole(out['m_src'], 'members with data')} with data, the bars draw {len(vals)}")
        off = [k for k in missing if k not in prod.NAMES]
        if off: raise FX.Refused(f"column: the members with no data {', '.join(off)} have no name in the request's labels")
    return out


def thr_head(f):
    """The head of a threshold page, over the unit line: how many members are past the threshold (every number a ledger
    entry), led by the members with data when some are not drawn, and under it the members with no data, named."""
    t, ent = f.thr, lambda src: FX.entry(src, "span", None)
    kw = dict(n=ent(t["n_src"]), op=word("column.thr_op." + t["op"]), thr=ent(t["text_src"]))
    head = word("column.thr_head.part", m=ent(t["m_src"]), **kw) if t["missing"] else word("column.thr_head", **kw)
    o = f'<div class="thr-head" style="font:700 18px/26px var(--sans);color:var(--t-title);margin:0 0 4px">{head}</div>'
    if t["missing"]:
        names = word("column.thr_missing_join").join(html_named(k) for k in t["missing"])
        o += f'<div class="thr-missing" style="font:400 13px/20px var(--sans);color:var(--t-sec);margin:0 0 6px">{word("column.thr_missing", names=names)}</div>'
    return o


# Optional marks over the placed bars (both off unless hero.data names them; a page without them is drawn byte for byte as
# before): reference lines across the bars at values the ledger gives (hero.data.refs, at most MAX_REFS: a reference
# such as the drawn places' mean, a target), each labelled under the bars with its words and its entry; and a short projection
# tick across a row's bar at a value the ledger gives that row (hero.data.proj), with one key under the bars. A reference
# line and its label stand where the core placed them (knobs.placed.bars.refs: the registry's refs, the bars node's reply,
# the line on the bars' own scale, the label checked against every other text; src/next_tree.rs), each one hero.data names;
# the ticks at the bars' own scale (a placed bar's width over its value). The entries are printed (a reference's) or only placed
# (a tick's, marked on the tick with its src); the words come with the request as segs (wbkit.segs).
#   hero.data.refs: [{"src": ledger src (a bare number), "label": segs, "scale": number? (1), "solid": bool?}]
#   hero.data.proj: {"of": {code: ledger src (a bare number)}, "label": segs, "scale": number? (1)}
MAX_REFS, EXTRA_ROOM = 2, 2.0  # the reference lines at most; the room under the bars for their labels, in label sizes


def _num(src, scale, what):
    """A ledger entry's bare number over its scale (as line.py reads a tick); an entry that is no number refuses."""
    if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise FX.Refused(f"bars: the {what} scale {scale!r} is no number above 0")
    t = FX.text(src)
    try: return float(t.replace(",", "")) / scale
    except ValueError: raise FX.Refused(f"bars: the {what} entry {t!r} ({src}) is no bare number")


MEAN_WORDS = ("column.note.x_mean", "column.note.mean_x", "column.note.vs_mean", "column.note.vs_mean_low", "column.note.vs_mean_after")
MEAN_SRC = "fact:mean.n"   # the drawn places' simple mean the column notes that name it read (node-bindings.json, column candidates: mean)


def mean_ref(h, d, change):
    """B2 (11-28, q6 stand-in): a level page whose leader notes set a place against the mean of the places drawn (a word of
    MEAN_WORDS) names that mean in hero.data as a dashed reference line labelled column.ref.mean (the ledger's MEAN_SRC), so
    the mean a note names stands on the bars; the core places it (the bars' registry refs: mean, which the page declares
    only with such a note) and cl_bar_extras draws it there. A page that names refs itself, a change page, or a ledger
    without the mean, as before."""
    if change or d.get("refs") is not None or FX.LEDGER is None or MEAN_SRC not in FX.LEDGER: return d
    notes = ((h.get("leaves") or {}).get("leader_notes") or {}).get("notes") or []
    said = any(isinstance(s, dict) and s.get("word") in MEAN_WORDS for n in notes if isinstance(n, dict) for s in (n.get("text") or []))
    return {**d, "refs": [{"src": MEAN_SRC, "label": [{"word": "column.ref.mean"}]}]} if said else d


def bar_extras(d, f):
    """The reference lines and projection ticks hero.data names, read and checked ({"refs": [(value, src, label, solid, soft)],
    "proj": ({code: (value, src)}, label)}), or None when it names neither (the bars as before)."""
    refs, proj, thr = d.get("refs"), d.get("proj"), getattr(f, "thr", None)
    if refs is None and proj is None and not thr: return None
    import wbkit  # the segs reader (a leaf module; imported here, so a page without the marks imports nothing new)
    out = {"refs": [], "proj": None}
    if thr and refs is not None and not (isinstance(refs, list) and len(refs) + 1 <= MAX_REFS):
        raise FX.Refused(f"bars: refs is {refs!r}; with a threshold line, at most {MAX_REFS - 1} more reference lines")
    if refs is not None:
        if not isinstance(refs, list) or not 1 <= len(refs) <= MAX_REFS: raise FX.Refused(f"bars: refs is {refs!r}; one to {MAX_REFS} reference lines")
        for i, r in enumerate(refs):
            if not isinstance(r, dict) or not isinstance(r.get("src"), str): raise FX.Refused(f"bars: reference {i + 1} names no ledger entry")
            wbkit.segs(r.get("label"), f"reference {i + 1} label")
            out["refs"].append((_num(r["src"], r.get("scale", 1), f"reference {i + 1}"), r["src"], r["label"], bool(r.get("solid")), False))
    if thr:  # the threshold's line after them, as the core's registry orders its refs (the mean's, then the threshold's): solid,
        # labelled with its words and its entry; one off the bars' span is left undrawn (soft, on_span)
        out["refs"].append((thr["value"], thr["src"], [{"word": "column.thr_line"}], True, True))
    if proj is not None:
        of = proj.get("of") if isinstance(proj, dict) else None
        if not isinstance(of, dict) or not of: raise FX.Refused("bars: proj names no row's projection (proj.of {code: ledger src})")
        off = sorted(set(of) - set(d.get("ranked") or []))
        if off: raise FX.Refused(f"bars: proj names {off}, no place the page ranks")
        wbkit.segs(proj.get("label"), "projection key")
        out["proj"] = ({k: (_num(s, proj.get("scale", 1), f"projection of {k}"), s) for k, s in of.items()}, proj["label"])
    return out


def on_span(refs, vals):
    """The reference lines the core places (bar_extras' refs, in order): a soft one (the threshold's) whose value lies off the
    bars' span (below the lower of 0 and the lowest value, or above the higher of 0 and the highest) is left out, as the core
    leaves out a registry ref marked omit_off_span (src/next_tree.rs); every other line stays, and one off the span refuses
    when it is drawn."""
    vs = [v for _, v in vals]
    lo, hi = min([0.0] + vs), max([0.0] + vs)
    return [r for r in refs if not r[4] or lo <= r[0] <= hi]


def cl_bar_extras(f, occ, items, z, placed_refs):
    """The reference lines and the projection ticks over the placed bars (bar_extras), and their labels on the line under
    the bars. A reference line and its label stand where the core placed them (placed_refs: knobs.placed.bars.refs, one per
    line hero.data names, in its order, the label's src the line's words and entry as hero.data names them; any other
    count or src refuses): the line from the first row's top to the last row's bottom, broken wherever a name or a value
    stands across it (no text on a line), each piece tagged data-line="ref-<the line's place in placed_refs>" (the drawn
    check reads them back); its label (its words, then its entry) at its placed x, y and anchor. A tick stands where its
    value lies on the bars' scale (z the zero line, a placed bar's width over its value the px per unit) and spans its row's
    bar, tagged data-line="proj-<its row's code>"; one that would fall on its row's name or value refuses (the value stands
    where the core placed it: it is not moved). The key (a tick and its words) ends at the picture's right edge. A tick off the bars' span, or two labels over each other,
    refuses. With no map beside the bars every line, tick and label is claimed in the occupancy table, so the notes keep
    off them. No line carries data-src or data-ref: a line holds no text, and the browser writes a self-closed one back as an
    open element, whose empty text the page check would read as a ledger entry or a table id it does not print; the number
    is printed only in the label."""
    import wbkit
    ex, size, n = f.extra or {"refs": [], "proj": None}, f.size, len(items)
    for _, src, _l, _s, soft in ex["refs"]:
        if soft: FX.text(src)  # a threshold without its ledger entry refuses here, never as a line left undrawn
    refs = on_span(ex["refs"], f.vals)
    if len(placed_refs) != len(refs):
        raise FX.Refused(f"bars: hero.data names {len(refs)} reference lines and the core placed {len(placed_refs)}")
    vals = dict(f.vals)
    unit = next((it["mark"]["w"] / abs(vals[it["code"]]) for it in items if vals.get(it["code"])), None)
    if not unit: raise FX.Refused("bars: no bar has a value off 0 to scale the reference lines by")
    left, right = f.x0 + f.lw, f.x0 + f.bw - 1

    def at(v, what):
        x = z + v * unit
        if not left <= x <= right: raise FX.Refused(f"bars: the {what} lies off the bars' span")
        return x
    half = size * 0.6
    boxes = []  # (x0, y0, x1, y1, code) of every name and value the bars print
    for it in items:
        lab, val = it["texts"]
        nw, vw = prod.tw(prod.NAME(it["code"]), size), prod.tw(FX.text(val["src"]), size) * 1.06 + 2
        boxes.append((lab["x"] - nw - 1, lab["y"] - half, lab["x"] + 1, lab["y"] + half, it["code"]))
        vx = (val["x"] - vw, val["x"]) if val.get("anchor") == "end" else (val["x"], val["x"] + vw)
        boxes.append((vx[0], val["y"] - half, vx[1], val["y"] + half, it["code"]))
    free = getattr(f, "mv", False) is None
    o = []
    B = wbkit.Boxes(f.x0 + f.bw, f.bh)
    base = f.top + f.rh * n + size * 1.3  # the projection key's baseline, on the line under the bars
    for i, (pr, (_, src, label, solid, _soft)) in enumerate(zip(placed_refs, refs)):
        segs = list(label) + [{"w": " "}, {"src": src}]
        m, texts = (pr.get("mark") or {}) if isinstance(pr, dict) else {}, (pr.get("texts") or []) if isinstance(pr, dict) else []
        if not all(isinstance(m.get(k), (int, float)) for k in ("x1", "y1", "x2", "y2")) or len(texts) != 1 or texts[0].get("src") != segs \
                or not all(isinstance(texts[0].get(k), (int, float)) for k in ("x", "y")) or texts[0].get("anchor") not in ("start", "middle", "end"):
            raise FX.Refused(f"bars: placed reference {i + 1} is not the line hero.data names ({src}) with its one label")
        x, y0, y1 = m["x1"], min(m["y1"], m["y2"]), max(m["y1"], m["y2"])
        if not left <= x <= right: raise FX.Refused(f"bars: the reference {i + 1} ({FX.text(src)}) lies off the bars' span")
        cuts = sorted((b[1] - 2, b[3] + 2) for b in boxes if b[0] - 2 <= x <= b[2] + 2)
        ys, a = [], y0
        for c0, c1 in cuts:
            if c0 > a: ys.append((a, c0))
            a = max(a, c1)
        if y1 > a: ys.append((a, y1))
        dash = "" if solid else ' stroke-dasharray="4 3"'
        drawn = False
        for a, b in ys:
            if b - a < 2: continue
            drawn = True
            o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{a:.1f}" y2="{b:.1f}" stroke="var(--t-title)" stroke-width="{1.8 if solid else 1.2}"{dash} data-line="ref-{i}" data-role="ref"/>')
            if free: occ.add_line([(x, a + (b - a) * j / max(2, math.ceil((b - a) / 4))) for j in range(max(2, math.ceil((b - a) / 4)) + 1)], "bars", f"ref{i + 1}")
        if not drawn: raise FX.Refused(f"bars: reference {i + 1} ({FX.text(src)}) has no piece clear of the names and values")
        t = texts[0]
        o.append(_shifted(wbkit.words(B, segs, f"reference {i + 1} label", t["x"], t["y"], size, "var(--t-title)", anchor=t["anchor"],
                                      weight=700 if solid else 400)[0], B, f.x0, occ if free else None))
    if ex["proj"]:
        of, label = ex["proj"]
        for it in items:
            if it["code"] not in of: continue
            v, src = of[it["code"]]
            x, m = at(v, f"projection of {it['code']} ({FX.text(src)})"), it["mark"]
            hit = [b for b in boxes if b[4] == it["code"] and b[0] - 2 <= x <= b[2] + 2]
            if hit: raise FX.Refused(f"bars: the projection of {it['code']} ({FX.text(src)}) falls on its row's name or value, which stand where the core placed them")
            o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{m["y"] - 3:.1f}" y2="{m["y"] + m["h"] + 3:.1f}" stroke="var(--t-title)" stroke-width="2.4" data-line="proj-{html.escape(it["code"])}" data-code="{html.escape(it["code"])}"/>')
            if free: occ.add_line([(x, m["y"] - 3 + (m["h"] + 6) * j / 4) for j in range(5)], "bars", f"proj {it['code']}")
        w = prod.tw(wbkit.plain(label, "projection key"), size)
        kx = f.x0 + f.bw - 2 - w
        o.append(_shifted(wbkit.words(B, label, "projection key", kx, base, size, "var(--t-sec)")[0], B, f.x0, occ if free else None))
        o.append(f'<line x1="{kx - 8:.1f}" x2="{kx - 8:.1f}" y1="{base - size * 0.85:.1f}" y2="{base + size * 0.2:.1f}" stroke="var(--t-title)" stroke-width="2.4" data-role="legend"/>')
        B.add(kx - 10, base - size * 0.85, kx - 6, base + size * 0.2, "projection key tick")
    return "".join(o)


def _shifted(svg, B, x0, occ):
    """A label wbkit.words drew (its box the last in B): inside the bars' picture (which starts at x0) and, with no map, claimed in
    the occupancy table."""
    b = B.b[-1][0]
    if b[0] < x0 - 0.5: raise FX.Refused(f"bars: {B.b[-1][1]} leaves the bars' picture")
    if occ is not None: occ.add(b, "bars")
    return svg


# A bar of the page's focus (focus): the accent, which marks nothing else on the page; its label names it. A
# bar of another place the notes name (noted): a dark grey of the page's, darker than any other bar's. A change bar out of
# both by its sign, two of the page's greys: a rise the darker, a fall the bars' own; no change, the bar's.
FOCUS, NOTED = "var(--accent)", "var(--t-body)"
RISE, FALL = "var(--accent2)", "var(--bar)"


def cl_change_bars(f):
    """One signed bar per ranked place in layer 1's order (by its change, the largest rise first): from a zero line, a rise
    to the right in the rise colour, a fall to the left in the fall colour (a bar of the page's focus in the accent, one the
    notes name besides it in the dark grey, either way),
    each bar's length its change on one scale; the name before the bars, the value past each bar's end (on its side of the zero
    line); a marked place's name and value in bold. The scale leaves room for a value on each side a bar runs to."""
    o, lo, hi = [], min(0.0, min(v for _, v in f.vals)), max(0.0, max(v for _, v in f.vals))
    neg, pos = (f.vw if lo < 0 else 0), (f.vw if hi > 0 else 0)
    left, lw = f.x0 + f.lw + neg, f.x0 + f.lw
    bw = f.bw - f.lw - neg - pos
    z = left + -lo / (hi - lo) * bw
    o.append(f'<line x1="{z:.1f}" x2="{z:.1f}" y1="{f.top}" y2="{f.top + f.rh * len(f.vals)}" stroke="var(--t-sec)" stroke-width="0.8"/>')
    for i, (k, v) in enumerate(f.vals):
        y, w, hi_ = f.top + i * f.rh, abs(v) / (hi - lo) * bw, k in f.marks
        ink, weight = ("var(--t-title)", 700) if hi_ else ("var(--t-body)", 400)
        mid, x = y + f.rh / 2, z if v >= 0 else z - w
        tx, anchor = (z + w + 6, "start") if v >= 0 else (z - w - 6, "end")
        o.append(f'<text x="{lw - 8:.1f}" y="{mid:.1f}" text-anchor="end" dominant-baseline="middle" font-size="{f.size}" fill="{ink}" font-weight="{weight}">{prod.named(k)}</text>'
                 f'<rect x="{x:.1f}" y="{y + 3:.1f}" width="{w:.1f}" height="{f.rh - 6}" fill="{FOCUS if k in f.focus else NOTED if k in f.noted else RISE if v > 0 else FALL if v < 0 else "var(--bar)"}" data-code="{html.escape(str(k))}"/>'
                 f'<text x="{tx:.1f}" y="{mid:.1f}" text-anchor="{anchor}" dominant-baseline="middle" font-size="{f.size}" fill="{ink if hi_ else "var(--t-sec)"}" font-weight="{weight}">{FX.entry(val_src(f.d, k, True), "tspan", None)}</text>')
    return "".join(o)


prod.KNOBS["bars"] = dict(row=(24, (16, 40, 1), "row height of one bar"), size=(14, (9, 18, 0.5), "font size of the names and values (14: the page's text floor, 11-30)"),
                          top=(6, (0, 40, 1), "space above the first bar"),
                          measure=("level", ("level", "change"), "what a bar is: the place's level at the year, or its change from t0"))


prod.KNOBS["bignums"] = dict(size=(36, (28, 64, 2), "number size in px"), label_lines=(2, (1, 3, 1), "lines a label may take; more refuses"),
                             align=("left", ("left", "center"), "alignment of the numbers"),
                             min=(22, (14, 40, 2), "smallest number size a cell may shrink to before its unit wraps"),
                             width=(560, (240, 1140, 10), "width of the big numbers' box beside the title (a story page spans its page)"),
                             cols=(2, (1, 3, 1), "cells in a row"),
                             accent_n=(1, (0, 3, 1), "how many of the numbers, from the first, are in the accent; the others are in ink (one focal point)"))
BN_PAD, BN_GAP = 22, 24  # the box's left padding (after its rule) and the gap between two cells, as CSS sets them


def trend(c, key):
    """The word ending for the change fact key, picked by the program from its sign, never by the request: ".fall" below 0,
    ".rise" above it, ".flat" when it prints as 0 (0, -0.0, or a change its ledger entry rounds to 0). A value that is no
    finite number refuses."""
    v = c.F[key]["v"]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")): raise FX.Refused(f"{key}: the change {v!r} is no number")
    shown = FX.text(f"fact:{key}.n") if FX.LEDGER is not None else str(v)
    if v == 0 or not any(unicodedata.digit(ch, 0) for ch in shown): return ".flat"  # every digit it prints is a 0, in any script
    return ".fall" if v < 0 else ".rise"


def bignum_cells(f):
    """The (fact key, label html) cells: hero.data.bignums when the request gives it (1-6 items {fact, label}), else the column page's
    four (hi, lo, gap, times). A label is words only: {"word": key, ...fills} from the word table, each fill a place's code
    ("name", printed with its name row) or a ledger entry ({"src": ...}, printed marked); any other fill, a plain string or a
    label with a digit refuses (a number prints from its fact entry only). A fall or rise word is the program's: "by_sign"
    names the item's own fact and picks the ending (trend); a key that already ends in one refuses."""
    d, c = f.d, f.c
    place = lambda k: c.spec["facts"][d[k]]["filter"][d["by"]]
    items = d.get("bignums")
    if items is None:
        return [(d["hi"], word("column.hi", name=html_named(place("hi")))), (d["lo"], word("column.lo", name=html_named(place("lo")))),
                (d["gap"], word("column.gap")), (d["times"], word("column.times"))]
    if not isinstance(items, list) or not 1 <= len(items) <= 6: raise FX.Refused(f"bignums: {len(items) if isinstance(items, list) else items!r} items; 1 to 6 are drawn")
    out = []
    for i, it in enumerate(items):
        lab = it.get("label")
        if not isinstance(lab, dict) or "word" not in lab: raise FX.Refused(f"bignums: item {i} label is not a word-table key")
        if it.get("fact") not in c.F: raise FX.Refused(f"bignums: item {i} names no fact the page has")
        key = lab["word"]
        if re.search(r"\.(fall|rise|flat)$", key): raise FX.Refused(f"bignums: item {i} names its own fall or rise word {key}; by_sign picks it")
        if "by_sign" in lab:  # the word for a fall or a rise, by the sign of the item's own fact (a change prints without one)
            if lab["by_sign"] != it["fact"]: raise FX.Refused(f"bignums: item {i} signs by {lab['by_sign']!r}, not its own fact {it['fact']}")
            key += trend(c, it["fact"])
        fills = {}
        for k, v in lab.items():
            if k in ("word", "by_sign"): continue
            if k == "name" and isinstance(v, str) and v in prod.NAMES: fills[k] = html_named(v)
            elif isinstance(v, dict) and list(v) == ["src"] and isinstance(v["src"], str): fills[k] = FX.entry(v["src"], "span", None)
            else: raise FX.Refused(f"bignums: item {i} fills {k} with neither a place the request names nor a ledger entry")
        text = word(key, **fills)
        if FX.digit(re.sub(r"<(\w+)[^>]*data-src[^>]*>[^<]*</\1>|<[^>]+>", "", text)): raise FX.Refused(f"bignums: item {i} label holds a digit")
        out.append((it["fact"], text))
    return out


def bignum_fit(text, cell, K):
    """The size a big number prints at in a cell `cell` px wide: the knob's size, stepped down to its min until the text fits
    (prod.tw); still too wide at the min, its unit wraps under the number (each part after a space must fit then), and a part
    too wide even so refuses. Returns (size, wraps)."""
    size = K("size")
    while size > K("min") and prod.tw(text, size) > cell: size -= 2
    if prod.tw(text, size) <= cell: return size, False
    wide = max(text.split(), key=lambda p: prod.tw(p, size))
    if prod.tw(wide, size) > cell: raise FX.Refused(f"bignums: {text!r} does not fit a {cell:.0f} px cell at {size} px, its unit wrapped")
    return size, True


def times_word(c, k):
    """The words after a big number that is a ratio (its fact's op times) printed with no unit of its own: the word table's times
    word ("N times", as the notes say it); nothing after any other number."""
    q = (c.spec.get("facts") or {}).get(k)
    if not isinstance(q, dict) or q.get("op") != "times" or "fmt" not in q or FX.unit(c.spec, q).strip(): return ""
    return html.escape(word("story.times"))


def cl_bignums(f, occ):
    """The big numbers beside the title: each a fact the request names (hero.data.bignums, else hi, lo, gap, times), printed from its
    ledger entry, in a box `width` px wide with `cols` cells a row; each number at the largest size up to `size` that keeps it in its
    cell (bignum_fit), so none runs past the page. The size, the label lines and the alignment are knobs."""
    c, K = f.c, lambda k: prod.knob(f.h, "bignums", k)
    cells = bignum_cells(f)
    off = [k for k, lab in cells if len(re.sub(r"<[^>]+>", "", lab)) > K("label_lines") * 22]
    if off: raise FX.Refused(f"bignums: the label of {off[0]} is longer than {K('label_lines')} lines")
    cols = min(K("cols"), len(cells)); cell = (K("width") - BN_PAD - (cols - 1) * BN_GAP) / cols
    st = f' style="width:{K("width")}px;grid-template-columns:repeat({cols},1fr);text-align:{K("align")}"'
    out = []
    # the story's header (unit_to_label; the column page keeps each number's unit after it): a number whose unit is words prints
    # alone. When every such number has one unit, the unit stands once on a line over the numbers (the word table's unit line);
    # numbers of two units each keep theirs in brackets on the label under them (when the label has room). A ratio or a
    # percent is no such number and keeps its own mark.
    def words_unit(k):
        u = FX.unit(c.spec, c.F[k]).strip() if k in c.F and "fmt" in c.F[k] else ""
        return u if getattr(f, "unit_to_label", False) and FX.long_unit(u) and not FX.digit(u) else ""
    units = {k: words_unit(k) for k, _ in cells}
    one = {u for u in units.values() if u}
    one = one.pop() if len(one) == 1 else None
    head = f'<div class="bnu" style="font:400 12px/17px var(--sans);color:var(--t-sec);margin-bottom:6px">{html.escape(word("unit.line", v=one), quote=False)}</div>' if one else ""
    for n, (k, lab) in enumerate(cells):
        unit_lab = html.escape(word("paren", v=units[k]), quote=False) if units[k] and not one else ""
        if unit_lab and len(re.sub(r"<[^>]+>", "", lab + unit_lab)) > K("label_lines") * 22: unit_lab = ""
        v = c.t("{" + k + (".n" if unit_lab or (one and units[k]) else "") + "}") + times_word(c, k); lab += unit_lab
        size, wraps = bignum_fit(html.unescape(re.sub(r"<[^>]+>", "", v)), cell, K)
        out.append(f'<div class="bn"{" data-hot" if n < K("accent_n") else ""}><div class="bv" style="font-size:{size}px;line-height:1.2{";white-space:normal" if wraps else ""}">{v}</div><div class="bl">{lab}</div></div>')
    return head + f'<div class="bns"{st}>' + "".join(out) + "</div>"


# name -> (draw, reserve); svg layers go into the picture, html layers sit in the page around it
COLUMN_LAYERS = dict(bignums=(cl_bignums, None), bars=(cl_bars, None))
COLUMN_SVG = ["bars"]


def points_bars(f):
    """Whether the change bars of `f` are a change of a percentage: every bar's value (its ledger entry, the change with its own
    unit, val_src) ends in the word table's percentage points. Their unit line then names the points, not the levels' percent
    the measure itself is in (q5 1127: a percent unit line over bars of 4.4 points). Not with a map panel: its circles are the
    levels, in the measure's own unit, which the line then names (each bar prints its points itself)."""
    if not f.change or f.mv: return False
    pts = word("unit.points").strip()
    return all(FX.text(val_src(f.d, k, True)).rstrip().endswith(pts) for k, _ in f.vals)


def points_unit(unit):
    """The hero's unit line (`unit`, its html as FX.worded prints layer 1's unit segments) over change bars in percentage points
    (points_bars): only the measure's own unit is swapped, everything layer 1 wrote after it (the member basis, the places
    with no data, each with its marked entries the page check reads) stays as it is. Layer 1's first segment is the unit:
    - a plain unit (unit.line over a percent) is printed as the points (unit.line over unit.points);
    - a unit that is the unit table's marked name row (unit.line's words and the row, as a year-on-year rate's percent: a
      basis or a base year the page must say and mark) stays, and the points are said right after it (unit.points_after);
    - no segments: the wording is the unit alone, printed as the points. Any other line is layer 1's, kept."""
    pts, bare = word("unit.points"), word("unit.line", v="")
    segs = (FX.SEGS or {}).get("unit")
    if segs is None: return html.escape(word("unit.line", v=pts), quote=False)
    first = segs[0] if isinstance(segs, list) and segs and isinstance(segs[0], dict) else {}
    lead = html.escape(first.get("w") or "", quote=False)
    if lead.startswith(bare) and lead != bare and unit.startswith(lead):
        return html.escape(word("unit.line", v=pts), quote=False) + unit[len(lead):]
    if lead == bare and len(segs) > 1 and isinstance(segs[1], dict) and "src" in segs[1]:
        named = lead + FX.entry(segs[1]["src"], "span", None)
        if unit.startswith(named): return named + html.escape(word("unit.points_after", p=pts), quote=False) + unit[len(named):]
    return unit


def column_shell(f, bars, unit, pic="", main="bars"):
    """The column hero around its drawn bars: the unit and year line over the picture's svg, led by the page's scope when the
    hero names one (hero.scope: the aggregate's code, its name printed from the request's labels and marked with its name
    row, and the fact counting the places drawn, its number printed from the ledger; the words the word table's
    column.scope; a code the labels do not name prints no scope, never a raw word); with a map panel, the map's
    svg (`pic`, its layers; class cmap, as the page css places a .map absolutely) on the left and the bars' beside it, its
    viewBox starting at x0 so each text stands where the panel placed it. The picture's svg is classed by the page's main layer
    (`main`, the bars or the leaf in their place); a main leaf heads itself with its unit, so with no hero unit the line is
    its year only."""
    # the period the bars are at: a year (period:<t>:<y>), or a half year's or a month's two parts (period:<t>:<t>.y, .h or .m)
    year = word("date.y", y=FX.entry(f"period:{f.table}:{f.year}", "span", None)) if "-" not in f.year else FX.period_words(f"period:{f.table}:{f.year}")
    # a main leaf over a span (hero.data t0: a line from t0 to the year) says its two ends, as the change bars do
    span = word("column.span_years", a=FX.entry(f"period:{f.table}:{f.d['t0']}", "span", None), b=year) if f.change and f.d.get("t0") else None
    if main != "bars" and f.d.get("t0"): year = word("column.span_years", a=FX.entry(f"period:{f.table}:{f.d['t0']}", "span", None), b=year)
    elif f.change: year = word("column.change_years" if f.mv else "column.span_years", a=FX.entry(f"period:{f.table}:{prod.need(f.d, 't0')}", "span", None), b=year)
    if unit and points_bars(f): unit = points_unit(unit)
    sc = f.h.get("scope")
    if sc and sc.get("code") in prod.NAMES: unit = word("column.scope", place=prod.named(sc["code"]), n=FX.entry(f"fact:{sc['count']}.n", "span", None)) + unit
    bars = f'<svg class="{main}" viewBox="{f.x0} 0 {f.bw} {f.bh:.0f}" width="{f.bw}" height="{f.bh:.0f}">{bars}</svg>'
    if f.mv: bars = f'<div class="cm"><svg class="cmap" viewBox="0 0 {f.mv.W} {f.map_h}" width="{f.mv.W}" height="{f.map_h}">{pic}</svg>{bars}</div>'
    line = year if main != "bars" and not unit else f'{unit}{word("list.sep")}{year}'
    head = thr_head(f) if getattr(f, "thr", None) else ""
    return f'<div class="hero column">{head}<div class="cu">{line}</div>{reading(f, bars, main, span)}{bars}</div>'


# The column page's reading line and key line (11-30), over the picture under the unit line, as a story page's chart has them: what a
# bar's length or a band's width means (the word table's per chart kind, never a page's own words), then what its red means. Before,
# the flow and bar pages said neither (the story pages' charts did). The change bars' words follow their drawing (cl_bars): a rise runs
# right of the zero line, a fall left; bars that all move one way say only that a longer bar moved more. The key line is words alone
# (the page's legend rule lets only a classed chart hold a colour key): the accent line where the others are grey, the rank's line
# (red is the row to look at) where the bars draw a second colour too (a change's rises, accent2), and none when nothing is red. A mark in
# the dark grey NOTED (a place the notes name) is named in the accent line too (12-01: q6's lowest bar was a dark grey no line named, S+O).
HOW_BARS, HOW_CHANGE, HOW_CHANGE_ONE, HOW_SANKEY = "column.how.bars", "column.how.change", "column.how.change_one", "sankey.caption"


def reading(f, svg, main, span=None):
    if main == "sankey": how = word(HOW_SANKEY)
    elif main == "bars" and f.change:
        signs = {v > 0 for _, v in f.vals if v != 0}
        how = word(HOW_CHANGE if len(signs) == 2 else HOW_CHANGE_ONE, span=span) if span else ""
    elif main == "bars": how = word(HOW_BARS)
    else: how = ""
    noted = re.search(r'<(?:rect|circle)\b[^>]*fill="var\(--t-body\)"', svg) is not None   # a mark of a place the notes name (NOTED)
    pale = re.search(r'<(?:rect|circle)\b[^>]*fill="var\(--bar\)"', svg) is not None   # a mark in the light grey: the key names the light grey only where one is drawn (12-06)
    key = ("" if "var(--accent)" not in svg else "story.legend.rank" if "var(--accent2)" in svg else ("story.legend.accent_noted" if pale else "story.legend.accent_noted_plain") if noted else "")   # (12-02) no "red is the headline's" line; a dark bar the notes name is still keyed
    out = f'<div class="crd" data-part="how_to_read">{how}</div>' if how else ""   # (12-01) no "how to read" tag before it: an editor's word
    if key: out += f'<div class="keyline" data-part="legend_key"><span data-word="{key}">{html.escape(word(key), quote=False)}</span></div>'
    return out


def strip_shell(svg, w, h):
    """The illustration strip under the hero: layer 1's strip (line art and flat shapes in the page's colours, no text) in
    its own svg, as wide as the hero, hidden from a screen reader (it says nothing the page does not)."""
    return (f'<div class="illus-strip" aria-hidden="true"><svg viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}">'
            f'<g data-layer="illus_strip">{svg}</g></svg></div>')


# The header's second column is as wide as the big numbers' box (bignums.width), which sizes each number to its cell. Then the
# map, the gap and the bars. No legend line of the marked inks (review 11-08, SCMP P25: ten stand-ins found "red = what the
# headline points at" abstract): every mark in the accent or the dark grey is named by its own label on the map and the bars.
CSS = """.illus-strip{width:1140px;margin:0 0 24px}.illus-strip svg{display:block}""" + """.hero.column{position:relative;width:1140px;margin:8px 0 30px}.hero.column .cu{font:400 14px/20px var(--sans);color:var(--t-sec);margin-bottom:6px}.hero.column{display:flex;flex-direction:column}.hero.column .crd,.hero.column .keyline{order:2}.hero.column .crd{font:400 14px/1.6 var(--sans);color:var(--t-sec);margin-top:10px}.hero.column .crd b{font-weight:700;color:var(--t-title);margin-right:16px}.hero.column .keyline{font:400 14px/1.6 var(--sans);color:var(--t-body);margin-top:4px}""" + \
    ".hero.column .cm{display:flex;gap:%dpx;align-items:flex-start}.hero.column .cm svg{flex:none}" % MAP_GAP


# The concentration sections under the column hero (12-02, q6's storyline: "the top five hold nearly 40%"): layer 1 declares the facts
# (next_facts::concentration_facts: the top n of the ranked table, n the program's, its share of the whole, the rest, and the whole's
# rise or fall since the year before when the table has one); this only words them. Each number is a {fact} the ledger prints and marks;
# no section without its facts. The bar is one part-to-whole split (the top n in the accent, the rest grey), no second chart of the
# hero's values; a member is never printed with its own value here, so a member at 0 never prints as "0%".
def _cw(key):
    """A concentration word's template from the word table, its {placeholders} left for the ledger to fill as fact references."""
    return WORDS["conc." + key]


CONC_CSS = (".conc{width:1140px;margin:0 0 28px;border-top:1px solid var(--rule)}.conc h2{font:700 22px/1.4 var(--sans);color:var(--t-title);margin:14px 0 4px}"
            ".conc p{font:400 15px/1.6 var(--sans);color:var(--t-body);margin:0 0 8px}.conc .split{display:flex;height:14px;width:720px;background:var(--t-mute,#d9d9d9)}"
            ".conc .split i{display:block;height:14px;background:var(--accent)}")


def conc_sections(c, spec):
    """The page's concentration section and, with a year before, its whole's move: html, or "" when layer 1 declared no concentration."""
    fs = spec.get("facts") or {}
    if "conc_share" not in fs: return ""
    whole = _cw("listed" if "conc_pool" in fs else "whole")
    top = next(iter((fs.get("conc_top") or {}).get("filter", {}).values()), [])
    drawn = set((spec.get("hero") or {}).get("data", {}).get("ranked") or [])
    out = [f"<h2>{c.t(_cw('head').replace('{whole}', whole))}</h2>"]
    # the top n by name only where the hero draws each (its name row is on the page), else the count alone says who
    if top and set(top) <= drawn and "conc_rest" in fs:
        body = _cw("body").replace("{names}", _cw("sep").join(f"{{name.{k}}}" for k in top))
        out.append(f"<p>{c.t(body + (_cw('x_rest') if 'conc_x_rest' in fs else ''))}</p>")
    try: w = max(0.0, min(1.0, float(c.F["conc_share"]["v"])))
    except (KeyError, TypeError, ValueError): w = None
    if w: out.append(f'<div class="split" aria-hidden="true"><i style="width:{w * 100:.1f}%"></i></div>')
    html_ = f'<section class="conc" data-part="concentration">{"".join(out)}</section>'
    for k in ("rise", "fall"):
        head, body = _cw(k + ".head"), _cw(k + ".body")
        if f"conc_{k}" in fs and "conc_whole0" in fs:
            html_ += (f'<section class="conc" data-part="whole_{k}"><h2>{c.t(head.replace("{whole}", whole))}</h2>'
                      f"<p>{c.t(body)}</p></section>")
    return html_
