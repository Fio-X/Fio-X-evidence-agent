"""Shared bits of the chart leaves (section_head.py, rankbar.py, bubbles.py), written in column.py's layer style: a Frame
reads the layer's hero.data and the request's tables; a layer function cl_<name>(frame, occ) returns the picture's svg inner
string; knobs are registered in prod.KNOBS (default, range or options, what); every printed number is a ledger entry printed
with FX.entry (marked with its src); a place or category name is the request's label marked with its name row; anything the
leaf cannot print refuses (FX.Refused). Colours are the page's CSS variables (--accent, --bar, --empty, --t-title, --t-body,
--t-sec): the page's theme decides, a leaf names no colour. A leaf holds no topic word: every name, unit and title comes in
with the request."""
import html
import math
import re

import facts as FX
import prod

Refused = FX.Refused
esc = lambda s: html.escape(str(s), quote=True)
tw = prod.tw
CODE = re.compile(r"[A-Za-z0-9_.\-]+")


VAL = {}  # {series src: value} read back from the request's own tables (FX.SRCS names each cell's row): geometry only, never printed


def val(src):
    """The value of a series src the request holds (a bar's length, a circle's area); a src it lacks refuses."""
    if not isinstance(src, str) or src not in VAL: raise Refused(f"{src} is not a series of the request")
    return VAL[src]


def setup(rows, labels, run_tables):
    """What run.Panel sets from a request: the tables, the ledger texts, the names; then the series values (read_values)."""
    FX.TABLES = run_tables(rows)
    FX.LEDGER = {r["src"]: r["text"] for r in rows if "text" in r} or None
    prod.NAMES = dict(labels or {})
    read_values()


def read_values():
    """VAL from the request's tables as run.tables built them (FX.SRCS names each cell's row); a request without a ledger
    refuses."""
    if FX.LEDGER is None:
        raise Refused("this leaf prints from a ledger only")
    VAL.clear()
    for t in FX.TABLES.values():
        for c in t:
            src = FX.SRCS.get(id(c), "")
            if src.startswith("series:"): VAL[src] = float(c["OBS_VALUE"])


def knob(h, node, k):
    """The knob's value (the page's style first, else the default), checked against what prod.KNOBS says: a number inside its
    range, a word one of its options; anything else refuses."""
    spec = prod.KNOBS[node]
    st = h.get("style", {}).get(node, {})
    bad = sorted(set(st) - set(spec))
    if bad:
        raise Refused(f"{node}: no knob {bad}")
    v = st[k] if k in st else spec[k][0]
    d, ch, _ = spec[k]
    if ch is None:  # a free word list of codes: the frame checks them against what it draws
        if not isinstance(v, str) or not re.fullmatch(r"[A-Za-z0-9_.,:\-]*", v): raise Refused(f"{node}: knob {k} {v!r} is not a comma list of codes")
    elif isinstance(d, str):
        if v not in ch:
            raise Refused(f"{node}: knob {k} {v!r} is not one of {list(ch)}")
    elif isinstance(d, (int, float)) and not isinstance(d, bool):
        lo, hi = ch[0], ch[1]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise Refused(f"{node}: knob {k} {v!r} is off its range {lo}..{hi}")
    return v


# Page height from the data (level5-height-1206): a content chart of the reference pages stands 586-878 px high at 1140 px wide (the tallest of
# each page); a narrower picture keeps that share of its width. A row chart's distance between two rows follows the number of rows so the
# chart reaches the band's floor, never under the knob's default (readable) and never over ROW_PITCH_MAX (not stretched); a style's own
# value wins. A line chart's plot follows an aspect (width per height) of LINE_ASPECT, inside the knob's range.
BAND_H = (586, 878)   # px, the reference pages' tallest content chart, at BAND_W px wide
BAND_W = 1140
ROW_PITCH_MAX = 36    # px, the widest distance between two rows a data-chosen pitch reaches
LINE_ASPECT = 1.5     # width per height of a line chart's whole picture (the references' 1.0-1.7)
LINE_CHROME = 130     # px of a line chart outside its plot: the head, the period axis, the lines under it


def band(W):
    """(low, high) px height of a content chart W px wide."""
    return BAND_H[0] * W / BAND_W, BAND_H[1] * W / BAND_W


def row_pitch(h, node, n, chrome, W):
    """The distance between two of n rows in a picture W wide whose rows stand in chrome px of head and tail: the style's `row` when it holds one, else
    the pitch that lifts the picture to the band's floor, between the knob's default and ROW_PITCH_MAX."""
    if "row" in h.get("style", {}).get(node, {}): return knob(h, node, "row")
    dflt = prod.KNOBS[node]["row"][0]
    return float(min(max(round((band(W)[0] - chrome) / max(n, 1)), dflt), max(ROW_PITCH_MAX, dflt)))


def plot_height(h, node, W, n_lines):
    """A line chart's plot height: the style's `plot_h` when it holds one, else the picture's aspect LINE_ASPECT less LINE_CHROME, at least
    two label rows' worth to each line and inside the knob's range, to 10 px."""
    if "plot_h" in h.get("style", {}).get(node, {}): return knob(h, node, "plot_h")
    spec = prod.KNOBS[node]["plot_h"]
    lo, hi = spec[1][0], spec[1][1]
    want = max(W / LINE_ASPECT - LINE_CHROME, n_lines * 24)
    return float(min(max(round(want / 10) * 10, lo), hi))


def need(d, k):
    if k not in d or d[k] in (None, "", []):
        raise Refused(f"the module names no {k}")
    return d[k]


def codes_list(d, k, kind="codes"):
    v = need(d, k)
    if not isinstance(v, list) or not all(isinstance(c, str) and CODE.fullmatch(c) for c in v) or len(set(v)) != len(v):
        raise Refused(f"{k}: not a list of distinct {kind}")
    return v


def cells(table, fixed, dims, year, tbl):
    """{(code of dim 0, code of dim 1): value} of the one table at `year`, `fixed` dims held; the time axis is TIME_PERIOD."""
    if table not in tbl:
        raise Refused(f"the request holds no table {table}")
    out = {}
    for r in tbl[table]:
        if year is not None and str(r.get("TIME_PERIOD")) != str(year):
            continue
        if any(r.get(k) != v for k, v in fixed.items()):
            continue
        key = tuple(r.get(dm) if dm != "TIME_PERIOD" else str(r.get("TIME_PERIOD")) for dm in dims)
        if None in key:
            continue
        out[key] = float(r["OBS_VALUE"])
    return out


def name_row(code, kind):
    """The name row a label is read from: a place by its iso code length (prod.name_src), a category by its kind."""
    return prod.name_src(code) if kind == "place" else f"name:zh_names:{kind}:{code}"


def named(code, kind):
    """(escaped name in a tspan marked with its name row, plain name)."""
    nm = prod.NAME_OF(code, kind)
    return f'<tspan data-src="{esc(name_row(code, kind))}">{esc(nm)}</tspan>', nm


def named_or_blank(code, kind):
    """named(), or ("", "") for a place the request's labels do not name (the name table holds no reviewed Chinese name for it): its mark is drawn and
    its name is not printed (a name is only ever the table's; a leaf that must print one, a lead or a headline's, uses named() and refuses)."""
    if kind == "place" and code not in (prod.NAMES or {}): return "", ""
    return named(code, kind)


# The first layer's box of a one-line text (its text_box; the rough width is prod.tw, the first layer's own): ASCENT em over an alphabetic
# baseline, DESCENT em under it, MIDDLE em each way of a middle or central one. A leaf measures its texts by the same box, so a label its
# own check lets through is not one the first layer refuses for an overlap or an edge.
ASCENT, DESCENT, MIDDLE = 0.9, 0.25, 0.575


def text_box(x, y, size, width, anchor="start", baseline=""):
    """(x0, y0, x1, y1) of a one-line text `width` wide at (x, y): the anchor (start, middle, end) places it across, the baseline (none or
    alphabetic, else middle or central) up and down, as the first layer measures it."""
    x0 = x if anchor == "start" else x - width if anchor == "end" else x - width / 2
    up, down = (MIDDLE, MIDDLE) if baseline in ("middle", "central") else (ASCENT, DESCENT)
    return (x0, y - size * up, x0 + width, y + size * down)


class Boxes:
    """Text boxes of one picture: a box outside the picture or over another refuses (the leaf never nudges a label). As the first layer
    decides it, with no slack: two boxes that share any area overlap (touching is no overlap), a box past an edge is outside."""
    def __init__(s, w, h):
        s.w, s.h, s.b = w, h, []

    def add(s, x0, y0, x1, y1, tag):
        if x0 < 0 or y0 < 0 or x1 > s.w or y1 > s.h:
            raise Refused(f"{tag}: the text leaves the {s.w:.0f}x{s.h:.0f} picture")
        for a, t in s.b:
            if x0 < a[2] and a[0] < x1 and y0 < a[3] and a[1] < y1:
                raise Refused(f"{tag} and {t}: two texts overlap; fewer items or a larger height")
        s.b.append(((x0, y0, x1, y1), tag))


def txt(boxes, x, y, size, fill, inner, width, anchor="start", weight=400, tag="text", style="", baseline=""):
    """One <text> whose inner (tspans) is already marked; its box (text_box, the baseline written on the text when one is given) is checked.
    Words with no ledger entry in them (no data-src: a word-only name such as a residual's or a bar's) go to OVERLAY instead while a
    story page's leaf draws (as `words` puts them), the svg then empty: the first layer takes a text of an svg only with a src."""
    if fill == "var(--accent)": fill = "var(--accent-text,var(--accent))"   # type in the accent is the set's text variant (4.5:1 on the paper); marks keep --accent
    boxes.add(*text_box(x, y, size, width, anchor, baseline), tag)
    if OVERLAY is not None and "data-src=" not in inner and not baseline:
        plain = html.unescape(re.sub(r"<[^>]+>", "", inner))
        OVERLAY.append(dict(x=x, y=y, size=size, fill=fill, anchor=anchor, weight=weight, italic="italic" in style, serif="serif" in style.lower(), text=plain))
        return ""
    bl = f' dominant-baseline="{baseline}"' if baseline else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}"{bl} fill="{fill}" font-weight="{weight}"{style}>{inner}</text>')


def shown(src):
    """B11: the part of a fact a picture prints: its display group's width part when the request holds one in the same unit
    (FX.wide: the numbers printed side by side keep one width), else its display part (fact:<k>.r, the visual group's ledger
    gives one when the format holds more places than three significant digits need) when the request holds it, else the src
    as given."""
    w = FX.wide(src)
    if w != src: return w
    r = src[:-2] + ".r" if src.startswith("fact:") and src.endswith(".n") else None
    return r if r and FX.LEDGER is not None and r in FX.LEDGER else src


def ent(src, size_w=None):
    """(tspan marked with the ledger entry, text) for a ledger src."""
    return FX.entry(src, "tspan", None), FX.text(src)


def svg(inner, W, H, cls):
    return f'<svg class="{cls}" viewBox="0 0 {W} {H:.0f}" width="{W}" height="{H:.0f}" role="img">{inner}</svg>'


# ---- the page's colour variables (the page defines them; a leaf only names them) --------------------------------------
# --accent: the one accent. --t-title/--t-body/--t-sec/--bar/--empty/--bg: ink and grey ground as before. --t-dark: the ink on a light fill.
# --cat-1 .. --cat-10: ten muted category hues; --seq-1 .. --seq-N: a sequential ramp, light -> dark, one hue.
# Derivation (page_vars below, the page shell calls it once from its own --accent and ground):
#   h0 = hue of --accent. Category i of n: hue h0 + 40 + i * 280/(n-1) degrees (so none lies within 40 degrees of the accent),
#   saturation 0.24, lightness 0.70 (muted: 'each hue lightened and greyed'). Sequential step j of N: a cool hue unrelated to the accent,
#   the accent's complement h0 + 180 (a grey-teal for a coral accent), saturation 0.12 -> 0.34, lightness 0.78 -> 0.28 (grey added at
#   the light end; never a red or brown, the accent itself marks only a highlighted row). Ink on a step: --t-dark on the lighter half, --t-title on the darker half.
import colorsys


def _hex(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, l, s)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def page_vars(accent, cats=10, steps=9):
    """CSS custom properties (text for a style rule) for the categories and the sequential ramp, from the page's accent hex."""
    r, g, b = (int(accent[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h0 = colorsys.rgb_to_hls(r, g, b)[0] * 360
    out = [f"--cat-{i + 1}:{_hex(h0 + 40 + i * 280 / (cats - 1), 0.24, 0.70)}" for i in range(cats)]
    out += [f"--seq-{j + 1}:{_hex(h0 + 180, 0.12 + 0.22 * j / (steps - 1), 0.78 - 0.50 * j / (steps - 1))}" for j in range(steps)]
    return ";".join(out)


# ---- words: title, unit, label as SEGMENTS (on facts.py and words.py) -----------------------------------------------------
# [{"w": literal without a digit}, {"src": a ledger entry}, {"word": a key of words.zh.json whose value holds no {placeholder}}].
# A plain source string where words belong refuses. The text prints as ONE <text>; its ledger entries are <tspan data-src>, so
# run.drawn reads back "src+src"; a text of literals only has no src and no digit. An entry is one unbreakable unit.
import unicodedata
import words as WD
SERIF = "Songti SC, Noto Serif CJK SC, Georgia, serif"


def has_digit(text):
    return any(unicodedata.category(ch) in ("Nd", "Nl", "No") for ch in text)


NO_LINE_START = WD.WORDS["line.no_start"]  # the marks the language never starts a line with


def units_of(text):
    """Break units of a literal: a CJK character alone, a latin word with its trailing space."""
    out, cur = [], ""
    for ch in text:
        if ch in NO_LINE_START and not cur and out:  # a closing mark never starts a line: it stays with the unit before it
            out[-1] += ch
        elif tw(ch, 10) >= 9.9:
            if cur: out.append(cur); cur = ""
            out.append(ch)
        else:
            cur += ch
            if ch == " ": out.append(cur); cur = ""
    if cur: out.append(cur)
    return out


def segs(v, what):
    """[(text, src or None)] of a words spec; refuses a plain source string, a digit in a literal, an unknown key."""
    if isinstance(v, str): raise Refused(f"{what} is given as a ledger source {v!r}; words come as segments [{{'w': ..}}, {{'src': ..}}]")
    if not isinstance(v, list) or not v: raise Refused(f"{what} is not a list of segments")
    out = []
    for s in v:
        if not isinstance(s, dict) or sum(x in s for x in ("w", "src", "word", "name")) != 1: raise Refused(f"{what} holds a segment that is not one of w, src, word, name")
        if "w" in s:
            if has_digit(s["w"]): raise Refused(f"{what}: the words {s['w']!r} hold a digit; a number must come as a ledger entry")
            out.append((s["w"], None))
        elif "src" in s: out.append((FX.text(s["src"]), s["src"]))
        elif "name" in s:  # a place or category the words name: its name row's ledger entry, printed as given
            src = name_row(s["name"], s.get("kind", "place")); out.append((FX.text(src), src))
        else:
            if s["word"] not in WD.WORDS: raise Refused(f"{what}: the word table has no key {s['word']!r}")
            if "{" in WD.WORDS[s["word"]] or "}" in WD.WORDS[s["word"]]: raise Refused(f"{what}: the word {s['word']!r} holds a {{placeholder}}; a word segment prints as is")
            out.append((WD.WORDS[s["word"]], None))
    return out


NOTE_WORD = "line.note"   # the word (it prints nothing) a line under a picture opens on when it is the chart's note, not a footnote


def is_note(v):
    """Whether a line's segments open on NOTE_WORD."""
    return isinstance(v, list) and bool(v) and isinstance(v[0], dict) and v[0].get("word") == NOTE_WORD


QUANTITY_CMP = ("times", "diff")   # the relations a note states of two facts by their quantity (layer 1 next_ledger quantity_holds)


def cmp_of(v, what):
    """A note's quantity relation as data gives it ({"rel": times | diff, "a": fact src, "b": fact src}), checked; None for None."""
    if v is None: return None
    if not (isinstance(v, dict) and set(v) == {"rel", "a", "b"} and v["rel"] in QUANTITY_CMP
            and all(isinstance(v[k], str) and v[k].startswith("fact:") for k in ("a", "b"))):
        raise Refused(f"{what}: {v!r} is no quantity relation ({{rel: times | diff, a, b: fact srcs}})")
    return v


def cmp_mark(svg, cmp, at=None):
    """A note's svg marked with its quantity relation (cmp_of) for the page's comparison check (layer 1 check_relations): a note of one
    <text> stands in g[data-notes="cmp"], its <text> carrying data-cmp, data-a and data-b; a note wrapped into several <text>s (one a line)
    stands in one <g> carrying them, so the check reads its lines as one statement. `at`: the code of the row whose bar the note stands
    at (an end note), marked data-at: a note naming only the other operand is read as standing at the unnamed one's bar (layer 1 refuses
    it at any other row, 68 12-01 04:1x). No relation, or no svg: as it is."""
    if not cmp or not svg: return svg
    attrs = (f' data-at="{esc(at)}"' if at else "") + f' data-cmp="{cmp["rel"]}" data-a="{esc(cmp["a"])}" data-b="{esc(cmp["b"])}"'
    if svg.count("<text ") == 1: return '<g data-notes="cmp">' + svg.replace("<text ", f"<text{attrs} ", 1) + "</g>"
    return f"<g{attrs}>{svg}</g>"


def plain(v, what):
    return "".join(t for t, _ in segs(v, what))


def lay(sg, size, max_w, measure=None):
    """The lines of a segment list: each a list of (text, src); an entry is one unit. measure: the width of a text at a size (default tw);
    a page that knows its font passes that font's own (story.serif_tw)."""
    tw_ = measure or tw
    lines, line, cur = [], [], 0.0
    for text, src in sg:
        for u in ([text] if src else units_of(text)):
            w = tw_(u, size)
            if line and cur + (tw_(u.rstrip(), size) if not src else w) > max_w:
                # a closing mark never starts a line: across segments too (a mark after an entry), the unit before it goes down with it
                carry = [line.pop()] if not src and u[:1] in NO_LINE_START and len(line) > 1 else []
                lines.append(line); line, cur = carry, sum(tw_(t, size) for t, _ in carry)
            line.append((u, src)); cur += w
    if line: lines.append(line)
    return lines


# A story page's leaves draw their words that carry no ledger entry (no number, no name: a heading, a unit, a caption) as html over the
# picture, not as <text>: the first layer takes a text of an svg only with a src. While such a leaf draws, OVERLAY is a list and `words`
# puts each such line in it ({x, y (the baseline), size, fill, anchor, weight, italic, serif, text}); the story page places them over the
# picture (story.overlay). Their boxes are checked in B as ever. None: every text is a <text> of the svg.
OVERLAY = None


def words(B, v, what, x, y, size, fill, anchor="start", weight=400, serif=False, italic=False, max_w=None, line_h=None, max_lines=1, per_line=False, part=None):
    """The words as one <text>. Returns (svg, box of the first line, line count); every line's box is checked in B; over max_lines refuses.
    Words with no ledger entry in them go to OVERLAY instead when it is a list (the svg returned is then empty). per_line: each line is its own
    <text> (with the entries it holds), since the first layer measures a <text> as one line: the lines of a wrapped sentence that is wider than its column
    in one run would stand outside the panel there. part: the data-part an OVERLAY line carries (the page marks its html span with it)."""
    sg = segs(v, what)
    lines = lay(sg, size, max_w if max_w else 10 ** 6)
    if len(lines) > max_lines: raise Refused(f"{what} takes {len(lines)} lines at this size, {max_lines} allowed")
    lh = line_h or size * 1.3; first = None; body = []
    for i, ln in enumerate(lines):
        w = tw("".join(t for t, _ in ln).rstrip(), size)
        b = text_box(x, y + i * lh, size, w, anchor)
        B.add(b[0], b[1], b[2], b[3], what + (f" line {i + 1}" if i else ""))
        first = first or b
        if OVERLAY is not None and (not any(s for _, s in sg) or (per_line and not any(s for _, s in ln))):   # a line of words alone (per_line) too
            OVERLAY.append(dict(x=x, y=y + i * lh, size=size, fill=fill, anchor=anchor, weight=weight, italic=italic, serif=serif, text="".join(t for t, _ in ln).rstrip(),
                                **({"part": part} if part else {})))
            continue
        body.append((y + i * lh, f'<tspan x="{x:.1f}" y="{y + i * lh:.1f}">' + "".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in ln) + "</tspan>"))
    st = ' font-style="italic"' if italic else ""
    ff = f' font-family="{SERIF}"' if serif else ""
    if not body: return "", first, len(lines)
    if per_line:   # each line's <text> at its own line's y (a line that went to OVERLAY leaves no <text>, and the next keeps its place)
        return ("".join(f'<text x="{x:.1f}" y="{yy:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}"{st}{ff}>{t}</text>' for yy, t in body), first, len(lines))
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" font-weight="{weight}"{st}{ff}>{"".join(t for _, t in body)}</text>', first, len(lines))


HOW_LINES = 3               # a reading line wraps to at most this many lines
# (12-01) the line opens on no tag word: a bold "how to read" before it is a note to the editor, not to the reader (program-gaps-1201 #1)


def how_height(v, size, max_w):
    """The height a chart's reading line (data "how", see reading_line) takes from its first baseline to under its last line, the gap
    under it included; 0 with none."""
    if not v: return 0.0
    n = len(lay(segs(v, "reading line"), size, max_w))
    if n > HOW_LINES: raise Refused(f"the reading line takes {n} lines at this size, {HOW_LINES} allowed")
    return size * 1.4 * (n - 1) + size * 1.6


def reading_line(B, v, x, y, size, max_w):
    """A chart's one reading line, in its legend (data "how": what a reader needs to read the picture, which the section's words no longer
    say under it): the line in grey, wrapped within max_w, every line its own text, no tag word before it; the svg in a group marked
    data-part how_to_read (an overlay line carries the same part). Returns the svg."""
    b = words(B, v, "reading line", x, y, size, "var(--t-sec)", max_w=max_w, line_h=size * 1.4, max_lines=HOW_LINES, per_line=True, part="how_to_read")[0]
    return f'<g data-part="how_to_read">{b}</g>'


HOW_INLINE = True   # (12-05, designer review item 3) a chart's reading line stands on the head's own line, after the name and the unit, when it fits there in one line; False: always under the head, as before
HOW_GAP = 16        # px between the head's unit and a reading line that stands on its line


def how_inline_x(d, title, size, tsize, W):
    """x where the reading line starts on the head's line (after the name in bold and the unit), or None when the line goes under the head:
    no reading line, HOW_INLINE off, or it does not fit in one line in the room that is left (the head: wbkit.head's name and unit)."""
    if not HOW_INLINE or not d.get("how"): return None
    x = 8 + tw(plain(title, "title"), tsize) + (8 + tw(plain(d["unit"], "unit"), size) if d.get("unit") else 0) + HOW_GAP
    return x if len(lay(segs(d["how"], "reading line"), size, W - 8 - x)) == 1 else None


def head(B, title, unit, size, tsize, y=22):
    """The chart name (bold) and, beside it, the unit (italic), as every chart leaf prints them."""
    a, tb, _ = words(B, title, "title", 8, y, tsize, "var(--t-title)", weight=700)
    b, _, _ = words(B, unit, "unit", tb[2] + 8, y, size, "var(--t-sec)", italic=True)
    return a + b


def line(x0, y0, x1, y1, stroke="var(--t-sec)", w=0.6, op=0.35, role=None):
    """A hairline; role names a data line that is no member's (data-role: omit, cut, ...), none for plain furniture (a rule, an axis, a tick)."""
    return f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{stroke}" stroke-width="{w}" stroke-opacity="{op}"' + (f' data-role="{role}"' if role else "") + "/>"


# ---- the page's finding over two-sided totals (P5 prototype) -------------------------------------------------------------
# A data shape, not a chart: a leaf whose picture has two sides of named nodes, each node's value a ledger entry (a flow's
# sources and destinations; later a composition's parts and wholes), hands its nodes to two_sided and draws what comes back:
# the subject (one node, in the accent), the headline the page prints as its title, one short note per side comparing its
# first node with its second. Program rules only, no model word, no topic word, and no word of its own: every name is the
# request's label marked with its name row, every number a ledger entry, the words the word table's (FINDING_WORDS: keys of
# words.zh.json that exist today, so the table and the flow's copy count do not grow).
#   - a side takes part when it has two or more nodes besides a merged one, its largest above its second, the two printing
#     differently (a value another node prints alike is no one's own), and no merged node at or above its largest;
#   - the subject: the largest node of the side whose largest holds the greater share of its side's sum (the first side on a
#     tie); no side taking part, no finding (the page keeps its title, no accent, no note);
#   - the headline: the subject's name, its value and the unit's first segment, then the word of FINDING_WORDS["above"]
#     and in FINDING_WORDS["paren"] the second's name and value, so it says whom it is above (11-04: a headline ending
#     on "above the second" with no second named left the reader to find it); it states next (data-cmp next, data-a the
#     subject's value, data-b the second's), which the page check confirms over the set it derives from the ledger (every
#     value fact of the same table, time, format and filter dimension), never from the leaf;
#   - a note per side taking part, at its largest node: name, value, the same word, and in FINDING_WORDS["paren"] the second's
#     name and value; it states next (data-cmp next, data-a the first, data-b the second of that derived set).
FINDING_WORDS = {"above": "column.note.vs_next", "paren": "paren", "scope": "scope.within", "times": "column.note.times_next"}
FINDING_RELATION = {"headline": "next", "note": "next"}
# The core's comparisons (next_ledger.rs comparisons, the request's knobs.comparisons; run.Panel sets them): {fact key:
# {"first", "second": codes, "scoped": the set is narrower than the request's codes, a statement over it says the scope}};
# None: a request from a core that sends none (every finding drawn as before).
COMPARISONS = None


def compared(src):
    """The core's comparison of the fact a ledger src prints (fact:<k>, its .n or .r part), or None."""
    k = src.removeprefix("fact:")
    got = COMPARISONS or {}
    return got.get(k) or got.get(k[:-2] if k.endswith((".n", ".r", ".w", ".p")) else k[:-3] if k.endswith((".wu", ".pu")) else k)


def confirmed(src, first, second):
    """Whether a statement of `first` above `second` over the fact of `src`, with no scope words, is one the core confirms:
    its comparison names the two and is not scoped. True without question only where the core sends none (None)."""
    c = compared(src)
    return COMPARISONS is None or (c is not None and not c.get("scoped") and (c.get("first"), c.get("second")) == (first, second))


def finding_side_top(nodes):
    """(first, second) of a side that takes part, else None; nodes [(code, value, text_src)], "_other" the merged node.
    The side's set is every node, the merged one included, as the page check (next_ledger.rs relation_holds) derives it from
    the fact definitions: the first is above every other node and prints differently from each, the second above every node
    after it and prints differently from each, and both are named nodes; anything less and the side claims nothing."""
    r = sorted(nodes, key=lambda n: (-n[1], n[0]))
    if len(r) < 2 or "_other" in (r[0][0], r[1][0]): return None
    above = lambda x, rest: all(x[1] > n[1] and FX.text(x[2]) != FX.text(n[2]) for n in rest)
    if not above(r[0], r[1:]) or not above(r[1], r[2:]): return None
    return r[0], r[1]


def _finding_word(key, **parts):
    """The word table's entry as segments, each {placeholder} the given segments; a digit in its words refuses."""
    t = WD.WORDS[key]; out = []; at = 0
    for m in re.finditer(r"\{(\w+)\}", t):
        if m.start() > at: out.append({"w": t[at:m.start()]})
        if m.group(1) not in parts: raise Refused(f"the word {key} is given no {m.group(1)}")
        out += parts[m.group(1)]; at = m.end()
    if at < len(t): out.append({"w": t[at:]})
    if any(FX.digit(s["w"]) for s in out if "w" in s): raise Refused(f"the word {key} holds a digit")
    return out


def two_sided(sides, unit, share_words=None, totals=None, times=None):
    """sides: [(name kind, nodes [(code, value, text_src[, share_src])], side sum)] in the picture's order; unit: the
    picture's unit segments; share_words: per side, the word key ({p} the share, printed whole: its percent sign with it)
    a note at a node with a share_src ends on: how much of its side the largest node holds (B1: a registered relation,
    share of the total, the core's own facts over the rows); totals: per side, the whole's ledger src, which the note does
    not print (the note is long enough) but which says the side is whole; a side with none says no share; times: per side,
    layer 1's {"a", "b", "src"}, its first node as a multiple of its second (op times, the core's fact). None, or {"side",
    "subject", "headline": segs, "cmp": ("next", a_src, b_src), "notes": [{"side", "code", "segs", "cmp": ("gt", a_src, b_src)}]};
    segs {"w"}, {"src", "bold"}, {"name", "kind"}, and the unit's first segment. The headline says how far the subject is above
    the second: the above word and the second's value in its paren, then how many times the second it is
    (column.note.times_next) where layer 1 gives that side's ratio of these two and it prints above 1.0; never the above word
    alone (11-28: half a comparison)."""
    tops = [finding_side_top(nodes) for _, nodes, _ in sides]
    tops = [t if t and confirmed(t[0][2], t[0][0], t[1][0]) else None for t in tops]  # a side the core does not confirm says nothing
    shares = [(t[0][1] / s if t and s > 0 else -1.0) for t, (_, _, s) in zip(tops, sides)]
    if max(shares) < 0: return None
    i = shares.index(max(shares)); kind, nodes, _ = sides[i]; a = tops[i][0]
    nm = lambda code, k: {"name": code, "kind": k}
    u = list(unit[:1])
    head = [nm(a[0], kind), {"w": " "}, {"src": a[2], "bold": True}] + ([{"w": " "}] + u if u else []) + _finding_word(FINDING_WORDS["above"])
    notes = []
    for j, ((k, _, _), t) in enumerate(zip(sides, tops)):
        if not t: continue
        x, y = t
        segs = [nm(x[0], k), {"w": " "}, {"src": x[2], "bold": True}] + _finding_word(FINDING_WORDS["above"]) + \
            _finding_word(FINDING_WORDS["paren"], v=[nm(y[0], k), {"w": " "}, {"src": y[2], "bold": True}])
        share = bool(share_words and share_words[j] and totals and totals[j] and len(x) > 3 and x[3])
        if share: segs += _finding_word(share_words[j], p=[{"src": x[3], "bold": True}])
        notes.append({"side": j, "code": x[0], "segs": segs, "cmp": (FINDING_RELATION["note"], x[2], y[2]), "share": share})
    b = tops[i][1]  # the headline (and, B11, the dek) state the subject's side as its note does, with the unit: first, its value, then the second's
    dek = head + _finding_word(FINDING_WORDS["paren"], v=[nm(b[0], kind), {"w": " "}, {"src": b[2], "bold": True}])
    t = side_times(times, i, a[0], b[0])
    # the next stays stated as the page check reads it (the above word, both entries printed); the ratio follows it
    title = dek + _finding_word(FINDING_WORDS["times"], t=[{"src": t, "bold": True}]) if t else dek
    # 11-28: the subject's own note says what the headline says (its value, the above word, the second in its paren) unless it
    # ends on its side's share; such a note is left out where another note stays, so the page states it once
    if len(notes) > 1: notes = [n for n in notes if n["side"] != i or n["share"]]
    return {"side": i, "subject": a[0], "headline": title, "cmp": (FINDING_RELATION["headline"], a[2], b[2]), "notes": notes,
            "dek": dek, "dek_cmp": (FINDING_RELATION["note"], a[2], b[2])}


def side_times(times, i, first, second):
    """Side i's ratio src from layer 1's per side {"a", "b", "src"} (two_sided `times`, in the sides' order), only where it is
    of this first over this second and prints above 1.0 (a ratio that prints 1.0 says no gap); else None."""
    t = (times or [None, None])[i] if i < len(times or []) else None
    if not t or (t.get("a"), t.get("b")) != (first, second): return None
    try: v = float(FX.text(t["src"]).replace(",", ""))
    except (KeyError, ValueError): return None
    return t["src"] if v > 1.0 else None


def finding_plain(segs):
    """A finding's segments (wbkit.two_sided) as printed: words, a node's name as named() prints it, a src's ledger text."""
    return "".join(s["w"] if "w" in s else named(s["name"], s["kind"])[1] if "name" in s else FX.text(s["src"]) for s in segs)


def finding_html(segs, tag="tspan"):
    """A finding's segments marked: in svg (tspan) a name as named() marks it and a value bold, both by their rows; in html
    (span) the same marks on spans, a value in <b class="n"> as FX.fill prints a number."""
    out = []
    for s in segs:
        if "w" in s: out.append(html.escape(s["w"], quote=False))
        elif "name" in s:
            inner, nm = named(s["name"], s["kind"])
            out.append(inner if tag == "tspan" else f'<span data-src="{esc(name_row(s["name"], s["kind"]))}">{esc(nm)}</span>')
        elif s.get("bold"): out.append(f'<tspan font-weight="700">{FX.entry(s["src"], "tspan", None)}</tspan>' if tag == "tspan" else f'<b class="n">{FX.entry(s["src"], "span", None)}</b>')
        else: out.append(FX.entry(s["src"], tag, None))
    return "".join(out)


def check_codes(node, v, known):
    """A knob's comma list of codes must name drawn codes."""
    bad = [c for c in v.split(",") if c and c not in known]
    if bad: raise Refused(f"{node}: names {bad}, codes the request does not hold")
    return {c for c in v.split(",") if c}


def accent_only(node, d, marked):
    """The codes of `marked` (the members a leaf marks: its accent rows, lead dots or lit glyphs) drawn in the accent colour: all of
    them, or, when the data gives "accent_only" (a story page: the members its section's headline names, story.accent_only), those
    of them it lists. The others keep their place, labels and order, in the leaf's look for a mark that is not the accent."""
    only = d.get("accent_only")
    if only is None: return set(marked)
    if not isinstance(only, list) or not all(isinstance(c, str) for c in only): raise Refused(f"{node}: accent_only is a list of codes")
    return set(marked) & set(only)


# A mark a leaf draws in dark ink for emphasis (a highlighted row not in the accent, a call-out's dot, the later period's bar, a change's
# bar): on a story page (data "ink_only", story.accent_only) near-black is the page headline's contrast alone, beside the focus it is the
# other end of (11-29: dark bars and dots on other members read as a second focus beside the red); every other such mark is the mid grey.
# The mark contract (12-06): a mark that stands for one member (a bar, dot, line, cell, circle, map shape, slope line, change dot) carries
# data-code="<the member's code>"; a mark that is no member's (the gap ribbon, an average or target rule, a bracket, the omit line, a legend
# swatch, a leader, the merged rest) carries data-role="<kind>" and no data-code. NONMEMBER_ROLES is the kinds; a subject's own data-role
# (target, contrast: tier_map_open, dumbbell_open, nested_circles) sits on a member's mark with its code and is not in this set.
NONMEMBER_ROLES = ("mean", "whole", "goal", "gap", "bracket", "leader", "legend", "omit", "cut", "other", "ref", "land", "rule", "band", "pace", "now",
                   "needed", "run", "link", "year", "measure", "arrow", "bullet", "frame", "period")
INK_MARK, MARK_GREY = "var(--t-title)", "var(--t-sec)"
# (12-04) The page headline's second named object's one colour (story.contrast_paint, the only source): the ink, or on a page that gives
# it a colour of its own (a two-colour page, story.two_colours) the second colour; story.accent_only hands it to every leaf as data
# "contrast_paint", so the object is drawn alike in every chart of the page (one object, one colour).
SECOND_PAINTS = (INK_MARK, "var(--accent2)")


def contrast_paint(node, d):
    """The paint of the page headline's other end in this leaf: the data's "contrast_paint" (one of SECOND_PAINTS), else the ink."""
    p = d.get("contrast_paint", INK_MARK)
    if p not in SECOND_PAINTS: raise Refused(f"{node}: contrast_paint is one of {SECOND_PAINTS}")
    return p


def mark_ink(node, d, code):
    """The fill of a dark emphasis mark for `code` (None: a mark of no member): the ink, or, when the data gives "ink_only" (a story page),
    the headline's other end's paint (contrast_paint: the ink, or its own colour on a two-colour page) for a code it lists and MARK_GREY
    for any other."""
    only = d.get("ink_only")
    if only is None: return INK_MARK
    if not isinstance(only, list) or not all(isinstance(c, str) for c in only): raise Refused(f"{node}: ink_only is a list of codes")
    return contrast_paint(node, d) if code in only else MARK_GREY


# Two neighbouring grey steps (a ramp's, a class look's) stand GREY_STEP_L or more CIELAB L* apart, so a step is told from the next at a
# glance (q1 1129: three map greys 11 and 12 L* apart read as "very close, hard to tell apart"). The threshold is ColorBrewer's own: its
# sequential Greys schemes of 3 to 5 classes (colorbrewer2.org, Brewer and Harrower) keep their neighbouring steps 15.2 L* apart at the
# least (3: 95 / 77 / 42; 5: 97 / 82 / 62 / 42 / 15); its 6 classes and more drop to 10, past the steps a reader matches to a key.
GREY_STEP_L = 15
# The map leaves' (member_map, tile_map) steps on a story page, where a section's red is the members its headline names: five
# steps of one grey (the ink mixed into the light ground), so a value's step is read by its darkness and only the named members
# stand out, filled in the accent (accent_only). The lightest step stays darker than the land of no member (--empty); the five stand
# GREY_STEP_L apart (L* 87 / 71 / 56 / 39 / 23). A text on a step below GREY_LIGHT_INK is dark (4.56:1 on the third step, over the
# 4.5:1 of WCAG AA the page check holds), from it on white. Without accent_only (no story page) a map keeps the accent's own five steps.
GREY_RAMP = [f"color-mix(in srgb, var(--t-title) {p}%, #eeeeec)" for p in (10, 32, 53, 74, 93)]
GREY_LIGHT_INK = 3
# The three classes at two cuts on a story page (member_map classes=cuts, rankbar class_cuts), lowest first, where the accent is the
# named members' alone: the lowest a pale neutral grey, the middle a darker neutral grey, the highest a warm grey one step darker
# still (L* 87 / 70 / 54, GREY_STEP_L apart; the highest a little warm, chroma 5, no red hue). Red means one thing in a chart, the
# members the page headline names (11-28: a highest class in the accent's tint beside a named member's full accent read as red twice,
# two meanings); each class stays darker than the land of no member on such a map (STORY_EMPTY) and the page ground, and far from the
# accent (delta E 65 or more).
# (12-03) each is the page's colour set's class (palette.root_css: --cls-1..3, --cls-empty) with the grey mix as the fallback of a page that sets none
STORY_CLASS_FILLS = ("var(--cls-1, color-mix(in srgb, var(--t-title) 14%, #f8f6f3))", "var(--cls-2, color-mix(in srgb, var(--t-title) 36%, #f8f6f3))",
                     "var(--cls-3, color-mix(in srgb, var(--t-title) 54%, #f3e9d8))")
STORY_EMPTY = "var(--cls-empty, color-mix(in srgb, var(--t-title) 6%, #f8f6f3))"   # the land of no member under STORY_CLASS_FILLS: paler than the lowest class (the sample page's own)

# A category's colour on a story page (11-28: one category, one colour, the whole page): the greys a 100% bar gives its parts after its
# highlighted one, lightest, darkest, middle in turn (stacked100 says why these three), the ink of a highlighted part that is not the page
# headline's subject, and the accent, the subject's alone. story.page_fills makes one map of them for the page and hands it (data "fills")
# to every chart that draws those categories (the 100% bars, the ranked categories), so a part is one colour in each.
PART_GREYS = ("#d3d3d3", "#474747", "#8c8c8c")
PART_INK = "var(--t-title)"
ACCENT = "var(--accent)"
import palette as PAL
PAGE_FILLS = (ACCENT, PART_INK) + PART_GREYS + PAL.part_colours()   # the greys of a page with no colour set, and every colour of the three sets


def ink_on(fill):
    """The ink of a text on a fill: --bg (paper) on a dark fill, --t-dark on a light one, whichever has the better WCAG contrast (a hex fill),
    the page's known fills by name (the accent and the ink: paper; the three greys: as stacked100 sets them)."""
    if fill == ACCENT: return "var(--on-accent,var(--bg))"   # the page's colour set says what reads on its accent (palette.on_accent)
    if fill in (PART_INK, PART_GREYS[1]): return "var(--bg)"
    if not (isinstance(fill, str) and len(fill) == 7 and fill[0] == "#"): return "var(--t-dark)"
    lin = lambda v: (v / 255 / 12.92) if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(int(fill[i:i + 2], 16)) for i in (1, 3, 5))
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    dark, paper = (y + 0.05) / (0.0132 + 0.05), (0.92 + 0.05) / (y + 0.05)   # --t-dark #1f1e1d, --bg #f8f6f3 (luminance 0.013, 0.92)
    if max(dark, paper) < 4.5 and (y + 0.05) / 0.05 >= 4.5: return "#000000"   # a mid tone neither of them reaches 4.5 on (a mid green): black does
    return "var(--t-dark)" if dark >= paper else "var(--bg)"


def page_fills_of(node, d):
    """The data's page colours ({code: fill}, story.page_fills) checked, {} with none: each fill one of PAGE_FILLS, and the accent only for a
    code the data's accent_only lists (red is the page headline's subject alone; a leaf never takes it from the map for another code)."""
    m = d.get("fills")
    if m is None: return {}
    if not isinstance(m, dict) or not all(isinstance(c, str) and v in PAGE_FILLS for c, v in m.items()):
        raise Refused(f"{node}: fills is {m!r}; {{code: one of {list(PAGE_FILLS)}}}")
    red = {c for c, v in m.items() if v == ACCENT}
    if red - set(d.get("accent_only") or []): raise Refused(f"{node}: fills gives the accent to {sorted(red - set(d.get('accent_only') or []))}, which accent_only does not list")
    return dict(m)


def map_fills(node, d, codes, accent_ramp):
    """(the five step fills, the codes filled in the accent over their step) of a map leaf: the accent's ramp and none apart, or,
    when the data gives accent_only (story.accent_only), GREY_RAMP and the codes of `codes` it lists (accent_only)."""
    if d.get("accent_only") is None: return accent_ramp, set()
    return GREY_RAMP, accent_only(node, d, codes)


def named_row(hot, labelled):
    """Whether a map draws the line saying what its accent marks (map_named_key): some member is in the accent and not every such member
    carries its own name and value on the map (a direct label says it better than a key: 11-29, q1's top member and its value at its country)."""
    return bool(hot) and not set(hot) <= set(labelled)


def key_labelled(node, d, labelled):
    """The codes of `labelled` (the members a map labels with their name and value) whose label says why they are red: on a story page
    (data "headline_names", story.accent_only: the codes the section's own headline names) those of them the section's headline names;
    a member red as the page headline's subject that this section's headline does not name still takes the key (11-30: its name on the
    map says which member, not why it alone is red); without the data, all of them."""
    only = d.get("headline_names")
    if only is None: return set(labelled)
    if not isinstance(only, list) or not all(isinstance(c, str) for c in only): raise Refused(f"{node}: headline_names is a list of codes")
    return set(labelled) & set(only)


def named_key_segs(hot):
    """The words of the map legend's accent line: the accent's colour (words map.legend.named) and the members it marks, by name (in code order, the join word
    between them): what is coloured, not a fixed phrase about the headline."""
    sg = [{"word": "map.legend.named"}]
    for i, c in enumerate(sorted(hot)):
        if i: sg.append({"word": "story.join"})
        sg.append({"name": c})
    return sg


def map_named_key(B, x, y, size, hot, labelled=()):
    """The map legend's second line on a story page: an accent swatch and the words saying it marks the members the section's
    headline names (words map.legend.named); nothing when no member is in the accent, or when every member in the accent is labelled
    on the map with its name and value (`labelled`, the codes the map labels so: named_row). Returns (svg, right edge)."""
    if not named_row(hot, labelled): return "", x
    sw = f'<rect x="{x:.1f}" y="{y - size * 0.8:.1f}" width="{size}" height="{size}" fill="var(--accent)" data-part="legend named"/>'
    t, box, _ = words(B, named_key_segs(hot), "map legend", x + size + 6, y, size, "var(--t-sec)")
    return sw + t, (box[2] if box else x + size)


# The time axis of the line leaves (line.py, stacked_area.py): periods, the query form of a series, labels spread.
# A period as a number of years: 2024, 2024-03 / 2024M03 (a month), 2024-Q2 / 2024Q2 (a quarter).
_YEAR = re.compile(r"(\d{4})")
_MONTH = re.compile(r"(\d{4})(?:-|M)(\d{2})")
_QUARTER = re.compile(r"(\d{4})-?Q([1-4])")


def period_at(p):
    """A period's place on the time axis in years; a period of another form refuses."""
    if _YEAR.fullmatch(p): return float(p)
    m = _MONTH.fullmatch(p)
    if m and 1 <= int(m.group(2)) <= 12: return int(m.group(1)) + (int(m.group(2)) - 1) / 12
    m = _QUARTER.fullmatch(p)
    if m: return int(m.group(1)) + (int(m.group(2)) - 1) / 4
    raise Refused(f"line: the period {p!r} is no year, quarter or month")


def period_of(src):
    """The period a series src names (series:<table>/<codes>:<period>:<column>)."""
    parts = src.rsplit(":", 2) if isinstance(src, str) else []
    if len(parts) != 3 or not src.startswith("series:"): raise Refused(f"line: {src!r} is no series src")
    return parts[1]


def query_points(q, code):
    """A series' points by the query form: the request's series cells of q's table at q's filter and `code` on q's
    by-dimension, from..to when q bounds them, in period order (geometry only: the values are read back by wbkit.val)."""
    if q["table"] not in (FX.TABLES or {}): raise Refused(f"line: the request holds no table {q['table']}")
    lo, hi = (period_at(str(q[k])) if q.get(k) is not None else None for k in ("from", "to"))
    out = []
    for c in FX._rows(FX.TABLES, {"table": q["table"], "filter": {**(q.get("filter") or {}), q["by"]: code}}):
        src = FX.SRCS.get(id(c), "")
        if not src.startswith("series:"): continue
        t = period_at(period_of(src))
        if (lo is None or t >= lo) and (hi is None or t <= hi): out.append((t, src))
    return [src for _, src in sorted(out)]


def spread(want, lo, hi, gap):
    """Baselines as near the wanted ones as they can be, in the same order, each `gap` or more below the one before and all
    within [lo, hi]; None when they cannot all fit."""
    if not want: return []
    if (len(want) - 1) * gap > hi - lo + 1e-9: return None
    out = []
    for y in want:  # down: each at its wanted place or just below the one above
        out.append(max(min(max(y, lo), hi), out[-1] + gap if out else lo))
    out[-1] = min(out[-1], hi)
    for i in range(len(out) - 2, -1, -1):  # up: no one past the bottom, each just above the one below
        out[i] = min(out[i], out[i + 1] - gap)
    return out if out[0] >= lo - 1e-9 else None


# The dots' scale (change_dots): here in the drawing kit so a drawing leaf imports no planner module (findings reads files; node-file-reads-pinned).
# findings.nice_range is the same function for the planner's own row cut (parts_story); test_leaves_change_dots pins the two equal.
NICE_STEPS = (1.0, 2.0, 2.5, 5.0, 10.0)


def nice_range(lo, hi, n=10):
    """(base, top) of a scale over the values' own range, not from 0 (Cleveland's dot charts: a dot's position is read against the
    others, never as a length from 0): the step the first of NICE_STEPS times a power of ten that holds the span in n steps or
    fewer (ten: a scale whose steps print nowhere can be fine, so the values fill most of it), the lowest value taken down and the
    highest up to a whole step. Geometry only (a leaf that prints no axis number reads it;
    an axis that prints numbers keeps layer 1's ticks, next_facts ticks). A span of 0 widens to the step of the value itself."""
    lo, hi = float(min(lo, hi)), float(max(lo, hi))
    span = hi - lo or abs(hi) or 1.0
    raw = span / n
    p = 10.0 ** math.floor(math.log10(raw))
    step = next(m * p for m in NICE_STEPS if m * p >= raw * (1 - 1e-9))
    base, top = math.floor(lo / step + 1e-9) * step, math.ceil(hi / step - 1e-9) * step
    if top <= base: top = base + step
    return base, top


# (12-06, sm10 and sm4: an axis from 0 whose first printed tick is 20 or 5 read as data under the scale) the 0 of an axis from 0, line and pair_bars alike
def zero_tick(printed, base, srcs, node, low):
    """`printed` ([(raw, entry)], ascending) with the axis's 0 put first where the axis starts at 0 and a mark (its lowest value `low`) stands
    under the lowest printed tick: the entry fact:<key>.tick0 of the axis fact the ticks belong to (srcs, fact:<key>.tick<i>), when the ledger holds it and it prints 0;
    else as it is (the caller refuses a mark under the lowest printed tick)."""
    if base != 0 or not printed or printed[0][0] <= 0 or low >= printed[0][0] or not srcs: return printed
    m = re.fullmatch(r"(fact:.+)\.tick[0-9]+", str(srcs[0]))
    src = f"{m.group(1)}.tick0" if m else None
    if not src or src not in (FX.LEDGER or {}): return printed
    try: v = float(FX.text(src).replace(",", ""))
    except ValueError: raise Refused(f"{node}: the tick {FX.text(src)!r} ({src}) is no number")
    if v != 0: raise Refused(f"{node}: the base tick {src} prints {FX.text(src)!r}, not 0")
    return [(0.0, ent(src))] + list(printed)
