"""small_multiples layer: one small line chart a member, in a grid, every chart on the same value axis and the same span of
periods, in line.py's layer style. Each cell: the member's name (bold, at the left of its head) and its last value (bold, at
the right), its line over the grid's shared scale with a dot at the end; the whole (when the request has one) as a pale line
behind every cell, and the target (when it has one) as a pale dashed level, both named once in a key over the grid; the first
and last period under the cells that have none below them. One accent: the cells the data names (data "accent"); the others in
ink. The cells' order is a knob (by last value, by change over the span, or as given); the number of cells is a knob too
(6..12, the first ones in that order). The value scale is shared and runs from 0 when no value (the whole's and the target
included) is below 0 and the lowest is at most half the highest, else over the cells' own range; a cell's own scale would make
a flat member look as steep as a climbing one, so none has one. Where a cell would draw flat on that scale (wants_index: its own
range under FLAT_SHARE of the scale's span, the size spread of a few large members and many small ones), the data's "index" draws
every series as an index instead, its value over its first period's times 100, on one scale shared by every cell (ONS's small
multiples guidance: "consider using an index or a derived variable"; Datawrapper's index charts: one base period, at 100), with a
pale rule at the first period's level in each cell, the index's words (an index from the first period) on the key line under the head and, under each cell's last value,
its change since the first period (its words and a ledger entry, the producer's facts); never with a target (a level on the value
axis no index can draw) or a series that is below 0 or starts at or near 0 (NEAR_ZERO). Every printed number is a ledger entry
printed with FX.entry; every word comes with the request as segments; the picture holds no axis number (the unit says what the
shared axis measures).

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs,                      # the measure's name and unit, once, in the head
  "name_kind": "place" | <kind>?,                   # how a cell's name is looked up (default place)
  "cells": [{"code": code,                          # a member; its name is the request's label for the code
             "points": [series src, ...],           # its cells in period order (geometry only), the same periods in every cell
             "last_text": ledger src}],             # its last value as printed
  "periods": [ledger src, ledger src],              # period:<table>:<period> entries of the first and the last point
  "ref": {"code": code, "points": [series src, ...], "label": segs}?,   # the whole: the same periods as the cells
  "target": {"text": ledger src, "scale": number, "label": segs}?,       # the target's value as printed, over the format's scale
  "accent": [code, ...]?,                           # cells drawn in the accent (at most two)
  "index": {"label": segs}?,                        # draw the index (wants_index): the words under the head that say it is an index from the first period;
                                                    # then every cell holds "change": segs, its change since the first period as printed
  "how": segs?,                                     # the chart's reading line under the head, over the key and the cells (wbkit.reading_line)
  "change_notes": [{"code": code, "head": segs, "a": fact src}]?,   # at most two: a cell's change between the two periods (a column page), each
                                                    # under the grid on its own line in ink, in a g[data-notes="change"], its <text> marked
                                                    # data-cmp="change" data-a=<a as printed> (layer 1's change check); a src the check reads only bare
                                                    # (or .n, .r): the note unmarked, outside any group
  "lines": [segs, ...]?, "footnote": segs?}         # layer 1's lines under the picture, one line each (one opening on {"word": "line.note"}: the chart's note, first, in ink)
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): the last value of each member,
and the target's value when the key prints it; each with its ledger entry.
needs new wording: none fixed; the names, the key's words and the notes come from the data as segments.
Refuses: fewer than four cells, a cell twice, a code that is no code, a cell with fewer than two points or points out of
period order or twice at one period, cells (or the whole) on different periods, a period entry that is not the first or last
point's, a value below 0 on a scale from 0, a ref that is a cell, an accent that is no cell, a target text that is no number,
a name that does not fit its head (name and last value overlap), a change note that is no {code of a cell, head, a: a fact src
the head prints} or more than two, a digit in a literal word, a text that leaves the picture or
overlaps another, a board too narrow (a cell under knob min_cell px); with an index, a target, a cell with no change words, or a
series that indexable does not take."""
import math
import re

import target_path as TP
from sm_scale import FLAT_SHARE, INDEX_BASE, NEAR_ZERO, as_index, domain, indexable, wants_index  # noqa: F401  (the scale and index)
import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "small_multiples"
CELLS_MIN = 4
MAX_CELLS = 6   # cells drawn by default (12-05 designer review: at most 6; findings.SM_MAX and parts_story.SM_CELLS[1] pick the same count upstream so no fact of an undrawn cell is printed)
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1140, 10), "picture width in px"), cols=(0, (0, 6, 1), "cells in a row; 0 = the count 3 to 6 that leaves the fewest empty places in the last row (4 on a tie)"),
    plot_h=(64, (40, 160, 4), "a cell's plot height in px"), max_cells=(MAX_CELLS, (6, 12, 1), "cells drawn, the first of the order (12-05: 6, the designer review: a grid of more reads as a wall of small print)"),
    sort=("value", ("value", "change", "given"), "cell order: the last value high to low, the change over the span, or as given"),
    line_w=(1.8, (1, 3.5, 0.1), "a cell's line width in px"), gap=(22, (10, 48, 2), "space between two cells in px"),
    min_cell=(150, (110, 300, 10), "the narrowest cell drawn; a narrower board refuses"),
    # (12-01, P2: the SCMP rebuild's group of small charts, screens 07-08) every cell on one rule: short grey ticks at the left of the
    # plot (14 px, no axis line, no grid) and the end value bold with a dot at the line's end, the accent's cells' dot in the accent
    ticks=("short", ("short", "line", "none"), "a cell's scale marks: 14 px grey ticks at the left at the scale's foot, middle and top (no axis line), the old ink axis line at the foot, or none"),
    end_mark=("on", ("on", "off"), "the end value bold and a dot at the line's end (the accent cells' dot larger, in the accent, with a white ring), or a plain end value and no dot"))
TICK_W = 14   # px: the short ticks' length (the rebuild's left ticks, create-new.md)


def series_of(src_list, what):
    """[(time, value, period)] of a list of series srcs in period order; fewer than two points, a period twice or out of order refuses."""
    if not isinstance(src_list, list) or len(src_list) < 2: raise Refused(f"small_multiples: {what} has fewer than two points")
    out, seen = [], set()
    for src in src_list:
        per = K.period_of(src); t, v = K.period_at(per), K.val(src)
        if per in seen: raise Refused(f"small_multiples: {what} has two points at {per}")
        if out and t <= out[-1][0]: raise Refused(f"small_multiples: {what}'s points are not in period order at {per}")
        seen.add(per); out.append((t, v, per))
    return out


def auto_cols(n, W, gap, min_cell):
    """The cells in a row (3 to 6, as many as keep each cell min_cell wide) that leave the fewest empty places in the last row; a tie
    takes the count nearest 4; none wide enough: the narrowest board's count, which the width check then refuses."""
    ok = [c for c in range(3, 7) if (W - 16 - (c - 1) * gap) / c >= min_cell and c <= max(n, 3)] or [3]
    return min(ok, key=lambda c: (-n % c if n >= c else c, abs(c - 4)))


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        kind = d.get("name_kind", "place")
        cells = d.get("cells")
        if not isinstance(cells, list) or len(cells) < CELLS_MIN: raise Refused(f"small_multiples: the spec holds fewer than {CELLS_MIN} cells")
        codes = [c.get("code") if isinstance(c, dict) else None for c in cells]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"small_multiples: the cells' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"small_multiples: the cells {twice} come twice")
        K.segs(d.get("title"), "title"); K.segs(d.get("unit"), "unit")
        f.cells = []
        for c in cells:
            pts = series_of(c.get("points"), f"cell {c['code']}")
            if not c.get("last_text"): raise Refused(f"small_multiples: cell {c['code']} has no last_text (the ledger entry its last value prints from)")
            FX.text(c["last_text"])
            f.cells.append(dict(c, pts=pts, _n=K.named(c["code"], kind)))
        span = [p for _, _, p in f.cells[0]["pts"]]
        for c in f.cells:
            if [p for _, _, p in c["pts"]] != span: raise Refused(f"small_multiples: cell {c['code']} is on other periods than the first cell's")
        per = d.get("periods")
        if not isinstance(per, list) or len(per) != 2: raise Refused("small_multiples: periods needs the first and the last period entries")
        for src, want in zip(per, (span[0], span[-1])):
            if not isinstance(src, str) or not src.startswith("period:") or src.rsplit(":", 1)[1] != want:
                raise Refused(f"small_multiples: the period entry {src!r} is not the cells' period {want}")
        f.per = [K.ent(s) for s in per]
        f.t0, f.t1 = f.cells[0]["pts"][0][0], f.cells[0]["pts"][-1][0]
        # the order, then the cells kept
        by = k("sort")
        if by == "value": f.cells.sort(key=lambda c: (-c["pts"][-1][1], c["code"]))
        elif by == "change": f.cells.sort(key=lambda c: (-(c["pts"][-1][1] - c["pts"][0][1]), c["code"]))
        f.cells = f.cells[:int(k("max_cells"))]
        if len(f.cells) < CELLS_MIN: raise Refused(f"small_multiples: knob max_cells keeps fewer than {CELLS_MIN} cells")
        keep = {c["code"] for c in f.cells}
        acc = d.get("accent") or []
        if not isinstance(acc, list) or len(acc) > 2 or not all(isinstance(a, str) for a in acc): raise Refused("small_multiples: accent is a list of at most two codes")
        f.acc = {a for a in acc if a in keep}
        if any(a not in codes for a in acc): raise Refused(f"small_multiples: accent names {[a for a in acc if a not in codes]}, no cell")
        # the whole and the target
        f.ref = None
        ref = d.get("ref")
        if ref is not None:
            rc = ref.get("code") if isinstance(ref, dict) else None
            if not isinstance(rc, str) or not K.CODE.fullmatch(rc) or rc in codes: raise Refused(f"small_multiples: the ref's code {rc!r} is no code or is a cell")
            rp = series_of(ref.get("points"), "the ref")
            if [p for _, _, p in rp] != span: raise Refused("small_multiples: the ref is on other periods than the cells")
            K.segs(ref.get("label"), "the ref's label")
            f.ref = dict(ref, pts=rp)
        f.target = None
        tg = d.get("target")
        if tg is not None:
            scale = tg.get("scale") if isinstance(tg, dict) else None
            if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"small_multiples: the target's scale {scale!r} is no number above 0")
            K.segs(tg.get("label"), "the target's label")
            f.target = dict(tg, v=TP.number(tg["text"], scale, "the target"))
        f.index = d.get("index")
        if f.index is not None:   # every series as its index (wants_index); the cells' change words under their last values
            if not isinstance(f.index, dict): raise Refused("small_multiples: index is an object with the index's label")
            K.segs(f.index.get("label"), "the index's label")
            if f.target: raise Refused("small_multiples: an index draws no target (a level on the value axis)")
            for c in f.cells + ([f.ref] if f.ref else []):
                if not indexable([v for _, v, _ in c["pts"]]): raise Refused(f"small_multiples: {c['code']} is below 0 or starts at or near 0; no index")
                c["pts"] = as_index(c["pts"])
            for c in f.cells: K.segs(c.get("change"), f"cell {c['code']}'s change")
        f.notes = d.get("change_notes") or []
        if not isinstance(f.notes, list) or len(f.notes) > 2: raise Refused("small_multiples: change_notes is a list of at most two notes")
        for n in f.notes:
            if not isinstance(n, dict) or n.get("code") not in codes or not isinstance(n.get("a"), str) or not n["a"].startswith("fact:"):
                raise Refused(f"small_multiples: a change note is no {{code of a cell, head, a (a fact src)}}: {n!r}")
            if n["a"] not in [src for _, src in K.segs(n.get("head"), "change note")]: raise Refused(f"small_multiples: a change note's head does not print its fact {n['a']}")
        vals = [v for c in f.cells for _, v, _ in c["pts"]] + ([v for _, v, _ in f.ref["pts"]] if f.ref else []) + ([f.target["v"]] if f.target else [])
        f.lo_v = min(vals); f.base, f.hi_v = domain(vals)
        n = len(f.cells)
        # the narrowest cell: the knob's, or wider where a head needs it (its name, a gap, its last value: a long unit after the number)
        need = max(tw(c["_n"][1], f.size) + f.size + tw(FX.text(c["last_text"]), f.size) for c in f.cells)
        f.cols = min(int(k("cols")), n) if k("cols") else auto_cols(n, f.W, k("gap"), max(k("min_cell"), need))
        f.cw = (f.W - 16 - (f.cols - 1) * k("gap")) / f.cols
        if f.cw < k("min_cell"): raise Refused(f"small_multiples: the board is too narrow for {f.cols} cells in a row (a cell under {k('min_cell')} px)")
        f.H = 0

    def x(f, col, t):
        return 8 + col * (f.cw + f.k("gap")) + 4 + (f.cw - 8) * (t - f.t0) / (f.t1 - f.t0)


def cl_small_multiples(f, occ):
    d, size, W = f.d, f.size, f.W
    B = K.Boxes(W, 10 ** 6); o = []
    ph, gap = f.k("plot_h"), f.k("gap")
    o.append(K.head(B, d["title"], d["unit"], size, f.k("title_size")))
    y = 22 + size * 1.9
    hx = K.how_inline_x(d, d["title"], size, f.k("title_size"), W)
    if hx is not None: o.append(K.reading_line(B, d["how"], hx, 22, size, W - 8 - hx))   # the reading line on the head's own line: one header line
    elif d.get("how"):  # the chart's reading line (data "how", wbkit.reading_line) under the head, the key line and the cells below it
        how_y = 22 + size * 2.0
        o.append(K.reading_line(B, d["how"], 8, how_y, size, W - 16)); y = how_y + K.how_height(d["how"], size, W - 16) + size * 0.3
    key_x = 8
    if f.index:   # an index: the axis's words (an index from the first period) open the key line, under the head, which a long measure name may fill
        svg_i, tb, _ = K.words(B, f.index["label"], "the index's label", key_x, y, size, "var(--t-sec)", italic=True, max_w=W - 16)
        o.append(svg_i); key_x = tb[2] + size * 1.6
    if f.ref or f.target or f.index:  # the key: a pale line and the whole's words, a dashed level and the target's words
        if f.ref:
            o.append(K.line(key_x, y - size * 0.3, key_x + size * 2, y - size * 0.3, stroke="var(--t-sec)", w=2, op=0.55, role="legend"))
            svg_l, tb, _ = K.words(B, f.ref["label"], "the ref's label", key_x + size * 2.5, y, size, "var(--t-sec)", max_w=W / 2 - 40)
            o.append(svg_l); key_x = tb[2] + size * 1.6
        if f.target:
            o.append(f'<line x1="{key_x:.1f}" y1="{y - size * 0.3:.1f}" x2="{key_x + size * 2:.1f}" y2="{y - size * 0.3:.1f}" stroke="var(--t-sec)" stroke-width="1.2" stroke-dasharray="4 3" stroke-opacity="0.7" data-role="legend"/>')
            o.append(K.words(B, f.target["label"], "the target's label", key_x + size * 2.5, y, size, "var(--t-sec)", max_w=W - key_x - size * 3 - 8)[0])
        y += size * 1.2
    head_h = size * (2.95 if f.index else 1.7)   # an index: the change since the first period on a second line under the last value
    row_h = head_h + ph + size * 1.7 + 10
    n, cols = len(f.cells), f.cols
    rows = math.ceil(n / cols)
    yv = lambda top, v: top + ph - ph * (v - f.base) / (f.hi_v - f.base)
    for i, c in enumerate(f.cells):
        r, col = divmod(i, cols)
        x0 = 8 + col * (f.cw + gap)
        y0 = y + r * row_h
        hot = c["code"] in f.acc
        # the head: the name at the left, the last value at the right
        base_y = y0 + size * 1.05
        lt = FX.text(c["last_text"]); lw = tw(lt, size)
        o.append(K.txt(B, x0 + f.cw, base_y, size, "var(--accent)" if hot else "var(--t-title)", FX.entry(c["last_text"], "tspan", None), lw,
                       anchor="end", weight=700 if f.k("end_mark") == "on" else 400, tag=f"cell {c['code']} last value"))
        o.append(K.txt(B, x0, base_y, size, "var(--t-title)", c["_n"][0], tw(c["_n"][1], size), weight=700, tag=f"cell {c['code']} name"))
        if f.index:
            o.append(K.words(B, c["change"], f"cell {c['code']}'s change", x0 + f.cw, base_y + size * 1.25, size, "var(--t-title)", anchor="end", max_w=f.cw)[0])
        top = y0 + head_h
        bottom = top + ph
        if f.k("ticks") == "line": o.append(K.line(x0, bottom, x0 + f.cw, bottom, stroke="var(--t-title)", w=0.8, op=1))
        elif f.k("ticks") == "short":   # the scale's foot, middle and top as short grey ticks at the plot's left, no axis line
            for v in (f.base, (f.base + f.hi_v) / 2, f.hi_v):
                yt = yv(top, v)
                o.append(f'<line x1="{x0:.1f}" y1="{yt:.1f}" x2="{x0 + TICK_W:.1f}" y2="{yt:.1f}" stroke="var(--t-sec)" stroke-width="0.8" stroke-opacity="0.45" data-part="tick"/>')
        if f.index:   # the base: the first period's level, the rule a cell's line rises above or falls under
            yb = yv(top, INDEX_BASE)
            o.append(f'<line x1="{x0:.1f}" y1="{yb:.1f}" x2="{x0 + f.cw:.1f}" y2="{yb:.1f}" stroke="var(--t-sec)" stroke-width="0.8" stroke-opacity="0.6" data-part="index_base"/>')
        if f.target:
            ty = yv(top, f.target["v"])
            o.append(f'<line x1="{x0:.1f}" y1="{ty:.1f}" x2="{x0 + f.cw:.1f}" y2="{ty:.1f}" stroke="var(--t-sec)" stroke-width="1.2" '
                     f'stroke-dasharray="4 3" stroke-opacity="0.7" data-part="target" data-role="goal"/>')
        if f.ref:
            line = " ".join(f"{f.x(col, t):.1f},{yv(top, v):.1f}" for t, v, _ in f.ref["pts"])
            o.append(f'<polyline points="{line}" fill="none" stroke="var(--t-sec)" stroke-opacity="0.55" stroke-width="2" stroke-linejoin="round" '
                     f'stroke-linecap="round" data-part="ref" data-role="ref"/>')
        ink = "var(--accent)" if hot else "var(--t-body)"
        line = " ".join(f"{f.x(col, t):.1f},{yv(top, v):.1f}" for t, v, _ in c["pts"])
        o.append(f'<polyline points="{line}" fill="none" stroke="{ink}" stroke-width="{f.k("line_w")}" stroke-linejoin="round" '
                 f'stroke-linecap="round" data-code="{esc(c["code"])}"/>')
        t, v, _ = c["pts"][-1]
        if f.k("end_mark") == "on":   # the end dot; an accent cell's larger, in the accent, ringed in white over the line
            ring = ' stroke="var(--bg)" stroke-width="1.5"' if hot else ""
            o.append(f'<circle cx="{f.x(col, t):.1f}" cy="{yv(top, v):.1f}" r="{4.5 if hot else 3}" fill="{ink}"{ring} data-code="{esc(c["code"])}" data-part="end"/>')
        # the first and the last period under a cell with no cell below it
        if i + cols >= n:
            (a_svg, a_t), (b_svg, b_t) = f.per
            o.append(K.txt(B, x0, bottom + size * 1.3, size, "var(--t-sec)", a_svg, tw(a_t, size), tag=f"cell {c['code']} first period"))
            o.append(K.txt(B, x0 + f.cw, bottom + size * 1.3, size, "var(--t-sec)", b_svg, tw(b_t, size), anchor="end", tag=f"cell {c['code']} last period"))
    y += rows * row_h
    # the change notes (a column page): each end member's change between the two periods, under the grid, one line each in ink, the leader-less
    # note marked for layer 1's change check (as change_dots marks its end notes' heads)
    for n in f.notes:
        y += size * 1.5
        segs = K.segs(n["head"], "change note")
        shown = FX.wide(n["a"])
        if not re.fullmatch(r"fact:\w+(\.n|\.r)?", shown):   # a src the check reads as its fact only bare, .n or .r: the note as words, unmarked
            o.append(K.words(B, n["head"], f"change note {n['code']}", 8, y, size, "var(--t-title)", weight=700, max_w=W - 16)[0]); continue
        inner = "".join(FX.entry(src, "tspan", None) if src else esc(t) for t, src in segs)
        o.append('<g data-notes="change">' + K.txt(B, 8, y, size, "var(--t-title)", inner, tw(K.plain(n["head"], "change note"), size), weight=700,
                                                   tag=f"change note {n['code']}", style=f' data-cmp="change" data-a="{esc(shown)}"') + "</g>")
    lns = d.get("lines") or []
    if not isinstance(lns, list): raise Refused(f"small_multiples: lines is {lns!r}; lines is a list of segment lists")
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


SMALL_MULTIPLES_LAYERS = dict(small_multiples=(cl_small_multiples, None))
SMALL_MULTIPLES_SVG = ["small_multiples"]


def draw(h):
    f = Frame(h)
    inner = cl_small_multiples(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "small_multiples"), f.W, f.H
