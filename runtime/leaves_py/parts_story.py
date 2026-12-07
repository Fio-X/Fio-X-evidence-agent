"""Story findings over a composition (the page recipe composition_story): a request whose rows are the places' totals and the leaf
rows of their parts (a whole split into a few groups of one dimension's codes), composed into a single-column story page (story.py
layout "column"). Nothing here belongs to a topic: the parts, their codes and names, the measure and the places come from the request
(layer 1 writes them from the knowledge group); every number on the page is a fact declared here and computed and checked again by
layer 1 from the rows (next_facts); the values worked out here only order the bars and choose what the notes compare.

Request (findings.py's, plus):
  "parts": {"dim": the parts' dimension, "total": its total code, "kind": the name kind of a part (name:zh_names:<kind>:<code>),
            "groups": [[part code, [input code, ...]], ...],           # each part the sum of its input codes' rows
            "unnamed"?: {part code: [input code, ...]},                # layer 1: the input codes the name table names none, by part;
                                                                     # every other part's input codes have name rows (name:zh_names:<dim>:<code>)
            "held_named"?: {dim: code}},                               # layer 1: the main's held codes the name table names, each with its
                                                                     # name row name:zh_names:<dim>:<code> (nrg_bal NRGSUP, total energy supply)
  "to"?:   {"table", "dim", "total", "kind", "groups", "filter"?,     # where the whole goes (one place's uses), the same shape; a
            "held_named"?: {dim: code}}                                # null total: the uses' sum is the whole they split; a filter value
                                                                     # that is a list holds any of its codes (layer 1's value op);
                                                                     # held_named: layer 1's code of the whole the uses split (the
                                                                     # registered total of the uses' dimension, every leaf use held:
                                                                     # nrg_bal FC_E), with its name row name:zh_names:<dim>:<code>
  "rows": the main's total rows and the part rows (the sum-input fetch), and the "to" table's rows when it is given.
The year is the latest one at which every member has its total row. A member whose parts do not add up to its total (within TOL of
it) or whose total is not above 0 is left out of the page and named under the bars.

Sections (each a headline that is the measure's name with one ledger number, a "so what" note under its chart that sets one
number against another as a times fact layer 1 computes, a reading line under the picture), in order: two members or more, places,
level, trend, movers, kinds (the page's headline is the places' conclusion, so its proof stands right under it and the pooled whole
second); one member, level, trend, flow, kinds (the headline is the whole's). Each is listed below with what it draws:
  * level    (part_whole): the whole as one 100% bar: the members' parts pooled (each part's rows summed over the members, over the sum
                           of their totals; never a mean of the members' shares), or one member's own parts. So what: the largest part
                           as a multiple of the second (where the two are about even, of the smallest). Its headline, chart head
                           and unit line name the whole by the main's held code layer 1 names (Req.item: nrg_bal_c's NRGSUP), so
                           a page whose flow splits another balance item says which whole each block splits.
  * places   (stacked100): two members or more: one 100% bar a member, from the highest share of the title's part down, that part the
                           one accent, a tick at its pooled share. So what: the highest member's share as a multiple of the lowest's
                           (above 0), else of the pooled share.
  * flow     (stacked100): one member with a "to" table: where the whole goes, its uses as one 100% bar of their own parts, legend and
                           the largest use first (in ink on the page: red is the headline's part alone, story.accent_only); the sources are the level section's bar (part_whole) above it, so each layer
                           draws one dimension's parts and no bar lists the other dimension's parts as parts it draws no segment of.
                           Its chart head and unit line name the whole the uses split by its name row (Req.to_item: nrg_bal FC_E,
                           where layer 1 names it), else the measure's reviewed name as before.
  * trend    (line, or small_multiples for SM_CELLS[0] members or more): the members' total over the years in a row that end at the
                           page's year (TREND_YEARS at least, every member's total row held), after the level and places sections. So
                           what: the lowest year as a share of the highest (layer 1's low and peak over the same rows).
  * movers   (winners_losers with bars, else change_dots): a series angle on the composition's page (the mixed recipe): the members'
                           totals read as a series (findings.py angle_movers and angle_spread over totals_series), DOTS_MIN members
                           or more with two shared years, after the trend: who moved most between the two ends, as diverging bars of
                           the change (the members that rose and fell most, ROWS_MAX a column, the rest counted under them), or,
                           where every member moved one way, the dots of the members whose move shows. So what: one change as a share of another of the same rows
                           (the largest mover's of the members' pooled change; where the others moved the other way, the smaller of
                           the two over the larger, which it offsets). The trend's analysis then names no mover the section names.
  * kinds    (rankbar): the categories ranked by their amount at the page's year: one member's uses where it has a flow section,
                           else every part above 0 (none merged into the residual), each bar the sum of its rows. So what: what the
                           largest one's share means for the others together (more than half: they hold less than it; under half:
                           they hold more), as the section's line under its headline (the rank bar prints no lines of its own); over the first bar its own
                           note, the largest's share and how many times the second it is (the two largest about even: the third).
Each section's analysis paragraph is two or three sentences of word-table templates (story.an.parts.*), two ledger facts or more each.
A catch-all part (GENERIC: the registry's "other", a name that says nothing of what it holds) the level section draws gets one line
under its bar naming its input codes (story.parts.group_holds), each by its reviewed name; when layer 1 names any of them none (parts.unnamed,
or no unnamed record at all) the line is not printed and the candidates' reply says why (dropped: group_holds), never a code or an English
name in its place.
Red means one thing on the page (11-28), the headline's part: story.accent_only keeps it on that part in the bars that draw it and
draws every other section's focus (the trend's lines, the movers, the largest use) in ink. A category is one colour on the whole page
(story.page_fills): the ranked categories take the bars' colours, a use merged into the residual the residual's (kinds' fill_as), and the
largest ranked category stands out by its bold name, not by a colour of its own.
Every bar lists and draws its parts by one rule (part_order): its accent first, the other named parts by share from the largest down,
the catch-alls (a GENERIC part, the residual) last.
A bar of more than BAR_PARTS parts draws the largest BAR_PARTS - 1 (the title's part among them) and a residual, "other", drawn last: the
smallest parts' rows summed (its facts read the merged parts' input codes, so layer 1 recomputes them), the parts merged named under it.
The title's part: the one whose shares stand furthest apart across the members (the highest less the lowest), the largest pooled part on
a tie and for one member. The page's headline is one conclusion with one number: the member with the highest share of that part and the
share (one member: the largest part's share). The opening picture (the lead section's picture.subject: the places, or one member's
level) is the members as an etching's tally, lit where the title's part is at or above its pooled share (one member: its parts, the
largest lit), with a band after the lead section; a tally the etching cannot draw leaves the picture to the request's tables (the
default block)."""
import re

# the word table comes through the findings module it is handed (FN.WD): a node file imports no module that reads a file

TOL = 1e-5            # a member's parts end off its total by at most this share of it (stacked100's tol)
ILLUS = (3, 60)       # members an etching's tally draws (run_hero members_of)
ILLUS_LIT = 14        # lit units its nearest ridge holds (etch_renderer.max_lit)
SHARE_FLOOR = 0.05    # a share one is set over as a multiple is at least this (5%): a share near 0 makes any multiple meaningless
BAR_PARTS = 4         # segments a 100% bar draws at most: past it the smallest parts merge into the residual, drawn last
REST = "_rest"        # the residual's code (its name is words, story.parts.rest; its rows the merged parts' rows)
TOP_K = 3             # the largest members by total a concentration line names (top_line): only with 2 x TOP_K members or more
ONLY_X = 1.5          # the places note says the pooled share is "only" N (a contrast) where the highest share is at least this many times it
EVEN_PCT = 49.5       # two halves of one whole are "about the same" (top_line) when each prints above this as a whole percent: they differ by 1 point or less
GENERIC = ("other",)  # the registry's catch-all group (estat-parts.tsv group_en): the page says what it holds (group_holds)


def merge_smallest(parts, drawn, size, keep_first):
    """(the parts a bar draws, the parts merged): with more than BAR_PARTS drawn, `keep_first` and the largest others by `size` up to
    BAR_PARTS - 1 kept in their order, the rest merged; parts.groups gains (REST, every merged part's input codes). Else drawn as it is."""
    if len(drawn) <= BAR_PARTS: return drawn, []
    big = [keep_first] + sorted((p for p in drawn if p != keep_first), key=lambda p: (-size[p], p))[:BAR_PARTS - 2]
    kept = [p for p in drawn if p in big]
    merged = sorted((p for p in drawn if p not in big), key=lambda p: (-size[p], p))   # the largest merged part first (it names the residual)
    g = dict(parts.groups)
    parts.groups = parts.groups + [(REST, [c for p in merged for c in g[p]])]
    parts.codes = parts.codes + [REST]
    return kept + [REST], merged


def part_order(first, drawn, size):
    """The order a bar's parts are drawn and listed in, one rule for every bar of the page: `first` (the bar's accent, the part its
    head names) at the base, then the other named parts by `size` (their share of the bar's whole) from the largest down, then the
    catch-alls (a GENERIC part, then the residual), which hold no one kind and so are never ranked among the named parts."""
    tail = lambda p: p in GENERIC or p == REST
    named = sorted((p for p in drawn if p != first and not tail(p)), key=lambda p: (-size[p], p))
    return [first] + named + [p for p in drawn if p != first and p in GENERIC] + [p for p in drawn if p != first and p == REST]


class Refused(Exception):
    """A request this module cannot compose; findings.Refused is raised in its place (findings.parts_refused)."""


def _key(*parts):
    """A fact key of codes: lower case, any character that is no letter or digit an underscore."""
    return "_".join(re.sub(r"[^a-z0-9]+", "_", str(p).lower()).strip("_") for p in parts)


class Parts:
    """One composition: its dimension, total code, name kind and groups ([(part, [input codes])])."""
    def __init__(p, d, what, sum_total=False):
        """`sum_total`: the total code may be null, the groups' sum then the whole (a "to" table's uses)."""
        if not isinstance(d, dict): raise Refused(f"findings: {what} is no object")
        p.dim, p.total, p.kind = d.get("dim"), d.get("total"), d.get("kind")
        g = d.get("groups")
        total = (isinstance(p.total, str) and p.total) or (sum_total and p.total is None)
        if not (isinstance(p.dim, str) and p.dim and total and isinstance(p.kind, str) and p.kind):
            raise Refused(f"findings: {what} names no dim, total or kind")
        if not isinstance(g, list) or len(g) < 2 or not all(isinstance(x, (list, tuple)) and len(x) == 2 and isinstance(x[0], str)
                                                             and isinstance(x[1], list) and x[1] for x in g):
            raise Refused(f"findings: {what}.groups is no list of two parts or more, each [code, [input codes]]")
        p.groups = [(c, list(ins)) for c, ins in g]
        if len({c for c, _ in p.groups}) != len(p.groups): raise Refused(f"findings: {what} names a part twice")
        p.codes = [c for c, _ in p.groups]
        u = d.get("unnamed")   # None: layer 1 gave no record of which input codes it named (nothing then printed by them)
        if u is not None and not (isinstance(u, dict) and all(isinstance(v, list) for v in u.values())):
            raise Refused(f"findings: {what}.unnamed is no object of code lists")
        p.unnamed = u
        h = d.get("held_named", {})
        if not (isinstance(h, dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in h.items())):
            raise Refused(f"findings: {what}.held_named is no object of codes")
        p.held_named = h


class Req:
    def __init__(q, r, FN):
        q.FN = FN
        base = FN.Req(r)   # the main, the members, the formats, the words, the points (findings.py's own reading)
        q.base = base
        q.rows, q.table, q.by = base.rows, base.table, base.by
        q.parts = Parts(r.get("parts"), "parts")
        q.fixed = {k: v for k, v in base.fixed.items() if k != q.parts.dim}
        q.fmts, q.defs, q.words = base.fmts, base.defs, base.words
        # the measure's reviewed short name (the word table's measure.short for the main table, words.short_measure), never the text
        # step's words: the kicker and the chart labels are the model's and may be reworded (a composition read as a ranking's
        # "total generation by country"); only a table with no reviewed name leaves the slot to the kicker's Chinese name (story.py fill_measure),
        # else the request's measure words
        reviewed = q.FN.WD.short_measure(q.table)
        q.head_name = reviewed if reviewed else f"<measure|{base.head_name}>"
        # the whole the parts split, by its own name: the one held code layer 1 names (parts.held_named; a balance item such as
        # nrg_bal_c's total energy supply, which a page of sources sets beside a page of final uses, another item), printed in the level
        # section's heads and unit line by its name row so the block says which whole it splits; none named, or two (no one code names
        # the whole), the measure's reviewed name as before
        named = [(k, v) for k, v in q.parts.held_named.items() if k not in (q.parts.dim, q.by) and q.fixed.get(k) == v]
        q.item = named[0] if len(named) == 1 else None
        q.to = Parts(r["to"], "to", sum_total=True) if r.get("to") is not None else None
        q.to_table = (r["to"].get("table") if q.to else None) or q.table
        q.to_fixed = dict((r["to"].get("filter") or {}) if q.to else {})
        # the whole the uses split, by its own name: the code layer 1 gives for the uses' own dimension (to.held_named: the registered
        # total, where every leaf use is held), and where the request gives a total code, that one (the code the "to" table holds as
        # the whole); printed in the flow section's chart head and unit line by its name row, none named the measure's name as before
        tn = [(k, v) for k, v in q.to.held_named.items() if k == q.to.dim and v not in q.to.codes
              and q.to.total in (None, v)] if q.to else []
        q.to_item = tn[0] if len(tn) == 1 else None
        members = [c for c in base.members]
        # the year: the latest at which every member has its total row
        tot = {}
        for row in q.rows:
            d = row.get("dims") or {}
            if row.get("table") == q.table and d.get(q.parts.dim) == q.parts.total and d.get(q.by) in members and q.held(d, q.fixed):
                tot.setdefault(str(row.get("time")), {})[d[q.by]] = row
        years = sorted(t for t, at in tot.items() if all(c in at for c in members))
        if not years: raise Refused("findings: no year at which every member has its total row")
        q.year = years[-1]
        q.years, q.tot_rows = years, tot   # the trend section's years (every member's total row held) and those rows by year and member
        q.total = {c: tot[q.year][c] for c in members}
        q.cells, q.dropped = {}, []
        for c in members:
            cells = {p: q.part_rows(q.table, q.fixed, q.parts, c, p) for p in q.parts.codes}
            t = FN.number(q.total[c].get("value"))
            s = sum(FN.number(x.get("value")) or 0.0 for rs in cells.values() for x in rs)
            if t is None or t <= 0 or abs(s - t) > TOL * t: q.dropped.append(c); continue
            q.cells[c] = cells
        q.members = [c for c in members if c in q.cells]
        if not q.members: raise Refused("findings: no member's parts add up to its total")
        # the parts drawn: those with a value above 0 somewhere (a part 0 everywhere has no colour on the page)
        q.drawn = [p for p in q.parts.codes if any(q.val(c, p) > 0 for c in q.members)]
        if len(q.drawn) < 2: raise Refused("findings: fewer than two parts hold a value above 0")
        q.pool = {p: sum(q.val(c, p) for c in q.members) / sum(q.tot(c) for c in q.members) for p in q.drawn}
        spread = {p: max(q.share(c, p) for c in q.members) - min(q.share(c, p) for c in q.members) for p in q.drawn}
        many = len(q.members) > 1
        q.title_part = max(q.drawn, key=lambda p: ((spread[p] if many else 0.0), q.pool[p], p))
        q.drawn_all = list(q.drawn)   # every part above 0 before the smallest merge (the kinds section ranks each of them)
        # a bar of more than BAR_PARTS parts: the smallest (by the pooled share) merge into the residual, from the same rows
        q.drawn, q.merged = merge_smallest(q.parts, q.drawn, q.pool, q.title_part)
        if q.merged:
            for c in q.members: q.cells[c][REST] = q.part_rows(q.table, q.fixed, q.parts, c, REST)
            q.pool[REST] = sum(q.val(c, REST) for c in q.members) / sum(q.tot(c) for c in q.members)
        q.question = base.question

    @staticmethod
    def held(dims, fixed):
        return all((dims.get(k) in v) if isinstance(v, list) else dims.get(k) == v for k, v in fixed.items())

    def part_rows(q, table, fixed, parts, c, p):
        ins = dict(parts.groups)[p]
        return [r for r in q.rows if r.get("table") == table and str(r.get("time")) == q.year and q.held(r.get("dims") or {}, fixed)
                and (r.get("dims") or {}).get(q.by) == c and (r.get("dims") or {}).get(parts.dim) in ins]

    def gap(q, c, p):
        """Why member c's bar draws no segment of part p (None: it draws one). "zero": a row of every input code of the part, each 0 (the
        leaf's zero, which layer 1 reads again from the fetched rows by the parts' own groups: page check zeros_declared); "empty": no row
        above 0 and a code of no row (the leaf's empty, a drop as no row). The residual is no group layer 1 knows, so it is never zero."""
        rs = q.cells[c][p]
        if any(q.FN.number(r.get("value")) != 0 for r in rs): return None
        held = {(r.get("dims") or {}).get(q.parts.dim) for r in rs}
        return "zero" if rs and p != REST and held >= set(dict(q.parts.groups)[p]) else "empty"

    def val(q, c, p): return sum(q.FN.number(r.get("value")) or 0.0 for r in q.cells[c][p])
    def tot(q, c): return q.FN.number(q.total[c].get("value"))
    def share(q, c, p): return q.val(c, p) / q.tot(c)

    # ---- the facts (layer 1 computes them from the rows: value sums the rows a filter selects, share and times divide two facts)
    def f_total(q, c): return {"table": q.table, "filter": {**q.fixed, q.by: c, q.parts.dim: q.parts.total}, "time": q.year, "fmt": q.fmts["value"]}
    def f_part(q, c, p): return {"table": q.table, "filter": {**q.fixed, q.by: c, q.parts.dim: dict(q.parts.groups)[p]}, "time": q.year, "fmt": q.fmts["value"]}

    def facts(q):
        f = {"parts_n": {"op": "n", "table": q.table, "filter": {**q.fixed, q.by: list(q.members), q.parts.dim: q.parts.total},
                         "by": q.by, "time": q.year, "fmt": "n"}}
        for c in q.members:
            f[_key("tot", c)] = q.f_total(c)
            for p in (x for x in q.drawn if not q.gap(c, x)):
                f[_key("ps", p, c)] = q.f_part(c, p)
                f[_key("sh", p, c)] = {"op": "share", "a": _key("ps", p, c), "b": _key("tot", c), "fmt": "pct"}
        if len(q.members) > 1:
            f["pool_t"] = {"table": q.table, "filter": {**q.fixed, q.by: list(q.members), q.parts.dim: q.parts.total}, "time": q.year, "fmt": q.fmts["value"]}
            for p in q.drawn:
                f[_key("pool", p)] = {"table": q.table, "filter": {**q.fixed, q.by: list(q.members), q.parts.dim: dict(q.parts.groups)[p]},
                                      "time": q.year, "fmt": q.fmts["value"]}
                f[_key("psh", p)] = {"op": "share", "a": _key("pool", p), "b": "pool_t", "fmt": "pct"}
        return f


def times_says(q, big, small):
    """Whether big over small (two shares) is a multiple worth saying: both are SHARE_FLOOR or more, so neither is near 0 (a share of
    0.6% under another makes a 150-fold multiple that says nothing), and the multiple prints above 1 (one place)."""
    return big >= SHARE_FLOOR and small >= SHARE_FLOOR and round(big / small, 1) > 1.0


def leaf_segs(parts, q):
    """findings.segs, with a part's name marked by the part's kind (a place's keeps the place kind)."""
    out = q.FN.segs(parts)
    kinds = {c: q.parts.kind for c in q.parts.codes} | ({c: q.to.kind for c in q.to.codes} if q.to else {}) | ({q.item[1]: q.item[0]} if q.item else {}) | ({q.to_item[1]: q.to_item[0]} if q.to_item else {})
    return [{**s, "kind": kinds[s["name"]]} if "name" in s and s["name"] in kinds else s for s in out]


def whole(q):
    """The level section: the whole as one 100% bar (the members pooled, or one member's own)."""
    FN, T = q.FN, q.FN.T
    many = len(q.members) > 1
    hl = q.title_part
    if many:
        sh = {p: q.pool[p] for p in q.drawn}
        bar = {"code": "pool", "label": FN.segs(T("story.parts.pooled_bar", n="parts_n")),
               "total": [q.total[c]["src"] for c in q.members],
               "cells": {p: [r["src"] for c in q.members for r in q.cells[c][p]] for p in q.drawn},
               "share_text": {p: f"fact:{_key('psh', p)}" for p in q.drawn}}
        title = T("story.parts.whole_title_item", n="parts_n", w=q.item[1]) if q.item else T("story.parts.whole_title", n="parts_n", m=q.head_name)
        text = T("story.parts.whole_text")
        skey = lambda p: _key("psh", p)
    else:
        c = q.members[0]
        sh = {p: q.share(c, p) for p in q.drawn}
        bar = {"code": c, "total": q.total[c]["src"], "cells": {p: [r["src"] for r in q.cells[c][p]] for p in q.drawn},
               "share_text": {p: f"fact:{_key('sh', p, c)}" for p in q.drawn}}
        if q.item:
            title = T("story.parts.whole_title_item_one", c=c, w=q.item[1], t=_key("tot", c))
            text = T("story.parts.whole_text_item_one", y=_key("tot", c), w=q.item[1])
        else:
            title = T("story.parts.whole_title_one", c=c, m=q.head_name, t=_key("tot", c))
            text = T("story.parts.whole_text_one", y=_key("tot", c))
        skey = lambda p: _key("sh", p, c)
    order = sorted((p for p in q.drawn if p != REST), key=lambda p: (-sh[p], p))   # the named parts (the residual is no part to compare)
    top, second = order[0], order[1]
    f, so, rounded, so_cmp = {}, None, None, None   # so_cmp: the line's quantity relation where it states a multiple (wbkit.cmp_mark)
    least = order[-1]
    # (12-03) the head is a judgement of this section, not the page title again and not a label: where the so line is not about the largest
    # alone, the largest part and its share of the pooled whole; else the smallest part (when no drawn part is smaller) and its share; the
    # label head (story.parts.whole_title*) stays where neither stands
    small_ = [x for x in order[1:] if x not in GENERIC]
    smallest = bool(small_) and not any(sh.get(p, float("inf")) < sh[small_[-1]] for p in q.drawn if p != small_[-1])
    major = len(order) >= 3 and pct_printed(sh[top]) > 50
    if many and not major: title = T("story.parts.whole_head_top", n="parts_n", m=q.head_name, a=top, s=skey(top))
    elif smallest: title = T("story.parts.whole_head_least", m=q.head_name, a=small_[-1], s=skey(small_[-1]))
    if len(order) >= 3 and pct_printed(sh[top]) > 50:   # (11-28) the largest alone holds more than all the others together (its share fact alone)
        so = T("story.parts.so_whole_major", a=top, sa=skey(top))
        if top not in GENERIC and second not in GENERIC and times_says(q, sh[top], sh[second]):   # the largest as a multiple of the second (a plain ratio above 1): a short note with its comparison
            f["so_whole_k"] = {"op": "times", "a": skey(top), "b": skey(second), "fmt": q.fmts["times"]}
            so = T("story.parts.so_whole_major_x", a=top, b=second, sa=skey(top), k="so_whole_k")
            so_cmp = {"rel": "times", "a": f"fact:{skey(top)}", "b": f"fact:{skey(second)}"}
    elif len(order) >= 3:   # A1 (11-28): a consequence before a bare multiple: the two largest parts' shares added (a share of the whole)
        f["so_whole_k"] = {"op": "plus", "a": skey(top), "b": skey(second), "fmt": "pct"}
        shares_add({**q.facts(), **f}, "so_whole_k", q.parts.dim)
        so, rounded = sum_note(q, f, "so_whole_k", top, second, sh[top], sh[second], sum_word(q, "whole", sh[top], sh[second], sh[order[2]]), q.parts.dim, order[2], skey(order[2]))
    elif times_says(q, sh[top], sh[second]):
        f["so_whole_k"] = {"op": "times", "a": skey(top), "b": skey(second), "fmt": q.fmts["times"]}
        so = T("story.parts.so_whole", a=top, b=second, k="so_whole_k")
        so_cmp = {"rel": "times", "a": f"fact:{skey(top)}", "b": f"fact:{skey(second)}"}
    elif least != second and times_says(q, sh[top], sh[least]):   # the two largest about even: the largest against the smallest
        f["so_whole_k"] = {"op": "times", "a": skey(top), "b": skey(least), "fmt": q.fmts["times"]}
        so = T("story.parts.so_whole_least", a=top, b=least, k="so_whole_k")
        so_cmp = {"rel": "times", "a": f"fact:{skey(top)}", "b": f"fact:{skey(least)}"}
    data = {**item_head(q, q.item), "bar_kind": "place", "part_kind": q.parts.kind,
            "parts": part_order(hl, q.drawn, sh), "bars": [bar], **rest_data(q, q.merged)}
    holds, _ = group_holds(q)
    conc, conc_facts = top_line(q) if many else (None, {})
    if conc:
        f.update(conc_facts)
        holds = holds + [conc[0]]
        data["lines_when"] = [None] * (len(holds) - 1) + [conc[1]]
    if rounded:   # the parts are rounded: said last, under no condition
        holds = holds + [rounded]
        if "lines_when" in data: data["lines_when"] = data["lines_when"] + [None]
    if holds: data["lines"] = holds
    style = {"part_whole": {"highlight": hl, "values": "in_bar"}}
    # the analysis paragraph: the largest and the smallest named part's shares of the one whole the bar splits (facts of q.facts()), then the
    # largest part's amount within the whole's (value facts of the same rows)
    have = q.facts()
    small = [x for x in order[1:] if x not in GENERIC]   # the smallest part that says what it holds (a catch-all is no part to name as the smallest)
    # "the smallest" only when no part the bar draws (the residual or a catch-all among them) is smaller; else the second largest
    least_drawn = small and not any(sh.get(p, float("inf")) < sh[small[-1]] for p in q.drawn if p != small[-1])
    b = small[-1] if least_drawn else second
    an = (T("story.an.parts.whole_ends" if least_drawn else "story.an.parts.whole_top2", a=top, b=b, sa=skey(top), sb=skey(b))
          if b != top and skey(top) in have and skey(b) in have else [])
    tot_key, amt_key = ("pool_t", _key("pool", top)) if many else (_key("tot", q.members[0]), _key("ps", top, q.members[0]))
    if an and tot_key in have and amt_key in have:
        # (12-04) a page that also reads the uses of the same whole (q.to: a flow) holds two bases of one subject, the supply and the final uses: the amount
        # says which one it is on, by the whole's own catalogue name (q.item), beside the number
        if q.to is not None and q.item and q.to_item: an += T("story.an.parts.whole_amount_basis", b=q.item[1], a=top, t=tot_key, va=amt_key)
        else: an += T("story.an.parts.whole_amount", a=top, t=tot_key, va=amt_key)
    return {"id": "level", "layer": "part_whole", "title": title, "so": so, "text": text, "analysis": an,
            "facts": f, "data": data, "style": style, "top": top, "so_cmp": so_cmp}


def item_head(q, item):
    """A bar's chart head and unit line: the whole's own name (the level and places bars' q.item, the flow bar's q.to_item, given as
    `item`) by its name row, its unit the share of that whole (story.parts.unit_share_item); with none the measure's reviewed name and
    the share of the total (story.parts.unit_share)."""
    if item:
        return {"title": leaf_segs([("n", item[1])], q), "unit": leaf_segs(q.FN.T("story.parts.unit_share_item", w=item[1]), q)}
    return {"title": q.FN.SW(q.head_name), "unit": q.FN.SW(q.FN.WD.WORDS["story.parts.unit_share"])}


def rest_data(q, merged):
    """The leaf data of a bar with a residual: its code and words, and a footnote naming the parts merged into it ({} with none)."""
    if not merged: return {}
    # the residual is named by the largest part merged into it and a word (story.parts.rest: "<part> etc."), its name row printed as any
    # part's; the footnote names every part merged, after the residual's own label (never the generic word for "other": a part of the page may be named so)
    label = q.FN.T("story.parts.rest", p=merged[0])
    return {"rest": {"code": REST, "label": leaf_segs(label, q)}, "footnote": leaf_segs(label + q.FN.T("story.parts.rest_of", l=merged), q)}


def same_whole(facts, share, by):
    """Refused unless the fact `share` is a share of one whole: a over b, both value facts of one table, year and filter but for the place
    dimension `by`, a's places among b's (so a share of the members' total can never be set over another part's or another set's total)."""
    f = facts.get(share) or {}
    a, b = facts.get(f.get("a")) or {}, facts.get(f.get("b")) or {}
    if f.get("op") != "share" or any(x.get("op", "value") != "value" for x in (a, b)) or not a or not b:
        raise Refused(f"findings: {share} is no share of two value facts")
    rest = lambda x: {k: v for k, v in (x.get("filter") or {}).items() if k != by}
    if (a.get("table"), a.get("time"), rest(a)) != (b.get("table"), b.get("time"), rest(b)):
        raise Refused(f"findings: {share} sets {f['a']} over {f['b']}, another table, year or filter: no share of one whole")
    codes = lambda x: set(x["filter"][by]) if isinstance(x["filter"].get(by), list) else {x["filter"].get(by)}
    if not codes(a) <= codes(b): raise Refused(f"findings: {share} sets places over a whole that does not hold them")


def shares_add(facts, k, dim):
    """Refused unless the fact `k` adds two shares of one whole (A1, 11-28: the note that two parts together hold a share): op plus of two share facts over
    the same whole fact (one denominator key), their parts value facts of the whole's table and year, filtered as the whole but for the
    part dimension `dim`, with no code of `dim` in both (no row counted twice)."""
    f = facts.get(k) or {}
    sa, sb = facts.get(f.get("a")) or {}, facts.get(f.get("b")) or {}
    if f.get("op") != "plus" or sa.get("op") != "share" or sb.get("op") != "share" or sa.get("b") != sb.get("b") or not sa.get("b"):
        raise Refused(f"findings: {k} adds no two shares of one whole")
    w, pa, pb = facts.get(sa["b"]) or {}, facts.get(sa.get("a")) or {}, facts.get(sb.get("a")) or {}
    if any(not x or x.get("op", "value") != "value" for x in (w, pa, pb)): raise Refused(f"findings: {k} adds shares whose parts or whole are no value facts")
    rest = lambda x: {kk: v for kk, v in (x.get("filter") or {}).items() if kk != dim}
    if any((x.get("table"), x.get("time"), rest(x)) != (w.get("table"), w.get("time"), rest(w)) for x in (pa, pb)):
        raise Refused(f"findings: {k} adds parts of another table, year or filter than their whole")
    codes = lambda x: set(x["filter"][dim]) if isinstance(x["filter"].get(dim), list) else {x["filter"].get(dim)}
    if codes(pa) & codes(pb): raise Refused(f"findings: {k} adds two parts that share a code: rows counted twice")


def adds_up(a, b, dec):
    """Whether two shares printed with `dec` places add up to their sum printed so (each rounded once to the even digit, as layer 1
    prints a share from its exact value; here from the leaf's own float of the same rows)."""
    from decimal import Decimal, ROUND_HALF_EVEN
    r = lambda x: Decimal(repr(x * 100)).quantize(Decimal(1).scaleb(-dec), ROUND_HALF_EVEN)
    return r(a) + r(b) == r(a + b)


def pct_printed(v):
    """A share as the page prints it (layer 1's pct: a whole percent)."""
    return float(f"{v * 100:.0f}")


def sum_word(q, kind, top, second, third):
    """(11-28) The two largest parts' sum note's words: where the third falls well below the second (the second ONLY_X times it or more),
    the third's share as a contrast ("only": story.parts.so_<kind>_drop); else (sowhat2, 11-29: the third close to the second says
    nothing a reader does not see in the bar) the sum against the rest of the whole, the same facts: printed above half, more than all
    the other parts together (so_<kind>_more, as so_<kind>_major says of one part); printed below half, the rest together still more
    (so_<kind>_less, a contrast); printed at exactly half, the plain sum and the third (so_<kind>_sum). The sum is read as the page
    prints a share (pct_printed, a whole percent): above 50 is 50.5% or more, below 50 is under 49.5%, so the claim holds of the exact
    shares too."""
    if third > 0 and second >= ONLY_X * third: return f"story.parts.so_{kind}_drop"
    s = pct_printed(top + second)
    return f"story.parts.so_{kind}_" + ("more" if s > 50 else "less" if s < 50 else "sum")


def sum_note(q, f, k, na, nb, va, vb, word, dim, nc, sc):
    """The note that the two largest parts na and nb (shares va and vb) together hold a share (f[k], op plus of their two share facts),
    set against the third largest part nc and its share (the fact sc, of the same whole: a second number, so the note compares and does
    not only rank, 11-28), as a reader can add it up: when the bar's whole percents of the two do not add up to the whole percent of their
    sum, the plain note and a footnote that the parts are rounded (story.parts.rounded). The note never prints the parts' shares with one
    decimal: the page prints each share in its one format, the whole percent of its bar, its node and its headline (q2 1129: households 30%
    on the sankey and 29.5% in the note under it, one number two ways). Returns (the note's parts, the footnote's parts or None)."""
    T = q.FN.T
    third = "{f:sc}" in q.FN.WD.WORDS[word]   # the words that set the sum against the rest of the whole (sum_word) name no third
    g = "_g" if third and nc in GENERIC else ""   # a catch-all third is named bare ("other 3%"), never "the third, other"
    if adds_up(va, vb, 0): return T(word + g, a=na, b=nb, k=k, c=nc, sc=sc), None
    return T(word + g, a=na, b=nb, k=k, c=nc, sc=sc), leaf_segs(T("story.parts.rounded"), q)


NO_LINES = ("rankbar", "change_dots", "winners_losers")   # leaves that print no data lines under their picture: their section's "so what" is story.py's line under the headline
# The leaves that print their section's reading line in their legend, under the chart's name and over the marks (data "how",
# wbkit.reading_line), as the column's do (findings.COLUMN_HOW): story.py then prints no second one under the picture (a reader met
# the "how to read" line only after the chart, 31-110 px under it, on every composition page; a reference page puts it over the marks)
HOW_LEAVES = ("part_whole", "stacked100", "sankey", "small_multiples", "winners_losers", "rankbar")
NOTE = [{"word": "line.note"}]   # a line that opens on this word (it prints nothing) is the chart's note, not a footnote: the leaf
                                 # draws it in ink before the grey lines (A1, 11-28; G7 counts no footnote as a note)


def top_line(q):
    """(the level section's concentration line and the conditions layer 1 prints it under, its facts), or (None, {}): the TOP_K largest
    members by total as a share of all the members' total (top_sh over pool_t, one whole: same_whole), then words for how the rest
    compare, picked by facts and declared as conditions layer 1 reads again over the computed facts (next_visual lines_held), each
    share as the page prints it (pct, a whole percent, as every share on the page): about the same as the rest together where the
    two differ by one percentage point or less (top and rest are the two halves of one whole, top_sh + rest_sh = 1, so |top_sh -
    rest_sh| = |2 top_sh - 1| <= 0.01 is both shares 49.5% or more: both print at least 50%), or more than the rest together where
    the top's share prints above 50% (top less rest above 0 too); neither, no line. It says a share of the members' total only,
    never of a part."""
    FN, T, by = q.FN, q.FN.T, q.by
    if len(q.members) < 2 * TOP_K: return None, {}
    order = sorted(q.members, key=lambda c: (-q.tot(c), c))
    top, rest = order[:TOP_K], order[TOP_K:]
    whole = lambda cs: {"table": q.table, "filter": {**q.fixed, by: list(cs), q.parts.dim: q.parts.total}, "time": q.year, "fmt": q.fmts["value"]}
    f = {"top_t": whole(top), "rest_t": whole(rest), "top_sh": {"op": "share", "a": "top_t", "b": "pool_t", "fmt": "pct"},
         "rest_sh": {"op": "share", "a": "rest_t", "b": "pool_t", "fmt": "pct"},
         "top_gap": {"op": "minus", "a": "top_t", "b": "rest_t", "fmt": q.fmts["value"]},
         "rest_n": {"op": "n", "table": q.table, "filter": {**q.fixed, by: list(rest), q.parts.dim: q.parts.total}, "by": by, "time": q.year, "fmt": "n"}}
    for k in ("top_sh", "rest_sh"): same_whole({**q.facts(), **f}, k, by)
    pct = lambda v: float(f"{v * 100:.0f}")   # as the page prints a share (layer 1's pct: a whole percent)
    t, r = sum(q.tot(c) for c in top), sum(q.tot(c) for c in rest)
    above = lambda k, than: {"if": "prints_above", "fact": k, "fmt": "pct", "than": than}
    if pct(t / (t + r)) > EVEN_PCT and pct(r / (t + r)) > EVEN_PCT:
        key, when = "story.parts.top_even", [above("top_sh", EVEN_PCT), above("rest_sh", EVEN_PCT)]
    elif t > r and pct(t / (t + r)) > 50:
        key, when = "story.parts.top_more", [{"if": "sign", "fact": "top_gap", "is": "pos"}, above("top_sh", 50)]
    else:
        return None, {}
    words = T("story.parts.top_share", l=top, n="parts_n", s="top_sh") + T(key, r="rest_n")
    return (NOTE + leaf_segs(words, q), when), f


def group_holds(q):
    """(the lines under the level section's bar naming what each catch-all part it draws holds, why a line is not printed): a part of
    GENERIC drawn as its own segment gets story.parts.group_holds, the part by its name row and each input code by its reviewed name
    (the name row name:zh_names:<dim>:<code> layer 1 gives); a part whose input codes layer 1 names not all (parts.unnamed) gets none,
    its reason naming the codes with no reviewed name."""
    lines, why = [], []
    for g in (p for p in q.drawn if p in GENERIC):
        ins = dict(q.parts.groups)[g]
        missing = None if q.parts.unnamed is None else q.parts.unnamed.get(g, [])
        if missing is None: why.append(f"{g}: layer 1 gave no record of the reviewed names of its codes"); continue
        if missing: why.append(f"{g}: no reviewed name for {', '.join(missing)}"); continue
        segs, first = [], True
        for s in q.FN.segs(q.FN.T("story.parts.group_holds", g=g, l=ins)):
            if "name" in s: s, first = {**s, "kind": q.parts.kind if first else q.parts.dim}, False
            segs.append(s)
        lines.append(segs)
    return lines, why


def places(q):
    """The places section: one 100% bar a member, from the highest share of the title's part down, a tick at its pooled share."""
    FN, T = q.FN, q.FN.T
    p = q.title_part
    order = sorted(q.members, key=lambda c: (-q.share(c, p), c))
    hi, lo = order[0], order[-1]
    # a part a member's bar draws no segment of is declared, never left in the cells for the leaf to drop: 0 on every row (zero, with
    # its rows), or no row (empty)
    seg = {c: [x for x in q.drawn if not q.gap(c, x)] for c in order}
    bars = [{"code": c, "total": q.total[c]["src"], "cells": {x: [r["src"] for r in q.cells[c][x]] for x in seg[c]},
             "share_text": {x: f"fact:{_key('sh', x, c)}" for x in seg[c]}} for c in order]
    zero = [{"bar": c, "part": x, "cells": [r["src"] for r in q.cells[c][x]]} for c in order for x in q.drawn if q.gap(c, x) == "zero"]
    empty = [{"bar": c, "part": x} for c in order for x in q.drawn if q.gap(c, x) == "empty"]
    f, so, so_cmp = {}, None, None   # so_cmp: the line's quantity relation where it states a multiple (wbkit.cmp_mark)
    if len(order) >= 3 and q.share(hi, p) >= ONLY_X * q.pool[p] > 0:   # (11-28) the highest far above the pooled share: the two shares as a contrast
        so = T("story.parts.so_places_only", hi=hi, p=p, s=_key("sh", p, hi), t=_key("psh", p))
        if times_says(q, q.share(hi, p), q.pool[p]):   # a plain multiple stands: the line is a short note, the highest share as a multiple of the pooled one (layer 1's quotient check)
            f["so_places_px"] = {"op": "times", "a": _key("sh", p, hi), "b": _key("psh", p), "fmt": q.fmts["times"]}
            so = T("story.parts.so_places_only_x", hi=hi, p=p, s=_key("sh", p, hi), t=_key("psh", p), k="so_places_px")
            so_cmp = {"rel": "times", "a": f"fact:{_key('sh', p, hi)}", "b": f"fact:{_key('psh', p)}"}
    elif len(order) >= 3 and q.share(hi, p) > q.pool[p] and times_says(q, q.share(hi, p), q.pool[p]):
        # (sowhat2, 11-29) the highest above the pooled share but under ONLY_X times it: the headline already says it is the highest and
        # its share, so the note sets it against the pooled share as a multiple (a comparison, not the rank again). Its own fact key: the
        # dek's multiple of the lowest (dek_k) stands where no so_places_k is declared, and says another comparison
        f["so_places_px"] = {"op": "times", "a": _key("sh", p, hi), "b": _key("psh", p), "fmt": q.fmts["times"]}
        so = T("story.parts.so_places_pool", hi=hi, p=p, k="so_places_px")
        so_cmp = {"rel": "times", "a": f"fact:{_key('sh', p, hi)}", "b": f"fact:{_key('psh', p)}"}   # against the whole: layer 1's quotient check
    elif len(order) >= 3 and q.share(hi, p) > q.pool[p]:   # A1 (11-28): where the highest stands among the members and beside the pooled share,
        # its rank and two shares (consequences), before a bare multiple
        so = T("story.parts.so_places_rank", hi=hi, p=p, s=_key("sh", p, hi), n="parts_n", t=_key("psh", p))
    elif times_says(q, q.share(hi, p), q.share(lo, p)):
        f["so_places_k"] = {"op": "times", "a": _key("sh", p, hi), "b": _key("sh", p, lo), "fmt": q.fmts["times"]}
        so = T("story.parts.so_places", hi=hi, lo=lo, p=p, k="so_places_k")
        so_cmp = {"rel": "times", "a": f"fact:{_key('sh', p, hi)}", "b": f"fact:{_key('sh', p, lo)}"}
    elif times_says(q, q.share(hi, p), q.pool[p]):
        f["so_places_k"] = {"op": "times", "a": _key("sh", p, hi), "b": _key("psh", p), "fmt": q.fmts["times"]}
        so = T("story.parts.so_places_pool", hi=hi, p=p, k="so_places_k")
        so_cmp = {"rel": "times", "a": f"fact:{_key('sh', p, hi)}", "b": f"fact:{_key('psh', p)}"}
    elif q.share(hi, p) > q.pool[p]:   # no multiple stands: the highest share set beside the pooled one, both ledger facts
        so = T("story.parts.so_places_above", hi=hi, p=p, s=_key("sh", p, hi), t=_key("psh", p))
    data = {"title": leaf_segs(T("story.parts.places_head", p=p), q), "unit": item_head(q, q.item)["unit"], "bar_kind": "place",
            "part_kind": q.parts.kind, "parts": part_order(p, q.drawn, q.pool), "bars": bars,
            "ref": {"label": leaf_segs(T("story.parts.ref", p=p, s=_key("psh", p)), q)}, **rest_data(q, q.merged)}
    if zero: data["zero"] = zero
    if empty: data["empty"] = empty
    if q.dropped: data["lines"] = [leaf_segs(T("story.parts.dropped", l=q.dropped), q)]
    style = {"stacked100": {"highlight": p, "values": "highlight_column"}}
    # the analysis paragraph: the highest and the lowest member's share of the title's part (each a share of its own total), then the two
    # parts' amounts; a member whose bar draws no segment of the part has no such facts and the sentence is left out
    have = q.facts()
    an = []
    if all(_key(k, p, c) in have for k in ("sh", "ps") for c in (hi, lo)) and hi != lo:
        an = (T("story.an.parts.places_ends", p=p, hi=hi, lo=lo, sh=_key("sh", p, hi), sl=_key("sh", p, lo))
              + T("story.an.parts.places_amount", p=p, hi=hi, lo=lo, vh=_key("ps", p, hi), vl=_key("ps", p, lo)))
        if len(order) >= 3:   # where the highest share stands by the part's amount among the members (layer 1's position over the part's rows)
            f["an_pl_pos"] = {"op": "position", "table": q.table, "filter": {**q.fixed, q.by: list(q.members), q.parts.dim: dict(q.parts.groups)[p]},
                              "by": q.by, "code": hi, "time": q.year, "fmt": "n"}
            an += T("story.an.parts.places_rank", p=p, hi=hi, n="parts_n", k="an_pl_pos")
    # (12-03) the head says the laggard where the page headline says the leader: the lowest member's share of the part (a judgement, one number)
    laggard = hi != lo and _key("sh", p, lo) in have
    return {"id": "places", "layer": "stacked100", "analysis": an,
            "title": T("story.parts.places_head_lo", lo=lo, p=p, s=_key("sh", p, lo)) if laggard else T("story.parts.places_title", p=p, n="parts_n"), "so": so, "text": T("story.parts.places_text", p=p, y=_key("tot", hi)),
            "facts": f, "data": data, "style": style, "hi": hi, "lo": lo, "so_cmp": so_cmp}


def flow(q):
    """One member's uses: one 100% bar of the uses' parts alone (the sources are the level section's part_whole bar, one layer a
    dimension: a bar of both dimensions' parts would list each bar's other-dimension parts as parts it draws no segment of)."""
    FN, T = q.FN, q.FN.T
    c, to = q.members[0], q.to
    if set(to.codes) & set(q.parts.codes): raise Refused("findings: a use and a source share a code")
    cells = {p: q.part_rows(q.to_table, q.to_fixed, to, c, p) for p in to.codes}
    s = sum(FN.number(r.get("value")) or 0.0 for rs in cells.values() for r in rs)
    if to.total is None:   # no total code: the uses' rows summed are the whole (its fact sums the same rows)
        tot_rows = [r for p in to.codes for r in cells[p]]
        t_to, whole = s, sorted({x for _, ins in to.groups for x in ins})
    else:
        tot_rows = [r for r in q.rows if r.get("table") == q.to_table and str(r.get("time")) == q.year and q.held(r.get("dims") or {}, q.to_fixed)
                    and (r.get("dims") or {}).get(q.by) == c and (r.get("dims") or {}).get(to.dim) == to.total]
        if len(tot_rows) != 1: return None, f"{len(tot_rows)} total rows of the uses at {q.year}, not one"
        t_to, whole = FN.number(tot_rows[0].get("value")), to.total
    if t_to is None or t_to <= 0 or abs(s - t_to) > TOL * t_to: return None, "the uses do not add up to their total"
    drawn = [p for p in to.codes if any((FN.number(r.get("value")) or 0) > 0 for r in cells[p])]
    if len(drawn) < 2: return None, "fewer than two uses hold a value above 0"
    f = {"to_t": {"table": q.to_table, "filter": {**q.to_fixed, q.by: c, to.dim: whole}, "time": q.year, "fmt": q.fmts["value"]}}
    for p in drawn:
        f[_key("tp", p)] = {"table": q.to_table, "filter": {**q.to_fixed, q.by: c, to.dim: dict(to.groups)[p]}, "time": q.year, "fmt": q.fmts["value"]}
        f[_key("tsh", p)] = {"op": "share", "a": _key("tp", p), "b": "to_t", "fmt": "pct"}
    use = {p: sum(FN.number(r.get("value")) or 0.0 for r in cells[p]) / t_to for p in drawn}
    top, second = sorted(drawn, key=lambda p: (-use[p], p))[:2]
    uses_all, use_all = list(drawn), dict(use)   # every use above 0 before the merge (the kinds section ranks each of them)
    # a uses bar of more than BAR_PARTS parts: the smallest merge into the residual (the sources' own, when theirs merged too)
    drawn, merged = merge_smallest(to, drawn, use, top)
    if merged: cells[REST] = q.part_rows(q.to_table, q.to_fixed, to, c, REST)
    f = {"to_t": f["to_t"]}
    for p in drawn:
        f[_key("tp", p)] = {"table": q.to_table, "filter": {**q.to_fixed, q.by: c, to.dim: dict(to.groups)[p]}, "time": q.year, "fmt": q.fmts["value"]}
        f[_key("tsh", p)] = {"op": "share", "a": _key("tp", p), "b": "to_t", "fmt": "pct"}
    # the uses' bar alone, its accent the largest use (the use the head names); every part it lists it draws, so it declares no empty
    bars = [{"code": "use", "label": FN.SW(q.FN.WD.WORDS["story.parts.to"]), "total": tot_rows[0]["src"] if to.total else [r["src"] for r in tot_rows],
             "cells": {p: [r["src"] for r in cells[p]] for p in drawn}, "share_text": {p: f"fact:{_key('tsh', p)}" for p in drawn}}]
    if merged: use[REST] = sum(FN.number(r.get("value")) or 0.0 for r in cells[REST]) / t_to
    parts = part_order(top, drawn, use)
    # the head names the uses' own whole (q.to_item), never the level block's item: the two bars split two wholes
    data = {**item_head(q, q.to_item), "bar_kind": "place", "part_kind": to.kind,
            "parts": parts, "bars": bars, **rest_data(q, merged)}
    so = None   # the two largest uses' shares added (A1, 11-28: a consequence before a bare multiple), else the largest as a multiple of the second
    named = [p for p in sorted(drawn, key=lambda p: (-use[p], p)) if p != REST]
    so_at = []   # the uses the "so what" names (the set-piece sankey's note points at their nodes)
    if len(named) >= 3 and pct_printed(use[named[0]]) > 50:   # (11-28) the largest use alone takes more than all the other uses together
        so, so_at = T("story.parts.so_flow_major", a=named[0], sa=_key("tsh", named[0])), [named[0]]
    elif len(named) >= 3:
        f["so_flow_k"] = {"op": "plus", "a": _key("tsh", named[0]), "b": _key("tsh", named[1]), "fmt": "pct"}
        shares_add({**q.facts(), **f}, "so_flow_k", to.dim)
        so, rounded = sum_note(q, f, "so_flow_k", named[0], named[1], use[named[0]], use[named[1]], sum_word(q, "flow", use[named[0]], use[named[1]], use[named[2]]), to.dim, named[2], _key("tsh", named[2]))
        so_at = [named[0], named[1]]
        if rounded: data["lines"] = [*(data.get("lines") or []), rounded]
    elif times_says(q, use[top], use[second]):
        f["so_flow_k"] = {"op": "times", "a": _key("tsh", top), "b": _key("tsh", second), "fmt": q.fmts["times"]}
        so, so_at = T("story.parts.so_flow", a=top, b=second, k="so_flow_k"), [top, second]
    # the analysis paragraph: the largest and the smallest named use's shares of the uses' whole, then the largest use's amount within it
    an = []
    if len(named) >= 2:
        least_drawn = not any(use.get(p, float("inf")) < use[named[-1]] for p in drawn if p != named[-1])   # as the whole's: else the second
        b = named[-1] if least_drawn else named[1]
        an = (T("story.an.parts.flow_ends" if least_drawn else "story.an.parts.flow_top2", a=named[0], b=b, sa=_key("tsh", named[0]), sb=_key("tsh", b))
              + T("story.an.parts.flow_amount", a=named[0], t="to_t", va=_key("tp", named[0])))
    return {"id": "flow", "layer": "stacked100", "analysis": an,
            "title": T("story.parts.flow_title", c=c, a=top, s=_key("tsh", top)), "so": so, "text": T("story.parts.flow_text"),
            "facts": f, "data": data, "style": {"stacked100": {"highlight": top, "values": "in_bar"}}, "to_kind": to.kind, "so_at": so_at if so else [],
            "uses": {"all": uses_all, "share": use_all, "cells": cells, "groups": dict(to.groups)}}, None


# The set-piece of one place's sources over its uses (findings.SETPIECE flow, 11-29): the flow section's uses drawn as a sankey across the
# page, each band the rows of one source part (the level bar's parts) into one use, in place of the uses' 100% bar. It stands only where
# every row of the uses the flow section reads holds a source code of one of the level's parts (the bands then add up to each use's own
# value fact and to each source's), with two sources and two uses above 0 at least; a side of more than BAR_PARTS nodes merges its
# smallest into the sankey's other node (the bars' rule, the uses' residual as the flow bar merged them). Else no set-piece: the uses'
# 100% bar as before. Red is the headline's part, as on the bars (story.accent_only): the sankey highlights it where it is a source node.
def flow_sankey(q, fl):
    """({"data", "facts", "style"}, None) of the set-piece sankey over the flow section `fl`, or (None, why)."""
    FN = q.FN
    c, to, dim = q.members[0], q.to, q.parts.dim
    part_of = {x: p for p, ins in q.parts.groups if p != REST for x in ins}
    held = q.to_fixed.get(dim)
    held = set(held) if isinstance(held, list) else {held} if isinstance(held, str) else None   # the source codes the uses' rows are held to
    uses = [u for u in fl["uses"]["all"]]
    flows, by_src, by_use = [], {}, {}
    for u in uses:
        for r in fl["uses"]["cells"][u]:
            x = (r.get("dims") or {}).get(dim)
            if x not in part_of: return None, f"a row of the use {u} holds the {dim} code {x}, which no source part holds"
            v = FN.number(r.get("value")) or 0.0
            if v < 0: return None, f"the row {r['src']} is below 0 (a band is an amount)"
            if v == 0: continue   # a row of 0 adds nothing to its band (the node's value fact sums it all the same); no band of 0 is handed
            flows.append({"source": part_of[x], "target": u, "value": r["src"]})
            by_src[part_of[x]] = by_src.get(part_of[x], 0.0) + v; by_use[u] = by_use.get(u, 0.0) + v
    srcs = [p for p, v in by_src.items() if v > 0]; tgts = [u for u, v in by_use.items() if v > 0]
    if len(srcs) < 2 or len(tgts) < 2: return None, "fewer than two sources or two uses hold a value above 0"
    use_in = sorted({x for u in uses for x in fl["uses"]["groups"][u]})
    f, data = {}, {"title": item_head(q, q.to_item)["title"], "unit": (leaf_segs(q.FN.T("story.parts.unit_basis", b=q.to_item[1]), q) + q.base.unit) if q.to_item and q.item else q.base.unit,   # (12-04) the sankey's numbers are on the uses' basis: its unit line names it (the uses' whole, q.to_item) beside them
               "source_kind": q.parts.kind, "target_kind": to.kind,
                   "flows": flows, "node_text": {}}
    def ins(p):   # the source codes of part p the uses' rows are held to
        return [x for x in dict(q.parts.groups)[p] if held is None or x in held]
    fsrc = lambda p_list: {"table": q.to_table, "filter": {**q.to_fixed, q.by: c, to.dim: use_in, dim: [x for p in p_list for x in ins(p)]},
                           "time": q.year, "fmt": q.fmts["value"]}
    kept_s = sorted(srcs, key=lambda p: (-by_src[p], p))
    small_s = kept_s[BAR_PARTS - 1:] if len(kept_s) > BAR_PARTS else []
    for p in kept_s:
        if p not in small_s: f[_key("fs", p)] = fsrc([p]); data["node_text"][p] = f"fact:{_key('fs', p)}"
    rest_word = lambda merged: leaf_segs(FN.T("story.parts.rest", p=merged[0]), q)
    # the line under the picture that lists a merged node's members opens on that node's own label ("Commercial and public services etc. include:"), never on a word
    # of its own: "Other includes:" read as the other column's node "Other" (q2: a source part named so)
    head = lambda merged: rest_word(merged) + FN.SW(FN.WD.WORDS["story.parts.rest_head"])
    if small_s:
        f[_key("fs", REST)] = fsrc(small_s)
        data["other_source"] = {"name": rest_word(small_s), "members": small_s, "value_text": f"fact:{_key('fs', REST)}", "members_head": head(small_s)}
    bar = [p for p in fl["data"]["parts"] if p != REST]   # the uses the flow bar keeps; the rest merged into its residual (its tp__rest fact)
    small_t = [u for u in sorted(tgts, key=lambda u: (-by_use[u], u)) if u not in bar]
    for u in tgts:
        if u in small_t: continue
        if _key("tp", u) not in fl["facts"]: return None, f"the use {u} has no value fact of the flow section"
        data["node_text"][u] = f"fact:{_key('tp', u)}"
    if len(small_t) == 1: return None, f"one use ({small_t[0]}) merged alone"
    # the flow section's "so what" is the sankey's own note (compose hands it as the leaf's line.note line), at the nodes of the uses it names
    at = [u for u in fl.get("so_at") or [] if u in data["node_text"]]
    if at: data["note_at"] = at
    if small_t:
        if _key("tp", REST) not in fl["facts"]: return None, "the merged uses have no value fact of the flow section"
        data["other_target"] = {"name": rest_word(small_t), "members": small_t, "value_text": f"fact:{_key('tp', REST)}", "members_head": head(small_t)}
    # each band between two drawn nodes says its share of its source (q2 1129: unlabelled ribbons read as flows of nothing in particular):
    # the band's value (its source part's codes into its use's) over the source node's value fact, a share the sankey prints at the
    # band's destination end where the band is thick enough there (its flow_share); only the share prints, never the band's amount
    # a catch-all source part (GENERIC: its name reads "other") labels its bands as the other sources', not "of other" (q2 1129)
    rest_src = [p for p in kept_s if p in GENERIC and p not in small_s]
    if rest_src: data["rest_source"] = rest_src
    data["flow_share"] = {}
    for p, u in sorted({(x["source"], x["target"]) for x in flows}):
        if p in small_s or u in small_t: continue
        f[_key("fb", p, u)] = {"table": q.to_table, "filter": {**q.to_fixed, q.by: c, to.dim: list(fl["uses"]["groups"][u]), dim: ins(p)},
                               "time": q.year, "fmt": q.fmts["value"]}
        f[_key("fbs", p, u)] = {"op": "share", "a": _key("fb", p, u), "b": _key("fs", p), "fmt": "pct"}
        data["flow_share"][f"{p}>{u}"] = f"fact:{_key('fbs', p, u)}"
    # the uses bar's rounding line (sum_note: the two largest uses' whole percents do not add up to their sum's) rides on the bar's lines,
    # which the set-piece does not draw: the sankey prints it once under its picture (q2 1129: 30% + 28% beside "total share 57%", no word why)
    rounded = leaf_segs(FN.T("story.parts.rounded"), q)
    if rounded in (fl["data"].get("lines") or []): data["footnote"] = rounded
    hl = q.title_part if q.title_part in srcs and q.title_part not in small_s else ""
    style = {"sankey": {"height": FN.SETPIECE_SANKEY_H, "width": FN.SETPIECE_W, "finding": "none", "highlight": hl}}
    return {"data": data, "facts": f, "style": style}, None


# The change section draws a member only where its move shows: a change of at least MOVE_MIN of the dots' scale (its span, top less
# base, the scale change_dots draws over every member's two values: findings.nice_range, the values' own range out to whole steps, not
# from 0). The column's dots plot about 460 px of their 960 px picture and draw two dots closer than 12 px (COLUMN_RING) as one ring,
# "hardly changed": 2.6% of the span. The rows kept span no more than every member's, so none of them rings. A member that moves less is
# left out of the picture and counted with the others under it, their pooled change a fact (a ranked chart of the largest movers, as
# SCMP's ranked charts show the leading few, never every row); the largest movers ROWS_MIN at least (the leaf's minimum).
MOVE_MIN = 0.03
ROWS_MIN = 4
TREND_YEARS = 5       # years in a row (every member's total row held, the last the page's year) the trend section needs
SM_CELLS = (4, 6)    # cells small_multiples draws (its CELLS_MIN, its max_cells default 6): fewer members than the first are lines of their own


def run_to(years, last):
    """The years of `years` in a row that end at `last`."""
    out = [last]
    while str(int(out[0]) - 1) in years: out.insert(0, str(int(out[0]) - 1))
    return out


def trend(q, named=None):
    """The trend section: the members' total over the years in a row that end at the page's year. One member, or fewer than SM_CELLS[0],
    each a line of the line leaf over an axis of the highest drawn value's ticks; more, one small chart a member (small_multiples, the
    largest SM_CELLS[1] by the last total). Its facts sum the members' total rows at each end (the pooled whole, one whole a year), the
    whole's highest and lowest year (layer 1's peak and low over the same rows); `named` the member the page's change section names as the one
    that moved most (movers), whose move this analysis then does not say again. (section, None) or (None, why)."""
    FN, T = q.FN, q.FN.T
    ys = run_to(q.years, q.year)
    if len(ys) < TREND_YEARS: return None, f"fewer than {TREND_YEARS} years in a row hold every member's total row"
    y0, y1 = ys[0], ys[-1]
    many = len(q.members) > 1
    at = lambda c, y: FN.number(q.tot_rows[y][c].get("value"))
    if any(at(c, y) is None or at(c, y) < 0 for c in q.members for y in ys): return None, "a total row holds no value of 0 or more"
    whole = {y: sum(at(c, y) for c in q.members) for y in ys}
    if whole[y1] == whole[y0]: return None, "the whole is the same at the two ends"
    up = whole[y1] > whole[y0]
    vf, df = q.fmts["value"], q.base.change
    filt = {**q.fixed, q.by: list(q.members) if many else q.members[0], q.parts.dim: q.parts.total}
    k1 = "pool_t" if many else _key("tot", q.members[0])
    f = {"tr_0": {"table": q.table, "filter": filt, "time": y0, "fmt": vf},
         "tr_pk": {"op": "peak", "table": q.table, "filter": filt, "from": y0, "to": y1, "fmt": vf},
         "tr_lo": {"op": "low", "table": q.table, "filter": filt, "from": y0, "to": y1, "fmt": vf},
         "tr_d": {"op": "minus", "a": k1 if up else "tr_0", "b": "tr_0" if up else k1, "fmt": df},
         "tr_pc": {"op": "share", "a": "tr_d", "b": "tr_0", "fmt": "pct"}}
    pk = max(ys, key=lambda y: (whole[y], -int(y)))   # the first year that holds the most (layer 1's peak), the first that holds the least (low)
    lo = min(ys, key=lambda y: (whole[y], int(y)))
    way = "up" if up else "down"
    if many: title = T("story.parts.trend_title_" + way, y0="tr_0", y1=k1, n="parts_n", a="tr_0", b=k1)
    else: title = T("story.parts.trend_title_one_" + way, y0="tr_0", y1=k1, c=q.members[0], a="tr_0", b=k1)
    # the highest and the lowest year's totals as value facts too (a share's whole is a value fact of the rows; the years printed are the
    # peak's and the low's, which layer 1 finds over the rows)
    f["tr_pkv"], f["tr_lov"] = {"table": q.table, "filter": filt, "time": pk, "fmt": vf}, {"table": q.table, "filter": filt, "time": lo, "fmt": vf}
    so, said_turn = None, None
    # (11-29, a judge read "the lowest year is N% of the highest" as a number restated) the chart's note says what the headline's two ends
    # hide: a turn, the year the whole stood furthest against its own way (the lowest year of a fall, the highest of a rise, inside the
    # run) and how far the last year moved back from it (the word for "yet", a minus of two value facts); else, where the ends are the extremes, the
    # largest one-year step the whole's way against the year before (a minus) and its share of the headline's change (a share of two
    # minus facts, under 100% as printed); else, the chart's only note kept, the old share of the lowest year over the highest
    turn = lo if not up else pk
    if turn not in (y0, y1) and FN.printed(q.base, abs(whole[y1] - whole[turn]), df) != 0:
        ref = "tr_lov" if turn == lo else "tr_pkv"
        f["so_trend_d"] = {"op": "minus", "a": k1 if not up else ref, "b": ref if not up else k1, "fmt": df}
        so, said_turn = T("story.parts.so_trend_turn_" + way, t="tr_lo" if turn == lo else "tr_pk", y1=k1, d="so_trend_d"), turn
    else:
        steps = [(ys[i - 1], ys[i]) for i in range(1, len(ys)) if (whole[ys[i]] - whole[ys[i - 1]]) * (1 if up else -1) > 0]
        big = max(steps, key=lambda s: (abs(whole[s[1]] - whole[s[0]]), s[1]), default=None)
        if big and len(ys) > 2:
            d, total = abs(whole[big[1]] - whole[big[0]]), abs(whole[y1] - whole[y0])
            if d < total and FN.printed(q.base, d, df) != 0 and 0 < round(100 * d / total) < 100:
                f["tr_s0"] = {"table": q.table, "filter": filt, "time": big[0], "fmt": vf}
                f["tr_s1"] = {"table": q.table, "filter": filt, "time": big[1], "fmt": vf}
                f["so_trend_d"] = {"op": "minus", "a": "tr_s1" if up else "tr_s0", "b": "tr_s0" if up else "tr_s1", "fmt": df}
                f["so_trend_s"] = {"op": "share", "a": "so_trend_d", "b": "tr_d", "fmt": "pct"}
                so = T("story.parts.so_trend_step_" + way, t="tr_s1", d="so_trend_d", s="so_trend_s")
    if so is None and pk != lo:   # the chart's one note stays (an extreme: the page's annotation rule): the lowest year as a share of the highest
        f["so_trend_k"] = {"op": "share", "a": "tr_lov", "b": "tr_pkv", "fmt": "pct"}
        so = T("story.parts.so_trend", lo="tr_lo", pk="tr_pk", k="so_trend_k")
    head = item_head(q, q.item)["title"]
    layer_text = "story.parts.trend_text" if len(q.members) < SM_CELLS[0] else "story.parts.trend_text_sm"
    if len(q.members) < SM_CELLS[0]:   # lines: the axis runs to the highest value drawn (one member's peak: its own fact, with ticks)
        top = max(q.members, key=lambda c: (max(at(c, y) for y in ys), c))
        f["tr_ax"] = {"op": "peak", "table": q.table, "filter": {**q.fixed, q.by: top, q.parts.dim: q.parts.total}, "from": y0, "to": y1, "fmt": vf, "axis": True}
        tk = FN.ticks(max(at(top, y) for y in ys), q.defs.get(vf, {}))
        layer = "line"
        data = {"title": head, "unit": q.base.unit, "series_kind": "place",
                "series": [{"code": c, "points": [q.tot_rows[y][c]["src"] for y in ys], "end_text": FN.lab(q.base, {}, _key("tot", c))} for c in q.members],
                "axis": {"ticks": [f"fact:tr_ax.tick{i}" for i in range(1, len(tk) + 1)], "scale": float(q.defs.get(vf, {}).get("scale", 1))},
                "periods": [f"period:{q.table}:{y}" for y in ys]}
        # every year's point marked (a yearly series of SM_CELLS[1] points or fewer): the reader reads each year, not only the two ends
        style = {"line": {"marker_all": max(len(ys) + 1, 6), **({"highlight": max(q.members, key=lambda c: (at(c, y1), c))} if many else {})}}
    else:   # one small chart a member, the largest by the last total; the accent the member that moved most the whole's way
        drawn = sorted(q.members, key=lambda c: (-at(c, y1), c))[:SM_CELLS[1]]
        layer = "small_multiples"
        data = {"title": head, "unit": q.base.unit, "name_kind": "place",
                "cells": [{"code": c, "points": [q.tot_rows[y][c]["src"] for y in ys], "last_text": FN.lab(q.base, {}, _key("tot", c))} for c in drawn],
                "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"], "footnote": FN.ST("story.sm.foot")}
        style = {}
        # a cell that would draw flat on the shared scale (a few members many times the rest): every cell as its index (first year = 100)
        if FN.sm_index(f, data, {c: [at(c, y) for y in ys] for c in drawn}, lambda c: _key("tot", c), lambda c: _key("tr0", c),
                       lambda c: {"table": q.table, "filter": {**q.fixed, q.by: c, q.parts.dim: q.parts.total}, "time": y0, "fmt": vf}, df):
            layer_text = "story.parts.trend_text_sm_ix"
    # the analysis paragraph: the whole's change between the two ends (its size and its share of the first end), its highest and lowest
    # year; with members, the member that moved most the whole's way, by how much and its own rise or fall over its first end
    an = T("story.an.parts.trend_" + way, d="tr_d", pc="tr_pc")
    ends_said = {pk, lo} == {y0, y1}   # the highest and the lowest year are the two ends the headline prints: said again only for want of another
    more = []
    if many:
        sign = 1 if up else -1
        hi = max(q.members, key=lambda c: (sign * (at(c, y1) - at(c, y0)), c))
        dh = sign * (at(hi, y1) - at(hi, y0))
        if 0 < dh and at(hi, y0) > 0 and hi != named:   # it moved the whole's way (and the change section does not name it)
            f["tr_h0"] = {"table": q.table, "filter": {**q.fixed, q.by: hi, q.parts.dim: q.parts.total}, "time": y0, "fmt": vf}
            h1 = _key("tot", hi)
            f["tr_hd"] = {"op": "minus", "a": h1 if up else "tr_h0", "b": "tr_h0" if up else h1, "fmt": df}
            f["tr_hs"] = {"op": "share", "a": "tr_hd", "b": "tr_h0", "fmt": "pct"}   # its own change over its first end (a share of a value fact)
            more += T("story.an.parts.trend_mover_" + way, hi=hi, hd="tr_hd", hs="tr_hs")
            if layer == "small_multiples" and hi in drawn: data["accent"] = [hi]
    if not many:   # one member: the last year beside the highest year (or, the last the highest, beside the lowest)
        far = pk if pk != y1 else lo
        if far != y1 and not (ends_said and far == y0) and far != said_turn:   # the last year beside the first is the headline's own change; the turn the note says, said once
            ref = "tr_pkv" if far == pk else "tr_lov"
            f["tr_gp"] = {"op": "minus", "a": ref if far == pk else k1, "b": k1 if far == pk else ref, "fmt": df}
            f["tr_gq"] = {"op": "share", "a": "tr_gp", "b": ref, "fmt": "pct"}
            more += T("story.an.parts.trend_off_peak" if far == pk else "story.an.parts.trend_at_peak", pk="tr_pk", lo="tr_lo", y1=k1, gp="tr_gp", gq="tr_gq")
    if not ends_said or not more: an += T("story.an.parts.trend_ends", pk="tr_pk", lo="tr_lo")
    an += more
    return {"id": "trend", "layer": layer, "title": title, "so": so, "text": T(layer_text),
            "analysis": an, "facts": f, "data": data, "style": style}, None


def totals_series(q):
    """The members' totals as a series request reads them (findings.py's own Req, q.base: the main at its held codes, the parts'
    total code among them), narrowed to the page's members (those whose parts add up), or None when the main holds no total code
    (each year would then hold a part's row as well as the total's)."""
    import copy
    if q.base.fixed.get(q.parts.dim) != q.parts.total: return None
    s = copy.copy(q.base)
    s.panel = {c: v for c, v in q.base.panel.items() if c in q.members}
    s.illus, s.dots_max = {}, q.FN.COLUMN_DOTS   # every member a row of the dots, as the series' single column draws them
    return s


def movers(q):
    """The change section, a series angle over the members' totals (findings.py angle_movers on totals_series: every member's total at
    the first and the last year they share as two dots on a row, from the largest rise to the largest fall, the largest mover's and
    the far end's notes), with the composition page's own words. So what, always a share of one change over another: the largest
    mover's change as a share of the members' pooled change (it moved the pooled total's way and no more than it), else, where the other
    members together moved the other way, the smaller of its change and theirs as a share of the larger, which it offsets; with no
    pooled change that prints, its change beside the members' mean change. Analysis: its place among the members at the two ends, then
    its change over its own first end beside the pooled total's over its own (else its last total over its first beside the members'
    simple mean's, each multiple above 1). (section, None) or (None, why)."""
    FN, T = q.FN, q.FN.T
    s = totals_series(q)
    if s is None: return None, "the main holds no total code of the parts"
    c, why = FN.angle_movers(s)
    if c is None: return None, why
    y0, y1 = FN.common_ends(s)
    big = c["about"][0]
    members = sorted(s.panel)
    at = lambda m, y: s.panel[m][y][0]
    k0, k1 = f"mv_a_{big.lower()}", f"mv_b_{big.lower()}"
    f = dict(c["facts"])
    cb = at(big, y1) - at(big, y0)
    bway = "up" if cb > 0 else "down"
    size = "mv_dbig" if cb > 0 else "mv_dsz"
    if cb < 0: f[size] = {"op": "minus", "a": k0, "b": k1, "fmt": s.change}
    pool = {y: sum(at(m, y) for m in members) for y in (y0, y1)}
    w = pool[y1] - pool[y0]
    m0, m1 = pool[y0] / len(members), pool[y1] / len(members)
    so = None
    # the members' pooled total at the two ends and its change (value facts of the members' total rows summed at each end, its size the
    # larger less the smaller): the whole the largest mover's change is set against
    pooled = w != 0 and FN.printed(s, abs(w), s.change) != 0
    if pooled:
        f["mv_p0"] = {"table": s.table, "filter": {**s.fixed, s.by: members}, "time": y0, "fmt": s.fmts["value"]}
        f["mv_p1"] = {"table": s.table, "filter": {**s.fixed, s.by: members}, "time": y1, "fmt": s.fmts["value"]}
        f["mv_pd"] = {"op": "minus", "a": "mv_p1" if w > 0 else "mv_p0", "b": "mv_p0" if w > 0 else "mv_p1", "fmt": s.change}
    same = pooled and (w > 0) == (cb > 0)
    rest = [m for m in members if m != big]
    rw = sum(at(m, y1) - at(m, y0) for m in rest)   # the other members' pooled change: w less the largest mover's
    if same and abs(cb) <= abs(w):   # one member's change as a share of the members' pooled change the same way (one whole: the pooled change)
        f["so_mv_s"] = {"op": "share", "a": size, "b": "mv_pd", "fmt": "pct"}
        so = T("story.parts.so_mv_" + bway, c=big, n="parts_n", s="so_mv_s")
    elif pooled and rw != 0 and FN.printed(s, abs(rw), s.change) != 0:
        # the others moved the other way together: the smaller of the two changes as a share of the larger, which it offsets (the members'
        # pooled change went the larger one's way); the others' pooled ends are value facts of their total rows summed, their count layer 1's
        f["mv_r0"] = {"table": s.table, "filter": {**s.fixed, s.by: rest}, "time": y0, "fmt": s.fmts["value"]}
        f["mv_r1"] = {"table": s.table, "filter": {**s.fixed, s.by: rest}, "time": y1, "fmt": s.fmts["value"]}
        f["mv_rd"] = {"op": "minus", "a": "mv_r1" if rw > 0 else "mv_r0", "b": "mv_r0" if rw > 0 else "mv_r1", "fmt": s.change}
        f["mv_rn"] = {"op": "n", "table": s.table, "filter": {**s.fixed, s.by: rest}, "by": s.by, "time": y1, "fmt": "n"}
        if same:   # it moved more than the whole: the others' change the other way offsets a share of its own
            f["so_mv_s"] = {"op": "share", "a": "mv_rd", "b": size, "fmt": "pct"}
            so = T("story.parts.so_mv_over_" + bway, c=big, r="mv_rn", s="so_mv_s")
        else:      # it moved against the whole: its change offsets a share of the others'
            f["so_mv_s"] = {"op": "share", "a": size, "b": "mv_rd", "fmt": "pct"}
            so = T("story.parts.so_mv_opp_" + bway, c=big, r="mv_rn", s="so_mv_s")
    elif len(members) >= FN.MEAN_MIN and FN.printed(s, abs(m1 - m0), s.change) != 0:   # no pooled change prints: beside the members' mean change
        f["mv_m0"], f["mv_m1"] = s.mean(members, y0), s.mean(members, y1)
        f["mv_md"] = {"op": "minus", "a": "mv_m1" if m1 > m0 else "mv_m0", "b": "mv_m0" if m1 > m0 else "mv_m1", "fmt": s.change}
        so = T(f"story.column.so.mv_{'vs' if (m1 > m0) == (cb > 0) else 'opp'}_{bway}", c=big, d=size, m="mv_md")
    # the line's second sentence (G1, 11-28): the far end of the change order and how far it moved (the dots' own mv_do fact), as the
    # single-column story's movers line says it
    other = c["about"][1]
    co = at(other, y1) - at(other, y0)
    if so and "mv_do" in f and other != big and co != 0:
        so = so + T(f"story.column.so2.mv_{FN.FAR_END[(cb > 0, co > 0)]}", c=other, d="mv_do")
    # the analysis paragraph: its places at the two ends (layer 1's position over the members' total rows), then how far it moved against
    # its own first end beside how far the members' pooled total moved against its own (two shares, the same way), else its last total over
    # its first beside the members' simple mean's (each the larger over the smaller, both above 1)
    pos = lambda y: {"op": "position", "table": s.table, "filter": {**s.fixed, s.by: members}, "by": s.by, "code": big, "time": y, "fmt": "n"}
    r0, r1 = (1 + sum(1 for m in members if at(m, y) > at(big, y)) for y in (y0, y1))
    if r0 == r1:
        f["an_mv_p1"] = pos(y1)
        an = T("story.an.mv.rank_same", c=big, y0=k0, y1=k1, p1="an_mv_p1", all="parts_n")
    else:
        f["an_mv_p0"], f["an_mv_p1"] = pos(y0), pos(y1)
        an = T("story.an.mv.rank", c=big, y0=k0, y1=k1, p0="an_mv_p0", p1="an_mv_p1", all="parts_n")
    up = cb > 0
    va, vb, wa, wb = (at(big, y1), at(big, y0), m1, m0) if up else (at(big, y0), at(big, y1), m0, m1)
    if pooled and at(big, y0) > 0 and pool[y0] > 0:   # each change over its own first end: the member's beside the members' pooled total's
        f["an_mv_pc"] = {"op": "share", "a": size, "b": k0, "fmt": "pct"}
        f["an_mv_wpc"] = {"op": "share", "a": "mv_pd", "b": "mv_p0", "fmt": "pct"}
        an += T(f"story.an.parts.mv_pc_{'' if same else 'opp_'}{bway}", c=big, p="an_mv_pc", n="parts_n", w="an_mv_wpc")
    elif FN.plain_times(s, va, vb) and FN.plain_times(s, wa, wb):
        f.setdefault("mv_m0", s.mean(members, y0)); f.setdefault("mv_m1", s.mean(members, y1))
        f["an_mv_k"] = {"op": "times", "a": k1 if up else k0, "b": k0 if up else k1, "fmt": s.fmts["times"]}
        f["an_mv_km"] = {"op": "times", "a": "mv_m1" if up else "mv_m0", "b": "mv_m0" if up else "mv_m1", "fmt": s.fmts["times"]}
        an += T("story.an.mv.x_" + bway, c=big, y0=k0, y1=k1, k="an_mv_k", km="an_mv_km")
    rest_cmp = []   # the rest line's quantity relation where it states a multiple (wbkit.cmp_mark): set by rest_note
    def rest_note(shown):   # the members no row draws, counted under the picture with their pooled change (an n fact, two value facts' difference)
        out = [m for m in members if m not in shown]
        if not out: return None
        ow = sum(at(m, y1) - at(m, y0) for m in out)
        f["mv_on"] = {"op": "n", "table": s.table, "filter": {**s.fixed, s.by: out}, "by": s.by, "time": y1, "fmt": "n"}
        if FN.printed(s, abs(ow), s.change) == 0: return FN.ST("story.parts.mv_rest", k="mv_on")
        f["mv_o0"] = {"table": s.table, "filter": {**s.fixed, s.by: out}, "time": y0, "fmt": s.fmts["value"]}
        f["mv_o1"] = {"table": s.table, "filter": {**s.fixed, s.by: out}, "time": y1, "fmt": s.fmts["value"]}
        f["mv_od"] = {"op": "minus", "a": "mv_o1" if ow > 0 else "mv_o0", "b": "mv_o0" if ow > 0 else "mv_o1", "fmt": s.change}
        # (11-28) where the members left out moved together against the largest mover, the words say so ("_opp": the same two facts)
        stem = "story.parts.mv_rest_" + ("up" if ow > 0 else "down") + ("_opp" if ow * cb < 0 else "")
        # (11-29, a judge read "the rest, N members, fell X together" as saying what, not why) their change against the whole or the subject:
        # where they moved the pooled change's way and the largest mover's, and no more than the pooled change, their share of it (a share of
        # two minus facts); else (as where they moved against the largest mover) the larger of their change and the largest mover's as a
        # multiple of the smaller, a plain ratio printing at most FN.TIMES_CAP; a comparison the section's headline, line or analysis prints
        # is not said again; else the old words
        said = {FN.basis(f, [k]) for parts in (title, so or [], an) for kind, k in parts if kind == "f" and (f.get(k) or {}).get("op") in ("times", "share")}
        def take(name, spec):
            if FN.basis({**f, name: spec}, [name]) in said: return False
            f[name] = spec; return True
        sh = abs(ow) / abs(w) if pooled else 0.0
        if (pooled and ow * w > 0 and ow * cb > 0 and 0 < pct_printed(sh) < 100
                and take("mv_os", {"op": "share", "a": "mv_od", "b": "mv_pd", "fmt": "pct"})):
            return FN.ST(stem + "_share", k="mv_on", d="mv_od", s="mv_os")
        if FN.plain_times(s, abs(ow), abs(cb)) and FN.capped(s, abs(ow), abs(cb)) and take("mv_ox", {"op": "times", "a": "mv_od", "b": size, "fmt": s.fmts["times"]}):
            rest_cmp.append({"rel": "times", "a": "fact:mv_od", "b": f"fact:{size}"})
            return FN.ST(stem + "_xbig", k="mv_on", d="mv_od", c=big, t="mv_ox")
        if FN.plain_times(s, abs(cb), abs(ow)) and FN.capped(s, abs(cb), abs(ow)) and take("mv_ox", {"op": "times", "a": size, "b": "mv_od", "fmt": s.fmts["times"]}):
            rest_cmp.append({"rel": "times", "a": f"fact:{size}", "b": "fact:mv_od"})
            return FN.ST(stem + "_xsmall", k="mv_on", d="mv_od", c=big, t="mv_ox")
        return FN.ST(stem, k="mv_on", d="mv_od")
    title = T("story.parts.mv_title_" + bway, y0=k0, y1=k1, big=big, a=k0, b=k1)
    head = item_head(q, q.item)["title"]   # the totals' own head, as the trend's: the whole the parts split, not the composition's measure words
    sp, _ = FN.angle_spread(s)
    if sp:
        # the change as diverging bars (winners_losers, its rows' cells given): the series angle's columns of the members that rose and fell most (findings
        # angle_spread, its rows ROWS_MAX a column), each row's before and after value, its change (a minus fact) and its two cells; the falling
        # column left of the zero, the rising one right, every bar from 0, its length the change; the accent the largest mover's column
        d_ = sp["data"]
        rows = {side: [{**r, "a_cell": s.panel[r["label"][0]["name"]][y0][1], "b_cell": s.panel[r["label"][0]["name"]][y1][1]} for r in d_[side]["rows"]]
                for side in ("up", "down")}
        shown = [r["label"][0]["name"] for side in ("up", "down") for r in rows[side]]
        keys = {"y0", "y1"} | {f"{p}_{m.lower()}" for m in shown for p in ("a", "b", "d")}
        f.update({k: v for k, v in sp["facts"].items() if k in keys})
        data = {"title": head, "up": {**d_["up"], "rows": rows["up"]}, "down": {**d_["down"], "rows": rows["down"]}, "footnote": d_["footnote"]}
        note = rest_note(shown)
        if note: data["lines"] = [note]
        if note and rest_cmp: data["lines_cmp"] = rest_cmp[-1:]
        layer, style = "winners_losers", {"winners_losers": {"accent": bway}}
    else:
        # one way only (every member rose, or every member fell: a column of the bars would be empty): the dots, the rows whose move shows
        # (MOVE_MIN of the dots' span), the largest first, ROWS_MIN at least
        data = {k: v for k, v in c["data"].items() if k != "footnote"}   # the column's dots print no footnote (findings COLUMN_NO_FOOT): the text says how to read them
        base, top = FN.nice_range(*(f_(at(m, y) for m in members for y in (y0, y1)) for f_ in (min, max)))
        by_size = sorted(members, key=lambda m: (-abs(at(m, y1) - at(m, y0)), m))
        kept = [m for i, m in enumerate(by_size) if i < ROWS_MIN or abs(at(m, y1) - at(m, y0)) >= MOVE_MIN * (top - base)]
        note = rest_note(kept)
        if note:
            data["rows"] = [r for r in data["rows"] if r["code"] in kept]
            data["accent"] = [x for x in data.get("accent") or [] if x in kept]
            data["end_notes"] = [n for n in data.get("end_notes") or [] if n["code"] in kept]   # the far end's note goes with its row (big is kept)
            data["omit"] = note
            if rest_cmp: data["omit_cmp"] = rest_cmp[-1]
        data["title"] = head
        layer, style = "change_dots", {"change_dots": {"legend_example": "on", "end_notes": "on", "ring_when_close": FN.COLUMN_RING, "highlight_one": "auto", **FN.COLUMN_DOTS_STYLE}}
    return {"id": "movers", "layer": layer, "title": title,
            "so": so, "text": T("story.parts.mv_text" + ("_bars" if layer == "winners_losers" else ""), y0=k0, y1=k1), "analysis": an, "facts": f, "data": data,
            "style": style, "big": big}, None


def kinds(q, fl=None):
    """The kinds section: the categories ranked by their amount at the page's year (rankbar, one bar a category, its amount printed at
    the bar and its share of the whole in the share column): one member with a flow section `fl`, its uses (every use above 0, none
    merged); else the parts (every part above 0 before the residual's merge), pooled over the members or one member's own. A bar is
    the sum of its category's rows (geometry only); every printed number is a value or share fact of the same rows."""
    FN, T = q.FN, q.FN.T
    many = len(q.members) > 1
    c = q.members[0]
    f, have = {}, q.facts()
    if fl is not None and not many:   # the uses: every use's amount and share of the uses' whole (the flow's facts; a merged use's too)
        u = fl["uses"]
        items, size, kind, whole = list(u["all"]), u["share"], q.to.kind, "to_t"
        vkey, skey = (lambda p: _key("tp", p)), (lambda p: _key("tsh", p))
        srcs = lambda p: [r["src"] for r in u["cells"][p]]
        for p in items:
            if vkey(p) not in fl["facts"]:
                f[vkey(p)] = {"table": q.to_table, "filter": {**q.to_fixed, q.by: c, q.to.dim: u["groups"][p]}, "time": q.year, "fmt": q.fmts["value"]}
                f[skey(p)] = {"op": "share", "a": vkey(p), "b": "to_t", "fmt": "pct"}
        have = {**have, **fl["facts"]}
        head = item_head(q, q.to_item)["title"]
    else:   # the parts: the pooled amounts (or the one member's) and shares of the one whole the level bar splits
        items, kind = list(q.drawn_all), q.parts.kind
        groups = dict(q.parts.groups)
        if many:
            size, whole = {p: q.pool[p] for p in items}, "pool_t"
            vkey, skey = (lambda p: _key("pool", p)), (lambda p: _key("psh", p))
            srcs = lambda p: [r["src"] for m in q.members for r in q.cells[m][p]]
            for p in items:
                if vkey(p) not in have:
                    f[vkey(p)] = {"table": q.table, "filter": {**q.fixed, q.by: list(q.members), q.parts.dim: groups[p]}, "time": q.year, "fmt": q.fmts["value"]}
                    f[skey(p)] = {"op": "share", "a": vkey(p), "b": "pool_t", "fmt": "pct"}
        else:
            size, whole = {p: q.share(c, p) for p in items}, _key("tot", c)
            vkey, skey = (lambda p: _key("ps", p, c)), (lambda p: _key("sh", p, c))
            srcs = lambda p: [r["src"] for r in q.cells[c][p]]
            for p in items:
                if vkey(p) not in have:
                    f[vkey(p)] = q.f_part(c, p)
                    f[skey(p)] = {"op": "share", "a": vkey(p), "b": whole, "fmt": "pct"}
        head = item_head(q, q.item)["title"]
    items = [p for p in items if size[p] > 0]
    if len(items) < 3: return None, "fewer than three categories above 0 (the level bar says them)"
    order = sorted(items, key=lambda p: (-size[p], p))
    top, second = order[0], order[1]
    have = {**have, **f}
    rows = [{"code": p, "value": srcs(p), "value_text": FN.lab(q.base, have, vkey(p)), "share_text": f"fact:{skey(p)}"} for p in order]
    data = {"title": head, "unit": q.base.unit, "share_head": FN.ST("story.parts.kinds_share_head"), "name_kind": kind, "rows": rows, "highlight": top}
    # a category the page's bar of the same categories merged into its residual takes the residual's colour there (story.page_fills)
    bar = fl["data"]["parts"] if fl is not None and not many else q.drawn
    if REST in bar: data["fill_as"] = {p: REST for p in order if p not in bar}
    named = [p for p in order if p not in GENERIC]
    z = named[-1] if named else None
    least = z is not None and z != top and not any(size[p] < size[z] for p in items if p != z)   # "the smallest" only when no category drawn is smaller
    # the "so what": what the largest one's share means for all the others together (more than half: the others together hold less than
    # it; under half: they hold more, though it leads, by a multiple of the second where one stands), as the share prints (a whole percent)
    so, pct = None, round(size[top] * 100)
    # the chart's own note over the first bar (the page's annotation rule reads a chart's own words): the largest category, its share, and
    # (11-28, as the story notes do: findings.ratio) how many times the second it is, a times fact layer 1 computes from the same rows, only
    # where it is a plain ratio that prints above 1; where the two are about even (that multiple prints 1), how many times the third it
    # is (where that prints above 1; the note stays short enough for the rank's narrow board); else the old words, the share alone
    third = order[2]   # three categories at least (above)
    over = lambda x: q.FN.printed(q.base, size[top] / size[x], q.fmts["times"]) > 1
    tx = over(second) and q.FN.ratio(q, f, "kd_end_x", skey(top), skey(second), size[top], size[second])
    t3 = not tx and over(third) and q.FN.ratio(q, f, "kd_end_x", skey(top), skey(third), size[top], size[third])
    # (11-29) the note no longer prints the largest one's share: the section's "so what" prints it (a judge read the note as restating);
    # where neither the second nor the third stands apart, the smallest category drawn (a share SHARE_FLOOR or more: times_says)
    last = order[-1]
    tl = (not tx and not t3 and last not in (second, third, *GENERIC) and skey(last) in have and times_says(q, size[top], size[last])
          and q.FN.ratio(q, f, "kd_end_x", skey(top), skey(last), size[top], size[last]))
    end = (T("story.parts.kinds_end_x", a=top, b=second, t="kd_end_x") if tx else
           T("story.parts.kinds_end_even", a=top, c=third, t="kd_end_x") if t3 else
           T("story.parts.kinds_end_least", a=top, c=last, t="kd_end_x") if tl else T("story.parts.kinds_end", a=top, sa=skey(top)))
    if pct > 50:
        so = T("story.parts.so_kinds_major", a=top, sa=skey(top))
    elif pct < 50 and not tx and times_says(q, size[top], size[second]):   # the multiple is said once: by the note where it carries it
        f["so_kinds_k"] = {"op": "times", "a": skey(top), "b": skey(second), "fmt": q.fmts["times"]}
        so = T("story.parts.so_kinds", a=top, b=second, k="so_kinds_k", sa=skey(top))
    elif pct < 50:
        so = T("story.parts.so_kinds_minor", a=top, sa=skey(top))
    # the analysis paragraph: the largest category against all the others together (the whole less it) in one sentence, the larger
    # of the two so many times the smaller (when that multiple is worth saying: times_says), then the smallest named one (else the
    # second) with its amount and share; with members, the member that holds most of the largest part and its share of it
    an = []
    rest = 1.0 - size[top]   # every category above 0 is a row: their shares of the one whole add up to 1, the others' the rest
    more = size[top] > rest
    if rest > 0 and whole in have and times_says(q, *((size[top], rest) if more else (rest, size[top]))):
        f["kd_rest"] = {"op": "minus", "a": whole, "b": vkey(top), "fmt": q.fmts["value"]}
        f["kd_x"] = {"op": "times", "a": vkey(top) if more else "kd_rest", "b": "kd_rest" if more else vkey(top), "fmt": q.fmts["times"]}
        an += T("story.an.parts.kinds_rest_" + ("more" if more else "less"), a=top, va=vkey(top), vr="kd_rest", k="kd_x")
    b = z if least else second
    # a share that prints as 0 (under half a percent, as a whole percent) is not said: the amount beside the whole's instead
    tiny = round(size[b] * 100) == 0 and whole in have
    an += T("story.an.parts.kinds_" + ("least" if least else "second") + ("_tiny" if tiny else ""), b=b, vb=vkey(b), sb=skey(b), t=whole)
    if many and not (fl is not None):
        hi = max(q.members, key=lambda m: (q.val(m, top), m))
        if _key("ps", top, hi) in have and q.val(hi, top) > 0:
            f["kd_hi_sh"] = {"op": "share", "a": _key("ps", top, hi), "b": vkey(top), "fmt": "pct"}
            same_whole({**have, **f}, "kd_hi_sh", q.by)
            an += T("story.an.parts.kinds_member", n="parts_n", hi=hi, a=top, vh=_key("ps", top, hi), sh="kd_hi_sh")
    data["end_notes"] = [{"code": top, "text": leaf_segs(end, q)}]
    against = second if tx else third if t3 else last if tl else None   # the note's multiple: the largest one's share over this one's
    if against is not None: data["end_notes"][0]["cmp"] = {"rel": "times", "a": f"fact:{skey(top)}", "b": f"fact:{skey(against)}"}
    style = {"rankbar": {"highlight_row": top, "fold_over": 0, "end_notes": "on"}}
    return {"id": "kinds", "layer": "rankbar", "title": T("story.parts.kinds_title", a=top, va=vkey(top)), "so": so,
            "text": T("story.parts.kinds_text"), "analysis": an, "facts": f, "data": data, "style": style, "top": top}, None


def opening(q):
    """The lead section's picture: the members as an etching's tally, lit where the title's part is at or above its pooled share (the lit
    side the smaller one, the etching's nearest ridge holding ILLUS_LIT at most), or, for fewer than three members, the parts with the
    largest lit; {} when no tally stands (the opening is then the request's tables' own picture). Red is the headline's part alone: the members' tally is
    drawn all in ink (no unit lit), the parts' tally lights the largest, the headline's part."""
    p = q.title_part
    if len(q.members) >= ILLUS[0]:
        if len(q.members) > ILLUS[1]: return {}
        ms = [{"code": c, "value": round(q.share(c, p), 9)} for c in sorted(q.members)]
        ref = round(q.pool[p], 9)
        n = sum(1 for m in ms if m["value"] >= ref)
        rule = {"op": "ge", "ref": ref}
        if n > ILLUS_LIT: rule, n = {"op": "lt", "ref": ref}, len(ms) - n
        if not 0 < n < len(ms) or n > ILLUS_LIT: return {}
    else:
        c = q.members[0]
        ms = [{"code": x, "value": round(q.share(c, x), 9)} for x in sorted(q.drawn) if x != REST]
        if len(ms) < ILLUS[0]: return {}
        top = sorted(m["value"] for m in ms)
        if top[-1] == top[-2]: return {}
        rule, n = {"op": "top", "k": 1}, 1
    # the tally lights in the accent only the page headline's subject (11-28): one member's largest part is the headline's part, its unit in the
    # accent's tint; members lit by their share of the part are a group, not the part, so that tally is drawn all in ink (lit_tone ink)
    tone = "tint" if len(q.members) < ILLUS[0] else "ink"
    return {"subject": {"members": ms, "rule": rule, "declared": {"count": n, "total": len(ms)}, "look": "etch", "kind": "tally", "lit_tone": tone}}


def candidates(r, FN):
    q = Req(r, FN)
    out, dropped = [], []
    whole(q)   # the whole stands for every request that reads (its refusals are the request's)
    dropped += [{"angle": "group_holds", "why": w} for w in group_holds(q)[1]]   # a catch-all's line not printed, and why
    out.append({"id": "level", "angle": "level", "layer": "part_whole", "score": 1.0, "why": {"parts": len(q.drawn)},
                "summary": "the whole as one 100% bar: the members' parts pooled, or one member's own"})
    if len(q.members) > 1:
        out.append({"id": "places", "angle": "places", "layer": "stacked100", "score": 0.9, "why": {"members": len(q.members)},
                    "summary": "one 100% bar a member, ranked by the title's part, a tick at its pooled share"})
    else:
        dropped.append({"angle": "places", "why": "one member"})
    fl = None
    if q.to is not None and len(q.members) == 1:
        fl, why = flow(q)
        if fl and flow_sankey(q, fl)[0]:
            out.append({"id": "flow", "angle": "flow", "layer": FN.SETPIECE["flow"], "score": 0.8, "why": {"setpiece": FN.SETPIECE["flow"]}, "summary": "where the whole goes: each source part into each use as one sankey across the page (the set-piece)"})
        elif fl: out.append({"id": "flow", "angle": "flow", "layer": "stacked100", "score": 0.8, "why": {}, "summary": "where the whole goes: the uses as one 100% bar under the sources' whole"})
        else: dropped.append({"angle": "flow", "why": why})
    tr, why = trend(q)
    if tr: out.append({"id": "trend", "angle": "trend", "layer": tr["layer"], "score": 0.7, "why": {}, "summary": "the members' total over the years in a row that end at the page's year"})
    else: dropped.append({"angle": "trend", "why": why})
    mv, why = movers(q)
    if mv: out.append({"id": "movers", "angle": "movers", "layer": mv["layer"], "score": 0.65, "why": {"biggest": mv["big"]},
                       "summary": "every member's total at the first and the last year they share as two dots on a row: who moved most"})
    else: dropped.append({"angle": "movers", "why": why})
    kd, why = kinds(q, fl)
    if kd: out.append({"id": "kinds", "angle": "kinds", "layer": "rankbar", "score": 0.6, "why": {}, "summary": "the parts, or one member's uses, ranked by their amount"})
    else: dropped.append({"angle": "kinds", "why": why})
    return q, out, dropped


CONC_K = (1, 2)   # the largest members a concentration finding counts together (findings.FINDING_MIN concentration)


def page_findings(q, by_id, ends_title):
    """The composition page's finding candidates (findings.rank_findings), each from the same rows as its section, its facts declared
    here only for the one the page takes: dominant, the largest mover's change against the members' pooled change (movers: mv_pd and its
    size fact; a multiple where it moved more than the pool, else its share of the pool's change); concentration, the CONC_K largest
    members by total at the page's year as a share of the members' pooled total (pool_t); largest, the largest part pooled over the
    members (kinds: its share psh); opposite, the riser and the faller of the members' totals between the movers' two ends (each a minus
    of its two value facts); ends, the page's old headline (`ends_title`, the places' or the one member's conclusion). A page of one
    member pools nothing: its old headline already names its largest part, so only ends stands.
    The kinds whose subject is a member (dominant, concentration, opposite) are measured but may not head the page ("lead": False): the
    composition's pictures draw a category as its one red (story.accent_only: the 100% bars and the rank colour a part, the change
    bars never take the accent), so a member named first by the h1 would be red nowhere and its other end near-black (the colour rule
    test_story_category_colours holds); they wait for the pictures to draw a member subject. The movers' headline still says the
    dominant member's multiple (section_heads). The largest category heads the page only where it is the title's part (the part the
    places' bars rank by and draw in red): another category named first by the h1 would be red in no bar."""
    FN, T = q.FN, q.FN.T
    out = [{"kind": "ends", "strength": 0.0, "section": "places" if "places" in by_id else "level", "title": ends_title, "facts": {}, "about": []}]
    if len(q.members) < 2: return out
    n = len(q.members)
    have = q.facts()
    tot = {c: q.tot(c) for c in q.members}
    pool = sum(tot.values())
    s = totals_series(q)
    mv = by_id.get("movers")
    if s is not None and mv is not None and "mv_pd" in mv["facts"]:
        y0, y1 = FN.common_ends(s)
        at = lambda m, y: s.panel[m][y][0]
        big = mv["big"]; members = sorted(s.panel)
        cb = at(big, y1) - at(big, y0); w = sum(at(m, y1) - at(m, y0) for m in members)
        way, size = ("up", "mv_dbig") if cb > 0 else ("down", "mv_dsz")
        st = FN.dominant_strength(abs(cb), abs(w), len(members)) if cb * w > 0 else 0.0
        if st > 0 and size in mv["facts"]:
            if abs(cb) > abs(w) and FN.plain_times(s, abs(cb), abs(w)) and FN.capped(s, abs(cb), abs(w)):
                f = {"pf_dom": {"op": "times", "a": size, "b": "mv_pd", "fmt": q.fmts["times"]}}
                title = T("story.find.dominant_x_" + way, c=big, n="parts_n.n", k="pf_dom")
            else:
                f = {"pf_dom": {"op": "share", "a": size, "b": "mv_pd", "fmt": "pct"}}
                title = T("story.find.dominant_s_" + way, c=big, n="parts_n.n", s="pf_dom")
            out.append({"kind": "dominant", "strength": st, "section": "movers", "title": title, "facts": f, "about": [big], "lead": False})
        ch = {m: at(m, y1) - at(m, y0) for m in members}
        hi, lo = max(ch, key=lambda m: (ch[m], m)), min(ch, key=lambda m: (ch[m], m))
        if ch[hi] > 0 > ch[lo] and FN.printed(s, ch[hi], s.change) != 0 and FN.printed(s, -ch[lo], s.change) != 0:
            val = lambda m, y: {"table": s.table, "filter": {**s.fixed, s.by: m}, "time": y, "fmt": s.fmts["value"]}
            f = {"pf_ua": val(hi, y0), "pf_ub": val(hi, y1), "pf_da": val(lo, y0), "pf_db": val(lo, y1),
                 "pf_up": {"op": "minus", "a": "pf_ub", "b": "pf_ua", "fmt": s.change}, "pf_dn": {"op": "minus", "a": "pf_da", "b": "pf_db", "fmt": s.change}}
            out.append({"kind": "opposite", "strength": FN.opposite_strength(ch[hi], ch[lo], [at(m, y) for m in (hi, lo) for y in (y0, y1)]),
                        "section": "movers", "title": T("story.find.opposite_parts", y0="pf_ua", hi=hi, lo=lo, dhi="pf_up", dlo="pf_dn"), "facts": f, "about": [hi, lo],
                        "lead": False})
    if pool > 0 and "pool_t" in have and n > max(CONC_K):
        order = sorted(q.members, key=lambda c: (-tot[c], c))
        best = max(CONC_K, key=lambda k: (FN.concentration_strength(sum(tot[c] for c in order[:k]) / pool, k, n), -k))
        top = order[:best]
        f = {"pf_top": {"table": q.table, "filter": {**q.fixed, q.by: top if best > 1 else top[0], q.parts.dim: q.parts.total}, "time": q.year, "fmt": q.fmts["value"]},
             "pf_con": {"op": "share", "a": "pf_top", "b": "pool_t", "fmt": "pct"}}
        same_whole({**have, **f}, "pf_con", q.by)
        title = T("story.find.concentration_" + ("one" if best == 1 else "some"), top=top[0], tops=top, n="parts_n.n", s="pf_con")
        out.append({"kind": "concentration", "strength": FN.concentration_strength(sum(tot[c] for c in top) / pool, best, n), "section": "level",
                    "title": title, "facts": f, "about": list(top), "lead": False})
    if n >= 3:   # a category's k largest members' share of that category's pooled total (the strongest category and k; q.parts' own registered
        # groups only, so a code of the dimension no group holds, an unregistered subtotal, is in no category and in no pool: same_whole)
        best = None
        for p in q.drawn:
            pk = _key("pool", p)
            if p == REST or p not in dict(q.parts.groups) or pk not in have: continue
            col = sorted(((q.val(c, p), c) for c in q.members), key=lambda t: (-t[0], t[1]))
            pp = sum(v for v, _ in col)
            if pp <= 0: continue
            for k in range(1, FN.CATEGORY_K_MAX + 1):
                st = FN.category_conc_strength(sum(v for v, _ in col[:k]) / pp, k, n)
                if st > 0 and (best is None or (st, -k) > (best[0], -best[1])): best = (st, k, p, [c for _, c in col[:k]])
        if best:
            st, k, p, top = best
            f = {"pf_cq": {"table": q.table, "filter": {**q.fixed, q.by: top if k > 1 else top[0], q.parts.dim: dict(q.parts.groups)[p]}, "time": q.year, "fmt": q.fmts["value"]},
                 "pf_cc": {"op": "share", "a": "pf_cq", "b": _key("pool", p), "fmt": "pct"}}
            same_whole({**have, **f}, "pf_cc", q.by)
            out.append({"kind": "category_conc", "strength": st, "section": "kinds", "facts": f, "about": [p, *top],
                        "title": T("story.find.category_conc_" + ("one" if k == 1 else "some"), a=p, top=top[0], tops=top, n="parts_n.n", s="pf_cc"),
                        "lead": p == q.title_part})
    kd = by_id.get("kinds")
    if kd is not None and len(kd["data"]["rows"]) >= 3 and _key("psh", kd["top"]) in {**have, **kd["facts"]}:
        top = kd["top"]
        out.append({"kind": "largest", "strength": FN.largest_strength(q.pool.get(top, 0.0) if top in q.pool else sum(q.val(c, top) for c in q.members) / pool,
                                                                      len(kd["data"]["rows"])),
                    "section": "kinds", "title": T("story.find.largest", n="parts_n.n", a=top, s=_key("psh", top)), "facts": {}, "about": [top],
                    "lead": top == q.title_part})
    return out


def ends_title(q, by_id):
    """The page's old headline, its fallback finding (ends): with members, the member with the highest share of the title's part and the
    share; one member, its largest part and its share."""
    FN, p = q.FN, q.title_part
    if len(q.members) > 1:
        hi = by_id["places"]["hi"]
        return FN.T("story.parts.title", hi=hi, p=p, s=_key("sh", p, hi), n="parts_n.n")
    c, top = q.members[0], by_id["level"]["top"]
    return (FN.T("story.parts.title_item_one", c=c, w=q.item[1], p=top, s=_key("sh", top, c)) if q.item else
            FN.T("story.parts.title_one", c=c, m=q.head_name, p=top, s=_key("sh", top, c)))


def section_heads(q, secs, lead):
    """The sections with each headline its own finding in one sentence, one number at most (12-01, program-gaps-fix-1201 section 3): the
    trend, the whole's change as a share of its first end (tr_pc; the analysis then says the change's size and where it ended); the movers, the largest
    mover as a multiple of the members' pooled change where it moved more than the pool (marked data-cmp times), else who moved most
    since the first end and by how much; the places, who holds the highest share and the share, where the page headline is another
    finding (every headline prints a number: story.py's title test). A section's "so what" line stays even where it prints the page
    headline's number (every chart carries a comparing note: the page's annotation rule)."""
    FN, T = q.FN, q.FN.T
    out = []
    for s_ in secs:
        s_ = dict(s_)
        f = s_["facts"]
        if s_["id"] == "trend" and "tr_pc" in f:
            up = f["tr_d"]["a"] != "tr_0"; way = "up" if up else "down"
            first = T("story.an.parts.trend_" + way, d="tr_d", pc="tr_pc")
            if len(q.members) > 1: s_["title"] = T("story.parts.trend_head_" + way, n="parts_n", y0="tr_0", pc="tr_pc")
            else: s_["title"] = T("story.parts.trend_head_one_" + way, c=q.members[0], y0="tr_0", pc="tr_pc")
            an = s_.get("analysis") or []
            k1 = f["tr_d"]["a"] if up else f["tr_d"]["b"]   # the last end, with the change's size (the first end is the headline's year)
            if an[:len(first)] == first: s_["analysis"] = T("story.an.parts.trend_" + way + "_d", b=k1, d="tr_d") + an[len(first):]
        elif s_["id"] == "movers":
            big = s_["big"]; k0 = f"mv_a_{big.lower()}"
            down = "mv_dsz" in f; size = "mv_dsz" if down else "mv_dbig"; way = "down" if down else "up"
            st = totals_series(q)
            y0, y1 = FN.common_ends(st)
            cb = st.panel[big][y1][0] - st.panel[big][y0][0]
            w = sum(st.panel[m][y1][0] - st.panel[m][y0][0] for m in st.panel)
            if (lead["kind"] != "dominant" and "mv_pd" in f and size in f and cb * w > 0 and abs(cb) > abs(w)
                    and FN.plain_times(st, abs(cb), abs(w)) and FN.capped(st, abs(cb), abs(w))):
                f = s_["facts"] = {**f, "mv_hx": {"op": "times", "a": size, "b": "mv_pd", "fmt": q.fmts["times"]}}
                s_["title"] = T("story.parts.mv_head_x_" + way, big=big, k="mv_hx")
                s_["head_cmp"] = {"rel": "times", "a": f"fact:{size}", "b": "fact:mv_pd"}
            elif k0 in f:
                s_["title"] = T("story.parts.mv_head_" + way, y0=k0, big=big, d=size)
        elif s_["id"] == "places" and lead["kind"] != "ends":
            s_["title"] = T("story.parts.places_head_hi", hi=s_["hi"], p=q.title_part, s=_key("sh", q.title_part, s_["hi"]))
        out.append(s_)
    return out


def compose(r, FN):
    q = Req(r, FN)
    # two members or more: the headline is the places' conclusion (the member with the highest share of the title's part), so its
    # proof, the places' bars, stands right under it and the pooled whole second; one member: the headline is the whole's, which leads
    secs, fl = ([places(q), whole(q)] if len(q.members) > 1 else [whole(q)]), None
    mv, _ = movers(q)   # the members' totals as a series: who moved most between the two ends (a series angle on the composition's page)
    tr, _ = trend(q, mv["big"] if mv else None)   # the whole over the years, after the whole at the page's year
    if tr: secs.append(tr)
    if mv: secs.append(mv)
    if len(q.members) == 1 and q.to is not None:
        fl, _ = flow(q)
        sk = flow_sankey(q, fl)[0] if fl else None
        if sk:   # the set-piece (findings.SETPIECE flow): the uses as a sankey of the sources, right after the lead's section (which opens the page)
            secs.insert(1, {**fl, "layer": FN.SETPIECE["flow"], "data": sk["data"], "facts": {**fl["facts"], **sk["facts"]}, "style": sk["style"],
                            "text": FN.T("story.parts.flow_text_sankey"), "setpiece": True})
        elif fl: secs.append(fl)
    kd, _ = kinds(q, fl)
    if kd: secs.append(kd)
    by_id = {s["id"]: s for s in secs}
    # the page's finding (12-01): the headline reports what the rows show most strongly (page_findings, findings.rank_findings: the strongest),
    # the old headline (the places' or the one member's conclusion) where no finding reaches its line; each section's
    # headline then is its own finding in one sentence with one number at most (section_heads), a number the headline prints said once
    found = page_findings(q, by_id, ends_title(q, by_id))
    lead, _ = FN.rank_findings(found)
    secs = section_heads(q, secs, lead)
    # (12-04) what may be a section (findings.on_topic): no total over the years on a composition or flow page, one largest part or use once a page
    # (the first section to say it keeps it); the thesis is the lead finding's section, else the first section
    said = {"level": ("largest", by_id["level"]["top"]) if "level" in by_id and by_id["level"].get("top") else None,
            "flow": ("largest", max(fl["uses"]["share"], key=lambda p: (fl["uses"]["share"][p], p))) if fl and fl.get("uses", {}).get("share") else None,
            "kinds": ("largest", kd["top"]) if kd and kd.get("top") else None}
    kept, _ = FN.on_topic(FN.ON_COMPOSITION, [s["id"] for s in secs], lead["section"] if lead["kind"] != "ends" and lead["section"] in by_id else secs[0]["id"],
                          {k: v for k, v in said.items() if v})
    secs = [s for s in secs if s["id"] in kept]
    by_id = {s["id"]: s for s in secs}
    facts = q.facts()
    for k, v in lead["facts"].items():
        if k in facts and facts[k] != v: raise Refused(f"findings: the fact {k} is declared two ways")
        facts[k] = v
    leaves, style, sections = {}, {"story_layout": {"layout": "column"}}, []
    for s in secs:
        for k, v in s["facts"].items():
            if k in facts and facts[k] != v: raise Refused(f"findings: the fact {k} is declared two ways")
            facts[k] = v
        leaves[s["layer"]] = s["data"]
        for leaf, kv in s["style"].items(): style[leaf] = {**style.get(leaf, {}), **kv}
        if s.get("so") and s["layer"] not in NO_LINES:   # the "so what" is the chart's own note, under its bars (the page's annotation rule reads a chart's own words)
            leaves[s["layer"]] = {**s["data"], "lines": [NOTE + leaf_segs(s["so"], q), *(s["data"].get("lines") or [])]}
            if "lines_when" in s["data"]: leaves[s["layer"]]["lines_when"] = [None, *s["data"]["lines_when"]]
            if s.get("so_cmp") or "lines_cmp" in s["data"]:   # each line's quantity relation, the "so what" first (wbkit.cmp_mark)
                leaves[s["layer"]]["lines_cmp"] = [s.get("so_cmp"), *(s["data"].get("lines_cmp") or [None] * len(s["data"].get("lines") or []))]
        if s["layer"] in HOW_LEAVES and s.get("text"): leaves[s["layer"]] = {**leaves[s["layer"]], "how": leaf_segs(s["text"], q)}
        # no section kicker: a frame word (the whole, the places, the flow) over a head that already names the measure says nothing; the chart's name for a
        # screen reader is then the page's kicker, the measure's reviewed short name (story.py page_kick)
        sec = {"id": s["id"], "layer": s["layer"], "title": FN.wording(s["title"]), "text": FN.wording(s["text"]),
               **({"head_cmp": s["head_cmp"]} if s.get("head_cmp") else {}),
               **({"analysis": FN.wording(s["analysis"])} if s.get("analysis") else {}), **({"setpiece": True} if s.get("setpiece") else {})}
        if s.get("so") and s["layer"] in NO_LINES:   # a leaf that prints no lines of its own: the "so what" is the section's line (story.py)
            sec["so"] = FN.wording(s["so"])
        sections.append(sec)
    pic = opening(q)
    if pic:   # a band of the etching after the lead section (the column's place for a picture between two sections)
        pic["subject"]["band_after"] = 0
        sections[0]["picture"] = pic
    p = q.title_part
    if len(q.members) > 1:
        hi = by_id["places"]["hi"]
        # the set is every member the bars draw (no cut by size: a member whose parts do not add up is left out and named under the
        # bars), its count a plain entry (no bold number): the headline's one accent stays on its conclusion's share
        title = FN.T("story.parts.title", hi=hi, p=p, s=_key("sh", p, hi), n="parts_n.n")
        # the lead's finding (G1, 11-28): the headline's member's share as a multiple of the lowest member's, where it is worth saying and
        # the places' own line does not say it already (so_places_k); else the lead keeps the year and the count alone
        lo = by_id["places"]["lo"]
        if ("so_places_k" not in facts and lo != hi and times_says(q, q.share(hi, p), q.share(lo, p))
                and all(_key("sh", p, m) in facts for m in (hi, lo))):
            facts["dek_k"] = {"op": "times", "a": _key("sh", p, hi), "b": _key("sh", p, lo), "fmt": q.fmts["times"]}
            dek = FN.T("story.parts.dek_x", y=_key("tot", hi), n="parts_n", hi=hi, lo=lo, p=p, k="dek_k")
        else:
            dek = FN.T("story.parts.dek", y=_key("tot", hi), n="parts_n")
    else:
        c, top = q.members[0], by_id["level"]["top"]
        title = (FN.T("story.parts.title_item_one", c=c, w=q.item[1], p=top, s=_key("sh", top, c)) if q.item else
                 FN.T("story.parts.title_one", c=c, m=q.head_name, p=top, s=_key("sh", top, c)))
        # the lead's finding (G1, 11-28): the largest part as a multiple of the second, where it is worth saying and neither the level's line
        # (two parts: so_whole_k a multiple) nor the categories' note over the same parts (kd_end_x) says it already; a catch-all on either side
        # is no rank to name ("the second, other")
        sh = {x: q.share(c, x) for x in q.drawn if x != REST}
        second = sorted((x for x in sh if x != top), key=lambda x: (-sh[x], x))[:1]
        said = facts.get("so_whole_k", {}).get("op") == "times" or (kd is not None and fl is None and "kd_end_x" in kd["facts"])
        if second and not said and top not in GENERIC and second[0] not in GENERIC and times_says(q, sh[top], sh[second[0]]) and all(_key("sh", x, c) in facts for x in (top, second[0])):
            facts["dek_k"] = {"op": "times", "a": _key("sh", top, c), "b": _key("sh", second[0], c), "fmt": q.fmts["times"]}
            dek = FN.T("story.parts.dek_one_x", y=_key("tot", c), a=top, b=second[0], k="dek_k")
        else:
            dek = FN.T("story.parts.dek_one", y=_key("tot", c))
    sk = leaves.get(FN.SETPIECE["flow"])
    if isinstance(sk, dict) and sk.get("other_target"):
        # the set-piece's merged uses each print their value in another picture of the page (the kinds' bars rank every use): the
        # other node then prints its name alone. Its sum beside its members in one display group (one number, one way: the pictures
        # that print a number alike are one group) need not add up printed whole (27,399 against 23,801 + 3,520 + 60 + 17), and layer 1
        # then prints that whole group, and every group sharing a number with it, at one place (q2: 52,455.8 on every picture)
        def srcs(x):   # every string inside x (the ledger srcs a leaf's data hands)
            return {x} if isinstance(x, str) else set().union(*map(srcs, x.values() if isinstance(x, dict) else x)) if isinstance(x, (dict, list)) else set()
        rest = srcs([v for k, v in leaves.items() if k != FN.SETPIECE["flow"]])
        if all({f"fact:{_key('tp', m)}{e}" for e in ("", ".n", ".r")} & rest for m in sk["other_target"]["members"]):
            # its share of the uses instead (a share prints in no width group), so the node still carries a value (q2 1129: the merged
            # uses' node had no value label)
            share = {"share_text": f"fact:{_key('tsh', REST)}"} if _key("tsh", REST) in facts else {}
            # and every named use its share after its amount (the uses bar's share facts), so the column reads alike (q2 1129: one node
            # in percent under amounts in kilotonnes)
            ns = {u: f"fact:{_key('tsh', u)}" for u in sk["node_text"] if _key("tsh", u) in facts} if share else {}
            leaves[FN.SETPIECE["flow"]] = {**sk, "other_target": {**{k: v for k, v in sk["other_target"].items() if k != "value_text"}, **share},
                                           **({"node_share": {**(sk.get("node_share") or {}), **ns}} if ns else {})}
    if lead["kind"] != "ends": title = lead["title"]
    # the h1 as a question (12-03, findings.h1_question; set in findings.compose after the scene is picked): many members ask who has the most and the
    # least; one member asks where its parts come from and go to (a flow) or what they are
    FN.set_noun((r.get("main") or {}).get("by"))
    many = len(q.members) > 1
    # (a page of a held item, "total energy supply" of the nrg_bal balance, names that item by its name entry: a name in the h1 would be the page's red
    # subject, so such a page keeps its finding as the h1)
    # a measure whose reviewed short name already says where things come from and go to ("energy sources and uses") asks about its subject alone ("where energy comes from and goes to"):
    # the flow words (the word table's flow_strip) come off the name; a name that is nothing else keeps its finding as the h1
    subject = re.sub(FN.WD.WORDS["story.parts.flow_strip"], "", q.head_name).strip() if q.to is not None else q.head_name
    h1 = None if q.item or not subject else FN.h1_question(q, {"title": title, "kind": "ends" if many else None}, dek, None if many else "story.parts.h1_q_flow" if q.to is not None else "story.parts.h1_q_parts",
                                                          subject=subject)
    out = {"facts": facts, "sections": sections, "leaves": leaves, "style": style, "title": FN.wording(title), "dek": FN.wording(dek), "h1_pending": h1,
           "arc": {"id": "parts", "picks": [s["id"] for s in secs], "why": None, "findings": FN.finding_readings(lead, found)}}
    # the closing line (12-05, works closing-1205; the review re-rating: q3's page lost 0:12 against the page that had it): a page of members whose parts have
    # a total (the main holds the parts' total code, so the members' totals are pooled) ends on how the pooled share weighs the members (a large member counts
    # more), held by the closing gates (findings.closing_pick); never on a finding of its own (the composition's are about one year's parts; its findings over
    # the years, the dominant and opposite movers, are the very sections the on-topic rule takes off it). A page of one member pools nothing, and a page with no
    # total code says nothing of a pooled share: no sentence is made up for them, the band holds the source alone
    out["closing_pending"] = [{"kind": "pooled", "end": {"words": FN.T("story.parts.end"), "facts": {}}}] if many and totals_series(q) is not None else []
    return out
