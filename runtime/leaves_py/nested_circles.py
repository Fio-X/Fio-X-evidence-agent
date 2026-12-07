"""nested_circles layer: two measures of the SAME members on one scale, each member two concentric circles drawn at true area, in
glyph_row.py's layer style. It answers "how much of one is the other" without an axis: a circle's radius is k times the square root
of its value, with ONE k for the whole picture (the largest value of either measure sets it, max_r px), so twice the value is twice
the ink and a member's two circles, and the members' circles among themselves, compare by area. Which circle stands outside is the
DATA's, member by member: the larger value is drawn behind (outer), the smaller in front (inner), so one picture may hold members
with a > b and members with b > a. The two measures are named by the data (a: colour 1, b: colour 2); a key under the head names
each colour once and a colour means one measure on the whole picture. The members stand where a deterministic spiral puts them
(the largest first, at the board's middle, each next one at the first place along the spiral that clears every placed member's
outer circle and label by gap px and stays inside the board's width); the picture is as tall as the spiral needs. Under a member's
circles: its name, then its two printed numbers, each after a dot in its measure's colour. Every printed number is a ledger entry
printed with FX.entry; a radius is never printed; every word (the title, the unit, the measures' names, the footnote, a name given
as segments) comes from the data's segments, the leaf holds no page wording.

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs?,                      # what the picture is about, once, in the head; the unit's words (data only)
  "name_kind": "place" | <kind>?,                    # how a member's name is looked up from its code (default place)
  "measures": {"a": {"name": segs, "text": segs?},   # measure a: its name (the key's words) and, optionally, more words after it
               "b": {"name": segs, "text": segs?}},  # measure b, likewise
  "items": [{"code": code,                           # a member; its id, and its name unless "name" is given
             "name": segs?,                          # the member's name as segments (else the request's label for the code)
             "a": series src | fact src,             # its value of measure a (geometry only): a cell of the request's rows, or a
             "b": series src | fact src,             # derived fact's bare number in the ledger (fact:<k>.n); likewise b
             "a_text": ledger src, "b_text": ledger src}],   # the two values as printed
  "scale": number?,                                  # a printed number is the value times scale (default 1)
  "accent": code | [code, ...]?,                     # members whose label is set bold (at most three); no colour of its own
  "footnote": segs?}                                 # layer 1's line under the picture
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each member's two values as printed
(a derived value is a fact whose bare number is fact:<k>.n).
needs new wording: none fixed; the names, the key's words and the line come from the data as segments.
Equal values (a tie) draw the two circles on top of each other (b over a, the circle carries data-tie).
Refuses: fewer than two members or more than twelve, a member twice, a code that is no code, a member without its two values or
two printed texts, measures without a name, a value src that is neither a series of the request nor a fact whose ledger text is a
number, a negative value, every value zero, a printed text that is no number or not the value (as rounded), the smallest circle
under six px across (the values too skewed for area), an accent that is no member or more than three, a digit in a literal word, a
text that leaves the picture or overlaps another, two members' circles overlapping that the spiral cannot separate within the
board, a board too narrow for the largest circle or a label."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw

NODE = "nested_circles"
ITEMS_MIN, ITEMS_MAX = 2, 12
MIN_D = 6.0      # the smallest circle a reader still sees (px across); a value of zero draws a point instead
POINT_R = 1.6
SWATCH_R = 5
SPIRAL_STEPS = 60000
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (360, 1400, 10), "picture width in px"),
    max_r=(80, (24, 160, 2), "radius px of the largest circle (the largest value of either measure)"),
    gap=(14, (4, 48, 1), "clear space px between two members' circles and labels"),
    ink=("grey_accent", ("grey_accent", "grey_ink", "grey_grey"), "the two measures' colours: colour 1 grey and colour 2 the accent, or colour 2 the dark ink, or colour 2 a darker grey (a story page: red and ink stay the headline's)"))
COLOURS = {"grey_accent": ("var(--bar)", "var(--accent)"), "grey_ink": ("var(--bar)", "var(--t-title)"), "grey_grey": ("var(--bar)", "var(--t-sec)")}

NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?%?")


def printed(text):
    """(number, decimals) of a printed value text; None when the text is no plain number."""
    m = NUM.fullmatch(text.strip())
    if not m: return None
    return float(text.strip().replace(",", "").replace("−", "-").rstrip("%")), len(m.group(1) or "")


def value_of(src, what):
    """A value: a series cell of the request (wbkit.val), or a fact whose ledger text is a plain number (the derived fact's bare number)."""
    if isinstance(src, str) and src.startswith("series:"): return K.val(src)
    if isinstance(src, str) and src.startswith("fact:"):
        p = printed(FX.text(src))
        if p is None: raise Refused(f"nested_circles: {what}'s value {src} prints {FX.text(src)!r}, no number")
        return p[0]
    raise Refused(f"nested_circles: {what}'s value {src!r} is neither a series of the request nor a fact")


def check_text(src, v, scale, what):
    """The printed text is the value (times scale) as rounded to its own decimals; anything else refuses."""
    t = FX.text(src); p = printed(t)
    if p is None: raise Refused(f"nested_circles: {what}'s printed value {t!r} ({src}) is no number")
    n, dec = p
    if abs(n - v * scale) > 0.5 * 10 ** -dec + 1e-9 * max(1.0, abs(v * scale)):
        raise Refused(f"nested_circles: {what} prints {t!r} ({src}), its value is {v * scale:g}")


def clear(p, q, gap):
    """Whether two footprints (a circle (cx, cy, r) and a label rectangle (x0, y0, x1, y1) each) keep gap px between them."""
    (c1, r1), (c2, r2) = (p["circle"], p["rect"]), (q["circle"], q["rect"])
    if math.hypot(c1[0] - c2[0], c1[1] - c2[1]) < c1[2] + c2[2] + gap: return False
    for c, r in ((c1, r2), (c2, r1)):   # a circle and the other's label
        dx = max(r[0] - c[0], 0, c[0] - r[2]); dy = max(r[1] - c[1], 0, c[1] - r[3])
        if math.hypot(dx, dy) < c[2] + gap: return False
    return not (r1[0] < r2[2] + gap and r2[0] < r1[2] + gap and r1[1] < r2[3] + gap and r2[1] < r1[3] + gap)


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W = d, k, k("size"), k("width")
        K.segs(d.get("title"), "title")
        if d.get("unit") is not None: K.segs(d["unit"], "unit")
        kind = d.get("name_kind", "place")
        ms = d.get("measures")
        if not isinstance(ms, dict) or set(ms) != {"a", "b"} or not all(isinstance(ms[m], dict) and ms[m].get("name") for m in ("a", "b")):
            raise Refused("nested_circles: measures needs a name for each of a and b")
        for m in ("a", "b"):
            K.segs(ms[m]["name"], f"measure {m}'s name")
            if ms[m].get("text") is not None: K.segs(ms[m]["text"], f"measure {m}'s text")
        items = d.get("items")
        if not isinstance(items, list) or not ITEMS_MIN <= len(items) <= ITEMS_MAX:
            raise Refused(f"nested_circles: the spec holds {len(items) if isinstance(items, list) else 'no'} items; it draws {ITEMS_MIN} to {ITEMS_MAX}")
        codes = [i.get("code") if isinstance(i, dict) else None for i in items]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"nested_circles: the items' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"nested_circles: the items {twice} come twice")
        scale = d.get("scale", 1)
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"nested_circles: scale {scale!r} is no number above 0")
        acc = d.get("accent") or []
        if isinstance(acc, str): acc = [acc]
        if not isinstance(acc, list) or len(acc) > 3 or not all(isinstance(a, str) for a in acc): raise Refused("nested_circles: accent is at most three codes")
        if any(a not in codes for a in acc): raise Refused(f"nested_circles: accent names {[a for a in acc if a not in codes]}, no item")
        f.acc = set(acc)
        f.items = []
        for it in items:
            c = it["code"]
            if not all(it.get(x) for x in ("a", "b", "a_text", "b_text")): raise Refused(f"nested_circles: item {c} lacks a value or its printed text")
            va, vb = value_of(it["a"], f"item {c}'s a"), value_of(it["b"], f"item {c}'s b")
            for v, w in ((va, "a"), (vb, "b")):
                if not math.isfinite(v) or v < 0: raise Refused(f"nested_circles: item {c}'s {w} value {v:g} is negative; an area holds no negative value")
            check_text(it["a_text"], va, scale, f"item {c}'s a"); check_text(it["b_text"], vb, scale, f"item {c}'s b")
            if "name" in it:
                K.segs(it["name"], f"item {c}'s name"); nm = (None, K.plain(it["name"], f"item {c}'s name"))
            else: nm = K.named(c, kind)
            f.items.append(dict(code=c, va=va, vb=vb, at=K.ent(it["a_text"]), bt=K.ent(it["b_text"]), name=nm, segs=it.get("name")))
        f.v_max = max(max(i["va"], i["vb"]) for i in f.items)
        if f.v_max <= 0: raise Refused("nested_circles: every value is zero; there is no area to compare")
        pos = [v for i in f.items for v in (i["va"], i["vb"]) if v > 0]
        small = 2 * k("max_r") * math.sqrt(min(pos) / f.v_max)
        if small < MIN_D:
            raise Refused(f"nested_circles: the smallest circle would be {small:.1f} px across (under {MIN_D:g} px): the largest value is "
                          f"{f.v_max / min(pos):.0f} times the smallest, too skewed for an area; bars or a log scale read it")
        f.layout()

    def rad(f, v):
        return f.k("max_r") * math.sqrt(v / f.v_max)

    def label(f, i):
        """The label's parts and their widths: the name, then [dot, a's number, dot, b's number]."""
        size = f.size
        wn = tw(i["name"][1], size)
        wa, wb = tw(i["at"][1], size), tw(i["bt"][1], size)
        wr = (2 * SWATCH_R * 0.6 + 3 + wa) + 12 + (2 * SWATCH_R * 0.6 + 3 + wb)
        return wn, wa, wb, wr

    def layout(f):
        """Place every member by the spiral (the largest first at the board's middle, a tie by code) in free y; then the picture's height."""
        W, size, gap = f.W, f.size, f.k("gap")
        for i in f.items:
            i["R"], i["r"] = f.rad(max(i["va"], i["vb"])), f.rad(min(i["va"], i["vb"]))
            wn, wa, wb, wr = f.label(i)
            i["lw"] = max(wn, wr)
            i["ext"] = max(i["R"], i["lw"] / 2)
            if 2 * i["ext"] > W - 16:
                raise Refused(f"nested_circles: the board ({W:.0f} px) is too narrow for member {i['code']} ({2 * i['ext']:.0f} px with its label)")
        placed = []
        order = sorted(f.items, key=lambda i: (-max(i["va"], i["vb"]), i["code"]))
        for i in order:
            R, hl = i["R"], size * 1.35
            def foot(cx, cy):
                top = cy + R + size * 0.2
                return dict(circle=(cx, cy, R), rect=(cx - i["lw"] / 2, top, cx + i["lw"] / 2, top + size * 1.2 + hl + size * 0.25))
            ok = None; ang = 0.0; step = 0
            while step < SPIRAL_STEPS:
                rho = 4.0 * ang / (2 * math.pi)
                cx, cy = W / 2 + rho * math.cos(ang), rho * math.sin(ang)
                ang += 3.0 / max(rho, 3.0); step += 1
                if cx - i["ext"] < 8 or cx + i["ext"] > W - 8: continue
                p = foot(cx, cy)
                if all(clear(p, q["foot"], gap) for q in placed): ok = (cx, cy, p); break
            if ok is None:
                raise Refused(f"nested_circles: member {i['code']}'s circles overlap another's and the spiral cannot separate them within the board")
            i["cx"], i["cy"], i["foot"] = ok
            placed.append(i)
        f.H = 0


def cl_nested_circles(f, occ):
    d, size, W = f.d, f.size, f.W
    B = K.Boxes(W, 10 ** 6)
    inner = [K.head(B, d["title"], d["unit"], size, f.k("title_size")) if d.get("unit") is not None
             else K.words(B, d["title"], "title", 8, 22, f.k("title_size"), "var(--t-title)", weight=700)[0]]
    ca, cb = COLOURS[f.k("ink")]
    fills = {"a": ca, "b": cb}
    # the key: each measure's colour once, with its name (and its more words)
    ky = 22 + size * 2.0; x = 8.0
    for m in ("a", "b"):
        spec = d["measures"][m]
        inner.append(f'<circle cx="{x + SWATCH_R:.1f}" cy="{ky - size * 0.3:.1f}" r="{SWATCH_R}" fill="{fills[m]}" data-legend="{m}" data-role="legend"/>')
        x += 2 * SWATCH_R + 5
        svg_, box, _ = K.words(B, spec["name"], f"measure {m}'s name", x, ky, size, "var(--t-body)", weight=700)
        inner.append(svg_); x = box[2]
        if spec.get("text") is not None:
            x += 4
            svg_, box, _ = K.words(B, spec["text"], f"measure {m}'s text", x, ky, size, "var(--t-sec)", italic=True)
            inner.append(svg_); x = box[2]
        x += 18
    top = ky + size * 1.2 + 6
    dy = top - min(i["cy"] - i["R"] for i in f.items)
    bottom = top
    for i in sorted(f.items, key=lambda i: i["code"]):   # drawn in code order; the circles of no two members meet
        cx, cy, R, r = i["cx"], i["cy"] + dy, i["R"], i["r"]
        outer, inn = ("a", "b") if i["va"] >= i["vb"] else ("b", "a")
        tie = i["va"] == i["vb"]
        if tie: outer, inn = "a", "b"
        vo, vi = (i["va"], i["vb"]) if outer == "a" else (i["vb"], i["va"])
        for role, m, rr, v in (("outer", outer, R, vo), ("inner", inn, r, vi)):
            if v == 0:
                inner.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{POINT_R}" fill="var(--t-sec)" data-code="{esc(i["code"])}" data-measure="{m}" data-role="{role}" data-point="1"/>')
            else:
                inner.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{rr:.3f}" fill="{fills[m]}" stroke="var(--bg)" stroke-width="1.2" '
                             f'data-code="{esc(i["code"])}" data-measure="{m}" data-role="{role}"' + (' data-tie="1"' if tie else "") + "/>")
        hot = i["code"] in f.acc
        ink = "var(--t-title)" if hot else "var(--t-body)"
        yn = cy + R + size * 1.2
        yv = yn + size * 1.35
        if i["segs"] is not None:
            inner.append(K.words(B, i["segs"], f"name {i['code']}", cx, yn, size, ink, anchor="middle", weight=700 if hot else 400)[0])
        else:
            nm_svg, nm = i["name"]
            inner.append(K.txt(B, cx, yn, size, ink, nm_svg, tw(nm, size), anchor="middle", weight=700 if hot else 400, tag=f"name {i['code']}"))
        wn, wa, wb, wr = f.label(i)
        sw = 2 * SWATCH_R * 0.6   # a dot in the label is smaller than the key's
        x0 = cx - wr / 2
        for m, (svg_, txt_), w in (("a", i["at"], wa), ("b", i["bt"], wb)):
            inner.append(f'<circle cx="{x0 + sw / 2:.1f}" cy="{yv - size * 0.3:.1f}" r="{sw / 2:.1f}" fill="{fills[m]}" data-code="{esc(i["code"])}" data-dot="{m}"/>')
            inner.append(K.txt(B, x0 + sw + 3, yv, size, "var(--t-body)", svg_, w, weight=700 if hot else 400, tag=f"value {m} {i['code']}"))
            x0 += sw + 3 + w + 12
        bottom = max(bottom, yv + size * 0.25)
    # the leaf's own recount: every circle's area over the largest's is its value over the largest value; no two members' circles meet
    for i in f.items:
        for v, rr in ((max(i["va"], i["vb"]), i["R"]), (min(i["va"], i["vb"]), i["r"])):
            if abs((rr / f.k("max_r")) ** 2 - v / f.v_max) > 1e-9: raise Refused(f"nested_circles: member {i['code']}'s circle area is not its value's share")
    for n, i in enumerate(f.items):
        for j in f.items[n + 1:]:
            if math.hypot(i["cx"] - j["cx"], i["cy"] - j["cy"]) < i["R"] + j["R"]:
                raise Refused(f"nested_circles: members {i['code']} and {j['code']} overlap")
    y = bottom
    if d.get("footnote"):
        y += size * 1.5
        inner.append(K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:  # the final height: every text inside the picture
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(inner)


NESTED_CIRCLES_LAYERS = dict(nested_circles=(cl_nested_circles, None))
NESTED_CIRCLES_SVG = ["nested_circles"]


def draw(h):
    f = Frame(h)
    inner = cl_nested_circles(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "nested_circles"), f.W, f.H
