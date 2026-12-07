"""rankbar layer: a single-colour rank bar per row: name, bar, the number at the bar's tail, a share column, a last other row, in
column.py's layer style. The bar is drawn from the same series cell the printed number is the ledger text of.
hero.data: {"title": segs, "unit": segs, "share_head": segs?, "name_kind": "place"|<kind>,
  "rows": [{"code", "value": series src | [series src, ...], "value_text": src, "share_text": src?, "share_none": true?}],   # share_none: no cell for the row the column is measured from; a list: the bar is the cells' sum
  "other_row": {"name": segs, "value": series src, "value_text": src, "share_text": src?}?,      # for rows merged past max_rows
  "omit_tail": {"omit": segs, "lines": [segs, ...]}?,   # a long rank (12-06): the rows are the first ones only; under them one line of the omit words (its number a ledger entry), then the named rows past them as one line each
  "omit": segs?,                  # the words of the line that stands where rows are left out (a long rank folds only when these are given)
  rows[].rank: a position entry (fact:<key>)?   # the row's rank, printed in a column left of the names; where two rows' ranks are not next to each other (a tie is next to its own rank) the omit line stands between them (all rows or none give it; the gap needs omit)
  "how": segs?,                   # the chart's reading line under the head, over the rows (wbkit.reading_line)
  "key": [{"tone": "accent"|"ink", "codes": [row code, ...]}]?}   # the colour key under it: a swatch of each bar colour that names one row, and that row's name
A rank of more than fold_over rows with `omit` given folds to fold_to rows: the highest fold_to - 6, the highlighted row, the lowest
5, a line of the omit words where the rows are not next to each other (the rows kept are still the ledger's rows, in their order).
Colours: --accent the highlighted rows (highlight_row a comma list; or every bar when none is named, as before), --t-sec the others, --t-title ink.
data.accent_only (a story page: [the row its section's headline names first], story.accent_only): of the highlighted rows only those take the
accent; the others are drawn in ink (--t-title) and keep their bold name, so a section has one red bar. data.ink_only (a story page, story.accent_only):
of those only the ones it lists (the page headline's other end) stay in ink, the others take the mid grey (wbkit.mark_ink).
data.fills (a story page whose rows are categories another chart of the page draws: {code: fill}, story.page_fills, wbkit.page_fills_of):
each bar takes its category's colour on the page (the accent only for a code accent_only lists), so a part is one colour in every chart;
the highlighted rows stand out by their bold name alone (the others' names plain), never by a colour of their own; each bar carries its
data-code and its name stands beside it, so the row names are the colours' key.
Class look (knob class_cuts on; data.classes = {"cuts": [src, src]}, the two ledger entries fact:<axis>.tick<i> and .tick<j> of one axis fact, i < j,
that findings.class_cuts makes): a bar is pale neutral grey below the first cut, a darker neutral grey from the first cut to the second, a warm grey darker still
from the second (no red: the accent is the named rows' alone); the highlighted rows alone are in the accent (none named: no accent) and keep a bold name, the others' names are plain. cut_lines draws the cuts as vertical gridlines behind the bars,
labelled at the top with the tick's printed text (cut_labels on), or with the classes the lines part (cut_labels classes: the lowest class
named by its upper cut left of the first line, "under 20"; the middle one by both cuts right of it, "20 to under 40"; the highest by its lower
cut right of the second line, "40 and above"; the words map.class.*, the numbers the cuts' own tick entries; all on one line, every two names
CLASS_GAP px apart or more, each name after a swatch of its class's fill). A class look never leaves a grey step unnamed (q4 1129: a middle
tone whose name had no room read as an unlabelled step): where any of the three names has no room at the lines, or the lines carry the plain
tick texts (cut_labels on: centred on their lines or, where two cuts stand close, each against its own line away from the other) or nothing
(cut_labels off, no cut_lines), the three classes stand in one legend row over the bars (above the tick texts), each a swatch and its name; a
legend row wider than the picture refuses. Every bar carries its class (data-class); the chart marks which it drew, <g data-part="tiers"
data-key="row"> (the names at the lines) or "tier_fallback" (the legend row)); no gridline runs through a note's text or the omit line (it stops short of
the box). A note with "cmp" ({rel: times | diff, a, b: fact srcs}) states that quotient or difference of the two facts: its lines are
marked for layer 1's check (wbkit.cmp_mark). bar_scale fixed_axis: the axis runs from 0 up to the first tick step at or above the highest value (the step is the cuts'
ticks' own spacing), not to the highest value itself. end_notes on: data.end_notes = [{"code", "text": segs, "cmp"?}] (the highest row's and the
lowest row's note, each its code, the words built from ledger entries): the highest on its own line above the first bar, right-aligned
to the bar's tail with a 1 px tick down to the bar (wider than the room left of the tail: wrapped after its clause marks into lines, three
at most, the rows starting under the last); the lowest to the right of its value label on its row.
Refuses: no rows, a negative value, share_text missing while show_share is on, highlight_row not a row, rows merged and no other_row,
other_row's series not the merged rows' sum (1e-6), a board too narrow (bar under 80 px), a missing name, a digit in a literal, class_cuts on without data.classes or with cuts that are not ascending ticks of one axis or lie
above the longest bar, cut_lines, cut_labels or fixed_axis without class_cuts, class_cuts with rows merged, end_notes without data.end_notes or
a note whose row is not the highest or the lowest one drawn, a highest note over three lines, a note that leaves the picture or meets another text."""
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wbkit as K
from wbkit import FX, prod, Refused, esc, tw

prod.KNOBS["rankbar"] = dict(
    size=(13, (13, 16, 0.5), "label size px"), title_size=(16, (12, 22, 1), "chart name size px"), row_h=(28, (20, 44, 1), "row height px"),
    max_rows=(0, (0, 40, 1), "rows kept (0 = all); the rest merge into the last other row (needs other_row)"),
    fold_over=(20, (0, 80, 1), "a rank of more rows than this folds when the spec gives omit words (0 = never)"),
    fold_to=(16, (8, 40, 1), "rows a folded rank keeps: the highest ones, the highlighted row and the lowest 5"),
    sort=("value", ("value", "name", "given"), "row order"), show_share=("on", ("on", "off"), "share column at the right"),
    highlight_row=("", None, "row code drawn in the accent, the others grey"), width=(1140, (240, 1140, 10), "picture width in px"),
    class_cuts=("off", ("on", "off"), "colour the bars in three classes by data.classes' two cuts (three greys, the darkest warm; the highlighted rows alone in the accent)"),
    cut_lines=("off", ("on", "off"), "the class cuts as vertical gridlines behind the bars (needs class_cuts on)"),
    cut_labels=("on", ("on", "off", "classes"), "over each cut gridline: the tick's printed text (on), or the classes the lines part named at their sides (classes)"),
    end_notes=("off", ("on", "off"), "data.end_notes: the highest row's note above the first bar, the lowest row's right of its value"),
    bar_scale=("auto", ("auto", "fixed_axis"), "auto: the highest bar fills the track; fixed_axis: 0 to the first tick step at or above the highest value (needs class_cuts on)"))
NODE = "rankbar"
REL = 1e-6
FOLD_TAIL = 5  # the lowest rows a folded rank keeps
TOP = 54       # where the first row starts when nothing stands above it
TICK_SRC = re.compile(r"fact:([a-z0-9_]+)\.tick([0-9]+)")
NUM = re.compile(r"-?\d[\d,]*\.?\d*")
EDGE = 1e-9    # a value a hair under its cut (float noise of the tick's own product) still counts as at the cut
# the three class fills, lowest first, as the map's classes draw them on a story page (wbkit.STORY_CLASS_FILLS): a pale neutral grey, a
# darker neutral grey, a warm grey darker still; the accent itself is the highlighted (named) rows' alone, so red has one meaning in the chart
CLASS_FILLS = K.STORY_CLASS_FILLS
NOTE_GAP = 14  # between the lowest row's value label and its note
NOTE_LH, NOTE_LINES = 1.3, 3   # the highest row's note: its line height (x its size) and the most lines it wraps to (left of its bar's tail)
INK = K.INK_MARK   # a highlighted row the section's headline does not lead with (data.accent_only): dark ink, not the accent (wbkit.mark_ink: on a story page only the headline's other end)
HOW_GAP = 6    # px: more room under the reading line before what stands over the rows (the highest's note, the class names)
CLASS_KEYS = ("lo", "mid", "hi")   # the classes lowest first, as the map's legend marks them
LEGEND_GAP = 16   # px between two cells of the tier legend row (two cuts too close for names over their lines)
CLASS_GAP = 4  # px: the least room between two class names at the cut lines (their boxes as the first layer measures them)
SWATCH_GAP = 4  # px between a class name's swatch and its words at the cut lines
LAB_ROW = 20   # px a row of labels over the bars takes (the names or tick texts at the cut lines, the classes' legend row)
TEXT_FLOOR = 14   # px: the page's text floor (scmp.SOURCE_PX, 11-30): the class names and their legend row, two px under the labels, never under it
small = lambda size: min(size, max(TEXT_FLOOR, size - 2))   # the class names' size: never under the floor, never over the labels (rules-1130 r4: at the page's label size 14 they stood at 12)
lab_row = lambda size: max(LAB_ROW, math.ceil(small(size) * 1.15 + CLASS_GAP))   # a label row's px: its names' box (0.9 em up, 0.25 em down) and CLASS_GAP clear of the row under it


def cell(r):
    """The share column's cell of a row: its ledger entry, or none (a text with no ledger entry is no svg text) where the row is the one the
    column is measured from (share_none)."""
    return None if r.get("share_none") else K.ent(r["share_text"])


def tick_num(text):
    """The number a tick's printed text reads as (the text has no unit; thousands commas are dropped)."""
    m = NUM.search(text)
    if not m: raise Refused(f"rankbar: the tick text {text!r} holds no number")
    return float(m[0].replace(",", ""))


def cut_values(d, rows):
    """(raw low cut, raw high cut, tick step, [the two cuts' tick texts' entries]) of data.classes. Each cut is a ledger entry fact:<axis>.tick<i>
    of one axis fact, the first below the second; its raw value is the tick's printed number over the scale the rows' own printed values show
    (the bar's value text over its series value, a power of ten where it is close to one): geometry only, nothing here is printed from it."""
    c = d.get("classes")
    cuts = c.get("cuts") if isinstance(c, dict) else None
    if not isinstance(cuts, list) or len(cuts) != 2 or not all(isinstance(x, str) for x in cuts): raise Refused("rankbar: class_cuts is on and data.classes holds no two cuts")
    m = [TICK_SRC.fullmatch(x) for x in cuts]
    if not all(m): raise Refused("rankbar: a class cut is no tick of an axis fact (fact:<key>.tick<i>)")
    if m[0][1] != m[1][1]: raise Refused("rankbar: the two class cuts are ticks of two axes")
    n = [int(x[2]) for x in m]
    if not 0 < n[0] < n[1]: raise Refused("rankbar: the class cuts are not two ascending ticks")
    for x in cuts: K.ent(x)
    best = max((r for r in rows if r["_v"] > 0), key=lambda r: r["_v"], default=None)
    if best is None: raise Refused("rankbar: no row above 0 to read the cuts' scale from")
    p = tick_num(K.ent(best["value_text"])[1])
    if p <= 0: raise Refused("rankbar: the highest row prints no number above 0")
    ratio = p / best["_v"]; e = round(math.log10(ratio))
    scale = 10.0 ** e if abs(ratio / 10.0 ** e - 1) < 0.01 else ratio
    lo, hi = (tick_num(K.ent(x)[1]) / scale for x in cuts)
    if not 0 < lo < hi: raise Refused("rankbar: the class cuts are not ascending")
    return lo, hi, lo / n[0]


def end_notes(d, rows):
    """The notes of data.end_notes ([{"code", "text": segs}], one or two) placed: {"top": (segs, row 0), "low": (segs, the row's index)}. The note of
    the highest value stands above the first bar, the note of the lowest value on its own row; a code whose row is not drawn, or whose value is
    neither the highest nor the lowest drawn (the first row's and the last row's value), refuses."""
    got = d.get("end_notes")
    if not isinstance(got, list) or not 1 <= len(got) <= 2: raise Refused("rankbar: end_notes is on and data.end_notes holds no one or two notes")
    top, low = rows[0]["_v"], rows[-1]["_v"]
    out = {}
    for j, n in enumerate(got):
        if not isinstance(n, dict) or not isinstance(n.get("code"), str) or not isinstance(n.get("text"), list): raise Refused(f"rankbar: end note {j + 1} is no {{code, text}}")
        i = next((i for i, r in enumerate(rows) if r["code"] == n["code"]), None)
        if i is None: raise Refused(f"rankbar: end note {j + 1} names {n['code']}, a row that is not drawn")
        K.segs(n["text"], f"end note {j + 1}")
        cmp = K.cmp_of(n.get("cmp"), f"rankbar: end note {j + 1}")   # the note's quantity relation, where it states a multiple (wbkit.cmp_mark)
        v = rows[i]["_v"]
        if v == top and "top" not in out: out["top"] = (n["text"], 0, cmp, n["code"])
        elif v == low and "low" not in out: out["low"] = (n["text"], i, cmp, n["code"])
        else: raise Refused(f"rankbar: end note {j + 1} ({n['code']}) is not on the highest or the lowest row drawn")
    return out


CLAUSE_MARKS = "\uff0c\u3001\uff1b\uff1a,;"   # the Chinese comma, enumeration comma, semicolon and colon, and the Latin two
CLAUSE_END = re.compile(f"(?<=[{CLAUSE_MARKS}])")   # a wrapped note's line breaks after a clause mark where it can


def note_lines(sg, size, max_w, tag):
    """A note's lines within max_w px, the whole note one line when max_w is None: its clauses (each run of words up to a clause mark,
    CLAUSE_END, with the entries in it) packed whole into lines, so a number keeps its unit and no word stands alone on a line; a clause
    wider than max_w by itself breaks as wbkit.lay breaks words (an entry is one unit). Over NOTE_LINES lines refuses."""
    parts = K.segs(sg, tag)
    width = lambda ln: sum(tw(t, size) for t, _ in ln)
    if max_w is None or width(parts) <= max_w: lines = [parts]
    else:
        runs, cur = [], []
        for t, src in parts:
            for b in ([t] if src else [b for b in CLAUSE_END.split(t) if b]):
                cur.append((b, src))
                if not src and b[-1] in CLAUSE_MARKS: runs.append(cur); cur = []
        if cur: runs.append(cur)
        lines, line = [], []
        for run in runs:
            if line and width(line) + width(run) > max_w: lines.append(line); line = []
            if line or width(run) <= max_w: line = line + run
            else: *done, line = K.lay(run, size, max_w); lines += done   # a clause wider than the room breaks as words do
        if line: lines.append(line)
    if len(lines) > NOTE_LINES: raise Refused(f"rankbar: the {tag} takes {len(lines)} lines {max_w:.0f} px wide, {NOTE_LINES} allowed")
    return lines


def note_line(B, sg, x, y, size, anchor, tag, max_w=None):
    """A note: its words in ink, a ledger number bold (a name or a word plain), wrapped within max_w (note_lines), a line every NOTE_LH * size
    px under the one above; returns (svg, the box around its lines). Each line is its own <text> (the first layer measures a <text> as one
    line), each line's box is checked."""
    out, boxes, lines = [], [], note_lines(sg, size, max_w, tag)
    n = len(lines)
    for i, ln in enumerate(lines):
        ly = y + i * size * NOTE_LH
        if i < n - 1 and not ln[-1][1]: ln = [*ln[:-1], (ln[-1][0].rstrip(), None)]   # a wrapped line ends where its words end
        box = K.text_box(x, ly, size, sum(tw(t, size) for t, _ in ln), anchor)
        B.add(*box, tag + (f" line {i + 1}" if i else "")); boxes.append(box)
        body = "".join((f'<tspan font-weight="700">{FX.entry(s, "tspan", None)}</tspan>' if s.startswith("fact:") else FX.entry(s, "tspan", None)) if s else esc(t)
                       for t, s in ln)
        out.append(f'<text x="{x:.1f}" y="{ly:.1f}" font-size="{size}" text-anchor="{anchor}" fill="var(--t-title)">{body}</text>')
    return "".join(out), (min(b[0] for b in boxes), boxes[0][1], max(b[2] for b in boxes), boxes[-1][3])


def free_runs(x, y0, y1, boxes, gap=4):
    """The parts of the vertical line at x from y0 to y1 that stay `gap` clear of every box (x0, y0, x1, y1): [(from, to)]."""
    cut = sorted((b[1] - gap, b[3] + gap) for b in boxes if b[0] - gap < x < b[2] + gap)
    out, at = [], y0
    for a, b in cut:
        if a > at: out.append((at, min(a, y1)))
        at = max(at, b)
    if at < y1: out.append((at, y1))
    return [(a, b) for a, b in out if b - a > 6]   # a stub shorter than that is no line


def ent_rank(src):
    """(rank as a number, the entry's tspan, its text) of a position entry: the number is read from the ledger's own text, which must be a whole number above 0."""
    sv, t = K.ent(src)
    m = re.fullmatch(r"\D*(\d+)\D*", t.strip())
    if not m or int(m.group(1)) < 1: raise Refused(f"rankbar: the rank entry {src} prints {t!r}, no rank")
    return int(m.group(1)), sv, t


def rank_gaps(ranks):
    """The indexes n at which rows were left out between row n - 1 and row n of a list of ranks in order: a tie (the same rank again) leaves none out, and after k rows of one rank
    the next rank that follows them is that rank plus k (1, 1, 1, 4 is a rank with nothing left out)."""
    out, run = [], 1
    for n in range(1, len(ranks)):
        if ranks[n] == ranks[n - 1]: run += 1; continue
        if ranks[n] != ranks[n - 1] + run: out.append(n)
        run = 1
    return out


def bar_value(v, code):
    """A row's bar length: its series cell, or the sum of a list of them (a category that is the sum of its codes' rows, as a 100%
    bar's cells), each a series of the request; an empty list refuses."""
    if isinstance(v, list):
        if not v: raise Refused(f"rankbar: row {code} lists no series")
        return sum(K.val(s) for s in v)
    return K.val(v)


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.W, f.size, f.rh = d, k, k("width"), k("size"), k("row_h")
        kind = d.get("name_kind", "place")
        rows = [dict(r) for r in (d.get("rows") or [])]
        if not rows: raise Refused("rankbar: the spec holds no rows")
        share = k("show_share") == "on"
        for r in rows:
            r["_n"] = K.named_or_blank(r["code"], kind); r["_v"] = bar_value(r["value"], r["code"]); K.ent(r["value_text"])
            if share and not r.get("share_text") and not r.get("share_none"): raise Refused(f"rankbar: row {r['code']} has no share_text and show_share is on")
            if r["_v"] < 0: raise Refused(f"rankbar: row {r['code']} is negative; a bar cannot be drawn")
        f.hl = K.check_codes(NODE, k("highlight_row"), {r["code"] for r in rows}) if k("highlight_row") else set()
        f.acc = K.accent_only(NODE, d, f.hl)   # the highlighted rows in the accent; the other highlighted ones in ink
        f.fills = K.page_fills_of(NODE, d)     # a story page's category colours: they rule each bar's fill (class_cuts aside)
        rows.sort(key=(lambda r: r["_n"][1]) if k("sort") == "name" else (lambda r: 0) if k("sort") == "given" else (lambda r: -r["_v"]))
        if k("max_rows") and len(rows) > k("max_rows"):
            rest, rows = rows[int(k("max_rows")):], rows[: int(k("max_rows"))]
            o = d.get("other_row")
            if not o: raise Refused("rankbar: rows were merged into the other row and the spec gives no other_row")
            ov = K.val(o["value"])
            if abs(ov - sum(r["_v"] for r in rest)) > REL * max(abs(ov), 1.0): raise Refused(f"rankbar: other_row's series {ov} is not the merged rows' sum {sum(r['_v'] for r in rest)}")
            K.ent(o["value_text"])
            if share and not o.get("share_text"): raise Refused("rankbar: other_row has no share_text")
            rows.append(dict(code="_other", _nsegs=o["name"], _n=("", K.plain(o["name"], "other name")), value_text=o["value_text"], share_text=o.get("share_text"), _v=ov))
        f.omit, f.gaps = None, set()
        if not k("max_rows") and d.get("omit") and k("fold_over") and len(rows) > k("fold_over"):
            f.omit = K.plain(d["omit"], "omit words")
            tail, head = FOLD_TAIL, max(1, int(k("fold_to")) - FOLD_TAIL - 1)
            keep = [i for i, r in enumerate(rows) if i < head or i >= len(rows) - tail or r["code"] in f.hl]
            f.gaps = {n for n in range(1, len(keep)) if keep[n] != keep[n - 1] + 1}  # a line stands before the kept row n
            rows = [rows[i] for i in keep]
        f.rank_w = 0
        if any(r.get("rank") for r in rows):   # (12-06) ranked rows: the rank is printed, and a jump in the ranks is a gap line, so the rows never read as consecutive
            if not all(r.get("rank") and r["code"] != "_other" for r in rows): raise Refused("rankbar: rank is given for some rows and not all")
            for r in rows: r["_r"] = ent_rank(r["rank"])
            f.gaps = set(rank_gaps([r["_r"][0] for r in rows]))
            if f.gaps and not d.get("omit"): raise Refused("rankbar: the ranks of the rows are not consecutive and the spec gives no omit words")
            if f.gaps: f.omit = K.plain(d["omit"], "omit words")
            f.rank_w = max(tw(r["_r"][2], f.size) for r in rows) + 12
        f.tail = None
        t = d.get("omit_tail")
        if t is not None:
            if not isinstance(t, dict) or not isinstance(t.get("lines"), list): raise Refused("rankbar: omit_tail is {omit: segs, lines: [segs, ...]}")
            if f.omit: raise Refused("rankbar: omit_tail and a folded rank together")
            K.segs(t.get("omit"), "omit_tail omit")
            for j, ln in enumerate(t["lines"]): K.segs(ln, f"omit_tail line {j + 1}")
            f.tail = t
        f.rows, f.share = rows, share
        f.cc, f.lines, f.labels, f.fixed = k("class_cuts") == "on", k("cut_lines") == "on", k("cut_labels") != "off", k("bar_scale") == "fixed_axis"
        f.named = k("cut_labels") == "classes"
        if not f.cc and (f.lines or f.fixed): raise Refused("rankbar: cut_lines and fixed_axis need class_cuts on")
        if f.cc and any(r["code"] == "_other" for r in rows): raise Refused("rankbar: class_cuts with rows merged into the other row (its sum is no member)")
        f.cuts = cut_values(d, rows) if f.cc else None
        f.ends = end_notes(d, rows) if k("end_notes") == "on" else None
        f.step = f.cuts[2] if f.cc else None   # the ticks' own spacing
        # the classes a bar is drawn in (12-06, legend census 2c): a row the page highlights takes the accent or the ink, not its class's grey,
        # so a class whose every row is highlighted (q4's and q6's highest) has no bar in its fill and gets no swatch or name
        f.used = {class_of(f, r["_v"]) for r in rows if r["code"] not in f.acc and r["code"] not in f.hl} if f.cc else set()
        # the chart's reading line (data "how", wbkit.reading_line) under the head (and the share column's head), the rows' top below it
        f.how_y = 22 + f.size * 2.0 + (f.size * 1.5 if share and d.get("share_head") else 0)
        f.top0 = max(TOP, f.how_y + K.how_height(d.get("how"), f.size, f.W - 16) - f.size * 0.9 + HOW_GAP) if d.get("how") else TOP
        # the colour key (data "key"): one row of swatches, each a colour a bar is drawn in and the name of the row it marks, over the rows
        f.key = key_cells(d.get("key"), {r["code"] for r in rows}, d.get("name_kind", "place"))
        f.key_y = f.top0 + f.size if f.key else 0
        if f.key: f.top0 += lab_row(f.size)
        f.name_w = max(tw(r["_n"][1], f.size) for r in rows) + 14 + f.rank_w
        tail_w = max(tw(K.ent(r["value_text"])[1], f.size) for r in rows) + 10
        share_w = (max(tw(cell(r)[1], f.size) for r in rows if cell(r)) + 12) if share else 0
        f.bar_w = f.W - f.name_w - tail_w - share_w - 20
        if f.bar_w < 80: raise Refused("rankbar: the board is too narrow for the bar and the columns")
        # the highest row's note stands right-aligned to its bar's tail, so it wraps within the room left of the tail (8 px from the
        # picture's edge), and the rows start under as many lines as it takes: a longer note pushes the rows down, never off the picture
        f.note_n = len(note_lines(f.ends["top"][0], f.size, f.tail0() - 8, "end note (highest)")) if f.ends and f.ends.get("top") else 0
        f.note_h = round(f.size * 1.2 + 10 + (f.note_n - 1) * f.size * NOTE_LH) if f.note_n else 0
        # the class names: at the cut lines (cut_labels classes, all three with room) or, else, the classes' legend row over the bars; a class
        # look never leaves a grey step unnamed (q4 1129: a rank's middle tone had no name where its name had no room between the lines)
        f.plan, f.places, f.fallback = None, None, False
        if f.cc:
            xs = [f.name_w + 8 + c / f.axis() * f.bar_w for c in f.cuts[:2]]
            if f.lines and f.named:
                f.plan = class_names(d["classes"]["cuts"], xs, small(f.size), 8, f.W - 8)
                if f.plan is not None: f.plan = [p for p in f.plan if CLASS_KEYS.index(p[3]) in f.used]   # a class no bar is drawn in names nothing
            if f.lines and f.labels and not f.named:
                f.places = tick_places(xs, [tw(K.ent(src)[1], small(f.size)) for src in d["classes"]["cuts"]], 8, f.W - 8)
            f.fallback = f.plan is None and bool(f.used)   # every bar highlighted: no grey step to name
        f.lab_h = (lab_row(f.size) if f.plan or f.places else 0) + (lab_row(f.size) if f.fallback else 0)
        f.T = f.top0 + f.note_h + f.lab_h
        f.oh = round(f.rh * 0.75)
        f.H = int(f.T + f.rh * len(rows) + f.oh * len(f.gaps) + (tail_oh(f) + f.rh * len(f.tail["lines"]) if f.tail else 0) + 14)


def tail_oh(f):
    """The height of the omit words' band under the rule: room for the words' whole box clear of the rule and of the first named line."""
    return max(f.oh, round(f.size * 1.8))


def class_of(f, v):
    """The class (0 lowest, 2 highest) a value falls in at the two cuts (EDGE: a value a hair under a cut, as its tick prints it, is at it)."""
    return (v >= f.cuts[0] * (1 - EDGE)) + (v >= f.cuts[1] * (1 - EDGE))


def axis_of(f):
    """The bar scale's top: the highest value, or (fixed_axis) the first tick step at or above it."""
    mx = max(r["_v"] for r in f.rows) or 1.0
    return math.ceil(mx / f.step - EDGE) * f.step if f.fixed else mx


Frame.axis = axis_of
Frame.tail0 = lambda f: f.name_w + 8 + f.rows[0]["_v"] / f.axis() * f.bar_w   # the first bar's tail (x), where the highest row's note ends


def cl_rankbar(f, occ):
    d, size, rh, W = f.d, f.size, f.rh, f.W; B = K.Boxes(W, f.H); o = [K.head(B, d["title"], d["unit"], size, f.k("title_size"))]
    if f.share and d.get("share_head"): o.append(K.words(B, d["share_head"], "share_head", W - 8, 46, size, "var(--t-sec)", anchor="end")[0])
    if d.get("how"): o.append(K.reading_line(B, d["how"], 8, f.how_y, size, W - 16))
    if f.key: o.append(colour_key(f, B))
    axis = f.axis()   # zero to the highest value, or (fixed_axis) to the first tick step at or above it
    bx = f.name_w + 8   # the bars' common left edge
    if f.cc and f.cuts[1] > axis * (1 + EDGE): raise Refused("rankbar: a class cut lies above the longest bar")
    y0 = f.T - rh
    rows_svg, keep = [], []   # keep: boxes a cut line stays clear of (a note's text, the omit line's)
    for n, r in enumerate(f.rows):
        if n in f.gaps:  # rows left out: a line of the omit words, in the bar column
            y0 += rh; yc = y0 + f.oh / 2 + 4; y0 += f.oh - rh
            rows_svg.append(K.line(8, y0 + rh, W - 8, y0 + rh, role="omit"))
            sv, bb, _ = K.words(B, d["omit"], "omit", f.name_w + 8, yc, size, "var(--t-sec)", italic=True)
            rows_svg.append(sv); keep.append(bb)
        y0 += rh; yc = y0 + rh / 2 + 4
        # no rule under the row (11-30, create-new 8 "no gridlines in hand-drawn charts"): every row prints its value, so the bars need no grid to be read
        # in the class look, and under the page's category colours, the highlighted rows' names stand out, the others' are plain
        bold = not (f.cc or f.fills) or not f.hl or r["code"] in f.hl
        if r.get("_r"): rows_svg.append(K.txt(B, 8, yc, size, "var(--t-sec)", r["_r"][1], tw(r["_r"][2], size), anchor="start", tag=f"rank {r['code']}"))
        if r["code"] == "_other": rows_svg.append(K.words(B, r["_nsegs"], "other name", f.name_w - 6, yc, size, "var(--t-title)", anchor="end", weight=700)[0])
        elif r["_n"][1]: rows_svg.append(K.txt(B, f.name_w - 6, yc, size, "var(--t-title)" if bold else "var(--t-body)", r["_n"][0], tw(r["_n"][1], size), anchor="end", weight=700 if bold else 400, tag=f"name {r['code']}"))
        bw = r["_v"] / axis * f.bar_w
        if f.cc:
            fill = "var(--accent)" if r["code"] in f.acc else K.mark_ink(NODE, d, r["code"]) if r["code"] in f.hl else CLASS_FILLS[class_of(f, r["_v"])]
        elif f.fills and r["code"] in f.fills:   # the category's colour on the page: the emphasis is the bold name, not a colour
            fill = f.fills[r["code"]]
        else:
            fill = "var(--accent)" if r["code"] in f.acc or not f.hl else K.mark_ink(NODE, d, r["code"]) if r["code"] in f.hl else "var(--t-sec)"
        cls = f' data-class="{CLASS_KEYS[class_of(f, r["_v"])]}"' if f.cc else ""   # the class its swatch names
        if f.cc and not (r["code"] in f.acc or r["code"] in f.hl): cls += ' data-tier="1"'   # coloured by its value class (the page-good check reads the shade as a class colour); the highlighted subject's bar is not
        cls += ' data-role="other"' if r["code"] == "_other" else f' data-code="{esc(r["code"])}"'   # every member's bar names its code; the merged rest is no member
        rows_svg.append(f'<rect x="{bx:.1f}" y="{y0 + 5:.1f}" width="{bw:.1f}" height="{rh - 10}" fill="{fill}"{cls}/>')
        t = K.ent(r["value_text"])
        halo = ' stroke="var(--bg)" stroke-width="4" paint-order="stroke"' if f.lines else ""
        rows_svg.append(K.txt(B, bx + bw + 6, yc, size, "var(--t-title)", t[0], tw(t[1], size), weight=700 if f.cc else 400, tag=f"value {r['code']}", style=halo))
        if f.lines: keep.append(K.text_box(bx + bw + 6, yc, size, tw(t[1], size)))   # a cut line stops short of a value label too
        if f.ends and f.ends.get("low") and f.ends["low"][1] == n:
            sv, bb = note_line(B, f.ends["low"][0], bx + bw + 6 + tw(t[1], size) + NOTE_GAP, yc, size, "start", "end note (lowest)")
            rows_svg.append(K.cmp_mark(sv, f.ends["low"][2], at=f.ends["low"][3])); keep.append(bb)   # it stands at its row's bar
        if f.share and cell(r):
            t = cell(r); rows_svg.append(K.txt(B, W - 8, yc, size, "var(--t-sec)", t[0], tw(t[1], size), anchor="end", tag=f"share {r['code']}"))
    if f.tail:   # a long rank: the words of the rows not drawn, then each named row past the drawn ones as one line (a rule over the words)
        y0 += rh; toh = tail_oh(f); y1 = y0 + toh / 2 + size * 0.45   # the words' top stands clear under the rule (12-06: at oh/2 + 4 a 14 px line's box touched it)
        rows_svg.append(K.line(8, y0, W - 8, y0))
        sv, bb, _ = K.words(B, f.tail["omit"], "omit", bx, y1, size, "var(--t-sec)", italic=True)
        rows_svg.append(sv); keep.append(bb)
        for j, ln in enumerate(f.tail["lines"]):
            yl = y0 + toh + rh * j + rh / 2 + 4
            sv, bb, _ = K.words(B, ln, f"omit_tail line {j + 1}", bx, yl, size, "var(--t-title)", weight=700)
            rows_svg.append(sv); keep.append(bb)
    labels = []
    if f.ends and f.ends.get("top"):  # the highest: its own line above the first bar, right-aligned to the bar's tail, a 1 px tick down to the bar
        tail = f.tail0()
        ny = f.top0 + size * 0.9
        sv, bb = note_line(B, f.ends["top"][0], tail, ny, size, "end", "end note (highest)", max_w=tail - 8)
        ny += (f.note_n - 1) * size * NOTE_LH   # the tick runs down from under its last line
        labels.append(K.cmp_mark(sv, f.ends["top"][2], at=f.ends["top"][3]))   # its tick runs down to the first bar, its row's
        f.tick_x = tail
    if f.cc:
        lab_y = f.T - 8; seen = []
        xs = [bx + cut / axis * f.bar_w for cut in f.cuts[:2]]
        named = f.plan
        if named:   # the three classes named at the lines' sides, each name after a swatch of its class's fill
            for segs, x, anchor, key, sx in named:
                i = CLASS_KEYS.index(key); ls = small(size)
                labels.append(f'<rect x="{sx:.1f}" y="{lab_y - ls * 0.8:.1f}" width="{ls}" height="{ls}" fill="{CLASS_FILLS[i]}" data-part="legend" data-class="{key}" data-role="legend"/>')
                sv, box, _ = K.words(B, segs, f"cut class {key}", x, lab_y, ls, "var(--t-title)", anchor=anchor, weight=700)
                labels.append(sv); seen.append((min(sx, box[0]), max(sx + ls, box[2])))
        ts = [K.ent(src) for src in d["classes"]["cuts"]]
        places = f.places if f.labels and not named else None
        if f.fallback: labels.append(tier_legend(f, B, d["classes"]["cuts"], lab_y - (lab_row(size) if places else 0), small(size), seen))
        # what the page shows of the tiers: their names over the lines (row) or their legend row (tier_fallback)
        labels.append(f'<g data-part="tiers" data-key="{"tier_fallback" if f.fallback else "row"}"></g>')
        for src, x, t, at in zip(d["classes"]["cuts"], xs, ts, places or [None, None]):
            if not f.lines: break
            if at:
                labels.append(K.txt(B, at[0], lab_y, small(size), "var(--t-title)", t[0], tw(t[1], small(size)), anchor=at[1], weight=700, tag="cut label"))
                b = K.text_box(at[0], lab_y, small(size), tw(t[1], small(size)), at[1]); seen.append((b[0], b[2]))
            for a, z in free_runs(x, f.T - 4, f.H - 14, keep):
                o.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{a:.1f}" y2="{z:.1f}" stroke="var(--t-sec)" stroke-opacity="0.55" stroke-width="1.2" data-role="cut"/>')
        f.seen = seen
    if f.ends and f.ends.get("top"):  # the tick stays out of a cut label's way
        if not any(a - 3 <= f.tick_x <= z + 3 for a, z in getattr(f, "seen", [])):
            labels.append(f'<line x1="{f.tick_x - 0.5:.1f}" x2="{f.tick_x - 0.5:.1f}" y1="{ny + size * 0.25 + 4:.1f}" y2="{f.T + 5:.1f}" stroke="var(--t-title)" stroke-width="1"/>')
    return "".join(o) + "".join(rows_svg) + "".join(labels)


KEY_FILLS = {"accent": "var(--accent)", "ink": K.INK_MARK}   # the colours a bar is drawn in that name one row (the others are the classes' greys)


def key_cells(key, codes, kind):
    """The colour key of a story page's rank, [(tone, name segments)]: [] for none; refuses a tone that is no bar colour, a row the chart
    does not draw, or a tone given twice (a colour has one entry)."""
    if not key: return []
    if not isinstance(key, list): raise Refused("rankbar: key is a list of {tone, codes}")
    out = []
    for e in key:
        if not isinstance(e, dict) or e.get("tone") not in KEY_FILLS: raise Refused(f"rankbar: a key entry's tone is one of {'|'.join(KEY_FILLS)}")
        cs = e.get("codes")
        if not isinstance(cs, list) or not cs or any(c not in codes for c in cs): raise Refused(f"rankbar: key names {cs!r}; each is a row")
        sg = []
        for i, c in enumerate(cs): sg += ([{"word": "story.join"}] if i else []) + [{"name": c, "kind": kind}]
        out.append((e["tone"], sg))
    if len({t for t, _ in out}) != len(out): raise Refused("rankbar: a key colour is given twice")
    return out


def colour_key(f, B):
    """The key row: a swatch of the colour and the bold name of the row drawn in it, left to right, LEGEND_GAP apart (data-part legend,
    data-tone the colour); a row wider than the picture refuses."""
    size, x, o = f.size, 8.0, []
    for tone, sg in f.key:
        w = size + 6 + tw(K.plain(sg, "colour key"), size)
        if x + w > f.W - 8: raise Refused(f"rankbar: the colour key is wider than the {f.W:.0f} px picture")
        o.append(f'<rect x="{x:.1f}" y="{f.key_y - size * 0.8:.1f}" width="{size}" height="{size}" fill="{K.contrast_paint(NODE, f.d) if tone == "ink" else KEY_FILLS[tone]}" data-part="legend" data-tone="{tone}" data-role="legend"/>')   # the ink row's swatch: its bars' paint
        o.append(K.words(B, sg, f"colour key {tone}", x + size + 6, f.key_y, size, "var(--t-title)", weight=700)[0])
        x += w + LEGEND_GAP
    return "".join(o)


def tier_legend(f, B, cuts, y, size, seen):
    """The classes' names where they do not stand at the cut lines (no room for all three there, plain tick texts there, or no lines): the
    three classes in one legend row at y, lowest first, each a swatch of its class's fill and its name (the cuts' tick entries and the map's
    class words). A row wider than the picture refuses: a grey step is never left unnamed. The swatches' and the names' x ranges go in
    `seen` (the highest's tick keeps out of them). Returns the svg."""
    a, b = cuts
    cells = ([{"word": "map.class.under"}, {"src": a}], [{"src": a}, {"word": "map.class.span"}, {"src": b}], [{"src": b}, {"word": "map.class.up"}])
    keep = [i for i in range(3) if i in f.used]   # (12-06) a class no bar is drawn in gets no swatch: a key lists only colours the chart draws
    ws = [size + 6 + tw(K.plain(cells[i], "tier legend"), size) for i in keep]
    if 8 + sum(ws) + LEGEND_GAP * (len(keep) - 1) > f.W - 8: raise Refused(f"rankbar: the classes' legend row is wider than the {f.W:.0f} px picture")
    o, x = [], 8.0
    for i, w in zip(keep, ws):
        sg = cells[i]
        o.append(f'<rect x="{x:.1f}" y="{y - size * 0.8:.1f}" width="{size}" height="{size}" fill="{CLASS_FILLS[i]}" data-part="legend" data-class="{CLASS_KEYS[i]}" data-role="legend"/>')
        sv, box, _ = K.words(B, sg, f"tier legend {CLASS_KEYS[i]}", x + size + 6, y, size, "var(--t-title)", weight=700)
        o.append(sv); seen.append((x, box[2]))
        x += w + LEGEND_GAP
    return "".join(o)


def class_names(cuts, xs, size, left, right):
    """cut_labels classes: [(segments, x, anchor, key, swatch x)] naming the classes at the two cut lines at xs, all on one line just over the
    lines' tops, each name after a swatch of its class's fill (size px square, SWATCH_GAP before its words): the lowest left of the first line,
    the middle right of it, the highest right of the second (the cuts' tick entries and the map's class words, so the bar and the map name a
    class alike). Every two names stand CLASS_GAP px apart or more. None when any of the three has no room (the lowest or the highest to the
    picture's side, the middle between the lines): the leaf then names them in its legend row (tier_legend), never leaving a tone unnamed
    (q4 1129: the middle class's name left out read as an unlabelled grey step)."""
    a, b = cuts
    pad, sw = CLASS_GAP, size + SWATCH_GAP
    lo, mid, hi = ([{"word": "map.class.under"}, {"src": a}], [{"src": a}, {"word": "map.class.span"}, {"src": b}], [{"src": b}, {"word": "map.class.up"}])
    w = [tw(K.plain(sg, "cut class"), size) for sg in (lo, mid, hi)]
    if w[0] + sw > xs[0] - pad - left or w[2] + sw > right - xs[1] - pad or w[1] + sw > xs[1] - xs[0] - 3 * pad: return None
    return [(lo, xs[0] - pad, "end", "lo", xs[0] - pad - w[0] - sw), (mid, xs[0] + pad + sw, "start", "mid", xs[0] + pad),
            (hi, xs[1] + pad + sw, "start", "hi", xs[1] + pad)]


def tick_places(xs, ws, left, right):
    """(x, anchor) of the two cuts' plain tick texts ws wide: centred on their lines, or, where two centred texts would stand closer than
    CLASS_GAP, the first ending at its line and the second starting at its own (each against its line, away from the other), kept inside
    [left, right]. None when even then they would meet."""
    (x0, x1), (w0, w1) = xs, ws
    if x1 - x0 >= (w0 + w1) / 2 + CLASS_GAP and x0 - w0 / 2 >= left and x1 + w1 / 2 <= right: return [(x0, "middle"), (x1, "middle")]
    if x1 - x0 >= CLASS_GAP and x0 - w0 >= left and x1 + w1 <= right: return [(x0, "end"), (x1, "start")]
    return None


RANKBAR_LAYERS = dict(rankbar=(cl_rankbar, None))
RANKBAR_SVG = ["rankbar"]


def draw(h):
    f = Frame(h)
    return K.svg(cl_rankbar(f, prod.Occ()), f.W, f.H, "rankbar"), f.W, f.H
