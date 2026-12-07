"""rank_steps layer: every member's rank over two or more periods as a STEPPED line (a horizontal run through each period, a vertical
jump at the border between two periods), the periods left to right, rank 1 at the top, in rank_slope.py's layer style. It answers "who
overtook whom, and when": a run that is a row higher than the last one is a member that passed others in that period, and where two
lines jump past each other the two swapped. The ranks are the members' values, highest first, at each period; the leaf works them out
from the series cells (geometry) and refuses a printed rank that is not the one the cells give, so a rank on the page is a rank of the
numbers. Members that tie share their rank number and keep a row of their own (by code). Every member is a faint grey line; the ones
the data names (data "accent", at most two: the first in the accent colour, the second in the second colour) are heavier and in the accent colour; the row of the whole (data "ref") is bold in ink.
Each end prints "<rank> <name>": the rank a ledger entry (the first layer's position fact), the name the request's label marked
with its name row; the left end names the first period's rank, the right end the last period's. A dense chart (more rows than DENSE)
labels only the marked rows and the top and the bottom of each end. A line is a stroke, never under a text. Every printed number is
a ledger entry printed with FX.entry.

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs,                      # what is ranked, once, in the head
  "name_kind": "place" | <kind>?,                   # how a row's name is looked up (default place)
  "periods": [ledger src, ...],                     # period:<table>:<period> entries, earliest first (two or more), printed over the runs
  "rows": [{"code": code,                           # a member (or the whole); its name is the request's label for the code
            "cells": [series src, ...],             # its cell at each period, in the periods' order (geometry only)
            "ranks": [ledger src, ...]}],           # its rank at each period as printed (layer 1's position facts)
  "accent": [code, ...]?,                           # rows drawn in the accent (at most two; the second is in accent2)
  "accent_only": [code, ...]?,                      # of those, the ones that keep the accent colour (wbkit.accent_only)
  "ref": code?,                                     # the row of the whole, drawn bold in ink
  "footnote": segs?}                                # layer 1's line under the picture
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each row's rank at each period (op position
over every member of the table, so the rows are all of them).
needs new wording: none fixed; the names, the periods and the line come from the data as segments and entries.
Refuses: fewer than two periods, fewer than four rows, a row twice, a code that is no code, a row with a cell or a rank entry missing,
a cell at another period than its column's, periods not rising, a printed rank that is not a whole number or not the rank the cells
give, an accent that is no row or more than two, a ref that is no row, every member holding the same rank at every period, a digit
in a literal word, a text that leaves the picture or overlaps another, a board too narrow (the runs would not fit)."""
import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "rank_steps"
ROWS_MIN, PERIODS_MIN = 4, 2
DENSE = 15   # more rows than this: only the marked rows and the two ends of each end column keep a label, the other lines are fainter
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"), row=(20, (16, 40, 1), "distance between two rows in px"),
    step_w=(90, (40, 240, 2), "px of the horizontal run through one period"),
    line_w=(1.2, (0.8, 3, 0.1), "a plain line's width in px"), mark_w=(2.6, (1.5, 5, 0.1), "an accent line's width in px"),
    dot_r=(3, (2, 6, 0.5), "radius px of the dot at a line's two ends"))


def whole_number(src, what):
    """A printed rank as an integer; text that is no whole number refuses."""
    t = FX.text(src)
    if not t.isdigit(): raise Refused(f"rank_steps: {what}'s rank {t!r} ({src}) is no whole number")
    return int(t)


def ranks(vals):
    """{code: rank} highest first, a tie sharing the place (1 and the number of codes above it), as the first layer's position fact does."""
    return {c: 1 + sum(1 for w in vals.values() if w > v) for c, v in vals.items()}


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        K.segs(d.get("title"), "title"); K.segs(d.get("unit"), "unit")
        kind = d.get("name_kind", "place")
        per = d.get("periods")
        if not isinstance(per, list) or len(per) < PERIODS_MIN: raise Refused(f"rank_steps: the spec holds fewer than {PERIODS_MIN} periods")
        if not all(isinstance(s, str) and s.startswith("period:") for s in per): raise Refused(f"rank_steps: the period entries {per!r} are no period:<table>:<period>")
        names = [s.rsplit(":", 1)[1] for s in per]
        at = [K.period_at(p) for p in names]
        if any(b <= a for a, b in zip(at, at[1:])): raise Refused(f"rank_steps: the periods {names} do not rise left to right")
        P = len(per)
        f.P, f.periods = P, [K.ent(s) for s in per]
        rows = d.get("rows")
        if not isinstance(rows, list) or len(rows) < ROWS_MIN: raise Refused(f"rank_steps: the spec holds fewer than {ROWS_MIN} rows")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"rank_steps: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"rank_steps: the rows {twice} come twice")
        f.rows = []
        for r in rows:
            c = r["code"]
            cells, rk = r.get("cells"), r.get("ranks")
            if not isinstance(cells, list) or len(cells) != P or not all(cells): raise Refused(f"rank_steps: row {c} lacks a cell at one of the {P} periods")
            if not isinstance(rk, list) or len(rk) != P or not all(rk): raise Refused(f"rank_steps: row {c} lacks a rank's ledger entry at one of the {P} periods")
            vals = [K.val(s) for s in cells]
            for p, s in enumerate(cells):
                if K.period_of(s) != names[p]: raise Refused(f"rank_steps: row {c}'s cell {s} is not at the period {names[p]} of its column")
            f.rows.append(dict(code=c, v=vals, r=[whole_number(s, c) for s in rk], t=[K.ent(s) for s in rk], name=K.named(c, kind)))
        for p in range(P):
            own = ranks({r["code"]: r["v"][p] for r in f.rows})
            for r in f.rows:
                if r["r"][p] != own[r["code"]]:
                    raise Refused(f"rank_steps: row {r['code']}'s printed rank {r['r'][p]} at {names[p]} is not the rank its cell gives ({own[r['code']]})")
        if all(len(set(r["r"])) == 1 for r in f.rows): raise Refused("rank_steps: every member holds the same rank at every period")
        acc = d.get("accent") or []
        if not isinstance(acc, list) or len(acc) > 2 or not all(isinstance(a, str) for a in acc): raise Refused("rank_steps: accent is a list of at most two codes")
        if any(a not in codes for a in acc): raise Refused(f"rank_steps: accent names {[a for a in acc if a not in codes]}, no row")
        f.acc = set(acc)
        f.hot = K.accent_only("rank_steps", d, acc)
        second = K.contrast_paint(NODE, d) if "contrast_paint" in d else "var(--accent2)"   # (12-04) the page's one paint of its second named object (story.contrast_paint)
        f.tint = {a: ("var(--accent)", second)[i] for i, a in enumerate(acc)}   # one colour a named row: the first the accent, the second the page's second paint
        text2 = "var(--accent2-text, var(--accent2))" if second == "var(--accent2)" else second
        f.tint_text = {a: ("var(--accent-text, var(--accent))", text2)[i] for i, a in enumerate(acc)}   # its labels in the colour's type variant (4.5:1)
        f.ref = d.get("ref")
        if f.ref is not None and f.ref not in codes: raise Refused(f"rank_steps: ref {f.ref!r} is no row")
        # each period's order: by value (the rank), a tie by code, one row of its own to each member
        for p in range(P):
            for i, r in enumerate(sorted(f.rows, key=lambda r: (-r["v"][p], r["code"]))): r.setdefault("slot", [0] * P)[p] = i
        n = len(f.rows)
        f.dense = n > DENSE
        for r in f.rows:   # a dense chart names only what the data marks and the top and the bottom of either end
            r["lab"] = (not f.dense) or r["code"] in f.acc or r["code"] == f.ref or any(r["slot"][p] in (0, n - 1) for p in (0, P - 1))
        size = f.size
        f.lw = max(tw(r["name"][1], size) + tw(r["t"][p][1], size) + 6 for r in f.rows if r["lab"] for p in (0, P - 1))
        f.x0 = 8 + f.lw + 10 + k("dot_r")
        f.x1 = f.x0 + P * k("step_w")
        if f.x1 + k("dot_r") + 10 + f.lw + 8 > f.W: raise Refused(f"rank_steps: the board ({f.W:.0f} px) is too narrow for {P} runs of {k('step_w'):g} px and the labels")
        f.H = 0


def cl_rank_steps(f, occ):
    d, size, W, r0, P = f.d, f.size, f.W, f.k("dot_r"), f.P
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, d["title"], d["unit"], size, f.k("title_size"))]
    ky = 22 + size * 2.0
    sw = f.k("step_w")
    for p, (svg_, txt_) in enumerate(f.periods):   # the key: each period's entry over its run
        o.append(K.txt(B, f.x0 + (p + 0.5) * sw, ky, size, "var(--t-sec)", svg_, tw(txt_, size), anchor="middle", weight=700, tag=f"key period {p}"))
    top = ky + size * 1.2
    pitch = f.k("row")
    yo = lambda slot: top + pitch * (slot + 0.5)
    ordered = sorted(f.rows, key=lambda r: (r["code"] in f.acc or r["code"] == f.ref, r["code"]))   # plain lines first, the marked ones over them
    for r in ordered:
        hot, whole = r["code"] in f.hot, r["code"] == f.ref
        ink = f.tint[r["code"]] if hot else "var(--t-title)" if whole else "var(--t-sec)"
        faint = f.dense and not (hot or whole or r["lab"])   # a middle line of a dense chart: a fainter grey stroke
        op = 1 if hot or whole else 0.18 if faint else 0.45
        ys = [yo(s) for s in r["slot"]]
        pts = [(f.x0, ys[0])]
        for p in range(P):   # the run through period p, then the jump to the next period's row at the border
            xb = f.x0 + (p + 1) * sw
            pts.append((xb, ys[p]))
            if p < P - 1: pts.append((xb, ys[p + 1]))
        path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        dim = ' fill-opacity="0.3"' if faint else ""
        o.append(f'<path d="{path}" fill="none" stroke="{ink}" stroke-width="{f.k("mark_w") if hot or whole else f.k("line_w")}" stroke-opacity="{op}" '
                 f'stroke-linejoin="round" stroke-linecap="round" data-code="{esc(r["code"])}" data-rows="{",".join(str(s) for s in r["slot"])}"/>')
        o.append(f'<circle cx="{f.x0:.1f}" cy="{ys[0]:.1f}" r="{r0}" fill="{ink}"{dim} data-code="{esc(r["code"])}"/>')
        o.append(f'<circle cx="{f.x1:.1f}" cy="{ys[-1]:.1f}" r="{r0}" fill="{ink}"{dim} data-code="{esc(r["code"])}"/>')
    for r in f.rows:
        if not r["lab"]: continue
        hot, whole = r["code"] in f.hot, r["code"] == f.ref
        fill = f.tint_text[r["code"]] if hot else "var(--t-title)" if whole else "var(--t-body)"
        wt = 700 if hot or whole else 400
        nm_svg, nm = r["name"]
        (ra_svg, ra_t), (rb_svg, rb_t) = r["t"][0], r["t"][-1]
        ya, yb = yo(r["slot"][0]), yo(r["slot"][-1])
        xl, xr = f.x0 - r0 - 8, f.x1 + r0 + 8
        # the start label, right-aligned against the left dots: the name, then the rank beside the dots; the end label mirrored
        o.append(K.txt(B, xl, ya + size * 0.35, size, fill, ra_svg, tw(ra_t, size), anchor="end", weight=wt, tag=f"start rank {r['code']}"))
        o.append(K.txt(B, xl - tw(ra_t, size) - 6, ya + size * 0.35, size, fill, nm_svg, tw(nm, size), anchor="end", weight=wt, tag=f"start name {r['code']}"))
        o.append(K.txt(B, xr, yb + size * 0.35, size, fill, rb_svg, tw(rb_t, size), weight=wt, tag=f"end rank {r['code']}"))
        o.append(K.txt(B, xr + tw(rb_t, size) + 6, yb + size * 0.35, size, fill, nm_svg, tw(nm, size), weight=wt, tag=f"end name {r['code']}"))
    y = top + pitch * len(f.rows)
    if d.get("footnote"):
        y += size * 1.5
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


RANK_STEPS_LAYERS = dict(rank_steps=(cl_rank_steps, None))
RANK_STEPS_SVG = ["rank_steps"]


def draw(h):
    f = Frame(h)
    inner = cl_rank_steps(f, occ=prod.Occ())
    return K.svg(inner, f.W, f.H, "rank_steps"), f.W, f.H
