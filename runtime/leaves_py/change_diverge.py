"""change_diverge layer: every member's change as one dot on one horizontal axis with a solid zero rule in the middle of the field,
in dot_strip.py's layer style. It answers "how many rose and how many fell, and how far": a member that fell stands left of the zero
rule, one that rose right of it, and the distance from the rule is the size of the change. The value is the member's relative
change, a derived fact the leaf reads and never computes. The axis is the values' own range widened to contain zero
(wbkit.nice_range over the values, zero and the ticks), so the rule is always inside the picture. Dots at nearly one value are
spread across the picture's height by a fixed rule (the dots in value order, each at the offset 0, +d, -d, +2d, ... nearest the
axis that clears every dot placed: d is a dot's width and a hair), so no two dots overlap and the same members always make the same
picture. At the top of the zero rule the two counts stand as the data gives them, the fallers' left of the rule and the risers'
right of it; the leaf counts the dots itself and refuses a picture whose count is not the one a given entry prints. Up to two named
members (data "accent": the first in --accent, the second in --accent2) carry a leader and a label, their name and printed value;
every other dot is grey. Every printed number is a ledger entry printed with FX.entry; every name is the request's label marked with
its name row; every word (the title, the unit, a count's words, the footnote) comes from the data's segments, the leaf holds no
page wording.

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs,                      # the measure's name and unit, once, in the head
  "name_kind": "place" | <kind>?,                   # how a member's name is looked up from its code (default place)
  "rows": [{"code": code,                           # a member; its name is the request's label for the code
            "value": fact src | series src,         # its change (geometry only): a derived fact's bare number in the ledger
                                                    # (fact:<k>.n) or a cell of the request's rows
            "text": ledger src}],                   # its change as printed (printed = value * scale)
  "n_up": ledger src, "n_down": ledger src,         # how many members rose and how many fell, as printed (whole numbers)
  "up_label": segs?, "down_label": segs?,           # the words after the rise count and after the fall count (the data's)
  "ticks": [ledger src, ...]?,                      # printed on the axis, ascending, each a number (printed = raw * scale)
  "scale": number?,                                 # a printed number is the value times scale (default 1)
  "accent": [code, ...]?,                           # the named members (at most two)
  "footnote": segs?}                                # layer 1's line under the picture
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each member's relative change; the
count of members above zero and of members below it; the axis ticks.
needs new wording: none fixed; every word comes from the data as segments.
Placement: a lead label stands in a row above the dots or under them (the side whose column over the dot holds fewer dots, above
on a tie), centred over its dot as far as the picture allows, joined to its dot by a vertical leader; a label that overlaps
another in its row, or whose leader would cross one, goes one row further out, up to three rows.
Refuses: fewer than four rows, a row twice, a code that is no code, a row lacking a value or a printed text, a value src that is
neither a series of the request nor a fact whose ledger text is a number, a printed text that is no number or not the value (as
rounded), a count entry missing or no whole number, a count that is not the number of dots above (or below) zero, an accent that
is no row or more than two, a digit in a literal word, a text that leaves the picture or overlaps another, a lead label that
finds no row, a board too narrow (axis under 300 px)."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "change_diverge"
ROWS_MIN, LEAD_MAX, TIERS = 4, 2, 3
AXIS_MIN = 300
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (320, 1400, 10), "picture width in px"), row=(18, (14, 40, 1), "distance between two label rows in px"),
    dot_r=(4.5, (2.5, 8, 0.5), "dot radius px"),
    labels=("on", ("on", "off"), "name the accent members on leaders (off: they are drawn in their colour with no label)"))

NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?%?")


def printed(text):
    """(number, decimals) of a printed value text; None when the text is no plain number."""
    m = NUM.fullmatch(text.strip())
    if not m: return None
    return float(text.strip().replace(",", "").replace("−", "-").rstrip("%")), len(m.group(1) or "")


def value_of(src, what):
    """A value: a fact whose ledger text is a plain number (the derived fact's bare number), or a series cell of the request."""
    if isinstance(src, str) and src.startswith("series:"): return K.val(src)
    if isinstance(src, str) and src.startswith("fact:"):
        p = printed(FX.text(src))
        if p is None: raise Refused(f"change_diverge: {what}'s value {src} prints {FX.text(src)!r}, no number")
        return p[0]
    raise Refused(f"change_diverge: {what}'s value {src!r} is neither a series of the request nor a fact")


def check_text(src, v, scale, what):
    """The printed text is the value (times scale) as rounded to its own decimals; anything else refuses."""
    t = FX.text(src); p = printed(t)
    if p is None: raise Refused(f"change_diverge: {what}'s printed value {t!r} ({src}) is no number")
    n, dec = p
    if abs(n - v * scale) > 0.5 * 10 ** -dec + 1e-9 * max(1.0, abs(v * scale)):
        raise Refused(f"change_diverge: {what} prints {t!r} ({src}), its value is {v * scale:g}")


def whole(src, what):
    t = FX.text(src)
    if not t.isdigit(): raise Refused(f"change_diverge: the {what} count {t!r} ({src}) is no whole number")
    return int(t)


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        K.segs(d.get("title"), "title"); K.segs(d.get("unit"), "unit")
        for key in ("up_label", "down_label"):
            if d.get(key) is not None: K.segs(d[key], key)
        kind = d.get("name_kind", "place")
        rows = d.get("rows")
        if not isinstance(rows, list) or len(rows) < ROWS_MIN: raise Refused(f"change_diverge: the spec holds fewer than {ROWS_MIN} rows")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"change_diverge: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"change_diverge: the rows {twice} come twice")
        scale = d.get("scale", 1)
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"change_diverge: scale {scale!r} is no number above 0")
        f.rows = []
        for r in rows:
            c = r["code"]
            if not r.get("value") or not r.get("text"): raise Refused(f"change_diverge: row {c} lacks a value or its printed text")
            v = value_of(r["value"], f"row {c}")
            if not math.isfinite(v): raise Refused(f"change_diverge: row {c}'s value is no finite number")
            check_text(r["text"], v, scale, f"row {c}")
            f.rows.append(dict(code=c, v=v, t=K.ent(r["text"]), name=K.named(c, kind)))
        # the counts: the entries' numbers against the dots' own
        for key, own, w in (("n_up", sum(1 for r in f.rows if r["v"] > 0), "up"), ("n_down", sum(1 for r in f.rows if r["v"] < 0), "down")):
            if not d.get(key): raise Refused(f"change_diverge: {key} (the count of members {'above' if w == 'up' else 'below'} zero) is missing")
            n = whole(d[key], w)
            if n != own: raise Refused(f"change_diverge: the {w} count prints {n} ({d[key]}), the dots above/below zero number {own}")
        f.up, f.down = K.ent(d["n_up"]), K.ent(d["n_down"])
        acc = d.get("accent") or []
        if isinstance(acc, str): acc = [acc]
        if not isinstance(acc, list) or len(acc) > LEAD_MAX or not all(isinstance(a, str) for a in acc) or len(set(acc)) != len(acc):
            raise Refused(f"change_diverge: accent is at most {LEAD_MAX} distinct codes")
        if any(a not in codes for a in acc): raise Refused(f"change_diverge: accent names {[a for a in acc if a not in codes]}, no row")
        f.acc = list(acc)
        f.ticks = []
        for src in d.get("ticks") or []:
            t = FX.text(src); p = printed(t)
            if p is None: raise Refused(f"change_diverge: the tick {t!r} ({src}) is no number")
            v = p[0] / scale
            if f.ticks and v <= f.ticks[-1][0]: raise Refused(f"change_diverge: the ticks are not ascending at {src}")
            f.ticks.append((v, K.ent(src)))
        vals = [r["v"] for r in f.rows] + [0.0] + [t[0] for t in f.ticks]
        f.base, f.top = K.nice_range(min(vals), max(vals))
        f.x0, f.x1 = 8 + 14, f.W - 8 - 14
        if f.x1 - f.x0 < AXIS_MIN: raise Refused(f"change_diverge: the board is too narrow for the axis (under {AXIS_MIN} px)")
        f.H = 0

    def x(f, v):
        return f.x0 + (f.x1 - f.x0) * (v - f.base) / (f.top - f.base)


def swarm(f, r):
    """{code: offset px} from the axis line: the dots in value order, each at the first of 0, +d, -d, +2d, -2d ... that clears every dot placed."""
    dd = 2 * r + 1.2
    placed, out = [], {}
    for row in sorted(f.rows, key=lambda w: (w["v"], w["code"])):
        x = f.x(row["v"])
        k = 0
        while True:
            off = 0.0 if k == 0 else dd * ((k + 1) // 2) * (1 if k % 2 else -1)
            if all(math.hypot(x - px, off - po) >= dd - 1e-9 for px, po in placed): break
            k += 1
        placed.append((x, off)); out[row["code"]] = off
    return out


def cl_change_diverge(f, occ):
    d, size, W, r0 = f.d, f.size, f.W, f.k("dot_r")
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, d["title"], d["unit"], size, f.k("title_size"))]
    off = swarm(f, r0)
    half = max(22.0, max(abs(v) for v in off.values()) + r0)
    byc = {r["code"]: r for r in f.rows}
    acc_i = {c: n for n, c in enumerate(f.acc)}
    leads = [byc[c] for c in f.acc] if f.k("labels") == "on" else []
    pitch = f.k("row")
    zx = f.x(0.0)
    (us, ut), (ds, dt) = f.up, f.down
    dl, ul = d.get("down_label"), d.get("up_label")
    wd = tw(dt, size) + (4 + sum(tw(t, size) for t, _ in K.segs(dl, "down words")) if dl is not None else 0)
    wu = tw(ut, size) + (4 + sum(tw(t, size) for t, _ in K.segs(ul, "up words")) if ul is not None else 0)
    block = (zx - 8 - wd, zx + 8 + wu)   # the counts' span: no leader runs through it
    # the side of each lead label (the column over the dot with fewer dots, above on a tie; under when a leader above would cross the counts),
    # its tier in that side's rows, and its x
    plan, tiers = [], {-1: [], 1: []}
    for r in leads:
        x = f.x(r["v"]); c = r["code"]
        near = lambda c2: abs(f.x(byc[c2]["v"]) - x) < 2 * r0 + 2
        n_up = sum(1 for c2, o_ in off.items() if c2 != c and near(c2) and o_ < off[c])
        n_dn = sum(1 for c2, o_ in off.items() if c2 != c and near(c2) and o_ > off[c])
        s_ = -1 if n_up <= n_dn else 1
        if s_ < 0 and block[0] - 2 <= x <= block[1] + 2: s_ = 1
        nm_svg, nm = r["name"]; t_svg, t_txt = r["t"]
        w = tw(nm + " " + t_txt, size)
        lx = min(max(x, 8 + w / 2), W - 8 - w / 2)
        pick = None
        for tier in range(TIERS):
            if any(p["tier"] == tier and p["x0"] < lx + w / 2 + 4 and lx - w / 2 < p["x1"] + 4 for p in tiers[s_]): continue
            if any(p["tier"] < tier and p["x0"] - 2 <= x <= p["x1"] + 2 for p in tiers[s_]): continue
            pick = tier; break
        if pick is None: raise Refused(f"change_diverge: the label of {c} finds no free row")
        p = dict(r=r, s=s_, tier=pick, x=x, lx=lx, w=w, x0=lx - w / 2, x1=lx + w / 2)
        tiers[s_].append(p); plan.append(p)
    up_rows = max([p["tier"] + 1 for p in tiers[-1]] or [0]); dn_rows = max([p["tier"] + 1 for p in tiers[1]] or [0])
    yc = 22 + size * 1.2 + pitch * (up_rows + 1) + half + 20
    ytop = yc - half - 14
    # the zero rule and the counts beside its top
    o.append(f'<line x1="{zx:.1f}" y1="{yc - half - 8:.1f}" x2="{zx:.1f}" y2="{yc + half + 8:.1f}" stroke="var(--t-title)" stroke-width="1.4" data-part="zero"/>')
    # each side reads number then words ("6 falling" left of the rule, "3 rising" right of it): the fall count stands left of its words
    dwords = sum(tw(t, size) for t, _ in K.segs(dl, "down words")) if dl is not None else 0
    if dl is not None: o.append(K.words(B, dl, "down words", zx - 8, ytop, size, "var(--t-body)", anchor="end")[0])
    o.append(K.txt(B, zx - 8 - (dwords + 4 if dl is not None else 0), ytop, size, "var(--t-title)", ds, tw(dt, size), anchor="end", weight=700, tag="count down"))
    o.append(K.txt(B, zx + 8, ytop, size, "var(--t-title)", us, tw(ut, size), weight=700, tag="count up"))
    if ul is not None: o.append(K.words(B, ul, "up words", zx + 8 + tw(ut, size) + 4, ytop, size, "var(--t-body)")[0])
    # the axis hairline under the lead rows beneath the dots, its ticks
    ya = yc + half + (12 + pitch * dn_rows if dn_rows else 8)
    o.append(K.line(f.x0, ya, f.x1, ya, stroke="var(--bar)", w=1, op=1))
    y = ya
    for v, (svg_t, text) in f.ticks:
        if not f.base - 1e-9 <= v <= f.top + 1e-9: raise Refused(f"change_diverge: the tick {text!r} lies off the range")
        xv = f.x(v)
        o.append(K.line(xv, ya, xv, ya + 4, stroke="var(--bar)", w=1, op=1))
        o.append(K.txt(B, xv, ya + 6 + size * 0.8, size, "var(--t-sec)", svg_t, tw(text, size), anchor="middle", tag=f"tick {text}"))
        y = ya + 6 + size
    inks = ("var(--accent)", "var(--accent2)")
    for r in sorted(f.rows, key=lambda w: (w["code"] in acc_i, w["code"])):   # the grey field first, the accent dots over it
        n = acc_i.get(r["code"])
        fill = f'fill="{inks[n]}"' if n is not None else 'fill="var(--t-sec)" fill-opacity="0.5"'
        o.append(f'<circle cx="{f.x(r["v"]):.1f}" cy="{yc + off[r["code"]]:.1f}" r="{r0}" {fill} stroke="var(--bg)" stroke-width="0.8" data-code="{esc(r["code"])}"/>')
    for p in plan:
        r, s_ = p["r"], p["s"]; n = acc_i[r["code"]]
        nm_svg, nm = r["name"]; t_svg, t_txt = r["t"]
        ink_t = "var(--accent-text,var(--accent))" if n == 0 else inks[1]
        inner = nm_svg.replace("<tspan ", f'<tspan fill="{ink_t}" font-weight="700" ', 1) + " " + t_svg
        by = ytop - pitch * (p["tier"] + 1) if s_ < 0 else yc + half + 12 + size * 0.9 + pitch * p["tier"]
        box = K.text_box(p["lx"], by, size, p["w"], "middle")
        near_y = yc + off[r["code"]] + (r0 + 1) * s_
        far_y = box[3] + 1 if s_ < 0 else box[1] - 1
        o.append(f'<line x1="{p["x"]:.1f}" y1="{near_y:.1f}" x2="{p["x"]:.1f}" y2="{far_y:.1f}" stroke="var(--t-sec)" stroke-width="0.8" data-leader="{esc(r["code"])}"/>')
        o.append(K.txt(B, p["lx"], by, size, "var(--t-body)", inner, p["w"], anchor="middle", tag=f"lead {r['code']}"))
    if d.get("footnote"):
        y += size * 1.8
        o.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (bx0, by0, bx1, by1), tag in B.b:
        if by1 > f.H + 0.5 or bx0 < -0.5 or bx1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


CHANGE_DIVERGE_LAYERS = dict(change_diverge=(cl_change_diverge, None))
CHANGE_DIVERGE_SVG = ["change_diverge"]


def draw(h):
    f = Frame(h)
    inner = cl_change_diverge(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "change_diverge"), f.W, f.H
