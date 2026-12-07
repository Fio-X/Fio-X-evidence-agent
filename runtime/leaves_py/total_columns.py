"""total_columns layer (the total block of a whole-to-parts plan): one total, drawn as columns from zero, one per
period the fetched rows hold it at; one period only is a single big number. Layout rules (create-new.md: bars from zero,
uneven years break, estimates starred; labels on the marks, no grid, the focal value bold, the unit once):
- every column starts at zero and carries its value on top; the latest column is the one accent and, with end_bold on, bold;
  every other column is the plain bar grey;
- when the largest step between two periods' years is more than break_ratio times the smallest, each gap wider than the
  smallest step gets a short dashed break mark at mid-height (the axis is not even there);
- a column whose fact is an estimate is starred and one footnote line says so;
- one period: the number alone at the big-number size (bignums' size convention, 58 px), its period under it;
- no text under 14 px (the story page's floor).
Every printed number is the request's text (a ledger entry layer 1 recomputes from the rows); the leaf computes no number it
prints, only geometry. It reads no file and imports nothing but math (a node gets everything on its one stdin line).

hero.data: {"columns": [{"period": "2024", "value": <the fact's value, geometry only>, "text": "<printed>",
             "inner": "<the text marked with its ledger entry>"?, "period_text": "<the period as printed>"?,
             "period_inner": "<the period marked with its ledger entries>"?, "estimate": bool?}, ...] (oldest first),
             "unit": "<the unit's text, printed once>", "unit_inner": "<the unit marked with its name row>"?, "estimate_note": "<words>"?}
The visual group's shell (run.py TotalFrame) gives every inner: a digit on the page is a ledger entry (a value's fact, a
period's period:<table>:<t> parts, the unit's name row); the plain texts are for widths only.
Refuses: no column, more columns than max_bars, a value below 0 or not a number, a text missing, periods not in order."""

import math

NODE = "total_columns"
# Each knob as prod.KNOBS states them: (default, (min, max, step) or options, what). Registered with the leaves when the
# magnitude recipe is (knobs.py imports this module and copies KNOBS into prod.KNOBS).
KNOBS = dict(
    bar_w=(44, (24, 96, 2), "column width in px"),
    gap=(18, (6, 48, 2), "space between two columns in px"),
    height=(220, (120, 400, 10), "tallest column's height in px"),
    size=(14, (14, 18, 1), "label size px (14 is the page floor)"),
    big_size=(58, (36, 72, 2), "the single number's size px (bignums' 58)"),
    end_bold=("on", ("on", "off"), "the latest column's value in bold"),
    break_ratio=(2, (1.5, 5, 0.5), "largest over smallest year step above which a break mark shows"),
    max_bars=(12, (2, 24, 1), "most columns drawn"),
)
FLOOR_PX = 14


class Refused(Exception):
    pass


def knob(knobs, name):
    default, choices, _ = KNOBS[name]
    v = (knobs or {}).get(name, default)
    if isinstance(choices, tuple) and len(choices) == 3 and all(isinstance(c, (int, float)) for c in choices):
        lo, hi, _ = choices
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not lo <= v <= hi:
            raise Refused(f"{NODE}: knob {name}={v!r} is off its range {lo}..{hi}")
    elif v not in choices:
        raise Refused(f"{NODE}: knob {name}={v!r} is none of {choices}")
    return v


def year_of(period):
    head = str(period)[:4]
    return int(head) if head.isdigit() else None


def columns_of(d, max_bars):
    cols = d.get("columns") or []
    if not cols:
        raise Refused(f"{NODE}: the spec holds no column")
    if len(cols) > max_bars:
        raise Refused(f"{NODE}: {len(cols)} columns, more than max_bars {max_bars}")
    periods = [str(c.get("period", "")) for c in cols]
    if any(not p for p in periods) or periods != sorted(periods) or len(set(periods)) != len(periods):
        raise Refused(f"{NODE}: the periods {periods!r} are not one each, oldest first")
    for c in cols:
        v = c.get("value")
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v < 0:
            raise Refused(f"{NODE}: column {c.get('period')} has no value at or above 0")
        if not isinstance(c.get("text"), str) or not c["text"].strip():
            raise Refused(f"{NODE}: column {c.get('period')} prints no text")
    return cols


def breaks_at(periods, ratio):
    """The gaps (index of the column after the gap) whose year step is wider than the smallest, when the largest step is
    more than `ratio` times the smallest; none otherwise, or when a period has no year."""
    years = [year_of(p) for p in periods]
    if len(years) < 3 or None in years:
        return []
    steps = [b - a for a, b in zip(years, years[1:])]
    lo, hi = min(steps), max(steps)
    if lo <= 0 or hi / lo <= ratio:
        return []
    return [i + 1 for i, s in enumerate(steps) if s > lo]


def layout(d, knobs=None):
    """The marks of one total: mode "big" (one period) or "columns"; every text at or above 14 px."""
    k = lambda n: knob(knobs, n)
    cols = columns_of(d, k("max_bars"))
    size = max(FLOOR_PX, k("size"))
    star = lambda c: "*" if c.get("estimate") else ""
    note = d.get("estimate_note") if any(c.get("estimate") for c in cols) else None
    if any(c.get("estimate") for c in cols) and not note:
        raise Refused(f"{NODE}: an estimate is starred and the spec gives no estimate_note")
    if len(cols) == 1:
        c = cols[0]
        big = max(FLOOR_PX, k("big_size"))
        return dict(mode="big", size=size, w=None,
                    texts=[dict(text=c["text"] + star(c), inner=c.get("inner"), star=star(c), px=big, bold=True, accent=True, x=0, y=big),
                           dict(text=c.get("period_text") or str(c["period"]), inner=c.get("period_inner"), px=size, bold=False, accent=False, x=0, y=big + size + 8)],
                    bars=[], breaks=[], unit=d.get("unit"), unit_inner=d.get("unit_inner"), note=note)
    bw, gap, hmax = k("bar_w"), k("gap"), k("height")
    top = size + 8                      # room for the value over the tallest column
    base = top + hmax
    peak = max(c["value"] for c in cols)
    bars, texts = [], []
    for i, c in enumerate(cols):
        h = 0 if peak == 0 else c["value"] / peak * hmax
        x = i * (bw + gap)
        last = i == len(cols) - 1
        bars.append(dict(x=x, y=base - h, w=bw, h=h, period=str(c["period"]), accent=last))
        texts.append(dict(text=c["text"] + star(c), inner=c.get("inner"), star=star(c), px=size, bold=last and k("end_bold") == "on", accent=last,
                          x=x + bw / 2, y=base - h - 6))
        texts.append(dict(text=c.get("period_text") or str(c["period"]), inner=c.get("period_inner"), px=size, bold=False, accent=False,
                          x=x + bw / 2, y=base + size + 6))
    marks = [dict(x=i * (bw + gap) - gap / 2, y=top + hmax / 2) for i in breaks_at([c["period"] for c in cols], k("break_ratio"))]
    return dict(mode="columns", size=size, w=len(cols) * (bw + gap) - gap, base=base, texts=texts, bars=bars, breaks=marks,
                unit=d.get("unit"), unit_inner=d.get("unit_inner"), note=note)


def size_of(lay, char_w=0.6):
    """The picture's width and height: the columns' run (or the big number's rough width) and the lowest text, the unit line
    above and the note line under counted."""
    unit_h = lay["size"] + 8 if lay.get("unit") else 0
    widest = max(len(t["text"]) * t["px"] * char_w for t in lay["texts"])
    w = max(lay["w"] or 0, widest, len(lay.get("unit") or "") * lay["size"]) + 16
    h = unit_h + max(t["y"] for t in lay["texts"]) + lay["size"] * 0.5 + 8
    if lay.get("note"):
        h += lay["size"] + 10
    return int(math.ceil(w)), int(math.ceil(h))


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def svg(lay):
    """The layout as SVG: bars in the plain grey, the latest in the accent, no gridline; the unit once, above; the estimate
    note once, under."""
    out = []
    unit_h = lay["size"] + 8 if lay.get("unit") else 0
    if lay.get("unit"):
        out.append(f'<text class="tc-unit" x="0" y="{lay["size"]}" font-size="{lay["size"]}" fill="var(--t-sec)">{lay.get("unit_inner") or esc(lay["unit"])}</text>')
    for b in lay["bars"]:
        fill = "var(--accent)" if b["accent"] else "var(--bar)"
        out.append(f'<rect x="{b["x"]:.1f}" y="{b["y"] + unit_h:.1f}" width="{b["w"]:.1f}" height="{b["h"]:.1f}" fill="{fill}"/>')
    for m in lay["breaks"]:
        y = m["y"] + unit_h
        out.append(f'<line class="tc-break" x1="{m["x"] - 5:.1f}" y1="{y + 4:.1f}" x2="{m["x"] + 5:.1f}" y2="{y - 4:.1f}" '
                   f'stroke="var(--t-sec)" stroke-dasharray="2 2"/>')
    anchor = "start" if lay["mode"] == "big" else "middle"
    for t in lay["texts"]:
        fill = "var(--accent)" if t["accent"] else "var(--t-body)"
        weight = ' font-weight="700"' if t["bold"] else ""
        # a printed number comes marked with its ledger entry (inner, the visual group's shell), else as plain text
        body = t["inner"] + esc(t.get("star", "")) if t.get("inner") else esc(t["text"])
        out.append(f'<text x="{t["x"]:.1f}" y="{t["y"] + unit_h:.1f}" font-size="{t["px"]}" text-anchor="{anchor}" fill="{fill}"{weight}>'
                   f'{body}</text>')
    if lay.get("note"):
        y = max([t["y"] for t in lay["texts"]]) + unit_h + lay["size"] + 10
        out.append(f'<text class="tc-note" x="0" y="{y:.1f}" font-size="{lay["size"]}" fill="var(--t-sec)">*{esc(lay["note"])}</text>')
    return f'<g data-layer="{NODE}">' + "".join(out) + "</g>"
