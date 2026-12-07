"""dot_strip layer: every member's value on one value axis as a dot (position = value), in change_dots.py's layer style. It
answers "where does each member stand among all of them": the whole field at a glance, a chosen few named on leaders, and the
benchmarks drawn inside the picture (the target as a dashed rule, the members' simple average or the whole as a thin solid
rule, each with its words and value written at the rule's top). With two period rows the earlier period is a second row of
hollow dots above the later one, each joined to its later dot by a thin line, so the field's movement reads. With groups each
group is a row of its own (its members as dots, its own simple average a short tick with its value).
A crowded strip is redrawn by two program rules (measures below, thresholds named at their constants): when the dots' max / median is
over SKEW_LOG (a field of LOG_MIN dots or more) and every value is above 0 the axis runs on a log scale with a fixed word under the strip saying so (dot.log_axis; a word,
no number; ticks at or below 0 are left out of a log axis); when the share of axis-neighbour dots closer than 2 dot radii is over
OVERLAP_MAX (a strip of SWARM_MIN dots or more, one period row, no groups) the dots become a beeswarm: each is pushed up or down off the
row line just far enough to touch no other (the strip grows to the height that takes, within SWARM_CAP px each side; the bracket's two
dots stay on the line; each leader runs from its dot out to its label). A strip under both thresholds is drawn exactly as before.
One accent: the lead dots (the ones named on leaders) and their joins; every other dot grey; the rules in ink. Every printed
number is a ledger entry printed with FX.entry; every name is the request's label marked with its name row; the leaf's one
fixed word names the members' simple average (dot.mean), never the whole: the caveat that it is unweighted is the data's
footnote line, which the leaf prints as given.

hero.data (the data shape this leaf eats; run.py leaf): {
  "title": segs, "unit": segs,                      # the measure's name and unit, once, in the head
  "name_kind": "place" | <kind>?,                   # how a row's name is looked up (default place)
  "rows": [{"code": code,                           # a member; its name is the request's label for the code
            "a": series src, "a_text": ledger src,  # its cell at the later period (geometry) and its value as printed
            "b": series src?, "b_text": ledger src?,   # its cell at the earlier period (knob periods 2 only)
            "group": id?}],                         # its group's id (with "groups" only)
  "period_in_head": bool?,                          # one period row, no groups: no row label, the period stands in the head before the unit
  "periods": [ledger src, ...],                     # period:<table>:<period> of each drawn row, earlier first (1 or 2 entries)
  "groups": [{"id": id, "label": segs, "mean": ledger src?}]?,   # one row per group, top to bottom; its simple average as printed
  "refs": [{"kind": "target" | "mean" | "whole",    # the target (dashed), the members' simple average, the whole's value
            "text": ledger src,                     # the value as printed (and, for a target, where the rule stands)
            "at": series src?,                      # a whole's cell (required for kind whole)
            "label": segs?}]?,                      # the words over the rule (target and whole; a mean takes none: dot.mean)
  "lead": [code, ...]?,                             # the rows named on leaders (knob lead_set given)
  "accent_only": [code, ...]?,                      # of the lead rows, the ones in the accent; the others keep their leader
                                                    # and label, the dot grey and the value in ink (wbkit.accent_only)
  "bracket": {"from": code, "to": code,             # a bracket between two dots of one row: a rule on the row from one dot to the other,
              "text": segs, "linear_only": bool?}?, # with end ticks, and a stem to its words (a ledger fact: the ratio, the gap), which
                                                    # stand on the first free tier either side of the strip; the text must hold a ledger entry.
                                                    # linear_only: the text is a share of the axis's span (true on a linear axis only): where the
                                                    # axis runs on a log scale the whole bracket (rule, ticks and words) is left out
  "ticks": [ledger src, ...]?, "scale": number?,    # an axis under the strip: each tick's text a number, printed = raw * scale
  "omit": segs?, "footnote": segs?}                 # layer 1's lines under the picture, one line each
segs: as wbkit.segs reads them; series src: a cell of the request's rows (geometry only); ledger src: a row {"src", "text"}.
needs I4 facts (derived numbers this leaf reads and never computes; placeholder key names): each row's value at each drawn
period; the target's value; the members' simple average (op mean over the rows' cells; the leaf checks the printed mean is
the simple average of the rows it draws, to the printed places); each group's simple average; the axis ticks.
needs new wording: dot.mean (the members' simple average), dot.group_mean (a group's own average).
Placement: the lead labels are tried tier by tier, nearest the strip first (one period: alternately below and above the strip
in value order; two periods: below the later row; groups: above each group's row), each beside its vertical leader on the side
knob leader_side gives, and taken at the first tier where its box overlaps no text, no dot row, no leader and no rule, and its
leader crosses no text; then the bracket's words (their stem at the span's middle, or nearest it where a rule or a leader stands), then the rules' words in
rows over everything. Every box is checked again in wbkit.Boxes.
Refuses: fewer than four rows, a row twice, a code that is no code, a row that lacks a ledger entry, rows on other periods, a
period entry that is not a drawn row's, a lead code that is no row or more than LEAD_MAX leads, a lead list with lead_set not
given, a ref of no known kind or with no ledger text, a target or whole with no label, a mean with a label or whose printed
value is not the rows' simple average, a whole with no cell, groups with two period rows, a row in no group, a bracket with an unknown key or a linear_only that is no boolean, a bracket naming no row, one row twice or two groups' rows, a bracket text with no ledger
entry or with a digit in a literal word, two dots under 2 dot radii and 8 px apart, a bracket whose words find no free tier or stem place, a group with no
row, a tick or a ref text that is no number, a label that finds no free tier within knob levels, a digit in a literal word, a
text that leaves the picture or overlaps another, a board too narrow (plot under 240 px)."""
import math
import re

import wbkit as K  # the shared drawing kit; run.py's folder is on the path (a node reads no file: one import, no path set-up)

FX, prod, Refused, esc, tw = K.FX, K.prod, K.Refused, K.esc, K.tw
word = K.WD.word   # the word table, through the kit (dot.mean, dot.group_mean)

NODE = "dot_strip"
ROWS_MIN = 4
# The crowding rules. Thresholds from the practice of news desks (research note strip-skew-research-1206): a dot strip stays a strip
# while its dots mostly clear each other; a beeswarm (dots offset only where they would touch) is the one-axis form for a few
# dozen to a few hundred points; a log axis with the scale said in words is the form for values over orders of magnitude, where a
# linear axis crushes the bulk of the field into one end.
SKEW_LOG = 20.0       # max / median above this (all values above 0) draws the axis on a log scale (a GDP per head field: about 37; a population field: about 250)
OVERLAP_MAX = 0.4     # more than this share of axis-neighbour dot pairs closer than 2 dot radii draws a beeswarm (27 members on 1060 px: 0.31; 180 economies: 0.8-0.9)
LOG_MIN = 12          # a log axis needs a field of this many dots (a few dots are read one by one, whatever their spread)
SWARM_MIN = 40        # fewer dots than this are never redrawn (the overlaps of a small strip are single pairs, read at a glance)
SWARM_CAP = 90.0      # a beeswarm grows at most this many px above and below its row line
LEAD_MAX = 12
STEM_GAP = 3.0       # a centred label's stem ends this many px short of the label's box
KINDS = ("target", "mean", "whole")
prod.KNOBS[NODE] = dict(
    size=(12, (11, 16, 0.5), "label size px (11 is the page floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"),
    row=(40, (24, 80, 1), "distance between the two period rows, or two group rows, in px"),
    dot_r=(4.5, (2.5, 7, 0.5), "dot radius px"),
    periods=(1, (1, 2, 1), "period rows drawn: 1 the later period only, 2 the earlier period as a second row above it"),
    ghost_period=("on", ("on", "off"), "with two period rows: on draws the earlier dots hollow, each joined to its later dot by a thin line; off draws them grey with no join"),
    refs=("all", ("all", "target", "mean", "none"), "the reference marks drawn: every one the data gives, the target only, the members' average only, or none"),
    lead_set=("both", ("top", "bottom", "both", "given"), "the dots named on leaders: the k highest, the k lowest, both, or the data's lead list"),
    lead_k=(3, (1, 6, 1), "k of lead_set top, bottom and both"),
    leader_side=("auto", ("auto", "left", "right", "alternate"), "the side of its leader a label stands on: auto left on the axis's upper half and right on its lower half, or always left, always right, or turn about"),
    levels=(4, (1, 8, 1), "label tiers tried on each side of the strip before refusing"))

NUM = re.compile(r"[-−]?[0-9][0-9,]*(?:\.([0-9]+))?%?")


def number(src, scale, what):
    """(raw value, half a unit of its last printed place in raw terms) of a ledger entry printing a number; no number refuses."""
    text = FX.text(src).strip()
    m = NUM.fullmatch(text)
    if not m: raise Refused(f"dot_strip: {what} {text!r} ({src}) is no number")
    places = len(m.group(1) or "")
    return float(text.replace(",", "").replace("−", "-").rstrip("%")) / scale, 0.5 * 10 ** -places / scale


def averaged(src, vals, scale, what):
    """The simple average of vals, checked against the ledger text that prints it (to its printed places)."""
    mean = sum(vals) / len(vals)
    got, half = number(src, scale, what)
    if abs(got - mean) > half + 1e-9: raise Refused(f"dot_strip: {what} prints {FX.text(src)!r}, not the simple average {mean:.4g} of its {len(vals)} rows")
    return mean


def skew_of(vals):
    """max / median of the values (None when the median is not above 0): how far the field's tail stands from its middle."""
    if not vals: return None
    s = sorted(vals); n = len(s)
    med = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
    return s[-1] / med if med > 0 else None


def overlap_share(pts, r):
    """Share of the dots' axis neighbours (the points in x order, each with the next) whose centres stand under 2 radii apart;
    pts are (x, y) in px. 0 for fewer than two points."""
    ps = sorted(pts)
    if len(ps) < 2: return 0.0
    near = sum(1 for (xa, ya), (xb, yb) in zip(ps, ps[1:]) if (xb - xa) ** 2 + (yb - ya) ** 2 < (2 * r) ** 2 - 1e-9)
    return near / (len(ps) - 1)


def swarm(xs, r, pinned=(), cap=SWARM_CAP, pad=0.6):
    """Beeswarm offsets (px, one per x of xs, in xs' order) so no two dots stand under 2r + pad apart: the dots in x order, each at the
    offset nearest the line (0) that touches none placed before (candidates: 0 and the touching points of each near dot); the
    pinned indexes first, at 0. Offsets stay within cap; a dot with no free place there takes the one farthest from its nearest dot."""
    d = 2 * r + pad
    pin = set(pinned)
    order = list(pinned) + [i for i in sorted(range(len(xs)), key=lambda i: (xs[i], i)) if i not in pin]
    dy, placed = [0.0] * len(xs), []
    for i in order:
        if i in pin: placed.append(i); continue
        near = [j for j in placed if abs(xs[j] - xs[i]) < d]
        cands = {0.0}
        for j in near:
            h = (d * d - (xs[j] - xs[i]) ** 2) ** 0.5
            cands.update((dy[j] + h + 1e-6, dy[j] - h - 1e-6))
        gap = lambda c: min([((xs[j] - xs[i]) ** 2 + (dy[j] - c) ** 2) ** 0.5 for j in near] or [10 ** 9])
        ok = sorted((c for c in cands if abs(c) <= cap and gap(c) >= d - 1e-9), key=lambda c: (abs(c), c > 0))
        dy[i] = ok[0] if ok else max((c for c in cands if abs(c) <= cap), key=gap)
        placed.append(i)
    return dy


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size, f.W, f.r = d, k, k("size"), k("width"), k("dot_r")
        K.segs(d.get("title"), "title"); K.segs(d.get("unit"), "unit")
        kind = d.get("name_kind", "place")
        scale = d.get("scale", 1)
        if isinstance(scale, bool) or not isinstance(scale, (int, float)) or not scale > 0: raise Refused(f"dot_strip: the scale {scale!r} is no number above 0")
        f.two = k("periods") == 2
        if f.two and d.get("groups") is not None: raise Refused("dot_strip: groups draw one period row; knob periods 2 takes no groups")
        rows = d.get("rows")
        if not isinstance(rows, list) or len(rows) < ROWS_MIN: raise Refused(f"dot_strip: the spec holds fewer than {ROWS_MIN} rows")
        codes = [r.get("code") if isinstance(r, dict) else None for r in rows]
        if not all(isinstance(c, str) and K.CODE.fullmatch(c) for c in codes): raise Refused(f"dot_strip: the rows' codes {codes!r} are not codes")
        twice = sorted({c for c in codes if codes.count(c) > 1})
        if twice: raise Refused(f"dot_strip: the rows {twice} come twice")
        f.rows, pa, pb = [], set(), set()
        for r in rows:
            if not r.get("a_text"): raise Refused(f"dot_strip: row {r['code']} lacks its value's ledger entry")
            row = dict(code=r["code"], a=K.val(r.get("a")), at=K.ent(r["a_text"]), name=K.named_or_blank(r["code"], kind), group=r.get("group"))
            pa.add(K.period_of(r["a"]))
            if f.two:
                if not r.get("b") or not r.get("b_text"): raise Refused(f"dot_strip: row {r['code']} lacks its earlier cell or its ledger entry (two period rows)")
                row.update(b=K.val(r["b"]), bt=K.ent(r["b_text"]))
                if K.period_of(r["b"]) == K.period_of(r["a"]): raise Refused(f"dot_strip: row {r['code']}'s two cells are at one period")
                pb.add(K.period_of(r["b"]))
            f.rows.append(row)
        if len(pa) != 1 or len(pb) > 1: raise Refused("dot_strip: the rows are on other periods than the first row's")
        held = sorted(pb) + sorted(pa)
        per = d.get("periods")
        if not isinstance(per, list) or len(per) != len(held): raise Refused(f"dot_strip: the rows need {len(held)} period entries, earlier first")
        for src, p in zip(per, held):
            if not isinstance(src, str) or not src.startswith("period:"): raise Refused(f"dot_strip: the period entry {src!r} is no period:<table>:<period>")
            if src.rsplit(":", 1)[1] != p: raise Refused(f"dot_strip: the period entry {src} is not its row's period {p}")
        f.periods = [K.ent(src) for src in per]
        # groups: one row each, in the data's order
        f.groups = None
        if d.get("groups") is not None:
            gs = d["groups"]
            if not isinstance(gs, list) or len(gs) < 2: raise Refused("dot_strip: groups is a list of two groups or more")
            ids = [g.get("id") if isinstance(g, dict) else None for g in gs]
            if not all(isinstance(i, str) and K.CODE.fullmatch(i) for i in ids) or len(set(ids)) != len(ids): raise Refused(f"dot_strip: the groups' ids {ids!r} are not distinct codes")
            lost = [r["code"] for r in f.rows if r["group"] not in ids]
            if lost: raise Refused(f"dot_strip: the rows {lost} are in no group")
            f.groups = []
            for g in gs:
                K.segs(g.get("label"), f"group {g['id']}'s label")
                vals = [r["a"] for r in f.rows if r["group"] == g["id"]]
                if not vals: raise Refused(f"dot_strip: group {g['id']} holds no row")
                mean = averaged(g["mean"], vals, scale, f"group {g['id']}'s mean") if g.get("mean") else None
                f.groups.append(dict(id=g["id"], label=g["label"], mean=mean, mt=K.ent(g["mean"]) if g.get("mean") else None))
        elif any(r["group"] is not None for r in f.rows): raise Refused("dot_strip: a row names a group and the data holds no groups")
        # the reference marks
        f.refs = []
        show = k("refs")
        refs = d.get("refs") or []
        if not isinstance(refs, list): raise Refused("dot_strip: refs is a list")
        for i, rf in enumerate(refs):
            if not isinstance(rf, dict) or rf.get("kind") not in KINDS: raise Refused(f"dot_strip: ref {i + 1} is of no kind of {list(KINDS)}")
            kd = rf["kind"]
            if not rf.get("text"): raise Refused(f"dot_strip: ref {i + 1} ({kd}) names no text (the ledger entry its value prints from)")
            if kd == "mean":
                if rf.get("label") is not None: raise Refused("dot_strip: the mean ref takes no label; the leaf names it (the members' simple average)")
                wd = rf.get("word", "dot.mean")   # the members' average in the table's scope word (findings.scoped_word): dot.mean or one of its variants
                if wd.split(".")[:2] != ["dot", "mean"] or wd not in K.WD.WORDS: raise Refused(f"dot_strip: the mean ref's word {wd!r} is no variant of dot.mean")
                v = averaged(rf["text"], [r["a"] for r in f.rows], scale, "the mean ref")
            else:
                K.segs(rf.get("label"), f"ref {i + 1} ({kd})'s label")
                if kd == "whole":
                    if not rf.get("at"): raise Refused("dot_strip: the whole ref names no cell (at)")
                    v = K.val(rf["at"])
                else: v = number(rf["text"], scale, f"ref {i + 1} (target)")[0]
            if show == "all" or show == kd: f.refs.append(dict(kind=kd, v=v, text=rf["text"], label=rf.get("label"), word=rf.get("word", "dot.mean")))
        # the axis ticks
        f.ticks = []
        for src in d.get("ticks") or []:
            v = number(src, scale, "the tick")[0]
            if f.ticks and v <= f.ticks[-1][0]: raise Refused(f"dot_strip: the ticks are not ascending at {src}")
            f.ticks.append((v, K.ent(src)))
        # the lead set
        lead, how, kk = d.get("lead"), k("lead_set"), int(k("lead_k"))
        if lead is not None:
            if how != "given": raise Refused(f"dot_strip: the data gives a lead list and knob lead_set is {how!r}, not given")
            if not isinstance(lead, list) or not all(isinstance(c, str) for c in lead) or len(set(lead)) != len(lead): raise Refused("dot_strip: lead is a list of distinct codes")
            bad = [c for c in lead if c not in codes]
            if bad: raise Refused(f"dot_strip: lead names {bad}, no row")
        else:
            order = [r["code"] for r in sorted(f.rows, key=lambda r: (-r["a"], r["code"]))]
            lead = (order[:kk] if how in ("top", "both") else []) + (order[-kk:] if how in ("bottom", "both") else [])
            lead = list(dict.fromkeys(lead))
        if len(lead) > LEAD_MAX: raise Refused(f"dot_strip: {len(lead)} leads; at most {LEAD_MAX}")
        f.lead = set(lead)
        f.hot = K.accent_only("dot_strip", d, lead)
        # the bracket: two dots of one row (the later period's row with two period rows, the group's own row with groups)
        f.bracket = None
        br = d.get("bracket")
        if br is not None:
            if not isinstance(br, dict) or set(br) not in ({"from", "to", "text"}, {"from", "to", "text", "linear_only"}) or not isinstance(br.get("linear_only", False), bool): raise Refused("dot_strip: bracket is {from, to, text, linear_only?}")
            ends = [br["from"], br["to"]]
            bad = [c for c in ends if c not in codes]
            if bad: raise Refused(f"dot_strip: the bracket names {bad}, no row")
            if ends[0] == ends[1]: raise Refused("dot_strip: the bracket spans one row twice; it needs two dots")
            ra, rb = (next(r for r in f.rows if r["code"] == c) for c in ends)
            if ra["group"] != rb["group"]: raise Refused(f"dot_strip: the bracket's rows {ends} stand in two groups; a bracket spans the dots of one row")
            sg = K.segs(br["text"], "the bracket's text")
            if not any(src for _, src in sg): raise Refused("dot_strip: the bracket's text holds no ledger entry; it carries a fact (the ratio, the gap)")
            f.bracket = dict(lo=min((ra, rb), key=lambda r: r["a"]), hi=max((ra, rb), key=lambda r: r["a"]), text=br["text"], group=ra["group"], linear_only=br.get("linear_only", False))
        # the value scale: from 0 when the lowest is at most half the highest, else over the values' own range
        vals = [r["a"] for r in f.rows] + [r["b"] for r in f.rows if f.two] + [rf["v"] for rf in f.refs] + [t[0] for t in f.ticks]
        lo, hi = min(vals), max(vals)
        f.base = 0.0 if 0 <= lo <= hi / 2 else lo - 0.05 * ((hi - lo) or abs(lo) or 1)
        f.top = hi + 0.02 * ((hi - f.base) or 1)
        size = f.size
        # (12-07, R2 of works/critic-1201/level7-round3-1207.md) data "period_in_head": with one row and no groups the row's lone year label tells
        # nothing, so the year moves into the head (its unit: a year word and comma before the unit) and the strip starts at the left edge
        f.lone = bool(d.get("period_in_head")) and f.groups is None and not f.two and len(f.periods) == 1
        lw = [tw(t, size) for _, t in f.periods] if f.groups is None else [tw(K.plain(g["label"], "group"), size) for g in f.groups]
        f.lab_w = 0 if f.lone else max(lw)
        f.x0 = 8 + f.r + 6 if f.lone else 8 + f.lab_w + 14 + f.r
        f.x1 = f.W - 8 - f.r
        if f.x1 - f.x0 < 240: raise Refused("dot_strip: the board is too narrow for the row labels and the strip (plot under 240 px)")
        # the crowding rules: a log axis for a heavy skew, then a beeswarm for dots that still touch
        f.log, f.dy, f.up, f.dn = False, {}, 0.0, 0.0
        a_vals = [r["a"] for r in f.rows]
        f.measure = dict(n=len(f.rows), skew=skew_of(a_vals), log=False, swarm=False)
        f.measure["overlap_linear"] = overlap_share([(f.x(v), 0.0) for v in a_vals], f.r)
        own = vals[:len(vals) - len(f.ticks)]   # the rows' cells and the rules (the ticks are the axis's, not the field's)
        if len(f.rows) >= LOG_MIN and f.measure["skew"] is not None and f.measure["skew"] > SKEW_LOG and min(own) > 0:
            f.ticks = [t for t in f.ticks if t[0] > 0]
            vals = own + [t[0] for t in f.ticks]
            lo, hi = min(vals), max(vals)
            span = math.log(hi) - math.log(lo)
            f.base, f.top = math.exp(math.log(lo) - 0.05 * span), math.exp(math.log(hi) + 0.02 * span)
            f.log = f.measure["log"] = True
        f.measure["overlap_line"] = overlap_share([(f.x(v), 0.0) for v in a_vals], f.r)
        f.measure["overlap_drawn"] = f.measure["overlap_line"]
        if len(f.rows) >= SWARM_MIN and f.measure["overlap_line"] > OVERLAP_MAX and not f.two and not f.groups:
            ends = [c for c in (f.bracket["lo"]["code"], f.bracket["hi"]["code"])] if f.bracket else []
            xs = [f.x(r["a"]) for r in f.rows]
            dys = swarm(xs, f.r, pinned=[i for i, r in enumerate(f.rows) if r["code"] in ends])
            f.dy = {r["code"]: dy for r, dy in zip(f.rows, dys)}
            f.up, f.dn = max(0.0, -min(dys)), max(0.0, max(dys))
            f.measure["swarm"] = True
            f.measure["overlap_drawn"] = overlap_share(list(zip(xs, dys)), f.r)
        # a share of the span means nothing on a log axis (the drawn gap is a ratio): a linear_only bracket is left out there, after the swarm has kept its two dots on the line
        if f.bracket and f.log and f.bracket["linear_only"]: f.bracket, f.measure["bracket_dropped"] = None, True
        if f.bracket and f.x(f.bracket["hi"]["a"]) - f.x(f.bracket["lo"]["a"]) < 2 * f.r + 8:
            raise Refused("dot_strip: the bracket's two dots stand under 2 dot radii and 8 px apart; there is no span to bracket")
        f.H = 0

    def x(f, v):
        if f.log: return f.x0 + (f.x1 - f.x0) * (math.log(v) - math.log(f.base)) / (math.log(f.top) - math.log(f.base))
        return f.x0 + (f.x1 - f.x0) * (v - f.base) / (f.top - f.base)


def overlaps(a, b, pad=2.0):
    return a[0] < b[2] + pad and b[0] < a[2] + pad and a[1] < b[3] + pad and b[1] < a[3] + pad


def crosses(seg, box):
    x, y0, y1 = seg
    lo, hi = min(y0, y1), max(y0, y1)
    return box[0] - 1 < x < box[2] + 1 and lo < box[3] and box[1] < hi


def _plan(f):
    """Every label's place relative to the first row at y 0: (labels, rows' y). A label is (tag, pieces, x, baseline, anchor,
    leader (x, y_from, y_to) or None); pieces are (svg, text, weight, fill)."""
    size, r, pitch = f.size, f.r, f.k("row")
    nrow = len(f.groups) if f.groups else 2 if f.two else 1
    ys = [i * pitch for i in range(nrow)]
    bands = [(f.x0 - r - 1, y - r - 1 - f.up, f.x1 + r + 1, y + r + 1 + f.dn) for y in ys]   # the dot rows (a beeswarm's whole height): no label over them
    lines = [(f.x(rf["v"]), -10 ** 6, ys[-1] + r + 3 + f.dn) for rf in f.refs]        # the rules run from their words down through every row
    boxes, out, step = [], [], size * 1.45
    side_of = f.k("leader_side")

    def sides_of(xv, n):
        if side_of == "auto": return ("end", "start") if xv > (f.x0 + f.x1) / 2 else ("start", "end")
        if side_of == "alternate": return ("end",) if n % 2 else ("start",)
        return ("end",) if side_of == "left" else ("start",)

    def nested(items):
        """The order the labels of one row side are placed in, nearest tier first: a label standing left of its leader after
        the ones whose leaders stand left of it, one standing right after the ones right of it, so no later leader runs
        through an earlier label."""
        return sorted(items, key=lambda it: (sides_of(it[2], it[3])[0] == "start", it[2] if sides_of(it[2], it[3])[0] == "end" else -it[2]))

    def place(tag, ps, xv, n, y_row, up, reach, mid=False, dy=None):
        """mid: the label stands centred on its stem (the bracket's), and the stem keeps clear of every rule and leader drawn before it.
        dy: the dot's offset from the row line in a beeswarm; its leader then starts at the dot's own edge (and may run through the swarm)."""
        w = tw("".join(t for _, t, _, _ in ps), size)
        sides = ("middle",) if mid else sides_of(xv, n)
        for anchor, t in ((a, t) for a in sides for t in range(int(f.k("levels")))):   # its side first, every tier; then the other side
            base = (y_row - reach - 6 - t * step - size * 0.25) if up else (y_row + reach + 6 + t * step + size * K.ASCENT)
            ly = base - size * 0.3
            lead = (xv, y_row + (-reach - 1 if up else reach + 1) if dy is None else y_row + dy + (-r - 1 if up else r + 1), ly)
            x = xv + 4 if anchor == "start" else xv - 4 if anchor == "end" else xv
            x0 = x if anchor == "start" else x - w if anchor == "end" else x - w / 2
            b = (x0, base - size * K.ASCENT, x0 + w, base + size * K.DESCENT)
            if mid: lead = (lead[0], lead[1], b[3] + STEM_GAP if up else b[1] - STEM_GAP)   # a centred label stands on its stem: the stem ends at the label's near edge, never inside its box (the bake reads a stem through a text as a text on a line)
            if b[0] < 0 or b[2] > f.W: continue
            if any(overlaps(b, o) for o in boxes + bands): continue
            if any(crosses(s, b) for s in lines): continue
            if any(crosses(lead, o) for o in (boxes if dy is not None else boxes + bands)): continue
            if mid and any(abs(s_[0] - xv) < 3 and min(max(s_[1], s_[2]), max(lead[1], lead[2])) > max(min(s_[1], s_[2]), min(lead[1], lead[2])) for s_ in lines): continue
            boxes.append(b); lines.append(lead)
            out.append((tag, ps, x, base, anchor, lead)); return
        raise Refused(f"dot_strip: {tag} finds no free tier within {f.k('levels')} tiers of its row; fewer leads, more levels or a wider board")

    def pieces(row):
        nm_svg, nm = row["name"]
        if not nm: raise Refused(f"dot_strip: the lead {row['code']} has no name in the request's labels")
        ps = [(nm_svg, nm, 700, "var(--t-title)"), (" ", " ", 400, "var(--t-body)")]
        if f.two: ps += [(row["bt"][0], row["bt"][1], 400, "var(--t-sec)"), (" → ", " → ", 400, "var(--t-sec)")]
        return ps + [(row["at"][0], row["at"][1], 700, "var(--accent)" if row["code"] in f.hot else "var(--t-title)")]

    leads = sorted((rw for rw in f.rows if rw["code"] in f.lead), key=lambda rw: (-rw["a"], rw["code"]))
    if f.groups:
        gy = {g["id"]: ys[i] for i, g in enumerate(f.groups)}
        for i, g in enumerate(f.groups):   # each group's average first (its tick stands in the row), then its leads
            if g["mean"] is not None:
                ps = [(esc(word("dot.group_mean")), word("dot.group_mean"), 400, "var(--t-sec)"), (" ", " ", 400, "var(--t-sec)"), (g["mt"][0], g["mt"][1], 700, "var(--t-title)")]
                place(f"group {g['id']} mean", ps, f.x(g["mean"]), 0, ys[i], False, r + 4)
        for g in f.groups:
            items = [(f"lead {rw['code']}", pieces(rw), f.x(rw["a"]), n) for n, rw in enumerate(leads) if rw["group"] == g["id"]]
            for it in nested(items): place(*it, gy[g["id"]], True, r)
    else:
        # one period: in value order alternately below and above the strip; two: all below the later row
        items = [(f"lead {rw['code']}", pieces(rw), f.x(rw["a"]), n) for n, rw in enumerate(leads)]
        # a beeswarm's lead goes out on the side its dot stands (the dot on the line: in turn), its leader from the dot
        side_up = lambda it: (f.dy[it[0][5:]] < 0 or (f.dy[it[0][5:]] == 0 and it[3] % 2 == 1)) if f.dy else (it[3] % 2 == 1 and not f.two)
        for up in (False, True):
            for it in nested([it for it in items if side_up(it) == up]):
                place(*it, ys[0] if up else ys[-1], up, r + (f.up if up else f.dn), dy=f.dy[it[0][5:]] if f.dy else None)
    # the bracket's words: the stem at the span's middle, else nearest it (a rule or a leader may stand there), each side of the row in turn
    if f.bracket:
        br = f.bracket
        xa, xb = f.x(br["lo"]["a"]), f.x(br["hi"]["a"])
        y_row = {g["id"]: ys[i] for i, g in enumerate(f.groups)}[br["group"]] if f.groups else ys[-1]
        ps = [(FX.entry(src, "tspan", None) if src else esc(t), t, 700 if src else 400, "var(--t-title)" if src else "var(--t-body)") for t, src in K.segs(br["text"], "the bracket's text")]
        half = (xb - xa) / 2 - r - 6
        stems = sorted([(xa + xb) / 2 + k * 10 * sg for k in range(int(half // 10) + 1) for sg in (1, -1) if k or sg == 1], key=lambda v: abs(v - (xa + xb) / 2))
        for xv in stems:
            for up in (False, True):
                try: place("bracket", ps, xv, 0, y_row, up, r + (f.up if up else f.dn), mid=True, dy=0 if f.dy else None)
                except Refused: continue
                break
            else: continue
            break
        else:   # no clear place for the words between the dots: the bracket (rule, ticks and words) is left out, as on a log axis; the fact stays in the head
            f.bracket, f.measure["bracket_dropped"] = None, True
    # the rules' words: over everything placed, each in the first free row going up
    top = min([b[1] for b in boxes] + [ys[0] - r]) - 6
    ref_boxes = []
    for i, rf in enumerate(sorted(f.refs, key=lambda rf: rf["v"])):
        lab = [(esc(word(rf["word"])), word(rf["word"]), 400, "var(--t-body)")] if rf["kind"] == "mean" else \
              [(FX.entry(s, "tspan", None) if s else esc(t), t, 400, "var(--t-body)") for t, s in K.segs(rf["label"], f"ref {rf['kind']}'s label")]
        ps = lab + [(" ", " ", 400, "var(--t-body)"), (K.ent(rf["text"])[0], FX.text(rf["text"]), 700, "var(--t-title)")]
        w = tw("".join(t for _, t, _, _ in ps), size)
        xv = f.x(rf["v"])
        anchor = "middle" if f.x0 - 8 + w / 2 <= xv <= f.W - 8 - w / 2 else "start" if xv < f.W / 2 else "end"
        x0 = xv - w / 2 if anchor == "middle" else xv if anchor == "start" else xv - w
        for t in range(8):
            base = top - t * step - size * 0.25
            b = (x0, base - size * K.ASCENT, x0 + w, base + size * K.DESCENT)
            if not any(overlaps(b, o) for o in ref_boxes) and not any(crosses((f.x(o["v"]), -10 ** 6, 10 ** 6), b) for o in f.refs if o is not rf):
                ref_boxes.append(b); rf["base"] = base; break
        else: raise Refused(f"dot_strip: the {rf['kind']} rule's words find no free row")
        out.append((f"ref {rf['kind']}", ps, xv if anchor == "middle" else x0 if anchor == "start" else x0 + w, rf["base"], anchor, None))
    return out, ys


def inline(B, ps, x, y, size, anchor, tag):
    inner = "".join(f'<tspan font-weight="{wt}" fill="{fill}">{svg}</tspan>' for svg, _, wt, fill in ps)
    return K.txt(B, x, y, size, "var(--t-body)", inner, tw("".join(t for _, t, _, _ in ps), size), anchor=anchor, tag=tag)


def cl_dot_strip(f, occ):
    d, size, W, r = f.d, f.size, f.W, f.r
    unit = [{"src": d["periods"][0]}, {"word": "story.year"}, {"word": "dot.year_join"}] + d["unit"] if f.lone else d["unit"]   # the lone row's year (R2)
    B = K.Boxes(W, 10 ** 6); o = [K.head(B, d["title"], unit, size, f.k("title_size"))]
    plan, ys = _plan(f)
    top_rel = min([base - size * K.ASCENT for _, _, _, base, _, _ in plan] + [ys[0] - r - f.up])
    y0 = 22 + size * 1.2 + 10 - top_rel   # the first row's y on the picture
    Y = lambda y: y0 + y
    bottom = max([base + size * K.DESCENT for _, _, _, base, _, _ in plan] + [ys[-1] + r + f.dn])
    # the row labels left of the rows: the periods, or the groups' words
    for i, y in enumerate(ys):
        if f.lone: pass   # no label: the year is in the head
        elif f.groups:
            o.append(K.words(B, f.groups[i]["label"], f"group {f.groups[i]['id']}", f.x0 - r - 12, Y(y) + size * 0.35, size, "var(--t-title)", anchor="end", weight=700)[0])
        else:
            svg_t, text = f.periods[i]
            o.append(K.txt(B, f.x0 - r - 12, Y(y) + size * 0.35, size, "var(--t-title)" if i == len(ys) - 1 else "var(--t-sec)", svg_t, tw(text, size),
                           anchor="end", weight=700, tag=f"period {text}"))
        o.append(K.line(f.x0 - r, Y(y), f.x1 + r, Y(y), stroke="var(--bar)", w=1, op=1))
    # the rules: from their words down through every row; the target dashed, the average and the whole solid thin
    for rf in f.refs:
        xv = f.x(rf["v"])
        dash = ' stroke-dasharray="5 4"' if rf["kind"] == "target" else ""
        # an average or a whole is the later period's: with two period rows its rule breaks over the earlier row
        y_a, y_b = Y(rf["base"]) + size * 0.25 + 3, Y(ys[-1]) + r + 3 + f.dn
        spans = [(y_a, Y(ys[0]) - r - 3), (Y(ys[0]) + r + 3, y_b)] if f.two and rf["kind"] != "target" else [(y_a, y_b)]
        for ya, yb in spans:
            o.append(f'<line x1="{xv:.1f}" y1="{ya:.1f}" x2="{xv:.1f}" y2="{yb:.1f}" stroke="var(--t-title)" '
                     f'stroke-width="{1.4 if rf["kind"] == "target" else 1}"{dash} data-rule="{rf["kind"]}" data-role="{"goal" if rf["kind"] == "target" else esc(rf["kind"])}"/>')
    # the group averages: a short tick in ink across the row
    for i, g in enumerate(f.groups or []):
        if g["mean"] is not None:
            xv = f.x(g["mean"])
            o.append(f'<line x1="{xv:.1f}" y1="{Y(ys[i]) - r - 4:.1f}" x2="{xv:.1f}" y2="{Y(ys[i]) + r + 4:.1f}" stroke="var(--t-title)" stroke-width="2" data-mean="{esc(g["id"])}" data-role="mean"/>')
    # the bracket's rule on the row between its two dots, with an end tick by each (under the dots; its stem and words come with the labels)
    if f.bracket:
        br = f.bracket
        yb = Y({g["id"]: ys[i] for i, g in enumerate(f.groups)}[br["group"]] if f.groups else ys[-1])
        xa, xb = f.x(br["lo"]["a"]) + r + 1, f.x(br["hi"]["a"]) - r - 1
        o.append(f'<line x1="{xa:.1f}" y1="{yb:.1f}" x2="{xb:.1f}" y2="{yb:.1f}" stroke="var(--t-title)" stroke-width="2.4" '
                 f'data-bracket="{esc(br["lo"]["code"])}-{esc(br["hi"]["code"])}" data-role="bracket"/>')
        for xt in (xa, xb):
            o.append(f'<line x1="{xt:.1f}" y1="{yb - 4:.1f}" x2="{xt:.1f}" y2="{yb + 4:.1f}" stroke="var(--t-title)" stroke-width="1.4" data-bracket-end="1" data-role="bracket"/>')
    # the earlier row's joins and dots, then the later dots (grey first, the lead dots over them)
    ghost = f.two and f.k("ghost_period") == "on"
    rows = sorted(f.rows, key=lambda rw: (rw["code"] in f.lead, rw["code"]))
    if f.two:
        for rw in rows:
            hot = rw["code"] in f.hot
            xb, xa = f.x(rw["b"]), f.x(rw["a"])
            if ghost:
                o.append(f'<line x1="{xb:.1f}" y1="{Y(ys[0]) + r:.1f}" x2="{xa:.1f}" y2="{Y(ys[1]) - r:.1f}" stroke="{"var(--accent)" if hot else "var(--t-sec)"}" '
                         f'stroke-width="{1.2 if hot else 0.7}" stroke-opacity="{1 if hot else 0.45}" data-join="{esc(rw["code"])}" data-code="{esc(rw["code"])}"/>')
                o.append(f'<circle cx="{xb:.1f}" cy="{Y(ys[0]):.1f}" r="{r}" fill="none" stroke="{"var(--accent)" if hot else "var(--t-sec)"}" stroke-width="1.2" '
                         f'data-code="{esc(rw["code"])}" data-period="earlier"/>')
            else:
                o.append(f'<circle cx="{xb:.1f}" cy="{Y(ys[0]):.1f}" r="{r}" fill="var(--t-sec)" fill-opacity="0.35" data-code="{esc(rw["code"])}" data-period="earlier"/>')
    gy = {g["id"]: ys[i] for i, g in enumerate(f.groups)} if f.groups else {}
    dots_at = len(o)
    for rw in rows:
        hot = rw["code"] in f.hot
        y = gy.get(rw["group"], ys[-1])
        fill = 'fill="var(--accent)"' if hot else 'fill="var(--t-sec)" fill-opacity="0.5"'
        o.append(f'<circle cx="{f.x(rw["a"]):.1f}" cy="{Y(y) + f.dy.get(rw["code"], 0):.1f}" r="{r}" {fill} stroke="var(--bg)" stroke-width="0.8" data-code="{esc(rw["code"])}"/>')
    # the leaders, then the labels (a beeswarm's leaders run under its dots: they go in before the dots)
    leader = lambda tag, ld: f'<line x1="{ld[0]:.1f}" y1="{Y(ld[1]):.1f}" x2="{ld[0]:.1f}" y2="{Y(ld[2]):.1f}" stroke="var(--t-sec)" stroke-width="0.8" data-leader="{esc(tag)}" data-role="leader"/>'
    if f.dy: o[dots_at:dots_at] = [leader(tag, ld) for tag, _, _, _, _, ld in plan if ld]
    for tag, ps, x, base, anchor, ld in plan:
        if ld and not f.dy: o.append(leader(tag, ld))
        o.append(inline(B, ps, x, Y(base), size, anchor, tag))
    y = Y(bottom)
    if f.ticks:   # the axis under everything: a hairline, its ticks and their numbers
        ya = y + 8
        o.append(K.line(f.x0, ya, f.x1, ya, stroke="var(--bar)", w=1, op=1))
        for v, (svg_t, text) in f.ticks:
            xv = f.x(v)
            o.append(K.line(xv, ya, xv, ya + 4, stroke="var(--bar)", w=1, op=1))
            o.append(K.txt(B, xv, ya + 6 + size * 0.8, size, "var(--t-sec)", svg_t, tw(text, size), anchor="middle", tag=f"tick {text}"))
        y = ya + 6 + size
    if f.log:   # the scale said in words, under the axis
        y += size * 1.5
        o.append(K.words(B, [{"w": word("dot.log_axis")}], "log axis note", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    for key in ("omit", "footnote"):
        if d.get(key):
            y += size * 1.5
            o.append(K.words(B, d[key], key, 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)[0])
    f.H = int(y + 12); B.h = f.H
    for (x0, y0_, x1, y1), tag in B.b:  # the final height: every text inside the picture
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


DOT_STRIP_LAYERS = dict(dot_strip=(cl_dot_strip, None))
DOT_STRIP_SVG = ["dot_strip"]


def draw(h):
    f = Frame(h)
    inner = cl_dot_strip(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "dot_strip"), f.W, f.H
