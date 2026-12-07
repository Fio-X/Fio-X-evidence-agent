"""stacked100 layer: one 100% stacked bar per place, its parts (a few groups of one dimension's leaves) left to right, in
rankbar.py's layer style, with the rules of the old route's stacked_bar_100 ported (runtime/pi/viz.mjs renderStackedBar100):
the highlighted part first and in the accent (or its tint), the others in neutral greys of distinct lightness so no two
neighbours share a fill; the bars in layer 1's order (its lines say that order, by total). Key (_key): one row of the parts'
colour keys above the bars, each drawn part a swatch of its fill and its name (data-part="legend" on the swatch, its name the
<text> right after it), left to right in the bars' order of parts, set from the bars' left edge (from the picture's left
where the row is wider); a part no bar draws has no colour on the page and no key. A row too wide shrinks step by step: the
gaps from KEY_GAP to KEY_GAP_MIN, then the key's type from knob size to that knob's lower bound (11 px, the page floor). A
row too wide even then is no key at all (key fallback, said on the picture as data-key="key_fallback" on g[data-part=key],
the page's own word a run reader such as page-used reads off the page; a key drawn says data-key="row"): each part named directly as before the key, over its
segment of the first bar, else inside its widest segment of any bar, else on a row above the names with a leader down to
its segment of the topmost bar drawing it (_labels).
A key that only repeats the names on the bars is no key either (data-key="direct"): where every drawn part's name stands over its
segment of the first bar or inside a segment (as the names stand with no key, the highlighted one's paren included), the row goes,
as the newspaper labels the bands directly and keys none (a key beside direct labels names each part twice); one part named
nowhere on the bars keeps the whole row (every part keyed, in the bars' order, so the row still reads as the bars do). Drawn
with no key, each drawn part's name is checked as placed on the picture (refused where one is missing).
Direct labels (_labels): with a key, a part's name also stands over its own segment of the first bar where it fits there,
else once inside its widest segment of any bar where it fits there (padded, and clear of the reference tick), else the key
alone names it: each part named once on the bars, never on every bar (the newspaper's habit: label each band where it is
widest). By default
only the highlighted part's share printed, in a column past the bars' 100% end (values highlight_column), or each segment's
share inside it where it fits (values in_bar; with no key a segment holding its part's name prints the name and the share in
one text; a share too thin for its segment at the label size stands right of its bar's end after a swatch of its segment's fill,
the bars narrowed for it: _outs); a part with no value above zero draws no segment. Every printed number is a ledger
entry printed with FX.entry; every name is the request's label marked with its name row.

hero.data (the data shape this leaf eats; on a column frame page, the hero's leaves.stacked100, run.py leaf): {
  "title": segs, "unit": segs,                      # the unit is written once, in the head
  "bar_kind": "place", "part_kind": <kind>,         # name rows: a bar's place, a part's name:zh_names:<kind>:<code>
  "part_kinds"?: {code: kind},                      # a part of another kind (a use beside the sources) by its own kind's row
  "parts": [code, ...],                             # the parts in layer 1's order (two or more, each once)
  "bars": [{"code": code,                           # one bar per place, in layer 1's order (the leaf sorts nothing)
            "total": series src | [series src, ...],  # the place's total row: the bar's 100% (a list: the places pooled, its sum)
            "label": segs?,                         # a bar that is no place (the pooled whole): its name as words, not a name row
            "total_text": ledger src?,              # the total printed in a column before the bar (every bar or none)
            "cells": {part: [series src, ...]},     # the leaf rows of each part the request holds: each cell's own
                                                    # width is its value over the total; no part's value is computed here
            "share_text": {part: ledger src}}],     # the printed share of each part drawn (layer 1's fact)
  "empty": [{"bar": code, "part": code}]?,          # a part of a bar with no row at all: no segment, back in
                                                    # Frame.dropped as ("<bar>:<part>", "no row")
  "zero": [{"bar": code, "part": code,              # a part of a bar whose every row is 0, declared by layer 1 (which
            "cells": [series src, ...]}]?,          # says it in a line): no segment and no drop; each cell must be 0
  "total_head": segs?,                              # the total column's head, when the bars print their totals
  "others": {"head": segs, "codes": [code, ...]}?,  # the places left out of the bars, named under the picture in the
                                                    # order given (layer 1's), each by its label
  "rest": {"code": code, "label": segs}?,           # the last part is the residual (the smallest parts merged by layer 2): drawn
                                                    # last, a grey of the others' turn, named by its words; never highlighted
  "accent_only": [code, ...]?,                      # a story page: the highlighted part in the accent only where it is listed, else in ink (wbkit.accent_only)
  "fills": {code: fill}?,                           # a story page: each part's colour on the whole page (story.page_fills, wbkit.page_fills_of),
                                                    # in place of the turn of greys; the highlighted part in the accent keeps its own look
  "ref": {"label": segs}?,                          # a tick at the highlighted part's pooled share over the bars drawn (the sum
                                                    # of its cells over the sum of the totals), its label (the share's entry) under them
  "how": segs?,                                     # the chart's reading line under the head, over the key and the bars (wbkit.reading_line)
  "lines": [segs, ...]?, "footnote": segs?}         # layer 1's lines under the picture, one line each (a line opening on
                                                    # {"word": "line.note"} is the chart's note: first, in ink)
  "lines_cmp": [{"rel": "times"|"diff", "a": src, "b": src} | None, ...]?           # each line's quantity relation (wbkit.cmp_mark), one a line
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
A part whose every cell is 0 and that layer 1 did not declare zero draws no segment and goes back in Frame.dropped as
("<bar>:<part>", "zero"); a declared zero draws none and is no drop.
Conservation (refuses): a bar's cells, laid end to end, end off its total by more than knob tol of the total (a leaf left out,
or one counted twice).
Colours: one hue, the accent's. --accent the highlighted part, GREYS the others in turn (three neutral greys, R = G = B, CIE
L* 84.6, 30.2, 58.3: each 26 or more from the others, so any two that meet differ on a thin bar too, none within 6 of the
empty track's --empty, L* 91, which reads as no data; each 68 or more in CIE76 delta E from the accent), --t-title ink, --t-sec the lines and the note, --bg the gaps between segments and a text on
the accent or on the dark grey (INK; --t-dark on every other fill). Each segment names the part it draws (data-code), so
the page's accent check knows the accent's entity.
Subject (_subject): where the core's comparison of the highlighted part's share (knobs.comparisons) names a first that is a
bar drawing that part, only that bar's highlighted segment takes the accent; every other bar's takes TINT (the accent mixed
into white: the same hue, lighter, so the part reads as one across the bars and the subject's segment stays the one focal
point), the subject's name alone is bold, the share column's head is ink, and the highlighted part's key (a TINT swatch, so
the one accent stays the segment's) is followed by the word table's paren around accent.subject_tint (which names the subject
by its name row as the red one, the others as the light red). With no such first (no comparison from the core), every bar's
highlighted part takes the accent, its key swatch too. With no key (fallback or direct) the highlighted part's direct name is followed by
the paren around accent.subject instead.
Note (_share_note): one short line under the bars in small grey type, the place first on the highlighted part's share above
the second (data-cmp next, in g[data-notes]), only where the shares' ledger values order the first two strictly and print
them apart and the core's comparison (knobs.comparisons) names the same two, with the scope phrase where its set is scoped;
else none.
Refuses: no bars, fewer than two parts, a part twice, a bar twice, a negative cell, a cell whose series the request lacks, a
drawn part with no share_text, a part in none of cells, empty and zero, a zero cell that is not 0 or a zero also empty, a highlight that is no part, a digit in a literal word, a text
that leaves the picture or overlaps another, a board too narrow (plot under 160 px), an others line over 3 lines.
Layer part_whole (WholeFrame): the same leaf under its own knobs (WHOLE), so a story page may draw the whole as one bar beside the places'
bars (a page draws each leaf once); its shares print inside the segments by default."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wbkit as K
from wbkit import FX, prod, Refused, esc, tw
import words as WD

NODE = "stacked100"
# The others' greys: neutral (R = G = B, no hue at all), so the page holds one hue, the accent's (the editorial rule: one accent,
# everything else grey; the teal and violet greys of before read as two more hues). Lightest, darkest, middle in turn: L* 84.6,
# 30.2, 58.3, each 26 or more from the others, so with a fourth grey part the first grey meets the third and still differs.
# Before, SCMP's #ccc / #999 / #666 (L* 82 / 63 / 43, steps of 19-20, as ColorBrewer's 4-class Greys, L* 82 / 62 / 35) read as
# one grey where a thin band of the middle one met the light one: the lightness step a mark needs to be told apart grows as
# the mark shrinks (Stone, Szafir and Setlur 2014, colour difference by mark size), so the steps here are as wide as the room
# allows. The room: the lightest stays 6.3 from --empty's 90.9 (the empty track reads as no data), the middle keeps --t-dark
# text at WCAG AA (4.95:1), the darkest stays well above the ink's L* 16 so it does not read as text or outweigh the accent;
# beside the accent (L* 47, chroma 68) each grey is 68 or more in CIE76 delta E. A text on a grey takes INK's colour:
# --t-dark on the light and middle greys (11.1:1, 4.95:1), --bg on the dark one (9.3:1; --t-dark there 1.8:1).
# tokens.css stays as every other page has it.
GREYS = list(K.PART_GREYS)   # the page's category greys (wbkit.PART_GREYS, story.page_fills hands them across a page's charts)
INK_FILL = K.PART_INK   # the highlighted part where it is not the page's subject (data.accent_only): the ink, darker than every grey
INK = {"var(--accent)": "var(--on-accent,var(--bg))", "#474747": "var(--bg)", INK_FILL: "var(--bg)"}  # a fill whose text is --bg; every other fill's is --t-dark
# The highlighted part of every bar but the subject's: the accent's own tint (same hue, mixed into white), so the part reads as
# one across the bars and the subject's full accent is the page's one focal point.
TINT = "color-mix(in srgb, var(--accent) 40%, #ffffff)"
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"), bar_h=(18, (12, 30, 1), "bar height in px"),
    pitch=(26, (18, 44, 1), "distance between two bars' tops in px"), label_pad=(4, (2, 10, 1), "px between an in-bar text and its segment's edges"),
    highlight=("", None, "code of the part drawn first and in the accent; none = the first part"),
    values=("highlight_column", ("highlight_column", "in_bar"), "the highlighted part's share in a column past the bars, or each share inside its segment"),
    tol=(1e-5, (0, 0.001, 1e-6), "conservation tolerance, as a share of a bar's total"))
# The same leaf as a second layer of one page (a story page draws each leaf once): the whole as one 100% bar (a page's pooled
# parts, or one place's own), its own knobs under its own name, each segment's share printed inside it by default.
WHOLE = "part_whole"
prod.KNOBS[WHOLE] = dict(prod.KNOBS[NODE], values=("in_bar", ("highlight_column", "in_bar"), "the highlighted part's share in a column past the bars, or each share inside its segment"))


def _codes(v, what):
    if not isinstance(v, list) or not v or not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in v):
        raise Refused(f"stacked100: {what} is {v!r}; a list of codes, for example ['fossil', 'renewable']")
    twice = sorted({c for c in v if v.count(c) > 1})
    if twice: raise Refused(f"stacked100: {what} names {twice} twice")
    return list(v)


def _bar_name(b, kind):
    """(svg, plain) of a bar's name: the place's name row, or (a bar that is no place: the pooled whole) its label's segments."""
    if b.get("label") is None: return K.named(b["code"], kind)
    sg = K.segs(b["label"], f"bar {b['code']} label")
    return "".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in sg), K.plain(b["label"], f"bar {b['code']} label")


class Frame:
    def __init__(f, h, node=NODE):
        d = h["data"]; k = lambda n: K.knob(h, node, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        parts = _codes(d.get("parts"), "parts")
        if len(parts) < 2: raise Refused("stacked100: a composition holds two parts or more")
        bars = [dict(b) for b in (d.get("bars") or [])]
        if not bars: raise Refused("stacked100: the spec holds no bars")
        _codes([b.get("code") for b in bars], "the bars' codes")
        rest = d.get("rest")
        if rest is not None and not (isinstance(rest, dict) and set(rest) == {"code", "label"} and parts and rest["code"] == parts[-1]):
            raise Refused(f"stacked100: rest is {rest!r}; {{'code': the last part, 'label': segs}} (the residual is drawn last)")
        f.rest = rest["code"] if rest else None
        hl = K.check_codes(NODE, k("highlight"), set(parts)) if k("highlight") else {parts[0]}
        if f.rest in hl: raise Refused("stacked100: the residual is never the highlighted part")
        if len(hl) > 1: raise Refused("stacked100: highlight names one part")
        f.hl = next(iter(hl))
        f.order = [f.hl] + [p for p in parts if p != f.hl]  # the highlighted part first, the others in layer 1's order
        f.fill = {f.hl: "var(--accent)", **{p: GREYS[i % len(GREYS)] for i, p in enumerate(p for p in f.order if p != f.hl)}}
        empty = d.get("empty") or []
        if not isinstance(empty, list) or not all(isinstance(e, dict) and set(e) == {"bar", "part"} for e in empty):
            raise Refused(f"stacked100: empty is {empty!r}; a list of {{'bar': code, 'part': code}}")
        none = {(e["bar"], e["part"]) for e in empty}
        zero = d.get("zero") or []
        if not isinstance(zero, list) or not all(isinstance(z, dict) and set(z) == {"bar", "part", "cells"} for z in zero):
            raise Refused(f"stacked100: zero is {zero!r}; a list of {{'bar': code, 'part': code, 'cells': [series src]}}")
        zeros = {(z["bar"], z["part"]) for z in zero}
        if zeros & none: raise Refused(f"stacked100: {sorted(zeros & none)} are both empty and zero; no row is no zero")
        for z in zero:
            if not isinstance(z["cells"], list) or not z["cells"]: raise Refused(f"stacked100: zero {z['bar']}:{z['part']} names no cell")
            if any(K.val(c) != 0 for c in z["cells"]): raise Refused(f"stacked100: zero {z['bar']}:{z['part']} has a cell that is not 0")
        f.dropped, f.rows = [], []
        tol = k("tol")
        for b in bars:
            code, cells = b["code"], b.get("cells") or {}
            # a bar's 100%: its total row, or (the pooled whole) the sum of several places' total rows
            tots = b.get("total") if isinstance(b.get("total"), list) and b.get("total") else [b.get("total")]
            total = sum(K.val(t) for t in tots)
            if total <= 0: raise Refused(f"stacked100: bar {code}'s total is {total}; a 100% bar needs a total above zero")
            off = sorted(set(cells) - set(parts))
            if off: raise Refused(f"stacked100: bar {code} has cells of {off}, which are no parts")
            segs, end, hlv = [], 0.0, 0.0
            for p in f.order:
                if (code, p) in zeros:
                    if p in cells: raise Refused(f"stacked100: zero names {code}:{p}, which has cells")
                    continue  # declared 0 by layer 1 and said under the picture: data, not a drop
                if (code, p) in none:
                    if p in cells: raise Refused(f"stacked100: empty names {code}:{p}, which has cells")
                    f.dropped.append((f"{code}:{p}", "no row")); continue
                if p not in cells or not isinstance(cells[p], list) or not cells[p]:
                    raise Refused(f"stacked100: bar {code} has no cells of part {p}; a part with no row is named in empty")
                vals = [K.val(s) for s in cells[p]]
                if any(v < 0 for v in vals): raise Refused(f"stacked100: bar {code} part {p} has a negative cell; a share cannot be drawn")
                if not any(v > 0 for v in vals):
                    f.dropped.append((f"{code}:{p}", "zero")); continue
                if p not in (b.get("share_text") or {}): raise Refused(f"stacked100: bar {code} part {p} has no share_text (the ledger entry its share prints from)")
                K.ent(b["share_text"][p])
                # the segment runs from where the previous one ended, each cell its own value over the bar's total
                x0 = end
                for v in vals: end += v / total
                if p == f.hl: hlv = sum(vals)
                segs.append((p, x0, end))
            if not segs: raise Refused(f"stacked100: bar {code} draws no segment")
            if abs(end - 1.0) > tol: raise Refused(f"stacked100: bar {code}'s cells end at {end:.6f} of its total, not 1 (tolerance {tol:g})")
            tt = K.ent(b["total_text"]) if b.get("total_text") else None
            f.rows.append(dict(code=code, segs=segs, share=b.get("share_text") or {}, total=tt, name=_bar_name(b, d.get("bar_kind", "place")),
                               hlv=hlv, tot=total))
        with_total = [r["total"] is not None for r in f.rows]
        if any(with_total) and not all(with_total): raise Refused("stacked100: total_text is on some bars only; every bar prints its total or none")
        f.totals = all(with_total)
        if f.totals and not d.get("total_head"): raise Refused("stacked100: the bars print their totals and total_head is missing")
        f.part_kind = K.need(d, "part_kind")
        # a part of another kind than part_kind (the uses beside the sources: part_kinds {code: kind}) is named by its own kind's row
        kinds = d.get("part_kinds") or {}
        if not isinstance(kinds, dict) or not all(isinstance(k, str) and k for k in kinds.values()): raise Refused("stacked100: part_kinds is no {part: kind}")
        f.kind_of = lambda p: kinds.get(p, f.part_kind)
        f.part_names = {p: K.named(p, f.kind_of(p)) for p in parts if p != f.rest}
        if f.rest:  # the residual (the smallest parts merged, layer 2's) is named by its label segs, never by a name row of its own code
            sg = K.segs(d["rest"]["label"], "rest label")
            f.part_names[f.rest] = ("".join(FX.entry(x, "tspan", None) if x else esc(t) for t, x in sg), K.plain(d["rest"]["label"], "rest label"))
        f.key_names = dict(f.part_names)
        # a story page (data.accent_only, story.accent_only): the highlighted part keeps the accent only where it is the page headline's
        # subject; another (a use the flow's bar leads with) is drawn in ink, first and bold, so red keeps one meaning on the page
        f.ink = f.hl not in K.accent_only(NODE, d, {f.hl})
        if f.ink: f.fill[f.hl] = INK_FILL
        # a story page's category colours (data.fills, story.page_fills): each part the colour it has in every chart of the page; the
        # highlighted part in the accent keeps the accent's own look (its tint in the other bars, below)
        for p, v in K.page_fills_of(NODE, d).items():
            if p in f.fill and not (p == f.hl and not f.ink): f.fill[p] = v
        f.subject = None if f.ink else _subject(f)
        if f.subject:  # one accent segment; the others' highlighted part in the accent's tint, its key saying which is red
            f.fill[f.hl] = TINT
            segs = [{"name": f.hl, "kind": f.kind_of(f.hl)}] + K._finding_word("paren", v=K._finding_word(
                "accent.subject_tint", name=[{"name": f.subject, "kind": d.get("bar_kind", "place")}]))
            f.key_names[f.hl] = (K.finding_html(segs), K.finding_plain(segs))
        f.name_w = max(tw(r["name"][1], f.size) for r in f.rows) + 14
        f.column = k("values") == "highlight_column"
        if f.column:
            texts = [K.ent(r["share"][f.hl])[1] for r in f.rows if f.hl in r["share"] and any(s[0] == f.hl for s in r["segs"])]
            f.col_w = max([tw(K.named(f.hl, f.kind_of(f.hl))[1], f.size)] + [tw(t, f.size) for t in texts]) + 14
        else:
            f.col_w = 0
        f.tot_w = (max([tw(K.plain(d["total_head"], "total head"), f.size)] + [tw(r["total"][1], f.size) for r in f.rows]) + 14) if f.totals else 0
        f.out_w = 0   # px right of the bars for the shares that clear no place inside their segment (_outs): settled as the bars narrow
        for _ in range(OUT_TRIES):
            f.x0, f.x1 = 8 + f.name_w + f.tot_w, f.W - 8 - f.col_w - f.out_w
            if f.x1 - f.x0 < 160: raise Refused("stacked100: the board is too narrow for the names, the bars and the share column (plot under 160 px)")
            f.ref = _ref(f)
            f.outs = _outs(f, f.size, k("label_pad"))
            need = max([_outs_w(f, f.rows[i], ps) for i, ps in f.outs.items()] + [0])
            if need <= f.out_w: break
            f.out_w = need
        else: raise Refused("stacked100: the shares too thin for their segments find no room right of the bars")
        f.key, f.key_size, f.key_gap = _key(f)
        # the names as they stand with no key: the highlighted part's direct name says which is red (with a subject)
        direct = dict(f.part_names)
        if f.subject:
            segs = [{"name": f.hl, "kind": f.kind_of(f.hl)}] + K._finding_word("paren", v=K._finding_word(
                "accent.subject", name=[{"name": f.subject, "kind": d.get("bar_kind", "place")}]))
            direct[f.hl] = (K.finding_html(segs), K.finding_plain(segs))
        f.key_mode = "row" if f.key is not None else "key_fallback"
        if f.key is None:
            f.part_names = direct
        else:  # a key that only repeats the names on the bars is dropped: every drawn part named over or inside a segment
            keyed, f.part_names = f.part_names, direct
            if set(_labels(f, f.size, k("label_pad"))) >= set(_drawn(f)):
                f.key, f.key_mode = None, "direct"
            else:
                f.part_names = keyed
        f.H = 0


KEY_GAP = 16      # px between two key entries, as wide as the row allows
KEY_GAP_MIN = 8   # the gap a row too wide shrinks to (2 px a step) before its type does
KEY_PAD = 5       # px between a key's swatch and its name


def _drawn(f):
    """The parts some bar draws, in the bars' order of parts (a part no bar draws has no colour on the page)."""
    return [p for p in f.order if any(s[0] == p for r in f.rows for s in r["segs"])]


def _key(f):
    """(entries, key type size, gap) of the one key row, or (None, None, None) where it does not fit (the key fallback). entries =
    [(part, swatch x, name x)]: the drawn parts in the bars' order of parts, each a swatch (key size * 0.85 px square) and its
    name. The row starts at the bars' left edge, or at the picture's left (8 px) where it is wider than the room from there; a
    row wider than the picture (16 px in) shrinks its gaps 2 px a step down to KEY_GAP_MIN, then its type 0.5 px a step down to
    the lower bound of knob size's range (the page floor)."""
    drawn = _drawn(f)
    floor = prod.KNOBS[NODE]["size"][1][0]
    steps = [(f.size, g) for g in range(KEY_GAP, KEY_GAP_MIN - 1, -2)]
    sz = f.size
    while sz - 0.5 >= floor - 1e-9:
        sz -= 0.5; steps.append((sz, KEY_GAP_MIN))
    for size, gap in steps:
        sw = size * 0.85
        widths = [sw + KEY_PAD + tw(f.key_names[p][1], size) for p in drawn]
        total = sum(widths) + gap * (len(widths) - 1)
        x = f.x0 if f.x0 + total <= f.W - 8 else 8.0
        if x + total > f.W - 8: continue
        out = []
        for p, w in zip(drawn, widths):
            out.append((p, x, x + sw + KEY_PAD)); x += w + gap
        return out, size, gap
    return None, None, None


def _ref(f):
    """(x px, svg, plain) of the reference tick (data.ref {"label": segs}, the share's ledger entry among them): the highlighted part's pooled share over
    the bars drawn (the sum of its cells over the sum of the totals, never a mean of the bars' shares), a tick across the bars at it and
    its label under them; None with no ref. Refused when a bar has no row of that part (the pooled share would not be the bars')."""
    r = f.d.get("ref")
    if r is None: return None
    if not isinstance(r, dict) or set(r) != {"label"}:
        raise Refused(f"stacked100: ref is {r!r}; {{'label': segs}} with the pooled share's ledger entry among them")
    if any(c.endswith(f":{f.hl}") and why == "no row" for c, why in f.dropped):
        raise Refused("stacked100: a reference over bars one of which has no row of the highlighted part is no pooled share of the bars drawn")
    share = sum(x["hlv"] for x in f.rows) / sum(x["tot"] for x in f.rows)
    sg = K.segs(r["label"], "ref label")
    return _px(f, share), "".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in sg), K.plain(r["label"], "ref label")


def _subject(f):
    """The bar whose highlighted segment alone takes the accent: the first of the core's comparison of the highlighted part's
    share (wbkit.compared), where it is a bar that draws that part; else None."""
    c = next((K.compared(r["share"][f.hl]) for r in f.rows if r["share"].get(f.hl) and K.compared(r["share"][f.hl])), None)
    first = c and c.get("first")
    return first if any(r["code"] == first and any(s[0] == f.hl for s in r["segs"]) for r in f.rows) else None


def _share_note(f):
    """(segs, (relation, a_src, b_src)) of the note under the bars, or None (no note; the page is drawn all the same): the
    place first on the highlighted part's share above the second (wbkit.finding_side_top over the bars, each share's value
    the number of its fact's bare ledger entry, never a sum of cells), the second above every place after it, each printing
    differently. Only where every bar draws that part (none empty or zero), three bars or more, each from its own share
    entry; and only where the core's comparison of that share (wbkit.compared: the set the page check judges over, the
    request's other codes computed alike) names the same first and second, its scope phrase leading where it is scoped."""
    nodes = []
    for r in f.rows:
        src = r["share"].get(f.hl)
        if not src or not any(s[0] == f.hl for s in r["segs"]): return None
        try: nodes.append((r["code"], float(FX.text(src.removesuffix(".r").removesuffix(".n") + ".n").replace(",", "")), src))
        except (Refused, ValueError): return None
    top = K.finding_side_top(nodes) if len(nodes) >= 3 and len({n[2] for n in nodes}) == len(nodes) else None
    if not top: return None
    (a, _, a_src), (b, _, b_src) = top
    c = K.compared(a_src)  # the core's first and second must be these two; a scoped set says its scope (the word table's)
    if not c or (c.get("first"), c.get("second")) != (a, b) or (c.get("scoped") and K.FINDING_WORDS["scope"] not in WD.WORDS): return None
    nm = lambda c: {"name": c, "kind": f.d.get("bar_kind", "place")}
    pause = WD.WORDS[K.FINDING_WORDS["above"]][:1]  # the pause the above word opens with, after the scope phrase too
    scope = K._finding_word(K.FINDING_WORDS["scope"]) + [{"w": pause}] if c.get("scoped") else []
    segs = scope + [nm(a), {"w": " "}, {"src": a_src, "bold": True}] + K._finding_word(K.FINDING_WORDS["above"]) + \
        K._finding_word(K.FINDING_WORDS["paren"], v=[nm(b), {"w": " "}, {"src": b_src, "bold": True}])
    return segs, (K.FINDING_RELATION["note"], a_src, b_src)


def _px(f, at):
    return round(f.x0 + (f.x1 - f.x0) * at, 2)


def _seg_px(f, r):
    """{part: (left px, right px)} of a bar's segments, the last ending exactly at the 100% end."""
    last = len(r["segs"]) - 1
    return {p: (_px(f, a), f.x1 if j == last else _px(f, b)) for j, (p, a, b) in enumerate(r["segs"])}


LINE_GAP = 2      # px a text inside a segment keeps clear of the reference tick (bake refuses a text on a line)
QUARTER_TICK = 4  # px the 25/50/75% ticks stand under the last bar (no gridline across the bars: create-new 8 "no gridlines in hand-drawn charts", rules-1130 r16)
SMALL_SIZE = 14   # a share that clears no line inside its segment at the page's label size tries this size before it moves right of its bar (_outs; the page's text floor, scmp.SOURCE_PX: 12 until 12-01, rules-1130 r4)


def _lines(f):
    """x px of every vertical line across the bars: the reference tick alone (the quarters are short ticks under the bars, 12-01)."""
    return [f.ref[0]] if getattr(f, "ref", None) else []


def _fit_x(a, b, w, pad, xs):
    """The centre x of a text w px wide inside the segment a..b (pad px each side) that no line of xs crosses (LINE_GAP px clear),
    the nearest to the segment's middle: the middle, or just left or right of a line; None where no place fits (11-29: a 14 px share
    centred in its segment stood on the 50% line and the page stopped at the bake)."""
    lo, hi, mid = a + pad + w / 2, b - pad - w / 2, (a + b) / 2
    if lo > hi + 1e-9: return None
    cands = [min(max(mid, lo), hi)] + [x - LINE_GAP - w / 2 for x in xs] + [x + LINE_GAP + w / 2 for x in xs]
    ok = [c for c in cands if lo - 1e-9 <= c <= hi + 1e-9 and all(abs(x - c) >= w / 2 + LINE_GAP - 1e-9 for x in xs)]
    return min(ok, key=lambda c: abs(c - mid)) if ok else None


OUT_GAP = 8       # px between a bar's end and the first share moved out of it, and between two moved shares
OUT_PAD = 4       # px between a moved share's swatch and its text
OUT_TRIES = 6     # the room right of the bars is settled in at most this many passes (narrower bars can move more shares out)


def _fit_in(f, xa, xb, share, pad, xs):
    """(centre x, size) of a share alone inside the segment xa..xb clear of the lines xs: at the label size or else SMALL_SIZE; None
    where neither fits."""
    for s_ in (f.size, SMALL_SIZE) if f.size > SMALL_SIZE else (f.size,):
        x = _fit_x(xa, xb, tw(share[1], s_), pad, xs)
        if x is not None: return x, s_
    return None


def _outs(f, size, pad):
    """{row index: [part, ...]} of the shares (values in_bar) that clear no place inside their own segment (_fit_in), in the bar's order of
    parts: each stands right of its bar's end, after a swatch of its segment's fill, at the label size (12-01: such a share was left
    unprinted, q2's 3% residual; a number does not leave the page). A segment that prints its name inside (_labels "bar") holds its
    share too, so it is never one of them."""
    xs, out = _lines(f), {}
    for i, r in enumerate(f.rows):
        ps = [p for p, (xa, xb) in _seg_px(f, r).items() if _in_bar_text(f, r, p) and _fit_in(f, xa, xb, _in_bar_text(f, r, p), pad, xs) is None]
        if ps: out[i] = ps
    return out


def _outs_w(f, r, ps):
    """px the moved shares of one bar take right of its end: each a gap, a swatch, a pad and its text."""
    sw = f.size * 0.85
    return sum(OUT_GAP + sw + OUT_PAD + tw(_in_bar_text(f, r, p)[1], f.size) for p in ps)


def _in_bar_text(f, r, p):
    """(svg, plain) of what a segment prints inside itself in values in_bar: its share; None in a share column."""
    if f.column: return None
    return K.ent(r["share"][p])


def _labels(f, size, pad):
    """Where each drawn part's name stands on the picture, once: {part: ("head", x0, x1)} over its segment of the first bar where
    the name fits there (padded); else {part: ("bar", row, x0, x1)} inside its widest segment of any bar where the name (and in
    values in_bar the share after it) fits there, padded and clear of the reference tick (a line across the bars), the topmost
    on a tie. With a key that is all (a part too thin everywhere is named by the key alone). With no key (the fallback) a part
    too thin everywhere is {part: ("lead", row, x0, x1)}: named on a row above the names with a leader down to its segment of
    the topmost bar drawing it. A part no bar draws has no colour on the page and no label."""
    out, px = {}, [_seg_px(f, r) for r in f.rows]
    ref_x = f.ref[0] if getattr(f, "ref", None) else None
    for p in f.order:
        name_w = tw(f.part_names[p][1], size)
        if p in px[0] and name_w + 2 * pad <= px[0][p][1] - px[0][p][0]:
            out[p] = ("head",) + px[0][p]; continue
        best = None
        for i, (r, sp) in enumerate(zip(f.rows, px)):
            if p not in sp: continue
            share = _in_bar_text(f, r, p)
            need = name_w + 2 * pad + (tw(" " + share[1], size) if share else 0)
            a, b = sp[p]; wd = b - a
            if ref_x is not None and abs(ref_x - (a + b) / 2) <= need / 2: continue  # the tick would cross the text
            if need <= wd and (best is None or wd > best[1]): best = (i, wd)
        if best:
            out[p] = ("bar", best[0]) + px[best[0]][p]; continue
        if f.key is not None: continue
        top = next((i for i, sp in enumerate(px) if p in sp), None)
        if top is not None: out[p] = ("lead", top) + px[top][p]
    return out


def cl_stacked100(f, occ):
    d, size, W = f.d, f.size, f.W
    bh, pitch, pad = f.k("bar_h"), f.k("pitch"), f.k("label_pad")
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, d["title"], d["unit"], size, f.k("title_size"))]
    y = 22 + size * 1.6
    hx = K.how_inline_x(d, d["title"], size, f.k("title_size"), W)
    if hx is not None: o.append(K.reading_line(B, d["how"], hx, 22, size, W - 8 - hx))   # the reading line on the head's own line: one header line
    elif d.get("how"):  # the chart's reading line (data "how", wbkit.reading_line) under the head, the key and the bars below it
        how_y = 22 + size * 2.0
        o.append(K.reading_line(B, d["how"], 8, how_y, size, W - 16)); y = how_y + K.how_height(d["how"], size, W - 16) - size * 0.4
    labels = _labels(f, size, pad)
    vlines = _lines(f)
    lead_at = {}
    if f.key is not None:  # the key: one row over the bars, a swatch and a name per drawn part
        ks = f.key_size; y += ks * 1.2; sw = ks * 0.85; o.append('<g data-part="key" data-key="row">')
        for p, xs, xt in f.key:
            nm_svg, nm = f.key_names[p]
            o.append(f'<rect x="{xs:.1f}" y="{y - sw + 1:.1f}" width="{sw:.1f}" height="{sw:.1f}" fill="{f.fill[p]}" data-part="legend" data-role="legend"/>')
            o.append(K.txt(B, xt, y, ks, "var(--t-title)", nm_svg, tw(nm, ks), weight=700 if p == f.hl else 400, tag=f"key {p}"))
        o.append("</g>"); y += size * 0.6
    else:  # no key: none fits one row (key_fallback), or every drawn part is named on the bars (direct); said on the page
        o.append(f'<g data-part="key" data-key="{f.key_mode}"></g>')
        if any(at[0] == "lead" for at in labels.values()):  # a row of the thin parts' names over the names row, left to right in their segments' order, none over another
            y += size; ya = y; edge = f.x0
            for p in sorted((p for p, at in labels.items() if at[0] == "lead"), key=lambda p: labels[p][2] + labels[p][3]):
                nm_svg, nm = f.part_names[p]; w = tw(nm, size); cx = (labels[p][2] + labels[p][3]) / 2
                x = min(max(cx - w / 2, edge), f.x1 - w)
                o.append(K.txt(B, x, ya, size, "var(--t-title)", nm_svg, w, weight=700 if p == f.hl else 400, tag=f"part {p}"))
                lead_at[p] = (x, x + w, cx); edge = x + w + 10
            y += size * 0.5
    y += size
    for p in f.order:  # the names that fit over their own segment of the first bar
        if labels.get(p, ("",))[0] != "head": continue
        a, b = labels[p][1:]; nm_svg, nm = f.part_names[p]
        o.append(K.txt(B, (a + b) / 2, y, size, "var(--t-title)", nm_svg, tw(nm, size), anchor="middle",
                       weight=700 if p == f.hl else 400, tag=f"part {p}"))
    if f.totals:
        head = K.segs(d["total_head"], "total head")
        hsvg = "".join(FX.entry(sg, "tspan", None) if sg else esc(t) for t, sg in head)
        o.append(K.txt(B, f.x0 - 8, y, size, "var(--t-sec)", hsvg, tw(K.plain(d["total_head"], "total head"), size), anchor="end", tag="total head"))
    if f.column:
        nm_svg, nm = K.named(f.hl, f.kind_of(f.hl))
        o.append(K.txt(B, W - 8, y, size, "var(--t-title)" if f.subject or f.ink else "var(--accent)", nm_svg, tw(nm, size), anchor="end",
                       weight=700, tag="column head"))
    top = y + 8
    bottom = top + (len(f.rows) - 1) * pitch + bh
    # the quarters: a short tick under the last bar at 25, 50 and 75%, not a gridline across the bars (12-01, rules-1130 r16: q3's
    # three full-height quarter lines read as a grid); no tick prints a number of its own
    for q in (0.25, 0.5, 0.75):
        o.append(K.line(_px(f, q), bottom + 2, _px(f, q), bottom + 2 + QUARTER_TICK, stroke="var(--t-sec)", w=0.8, op=1))
    for p, (x0, x1, cx) in lead_at.items():  # each thin part's leader, under the bars: from its name down to its segment's top
        yb = top + labels[p][1] * pitch; yl = ya + size * 0.25 + 2
        xm = min(max(cx, x0), x1)  # the leader leaves the name over the segment, or at the name's nearer end
        o.append(f'<path d="M{xm:.1f},{yl:.1f} L{cx:.1f},{yl + size * 0.3:.1f} L{cx:.1f},{yb:.1f}" fill="none" stroke="var(--t-sec)" '
                 f'stroke-width="0.8" data-part="leader" data-code="{esc(p)}"/>')
    for i, r in enumerate(f.rows):
        y0 = top + i * pitch; yc = y0 + bh / 2 + size * 0.35
        o.append(K.txt(B, f.x0 - 6 - f.tot_w, yc, size, "var(--t-title)", r["name"][0], tw(r["name"][1], size), anchor="end",
                       weight=700 if f.subject in (None, r["code"]) else 400, tag=f"name {r['code']}"))
        if f.totals:
            o.append(K.txt(B, f.x0 - 8, yc, size, "var(--t-title)", r["total"][0], tw(r["total"][1], size), anchor="end", tag=f"total {r['code']}"))
        for p, (xa, xb) in _seg_px(f, r).items():
            fill = "var(--accent)" if p == f.hl and r["code"] == f.subject else f.fill[p]
            o.append(f'<rect x="{xa:.2f}" y="{y0:.1f}" width="{max(xb - xa, 0.0):.2f}" height="{bh}" fill="{fill}" stroke="var(--bg)" stroke-width="1" data-part="{esc(r["code"])}:{esc(p)}" data-code="{esc(p)}"/>')
            ink = INK.get(fill) or K.ink_on(fill)
            share = _in_bar_text(f, r, p)
            if labels.get(p, ("",))[:2] == ("bar", i):  # the part's name inside its widest segment (in_bar: its share after it)
                nm_svg, nm = f.part_names[p]
                svg_t, plain_t = (nm_svg + esc(" ") + share[0], nm + " " + share[1]) if share else (nm_svg, nm)
                x = _fit_x(xa, xb, tw(plain_t, size), pad, vlines)   # moved off the reference tick where its segment has room; else centred as before
                o.append(K.txt(B, (xa + xb) / 2 if x is None else x, yc, size, ink, svg_t, tw(plain_t, size), anchor="middle",
                               weight=700 if p == f.hl else 400, tag=f"part {p}"))
            elif share:  # the share alone: where no line crosses it, at the label size or else SMALL_SIZE; else right of the bar (_outs)
                at = _fit_in(f, xa, xb, share, pad, vlines)
                if at is not None:
                    x, s_ = at
                    o.append(K.txt(B, x, y0 + bh / 2 + s_ * 0.35, s_, ink, share[0], tw(share[1], s_), anchor="middle", tag=f"share {r['code']} {p}"))
        xo, sw = f.x1, size * 0.85
        for p in f.outs.get(i, []):   # the shares too thin for their segments, right of the bar's end, each after its segment's fill
            share = _in_bar_text(f, r, p); xo += OUT_GAP
            fill = "var(--accent)" if p == f.hl and r["code"] == f.subject else f.fill[p]
            o.append(f'<rect x="{xo:.1f}" y="{yc - sw + 1:.1f}" width="{sw:.1f}" height="{sw:.1f}" fill="{fill}" data-part="out" data-code="{esc(p)}"/>')
            xo += sw + OUT_PAD
            o.append(K.txt(B, xo, yc, size, "var(--t-title)", share[0], tw(share[1], size), tag=f"share {r['code']} {p} out"))
            xo += tw(share[1], size)
        if f.column and any(s[0] == f.hl for s in r["segs"]):
            t = K.ent(r["share"][f.hl])
            o.append(K.txt(B, W - 8, yc, size, "var(--t-title)", t[0], tw(t[1], size), anchor="end", tag=f"share {r['code']}"))
    y = bottom + 6
    if f.ref:  # the pooled share: a tick across every bar, its label under them, centred on it and kept inside the picture
        xr, rsvg, rplain = f.ref; rw = tw(rplain, size)
        # (12-03) the tick is the highlighted part's own colour (a colour keeps one meaning: ink is not a second colour for that part), lifted off its own
        # segments by a paper halo under it
        tick = "var(--accent)" if f.subject else f.fill[f.hl]
        o.append(f'<line x1="{xr:.2f}" y1="{top - 1:.1f}" x2="{xr:.2f}" y2="{bottom + 5:.1f}" stroke="var(--bg)" stroke-width="3.6" data-part="reference_halo"/>')
        o.append(f'<line x1="{xr:.2f}" y1="{top - 1:.1f}" x2="{xr:.2f}" y2="{bottom + 5:.1f}" stroke="{tick}" stroke-width="1.4" data-part="reference" data-code="{esc(f.hl)}"/>')
        y += size * 1.4
        o.append(K.txt(B, min(max(xr - rw / 2, 8), W - 8 - rw), y, size, "var(--t-title)", rsvg, rw, tag="reference"))
    note = _share_note(f)
    if note:  # one short note under the bars, marked for the page's comparison check (data-cmp)
        segs, (rel, a_src, b_src) = note; ns = max(11, size - 1); y += size * 1.5  # small grey type (11 px is the page floor)
        mark = f' data-cmp="{rel}" data-a="{esc(a_src)}" data-b="{esc(b_src)}"'
        o.append('<g data-notes="share">' + K.txt(B, 8, y, ns, "var(--t-sec)", K.finding_html(segs), tw(K.finding_plain(segs), ns),
                                                   tag="note", style=mark) + "</g>")
    others = d.get("others")
    if others:
        codes = _codes(others.get("codes"), "others.codes")
        head = K.segs(others.get("head"), "others head")
        line = [("".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in head), K.plain(others["head"], "others head"))]
        w_line, rows, sep = tw(line[0][1], size), [], WD.WORDS["list.sep"]
        for i, c in enumerate(codes):
            nm_svg, nm = K.named(c, d.get("bar_kind", "place"))
            piece = (nm_svg + (esc(sep) if i < len(codes) - 1 else ""), nm + (sep if i < len(codes) - 1 else ""))
            if w_line + tw(piece[1], size) > W - 16 and line: rows.append(line); line, w_line = [], 0.0
            line.append(piece); w_line += tw(piece[1], size)
        rows.append(line)
        if len(rows) > 3: raise Refused(f"stacked100: the places left out take {len(rows)} lines, 3 allowed")
        for ln in rows:
            y += size * 1.5
            o.append(K.txt(B, 8, y, size, "var(--t-sec)", "".join(p[0] for p in ln), sum(tw(p[1], size) for p in ln), tag="others"))
    lines = d.get("lines") or []
    if not isinstance(lines, list): raise Refused(f"stacked100: lines is {lines!r}; lines is a list of segment lists")
    cmps = d.get("lines_cmp") or [None] * len(lines)   # each line's quantity relation (wbkit.cmp_of), None where it states none
    if not isinstance(cmps, list) or len(cmps) != len(lines): raise Refused(f"stacked100: lines_cmp is {cmps!r}; one entry a line of lines")
    cmps = [K.cmp_of(c, f"stacked100 line {i + 1}") for i, c in enumerate(cmps)]
    # a line that opens on the word line.note is the chart's note (K.NOTE_WORD): drawn first, in ink, marked data-part="note"; the
    # rest are footnotes in grey, in their order
    for i, ln in sorted(enumerate(lines), key=lambda il: not K.is_note(il[1])):
        y += size * 1.5
        note = K.is_note(ln)
        a = K.words(B, ln, f"line {i + 1}", 8, y, size, "var(--t-title)" if note else "var(--t-sec)", max_w=W - 16, part="note" if note else None)[0]
        a = K.cmp_mark(a, cmps[i])   # a line stating a quotient or a difference of two facts: marked for layer 1's check
        o.append(f'<g data-part="note">{a}</g>' if note and a else a)
    if d.get("footnote"):
        y += size * 1.5
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    if f.key_mode == "direct":  # the key went because every drawn part is named: each name as placed on the picture, not as planned
        placed = {t.removeprefix("part ") for _, t in B.b if t.startswith("part ")}
        if not placed >= set(_drawn(f)): raise Refused(f"stacked100: no key, and {sorted(set(_drawn(f)) - placed)} named nowhere on the bars")
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:  # the final height: every text inside the picture
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


STACKED100_LAYERS = dict(stacked100=(cl_stacked100, None))
STACKED100_SVG = ["stacked100"]


class WholeFrame(Frame):
    """The part_whole layer's frame: the stacked100 leaf under its own knobs (WHOLE), one bar or more."""
    def __init__(f, h): super().__init__(h, WHOLE)


def draw(h):
    f = Frame(h)
    inner = cl_stacked100(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "stacked100"), f.W, f.H
