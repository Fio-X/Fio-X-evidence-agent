"""pair_bars layer: two places side by side, one row per part (a use, a sector, a measure), each row two tracks, the
place's value filled in from the track's left in the accent, the rest of the track the page's empty grey, and at the
right the ratio between the two as layer 1 prints it. The two places' names head their columns; each row's name stands
left of the tracks; a value prints just past its bar's end inside the track, or inside the bar's end (in the ground
colour) where the track has no room after it. Every printed number is a ledger entry printed with FX.entry; every
place's name is the request's label marked with its name row; a row's name comes in the request as segs.

hero.data (the data shape this leaf eats; on a column frame page, the hero's leaves.pair_bars, run.py leaf): {
  "title": segs?, "unit": segs?,                    # an optional head: the chart name and its unit
  "places": [code, code],                           # the two places, left column first
  "place_kind": "place" | <kind>,                   # their name rows: a place's, or name:zh_names:<kind>:<code>
  "full": number?,                                  # a full track's value (100 for a share in percent; geometry only, never
                                                    # printed); none: the largest value drawn fills its track
  "rows": [{"code": code,                           # one row per part, top down in layer 1's order (the leaf sorts nothing)
            "label": segs,                          # the part's name as printed
            "a": series src, "b": series src,       # the two places' cells (geometry only), both at one period
            "a_text": ledger src, "b_text": ledger src,  # the two values as printed (layer 1's facts)
            "ratio": ledger src?}],                 # the first value over the second as printed (layer 1's fact)
  "ratio_unit": segs?,                              # the words after each ratio (a times word)
  "lines": [segs, ...]?, "footnote": segs?,         # the lines under the picture, one line each (period bars: in ink, two lines each at most)
  "lines_cmp": [{"rel": "times"|"diff", "a": src, "b": src} | None, ...]?,   # each line's quantity relation (wbkit.cmp_mark), one a line
  "how": segs?}                                     # the chart's reading line under the head (wbkit.reading_line)
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts: ratio_<part>_<a>_<b> (the first place's value over the second's, per row: the leaf computes no ratio).
needs new wording: the times word after a ratio and every row's name come from the request (ratio_unit, label).
Placement keeps texts off the bars by construction: the row names in a column left of the tracks (or, where that column
would leave a track under 120 px, each row's name on its own line or two over its tracks), the place names over
their columns, each value wholly inside its track (after its bar) or wholly inside its bar, the ratios in a column right
of the tracks; every text box is checked in wbkit.Boxes (outside the picture or over another refuses).
pair_by=period with end_bracket on: a bracket between the two bar ends with the printed difference right of it; where the two ends stand
closer than bracket_min px (a bracket that short reads as a stray letter) no bracket is drawn and the difference, the same ledger entry, stands
right of the later bar's value on its row.
Refuses: not two distinct places, no rows, a row twice, a row whose cell the request lacks or whose cells are not both at
one period (one period for every row), a cell whose row names neither place or the other place, a value below 0 or
above full, a full that is no number above 0, a row with no value entry, a value that fits neither after its bar nor
inside it, a ratio with no ratio_unit, a highlight that is no row, a digit in a literal word, a text that leaves the
picture or overlaps another, a board too narrow (a track under 120 px), a bar past the axis's top tick (pair_by=period)."""

import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "pair_bars"
prod.KNOBS[NODE] = dict(
    size=(13, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    head_size=(15, (12, 20, 0.5), "the two places' names size px"),
    width=(880, (480, 1140, 10), "picture width in px"), row=(56, (32, 80, 1), "distance between two rows in px"),
    bar_h=(24, (16, 36, 1), "a track's height in px"), gap=(40, (16, 80, 2), "space between the two columns in px"),
    highlight=("", None, "code of the row whose ratio is bold; none = no row"),
    pair_by=("place", ("place", "period"), "place: two places side by side; period: one aggregate at two periods, two bars a row"),
    axis_max=("auto", ("auto", "top"), "period bars: scale ends at the longest bar, or one tick step past the axis fact's top tick"),
    end_bracket=("off", ("off", "on"), "period bars: a bracket between the two bar ends labelled with the printed difference"),
    bracket_min=(24, (0, 80, 2), "period bars with end_bracket on: two bar ends closer than this many px get no bracket (a tiny one reads as a stray letter); the difference stands right of the later bar's value instead (0 = always the bracket)"))


def _cell_dims(src):
    """The dims of the request's row a series src names (FX.SRCS: each cell's src); a src the request lacks refuses."""
    for t in (FX.TABLES or {}).values():
        for c in t:
            if FX.SRCS.get(id(c)) == src: return c
    raise Refused(f"pair_bars: {src!r} is not a cell of the request")


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        f.by_period = k("pair_by") == "period"
        if f.by_period: return init_period(f)
        if k("end_bracket") != "off" or k("axis_max") != "auto": raise Refused("pair_bars: end_bracket and axis_max belong to pair_by=period")
        places = d.get("places")
        if not (isinstance(places, list) and len(places) == 2 and all(isinstance(c, str) and K.CODE.fullmatch(c) for c in places)
                and places[0] != places[1]): raise Refused(f"pair_bars: places {places!r} is not two distinct codes")
        f.kind = d.get("place_kind", "place")
        if not isinstance(f.kind, str) or not f.kind: raise Refused("pair_bars: place_kind names no kind")
        f.places = [dict(code=c, name=K.named(c, f.kind)) for c in places]
        rows = d.get("rows") or []
        if not isinstance(rows, list) or not rows: raise Refused("pair_bars: the spec holds no rows")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"pair_bars: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"pair_bars: the rows {twice} come twice")
        f.rows, periods = [], set()
        for r in rows:
            vals = []
            for side, own, other in (("a", places[0], places[1]), ("b", places[1], places[0])):
                src = r.get(side)
                v = K.val(src)
                dims = set(map(str, _cell_dims(src).values()))
                if own not in dims or other in dims: raise Refused(f"pair_bars: row {r['code']}'s {side} cell {src} is not {own}'s")
                if v < 0: raise Refused(f"pair_bars: row {r['code']} has a value below 0; a track starts at 0")
                if not r.get(side + "_text"): raise Refused(f"pair_bars: row {r['code']} lacks the ledger entry of its {side} value")
                periods.add(K.period_of(src)); vals.append(v)
            ratio = r.get("ratio")
            f.rows.append(dict(code=r["code"], label=r.get("label"), a=vals[0], b=vals[1], at=K.ent(r["a_text"]), bt=K.ent(r["b_text"]),
                               ratio=K.ent(ratio) if ratio else None))
            K.segs(r.get("label"), f"row {r['code']} label")
        if len(periods) != 1: raise Refused(f"pair_bars: the cells are at {sorted(periods)}; the two places are compared at one period")
        full = d.get("full")
        if full is None: full = max(max(r["a"], r["b"]) for r in f.rows)
        if isinstance(full, bool) or not isinstance(full, (int, float)) or not full > 0: raise Refused(f"pair_bars: full {full!r} is no number above 0")
        over = [r["code"] for r in f.rows if max(r["a"], r["b"]) > full]
        if over: raise Refused(f"pair_bars: rows {over} hold a value above full {full}")
        f.full = full
        f.unit = d.get("ratio_unit")
        if any(r["ratio"] for r in f.rows):
            if not f.unit: raise Refused("pair_bars: a row prints a ratio and the spec gives no ratio_unit (the words after it)")
            ru = K.plain(f.unit, "ratio_unit")
        else: ru = ""
        hl = K.check_codes(NODE, k("highlight"), set(codes)) if k("highlight") else set()
        if len(hl) > 1: raise Refused("pair_bars: highlight names one row")
        f.hl = next(iter(hl), None)
        size = f.size
        f.label_w = max(tw(K.plain(r["label"], "label"), size) for r in f.rows) + 14
        f.ratio_w = max([tw(r["ratio"][1] + ru, size) for r in f.rows if r["ratio"]] or [0])
        f.ratio_w = f.ratio_w + 14 if f.ratio_w else 0
        f.x0 = 8 + f.label_w
        f.track = (f.W - 8 - f.x0 - k("gap") - f.ratio_w) / 2
        # row names too long to stand left of the tracks (a measure's whole name on a half-width board): each row's name takes
        # its own line (two at most) over its tracks, which then start at the board's left
        f.stack = f.track < 120
        if f.stack:
            f.x0 = 8
            f.track = (f.W - 16 - k("gap") - f.ratio_w) / 2
            f.label_lines = [len(K.lay(K.segs(r["label"], f"row {r['code']} label"), size, f.W - 16)) for r in f.rows]
        if f.track < 120: raise Refused("pair_bars: the board is too narrow for the names, two tracks and the ratios (a track under 120 px)")
        f.xs = (f.x0, f.x0 + f.track + k("gap"))
        f.H = 0


NUM = re.compile(r"[-+\u2212]?\d[\d,]*(?:\.(\d+))?")
DIFF_GAP = 10   # px between the later bar's value and a difference printed beside it (bracket_min)
PLOT_MIN = 160  # px: the narrowest plot the period bars draw (the bars and their ends must read as lengths)


def printed_number(src, what):
    """(the number a ledger entry prints, its printed places): the first number of its text; no number refuses."""
    text = FX.text(src)
    m = NUM.search(text)
    if not m: raise Refused(f"pair_bars: {what} {text!r} ({src}) is no number")
    return float(m.group(0).replace(",", "").replace("\u2212", "-")), len(m.group(1) or "")


def init_period(f):
    """The frame of pair_by=period (see the module doc): one aggregate at two periods, a row each part, two bars a row."""
    d, k, size = f.d, f.k, f.size
    per = d.get("periods")
    if not (isinstance(per, list) and len(per) == 2 and all(isinstance(p, str) and p.startswith("period:") for p in per)):
        raise Refused(f"pair_bars: periods {per!r} is not two period entries (period:<table>:<period>)")
    f.periods = [K.ent(p) for p in per]
    rows = d.get("rows") or []
    if not isinstance(rows, list) or not rows: raise Refused("pair_bars: the spec holds no rows")
    codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
    if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"pair_bars: the rows' codes {codes!r} are not codes")
    twice = sorted({c for c in codes if codes.count(c) > 1})
    if twice: raise Refused(f"pair_bars: the rows {twice} come twice")
    f.rows = []
    for r in rows:
        vals = []
        for side in "ab":
            if not r.get(side + "_text"): raise Refused(f"pair_bars: row {r['code']} lacks the ledger entry of its {side} value")
            v, places = printed_number(r[side + "_text"], f"row {r['code']}'s {side} value")
            if v < 0: raise Refused(f"pair_bars: row {r['code']} has a value below 0; a bar starts at 0")
            vals.append((v, places))
        diff = r.get("diff")
        if k("end_bracket") == "on":
            sg = K.segs(diff, f"row {r['code']} diff") if diff else []
            src = next((s for _, s in sg if s), None)
            if not src: raise Refused(f"pair_bars: end_bracket is on and row {r['code']} holds no diff entry")
            dv, dp = printed_number(src, f"row {r['code']}'s diff")
            tol = 0.5 * sum(10 ** -p for p in (vals[0][1], vals[1][1], dp)) + 1e-9
            if abs(abs(dv) - abs(vals[1][0] - vals[0][0])) > tol:
                raise Refused(f"pair_bars: row {r['code']}'s diff prints {FX.text(src)!r}, not the difference of its two values")
        f.rows.append(dict(code=r["code"], label=r.get("label"), a=vals[0][0], b=vals[1][0], at=K.ent(r["a_text"]), bt=K.ent(r["b_text"]), diff=diff))
        if r.get("label"): K.segs(r["label"], f"row {r['code']} label")
    f.ticks = []
    for src in (d.get("axis") or {}).get("ticks") or []:
        v, _ = printed_number(src, "the tick")
        if f.ticks and v <= f.ticks[-1][0]: raise Refused(f"pair_bars: the ticks are not ascending at {src}")
        f.ticks.append((v, K.ent(src)))
    # (12-06) the bars start at 0: where the lowest printed tick stands above the shortest bar, the axis prints layer 1's 0 (tick0) at the base; with no 0
    # printed, a bar shorter than the lowest printed tick reads as under the scale, so it is refused (both ends of the scale are checked)
    srcs = (d.get("axis") or {}).get("ticks") or []
    low = min(min(r["a"], r["b"]) for r in f.rows)
    f.ticks = K.zero_tick(f.ticks, 0, srcs, "pair_bars", low)
    if f.ticks and low < f.ticks[0][0] - 1e-9 * max(1.0, abs(low)):
        raise Refused(f"pair_bars: a bar of {low:g} stands under the axis's lowest printed tick {f.ticks[0][1][1]} and the base prints no 0 (layer 1's tick0); the ticks must cover the bars")
    top = max(max(r["a"], r["b"]) for r in f.rows)
    # an axis that prints numbers covers the bars it is the axis of (layer 1's ticks end at the first step at or past their fact)
    if f.ticks and top > f.ticks[-1][0] + 1e-9 * max(1.0, abs(top)):
        raise Refused(f"pair_bars: a bar of {top:g} stands past the axis's top tick {f.ticks[-1][1][1]}; the ticks must cover the bars")
    if k("axis_max") == "top":
        if not f.ticks: raise Refused("pair_bars: axis_max=top and the axis holds no tick")
        step = f.ticks[-1][0] - f.ticks[-2][0] if len(f.ticks) > 1 else f.ticks[0][0]
        top = max(top, f.ticks[-1][0] + step)
    if not top > 0: raise Refused("pair_bars: every value is 0; a bar needs one above it")
    f.top = top
    f.lab_w = max(tw(t, size) for _, t in f.periods) + 14
    f.val_w = max(tw(t, size) for r in f.rows for _, t in (r["at"], r["bt"])) + 6
    f.diff_w = max([tw(K.plain(r["diff"], "diff"), size) for r in f.rows if r["diff"]] or [0]) + 10 if k("end_bracket") == "on" else 0
    f.x0 = 8 + f.lab_w
    f.x1 = f.W - 8 - max(f.val_w, f.diff_w)
    # a row whose two bar ends stand closer than bracket_min px draws no bracket: its difference stands right of the later bar's value, so
    # the plot leaves room for the value and the difference side by side (the ends only come closer on the narrower plot)
    f.inline = set()
    if k("end_bracket") == "on":
        near = lambda x1: {r["code"] for r in f.rows if abs(r["b"] - r["a"]) / f.top * (x1 - f.x0) < k("bracket_min")}
        f.inline = near(f.x1)
        if f.inline:
            f.x1 = f.W - 8 - max(f.val_w, f.diff_w, f.val_w + DIFF_GAP + f.diff_w)
            f.inline = near(f.x1)
    # a difference with a long unit (a 520 px column, 14 px labels: "-0.6 t CO2e per head (residents)" is 170-280 px) beside the bars leaves
    # them no plot: then each difference stands on its own line under its row's later bar, from the plot's left, and the right of the plot
    # keeps room for the values alone (as SCMP sets a bar's note under it where its row has no room beside it)
    f.below = set()
    if k("end_bracket") == "on" and f.x1 - f.x0 < PLOT_MIN:
        f.x1 = f.W - 8 - f.val_w
        f.below = {r["code"] for r in f.rows if r["diff"]}
        f.inline = near(f.x1) & f.below   # in this mode: the rows whose ends stand too close for a bracket (their difference is under them all the same)
    if f.x1 - f.x0 < PLOT_MIN: raise Refused("pair_bars: the board is too narrow for the labels, the bars and the values (plot under 160 px)")
    if k("end_bracket") == "on" and k("row") - k("bar_h") < 22: raise Refused("pair_bars: the gap between the two bars is under 22 px, no room for a bracket")
    f.H = 0


def cl_periods(f, occ):
    d, size, W, bh, pitch = f.d, f.size, f.W, f.k("bar_h"), f.k("row")
    B = K.Boxes(W, 10 ** 6); o = []
    y = 22
    if d.get("title"):
        o.append(K.head(B, d["title"], d["unit"], size, f.k("title_size")) if d.get("unit") else
                 K.words(B, d["title"], "title", 8, y, f.k("title_size"), "var(--t-title)", weight=700)[0])
        y += f.k("title_size") * 0.6
    if d.get("how"):   # the chart's reading line under the head, over the bars
        o.append(K.reading_line(B, d["how"], 8, y + size * 1.6, size, W - 16)); y += K.how_height(d["how"], size, W - 16) + size * 0.4
    sx = lambda v: f.x0 + (f.x1 - f.x0) * v / f.top
    gap = pitch - bh
    blocks, yy = [], y + 10
    for r in f.rows:  # each row's top: its name (if any) over the two bars
        yy += size * 1.6 if r["label"] else 0
        blocks.append(yy); yy += pitch + bh + 14 + (size * 1.5 if r["code"] in f.below else 0)
    base = yy - 14 + 6   # the axis' foot
    grid, bars = [], []
    # no gridline over the bars (11-30, create-new 8 "no gridlines in hand-drawn charts"): every bar prints its value; the scale stays as a baseline
    # with short ticks under the rows, as dumbbell's value axis
    if f.ticks: grid.append(K.line(f.x0, base, sx(f.ticks[-1][0]), base, stroke="var(--rule)", w=1, op=1))
    # ticks whose labels would touch are thinned to the multiples of a nice step (1, 2 or 5 times the ticks' own step, 10, 20, 50 ...) of the axis' 0, so the
    # labels left stand at one equal step and none is skipped between two (never 50M and 200M on a 50M-step axis); the axis line still runs to the
    # top tick, and the ticks left out are not printed at all. Ticks of unequal steps are thinned to every n-th from the first.
    def apart(sh): return all(sx(b[0]) - sx(a[0]) >= (tw(a[1][1], size) + tw(b[1][1], size)) / 2 + 8 for a, b in zip(sh, sh[1:]))
    diffs = [b[0] - a[0] for a, b in zip(f.ticks, f.ticks[1:])]
    step = diffs[0] if diffs else 0
    shown = None
    if step > 0 and all(abs(d - step) <= 1e-6 * step for d in diffs):
        for mult in (m * 10 ** e for e in range(0, 3) for m in (1, 2, 5)):
            sh = [t for t in f.ticks if abs(t[0] / step / mult - round(t[0] / step / mult)) < 1e-6]
            if len(sh) >= 2 and apart(sh): shown = sh; break
    if shown is None:
        keep = 1
        while keep < len(f.ticks) and not apart(f.ticks[::keep]): keep += 1
        shown = f.ticks[::keep]
    for v, (t_svg, t_txt) in sorted(shown, key=lambda t: t[0]):
        x = sx(v)
        grid.append(K.line(x, base - 4, x, base, stroke="var(--t-sec)", w=1, op=1))
        grid.append(K.txt(B, x, base + size * 1.4, size, "var(--t-sec)", t_svg, tw(t_txt, size), anchor="middle", tag=f"tick {t_txt}"))
    grid.append(K.line(f.x0, y + 4, f.x0, base, stroke="var(--t-title)", w=1, op=1))
    halo = ' stroke="var(--bg)" stroke-width="4" paint-order="stroke"'
    for r, ty in zip(f.rows, blocks):
        if r["label"]: bars.append(K.words(B, r["label"], f"label {r['code']}", 8, ty - size * 0.5, size, "var(--t-title)", weight=700)[0])
        ends = []
        for j, (v, (v_svg, v_txt), (p_svg, p_txt), fill) in enumerate(((r["a"], r["at"], f.periods[0], "var(--bar)"), (r["b"], r["bt"], f.periods[1], K.mark_ink(NODE, d, r["code"])))):
            top = ty + j * pitch; mid = top + bh * 0.5 + size * 0.35; x = sx(v); ends.append(x)
            bars.append(f'<rect x="{f.x0:.1f}" y="{top:.1f}" width="{x - f.x0:.1f}" height="{bh}" fill="{fill}" data-role="measure" data-row="{esc(r["code"])}"/>')
            bars.append(K.txt(B, f.x0 - 8, mid, size, "var(--t-body)", p_svg, tw(p_txt, size), anchor="end", tag=f"period {r['code']} {j}"))
            bars.append(K.txt(B, x + 6, mid, size, "var(--t-title)", v_svg, tw(v_txt, size), weight=700, tag=f"value {r['code']} {j}", style=halo))
        if r["code"] in f.below:   # no room beside the bars: a bracket where the ends stand apart, the difference on its own line under the later bar
            a, b = ends; yg = ty + bh + gap / 2
            if r["code"] not in f.inline:
                for xx in ends: bars.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{ty + bh:.1f}" y2="{ty + pitch:.1f}" stroke="var(--t-sec)" stroke-width="1" stroke-dasharray="2 2" data-role="bracket"/>')
                bars.append(f'<line x1="{a:.1f}" x2="{b:.1f}" y1="{yg:.1f}" y2="{yg:.1f}" stroke="var(--t-title)" stroke-width="1.5" data-role="bracket"/>')
                for xx in ends: bars.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{yg - 5:.1f}" y2="{yg + 5:.1f}" stroke="var(--t-title)" stroke-width="1.5" data-role="bracket"/>')
            bars.append(K.words(B, r["diff"], f"diff {r['code']}", f.x0, ty + pitch + bh + size * 1.3, size, "var(--t-title)", weight=700, max_w=f.W - 8 - f.x0)[0])
        elif r["code"] in f.inline:   # ends too close for a bracket: the difference right of the later bar's value, on its row
            v_txt = r["bt"][1]; mid = ty + pitch + bh * 0.5 + size * 0.35
            bars.append(K.words(B, r["diff"], f"diff {r['code']}", ends[1] + 6 + tw(v_txt, size) + DIFF_GAP, mid, size, "var(--t-title)", weight=700)[0])
        elif f.k("end_bracket") == "on":  # dashed guides from the two ends, a bracket in the gap, the printed difference right of it
            a, b = ends; yg = ty + bh + gap / 2
            for xx in ends: bars.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{ty + bh:.1f}" y2="{ty + pitch:.1f}" stroke="var(--t-sec)" stroke-width="1" stroke-dasharray="2 2" data-role="bracket"/>')
            bars.append(f'<line x1="{a:.1f}" x2="{b:.1f}" y1="{yg:.1f}" y2="{yg:.1f}" stroke="var(--t-title)" stroke-width="1.5" data-role="bracket"/>')
            for xx in ends: bars.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{yg - 5:.1f}" y2="{yg + 5:.1f}" stroke="var(--t-title)" stroke-width="1.5" data-role="bracket"/>')
            bars.append(K.words(B, r["diff"], f"diff {r['code']}", max(a, b) + 10, yg + size * 0.35, size, "var(--t-title)", weight=700)[0])
    o += grid + bars
    y = base + size * 1.4
    lns = d.get("lines") or []   # layer 2's lines under the bars (findings.angle_level: what the mean's change hides), in ink, two lines each at most
    if not isinstance(lns, list): raise Refused(f"pair_bars: lines is {lns!r}; lines is a list of segment lists")
    cmps = d.get("lines_cmp") or [None] * len(lns)   # each line's quantity relation (wbkit.cmp_of), None where it states none
    if not isinstance(cmps, list) or len(cmps) != len(lns): raise Refused(f"pair_bars: lines_cmp is {cmps!r}; one entry a line of lines")
    cmps = [K.cmp_of(c, f"pair_bars line {i + 1}") for i, c in enumerate(cmps)]
    for i, ln in enumerate(lns):
        y += size * 1.7
        svg, _, n = K.words(B, ln, f"line {i + 1}", 8, y, size, "var(--t-title)", max_w=W - 16, max_lines=2, per_line=True)
        o.append(K.cmp_mark(svg, cmps[i])); y += (n - 1) * size * 1.3
    if d.get("footnote"):
        y += size * 1.7
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


def cl_pair_bars(f, occ):
    if f.by_period: return cl_periods(f, occ)
    d, size, W, bh = f.d, f.size, f.W, f.k("bar_h")
    B = K.Boxes(W, 10 ** 6); o = []
    y = 22
    if d.get("title"):
        o.append(K.head(B, d["title"], d["unit"], size, f.k("title_size")) if d.get("unit") else
                 K.words(B, d["title"], "title", 8, y, f.k("title_size"), "var(--t-title)", weight=700)[0])
        y += f.k("title_size") * 1.8
    if d.get("how"):   # the chart's reading line under the head, over the places' names
        o.append(K.reading_line(B, d["how"], 8, y, size, W - 16)); y += K.how_height(d["how"], size, W - 16)
    # the two places' names over their columns
    hs = f.k("head_size")
    for x, p in zip(f.xs, f.places):
        nm_svg, nm = p["name"]
        o.append(K.txt(B, x, y, hs, "var(--t-title)", nm_svg, tw(nm, hs), weight=700, tag=f"place {p['code']}"))
    top = y + hs * 0.6
    pitch = f.k("row")
    lh = size * 1.3   # a stacked row name's line
    for i, r in enumerate(f.rows):
        if f.stack:   # the row's name on its own lines over its tracks
            o.append(K.words(B, r["label"], f"label {r['code']}", 8, top + pitch * i + size, size, "var(--t-body)", max_w=W - 16, max_lines=2)[0])
            top += f.label_lines[i] * lh
        ty = top + pitch * i + (pitch - bh) / 2
        base = ty + bh * 0.5 + size * 0.35
        if not f.stack:
            o.append(K.words(B, r["label"], f"label {r['code']}", f.x0 - 14, base, size, "var(--t-body)", anchor="end")[0])
        for x, v, (v_svg, v_txt), side, pl in zip(f.xs, (r["a"], r["b"]), (r["at"], r["bt"]), "ab", f.places):
            fw = f.track * v / f.full
            vw = tw(v_txt, size)
            o.append(f'<rect x="{x:.1f}" y="{ty:.1f}" width="{f.track:.1f}" height="{bh}" fill="var(--empty)" data-code="{esc(pl["code"])}" data-row="{esc(r["code"])}"/>')
            o.append(f'<rect x="{x:.1f}" y="{ty:.1f}" width="{fw:.1f}" height="{bh}" fill="var(--accent)" data-code="{esc(pl["code"])}" data-row="{esc(r["code"])}"/>')
            if fw + 6 + vw + 4 <= f.track:  # after the bar, inside the track
                o.append(K.txt(B, x + fw + 6, base, size, "var(--t-title)", v_svg, vw, weight=700, tag=f"value {r['code']} {side}"))
            elif fw >= vw + 12:  # inside the bar's end, in the ground colour
                o.append(K.txt(B, x + fw - 6, base, size, "var(--bg)", v_svg, vw, anchor="end", weight=700, tag=f"value {r['code']} {side}"))
            else: raise Refused(f"pair_bars: row {r['code']}'s {side} value {v_txt!r} fits neither after its bar nor inside it; a wider board")
        if r["ratio"]:
            (r_svg, r_txt), hot = r["ratio"], r["code"] == f.hl
            unit_svg = "".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in K.segs(f.unit, "ratio_unit"))
            ru = K.plain(f.unit, "ratio_unit")
            o.append(K.txt(B, f.xs[1] + f.track + 14, base, size, "var(--t-title)" if hot else "var(--t-sec)", r_svg + unit_svg,
                           tw(r_txt + ru, size), weight=700 if hot else 400, tag=f"ratio {r['code']}"))
    y = top + pitch * len(f.rows)
    lns = d.get("lines") or []
    if not isinstance(lns, list): raise Refused(f"pair_bars: lines is {lns!r}; lines is a list of segment lists")
    cmps = d.get("lines_cmp") or [None] * len(lns)   # each line's quantity relation (wbkit.cmp_of), None where it states none
    if not isinstance(cmps, list) or len(cmps) != len(lns): raise Refused(f"pair_bars: lines_cmp is {cmps!r}; one entry a line of lines")
    cmps = [K.cmp_of(c, f"pair_bars line {i + 1}") for i, c in enumerate(cmps)]
    for i, ln in enumerate(lns):
        y += size * 1.5
        o.append(K.cmp_mark(K.words(B, ln, f"line {i + 1}", 8, y, size, "var(--t-sec)", max_w=W - 16)[0], cmps[i]))
    if d.get("footnote"):
        y += size * 1.5
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:  # the final height: every text inside the picture
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


PAIR_BARS_LAYERS = dict(pair_bars=(cl_pair_bars, None))
PAIR_BARS_SVG = ["pair_bars"]


def draw(h):
    f = Frame(h)
    inner = cl_pair_bars(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "pair_bars"), f.W, f.H
