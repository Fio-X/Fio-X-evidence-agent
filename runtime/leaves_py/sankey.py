"""sankey layer: one flow picture, two columns (sources on the left, destinations on the right), a band per flow as wide as its
value, in rankbar.py's layer style. Every width is read back from a series cell of the request; every printed number is a ledger
entry printed with FX.entry; names are the request's labels.

hero.data (the data shape this leaf eats; on a column frame page, the hero's leaves.sankey, run.py leaf): {
  "title": segs, "unit": segs,                      # the unit is written once, in the head, never on a node or a band
  "how": segs?,                                     # the chart's reading line under the head, over the columns (wbkit.reading_line)
  "measure": segs?,                                 # what the flows add up to (layer 1: the name row of the target dimension's
                                                    # total, where the targets are its whole), printed before the title with the
                                                    # word sankey.measure.sep; a name row the ledger lacks (the name table names
                                                    # none) prints no measure, never a code in its place
  "source_kind": "category", "target_kind": "category",     # name rows: name:zh_names:<kind>:<code> (a place: "place")
  "flows": [{"source": code, "target": code, "value": series src}],     # one row per flow, one unit, values >= 0; a code
                                                    # is a source or a target, never both; a zero flow is not drawn
                                                    # and goes back in Frame.dropped as ("<source>><target>", "zero")
  "node_text": {code: ledger src},                  # the printed value of every node that is not merged (source or target);
  "node_share": {code: ledger src}?,                # each drawn node's share of its side's whole (a share fact), which the
                                                    # finding's note at a side's largest node prints (SHARE_WORDS);
  "rest_source": [code, ...]?,                      # sources that are a catch-all group (its name reads as "the others"): their
                                                    # bands' share labels say so (sankey.share.of_rest), never "of the others"
  "flow_share": {"<source>><target>": ledger src}?, # a drawn band's share of its source node (a share fact layer 1 declares),
                                                    # printed inside the band at its DESTINATION end, against the node it
                                                    # reaches, naming its source (sankey.share.of: the source's name and the share), where the
                                                    # band is thick enough there (LABEL_EM, the band's bend read at both ends
                                                    # of the label) and the label clears every other text; a key that
                                                    # names no drawn band (a merged member's) refuses
  "side_total": {"source": ledger src?, "target": ledger src?}?,  # the side's whole (not printed): a side with
                                                    # none (layer 1 found it not whole) says no share;
                                                    # a merged member needs none
  "totals": {"source": {code: series src}?, "target": {code: series src}?, "all": series src?}?,  # reported totals, checked
  "other_source": {"name": segs,                    # where layer 1 merged sources: the other node's name,
                   "members": [code, ...],          # the merged sources (two or more, each a source of the flows, once each),
                   "value": series src?,            # the merged node's value, a series the request holds (layer 1's sum of
                                                    # the members' flows, checked here); none: the members' flows are its
                                                    # value, as every node's (layer 1 fetched no such series),
                   "value_text": ledger src?,       # its printed value (none: the node prints its name alone, where the
                                                    # page prints each member's value in another picture; a finding
                                                    # (finding auto) needs it),
                   "share_text": ledger src?,       # with no value_text: its share of its side, printed after its name
                                                    # (sankey.node.share after its name), so every node carries a value,
                                                    # and every other node of that side with a node_share prints its share
                                                    # after its value (sankey.node.and_share), so the column reads alike,
                   "members_head": segs}?,          # and the words that lead the members' names under the picture
  "other_target": {...}?,                           # the same for destinations
  "empty": {"source": [code, ...]?, "target": [code, ...]?}?,   # the codes of a side layer 1 asked for and got no row of:
                                                    # no node, each back in Frame.dropped as (code, "no row"), never a
                                                    # zero node and never left out unsaid; a code of a flow refuses
  "lines": [segs, ...]?,                            # layer 1's lines under the picture, one line each (what it left out of
                                                    # the flows and why: the pairs of 0, the pairs with no row, counted by
                                                    # ledger entries), each refused when it would take a second line; a line
                                                    # that opens on the word line.note (K.NOTE_WORD) is the chart's note: drawn
                                                    # first, under the columns, in ink, marked data-part="note"
  "note_at": [code, ...]?,                          # the drawn nodes of one side the note speaks of (one or two): the note
                                                    # stands at that side's edge, a leader from each node's middle down to it
  "footnote": segs?}                                # e.g. the rounding line, printed once under the picture
segs: a list of {"w": words} (no digit) and {"src": ledger src} pieces, as wbkit.segs reads them; series src:
"series:<table>/<codes>:<time>:OBS_VALUE", a cell of the request's rows (its value drives the geometry only); ledger src: a row
{"src", "text"} of the request (the text is printed as given, marked with its src).
Columns: the declaration is 2 (a flow goes source -> target; a code is one or the other). A third column (supply -> transformation
-> final) adds a "middle" list of nodes later; no code here holds the number of columns except COLUMNS.
Merging is layer 1's: it picks the nodes under the knob min_share (read by layer 1 only, src/next_run.rs; this leaf never reads
it) when two or more of a column qualify, computes their sum into the ledger and names them in other_<side>.members; this leaf
draws what it is given. The merged members are NAMED UNDER THE PICTURE (members_head + their names), never only in metadata.
Conservation (refuses): a reported node total or the grand total differs from the sum of its flows by more than knob tol times the
grand total; a merged node's series is not its members' sum (the same tolerance).
Colours (q2 1129: translucent grey ribbons crossed into new greys and could not be traced): every band is opaque and takes its source
node's tone, the node bar drawn in the same tone: the highlighted code's in ACCENT_BAND (its node in --accent), every other source a
grey of SOURCE_GREYS in turn down the column (the page's category greys, wbkit.PART_GREYS); the targets' nodes --t-sec, ink --t-title
(a share label on a band in LABEL_INK's ink for that fill, --t-title elsewhere). A band under FAINT_SHARE of the grand total
that is not the accent's is painted first, then the other grey ones, then the accent's (a band of the accent's node under SMALL_BAND of
that node is grey, FAINT_FILL, not the accent, has no share label, and its other end is named under the picture after
sankey.small.<side>), so the thin ribbons that pile and cross at the small nodes lie under the large flows (q2 1127). One caption
line under the picture says what a band's width and tone mean (sankey.caption, no number; on a story page only, where words alone go to
the page's overlay: the flow page's panel has no src for a line of words alone). The nodes stand largest first down each column
(the merged node last), and a node's bands are stacked in the order of the nodes they reach (largest first): the order with the
fewest crossings; stacking them by their own size instead would cross them over each other at every node.
Refuses: no flows, a negative value, a code on both sides, a node without node_text, a flow whose series the request lacks, an
other node with fewer than two members, a member twice or one no flow of its side has, a digit in a literal word, a text that
leaves the picture or overlaps another, a members line wider than the picture, a highlight that is not a drawn node's code."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wbkit as K
from wbkit import FX, prod, Refused, esc, tw
import words as WD

NODE = "sankey"
SHARE_WORDS = ("sankey.share.source", "sankey.share.target")  # a side's note at its largest node ends on its share of the side (B1)
COLUMNS = 2
FAINT_SHARE = 0.02   # a band under this share of the grand total (not the accent's) is painted first, under the others
FAINT_FILL = "#e5e5e5"   # the accent node's small bands: an opaque pale grey (L* 91, the tokens' --empty), paler than every source grey
# the source nodes' greys in turn down the column: the page's light and middle category greys (wbkit.PART_GREYS; 11-30 one set of
# greys on a page; opaque, L* 85 / 59: neighbouring sources 26 L* apart); the highlighted source's bands ACCENT_BAND, the accent mixed
# with white (opaque, an ink label 4.5:1 on it)
SOURCE_GREYS = (K.PART_GREYS[0], K.PART_GREYS[2])
# a share label's ink on a band of this fill (else --t-title): on the middle grey --t-title holds only 4.33:1, --t-dark 4.95:1 (WCAG AA
# 4.5:1, scripts/test_leaves_sankey.py computes it for every band fill)
LABEL_INK = {K.PART_GREYS[2]: "var(--t-dark)", K.PART_GREYS[1]: "var(--bg)", K.PART_INK: "var(--bg)"}   # the page's dark greys (a source the page's bars draw dark): the paper's ink
ACCENT_BAND = "color-mix(in srgb, var(--accent) 68%, #ffffff)"
SMALL_BAND = 0.05   # a band of the accent's node under this share of that node is drawn faint and grey, unlabelled, and its other
                    # end is named under the picture (q2 1128: the accent's hairlines to the small sectors crossed the page in red)
LABEL_EM = 1.15 + 2 / 12   # a share label needs a band this many label sizes thick at its source end (the box rule's 0.9 em
                           # ascent and 0.25 em descent, and 1 px of band above and below at the 12 px label)
prod.KNOBS[NODE] = dict(
    size=(14, (11, 16, 0.5), "label size px (14 the page's text floor since 11-30; 11 the knob's floor)"), title_size=(16, (12, 22, 1), "chart name size px"),
    width=(1140, (480, 1400, 10), "picture width in px"), height=(460, (240, 900, 10), "height of the two columns in px"),
    node_w=(14, (6, 30, 1), "node bar width in px"), node_gap=(10, (4, 30, 1), "gap between two nodes in px"),
    min_share=(0.03, (0, 0.2, 0.005), "a node under this share of the total merges into the other node (needs two); layer 1 merges"),
    hairline=(0.6, (0, 2, 0.1), "thinnest band drawn in px (geometry only; the data are not changed)"),
    highlight=("", None, "code of the one node whose bands are drawn in the accent; none = all grey"),
    finding=("auto", ("auto", "none"), "auto: the finding over the two columns (wbkit.two_sided) when the data hold one: its subject in the accent, a note per column, its headline the page's title; none: no finding"),
    tol=(1e-5, (0, 0.001, 1e-6), "conservation tolerance, as a share of the grand total"))


def _column(col, other, side):
    """The column's nodes [(code, total)] by value, largest first, and its merged members: the members other_<side> names
    (layer 1's pick) are replaced by one other node at the end, carrying their sum."""
    nodes = sorted(col.items(), key=lambda kv: (-kv[1], kv[0]))
    if not other:
        return nodes, []
    small = other.get("members")
    if not isinstance(small, list) or len(small) < 2 or not all(isinstance(c, str) for c in small):
        raise Refused(f"sankey: other_{side}.members is {small!r}; an other node merges two or more codes, for example ['P1000', 'S2000']")
    twice = sorted({c for c in small if small.count(c) > 1})
    if twice: raise Refused(f"sankey: other_{side}.members names {twice} twice")
    off = [c for c in small if c not in col]
    if off: raise Refused(f"sankey: other_{side}.members names {off}, which no flow has as its {side}")
    return [(c, v) for c, v in nodes if c not in small] + [("_other", sum(col[c] for c in small))], list(small)


class Frame:
    def __init__(f, h):
        d = h["data"]; k = lambda n: K.knob(h, NODE, n)
        f.d, f.k, f.size = d, k, k("size")
        f.W, f.colh = k("width"), k("height")
        flows = [dict(r) for r in (d.get("flows") or [])]
        if not flows: raise Refused("sankey: the spec holds no flows")
        for r in flows:
            for key in ("source", "target", "value"):
                if not isinstance(r.get(key), str) or not r[key]: raise Refused(f"sankey: a flow lacks {key}; for example {{'source': 'O4000XBIO', 'target': 'FC_IND_E', 'value': 'series:T/a:2024:OBS_VALUE'}}")
            r["_v"] = K.val(r["value"])
            if r["_v"] < 0: raise Refused(f"sankey: flow {r['source']} -> {r['target']} is negative; a band cannot be drawn")
        # a zero flow draws no band (and a code whose flows are all zero no node): each goes back to layer 1 as dropped
        # (run.py leaf, DROPPED), never left out unsaid
        f.dropped = [(f"{r['source']}>{r['target']}", "zero") for r in flows if r["_v"] == 0]
        coded = {r["source"] for r in flows} | {r["target"] for r in flows}
        for side, codes in (d.get("empty") or {}).items():
            if side not in ("source", "target") or not isinstance(codes, list) or not all(isinstance(c, str) and c for c in codes):
                raise Refused(f"sankey: empty.{side} is {codes!r}; empty names a side's codes with no row, for example {{'source': ['N900H']}}")
            flowing = sorted(set(codes) & coded)
            if flowing: raise Refused(f"sankey: empty.{side} names {flowing}, which a flow has")
            f.dropped += [(c, "no row") for c in codes]
        flows = [r for r in flows if r["_v"] > 0]
        if not flows: raise Refused("sankey: every flow is zero")
        src_codes, tgt_codes = {r["source"] for r in flows}, {r["target"] for r in flows}
        both = sorted(src_codes & tgt_codes)
        if both: raise Refused(f"sankey: {both} are both a source and a target; this leaf draws {COLUMNS} columns")
        f.grand = sum(r["_v"] for r in flows)
        by_s, by_t = {}, {}
        for r in flows:
            by_s[r["source"]] = by_s.get(r["source"], 0.0) + r["_v"]; by_t[r["target"]] = by_t.get(r["target"], 0.0) + r["_v"]
        tol = k("tol") * f.grand
        for side, col in (("source", by_s), ("target", by_t)):
            for code, src in ((d.get("totals") or {}).get(side) or {}).items():
                if code not in col: raise Refused(f"sankey: totals.{side} names {code}, which no flow has")
                if abs(K.val(src) - col[code]) > tol: raise Refused(f"sankey: the reported total of {side} {code} is {K.val(src)}, its flows sum to {col[code]} (tolerance {tol:g})")
        tot = (d.get("totals") or {}).get("all")
        if tot and abs(K.val(tot) - f.grand) > tol: raise Refused(f"sankey: the reported grand total is {K.val(tot)}, the flows sum to {f.grand}")
        f.src_nodes, f.src_small = _column(by_s, d.get("other_source"), "source")
        f.tgt_nodes, f.tgt_small = _column(by_t, d.get("other_target"), "target")
        f.other = {}
        for side, small, col in (("source", f.src_small, by_s), ("target", f.tgt_small, by_t)):
            if small:
                o = d[f"other_{side}"]
                if "value_text" in o: K.ent(o["value_text"])
                elif "share_text" in o: K.ent(o["share_text"])
                if "value_text" not in o and k("finding") == "auto": raise Refused(f"sankey: other_{side} has no value_text; the finding (finding auto) prints each node's value")
                if "value" in o:  # a series layer 1 gave for the merged node is checked; none, the members' flows are its value
                    ov = K.val(o["value"])
                    if abs(ov - sum(col[c] for c in small)) > tol: raise Refused(f"sankey: other_{side}'s series {ov} is not the merged nodes' sum {sum(col[c] for c in small)}")
                f.other[side] = o
        merged = {**{c: "_other" for c in f.src_small}, **{c: "_other" for c in f.tgt_small}}
        cell = {}
        for r in flows:
            key = (merged.get(r["source"], r["source"]), merged.get(r["target"], r["target"]))
            cell[key] = cell.get(key, 0.0) + r["_v"]
        f.cells = cell  # (source node, target node) -> value; the merged nodes are "_other" on their side
        f.rest_source = set(d.get("rest_source") or [])
        if not f.rest_source <= {r["source"] for r in flows}: raise Refused(f"sankey: rest_source names {sorted(f.rest_source - {r['source'] for r in flows})}, which is no source")
        fs = d.get("flow_share") or {}
        if not isinstance(fs, dict): raise Refused(f"sankey: flow_share is {fs!r}; it maps '<source>><target>' to a ledger src")
        f.flow_share = {}
        for key, src in fs.items():
            sc, _, tc = str(key).partition(">")
            if (sc, tc) not in cell or "_other" in (sc, tc): raise Refused(f"sankey: flow_share names {key}, which is no drawn band; for example 'O4000XBIO>FC_TRA_E'")
            K.ent(src); f.flow_share[(sc, tc)] = src
        txt = d.get("node_text") or {}
        for code, _ in f.src_nodes + f.tgt_nodes:
            if code != "_other" and code not in txt: raise Refused(f"sankey: node {code} has no node_text (the ledger entry its value prints from)")
        for code, src in txt.items(): K.ent(src)
        known = {c for c, _ in f.src_nodes + f.tgt_nodes if c != "_other"}  # a merged member's bands are the other node's
        inside = sorted(set(str(k("highlight")).split(",")) & (set(f.src_small) | set(f.tgt_small)))
        if inside: raise Refused(f"sankey: highlight names {inside}, merged into the other node; one of {sorted(known)}")
        f.hl = K.check_codes(NODE, k("highlight"), known) if k("highlight") else set()
        if len(f.hl) > 1: raise Refused("sankey: highlight names one code")
        f.fills = K.page_fills_of(NODE, d)   # a story page's category colours (story.page_fills): a source the page's bars draw keeps their colour
        f.kinds = {"source": d.get("source_kind", "category"), "target": d.get("target_kind", "category")}
        f.names = {}
        for side, nodes, small in (("source", f.src_nodes, f.src_small), ("target", f.tgt_nodes, f.tgt_small)):
            for code, _ in nodes:
                if code != "_other": f.names[(side, code)] = K.named(code, f.kinds[side])
        # the finding (P5): picked over the drawn nodes after every check above, so a picture refused before is refused alike;
        # its subject is the accent, and an accent layer 1 names that is not the subject refuses (the headline names the subject)
        f.finding = None
        if k("finding") == "auto":
            vt = lambda side, c: K.shown(f.other[side]["value_text"] if c == "_other" else txt[c])
            share = d.get("node_share") or {}  # each drawn node's share of its side (layer 1's facts), for the notes
            sides = [(f.kinds[side], [(c, v, vt(side, c), share.get(c)) for c, v in nodes], f.grand) for side, nodes in (("source", f.src_nodes), ("target", f.tgt_nodes))]
            whole = d.get("side_total") or {}  # each side's whole, said only where layer 1 found the side whole
            nt = d.get("node_times") or {}  # each side's first node as a multiple of its second (layer 1's times fact)
            if not isinstance(nt, dict): raise Refused(f"sankey: node_times is {nt!r}; it maps a side to {{a, b, src}}")
            for t in nt.values(): K.ent(t.get("src") if isinstance(t, dict) else None)
            f.finding = K.two_sided(sides, d.get("unit") or [], SHARE_WORDS, [whole.get("source"), whole.get("target")],
                                    [nt.get("source"), nt.get("target")])
        if f.finding:
            s = f.finding["subject"]
            if f.hl and f.hl != {s}: raise Refused(f"sankey: highlight {sorted(f.hl)[0]} is not the finding's subject {s}; the accent marks the node the headline names")
            f.hl = {s}
            # B11: what a title's claim is read over (run.py title_claim): each side's kind, named nodes and merged members,
            # the drawn cells and the flows' rows
            f.finding["shape"] = {"sides": [(f.kinds[sd], [c for c, _ in nodes if c != "_other"], list(small)) for sd, nodes, small in
                                            (("source", f.src_nodes, f.src_small), ("target", f.tgt_nodes, f.tgt_small))],
                                  "cells": f.cells, "flows": d["flows"]}
        # the accent node's small bands (under SMALL_BAND of that node): grey and faint, no share label, their other ends named
        # under the picture after sankey.small.<side>; the geometry is unchanged, so every node keeps its checked total
        f.small = []
        if f.hl:
            n = next(iter(f.hl)); side = "source" if any(c == n for c, _ in f.src_nodes) else "target"
            whole = dict(f.src_nodes if side == "source" else f.tgt_nodes)[n]
            ends = [((sc, tc), v) for (sc, tc), v in f.cells.items() if (sc if side == "source" else tc) == n and v < SMALL_BAND * whole]
            f.small = [(key, v) for key, v in sorted(ends, key=lambda kv: -kv[1])]
            f.small_side = side
        # the chart's reading line (data "how", wbkit.reading_line) under the head, the columns' top below it
        f.how_y = 22 + f.size * 2.0
        f.how_x = K.how_inline_x(d, head_title(d), f.size, f.k("title_size"), f.W)   # on the head's line: no room taken under it
        f.top = max(54, f.how_y + K.how_height(d["how"], f.size, f.W - 16) - f.size * 0.9 + 6) if d.get("how") and f.how_x is None else 54
        f.H = 0


def _label(f, side, code):
    """(inner svg, plain text) of a node's one-line label: its name and, after it, its value as a ledger entry."""
    if code == "_other":
        o = f.other[side]; nm = K.plain(o["name"], f"other_{side} name")
        segs = K.segs(o["name"], f"other_{side} name"); name_svg = "".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in segs)
        if "value_text" not in o:
            if "share_text" not in o: return f'<tspan font-weight="700">{name_svg}</tspan>', nm   # its name alone: its members' values print elsewhere
            sv, sp = fill_words(WD.WORDS["sankey.node.share"], {"p": K.ent(K.shown(o["share_text"]))})   # its share of its side
            return f'<tspan font-weight="700">{name_svg}</tspan> {sv}', f"{nm} {sp}"
        vt = K.ent(K.shown(o["value_text"]))
    else:
        name_svg, nm = f.names[(side, code)]; vt = K.ent(K.shown(f.d["node_text"][code]))
        o = f.other.get(side) or {}
        sh = (f.d.get("node_share") or {}).get(code)
        if sh and "share_text" in o and "value_text" not in o:
            # the side's merged node prints only its share: every other node of the side ends on its share too, so the column reads
            # alike (q2 1129: 'Commercial and public services etc. share 15%' under amounts in another unit)
            sv, sp = fill_words(WD.WORDS["sankey.node.and_share"], {"p": K.ent(K.shown(sh))})
            return f'<tspan font-weight="700">{name_svg}</tspan> {vt[0]}{sv}', f"{nm} {vt[1]}{sp}"
    return f'<tspan font-weight="700">{name_svg}</tspan> {vt[0]}', f"{nm} {vt[1]}"


def cl_sankey(f, occ):
    d, size, W = f.d, f.size, f.W
    nw, gap, hl = f.k("node_w"), f.k("node_gap"), f.k("hairline")
    labels = {(s, c): _label(f, s, c) for s, nodes in (("source", f.src_nodes), ("target", f.tgt_nodes)) for c, _ in nodes}
    lw = {s: max(tw(labels[(s, c)][1], size) for c, _ in nodes) + 10 for s, nodes in (("source", f.src_nodes), ("target", f.tgt_nodes))}
    x_src, x_tgt = 8 + lw["source"], W - 8 - lw["target"] - nw
    if x_tgt - (x_src + nw) < 160: raise Refused("sankey: the picture is too narrow for the labels and the bands (under 160 px between the columns)")
    n_max = max(len(f.src_nodes), len(f.tgt_nodes)); k_px = (f.colh - gap * (n_max - 1)) / f.grand
    if k_px <= 0: raise Refused("sankey: height is too small for the number of nodes; fewer nodes or a larger height")
    pos = {}  # (side, node) -> [y0, y1]
    for side, nodes in (("source", f.src_nodes), ("target", f.tgt_nodes)):
        y = f.top
        for c, v in nodes:
            pos[(side, c)] = [y, y + v * k_px]; y += v * k_px + gap
    B = K.Boxes(W, 0); o = []
    Hmax = f.top + f.colh + 14
    B.h = 10 ** 6  # the height is settled below; the boxes of this picture are checked against the final height afterwards
    o.append(K.head(B, head_title(d), d["unit"], size, f.k("title_size")))
    if d.get("how"): o.append(K.reading_line(B, d["how"], 8, f.how_y, size, W - 16) if f.how_x is None else K.reading_line(B, d["how"], f.how_x, 22, size, W - 8 - f.how_x))
    # bands: a source's outgoing bands stacked in the order of the targets; a target's incoming in the order of the sources
    out_y = {c: pos[("source", c)][0] for c, _ in f.src_nodes}; in_y = {c: pos[("target", c)][0] for c, _ in f.tgt_nodes}
    s_rank = {c: i for i, (c, _) in enumerate(f.src_nodes)}; t_rank = {c: i for i, (c, _) in enumerate(f.tgt_nodes)}
    xm = (x_src + nw + x_tgt) / 2
    bands = []
    for (sc, tc), v in sorted(f.cells.items(), key=lambda kv: (s_rank[kv[0][0]], t_rank[kv[0][1]])):
        t = v * k_px; y0 = out_y[sc]; out_y[sc] += t; bands.append((sc, tc, v, t, y0))
    placed = []
    for sc, tc, v, t, y0 in sorted(bands, key=lambda b: (t_rank[b[1]], s_rank[b[0]])):
        y1 = in_y[tc]; in_y[tc] += t; placed.append((sc, tc, v, t, y0, y1))
    small = {key for key, _ in f.small}
    f.tones = source_tones(f)
    tone = lambda sc, tc, v: 0 if (sc, tc) in small else 2 if f.hl & {sc, tc} else 0 if v < FAINT_SHARE * f.grand else 1   # under, grey, the accent's
    for sc, tc, v, t, y0, y1 in sorted(placed, key=lambda b: (tone(b[0], b[1], b[2]), s_rank[b[0]], t_rank[b[1]])):
        fill = band_fill(f, sc, tc, small)   # opaque, its source's tone: crossing bands never mix into a tone of no source
        x0, x1 = x_src + nw, x_tgt; a, b2 = y0, y0 + t; c, d2 = y1, y1 + t
        o.append(f'<path d="M{x0:.1f},{a:.2f} C{xm:.1f},{a:.2f} {xm:.1f},{c:.2f} {x1:.1f},{c:.2f} L{x1:.1f},{d2:.2f} C{xm:.1f},{d2:.2f} {xm:.1f},{b2:.2f} {x0:.1f},{b2:.2f} Z" '
                 f'fill="{fill}" stroke="{fill if t < 2 else "var(--bg)"}" stroke-width="{hl if t < 2 else 0.8}" data-flow="{esc(sc)}>{esc(tc)}"/>')
    for (side, c), (y0, y1) in pos.items():
        x = x_src if side == "source" else x_tgt
        hot = c in f.hl
        dc = f' data-code="{esc(c)}"' if f.hl and c != "_other" else ""  # the entity a mark draws, where the picture has an accent
        nf = "var(--accent)" if hot else f.tones[c] if side == "source" else "var(--t-sec)"   # a source's bar in its bands' tone
        o.append(f'<rect x="{x:.1f}" y="{y0:.2f}" width="{nw}" height="{max(y1 - y0, hl):.2f}" fill="{nf}"{dc}/>')
        inner, plain = labels[(side, c)]; yc = (y0 + y1) / 2 + size * 0.35
        lx, anc = (x - 6, "end") if side == "source" else (x + nw + 6, "start")
        o.append(K.txt(B, lx, yc, size, "var(--t-title)", inner, tw(plain, size), anchor=anc, tag=f"{side} {c}"))
    o += share_labels(f, B, placed, x_src + nw, x_tgt, size)
    y = Hmax
    # the finding's notes (P5), one row each under the columns: a leader from the node's outer edge down to the row, the
    # note beside it; each states one relation of two ledger entries, marked for the page's comparison check (data-cmp)
    notes = (f.finding or {}).get("notes") or []
    if notes:
        o.append('<g data-notes="finding">')
        for n in notes:
            y += size * 1.5
            side = ("source", "target")[n["side"]]; y0, y1 = pos[(side, n["code"])]; ym = (y0 + y1) / 2; yl = y - size * 0.35
            inner, plain = K.finding_html(n["segs"]), K.finding_plain(n["segs"])
            rel, a_src, b_src = n["cmp"]
            mark = f' data-cmp="{rel}" data-a="{esc(a_src)}" data-b="{esc(b_src)}"'
            if side == "source":
                lx = x_src - 3; pts = f"{lx:.1f},{ym:.2f} {lx:.1f},{yl:.2f} {lx + 5:.1f},{yl:.2f}"; tx, anc = lx + 8, "start"
            else:
                lx = x_tgt + nw + 3; pts = f"{lx:.1f},{ym:.2f} {lx:.1f},{yl:.2f} {lx - 5:.1f},{yl:.2f}"; tx, anc = lx - 8, "end"
            o.append(f'<polyline points="{pts}" fill="none" stroke="var(--t-title)" stroke-width="0.8"/>')
            o.append(K.txt(B, tx, y, size, "var(--t-title)", inner, tw(plain, size), anchor=anc, tag=f"note {side} {n['code']}", style=mark))
        o.append('</g>')
    for i, ln in enumerate(d.get("lines") if isinstance(d.get("lines"), list) else []):   # the chart's note (a line opening on line.note), right under the columns
        if not K.is_note(ln): continue
        y += size * 1.5
        o.append(note(f, B, ln, pos, x_src, x_tgt, nw, y, size, f"line {i + 1}"))
    if K.OVERLAY is not None:   # what a band's width and tone mean, one line in the secondary ink (no number): words alone go to the page's
        y += size * 1.5         # overlay (a story page's leaf, run.py); a page with no overlay (the flow page) has no src for them in the panel
        o.append(K.words(B, [{"word": "sankey.caption"}], "caption", 8, y, size, "var(--t-sec)", max_w=W - 16)[0])
    if f.small:  # the accent node's small bands: the node's name in sankey.small.<side>, then the other ends' names
        n = next(iter(f.hl)); far = "target" if f.small_side == "source" else "source"
        head = fill_words(WD.WORDS[f"sankey.small.{f.small_side}"], {"name": f.names[(f.small_side, n)]})
        ends = [_label_name(f, far, (tc if far == "target" else sc)) for (sc, tc), _ in f.small]
        for ln in name_rows(head, ends, size, W, "small bands"):
            y += size * 1.5
            o.append(K.txt(B, 8, y, size, "var(--t-sec)", "".join(p[0] for p in ln), sum(tw(p[1], size) for p in ln), tag=f"small {f.small_side}"))
    for side, small in (("source", f.src_small), ("target", f.tgt_small)):
        if not small: continue
        spec = f.other[side]; head = K.segs(spec["members_head"], f"other_{side} members_head")
        head = ("".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in head), K.plain(spec["members_head"], "members_head"))
        rows = name_rows(head, [K.named(c, f.kinds[side]) for c in small], size, W, f"the members of other_{side}")
        for ln in rows:
            y += size * 1.5
            o.append(K.txt(B, 8, y, size, "var(--t-sec)", "".join(p[0] for p in ln), sum(tw(p[1], size) for p in ln), tag=f"members {side}"))
    lines = d.get("lines") or []
    if not isinstance(lines, list): raise Refused(f"sankey: lines is {lines!r}; lines is a list of segment lists")
    for i, ln in enumerate(lines):
        if K.is_note(ln): continue   # the chart's note, drawn under the columns above
        y += size * 1.5
        a, _, _ = K.words(B, ln, f"line {i + 1}", 8, y, size, "var(--t-sec)", max_w=W - 16)
        o.append(a)
    if d.get("footnote"):
        y += size * 1.5
        a, _, _ = K.words(B, d["footnote"], "footnote", 8, y, size, "var(--t-sec)", italic=True, max_w=W - 16)
        o.append(a)
    f.H = int(y + 12); B.h = f.H
    for (x0, y0, x1, y1), tag in B.b:  # the final height: every text inside the picture
        if y1 > f.H + 0.5 or x0 < -0.5 or x1 > W + 0.5: raise Refused(f"{tag}: the text leaves the {W:.0f}x{f.H:.0f} picture")
    return "".join(o)


def note(f, B, ln, pos, x_src, x_tgt, nw, y, size, what):
    """The chart's note (a line that opens on line.note) on its row at baseline y, in ink, marked data-part="note". With note_at (one or
    two drawn nodes of one side), it stands at that side's outer edge as the finding's notes do: a leader from each node's middle out to
    a line 3 px off the column, down that line to the note's row, the note beside it (towards the bands); else it starts at the
    picture's left edge. A code of note_at that is no drawn node, two sides, or more than two refuse."""
    at = f.d.get("note_at") or []
    if not isinstance(at, list) or len(at) > 2 or not all(isinstance(c, str) for c in at):
        raise Refused(f"sankey: note_at is {at!r}; it names one or two drawn nodes of one side, for example ['FC_OTH_HH_E', 'FC_TRA_E']")
    sides = {side for side in ("source", "target") for c in at if (side, c) in pos}
    off = [c for c in at if not any((side, c) in pos for side in ("source", "target"))]
    if off or len(sides) > 1: raise Refused(f"sankey: note_at names {off or at}, not drawn nodes of one side")
    if not at:
        a = K.words(B, ln, what, 8, y, size, "var(--t-title)", max_w=f.W - 16, part="note")[0]
        return f'<g data-part="note">{a}</g>' if a else ""
    side = sides.pop(); yl = y - size * 0.35
    mids = [sum(pos[(side, c)]) / 2 for c in at]
    if side == "source":
        edge, lx = x_src, x_src - 3; tx, anc, tick = lx + 8, "start", lx + 5
    else:
        edge, lx = x_tgt + nw, x_tgt + nw + 3; tx, anc, tick = lx - 8, "end", lx - 5
    d = "".join(f"M{edge:.1f},{m:.2f} L{lx:.1f},{m:.2f} " for m in mids) + f"M{lx:.1f},{min(mids):.2f} L{lx:.1f},{yl:.2f} L{tick:.1f},{yl:.2f}"
    room = (f.W - 8 - tx) if anc == "start" else (tx - 8)
    a = K.words(B, ln, what, tx, y, size, "var(--t-title)", anchor=anc, max_w=room, part="note")[0]
    return f'<g data-part="note"><path d="{d}" fill="none" stroke="var(--t-title)" stroke-width="0.8"/>{a}</g>'


def name_rows(head, names, size, W, what):
    """The rows of a names line under the picture: head ((svg, plain)) then the names ((svg, plain) each) joined by list.sep,
    wrapped at the picture's width; more than 3 rows, or a name wider than the picture, refuses."""
    sep = WD.WORDS["list.sep"]; line, w_line, rows = [head], tw(head[1], size), []
    for i, (nm_svg, nm) in enumerate(names):
        piece = (nm_svg + (esc(sep) if i < len(names) - 1 else ""), nm + (sep if i < len(names) - 1 else ""))
        if w_line + tw(piece[1], size) > W - 16 and len(line) > 1: rows.append(line); line, w_line = [], 0.0
        if tw(piece[1], size) > W - 16: raise Refused(f"sankey: the name {nm!r} is wider than the picture")
        line.append(piece); w_line += tw(piece[1], size)
    rows.append(line)
    if len(rows) > 3: raise Refused(f"sankey: {what} take {len(rows)} lines, 3 allowed; a larger min_share or fewer small nodes")
    return rows


def _label_name(f, side, code):
    """(svg, plain) of a drawn node's name: the other node's name segments, or the name row's name."""
    if code != "_other": return f.names[(side, code)]
    o = f.other[side]; segs = K.segs(o["name"], f"other_{side} name")
    return "".join(FX.entry(s, "tspan", None) if s else esc(t) for t, s in segs), K.plain(o["name"], f"other_{side} name")


def fill_words(template, parts):
    """(svg, plain) of a word-table template whose {placeholders} are each filled by an already marked (svg, plain) piece of parts;
    the literal words between them are escaped. A placeholder parts lacks refuses (the bare template is never printed)."""
    svg, plain = [], []
    for i, piece in enumerate(re.split(r"\{(\w+)\}", template)):
        if i % 2 == 0: svg.append(esc(piece)); plain.append(piece); continue
        if piece not in parts: raise Refused(f"sankey: the word {template!r} is given no {piece}")
        svg.append(parts[piece][0]); plain.append(parts[piece][1])
    return "".join(svg), "".join(plain)


def head_title(d):
    """The head's name: the measure (its segments, each name row the ledger's) and sankey.measure.sep before the title, or the
    title alone where the data give no measure or the ledger lacks a name row of it (the name table names none)."""
    m = d.get("measure")
    if m is None: return d["title"]
    if not isinstance(m, list) or not m or not all(isinstance(x, dict) for x in m): raise Refused(f"sankey: measure is {m!r}; it is a list of segments, for example [{{'src': 'name:zh_names:nrg_bal:FC_E'}}]")
    if any("src" in x and x["src"] not in (FX.LEDGER or {}) for x in m): return d["title"]
    return m + [{"word": "sankey.measure.sep"}] + d["title"]


def source_tones(f):
    """{source node: fill} of its node bar and its bands: a source the page's category colours give (data.fills, story.page_fills) in
    that colour, so a category is one colour in every chart of the page (12-01: q2's renewables and other swapped greys between the bars
    and this sankey, S+O); the others SOURCE_GREYS in turn down the column (the highlighted source skipped, its tone the accent's)."""
    page = {c: v for c, v in (getattr(f, "fills", None) or {}).items() if v != K.ACCENT}
    greys = [c for c, _ in f.src_nodes if c not in f.hl and c not in page]
    return {**{c: SOURCE_GREYS[i % len(SOURCE_GREYS)] for i, c in enumerate(greys)}, **{c: page[c] for c, _ in f.src_nodes if c in page and c not in f.hl},
            **{c: ACCENT_BAND for c, _ in f.src_nodes if c in f.hl}}


def band_fill(f, sc, tc, small):
    """A band's opaque fill: FAINT_FILL for the accent node's small bands, ACCENT_BAND where it touches the highlighted node, else its
    source's grey."""
    return FAINT_FILL if (sc, tc) in small else ACCENT_BAND if f.hl & {sc, tc} else f.tones[sc]


def band_top(x0, x1, y0, y1, x):
    """The y of a band's upper edge at x: the cubic from (x0, y0) to (x1, y1) whose two controls stand at the middle x (the path
    cl_sankey draws), read by bisection on its x; its lower edge is the same curve the band's thickness lower."""
    u = min(max((x - x0) / (x1 - x0), 0.0), 1.0)
    lo, hi = 0.0, 1.0
    for _ in range(40):
        s = (lo + hi) / 2
        if 1.5 * s * (1 - s) + s ** 3 < u: lo = s
        else: hi = s
    s = (lo + hi) / 2
    return y0 + (y1 - y0) * (3 * s * s - 2 * s ** 3)


def share_labels(f, B, placed, x0, x1, size):
    """The bands' share labels (flow_share): each inside its band at its DESTINATION end, 4 px in from the node it reaches (so the
    label stands against its destination's node and name), naming its source (sankey.share.of; q2 1129: bare
    43%, 37%, 18% at the source end said neither whose share nor where the band goes), where the label's box (the box rule: 0.9 em
    up, 0.25 em down, tw wide) lies inside the band at both its ends (the band bends away from the node: band_top) and clears every
    text drawn before it (B); a band too thin there, or a label that would meet another text, has none (never moved). Thickest band
    first, so a crowded column labels its largest flows."""
    out = []
    small = {key for key, _ in getattr(f, "small", [])}
    for sc, tc, v, t, y0, y1 in sorted(placed, key=lambda b: (-b[3], b[0], b[1])):
        src = f.flow_share.get((sc, tc))
        if not src or t < LABEL_EM * size or (sc, tc) in small: continue
        # a catch-all source (rest_source) is named by its own words (q2 1129: "29% of Other" read as a share of nothing in particular)
        word = "sankey.share.of_rest" if sc in f.rest_source else "sankey.share.of"
        inner, plain = fill_words(WD.WORDS[word], {"name": f.names[("source", sc)], "p": K.ent(src)})
        x, y = x1 - 4, y1 + t / 2 + size * 0.35
        w = tw(plain, size); box = (x - w, y - size * 0.9, x, y + size * 0.25)
        tops = [band_top(x0, x1, y0, y1, bx) for bx in (box[0], box[2])]
        if box[0] < x0 + 4 or box[1] < max(tops) or box[3] > min(tops) + t: continue
        if any(box[0] < a[2] and a[0] < box[2] and box[1] < a[3] and a[1] < box[3] for a, _ in B.b): continue
        out.append(K.txt(B, x, y, size, (lambda bf: LABEL_INK.get(bf) or (K.ink_on(bf) if bf in K.PAL.part_colours() else "var(--t-title)"))(band_fill(f, sc, tc, small)), inner, w, anchor="end", tag=f"share {sc}>{tc}"))
    return out


SANKEY_LAYERS = dict(sankey=(cl_sankey, None))
SANKEY_SVG = ["sankey"]


def draw(h):
    f = Frame(h)
    inner = cl_sankey(f, prod.Occ())
    return K.svg(inner, f.W, f.H, "sankey"), f.W, f.H
