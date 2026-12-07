"""line layer: one line per series over its periods, in rankbar.py's layer style, with the rules of the old route's line chart
ported (runtime/pi/viz.mjs renderLine): the highlighted series in the accent and wider, drawn last, every other one a thinner
grey; a series breaks where a period is missing between its first and last; a sparse series (one with such a gap, or fewer
than knob marker_all points) is marked at every point, any other only the highlighted one at its two ends; each series named
at the right of the plot with its last value (layer 1's ledger entry), the labels' baselines spread so no two overlap and a
short leader drawn to a label moved off its point; the value axis from 0 (or, where every value stands above half the top, from the tick clear under the lowest, a break mark on the axis), its ticks layer 1's (fact:<key>.tick<i>,
next_facts::ticks) as 4 px ticks out of an ink axis at the plot's left (no gridline), the printed tick at their left, the unit once beside the title; the period axis under the
plot, its labels layer 1's period entries, the first and the last always and one between only where it overlaps none kept.
Every printed number is a ledger entry printed with FX.entry; every name is the request's label marked with its name row.

hero.data (the data shape this leaf eats; on a column frame page, the hero's leaves.line, run.py leaf): {
  "title": segs, "unit": segs,                      # the unit is written once, in the head
  "series_kind": "place" | <kind>,                  # name rows: a series' name, name:zh_names:<kind>:<code> or a place's
  "series": [{"code": code,                         # one line per series, in layer 1's order (the leaf sorts nothing)
              "points": [series src, ...],          # its cells in period order; a cell's period is its src's
              "end_text": ledger src}],             # the last point's value as printed (layer 1's fact)
  "axis": {"ticks": [ledger src, ...],              # fact:<key>.tick<i>, ascending, each printed text a number
           "scale": number},                        # a tick's printed number is its raw value times scale (its format's)
  "periods": [ledger src, ...],                     # period:<table>:<period> of the period axis, in period order
  "lines": [segs, ...]?, "footnote": segs?}         # layer 1's lines under the picture, one line each (one opening on {"word": "line.note"}: the chart's note, first, in ink)
  "accent_only": [code, ...]?                       # a story page: the highlighted line in the accent only where it is listed, else in ink (wbkit.accent_only)
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
  "change": {"value": key, "from": key, "to": key}? # layer 1's finding facts of this series' rise or fall (the bare keys of the
                                                    # change and of its first and last value); the leaf draws a note only where the ledger holds them
The query form (what the registry declares for a block page, node-bindings.json nodes.line): with "q": {"table", "filter"?,
"by", "from"?, "to"?} a series that lists no points is the request's series cells of q's table at the filter and its code on
q's by-dimension, from..to, in period order; an axis that lists no ticks is the axis of the "peak" fact (a fact key; or the
data's "peak_of", {code_lc} read as each series' code in lowercase) of the series whose highest point is the highest drawn,
its ticks every fact:<peak>.tick<i> the ledger holds; no "periods" is every period:<q's table>:<period> entry the ledger
holds for a period a point has. The leaf picks which entries; it makes none.
Placement keeps texts off the lines by construction: the tick column left of the plot, the period axis under it, the end
labels in a band right of it (no line runs past the plot's right edge), the head above it; every text box is checked in
wbkit.Boxes (outside the picture or over another refuses).
Refuses: no series, a series twice, a series with fewer than two points, a point whose series the request lacks or whose
period is no year, quarter or month, two points of one series at one period or out of period order, a negative value (the
axis starts at 0), no tick, a tick whose text is no number or ticks not ascending, a value above the top tick, a period entry no point has, a highlight
that is no series, a digit in a literal word, a text that leaves the picture or overlaps another, end labels that cannot all
fit the plot's height, a board too narrow (plot under 240 px).
gap_ribbon layer (below, over this frame): the gap between two series' lines over the years, filled, with one marked year. hero.data: {
  "title": segs, "unit": segs, "series_kind"?: as above,
  "series": exactly two [{"code", "points": [series src, ...], "end_text": ledger src}],   # one cell a period, both in the same periods
              # a series may instead be a field's simple mean (the line leaf too): {"code", "mean_of": {"q": {"table", "by", "filter"?, "from"?, "to"?},
              # "codes": [member, ...]}, "label": segs, "end_text": ledger src}: its points are the members' cells' mean at each period (geometry only),
              # every member holding one cell at every period, its name the label's words, the end text the mean to its printed places (else refused)
  "focus": code?,                                    # the series drawn as the subject (accent, bold label) whichever ends above the other
  "axis": {"ticks": [fact:<key>.tick<i>, ...], "scale": number},                             # as above (the ticks cover both lines)
  "periods": [period src, ...],                       # one entry for every point, in period order (the ribbon needs every period drawn)
  "mark": {"at": index into periods,                  # the marked year
           "kind": "cross" | "widest",                # cross: the last flip of the order, from which one series stays ahead; widest: the largest |a - b|
           "label": segs,                             # the mark's short words (a period entry and the word of its kind: words.zh.json ribbon.cross, ribbon.widest)
           "gap_text": ledger src},                   # the gap at that year as layer 1's fact prints it
  "lines": [segs, ...]?, "footnote": segs?, "accent_only": [code, ...]?}
The series that ends above the other is the accent one (drawn last, labelled bold); the ribbon is a light tint of its paint where it leads and a neutral grey tint
where the other leads (a crossing pair), split at the crossing point. A thin rule stands at the marked year from the label row to the axis with a dot on each line.
The label row above the plot reads: the label, the word ribbon.sep, the word ribbon.gap and the gap's entry. Knobs: gap_ribbon in prod.KNOBS.
Refuses (besides the line layer's own): not exactly two series, a point count that is not the period count or periods that differ between the series, a period
step that breaks a line, a mark that is no object, an index out of range, a kind that is neither, a kind the data does not hold (cross: the order must flip at that
index and the same series stay ahead after it; widest: no index has a larger gap), no label or gap entry, a query form (q)."""
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "line"
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"), plot_h=(300, (160, 600, 10), "plot height in px"),
    line_w=(2.5, (1.5, 4, 0.5), "the highlighted line's width in px"), context_w=(1.5, (0.8, 2.5, 0.1), "every other line's width in px"),
    marker_all=(6, (2, 24, 1), "a series with fewer points than this is marked at every point"),
    highlight=("", None, "code of the series drawn in the accent; none = the first series"))

# the period axis and the query form live in wbkit (stacked_area reads them too, and a leaf imports no other leaf)
period_at, period_of, query_points, spread = K.period_at, K.period_of, K.query_points, K.spread


def of_code(template, code):
    """A fact key the registry writes once for every series (peak_of: "{code_lc}_peak"), read for one series' code as
    layer 1's facts_each names it ({code} the code, {code_lc} it in lowercase); none without a template."""
    return template.replace("{code_lc}", code.lower()).replace("{code}", code) if isinstance(template, str) else None


def _change_note(f):
    """(segs, ("change", value src)) of the note under the period axis, or None (no note; the page is drawn all the same):
    the highlighted series' change since the period the query starts at, said with the words of its direction and the
    change as layer 1's finding facts print it (data.change: the keys of the change, its first and its last value, "lead",
    "lead0", "lead1" of the one_line finding; the ledger holds them only on a page whose finding is that series' rise or
    fall). Only where those three entries and the base period's entry are in the ledger, the last value prints as this
    series' end label does and the series starts at the base period (so the change is this series' own), the last value is
    above (or below) the first by the direction's word, and the base period is a year (the words write the year word after it). The
    page's comparison check (check_relations, data-cmp change) judges the fact: its two values, their periods and the
    direction word."""
    c, q = f.d.get("change"), f.d.get("q")
    if not (isinstance(c, dict) and isinstance(q, dict) and isinstance(q.get("from"), str)): return None
    keys = [c.get(k) for k in ("value", "from", "to")]
    if not all(isinstance(k, str) and k for k in keys): return None
    ledger = FX.LEDGER or {}
    base = f"period:{q['table']}:{q['from']}"
    srcs = [f"fact:{k}.n" for k in keys]
    if base not in ledger or not re.fullmatch(r"[0-9]{4}", str(ledger[base])) or any(x not in ledger for x in srcs): return None
    s = next(x for x in f.series if x["code"] == f.hl)
    if s["pts"][0][2] != q["from"] or ledger[srcs[2]] != s["end"][1] or ledger.get(f"fact:{keys[1]}.t.y") != q["from"]: return None
    try: a, b = (float(ledger[x].replace(",", "")) for x in srcs[1:])
    except ValueError: return None
    if a == b or float(ledger[srcs[0]].replace(",", "") or 0) == 0: return None
    word = "line.note.up" if b > a else "line.note.down"
    segs = [{"name": s["code"], "kind": f.kind}, {"w": " "}] + K._finding_word(word, base=[{"src": base}], v=[{"src": srcs[0], "bold": True}])
    if tw(K.finding_plain(segs), f.size) > f.W - 16: return None
    return segs, ("change", srcs[0])


def peak_ticks(series):
    """The axis of the series whose highest point is the highest drawn: its "peak" fact's ticks as the ledger holds them
    (fact:<peak>.tick1, .tick2, ...; layer 1's next_facts::ticks). A top series naming no peak, or a peak with no tick in
    the ledger, refuses."""
    top = max(series, key=lambda s: max(v for _, v, _ in s["pts"]))
    key = top.get("peak")
    if not isinstance(key, str) or not key: raise Refused(f"line: series {top['code']} draws highest and names no peak fact for the axis")
    key = key.removeprefix("fact:")
    out, i = [], 1
    while f"fact:{key}.tick{i}" in (FX.LEDGER or {}):
        out.append(f"fact:{key}.tick{i}"); i += 1
    if not out: raise Refused(f"line: the ledger holds no tick of the axis to {key}")
    return out


TRIM_AXIS = True   # (12-05) False: every line's axis runs from 0 again
TRIM_BELOW = 0.5   # a line whose lowest value is above this share of the top starts its axis at a tick under the lowest, not at 0


def axis_base(ticks, vals, top, from_zero):
    """The raw value the value axis starts at: 0, or (a line chart, not bars) the highest of layer 1's ticks that stands clear under the lowest value drawn
    where layer 1's ticks cover the data (the top tick is not under the highest value), at least three ticks stand from it up, every value is above 0 and the lowest is above TRIM_BELOW of the top, so a change that is small next to zero is not drawn flat. Reuters, the FT
    and Datawrapper say alike that a line chart need not start at 0 (bars must): the position, not the area, carries the value. The base is a tick (a ledger
    entry the axis prints), so the axis says where it starts; none stands clear (or one tick would be left) means 0."""
    lo = min(vals)
    if not TRIM_AXIS or from_zero or lo <= 0 or lo <= TRIM_BELOW * top: return 0.0
    if ticks[-1][0] < max(vals): return 0.0   # layer 1's ticks stop under the data: no number above the data to print, so the axis stays at 0 (never a line hung above its top tick)
    under = [r for r, _ in ticks if r <= lo - 0.05 * (top - lo)]
    base = max(under) if under else 0.0
    return base if base > 0 and sum(1 for r, _ in ticks if r >= base) >= 3 else 0.0   # at least three printed ticks (the base, and two above it)


def mean_points(mo, code):
    """[(time, value, period)] of a series that is the simple mean of members' series (geometry only, as dot_strip's mean rule is): mo is
    {"q": the query form (table, by, filter?, from?, to?), "codes": the members}; every member holds a cell at every period the members hold,
    else it refuses (the mean of a field whose members come and go is no line). The printed end value is checked by mean_checked."""
    q, codes = mo.get("q") if isinstance(mo, dict) else None, mo.get("codes") if isinstance(mo, dict) else None
    if not (isinstance(q, dict) and isinstance(q.get("table"), str) and isinstance(q.get("by"), str)): raise Refused(f"line: series {code}'s mean_of names no query (table and by-dimension)")
    if not (isinstance(codes, list) and len(codes) >= 2 and all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes) and len(set(codes)) == len(codes)):
        raise Refused(f"line: series {code}'s mean_of names no list of two or more distinct members")
    cells = {}
    for c in codes:
        for src in query_points(q, c): cells.setdefault(period_of(src), []).append(K.val(src))
    if not cells: raise Refused(f"line: series {code}'s mean_of finds no cell of the members")
    short = sorted(p for p, vs in cells.items() if len(vs) != len(codes))
    if short: raise Refused(f"line: series {code}'s mean_of: not every one of its {len(codes)} members holds exactly one cell at {short[0]}")
    return sorted((period_at(p), sum(vs) / len(vs), p) for p, vs in cells.items())


NUM = re.compile(r"[-\u2212]?[0-9][0-9,]*(?:\.([0-9]+))?%?")


def mean_checked(src, mean, scale, code):
    """The ledger text that prints a mean series' last value is that mean to its printed places (dot_strip's own rule: its value times the axis scale
    within half a unit of its last printed place); else it refuses."""
    text = FX.text(src).strip()
    m = NUM.fullmatch(text)
    if not m: raise Refused(f"line: series {code}'s end text {text!r} ({src}) is no number")
    got = float(text.replace(",", "").replace("\u2212", "-").rstrip("%")) / scale
    half = 0.5 * 10 ** -len(m.group(1) or "") / scale
    if abs(got - mean) > half + 1e-9: raise Refused(f"line: series {code}'s end text prints {text!r}, not its mean {mean * scale:.6g}")


def series_label(label, code):
    """(svg, plain) of a series' own name where it has no place name row (a mean): words, or entries, as the data's segments."""
    sg = K.segs(label, f"series {code}'s label")
    return "".join(FX.entry(src, "tspan", None) if src else esc(t) for t, src in sg), "".join(t for t, _ in sg)


class Frame:
    node = NODE   # the knob set this frame reads (a layer drawn over this frame, gap_ribbon, names its own)

    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, f.node, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        series = [dict(s) for s in (d.get("series") or [])]
        f.plot_h = K.plot_height(h, f.node, f.W, len(series))
        if not series: raise Refused("line: the spec holds no series")
        codes = [s.get("code") for s in series]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"line: the series' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"line: the series {twice} come twice")
        f.kind = d.get("series_kind", "place")
        q = d.get("q")
        if q is not None and not (isinstance(q, dict) and isinstance(q.get("table"), str) and isinstance(q.get("by"), str)):
            raise Refused(f"line: the query {q!r} names no table and by-dimension")
        f.series = []
        for s in series:
            if s.get("mean_of") is not None:
                if s.get("points") is not None: raise Refused(f"line: series {s['code']} gives points and a mean_of both")
                out = mean_points(s["mean_of"], s["code"])
            else:
                pts = s.get("points")
                if pts is None and q is not None: pts = query_points(q, s["code"])
                if not isinstance(pts, list) or len(pts) < 2: raise Refused(f"line: series {s['code']} has fewer than two points")
                out = []
                for src in pts:
                    out.append((period_at(period_of(src)), K.val(src), period_of(src)))
            seen = set()
            for i, (t, v, p) in enumerate(out):
                if p in seen: raise Refused(f"line: series {s['code']} has two points at {p}")
                if i and t <= out[i - 1][0]: raise Refused(f"line: series {s['code']}'s points are not in period order at {p}")
                if v < 0: raise Refused(f"line: series {s['code']} has a value below 0 at {p}; the axis starts at 0")
                seen.add(p)
            if not s.get("end_text"): raise Refused(f"line: series {s['code']} has no end_text (the ledger entry its last value prints from)")
            name = K.named(s["code"], f.kind) if s.get("label") is None else series_label(s["label"], s["code"])
            f.series.append(dict(code=s["code"], pts=out, end=K.ent(s["end_text"]), name=name, peak=s.get("peak") or of_code(d.get("peak_of"), s["code"])))
        f.hl = f.highlight_of(codes, k)
        # a story page (data.accent_only, story.accent_only): the highlighted line keeps the accent only where it is the page headline's
        # subject; else it is drawn in ink, as wide and as bold, so red keeps one meaning on the page; and in ink only where it is the headline's
        # other end (data.ink_only, wbkit.mark_ink), else the mid grey, so near-black keeps one meaning too (11-29)
        f.paint = "var(--accent)" if f.hl in K.accent_only(f.node, d, {f.hl}) else K.mark_ink(f.node, d, f.hl)
        # the step between two neighbouring periods (the smallest gap any series has): a longer gap breaks a line there
        gaps = [b[0] - a[0] for s in f.series for a, b in zip(s["pts"], s["pts"][1:])]
        f.step = min(gaps)
        for s in f.series:
            s["sparse"] = len(s["pts"]) < (k("marker_all") if "marker_all" in prod.KNOBS[f.node] else 0) or any(b[0] - a[0] > f.step * 1.5 for a, b in zip(s["pts"], s["pts"][1:]))
        axis = d.get("axis") or {}
        ticks = axis.get("ticks") or (peak_ticks(f.series) if q is not None and "ticks" not in axis else [])
        if not isinstance(ticks, list) or not ticks: raise Refused("line: the axis holds no tick (fact:<key>.tick<i>, layer 1's)")
        scale = axis.get("scale")
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"line: the axis scale {scale!r} is no number above 0")
        for s in series:
            if s.get("mean_of") is not None:
                mean_checked(s["end_text"], next(x for x in f.series if x["code"] == s["code"])["pts"][-1][1], scale, s["code"])
        f.ticks = []
        for src in ticks:
            text = FX.text(src)
            try: raw = float(text.replace(",", "")) / scale
            except ValueError: raise Refused(f"line: the tick {text!r} ({src}) is no number")
            if f.ticks and raw <= f.ticks[-1][0]: raise Refused(f"line: the ticks are not ascending at {src}")
            f.ticks.append((raw, K.ent(src)))
        # an axis that prints numbers covers the lines it is the axis of (layer 1's ticks end at the first step at or past their fact)
        hi = max(v for s in f.series for _, v, _ in s["pts"])
        if hi > f.ticks[-1][0] + 1e-9 * max(1.0, abs(hi)):
            raise Refused(f"line: a value of {hi:g} stands above the axis's top tick {f.ticks[-1][1][1]}; the ticks must cover the lines")
        f.top = max([v for s in f.series for _, v, _ in s["pts"]] + [f.ticks[-1][0]])
        if f.top <= 0: raise Refused("line: every value is 0; a line over an axis from 0 needs one above it")
        f.base = axis_base(f.ticks, [v for s in f.series for _, v, _ in s["pts"]], f.top, axis.get("from_zero") is True)
        f.ticks = [t for t in f.ticks if t[0] >= f.base]
        # (12-06, sm10 and sm4) an axis from 0 whose ticks start above the lowest value prints its 0 at the base, from layer 1's tick0 of the same axis fact
        # (fact:<key>.tick0); with no 0 printed, a line under the lowest printed tick reads as data below the scale, so it is refused
        lo = min(v for s in f.series for _, v, _ in s["pts"])
        f.ticks = K.zero_tick(f.ticks, f.base, ticks, "line", lo)
        if lo < f.ticks[0][0] - 1e-9 * max(1.0, abs(lo)):
            raise Refused(f"line: a value of {lo:g} stands under the axis's lowest printed tick {f.ticks[0][1][1]} and the base prints no 0 (layer 1's tick0); the ticks must cover the lines")
        times = {p: t for s in f.series for t, _, p in s["pts"]}
        f.periods = []
        listed = d.get("periods")
        if listed is None and q is not None:
            listed = [p for p in (f"period:{q['table']}:{p}" for p in sorted(times, key=lambda p: times[p])) if p in (FX.LEDGER or {})]
            if not listed: raise Refused(f"line: the ledger holds no period entry of {q['table']} for any point")
        for src in listed or []:
            if not isinstance(src, str) or not src.startswith("period:"): raise Refused(f"line: the period entry {src!r} is no period:<table>:<period>")
            p = src.rsplit(":", 1)[1]
            if p not in times: raise Refused(f"line: the period entry {src} names {p}, which no point has")
            f.periods.append((times[p], K.ent(src)))
        if [t for t, _ in f.periods] != sorted({t for t, _ in f.periods}): raise Refused("line: the period entries are not in period order, or one comes twice")
        f.t0, f.t1 = min(times.values()), max(times.values())
        size = f.size
        f.tick_w = max(tw(e[1], size) for _, e in f.ticks) + 8
        f.label_w = max(tw(s["name"][1] + " " + s["end"][1], size) for s in f.series) + 14
        f.x0, f.x1 = 8 + f.tick_w, f.W - 8 - f.label_w
        if f.x1 - f.x0 < 240: raise Refused("line: the board is too narrow for the ticks, the plot and the end labels (plot under 240 px)")
        f.dropped, f.H = [], 0

    def highlight_of(f, codes, k):
        """The series drawn in the accent: the knob's code, else the first series."""
        hl = K.check_codes(NODE, k("highlight"), set(codes)) if k("highlight") else {codes[0]}
        if len(hl) > 1: raise Refused("line: highlight names one series")
        return next(iter(hl))

    def x(f, t):
        return f.x0 + (f.x1 - f.x0) * ((t - f.t0) / (f.t1 - f.t0) if f.t1 > f.t0 else 0.5)


TICK_LEN = 4   # px a value tick stands out of the axis, left of the plot (the period axis' ticks are as long)


def _plot(f):
    """(Boxes, svg parts so far, top, bottom, yv) of a picture of this frame: the head drawn, the plot's box and its value-to-y map."""
    size, W = f.size, f.W
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, f.d["title"], f.d["unit"], size, f.k("title_size"))]
    top = 22 + size * 2.2
    bottom = top + f.plot_h
    return B, o, top, bottom, lambda v: bottom - (bottom - top) * (v - f.base) / (f.top - f.base)


def _axes(f, B, o, top, bottom, yv):
    """The value axis and the period axis into o; returns the period labels' baseline."""
    size = f.size
    # the value axis: no gridline across the plot (create-new 8 "no gridlines in hand-drawn charts", rules-1130 r16, 12-01): an ink axis at the plot's
    # left from 0 to the top tick, a 4 px tick out of it per printed number, the number left of its tick; the baseline at 0 in ink
    o.append(K.line(f.x0, yv(max(f.top, f.ticks[-1][0])), f.x0, bottom, stroke="var(--t-title)", w=0.8, op=1))   # up to the data's top where layer 1's ticks stop under it
    for raw, (svg_t, text) in f.ticks:
        y = yv(raw)
        o.append(K.line(f.x0 - TICK_LEN, y, f.x0, y, stroke="var(--t-title)", w=0.8, op=1))
        o.append(K.txt(B, f.x0 - TICK_LEN - 4, y + size * 0.35, size, "var(--t-sec)", svg_t, tw(text, size), anchor="end", tag=f"tick {text}"))
    o.append(K.line(f.x0, bottom, f.x1, bottom, stroke="var(--t-title)", w=0.8, op=1))
    if f.base > 0:   # an axis that does not start at 0 says so: a break mark on the axis just above its first tick
        by = bottom - 9
        o.append(K.line(f.x0 - 4, by + 2, f.x0 + 4, by - 2, stroke="var(--t-title)", w=0.8, op=1))
        o.append(K.line(f.x0 - 4, by + 6, f.x0 + 4, by + 2, stroke="var(--t-title)", w=0.8, op=1))
    # the period axis: first and last always, one between where it overlaps none kept (a dropped label is no data dropped)
    ly = bottom + size * (2.1 if f.ticks[0][0] == f.base else 1.5)   # an axis that starts at a printed tick (a trimmed base, or the 0 of tick0) prints that number at the axis: the period labels stand a line lower, clear of it
    kept, boxes = [], []
    order = f.periods[:1] + f.periods[-1:] + f.periods[1:-1] if len(f.periods) > 1 else f.periods
    for t, (svg_p, text) in order:
        x, w = f.x(t), tw(text, size)
        b = (x - w / 2, ly - size * 0.8, x + w / 2, ly + size * 0.25)
        if any(b[0] < a[2] + 6 and a[0] < b[2] + 6 for a in boxes): continue
        boxes.append(b); kept.append((t, svg_p, text))
    for t, svg_p, text in sorted(kept, key=lambda e: e[0]):
        x = f.x(t)
        o.append(K.line(x, bottom, x, bottom + 4, stroke="var(--t-title)", w=0.8, op=1))
        o.append(K.txt(B, x, ly, size, "var(--t-sec)", svg_p, tw(text, size), anchor="middle", tag=f"period {text}"))
    return ly


def _series(f, o, yv):
    """The lines into o: the grey ones first, the highlighted one last (on top)."""
    lines = sorted(f.series, key=lambda s: s["code"] == f.hl)
    for s in lines:
        hot = s["code"] == f.hl
        stroke = f.paint if hot else "var(--t-sec)"
        wd, op = (f.k("line_w"), 1) if hot else (f.k("context_w"), 0.6)
        run = [s["pts"][0]]
        for a, b in zip(s["pts"], s["pts"][1:]):
            if b[0] - a[0] > f.step * 1.5:  # a missing period: the line breaks there
                if len(run) > 1: o.append(_poly(f, run, yv, stroke, wd, op, s["code"]))
                run = []
            run.append(b)
        if len(run) > 1: o.append(_poly(f, run, yv, stroke, wd, op, s["code"]))
        marks = s["pts"] if s["sparse"] else (s["pts"][:1] + s["pts"][-1:] if hot else [])
        r = 2.8 if hot else 2
        for t, v, _ in marks:
            o.append(f'<circle cx="{f.x(t):.1f}" cy="{yv(v):.1f}" r="{r}" fill="{stroke}" fill-opacity="{op}" data-code="{esc(s["code"])}"/>')


def _ends(f, B, o, yv, top, bottom):
    """The end labels: name and last value right of the plot, spread so none overlaps another."""
    size = f.size
    ends = sorted(f.series, key=lambda s: yv(s["pts"][-1][1]))
    want = [yv(s["pts"][-1][1]) + size * 0.35 for s in ends]
    got = spread(want, top + size * 0.8, bottom + size * 0.35, size * 1.3)
    if got is None: raise Refused(f"line: the {len(ends)} end labels do not fit the plot's height; fewer series or a taller plot")
    lx = f.x1 + 10
    for s, y, y_want in zip(ends, got, want):
        hot = s["code"] == f.hl
        fill = f.paint if hot else "var(--t-body)"
        (nm_svg, nm), (val_svg, val) = s["name"], s["end"]
        t_last, v_last, _ = s["pts"][-1]
        if abs(y - y_want) > 2 or f.x(t_last) < f.x1 - 0.5:  # moved off its point, or the series ends early: a leader to it
            o.append(K.line(f.x(t_last) + 3, yv(v_last), lx - 3, y - size * 0.35, stroke=fill, w=0.6, op=0.8))
        o.append(K.txt(B, lx, y, size, fill, nm_svg + " " + val_svg, tw(nm + " " + val, size), weight=700 if hot else 400, tag=f"end {s['code']}"))


def _tail(f, B, o, y):
    """The chart's own lines and footnote under the picture from baseline y, the final height, every text inside the picture; the svg parts joined."""
    d, size, W = f.d, f.size, f.W
    lns = d.get("lines") or []
    if not isinstance(lns, list): raise Refused(f"line: lines is {lns!r}; lines is a list of segment lists")
    # a line that opens on the word line.note is the chart's note (K.NOTE_WORD, as stacked100 draws it): first, in ink, marked data-part="note";
    # the other lines grey, as before
    for i, ln in sorted(enumerate(lns), key=lambda il: not K.is_note(il[1])):
        y += size * 1.5
        note = K.is_note(ln)
        a = K.words(B, ln, f"line {i + 1}", 8, y, size, "var(--t-title)" if note else "var(--t-sec)", max_w=W - 16, part="note" if note else None)[0]
        o.append(f'<g data-part="note">{a}</g>' if note and a else a)
    if d.get("footnote"):
        y += size * 1.5
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:  # the final height: every text inside the picture
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


def cl_line(f, occ):
    size = f.size
    B, o, top, bottom, yv = _plot(f)
    ly = _axes(f, B, o, top, bottom, yv)
    _series(f, o, yv)
    _ends(f, B, o, yv, top, bottom)
    y = ly + size * 0.5
    note = _change_note(f)
    if note:  # one short note under the period axis, marked for the page's comparison check (data-cmp)
        segs, (rel, a_src) = note; y += size * 1.5
        mark = f' data-cmp="{rel}" data-a="{esc(a_src)}"'
        o.append('<g data-notes="change">' + K.txt(B, 8, y, size, "var(--t-title)", K.finding_html(segs), tw(K.finding_plain(segs), size),
                                                    tag="note", style=mark) + "</g>")
    return _tail(f, B, o, y)


def _poly(f, run, yv, stroke, wd, op, code):
    pts = " ".join(f"{f.x(t):.1f},{yv(v):.1f}" for t, v, _ in run)
    return (f'<polyline points="{pts}" fill="none" stroke="{stroke}" stroke-width="{wd}" stroke-opacity="{op}" '
            f'stroke-linejoin="round" stroke-linecap="round" data-code="{esc(code)}"/>')


# ---- gap_ribbon: the area between two series' lines, one marked year -------------------------------------------------------------
GAP = "gap_ribbon"
prod.KNOBS[GAP] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"), plot_h=(300, (160, 600, 10), "plot height in px"),
    line_w=(2.5, (1.5, 4, 0.5), "the leading line's width in px"), context_w=(1.5, (0.8, 2.5, 0.1), "the other line's width in px"),
    fill_op=(0.5, (0.2, 0.9, 0.05), "opacity of the tint between the lines"))
RIBBON_TINT = 45   # the share of the line's paint in the ribbon's tint (the rest the page ground), before fill_op


def gaps_of(a, b):
    """[a_i - b_i] of two series' values at the same periods."""
    return [x - y for x, y in zip(a, b)]


def _sign(d):
    return (d > 1e-12) - (d < -1e-12)


def crossover_index(d):
    """The index of the last flip of the order (the first index from which the sign of d holds to the end), None where the order never flips or ends level:
    the final sign S is not 0, some earlier index has another sign (or is level) and every index from the result on is S."""
    if not d or _sign(d[-1]) == 0: return None
    last, i = _sign(d[-1]), len(d) - 1
    while i > 0 and _sign(d[i - 1]) == last: i -= 1
    return i if i > 0 else None


def widest_indexes(d):
    """The indexes whose |d| is the largest (more than one on a tie)."""
    m = max(abs(x) for x in d)
    return [i for i, x in enumerate(d) if abs(x) >= m - 1e-12 * max(1.0, m)]


class RibbonFrame(Frame):
    node = GAP

    def __init__(f, h):
        d = h["data"]
        ser = d.get("series")
        if not isinstance(ser, list) or len(ser) != 2: raise Refused(f"gap_ribbon: the ribbon lies between exactly two series, the spec holds {len(ser) if isinstance(ser, list) else ser!r}")
        if d.get("q") is not None: raise Refused("gap_ribbon: no query form; the points come in the spec")
        if not isinstance(d.get("periods"), list) or not d["periods"]: raise Refused("gap_ribbon: the spec lists no periods")
        super().__init__(h)
        a, b = f.series
        for s in (a, b):
            if len(s["pts"]) != len(d["periods"]): raise Refused(f"gap_ribbon: series {s['code']} has {len(s['pts'])} points for {len(d['periods'])} periods")
        if [p[0] for p in a["pts"]] != [p[0] for p in b["pts"]] or [p[0] for p in a["pts"]] != [t for t, _ in f.periods]:
            raise Refused("gap_ribbon: the two series and the period entries are not at the same periods")
        if any(y[0] - x[0] > f.step * 1.5 for x, y in zip(a["pts"], a["pts"][1:])): raise Refused("gap_ribbon: a period is missing between two points; the ribbon cannot be drawn across it")
        f.gap = gaps_of([p[1] for p in a["pts"]], [p[1] for p in b["pts"]])
        m = d.get("mark")
        if not isinstance(m, dict): raise Refused("gap_ribbon: the spec holds no mark")
        at, kind = m.get("at"), m.get("kind")
        if isinstance(at, bool) or not isinstance(at, int) or not 0 <= at < len(f.gap): raise Refused(f"gap_ribbon: the mark's index {at!r} is outside the {len(f.gap)} periods")
        if kind == "cross":
            c = crossover_index(f.gap)
            if c != at: raise Refused(f"gap_ribbon: the mark says the order flips at index {at} and stays so; the data's last flip is at {c}")
        elif kind == "widest":
            if at not in widest_indexes(f.gap): raise Refused(f"gap_ribbon: the mark says the gap is widest at index {at}; it is widest at {widest_indexes(f.gap)}")
        else: raise Refused(f"gap_ribbon: the mark's kind {kind!r} is neither cross nor widest")
        if not isinstance(m.get("gap_text"), str) or not m["gap_text"]: raise Refused("gap_ribbon: the mark has no gap_text (the ledger entry the gap prints from)")
        K.ent(m["gap_text"])   # a ledger entry the request holds
        K.segs(m.get("label"), "mark label")   # a list of segments, no digit in a word
        f.mark = dict(at=at, kind=kind, label=m["label"], gap_src=m["gap_text"])

    def highlight_of(f, codes, k):
        """The series the data's "focus" names (a page about one place against a field average: the place is the subject, whichever ends above), else the series
        that ends above the other (the first where they end level)."""
        focus = f.d.get("focus")
        if focus is not None:
            if focus not in codes: raise Refused(f"gap_ribbon: the focus {focus!r} is no series of the ribbon")
            return focus
        a, b = f.series
        return b["code"] if b["pts"][-1][1] > a["pts"][-1][1] else a["code"]


def _runs(f, yv):
    """[(lead code, [(x, y of a, y of b), ...])]: the ribbon's polygons, one for each stretch where one series leads, split where the lines cross."""
    a, b = f.series
    verts = []   # (x, value a, value b)
    for i, ((t, va, _), (_, vb, _)) in enumerate(zip(a["pts"], b["pts"])):
        verts.append((f.x(t), va, vb))
        if i + 1 < len(a["pts"]):
            t2, va2, _ = a["pts"][i + 1]; vb2 = b["pts"][i + 1][1]
            d0, d1 = va - vb, va2 - vb2
            if _sign(d0) * _sign(d1) < 0:
                u = d0 / (d0 - d1)
                v = va + u * (va2 - va)
                verts.append((f.x(t) + u * (f.x(t2) - f.x(t)), v, v))
    runs, run, lead, zero = [], [], 0, None
    for v in verts:
        s = _sign(v[1] - v[2])
        if s == 0: run.append(v); zero = v; continue
        if lead and s != lead:
            runs.append((lead, run)); run = [zero] if zero else []
        lead = s; run.append(v); zero = None
    if lead and len(run) > 1: runs.append((lead, run))
    return [(a["code"] if ld > 0 else b["code"], [(x, yv(va), yv(vb)) for x, va, vb in rn]) for ld, rn in runs]


def cl_gap_ribbon(f, occ):
    size, W = f.size, f.W
    B, o, top, bottom, yv = _plot(f)
    ly = _axes(f, B, o, top, bottom, yv)
    for code, run in _runs(f, yv):
        paint = f.paint if code == f.hl else "var(--t-sec)"
        pts = " ".join(f"{x:.1f},{ya:.1f}" for x, ya, _ in run) + " " + " ".join(f"{x:.1f},{yb:.1f}" for x, _, yb in reversed(run))
        o.append(f'<polygon points="{pts}" fill="color-mix(in srgb, {paint} {RIBBON_TINT}%, var(--bg,#fff))" fill-opacity="{f.k("fill_op")}" stroke="none" '
                 f'data-part="ribbon" data-lead="{esc(code)}" data-role="gap"/>')
    m = f.mark
    t_at, _, p_at = f.series[0]["pts"][m["at"]]
    rx = f.x(t_at)
    o.append(f'<line x1="{rx:.1f}" y1="{top - 2:.1f}" x2="{rx:.1f}" y2="{bottom:.1f}" stroke="var(--t-title)" stroke-width="0.8" stroke-opacity="0.8" '
             f'data-part="mark" data-kind="{m["kind"]}" data-at="{esc(p_at)}" data-role="year"/>')
    _series(f, o, yv)
    for s in f.series:
        o.append(f'<circle cx="{rx:.1f}" cy="{yv(s["pts"][m["at"]][1]):.1f}" r="3" fill="{f.paint if s["code"] == f.hl else "var(--t-sec)"}" data-code="{esc(s["code"])}" data-part="mark"/>')
    _ends(f, B, o, yv, top, bottom)
    spec = list(m["label"]) + [{"word": "ribbon.sep"}, {"word": "ribbon.gap"}, {"w": " "}, {"src": m["gap_src"]}]
    w = tw("".join(t for t, _ in K.segs(spec, "mark label")).rstrip(), size)
    x = min(max(rx - w / 2, f.x0), W - 8 - w)   # centred on the rule, kept right of the tick column and inside the picture
    o.append('<g data-part="mark-label">' + K.words(B, spec, "mark label", x, top - size * 0.5, size, "var(--t-title)", weight=700, max_w=W - 8 - x + 1)[0] + "</g>")
    return _tail(f, B, o, ly + size * 0.5)


LINE_LAYERS = dict(line=(cl_line, None))
LINE_SVG = ["line"]


def draw(h):
    f = Frame(h)
    inner = cl_line(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "line"), f.W, f.H


def draw_gap_ribbon(h):
    f = RibbonFrame(h)
    inner = cl_gap_ribbon(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "gap_ribbon"), f.W, f.H
