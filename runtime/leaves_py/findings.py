"""Story findings: the candidate findings a long page (the story recipe, story.py) can tell, worked out from the request's rows,
scored, and, for the ones the model picks, composed into the page's sections. Nothing here belongs to a topic: the measure's
name, its unit and the places' names come from the request (layer 1 writes them from the knowledge group), every number on
the page is a fact this file declares and layer 1 computes and checks again from the rows (next_facts); the values worked
out here only rank the findings, they are never printed.

Angles (data-journalism practice: change and pace, the gap to a target, scenarios, the spread between places, who rose
and who fell), each one section with one story leaf (a leaf stands at most once on a page, so each angle names its own):
  * path   (target_path):    the whole's line so far and three paces carried on to the target year (the past average,
                              the last five years', the best single year's every year): even the best is short, or which
                              pace gets there; needs a target.
  * need   (gap_axis):       where the whole stands, the target, and the pace a year the target needs over the past
                              average pace ("x times"); needs a target above or below the last value.
  * spread (winners_losers): the members that rose and those that fell between the first and the last year, and whether
                              the lowest at the start caught up with the highest (group_change), when both columns hold one.
  * ends   (pair_bars):      the highest and the lowest member at the last year side by side, the first over the second.
  * level  (pair_bars):      the members' simple mean at the first and at the last year they share, two zero-based bars (pair_by=period) with a
                              bracket labelled with the difference (a minus op over the two means); the footnote says the mean is the
                              members' unweighted one. Needs LEVEL_MIN members with both years and every value 0 or above. Score: size =
                              the change over the larger mean; surprise 0.4; sturdy = members and years. Leads the lagging arc in the
                              order level, map, rank, movers (LEAD_ORDER).
  * rank   (rankbar):        every member's value at the last year from the highest down, the whole among them (its row the
                              page's accent) and where it stands, "position" among the members and itself; with no whole the
                              highest and the lowest; the share column is each row's difference from the whole (or from the
                              highest). The leaf draws no reference line: a target the request holds is said in the text only.
                              Needs five members at least with a value in a year they all share (the latest such year).
  * members (small_multiples): one small line chart a member on one shared axis over the years every member has (at least
                              SM_YEARS), the whole as a pale line behind them and a target within reach as a dashed level;
                              the two members whose change over the span stands furthest apart in the accent; with more than
                              SM_MAX members the SM_MAX / 2 highest and lowest at the last year. Needs SM_MIN members at least.
                              Score: size = how far the best member's change is from the worst's over the picture's range of
                              values; surprise = the share of members moving against the majority; sturdy = years and members.
  * map    (member_map):     the members' values at the last year they share, each member's country filled by its value on
                              a map (five steps), the highest and the lowest MAP_CALL called out; the title names the highest
                              and the lowest and, when the east or the north (or the west, the south) holds the higher values
                              clearly, says so. Needs the request's "points" ({code: [lon, lat]}, a point inside each member's
                              country, which layer 1 reads from the attributes table) for MAP_MIN members at least. Score: size
                              = the values' range over the highest; surprise = how far the two halves of the members, split at the
                              median longitude or latitude, differ in mean over the range; sturdy = members.
  * movers   (change_dots):  every member's value at the first and the last year they share as two dots on a row joined by a line,
                              the rows from the largest rise to the largest fall (with more than DOTS_MAX members the largest
                              rises and falls only), the whole as a bold row: who moved most. Needs DOTS_MIN members at least.
                              Score: size = how far the rows' changes stand apart over the span of the values drawn; surprise =
                              how far down the start order the biggest mover began (a late starter that moved most is news);
                              sturdy = members and years.
  * overtake (rank_slope):   every place's rank at the first and the last year as two columns joined by a line (a slope chart),
                              the places that rose most and fell most in the accent, the one the riser passed named: who
                              overtook whom. Ranks are among the places drawn (position facts over the members and the whole
                              alone: an aggregate the rows hold beside them, World, a region or EA20, is never counted), so it
                              needs each of them with both years, between SLOPE_MIN and SLOPE_MAX of them, and at least one place that rose two ranks. Score: size = the share
                              of pairs of places whose order flipped, over a quarter; surprise = the biggest riser's jump over a
                              third of the places; sturdy = places and years.
  * tiles    (tile_map):     the map angle's data (the request's "points", TILE_MIN members at least) drawn as one tile a member
                              on a grid that keeps the directions (a tile as big as any other: no small member vanishes), each
                              tile printing the member's name and value; the title says which side holds the higher values like
                              the map's. Score: the map's, times 0.8 to 1.2 by how many members there are (a crowd of small
                              members is what a map hides: 8 members 0.8, 24 or more 1.2).
  * chain  (event_chain):    the companion tables' series side by side on the years they and the whole share (a panel
                              each, the page's measure not one of them), the one year the whole moved most shaded across
                              them: what moved around that year, told in order and never as a cause; needs the request's
                              "chain" (two to five tables) and a whole.
  * pace   (winners_losers): the members' simple mean over two windows of the years they all share, each window's pace a year
                              (per_year of the mean at its ends), the split year chosen by the program: the request's first
                              event whose years both windows leave PACE_WIN years at least on each side (named by the event's
                              words), else the split with the largest difference of the two paces (named by its year alone, no
                              cause word); the rows are the mean and the members whose pace changed most each way (before →
                              after), and the later pace over the earlier when both are above 0. No count of the members that
                              sped up is printed: no op checks a member's two paces against each other. Needs PACE_MIN years.
  * groups (winners_losers): the members grouped by the request's "groups" (the knowledge group's M49 sub-regions), each group's
                              simple mean at the last year they share against the mean of every grouped member, the gap of the
                              highest group over the lowest, and the group with the widest spread inside it named by its highest
                              and lowest member. Needs GROUPS_MIN groups of GROUP_MEMBERS members at least.
  * below  (unit_grid):      the members under a line at the last year they share (the target, else the whole's value, else
                              the members' simple mean), named lowest first and counted by layer 1 (op count, below); raised by a
                              "which ones" question (story.ask.below).
  pace and groups draw on winners_losers until their own leaves are wired; a page's picks that name one leaf twice keep the first.
  Each block declares what it shows ("shows": measure, year or span, shape of SHAPES): two blocks with an entry in common answer one
  question and the page keeps the first (the lead's); a page holds MAX_BLOCKS data blocks at most; a flag grid with no lit glyph
  is not drawn; a strip of more than LABEL_ALL_MAX points names only the lead finding's members ("about").
  A finding whose question words (words.zh.json story.ask.<angle>) the request's "question" holds is scored ASKED_BOOST higher.
  The change notes of spread, movers and overtake end with how many times the members' average change the mover's change is (to_average:
  the average a mean fact over the same members, the multiple a times fact), or keep their plain words where no average stands.
Chain rules. Years: the longest run of consecutive years, ending at the last, that every chain table and the whole have
(at least CHAIN_YEARS). A chain table is read at the dims its "filter" names (one row a year, else the angle is dropped).
Panel kind: the item's "kind" ("flow" = bars, "stock" = line) when it gives one, else bars when every value of the run is 0
or above (a flow's values are amounts, never below 0), whatever the number of years, else a line; a flow with a value below 0
is a line. A line is drawn from 0 when its values are all 0 or above and its lowest is at most half its highest (a series
that swings from near nothing), else on its own range.
Formats: an item's "fmt" (a format of the request's fmt_defs) when it gives one; else the child names one by the series'
size, the largest value of the run (1000 or more: no decimal place, 10 or more: one, under 10: two), as "<table>_d0",
"<table>_d1" or "<table>_d2", which the request defines in "chain_fmts" ({name: {"scale", "dec", "suffix"}}, the flow writes the
three of each chain table with that table's unit suffix); a name chain_fmts lacks refuses the angle. The whole's change in
the title keeps the page's value format.
Band: the one year, inside the run and not its first, where the sum over the chain tables of the step from the year before
(in size), each step over that table's own range on the run (its highest less its lowest), is largest (the earlier year if two
tie): the year the tables together moved most, whichever of them it was; a table that does not move at all adds nothing. It is
shaded in every panel and named in the key; the title prints the whole's own change that year (the larger of the whole's two
values less the smaller, above 0 whichever way it moved: a figure the page's rows give, the title not saying it moved most).
The link under each band between two panels is one neutral word of the table ("then"), never a claim of cause.
Score = size x surprise x sturdiness, each 0..1: size how far the finding's number is from the plain reading (the gap
left, the ratio), surprise whether it goes against the obvious (even the best year falls short; the low ones did not catch
up; for the chain, how many of the companion series have their own biggest step in the band year or the year after it),
sturdiness how many years and members (panels) it stands on. The chain's size is its band's summed steps over the number of
tables (each table at most 1: all of them at their own biggest step that year). The page takes the model's three picks of the top five.

Request (one JSON line on stdin, one reply line on stdout; mode "candidates"):
  {"mode": "candidates",
   "rows": [{"src", "table", "dims", "time", "value"}],        # the request's rows (next_facts Row)
   "main": {"table", "by": dim, "whole": code?, "members": [code]?, "filter": {dim: code}?},
   "target": {"table", "filter": {dim: code}, "time": year}?,   # the whole's target row (knowledge group, I8)
   "fmts": {"value": fmt, "year": fmt, "times": fmt,            # the spec's format names for a value, a year, a ratio,
            "delta": fmt?},                                     # and a difference or pace (a share's in points; value if none)
   "fmt_defs": {fmt: {"scale", "dec", "suffix"}},               # those formats (an axis's ticks are worked out as next_facts does)
   "words": {"measure": words, "unit": words, "unit_src": ledger name?},   # the measure's name and its unit (no digit; a unit whose
                                                                 # name holds one, a base year, comes as unit_src, the unit table's name entry)
   "points": {code: [lon, lat]}?,                              # a point inside each member's country (the map angle's)
   "chain": [{"table", "filter": {dim: code}, "words": {"measure", "unit"}, "fmt"?: fmt, "kind"?: "flow"|"stock"}]?,
                                                                 # companion tables (knowledge group's chain_companions), their
                                                                 # place and years the main's; "fmt" absent: taken by size (below)
   "chain_fmts": {"<table>_d0|d1|d2": {"scale", "dec", "suffix"}}?,   # the formats a chain item with no "fmt" takes by size
   "groups": {"groups": [{"id", "name_zh", "members": [code]}], "moved": [{"code", "from_zh", "to_zh"}]}?,  # knowledge group
   "events": [{"id", "name_zh", "from": year, "to": year}]?,   # registered events over the table's years (none today)
   "question": text?,                                          # the question asked (raises the findings it names)
   "domain": id?, "last_skeleton": letter?}                    # the question's quantity (layer 1's measure family) and the skeleton
                                                                 # a page of that domain was built as last in the run (skeleton_choice)
Reply: {"candidates": [{"id", "angle", "layer", "score", "why", "summary"}...], "dropped": [{"angle", "why"}], "skeleton": letter?, "fixed_order": true?},
best first ("skeleton" only where the page is a skeleton page, its sections the candidates in order; "fixed_order" then too: the compose takes
every candidate in the order given and nothing else, so layer 1 asks the model no choice among them and passes them all as the picks);
"summary" is the one-line English summary the model reads (no number of its own: a finding is picked by its number in the list).

Request (mode "compose"): the same fields and "picks": [candidate id, ...] (the model's, first the answer); reply:
  {"facts": {key: query}, "sections": [section], "leaves": {layer: hero.data}} — what the flow writes into knobs.spec
  (facts into spec.facts, sections into spec.sections, leaves into hero.leaves). A section is story.py's: {"id", "layer",
  "kicker"?, "title"?, "text"?}; a title or text is a wording whose numbers are placeholders ({k}, {k.t}, {name.<code>}).
  The page opens with a thesis block (thesis_claims: the answer and each pick's number pointing to its section) and closes
  with the risk notes (risk_notes: each scenario named as one, the last year read)."""
import copy
import itertools
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # run as a child with -I: its folder holds the word table
import words as WD  # noqa: E402
import palette as PAL  # noqa: E402

THESIS, NOTES = "thesis_claims", "risk_notes"
CHAIN_MIN, CHAIN_MAX = 2, 5   # the tables a chain holds
CHAIN_YEARS = 4      # years in a row every chain table and the whole share, at least
MIN_YEARS = 6        # a pace needs this many years of the whole at least
RECENT = 5           # the recent pace runs over the last five years
TOP_K = 15           # the candidates the child gives (one a finding: there are fifteen angles; the flow shows the model its best few)
GROUP_K = 3          # the lowest and the highest three at the start (spread)
ROWS_MAX = 5         # rows a winners/losers column shows
MAP_MIN, MAP_CALL = 8, 3   # members with a point a map needs at least; the highest and the lowest this many are called out
SM_MIN, SM_MAX, SM_YEARS = 6, 12, 5   # members a small-multiples grid needs at least and takes into the finding at most; years in a row they share
SM_DRAW = 6   # cells the grid draws (12-05 designer review; the leaf's max_cells default): the members the page names first, then the highest and lowest of the rest (trim_cells); the finding is judged on all SM_MAX members
RANK_MIN, RANK_MAX = 5, 40   # members a ranking needs at least, and shows at most
SHORT_ANGLES = ("lines", "gap")   # the angles only a short field has
SHORT_MAX = 3   # (12-05, page_short3) the most members a short field holds: a field of two or three members with no whole and no target
DOTS_MIN, DOTS_MAX = 6, 16   # members a change-dots picture needs at least; with more it keeps the DOTS_MAX / 2 largest rises and the DOTS_MAX / 2 largest falls
SLOPE_MIN, SLOPE_MAX = 6, 30   # places a rank slope needs at least, and draws at most (the whole among them)
TILE_MIN, TILE_MAX = 10, 40   # members with a point a tile map needs at least, and draws at most
PACE_MIN, PACE_WIN = 8, 4     # years in a row the members share a two-period pace needs, and years each window holds at least (the windows may share the split year)
GROUPS_MIN, GROUP_MEMBERS = 2, 3   # groups a group comparison needs at least, each with this many members at least
ASKED_BOOST = 1.0             # added to the score of a finding the question's words name, so it is shown first
BELOW_MIN, BELOW_NAMES = 8, 5   # members a "which ones are under the line" finding needs at least; the lowest it names in its title
MAX_BLOCKS = 5                # data blocks a page holds at most (the picks' own sections and the extra parts; not the numbers, thesis or notes)
LABEL_ALL_MAX = 20            # a strip of more points than this names only the lead finding's members (the rest unlabelled)
LEAD_MAX = 12                 # names a strip takes at most (dot_strip's LEAD_MAX)
LABEL_GAP = 0.08              # two names in one strip row stand at least this share of the strip's span apart
LEVEL_MIN = 5                 # members the level finding's simple mean stands on at least
SIDE_MIN = 0.2                # a map's halves differ in mean by this share of the values' range at least before its words say one side is higher
MEAN_MIN = 3                  # members an average change a note is set against stands on at least (as the level notes' simple mean)
LINE_ROWS = 2                 # rows the level bars' optional line under the picture takes at most (pair_bars draws two; a longer one is left out)
LINE_SIZE = 14                # the label size the story page draws pair_bars at (story.FIXED; a test holds the two equal), the line's measure
LATE_START = 2 / 3            # the largest rise "started late" (its end note says where it started) from below this share of the starting order
# What a block can show, its "shape" (each part declares shows: [{measure, when, shape}], Req.shows): two blocks that share an
# entry answer one question, and a page keeps the first (place_leaves, same_question). No chart is named here: a leaf's part
# says what it shows, the comparison reads only these declarations.
SHAPES = {"rank": "every member's value at one year, in order (who is high, who is low, who is under a line)",
          "change": "every member's value at two years: who rose, who fell",
          "rank_change": "every place's rank at two years: who overtook whom",
          "series": "each member's line over the years",
          "map": "the members' values at one year by where they lie",
          "ends": "the highest member over the lowest at one year",
          "level": "the members' simple mean at two years",
          "path": "the whole's line carried on to the target year", "need": "the pace the target needs against the past pace",
          "chain": "companion series around the year they moved most", "pace": "the members' mean pace before and after a split",
          "pace_members": "the members whose pace changed most", "group_means": "each group's mean against every member's",
          "within_groups": "the members by group: the spread inside each group",
          "spread": "every member of a long field as one dot on one axis: where each stands among all"}


class Refused(Exception):
    pass


# ---------------------------------------------------------------- the rows as series

def series(rows, table, by, code, fixed):
    """{year: (value, src)} of one code of `by` in `table`, the `fixed` dims held; a period that is no year is left out."""
    out = {}
    for r in rows:
        if r.get("table") != table: continue
        d = r.get("dims") or {}
        if d.get(by) != code or any(d.get(k) != v for k, v in (fixed or {}).items()): continue
        t = str(r.get("time"))
        v = number(r.get("value"))
        if len(t) == 4 and t.isdigit() and v is not None:
            out[t] = (v, r["src"])
    return dict(sorted(out.items()))


def number(v):
    """A row's value as a float: the knowledge group gives it as the source's decimal text, a test as a number; None when
    it is neither or not finite."""
    if isinstance(v, bool): return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def codes_of(rows, table, by, fixed):
    seen = []
    for r in rows:
        d = r.get("dims") or {}
        if r.get("table") == table and by in d and all(d.get(k) == v for k, v in (fixed or {}).items()) and d[by] not in seen:
            seen.append(d[by])
    return seen


def run_years(s):
    """The longest run of consecutive years at the end of a series (a pace never spans a gap)."""
    ys = [int(y) for y in s]
    out = [ys[-1]] if ys else []
    for y in reversed(ys[:-1]):
        if y != out[0] - 1: break
        out.insert(0, y)
    return [str(y) for y in out]


# ---------------------------------------------------------------- ticks as next_facts::ticks works them out

def fixed_text(x, dec):
    s = f"{x:,.{dec}f}"
    return s[1:] if s.startswith("-") and not any(c in "123456789" for c in s) else s   # a value that rounds to 0 has no minus


def ticks(top_value, fmt_def):
    """The axis ticks of a fact (0 left out), as next_facts::ticks gives them: their count is what a leaf names. The last is the
    first step at or past the fact, so the axis covers it; a fact below 0 gets the same steps below 0, ascending."""
    scale, dec = float(fmt_def.get("scale", 1.0)), int(fmt_def.get("dec", 0))
    end = top_value * scale
    if not (math.isfinite(end) and end != 0): raise Refused("an axis needs a fact other than 0")
    top = abs(end)
    place = 10.0 ** -dec
    if top < place * (1 - 1e-9): raise Refused("the axis is shorter than one printed place")
    target = top / 3.0
    mag = 10.0 ** math.floor(math.log10(target))
    step = next((m * mag for m in (5.0, 2.0, 1.0) if m * mag <= target * (1 + 1e-9)), mag)
    step = max(step, place)
    n = max(1, math.ceil(top / step - 1e-9))
    out = [i * step / scale for i in range(1, n + 1)]
    return [-v for v in reversed(out)] if end < 0 else out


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


def class_cuts(q, f, at, top_key, axis_key):
    """The two class cuts of a page that colours its members in three classes (the map, the rank bars): two of the axis ticks of the
    top value, so every printed cut is a ledger entry (fact:<axis_key>.tick<i>, next_facts::ticks), never a typed constant.
    f gets the axis fact (the top value's own, "axis": True, one key per section: a ledger entry is written once); returns
    {"axis": axis_key, "cuts": [i, j] (1-based tick numbers), "refs": [src, src], "values": [raw, raw], "sizes": [low, mid, high]} or None
    when the ticks cannot make three classes (fewer than two ticks or no pair that leaves every class at least
    max(2, N/10) members): the leaf then keeps its own ramp. The pair is the one whose class sizes are most even."""
    if top_key not in f: return None
    try: tk = ticks(max(at.values()), q.defs.get(q.fmts["value"], {}))
    except Refused: return None
    vals = list(at.values()); need = max(2, len(vals) // 10); best = None
    for i in range(len(tk)):
        for j in range(i + 1, len(tk)):
            sizes = [sum(v < tk[i] for v in vals), sum(tk[i] <= v < tk[j] for v in vals), sum(v >= tk[j] for v in vals)]
            if min(sizes) < need: continue
            spread = max(sizes) - min(sizes)
            if best is None or spread < best[0]: best = (spread, i, j, sizes)
    if best is None: return None
    _, i, j, sizes = best
    f[axis_key] = {**f[top_key], "axis": True}
    return {"axis": axis_key, "cuts": [i + 1, j + 1], "refs": [f"fact:{axis_key}.tick{i + 1}", f"fact:{axis_key}.tick{j + 1}"],
            "values": [tk[i], tk[j]], "sizes": sizes}


# ---------------------------------------------------------------- wording: one template, two spellings

def wording(parts):
    """A template as a wording (story.py's titles and texts): ("w", words), ("f", key), ("y", key: its year with the year word,
    as {key.t} prints it), ("n", code)."""
    out = []
    for kind, v in parts:
        out.append({"w": v, "f": "{%s}" % v, "y": "{%s.t}" % v, "n": "{name.%s}" % v}[kind])
    return "".join(out)


def segs(parts):
    """The same template as a leaf's segments (wbkit.segs)."""
    out = []
    for kind, v in parts:
        if kind == "y":  # the year's entry prints the bare year; the year word follows it, as {k.t} prints it in a wording
            out += [{"src": f"fact:{v}.t.y"}, {"word": "story.year"}]
            continue
        out.append({"w": {"w": v}, "f": {"src": f"fact:{v}"}, "n": {"name": v}}[kind])
    return out


TEMPLATE = re.compile(r"\{([fynlg]):(\w+)\}")
NOUN_SLOT = re.compile(r"\{m:(\w+)\}")

# What the text calls the members ({m:one}, {m:state} in a wording): the table's own word for its places, looked up by the main's place
# dimension in the word table (story.noun.<dim> and story.noun.<dim>.state: Eurostat's geo reads as the EU's members, the World Bank's
# country as economies, the Bank's own word for the places it lists); a dimension the table does not list takes story.noun._. Set per
# request by Req (one request a line: the child answers one at a time).
NOUN = {"one": "story.noun._", "state": "story.noun._.state", "scope": "story.scope._", "dim": "_"}   # scope: the words that name the whole set, a question h1's range (e.g. "EU member states")


def set_noun(by):
    """NOUN for a request whose main table's place dimension is `by`."""
    dim = by if isinstance(by, str) and f"story.noun.{by}" in WD.WORDS and f"story.noun.{by}.state" in WD.WORDS else "_"
    NOUN.update(dim=dim, one=f"story.noun.{dim}", state=f"story.noun.{dim}.state", scope=f"story.scope.{dim}" if f"story.scope.{dim}" in WD.WORDS else "story.scope._")


SCOPED_WORDS = ("dot.mean", "dot.legend_plain", "story.big.pace_a", "story.big.pace_b", "story.big.group_hi", "story.big.group_lo")


def scoped_word(key):
    """A fixed word that names the members' simple average, in the table's own scope word: Eurostat's geo keeps the base key (member states), the World Bank's
    country its `.country` key (economies), any other place dimension the `._` key, which names no member state."""
    if key not in SCOPED_WORDS: raise Refused(f"{key} is no scoped word")
    dim = NOUN["dim"]
    return key if dim == "geo" else f"{key}.{dim}" if f"{key}.{dim}" in WD.WORDS else f"{key}._"


def T(key, **bind):
    """A word-table template (words.zh.json story.*) as parts: {f:k} a fact's number, {y:k} its year, {n:v} a place's name,
    {l:v} a list of places' names joined by the table's join word, {g:v} plain words the request gave (a group's or an event's
    name, never with a digit), {m:one} / {m:state} the table's word for its members (NOUN); a slot's name is looked up in `bind` first (a place's
    code, a list of codes, or another fact key), else it is the fact key itself. The file holds no word of its own."""
    def noun(mo):
        if mo[1] not in NOUN: raise Refused(f"the wording {key} names no member word {mo[1]!r}")
        return WD.WORDS[NOUN[mo[1]]]
    text, out, at = NOUN_SLOT.sub(noun, WD.WORDS.raw(key)), [], 0   # the members' word first: part of the words around it
    for mo in TEMPLATE.finditer(text):
        if mo.start() > at: out.append(("w", text[at:mo.start()]))
        kind, name = mo.groups()
        v = bind.get(name, name)
        if kind == "g":
            if not isinstance(v, str) or not v or any(ch.isdigit() for ch in v): raise Refused(f"the words {v!r} are no plain words")
            out.append(("w", v))
        elif kind == "l":
            for i, c in enumerate(v):
                if i: out.append(("w", WD.WORDS["story.join"]))
                out.append(("n", c))
        else:
            out.append((kind, v))
        at = mo.end()
    if at < len(text): out.append(("w", text[at:]))
    return out


def W(t):
    return [("w", t)]


def SW(t):
    """Plain words as a leaf's segments."""
    return [{"w": t}]


def ST(key, **bind):
    """A word-table template as a leaf's segments."""
    return segs(T(key, **bind))


def note(key, word, **bind):
    """One short note over a section's picture: a number (the fact `key`, the section's own) and the words that say what it is (a
    word-table template of the section's own facts and names, never a number of its own)."""
    return {"num": f"fact:{key}", "text": ST(word, **bind)}


def ratio(q, f, name, a, b, va, vb, flip=False):
    """The short note's comparison: `a` as a multiple of `b` (op times), only where it is a plain ratio (a >= 0, b > 0); True when written.
    `flip`: for the smaller of the two (a below b), the other way round, b as a multiple of a ("the whole is 1.8 times the lowest", not
    "the lowest is 0.6 times the whole"); then the smaller must be above 0."""
    if flip: a, b, va, vb = b, a, vb, va
    if vb > 0 and va >= 0:
        f[name] = {"op": "times", "a": a, "b": b, "fmt": q.fmts["times"]}
        return True
    return False


def cmp_note(f, k):
    """The quantity relation a note states with fact k (wbkit.cmp_mark, layer 1's quantity check): its own definition's two operands, a
    quotient for op times, a difference for op minus."""
    d = f[k]
    return {"rel": {"times": "times", "minus": "diff"}[d["op"]], "a": f"fact:{d['a']}", "b": f"fact:{d['b']}"}


def versus(q, f, tag, a, b, va, vb, only_up=False):
    """How far the value of fact `a` stands from the value of fact `b`, as one more fact of the section: (kind, up, name) or None.
    A percent measure: the gap in percentage points (op minus, the larger less the smaller, the page's change format); any other unit: the
    larger as a multiple of the smaller (op times, only a plain ratio, the smaller above 0). `up` is whether a is the larger. None
    where the two print alike (a gap that prints 0, a multiple that prints 1.0), where the multiple is no plain ratio, or (only_up) where a is
    the smaller: the caller keeps its plain note, no number is made up."""
    if va == vb or (only_up and va < vb): return None
    up, name = va > vb, f"vs_{tag}"
    if (q.defs.get(q.fmts["value"]) or {}).get("suffix", "").strip() == "%":
        if printed(q, abs(va - vb), q.fmts.get("delta") or q.fmts["value"]) == 0: return None
        f[name] = {"op": "minus", "a": a if up else b, "b": b if up else a, "fmt": q.change}
        return "pp", up, name
    big, small = max(va, vb), min(va, vb)
    if small <= 0 or printed(q, big / small, q.fmts["times"]) <= 1: return None
    return ("x", up, name) if ratio(q, f, name, a, b, va, vb, flip=not up) else None


def compared(q, f, tag, base, num, a, b, va, vb, only_up=False, mean=False, **bind):
    """A short note that says where its number stands against a reference: the plain note `base` (its words say what the number is) becomes
    "<what it is>, <higher/lower by N points | N times the reference>" when versus() finds a number; else it stays as it was."""
    v = versus(q, f, tag, a, b, va, vb, only_up)
    if not v: return note(num, base, **bind)
    kind, up, name = v
    return note(num, f"{base}{'_m' if mean else ''}_{kind}_{'up' if up else 'dn'}", rv=b, d=name, **bind)


def to_average(q, f, base, num, d, avg, avg_key, avg_facts, n, **bind):
    """A change note set against the members' average change: the plain note `base` (its number the fact `num`, the mover's change `d`)
    becomes "<base>, N times the average" (word `<base>_ref`, fact k_<num> = num over avg_key, op times) when the mover moved more than
    the average, else "<base>, the average is N times it" (`<base>_ref_lo`, avg_key over num: the larger is the one said to be N times,
    as ratio() flips). `d` and `avg` are the two changes in one reading (both signed, or both the size in the mover's direction); `avg` is
    the plain mean over `n` members, its facts `avg_facts` (avg_key among them) declared only when the note uses them. The note stays as it
    was and declares nothing when fewer than MEAN_MIN members feed the mean, the mean is 0 (the shared tolerance), it went the other way
    from the mover's (a multiple of an average that moved the other way would mislead), the multiple prints as 1 or less (it says nothing),
    or the word table holds no such variant of `base`."""
    if n < MEAN_MIN or abs(avg) <= 1e-9 * max(abs(d), 1.0) or d * avg <= 0: return note(num, base, **bind)
    over = abs(d) >= abs(avg)
    word = f"{base}_ref" if over else f"{base}_ref_lo"
    big, small = (abs(d), abs(avg)) if over else (abs(avg), abs(d))
    if word not in WD.WORDS or printed(q, big / small, q.fmts["times"]) <= 1: return note(num, base, **bind)
    k = f"k_{num}"
    f.update(avg_facts)
    f[k] = {"op": "times", "a": num if over else avg_key, "b": avg_key if over else num, "fmt": q.fmts["times"]}
    return note(num, word, k=k, **bind)


def plain_ends(hi, lo):
    """The suffix of a highest-and-lowest headline: "" (the words with a verb before each number, "reaches N", "only N") when both values
    are above 0, else "_nov" (the same numbers with no verb: "reaches" or "only" before a value of 0 or below would mislead)."""
    return "" if hi > 0 and lo > 0 else "_nov"


def clamp(x):
    return max(0.0, min(1.0, x))


# ---------------------------------------------------------------- the request

# The short name a chart's head prints for the main table's measure (words.short_measure: the word table's reviewed
# measure.short, kept there so a page that is no findings page, as scmp's source line, reads it without importing this file).
short_measure = WD.short_measure


class Req:
    def __init__(q, r):
        q.rows = r.get("rows") or []
        m = r.get("main") or {}
        q.table, q.by, q.fixed = m.get("table"), m.get("by"), dict(m.get("filter") or {})
        if not q.table or not q.by: raise Refused("findings: the request names no main table or place dimension")
        set_noun(q.by)   # the members' word in the text, by the table's place dimension
        q.whole = m.get("whole")
        q.members = [c for c in (m.get("members") or codes_of(q.rows, q.table, q.by, q.fixed)) if c != q.whole]
        q.members_given = bool(m.get("members"))   # layer 1 declared the field (the members it counts, ranks and averages over); else every code the rows hold, aggregates among them
        q.target = r.get("target")
        q.fmts = r.get("fmts") or {}
        q.defs = {**(r.get("fmt_defs") or {}), **(r.get("chain_fmts") or {})}
        for k in ("value", "year", "times"):
            if not q.fmts.get(k): raise Refused(f"findings: the request gives no {k} format")
        # a difference or a pace of the measure (a share's in percentage points): its own format when the request gives one
        q.change = q.fmts.get("delta") or q.fmts["value"]
        q.words = r.get("words") or {}
        us = q.words.get("unit_src")
        if us is not None and not (isinstance(us, str) and us.startswith("name:unit_short_zh:")): raise Refused("findings: the unit's name entry is no name:unit_short_zh: entry")
        # the measure's words may hold a digit (a table's reviewed name, "65 and over") where the word table gives the table a reviewed short
        # name with none (words.short_measure): the page then names the measure by that short name alone and never prints the words; a
        # digit in words that would print is refused as before
        short = short_measure(q.table)
        for k in ("measure", "unit"):
            if not q.words.get(k): raise Refused(f"findings: the request gives no {k} words")
            if any(ch.isdigit() for ch in q.words[k]) and not (k == "unit" and us) and not (k == "measure" and short): raise Refused(f"findings: the {k} words hold a digit")
        # the unit as a leaf's segments: its words, or (a name with a digit) the unit table's name entry, which layer 1 holds to the table
        q.unit = [{"src": us}] if us else SW(q.words["unit"])
        # the measure as a chart's head names it: the family's short name for the main table, else the request's measure words
        q.head_name = short or q.words["measure"]
        # the measure as a title's words name it: the request's words, else (they hold a digit) the short name
        q.measure_words = q.head_name if any(ch.isdigit() for ch in q.words["measure"]) else q.words["measure"]
        q.chain = r.get("chain")
        pts = r.get("points") or {}
        q.points = {c: tuple(v) for c, v in pts.items() if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)} if isinstance(pts, dict) else {}
        q.panel = {c: series(q.rows, q.table, q.by, c, q.fixed) for c in q.members}
        q.panel = {c: s for c, s in q.panel.items() if s}
        q.named = [c for c in dict.fromkeys(m.get("named") or []) if c in q.panel]   # (12-06) the places the question names, among the members the rows hold
        q.view = False   # a view of a wide field cut to its named places (named_view): the short-field angles read it
        # (12-06) the field layer 1 gives beside a main of named places (recipe page_short3 wants all_places, src/next_run.rs field_input): the whole
        # table's members, read only by the skeleton sections that need the whole (field_view); the main, its members and panel stay the named places
        fd = r.get("field") if isinstance(r.get("field"), dict) else {}
        q.field = [c for c in dict.fromkeys(fd.get("members") or []) if isinstance(c, str) and c != q.whole]
        q.fpanel = {c: s for c, s in ((c, series(q.rows, q.table, q.by, c, q.fixed)) for c in q.field) if s}
        q.wseries = series(q.rows, q.table, q.by, q.whole, q.fixed) if q.whole else {}
        g = r.get("groups") if isinstance(r.get("groups"), dict) else {}
        q.groups = [x for x in (g.get("groups") or []) if isinstance(x, dict) and x.get("id") and x.get("name_zh") and isinstance(x.get("members"), list)]
        q.moved = [x for x in (g.get("moved") or []) if isinstance(x, dict) and x.get("code") and x.get("from_zh") and x.get("to_zh")]
        q.events = [x for x in (r.get("events") or []) if isinstance(x, dict) and x.get("name_zh") and x.get("from") and x.get("to")]
        q.question = r.get("question") if isinstance(r.get("question"), str) else ""
        lb = r.get("labels")   # (12-06) optional: the codes that hold a reviewed Chinese name (layer 1's leaf labels); absent: every code is taken to be named
        q.labels = set(lb) if isinstance(lb, (dict, list)) else None
        q.label_names = dict(lb) if isinstance(lb, dict) else None   # code -> name, where the request gives the names (their widths pick the map device)
        q.dots_max = DOTS_MAX   # the rows a change-dots picture draws at most (the single-column story draws every member: COLUMN_DOTS)
        q.dots_keep = ()        # members a change-dots picture of fewer rows than members draws besides its two ends (the page's subject: zoom_movers)
        q.illus = {}   # {angle: the subject the opening picture draws}, set by each angle that has one (illus_*); compose hands the lead's on
        # the measure a block shows: the main table at its fixed dimensions (what "the same measure" means in shows)
        q.measure = q.table + "".join(f"|{k}={v}" for k, v in sorted(q.fixed.items()))

    def shows(q, when, shape):
        """One entry of what a block shows (a part's "shows"): the measure, the year or the span ("y0-y1") it reads, and the shape
        of its answer (SHAPES). Two blocks with one entry in common answer one question (same_question)."""
        if shape not in SHAPES: raise Refused(f"findings: {shape!r} is no shape a block shows")
        return {"measure": q.measure, "when": str(when), "shape": shape}

    def asked(q, angle):
        """The first of the angle's question words (words.zh.json story.ask.<angle>, "|" between them) the question holds, or None."""
        return next((w for w in WD.WORDS.get(f"story.ask.{angle}", "").split("|") if w and w in q.question), None)

    def mean(q, codes, year, fmt=None):
        """The members' simple mean at a year (next_facts mean over a list of codes); its time names the year a rate reads."""
        return {"op": "mean", "table": q.table, "filter": {**q.fixed, q.by: sorted(codes)}, "within": year, "time": year,
                "fmt": fmt or q.fmts["value"]}

    def target_ref(q):
        """({goal: query}, ref) of the registered target as a reference line (dot_strip refs, kind target): its label the
        target's place name and year in the words' frame (story.ref.target), both from the request's target row; None with none."""
        g = q.goal()
        place = (q.target or {}).get("filter", {}).get(q.by) if g else None
        if not place: return None
        return {"goal": g[2]}, {"kind": "target", "text": "fact:goal", "label": ST("story.ref.target", w=place)}

    def filt(q, code):
        return {**q.fixed, q.by: code}

    def value(q, code, year, fmt=None):
        return {"table": q.table, "filter": q.filt(code), "time": year, "fmt": fmt or q.fmts["value"]}

    def goal(q):
        """(value, year, query) of the target row, or None."""
        t = q.target
        if not t: return None
        hits = [r for r in q.rows if r.get("table") == t.get("table") and str(r.get("time")) == str(t.get("time"))
                and all((r.get("dims") or {}).get(k) == v for k, v in (t.get("filter") or {}).items())]
        if len(hits) != 1 or number(hits[0].get("value")) is None: return None
        return number(hits[0]["value"]), str(t["time"]), {"table": t["table"], "filter": dict(t.get("filter") or {}),
                                                          "time": str(t["time"]), "fmt": q.fmts["value"]}

# ---------------------------------------------------------------- the opening picture's subject
# The lead finding's own rows as the subject the illustration child (runtime/illus_hero/run_hero.py) draws: the values the angle's leaf
# reads (at the year it reads them, in the page's units: the value format's scale), nothing retyped. An angle with no sensible subject
# sets none; compose then adds no `picture` and the picture is drawn as before. The family and the measure are the caller's.
ILLUS_MEMBERS = (3, 60)   # members a tally, a rank or a pair draws (run_hero members_of)
ILLUS_YEARS = (4, 30)     # years a series draws (the layout's series min and max)


def illus_value(q, v):
    """A row's value in the page's units (the value format's scale), without float noise."""
    return round(v * float(q.defs.get(q.fmts["value"], {}).get("scale", 1)), 9)


def illus_members(q, at):
    """[{"code", "value"}] of {code: value} in the page's units, by code; None outside the picture's member range."""
    if not ILLUS_MEMBERS[0] <= len(at) <= ILLUS_MEMBERS[1]: return None
    return [{"code": c, "value": illus_value(q, at[c])} for c in sorted(at)]


def illus_lit(members, op, ref):
    """The codes a threshold rule lights (lt: below ref, ge: at or above it)."""
    return sorted(m["code"] for m in members if (m["value"] < ref if op == "lt" else m["value"] >= ref))


def illus_tally(q, at, year):
    """{"members", "rule", "declared"}: the members at `year` against the line the page draws, the registered target, else the whole's
    value at that year; None with neither, or when the rule lights none or all of them (no count to draw)."""
    ms = illus_members(q, at)
    g = q.goal()
    line = g[0] if g else (q.wseries[year][0] if q.whole and year in q.wseries else None)
    if ms is None or line is None: return None
    ref = illus_value(q, line)
    n = len(illus_lit(ms, "lt", ref))
    if not 0 < n < len(ms): return None
    return {"members": ms, "rule": {"op": "lt", "ref": ref}, "declared": {"count": n, "total": len(ms)}}


def illus_top_class(q, at, cc):
    """The members the highest of the three classes holds (at or above the upper cut) as a tally in the etching's look: the cut is one of the
    axis ticks class_cuts chose, so the lit count is the count the page prints for that class. None without cuts, outside the picture's member
    range, when no member or every member is lit, or past what the etching's nearest ridge holds (illus_hero reads that, 14)."""
    if cc is None: return None
    ms = illus_members(q, at)
    if ms is None: return None
    ref = illus_value(q, cc["values"][1])
    n = len(illus_lit(ms, "ge", ref))
    if not 0 < n < len(ms) or n > 14: return None
    return {"members": ms, "rule": {"op": "ge", "ref": ref}, "declared": {"count": n, "total": len(ms)}, "look": "etch"}


def illus_pair(q, at):
    """{"members"} of the members at the last year (the highest and the lowest are the pair); None unless the highest is above the lowest."""
    ms = illus_members(q, at)
    if ms is None or min(m["value"] for m in ms) < 0 or max(m["value"] for m in ms) <= min(m["value"] for m in ms): return None
    return {"members": ms}


def illus_series(q, vals, split):
    """{"series", "split", "declared"} of {year: value} with the years from `split` on lit (the last ILLUS_YEARS[1] years when there are more);
    None when it leaves no year before or none from the split."""
    ys = sorted(vals, key=int)[-ILLUS_YEARS[1]:]
    lit = [y for y in ys if int(y) >= split]
    if len(ys) < ILLUS_YEARS[0] or not 0 < len(lit) < len(ys): return None
    return {"series": [{"t": int(y), "value": illus_value(q, vals[y])} for y in ys], "split": split,
            "declared": {"count": len(lit), "total": len(ys)}}


# A rate (a measure whose value prints with the percent sign, layer 1's fmt_defs suffix "%") read off one member may also be drawn as a share
# of PROPORTION_FIGURES figures (a classroom), K = N x share half to even: run_hero recounts it from Decimal(repr(share)) and refuses another
# count; a K of 0 or N has nothing to count and gives no proportion. It is a key beside the angle's own subject, never in its place: the
# child draws it only where the topic's renderer is the scene renderer, and the angle's own subject everywhere else.
PROPORTION_FIGURES = 30
MEASURE_SLOT = "<measure>"   # the caption's place for the measure's name: a {"slot": "measure"} segment story.py fills from the page's kicker


def proportion_count(share, n):
    """K of n figures for a share, half to even on the share's decimal value as written (run_hero.proportion_flags' own rule)."""
    from decimal import Decimal, ROUND_HALF_EVEN
    return int((Decimal(repr(share)) * n).to_integral_value(rounding=ROUND_HALF_EVEN))


def illus_proportion(q, c):
    """{"share", "figures", "declared": {"count", "total"}} (the subject's "proportion") of a finding whose claim (the lead section's title) names one
    member and prints its value: a value fact of the main table read off that member at a year (no op), on a measure that is a rate.
    The share is that member's row at that year in the page's units over 100, nothing retyped; the page prints the fact, never K. None
    otherwise: a measure that is no rate (a money unit, a count), a claim naming no member or more than one, a number that is no value
    (a position, a change, a multiple), a share off 0..1, or a K of 0 or of every figure."""
    if (q.defs.get(q.fmts["value"]) or {}).get("suffix", "").strip() != "%": return None
    named = [v for kind, v in c["claim"]["head"] if kind == "n"]
    num = c["claim"]["num"]
    if len(set(named)) != 1 or not num.startswith("fact:"): return None
    code, f = named[0], c["facts"].get(num[len("fact:"):]) or {}
    if f.get("op", "value") != "value" or f.get("table") != q.table or (f.get("filter") or {}).get(q.by) != code: return None
    cell = q.panel.get(code, {}).get(str(f.get("time")))
    if cell is None or number(cell[0]) is None: return None
    share = round(illus_value(q, number(cell[0])) / 100, 12)
    if not 0.0 <= share <= 1.0: return None
    k = proportion_count(share, PROPORTION_FIGURES)
    if not 0 < k < PROPORTION_FIGURES: return None
    return {"share": share, "figures": PROPORTION_FIGURES, "declared": {"count": k, "total": PROPORTION_FIGURES}}


# ---------------------------------------------------------------- the angles

def paces(s):
    """(years in the end run, past avg, recent, best step and its year) of a {year: (v, src)} series."""
    ys = run_years(s)
    v = {y: s[y][0] for y in ys}
    first, last = ys[0], ys[-1]
    span = int(last) - int(first)
    past = (v[last] - v[first]) / span
    r0 = str(int(last) - RECENT)
    recent = (v[last] - v[r0]) / RECENT
    steps = {ys[i]: v[ys[i]] - v[ys[i - 1]] for i in range(1, len(ys))}
    best_y = max(steps, key=lambda y: (steps[y], -int(y)))
    return ys, past, recent, steps[best_y], best_y


def angle_path(q):
    g = q.goal()
    if not g: return None, "no target row"
    if not q.whole or len(run_years(q.wseries)) < MIN_YEARS: return None, f"the whole has fewer than {MIN_YEARS} years in a row"
    gv, gy, gq = g
    ys, past, recent, best, best_y = paces(q.wseries)
    first, last = ys[0], ys[-1]
    now = q.wseries[last][0]
    if int(gy) <= int(last): return None, "the target year is not after the last year"
    up = gv > now
    if not up: return None, "the target is not above the last value (a falling path draws on another angle)"
    if min(past, recent, best) <= 0: return None, "a pace is not above 0"
    n = int(gy) - int(last)
    runs = {"p_best": now + best * n, "p_recent": now + recent * n, "p_past": now + past * n}
    top = max([gv] + list(runs.values()))
    f = {"now": q.value(q.whole, last), "first": q.value(q.whole, first), "rec0": q.value(q.whole, str(int(last) - RECENT)),
         "goal": gq,
         "past": {"op": "per_year", "a": "now", "b": "first", "fmt": q.change},
         "recent": {"op": "per_year", "a": "now", "b": "rec0", "fmt": q.change},
         "best": {"op": "step_max", "table": q.table, "filter": q.filt(q.whole), "from": first, "to": last, "fmt": q.change},
         "p_past": {"op": "line_at", "start": "now", "rate": "past", "at": gy, "fmt": q.fmts["value"]},
         "p_recent": {"op": "line_at", "start": "now", "rate": "recent", "at": gy, "fmt": q.fmts["value"]},
         "p_best": {"op": "line_at", "start": "now", "rate": "best", "at": gy, "fmt": q.fmts["value"]}}
    # the axis runs to the highest value drawn: a fact of its own key (another finding may declare the same fact with no axis)
    top_key = max(["goal", "p_best", "p_recent", "p_past"], key=lambda k: gv if k == "goal" else runs[k])
    f["path_top"] = {**f[top_key], "axis": True}
    short = runs["p_best"] < gv
    if short:
        title = T("story.path.short")
        surprise, size = 1.0, clamp((gv - runs["p_best"]) / max(gv - now, 1e-9))
    else:
        f["when"] = {"op": "reach_year", "start": "now", "rate": "best", "target": "goal", "fmt": q.fmts["year"]}
        reached = [k for k in ("p_past", "p_recent") if runs[k] >= gv]
        if reached:
            k = reached[0]
            title = T("story.path.reach_past" if k == "p_past" else "story.path.reach_recent")
            surprise, size = 0.3, clamp((runs[k] - gv) / max(gv - now, 1e-9))
        else:
            title = T("story.path.when")
            surprise, size = 0.7, clamp((gv - runs["p_recent"]) / max(gv - now, 1e-9))
    text = T("story.path.text")
    s = q.wseries
    tk = ticks(top, q.defs.get(q.fmts["value"], {}))
    data = {"title": SW(q.head_name), "unit": q.unit,
            "series": {"code": q.whole, "points": [s[y][1] for y in ys], "start_text": lab(q, f, "first"), "end_text": lab(q, f, "now")},
            "target": {"year": "fact:goal.t.y", "text": lab(q, f, "goal"), "label": ST("story.target")},
            "runs": [{"text": lab(q, f, "p_best"), "label": ST("story.run.best")},
                     {"text": lab(q, f, "p_recent"), "label": ST("story.run.recent")},
                     {"text": lab(q, f, "p_past"), "label": ST("story.run.past")}],
            "axis": {"ticks": [f"fact:path_top.tick{i}" for i in range(1, len(tk) + 1)], "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1))},
            "periods": [f"period:{q.table}:{y}" for y in ys],
            "footnote": ST("story.path.foot")}
    if short:
        f["gap"] = {"op": "minus", "a": "goal", "b": "p_best", "fmt": q.change}
        data["gap_label"] = ST("story.gap", g="gap")
    anns = []  # a note adds what the title and the text do not print: the gap each slower pace leaves to the target
    for run, key in (("p_recent", "gap_recent"), ("p_past", "gap_past")):
        if runs[run] < gv:
            f[key] = {"op": "minus", "a": "goal", "b": run, "fmt": q.change}
            anns.append(note(key, f"story.note.path.{key}"))
    sturdy = clamp(len(ys) / 15)
    q.illus["path"] = {"path": {"from": illus_value(q, q.wseries[first][0]), "now": illus_value(q, now), "goal": illus_value(q, gv)}}
    return {"angle": "path", "shows": [q.shows(f"{first}-{gy}", "path")], "about": [], "layer": "target_path", "kicker": T("story.path.kicker"), "title": title, "text": text, "facts": f, "data": data,
            "claim": {"num": "fact:p_best", "head": T("story.path.claim")}, "notes": ["scenario"], "last": "now",
            "anns": anns,
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3)},
            "summary": "even the best single year's rise repeated every year falls short of the target" if short else
                    "the target year under three paces: which pace gets there"}, None


def angle_need(q):
    g = q.goal()
    if not g: return None, "no target row"
    if not q.whole or len(run_years(q.wseries)) < MIN_YEARS: return None, f"the whole has fewer than {MIN_YEARS} years in a row"
    gv, gy, gq = g
    ys, past, recent, best, best_y = paces(q.wseries)
    first, last = ys[0], ys[-1]
    now = q.wseries[last][0]
    if int(gy) <= int(last) or gv <= now: return None, "the target is not above the last value after the last year"
    if past <= 0: return None, "the past pace is not above 0"
    need = (gv - now) / (int(gy) - int(last))
    ratio = need / past
    f = {"now": q.value(q.whole, last), "first": q.value(q.whole, first), "goal": gq, "need_top": {**gq, "axis": True},
         "past": {"op": "per_year", "a": "now", "b": "first", "fmt": q.change},
         "need": {"op": "per_year", "a": "goal", "b": "now", "fmt": q.change},
         "need_x": {"op": "times", "a": "need", "b": "past", "fmt": q.fmts["times"]},
         "p_past": {"op": "line_at", "start": "now", "rate": "past", "at": gy, "fmt": q.fmts["value"]},
         "gap_now": {"op": "minus", "a": "goal", "b": "now", "fmt": q.change},
         "rec0": q.value(q.whole, str(int(last) - RECENT)),  # the notes: the recent pace and the best year, which the title and the text do not print
         "recent": {"op": "per_year", "a": "now", "b": "rec0", "fmt": q.change},
         "best": {"op": "step_max", "table": q.table, "filter": q.filt(q.whole), "from": first, "to": last, "fmt": q.change}}
    title, text = T("story.need.title"), T("story.need.text")
    tk = ticks(gv, q.defs.get(q.fmts["value"], {}))
    data = {"title": SW(q.head_name), "unit": q.unit,
            "axis": {"ticks": [f"fact:need_top.tick{i}" for i in range(1, len(tk) + 1)], "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)), "from_zero": True},
            "now": {"text": lab(q, f, "now"), "at": q.wseries[last][1], "label": ST("story.now")},
            "marks": [{"text": lab(q, f, "p_past"), "label": ST("story.run.past")}],
            "target": {"text": lab(q, f, "goal"), "label": ST("story.target_year")},
            }
    if now + past * (int(gy) - int(last)) < gv:  # the leaf takes a gap's words only when no mark reaches the target
        data["gap_label"] = ST("story.gap", g="gap_now")
    size = clamp((ratio - 1) / 3)
    surprise = 1.0 if need > best else 0.6
    sturdy = clamp(len(ys) / 15)
    q.illus["need"] = {"path": {"from": illus_value(q, q.wseries[first][0]), "now": illus_value(q, now), "goal": illus_value(q, gv)}}
    return {"angle": "need", "shows": [q.shows(last, "need")], "about": [], "layer": "gap_axis", "kicker": T("story.need.kicker"), "title": title, "text": text, "facts": f, "data": data,
            "claim": {"num": "fact:need_x", "head": T("story.need.claim")}, "notes": ["scenario"], "last": "now",
            "anns": [note("recent", "story.note.need.recent"), note("best", "story.note.need.best", y="best")],
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "ratio": round(ratio, 3)},
            "summary": "the pace a year the target needs, against the past average pace"}, None


def common_ends(q):
    """The first and last year every member has (the panel's span), or None."""
    if len(q.panel) < 2: return None
    years = set.intersection(*(set(s) for s in q.panel.values()))
    if len(years) < 2: return None
    ys = sorted(years)
    return ys[0], ys[-1]


def angle_spread(q):
    ends = common_ends(q)
    if not ends: return None, "fewer than two members with two common years"
    y0, y1 = ends
    if len(q.panel) < 2 * GROUP_K: return None, f"fewer than {2 * GROUP_K} members"
    ch = {c: s[y1][0] - s[y0][0] for c, s in q.panel.items()}
    up = sorted([c for c in ch if ch[c] > 0], key=lambda c: -ch[c])[:ROWS_MAX]
    down = sorted([c for c in ch if ch[c] < 0], key=lambda c: ch[c])[:ROWS_MAX]
    start = sorted(q.panel, key=lambda c: -q.panel[c][y0][0])
    top, low = start[:GROUP_K], start[-GROUP_K:]
    top_ch = sum(ch[c] for c in top) / GROUP_K
    low_ch = sum(ch[c] for c in low) / GROUP_K
    caught = low_ch > top_ch
    members = sorted(q.panel)
    f = {"lowg": {"op": "group_change", "table": q.table, "filter": q.fixed, "by": q.by, "from": y0, "to": y1, "part": "bottom",
                  "k": GROUP_K, "fmt": q.change},
         "topg": {"op": "group_change", "table": q.table, "filter": q.fixed, "by": q.by, "from": y0, "to": y1, "part": "top",
                  "k": GROUP_K, "fmt": q.change},
         "y0": q.value(members[0], y0), "y1": q.value(members[0], y1)}
    rows = {}
    for side, cs in (("up", up), ("down", down)):
        rows[side] = []
        for c in cs:
            a, b, d = f"a_{c.lower()}", f"b_{c.lower()}", f"d_{c.lower()}"
            f[a], f[b] = q.value(c, y0), q.value(c, y1)
            f[d] = {"op": "minus", "a": b, "b": a, "fmt": q.change}
            rows[side].append({"label": [{"name": c}], "a": cell_src(q, a, q.fmts["value"]), "b": cell_src(q, b, q.fmts["value"]), "change": [{"src": f"fact:{d}"}]})
    # the groups are named, never counted in words: a count would be a number no fact prints
    title = T("story.spread.caught" if caught else "story.spread.not")
    text = T("story.spread.text", low=sorted(low), top=sorted(top))
    if not up or not down:
        # a column with no rows is refused by the leaf: one side only is a page of the ends instead
        return None, "every member moved the same way (one column would be empty)"
    data = {"up": {"title": ST("story.up"), "rows": rows["up"]}, "down": {"title": ST("story.down"), "rows": rows["down"]},
            "footnote": ST("story.span")}
    size = clamp(abs(low_ch - top_ch) / max(abs(top_ch), abs(low_ch), 1e-9))
    surprise = 0.9 if not caught else 0.5
    sturdy = clamp(len(q.panel) / 20) * clamp((int(y1) - int(y0)) / 10)
    key = "lowg" if caught else "topg"
    # the two notes against the members' mean change over the span (the mean at the last year less the mean at the first: every member has both)
    avg = {"sp_m0": q.mean(members, y0), "sp_m1": q.mean(members, y1), "sp_mch": {"op": "minus", "a": "sp_m1", "b": "sp_m0", "fmt": q.change}}
    mch = sum(ch.values()) / len(ch)
    def spread_note(base, c):
        if len(members) >= MEAN_MIN and ch[c] * mch < 0 and printed(q, abs(mch), q.change) != 0 and f"{base}_opp" in WD.WORDS:
            # the mean went the other way: no multiple of it (it would mislead); the note says the mean's own change that way (its size)
            if mch > 0: f.update(avg); m = "sp_mch"
            else: f.update({"sp_m0": avg["sp_m0"], "sp_m1": avg["sp_m1"], "sp_mdn": {"op": "minus", "a": "sp_m0", "b": "sp_m1", "fmt": q.change}}); m = "sp_mdn"
            return note(f"d_{c.lower()}", f"{base}_opp", c=c, m=m)
        return to_average(q, f, base, f"d_{c.lower()}", ch[c], mch, "sp_mch", avg, len(members), c=c)
    anns = [spread_note(base, c) for base, c in (("story.note.spread.rise", up[0]), ("story.note.spread.fall", down[0]))]
    return {"angle": "spread", "shows": [q.shows(f"{y0}-{y1}", "change")], "about": [up[0], down[0]], "layer": "winners_losers", "kicker": T("story.spread.kicker"), "title": title, "text": text, "facts": f,
            "anns": anns,
            "data": data, "claim": {"num": f"fact:{key}", "head": T("story.spread.claim_low" if caught else "story.spread.claim_top")}, "notes": [], "members": True, "last": "y1",
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "caught_up": caught},
            "summary": "the lowest at the start caught up with the highest" if caught else "the lowest at the start did not catch up"}, None


def line_rows(q, parts, values, years):
    """How many rows a template line takes in pair_bars at its narrowest picture (the width knob's floor, the story page's label size):
    each number as its format prints it (the change format's scale, places and unit), each year as the year and its word; words as they are."""
    import pair_bars as PB   # the leaf's own knobs and text measure (wbkit.lay): the line breaks as the leaf will break it
    K = PB.K
    sg = []
    for kind, v in parts:
        if kind == "w": sg.append((v, None))
        elif kind == "f":
            d = q.defs.get(q.change, {})
            sg.append((f"{values[v] * float(d.get('scale', 1)):,.{int(d.get('dec', 0))}f}{d.get('suffix', '')}", "x"))
        elif kind == "y": sg += [(str(years[v]), "x"), (WD.WORDS["story.year"], None)]
        else: sg.append((str(v), None))
    width = PB.prod.KNOBS["pair_bars"]["width"][1][0]
    return len(K.lay(sg, LINE_SIZE, width - 16))


def angle_level(q):
    """The members' simple mean at the first and the last year they all share as two bars from zero and the difference between them
    (pair_bars, pair_by=period): the whole picture of a change in one number before the members are told one by one. Facts: the two
    means (lv0, lv1: op mean), the larger less the smaller (lv_d: op minus), the axis fact of the larger mean (lv_ax: "axis", its ticks
    are the lines), one member's two values for the years' own entries (lv_y0, lv_y1). Nothing is printed that is no entry."""
    ends = common_ends(q)
    if not ends: return None, "fewer than two members with two common years"
    y0, y1 = ends
    members = sorted(q.panel)
    if len(members) < LEVEL_MIN: return None, f"fewer than {LEVEL_MIN} members for a simple mean"
    m0 = sum(q.panel[c][y0][0] for c in members) / len(members)
    m1 = sum(q.panel[c][y1][0] for c in members) / len(members)
    if min(m0, m1) < 0 or any(q.panel[c][y][0] < 0 for c in members for y in (y0, y1)): return None, "a value below 0 (a bar starts at 0)"
    if max(m0, m1) <= 0: return None, "the mean is 0 at both ends"
    up = m1 >= m0
    f = {"lv0": q.mean(members, y0), "lv1": q.mean(members, y1), "lv_y0": q.value(members[0], y0), "lv_y1": q.value(members[0], y1)}
    f["lv_d"] = {"op": "minus", "a": "lv1" if up else "lv0", "b": "lv0" if up else "lv1", "fmt": q.change}
    if printed(q, abs(m1 - m0), q.change) == 0: return None, "the mean's change prints as 0"
    data = {"title": SW(q.head_name), "unit": q.unit, "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"],
            "rows": [{"code": "level", "a_text": lab(q, f, "lv0"), "b_text": lab(q, f, "lv1"),
                      "diff": [{"w": WD.WORDS["story.level.up" if up else "story.level.down"]}, {"src": "fact:lv_d"}]}],
            "footnote": ST("story.risk.simple_mean")}
    # (11-28, a judge found the bracket's difference only restates the bars) the line under the bars says what the mean's change hides
    # where it does: the highest and the lowest member at the last year stand further apart than the mean moved (two value facts of
    # this section, their minus; printed, the gap is the larger), else no line
    hi1 = max(members, key=lambda c: (q.panel[c][y1][0], c)); lo1 = min(members, key=lambda c: (q.panel[c][y1][0], c))
    gap1 = q.panel[hi1][y1][0] - q.panel[lo1][y1][0]
    # The line is optional: where it would take more than LINE_ROWS rows at the narrowest picture the leaf draws (a long unit after
    # each number), it is left out before any of its facts is declared, and the leaf data says so (data "omitted": the page marks
    # its section, data-omitted), so nothing is declared and not printed
    if hi1 != lo1 and printed(q, gap1, q.change) > printed(q, abs(m1 - m0), q.change):
        # (11-29, a judge read "the mean rose only N" as the headline's number restated) the line sets the gap against the mean's change as
        # a multiple (gap over the change, op times) and no longer prints the headline's change; where that is no plain ratio, the old words
        x = plain_times(q, gap1, abs(m1 - m0))
        parts = (T("story.level.note_" + ("up" if up else "down") + "_x", y="lv_y1", gap="lv_gap", k="lv_gk") if x else
                 T("story.level.note_" + ("up" if up else "down"), d="lv_d", y="lv_y1", gap="lv_gap"))
        rows_n = line_rows(q, parts, {"lv_d": abs(m1 - m0), "lv_gap": gap1, "lv_gk": gap1 / abs(m1 - m0)}, {"lv_y1": y1})
        if rows_n <= LINE_ROWS:
            f["lv_hi"], f["lv_lo"] = q.value(hi1, y1), q.value(lo1, y1)
            f["lv_gap"] = {"op": "minus", "a": "lv_hi", "b": "lv_lo", "fmt": q.change}
            if x: f["lv_gk"] = {"op": "times", "a": "lv_gap", "b": "lv_d", "fmt": q.fmts["times"]}
            data["lines"] = [segs(parts)]
            if x: data["lines_cmp"] = [cmp_note(f, "lv_gk")]   # the gap as a multiple of the mean's change: layer 1's quotient check
        else:
            data["omitted"] = [{"what": "level_line", "why": "too_long"}]   # no digit: the page carries it as an attribute (story.py data-omitted)
    try: tk = ticks(max(m0, m1), q.defs.get(q.fmts["value"], {}))
    except Refused: tk = []
    style = {"pair_bars": {"pair_by": "period", "end_bracket": "on"}}
    if tk:   # the ticks are the larger mean's: the lines stand at them and the axis runs one step past the top one
        f["lv_ax"] = {**f["lv1" if up else "lv0"], "axis": True}
        data["axis"] = {"ticks": [f"fact:lv_ax.tick{i}" for i in range(1, len(tk) + 1)]}
        style["pair_bars"]["axis_max"] = "top"
    at_last = {c: q.panel[c][y1][0] for c in members}
    ill = illus_top_class(q, at_last, class_cuts(q, {"_t": {}}, at_last, "_t", "_x"))   # a throwaway axis fact: only the cut values are read
    if ill: q.illus["level"] = ill
    k = "up" if up else "down"
    size = clamp(abs(m1 - m0) / max(m0, m1))
    surprise = 0.4
    sturdy = clamp(len(members) / 20) * clamp((int(y1) - int(y0)) / 10)
    return {"angle": "level", "shows": [q.shows(f"{y0}-{y1}", "level")], "about": [], "layer": "pair_bars", "kicker": T("story.level.kicker"),
            "title": T(f"story.level.title_{k}", y0="lv_y0", y1="lv_y1", m1="lv1", d="lv_d"), "text": T("story.level.text"), "facts": f, "data": data,
            "style": style, "claim": {"num": "fact:lv_d", "head": T(f"story.level.claim_{k}")}, "notes": [], "members": True, "last": "lv_y1", "anns": [],
            "risks": [ST("story.risk.simple_mean")], "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "up": up},
            "summary": "the members' simple mean at the first and the last year, and the difference"}, None


def angle_ends(q):
    if short_field(q): return None, "a short field's ends are its rank (the rank angle)"
    ends = common_ends(q)
    if not ends: return None, "fewer than two members with two common years"
    y1 = ends[1]
    at = {c: s[y1][0] for c, s in q.panel.items() if y1 in s}
    hi = max(at, key=lambda c: (at[c], c))
    lo = min(at, key=lambda c: (at[c], c))
    if at[lo] <= 0: return None, "the lowest member is not above 0 (no ratio)"
    if any(v < 0 for v in at.values()): return None, "a value below 0"
    ratio = at[hi] / at[lo]
    f = {"hi": q.value(hi, y1), "lo": q.value(lo, y1), "hi_lo": {"op": "times", "a": "hi", "b": "lo", "fmt": q.fmts["times"]},
         "d_hl": {"op": "minus", "a": "hi", "b": "lo", "fmt": q.change}}
    title, text = T("story.ends.title", a=hi, b=lo), T("story.ends.text", a=hi, b=lo)
    data = {"title": SW(q.head_name), "unit": q.unit, "places": [hi, lo], "place_kind": "place",
            "rows": [{"code": "main", "label": SW(q.head_name), "a": q.panel[hi][y1][1], "b": q.panel[lo][y1][1],
                      "a_text": lab(q, f, "hi"), "b_text": lab(q, f, "lo"), "ratio": "fact:hi_lo"}],
            "ratio_unit": ST("story.times")}
    size = clamp(math.log(ratio) / math.log(5))
    surprise = 0.5
    sturdy = clamp(len(at) / 20)
    ill = illus_pair(q, at)
    if ill: q.illus["ends"] = ill
    return with_part({"angle": "ends", "shows": [q.shows(y1, "ends")], "about": [hi, lo], "layer": "pair_bars", "kicker": T("story.ends.kicker"), "title": title, "text": text, "facts": f, "data": data,
            "claim": {"num": "fact:hi_lo", "head": T("story.ends.claim", a=hi, b=lo)}, "notes": [], "members": True, "last": "hi",
            "anns": [note("d_hl", "story.note.ends.diff", a=hi, b=lo)],
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "ratio": round(ratio, 3)},
            "summary": "the highest member over the lowest at the last year"}, grid_part(q, y1, sorted(at))), None


def short_years(q):
    """The years a short field's members all share in a row ending at the last (run_years of their common years), or [] under SM_YEARS."""
    common = set.intersection(*(set(s_) for s_ in q.panel.values())) if q.panel else set()
    ys = run_years({y: 1 for y in sorted(common)}) if common else []
    return ys if len(ys) >= SM_YEARS else []


def overtake_pair(q, ys):
    """(a, b, year) of the pair of members whose order swapped between the first and the last year of ys and stays swapped to the last: a
    is the one that came from behind (ahead of b at the last year, behind it at the first), `year` the first year from which a is ahead of
    b to the end. The pair that ends furthest apart wins; None where no pair swapped (a tie at either end is no swap)."""
    y0, y1 = ys[0], ys[-1]
    best = None
    for a in sorted(q.panel):
        for b in sorted(q.panel):
            if a == b: continue
            d0, d1 = q.panel[a][y0][0] - q.panel[b][y0][0], q.panel[a][y1][0] - q.panel[b][y1][0]
            if not (d0 < 0 < d1): continue
            yc = next(y for i, y in enumerate(ys) if all(q.panel[a][z][0] > q.panel[b][z][0] for z in ys[i:]))
            if best is None or d1 > best[0]: best = (d1, a, b, yc)
    return best[1:] if best else None


def angle_lines(q):
    """(12-05, page_short3) A short field's members as lines over the years on one axis (leaf line): who passed whom, else who moved most.
    Facts: every member's last value (ln_<c>), the passer's value at the year it got ahead for good (ln_x: its year is the one the title
    prints) and the lead at the last year (ln_d: op minus), or the largest mover's first value and change (ln_m0, ln_d: op minus, the larger
    less the smaller); the axis fact (ln_ax: op peak of the member whose line reaches highest, its ticks the axis)."""
    if named_field(q): q = named_view(q)
    if not short_field(q): return None, "not a short field (two or three members, no whole, no target)"
    ys = short_years(q)
    if not ys: return None, f"the members share fewer than {SM_YEARS} years in a row"
    y0, y1 = ys[0], ys[-1]
    if any(v < 0 for s_ in q.panel.values() for v, _ in s_.values()): return None, "a value below 0 (the axis starts at 0)"
    key = lambda c: f"ln_{c.lower()}"
    f = {key(c): q.value(c, y1) for c in q.panel}
    top = max(q.panel, key=lambda c: (max(q.panel[c][y][0] for y in ys), c))
    peak = max(q.panel[top][y][0] for y in ys)
    if peak <= 0: return None, "every value is 0"
    f["ln_ax"] = {"op": "peak", "table": q.table, "filter": q.filt(top), "from": y0, "to": y1, "fmt": q.fmts["value"], "axis": True}
    tk = ticks(peak, q.defs.get(q.fmts["value"], {}))
    pair = overtake_pair(q, ys)
    if pair:
        a, b, yc = pair
        f["ln_x"] = q.value(a, yc)
        f["ln_d"] = {"op": "minus", "a": key(a), "b": key(b), "fmt": q.change}
        if printed(q, q.panel[a][y1][0] - q.panel[b][y1][0], q.change) == 0: return None, "the lead prints as 0"
        title, claim, text, about, last = (T("story.short.lines.title_cross", a=a, b=b, xa="ln_x", d="ln_d"), T("story.short.lines.claim_cross", a=a, b=b),
                                           T("story.short.lines.text_cross"), [a, b], key(a))
        alt = {"num": f"fact:{key(a)}", "head": T("story.short.lines.alt_cross", a=a), "bare": True}   # (the headline prints the lead at the last year: this says the leader's own value)
        anns = [note("ln_d", "story.short.lines.note_lead", a=a, b=b)]
        size = clamp((q.panel[a][y1][0] - q.panel[b][y1][0]) / peak * 3)
        surprise = 0.9
    else:
        ch = {c: q.panel[c][y1][0] - q.panel[c][y0][0] for c in q.panel}
        m = max(ch, key=lambda c: (abs(ch[c]), c))
        if ch[m] == 0: return None, "no member moved"
        up = ch[m] > 0
        f["ln_m0"] = q.value(m, y0)
        f["ln_d"] = {"op": "minus", "a": key(m) if up else "ln_m0", "b": "ln_m0" if up else key(m), "fmt": q.change}
        if printed(q, abs(ch[m]), q.change) == 0: return None, "the largest change prints as 0"
        k = "up" if up else "down"
        one = "_one" * (len(q.panel) == 1)   # a single named place: it rose or fell, not "most"
        title, claim, text, about, last = (T(f"story.short.lines.title_{k}{one}", m=m, y0="ln_m0", y1=key(m), d="ln_d"), T(f"story.short.lines.claim_{k}{one}", m=m),
                                           T(f"story.short.lines.text{one}"), [m], key(m))
        alt = {"num": "fact:ln_m0", "head": T("story.short.lines.alt_move", m=m, y0="ln_m0"), "bare": True}   # (the headline prints the change: this says where the mover started)
        anns = [note("ln_d", f"story.short.lines.note_{k}{one}", m=m)]
        size = clamp(abs(ch[m]) / peak)
        surprise = 0.5
    data = {"title": SW(q.head_name), "unit": q.unit, "series_kind": "place",
            "series": [{"code": c, "points": [q.panel[c][y][1] for y in ys], "end_text": lab(q, f, key(c))} for c in sorted(q.panel, key=lambda c: (-q.panel[c][y1][0], c))],
            "axis": {"ticks": [f"fact:ln_ax.tick{i}" for i in range(1, len(tk) + 1)], "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1))},
            "periods": [f"period:{q.table}:{y}" for y in ys]}
    style = {"line": {"marker_all": max(len(ys) + 1, 6), "highlight": about[0]}}
    sturdy = clamp(len(ys) / 10)
    return {"angle": "lines", "shows": [q.shows(f"{y0}-{y1}", "series")], "about": about, "layer": "line", "kicker": T("story.short.lines.kicker"), "title": title, "text": text,
            "facts": f, "data": data, "style": style, "claim": {"num": "fact:ln_d", "head": claim}, "claim_alt": alt, "notes": [], "members": True, "last": last, "anns": anns,
            "score": round(size * surprise * sturdy, 4), "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "passed": bool(pair)},
            "summary": "the members' lines over the years: who passed whom, else who moved most"}, None


def angle_gap(q):
    """(12-05, page_short3) How the gap between a short field's highest and lowest member (at the last year) changed from the first year to
    the last, as two bars from zero and the bracket between them (leaf pair_bars, pair_by=period). Facts: the two members' values at both
    years (gp_hi0, gp_lo0, gp_hi1, gp_lo1), the gap at each (gp0, gp1: op minus, the highest less the lowest), the change of the gap (gp_d:
    op minus, the larger less the smaller) and the axis fact of the larger gap (gp_ax, ticks). Refused where the two swap places between
    their ends (a gap bar cannot start below 0) or the gap does not change in print."""
    if named_field(q): return angle_avg_gap(q)
    if not short_field(q): return None, "not a short field (two or three members, no whole, no target)"
    ys = short_years(q)
    if not ys: return None, f"the members share fewer than {SM_YEARS} years in a row"
    y0, y1 = ys[0], ys[-1]
    hi = max(q.panel, key=lambda c: (q.panel[c][y1][0], c)); lo = min(q.panel, key=lambda c: (q.panel[c][y1][0], c))
    g0, g1 = q.panel[hi][y0][0] - q.panel[lo][y0][0], q.panel[hi][y1][0] - q.panel[lo][y1][0]
    if hi == lo or g0 <= 0 or g1 <= 0: return None, "the highest and the lowest member swap places between the two ends (no gap bar from 0)"
    if printed(q, g1 - g0, q.change) == 0: return None, "the gap's change prints as 0"
    wider = g1 > g0
    f = {"gp_hi0": q.value(hi, y0), "gp_lo0": q.value(lo, y0), "gp_hi1": q.value(hi, y1), "gp_lo1": q.value(lo, y1)}
    f["gp0"] = {"op": "minus", "a": "gp_hi0", "b": "gp_lo0", "fmt": q.change}
    f["gp1"] = {"op": "minus", "a": "gp_hi1", "b": "gp_lo1", "fmt": q.change}
    f["gp_d"] = {"op": "minus", "a": "gp1" if wider else "gp0", "b": "gp0" if wider else "gp1", "fmt": q.change}
    k = "wider" if wider else "narrower"
    data = {"title": SW(q.head_name), "unit": q.unit, "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"],
            "rows": [{"code": "gap", "a_text": lab(q, f, "gp0"), "b_text": lab(q, f, "gp1"),
                      "diff": [{"w": WD.WORDS[f"story.short.gap.{k}"]}, {"src": "fact:gp_d"}]}]}
    style = {"pair_bars": {"pair_by": "period", "end_bracket": "on"}}
    try: tk = ticks(max(g0, g1), q.defs.get(q.change, {}))   # the gap facts' own format (gp_ax is gp0's or gp1's), as layer 1 reads it
    except Refused: tk = []
    if tk:
        f["gp_ax"] = {**f["gp1" if wider else "gp0"], "axis": True}
        data["axis"] = {"ticks": [f"fact:gp_ax.tick{i}" for i in range(1, len(tk) + 1)]}
        style["pair_bars"]["axis_max"] = "top"
    size = clamp(abs(g1 - g0) / max(g0, g1))
    surprise = 0.6
    sturdy = clamp((int(y1) - int(y0)) / 10)
    return {"angle": "gap", "shows": [q.shows(f"{y0}-{y1}", "change")], "about": [hi, lo], "layer": "pair_bars", "kicker": T("story.short.gap.kicker"),
            "title": T(f"story.short.gap.title_{k}", hi=hi, lo=lo, y0="gp_hi0", y1="gp_hi1", d="gp_d"), "text": T("story.short.gap.text", hi=hi, lo=lo),
            "facts": f, "data": data, "style": style, "claim": {"num": "fact:gp_d", "head": T(f"story.short.gap.claim_{k}", hi=hi, lo=lo)},
            "claim_alt": {"num": "fact:gp1", "head": T("story.short.gap.alt", hi=hi, lo=lo, y1="gp_hi1"), "bare": True}, "notes": [], "members": True,
            "last": "gp_hi1", "anns": [], "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "wider": wider},
            "summary": "the gap between the highest and the lowest member, first year and last"}, None


def named_end_years(q, s):
    """(y0, y1) the first and last year of the named place's run of years (short_years of its view), or None under SM_YEARS."""
    ys = short_years(named_view(q))
    return (ys[0], ys[-1]) if ys else None


def angle_place(q):
    """(12-06, named field) Where the first named place stands among all the field's members at its last year, and how it compares with the field's
    average: the rank (op position of the place, op n of the members that year: the page's counts, read from the rows), the average of the
    members (op mean) and the place as a multiple of it (op times) where it is above, as a share of it (op share) where below. The picture is
    the rank bars of the top three, the named places and the bottom two, the place in the accent, a line of omit words between the cuts. The
    section's own number is the comparison with the average: the headline prints the rank, the section head must say another thing."""
    s = q.named[0]
    y = max(q.panel[s])
    at = {c: sr[y][0] for c, sr in q.panel.items() if y in sr}
    if len(at) < NAMED_MIN: return None, f"fewer than {NAMED_MIN} members hold a value at {y}"
    if any(v < 0 for v in at.values()): return None, "a value below 0 (a bar cannot be drawn)"
    order = sorted(at, key=lambda c: (-at[c], c))
    if at[order[0]] == at[order[-1]]: return None, "every member holds the same value"
    mean = sum(at.values()) / len(at)
    if mean <= 0: return None, "the field's average is not above 0"
    above = at[s] >= mean
    ratio_v = at[s] / mean
    near = 0.5 <= ratio_v <= 2   # an index or a rate: the members all lie near their average, so the section says the difference, not a multiple
    if near and printed(q, abs(at[s] - mean), q.change) == 0: return None, "the place's difference from the average prints as 0"
    if not near and not above and not 1 <= round(100 * ratio_v) <= 95: return None, "the place's share of the average prints as 0 or 100"
    members = sorted(at)
    n_all = len(order)
    long = n_all > RANK_ALL   # a long field: the first RANK_TOP as bars, the named ones past them as lines, every member a dot of the strip below
    shown = order[:RANK_TOP] if long else order
    outside = [c for c in order[RANK_TOP:] if c in q.named][:RANK_NAMED] if long else []
    keep = shown
    key = lambda c: f"pl_{c.lower()}"
    ref = keep[0]
    f = {key(c): q.value(c, y) for c in (members if long else keep)}
    filt = {**q.fixed, q.by: members}
    f["pl_pos"] = {"op": "position", "table": q.table, "filter": filt, "by": q.by, "code": s, "time": y, "fmt": "n"}
    f["pl_n"] = {"op": "n", "table": q.table, "filter": filt, "by": q.by, "time": y, "fmt": "n"}
    f["pl_avg"] = q.mean(members, y)
    if near: f["pl_x"] = {"op": "minus", "a": key(s) if above else "pl_avg", "b": "pl_avg" if above else key(s), "fmt": q.change}
    elif above: f["pl_x"] = {"op": "times", "a": key(s), "b": "pl_avg", "fmt": q.fmts["times"]}
    else: f["pl_x"] = {"op": "share", "a": key(s), "b": "pl_avg", "fmt": "pct"}
    rows = []
    for c in keep:
        f[f"g_{c.lower()}"] = {"op": "minus", "a": key(c), "b": key(ref), "fmt": q.change}
        rows.append({"code": c, "value": q.panel[c][y][1], "value_text": lab(q, f, key(c)), "share_text": lab(q, f, f"g_{c.lower()}"), **({"share_none": True} if c == ref else {})})
    head = SW(q.head_name)
    data = {"title": head, "unit": q.unit, "share_head": ST("story.rank.gap_top_head"), "name_kind": "place", "rows": rows,
            "highlight": s if s in shown else ref}   # the named place past the bars: no bar is the accent's (the page gives the accent to the first row the headline names; the strip and its line carry the place), the highest row is only the leaf's mark
    more = None
    if long:
        # the bars' count and the rest are facts: the members the top bars hold (op n over their codes), the members past them (op minus)
        f["pl_top"] = {"op": "n", "table": q.table, "filter": {**q.fixed, q.by: list(shown)}, "by": q.by, "time": y, "fmt": "n"}
        f["pl_rest"] = {"op": "minus", "a": "pl_n", "b": "pl_top", "fmt": "n"}
        data["title"] = head + ST("story.rank.top_of", top="pl_top", n="pl_n")
        lines = []
        for c in outside:
            k = "pl_pos" if c == s else f"rk_{c.lower()}"
            if c != s: f[k] = {"op": "position", "table": q.table, "filter": filt, "by": q.by, "code": c, "time": y, "fmt": "n"}
            lines.append(ST("story.rank.nth", k=k + ".n", s=c, v=lab(q, f, key(c))[len("fact:"):]))
        data["omit_tail"] = {"omit": ST("story.rank.more", rest="pl_rest"), "lines": lines}
        strip = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)),
                 "rows": [{"code": c, "a": q.panel[c][y][1], "a_text": lab(q, f, key(c))} for c in members],
                 "periods": [f"period:{q.table}:{y}"], "refs": [{"kind": "mean", "word": scoped_word("dot.mean"), "text": "fact:pl_avg.n"}], "footnote": ST("story.risk.simple_mean"),
                 "lead": [c for c in q.named if c in at][:LEAD_MAX], "legend": scoped_word("dot.legend_plain")}
        more = {"layer": "dot_strip", "shows": [q.shows(y, "spread")], "data": strip, "style": {"dot_strip": {"lead_set": "given", "levels": 8}},
                "kicker": T("story.named.strip.kicker"), "title": T("story.named.strip.title", s=s, pos="pl_pos", n="pl_n"), "text": T("story.named.strip.text", a="pl_avg")}
    size = clamp(abs(math.log(ratio_v)) / 2)
    surprise, sturdy = 0.7, clamp(len(at) / 20)
    q.illus["rank"] = {"members": [{"code": c, "value": at[c]} for c in keep + outside]}
    sfx = ("above_d" if above else "below_d") if near else "x" if above else "sh"
    return with_part({"inline": True, "angle": "rank", "shows": [q.shows(y, "rank")], "about": [s], "layer": "rankbar", "kicker": T("story.rank.kicker"),
            "title": T("story.named.place.title", s=s, pos="pl_pos", n="pl_n"), "text": T("story.named.place.text", s=s, y=key(s), a="pl_avg"),
            "facts": f, "data": data, "claim": {"num": "fact:pl_x", "head": T(f"story.named.place.claim_{sfx}", s=s), "bare": True}, "notes": [], "members": True, "last": key(s),
            "anns": [], "score": round(size * surprise * sturdy, 4), "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "above": above},
            "summary": "where the named place stands among all the members and how it compares with their average"}, ({}, more) if more else None), None


def angle_avg_gap(q):
    """(12-06, named field) The first named place against the field's average over the years: the two gap bars where the place keeps one side of the
    average (avg_gap_bars), else, or where the bars are refused for another reason, the two lines with the gap between them filled (avg_gap_ribbon),
    one id for both ("gap"): a page that had the bars keeps them, a page that had none (the place crosses the average) now has the ribbon."""
    c, why = avg_gap_bars(q)
    if c: return c, None
    r, why_r = avg_gap_ribbon(q)
    return (r, None) if r else (None, f"{why}; as the ribbon: {why_r}")


def avg_gap_bars(q):
    """(12-06, named field) How the first named place's gap to the field's average changed between its first and last year, as two bars from zero
    and the bracket between them (leaf pair_bars, pair_by=period): the place's values and the field's averages (op mean over the members that
    hold both years) at both ends, the gap at each (the larger less the smaller, the place's side the same at both ends), its change and the axis
    fact of the larger gap. Refused where the place crosses the average between its ends or the gap's change prints as 0."""
    s = q.named[0]
    ends = named_end_years(q, s)
    if not ends: return None, f"the place has fewer than {SM_YEARS} years in a row"
    y0, y1 = ends
    mem = sorted(c for c, sr in q.panel.items() if y0 in sr and y1 in sr)
    if len(mem) < NAMED_MIN or s not in mem: return None, f"fewer than {NAMED_MIN} members hold both {y0} and {y1}"
    avg = lambda y: sum(q.panel[c][y][0] for c in mem) / len(mem)
    d0, d1 = q.panel[s][y0][0] - avg(y0), q.panel[s][y1][0] - avg(y1)
    if d0 == 0 or d1 == 0 or (d0 > 0) != (d1 > 0): return None, "the place crosses the field's average between its two ends (no gap bar from 0)"
    above = d1 > 0
    g0, g1 = abs(d0), abs(d1)
    if printed(q, g1 - g0, q.change) == 0: return None, "the gap's change prints as 0"
    wider = g1 > g0
    f = {"gp_s0": q.value(s, y0), "gp_s1": q.value(s, y1), "gp_a0": q.mean(mem, y0), "gp_a1": q.mean(mem, y1)}
    hi0, lo0, hi1, lo1 = ("gp_s0", "gp_a0", "gp_s1", "gp_a1") if above else ("gp_a0", "gp_s0", "gp_a1", "gp_s1")
    f["gp0"] = {"op": "minus", "a": hi0, "b": lo0, "fmt": q.change}
    f["gp1"] = {"op": "minus", "a": hi1, "b": lo1, "fmt": q.change}
    f["gp_d"] = {"op": "minus", "a": "gp1" if wider else "gp0", "b": "gp0" if wider else "gp1", "fmt": q.change}
    k = "wider" if wider else "narrower"
    data = {"title": SW(q.head_name), "unit": q.unit, "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"],
            "rows": [{"code": "gap", "a_text": lab(q, f, "gp0"), "b_text": lab(q, f, "gp1"), "diff": [{"w": WD.WORDS[f"story.short.gap.{k}"]}, {"src": "fact:gp_d"}]}]}
    style = {"pair_bars": {"pair_by": "period", "end_bracket": "on"}}
    try: tk = ticks(max(g0, g1), q.defs.get(q.change, {}))
    except Refused: tk = []
    if tk:
        f["gp_ax"] = {**f["gp1" if wider else "gp0"], "axis": True}
        data["axis"] = {"ticks": [f"fact:gp_ax.tick{i}" for i in range(1, len(tk) + 1)]}
        style["pair_bars"]["axis_max"] = "top"
    size = clamp(abs(g1 - g0) / max(g0, g1))
    surprise, sturdy = 0.6, clamp((int(y1) - int(y0)) / 10)
    side = "above" if above else "below"
    return {"angle": "gap", "shows": [q.shows(f"{y0}-{y1}", "change")], "about": [s], "layer": "pair_bars", "kicker": T("story.short.gap.kicker"),
            "title": T(f"story.named.gap.title_{k}", s=s, y0="gp_s0", y1="gp_s1", d="gp_d"), "text": T(f"story.named.gap.text_{side}", s=s),
            "facts": f, "data": data, "style": style, "claim": {"num": "fact:gp_d", "head": T(f"story.named.gap.claim_{k}", s=s)},
            "claim_alt": {"num": "fact:gp1", "head": T("story.named.gap.alt", s=s, y1="gp_s1"), "bare": True}, "notes": [], "members": True,
            "last": "gp_s1", "anns": [], "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "wider": wider},
            "summary": "the named place's gap to the field's average, first year and last"}, None


def avg_gap_ribbon(q):
    """(12-06, named field) The first named place's line and the field's simple average over the years, the gap between them filled (leaf gap_ribbon,
    the average a series of its own: mean_of the members that hold every one of the place's years), one year marked: where the place crosses the
    average for good, that year ("cross": it is on the other side of the average at the first year than at the last), else the year the gap is
    widest. Facts: the place's value and the average at the first and the last year (gr_s0, gr_a0, gr_s1, gr_a1), the gap at each (gr0, gr1:
    op minus, the larger less the smaller), the place's value, the average and the gap at the marked year (gr_sm, gr_am, gr_m) and the axis fact
    of the highest line (gr_ax, ticks). The gap is in the page's change format (points for an index or a rate). Refused where the place has
    fewer than SM_YEARS years in a row, fewer than NAMED_MIN members hold all of them, a value is below 0 (the axis starts at 0), the place and the
    average are level at every year or the numbers print as 0."""
    s = q.named[0]
    ends = named_end_years(q, s)
    if not ends: return None, f"the place has fewer than {SM_YEARS} years in a row"
    ys = [str(y) for y in range(int(ends[0]), int(ends[1]) + 1)]
    mem = sorted(c for c, sr in q.panel.items() if all(y in sr for y in ys))
    if len(mem) < NAMED_MIN or s not in mem: return None, f"fewer than {NAMED_MIN} members hold every year {ys[0]} to {ys[-1]}"
    if any(q.panel[c][y][0] < 0 for c in mem for y in ys): return None, "a value below 0 (the axis starts at 0)"
    y0, y1 = ys[0], ys[-1]
    sv = [q.panel[s][y][0] for y in ys]
    av = [sum(q.panel[c][y][0] for c in mem) / len(mem) for y in ys]
    d = [a - b for a, b in zip(sv, av)]
    sign = lambda x: (x > 1e-12) - (x < -1e-12)
    if not any(sign(x) for x in d): return None, "the place and the average are level at every year"
    last = sign(d[-1])
    ci = None   # the first year the place is on its last side for good, where that is the other side from the first year's
    if last and sign(d[0]) == -last:
        ci = len(d) - 1
        while ci > 0 and sign(d[ci - 1]) == last: ci -= 1
    cross = ci is not None
    at = ci if cross else max(range(len(d)), key=lambda i: (abs(d[i]), -i))
    ym = ys[at]
    if printed(q, abs(d[at]), q.change) == 0: return None, "the gap at the marked year prints as 0"
    peak = max(max(sv), max(av))
    if peak <= 0: return None, "every value is 0"
    # the axis fact: a member's peak over the years that covers both lines (the place's own where it reaches as high as the average, else the
    # lowest member peak at or above the average's)
    own = max(sv)
    top = s if own >= max(av) else min((c for c in mem if max(q.panel[c][y][0] for y in ys) >= max(av)), key=lambda c: (max(q.panel[c][y][0] for y in ys), c))
    try: tk = ticks(max(q.panel[top][y][0] for y in ys), q.defs.get(q.fmts["value"], {}))
    except Refused as e: return None, str(e)
    f = {"gr_s0": q.value(s, y0), "gr_s1": q.value(s, y1), "gr_sm": q.value(s, ym), "gr_a0": q.mean(mem, y0), "gr_a1": q.mean(mem, y1), "gr_am": q.mean(mem, ym)}
    for i in (0, len(d) - 1):
        if printed(q, abs(d[i]), q.change) == 0: return None, f"the gap at {ys[i]} prints as 0"
    f["gr0"] = {"op": "minus", "a": "gr_s0" if d[0] >= 0 else "gr_a0", "b": "gr_a0" if d[0] >= 0 else "gr_s0", "fmt": q.change}
    f["gr1"] = {"op": "minus", "a": "gr_s1" if d[-1] >= 0 else "gr_a1", "b": "gr_a1" if d[-1] >= 0 else "gr_s1", "fmt": q.change}
    f["gr_m"] = {"op": "minus", "a": "gr_sm" if d[at] >= 0 else "gr_am", "b": "gr_am" if d[at] >= 0 else "gr_sm", "fmt": q.change}
    f["gr_ax"] = {"op": "peak", "table": q.table, "filter": q.filt(top), "from": y0, "to": y1, "fmt": q.fmts["value"], "axis": True}
    periods = [f"period:{q.table}:{y}" for y in ys]
    kind = "cross" if cross else "widest"
    data = {"title": SW(q.head_name), "unit": q.unit, "series_kind": "place", "focus": s,
            "series": [{"code": s, "points": [q.panel[s][y][1] for y in ys], "end_text": lab(q, f, "gr_s1")},
                       {"code": "avg", "mean_of": {"q": {"table": q.table, "by": q.by, "filter": dict(q.fixed), "from": y0, "to": y1}, "codes": mem},
                        "label": [{"word": scoped_word("dot.mean")}], "end_text": lab(q, f, "gr_a1")}],
            "axis": {"ticks": [f"fact:gr_ax.tick{i}" for i in range(1, len(tk) + 1)], "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1))},
            "periods": periods,
            "mark": {"at": at, "kind": kind, "label": [{"src": periods[at]}, {"w": " "}, {"word": f"ribbon.{kind}"}], "gap_text": "fact:gr_m"},
            "footnote": ST("story.risk.simple_mean")}
    side0 = "above" if d[0] >= 0 else "below"
    k = ("cross_up" if last > 0 else "cross_down") if cross else ("widest_above" if d[at] > 0 else "widest_below")
    claim_side = "above_d" if d[-1] >= 0 else "below_d"
    size = clamp(max(abs(x) for x in d) / peak * 3)
    surprise, sturdy = (0.8 if cross else 0.5), clamp((int(y1) - int(y0)) / 10)
    return {"angle": "gap", "shows": [q.shows(f"{y0}-{y1}", "change")], "about": [s], "layer": "gap_ribbon", "kicker": T("story.short.gap.kicker"),
            "title": T(f"story.named.ribbon.title_{k}", s=s, sm="gr_sm", s1="gr_s1", d1="gr1", dm="gr_m"),
            "text": T(f"story.named.ribbon.text_{'cross' if cross else 'widest'}_{side0}", s=s, s0="gr_s0", d0="gr0"),
            "facts": f, "data": data, "style": {}, "claim": {"num": "fact:gr1", "head": T(f"story.named.place.claim_{claim_side}", s=s)}, "notes": [],
            "risks": [ST("story.risk.simple_mean")], "members": True, "last": "gr_s1", "anns": [], "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "mark": kind, "mark_year": ym},
            "summary": "the named place's line and the field's average over the years, the gap between them filled, one year marked"}, None


def chain_series(q, item):
    """{year: (value, src)} of one chain table at the dims its filter names, one row a year; two rows at a year refuse."""
    out = {}
    for r in q.rows:
        d = r.get("dims") or {}
        if r.get("table") != item["table"] or any(d.get(k) != v for k, v in item["filter"].items()): continue
        t, v = str(r.get("time")), number(r.get("value"))
        if not (len(t) == 4 and t.isdigit() and v is not None): continue
        if t in out: raise Refused(f"the chain table {item['table']} has two rows at {t} at that filter")
        out[t] = (v, r["src"])
    return dict(sorted(out.items()))


def angle_chain(q):
    ch = q.chain
    if not isinstance(ch, list) or len(ch) < CHAIN_MIN: return None, f"the request's chain holds fewer than {CHAIN_MIN} tables"
    if len(ch) > CHAIN_MAX: raise Refused(f"the chain holds more than {CHAIN_MAX} tables")
    if not q.whole or not q.wseries: return None, "no whole to print its change by"
    items, tables = [], []
    for i, it in enumerate(ch):
        if not isinstance(it, dict) or not it.get("table") or not isinstance(it.get("filter"), dict) or not it["filter"]:
            raise Refused(f"chain table {i + 1} names no table or filter")
        w = it.get("words") or {}
        for k in ("measure", "unit"):
            if not w.get(k): raise Refused(f"chain table {i + 1} gives no {k} words")
            if any(ch_.isdigit() for ch_ in w[k]): raise Refused(f"chain table {i + 1}'s {k} words hold a digit")
        fmt = it.get("fmt")
        if fmt is not None and fmt not in q.defs: raise Refused(f"chain table {i + 1} names the format {fmt}, which the request does not define")
        if it.get("kind") not in (None, "flow", "stock"): raise Refused(f"chain table {i + 1}'s kind is neither flow nor stock")
        key = (it["table"], tuple(sorted(it["filter"].items())))
        if key in tables: raise Refused(f"the chain names {it['table']} at the same filter twice")
        tables.append(key)
        items.append(dict(it, fmt=fmt, series=chain_series(q, it)))
    common = set(q.wseries)
    for it in items: common &= set(it["series"])
    ys = run_years({y: 1 for y in sorted(common)}) if common else []
    if len(ys) < CHAIN_YEARS: return None, f"the chain tables and the whole share fewer than {CHAIN_YEARS} years in a row"
    first, last = ys[0], ys[-1]
    vals_of = [[it["series"][y][0] for y in ys] for it in items]
    ranges = [max(v) - min(v) for v in vals_of]
    if not any(ranges): return None, "no chain table moves over the shared years"
    # each year's summed steps, every table's step over its own range (a table that does not move adds nothing)
    moved_by = {ys[j]: sum(abs(v[j] - v[j - 1]) / rg for v, rg in zip(vals_of, ranges) if rg) for j in range(1, len(ys))}
    band = max(moved_by, key=lambda y: (moved_by[y], -int(y)))
    prev = str(int(band) - 1)
    step = q.wseries[band][0] - q.wseries[prev][0]
    # the larger of the whole's two values less the smaller, above 0 whichever way it moved
    hi_y, lo_y = (band, prev) if step >= 0 else (prev, band)
    f = {"m_hi": q.value(q.whole, hi_y), "m_lo": q.value(q.whole, lo_y), "band_y": q.value(q.whole, band),
         "m_step": {"op": "minus", "a": "m_hi", "b": "m_lo", "fmt": q.change}}
    panels, moved = [], 0
    for i, it in enumerate(items):
        code, s = f"c{i + 1}", it["series"]
        vals = vals_of[i]
        k = it.get("kind")
        if k is None: k = "flow" if min(vals) >= 0 else "stock"
        kind = "bar" if k == "flow" and min(vals) >= 0 else "line"
        zero = kind == "bar" or (min(vals) >= 0 and min(vals) <= max(vals) / 2)
        filt = it["filter"]
        fmt = it.get("fmt")
        if fmt is None:
            top = max(abs(v) for v in vals)
            fmt = f"{it['table']}_d{0 if top >= 1000 else 1 if top >= 10 else 2}"
            if fmt not in q.defs: raise Refused(f"chain table {i + 1} takes the format {fmt} by its size, and the request's chain_fmts does not define it")
        f[f"{code}_first"] = {"table": it["table"], "filter": filt, "time": first, "fmt": fmt}
        f[f"{code}_last"] = {"table": it["table"], "filter": filt, "time": last, "fmt": fmt}
        pstep = {ys[j]: abs(vals[j] - vals[j - 1]) for j in range(1, len(ys))}
        big = max(pstep, key=lambda y: (pstep[y], -int(y))) if ranges[i] else None
        moved += big is not None and int(band) <= int(big) <= int(band) + 1
        p = {"code": code, "title": SW(it["words"]["measure"]), "unit": SW(it["words"]["unit"]), "kind": kind, "zero": zero,
             "points": [s[y][1] for y in ys], "first_text": lab(q, f, f"{code}_first"), "last_text": lab(q, f, f"{code}_last"),
             "periods": [f"period:{it['table']}:{first}", f"period:{it['table']}:{last}"]}
        if i < len(items) - 1: p["link"] = ST("story.chain.link")
        panels.append(p)
    data = {"title": SW(q.head_name), "panels": panels,
            "band": {"from": band, "to": band, "label": ST("story.chain.band", y="band_y")},
            "footnote": ST("story.chain.foot")}
    title = W(q.measure_words) + T("story.chain.title")
    text = T("story.chain.text")
    size = clamp(moved_by[band] / len(items))
    share = moved / len(items)
    surprise = clamp(0.3 + 0.7 * share)
    sturdy = clamp(len(ys) / 10) * clamp(len(items) / 4)
    ill = illus_series(q, {y: q.wseries[y][0] for y in ys}, int(band))   # the whole over the shared years, the shaded band's year the lit run's start
    if ill: q.illus["chain"] = ill
    return {"angle": "chain", "shows": [q.shows(band, "chain")], "about": [], "layer": "event_chain", "kicker": T("story.chain.kicker"), "title": title, "text": text, "facts": f,
            "data": data, "claim": {"num": "fact:m_step", "head": T("story.chain.claim")}, "notes": [], "last": "c1_last",
            "anns": [{"num": "fact:c1_last", "text": SW(items[0]["words"]["measure"]) + ST("story.note.chain.last")},
                     {"num": f"fact:c{len(items)}_last", "text": SW(items[-1]["words"]["measure"]) + ST("story.note.chain.last")}],
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "band": band, "moved": moved},
            "summary": "companion series side by side, the one year they together moved most shaded"}, None


SHORT_TEXT_SHARE = 0.4   # the share of the page's width a short field's section words take beside a picture (story_layout text_share; the page's default is 0.34)


def short_field(q):
    """(12-05, page_short3) A short field: two to SHORT_MAX members, no whole and no target. The page recipes that need a field of
    members (page_story, eight) never see one, so the angles that tell a short field (rank, lines, gap) stand here and nowhere else."""
    n = len(q.panel)
    return not q.target and not q.whole and (2 <= n <= SHORT_MAX or (q.view and 1 <= n <= SHORT_MAX))


RANK_ALL, RANK_TOP, RANK_NAMED = 24, 10, 3   # a named field's rank section: every member as a bar up to RANK_ALL members; over it the first RANK_TOP bars, the named ones past them as at most RANK_NAMED lines, every member a dot of the strip below
NAMED_MIN = 8   # members a field holds at least for the named-field story (fewer: the short field's, or the plain pages)
NAMED_ANGLES = ("rank", "lines", "gap")   # the only angles a named field tells: its named places, set in the whole field


def named_field(q):
    """(12-06) A wide field read for the places the question names: the rows hold at least NAMED_MIN members (the table's other places, fetched
    beside the named: recipe wants all_places), one to SHORT_MAX of them named in main.named, no target. The page's focus, its heads and
    every section's subject stay the named places: where one stands among all, its line over the years, its gap to the field's average."""
    return not q.target and not q.view and 1 <= len(q.named) <= SHORT_MAX and len(q.panel) >= NAMED_MIN


def named_view(q):
    """q cut to its named places: the panel, the members and nothing else (no whole, no target); a short field's angles read it."""
    v = copy.copy(q)
    v.panel = {c: q.panel[c] for c in q.named}; v.members = list(q.named); v.whole = None; v.wseries = {}; v.target = None; v.named = []; v.view = True
    return v


# ---------------------------------------------------------------- the short skeletons (12-06, works/critic-1201/short-skeletons-1206.md)
# A question that names two or three objects is told by a skeleton (A "ratio", B "overtake", C "place"): the same sections in the same order on every
# page of a skeleton, each section one question that another picture answers. Which skeleton is a rule over what the data holds (pick_skeleton: how many
# are asked, whether the rows hold a series of years, whether two of them cross, how far the gap moved, whether the field has points, whether the measure
# is a ratio or a total) and, where layer 1 passes the last skeleton of the same domain, a rotation. A, B and C are built here (C where the rule picks it
# and the request holds a complete field with points: skel_c_context); where the rule wants C with no such field and B is eligible B is built (the why
# says what the rule wanted), where B is not eligible the page is the short or named field's of before.
# The field of a skeleton (every rank, every count, every average, the strip's dots) is the request's own main.members, the members layer 1 declared:
# with no list the page cannot tell an aggregate from a member (judging a code belongs to the knowledge group), so a section that prints a rank, a
# count or an average of the field is not made.
SKEL_YEARS = 6          # years in a row the asked share at least (a series)
SKEL_GAP_MOVE = 0.25    # the gap between the two ends moved by this share of its first size at least
SKEL_FIELD_MIN = 12     # members that make a field complete
SKEL_MOVERS_MIN = 6     # members the movers' picture needs (change_dots DOTS_MIN)
SKEL_SLOPE_MAX = 30     # rows the field's rank slope draws at most (SLOPE_MAX): a wider field is cut to the members ranked around the asked
SKEL_ASKED = (2, 3)     # the objects a skeleton page tells
SKEL_SECTIONS = ("sk_field", "sk_ribbon", "sk_movers", "sk_strip", "sk_context")   # skeleton B's sections in their order
SKEL_MIN_SECTIONS = 3   # sections a skeleton page needs
SKEL_RIBBON_H = 420     # the ribbon's plot height (the line chart of the page: taller than the leaf's 300)
SKEL_CELL_H = 112       # a context cell's plot height (the leaf's 64)
SKEL_NAME_LENS = (2, 3, 4)   # the lengths of a place name a head is measured with
SKEL_HEAD_PX = 40       # a section head's size (story.H2_PX)
SKEL_PATTERNS = {"sk_field": ("P2",), "sk_ribbon": ("P3", "P1"), "sk_movers": ("P1",), "sk_strip": ("P2", "P1"), "sk_context": ("P3", "P1")}   # the head patterns a section can wear, the first its own


def asked_view(q, asked):
    """q cut to the asked places alone: the panel, the members and nothing else (named_view for places named by the question's own fields)."""
    v = copy.copy(q)
    v.panel = {c: q.panel[c] for c in asked}; v.members = list(asked); v.whole = None; v.wseries = {}; v.target = None; v.named = []; v.view = True
    return v


def sk_cross(view, asked, ys):
    """(a, b, i) of the asked pair whose order swapped between the first and the last year and stays swapped to the last (a: ahead at the end, behind at
    the start), i the index in ys of the first year from which a is ahead for good (the ribbon's mark, as line.crossover_index finds it); the pair that
    ends furthest apart wins, a tie by codes; None where no pair swapped."""
    best = None
    for a in sorted(asked):
        for b in sorted(asked):
            if a == b: continue
            d = [view.panel[a][y][0] - view.panel[b][y][0] for y in ys]
            if not d[0] < 0 < d[-1]: continue
            i = len(d) - 1
            while i > 0 and d[i - 1] > 0: i -= 1
            if i > 0 and (best is None or d[-1] > best[0]): best = (d[-1], a, b, i)
    return best[1:] if best else None


def sk_ends(view, asked, ys):
    """(a, b, i) of the asked pair standing furthest apart at the last year (a the higher, b the lower), i the index in ys of the year their gap is
    widest (the first of them); None where the two are level at the last year."""
    y1 = ys[-1]
    a = max(asked, key=lambda c: (view.panel[c][y1][0], c)); b = min(asked, key=lambda c: (view.panel[c][y1][0], c))
    if a == b or view.panel[a][y1][0] == view.panel[b][y1][0]: return None
    gaps = [abs(view.panel[a][y][0] - view.panel[b][y][0]) for y in ys]
    return a, b, gaps.index(max(gaps))


def sk_story(view, asked, ys):
    """(has_series, cross, ends, gap_move) of the asked over the years ys: a run of SKEL_YEARS years or more with no value below 0 (the ribbon and the
    lines start at 0), the pair that crossed (sk_cross), the pair furthest apart at the last year (sk_ends) and how far that pair's gap moved
    (|gap at the last year less gap at the first| over the gap at the first; a first gap of 0 counts as 1e6)."""
    if len(ys) < SKEL_YEARS or any(view.panel[c][y][0] < 0 for c in asked for y in ys): return False, None, None, 0.0
    cross, ends, move = sk_cross(view, asked, ys), sk_ends(view, asked, ys), 0.0
    if ends:
        a, b = ends[:2]
        g0, g1 = view.panel[a][ys[0]][0] - view.panel[b][ys[0]][0], view.panel[a][ys[-1]][0] - view.panel[b][ys[-1]][0]
        move = 1e6 if g0 == 0 else abs(g1 - g0) / abs(g0)
    return bool(cross or ends), cross, ends, move


def field_view(q):
    """(12-06) q over the field layer 1 gave beside its main (request "field", Req.fpanel): the field's members as the panel and the members, the
    main's own places as the named ones, the members declared (layer 1's field is members only). None unless q is a short field (its main the
    named places) and the field holds them and makes a wide field (named_field). Only the skeleton's sections read it; the main stays as it is."""
    if q.view or not q.fpanel or named_field(q) or not short_field(q): return None
    asked = list(q.named) if q.named else sorted(q.panel)
    if any(c not in q.fpanel for c in asked): return None
    v = copy.copy(q)
    v.panel = dict(q.fpanel); v.members = list(q.fpanel); v.named = asked; v.members_given = True
    return v if named_field(v) else None


def skel_context(q, r):
    """(context, why): what the picker reads and the builders share, or (None, why) where the request is no question of two or three asked places (a
    named or short field, no target, no whole). `inputs` are the picker's, read off the asked's own run of years; the page is built over the years the
    field holds as well (ys: where the request declares members, the years at least SKEL_FIELD_MIN of them hold, so every section tells one span).
    `declared` says whether the request gave main.members (layer 1's field)."""
    if q.target or q.whole: return None, "a target or a whole is page_story's"
    q = field_view(q) or q   # a short field with the whole table's field beside it: the sections read the field, the asked stay the main's places
    named = named_field(q)
    if not (named or short_field(q)): return None, "not a named or short field"
    asked = list(q.named) if q.named else sorted(q.panel)
    if not SKEL_ASKED[0] <= len(asked) <= SKEL_ASKED[1]: return None, f"{len(asked)} places are asked, not two or three"
    if q.labels is not None:   # a place with no reviewed Chinese name is never named (a leaf prints a name or refuses it): the field is the members that have one
        if any(c not in q.labels for c in asked): return None, "an asked place has no reviewed Chinese name"
        q.panel = {c: s_ for c, s_ in q.panel.items() if c in q.labels}
        q.members = [c for c in q.members if c in q.panel]
    view = asked_view(q, asked)
    own = short_years(view)
    declared = bool(getattr(q, "members_given", False))
    ys = own
    if declared and own:
        ok = [y for y in own if sum(1 for c in q.panel if y in q.panel[c]) >= SKEL_FIELD_MIN]
        run = run_years({y: 1 for y in ok}) if ok else []
        if len(run) >= SKEL_YEARS:
            ys = run
            while len(ys) > SKEL_YEARS and sum(1 for c in q.panel if ys[0] in q.panel[c] and ys[-1] in q.panel[c]) < SKEL_FIELD_MIN: ys = ys[1:]
    has_series, cross0, ends0, move = sk_story(view, asked, own)
    suffix = ((q.defs.get(q.fmts["value"]) or {}).get("suffix") or "") + " " + str(q.words.get("unit") or "") + " " + str(q.words.get("measure") or "")
    ratio_words = [w for w in WD.WORDS.get("story.skel.ratio_units", "").split("|") if w]
    kind = "ratio" if "%" in suffix or any(w in suffix for w in ratio_words) else "total"
    field = sorted(q.panel) if named else asked
    inputs = {"n": len(asked), "field_n": len(q.panel) if named else len(asked), "has_series": has_series, "cross": bool(cross0), "gap_move": round(min(move, 1e6), 3),
              "geo": all(c in q.points for c in asked) and sum(1 for c in field if c in q.points) >= SKEL_FIELD_MIN, "measure_kind": kind,
              "domain": r.get("domain") if isinstance(r.get("domain"), str) else None,
              "last": r.get("last_skeleton") if r.get("last_skeleton") in ("A", "B", "C") else None,
              "period": (r.get("words") or {}).get("period") if (r.get("words") or {}).get("period") in ("single", "span") else None}
    ctx = {"q": q, "r": r, "asked": asked, "view": view, "ys": ys, "declared": declared, "vals": {}, "years": {}, "named_field": named, "inputs": inputs}
    page_series, cross, ends, _ = sk_story(view, asked, ys)
    ctx.update(y0=ys[0] if ys else None, y1=ys[-1] if ys else None, cross=cross, ends=ends)
    if page_series:
        a, b, i = cross or ends
        y0, y1 = ys[0], ys[-1]
        ctx.update(a=a, b=b, mark_idx=i, mark_kind="cross" if cross else "widest",
                   mem=sorted(c for c in q.panel if y0 in q.panel[c] and y1 in q.panel[c]) if declared else [],
                   mem1=sorted(c for c in q.panel if y1 in q.panel[c]) if declared else [])
    return ctx, None


def pick_skeleton(inp):
    """(skeleton letter, why): the rule over the picker's inputs (n asked, field_n, has_series, cross, gap_move, geo, measure_kind, period, last the
    domain's last skeleton). Eligible: B with a series and a pair that crosses or whose gap moved SKEL_GAP_MOVE or more (its second section needs that
    pair); C with points for the asked and a complete field; A always. Scores: B 3 with a crossing, else 2; C 2, 3 for a total; A 1. A tie at the top
    is settled by the period the question asks (layer 1's data: "single" one year -> C, "span" a run of years -> B), then by the domain's rotation (the
    tied skeleton that is not the last), then by B (it tells the years the rows hold); never by the letter. A pick equal to the domain's last skeleton
    gives way to the next eligible one; where only A is eligible and was the last, A takes its variant."""
    elig = {"A": True, "B": bool(inp.get("has_series")) and (bool(inp.get("cross")) or (inp.get("gap_move") or 0) >= SKEL_GAP_MOVE),
            "C": bool(inp.get("geo")) and (inp.get("field_n") or 0) >= SKEL_FIELD_MIN}
    score = {"A": 1, "B": 3 if inp.get("cross") else 2, "C": 2 + (1 if inp.get("measure_kind") == "total" else 0)}
    last, period = inp.get("last"), inp.get("period")
    ok = [k for k in ("B", "C", "A") if elig[k]]
    top = [k for k in ok if score[k] == max(score[x] for x in ok)]
    tie = None
    if len(top) > 1:
        want = {"single": "C", "span": "B"}.get(period)
        if want in top: top, tie = [want], "period"
        elif last in top: top, tie = [k for k in top if k != last], "rotation"
        else: tie = "B first"
    order = top[:1] + sorted((k for k in ok if k != top[0]), key=lambda k: (-score[k], ("B", "C", "A").index(k)))
    pick, rotated, variant = order[0], False, False
    if last == pick:
        rest = [k for k in order if k != last]
        if rest: pick, rotated = rest[0], True
        elif pick == "A": variant = True
    return pick, {"eligible": elig, "score": score, "order": order, "tie": tie, "rotated": rotated, "variant": variant, "last": last, "inputs": dict(inp)}


def skeleton_choice(q, r):
    """(context, built, why): the skeleton to build for this request. `built` is the rule's pick ("A"; "C" where the
    request holds a complete field with points), "B" (the pick, or the fallback where the rule wants C with no such field and B is eligible) or None (today's short or named field page); why holds the rule's pick as `wanted`."""
    ctx, why = skel_context(q, r)
    if ctx is None: return None, None, {"skeleton": None, "why": why}
    pick, w = pick_skeleton(ctx["inputs"])
    built = "A" if pick == "A" else "C" if pick == "C" and skel_c_context(ctx)[0] else "B" if w["eligible"]["B"] and "a" in ctx else None
    w.update(wanted=pick, built=built, skeleton=built)
    return ctx, built, w


# ---- the facts and words every section shares


def sk_key(ctx, c, y):
    """The fact key of a place's value at a year: the first and the last year of the asked's run have their own, any other year its own."""
    return f"sk_{c.lower()}0" if y == ctx["y0"] else f"sk_{c.lower()}1" if y == ctx["y1"] else f"sk_{c.lower()}_{y}"


def sk_val(ctx, f, c, y):
    """The value fact of place c at year y (declared into f, its value and year noted for the head check); its key."""
    q, k = ctx["q"], sk_key(ctx, c, y)
    f[k] = q.value(c, y)
    ctx["vals"][k] = (q.panel[c][y][0], q.fmts["value"]); ctx["years"][k] = y
    return k


def sk_op(ctx, f, key, op, a, b, fmt):
    """An op minus or times over two facts the vals know (declared into f, its value noted); key."""
    va, vb = ctx["vals"][a][0], ctx["vals"][b][0]
    f[key] = {"op": op, "a": a, "b": b, "fmt": fmt}
    ctx["vals"][key] = (va - vb if op == "minus" else va / vb, fmt)
    return key


def sk_text(q, v, fmt):
    """A number as its format prints it (the head check measures this): scale, places, suffix."""
    if fmt == "pct": return f"{abs(v) * 100:.0f}%"   # (the ledger's own percent: a share of a whole)
    d = q.defs.get(fmt) or {"n": {"scale": 1, "dec": 0, "suffix": ""}}.get(fmt, {})
    return f"{v * float(d.get('scale', 1)):,.{int(d.get('dec', 0))}f}{d.get('suffix', '').replace(' ', chr(0xa0))}"   # a number keeps its unit on one line (the page's b.n nowrap)


def sk_plain(ctx, parts, name_len=4):
    """A wording's plain text as the head is measured: a name as name_len characters of the probe words, a number as its format prints it, a year with the year word."""
    q, out = ctx["q"], ""
    probe = WD.WORDS["story.skel.name_probe"][0]
    for kind, v in parts:
        if kind == "w": out += v
        elif kind == "n": out += probe * name_len
        elif kind == "l": out += probe * name_len * len(v)
        elif kind == "y": out += ctx["years"][v] + WD.WORDS["story.year"]
        else:
            val, fmt = ctx["vals"][v]
            out += sk_text(q, val, fmt)
    return out


def sk_orphan(ctx, parts, width=None):
    """Whether a head, set in the page's section-head type in the words' column, ends on a line with a number alone (a number of three characters or fewer with its word, or a longer one by itself) for a
    name of any of SKEL_NAME_LENS characters (a place's name is two to five): the layout's own line breaks (story.heading_units, wbkit.lay at the serif's advances)."""
    import story
    import wbkit
    w = width or round(story.PAGE_W * SHORT_TEXT_SHARE)
    for n in SKEL_NAME_LENS:
        sg = [(t, None) if story.serif_tw(t, SKEL_HEAD_PX) > w * story.SERIF_SPARE else (t, s_) for t, s_ in story.heading_units(sk_plain(ctx, parts, n))]
        lines = wbkit.lay(sg, SKEL_HEAD_PX, w * story.SERIF_SPARE, measure=story.serif_tw)
        if len(lines) < 2: continue
        last = "".join(t for t, _ in lines[-1]).replace(" ", "").replace("\u00a0", "")
        if len(last) <= 1 or (len(last) <= 3 and any(ch.isdigit() for ch in last)) or re.fullmatch(r"[-\u2212]?[0-9][0-9,.]*%?", last): return True
    return False


def sk_numbers(parts):
    """{("f", key) | ("y", key)} the numbers a wording prints."""
    return {(kind, v) for kind, v in parts if kind in ("f", "y")}


def sk_bare(text):
    """A printed number without its unit or sign (the digits, the thousands comma and the point)."""
    return re.sub(r"[^0-9.,]", "", text)


def sk_shown_wide(ctx, parts):
    """sk_shown without the counts and ranks (format n): the numbers a page must not print twice (a count of 8 and a rank of 8 are no repeated number)."""
    return {sk_bare(sk_text(ctx["q"], *ctx["vals"][k])) for kind, k in parts if kind == "f" and k in ctx["vals"] and ctx["vals"][k][1] != "n"}


def sk_shown(ctx, parts):
    """{the printed text of each number a wording prints}: two facts that print the same value in the same format are one number to the reader (a head and the
    text under it never print one value twice: the exact values live in the picture). A fact with no value noted stands for itself. The unit is no part of the number (the
    page's bare-number entries print 3.0 for a 3.0% and for a 3.0-point gap alike): 3.0% and 3.0 points are one number to the reader."""
    return {sk_bare(sk_text(ctx["q"], *ctx["vals"][k])) if k in ctx["vals"] else k for kind, k in parts if kind == "f"}


SKEL_NEAR_IQR = 0.05   # a gap this share of the field's interquartile range or smaller (and never more than one step of what the gap prints in) is no finding: the two are about level


def sk_iqr(vals):
    """The interquartile range of a list of numbers (the values at a quarter and three quarters of the sorted list, no interpolation); 0 with fewer than four."""
    v = sorted(vals)
    return v[int(0.75 * (len(v) - 1))] - v[int(0.25 * (len(v) - 1))] if len(v) >= 4 else 0.0


def sk_near(ctx, x, y, vals=None):
    """Whether x and y are about level for a head: their gap is at most the larger of one step of the format the gap prints in (0.1 for a gap shown to one place, 1 for a whole number) and
    SKEL_NEAR_IQR of the field's interquartile range at the last year (`vals` the numbers the gap is measured against where it is no value of the field, a change). The rule reads the data's
    own spread and precision, so it holds on any measure; a gap this small is told as "about level", never as how much one is above the other."""
    q = ctx["q"]
    if vals is None: vals = [q.panel[c][ctx["y1"]][0] for c in (ctx.get("mem1") or q.panel) if ctx["y1"] in q.panel[c]]
    d = q.defs.get(q.change, {})
    step = 10 ** -int(d.get("dec", 0)) / float(d.get("scale", 1))
    return abs(x - y) <= max(step, SKEL_NEAR_IQR * sk_iqr(vals)) + 1e-9


def sk_sample(q, mem, asked, y1):
    """(members, windowed): the members the rank slope draws: every member of the field up to SKEL_SLOPE_MAX, else the asked and the members ranked
    next to them at the last year (a window each side of every asked, the widest that keeps the whole at SKEL_SLOPE_MAX or fewer)."""
    if len(mem) <= SKEL_SLOPE_MAX: return list(mem), False
    order = sorted(mem, key=lambda c: (-q.panel[c][y1][0], c))
    at = {c: i for i, c in enumerate(order)}
    for k in range(SKEL_SLOPE_MAX, -1, -1):
        keep = set(asked)
        for c in asked: keep |= set(order[max(0, at[c] - k): at[c] + k + 1])
        if len(keep) <= SKEL_SLOPE_MAX: return sorted(keep), True
    return sorted(asked), True


# (12-07, gap 6 of works/critic-1201/level7-round3-1207.md) A how-to-read line under a skeleton page's picture stays only where the reading is not
# obvious from the picture and its own legend: the beeswarm and the nested squares (the log axis's line is the strip leaf's own, dot.log_axis, and
# the index small multiples' axis line the leaf's). The area circles, the lit grids, the rank lines, the change dots, the map and the shared axis
# explain themselves (their legends and labels say it), so their line is left out: read_line gives None and sk_cand drops it.
READ_KEPT = ("story.skel.rk.how", "story.skela.read.nest")


def read_line(key, **bind):
    """A how-to-read line's segments when READ_KEPT keeps it, else None."""
    return ST(key, **bind) if key in READ_KEPT else None


def sk_alt(heads, pattern, head, lead, drop_text=False):
    """(12-07) A head option that prints one number: the numbers the usual head printed move into `lead`, the first sentence of the body (drop_text: the lead says what the body's
    text said, and the text is left out). heads[pattern] holds plain wordings and these (head, lead, drop_text) triples."""
    heads.setdefault(pattern, []).append((head, lead, drop_text))


def sk_form(parts):
    """The form of a head wording: "two" (two numbers or more), "qa" (a question and its one number), "topic" (a label, a colon, one number), "claim" (one number in a plain claim)."""
    nums = {k for kind, k in parts if kind == "f"}
    plain = "".join(v for kind, v in parts if kind == "w")
    return "two" if len(nums) >= 2 else "qa" if WD.word("punct.question") in plain else "topic" if WD.word("punct.colon") in plain else "claim"


def sk_cand(ctx, sid, layer, kicker, heads, text, f, data, style, why, summary, about, extra=None):
    """One skeleton section as a candidate (the angles' shape): `heads` {pattern: [wordings, the one to prefer first]}; `extra` {name: wording}, the sentences the
    body adds where their numbers repeat none of the page's (sk_assign)."""
    if data.get("footnote") is None: data = {k: v for k, v in data.items() if k != "footnote"}
    return {"extra": extra or {}, "id": sid, "angle": sid, "layer": layer, "kicker": T(kicker), "heads": heads, "title": (lambda h: h[0] if isinstance(h, tuple) else h)(next(iter(heads.values()))[0]), "text": text, "facts": f, "data": data,
            "style": style, "claim": None, "notes": [], "members": True, "anns": [], "about": about, "score": 1.0, "why": why, "summary": summary}


def sk_period(q, y): return f"period:{q.table}:{y}"


# ---- B1 the field: where the asked stand among all the members (or, with no field, their own lines)

def sk_field(ctx):
    q, a, b, y0, y1, asked = ctx["q"], ctx["a"], ctx["b"], ctx["y0"], ctx["y1"], ctx["asked"]
    mem = ctx.get("mem") or []
    f = {}
    if ctx["declared"] and len(mem) >= SKEL_FIELD_MIN:
        sample, windowed = sk_sample(q, mem, asked, y1)
        v0, v1 = {c: q.panel[c][y0][0] for c in sample}, {c: q.panel[c][y1][0] for c in sample}
        rank = lambda v: {c: 1 + sum(1 for w in v.values() if w > v[c]) for c in v}
        r0, r1 = rank(v0), rank(v1)
        if all(r0[c] == r1[c] for c in sample): return None, "no member changed rank between the two years"
        ka, kb = (lambda c: f"sk_p0_{c.lower()}"), (lambda c: f"sk_p1_{c.lower()}")
        filt = {**q.fixed, q.by: sorted(sample)}
        pos = lambda c, y: {"op": "position", "table": q.table, "filter": filt, "by": q.by, "code": c, "time": y, "fmt": "n"}
        rows = []
        for c in sample:
            f[ka(c)], f[kb(c)] = pos(c, y0), pos(c, y1)
            ctx["vals"][ka(c)], ctx["vals"][kb(c)] = (r0[c], "n"), (r1[c], "n")
            rows.append({"code": c, "a": q.panel[c][y0][1], "b": q.panel[c][y1][1], "a_rank": f"fact:{ka(c)}", "b_rank": f"fact:{kb(c)}"})
        f["sk_fn"] = {"op": "n", "table": q.table, "filter": filt, "by": q.by, "time": y1, "fmt": "n"}
        ctx["vals"]["sk_fn"] = (len(sample), "n")
        a0, a1 = sk_val(ctx, f, a, y0), sk_val(ctx, f, a, y1)
        w = "_win" if windowed else ""
        heads = {"P2": [T(f"story.skel.field.title{w}", a=a, n="sk_fn", p1=kb(a)), T(f"story.skel.field.title{w}_s", a=a, n="sk_fn", p1=kb(a))]}
        text = T(f"story.skel.field.text{w}", a=a, y0=a0, y1=a1, p0=ka(a))
        sk_alt(heads, "P1", T("story.skel.field.title_c", a=a, p1=kb(a)), T(f"story.skel.field.more{w}", n="sk_fn"))
        data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows, "periods": [sk_period(q, y0), sk_period(q, y1)],
                "accent": list(asked), "accent_only": [a], "footnote": read_line("story.ot.foot")}
        return sk_cand(ctx, "sk_field", "rank_slope", "story.skel.kicker.field", heads, text, f, data, {}, {"windowed": windowed, "rows": len(sample)},
                       "every member's rank at the first and the last year, the asked ones marked", [a]), None
    # no field: the asked places' own lines over the years, the one that moved most told
    ch = {c: q.panel[c][y1][0] - q.panel[c][y0][0] for c in asked}
    m = max(asked, key=lambda c: (abs(ch[c]), c))
    if ch[m] == 0: return None, "no asked place moved"
    if printed(q, abs(ch[m]), q.change) == 0: return None, "the largest change prints as 0"
    up = ch[m] > 0
    ys = ctx["ys"]
    top = max(asked, key=lambda c: (max(q.panel[c][y][0] for y in ys), c))
    peak = max(q.panel[top][y][0] for y in ys)
    if peak <= 0: return None, "every value is 0"
    keys = {c: sk_val(ctx, f, c, y1) for c in asked}
    m0 = sk_val(ctx, f, m, y0)
    sk_op(ctx, f, "sk_ld", "minus", keys[m] if up else m0, m0 if up else keys[m], q.change)
    f["sk_lax"] = {"op": "peak", "table": q.table, "filter": q.filt(top), "from": y0, "to": y1, "fmt": q.fmts["value"], "axis": True}
    try: tk = ticks(peak, q.defs.get(q.fmts["value"], {}))
    except Refused as e: return None, str(e)
    k = "up" if up else "down"
    heads = {"P2": [T(f"story.skel.lines.title_{k}", m=m, d="sk_ld")]}
    text = T("story.skel.lines.text", m=m, m0=m0)
    data = {"title": SW(q.head_name), "unit": q.unit, "series_kind": "place",
            "series": [{"code": c, "points": [q.panel[c][y][1] for y in ys], "end_text": lab(q, f, keys[c])} for c in sorted(asked, key=lambda c: (-q.panel[c][y1][0], c))],
            "axis": {"ticks": [f"fact:sk_lax.tick{i}" for i in range(1, len(tk) + 1)], "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1))},
            "periods": [sk_period(q, y) for y in ys]}
    style = {"line": {"marker_all": max(len(ys) + 1, 6), "highlight": m}}
    return sk_cand(ctx, "sk_field", "line", "story.short.lines.kicker", heads, text, f, data, style, {"field": False}, "the asked places' lines over the years", [m]), None


# ---- B2 the gap ribbon

def sk_ribbon(ctx):
    q, a, b, y0, y1, ys, i = ctx["q"], ctx["a"], ctx["b"], ctx["y0"], ctx["y1"], ctx["ys"], ctx["mark_idx"]
    kind, ym = ctx["mark_kind"], ctx["ys"][ctx["mark_idx"]]
    f = {}
    ka0, kb0, ka1, kb1 = sk_val(ctx, f, a, y0), sk_val(ctx, f, b, y0), sk_val(ctx, f, a, y1), sk_val(ctx, f, b, y1)
    pa, pb = q.panel[a], q.panel[b]
    lead0, lo0 = (a, b) if pa[y0][0] >= pb[y0][0] else (b, a)
    g0 = abs(pa[y0][0] - pb[y0][0])
    if printed(q, g0, q.change) == 0: return None, "the gap at the first year prints as 0"
    sk_op(ctx, f, "sk_gap0", "minus", sk_key(ctx, lead0, y0), sk_key(ctx, lo0, y0), q.change)
    lead_m, lo_m = (a, b) if pa[ym][0] >= pb[ym][0] else (b, a)
    km_l, km_o = sk_val(ctx, f, lead_m, ym), sk_val(ctx, f, lo_m, ym)
    sk_op(ctx, f, "sk_gm", "minus", km_l, km_o, q.change)
    top = a if max(pa[y][0] for y in ys) >= max(pb[y][0] for y in ys) else b
    peak = max(q.panel[top][y][0] for y in ys)
    if peak <= 0: return None, "every value is 0"
    f["sk_rax"] = {"op": "peak", "table": q.table, "filter": q.filt(top), "from": y0, "to": y1, "fmt": q.fmts["value"], "axis": True}
    try: tk = ticks(peak, q.defs.get(q.fmts["value"], {}))
    except Refused as e: return None, str(e)
    periods = [sk_period(q, y) for y in ys]
    data = {"title": SW(q.head_name), "unit": q.unit, "series_kind": "place",
            "series": [{"code": c, "points": [q.panel[c][y][1] for y in ys], "end_text": lab(q, f, sk_key(ctx, c, y1))} for c in (a, b)],
            "axis": {"ticks": [f"fact:sk_rax.tick{j}" for j in range(1, len(tk) + 1)], "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1))},
            "periods": periods,
            "mark": {"at": i, "kind": kind, "label": [{"src": periods[i]}, {"w": " "}, {"word": f"ribbon.{kind}"}], "gap_text": "fact:sk_gm"}}
    text = T("story.skel.ribbon.text_cross" if kind == "cross" else "story.skel.ribbon.text_gap", a=a, b=b, y0=ka0, g0="sk_gap0")
    bind = dict(a=a, b=b, a1=ka1, b1=kb1)
    heads = {"P3": [T("story.skel.ribbon.title", **bind), T("story.skel.ribbon.title_s", **bind)], "P1": [T("story.skel.ribbon.title_p1", **bind)]}
    if kind != "cross": sk_alt(heads, "P2", T("story.skel.ribbon.title_g", gm="sk_gm"), T("story.skel.ribbon.lead", a=a, b=b, a1=ka1, b1=kb1))   # (the biggest gap in the head, the two ends' values under it)
    extra = {"gap": T("story.skel.ribbon.more", lead=lead_m, lo=lo_m, ym=km_l, gm="sk_gm")} if printed(q, pa[ym][0] - pb[ym][0], q.change) != 0 and not sk_near(ctx, pa[ym][0], pb[ym][0]) else {}   # (the gap at the marked year)
    return sk_cand(ctx, "sk_ribbon", "gap_ribbon", "story.skel.kicker.ribbon", heads, text, f, data, {"gap_ribbon": {"plot_h": SKEL_RIBBON_H}},
                   {"mark": kind, "mark_year": ym}, "the area between the two lines over the years, one year marked", [a, b], extra), None


# ---- B3 the movers

def sk_movers(ctx):
    q, a, b, y0, y1, asked = ctx["q"], ctx["a"], ctx["b"], ctx["y0"], ctx["y1"], ctx["asked"]
    mem = ctx.get("mem") or []
    if not ctx["declared"] or len(mem) < SKEL_MOVERS_MIN: return None, f"the request declares fewer than {SKEL_MOVERS_MIN} members that hold both years"
    ch = {c: q.panel[c][y1][0] - q.panel[c][y0][0] for c in mem}
    order = sorted(ch, key=lambda c: (-ch[c], c))
    half = DOTS_MAX // 2
    ends = set(order[:half] + order[-half:])
    kept = order if len(order) <= DOTS_MAX else [c for c in order if c in ends or c in asked]
    if ch[order[0]] == ch[order[-1]]: return None, "every member changed alike"
    for c in (a, b):
        if printed(q, abs(ch[c]), q.change) == 0: return None, f"{c}'s change prints as 0"
    mch = sum(ch.values()) / len(mem)
    if printed(q, abs(mch), q.change) == 0: return None, "the field's average change prints as 0"
    f, rows = {}, []
    for c in kept:
        k0, k1 = sk_val(ctx, f, c, y0), sk_val(ctx, f, c, y1)
        rows.append({"code": c, "a": q.panel[c][y0][1], "b": q.panel[c][y1][1], "a_text": lab(q, f, k0), "b_text": lab(q, f, k1)})
    def size(c, key):
        up = ch[c] > 0
        sk_op(ctx, f, key, "minus", sk_key(ctx, c, y1) if up else sk_key(ctx, c, y0), sk_key(ctx, c, y0) if up else sk_key(ctx, c, y1), q.change)
        return "u" if up else "d"
    da, db = size(a, "sk_da"), size(b, "sk_db")
    f["sk_mav0"], f["sk_mav1"] = q.mean(mem, y0), q.mean(mem, y1)
    ctx["vals"]["sk_mav0"] = (sum(q.panel[c][y0][0] for c in mem) / len(mem), q.fmts["value"]); ctx["vals"]["sk_mav1"] = (sum(q.panel[c][y1][0] for c in mem) / len(mem), q.fmts["value"])
    up = mch > 0
    sk_op(ctx, f, "sk_mad", "minus", "sk_mav1" if up else "sk_mav0", "sk_mav0" if up else "sk_mav1", q.change)
    heads = {"P1": [T(f"story.skel.mv.title_{da}{db}", a=a, b=b, da="sk_da", db="sk_db")]}
    m, o = (a, b) if abs(ch[a]) >= abs(ch[b]) else (b, a)   # (the one that moved more in the head, the other in the first sentence under it)
    dm, do = (da, "sk_da") if m == a else (db, "sk_db"), (db, "sk_db") if m == a else (da, "sk_da")
    sk_alt(heads, "P4", T(f"story.skel.mv.title_q_{dm[0]}", m=m, d=dm[1]), T(f"story.skel.mv.lead_{do[0]}", o=o, d=do[1]))
    text = T("story.skel.mv.text_up" if up else "story.skel.mv.text_down", avg="sk_mad")
    extra = sk_mv_extra(ctx, f, ch, up)
    k0, k1 = sk_key(ctx, asked[0], y0), sk_key(ctx, asked[0], y1)
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows, "periods": [sk_period(q, y0), sk_period(q, y1)],
            "accent": [a, b], "footnote": read_line("story.mv.foot", y0=k0, y1=k1)}
    if len(kept) < len(order): data["omit"] = ST("story.skel.mv.omit", ask=list(asked))
    return sk_cand(ctx, "sk_movers", "change_dots", "story.skel.kicker.movers", heads, text, f, data, {}, {"rows": len(kept), "of": len(mem)},
                   "every member's first and last value as two dots on a row, from the largest rise to the largest fall, the asked ones marked", [a, b], extra), None


def sk_mv_extra(ctx, f, ch, up):
    """(12-07) What the movers' body adds to the field's average change: how many members rose and how many fell, and (where one of the asked moved the way the field did)
    how many times the field's average that one's change is. Every number a ledger fact (op n over exactly those members; op times over two changes)."""
    q, a, b, asked = ctx["q"], ctx["a"], ctx["b"], ctx["asked"]
    rose, fell = sorted(c for c in ch if ch[c] > 0), sorted(c for c in ch if ch[c] < 0)
    out = {}
    if rose and fell:
        sc_n(ctx, f, "sk_nup", rose); sc_n(ctx, f, "sk_ndn", fell)
        out["cnt"] = T("story.skel.mv.more", nu="sk_nup", nd="sk_ndn")
    same = [c for c in (a, b) if (ch[c] > 0) == up and ch[c] != 0]
    if same:
        m = max(same, key=lambda c: (abs(ch[c]), c))
        k = "sk_da" if m == a else "sk_db"
        if plain_times(q, ctx["vals"][k][0], ctx["vals"]["sk_mad"][0]) and not sk_near(ctx, ctx["vals"][k][0], ctx["vals"]["sk_mad"][0], list(ch.values())):
            sk_op(ctx, f, "sk_dx", "times", k, "sk_mad", q.fmts["times"])
            out["x"] = T(f"story.skel.mv.more_x_{'u' if up else 'd'}", m=m, dx="sk_dx")
    y0, y1 = ctx["y0"], ctx["y1"]
    top, low = max(ch, key=lambda c: (ch[c], c)), min(ch, key=lambda c: (ch[c], c))   # (the members that moved most each way: named, their change a fact of two values the picture draws)
    if ch[top] > 0 and printed(q, ch[top], q.change) != 0:
        sk_op(ctx, f, "sk_tu", "minus", sk_key(ctx, top, y1), sk_key(ctx, top, y0), q.change)
        out["top"] = T("story.skel.mv.more_top", t=top, d="sk_tu")
    if ch[low] < 0 and printed(q, ch[low], q.change) != 0:
        sk_op(ctx, f, "sk_td", "minus", sk_key(ctx, low, y0), sk_key(ctx, low, y1), q.change)
        out["low"] = T("story.skel.mv.more_low", t=low, d="sk_td")
    return out


# ---- B4 where they stand now

def sk_strip(ctx):
    q, y1, asked = ctx["q"], ctx["y1"], ctx["asked"]
    mem = ctx.get("mem1") or []
    if not ctx["declared"] or len(mem) < SKEL_FIELD_MIN: return None, f"the request declares fewer than {SKEL_FIELD_MIN} members that hold {y1}"
    if not ctx["ends"]: return None, "the asked stand level at the last year"
    a, b = ctx["ends"][:2]   # the bracket between the asked that stand furthest apart now (the higher a, the lower b)
    f = {}
    for c in mem: sk_val(ctx, f, c, y1)
    ka, kb = sk_key(ctx, a, y1), sk_key(ctx, b, y1)
    va, vb = q.panel[a][y1][0], q.panel[b][y1][0]
    if not plain_times(q, va, vb): return None, "the two asked have no plain ratio at the last year"
    sk_op(ctx, f, "sk_k", "times", ka, kb, q.fmts["times"])
    f["sk_sav"] = q.mean(mem, y1)
    ctx["vals"]["sk_sav"] = (sum(q.panel[c][y1][0] for c in mem) / len(mem), q.fmts["value"])
    rows = [{"code": c, "a": q.panel[c][y1][1], "a_text": lab(q, f, sk_key(ctx, c, y1))} for c in mem]
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows, "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)),
            "periods": [sk_period(q, y1)], "period_in_head": True, "refs": [{"kind": "mean", "word": scoped_word("dot.mean"), "text": lab(q, f, "sk_sav")}], "lead": list(asked), "accent_only": [a, b],
            "bracket": {"from": b, "to": a, "text": ST("story.skel.strip.bracket", k="sk_k")}, "legend": scoped_word("dot.legend_plain")}   # (the simple mean's caveat stands once, in the page's notes)
    heads = {"P2": [T("story.skel.strip.title", a=a, b=b, k="sk_k")], "P1": [T("story.skel.strip.title_p1", a=a, b=b, k="sk_k")]}
    if sk_near(ctx, va, vb):   # (about level: the head says so and the gap, not how many times)
        sk_op(ctx, f, "sk_sg", "minus", ka, kb, q.change)
        heads = {"P2": [T("story.skel.strip.title_near", a=a, b=b, g="sk_sg")]}
    text = T("story.skel.strip.text", y1=ka, avg="sk_sav")
    return sk_cand(ctx, "sk_strip", "dot_strip", "story.skel.kicker.strip", heads, text, f, data, {"dot_strip": {"lead_set": "given", "levels": 8}}, {"rows": len(mem)},
                   "every member at the last year on one axis, the asked ones named, a bracket between them", [a, b]), None


# ---- B5 the background

def sk_context(ctx):
    q, a, b, y0, y1, ys, asked = ctx["q"], ctx["a"], ctx["b"], ctx["y0"], ctx["y1"], ctx["ys"], ctx["asked"]
    if not ctx["declared"]: return None, "the request declares no members (no field to take the highest three from)"
    pool = [c for c in ctx.get("mem1") or [] if c not in asked and all(y in q.panel[c] for y in ys)]
    top3 = sorted(pool, key=lambda c: (-q.panel[c][y1][0], c))[:3]
    cells = list(asked) + top3
    if len(top3) < 3 or len(cells) < 4: return None, "fewer than three other members hold every year"
    allv = [q.panel[c][y][0] for c in cells for y in ys]
    if min(allv) < 0 or max(allv) <= 0: return None, "a value below 0 or every value 0"
    f = {}
    for c in cells: sk_val(ctx, f, c, y1)
    a0, b0, a1 = sk_val(ctx, f, a, y0), sk_val(ctx, f, b, y0), sk_key(ctx, a, y1)
    t = top3[0]
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place",
            "cells": [{"code": c, "points": [q.panel[c][y][1] for y in ys], "last_text": lab(q, f, sk_key(ctx, c, y1))} for c in sorted(cells)],
            "periods": [sk_period(q, y0), sk_period(q, y1)], "accent": [a, b], "footnote": read_line("story.sm.foot"), "legend": "story.legend.members_plain"}
    series = {c: [q.panel[c][y][0] for y in ys] for c in cells}
    sm_index(f, data, series, lambda c: sk_key(ctx, c, y1), lambda c: sk_key(ctx, c, y0), lambda c: q.value(c, y0), q.change)
    for c in cells:
        k0 = sk_key(ctx, c, y0)
        if k0 in f and k0 not in ctx["vals"]: ctx["vals"][k0] = (q.panel[c][y0][0], q.fmts["value"]); ctx["years"][k0] = y0
    heads = {"P3": [T("story.skel.context.title", a=a, b=b, a0=a0, b0=b0), T("story.skel.context.title_s", a=a, b=b, a0=a0, b0=b0), T("story.skel.context.title_e", a=a, b=b, a0=a0, b0=b0)], "P1": [T("story.skel.context.title_p1", a=a, t=t, t1=sk_key(ctx, t, y1), a1=a1)]}
    over = [c for c in asked if q.panel[c][y1][0] > q.panel[t][y1][0]]   # (the asked ones that stand above the added three: the line says "the rest", not "the highest")
    text = T("story.skel.context.text_x", y1=a1, above=over, t=t, t1=sk_key(ctx, t, y1)) if over else T("story.skel.context.text", y1=a1, t=t, t1=sk_key(ctx, t, y1))
    sk_alt(heads, "P2", T("story.skel.context.title_v", a=a, a0=a0), T("story.skel.context.lead", b=b, b0=b0))
    extra = {}
    if q.panel[t][y1][0] - q.panel[a][y1][0] > 0 and not sk_near(ctx, q.panel[t][y1][0], q.panel[a][y1][0]):   # (how far the first asked stands below the highest of the others)
        sk_op(ctx, f, "sk_tg", "minus", sk_key(ctx, t, y1), a1, q.change)
        extra["short"] = T("story.skel.context.more", a=a, t=t, y1=a1, tg="sk_tg")
    return sk_cand(ctx, "sk_context", "small_multiples", "story.skel.kicker.context", heads, text, f, data, {"small_multiples": {"plot_h": SKEL_CELL_H}},
                   {"cells": len(cells), "top": top3}, "the asked places and the field's highest three on one shared axis", [a, b], extra), None


SKEL_BUILDERS = (sk_field, sk_ribbon, sk_movers, sk_strip, sk_context)


def sk_headline(ctx):
    """(facts, title, dek, numbers): the page's headline over the pair a, b (a crossing: who passed whom and the lead since; else the gap at the last
    year) and its dek, which prints no number."""
    q, a, b, y1 = ctx["q"], ctx["a"], ctx["b"], ctx["y1"]
    f = {}
    ka1, kb1 = sk_val(ctx, f, a, y1), sk_val(ctx, f, b, y1)
    sk_op(ctx, f, "sk_d", "minus", ka1, kb1, q.change)
    near = sk_near(ctx, q.panel[a][y1][0], q.panel[b][y1][0])   # (the pair stands about level at the last year)
    if ctx["cross"]:
        ym = ctx["ys"][ctx["mark_idx"]]
        f["sk_x"] = q.value(a, ym); ctx["vals"]["sk_x"] = (q.panel[a][ym][0], q.fmts["value"]); ctx["years"]["sk_x"] = ym
        return f, T("story.skel.title_cross_near" if near else "story.short.lines.title_cross", a=a, b=b, xa="sk_x", d="sk_d"), T("story.skel.dek_cross", a=a, b=b)
    y0 = ctx["y0"]
    wider = abs(q.panel[a][y1][0] - q.panel[b][y1][0]) > abs(q.panel[a][y0][0] - q.panel[b][y0][0])
    # "has led all along" names its comparison unless the first led the whole field at every year drawn (the rank chart of the same page would show it second otherwise)
    field = [c for c in (ctx.get("mem1") or []) if c not in (a, b)]
    lead_all = bool(field) and all(q.panel[a][y][0] > q.panel[c][y][0] for c in field for y in ctx["ys"] if y in q.panel[c])
    key = "story.skel.dek_" + ("wider" if wider else "narrower") + ("" if lead_all else "_vs")
    return f, T("story.skel.title_near" if near else "story.skel.title_gap", a=a, b=b, y1=ka1, d="sk_d"), T(key, a=a, b=b)


SKEL_FORMS_MIN = 3    # head forms a page wears at least (sk_form: qa, topic, claim, two)
SKEL_BODY_NUMS = 4    # numbers a section's body prints at most (its first sentence, its text and the extra sentences it keeps)
SKEL_EXTRA_MAX = 2    # extra sentences a body keeps at most, in the builder's order of priority
SKEL_TWO_MAX = 2      # heads of a page that print two numbers or more ("A x, B y")


def sk_options(ctx, c, headline_clash, hl=frozenset()):
    """The head options of a section in the order they are preferred: (pattern, wording, lead, drop_text, orphaned, form), the patterns in the section's own order and then any other the
    section gives, the wordings in order; those whose numbers are the headline's, whose numbers the body prints too (R-N1), or that leave the body with no number its head does not, are none.
    Where an option leaves no number alone on a line the ones that do are left out; so are the ones that print a value the headline prints (in the head or the body: two quantities that
    happen to read alike would be one number to the reader), and the labelled head of two numbers ("label: A x, B y"), where another option stands."""
    pats = [p for p in SKEL_PATTERNS[c["id"]] if p in c["heads"]] + [p for p in c["heads"] if p not in SKEL_PATTERNS[c["id"]]]
    out = []
    for p in pats:
        for item in c["heads"][p]:
            parts, lead, drop = item if isinstance(item, tuple) else (item, [], False)
            body = lead + ([] if drop else c["text"])
            if not sk_numbers(parts) or headline_clash(parts) or sk_shown(ctx, parts) & sk_shown(ctx, body): continue
            if not (sk_numbers(body) - sk_numbers(parts)): continue
            out.append((p, parts, lead, drop, sk_orphan(ctx, parts), sk_form(parts)))
    for keep in (lambda o: not o[4], lambda o: not ((sk_shown_wide(ctx, o[1]) | sk_shown_wide(ctx, o[2] + ([] if o[3] else c["text"]))) & hl),
                 lambda o: not (o[5] == "two" and WD.word("punct.colon") in "".join(v for kind, v in o[1] if kind == "w"))):
        out = [o for o in out if keep(o)] or out
    return out


def sk_pick(options, strict, bodies, hl):
    """One option a section along the page, the first whole choice that holds the rules, or None: at least SKEL_FORMS_MIN forms (of the sections the page has, if fewer) and at most
    SKEL_TWO_MAX heads of two numbers; no value in the bodies of two sections (`bodies` [section][option]: the values its body prints) or in a body and the headline (hl); and, where
    `strict`, no form on two heads in a row."""
    need = min(SKEL_FORMS_MIN, len(options))
    def walk(i, chosen, said):
        if i == len(options):
            forms = [o[5] for o in chosen]
            return chosen if len(set(forms)) >= need and forms.count("two") <= SKEL_TWO_MAX else None
        for j, o in enumerate(options[i]):
            if strict and chosen and chosen[-1][5] == o[5]: continue
            if bodies[i][j] & said: continue
            got = walk(i + 1, chosen + [o], said | bodies[i][j])
            if got: return got
        return None
    return walk(0, [], set(hl))


def sk_assign(ctx, cands, headline):
    """Each section's head, chosen along the page (12-07): every section offers its head options (a head of two numbers, a question with its one number, a label with one number, a plain
    claim with one: sk_options; the numbers a one-number head leaves out are the first sentence of the body), and the page takes the first whole choice in which no form stands
    on two heads in a row, the heads wear at least SKEL_FORMS_MIN forms and at most SKEL_TWO_MAX print two numbers and no body prints a value another body or the headline prints
    (sk_pick); where none holds, the "in a row" rule is dropped, then the value rule. A head's numbers are none of the headline's and none is printed by the body under it. A section with no option is refused. Returns (kept, dropped)."""
    head_nums = {("f", k) for k in ("sk_d",)} | {("y", k) for k in ("sk_x",)}
    head_years = {ctx["years"][k] for kind, k in sk_numbers(headline) if kind == "y" and k in ctx["years"]}
    clash = lambda parts: any(kind == "f" and ("f", k) in head_nums for kind, k in sk_numbers(parts)) or any(kind == "y" and ctx["years"].get(k) in head_years for kind, k in sk_numbers(parts))   # a number the headline prints
    live, dropped = [], []
    hl = set(sk_shown_wide(ctx, headline))
    for c in cands:
        opts = sk_options(ctx, c, clash, hl)
        if not opts: dropped.append({"angle": c["id"], "why": "every head wording prints a number the headline prints, or a value its text prints, or its text prints no number its head does not"}); continue
        live.append((c, opts))
    opts = [o for _, o in live]
    bodies = [[sk_shown_wide(ctx, x[2] + ([] if x[3] else c["text"])) for x in o] for (c, _), o in zip(live, opts)]
    chosen = sk_pick(opts, True, bodies, hl) or sk_pick(opts, False, bodies, hl) or sk_pick(opts, False, [[set()] * len(o) for o in opts], set())
    if chosen is None: chosen = [o[0] for o in opts]   # (no choice holds the form rules: each section its first option)
    kept = []
    seen = set(sk_shown_wide(ctx, headline))   # the values (not counts or ranks) the page prints in its heads and bodies so far
    for (c, _), (p, parts, lead, drop, orphan, form) in zip(live, chosen):
        c["title"], c["pattern"], c["form"] = parts, p, form
        c["text"] = lead + ([] if drop else c["text"])
        c["why"] = {**c["why"], "pattern": p, "orphan": orphan, "form": form}
        # (12-07) the body's extra sentences, each a finding the head and the first sentence did not state: kept where its numbers are none of the head's, the body's,
        # the headline's or an earlier section's (a number is never printed twice on the page; a count of members, a rank and a year are no such number)
        have = set(sk_shown_wide(ctx, parts)) | set(sk_shown_wide(ctx, c["text"])) | seen
        nums, added = sum(1 for kind, _ in c["text"] if kind == "f"), 0   # (12-07) a body is dense past SKEL_BODY_NUMS numbers: its extras go in the order the builder gave (its priority), at most SKEL_EXTRA_MAX of them
        for key, xs in (c.get("extra") or {}).items():
            sh = sk_shown_wide(ctx, xs)
            if sh & have: continue
            n = sum(1 for kind, _ in xs if kind == "f")
            if added >= SKEL_EXTRA_MAX or nums + n > SKEL_BODY_NUMS: continue
            c["text"] = c["text"] + xs; have |= sh; nums += n; added += 1
        seen |= have
        kept.append(c)
    return kept, dropped


# ---- skeleton C "Place" (12-06): where the asked stand among a complete field with points. Five sections, one question and one picture each:
#   sc_place  the field on a map (tile_map up to TILE_MAX members, else member_map), the asked named        sc_rank   every member on one axis, the asked's ranks
#   sc_sizes  circles whose area is the value: the asked and the field's highest three                      sc_count  two grids: how many members stand above (below) each
#   sk_movers (B's builder, shared) the field's change between the first and the last year, where the rows hold two years or more
# Every number is a ledger fact (value, minus, times, position, n, mean); the field is main.members as layer 1 declared them.
SKEL_C_SECTIONS = ("sc_place", "sc_rank", "sc_sizes", "sc_count", "sk_movers")   # C's sections in their order (the last is B's builder)
SKEL_C_BACK = 10        # years the change section looks back at most
SKEL_GRID_MAX = 60      # members a pair of grids draws at most (a wider field has no grid section)
SKEL_GRID_MIN = 8       # members a grid needs
SKEL_TILE_NAME_PX = 76  # the widest a member's name may be (px at the label size) for a tile map: a tile is 84 px at most and its name sits inside it
SKEL_PATTERNS.update({"sc_place": ("P3",), "sc_rank": ("P2", "P1"), "sc_sizes": ("P1", "P3"), "sc_count": ("P2", "P1")})


def skel_c_context(ctx):
    """(c, why): what skeleton C reads, or (None, why) where the request holds no complete field with points. c: the years (ys, the last run in which the
    asked and SKEL_FIELD_MIN members hold a value, at most SKEL_C_BACK back), the members that hold the last year (mem1) and both ends (mem), the members of
    mem1 with a point (geo), the asked pair that stands furthest apart at the last year (ends: the higher a, the lower b). Where it stands it also sets
    the context's years, a, b and members as B's shared builders read them."""
    q, asked, view = ctx["q"], ctx["asked"], ctx["view"]
    if not ctx["declared"]: return None, "the request declares no members (no field for a map, a rank or a count)"
    held = lambda y: all(y in q.panel[c] for c in asked) and sum(1 for c in q.panel if y in q.panel[c]) >= SKEL_FIELD_MIN
    ok = [y for y in sorted({y for c in asked for y in q.panel[c]}) if held(y)]
    run = run_years({y: 1 for y in ok}) if ok else []
    if not run: return None, f"no year in which the asked and {SKEL_FIELD_MIN} members hold a value"
    ys = run[-(SKEL_C_BACK + 1):]
    while len(ys) > 1 and sum(1 for c in q.panel if ys[0] in q.panel[c] and ys[-1] in q.panel[c]) < SKEL_FIELD_MIN: ys = ys[1:]
    y0, y1 = ys[0], ys[-1]
    ends = sk_ends(view, asked, [y for y in ys if all(y in q.panel[c] for c in asked)])
    if not ends: return None, "the asked stand level at the last year"
    mem1 = sorted(c for c in q.panel if y1 in q.panel[c])
    mem = sorted(c for c in q.panel if y0 in q.panel[c] and y1 in q.panel[c])
    geo = [c for c in mem1 if c in q.points]
    if not all(c in geo for c in asked) or len(geo) < SKEL_FIELD_MIN: return None, f"fewer than {SKEL_FIELD_MIN} members with a point, or an asked place with none"
    c = {"ys": ys, "y0": y0, "y1": y1, "mem1": mem1, "mem": mem, "geo": geo, "ends": ends, "a": ends[0], "b": ends[1]}
    ctx.update(ys=ys, y0=y0, y1=y1, a=ends[0], b=ends[1], mem=mem, mem1=mem1, ends=ends, cross=None, c=c)
    return c, None


def sc_n(ctx, f, key, codes):
    """A count of the places `codes` (op n over exactly those places at the last year) declared into f; key. The set a section says "highest", "lowest" or "rank" over is
    the set of its count."""
    q = ctx["q"]
    f[key] = {"op": "n", "table": q.table, "filter": {**q.fixed, q.by: sorted(codes)}, "by": q.by, "time": ctx["y1"], "fmt": "n"}
    ctx["vals"][key] = (len(set(codes)), "n")
    return key


def sc_total(ctx, f):
    """The count of the members that hold the last year (op n over mem1), declared into f; its key."""
    q, y1 = ctx["q"], ctx["y1"]
    f["sk_nm"] = {"op": "n", "table": q.table, "filter": {**q.fixed, q.by: list(ctx["mem1"])}, "by": q.by, "time": y1, "fmt": "n"}
    ctx["vals"]["sk_nm"] = (len(ctx["mem1"]), "n")
    return "sk_nm"


def sc_direction(q):
    """"high" or "low" where the question asks who is higher or lower (words.zh.json story.skel.ask.high / .low, "|" between them; only one of the two held), else None."""
    hit = lambda key: any(w and w in q.question for w in WD.WORDS.get(key, "").split("|"))
    high, low = hit("story.skel.ask.high"), hit("story.skel.ask.low")
    return "high" if high and not low else "low" if low and not high else None


def sc_headline(ctx):
    """(facts, title, dek) the page's headline over the asked pair that stands furthest apart at the last year (a the higher, b the lower) and its dek, which
    prints no number. The question's direction, where it asks one, is answered first: the lowest (highest) of the asked named first, its gap to the other end
    after it; else the gap alone. ctx["lead"] is the place the headline names first (the page's one accent)."""
    q, a, b, y1 = ctx["q"], ctx["a"], ctx["b"], ctx["y1"]
    f = {}
    ka1, kb1 = sk_val(ctx, f, a, y1), sk_val(ctx, f, b, y1)
    sk_op(ctx, f, "sk_d", "minus", ka1, kb1, q.change)
    sc_n(ctx, f, "sk_nk", ctx["asked"])   # the asked places are the set the headline compares: with three or more it says so (the page's other sections draw the whole field)
    way, n = sc_direction(q), "3" if len(ctx["asked"]) > 2 else "2"
    ctx["lead"] = b if way == "low" else a
    if sk_near(ctx, q.panel[a][y1][0], q.panel[b][y1][0]): title = T(f"story.skel.title_near{'3' if n == '3' else ''}", a=a, b=b, y1=ka1, d="sk_d", nk="sk_nk")   # (the asked stand about level: no highest, no lowest)
    elif way == "low": title = T(f"story.skel.title_low{n}", a=a, b=b, y1=ka1, d="sk_d", nk="sk_nk")
    elif way == "high": title = T(f"story.skel.title_high{n}", a=a, b=b, y1=ka1, d="sk_d", nk="sk_nk")
    else: title = T("story.skel.title_gap", a=a, b=b, y1=ka1, d="sk_d", nk="sk_nk")
    return f, title, T("story.skel.c.dek")


def sc_place(ctx):
    q, y1, asked, a, b = ctx["q"], ctx["y1"], ctx["asked"], ctx["a"], ctx["b"]
    cells = ctx["c"]["geo"]
    at = {c: q.panel[c][y1][0] for c in cells}
    hi, lo = max(cells, key=lambda c: (at[c], c)), min(cells, key=lambda c: (at[c], c))
    if at[hi] == at[lo]: return None, "every member holds the same value"
    f = {}
    for c in cells: sk_val(ctx, f, c, y1)
    key = lambda c: sk_key(ctx, c, y1)
    # a tile prints every member's name inside it: the tile map only where the request gives the names and every one fits (long names, or names not given:
    # the outline map, which names the asked and the two ends in its margins)
    import wbkit
    fits = q.label_names is not None and all(c in q.label_names and wbkit.tw(q.label_names[c], 12) <= SKEL_TILE_NAME_PX for c in cells)
    wide = len(cells) > TILE_MAX or not fits
    called = set(asked) | {hi, lo}
    cell = lambda c: {"code": c, "at": list(q.points[c]), "value": q.panel[c][y1][1], **({"text": lab(q, f, key(c))} if not wide or c in called else {})}
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "cells": [cell(c) for c in cells],
            "ends": {"lo": lab(q, f, key(lo)), "hi": lab(q, f, key(hi))}, "footnote": read_line("story.map.foot" if wide else "story.tl.foot")}
    # the ends and the count are the drawn cells' (the members with a point), and the section says so; the members it cannot draw are counted in its words
    sc_n(ctx, f, "sk_nc", cells)
    n = sc_total(ctx, f)
    bind = dict(hi=hi, lo=lo, h1=key(hi), l1=key(lo), nc="sk_nc")
    heads = {"P3": [T("story.skel.pl.title", **bind), T("story.skel.pl.title_s", **bind), T("story.skel.pl.title_e", **bind)]}
    sk_alt(heads, "P1", T("story.skel.pl.title_c", **bind), T("story.skel.pl.lead", **bind))
    # the text names the asked's values the head does not already print (the head names the field's two ends: an asked place that is an end, or is level with one,
    # is in the head): both asked, one, or (both are ends) the span between the ends
    in_head = {sk_text(q, *ctx["vals"][key(hi)]), sk_text(q, *ctx["vals"][key(lo)])}
    say = [c for c in (a, b) if sk_text(q, *ctx["vals"][key(c)]) not in in_head]
    if len(say) == 2: text = T("story.skel.pl.text", y1=key(a), a=a, b=b, a1=key(a), b1=key(b))
    elif say: text = T("story.skel.pl.text_one", y1=key(say[0]), a=say[0], a1=key(say[0]))
    else:
        sk_op(ctx, f, "sk_sp", "minus", key(hi), key(lo), q.change)
        text = T("story.skel.pl.text_span", y1=key(hi), sp="sk_sp")
    if len(cells) < len(ctx["mem1"]):
        sk_op(ctx, f, "sk_nr", "minus", n, "sk_nc", "n")
        text += T("story.skel.pl.text_rest", nr="sk_nr")
    return sk_cand(ctx, "sc_place", "member_map" if wide else "tile_map", "story.skel.kicker.place", heads, text, f, data,
                   {"member_map": {"small_marker": "on"}} if wide else {}, {"cells": len(cells), "wide": wide}, "the field on a map, every member filled by its value, the asked named", list(asked)), None


def sc_rank(ctx):
    q, y1, asked, a, b = ctx["q"], ctx["y1"], ctx["asked"], ctx["a"], ctx["b"]
    mem = ctx["mem1"]
    if len(mem) < SKEL_FIELD_MIN: return None, f"fewer than {SKEL_FIELD_MIN} members hold {y1}"
    f = {}
    for c in mem: sk_val(ctx, f, c, y1)
    n = sc_total(ctx, f)
    filt = {**q.fixed, q.by: list(mem)}
    rank = {c: 1 + sum(1 for m in mem if q.panel[m][y1][0] > q.panel[c][y1][0]) for c in (a, b)}
    for c, k in ((a, "sk_pa"), (b, "sk_pb")):
        f[k] = {"op": "position", "table": q.table, "filter": filt, "by": q.by, "code": c, "time": y1, "fmt": "n"}
        ctx["vals"][k] = (rank[c], "n")
    f["sk_sav"] = q.mean(mem, y1)
    ctx["vals"]["sk_sav"] = (sum(q.panel[c][y1][0] for c in mem) / len(mem), q.fmts["value"])
    rows = [{"code": c, "a": q.panel[c][y1][1], "a_text": lab(q, f, sk_key(ctx, c, y1))} for c in mem]
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows, "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)),
            "periods": [sk_period(q, y1)], "period_in_head": True, "refs": [{"kind": "mean", "text": lab(q, f, "sk_sav")}], "lead": list(asked), "accent_only": [a, b],
            "footnote": read_line("story.skel.rk.how")}   # (the simple mean's caveat stands in the page's notes)
    bind = dict(a=a, b=b, pa="sk_pa", pb="sk_pb", n=n)
    heads = {"P2": [T("story.skel.rk.title", **bind)], "P1": [T("story.skel.rk.title_p1", **bind)]}
    sk_alt(heads, "P3", T("story.skel.rk.title_q", **bind), T("story.skel.rk.lead", **bind))
    text = T("story.skel.rk.text", y1=sk_key(ctx, a, y1), n=n, avg="sk_sav")
    return sk_cand(ctx, "sc_rank", "dot_strip", "story.skel.kicker.field", heads, text, f, data, {"dot_strip": {"lead_set": "given", "levels": 8}}, {"rows": len(mem)},
                   "every member at the last year on one axis, the asked named, each one's rank", [a, b]), None


def sc_sizes(ctx):
    q, y1, asked, a, b = ctx["q"], ctx["y1"], ctx["asked"], ctx["a"], ctx["b"]
    pool = [c for c in ctx["mem1"] if c not in asked]
    top3 = sorted(pool, key=lambda c: (-q.panel[c][y1][0], c))[:3]
    if len(top3) < 3: return None, "fewer than three other members hold the last year"
    cells = sorted(set(asked) | set(top3), key=lambda c: (-q.panel[c][y1][0], c))
    mem_n = len(ctx["mem1"])
    vals = {c: q.panel[c][y1][0] for c in cells}
    if min(vals.values()) < 0 or max(vals.values()) <= 0: return None, "a value below 0 or every value 0"
    pr = {c: printed(q, vals[c], q.fmts["value"]) for c in cells}
    if min(pr.values()) < 0 or max(pr.values()) <= 0 or (min(pr.values()) > 0 and 110 * math.sqrt(min(pr.values()) / max(pr.values())) < 6):
        return None, "the smallest circle would be under six px across"
    t = top3[0]
    f = {}
    for c in cells: sk_val(ctx, f, c, y1)
    n = sc_total(ctx, f)
    key = lambda c: sk_key(ctx, c, y1)
    big, small = (a, t) if vals[a] >= vals[t] else (t, a)
    bind = dict(a=a, t=t, a1=key(a), t1=key(t))
    heads = {"P3": [T("story.skel.sz.title", **bind), T("story.skel.sz.title_s", **bind)]}
    # the P1 head leads with an asked member (an unasked top member stays in the text and the picture): the ratio where the asked one is the larger, else its gap below
    if sk_near(ctx, vals[big], vals[small]): pass   # (about level: no head says one is how many times, or how far below, the other)
    elif big == a and plain_times(q, vals[big], vals[small]):
        sk_op(ctx, f, "sk_k", "times", key(big), key(small), q.fmts["times"])
        heads["P1"] = [T("story.skel.strip.title_p1", a=big, b=small, k="sk_k")]
    elif big == t and printed(q, vals[t] - vals[a], q.change) != 0:
        sk_op(ctx, f, "sk_sg", "minus", key(t), key(a), q.change)
        heads["P1"] = [T("story.skel.sz.title_p1", a=a, t=t, g="sk_sg")]
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)), "accent": ctx.get("lead", a),
            "items": [{"code": c, "value": q.panel[c][y1][1], "text": lab(q, f, key(c))} for c in cells], "footnote": read_line("story.skel.sz.how", ask=list(asked))}
    text = T("story.skel.sz.text", y1=key(a), ask=list(asked), top=top3, t1=key(t), n=n)
    return sk_cand(ctx, "sc_sizes", "glyph_row", "story.skel.kicker.sizes", heads, text, f, data, {}, {"items": len(cells), "top": top3},
                   "circles whose area is the value: the asked and the field's highest three", [a, b]), None


def sc_count(ctx):
    q, y1, a, b = ctx["q"], ctx["y1"], ctx["a"], ctx["b"]
    mem = ctx["mem1"]
    if not SKEL_GRID_MIN <= len(mem) <= SKEL_GRID_MAX: return None, f"{len(mem)} members hold {y1}: a grid pair draws {SKEL_GRID_MIN} to {SKEL_GRID_MAX}"
    fd = q.defs.get(q.fmts["value"], {})
    scale, dec = float(fd.get("scale", 1)), int(fd.get("dec", 0))
    v = {c: q.panel[c][y1][0] for c in mem}

    def lit_for(code, up):
        """The members that stand above (below) `code` at the line as it is printed (the grid's rule reads the printed threshold, so a member that prints level
        with the line is neither): None where the code itself would light or nothing lights."""
        shown = round(v[code] * scale, dec) / scale
        lit = sorted(c for c in mem if (v[c] > shown if up else v[c] < shown))
        return lit if lit and code not in lit else None
    pick = None
    for up in (True, False):
        la, lb = lit_for(a, up), lit_for(b, up)
        if la and lb: pick = (up, la, lb); break
    if not pick: return None, "no member stands above both, or below both, of the asked at the printed line (a grid with nothing lit)"
    up, la, lb = pick
    f = {}
    for c in mem: sk_val(ctx, f, c, y1)
    n = sc_total(ctx, f)
    d = "up" if up else "dn"

    def grid(code, lit, kn):
        f[kn] = {"op": "n", "table": q.table, "filter": {**q.fixed, q.by: list(lit)}, "by": q.by, "time": y1, "fmt": "n"}
        ctx["vals"][kn] = (len(lit), "n")
        return {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "mode": "flag", "scale": scale,
                "members": [{"code": c, "value": q.panel[c][y1][1], "flag": c in lit} for c in mem], "rule": {"op": "gt" if up else "lt", "ref": f"fact:{sk_key(ctx, code, y1)}.n"},
                "total": f"fact:{n}", "count": {"src": f"fact:{kn}", "words": ST(f"story.skel.cnt.words_{d}", c=code, n=n)},
                "key": {"lit": ST(f"story.skel.cnt.key_{d}", c=code), "unlit": ST("story.grid.unlit")}}
    data = {"pair": [grid(a, la, "sk_na"), grid(b, lb, "sk_nb")], "footnote": read_line(f"story.skel.cnt.how_{d}")}
    bind = dict(a=a, b=b, na="sk_na", nb="sk_nb")
    heads = {"P2": [T(f"story.skel.cnt.title_{d}", **bind)], "P1": [T(f"story.skel.cnt.title_{d}_p1", **bind)]}
    sk_alt(heads, "P3", T(f"story.skel.cnt.title_q_{d}", **bind), T(f"story.skel.cnt.lead_{d}", **bind))
    text = T("story.skel.cnt.text", y1=sk_key(ctx, a, y1), n=n)
    return sk_cand(ctx, "sc_count", "unit_grid", "story.skel.kicker.count", heads, text, f, data, {"unit_grid": {"sort": "flag_first", "show_names": "none", "cell": 26, "gap": 8}}, {"members": len(mem), "direction": d},
                   "one cell a member, two grids side by side: the members above (below) each of the asked pair", [a, b]), None


def sc_movers_words(ctx, c):
    """B's movers section on a C page: its body says the field's average change over the years, its one small line under the picture says how to read the dots
    (B's body holds that reading itself; the line it had says only the order)."""
    q, y0, y1 = ctx["q"], ctx["y0"], ctx["y1"]
    up = ctx["vals"]["sk_mav1"][0] > ctx["vals"]["sk_mav0"][0]
    k0, k1 = sk_key(ctx, ctx["asked"][0], y0), sk_key(ctx, ctx["asked"][0], y1)
    sc_n(ctx, c["facts"], "sk_nv", ctx["mem"])   # the average is over the members that hold both years: the section says how many
    c["text"] = T("story.skel.c.mv.text_up" if up else "story.skel.c.mv.text_down", y0=k0, y1=k1, avg="sk_mad", nv="sk_nv")
    if "cnt" in (c.get("extra") or {}): c["extra"]["cnt"] = T("story.skel.c.mv.more", nu="sk_nup", nd="sk_ndn")
    c["data"] = {k: v for k, v in c["data"].items() if k != "footnote"}   # (the legend names the two years; no how-to-read line, READ_KEPT)


SC_BUILDERS = (sc_place, sc_rank, sc_sizes, sc_count, sk_movers)


def skeleton_page_c(ctx, why):
    """(cands, dropped) of skeleton C: its sections in order, each made only where its data stands; fewer than SKEL_MIN_SECTIONS is no page."""
    f_head, title, dek = sc_headline(ctx)
    cands, dropped = [], []
    for fn in SC_BUILDERS:
        try: c, w = fn(ctx)
        except Refused as e: c, w = None, str(e)
        if c is None: dropped.append({"angle": fn.__name__, "why": w}); continue
        if c["id"] == "sk_movers": sc_movers_words(ctx, c)
        cands.append(c)
    cands, more = sk_assign(ctx, cands, title)
    dropped += more
    if len(cands) < SKEL_MIN_SECTIONS: return None
    for i, c in enumerate(cands): c["score"] = round(1.0 - 0.01 * i, 2)
    cands[0]["skeleton"] = {"letter": "C", "why": why, "title": title, "dek": dek, "facts": f_head, "dropped": dropped, "last": sk_key(ctx, ctx["a"], ctx["y1"])}
    for c in cands: c["why"] = {**c["why"], "skeleton": "C"}
    return cands, dropped


def skeleton_page(q, r):
    """(cands, dropped) the skeleton's sections in order (ids sk_*), or None where no skeleton is built for this request. Every section is
    made only where its data stands (each builder says why not); fewer than SKEL_MIN_SECTIONS sections is no page (None, today's)."""
    ctx, built, why = skeleton_choice(q, r)
    if built == "C": return skeleton_page_c(ctx, why)
    if built not in ("A", "B"): return None
    if built == "A":
        none = ska_prepare(ctx, why["variant"])
        if none: return None
    f_head, title, dek = sk_headline(ctx) if built == "B" else ska_headline(ctx)
    cands, dropped = [], []
    for fn in SKEL_BUILDERS if built == "B" else SKELA_BUILDERS:
        try: c, w = fn(ctx)
        except Refused as e: c, w = None, str(e)
        if c is None: dropped.append({"angle": fn.__name__, "why": w}); continue
        cands.append(c)
    cands, more = sk_assign(ctx, cands, title)
    dropped += more
    if len(cands) < SKEL_MIN_SECTIONS: return None
    for i, c in enumerate(cands): c["score"] = round(1.0 - 0.01 * i, 2)
    first = cands[0]
    first["skeleton"] = {"letter": built, "why": why, "title": title, "dek": dek, "facts": f_head, "dropped": dropped, "last": sk_key(ctx, ctx["a"], ctx["y1"])}
    for c in cands: c["why"] = {**c["why"], "skeleton": built}
    return cands, dropped


# (12-06, R8) the lead picture's marks, drawn larger than a half-width picture's so the 1140 px board is not left half empty: leaf -> {knob: value}
SKEL_LEAD_STYLE = {"glyph_row": {"max_d": 220, "gap": 48, "align": "fill"}, "nest_area": {"max_d": 260}, "tile_map": {"max_w": 150, "tile_h": 64}}


def compose_skeleton(q, cands):
    """The skeleton page: its sections in the skeleton's order, each with its kicker, head and text (no thesis block, no big numbers, no claim bar), the
    headline over the pair, the risk notes last."""
    sk = cands[0]["skeleton"]
    facts = dict(sk["facts"])
    leaves, style, sections = {}, {}, []
    for c in cands:
        for k, v in c["facts"].items():
            if k in facts and facts[k] != v: raise Refused(f"findings: the fact {k} is declared two ways by two sections")
            facts[k] = v
        leaves[c["layer"]] = c["data"]
        for leaf, kv in (c.get("style") or {}).items(): style[leaf] = {**style.get(leaf, {}), **kv}
        sections.append({"id": c["id"], "layer": c["layer"], "kicker": wording(c["kicker"]), "title": wording(c["title"]), "text": wording(c["text"]), "form": c.get("form")})   # (12-07) the head's form, for the page's own count of forms
    sections[0]["lead"] = True   # (12-06, R8) the first section's picture is the page's lead: its words over it, the picture the content box wide
    for knob, v in SKEL_LEAD_STYLE.get(sections[0]["layer"], {}).items(): style.setdefault(sections[0]["layer"], {}).setdefault(knob, v)   # its marks drawn large, to fill the width
    items = [ST("story.notes.last", last=sk["last"])]
    if any(c["id"] in ("sk_movers", "sk_strip", "sk_sit", "sc_rank", "sk_count") for c in cands): items.append(ST("story.risk.simple_mean"))
    leaves[NOTES] = {"title": ST("story.notes.title"), "items": items}
    sections.append({"id": "notes", "layer": NOTES})
    style["story_layout"] = {**style.get("story_layout", {}), "text_share": SHORT_TEXT_SHARE}
    return {"facts": facts, "sections": sections, "leaves": leaves, "style": style, "title": wording(sk["title"]), "dek": wording(sk["dek"]), "end": None,
            "arc": {"id": "lagging", "picks": [c["id"] for c in cands], "why": None, "skeleton": sk["letter"], "skeleton_why": sk["why"], "skipped": sk["dropped"]}, "opening": False}


# ---------------------------------------------------------------- skeleton A "ratio" (12-06): how many times bigger, one period is enough
# The same five questions on every page, each told by a picture no other section of the page uses (one period of the asked and of the field):
#   sk_sizes    how big each is: glyph_row (area = value), the larger as a multiple of the smaller in the words
#   sk_sit      where they sit among all: dot_strip of the field, the asked named on leaders, the simple average as a rule, a bracket between the two
#               ends saying what share of the field's whole spread their gap is (needs the declared field of SKEL_FIELD_MIN or more)
#   sk_rank     the field's rank: rankbar of the top three, the asked and the bottom two, the higher asked in the accent
#   sk_stretch  how far from the top: nest_area of the field's highest and the two ends (a leader that is no asked place), the highest as a multiple
#   sk_count    how many members are above the average (one period): unit_grid, a cell a member, the ones above the simple average lit; the head says which of
#               the asked are among them, the text how many are below (a count of the field's own members, between SKEL_GRID_MIN and SKEL_GRID_MAX)
#   sk_movers   (an earlier year holding the field too) the change since: change_dots, the same section as B's
# The variant (the domain's last skeleton was A and A is the only one eligible) swaps the first and the fourth picture: nested shapes first, the
# circles against the highest fourth. A page needs SKEL_MIN_SECTIONS of the sections; a refusal of one (its builder says why) leaves the others.
SKELA_SECTIONS = ("sk_sizes", "sk_sit", "sk_rank", "sk_stretch", "sk_count", "sk_movers")
SKELA_RATIO_MAX = 300    # the largest multiple a shape row draws (the smallest shape stays above glyph_row's and nest_area's 6 px floor)
SKELA_GRID_MAX = 240     # members the average grid draws at most (one cell each, SKELA_GRID_COLS a row)
SKELA_GRID_COLS = 20     # cells in a row of the average grid (a half-width board at a 28 px pitch: a field of two hundred is ten rows)
SKELA_APART = 0.05       # the bracket's two dots stand this share of the field's spread apart at least (the strip's dots 8 px apart)
SKEL_PATTERNS.update({"sk_movers": ("P1", "P2"), "sk_sizes": ("P3", "P1"), "sk_sit": ("P2", "P1"), "sk_rank": ("P1", "P3"), "sk_stretch": ("P3", "P1"), "sk_count": ("P2", "P1")})


def ska_prepare(ctx, variant=False):
    """None, or why A has no page: sets the year the page tells (y1: the latest year the asked share that at least SKEL_FIELD_MIN of the declared field
    hold, else the latest the asked share), the earlier year the change is told from (y0: the earliest such year before it that the field holds too),
    the pair of the asked furthest apart at y1 (a the higher, b the lower), the field at y1 (mem1) and at both years (mem), the variant flag."""
    q, asked, declared = ctx["q"], ctx["asked"], ctx["declared"]
    common = sorted(set.intersection(*(set(q.panel[c]) for c in asked)))
    if not common: return "the asked share no year"
    held = lambda y: sum(1 for c in q.panel if y in q.panel[c])
    cand = [y for y in common if not declared or held(y) >= SKEL_FIELD_MIN] or common
    y1 = cand[-1]
    ends = sk_ends(ctx["view"], asked, [y1])
    if not ends: return "the asked stand level at the last year"
    a, b = ends[:2]
    if printed(q, abs(q.panel[a][y1][0] - q.panel[b][y1][0]), q.change) == 0: return "the gap between the asked prints as 0"
    mem1 = sorted(c for c in q.panel if y1 in q.panel[c]) if declared else []
    both = lambda y: sorted(c for c in mem1 if y in q.panel[c])
    ys0 = [y for y in cand if y < y1 and len(both(y)) >= SKEL_MOVERS_MIN and all(c in both(y) for c in asked)]
    y0 = ys0[0] if declared and ys0 else None
    ctx.update(y0=y0, y1=y1, ys=[y for y in (y0, y1) if y], a=a, b=b, mem1=mem1, mem=both(y0) if y0 else [], variant=bool(variant), ends=ends, cross=None)
    return None


def ska_headline(ctx):
    """(facts, title, dek): the gap between the pair at the last year, as every skeleton's headline says it (the dek prints no number)."""
    q, a, b, y1 = ctx["q"], ctx["a"], ctx["b"], ctx["y1"]
    f = {}
    ka1, kb1 = sk_val(ctx, f, a, y1), sk_val(ctx, f, b, y1)
    sk_op(ctx, f, "sk_d", "minus", ka1, kb1, q.change)
    near = sk_near(ctx, q.panel[a][y1][0], q.panel[b][y1][0])
    return f, T("story.skel.title_near" if near else "story.skel.title_gap", a=a, b=b, y1=ka1, d="sk_d"), T("story.skela.dek", a=a, b=b)


def ska_filt(ctx):
    """The field's own filter (the members holding the last year): every rank and count of the page reads it."""
    q = ctx["q"]
    return {**q.fixed, q.by: sorted(ctx["mem1"])}


def ska_pos(ctx, f, c):
    """The rank of place c in the field at the last year (op position over the field's own members); its key."""
    q, y1, filt = ctx["q"], ctx["y1"], ska_filt(ctx)
    at = {m: q.panel[m][y1][0] for m in ctx["mem1"]}
    k = f"ska_pos_{c.lower()}"
    f[k] = {"op": "position", "table": q.table, "filter": filt, "by": q.by, "code": c, "time": y1, "fmt": "n"}
    ctx["vals"][k] = (1 + sum(1 for v in at.values() if v > at[c]), "n")
    return k


def ska_n(ctx, f):
    """How many members the field holds at the last year (op n); its key."""
    q = ctx["q"]
    f["ska_n"] = {"op": "n", "table": q.table, "filter": ska_filt(ctx), "by": q.by, "time": ctx["y1"], "fmt": "n"}
    ctx["vals"]["ska_n"] = (len(ctx["mem1"]), "n")
    return "ska_n"


def ska_shapes(ctx, f, codes, ratio_key, hi, lo, layer):
    """The data of a shape row over `codes` at the last year (area = value): glyph_row or nest_area, the ratio hi over lo a fact of the section. (data, why)."""
    q, y1 = ctx["q"], ctx["y1"]
    keys = {c: sk_val(ctx, f, c, y1) for c in codes}
    sk_op(ctx, f, ratio_key, "times", keys[hi], keys[lo], q.fmts["times"])
    items = [{"code": c, "value": q.panel[c][y1][1], "text": lab(q, f, keys[c])} for c in sorted(codes, key=lambda c: (-q.panel[c][y1][0], c))]
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "items": items, "accent": hi, "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)),
            "footnote": read_line("story.skela.read.nest" if layer == "nest_area" else "story.skela.read.glyph")}   # how to read it: one line under the picture, said once on the page
    if layer == "nest_area": data["ratio"] = {"src": f"fact:{ratio_key}.n", "words": ST("story.skela.times"), "lead": ST("story.skela.times_lead", hi=hi, lo=lo)}
    return data


def ska_pair_ok(ctx, codes, hi, lo, distinct=False):
    """Why a shape row over `codes` cannot be drawn (None where it can): a value at or under 0, a multiple that is no plain ratio or too large for the
    smallest shape to stay visible, two values alike where the shapes nest."""
    q, y1 = ctx["q"], ctx["y1"]
    v = {c: q.panel[c][y1][0] for c in codes}
    if min(v.values()) <= 0: return "a value at or under 0 (an area holds only a positive value)"
    if not plain_times(q, v[hi], v[lo]): return "the larger is no plain multiple of the smaller"
    if v[hi] / v[lo] > SKELA_RATIO_MAX: return "the larger is too many times the smaller for an area"
    if distinct and len(set(v.values())) < len(v): return "two places hold one value"
    return None


def ska_sizes(ctx):
    q, a, b, y1, asked = ctx["q"], ctx["a"], ctx["b"], ctx["y1"], ctx["asked"]
    layer = "nest_area" if ctx["variant"] else "glyph_row"
    why = ska_pair_ok(ctx, asked, a, b, distinct=layer == "nest_area")
    if why: return None, why
    f = {}
    data = ska_shapes(ctx, f, asked, "ska_k", a, b, layer)
    ka1, kb1 = sk_key(ctx, a, y1), sk_key(ctx, b, y1)
    bind = dict(a=a, b=b, a1=ka1, b1=kb1, k="ska_k")
    heads = {"P3": [T("story.skela.sizes.title", **bind), T("story.skela.sizes.title_s", **bind)], "P1": [T("story.skela.sizes.title_p1", **bind)]}
    sk_alt(heads, "P2", T("story.skela.sizes.title_k", **bind), T("story.skela.sizes.lead", **bind), True)
    text = T("story.skela.sizes.text", **bind)
    return sk_cand(ctx, "sk_sizes", layer, "story.skela.kicker.sizes", heads, text, f, data, {}, {"shapes": len(asked)},
                   "one shape for each asked place, its area the value", [a, b]), None


def ska_sit(ctx):
    q, a, b, y1, asked, mem = ctx["q"], ctx["a"], ctx["b"], ctx["y1"], ctx["asked"], ctx["mem1"]
    if not ctx["declared"] or len(mem) < SKEL_FIELD_MIN: return None, f"the request declares fewer than {SKEL_FIELD_MIN} members that hold {y1}"
    if not set(asked) <= set(mem): return None, "an asked place is no member of the declared field"
    at = {c: q.panel[c][y1][0] for c in mem}
    hi, lo = min(mem, key=lambda c: (-at[c], c)), min(mem, key=lambda c: (at[c], c))
    spread = at[hi] - at[lo]
    if spread <= 0: return None, "every member holds the same value"
    if abs(at[a] - at[b]) < SKELA_APART * spread: return None, "the two ends' dots stand too close for a bracket"
    avg = sum(at.values()) / len(mem)
    f = {}
    for c in mem: sk_val(ctx, f, c, y1)
    ka, kb = sk_key(ctx, a, y1), sk_key(ctx, b, y1)
    f["sk_sav"] = q.mean(mem, y1)
    ctx["vals"]["sk_sav"] = (avg, q.fmts["value"])
    up = at[a] >= avg
    if printed(q, abs(at[a] - avg), q.change) == 0: return None, "the higher asked place's gap to the average prints as 0"
    sk_op(ctx, f, "ska_g", "minus", ka if up else "sk_sav", "sk_sav" if up else ka, q.change)
    # (12-07) the bracket between the two asked says how many members lie between them (a count, op n over those members: the same on a linear and a log
    # axis), not a share of the axis's span ("share of the whole span", which a reader could not place); two asked with no member between them have no bracket
    lo_a, hi_a = sorted((at[a], at[b]))
    between = sorted(c for c in mem if lo_a < at[c] < hi_a)
    if between: sc_n(ctx, f, "ska_nb", between)
    rows = [{"code": c, "a": q.panel[c][y1][1], "a_text": lab(q, f, sk_key(ctx, c, y1))} for c in mem]
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows, "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)),
            "periods": [sk_period(q, y1)], "period_in_head": True, "refs": [{"kind": "mean", "text": lab(q, f, "sk_sav")}], "lead": list(asked), "accent_only": [a, b],
            "legend": "dot.legend_plain"}   # (the simple mean's caveat stands once, in the page's notes)
    if between: data["bracket"] = {"from": b, "to": a, "text": ST("story.skela.sit.bracket", nb="ska_nb")}
    k = "hi" if up else "lo"
    bind = dict(a=a, g="ska_g")
    heads = {"P2": [T(f"story.skela.sit.title_{k}", **bind), T(f"story.skela.sit.title_{k}_s", **bind)], "P1": [T(f"story.skela.sit.title_{k}_p1", **bind)]}
    if sk_near(ctx, at[a], avg): heads = {"P2": [T("story.skela.sit.title_near", **bind)]}   # (a gap this small is no "how much higher": the head says it is about at the average)
    text = T("story.skela.sit.text", a=a, a1=ka, avg="sk_sav")
    return sk_cand(ctx, "sk_sit", "dot_strip", "story.skela.kicker.sit", heads, text, f, data, {"dot_strip": {"lead_set": "given", "levels": 8}}, {"rows": len(mem)},
                   "every member at the last year on one axis, the asked ones named, a bracket between the two ends", [a, b]), None


def ska_rank(ctx):
    q, a, b, y1, asked, mem = ctx["q"], ctx["a"], ctx["b"], ctx["y1"], ctx["asked"], ctx["mem1"]
    if not ctx["declared"] or len(mem) < SKEL_FIELD_MIN: return None, f"the request declares fewer than {SKEL_FIELD_MIN} members that hold {y1}"
    if not set(asked) <= set(mem): return None, "an asked place is no member of the declared field"
    at = {c: q.panel[c][y1][0] for c in mem}
    if min(at.values()) < 0: return None, "a value below 0 (a bar cannot be drawn)"
    order = sorted(at, key=lambda c: (-at[c], c))
    if at[order[0]] == at[order[-1]]: return None, "every member holds the same value"
    t = order[0]
    keep = sorted(dict.fromkeys(order[:3] + list(asked) + order[-2:]), key=lambda c: (-at[c], c))
    f = {}
    for c in keep: sk_val(ctx, f, c, y1)
    pa, pb, n = ska_pos(ctx, f, a), ska_pos(ctx, f, b), ska_n(ctx, f)
    rows = []
    for c in keep:
        f[f"ska_g_{c.lower()}"] = {"op": "minus", "a": sk_key(ctx, c, y1), "b": sk_key(ctx, t, y1), "fmt": q.change}
        rows.append({"code": c, "value": q.panel[c][y1][1], "value_text": lab(q, f, sk_key(ctx, c, y1)), "share_text": lab(q, f, f"ska_g_{c.lower()}"), "rank": lab(q, f, ska_pos(ctx, f, c)),
                     **({"share_none": True} if c == t else {})})   # (every bar names its rank; where two ranks are not next to each other the leaf draws a gap line)
    data = {"title": SW(q.head_name), "unit": q.unit, "share_head": ST("story.rank.gap_top_head"), "name_kind": "place", "rows": rows, "highlight": a, "omit": ST("story.rank.omit")}
    if len(keep) < len(order): data["omit_count"] = len(order) - len(keep)
    bind = dict(a=a, b=b, pa=pa, pb=pb, n=n, t=t, t1=sk_key(ctx, t, y1))
    heads = {"P1": [T("story.skela.rank.title_p1", **bind)], "P3": [T("story.skela.rank.title", **bind), T("story.skela.rank.title_s", **bind)]}
    sk_alt(heads, "P2", T("story.skela.rank.title_q", **bind), T("story.skela.rank.lead", **bind))
    text = T("story.skela.rank.text", **bind)
    extra = {}
    if ctx["vals"][pb][0] > ctx["vals"][pa][0]:   # (how far apart the asked stand in the ranking, and each one's share of the field above it and itself)
        sk_op(ctx, f, "ska_pd", "minus", pb, pa, "n")
        extra["apart"] = T("story.skela.rank.more_d", pd="ska_pd")
        for k, kk in ((pa, "ska_psa"), (pb, "ska_psb")):
            f[kk] = {"op": "share", "a": k, "b": n, "fmt": "pct"}; ctx["vals"][kk] = (ctx["vals"][k][0] / ctx["vals"][n][0], "pct")
        if all(1 <= round(100 * ctx["vals"][kk][0]) <= 99 for kk in ("ska_psa", "ska_psb")): extra["share"] = T("story.skela.rank.more_s", a=a, b=b, psa="ska_psa", psb="ska_psb")
    return sk_cand(ctx, "sk_rank", "rankbar", "story.skela.kicker.rank", heads, text, f, data, {}, {"rows": len(keep), "of": len(mem)},
                   "the field's rank at the last year: the top three, the asked and the bottom two", [a, b], extra), None


def ska_stretch(ctx):
    q, a, b, y1, asked, mem = ctx["q"], ctx["a"], ctx["b"], ctx["y1"], ctx["asked"], ctx["mem1"]
    if not ctx["declared"] or len(mem) < SKEL_FIELD_MIN: return None, f"the request declares fewer than {SKEL_FIELD_MIN} members that hold {y1}"
    t = min(mem, key=lambda c: (-q.panel[c][y1][0], c))   # the rank section's first row
    if t in asked: return None, "the field's highest is an asked place (no new comparison)"
    codes = [t, a, b]
    layer = "glyph_row" if ctx["variant"] else "nest_area"
    why = ska_pair_ok(ctx, codes, t, b, distinct=True)
    if why: return None, why
    f = {}
    data = ska_shapes(ctx, f, codes, "ska_kt", t, b, layer)
    sk_op(ctx, f, "ska_td", "minus", sk_key(ctx, t, y1), sk_key(ctx, b, y1), q.change)
    bind = dict(t=t, a=a, b=b, t1=sk_key(ctx, t, y1), a1=sk_key(ctx, a, y1), b1=sk_key(ctx, b, y1), kt="ska_kt", td="ska_td")
    heads = {"P3": [T("story.skela.stretch.title", **bind), T("story.skela.stretch.title_s", **bind)], "P1": [T("story.skela.stretch.title_p1", **bind)]}
    sk_alt(heads, "P2", T("story.skela.stretch.title_k", **bind), T("story.skela.stretch.lead", **bind), True)
    text = T("story.skela.stretch.text", **bind)
    return sk_cand(ctx, "sk_stretch", layer, "story.skela.kicker.stretch", heads, text, f, data, {}, {"leader": t},
                   "the field's highest and the two ends as shapes, area the value", [t, a, b]), None


def ska_count(ctx):
    """How many members stand above the field's simple average at the last year (the average the page's sit section draws as its rule): one grid, a cell a member, the
    lit ones above the average as it is printed. The head names the count and which of the asked are among them; the text the count below it."""
    q, y1, a, b, asked, mem = ctx["q"], ctx["y1"], ctx["a"], ctx["b"], ctx["asked"], ctx["mem1"]
    if not ctx["declared"] or len(mem) < SKEL_FIELD_MIN: return None, f"the request declares fewer than {SKEL_FIELD_MIN} members that hold {y1}"
    if not set(asked) <= set(mem): return None, "an asked place is no member of the declared field"
    if not SKEL_GRID_MIN <= len(mem) <= SKELA_GRID_MAX: return None, f"{len(mem)} members hold {y1}: a grid draws {SKEL_GRID_MIN} to {SKELA_GRID_MAX}"
    fd = q.defs.get(q.fmts["value"], {})
    scale, dec = float(fd.get("scale", 1)), int(fd.get("dec", 0))
    v = {c: q.panel[c][y1][0] for c in mem}
    shown = round(sum(v.values()) / len(mem) * scale, dec) / scale   # the grid's rule reads the average as it is printed
    lit, below = sorted(c for c in mem if v[c] > shown), sorted(c for c in mem if v[c] < shown)
    if not lit or not below: return None, "no member stands above the printed average, or none below it (a grid with nothing lit, or a count with nothing to add)"
    f = {}
    for c in mem: sk_val(ctx, f, c, y1)
    f["sk_sav"] = q.mean(mem, y1)
    ctx["vals"]["sk_sav"] = (sum(v.values()) / len(mem), q.fmts["value"])
    n = ska_n(ctx, f)
    nu, nl = sc_n(ctx, f, "ska_nu", lit), sc_n(ctx, f, "ska_nl", below)
    grid = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "mode": "flag", "scale": scale,
            "members": [{"code": c, "value": q.panel[c][y1][1], "flag": c in lit} for c in mem], "rule": {"op": "gt", "ref": "fact:sk_sav.n"},
            "total": f"fact:{n}", "count": {"src": f"fact:{nu}", "words": ST("story.skela.cnt.words", n=n)}, "key": {"lit": ST("story.skela.cnt.key_lit"), "unlit": ST("story.grid.unlit")},
            "footnote": read_line("story.skela.cnt.how")}
    d = "ab" if a in lit and b in lit else "a" if a in lit else "none"
    bind = dict(a=a, b=b, nu=nu, nl=nl)
    heads = {"P2": [T(f"story.skela.cnt.title_{d}", **bind), T(f"story.skela.cnt.title_{d}_s", **bind)], "P1": [T(f"story.skela.cnt.title_{d}_p1", **bind)]}
    text = T("story.skela.cnt.text", **bind)
    f["ska_nsh"] = {"op": "share", "a": nu, "b": n, "fmt": "pct"}; ctx["vals"]["ska_nsh"] = (len(lit) / len(mem), "pct")
    extra = {"share": T("story.skela.cnt.more", nsh="ska_nsh")} if 1 <= round(100 * len(lit) / len(mem)) <= 99 else {}   # (the share of the field above the average)
    return sk_cand(ctx, "sk_count", "unit_grid", "story.skela.kicker.count", heads, text, f, grid, {"unit_grid": {"sort": "flag_first", "show_names": "none", "cell": 22, "gap": 6, "cols": SKELA_GRID_COLS}},
                   {"members": len(mem), "above": len(lit), "below": len(below), "asked_above": d}, "one cell a member, the ones above the simple average lit", [a, b], extra), None


def ska_movers(ctx):
    """The change since the earlier year the field holds too: B's section (sk_movers), told over the pair a, b."""
    if not ctx["y0"]: return None, "no earlier year holds the field"
    c, why = sk_movers(ctx)
    if c is None: return None, why
    q, a, b, y0, y1 = ctx["q"], ctx["a"], ctx["b"], ctx["y0"], ctx["y1"]
    d = "".join("u" if q.panel[x][y1][0] - q.panel[x][y0][0] > 0 else "d" for x in (a, b))
    c["heads"]["P2"] = [T(f"story.skela.mv.title_{d}", a=a, b=b, da="sk_da", db="sk_db", y0=sk_key(ctx, a, y0))]   # (a question the page's other heads leave: since the earlier year)
    return c, None


SKELA_BUILDERS = (ska_sizes, ska_sit, ska_rank, ska_stretch, ska_count, ska_movers)


def angle_rank(q):
    if named_field(q): return angle_place(q)
    members = {c: s for c, s in q.panel.items()}
    if len(members) < RANK_MIN and not short_field(q): return None, f"fewer than {RANK_MIN} members"
    if len(members) > RANK_MAX: return None, f"more than {RANK_MAX} members (a ranking of them would not fit one picture)"
    years = set.intersection(*(set(s) for s in members.values()), *([set(q.wseries)] if q.wseries else []))
    if not years: return None, "no year in which every member (and the whole) has a value"
    y = max(years)
    at = {c: s[y][0] for c, s in members.items()}
    if any(v < 0 for v in at.values()): return None, "a value below 0 (a bar cannot be drawn)"
    hi = max(at, key=lambda c: (at[c], c))
    lo = min(at, key=lambda c: (at[c], c))
    if at[hi] == at[lo]: return None, "every member holds the same value"
    key = lambda c: f"r_{c.lower()}"
    ref_code = q.whole if q.wseries else hi          # the row the share column is measured from
    f, rows = {}, []
    pct = (q.defs.get(q.fmts["value"]) or {}).get("suffix", "").strip() == "%"
    codes = sorted(members) + ([q.whole] if q.wseries else [])
    for c in codes:
        f[key(c)] = q.value(c, y)
    for c in codes:
        f[f"g_{c.lower()}"] = {"op": "minus", "a": key(c), "b": key(ref_code), "fmt": q.change}
        rows.append({"code": c, "value": (q.wseries[y] if c == q.whole else members[c][y])[1], "value_text": lab(q, f, key(c)),
                     "share_text": f"fact:g_{c.lower()}.n" if pct else lab(q, f, f"g_{c.lower()}"), **({"share_none": True} if c == ref_code else {})})   # a gap of a percent: the number alone (the head says points); no cell for the row it is measured from (its gap is 0)
    sturdy = clamp(len(members) / 20)
    size = clamp((at[hi] - at[lo]) / at[hi])
    g = q.goal()
    if q.wseries:
        # among the members and the whole alone: an aggregate the rows hold beside them (World, a region, EA20) is no place of the rank
        f["pos"] = {"op": "position", "table": q.table, "filter": {**q.fixed, q.by: sorted(members) + [q.whole]}, "by": q.by, "code": q.whole, "time": y, "fmt": "n"}
        n_above = sum(1 for v in at.values() if v > q.wseries[y][0])
        frac = n_above / len(members)                   # 0 = the whole above every member, 1 = below every member
        surprise = clamp(0.3 + 0.7 * abs(frac - 0.5) * 2)
        title = T("story.rank.title", w=q.whole, hi=hi, lo=lo, y=key(hi), pos="pos")
        text = T("story.rank.text_goal" if g else "story.rank.text", w=q.whole, hi=hi, lo=lo, y=key(hi), rhi=key(hi), rlo=key(lo), rw=key(q.whole), pos="pos")
        claim = {"num": "fact:pos", "head": T("story.rank.claim", w=q.whole)}
        head, why_line = ST("story.rank.gap_head" + "_pp" * pct), "every member's value at the last year, highest first, and where the whole stands"
        why = {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "above_whole": n_above}
    else:
        surprise = 0.5
        title = T("story.rank.title_top" + plain_ends(at[hi], at[lo]), hi=hi, lo=lo, rhi=key(hi), rlo=key(lo))
        text = T("story.rank.text_top", hi=hi, lo=lo, y=key(hi))
        claim = {"num": f"fact:{key(hi)}", "head": T("story.rank.claim_top", hi=hi)}
        head, why_line = ST("story.rank.gap_top_head" + "_pp" * pct), "every member's value at the last year, highest first"
        why = {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3)}
    if g: f["goal"] = g[2]
    ill = illus_pair(q, at)   # the members' values at the page's year (the whole is a row of the leaf, not a member of the ranking)
    if ill: q.illus["rank"] = {"members": ill["members"]}
    data = {"title": SW(q.head_name), "unit": q.unit, "share_head": head, "name_kind": "place", "rows": rows,
            "highlight": q.whole if q.wseries else hi,   # the code of the row the page draws in the accent (story.rank_style reads it)
            "omit": ST("story.rank.omit")}   # a long rank folds to its ends and the highlighted row (the leaf's fold_over), this line where rows are left out
    if q.wseries:   # each end as a multiple of the whole, where the end is on the side its words say
        w0 = q.wseries[y][0]
        hx = at[hi] > w0 and ratio(q, f, "t_hi", key(hi), key(q.whole), at[hi], w0)
        lx = at[lo] < w0 and ratio(q, f, "t_lo", key(lo), key(q.whole), at[lo], w0, flip=True)
        anns = [note(f"g_{hi.lower()}", "story.note.rank.hi" + "_x" * hx, hi=hi, w=q.whole, rw=key(q.whole), tx="t_hi"),
                note(f"g_{lo.lower()}", "story.note.rank.lo" + "_x" * lx, lo=lo, w=q.whole, rw=key(q.whole), tx="t_lo")]
    else:
        lx = ratio(q, f, "t_lo", key(lo), key(hi), at[lo], at[hi], flip=True)
        anns = [note(f"g_{lo.lower()}", "story.note.rank.lo_top" + "_x" * lx, lo=lo, hi=hi, rhi=key(hi), tx="t_lo")]
        if short_field(q) and 1 <= round(100 * at[lo] / at[hi]) <= 95:
            # (12-06) a quantity is the star once: the headline prints both ends, so the section says the new thing, the lowest as a share of the
            # highest, and its note the gap alone (no second print of the highest's value, no multiple of the same two numbers)
            f["sh_lo"] = {"op": "share", "a": key(lo), "b": key(hi), "fmt": "pct"}
            claim = {"num": "fact:sh_lo", "head": T("story.short.rank.claim", lo=lo, hi=hi), "bare": True}
            anns = [note(f"g_{lo.lower()}", "story.short.rank.note", lo=lo, hi=hi)]
    # the class look (the leaf's class_cuts): the bars in three classes by two ticks of the top value's axis, the cuts as labelled gridlines, and
    # the two ends each noted in the picture, short ("highest: N times the lowest", "lowest: N below the highest", the numbers facts of this
    # section; the cards keep their own notes); kept to a rank whose whole, where it is a row, lies between its members
    # (the first bar is the highest member's, the last the lowest's)
    cc = class_cuts(q, f, at, key(hi), "rank_axis") if not q.wseries or at[lo] <= q.wseries[y][0] <= at[hi] else None
    top = illus_top_class(q, at, cc)   # with classes, the opening picture counts the top class (an etching of the energy topic; any other topic ignores the look)
    if top: q.illus["rank"] = top
    style = None
    if cc:
        data["classes"] = {"cuts": cc["refs"]}
        # (11-29, a judge read "highest: N times the lowest" as the headline's own two ends restated) each end is set against the member
        # next to it (the second highest, the second lowest: a minus in points, else a multiple), a pair the headline does not compare; an end
        # whose neighbour ties with it or with the one after it, or prints alike, has no note (data "omitted"); where neither end has
        # one, the chart keeps its old notes on the two ends (the page's annotation rule: a chart keeps one note on an extreme)
        ends, data["omitted"] = [], []
        desc = sorted(at, key=lambda c: (-at[c], c))
        for end, nb, nxt, tag in ((hi, desc[1], desc[2] if len(desc) > 2 else None, "hi2"), (lo, desc[-2], desc[-3] if len(desc) > 2 else None, "lo2")):
            if tag == "lo2" and not pct: continue   # the lowest row's note stands right of its value: a points gap only, as before
            clear = at[nb] != at[end] and (nxt is None or at[nxt] != at[nb])
            big, small = (end, nb) if tag == "hi2" else (nb, end)
            v = clear and versus(q, f, f"e_{tag}", key(big), key(small), at[big], at[small], only_up=True)
            if tag == "hi2" and clear and not v and printed(q, at[big] - at[small], q.change) != 0:
                # a multiple that prints 1.0 says nothing: the top's thin lead over the second as the difference (op minus, the change format)
                f["vs_e_hi2"] = {"op": "minus", "a": key(big), "b": key(small), "fmt": q.change}
                v = ("pp", True, "vs_e_hi2")
            if v: ends.append({"code": end, "text": ST(f"story.note.rank.end_{tag}_{v[0]}", b=nb, d=v[2]), "cmp": cmp_note(f, v[2])})
            else: data["omitted"].append({"what": f"rank_end_{tag}", "why": "no_partner"})
        if not ends:
            data["omitted"] = []
            if ratio(q, f, "e_x", key(lo), key(hi), at[lo], at[hi], flip=True): ends.append({"code": hi, "text": ST("story.note.rank.end_hi", lo=lo, xt="e_x"), "cmp": cmp_note(f, "e_x")})
            gap = versus(q, f, "e", key(hi), key(lo), at[hi], at[lo])
            if gap and gap[0] == "pp": ends.append({"code": lo, "text": ST("story.note.rank.end_lo", hi=hi, d=gap[2]), "cmp": cmp_note(f, gap[2])})
        if not data["omitted"]: del data["omitted"]
        style = {"rankbar": {"class_cuts": "on", "cut_lines": "on", "bar_scale": "fixed_axis", **({"end_notes": "on"} if ends else {})}}
        if ends: data["end_notes"] = ends
    return with_part({"angle": "rank", "shows": [q.shows(y, "rank")], "about": [hi, lo], "layer": "rankbar", "kicker": T("story.rank.kicker"), "title": title, "text": text, "facts": f, "data": data,
            "claim": claim, "notes": [], "members": True, "last": key(hi),
            "anns": anns, **({"style": style} if style else {}),
            "score": round(size * surprise * sturdy, 4), "why": why, "summary": why_line}, grid_part(q, y, sorted(members))), None


def by_direction(v, rose, fell, flat):
    """The word key for a change printed as its size (the larger value less the smaller, never below 0): the rise word when the change
    v is above 0, the fall word below 0, the neutral word at 0, so a size never reads as a rise when the value fell."""
    return rose if v > 0 else fell if v < 0 else flat


def sm_index(f, data, series, last_key, first_key, first_def, change_fmt, ref=None):
    """Draw the small multiples as an index where a cell would draw flat on the shared scale (sm_scale.wants_index, over the
    cells the leaf draws: `series` each cell's values in period order, `ref` the whole's line, the data's target): every number the
    index prints is a fact of the ops layer 1 checks, declared into f. Each cell's change since the first period: its first value
    (first_key(c), declared as first_def(c) unless f holds it), the larger of its two ends less the smaller (op minus, change_fmt), and
    that over the first value (op share, a percent); its sign the words' (story.sm.ix_up / ix_down, as story.level.up / down write
    one), its words "about the same" where the percent prints 0. The key line says the axis is an index from the first year, in words
    with no number (story.sm.ix_label). True when the data now draws the index; untouched (False) otherwise."""
    import sm_scale as SM   # the scale and index alone (no drawing kit, no file read)
    cells = [series[c["code"]] for c in data["cells"]]
    if not SM.wants_index(cells, ref, data.get("target")): return False
    for c in data["cells"]:
        code, vals = c["code"], series[c["code"]]
        k0 = first_key(code); f.setdefault(k0, first_def(code))
        d = vals[-1] - vals[0]
        if round(100 * abs(d) / vals[0]) == 0:
            c["change"] = ST("story.sm.ix_flat"); continue
        up, k1 = d > 0, last_key(code)
        kd, kp = f"ixd_{code.lower()}", f"ixp_{code.lower()}"
        f[kd] = {"op": "minus", "a": k1 if up else k0, "b": k0 if up else k1, "fmt": change_fmt}
        f[kp] = {"op": "share", "a": kd, "b": k0, "fmt": "pct"}
        c["change"] = ST("story.sm.ix_up" if up else "story.sm.ix_down", p=kp)
    data["index"] = {"label": ST("story.sm.ix_label")}
    return True


def named_members(by_id, ids, subject=None):
    """The member codes the page's sections name, in order of appearance: the page's subject, then each section's `about` (the members its headline,
    line and chart notes name) in the page's section order."""
    out = [subject] if subject else []
    for i in ids:
        out += list((by_id.get(i) or {}).get("about") or [])
    return list(dict.fromkeys(out))


CELL_FACT = re.compile(r"^(sm|sm0|ixp|ixd|ixb)_(\w+)$")   # the facts a cell of the small multiples makes (its last value, its index change)


def trim_cells(by_id, ids, subject=None):
    """by_id with the members finding's grid cut to SM_DRAW cells: the members the page names first (named_members, in order of appearance; more than
    SM_DRAW named: the first SM_DRAW of them, the later ones are not drawn), then the rest by the old rule (the highest and the lowest at the last
    period, alternating from the highest). A cell left out takes its facts with it, so nothing about it can print. Other angles are unchanged."""
    sm = by_id.get("members")
    if not sm or sm.get("layer") != "small_multiples" or len(sm["data"]["cells"]) <= SM_DRAW: return by_id
    cells = sm["data"]["cells"]
    codes = [c["code"] for c in cells]
    named = [c for c in named_members(by_id, ["members", *ids], subject) if c in codes][:SM_DRAW]   # its own two ends first: its headline and its facts (the "last" fact) name them
    rest = [c for c in sm["cell_order"] if c in codes and c not in named]   # by the last value, high to low (angle_members)
    room = SM_DRAW - len(named)
    keep = set(named) | set(rest[:(room + 1) // 2] + rest[len(rest) - room // 2:] if room else [])
    gone = {c.lower() for c in codes if c not in keep}
    facts = {k: v for k, v in sm["facts"].items() if not ((m := CELL_FACT.match(k)) and m[2] in gone)}
    data = {**sm["data"], "cells": [c for c in cells if c["code"] in keep]}
    return {**by_id, "members": {**sm, "data": data, "facts": facts}}


def angle_members(q):
    members = dict(q.panel)
    if len(members) < SM_MIN: return None, f"fewer than {SM_MIN} members"
    common = set.intersection(*(set(s_) for s_ in members.values()))
    ys = run_years({y: 1 for y in sorted(common)}) if common else []
    if len(ys) < SM_YEARS: return None, f"the members share fewer than {SM_YEARS} years in a row"
    y0, y1 = ys[0], ys[-1]
    if len(members) > SM_MAX:  # the highest and the lowest at the last year
        order = sorted(members, key=lambda c: (-members[c][y1][0], c))
        keep = set(order[:SM_MAX // 2] + order[-(SM_MAX // 2):])
        members = {c: s_ for c, s_ in members.items() if c in keep}
    ch = {c: s_[y1][0] - s_[y0][0] for c, s_ in members.items()}
    hi = max(ch, key=lambda c: (ch[c], c))
    lo = min(ch, key=lambda c: (ch[c], c))
    if ch[hi] <= ch[lo]: return None, "every member changed alike"
    if ch[hi] == 0 or ch[lo] == 0: return None, "a member that stands furthest out did not move"
    allv = [s_[y][0] for s_ in members.values() for y in ys]
    span = max(allv) - min(allv)
    if span <= 0: return None, "every value is the same"
    key = lambda c: f"sm_{c.lower()}"
    f = {}
    for c in members:
        f[key(c)] = q.value(c, y1)
    for c in (hi, lo):
        f[f"sm0_{c.lower()}"] = q.value(c, y0)
    def d(c, up):  # the change, the larger value less the smaller
        a, b = (key(c), f"sm0_{c.lower()}") if up else (f"sm0_{c.lower()}", key(c))
        return {"op": "minus", "a": a, "b": b, "fmt": q.change}
    f["dhi"], f["dlo"] = d(hi, ch[hi] > 0), d(lo, ch[lo] > 0)
    if ch[hi] > 0 and ch[lo] < 0: tk = "story.sm.title_split"
    elif ch[lo] > 0: tk = "story.sm.title_up"
    else: tk = "story.sm.title_down"
    hot = key(hi)
    # what the two notes stand against: the whole's last value, else the members' simple mean at the last year (the page's own word for it)
    whole_at, by_mean = (q.wseries[y1][0], False) if q.whole and q.wseries and y1 in q.wseries else (None, False)
    if whole_at is not None: f["sm_w"] = q.value(q.whole, y1)
    else:
        pool = sorted(c for c, s_ in q.panel.items() if y1 in s_)
        if len(pool) >= 3:
            f["sm_w"] = q.mean(pool, y1)
            whole_at, by_mean = sum(q.panel[c][y1][0] for c in pool) / len(pool), True
    bind = dict(hi=hi, lo=lo, y0=f"sm0_{hi.lower()}", y1=hot)
    ref = None
    if q.wseries and all(y in q.wseries for y in ys):
        ref = {"code": q.whole, "points": [q.wseries[y][1] for y in ys], "label": ST("story.sm.ref", w=q.whole)}
    g = q.goal()
    target = None
    if g and 0 < g[0] <= 1.5 * max(allv):
        f["goal"] = g[2]
        target = {"text": lab(q, f, "goal"), "scale": float(q.defs[q.fmts["value"]].get("scale", 1)), "label": ST("story.sm.target")}
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place",
            "cells": [{"code": c, "points": [members[c][y][1] for y in ys], "last_text": lab(q, f, key(c))} for c in sorted(members)],
            "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"], "accent": [hi, lo], "footnote": ST("story.sm.foot")}
    if ref: data["ref"] = ref
    if target: data["target"] = target
    # a cell that would draw flat on the shared scale: every cell as its index instead (first year = 100)
    ix = sm_index(f, data, {c: [members[c][y][0] for y in ys] for c in members}, key, lambda c: f"sm0_{c.lower()}", lambda c: q.value(c, y0),
                  q.change, ref=[q.wseries[y][0] for y in ys] if ref else None)
    # with no target row the page's legend says no dashed target (story.LEGEND_NO_TARGET; the leaf ignores the key)
    if not q.target: data["legend"] = "story.legend.members_ref" if ref else "story.legend.members_plain"
    ill = illus_tally(q, {c: s_[y1][0] for c, s_ in members.items()}, y1)   # the cells' last values against the target, else the reference line's last value
    if ill: q.illus["members"] = ill
    ups = sum(1 for v in ch.values() if v > 0); downs = sum(1 for v in ch.values() if v < 0)
    minority = min(ups, downs) / len(ch)
    size = clamp((ch[hi] - ch[lo]) / span)
    surprise = clamp(0.3 + 1.4 * minority)
    sturdy = clamp(len(ys) / 10) * clamp(len(members) / 8)
    big_items = [{"fact": hot, "label": {"word": "story.big.now", "name": hi, "year": {"src": f"fact:{hot}.t.y"}}},
                 *({"fact": k, "label": {"word": by_direction(ch[c], "story.big.rose_of", "story.big.fell_of", "story.big.change_of"), "name": c}}
                   for k, c in (("dhi", hi), ("dlo", lo)))]   # dhi and dlo are sizes: the word says which way each member moved
    return {"angle": "members", "cell_order": sorted(members, key=lambda c: (-members[c][y1][0], c)), "shows": [q.shows(f"{y0}-{y1}", "series")], "about": [hi, lo], "layer": "small_multiples", "big": big_items, "kicker": T("story.sm.kicker"), "title": T(tk, **bind),
            "text": T(("story.sm.text_ref" if ref else "story.sm.text") + ("_ix" if ix else ""), w=q.whole, y1=hot), "facts": f, "data": data,
            "claim": {"num": "fact:dhi", "head": T(by_direction(ch[hi], "story.sm.claim_rose", "story.sm.claim_fell", "story.sm.claim"), hi=hi)}, "notes": [], "members": True, "last": hot,
            "anns": [compared(q, f, "hi", "story.note.members.last", hot, hot, "sm_w", members[hi][y1][0], whole_at, mean=by_mean, r=q.whole, hi=hi) if whole_at is not None else note(hot, "story.note.members.last", hi=hi),
                     compared(q, f, "lo", "story.note.members.last_lo", key(lo), key(lo), "sm_w", members[lo][y1][0], whole_at, mean=by_mean, r=q.whole, lo=lo) if whole_at is not None else note(key(lo), "story.note.members.last_lo", lo=lo)],
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "rising": ups, "falling": downs},
            "summary": "one small chart a member on a shared axis: the member that moved most each way"}, None


def angle_map(q):
    if not q.points: return None, "the request gives no points for the members"
    members = {c: s_ for c, s_ in q.panel.items() if c in q.points}
    if len(members) < MAP_MIN: return None, f"fewer than {MAP_MIN} members with a point"
    years = set.intersection(*(set(s_) for s_ in members.values()))
    if not years: return None, "no year in which every member with a point has a value"
    y = max(years)
    at = {c: s_[y][0] for c, s_ in members.items()}
    hi = max(at, key=lambda c: (at[c], c)); lo = min(at, key=lambda c: (at[c], c))
    if at[hi] <= at[lo]: return None, "every member holds the same value"
    rng = at[hi] - at[lo]
    # the halves of the members at the median longitude and at the median latitude: the larger gap in means, and which side is higher
    best = halves(q, at)
    gradient = clamp(abs(best[0]) / rng)
    key = lambda c: f"mp_{c.lower()}"
    ranked = sorted(at, key=lambda c: (-at[c], c))
    called = ranked[:MAP_CALL] + ranked[-MAP_CALL:]
    f = {key(c): q.value(c, y) for c in called}
    f["mrange"] = {"op": "minus", "a": key(hi), "b": key(lo), "fmt": q.change}
    mx = ratio(q, f, "mx", key(hi), key(lo), at[hi], at[lo])
    second = ranked[1]
    tk = "story.map.title_" + (best[1] if gradient >= SIDE_MIN else "plain") + plain_ends(at[hi], at[lo])
    cc = class_cuts(q, f, at, key(hi), "map_axis")   # three classes at two axis ticks (entries of layer 1), else the leaf's five steps
    classes, style = map_classes(q, f, at, members, y, cc, key, called) if cc else (None, None)
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place",
            "cells": [dict({"code": c, "at": list(q.points[c]), "value": members[c][y][1]}, **({"text": lab(q, f, key(c))} if c in called or (classes and c == classes["_example"]) else {})) for c in sorted(members)],
            "ends": {"lo": lab(q, f, key(lo)), "hi": lab(q, f, key(hi))}, "footnote": ST("story.map.foot_cuts" if classes else "story.map.foot")}
    if classes: data["classes"] = {k_: v for k_, v in classes.items() if not k_.startswith("_")}
    size = clamp(rng / max(abs(at[hi]), 1e-9))
    surprise = clamp(0.3 + 0.7 * gradient)
    sturdy = clamp(len(members) / 20)
    ill = illus_tally(q, at, y) or illus_top_class(q, at, cc)   # the members under the target or the whole's line; with neither, the map's top class as an etching
    if ill: q.illus["map"] = ill
    big_items = [{"fact": key(hi), "label": {"word": "story.big.hi", "name": hi, "year": {"src": f"fact:{key(hi)}.t.y"}}},
                 {"fact": key(lo), "label": {"word": "story.big.lo", "name": lo, "year": {"src": f"fact:{key(lo)}.t.y"}}},
                 {"fact": "mrange", "label": {"word": "story.big.range"}}]
    return {"angle": "map", "shows": [q.shows(y, "map")], "about": [hi, lo], "layer": "member_map", "big": big_items, "kicker": T("story.map.kicker"), "title": T(tk, hi=hi, lo=lo, mhi=key(hi), mlo=key(lo), y1=key(hi)),
            "text": T("story.map.text_cuts" if classes else "story.map.text", y1=key(hi)), "facts": f, "data": data, **({"style": style} if style else {}),
            "claim": {"num": f"fact:{key(hi)}", "head": T("story.map.claim")}, "notes": [], "members": True, "last": key(hi),
            "anns": [note("mrange", "story.note.map.range" + "_x" * mx, hi=hi, lo=lo, mx="mx"), compared(q, f, "second", "story.note.map.second", key(second), key(second), key(lo), at[second], at[lo], only_up=True, r=lo, c=second)],
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "gradient": round(gradient, 3), "higher": best[1]},
            "summary": "the members' values on a map, filled by value: where the high ones lie"}, None


def map_classes(q, f, at, members, y, cc, key, called):
    """(data.classes, style) of a map drawn in three classes at the cuts class_cuts found (the leaf's classes=cuts). The member counts per
    class are layer 1's own (op count, below: each member's value under a raw line; the top class is all members less those under the
    upper cut, the middle one the difference of the two counts), given only when the request's members are the cells (the leaf checks
    each against its cells) and no member stands within float noise of a cut. "_example" is the member the middle class shows as its
    example: a cell with a printed value, the one nearest the middle of the cuts (the other classes show the highest and the lowest)."""
    lo_c, hi_c = cc["values"]
    scale = float(q.defs.get(q.fmts["value"], {}).get("scale", 1))
    out = {"cuts": cc["refs"], "scale": scale}
    near = lambda c: any(abs(v - c) <= 1e-9 * max(abs(c), 1.0) for v in at.values())
    if len(members) == len(q.panel) and not near(lo_c) and not near(hi_c):
        a = {"table": q.table, "filter": dict(q.fixed)}
        count = lambda line: {"op": "count", "a": a, "by": q.by, "time": y, "below": line, "fmt": "n"}
        f["mc_lo"] = count(lo_c); f["mc_le"] = count(hi_c); f["mc_all"] = count(2 * max(at.values()))
        f["mc_mid"] = {"op": "minus", "a": "mc_le", "b": "mc_lo", "fmt": "n"}; f["mc_hi"] = {"op": "minus", "a": "mc_all", "b": "mc_le", "fmt": "n"}
        out["counts"] = {"lo": "fact:mc_lo", "mid": "fact:mc_mid", "hi": "fact:mc_hi"}
    mid = [c for c in at if lo_c <= at[c] < hi_c]
    if mid:
        ex = min(mid, key=lambda c: (abs(at[c] - (lo_c + hi_c) / 2), c))
        if key(ex) not in f: f[key(ex)] = q.value(ex, y)
        out["_example"] = ex
    else: out["_example"] = None
    return out, {"member_map": {"classes": "cuts", "legend_first": "on", "small_marker": "on", "callout_ends": "on"}}


def halves(q, at):
    """(gap, side) of the members' values split at the median longitude and at the median latitude: the larger gap in the means of the
    upper half less the lower, and which side is higher ("east", "west", "north", "south"); (0.0, None) when the values do not differ."""
    best = (0.0, None)
    for axis, east in ((0, "east"), (1, "north")):
        a, b = split_at(q, at, axis)
        gap = sum(at[c] for c in b) / len(b) - sum(at[c] for c in a) / len(a)
        if abs(gap) > abs(best[0]): best = (gap, east if gap > 0 else ("west" if axis == 0 else "south"))
    return best


def split_at(q, at, axis):
    """(the lower half, the upper half) of the members `at` by their point's longitude (axis 0: west, east) or latitude (1: south, north);
    with an odd count the middle member is in neither."""
    order = sorted(at, key=lambda c: (q.points[c][axis], c)); half = len(order) // 2
    return order[:half], order[-half:]


def half_split(q, at, side):
    """(the half `side` names, the other half): the two halves halves() compared on the side it found higher."""
    a, b = split_at(q, at, 0 if side in ("east", "west") else 1)
    return (b, a) if side in ("east", "north") else (a, b)


# the far end of a change order (the member at the other end from the largest mover), by (the largest mover rose, the far end rose)
FAR_END = {(True, True): "up_least", (True, False): "down_most", (False, False): "down_least", (False, True): "up_most"}


def angle_movers(q):
    ends = common_ends(q)
    if not ends: return None, "fewer than two members with two common years"
    y0, y1 = ends
    if len(q.panel) < DOTS_MIN: return None, f"fewer than {DOTS_MIN} members"
    ch = {c: s[y1][0] - s[y0][0] for c, s in q.panel.items()}
    big = max(ch, key=lambda c: (abs(ch[c]), c))
    if ch[big] == 0: return None, "no member moved"
    other = min(ch, key=lambda c: (ch[c], c)) if ch[big] > 0 else max(ch, key=lambda c: (ch[c], c))   # the far end of the order
    if other == big: return None, "every member changed alike"
    if ch[other] == 0: return None, "the member at the other end did not move"
    order = sorted(ch, key=lambda c: (-ch[c], c))
    ends = set(order[:q.dots_max // 2] + order[-(q.dots_max // 2):])
    kept = order if len(order) <= q.dots_max else [c for c in order if c in ends or c in q.dots_keep]   # in the change order
    added = [c for c in kept if c not in ends] if len(kept) < len(order) else []   # the subject a zoom keeps between the two ends
    whole = q.whole if q.wseries and y0 in q.wseries and y1 in q.wseries else None
    key0, key1 = (lambda c: f"mv_a_{c.lower()}"), (lambda c: f"mv_b_{c.lower()}")
    f, rows, vals = {}, [], []
    for c in kept + ([whole] if whole else []):
        s_ = q.wseries if c == whole else q.panel[c]
        f[key0(c)], f[key1(c)] = q.value(c, y0), q.value(c, y1)
        rows.append({"code": c, "a": s_[y0][1], "b": s_[y1][1], "a_text": lab(q, f, key0(c)), "b_text": lab(q, f, key1(c))})
        vals += [s_[y0][0], s_[y1][0]]
    span = max(vals) - min(vals)
    if span <= 0: return None, "every value is the same"
    def amount(code, name):  # a change as its size, the larger value less the smaller (the words say which way it went); True when it rose
        up = (q.wseries if code == whole else q.panel[code])[y1][0] > (q.wseries if code == whole else q.panel[code])[y0][0]
        f[name] = {"op": "minus", "a": key1(code) if up else key0(code), "b": key0(code) if up else key1(code), "fmt": q.change}
        return up
    members = sorted(q.panel)
    mch = sum(ch.values()) / len(ch)   # the members' mean change: the mean at the last year less the mean at the first (every member has both)
    avg = {"mv_m0": q.mean(members, y0), "mv_m1": q.mean(members, y1)}
    def mean_key(up):  # the members' mean change the way `up` says, as a fact (its size, op minus of the two means), the means declared with it
        key = "mv_mup" if up else "mv_mdn"
        f.update(avg); f[key] = {"op": "minus", "a": "mv_m1" if up else "mv_m0", "b": "mv_m0" if up else "mv_m1", "fmt": q.change}
        return key
    mean_moved = len(members) >= MEAN_MIN and printed(q, abs(mch), q.change) != 0   # a mean change a note can print and stand on
    def vs_avg(code, name, base, up):  # the note on a member's change (fact `name`, its size) against the members' mean change the same way
        if mean_moved and (mch > 0) != up and f"{base}_opp" in WD.WORDS:
            # the mean went the other way: no multiple of it (it would mislead); the note says the mean's own change the other way
            return note(name, f"{base}_opp", c=code, m=mean_key(not up))
        key = "mv_mup" if up else "mv_mdn"
        facts = {**avg, key: {"op": "minus", "a": "mv_m1" if up else "mv_m0", "b": "mv_m0" if up else "mv_m1", "fmt": q.change}}
        return to_average(q, f, base, name, abs(ch[code]), mch if up else -mch, key, facts, len(members), c=code)
    def whole_note(up):  # the whole's change (fact mv_dw) against the members' mean change: how much more or less the same way, else
        # (the mean went the other way) the mean's own change; the plain note where no mean stands or the gap prints as 0
        base = "story.note.mv.whole_up" if up else "story.note.mv.whole_down"
        if not mean_moved: return note("mv_dw", base, w=whole)
        if (mch > 0) != up: return note("mv_dw", f"{base}_opp", w=whole, m=mean_key(not up))
        gap = abs(q.wseries[y1][0] - q.wseries[y0][0]) - abs(mch)
        if printed(q, abs(gap), q.change) == 0: return note("mv_dw", base, w=whole)
        key = mean_key(up)
        f["mv_gw"] = {"op": "minus", "a": "mv_dw" if gap > 0 else key, "b": key if gap > 0 else "mv_dw", "fmt": q.change}
        return note("mv_dw", f"{base}_{'more' if gap > 0 else 'less'}", w=whole, m=key, d="mv_gw")
    other_up = amount(other, "mv_do")
    kind = FAR_END[(ch[big] > 0, other_up)]
    anns = [vs_avg(other, "mv_do", f"story.note.mv.{kind}", other_up)]
    if whole:
        anns.append(whole_note(amount(whole, "mv_dw")))
    else:
        lead = max(q.panel, key=lambda c: (q.panel[c][y0][0], c))
        if lead in kept and lead not in (big, other) and ch[lead] != 0:
            lead_up = amount(lead, "mv_dl")
            anns.append(vs_avg(lead, "mv_dl", "story.note.mv.lead_up" if lead_up else "story.note.mv.lead_down", lead_up))
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows,
            "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"], "accent": [big, other], "footnote": ST("story.mv.foot", y0=key0(big), y1=key1(big))}
    if whole: data["ref"] = whole
    if len(kept) < len(order): data["omit"] = ST("story.mv.omit_with", s=added[0]) if len(added) == 1 else ST("story.mv.omit")
    start_pos = sorted(q.panel, key=lambda c: (-q.panel[c][y0][0], c)).index(big) / max(len(q.panel) - 1, 1)   # 0 = the biggest mover began highest
    size = clamp((max(ch.values()) - min(ch.values())) / span)
    surprise = clamp(0.3 + 0.7 * start_pos)
    sturdy = clamp(len(q.panel) / 12) * clamp((int(y1) - int(y0)) / 8)
    f["mv_dbig"] = {"op": "minus", "a": key1(big), "b": key0(big), "fmt": q.change}
    # what the dumbbell's knobs legend_example and end_notes print (the leaf ignores both while they are off): the largest mover's change (the
    # legend example's label) and a note for each extreme, its change and its two values, every number a fact of this section
    next(r for r in rows if r["code"] == big)["d_text"] = "fact:mv_dbig"
    en_kind = {big: "up_most" if ch[big] > 0 else "down_most", other: kind}
    en_cmp = {}   # a sentence stating a multiple of the members' mean change: its relation (cmp_note), by the row's code
    def end_text(c, kind):
        # (11-28, a judge found the notes only restate values) what the end's change means, its head already printing the member and the
        # change: against the members' mean change over the same two years (mv_m0, mv_m1 and their minus: this section's own facts, the
        # rows the level's means read), the mean's own change the other way where it went the other way ("_opp"), else the larger change
        # as a multiple of the smaller ("_ref" / "_ref_lo", a plain ratio only; else the two side by side, "_vs"); the largest rise from the last third of the starting order
        # says where it started (a position and a count over the members' rows, "_late"); else its two values as before
        plain = ST(f"story.mv.en.{kind}", a=key0(c), b=key1(c))
        if not mean_moved: return plain
        up = ch[c] > 0
        if (mch > 0) != up: return ST(f"story.mv.en.{kind}_opp", m=mean_key(not up))
        over = abs(ch[c]) >= abs(mch)
        word = f"story.mv.en.{kind}_{'ref' if over else 'ref_lo'}"
        hi_v, lo_v = (abs(ch[c]), abs(mch)) if over else (abs(mch), abs(ch[c]))
        if word not in WD.WORDS or not plain_times(q, hi_v, lo_v):
            # no plain multiple (the mean's change prints with one significant place): the mean's change beside it, where the two print apart
            if printed(q, abs(ch[c]), q.change) == printed(q, abs(mch), q.change) or f"story.mv.en.{kind}_vs" not in WD.WORDS: return plain
            return ST(f"story.mv.en.{kind}_vs", m=mean_key(up))
        size = "mv_do" if c == other else "mv_dbig" if up else "mv_dsz"
        if size == "mv_dsz": amount(c, size)
        mk, k = mean_key(up), f"mv_ek_{c.lower()}"
        f[k] = {"op": "times", "a": size if over else mk, "b": mk if over else size, "fmt": q.fmts["times"]}
        en_cmp[c] = cmp_note(f, k)
        starts = sorted((q.panel[m][y0][0] for m in members), reverse=True)
        r0 = 1 + sum(1 for v in starts if v > q.panel[c][y0][0])
        if kind == "up_most" and over and r0 > LATE_START * len(members) and starts.count(q.panel[c][y0][0]) == 1:
            f[f"mv_p0_{c.lower()}"] = {"op": "position", "table": q.table, "filter": {**q.fixed, q.by: members}, "by": q.by, "code": c, "time": str(y0), "fmt": "n"}
            f["mv_n"] = {"op": "n", "table": q.table, "filter": {**q.fixed, q.by: members}, "by": q.by, "time": str(y0), "fmt": "n"}
            return ST("story.mv.en.up_most_late", p0=f"mv_p0_{c.lower()}", n="mv_n", k=k)
        return ST(word, k=k)
    data["end_notes"] = [{"code": c, "head": ST("story.mv.en.head", c=c, d="mv_dbig" if c == big else "mv_do"),
                          "text": end_text(c, en_kind[c])} for c in (big, other)]
    for n in data["end_notes"]:
        if n["code"] in en_cmp: n["cmp"] = en_cmp[n["code"]]
    ill = illus_tally(q, {c: q.panel[c][y1][0] for c in kept}, y1)   # the dots' last values (the members the picture draws)
    if ill: q.illus["movers"] = ill
    big_items = [{"fact": key0(big), "label": {"word": "story.big.now", "name": big, "year": {"src": f"fact:{key0(big)}.t.y"}}},
                 {"fact": key1(big), "label": {"word": "story.big.now", "name": big, "year": {"src": f"fact:{key1(big)}.t.y"}}},
                 {"fact": "mv_dbig", "label": {"word": "story.big.moved", "name": big}}]
    return with_part({"angle": "movers", "shows": [q.shows(f"{y0}-{y1}", "change")], "about": [big, other], "layer": "change_dots", "big": big_items, "kicker": T("story.mv.kicker"),
            # the headline's verb says which way the biggest mover went ("rose to ..., rose most"); the plain "moved" only for no change
            "title": T("story.mv.title" + ("_up" if ch[big] > 0 else "_down" if ch[big] < 0 else ""), big=big, y0=key0(big), y1=key1(big), abig=key0(big), bbig=key1(big)),
            "text": T("story.mv.text_ref" if whole else "story.mv.text", w=whole, y0=key0(big), y1=key1(big)), "facts": f, "data": data,
            "claim": {"num": f"fact:{key1(big)}", "head": T("story.mv.claim", big=big)}, "notes": [], "members": True, "last": key1(big),
            "anns": anns, "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "biggest": big, "started_at": round(start_pos, 3)},
            "summary": "every member's first and last value as two dots on a row, from the largest rise to the largest fall: who moved most"}, strip_two(q, y0, y1, "story.strip.kicker", [big, other])), None


def angle_overtake(q):
    ends = common_ends(q)
    if not ends: return None, "fewer than two members with two common years"
    y0, y1 = ends
    pool = sorted(set(q.panel) | ({q.whole} if q.wseries else set()))   # the members and the whole: the places the slope draws and ranks
    if not SLOPE_MIN <= len(pool) <= SLOPE_MAX: return None, f"fewer than {SLOPE_MIN} or more than {SLOPE_MAX} places"
    ser = {c: (q.wseries if c == q.whole else q.panel[c]) for c in pool}
    if any(y0 not in s_ or y1 not in s_ for s_ in ser.values()): return None, "a place lacks a value at the first or the last year"
    v0, v1 = {c: ser[c][y0][0] for c in pool}, {c: ser[c][y1][0] for c in pool}
    rank = lambda v: {c: 1 + sum(1 for w in v.values() if w > v[c]) for c in v}
    r0, r1 = rank(v0), rank(v1)
    jump = {c: r0[c] - r1[c] for c in pool}      # above 0: rose
    up = max(jump, key=lambda c: (jump[c], -r1[c], c))
    dn = min(jump, key=lambda c: (jump[c], c))
    if jump[up] < 2: return None, "no place rose two ranks or more"
    if jump[dn] >= 0: return None, "no place fell"
    passed = [c for c in pool if v0[c] > v0[up] and v1[c] < v1[up]]
    if not passed: return None, "the riser passed no one (its rank rose through the others' falls alone)"
    over = min(passed, key=lambda c: (r0[c], c))   # the highest-ranked place at the start that it passed
    codes = sorted(pool)
    cross = sum(1 for i, a in enumerate(codes) for b in codes[i + 1:] if (v0[a] - v0[b]) * (v1[a] - v1[b]) < 0)
    pairs = len(pool) * (len(pool) - 1) / 2
    ka, kb = (lambda c: f"ot_a_{c.lower()}"), (lambda c: f"ot_b_{c.lower()}")
    pos = lambda c, y: {"op": "position", "table": q.table, "filter": {**q.fixed, q.by: pool}, "by": q.by, "code": c, "time": y, "fmt": "n"}
    f, rows = {}, []
    for c in pool:
        f[ka(c)], f[kb(c)] = pos(c, y0), pos(c, y1)
        rows.append({"code": c, "a": ser[c][y0][1], "b": ser[c][y1][1], "a_rank": f"fact:{ka(c)}", "b_rank": f"fact:{kb(c)}"})
    f["ot_y0"], f["ot_y1"] = q.value(up, y0), q.value(up, y1)   # the two years the title and the key name
    f["ot_rise"] = {"op": "minus", "a": ka(up), "b": kb(up), "fmt": "n"}
    f["ot_fall"] = {"op": "minus", "a": kb(dn), "b": ka(dn), "fmt": "n"}
    # the notes against the places' average rank move (each place's move in size, 0 for one that kept its rank): the moves of the places
    # that moved (the riser's and the faller's are ot_rise and ot_fall) summed one by one (op plus), over the number of places. That
    # number is the rank of the place alone at the bottom at the first year (else the last): a position fact the slope already prints,
    # layer 1 rechecks it from the rows (no count of places, op n, which it cannot). Tied at the bottom both years: no average, the
    # plain notes.
    mk = lambda c: "ot_rise" if c == up else "ot_fall" if c == dn else f"ot_m_{c.lower()}"
    moved = [c for c in codes if jump[c] != 0]
    avg, total = {}, mk(moved[0])
    for c in moved:
        if c not in (up, dn): avg[mk(c)] = {"op": "minus", "a": ka(c) if jump[c] > 0 else kb(c), "b": kb(c) if jump[c] > 0 else ka(c), "fmt": "n"}
    for i, c in enumerate(moved[1:], 1):
        avg[f"ot_s{i}"] = {"op": "plus", "a": total, "b": mk(c), "fmt": "n"}; total = f"ot_s{i}"
    count = next((k(c) for r, k in ((r0, ka), (r1, kb)) for c in codes if r[c] == len(pool)), None)
    avg["ot_avg"] = {"op": "times", "a": total, "b": count, "fmt": q.fmts["times"]}
    move = sum(abs(j) for j in jump.values()) / len(pool)
    anns = [to_average(q, f, base, name, abs(jump[c]), move, "ot_avg", avg, len(pool) if count else 0, c=c, a=ka(c), b=kb(c))
            for base, name, c in (("story.note.ot.fall", "ot_fall", dn), ("story.note.ot.rise", "ot_rise", up))]
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows,
            "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"], "accent": [up, dn], "footnote": ST("story.ot.foot")}
    if q.wseries: data["ref"] = q.whole
    size = clamp(cross / pairs * 4)
    surprise = clamp(0.3 + 0.7 * jump[up] / (len(pool) / 3))
    sturdy = clamp(len(pool) / 16) * clamp((int(y1) - int(y0)) / 8)
    ill = illus_tally(q, {c: v1[c] for c in pool if c != q.whole}, y1)   # the places' last values (the whole is the reference, not a member)
    if ill: q.illus["overtake"] = ill
    big_items = [{"fact": "ot_rise", "label": {"word": "story.big.ot_rise", "name": up}}, {"fact": "ot_fall", "label": {"word": "story.big.ot_fall", "name": dn}},
                 {"fact": kb(up), "label": {"word": "story.big.rank_at", "name": up, "year": {"src": "fact:ot_y1.t.y"}}}]
    return with_part({"angle": "overtake", "shows": [q.shows(f"{y0}-{y1}", "rank_change")], "about": [up, dn, over], "layer": "rank_slope", "kicker": T("story.ot.kicker"), "big": big_items,
            "title": T("story.ot.title", up=up, over=over, y0="ot_y0", y1="ot_y1", u0=ka(up), u1=kb(up)),
            "text": T("story.ot.text_ref" if q.wseries else "story.ot.text", w=q.whole, y0="ot_y0", y1="ot_y1"), "facts": f, "data": data,
            "claim": {"num": "fact:ot_rise", "head": T("story.ot.claim", up=up)}, "notes": [], "members": True, "last": "ot_y1",
            "anns": anns,
            "score": round(size * surprise * sturdy, 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "crossings": cross, "pairs": int(pairs),
                    "riser": up, "rose": jump[up], "faller": dn, "fell": -jump[dn]},
            "summary": "every place's rank at the first and the last year, joined: who rose, who fell, whom the riser passed"}, strip_two(q, y0, y1, "story.strip.kicker", [up, dn])), None


def angle_tiles(q):
    if not q.points: return None, "the request gives no points for the members"
    members = {c: s_ for c, s_ in q.panel.items() if c in q.points}
    if len(members) < TILE_MIN: return None, f"fewer than {TILE_MIN} members with a point"
    if len(members) > TILE_MAX: return None, f"more than {TILE_MAX} members (the tiles would not fit one picture)"
    years = set.intersection(*(set(s_) for s_ in members.values()))
    if not years: return None, "no year in which every member with a point has a value"
    if len({tuple(q.points[c]) for c in members}) < len(members): return None, "two members share one point"
    y = max(years)
    at = {c: s_[y][0] for c, s_ in members.items()}
    hi = max(at, key=lambda c: (at[c], c)); lo = min(at, key=lambda c: (at[c], c))
    if at[hi] <= at[lo]: return None, "every member holds the same value"
    rng = at[hi] - at[lo]
    gap, side = halves(q, at)
    gradient = clamp(abs(gap) / rng)
    key = lambda c: f"tl_{c.lower()}"
    f = {key(c): q.value(c, y) for c in members}
    f["trange"] = {"op": "minus", "a": key(hi), "b": key(lo), "fmt": q.change}
    tk = "story.tl.title_" + (side if gradient >= SIDE_MIN else "plain") + plain_ends(at[hi], at[lo])
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place",
            "cells": [{"code": c, "at": list(q.points[c]), "value": members[c][y][1], "text": lab(q, f, key(c))} for c in sorted(members)],
            "ends": {"lo": lab(q, f, key(lo)), "hi": lab(q, f, key(hi))}, "footnote": ST("story.tl.foot")}
    tx = ratio(q, f, "tx", key(hi), key(lo), at[hi], at[lo])
    anns = [note("trange", "story.note.tl.range" + "_x" * tx, hi=hi, lo=lo, tx="tx")]
    if q.whole and y in q.wseries:
        f["tl_whole"] = q.value(q.whole, y)
        anns.append(compared(q, f, "whole", "story.note.tl.whole", "tl_whole", "tl_whole", key(lo), q.wseries[y][0], at[lo], only_up=True, r=lo, w=q.whole))
    n = len(members)
    ill = illus_tally(q, at, y)
    if ill: q.illus["tiles"] = ill
    crowd = clamp((n - 8) / 16)      # a crowd of members is what a map hides; 8 members 0, 24 or more 1
    size = clamp(rng / max(abs(at[hi]), 1e-9))
    surprise = clamp(0.3 + 0.7 * gradient)
    sturdy = clamp(n / 20)
    big_items = [{"fact": key(hi), "label": {"word": "story.big.hi", "name": hi, "year": {"src": f"fact:{key(hi)}.t.y"}}},
                 {"fact": key(lo), "label": {"word": "story.big.lo", "name": lo, "year": {"src": f"fact:{key(lo)}.t.y"}}},
                 {"fact": "trange", "label": {"word": "story.big.range"}}]
    return {"angle": "tiles", "shows": [q.shows(y, "map")], "about": [hi, lo], "layer": "tile_map", "big": big_items, "kicker": T("story.tl.kicker"), "title": T(tk, hi=hi, lo=lo, thi=key(hi), tlo=key(lo), y1=key(hi)),
            "text": T("story.tl.text", y1=key(hi)), "facts": f, "data": data,
            "claim": {"num": f"fact:{key(hi)}", "head": T("story.tl.claim")}, "notes": [], "members": True, "last": key(hi),
            "anns": anns, "score": round(size * surprise * sturdy * (0.8 + 0.4 * crowd), 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "gradient": round(gradient, 3), "higher": side,
                    "crowd": round(crowd, 3)},
            "summary": "the members as equal tiles laid by direction, filled by value: which side holds the high ones"}, None


def strip_two(q, y0, y1, kicker_key, lead):
    """A dot_strip section (an extra part) of every member at the first and the last year (two period rows, knob periods 2), the
    members' simple mean at the last year and the registered target as rules: who is past the line, and how the field moved. Its
    facts each member's two values (ds0_*, ds1_*) and the mean (ds_mean); None with fewer than four members holding both years."""
    members = sorted(c for c, s_ in q.panel.items() if y0 in s_ and y1 in s_)
    if len(members) < 4: return None
    f, rows = {}, []
    for c in members:
        k0, k1 = f"ds0_{c.lower()}", f"ds1_{c.lower()}"
        f[k0], f[k1] = q.value(c, y0), q.value(c, y1)
        rows.append({"code": c, "a": q.panel[c][y1][1], "a_text": f"fact:{k1}.n", "b": q.panel[c][y0][1], "b_text": f"fact:{k0}.n"})
    f["ds_mean"] = q.mean(members, y1)
    refs = [{"kind": "mean", "word": scoped_word("dot.mean"), "text": "fact:ds_mean.n"}]
    tr = q.target_ref()
    if tr:
        f.update(tr[0]); refs.append({**tr[1], "text": "fact:goal.n"})
    k0, k1 = f"ds0_{members[0].lower()}", f"ds1_{members[0].lower()}"
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "rows": rows,
            "scale": float(q.defs.get(q.fmts["value"], {}).get("scale", 1)),
            "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"], "refs": refs, "footnote": ST("story.risk.simple_mean")}
    if lead: data["lead"] = [c for c in lead if c in members]
    if not tr: data["legend"] = scoped_word("dot.legend_plain")   # the page's legend line names no target the strip does not draw (story.py)
    return f, {"layer": "dot_strip", "shows": [q.shows(f"{y0}-{y1}", "change"), q.shows(y1, "rank")], "data": data, "style": {"dot_strip": {"periods": 2, "lead_set": "given" if lead else "both"}}, "kicker": T(kicker_key),
               "title": T("story.strip.title", y1=k1, m="ds_mean"), "text": T("story.strip.text", y0=k0, y1=k1)}


def grid_part(q, y, members):
    """A unit_grid section (an extra part): one glyph a member at year y, lit when the member is under the registered target
    (rule lt, the target's bare number) when some are and some are not, else among the five lowest (rule bottom 5). No count of
    the lit glyphs is printed (no op of layer 1 recomputes it; the leaf rechecks each flag against its cell and the rule): the title
    leans on the lowest member's value and, under a target, its gap to it. None with fewer than eight members."""
    at = {c: q.panel[c][y][0] for c in members if y in q.panel[c]}
    if len(at) < 8: return None
    g, tr = q.goal(), q.target_ref()
    scale = float(q.defs.get(q.fmts["value"], {}).get("scale", 1))
    lo = min(at, key=lambda c: (at[c], c))
    f = {"ug_lo": q.value(lo, y)}
    if g and tr and any(v < g[0] for v in at.values()) and any(v >= g[0] for v in at.values()):
        lit = sorted(c for c, v in at.items() if v < g[0])
        f.update(tr[0])
        f["ug_gap"] = {"op": "minus", "a": "goal", "b": "ug_lo", "fmt": q.change}
        rule = {"op": "lt", "ref": "fact:goal.n"}
        key, title = {"lit": ST("story.grid.lit_below"), "unlit": ST("story.grid.unlit")}, T("story.grid.title_below", lo=lo, w=(q.target or {}).get("filter", {}).get(q.by))
    else:
        order = sorted(at, key=lambda c: (at[c], c))
        if at[order[4]] == at[order[5]]: return None   # the cut falls inside a tie
        lit = sorted(order[:5])
        rule = {"op": "bottom", "k": 5}
        key, title = {"lit": ST("story.grid.lit_bottom"), "unlit": ST("story.grid.unlit")}, T("story.grid.title_bottom", lo=lo)
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "mode": "flag", "scale": scale,
            "members": [{"code": c, "value": q.panel[c][y][1], "flag": c in lit} for c in sorted(at)], "rule": rule,
            "key": key}
    return f, {"layer": "unit_grid", "shows": [q.shows(y, "rank")], "data": data, "style": {"unit_grid": {"sort": "flag_first"}}, "kicker": T("story.grid.kicker"),
               "title": title, "text": T("story.grid.text")}


def with_part(c, part):
    """The candidate with an extra part (its facts declared with the candidate's), or as it was when the part does not stand."""
    if part:
        c["facts"].update(part[0]); c.setdefault("more", []).append(part[1])
    return c


def printed(q, x, fmt):
    """x as its format prints it (scale, places), for telling two printed numbers apart."""
    d = q.defs.get(fmt, {})
    return round(x * float(d.get("scale", 1)), int(d.get("dec", 0)))


def cell_src(q, key, fmt):
    """The ledger entry a winners_losers row's before/after cell prints: the fact itself when its format puts at most a percent sign
    after the number, else the fact's bare number (fact:<key>.n): that leaf reads a plain number there, and the words that carry the
    unit (a pace's unit word) stay in the sentences and the change cell, which print the fact in its own format."""
    suffix = (q.defs.get(fmt, {}).get("suffix") or "").strip()
    return f"fact:{key}" if suffix in ("", "%") else f"fact:{key}.n"


def lab(q, f, key):
    """The ledger entry a label next to a mark inside a chart prints: the number alone (cell_src) when the fact's format puts a unit
    after it, since the chart's head states the unit once (the leaf's "unit"); a percent sign stays. The fact's format is its
    declaration's in f, else the page's value format."""
    d = f.get(key) if isinstance(f, dict) else None
    return cell_src(q, key, (d.get("fmt") if isinstance(d, dict) else None) or q.fmts["value"])


def pace_split(q, ys, m):
    """(from, to, event or None) of the pace's two windows over the years ys and the mean m: the first request event whose years
    lie inside and leave PACE_WIN years on each side, else the shared split year with the largest difference of the two paces
    (the earlier on a tie); None when no split leaves PACE_WIN years on each side."""
    y0, y1 = int(ys[0]), int(ys[-1])
    for ev in q.events:
        a, b = str(ev["from"]), str(ev["to"])
        if a in ys and b in ys and int(a) <= int(b) and int(a) - y0 + 1 >= PACE_WIN and y1 - int(b) + 1 >= PACE_WIN:
            return a, b, ev
    best = None
    for s_ in ys:
        s = int(s_)
        if s - y0 + 1 < PACE_WIN or y1 - s + 1 < PACE_WIN: continue
        d = abs((m[ys[-1]] - m[s_]) / (y1 - s) - (m[s_] - m[ys[0]]) / (s - y0))
        if best is None or d > best[0]: best = (d, s_)
    return (best[1], best[1], None) if best else None


def angle_pace(q):
    if len(q.panel) < DOTS_MIN: return None, f"fewer than {DOTS_MIN} members"
    common = set.intersection(*(set(s_) for s_ in q.panel.values()))
    ys = run_years({y: 1 for y in sorted(common)}) if common else []
    if len(ys) < PACE_MIN: return None, f"the members share fewer than {PACE_MIN} years in a row"
    pool = sorted(q.panel)
    m = {y: sum(q.panel[c][y][0] for c in pool) / len(pool) for y in ys}
    split = pace_split(q, ys, m)
    if not split: return None, f"no split leaves {PACE_WIN} years on each side"
    a_, b_, ev = split
    y0, y1 = ys[0], ys[-1]
    rate = lambda v, x, y: (v[y] - v[x]) / (int(y) - int(x))
    pa, pb = rate(m, y0, a_), rate(m, b_, y1)
    dch = {c: rate({y: q.panel[c][y][0] for y in ys}, b_, y1) - rate({y: q.panel[c][y][0] for y in ys}, y0, a_) for c in pool}
    paces = {c: (rate({y: q.panel[c][y][0] for y in ys}, y0, a_), rate({y: q.panel[c][y][0] for y in ys}, b_, y1)) for c in pool}
    fast = [c for c in pool if paces[c][1] > paces[c][0]]
    slow = [c for c in pool if paces[c][1] < paces[c][0]]
    up = pb > pa
    f = {"pc_m0": q.mean(pool, y0), "pc_ma": q.mean(pool, a_), "pc_mb": q.mean(pool, b_), "pc_m1": q.mean(pool, y1),
         "pc_a": {"op": "per_year", "a": "pc_ma", "b": "pc_m0", "fmt": q.change},
         "pc_b": {"op": "per_year", "a": "pc_m1", "b": "pc_mb", "fmt": q.change},
         "pc_d": {"op": "minus", "a": "pc_b", "b": "pc_a", "fmt": q.change},
         # the windows' years as facts of their own (the split's two years: the era band a later layer shades reads them)
         "pc_y0": q.value(pool[0], y0), "pc_from": q.value(pool[0], a_), "pc_to": q.value(pool[0], b_), "pc_y1": q.value(pool[0], y1),
         }
    if pa > 0 and pb > 0: f["pc_x"] = {"op": "times", "a": "pc_b", "b": "pc_a", "fmt": q.fmts["times"]}
    if a_ == b_: f["pc_mb"] = f["pc_ma"]
    cols = {"up": [], "down": []}
    if printed(q, pa, q.change) != printed(q, pb, q.change):   # the mean's own row, in its column
        cols["up" if up else "down"].append({"label": ST("story.ref.mean"), "a": cell_src(q, "pc_a", q.change), "b": cell_src(q, "pc_b", q.change),
                                             "change": [{"src": "fact:pc_d"}]})
    for col, cs in (("up", sorted(fast, key=lambda c: (-dch[c], c))), ("down", sorted(slow, key=lambda c: (dch[c], c)))):
        for c in cs:
            if len(cols[col]) >= ROWS_MAX: break
            ra, rb = paces[c]
            if printed(q, ra, q.change) == printed(q, rb, q.change): continue   # the leaf reads the direction off the printed numbers
            k = c.lower()
            for y in (y0, a_, b_, y1): f[f"pv_{k}_{y}"] = q.value(c, y)
            f[f"pa_{k}"] = {"op": "per_year", "a": f"pv_{k}_{a_}", "b": f"pv_{k}_{y0}", "fmt": q.change}
            f[f"pb_{k}"] = {"op": "per_year", "a": f"pv_{k}_{y1}", "b": f"pv_{k}_{b_}", "fmt": q.change}
            f[f"pd_{k}"] = {"op": "minus", "a": f"pb_{k}", "b": f"pa_{k}", "fmt": q.change}
            cols[col].append({"label": [{"name": c}], "a": cell_src(q, f"pa_{k}", q.change), "b": cell_src(q, f"pb_{k}", q.change), "change": [{"src": f"fact:pd_{k}"}]})
    rows_ok = bool(cols["up"] and cols["down"])   # the members' rows stand only when both columns hold one (the leaf refuses an empty one)
    # the pair of glyphs: an area holds no value below 0, the larger prints above 0, the smaller at least six px across (or a point at 0)
    pa_p, pb_p = printed(q, pa, q.change), printed(q, pb, q.change)
    pair_ok = pa_p >= 0 and pb_p >= 0 and max(pa_p, pb_p) > 0 and (min(pa_p, pb_p) == 0 or 110 * math.sqrt(min(pa_p, pb_p) / max(pa_p, pb_p)) >= 6)
    if not rows_ok and not pair_ok: return None, "every member changed pace the same way and a pace is below 0 (no picture stands)"
    tone = ("fast" if up else "slow") if pa >= 0 and pb >= 0 else "plain"
    bind = {"ev": ev["name_zh"]} if ev else {}
    title = T(f"story.pace.title_ev_{tone}" if ev else f"story.pace.title_{tone}", **bind)
    text = T("story.pace.text")
    rows_data = {"up": {"title": ST("story.pace.up"), "rows": cols["up"]}, "down": {"title": ST("story.pace.down"), "rows": cols["down"]},
                 "footnote": ST("story.pace.foot")}
    anns = [note("pc_d", "story.note.pace.diff")] + ([note("pc_x", "story.note.pace.ratio")] if "pc_x" in f else [])
    rows_part = None
    if rows_ok:   # the members whose pace changed most each way, before -> after (a section of its own beside the pair)
        top = max(fast, key=lambda c: (dch[c], c)) if fast else None
        k = top.lower() if top and f"pa_{top.lower()}" in f else None
        rows_part = {"layer": "winners_losers", "shows": [q.shows(f"{y0}-{y1}", "pace_members")], "data": rows_data, "kicker": T("story.pace.rows_kicker"),
                     "title": T("story.pace.rows_title", c=top, a=f"pa_{k}", b=f"pb_{k}") if k else T("story.pace.rows_title_mean"),
                     "text": T("story.pace.rows_text")}
    if pair_ok:   # the two paces as two glyphs whose area is the pace (glyph_row: a derived fact's bare number is its value)
        suffix = (q.defs.get(q.change, {}).get("suffix") or "").strip()
        layer, data = "glyph_row", {"title": ST("story.pace.pair_title"), "unit": SW(suffix) if suffix else q.unit, "accent": "after", "footnote": ST("story.risk.simple_mean"),
                                    "items": [{"code": "before", "name": ST("story.pace.pair_before"), "value": "fact:pc_a.n", "text": "fact:pc_a.n"},
                                              {"code": "after", "name": ST("story.pace.pair_after"), "value": "fact:pc_b.n", "text": "fact:pc_b.n"}]}
        more, fallback = ([rows_part] if rows_part else []), ({"layer": "winners_losers", "data": rows_data, "anns": anns,
                                                              "shows": [q.shows(f"{y0}-{y1}", "pace"), q.shows(f"{y0}-{y1}", "pace_members")]} if rows_ok else None)
        shows = [q.shows(f"{y0}-{y1}", "pace")]
    else:
        layer, data, more, fallback = "winners_losers", rows_data, [], None
        shows = [q.shows(f"{y0}-{y1}", "pace"), q.shows(f"{y0}-{y1}", "pace_members")]
    # hook (era_bands, with the events registry): the windows' years are the facts pc_y0, pc_from, pc_to and pc_y1
    big = [{"fact": "pc_a", "label": {"word": scoped_word("story.big.pace_a"), "year": {"src": "fact:pc_from.t.y"}}},
           {"fact": "pc_b", "label": {"word": scoped_word("story.big.pace_b"), "year": {"src": "fact:pc_to.t.y"}}},
           {"fact": "pc_x", "label": {"word": "story.big.pace_x"}} if "pc_x" in f else {"fact": "pc_d", "label": {"word": "story.big.pace_d"}}]
    risks = [ST("story.risk.pace_event", **bind) if ev else ST("story.risk.pace_split"), ST("story.risk.simple_mean")]
    size = clamp(abs(pb - pa) / max(abs(pa), abs(pb), 1e-9))
    surprise = clamp(0.3 + 1.4 * min(len(fast), len(slow)) / len(pool))
    sturdy = clamp(len(ys) / 15) * clamp(len(pool) / 12)
    ill = illus_series(q, m, int(b_))   # the members' mean a year, the years after the split lit
    if ill: q.illus["pace"] = ill
    asked = q.asked("pace")
    score = size * surprise * sturdy + (ASKED_BOOST if asked else 0)
    return {"angle": "pace", "shows": shows, "about": [top] if rows_part and top else [], "layer": layer, "kicker": T("story.pace.kicker"), "title": title, "text": text, "facts": f,
            "data": data, "more": more, "fallback": fallback, "big": big, "era": {"from": "pc_from", "to": "pc_to"}, "claim": {"num": "fact:pc_b", "head": T("story.pace.claim_ev" if ev else "story.pace.claim", **bind)},
            "notes": [], "risks": risks, "members": True, "last": "pc_y1",
            "anns": anns,
            "score": round(score, 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "from": a_, "to": b_,
                    "event": ev.get("id") if ev else None, "faster": len(fast), "slower": len(slow), "asked": asked},
            "summary": "the members' average pace a year before and after a split year: did it speed up or slow down, and which members changed most"}, None


def illus_groups(q, kept, order, at, allm):
    """{"groups", "rule", "declared"} of the highest and the lowest group (by mean, the page's own two): each one's members at the page's
    year, lit when at or above the mean of every grouped member (the section's reference line); None unless the pair stands."""
    pair = [order[0], order[-1]]
    groups = []
    for gid in pair:
        ms = illus_members(q, {c: at[c] for c in kept[gid][1]})
        if ms is None or len(ms) > 30: return None
        groups.append({"key": gid, "name": kept[gid][0], "members": ms})
    ref = illus_value(q, allm)
    lit = {g["key"]: len(illus_lit(g["members"], "ge", ref)) for g in groups}
    if not 0 < sum(lit.values()) < sum(len(g["members"]) for g in groups): return None
    return {"groups": groups, "rule": {"op": "ge", "ref": ref},
            "declared": {"groups": {g["key"]: {"count": lit[g["key"]], "total": len(g["members"])} for g in groups}}}


def angle_groups(q):
    if not q.groups: return None, "the request gives no groups of the members"
    kept, left = {}, []
    for g in q.groups:
        cs = [c for c in g["members"] if c in q.panel]
        if len(cs) >= GROUP_MEMBERS: kept[g["id"]] = (g["name_zh"], cs)
        else: left += cs
    if len(kept) < GROUPS_MIN: return None, f"fewer than {GROUPS_MIN} groups of {GROUP_MEMBERS} members or more"
    pool = sorted(c for _, cs in kept.values() for c in cs)
    years = set.intersection(*(set(q.panel[c]) for c in pool))
    if not years: return None, "no year in which every grouped member has a value"
    y = max(years)
    at = {c: q.panel[c][y][0] for c in pool}
    gm = {gid: sum(at[c] for c in cs) / len(cs) for gid, (_, cs) in kept.items()}
    allm = sum(at.values()) / len(at)
    hi = max(gm, key=lambda g: (gm[g], g)); lo = min(gm, key=lambda g: (gm[g], g))
    if gm[hi] <= gm[lo]: return None, "every group holds the same mean"
    rng = {gid: max(at[c] for c in cs) - min(at[c] for c in cs) for gid, (_, cs) in kept.items()}
    wide = max(rng, key=lambda g: (rng[g], g))
    wcs = kept[wide][1]
    whi = max(wcs, key=lambda c: (at[c], c)); wlo = min(wcs, key=lambda c: (at[c], c))
    gk = lambda gid: f"gp_{gid.lower()}"
    f = {gk(gid): q.mean(cs, y) for gid, (_, cs) in kept.items()}
    f["gp_all"] = q.mean(pool, y)
    f["gp_gap"] = {"op": "minus", "a": gk(hi), "b": gk(lo), "fmt": q.change}
    f["gp_y"] = q.value(pool[0], y)
    f["gp_vhi"], f["gp_vlo"] = q.value(whi, y), q.value(wlo, y)
    cols = {"up": [], "down": []}
    for gid in sorted(kept, key=lambda g: (-gm[g], g)):
        if printed(q, gm[gid], q.fmts["value"]) == printed(q, allm, q.fmts["value"]): continue
        f[f"gd_{gid.lower()}"] = {"op": "minus", "a": gk(gid), "b": "gp_all", "fmt": q.change}
        col = "up" if gm[gid] > allm else "down"
        if len(cols[col]) < ROWS_MAX:
            cols[col].append({"label": SW(kept[gid][0]), "a": cell_src(q, "gp_all", q.fmts["value"]), "b": cell_src(q, gk(gid), q.fmts["value"]), "change": [{"src": f"fact:gd_{gid.lower()}"}]})
    rows_ok = bool(cols["up"] and cols["down"])
    names = {"hi": kept[hi][0], "lo": kept[lo][0], "wide": kept[wide][0]}
    bind = dict(names, ghi=gk(hi), glo=gk(lo), whi=whi, wlo=wlo, vhi="gp_vhi", vlo="gp_vlo")
    order = sorted(kept, key=lambda g: (-gm[g], g))
    rows_data = {"up": {"title": ST("story.groups.up"), "rows": cols["up"]}, "down": {"title": ST("story.groups.down"), "rows": cols["down"]},
                 "footnote": ST("story.groups.foot")}
    # numbers the title and text do not print; the widest group's lowest member set against that group's own simple mean (compared:
    # the gap in points on a percent measure, else the mean as a multiple of it; the plain note where the two print alike)
    anns = [note("gp_all", "story.note.groups.all"), compared(q, f, "gp_vlo", "story.note.groups.wide", "gp_vlo", "gp_vlo", gk(wide), at[wlo], gm[wide], **bind)]
    scale = float(q.defs.get(q.fmts["value"], {}).get("scale", 1))
    # the group means as glyphs (area = mean, at most fifteen, none below 0, the smallest still six px across at the largest's 110),
    # the mean of every grouped member as the ghost glyph, labelled by the words' table
    glyph_ok = len(order) <= 15 and gm[lo] >= 0 and allm >= 0 and (gm[lo] == 0 or 110 * math.sqrt(gm[lo] / max(gm[hi], allm)) >= 6)
    glyph = {"title": SW(q.head_name), "unit": q.unit, "accent": hi, "scale": 1, "footnote": ST("story.risk.simple_mean"),
             "items": [{"code": gid, "name": SW(kept[gid][0]), "value": f"fact:{gk(gid)}.n", "text": f"fact:{gk(gid)}.n"} for gid in order],
             "ref": {"value": "fact:gp_all.n", "text": "fact:gp_all.n", "label": ST("story.ref.mean")}}
    # the members by group on one axis (dot_strip: a row a group, its own mean a tick), the members' mean (the leaf's own words)
    # and the registered target as rules, the target labelled from the request's target row
    for c in pool: f[f"gv_{c.lower()}"] = q.value(c, y)
    strip = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "scale": scale,
             "rows": [{"code": c, "a": q.panel[c][y][1], "a_text": f"fact:gv_{c.lower()}.n", "group": gid} for gid in order for c in kept[gid][1]],
             "periods": [f"period:{q.table}:{y}"], "groups": [{"id": gid, "label": SW(kept[gid][0]), "mean": f"fact:{gk(gid)}.n"} for gid in order],
             "refs": [{"kind": "mean", "word": scoped_word("dot.mean"), "text": "fact:gp_all.n"}], "lead": [whi, wlo], "footnote": ST("story.risk.simple_mean")}
    tr = q.target_ref()
    if tr:
        f.update(tr[0]); strip["refs"].append({**tr[1], "text": "fact:goal.n"})
    else: strip["legend"] = scoped_word("dot.legend_plain")
    strip_part = {"layer": "dot_strip", "shows": [q.shows(y, "within_groups")], "data": strip, "style": {"dot_strip": {"lead_set": "given"}}, "kicker": T("story.groups.strip_kicker"), "title": T("story.groups.strip_title", **bind),
                  "text": T("story.groups.strip_text")}
    fallback = {"layer": "winners_losers", "data": rows_data, "anns": anns, "shows": [q.shows(y, "group_means")]} if rows_ok else None
    if glyph_ok: layer, data, more = "glyph_row", glyph, [strip_part]
    elif rows_ok: layer, data, more, fallback = "winners_losers", rows_data, [strip_part], None
    else: layer, data, more = "dot_strip", strip, []
    style = strip_part["style"] if layer == "dot_strip" else None
    if layer == "dot_strip": fallback = None
    big = [{"fact": gk(hi), "label": {"word": scoped_word("story.big.group_hi")}}, {"fact": gk(lo), "label": {"word": scoped_word("story.big.group_lo")}},
           {"fact": "gp_gap", "label": {"word": "story.big.group_gap"}}]
    risks = [ST("story.risk.simple_mean")]
    risks += [ST("story.risk.groups_moved", c=m["code"], **{"from": m["from_zh"], "to": m["to_zh"]}) for m in q.moved if m["code"] in pool]
    if left: risks.append(ST("story.risk.groups_left", left=sorted(left)))
    values = list(at.values())
    span = max(values) - min(values)
    size = clamp((gm[hi] - gm[lo]) / span) if span > 0 else 0.0
    surprise = clamp(0.3 + 0.7 * min(1.0, rng[wide] / max(gm[hi] - gm[lo], 1e-9) / 2))
    sturdy = clamp(len(kept) / 4) * clamp(len(pool) / 20)
    ill = illus_groups(q, kept, order, at, allm)
    if ill: q.illus["groups"] = ill
    asked = q.asked("groups")
    score = size * surprise * sturdy + (ASKED_BOOST if asked else 0)
    shows = [q.shows(y, "within_groups" if layer == "dot_strip" else "group_means")]
    return {"angle": "groups", "shows": shows, "about": [whi, wlo], "layer": layer, "kicker": T("story.groups.kicker"), "title": T("story.groups.title", **bind),
            "text": T("story.groups.text", **bind), "facts": f, "data": data, "more": more, "fallback": fallback, "big": big, "style": style,
            "claim": {"num": "fact:gp_gap", "head": T("story.groups.claim", **bind)}, "notes": [], "risks": risks, "members": True, "last": "gp_y",
            "anns": anns,
            "score": round(score, 4),
            "why": {"size": round(size, 3), "surprise": round(surprise, 3), "sturdy": round(sturdy, 3), "groups": len(kept),
                    "highest": hi, "lowest": lo, "widest": wide, "asked": asked},
            "summary": "the members compared by named region groups: each group's average, the gap between the highest and the lowest group, and the spread inside a group"}, None


def angle_below(q):
    """Which members are under the line: the members whose value at the last year they share is under the registered target
    (when some are and some are not), else under the whole's value that year, else under the members' simple mean, named
    lowest first (BELOW_NAMES at most in the title) and counted by layer 1 (op count, below: each member's own value under the
    line, recomputed from the rows), drawn as a flag grid lit by the same line (the leaf rechecks each glyph against the line as
    printed). The finding a "which ones" question asks for (words.zh.json story.ask.below): ASKED_BOOST when the question holds
    one of its words. Needs BELOW_MIN members, each with a value that year, and no member between the line and the line as printed."""
    ends = common_ends(q)
    if not ends: return None, "fewer than two members with two common years"
    y = ends[1]
    at = {c: s_[y][0] for c, s_ in q.panel.items() if y in s_}
    if len(at) < BELOW_MIN: return None, f"fewer than {BELOW_MIN} members at the last year they share"
    if set(q.members) - set(at): return None, "a member has no value at the last year the others share (layer 1 could not count it)"
    fd = q.defs.get(q.fmts["value"], {})
    scale, dec = float(fd.get("scale", 1)), int(fd.get("dec", 0))
    under = lambda t: sorted(c for c, v in at.items() if v < t)
    f, line, g, tr = {}, None, q.goal(), q.target_ref()
    if g and tr and 0 < len(under(g[0])) < len(at):
        f.update(tr[0]); line = ("goal", g[0], "goal", (q.target or {}).get("filter", {}).get(q.by))
    elif q.whole and y in q.wseries and 0 < len(under(q.wseries[y][0])) < len(at):
        f["bl_t"] = q.value(q.whole, y); line = ("whole", q.wseries[y][0], "bl_t", q.whole)
    elif 0 < len(under(sum(at.values()) / len(at))) < len(at):
        f["bl_t"] = q.mean(sorted(at), y); line = ("mean", sum(at.values()) / len(at), "bl_t", None)
    if line is None: return None, "every member holds the same value"
    kind, t, tkey, w = line
    lit = under(t)
    # layer 1 counts against the raw line, the grid lights against the line as printed: the two must light the same members
    shown = round(t * scale, dec) / scale
    if under(shown) != lit or any(abs(v - t) <= 1e-9 * max(abs(t), 1.0) for v in at.values()):
        return None, "a member stands between the line and the line as printed"
    order = sorted(lit, key=lambda c: (at[c], c))
    lo, names = order[0], order[:BELOW_NAMES]
    f["bl_n"] = {"op": "count", "a": {"table": q.table, "filter": dict(q.fixed)}, "by": q.by, "time": y, "below": t, "fmt": "n"}
    f["bl_lo"] = q.value(lo, y)
    title = T(f"story.below.title_{kind}", names=names, w=w, t=tkey)
    if len(order) > len(names): title.append(("w", WD.WORDS["story.below.more"]))
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "mode": "flag", "scale": scale,
            "members": [{"code": c, "value": q.panel[c][y][1], "flag": c in lit} for c in sorted(at)],
            "rule": {"op": "lt", "ref": f"fact:{tkey}.n"}, "key": {"lit": ST("story.below.lit"), "unlit": ST("story.grid.unlit")}}
    line_note = {"goal": ("story.ref.target", {"w": w}), "whole": ("story.below.note_whole", {"w": w}), "mean": ("story.ref.mean", {})}[kind]
    big = [{"fact": "bl_n", "label": {"word": "story.big.below_n", "year": {"src": "fact:bl_lo.t.y"}}},
           {"fact": tkey, "label": {"word": f"story.big.below_{kind}", **({"name": w} if kind == "whole" else {}), **({"year": {"src": "fact:goal.t.y"}} if kind == "goal" else {})}},
           {"fact": "bl_lo", "label": {"word": "story.big.lo", "name": lo, "year": {"src": "fact:bl_lo.t.y"}}}]
    share = len(lit) / len(at)
    size = clamp(1 - abs(share - 0.5) * 2 + 0.2)   # a line that splits the field reads as news; one or all under it does not
    surprise = 0.5
    sturdy = clamp(len(at) / 20)
    asked = q.asked("below")
    score = size * surprise * sturdy * 0.5 + (ASKED_BOOST if asked else 0)
    return {"angle": "below", "shows": [q.shows(y, "rank")], "about": names, "layer": "unit_grid", "big": big,
            "kicker": T("story.below.kicker"), "title": title, "text": T("story.below.text", lo=lo), "facts": f, "data": data,
            "style": {"unit_grid": {"sort": "flag_first"}}, "claim": {"num": "fact:bl_n", "head": T(f"story.below.claim_{kind}", w=w)},
            "notes": [], "members": True, "last": "bl_lo", "anns": [{"num": f"fact:{tkey}", "text": ST(line_note[0], **line_note[1])}],
            "score": round(score, 4),
            "why": {"size": round(size, 3), "surprise": surprise, "sturdy": round(sturdy, 3), "line": kind, "under": len(lit), "asked": asked},
            "summary": "which members are under the line (the target, the whole or the members' average): their names and how many"}, None


ANGLES = [angle_path, angle_need, angle_spread, angle_ends, angle_level, angle_rank, angle_members, angle_map, angle_movers, angle_overtake, angle_tiles, angle_chain, angle_pace, angle_groups, angle_below, angle_lines, angle_gap]


# ---------------------------------------------------------------- the header's big numbers

BIG = "bignums"


def header(q, arc=None):
    """The three big numbers above the thesis, as ({fact key: query}, [bignums item]) or None when the rows give fewer than two.
    By the page's arc (ARCS): "happened" leads with the whole's last value and the step of the year the chain moved most (the
    chain finding's facts), "lagging" with the highest member, the lowest and the first over the second, any other arc as below.
    Each is a fact this declares (keys b_*, and goal where the page runs to a target), each label a word-table key whose fills
    are a place's code or a ledger entry, so no number and no word is written here:
      with a whole and a target the whole can reach: the whole's last value, what is left to the target, and the value the
        best single year's pace reaches at the target year (the path angle's three numbers);
      with a whole and no such target: its last value, its change from the first to the last year (the larger value less the
        smaller, the word saying rose or fell), and the highest member's value over the lowest's at the last year they share;
      with no whole: the highest member's value, the lowest member's, and the first over the second."""
    items, f = [], {}
    when = lambda key: {"src": f"fact:{key}.t.y"}
    if arc == "lagging": return ends_header(q, when)
    if q.wseries and len(run_years(q.wseries)) >= 2:
        ys = run_years(q.wseries)
        first, last = ys[0], ys[-1]
        before, now = q.wseries[first][0], q.wseries[last][0]
        f["b_now"] = q.value(q.whole, last)
        items.append({"fact": "b_now", "label": {"word": "story.big.now", "name": q.whole, "year": when("b_now")}})
        if arc == "happened":   # the step of the year the chain moved most: the chain finding's facts (m_step, m_hi, m_lo, band_y) are the page's
            items.append({"fact": "m_step", "label": {"word": "story.big.step", "year": when("band_y")}})
            return {"b_now": f["b_now"]}, items
        g, best = q.goal(), 0
        if g and len(ys) >= MIN_YEARS and int(g[1]) > int(last) and g[0] > now:
            best = paces(q.wseries)[3]
        if best > 0:
            f["goal"] = g[2]
            f["b_gap"] = {"op": "minus", "a": "goal", "b": "b_now", "fmt": q.change}
            f["b_best"] = {"op": "step_max", "table": q.table, "filter": q.filt(q.whole), "from": first, "to": last, "fmt": q.fmts["value"]}
            f["b_end"] = {"op": "line_at", "start": "b_now", "rate": "b_best", "at": g[1], "fmt": q.fmts["value"]}
            items.append({"fact": "b_gap", "label": {"word": "story.big.gap", "year": when("goal")}})
            items.append({"fact": "b_end", "label": {"word": "story.big.best", "year": when("goal")}})
        else:
            f["b_first"] = q.value(q.whole, first)
            up = now >= before
            f["b_change"] = {"op": "minus", "a": "b_now" if up else "b_first", "b": "b_first" if up else "b_now", "fmt": q.change}
            items.append({"fact": "b_change", "label": {"word": "story.big.rose" if up else "story.big.fell",
                                                        "year": when("b_first"), "to": when("b_now")}})
    ends = common_ends(q)
    if len(items) < 3 and ends:
        y1 = ends[1]
        at = {c: s_[y1][0] for c, s_ in q.panel.items() if y1 in s_}
        if len(at) >= 2:
            hi = max(at, key=lambda c: (at[c], c)); lo = min(at, key=lambda c: (at[c], c))
            f["b_hi"], f["b_lo"] = q.value(hi, y1), q.value(lo, y1)
            if not q.wseries:
                items.append({"fact": "b_hi", "label": {"word": "story.big.hi", "name": hi, "year": when("b_hi")}})
                items.append({"fact": "b_lo", "label": {"word": "story.big.lo", "name": lo, "year": when("b_lo")}})
            if at[lo] > 0 and at[hi] > at[lo]:
                f["b_ratio"] = {"op": "times", "a": "b_hi", "b": "b_lo", "fmt": q.fmts["times"]}
                items.append({"fact": "b_ratio", "label": {"word": "story.big.ratio", "name": hi}})
    items = items[:3]
    if len(items) < 2: return None
    # only the facts an item prints and those they read stay declared
    reads = {"b_gap": ["goal", "b_now"], "b_end": ["b_now", "b_best", "goal"], "b_change": ["b_now", "b_first"], "b_ratio": ["b_hi", "b_lo"]}
    keep = {k for x in items for k in [x["fact"], *reads.get(x["fact"], [])]}
    return {k: v for k, v in f.items() if k in keep}, items


def ends_header(q, when):
    """The "lagging" arc's three numbers: the highest member's value, the lowest's, and the first over the second, at the last
    year the members share; None when fewer than two members share a year."""
    ends = common_ends(q)
    if not ends: return None
    y1 = ends[1]
    at = {c: s_[y1][0] for c, s_ in q.panel.items() if y1 in s_}
    if len(at) < 2: return None
    hi = max(at, key=lambda c: (at[c], c)); lo = min(at, key=lambda c: (at[c], c))
    f = {"b_hi": q.value(hi, y1), "b_lo": q.value(lo, y1)}
    items = [{"fact": "b_hi", "label": {"word": "story.big.hi", "name": hi, "year": when("b_hi")}},
             {"fact": "b_lo", "label": {"word": "story.big.lo", "name": lo, "year": when("b_lo")}}]
    if at[lo] > 0 and at[hi] > at[lo]:
        f["b_ratio"] = {"op": "times", "a": "b_hi", "b": "b_lo", "fmt": q.fmts["times"]}
        items.append({"fact": "b_ratio", "label": {"word": "story.big.ratio", "name": hi}})
    return f, items


def parts_refused(fn, r):
    """A composition request's answer by parts_story (its candidates or its page), its refusal raised as this module's."""
    import parts_story
    try: return fn(r, sys.modules[__name__])
    except parts_story.Refused as e: raise Refused(str(e))


def candidates(r):
    if r.get("parts") is not None:   # a composition (the parts of a whole): its own findings (parts_story)
        import parts_story
        return parts_refused(parts_story.candidates, r)
    q = Req(r)
    sk = skeleton_page(q, r)   # (12-06) a question of two or three asked places: the skeleton's sections in the skeleton's order (not scored, not cut)
    if sk: return q, sk[0], sk[1]
    out, dropped = [], []
    for fn in ANGLES:
        try:
            c, why = fn(q)
        except Refused as e:
            c, why = None, str(e)
        name = fn.__name__[len("angle_"):]
        if named_field(q) and name not in NAMED_ANGLES: continue   # a named field tells its named places only (no dropped line for the others)
        if c is None and name in SHORT_ANGLES and not (short_field(q) or named_field(q)): continue   # a short field's own angles say nothing of any other field (no dropped line)
        if c is None:
            dropped.append({"angle": name, "why": why}); continue
        c["id"] = name
        out.append(c)
    # best first, the angle's order breaks a tie (two angles may name one leaf: compose keeps the first picked)
    out.sort(key=lambda c: -c["score"])
    return q, out[:TOP_K], dropped


# ---------------------------------------------------------------- the story's arc

# A page tells its findings in one of three arcs (works/story-1122/i34-arcs.md, counted over published long-form data stories). The arc is
# the lead finding's (the one the model picked first, "the one that answers the question"), not the data's score: the same rows asked
# three ways give three arcs. Each arc fixes the order of the other findings, the finding it needs besides the lead and, for the
# header's numbers and the closing line, what the page ends on.
#   happened  what happened: the chain finding leads; what moved and who with it; the outlook (path or need) last
#   in_time   will it be in time: the need or path finding leads, the other of the two next; who lags; then the rest
#   lagging   who is dragging: a spread, rank, ends, members, movers, overtake, map or tiles finding leads; the other comparisons; the whole last
ARC_OF = {"chain": "happened", "need": "in_time", "path": "in_time", "spread": "lagging", "rank": "lagging", "ends": "lagging", "level": "lagging",
          "members": "lagging", "map": "lagging", "movers": "lagging", "overtake": "lagging", "tiles": "lagging",
          "pace": "happened", "groups": "lagging", "below": "lagging", "lines": "lagging", "gap": "lagging"}
RANK_ANGLES = ("rank", "overtake")   # the findings whose section prints ranks (the closing line of the lagging arc speaks of them)
ARC_ORDER = {"happened": ["chain", "pace", "level", "spread", "rank", "members", "ends", "movers", "overtake", "groups", "below", "map", "tiles", "path", "need", "lines", "gap"],
             "in_time": ["need", "path", "pace", "level", "below", "rank", "spread", "groups", "members", "ends", "movers", "overtake", "map", "tiles", "chain", "lines", "gap"],
             "lagging": ["level", "below", "groups", "spread", "rank", "lines", "gap", "ends", "members", "movers", "overtake", "map", "tiles", "pace", "chain", "need", "path"]}
# the findings an arc needs besides its lead (any one of them): the outlook, who lags, the comparison among the members
ARC_NEEDS = {"happened": ("path", "need"), "in_time": ("rank", "spread", "members", "ends", "movers", "overtake", "map", "tiles", "groups"),
             "lagging": ("spread", "rank", "movers", "overtake", "groups", "lines", "gap")}
MAX_PICKS = 4
# a lead finding that orders the page its own way (the arc, and so the ground, the header and the ending, stay the arc's): the sections it
# names first, in this order, the others after them in the arc's order. The level finding tells it as one number's change, where it
# lies (map), the gap between members (rank), who moved (movers).
LEAD_ORDER = {"level": ["level", "map", "rank", "movers"]}
OUTLOOK = ("path", "need")   # the findings an arc may end on: extra parts stand before them


def same_question(a, b):
    """Whether two parts answer one question: an entry of the one's "shows" (measure, year or span, shape) is the other's."""
    key = lambda e: (e.get("measure"), e.get("when"), e.get("shape"))
    return bool({key(e) for e in a or []} & {key(e) for e in b or []})


def blank(part):
    """Whether a part would draw an empty picture: a grid of flags none of which is lit (nothing to read in it)."""
    d = part.get("data") or {}
    return d.get("mode") == "flag" and isinstance(d.get("members"), list) and not any(m.get("flag") for m in d["members"])


def spaced(q, rows, about):
    """The strip rows the lead finding is about that can be named: in its order, LEAD_MAX at most, each at least LABEL_GAP of the
    strip's span from a named one in the same row (a group's, else the strip's), so the names find their tiers."""
    val = {r_["src"]: number(r_.get("value")) for r_ in q.rows if r_.get("src")}
    at = {r_["code"]: (val.get(r_.get("a")), r_.get("group")) for r_ in rows}
    vs = [v for v, _ in at.values() if v is not None]
    gap = LABEL_GAP * (max(vs) - min(vs)) if vs else 0.0
    out = []
    for c in about:
        if c not in at or at[c][0] is None or len(out) >= LEAD_MAX: continue
        if all(at[k][1] != at[c][1] or abs(at[k][0] - at[c][0]) >= gap for k in out): out.append(c)
    return out


def unsaid(anns, *parts):
    """The notes that add something to a section whose title and text are `parts` (segment lists): a note whose numbers (its own and the
    ledger entries in its words) are all facts the title or text already prints is dropped (the page refuses a section that says again,
    story.repeats), the same fact whatever its part (.n and .r are one). A finding that heads the page prints its claim instead of its
    title and a later one prints its title: the same note stands in one place and goes in the other."""
    base = lambda src: re.sub(r"\.(n|r)$", "", src)
    have = {base(f"fact:{v}" if kind == "f" else f"fact:{v}.t.y") for part in parts for kind, v in (part or []) if kind in ("f", "y")}
    return [n for n in anns or [] if not ({base(n["num"])} | {base(x["src"]) for x in n["text"] if "src" in x}) <= have]


def place_leaves(picks, by_id, cands):
    """(picks, {id: (main part, [extra parts])}, why): a leaf stands once on a page, a question is answered once, and a page holds
    MAX_BLOCKS data blocks at most. Each pick in order takes its own leaf, else its fallback leaf, else it goes (the why names it):
    a part goes when its leaf is taken, when it shows what a part placed before it shows (same_question: so the lead's block is the
    one kept), or when it would draw nothing (blank). With fewer than two picks left, the best candidate with a part that stands
    is added. Then, in the same order (the lead's first), each pick's extra parts that stand, while the page has room."""
    used, shown, out, mains, gone = set(), [], [], {}, []
    opts = lambda c: ([{"layer": c["layer"], "data": c["data"], "anns": c.get("anns"), "style": c.get("style"), "shows": c.get("shows")}]
                      + ([{**c["fallback"], "shows": c["fallback"].get("shows", c.get("shows"))}] if c.get("fallback") else []))
    stands = lambda o: o["layer"] not in used and not blank(o) and not any(same_question(o.get("shows"), s_) for s_ in shown)
    def take(o): used.add(o["layer"]); shown.append(o.get("shows"))
    for p in picks:
        m = next((o for o in opts(by_id[p]) if stands(o)), None)
        if m is None: gone.append(p); continue
        take(m); out.append(p); mains[p] = m
    if len(out) < 2:
        free = [c for c in cands if c["id"] not in out and any(stands(o) for o in opts(c))]
        if not free: raise Refused("findings: the picks draw one leaf and no other finding stands")
        add = max(free, key=lambda c: c["score"])
        m = next(o for o in opts(add) if stands(o))
        take(m); out.append(add["id"]); mains[add["id"]] = m
    placed, room = {}, MAX_BLOCKS - len(out)
    for p in out:
        extra = []
        for part in by_id[p].get("more") or []:
            if room > 0 and stands(part): take(part); extra.append(part); room -= 1
        placed[p] = (mains[p], extra)
    return out, placed, (f"{'|'.join(gone)} dropped: its leaf or its question is a pick's before it" if gone else None)


def plan_arc(picks, cands):
    """(arc, picks in the arc's order, why): the arc of the first pick, the others in that arc's order; a page with none of the
    findings the arc needs is given the best candidate of them (the last of its picks goes when four stand), and a request that
    holds none of them keeps its picks, the why saying so."""
    arc = ARC_OF[picks[0]]
    order = LEAD_ORDER.get(picks[0], []) + [a for a in ARC_ORDER[arc] if a not in LEAD_ORDER.get(picks[0], [])]
    out, why = list(picks), None
    if not any(p in ARC_NEEDS[arc] for p in out):
        layer = {c["id"]: c["layer"] for c in cands}
        pool = [c for c in cands if c["id"] in ARC_NEEDS[arc] and c["id"] not in out and c["layer"] not in {layer.get(p) for p in out}]
        if pool:
            add = max(pool, key=lambda c: c["score"])["id"]
            if len(out) >= MAX_PICKS: out = sorted(out[1:], key=order.index)[:MAX_PICKS - 2]; out.insert(0, picks[0])
            out.append(add)
            why = f"the {arc} arc needs one of {'|'.join(ARC_NEEDS[arc])}: {add} added"
        else:
            why = f"the {arc} arc needs one of {'|'.join(ARC_NEEDS[arc])} and the request holds none"
    return arc, [out[0]] + sorted(out[1:], key=order.index), why


def closing(arc, facts, ranked=True, ends=None):
    """The page's closing line (spec.end) as a wording: each arc ends differently, a number only from a fact the page declares. The lagging
    arc's line speaks of ranks: a page with no section of ranks (`ranked` false) says the same of the levels."""
    have = lambda *ks: all(k in facts for k in ks)
    if arc == "happened":
        return wording(T("story.end.happened")) if have("p_past", "goal", "first", "now") else wording(T("story.end.happened_plain"))
    if arc == "in_time":
        if have("need", "past"): return wording(T("story.end.in_time"))
        if have("p_best", "best", "goal"): return wording(T("story.end.in_time_path"))
        return wording(T("story.end.in_time_plain"))
    # (12-04) a closing band says what the thesis means (the direction and size of the change or the gap), never the highest and the lowest again: the
    # headline already holds the thesis's own number, so with nothing more to say there is no closing line (`ends` is no longer written)
    return None


# (12-05, works closing-1205) A column or composition page ends on a finding the page measured and did not print: the strongest candidate
# (page_findings, parts_story.page_findings) of another kind than the headline's, at or over CLOSING_LINE_FACTOR times its FINDING_MIN line, whose
# section is not on the page, never the two ends; its sentence is the finding's own word (story.end.<kind>, its "end" entry) with the finding's
# declared facts only. The sentence is refused (closing_refused) where it names the highest and the lowest, speaks of the simple average, or says
# again what a title, the lead or a section's line says (every fact it prints is one that one section or the headline and lead print, or its
# longest run of characters in common with one of them is CLOSING_SIMILAR of its length or more). None stands: no closing line is made up.
CLOSING_LINE_FACTOR = 1.0
CLOSING_SIMILAR = 0.6
CLOSING_OPS = ("a", "b", "start", "rate", "target")   # the operands a fact names other facts by


def closing_options(found, lead, picks, factor=None):
    """The findings a page may end on, best first (FINDING_MIN's order breaks a tie): each with an "end" entry, of a kind other than the
    lead's and not ends, at or over `factor` (CLOSING_LINE_FACTOR) times its line, its section not among `picks` (the page's section ids)."""
    f = CLOSING_LINE_FACTOR if factor is None else factor
    ok = [x for x in found if x.get("end") and x["kind"] in FINDING_MIN and x["kind"] != "ends" and x["kind"] != (lead or {}).get("kind")
          and x["strength"] >= f * FINDING_MIN[x["kind"]] and x.get("section") not in picks]
    return sorted(ok, key=lambda x: (-x["strength"], list(FINDING_MIN).index(x["kind"])))


def fact_closure(pool, keys):
    """The facts of `pool` that `keys` name, with every fact they compute from (their operands), down to the ones that read rows."""
    out, todo = {}, list(keys)
    while todo:
        k = todo.pop()
        if k in out or k not in pool: continue
        out[k] = pool[k]
        todo += [v for o in CLOSING_OPS for v in [pool[k].get(o)] if isinstance(v, str)]
    return out


def printed_keys(text):
    """The fact keys a wording prints ({key}, {key.t}, {key.n}: one fact), the names aside."""
    return {m.split(".")[0] for m in re.findall(r"\{([A-Za-z0-9_.]+)\}", text or "") if not m.startswith("name.")}


def common_run(a, b):
    """The length of the longest run of characters `a` and `b` share."""
    best, prev = 0, [0] * (len(b) + 1)
    for ca in a:
        cur = [0] * (len(b) + 1)
        for j, cb in enumerate(b, 1):
            if ca == cb:
                cur[j] = prev[j - 1] + 1
                if cur[j] > best: best = cur[j]
        prev = cur
    return best


def page_said(page):
    """(units, lines): what a page prints before its end, as the fact-key groups the closing may not fall inside (each section's title, text,
    "so what" line and analysis together; the headline and the lead together) and the single lines it may not echo (each title, lead, line)."""
    head = [page.get("title"), page.get("dek")] + list(page.get("h1_pending") or [])
    secs = [[s_.get(k) for k in ("title", "text", "so", "analysis")] for s_ in page.get("sections") or []]
    text = lambda x: x if isinstance(x, str) else wording(x) if isinstance(x, list) else ""
    units = [printed_keys(" ".join(text(x) for x in grp)) for grp in [head] + secs]
    lines = [text(x) for x in head + [s_[0] for s_ in secs] + [s_[2] for s_ in secs] if text(x)]
    return units, lines


def closing_refused(text, page):
    """Why the closing sentence `text` (a wording) may not end `page`, else None."""
    w = WD.WORDS
    if w["story.end.gate_hi"] in text and w["story.end.gate_lo"] in text: return "it names the highest and the lowest"
    if w["story.end.gate_mean"] in text: return "it speaks of the simple average"
    units, lines = page_said(page)
    keys = printed_keys(text)
    if keys and any(keys <= u for u in units): return "every number it prints is one a section or the headline prints"
    if text and any(common_run(text, x) >= CLOSING_SIMILAR * len(text) for x in lines): return "it says a title, the lead or a line again"
    return None


def closing_pick(page, options):
    """(the closing line, the facts it adds) of the first option whose sentence `page` may end on (closing_refused) and whose facts the page
    declares no other way; None where none."""
    have = page.get("facts") or {}
    for x in options:
        text = wording(x["end"]["words"])
        add = x["end"].get("facts") or {}
        if closing_refused(text, page) or any(k in have and have[k] != v for k, v in add.items()): continue
        return text, {k: v for k, v in add.items() if k not in have}
    return None


def band_ends(q, facts):
    """The two ends the closing band names (highest, lowest member, and the keys of their value facts) at the last year the members share:
    the page's own b_hi and b_lo where it declares them, else two value facts of its own (end_hi, end_lo, declared here); None where fewer
    than two members share a year."""
    ends = common_ends(q)
    if not ends: return None
    y1 = ends[1]
    at = {c: s_[y1][0] for c, s_ in q.panel.items() if y1 in s_}
    if len(at) < 2: return None
    hi, lo = max(at, key=lambda c: (at[c], c)), min(at, key=lambda c: (at[c], c))
    if "b_hi" in facts and "b_lo" in facts: return hi, lo, "b_hi", "b_lo"
    facts["end_hi"], facts["end_lo"] = q.value(hi, y1), q.value(lo, y1)
    return hi, lo, "end_hi", "end_lo"


# ---------------------------------------------------------------- compose the picked ones into the page

def lead_claim(c):
    """The claim the lead section's head states: the finding's own, unless its number is one the page's headline (the same finding's title) prints. A headline and the first section's
    head never state the same number: the finding then gives its other claim (c["claim_alt"]: the same finding told by another of its facts, its words ending where the number
    stands), and a finding with none keeps its own."""
    claim, alt = c["claim"], c.get("claim_alt")
    key = claim["num"][len("fact:"):] if claim["num"].startswith("fact:") else None
    if alt and key and ("f", key) in c["title"]: return alt
    return claim


def compose(r, scene=True):
    """The page the picks make (_compose), each multiple that prints whole in a whole format (whole_times), each number it prints in
    a display group (with_groups), each chart that draws again the members an earlier one drew marked (mark_repeats), the opening's
    etching replaced by the scene the lead finding asks for (scene_pick; `scene` False keeps the etching, for the tests of its band and caption)."""
    c = _compose(r)
    c = scene_pick(r, c) if scene else c
    h1 = c.get("h1_pending")   # a column page's question or label h1 and its lead (h1_question): after the scene, before the numbers are grouped
    ends_on = c.pop("closing_pending", None)   # the findings the page may end on (closing_options): judged against every line the page prints, the h1's too
    if ends_on is not None:
        got = closing_pick(c, ends_on)
        if got: c = {**c, "end": got[0], "facts": {**c["facts"], **got[1]}}
    c.pop("h1_pending", None)
    if h1: c = {**c, "title": h1[0], "dek": h1[1]}
    c = band_names(mark_repeats(with_groups(whole_times(r, c), {**(r.get("fmt_defs") or {}), **(r.get("chain_fmts") or {})}), page_members(r)))
    return WD.resolve_accent(c, PAL.name_of(c)) if c.get("sections") else c   # a word that names the accent colour says the page's own set's (12-05)


# ---------------------------------------------------------------- the opening picture's scene
# (12-03) The opening picture draws a scene where the lead finding is an event, identity pieces where it is a quantity (RULE 00): chosen
# here, in layer 2, from scene_pick.json (data: kind -> event|quantity, measure family -> templates), drawn by runtime/illus_hero. The
# lead finding's kinds are mapped honestly, by what the headline says: opposite (one member rose, another fell), catch_up (the riser
# closes on the leader) and few_against (all but a few moved one way) tell a thing that happened, so they are events; spread (a gap as
# a multiple or in points), threshold and few counts, dominant, concentration, largest and category_conc (a share, a multiple, a rank)
# and ends (the rank's two ends) tell a size, so they are quantities, and so is any kind the table does not name. No fact value is read
# or scaled here: the facts choose the template, the direction and the caption only. The subject is the first name of the page headline
# (the one red), the other names the headline holds, a family id, and a seed from the question text, the table and the lit names alone:
# the same input always gives the same scene, and no run keeps anything for the next.
# The opening's chain (12-04, replacing 12-03's scene -> name row -> etching): (1) a scene whose template fits the page's domain
# (scene_pick.json template_domains: every template there is built of energy and industry pieces, so a page on asylum applications or
# ageing gets none); an event whose red object's direction is known (way_fixed, way_words, or way_by_name: a headline of two directions,
# the direction of the object it names) is the up-and-down scene first, with the named objects' identity and its columns (scene_columns),
# a domain's templates are for an event without a direction, and a scene the child cannot draw gives way to the name row of the named
# places, at most name_row_max (run_hero build_lead_scene); (2) every other page, a quantity page among them, opens on its lead chart
# (template lead_chart: the child draws nothing, story.py stands the lead section's chart first, the content box wide, once); (3) nothing.
# No etching: an opening of figures or of an arbitrary list of names says nothing of the finding.
SCENE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "scene_pick.json"), encoding="utf-8"))


def scene_family(table):
    """The scene domain (its entry of SCENE["domains"]) holding a table id: the id itself before a prefix (ending in _ or .), a longer
    prefix before a shorter one; None when no domain holds it."""
    tid = str(table or "").split("@")[0]
    best = None
    for d in SCENE["domains"]:
        near = [(len(h) if h.endswith(("_", ".")) else float("inf")) for h in d["tables"] if (tid.startswith(h) if h.endswith(("_", ".")) else tid == h)]
        if near and (best is None or max(near) > best[0]): best = (max(near), d)
    return best[1] if best else None


def scene_seed(*texts):
    """A seed from texts alone (a hash, no clock and no memory)."""
    import hashlib
    return int(hashlib.sha256("\x1f".join(str(t) for t in texts).encode("utf-8")).hexdigest()[:8], 16)


def piece_set_tables():
    """The table ids the illustration piece sets name (runtime/leaves_js/pieces-*.json "tables"): the child's non-default sets."""
    import glob
    out = set()
    for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "leaves_js", "pieces-*.json")):
        with open(f, encoding="utf-8") as fh: out |= {t for t in json.load(fh).get("tables") or [] if isinstance(t, str)}
    return out


def template_fits(tpl, dom):
    """Whether scene template `tpl` may be drawn on a page of scene domain `dom` (an entry of SCENE["domains"], or None): the domain is one
    the template declares (SCENE["template_domains"]); no template fits a page no domain holds."""
    return dom is not None and dom["id"] in (SCENE["template_domains"].get(tpl) or [])


def scene_subject(kind, table, lit, others, way=None, seed_text="", contrast=None):
    """The opening picture's subject for a lead finding of `kind` on `table`, or None where `lit` is empty. An event one whose red object's
    direction is known (`way`) gets the up-and-down scene (SCENE["event_way_template"]) with the named objects' identity, an event without a
    direction the template its domain's list takes at the seed, each only where the template fits the table's domain (template_fits); a
    quantity finding, and an event no template fits, the lead chart (SCENE["quantity_template"]: no picture, the lead section's chart opens
    the page). `lit`, `others`: member codes; `way`: "up", "down" or None; `contrast`: the headline's second named object (the two-subject page:
    its own colour, the ink, in the picture as in the charts), one of `others`, or None. No number goes in but the seed."""
    if not lit: return None
    dom = scene_family(table)
    seed = scene_seed(seed_text, table, *lit)
    tpl = SCENE["quantity_template"]
    if SCENE["kinds"].get(kind, "quantity") == "event":
        fit = [t for t in (dom or {}).get("templates") or [] if template_fits(t, dom)]
        if way and template_fits(SCENE["event_way_template"], dom): tpl = SCENE["event_way_template"]
        elif fit: tpl = fit[seed % len(fit)]
    named = tpl == SCENE["event_way_template"] and bool(way)
    rest = list(dict.fromkeys(c for c in others if c not in lit)) if tpl != SCENE["quantity_template"] else []
    return {"look": "scene", "template": tpl, "lit": list(lit), "others": rest, "contrast": [contrast] if contrast in rest else [],
            "family": dom["id"] if dom else None, "direction": way if tpl != SCENE["quantity_template"] else None, "seed": seed,
            "identity": SCENE["identity"] if named else "none"}


VALUE_FACT = ("table", "filter", "time")


def row_value(rows, d):
    """The value of a value fact `d` ({table, filter, time}: one row) from the request's rows; None where no single row holds it."""
    if not (isinstance(d, dict) and all(k in d for k in VALUE_FACT) and "op" not in d and isinstance(d["filter"], dict)): return None
    hits = [number(x.get("value")) for x in rows if isinstance(x, dict) and x.get("table") == d["table"] and str(x.get("time")) == str(d["time"])
            and all((x.get("dims") or {}).get(k) == v for k, v in d["filter"].items())]
    return hits[0] if len(hits) == 1 else None


def side_facts(facts, code, order):
    """(last value fact, change fact) of place `code`: a minus fact of the page's two value facts of that place (its filter names the code) at two
    years, the later the last value; the one the headline prints first (`order`: the title's fact keys), else the first declared. None with none."""
    def val(k): d = facts.get(k); return d if isinstance(d, dict) and all(x in d for x in VALUE_FACT) and "op" not in d and code in (d.get("filter") or {}).values() else None
    found = []
    for k, d in facts.items():
        if not (isinstance(d, dict) and d.get("op") == "minus" and isinstance(d.get("a"), str) and isinstance(d.get("b"), str)): continue
        a, b = val(d["a"]), val(d["b"])
        if a and b and str(a["time"]) != str(b["time"]): found.append((order.index(k) if k in order else len(order), k, d["a"] if str(a["time"]) > str(b["time"]) else d["b"]))
    if not found: return None
    _, ch, end = min(found, key=lambda x: x[0])
    return end, ch


def scene_columns(composed, sub, value):
    """The up-and-down scene's two columns (12-04, the q4 judges: the US's 13.6 drawn four levels, China's 9.3 nine): {"max", "sides": [{code, end:
    "fact:<k>", change: "fact:<k>", levels, moved}]}, the falling side (others[0]) then the rising (lit[0]); a side's levels are its last value over
    the larger last value times SCENE columns max, rounded, its moved levels (built or taken down) its change in the same step. `value(key)`: a fact's
    number (the page's rows). None (the scene draws the building and the taking down alone) where a value is missing, a last value is not above 0,
    the smaller side would stand under columns min levels, a change rounds to no level, a side moved the other way, or the riser built more than it
    holds. The levels are counted from the facts named beside them, so layer 1 can count them again."""
    if sub.get("template") != SCENE["event_way_template"] or sub.get("direction") != "up" or not sub.get("others") or len(sub.get("lit") or []) != 1: return None
    facts = composed.get("facts") or {}
    order = re.findall(r"\{([a-z][a-z0-9_]*)\}", str(composed.get("title") or ""))
    cfg = SCENE["columns"]; sides = []
    for code, sign in ((sub["others"][0], -1), (sub["lit"][0], 1)):
        got = side_facts(facts, code, order)
        if not got: return None
        end, ch = got; d = facts[ch]
        v, a, b = value(end), value(d["a"]), value(d["b"])
        if v is None or a is None or b is None or v <= 0: return None
        later, earlier = (a, b) if end == d["a"] else (b, a)
        if (later - earlier) * sign <= 0: return None
        sides.append({"code": code, "end": "fact:" + end, "change": "fact:" + ch, "v": v, "dv": abs(later - earlier)})
    step = max(s_["v"] for s_ in sides) / cfg["max"]
    half_up = lambda x: int(math.floor(x + 0.5))      # half away from zero, as layer 1's f64::round counts a positive number
    for s_ in sides: s_["levels"], s_["moved"] = half_up(s_.pop("v") / step), half_up(s_.pop("dv") / step)
    if min(s_["levels"] for s_ in sides) < cfg["min"] or min(s_["moved"] for s_ in sides) < 1 or sides[1]["moved"] > sides[1]["levels"]: return None
    return {"max": cfg["max"], "sides": sides}


def scene_pick(r, composed):
    """`composed` with the lead section's etched picture replaced by the opening the lead finding asks for (scene_subject: a scene that fits the
    page's domain, else the lead chart); a page with no such picture (no findings arc, or no etching to replace) is returned as it is. The
    headline's names are the codes: the red one lit, the places among the rest drawn. The red object's direction: way_fixed (the kind has one),
    way_words (the headline's words say it), way_by_name (a headline of two directions: the direction of the place it names, in its order). The
    red is the charts' red (a part too). A headline that names no place, or names none at all, opens on the lead chart (no identity to draw).
    The up-and-down scene carries its columns where the facts allow them (scene_columns). No picture keeps the etching's caption."""
    arc = composed.get("arc") or {}
    took = (arc.get("findings") or {}).get("took")
    secs = composed.get("sections") or []
    pic = next((s["picture"] for s in secs if isinstance(s.get("picture"), dict) and (s["picture"].get("subject") or {}).get("look") == "etch"), None)
    if not took: return composed
    synth = pic is None
    if synth:
        # (12-04, q5) the lead section has no etched tally (the rank's top class fits none: a data shape, not a choice): the page still opens as the
        # scene table says, on its lead chart, and says so (a lead_chart subject: no strip stands in under it). Only the lead chart is told this way: a
        # scene needs the etching's members, so one that is picked leaves the page as it was
        if (composed.get("style") or {}).get("story_layout", {}).get("layout") != "column" or not secs or "picture" in secs[0]: return composed
        pic = {"subject": {}}
    if SCENE.get("needs_piece_set") and (r.get("main") or {}).get("table") not in piece_set_tables(): return composed   # the default set draws the etching only: never a page with no picture
    main = r.get("main") or {}
    # the thesis wording: the h1, and (12-03: a question or a label h1 names no code; the finding's sentence is the lead's first) the lead after it
    said = str(composed.get("title") or "")
    if not re.search(r"\{name\.", said): said += str(composed.get("dek") or "")
    names = list(dict.fromkeys(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", said)))
    # the red object is the one the page's charts take the accent for (a leaf style's "highlight", where one object stands and the headline
    # names it: a part like fossil has no flag, the scene's own object is then lit), else the headline's first name (the column's rank)
    hl = {v["highlight"] for v in (composed.get("style") or {}).values() if isinstance(v, dict) and isinstance(v.get("highlight"), str)}
    parts = {c for d in (composed.get("leaves") or {}).values() if isinstance(d, dict) and isinstance(d.get("parts"), list) for c in d["parts"] if isinstance(c, str)}
    # as story.page_focus reads the charts' red: the first name a composition's 100% bar draws as a part, else the one highlight, else the first name
    lit = ([next(c for c in names if c in parts)] if any(c in parts for c in names)
           else [next(iter(hl))] if len(hl) == 1 and next(iter(hl)) in names else names[:1])
    # only places can take an identity piece: a name that is no member of the page's by-dimension (a part, a category) is not drawn as one
    places = set(main.get("members") or []) | {x["dims"].get(main.get("by")) for x in r.get("rows") or [] if isinstance(x, dict) and x.get("table") == main.get("table")}
    et = [m.get("code") for m in pic["subject"].get("members") or [] if isinstance(m, dict)]
    if not any(c in places for c in names): took = None   # a headline that names no place (only parts, categories) or none: the lead chart
    way = SCENE["way_fixed"].get(took)
    for w, words in (SCENE["way_words"].get(took) or {}).items():
        if words in said: way = w
    ways = SCENE["way_by_name"].get(took) or []
    if way is None and lit and lit[0] in names[:len(ways)]: way = ways[names.index(lit[0])]
    rest = [c for c in names + et if isinstance(c, str) and c in places]
    # the two-subject page (R12's exception, user 12-03 22:40): a headline that names two places gives the second its own colour (the ink), in the picture
    # as in the charts (story.page_contrast: a contrast of the subject's own kind; a place that only frames a part subject is none)
    second = [c for c in names if c in places and c not in lit] if set(lit) <= places else []
    sub = scene_subject(took, main.get("table"), lit or ["none"], rest, way, r.get("question") or "", second[0] if second else None)
    if sub["template"] == SCENE["quantity_template"]: sub["lit"] = list(lit)
    facts = composed.get("facts") or {}
    cols = scene_columns(composed, sub, lambda k: row_value(r.get("rows") or [], facts.get(k)))
    if cols: sub["columns"] = cols
    if synth:
        if sub["template"] != SCENE["quantity_template"]: return composed
        secs[0]["picture"] = pic
    for s in secs:
        if s.get("picture") is pic: s["picture"] = {"subject": sub}
    if sub["template"] == SCENE["quantity_template"]: opening_pick(r, composed, sub)
    return composed


# ---------------------------------------------------------------- the opening node (12-04, hero-chart SPEC)
# A page that opens on its lead chart (scene_subject: template lead_chart; a scene whose template fits its domain is never replaced) may open on
# a node of its own instead. Two things pick it: the page's THESIS, the lead finding's kind (arc.findings.took, already known here; SCENE
# "opening_thesis" lists the kinds that are a rank change, which the slope draws, and those that are a gap or an amount of change, which the dumbbell
# draws), and the data's SHAPE (opening_shape; no number, name or table id is read): two periods shared by every member, then slope_open for a
# rank-change thesis (or any thesis over more than OPEN_DUMB_MAX members) where at least OPEN_SLOPE_MIN members stand, at least two rose, at least two
# fell and at least OPEN_GREY_MIN are left for the grey after the focus (the lead, the biggest riser, the biggest faller); dumbbell_open for a gap or
# change thesis over OPEN_DUMB_MIN to OPEN_DUMB_MAX members (the focus: the headline's two members where it names two, else the lead and the biggest other
# riser, else the biggest faller); else none: the lead chart as before. The choice is the lead section's layer and its leaf data (focus: [{"code"..}]; the subject carries no mark: the picture child refuses a key it does not
# read); the subject's template stays lead_chart, so layer 1's picture child still draws nothing (next_visual not_drawn). The node's data replaces the lead section's chart (the
# section keeps its words); story.py draws it first, the content box wide. Every number is a fact of the page's own rows: the big number the value at the
# last period, the change (larger less smaller) in the note's third line with its sign, the unit words from the word table (a change of a percent measure is
# in percentage points, unit.points) or the request's unit.
# (12-04, stage 2) A LEVEL thesis (one period's ranking: the kinds SCENE "opening_thesis" lists under "level", and any rank or gap thesis over a page whose
# members share one period only, where the change nodes cannot draw) opens on tier_map_open where the members' points make a map (every member has one, a
# region no wider than OPEN_MAP_SPAN, three tiers at two axis ticks, member counts that are layer 1's own) and on ladder_open where they do not (a total that
# is a fact of the page and a value for every member; past OPEN_LADDER_MAX members the first and the last OPEN_LADDER_EDGE only). The period is the latest
# one at least OPEN_COVER of the members have a value for; the map shows a member with none grey and dashed (never guessed), the ladder takes none of them.
# The focus: the highest, the lowest and (map only, since the first period at least OPEN_COVER of the members have a value for) the one that moved most.
OPEN_SLOPE_MIN, OPEN_GREY_MIN, OPEN_DUMB_MIN, OPEN_DUMB_MAX = 6, 4, 4, 12
OPEN_LEVEL_MIN, OPEN_LADDER_MAX, OPEN_LADDER_EDGE = 12, 30, 8
OPEN_COVER = 0.75                 # the share of the members a period needs a value for, to be the period drawn
OPEN_MAP_SPAN = (120.0, 70.0)     # the widest region (degrees of longitude, of latitude) one map draws
OPEN_UNIT_MAX = 4   # characters of a unit that follows a change as it is (story.SHORT_UNIT)
OPEN_REPLACES = ("member_map", "change_dots", "part_whole", "stacked100", "line", "winners_losers", "sankey", "small_multiples", "rankbar", "pair_bars")   # story.LEAD_LAYERS: a test holds the two equal


def opening_thesis(took):
    """"slope" (a rank change), "dumbbell" (a gap or an amount of change), "level" (a ranking of one period) or None (a kind the opening nodes do not tell)
    for the lead finding's kind."""
    for node, kinds in (SCENE.get("opening_thesis") or {}).items():
        if took in kinds: return node
    return None


def opening_shape(q, names=(), thesis=None):
    """((node, y0, y1, focus), None) or (None, why): `focus` is [(code, role)], the page headline's names (`names`) first; `thesis`: opening_thesis().
    A rank or gap thesis over members that share one period only (no change to draw) is a level thesis."""
    if thesis not in ("slope", "dumbbell", "level"): return None, "the thesis is none the opening nodes tell"
    if thesis in ("slope", "dumbbell"):
        shape, why = opening_change_shape(q, names, thesis)
        if shape is not None or len({y for s_ in q.panel.values() for y in s_}) != 1: return shape, why
    return opening_level_shape(q, names)


def opening_level_shape(q, names=()):
    """((node, y0, y1, focus), None) or (None, why) for a level thesis: tier_map_open (a map) else ladder_open (see the comment above OPEN_LEVEL_MIN);
    y1 is the period drawn, y0 the earlier period the mover's change reads (y1 where there is no mover)."""
    universe = list(q.members)
    if not q.panel: return None, "no member has a series"
    years = sorted({y for s_ in q.panel.values() for y in s_}, reverse=True)
    have = lambda y: [c for c in q.panel if y in q.panel[c]]
    y1 = next((y for y in years if len(have(y)) >= OPEN_COVER * len(universe)), None)
    if y1 is None: return None, "no period has a value for enough members"
    vals = {c: q.panel[c][y1][0] for c in have(y1)}
    if len(vals) < OPEN_LEVEL_MIN: return None, "fewer members than a level opening needs"
    if min(vals.values()) < 0: return None, "a negative value"
    hi, lo = max(vals, key=lambda c: (vals[c], c)), min(vals, key=lambda c: (vals[c], c))
    if vals[hi] == vals[lo]: return None, "every member holds the same value"
    first = lambda cs: sorted(cs, key=lambda c: (names.index(c) if c in names else len(names), cs.index(c)))
    pts = [q.points[c] for c in universe if c in q.points]
    wide = pts and (max(p[0] for p in pts) - min(p[0] for p in pts) > OPEN_MAP_SPAN[0] or max(p[1] for p in pts) - min(p[1] for p in pts) > OPEN_MAP_SPAN[1])
    if len(pts) == len(universe) and not wide and class_cuts(q, {"k": {}}, vals, "k", "ax") is not None:
        # the mover's window (the page's thesis reads since the first period): the earliest period before y1 that at least OPEN_COVER of the members
        # have a value for, the mover one of the members that have both (a member that joined late does not cut the window to the last year)
        both = lambda y: [c for c in vals if y in q.panel[c]]
        y0 = next((y for y in sorted({y for c in vals for y in q.panel[c]}) if y < y1 and len(both(y)) >= OPEN_COVER * len(universe)), None)
        mover = None
        if y0 is not None:
            d = {c: q.panel[c][y1][0] - q.panel[c][y0][0] for c in both(y0) if c not in (hi, lo)}
            mover = max((c for c in d if printed(q, abs(d[c]), q.change) != 0), key=lambda c: (abs(d[c]), c), default=None)
        foc = [(hi, "lead"), (lo, "low")] + ([(mover, "rise" if q.panel[mover][y1][0] > q.panel[mover][y0][0] else "fall")] if mover else [])
        order = first([c for c, _ in foc])
        return ("tier_map_open", y0 if mover else y1, y1, sorted(foc, key=lambda x: order.index(x[0]))), None
    if len(vals) == len(universe) == len(q.panel) and q.whole and y1 in q.wseries and q.wseries[y1][0] >= 0:
        foc = [(hi, "lead"), (lo, "low")]
        order = first([hi, lo])
        return ("ladder_open", y1, y1, sorted(foc, key=lambda x: order.index(x[0]))), None
    return None, "the shape fits no level opening"


def opening_change_shape(q, names=(), thesis=None):
    """The two-period shapes (slope_open, dumbbell_open) of opening_shape."""
    if len(q.members) != len(q.panel) or not q.panel: return None, "a member lacks a series"
    ends = common_ends(q)   # (12-04) the window of the thesis: the first and the last period every member has (a panel of more years draws its two ends)
    if ends is None: return None, "fewer than two periods shared by every member"
    y0, y1 = ends
    v0, v1 = {c: s_[y0][0] for c, s_ in q.panel.items()}, {c: s_[y1][0] for c, s_ in q.panel.items()}
    n = len(v0)
    if min(min(v0.values()), min(v1.values())) < 0: return None, "a negative value"
    d = {c: v1[c] - v0[c] for c in v0}
    shows = lambda c: printed(q, abs(d[c]), q.change) != 0   # a change that prints as 0 is no focus
    lead = max(v1, key=lambda c: (v1[c], c))
    rise = max((c for c in d if d[c] > 0 and shows(c)), key=lambda c: (d[c], c), default=None)
    fall = min((c for c in d if d[c] < 0 and shows(c)), key=lambda c: (d[c], c), default=None)
    ups, downs = sum(1 for c in d if d[c] > 0), sum(1 for c in d if d[c] < 0)
    first = lambda cs: sorted(cs, key=lambda c: (names.index(c) if c in names else len(names), cs.index(c)))
    if thesis == "slope" or n > OPEN_DUMB_MAX:
        if n >= OPEN_SLOPE_MIN and ups >= 2 and downs >= 2 and min(min(v0.values()), min(v1.values())) > 0:
            foc = list(dict.fromkeys(c for c in (lead, rise, fall) if c is not None))
            if len(foc) >= 2 and n - len(foc) >= OPEN_GREY_MIN:
                role = {**({rise: "rise"} if rise else {}), **({fall: "fall"} if fall else {}), lead: "lead"}
                return ("slope_open", y0, y1, [(c, role[c]) for c in first(foc)]), None
        return None, "the shape fits no slope"
    if OPEN_DUMB_MIN <= n <= OPEN_DUMB_MAX:
        pair = [c for c in dict.fromkeys(names) if c in d][:2]
        if len(pair) == 2 and all(shows(c) for c in pair):   # the headline's two members are the page's focus
            role = lambda c: "lead" if c == lead else "rise" if d[c] > 0 else "fall"
            return ("dumbbell_open", y0, y1, [(c, role(c)) for c in pair]), None
        other = max((c for c in d if c != lead and d[c] > 0 and shows(c)), key=lambda c: (d[c], c), default=None)
        role = "rise"
        if other is None:
            other = min((c for c in d if c != lead and d[c] < 0 and shows(c)), key=lambda c: (d[c], c), default=None); role = "fall"
        if other is not None: return ("dumbbell_open", y0, y1, first([lead, other]) and [(c, "lead" if c == lead else role) for c in first([lead, other])]), None
    return None, "the shape fits no opening node"


def open_change(q, f, kd):
    """(sign-free segments of the change's number and its unit) for the minus fact `kd` of the page's change format: a percent measure's change is in
    percentage points (the bare number, the unit.points word); a measure with no suffix keeps the request's unit; a suffix of words prints with the fact."""
    pct = (q.defs.get(q.fmts["value"]) or {}).get("suffix", "").strip() == "%"
    suffix = (q.defs.get(q.change, {}).get("suffix") or "").strip()
    if pct: return f"fact:{kd}.n", [{"w": " "}, {"word": "unit.points"}]
    if suffix: return f"fact:{kd}", []
    short = all("src" in u or len(u.get("w", "")) <= OPEN_UNIT_MAX for u in q.unit)   # a long unit phrase stays in the chart's caption, not after every change
    return f"fact:{kd}", ([{"w": " "}, *q.unit] if short else [])


def opening_level_data(q, node, y0, y1, focus):
    """({facts}, leaf data) of tier_map_open or ladder_open over the panel at the period y1 (and y0 for a mover) for `focus` ([(code, role)]).
    Every printed number is a fact of the page's own rows: the members' values (the big number of a note is the member's value), the tier cuts
    (axis ticks, class_cuts) and counts (op count), the total, the highest as a multiple of the total (op times)."""
    ka, kb, kd = (lambda c: f"oo_a_{c.lower()}"), (lambda c: f"oo_b_{c.lower()}"), (lambda c: f"oo_d_{c.lower()}")
    f = {}
    vals = {c: s_[y1][0] for c, s_ in q.panel.items() if y1 in s_}
    hi = max(vals, key=lambda c: (vals[c], c)); lo = min(vals, key=lambda c: (vals[c], c))
    scale = float(q.defs.get(q.fmts["value"], {}).get("scale", 1))
    period = f"period:{q.table}:{y1}"
    tier_line = lambda word, key: [{"word": word}, {"src": f"fact:{key}"}, {"word": "map.class.members"}]
    foc = []
    if node == "tier_map_open":
        for c in sorted({c for c, _ in focus}): f[kb(c)] = q.value(c, y1)
        cc = class_cuts(q, f, vals, kb(hi), "oo_axis")
        near = lambda x: any(abs(v - x) <= 1e-9 * max(abs(x), 1.0) for v in vals.values())
        if cc is None: raise Refused("opening: no tier cuts")
        # layer 1's count (op count, below) needs a row of every member and is read of no member that is missing or stands on a cut: then the tiers
        # carry no counts (the map names them by their cuts alone) and the notes' third lines say the tier in words
        counted = len(vals) == len(q.members) and not near(cc["values"][0]) and not near(cc["values"][1])
        if counted:
            a = {"table": q.table, "filter": dict(q.fixed)}
            count = lambda line: {"op": "count", "a": a, "by": q.by, "time": y1, "below": line, "fmt": "n"}
            f["oo_c_lo"] = count(cc["values"][0]); f["oo_c_le"] = count(cc["values"][1]); f["oo_c_all"] = count(2 * max(vals.values()))
            f["oo_c_mid"] = {"op": "minus", "a": "oo_c_le", "b": "oo_c_lo", "fmt": "n"}; f["oo_c_hi"] = {"op": "minus", "a": "oo_c_all", "b": "oo_c_le", "fmt": "n"}
        for c, role in focus:
            x = {"code": c, "role": role, "val": lab(q, f, kb(c)), "head": [{"name": c}, {"word": f"story.open.role.{role}"}]}
            if role in ("rise", "fall"):   # the mover: its change (larger less smaller) with sign and unit, its earlier value and year
                va, vb = q.panel[c][y0][0], q.panel[c][y1][0]
                f[ka(c)] = q.value(c, y0)
                f[kd(c)] = {"op": "minus", "a": kb(c) if vb > va else ka(c), "b": ka(c) if vb > va else kb(c), "fmt": q.change}
                delta, unit = open_change(q, f, kd(c))
                x.update({"a": q.panel[c][y0][1], "a_val": lab(q, f, ka(c)), "delta": delta,
                          "line": [{"w": "+" if vb > va else "\u2212"}, {"src": delta}, *unit, {"word": "story.open.paren_open"}, {"src": f"fact:{ka(c)}.t.y"}, {"word": "story.year"},
                                   {"w": " "}, {"src": lab(q, f, ka(c))}, {"word": "story.open.paren_close"}]})
            elif counted:
                x["line"] = tier_line("story.open.tier_top" if role == "lead" else "story.open.tier_low", "oo_c_hi" if role == "lead" else "oo_c_lo")
            else:
                x["line"] = [{"word": "story.open.tier_top_only" if role == "lead" else "story.open.tier_low_only"}]
            foc.append(x)
        cells = [{"code": c, "at": list(q.points[c]), **({"value": q.panel[c][y1][1]} if y1 in q.panel.get(c, {}) else {"missing": True})} for c in sorted(q.members)]
        data = {"name_kind": "place", "scale": scale, "period": period, "cells": cells, "cuts": cc["refs"], "cut_scale": scale, "focus": foc}
        if counted: data["counts"] = {"lo": "fact:oo_c_lo", "mid": "fact:oo_c_mid", "hi": "fact:oo_c_hi"}
    else:
        order = sorted(vals, key=lambda c: (-vals[c], c))
        drawn = order if len(order) <= OPEN_LADDER_MAX else order[:OPEN_LADDER_EDGE] + order[-OPEN_LADDER_EDGE:]
        for c in drawn: f[kb(c)] = q.value(c, y1)
        total = q.wseries[y1][0]
        f["oo_t"] = q.value(q.whole, y1)
        for c, role in focus:
            if role == "lead":
                line = ([{"word": "story.open.times_a"}, {"src": "fact:oo_xt"}, {"word": "story.open.times_b"}] if total > 0 and vals[c] >= total and ratio(q, f, "oo_xt", kb(c), "oo_t", vals[c], total)
                        else [{"word": "story.open.above_total" if vals[c] > total else "story.open.below_total"}])
            else:
                line = ([{"word": "story.open.total_is_a"}, {"src": "fact:oo_xl"}, {"word": "story.open.times_b"}] if vals[c] > 0 and total >= vals[c] and ratio(q, f, "oo_xl", "oo_t", kb(c), total, vals[c])
                        else [{"word": "story.open.above_total" if vals[c] > total else "story.open.below_total"}])
            foc.append({"code": c, "role": role, "val": lab(q, f, kb(c)), "head": [{"name": c}, {"word": f"story.open.role.{role}"}], "line": line})
        data = {"name_kind": "place", "scale": scale, "period": period,
                "rows": [{"code": c, "v": q.panel[c][y1][1], "t": lab(q, f, kb(c))} for c in drawn],
                "total": {"v": q.wseries[y1][1], "t": lab(q, f, "oo_t"), "label": [{"name": q.whole}, {"w": " "}, {"src": lab(q, f, "oo_t")}]},
                "focus": foc}
        if len(drawn) < len(order): data["broken"] = True
    if q.unit: data["unit"] = q.unit
    return f, data


def opening_data(q, node, y0, y1, focus):
    """({facts}, leaf data) of the opening node over the panel at y0 and y1 for `focus` ([(code, role)])."""
    if node in ("tier_map_open", "ladder_open"): return opening_level_data(q, node, y0, y1, focus)
    ka, kb, kd = (lambda c: f"oo_a_{c.lower()}"), (lambda c: f"oo_b_{c.lower()}"), (lambda c: f"oo_d_{c.lower()}")
    codes = sorted(q.panel)
    f = {}
    for c in codes:
        f[ka(c)], f[kb(c)] = q.value(c, y0), q.value(c, y1)
    rows = [{"code": c, "a": q.panel[c][y0][1], "b": q.panel[c][y1][1]} for c in codes]
    if node == "dumbbell_open":
        for r in rows: r["b_val"] = lab(q, f, kb(r["code"]))
    foc = []
    for c, role in focus:
        va, vb = q.panel[c][y0][0], q.panel[c][y1][0]
        f[kd(c)] = {"op": "minus", "a": kb(c) if vb > va else ka(c), "b": ka(c) if vb > va else kb(c), "fmt": q.change}
        delta, unit = open_change(q, f, kd(c))
        foc.append({"code": c, "role": role, "a_val": lab(q, f, ka(c)), "b_val": lab(q, f, kb(c)), "big": lab(q, f, kb(c)), "delta": delta,
                    "head": [{"name": c}, {"word": f"story.open.role.{role}"}],
                    "line": [{"w": "+" if vb > va else "\u2212"}, {"src": delta}, *unit, {"word": "story.open.paren_open"}, {"src": f"fact:{ka(c)}.t.y"}, {"word": "story.year"},
                             {"w": " "}, {"src": lab(q, f, ka(c))}, {"word": "story.open.paren_close"}]})
    scale = float(q.defs.get(q.fmts["value"], {}).get("scale", 1))
    data = {"rows": rows, "name_kind": "place", "periods": [f"period:{q.table}:{y0}", f"period:{q.table}:{y1}"], "focus": foc, "scale": scale}
    if q.unit: data["unit"] = q.unit
    if node == "dumbbell_open" and len(focus) == 2:
        (c0, _), (c1, _) = focus
        v = lambda c, y: q.panel[c][y][0]
        if (v(c0, y0) - v(c1, y0)) * (v(c0, y1) - v(c1, y1)) > 0:   # one stays ahead of the other at both ends: the gap at each, said between their rows
            lab_ = {}
            for tag, y, kk in (("a", y0, ka), ("b", y1, kb)):
                hi, lo = (c0, c1) if v(c0, y) > v(c1, y) else (c1, c0)
                f[f"oo_gap_{tag}"] = {"op": "minus", "a": kk(hi), "b": kk(lo), "fmt": q.change}
                src, unit = open_change(q, f, f"oo_gap_{tag}")
                lab_[tag] = (src, [{"word": "story.open.gap_tag"}, {"src": src}, *unit])
            data["gap"] = {"codes": [c0, c1], "a": lab_["a"][0], "b": lab_["b"][0], "label_a": lab_["a"][1], "label_b": lab_["b"][1]}
    return f, data


def wording_segs(text):
    """A section's wording string ({key}, {key.t}, {name.code} slots in words) as a leaf's segments (the inverse of wording: findings.segs's shapes)."""
    out = []
    for part in re.split(r"(\{[A-Za-z0-9_.]+\})", text):
        if not part: continue
        m = re.fullmatch(r"\{([A-Za-z0-9_.]+)\}", part)
        if not m: out.append({"w": part})
        elif m[1].startswith("name."): out.append({"name": m[1][5:]})
        elif m[1].endswith(".t"): out += [{"src": f"fact:{m[1][:-2]}.t.y"}, {"word": "story.year"}]
        else: out.append({"src": f"fact:{m[1]}"})
    return out


def opening_pick(r, composed, sub):
    """Replaces the lead section's chart by the opening node where the thesis and the data's shape fit one (opening_shape) and
    the page is the single column whose lead section's chart is a lead chart (OPEN_REPLACES); anything else is left as it was."""
    secs = composed.get("sections") or []
    if (composed.get("style") or {}).get("story_layout", {}).get("layout") != "column" or not secs: return
    sec = secs[0]
    if sec.get("layer") not in OPEN_REPLACES or not isinstance(sec.get("picture"), dict): return
    if r.get("parts") is not None: return   # a composition of parts: its "members" are the parts (a fuel group), no places for the opening nodes' name rows (q3 12-04)
    try:
        q = Req(r)
        names = list(dict.fromkeys(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", str(composed.get("title") or ""))))
        took = ((composed.get("arc") or {}).get("findings") or {}).get("took")
        shape, _ = opening_shape(q, names, opening_thesis(took))
        if shape is None and took in (SCENE.get("opening_level_too") or []): shape, _ = opening_level_shape(q, names)   # a ranking thesis whose change shape fits none: its latest period
        if shape is None: return
        node, y0, y1, focus = shape
        if any(s_.get("layer") == {"tier_map_open": "member_map", "ladder_open": "rankbar"}.get(node) for s_ in secs[1:]): return   # the page draws that picture again below
        facts, data = opening_data(q, node, y0, y1, focus)
    except Refused:
        return
    for k, v in facts.items():
        if k in composed["facts"] and composed["facts"][k] != v: return
    composed["facts"].update(facts)
    old = sec["layer"]
    sec["layer"] = node
    sec.pop("setpiece", None)   # the opening node stands in the set-piece's place (only a member_map or sankey section may be one)
    composed["leaves"][node] = data
    # the section's reading line stands in the opener's legend (its data "how", wbkit.reading_line), as the rank bar's and the map's do: the page prints no p.how under it
    # (12-04) not the two-period nodes: they say their own order and key in a caption of their own, and the rank bar's line (a "coloured by bin" line) reads another chart (q5: two order lines stacked)
    if node in ("tier_map_open", "ladder_open"):
        if isinstance(sec.get("text"), str) and sec["text"]: data["how"] = wording_segs(sec["text"])
    else:
        sec.pop("text", None)   # and the page prints no line of the replaced chart's under it
    if not any(s_["layer"] == old for s_ in secs):
        composed["leaves"].pop(old, None); (composed.get("style") or {}).pop(old, None)
    # no mark on the subject: the picture child refuses a key it does not read (illus_hero lead_scene KEYS); the section's layer and the leaf data say the choice


# ---------------------------------------------------------------- the band's section
# A band between two sections (the lead picture's subject.band_after) belongs to the section right after it and draws that section's motif
# (11-29: the reference pages' pictures each sit on one dated section or one listed item, with a line saying what they show; ours drew one
# landscape of the opening's unit, tied to no section). The opening's child holds the motif table (illus_hero node.json etch_renderer
# band_motifs: a part, a fuel or a use code -> a shape); the page builder only says what each section names: band_names, one list a section
# in page order, the codes its title prints ({name.<code>}, in order), and band_data, one list a section too, the categories its own chart
# draws in the chart's order (its parts, its rows, a flow's ends: the leaf's order, largest first where the chart ranks them), for a section
# whose title names no code with a shape. Nothing here picks a shape or a chart type.
NAME_SLOT = re.compile(r"\{name\.([A-Za-z0-9_]+)\}")


def title_names(sec):
    """The codes a section's title names ({name.<code>} slots), in order, each once."""
    t = sec.get("title")
    return list(dict.fromkeys(NAME_SLOT.findall(t if isinstance(t, str) else json.dumps(t, ensure_ascii=False) if t is not None else "")))


def data_codes(data):
    """The category codes a section's leaf data draws, in the chart's order, each once: its parts (a whole's or a bar's segments), the codes
    of its CHART_LISTS entries (rows, cells, items, panels, series) and a flow's targets then its sources; the whole's row (ref) left out."""
    if not isinstance(data, dict): return []
    ref = data.get("ref"); ref = ref.get("code") if isinstance(ref, dict) else ref
    out = [c for c in (data.get("parts") if isinstance(data.get("parts"), list) else []) if isinstance(c, str)]
    out += [r["code"] for k in CHART_LISTS for r in (data.get(k) if isinstance(data.get(k), list) else []) if isinstance(r, dict) and isinstance(r.get("code"), str)]
    flows = [r for r in (data.get("flows") if isinstance(data.get("flows"), list) else []) if isinstance(r, dict)]
    out += [r[k] for k in ("target", "source") for r in flows if isinstance(r.get(k), str)]
    return [c for c in dict.fromkeys(out) if c and c != ref]


def band_names(composed):
    """The composed page with its band's subject told each section's names (band_names) and the categories its chart draws (band_data), where
    a section's picture asks a band."""
    secs = composed.get("sections") or []
    leaves = composed.get("leaves") or {}
    accent = PAL.tokens(PAL.name_of(composed))["accent"] if secs else None   # the pictures are drawn in the page's colour set (the layer is never rewritten after it is drawn)
    for s in secs:
        sub = (s.get("picture") or {}).get("subject") if isinstance(s.get("picture"), dict) else None
        if isinstance(sub, dict) and accent:
            s["picture"] = {**s["picture"], "subject": {**sub, "accent": accent}}
            sub = s["picture"]["subject"]
        if isinstance(sub, dict) and "band_after" in sub:
            s["picture"] = {**s["picture"], "subject": {**sub, "band_names": [title_names(x) for x in secs],
                                                        "band_data": [data_codes(leaves.get(x.get("layer"))) for x in secs]}}
    return composed


# ---------------------------------------------------------------- the same members drawn twice
# A reference page never draws one chart's members again in full: each chart shows another set or another measure (11-29, counted on
# the SCMP pages: 0 repeats; ours drew q1's 27 members as rank bars and again as change dots, q4's 8 likewise). The reading: for each
# chart in page order, its overlap with the earlier chart it shares most members with, |A & B| / max(|A|, |B|): the share of the larger
# chart's members the other draws too, the smaller of the two coverages (1 where both draw one set; a zoom of 10 of an earlier 27 is 0.37,
# where |A & B| / |A| of the later alone would read 1 for any subset). A chart at REPEAT_LINE or over repeats an earlier one; its leaf
# data says so ("repeat": why, no digit), which the page carries on its section (story.py data-repeat) for the run's readings.
REPEAT_LINE = 0.8
CHART_LISTS = ("rows", "cells", "items", "panels", "series")   # the leaf data's lists of one entry a member, each with its "code"
# A later change chart over the members an earlier chart drew draws the two ends of its change order instead (zoom_movers): ZOOM_END a
# side, the rows a winners/losers column shows (ROWS_MAX, the news "five up, five down"), at most a quarter of the members a side so the
# zoom is half the set at most (overlap 0.5 or less), and DOTS_MIN rows at least, the change picture's own floor. A set of fewer
# than 4 * DOTS_MIN / 2 members (12) has no such zoom (3 + 3 of 8 is three quarters of the set again, 2 + 2 under the picture's floor): its dots stay whole
# and are read as a repeat "small" (they answer another question, who moved, ordered by the change: the rank orders one year's levels).
ZOOM_END = ROWS_MAX


def chart_members(data, members=None):
    """The members a chart's leaf data draws: the codes of its CHART_LISTS entries (its rows, cells, items, panels or series) and of a
    sankey's flows (both sides), the whole's row (data "ref") left out, only codes of `members` where it is given."""
    if not isinstance(data, dict): return set()
    ref = data.get("ref"); ref = ref.get("code") if isinstance(ref, dict) else ref
    out = {r["code"] for k in CHART_LISTS for r in (data.get(k) if isinstance(data.get(k), list) else []) if isinstance(r, dict) and isinstance(r.get("code"), str)}
    # a sankey's flows (the set-piece, parts_story flow_sankey): each node a code it draws, both sides
    out |= {r[k] for r in (data.get("flows") if isinstance(data.get("flows"), list) else []) if isinstance(r, dict) for k in ("source", "target") if isinstance(r.get(k), str)}
    out.discard(ref)
    return out & set(members) if members is not None else out


def overlap(a, b):
    """|a & b| / max(|a|, |b|) of two member sets (0 where either is empty)."""
    return len(a & b) / max(len(a), len(b)) if a and b else 0.0


def zoom_ends(n):
    """Members a side a zoomed change picture of n members draws (the two ends of its change order), or 0 where no zoom is half the set
    at most with DOTS_MIN rows at least (fewer than 12 members)."""
    k = min(ZOOM_END, n // 4)
    return k if 2 * k >= DOTS_MIN else 0


def repeat_readings(page, members=None):
    """[{id, layer, members, overlap, with}] of the page's charts in section order (a section whose leaf data draws members:
    chart_members): how many members it draws and its largest overlap with an earlier chart (`with` that chart's section id, None for
    the first). A chart whose overlap is REPEAT_LINE or more draws again what an earlier one drew."""
    out, seen = [], []
    for s_ in page.get("sections") or []:
        ms = chart_members((page.get("leaves") or {}).get(s_.get("layer")), members)
        if not ms: continue
        best = max(((overlap(ms, e), sid) for sid, e in seen), default=(0.0, None), key=lambda x: x[0])
        out.append({"id": s_["id"], "layer": s_["layer"], "members": len(ms), "overlap": round(best[0], 3), "with": best[1]})
        seen.append((s_["id"], ms))
    return out


def page_members(r):
    """The request's members (its main table's places, the whole left out) and the field layer 1 gives beside them (request "field": the
    places the skeleton's whole sections draw), or None for a composition of parts (parts_story)."""
    m = r.get("main") or {}
    if r.get("parts") is not None or not m.get("table"): return None
    fd = r.get("field") if isinstance(r.get("field"), dict) else {}
    return (set(m.get("members") or codes_of(r.get("rows") or [], m["table"], m.get("by"), m.get("filter"))) | set(fd.get("members") or [])) - {m.get("whole")}


def mark_repeats(page, members):
    """The page with each repeating chart's leaf data marked "repeat": "small" for change dots too few to zoom (zoom_ends 0), else
    "whole"; unchanged where no chart repeats (or members is None)."""
    if members is None: return page
    hits = {x["layer"]: ("small" if x["layer"] == "change_dots" and not zoom_ends(x["members"]) else "whole")
            for x in repeat_readings(page, members) if x["overlap"] >= REPEAT_LINE}
    if not hits: return page
    return {**page, "leaves": {k: ({**v, "repeat": hits[k]} if k in hits else v) for k, v in page["leaves"].items()}}


def zoom_movers(q, earlier, subject=None):
    """The movers finding for a page whose earlier charts draw the member sets `earlier`: as it stands where it overlaps none of them at
    REPEAT_LINE or more or the members are too few to zoom (zoom_ends), else drawing the zoom_ends(n) largest rises and largest falls (the
    two ends of its change order) and the page's subject between them where it is neither (its omit line names it)."""
    mv = angle_movers(q)[0]
    if mv is None: return None
    ms = chart_members(mv["data"], set(q.panel))
    k = zoom_ends(len(ms))
    if not k or max((overlap(ms, e) for e in earlier), default=0.0) < REPEAT_LINE: return mv
    was = q.dots_max, q.dots_keep
    q.dots_max, q.dots_keep = 2 * k, ((subject,) if subject in q.panel else ())
    try: return angle_movers(q)[0]
    finally: q.dots_max, q.dots_keep = was


# A multiple that rounds to a whole number at its format's places prints as one ("24 times", not "24.0 times"; "1.4 times" keeps its place):
# layer 1 prints a fact at its format's places (next_facts fixed) and drops them only for a group whose numbers are exactly whole
# (width_parts), so a ratio of 24.03 printed 24.0. Its declaration takes instead a format of the request's fmt_defs with the same
# scale and suffix and no places (layer 1's story formats hold one: next_run story_input); layer 1 still works the number out from
# the rows and prints the ledger entry the page shows, only at fewer places. A multiple whose value is not worked out here (an op
# value_of does not know) or that rounds to no whole number keeps the request's format.
FACT_KEYS = {"table", "filter", "time", "fmt", "group", "leaf_group", "axis"}   # a plain value's query: nothing more (not_eu, each, ...)


def value_of(facts, rows, key, seen=()):
    """The value of fact `key` as next_facts works it out, for the ops whose sum is plain: value (the rows of its table, filter and
    time summed; a list filter any of its codes), mean (the rows whose time starts with `within`, averaged) and share, times, change,
    minus, plus of two facts; None for any other op or query, a missing row, a division by 0 or a loop."""
    q = facts.get(key)
    if not isinstance(q, dict) or key in seen: return None
    op = q.get("op", "value")
    if op in ("value", "mean"):
        if set(q) - FACT_KEYS - ({"op", "within"} if op == "mean" else {"op"}) or not isinstance(q.get("table"), str): return None
        filt = q.get("filter") or {}
        if not isinstance(filt, dict): return None
        want = {d: ([c] if isinstance(c, str) else c) for d, c in filt.items()}
        if not all(isinstance(c, list) for c in want.values()): return None
        at_time = (lambda t: t == str(q.get("time"))) if op == "value" else (lambda t: isinstance(q.get("within"), str) and t.startswith(q["within"]))
        at = [number(r.get("value")) for r in rows if r.get("table") == q["table"] and at_time(str(r.get("time")))
              and all((r.get("dims") or {}).get(d) in c for d, c in want.items())]
        if not at or None in at: return None
        return sum(at) if op == "value" else sum(at) / len(at)
    if op in ("share", "times", "change", "minus", "plus"):
        a, b = (value_of(facts, rows, q.get(s), (*seen, key)) if isinstance(q.get(s), str) else None for s in ("a", "b"))
        if a is None or b is None or (b == 0 and op in ("share", "times", "change")): return None
        return {"share": lambda: a / b, "times": lambda: a / b, "change": lambda: a / b - 1, "minus": lambda: a - b, "plus": lambda: a + b}[op]()
    return None


def whole_fmt(defs, fmt):
    """The name of a format of `defs` that prints as `fmt` does (its scale and suffix) at no places, the first by name; None when `fmt`
    has none to drop or `defs` holds no such format."""
    d = defs.get(fmt)
    if not isinstance(d, dict) or int(d.get("dec", 0)) == 0: return None
    same = lambda e: isinstance(e, dict) and int(e.get("dec", 0)) == 0 and float(e.get("scale", 1)) == float(d.get("scale", 1)) \
        and (e.get("suffix") or "") == (d.get("suffix") or "")
    return next((n for n in sorted(defs) if n != fmt and same(defs[n])), None)


def whole_times(r, page):
    """`page` with each multiple (op times in the request's times format) whose value rounds to a whole number at that format's places
    declared in the whole format (whole_fmt); every other fact as it was."""
    defs = {**(r.get("fmt_defs") or {}), **(r.get("chain_fmts") or {})}
    tf = (r.get("fmts") or {}).get("times")
    whole = whole_fmt(defs, tf)
    if not whole: return page
    d, facts, rows = defs[tf], page["facts"], r.get("rows") or []
    out = {}
    for k, q in facts.items():
        if isinstance(q, dict) and q.get("op") == "times" and q.get("fmt") == tf:
            v = value_of(facts, rows, k)
            if v is not None and math.isfinite(v):
                x = round(v * float(d.get("scale", 1)), int(d.get("dec", 0)))
                if x == round(x): q = {**q, "fmt": whole}
        out[k] = q
    return {**page, "facts": out}


# A display group is the numbers a reader reads side by side: the ones one sentence prints (a headline, a dek, a section's words, the
# closing line, a leaf's notes) and the ones one leaf prints (a picture with its labels, the claims, the big numbers), joined where one
# number stands in two of them on the same side (two keys declared alike are one number: the header's highest and the pair's), one
# format a group. The words and the pictures are two sides (next_facts GROUP_SIDES): a number in a sentence is never held to the width
# of a picture's numbers, so a fact both print has a group on each ("group" in the words, "leaf_group" in the pictures). Layer 1 prints
# a group at one width (next_facts width_parts: no places when every number of it is whole, else each format's own; a large-number unit
# when the group may take one): never 1,290,450 beside 1,290,450.3. A group of the words whose numbers stand in no leaf at all is
# printed by the words alone, each number with its unit beside it, so it may take a large-number unit ("big"); a leaf prints bare
# numbers under a unit written apart, which a large unit would make wrong, so no group of the pictures is big.
UNSCALED = ("pct", "n", "x")   # formats layer 1 prints with no scale (next_facts text): no width of their own
PLACEHOLDER = re.compile(r"\{([a-z0-9_]+)(?:\.n)?\}")
NOT_THE_NUMBER = re.compile(r"\.(?:t|t\.[ymh]|tick[0-9]+)$")   # a fact's period or an axis tick: an entry, but not the fact's number
SIDES = (("group", "g"), ("leaf_group", "p"))   # next_facts GROUP_SIDES: the words' field, then the pictures'; each with its ids' letter
LEAF_NOTES = "notes"   # a leaf's notes (the story's, story.notes_html prints them as words: FX.said)
BIG_NUMBERS = "bignums"   # the header's big numbers ({"fact": key} items, column.cl_bignums prints each as a {key} placeholder: words)


def data_row(facts, key):
    """The one data row the fact `key` reads, as (table, time, ((dimension, code), ...)) sorted by dimension, or None when it reads
    no single row: its query (a family's member's is its family's at its code on the family's `each` dimension, as next_facts
    adds_up's query) is a single value (op none or "value", no "each", no "not_eu") at one time with every filtered dimension at one
    code. Two keys with one row print one number (next_ledger check_units_bound reads them alike)."""
    q = facts.get(key)
    if not isinstance(q, dict):
        fam, _, code = key.rpartition(".")
        f = facts.get(fam) if fam else None
        if not isinstance(f, dict) or not isinstance(f.get("each"), str): return None
        q = {**{k: v for k, v in f.items() if k != "each"}, "filter": {**(f.get("filter") or {}), f["each"]: code}}
    if q.get("op") not in (None, "value") or q.get("each") is not None or q.get("not_eu") is not None: return None
    table, time, filt = q.get("table"), q.get("time"), q.get("filter") or {}
    if not isinstance(table, str) or not isinstance(time, str) or not isinstance(filt, dict): return None
    one = {}
    for dim, codes in filt.items():
        c = codes[0] if isinstance(codes, list) and len(codes) == 1 else codes
        if not isinstance(c, str): return None
        one[dim] = c
    return table, time, tuple(sorted(one.items()))


def with_groups(page, defs=None):
    """`page` with each fact it prints in a scaled format given its display group on each side it prints on ("group": {"id", "big"} for
    the words, "leaf_group" for the pictures) on its declaration (a family's member on its family's). A group of the words is big (may
    take the ten-thousand or hundred-million unit) only when no leaf prints any of its facts, and no other group (a picture's, or another of the words) prints a fact
    reading a data row one of its facts reads (data_row): one data row prints one way on a page (next_ledger check_units_bound); and
    (12-06, legend census 2d) no other group on either side prints a number in its unit (`defs`, the request's formats: a format's suffix
    with its spaces dropped): one unit, one magnitude a page (q3: 4,397 GWh beside the total in the ten-thousand unit; q6: 294,385 people
    beside 58.7 ten-thousand people)."""
    facts = page["facts"]
    defs = defs or {}

    def unit_of(fmt):
        sx = (defs.get(fmt) or {}).get("suffix") if isinstance(defs.get(fmt), dict) else None
        return re.sub(r"\s+", "", sx) if isinstance(sx, str) and sx.strip() else None

    def declared(key):
        if key in facts: return key
        fam = key.rsplit(".", 1)[0] if "." in key else None
        return fam if fam in facts and isinstance(facts[fam], dict) and facts[fam].get("each") else None

    def keys(x, words, srcs):
        """The keys `x` prints: in placeholders (filled as words) into `words`, as ledger srcs (a leaf's entries) into `srcs`."""
        if isinstance(x, str):
            words.update(m[1] for m in PLACEHOLDER.finditer(x))
            if x.startswith("fact:") and not NOT_THE_NUMBER.search(x):
                k = x[len("fact:"):]
                srcs.add(k[:-2] if k.endswith((".n", ".r")) else k)
        elif isinstance(x, dict):
            for v in x.values(): keys(v, words, srcs)
        elif isinstance(x, list):
            for v in x: keys(v, words, srcs)
        return words, srcs

    def scaled(key):
        d = declared(key)
        fmt = facts[d].get("fmt") if d and isinstance(facts[d], dict) else None
        return (d, fmt) if isinstance(fmt, str) and fmt not in UNSCALED else None

    def decls(got): return {x[0] for x in map(scaled, got) if x}

    said, drawn, in_leaf = [], [], set()   # the words' sets, the pictures' sets, every fact any leaf prints
    leaf_keys = set()   # the keys any leaf prints, as printed (a family's member, not its family)
    for k in ("title", "dek", "end"):
        w, d = keys(page.get(k), set(), set())
        said.append(w); drawn.append(d)
    for s_ in page.get("sections") or []:
        w, d = keys({k: v for k, v in s_.items() if k not in ("id", "layer")}, set(), set())
        said.append(w); drawn.append(d)
    for leaf in (page.get("leaves") or {}).values():
        notes = leaf.get(LEAF_NOTES) if isinstance(leaf, dict) else None
        rest = {k: v for k, v in leaf.items() if k != LEAF_NOTES} if isinstance(notes, list) else leaf
        w, d = keys(rest, set(), set())
        nw, nd = keys(notes or [], set(), set())
        bw = {it["fact"] for it in (leaf.get(BIG_NUMBERS) if isinstance(leaf, dict) else None) or []
              if isinstance(it, dict) and isinstance(it.get("fact"), str)}
        said += [w, nw | nd, bw]; drawn.append(d)
        in_leaf |= decls(w | d | nw | nd | bw)
        leaf_keys |= w | d | nw | nd | bw
    for d in drawn: in_leaf |= decls(d); leaf_keys |= d
    leaf_rows = set(filter(None, (data_row(facts, k) for k in leaf_keys)))
    # the keys the words print, by their declaration: a family stands for its members the words print, each read at its own row
    words_keys = {}
    for got in said:
        for k in got:
            if scaled(k): words_keys.setdefault(scaled(k)[0], set()).add(k)
    def rows_of(ds): return set(filter(None, (data_row(facts, k) for d in ds for k in words_keys.get(d, ()))))
    out, side_groups = {}, []
    for (field, letter), sets in zip(SIDES, (said, drawn)):
        up = {}

        def root(k):
            while up[k] != k: k = up[k]
            return k
        alike = {}   # two keys printed on this side declared alike print one number: one group
        for d in sorted({x for got in sets for x in decls(got)}):
            alike.setdefault(json.dumps({k: v for k, v in facts[d].items() if k not in dict(SIDES)}, sort_keys=True, default=str), []).append(d)
        for got in sets + [set(ds) for ds in alike.values() if len(ds) > 1]:
            by_fmt = {}
            for d, fmt in filter(None, map(scaled, sorted(got))):
                up.setdefault(d, d)
                by_fmt.setdefault(fmt, []).append(d)
            for ds in by_fmt.values():
                for d in ds[1:]: up[root(d)] = root(ds[0])
        comps = {}
        for k in sorted(up): comps.setdefault(root(k), []).append(k)
        groups = sorted(comps.values())
        # a data row printed by two groups (a picture's and this one, or two of the words) prints raw in both: one row, one way
        rows = [rows_of(ks) for ks in groups]
        shared = leaf_rows | {r for i, rs in enumerate(rows) for j, other in enumerate(rows) if i != j for r in rs & other}
        side_groups.append((field, groups))
        for i, ks in enumerate(groups, 1):
            for k in ks: out.setdefault(k, {})[field] = {"id": f"{letter}{i}", "big": field == SIDES[0][0] and not any(m in in_leaf for m in ks)
                                                                       and not rows[i - 1] & shared}
    # one unit, one magnitude a page: a words group may take a large unit only as the one group of the page printing its unit
    units = lambda ks: {u for u in (unit_of(facts[k].get("fmt")) for k in ks) if u}
    every = [(field, i, units(ks)) for field, groups in side_groups for i, ks in enumerate(groups)]
    for field, groups in side_groups:
        if field != SIDES[0][0]: continue
        for i, ks in enumerate(groups):
            mine = units(ks)
            if mine and any(u & mine for f2, j, u in every if (f2, j) != (field, i)):
                for k in ks: out[k][field] = {**out[k][field], "big": False}
    return {**page, "facts": {k: ({**v, **out[k]} if k in out else v) for k, v in facts.items()}}


def _compose(r):
    if r.get("parts") is not None:   # a composition's single column, told by the data's shape (parts_story.compose)
        import parts_story
        cands = {c["id"] for c in parts_refused(parts_story.candidates, r)[1]}
        picks = r.get("picks")
        if not isinstance(picks, list) or not 1 <= len(picks) <= 4 or len(set(picks)) != len(picks) or not set(picks) <= cands:
            raise Refused(f"findings: {picks!r} picks; one to four different candidates of this request")
        return parts_refused(parts_story.compose, r)
    q, cands, _ = candidates(r)
    picks = r.get("picks")
    if cands and cands[0].get("skeleton"):   # a skeleton page: its sections, all of them, in the skeleton's order
        if picks != [c["id"] for c in cands]: raise Refused(f"findings: {picks!r} picks; the skeleton's sections are {[c['id'] for c in cands]!r}, in that order")
        return compose_skeleton(q, cands)
    by_id = {c["id"]: c for c in cands}
    if not isinstance(picks, list) or not 2 <= len(picks) <= 4:
        raise Refused(f"findings: {picks!r} picks; two to four make a story")
    if len(set(picks)) != len(picks): raise Refused("findings: a finding is picked twice")
    for p in picks:
        if p not in by_id: raise Refused(f"findings: {p!r} is not a candidate of this request")
    order = column_order(q, by_id)
    if order: return compose_column(q, by_id, order)
    by_id = trim_cells(by_id, picks)   # before the leaves are placed: the grid draws the members the page names, then the ends (SM_DRAW)
    cands = [by_id[c["id"]] for c in cands]
    arc, picks, arc_why = plan_arc(picks, cands)
    picks, placed, twice = place_leaves(picks, by_id, cands)
    if twice: arc_why = "; ".join(w for w in (twice, arc_why) if w)
    chosen = [by_id[p] for p in picks]
    facts, leaves, sections = {}, {}, []
    for c in chosen:
        for k, v in c["facts"].items():
            if k in facts and facts[k] != v:
                raise Refused(f"findings: the fact {k} is declared two ways by two findings")
            facts[k] = v
    style = {}
    told = set()   # the notes an earlier section printed: a later note that says the same again goes
    def says(n):
        """A note as what it says: its number and every entry in its words by the fact each is declared as (two facts declared alike are one
        value), its literal words as they are; two notes of two sections with one `says` are the same note."""
        def val(key, depth=0):   # a fact by what it computes: its operands replaced by theirs, down to the rows
            d = facts.get(key)
            if not isinstance(d, dict) or depth > 8: return d if d is not None else key
            return {k: (val(v, depth + 1) if k in ("a", "b") and isinstance(v, str) and v in facts else v) for k, v in d.items()}
        decl = lambda src: json.dumps(val(re.sub(r"\.[a-z.]+$", "", src[len("fact:"):])), sort_keys=True, default=str) if src.startswith("fact:") else src
        return (decl(n["num"]), tuple(decl(x["src"]) if "src" in x else x.get("w", json.dumps(x, sort_keys=True)) for x in n["text"]))
    def fresh(anns):
        keep = [n for n in anns or [] if says(n) not in told]
        told.update(says(n) for n in keep)
        return keep
    for c in chosen:   # each pick's own leaf (its main part, or its fallback), in the page's order; the extra parts follow every pick's own
        main, extra = placed[c["id"]]
        # the lead's section is headed by its claim's number: a note of that number would only say it again, so it goes
        anns = [n for n in (main.get("anns") or []) if c is not chosen[0] or n["num"] != c["claim"]["num"]]
        if c is not chosen[0]: anns = unsaid(anns, c["title"], c["text"])   # a later finding's section prints its title and text
        anns = fresh(anns)
        leaves[main["layer"]] = {**main["data"], "notes": anns} if anns else main["data"]  # the notes are the story's (story.py reads them; the leaf ignores them)
        for m in [main, *extra]:
            for leaf, kv in (m.get("style") or {}).items(): style[leaf] = {**style.get(leaf, {}), **kv}
    for c in chosen:
        for m in placed[c["id"]][1]:
            ann = fresh(unsaid(m.get("anns"), m["title"], m["text"]))
            leaves[m["layer"]] = {**m["data"], "notes": ann} if ann else m["data"]
    first = chosen[0]
    # a strip of more than LABEL_ALL_MAX points names only the members the lead finding is about (its "about"), the rest unlabelled:
    # any leaf whose knobs take a lead set (the strip's lead_set) and whose rows are that many
    for leaf, d in list(leaves.items()):
        if "lead_set" in style.get(leaf, {}) and len(d.get("rows") or []) > LABEL_ALL_MAX:
            leaves[leaf] = {**d, "lead": spaced(q, d["rows"], first.get("about") or [])}
            style[leaf] = {**style[leaf], "lead_set": "given", "levels": 8}   # the named ones may stand close: every tier the knob allows
    # the page's headline is the lead finding's conclusion and its dek the lead's text, each printed once: the thesis block holds
    # the claims alone, and the lead's own section is headed by its claim (the words, then its number) with no text of its own
    def times(num):   # a claim's number that is a ratio printed with no unit of its own: the times word goes after it
        d = facts.get(num[len("fact:"):]) if num.startswith("fact:") else None
        return isinstance(d, dict) and d.get("op") == "times" and not (q.defs.get(d.get("fmt"), {}).get("suffix") or "").strip()
    def words_unit(num):   # the unit after a claim's number when it is words (no ratio, no percent sign, no digit), else ""
        d = facts.get(num[len("fact:"):]) if num.startswith("fact:") and "." not in num[len("fact:"):] else None
        u = (q.defs.get(d.get("fmt"), {}).get("suffix") or "").strip() if isinstance(d, dict) else ""
        return "" if u in ("", "%") or any(ch.isdigit() for ch in u) else u
    units = {words_unit(c["claim"]["num"]) for c in chosen} - {""}
    one = units.pop() if len(units) == 1 else None
    def claim(num, head):   # a number whose unit is words prints alone: its unit once over the claims (one unit), else in brackets after its lead
        u = words_unit(num)
        if not u: return {"num": num, "head": head}
        return {"num": f"{num}.n", "head": head if one else head + [{"w": WD.WORDS["paren"].replace("{v}", u)}]}
    leaves[THESIS] = {"claims": [{**claim(c["claim"]["num"], segs(c["claim"]["head"])), "section": segs(c["kicker"]),
                                  **({"num_unit": ST("story.times")} if times(c["claim"]["num"]) else {})} for c in chosen],
                      **({"unit_line": [{"w": WD.WORDS["unit.line"].replace("{v}", one)}]} if one else {})}
    # the opening numbers follow the lead: its own three (its facts), else the page's header by the arc
    big = (({}, first["big"]) if first.get("big") and len(first["big"]) == 3 else header(q, arc if arc != "happened" or "chain" in picks else None))
    lean = short_field(q) or named_field(q)
    if lean: big = None   # (12-06) a short field's headline prints its two ends and each section its own number: no block of the same numbers, no claim bar
    if big:  # the header's three numbers, a row over the thesis
        for k, v in big[0].items():
            if k in facts and facts[k] != v: raise Refused(f"findings: the fact {k} is declared two ways by two findings")
            facts[k] = v
        leaves[BIG] = {"bignums": big[1]}
        sections.append({"id": "bignums", "layer": BIG})
    if not lean: sections.append({"id": "thesis", "layer": THESIS})
    for c in chosen:
        if c is first:
            claim_ = lead_claim(c)
            num = claim_["num"]
            if not num.startswith("fact:"): raise Refused(f"findings: the lead finding's claim number {num!r} is no fact")
            lead = [*claim_["head"], *([] if claim_.get("bare") else [("w", WD.WORDS["story.lead.join"])]), ("f", num[len("fact:"):])] + ([("w", WD.WORDS["story.times"])] if times(num) else [])
            # the lead's own rows, for the opening picture: the angle's own subject, and beside it a rate its claim reads off one member as a share of figures
            subject, prop = q.illus.get(c["id"]), illus_proportion(q, c)
            picture = {"subject": subject} if subject else {}
            if prop:   # and the line under that picture, when it is drawn as the share: the member, the claim's own fact, and a slot for the
                # measure's Chinese name, which the page fills from its kicker (the request's measure words may be the table's English title)
                cap = ST("story.opening.proportion", c=[v for kind, v in c["claim"]["head"] if kind == "n"][0], share=num[len("fact:"):], m=MEASURE_SLOT)
                picture = {"subject": {**(subject or {}), "proportion": prop}, "caption": [{"slot": "measure"} if g == {"w": MEASURE_SLOT} else g for g in cap]}
            sections.append({"id": c["id"], "layer": placed[c["id"]][0]["layer"], "kicker": wording(c["kicker"]), "title": wording(lead),
                             **({"picture": picture} if picture else {})})
        else:
            sections.append({"id": c["id"], "layer": placed[c["id"]][0]["layer"], "kicker": wording(c["kicker"]), "title": wording(c["title"]),
                             "text": wording(c["text"])})
    # the extra parts after every pick's own section and before the outlook (path, need) the arc ends on, in the picks' order, so a
    # pick's own neighbour (a pair of pictures) stays beside it
    at = max([i + 1 for i, s_ in enumerate(sections) if s_["id"] in by_id and s_["id"] not in OUTLOOK] or [len(sections)])
    part_of = lambda c, m: {"id": f"{c['id']}_{m['layer']}", "layer": m["layer"], "kicker": wording(m["kicker"]), "title": wording(m["title"]), "text": wording(m["text"])}
    extra = [part_of(c, m) for c in chosen if not c.get("inline") for m in placed[c["id"]][1]]
    sections[at:at] = extra
    for c in chosen:   # (12-06) a finding whose part is "inline" (the long rank's strip: its bars say "see the strip below") has it right under its own section
        for j, m in enumerate(placed[c["id"]][1] if c.get("inline") else []):
            sections.insert(next(i for i, s_ in enumerate(sections) if s_["id"] == c["id"]) + 1 + j, part_of(c, m))
    items = [ST("story.notes.scenario")] if any("scenario" in c["notes"] for c in chosen) else []
    for c in chosen:   # a finding's own caveats (its basis, its split), each once, as many as the list holds beside the last line
        for r_ in c.get("risks", []):
            if r_ not in items and len(items) < 5: items.append(r_)
    last = max(chosen, key=lambda c: c["facts"][c["last"]]["time"])["last"]
    items.append(ST("story.notes.last", last=last))
    leaves[NOTES] = {"title": ST("story.notes.title"), "items": items}
    sections.append({"id": "notes", "layer": NOTES})
    if lean: style["story_layout"] = {**style.get("story_layout", {}), "text_share": SHORT_TEXT_SHARE}   # (12-06) a wider words column: a head of 40 px does not break "2023 / year" in three short lines
    return {"facts": facts, "sections": sections, "leaves": leaves, "style": style, "title": wording(first["title"]), "dek": wording(first["text"]),
            "end": closing(arc, facts, any(c["id"] in RANK_ANGLES for c in chosen), None), "arc": {"id": arc, "picks": picks, "why": arc_why}, **({"opening": False} if lean else {})}   # (12-06) a short field's page draws no opening picture (recipe page_short3 opening off): its declared layout says so


# ---------------------------------------------------------------- what may be a section (12-04: scripts/ontopic_meter.py counts the strays)
# A section is one finding. Where it may stand is judged by (1) the question's axis, from the shape of the table the page reads, (2) the page's thesis
# (the first section's finding), (3) what the page already says (one subject x measure once). No page wording and no number here: ids and codes only.
#   * a composition or flow page (parts of a whole, sources to uses) has no section of the whole's total over the years (trend) nor of the members'
#     total change (movers): the question is about the parts at one year, not about time, unless the thesis is that section's own;
#   * the members' simple average (the level of a member x year page) stands only where the thesis itself is about the average (no finding kind is);
#   * the same subject x measure at most once: the largest part or use an earlier section says is not said again by a later one;
#   * a later section shares the thesis's measure, or is one of the "why / who takes it over / how the gap changes" families (ROLE_FAMILIES); one that
#     is none of these is dropped, never rewritten.
ON_COMPOSITION, ON_MEMBER_YEAR = "composition", "member_year"
SECTION_FAMILY = {
    ON_COMPOSITION: {"places": "share", "level": "share", "flow": "share", "kinds": "amount", "trend": "total_time", "movers": "total_time"},
    ON_MEMBER_YEAR: {"rank": "level", "map": "level", "movers": "change", "members": "change", "steps": "rank_change", "shares": "share_change", "level": "average"},
}
ROLE_FAMILIES = {ON_COMPOSITION: {"share", "amount"}, ON_MEMBER_YEAR: {"level", "change", "rank_change", "share_change"}}
NEVER_FAMILIES = {ON_COMPOSITION: {"total_time"}, ON_MEMBER_YEAR: {"average"}}


def on_topic(shape, ids, lead_section, said=None):
    """(the section ids that stay, [(id, why)] dropped), `ids` the page's sections in page order, the first of them the thesis (never dropped);
    `lead_section`: the section holding the thesis finding, whose measure family the page's later sections are judged against (a family the shape never
    allows is kept only where the thesis holds it); `said` {section id: (subject code, measure)} for the sections that say a subject x measure (the
    largest part, the largest use). Where a later section says what an earlier one said, the one closer to the thesis (the first section) stays: the
    earlier one in page order, whichever of them holds the headline's finding."""
    fam = SECTION_FAMILY[shape]
    lead_f = fam.get(lead_section)
    out, dropped, seen = [], [], {}
    for i, sid in enumerate(ids):
        f = fam.get(sid)
        sig = (said or {}).get(sid)
        if i > 0:
            if sid != lead_section and f in NEVER_FAMILIES[shape] and f != lead_f: dropped.append((sid, f"off the question's axis: {f} on a {shape} page")); continue
            if sid != lead_section and f is not None and f not in ROLE_FAMILIES[shape] and f != lead_f: dropped.append((sid, f"shares neither the thesis's measure nor a role after it ({f})")); continue
            if sig and sig in seen: dropped.append((sid, f"says {sig[0]} x {sig[1]} again (first {seen[sig]})")); continue
        if sig: seen.setdefault(sig, sid)
        out.append(sid)
    return out, dropped


# ---------------------------------------------------------------- the single-column story

# A request of a few periods and no target tells one fixed story in a single column (story.py layout "column", the sample page's look): the
# members' mean (level), where the values lie (map, when the members have points that fill their frame: COLUMN_MAP_DENSITY), how far apart they are (rank), who moved (movers). The
# model's picks do not choose it: the data's shape does (a field of COLUMN_MEMBERS members at least, COLUMN_PERIODS_MIN shared periods or more,
# no target row, every one of the four findings standing); any other request keeps the arcs. No thesis, no big numbers, no notes, no
# extra parts: each section is a headline, a lead and one picture.
COLUMN_ORDER = ("level", "map", "rank", "movers", "members")
# (12-01, P2) the members' small multiples (angle_members: SM_MIN members at least sharing SM_YEARS periods in a row) stand after the
# movers where they stand: the dots keep the two ends of the change, the small multiples draw every period between them, one cell a
# member on one axis; with fewer shared periods the column is the four findings as before. With fewer than 12 members (no zoom of the
# dots, zoom_ends) the small multiples stand in the movers' place (column_order)
COLUMN_NEED = ("level", "rank", "movers")   # the map is left out where the members have no points or fill too little of it
COLUMN_MEMBERS = 8
COLUMN_PERIODS_MIN = 2   # shared periods, at least: however many there are, the story tells the first and the last (common_ends); the series is the arcs' (a target)
COLUMN_DOTS = 30           # members the column's change-dots picture draws (the sample draws all 27; the arcs keep DOTS_MAX)
# the column's dumbbell labels at the page's note size (story_layout note_size, 14 px) rather than the leaf's 12 px floor, a row 30 px apart
# (the sample's 22 px rows of 12 px labels read as a dense block on the real page), dots a little larger to match the labels, and a faint
# guide from each name to its row (a reader saw names detached from their dots where the values sit far right); the notes' column keeps
# its 240 px (a wider one leaves a narrow panel with long units no 200 px plot), so a note wraps a line more
# (dots of 6 px: a reviewer found the 5 px hollow and filled dots tiny); a row whose two values nearly meet is the end's dot inside a ring of two
# dot radii (change_dots ring_when_close at that radius: the start value always lies inside the ring)
COLUMN_DOTS_STYLE = {"size": 14, "row": 30, "dot_r": 6, "row_guides": "on"}
COLUMN_RING = 2 * COLUMN_DOTS_STYLE["dot_r"]
# The column's leaves print no footnote of their own: what a footnote said (a simple mean, not weighted; the classes' bounds are in the legend;
# the rows' order) is said once, in the section's one reading line under the chart (story.py p.how) or in the chart's legend
COLUMN_NO_FOOT = ("pair_bars", "member_map", "change_dots", "small_multiples")   # the small multiples: their lead says the cells share one axis
COLUMN_HOW = ("pair_bars", "member_map", "rankbar", "small_multiples")   # the column's leaves that print their section's reading line in their legend (data "how")
# The column's map section stands only where the members fill their map: members with a point per million km2 of the frame the map
# leaf draws (member_map's extent: the points' box with its margin, map_frame), at least this many. Measured on the real rows of the
# two standing shapes: q1, the EU's 27 members on a 15.2 million km2 frame, 1.77 per million km2 (the sample's map); q4, 8 large economies
# spread over a 184.4 million km2 world frame (a third of the globe), 0.043 (eight coloured countries on grey land, a section of
# nothing). The test shapes: the 27 test points 1.91, twelve world economies 0.036. The line lies between the two, a little under their
# geometric mean (0.28): a sparse frame leaves the map out and the rank keeps its own cut lines.
COLUMN_MAP_DENSITY = 0.25
COLUMN_MAP_TALL = 0.7      # the column map's tallest height as a share of its width (member_map max_h; compose_column)


# ---------------------------------------------------------------- the set-piece (11-29)
# A reference page gives one or two bespoke graphics a screen tall (SCMP: 820-1390 px); ours drew small standard charts. The single column
# (and the composition's, parts_story) gives one titled section the page's set-piece: its picture as wide as the page (story.COLUMN_OPEN)
# and at least SETPIECE_H tall, set inside its leaf's own knob ranges. It replaces a chart, never adds one: the program picks its form
# from the data's shape by this table (finding id -> the leaf the set-piece draws), the first standing finding of the page that has
# one taking the slot; where none stands (no points, a frame too sparse or too wide to reach the height, no flows) the page has no
# set-piece and is drawn as before (never a refusal). Its section stands right after the page's first section, which carries the opening
# picture and whose id names the opening's scene (layer 1 reads both off the first titled section).
#   map  (geography): the column's map of the rank's measure at the rank's year in place of the rank's bars, under the rank's headline and
#        analysis (the page's headline names the rank's ends: the map draws the first of them in the accent) and the map's own line (its
#        classes, its halves: column_so), the separate map section gone: one map, the members drawn once (the rank's bars and the map drew
#        the same members at one measure, overlap 1.0);
#   flow (one place's sources over its uses): parts_story.flow_sankey, the sankey in place of the uses' 100% bar.
SETPIECE = {"map": "member_map", "flow": "sankey"}
SETPIECE_W = 1140          # the set-piece's width: the page's (story.COLUMN_OPEN; a test holds the two equal)
SETPIECE_H = 700           # px at least: the map's land (its drawn height without the head and legend), the sankey's two columns
SETPIECE_MARGIN = 150      # member_map's call-out column (its margin knob's default, at most a fifth of the width), each side
SETPIECE_SANKEY_H = 720    # the sankey's two columns' height (its height knob, 240-900): SETPIECE_H and a step over it


def setpiece_map_h(q, members, tall):
    """The height the map leaf draws its land at as the set-piece (member_map's own scale: one scale for both axes, the width between its
    two call-out columns or the height cap `tall` of the width, whichever is smaller) over the points of `members` (map_frame's extent)."""
    pts = [q.points[c] for c in members if c in q.points]
    if not pts: return 0.0
    lon0, lat0, lon1, lat1, _ = map_frame(pts)
    kx = math.cos(math.radians((lat0 + lat1) / 2))
    mw = SETPIECE_W - 2 * min(SETPIECE_MARGIN, 0.2 * SETPIECE_W)
    return (lat1 - lat0) * min(mw / ((lon1 - lon0) * kx), tall * SETPIECE_W / (lat1 - lat0))


def column_setpiece(q, by_id, order):
    """The finding whose set-piece the single column draws ("map", SETPIECE), or None: the map where the column holds it and its land
    stands SETPIECE_H tall at the page's width (setpiece_map_h at COLUMN_MAP_TALL, inside member_map's max_h range)."""
    for fid in (a for a in order if a in SETPIECE and by_id[a]["layer"] == SETPIECE[a]):
        cells = [c["code"] for c in by_id[fid]["data"].get("cells") or []]
        if fid == "map" and "rank" in order and setpiece_map_h(q, cells, COLUMN_MAP_TALL) >= SETPIECE_H: return fid
    return None


def setpiece_readings(page):
    """The composed page's set-piece reading: the set-piece section's id and leaf (None, None where it has none)."""
    sp = next((s_ for s_ in page.get("sections") or [] if s_.get("setpiece")), None)
    return (sp["id"], sp["layer"]) if sp else (None, None)


def map_frame(pts):
    """(lon0, lat0, lon1, lat1, km2) of the frame the map leaf draws for these points (member_map's extent: the points' box padded by
    an eighth of its span, at least 4 degrees of longitude and 3 of latitude, at least 30 by 20 degrees, within the globe) and its
    area on the sphere (6371 km radius)."""
    lons, lats = [p[0] for p in pts], [p[1] for p in pts]
    px, py = max(4.0, 0.12 * (max(lons) - min(lons))), max(3.0, 0.12 * (max(lats) - min(lats)))
    lon0, lon1 = max(-180.0, min(lons) - px), min(180.0, max(lons) + px)
    lat0, lat1 = max(-85.0, min(lats) - py), min(85.0, max(lats) + py)
    if lon1 - lon0 < 30: mid = (lon0 + lon1) / 2; lon0, lon1 = mid - 15, mid + 15
    if lat1 - lat0 < 20: mid = (lat0 + lat1) / 2; lat0, lat1 = mid - 10, mid + 10
    lon1, lat1 = max(lon1, lon0 + 1), min(85.0, lat1)
    km2 = 6371.0 ** 2 * math.radians(lon1 - lon0) * (math.sin(math.radians(lat1)) - math.sin(math.radians(lat0)))
    return lon0, lat0, lon1, lat1, km2


def map_density(q):
    """The members with a point per million km2 of the map's frame (map_frame); 0 with no point."""
    pts = [q.points[c] for c in q.panel if c in q.points]
    return len(pts) / (map_frame(pts)[4] / 1e6) if pts else 0.0


def column_order(q, by_id):
    """The findings (ids, in COLUMN_ORDER) the single-column story tells for this request, or None when its shape is another's."""
    if q.goal() is not None or len(q.panel) < COLUMN_MEMBERS or len(q.panel) != len(q.members): return None
    years = set.intersection(*(set(s_) for s_ in q.panel.values()))
    if len(years) < COLUMN_PERIODS_MIN: return None
    if any(a not in by_id for a in COLUMN_NEED): return None
    sparse = map_density(q) < COLUMN_MAP_DENSITY   # a few members on a wide frame: no map section (COLUMN_MAP_DENSITY)
    out = [a for a in COLUMN_ORDER if a in by_id and not (a == "map" and sparse)]
    # (12-01, P2 b) a field too small to zoom its dots (zoom_ends 0, fewer than 12 members) would draw every member again as dots after the
    # rank: the members' small multiples take the movers' place (each member's whole path, the two ends among it), so the page repeats
    # one chart at most
    if "members" in out and not zoom_ends(len(q.panel)): out.remove("movers")
    return out


def column_opening(q, facts, by_id, y1, title=None):
    """(picture, count facts) of the opening picture the level finding draws, with its caption: the tally lights in the accent only the page
    headline's subject, the one thing red means on the page (11-28): where the member the page headline (the rank's title) names first is
    the highest or the lowest member alone, that one unit (rule top or bottom, k 1, in the accent's light tint), the caption saying each unit
    is a member, their count fact, and which member is marked; else the whole tally in ink (lit_tone ink: no unit lit, the class the units
    were lit by is no subject) and the caption only says each unit is a member and their count. picture is {} where the level finding draws
    none. `title`: the page headline's parts when it is not the rank's (page_findings), whose first name is then the subject."""
    sub = q.illus.get("level")
    if not sub: return {}, {}
    val = {m["code"]: m["value"] for m in sub["members"]}
    lead = next(iter(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", wording(title or by_id["rank"]["title"]))), None)
    vs = sorted(val.values())
    end = None if lead not in val else "top" if val[lead] == vs[-1] != vs[-2] else "bottom" if val[lead] == vs[0] != vs[1] else None
    more = {}
    if end:
        pic = {"subject": {**sub, "rule": {"op": end, "k": 1}, "declared": {"count": 1, "total": len(val)}, "lit_tone": "tint"}}
        x = opening_times(q, facts, by_id, lead, end, y1)
        if x: more[OPEN_K] = x
        cap = (ST("story.opening.tally_one_" + ("x" if end == "top" else "xlo"), all="cp_all", c=lead, k=OPEN_K) if x else
               ST("story.opening.tally_one", all="cp_all", c=lead))
    else:
        pic = {"subject": {**sub, "lit_tone": "ink"}}
        cap = ST("story.opening.tally_all", all="cp_all")
    pic["caption"] = cap
    return pic, more


OPEN_K = "cp_k"   # the opening caption's multiple (opening_times)
# A note's multiple that prints above this is not written (11-29: "3,750 times" is true but reads as noise, not as why the number
# matters); the note keeps its old words, or its share where it has one (opening_times, parts_story rest_note)
TIMES_CAP = 100


def capped(q, big, small, fmt=None):
    """Whether big over small prints at most TIMES_CAP in the times format (small above 0)."""
    return small > 0 and printed(q, big / small, fmt or q.fmts["times"]) <= TIMES_CAP


def rank_sides(q, rk):
    """The comparisons the column's rank line may make, in its order, each where it is a plain ratio: "hi", the highest member over the
    members' simple mean at the rank's year; "lo", the mean over the lowest (column_so)."""
    hi, lo = rk["about"]; ry = rk["shows"][0]["when"]
    at = {c: s_[ry][0] for c, s_ in q.panel.items()}; rm = sum(at.values()) / len(at)
    return [side for side, ok in (("hi", plain_times(q, at[hi], rm)), ("lo", plain_times(q, rm, at[lo]))) if ok]


def opening_times(q, facts, by_id, lead, end, y1):
    """The opening caption's comparison (11-29, a judge read "each unit is a member, 27 of them; the one marked is X" as saying what, not why):
    the marked member against the whole, a times fact of two facts the page already declares: the marked highest's value (the rank's value
    fact, the rank's year being the tally's) as a multiple of all the members' simple mean that year (the level's lv1), or that mean as a
    multiple of the marked lowest; only where it is a plain ratio. The opening is printed first, so the rank's line then takes its other
    comparison (column_so: the same rows are not compared twice on the page); where the rank's line has no other, the caption keeps its old
    words, as where the ratio does not stand. The fact's declaration, or None."""
    rk = by_id.get("rank") or {}
    k = f"r_{lead.lower()}"
    if not rk.get("about") or rk["shows"][0]["when"] != str(y1) or k not in facts or "lv1" not in facts: return None
    at = {c: s_[y1][0] for c, s_ in q.panel.items()}; m = sum(at.values()) / len(at)
    top = end == "top"
    big, small = (at[lead], m) if top else (m, at[lead])
    if not (plain_times(q, big, small) and capped(q, big, small)): return None
    side = "hi" if top else "lo"
    if lead == rk["about"][0 if top else 1] and not [x for x in rank_sides(q, rk) if x != side]: return None
    return {"op": "times", "a": k if top else "lv1", "b": "lv1" if top else k, "fmt": q.fmts["times"]}


def steady(q, x, fmt):
    """Whether x prints with at least two significant places in its format (ten of its last printed steps or more): a multiple set on a
    number that prints as 0.1 would read against the printed number as something else than the ledger's own ratio."""
    d = q.defs.get(fmt, {}); dec = int(d.get("dec", 0))
    return abs(round(x * float(d.get("scale", 1)), dec)) * 10 ** dec >= 10 - 1e-9


def plain_times(q, big, small):
    """Whether big over small is a multiple worth saying: small steady in the value format and above 0, the multiple printing above 1."""
    return small > 0 and big >= 0 and steady(q, small, q.change) and printed(q, big / small, q.fmts["times"]) > 1


def notes_used(data):
    """The fact keys each chart note of a section's leaf data prints (its end notes' head and text, its lines under the picture), one
    list a note: what the section's notes already compare (column_so leaves those comparisons out of the section's body)."""
    out = []
    for n in ([x for e in data.get("end_notes") or [] for x in ([*(e.get("head") or []), *(e.get("text") or [])],)] + list(data.get("lines") or [])
              + [e.get("head") or [] for e in data.get("change_notes") or []]):
        ks = [g["src"][len("fact:"):] for g in n if isinstance(g, dict) and str(g.get("src", "")).startswith("fact:")]
        ks = [k for k in ks if "." not in k]   # a year entry (k.t.y) says when, not what is compared
        if ks: out.append(sorted(set(ks)))
    return out


def basis(facts, keys):
    """The rows a set of facts stands on: each fact followed through its two operands (minus, plus, times, share) down to the facts
    read off rows (a value, a mean, a count, a position), each as its declaration without its format. Two comparisons on the same
    basis compare the same numbers, whatever their keys."""
    out = set()
    def go(k):
        d = facts.get(k)
        if not isinstance(d, dict): out.add(("?", k)); return
        refs = [d[x] for x in ("a", "b") if isinstance(d.get(x), str) and d[x] in facts]
        if d.get("op") in ("minus", "plus", "times", "share") and refs:
            for r in refs: go(r)
        else: out.add(json.dumps({x: v for x, v in d.items() if x not in ("fmt", "axis")}, sort_keys=True, ensure_ascii=False))
    for k in keys: go(k)
    return frozenset(out)


def times_said(facts, parts=None, keys=None):
    """The multiples a line prints (its {f:k} slots, or the fact keys given), each as ("times", the rows it stands on): two multiples
    on the same rows are the same comparison, whatever their keys (basis)."""
    ks = [v for kind, v in parts or [] if kind == "f"] + list(keys or [])
    return {("times", basis(facts, [k])) for k in ks if (facts.get(k) or {}).get("op") == "times"}


def catch_led(lead):
    """Whether the page's lead finding is the catch-up on the rank's section (12-05, 68 on q5): the h1 and the lead already say the chase and its gap, so
    the rank's section neither says them again (its headline is the riser's place, column_heads) nor talks of the two ends (no ends line, no ends sentence)."""
    return bool(lead) and lead.get("kind") == "catch_up" and lead.get("section") == "rank"


def column_so(q, by_id, order, facts, noted=None, opened=None, sp=None, lead=None):
    """{section id: template parts} of the column's "so what" notes: each section's one line that sets its number against another (a
    multiple, else the two numbers side by side), every number a ledger fact of the page (the facts it needs are added to `facts`), no
    word of a cause. level: the gap between the highest and the lowest member set against the mean's change; map: the top class's mean
    against the bottom class's (else the two ends); rank: the highest member against the members' simple mean (else the mean against the
    lowest); movers: the largest mover's change against the members' mean change, the same way (else the two side by side). A section
    whose numbers allow none of these has no note.
    A note then carries a second sentence where its fact stands (G1, 11-28: a finding and a comparison, as the reference pages' paragraphs),
    each a comparison whose number neither the first sentence nor the section's headline prints: level, the gap between the highest and
    the lowest member at the first period and how far it widened or narrowed since (a minus of the movers' value facts, a minus of the two
    gaps); map, the half of the members (east, west, north or south: halves) whose simple mean is higher, above the other half's by a minus
    of the two means, where the halves differ by SIDE_MIN of the range; rank, the end the note names against the member next to it (a minus
    of the rank's value facts, where no tie stands); movers, the far end of the change order and how far it moved (the dots' mv_do). Else
    the note keeps its one sentence. With the set-piece (sp "map": the rank's section draws the map) the rank's line is the map's, which
    reads the picture under it (its classes, its halves), and the rank's own is not made. Where the lead is the catch-up (catch_led) the rank's section
    has no line: the two ends' multiple, the classes' and the halves' are off the chase."""
    out = {}
    quiet = catch_led(lead)
    y0, y1 = common_ends(q)
    lv, rk = by_id["level"], by_id["rank"]
    # (11-28) a comparison a section's chart note already prints is not said again in its line: a note compares the numbers it prints
    # together and, inside it, each multiple or share it prints (notes_used; a comparison is its basis, the rows it stands on); the line
    # takes the next comparison none of the section's notes makes
    said = {sid: [basis(facts, ks) for ks in kss] + [basis(facts, [k]) for ks in kss for k in ks if (facts.get(k) or {}).get("op") in ("times", "share")]
            for sid, kss in (noted or {}).items()}
    # (11-29) the opening caption (printed before every section, opened: its fact keys) keeps the comparison it prints: no section line
    # after it says it again
    for sid in order:
        if opened and sid != "level": said.setdefault(sid, []).append(basis(facts, opened))
    fresh = lambda sid, keys, more=None: basis({**facts, **(more or {})}, keys) not in said.get(sid, [])
    up = lv["why"]["up"]
    m0 = sum(q.panel[c][y0][0] for c in q.panel) / len(q.panel); m1 = sum(q.panel[c][y1][0] for c in q.panel) / len(q.panel)
    d = abs(m1 - m0); way = "up" if up else "down"
    hi, lo = rk["about"]; ry = rk["shows"][0]["when"]
    key = lambda c: f"r_{c.lower()}"
    at = {c: s_[ry][0] for c, s_ in q.panel.items()}
    gap = at[hi] - at[lo]
    # level: the members' gap (col_gap, the rank's headline number) as a multiple of the mean's change, else the two side by side
    lv_new = fresh("level", ["col_gap", "lv_d"])
    if lv_new and plain_times(q, gap, d):
        facts["so_lv_k"] = {"op": "times", "a": "col_gap", "b": "lv_d", "fmt": q.fmts["times"]}
        out["level"] = T(f"story.column.so.level_x_{way}", y=key(hi), gap="col_gap", k="so_lv_k")
    elif lv_new and gap > d:
        out["level"] = T(f"story.column.so.level_vs_{way}", y=key(hi), gap="col_gap", d="lv_d")
    elif lv_new and plain_times(q, d, gap):
        facts["so_lv_k"] = {"op": "times", "a": "lv_d", "b": "col_gap", "fmt": q.fmts["times"]}
        out["level"] = T(f"story.column.so.level_xr_{way}", y=key(hi), gap="col_gap", k="so_lv_k")
    elif not lv_new and plain_times(q, max(m0, m1), min(m0, m1)) and fresh("level", ["lv0", "lv1"]):
        # the bars' line already sets the members' gap against the mean's change: the line says how many times the earlier mean the later is
        facts["so_lv_m"] = {"op": "times", "a": "lv1" if up else "lv0", "b": "lv0" if up else "lv1", "fmt": q.fmts["times"]}
        out["level"] = T(f"story.column.so.level_m_{way}", k="so_lv_m")
    hi0 = max(q.panel, key=lambda c: (q.panel[c][y0][0], c)); lo0 = min(q.panel, key=lambda c: (q.panel[c][y0][0], c))
    g0 = q.panel[hi0][y0][0] - q.panel[lo0][y0][0]
    ka, kb = f"mv_a_{hi0.lower()}", f"mv_a_{lo0.lower()}"
    if "level" in out and ry == str(y1) and printed(q, g0, q.change) != 0 and printed(q, abs(gap - g0), q.change) != 0:
        wide = gap > g0
        # the two first-period values, as the dots declare them (the same keys): a zoomed dots picture (zoom_movers) may draw neither
        for c, k in ((hi0, ka), (lo0, kb)): facts.setdefault(k, q.value(c, y0))
        facts["so_lv_g0"] = {"op": "minus", "a": ka, "b": kb, "fmt": q.change}
        facts["so_lv_gd"] = {"op": "minus", "a": "col_gap" if wide else "so_lv_g0", "b": "so_lv_g0" if wide else "col_gap", "fmt": q.change}
        out["level"] += T("story.column.so2.level_" + ("wider" if wide else "narrower"), y0="lv_y0", g0="so_lv_g0", d="so_lv_gd")
    # map: the top class's simple mean as a multiple of the bottom class's (the classes the map colours, their counts layer 1's), else the ends
    mp = by_id.get("map")
    at_map = "rank" if sp == "map" else "map"   # the section the map's line stands in: the set-piece's (the rank's) or the map's own
    if ("map" in order or sp == "map") and mp and not (quiet and at_map == "rank"):
        my = mp["shows"][0]["when"]
        mat = {c: q.panel[c][my][0] for c in q.panel if c in q.points}
        cc = class_cuts(q, {"_t": {}}, mat, "_t", "_x") if "mc_hi" in mp["facts"] else None
        top = [c for c, v in mat.items() if cc and v >= cc["values"][1]]; bottom = [c for c, v in mat.items() if cc and v < cc["values"][0]]
        mh = sum(mat[c] for c in top) / len(top) if top else 0.0; ml = sum(mat[c] for c in bottom) / len(bottom) if bottom else 0.0
        if top and bottom and plain_times(q, mh, ml):
            facts["so_mp_hi"], facts["so_mp_lo"] = q.mean(top, my), q.mean(bottom, my)
            facts["so_mp_k"] = {"op": "times", "a": "so_mp_hi", "b": "so_mp_lo", "fmt": q.fmts["times"]}
            out[at_map] = T("story.column.so.map_x", mh="so_mp_hi", ml="so_mp_lo", k="so_mp_k")
        elif "mx" in mp["facts"]:
            mhi, mlo = mp["about"]
            out[at_map] = T("story.column.so.map_ends", hi=mhi, lo=mlo, k="mx")
        hgap, side = halves(q, mat)
        rng = max(mat.values()) - min(mat.values())
        if at_map in out and side and rng > 0 and abs(hgap) / rng >= SIDE_MIN and printed(q, abs(hgap), q.change) != 0:
            upper, lower = half_split(q, mat, side)
            facts["so_mp_u"], facts["so_mp_l"] = q.mean(upper, my), q.mean(lower, my)
            facts["so_mp_ud"] = {"op": "minus", "a": "so_mp_u", "b": "so_mp_l", "fmt": q.change}
            out[at_map] += T(f"story.column.so2.map_{side}", d="so_mp_ud")
    # rank: the highest member as a multiple of the members' simple mean at the rank's year (the level's own mean when it is that year), else
    # (the opening caption printed that one: opened) the mean as a multiple of the lowest
    mean_key = "lv1" if ry == str(y1) else "so_rk_m"
    sides, mk = rank_sides(q, rk), ({} if mean_key == "lv1" else {mean_key: q.mean(sorted(at), ry)})
    if sp == "map" or quiet: pass   # the rank's section is the map: its line is the map's (above); the catch-up's rank has none
    # (12-04, ontopic rule: a simple mean is off the axis of a ranking page) the rank's so-line sets the highest against the lowest, the page's own two ends
    elif "hi" in sides and "lo" in sides and at[lo] > 0 and plain_times(q, at[hi], at[lo]) and fresh("rank", [key(hi), key(lo)], {}):
        facts["so_rk_k"] = {"op": "times", "a": key(hi), "b": key(lo), "fmt": q.fmts["times"]}
        out["rank"] = T("story.column.so.rank_ends", hi=hi, lo=lo, k="so_rk_k")
    if "rank" in out and len(at) >= 3 and sp != "map":
        top = facts["so_rk_k"]["a"] == key(hi)   # the note names the highest (else the lowest): the member next to that end
        end, seq = (hi, sorted(at, key=lambda c: (-at[c], c))) if top else (lo, sorted(at, key=lambda c: (at[c], c)))
        nxt = [c for c in seq if c != end]
        dv = abs(at[end] - at[nxt[0]])
        d2 = {"op": "minus", "a": key(end) if top else key(nxt[0]), "b": key(nxt[0]) if top else key(end), "fmt": q.change}
        # (11-29) the rank's end note may set that end against the same neighbour: the line then does not say it again; nor a difference
        # that prints as the same number as an end note's difference (two pairs, one printed number: read as one said twice)
        rk_code = {key(c): c for c in at}
        def gap_of(k):   # an end note's difference of two of the rank's value facts, as the rows give it; None for anything else
            d = facts.get(k) or {}
            return at[rk_code[d["a"]]] - at[rk_code[d["b"]]] if d.get("op") == "minus" and d.get("a") in rk_code and d.get("b") in rk_code else None
        note_gaps = {printed(q, g, q.change) for ks in (noted or {}).get("rank", []) for k in ks for g in (gap_of(k),) if g is not None}
        if (at[nxt[0]] != at[nxt[1]] and printed(q, dv, q.change) != 0 and printed(q, dv, q.change) not in note_gaps
                and fresh("rank", ["so_rk_d2"], {"so_rk_d2": d2})):
            facts["so_rk_d2"] = d2
            out["rank"] += T("story.column.so2.rank_" + ("second" if top else "second_lo"), a=end, b=nxt[0], d="so_rk_d2")
    # movers: the largest mover's change (its size) against the members' mean change (lv_d, the level's: the same two periods)
    if "movers" not in order: return out   # the small multiples stand in its place (column_order)
    mv = by_id["movers"]; big = mv["about"][0]
    cb = q.panel[big][y1][0] - q.panel[big][y0][0]
    bway = "up" if cb > 0 else "down"
    if cb > 0: size = "mv_dbig"
    else: size = "so_mv_d"; facts[size] = {"op": "minus", "a": f"mv_a_{big.lower()}", "b": f"mv_b_{big.lower()}", "fmt": q.change}
    other = mv["about"][1]
    co = q.panel[other][y1][0] - q.panel[other][y0][0]
    far = "mv_do" in facts and other != big and co != 0
    if not fresh("movers", [size, "lv_d"]) and far:
        # the dots' end note already sets the largest change against the mean's: the line sets it against the far end's change instead
        # (a multiple of the same way's, else the two side by side; the far end's other way: the word for "yet"), and says the far end once
        if (co > 0) != (cb > 0):
            out["movers"] = T(f"story.column.so.mv_oppo_{bway}", c=big, d=size, o=other, e="mv_do")
        elif plain_times(q, abs(cb), abs(co)):
            facts["so_mv_o"] = {"op": "times", "a": size, "b": "mv_do", "fmt": q.fmts["times"]}
            out["movers"] = T(f"story.column.so.mv_xo_{bway}", c=big, d=size, o=other, k="so_mv_o")
        else:
            out["movers"] = T(f"story.column.so.mv_vso_{bway}", c=big, d=size, o=other, e="mv_do")
        return out
    if bway != way:
        out["movers"] = T(f"story.column.so.mv_opp_{bway}", c=big, d=size, m="lv_d")
    elif plain_times(q, abs(cb), d):
        facts["so_mv_k"] = {"op": "times", "a": size, "b": "lv_d", "fmt": q.fmts["times"]}
        out["movers"] = T(f"story.column.so.mv_x_{bway}", c=big, d=size, k="so_mv_k")
    else:
        out["movers"] = T(f"story.column.so.mv_vs_{bway}", c=big, d=size, m="lv_d")
    if far:
        out["movers"] += T(f"story.column.so2.mv_{FAR_END[(cb > 0, co > 0)]}", c=other, d="mv_do")
    return out


def column_analysis(q, by_id, order, facts, printed=None, lead=None):
    """{section id: template parts} of the column's analysis paragraphs (story.py prints each after its section's words): two sentences a
    section at most, each a word-table template of two ledger numbers or more, each number a fact of the page (those it needs are added
    to `facts`) computed by layer 1 from the rows: where the members stand against their mean at the two ends (level), how the classes
    split the members (map), the two ends' distance to the mean and their places at the first period (rank), the largest mover's place
    at the two periods and its multiple beside the mean's (movers). A sentence whose numbers do not stand (a member within float noise of
    the mean a count is cut at, a multiple that prints 1 or less, a mean that moved the other way) is left out; never a sentence of words.
    Where the lead is the catch-up (catch_led) the rank's paragraph is the leader's and the riser's places at the first period alone, never the two ends."""
    out = {}
    y0, y1 = common_ends(q)
    key = lambda c: f"r_{c.lower()}"
    members = sorted(q.panel)
    a = {"table": q.table, "filter": dict(q.fixed)}
    count = lambda y, line: {"op": "count", "a": a, "by": q.by, "time": str(y), "below": line, "fmt": "n"}
    pos = lambda c, y: {"op": "position", "table": q.table, "filter": {**q.fixed, q.by: members}, "by": q.by, "code": c, "time": str(y), "fmt": "n"}
    mean_at = lambda y: sum(q.panel[c][y][0] for c in members) / len(members)
    clear = lambda y, m: all(abs(q.panel[c][y][0] - m) > 1e-9 * max(abs(m), 1.0) for c in members)   # no member on the line (float noise)
    top = 2 * max(abs(q.panel[c][y][0]) for c in members for y in (y0, y1)) + 1   # a line over every member: the count is all of them
    # level: the members above and below the members' simple mean, at the last period and at the first. A sentence that counts
    # members names how many there are first (layer 1 holds a narrowed page's first count to the places it draws, next_sayings D)
    lv = []
    m1, m0 = mean_at(y1), mean_at(y0)
    if "cp_all" in facts and clear(y1, m1):
        facts["an_lv_be1"] = count(y1, m1); facts["an_lv_ab1"] = {"op": "minus", "a": "cp_all", "b": "an_lv_be1", "fmt": "n"}
        lv += T("story.an.level.now", y1="lv_y1", all="cp_all", ab="an_lv_ab1", be="an_lv_be1")
    if clear(y0, m0):
        facts["an_lv_all0"] = count(y0, top); facts["an_lv_be0"] = count(y0, m0)
        facts["an_lv_ab0"] = {"op": "minus", "a": "an_lv_all0", "b": "an_lv_be0", "fmt": "n"}
        lv += T("story.an.level.was", y0="lv_y0", all="an_lv_all0", ab="an_lv_ab0", be="an_lv_be0")
    if lv: out["level"] = lv
    # map: the members of the middle class and of the two end classes together; the top class's mean above the bottom's
    mp = by_id.get("map")
    if "map" in order and mp and all(k in facts for k in ("mc_all", "mc_mid", "mc_hi", "mc_lo")):
        facts["an_mp_ends"] = {"op": "plus", "a": "mc_hi", "b": "mc_lo", "fmt": "n"}
        mpa = T("story.an.map.mid", all="mc_all", mid="mc_mid", ends="an_mp_ends")
        if "so_mp_hi" in facts and "so_mp_lo" in facts:
            facts["an_mp_d"] = {"op": "minus", "a": "so_mp_hi", "b": "so_mp_lo", "fmt": q.change}
            mpa += T("story.an.map.gap", mh="so_mp_hi", ml="so_mp_lo", d="an_mp_d")
        out["map"] = mpa
    # rank: the two ends' values, and where the two stood at the first period
    rk = by_id["rank"]; hi, lo = rk["about"]; ry = rk["shows"][0]["when"]
    rka = []
    if catch_led(lead):   # (12-05) the chase's two members, the leader first: where they stood at the first period (the headline gives the riser's place now)
        rs, ld = lead["about"][:2]
        if "cp_all" in facts and ry == str(y1):
            facts["an_rk_ph0"], facts["an_rk_pl0"] = pos(ld, y0), pos(rs, y0)
            rka += T("story.an.rank.was", y0="lv_y0", hi=ld, lo=rs, all="cp_all", ph="an_rk_ph0", pl="an_rk_pl0")
        hi = lo = None
    # (12-05, 68 on q5: the thesis is the two ends, not the average, so no sentence sets them against the simple mean) the sentence before the rank's picture prints the
    # picture's largest number itself, its top row's value (the fact the bar or the map prints at that row; rules-1130 rule 22), and the lowest's beside it
    if hi is not None: rka += T("story.an.rank.ends", hi=hi, lo=lo, vh=key(hi), vl=key(lo))
    if hi is not None and "cp_all" in facts and ry == str(y1):
        facts["an_rk_ph0"], facts["an_rk_pl0"] = pos(hi, y0), pos(lo, y0)
        rka += T("story.an.rank.was", y0="lv_y0", hi=hi, lo=lo, all="cp_all", ph="an_rk_ph0", pl="an_rk_pl0")
    if rka: out["rank"] = rka
    # movers: the largest mover's place at the two periods; its last value as a multiple of its first beside the mean's
    if "movers" not in order: return out   # the small multiples stand in its place (column_order)
    mv = by_id["movers"]; big = mv["about"][0]
    v0, v1 = q.panel[big][y0][0], q.panel[big][y1][0]
    mva = []
    if "cp_all" in facts:
        r0, r1 = (1 + sum(1 for c in members if q.panel[c][y][0] > q.panel[big][y][0]) for y in (y0, y1))   # its places, as layer 1's position counts them
        if r0 == r1:
            facts["an_mv_p1"] = pos(big, y1)
            mva += T("story.an.mv.rank_same", c=big, y0="lv_y0", y1="lv_y1", p1="an_mv_p1", all="cp_all")
        else:
            facts["an_mv_p0"], facts["an_mv_p1"] = pos(big, y0), pos(big, y1)
            mva += T("story.an.mv.rank", c=big, y0="lv_y0", y1="lv_y1", p0="an_mv_p0", p1="an_mv_p1", all="cp_all")
    ka, kb, ma, mb = (f"mv_b_{big.lower()}", f"mv_a_{big.lower()}", "lv1", "lv0") if v1 > v0 else (f"mv_a_{big.lower()}", f"mv_b_{big.lower()}", "lv0", "lv1")
    va, vb, wa, wb = (v1, v0, m1, m0) if v1 > v0 else (v0, v1, m0, m1)
    km = {"op": "times", "a": ma, "b": mb, "fmt": q.fmts["times"]}
    # (11-28) the mean's multiple is said once on the page: printed before (the level's line, page order: printed), the sentence keeps the
    # mover's own multiple alone
    km_said = printed is not None and times_said({**facts, "an_mv_km": km}, keys=["an_mv_km"]) <= printed("movers", out)
    if ka in facts and kb in facts and plain_times(q, va, vb) and (km_said or plain_times(q, wa, wb)):
        facts["an_mv_k"] = {"op": "times", "a": ka, "b": kb, "fmt": q.fmts["times"]}
        if km_said:
            mva += T("story.an.mv.x_" + ("up" if v1 > v0 else "down") + "_alone", c=big, y0="lv_y0", y1="lv_y1", a=ka, b=kb, k="an_mv_k")
        else:
            facts["an_mv_km"] = km
            mva += T("story.an.mv.x_" + ("up" if v1 > v0 else "down"), c=big, y0="lv_y0", y1="lv_y1", k="an_mv_k", km="an_mv_km")
    if mva: out["movers"] = mva
    return out


def rank_key(title, data):
    """The rank's colour key (the legend row under the chart's reading line, rankbar data "key"): the row the headline names first in the
    accent, the other named end in ink (story.accent_only: the headline leads; story ink_only: the page headline's other end, which the
    rank's headline names too), each a swatch and the row's name. The whole's row it also marks is the mid grey with a bold name (11-29:
    near-black is the other end alone), so the key has no entry for it. [] when the headline names no row (the leaf's own look). (12-03:
    the colours were a sentence, "red is X, black is Y"; a swatch says it where the reader looks for it.)"""
    rows = {r["code"] for r in data.get("rows") or []}
    named = [c for c in dict.fromkeys(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", wording(title))) if c in rows]
    if not named: return []
    only = data.get("ink_only")   # the leaf draws in ink only the codes ink_only lists (wbkit.mark_ink; none given: every named row)
    ink = [c for c in dict.fromkeys(sorted(named)) if c != named[0] and (not isinstance(only, list) or c in only)]
    return [{"tone": "accent", "codes": [named[0]]}] + ([{"tone": "ink", "codes": ink}] if ink else [])


CHANGE_WORD = {True: "line.note.up", False: "line.note.down"}   # a change said by its direction (the words layer 1's change check reads)


def change_said(up, period, num):
    """A member's change between two periods as a leaf's segments, in the words of its direction (CHANGE_WORD: words line.note.up / line.note.down): the
    earlier period's entry for {base}, the change's size (a fact above 0) for {v}, a space before each, as the page prints numbers."""
    t, out, at = WD.WORDS[CHANGE_WORD[up]], [], 0
    slot = {"base": [{"w": " "}, {"src": period}], "v": [{"w": " "}, {"src": num}]}
    for mo in re.finditer(r"\{(\w+)\}", t):
        if mo.start() > at: out.append({"w": t[at:mo.start()]})
        out += slot[mo.group(1)]; at = mo.end()
    if at < len(t): out.append({"w": t[at:]})
    return out


def column_change_notes(q, mv):
    """The movers finding of a column page with its dots' end notes said as what they are, the change of one member's series between the
    two periods (B2 11-30: the page's notes check found no note on a column page): each note gets "change", its head said in the change's
    words (<name> + line.note.up/down with <start> and <size>, change_said) and the fact it prints, mv_ch_<code>: the member's later value less its earlier
    for a rise, the earlier less the later for a fall (op minus, above 0), of two facts of its own, mv_c0_<code> and mv_c1_<code>: one
    series (the movers' table, the member's filter, the value format) read at the start and at the end period (op last over that one
    period, as layer 1's change check, next_ledger.rs change_holds, reads a period off a fact; a plain value fact carries no op there).
    The leaf (change_dots) prints that head marked data-cmp change in a notes group where it fits on one line, else the note as before;
    the sentence under the head (against the mean) stays unmarked. A member with no value at either period, or the same at both, keeps
    its note as it was."""
    if mv is None: return mv
    data, f = mv["data"], mv["facts"]
    per = data.get("periods") or []
    if len(per) != 2 or not data.get("end_notes"): return mv
    y0, y1 = (p.rsplit(":", 1)[1] for p in per)
    notes = []
    for n in data["end_notes"]:
        c = n["code"]
        s_ = q.panel.get(c) or {}
        if y0 not in s_ or y1 not in s_ or s_[y0][0] == s_[y1][0]:
            notes.append(n); continue
        up = s_[y1][0] > s_[y0][0]
        k0, k1, key = f"mv_c0_{c.lower()}", f"mv_c1_{c.lower()}", f"mv_ch_{c.lower()}"
        for k, y in ((k0, y0), (k1, y1)):
            f[k] = {"op": "last", "table": q.table, "filter": q.filt(c), "from": y, "to": y, "fmt": q.fmts["value"]}
        f[key] = {"op": "minus", "a": k1 if up else k0, "b": k0 if up else k1, "fmt": q.change}
        notes.append({**n, "change": {"head": [{"name": c}] + change_said(up, per[0], f"fact:{key}"), "a": f"fact:{key}"}})
    return {**mv, "data": {**data, "end_notes": notes}, "facts": f}


def column_members_notes(q, sm):
    """The members finding of a column page with a note on its chart for each of its two ends (the section's about: the member that rose
    most, or fell least, and the one that fell most, or rose least), said as the change of that member's series between the grid's first
    and last period, as column_change_notes says the movers' (12-01: the page's annotation rule found no comparing note on the small
    multiples, whose cells print only values and, as an index, a percent with no comparing word; the comparison stood only in the hidden
    description). Each note: <name> + line.note.up/down with <start> and <size> (change_said), its fact sm_ch_<code> the later value less
    the earlier for a rise, the earlier less the later for a fall (op minus, above 0), of two facts of its own, sm_c0_<code> and
    sm_c1_<code>: the member's series read at the first and at the last period (op last over that one period, as layer 1's change check
    reads a period). The leaf (small_multiples data change_notes) prints each under the grid in a g[data-notes="change"], its <text>
    marked data-cmp change on that fact. A member with no value at either period, or the same at both, has no note."""
    data, f = sm["data"], dict(sm["facts"])
    per = data.get("periods") or []
    if len(per) != 2: return sm
    y0, y1 = (p.rsplit(":", 1)[1] for p in per)
    notes = []
    for c in dict.fromkeys(sm["about"]):
        s_ = q.panel.get(c) or {}
        if y0 not in s_ or y1 not in s_ or s_[y0][0] == s_[y1][0]: continue
        up = s_[y1][0] > s_[y0][0]
        k0, k1, key = f"sm_c0_{c.lower()}", f"sm_c1_{c.lower()}", f"sm_ch_{c.lower()}"
        for k, y in ((k0, y0), (k1, y1)):
            f[k] = {"op": "last", "table": q.table, "filter": q.filt(c), "from": y, "to": y, "fmt": q.fmts["value"]}
        f[key] = {"op": "minus", "a": k1 if up else k0, "b": k0 if up else k1, "fmt": q.change}
        notes.append({"code": c, "head": [{"name": c}] + change_said(up, per[0], f"fact:{key}"), "a": f"fact:{key}"})
    if not notes: return sm
    return {**sm, "data": {**data, "change_notes": notes}, "facts": f}


def column_rank_notes(q, rk, ry):
    """The rank finding of a column page with a note on its highest bar where its bars have none (the class look's end notes, angle_rank,
    stand only where the members part into three classes; 12-01: an eight-member rank of close values, no class cuts, drew bars and values
    alone, no comparing note): the highest member set against the lowest, for a percent measure the gap in points ("highest: d above
    <lowest>", story.note.rank.end_hi_pp, versus "pp": fact vs_e), else as a multiple ("highest: N times <lowest>", story.note.rank.end_hi,
    a plain multiple only: fact e_x), each the class look's own fact and marked with its quantity relation; the rankbar's end_notes on.
    The note stands over the first bar, the longest (the leaf wraps it within the bar's length); the lowest gets none (right of its value
    there may be no room where the bars fill the track). Untouched where the bars have notes, where the whole is a row above the highest
    (the leaf notes only the highest row drawn), or where the two ends print alike."""
    data = rk["data"]
    if rk["layer"] != "rankbar" or data.get("end_notes"): return rk
    hi, lo = rk["about"]
    at = {c: s_[ry][0] for c, s_ in q.panel.items() if ry in s_}
    if hi not in at or lo not in at or at[hi] <= at[lo]: return rk
    if q.wseries and ry in q.wseries and q.wseries[ry][0] > at[hi]: return rk
    f, key = dict(rk["facts"]), lambda c: f"r_{c.lower()}"
    if key(hi) not in f or key(lo) not in f: return rk
    if (q.defs.get(q.fmts["value"]) or {}).get("suffix", "").strip() == "%":
        gap = versus(q, f, "e", key(hi), key(lo), at[hi], at[lo])
        if not gap: return rk
        end = {"code": hi, "text": ST("story.note.rank.end_hi_pp", lo=lo, d=gap[2]), "cmp": cmp_note(f, gap[2])}
    elif plain_times(q, at[hi], at[lo]) and ratio(q, f, "e_x", key(lo), key(hi), at[lo], at[hi], flip=True):
        end = {"code": hi, "text": ST("story.note.rank.end_hi", lo=lo, xt="e_x"), "cmp": cmp_note(f, "e_x")}
    else: return rk
    st = rk.get("style") or {}
    return {**rk, "data": {**data, "end_notes": [end]}, "facts": f, "style": {**st, "rankbar": {**st.get("rankbar", {}), "end_notes": "on"}}}


# ---------------------------------------------------------------- the page's finding (12-01, works program-gaps-fix-1201 section 2)
# A page's headline reports a finding the program works out from the same rows, not the two ends: each kind below is a candidate with
# a strength the program computes (0 and up, comparable across kinds: how far the finding stands from what a plain reading expects), the
# kinds whose strength reaches their FINDING_MIN line are ranked by it, the best FINDING_OPTIONS of them are the options, and the page
# takes the strongest (the options are kept for a choice step the flow does not hold yet: layer 1 hands the model the angles' candidates
# only, and a pick of a section is no pick of a finding). With none over its line the page keeps the two ends (kind "ends", the old
# headline). Every number a finding's words print is
# a fact the page declares (layer 1 computes it again from the rows); the strengths only rank, they are never printed.
#   opposite       two members moved opposite ways between the same two periods (the members' riser and faller): the smaller of the two
#                  changes over the mean of the two members' four end values (a fall as large as the rise reads as news; a small dip
#                  against a large rise does not)
#   dominant       one member's change against the members' pooled change (an additive measure only: the parts of a whole): its share
#                  of the pooled change (over 1 where the others together moved the other way), less the share an even split gives (1/N)
#   concentration  the k largest members' share of the members' pooled total (k at most 2, an additive measure), less k/N
#   largest        the largest category's share of the whole, less the share an even split gives (1/number of categories)
#   category_conc  one category's k largest members' share of that category's pooled total (k at most CATEGORY_K_MAX and a third of the
#                  members, an additive measure), less k/N: the category and k of the strongest are taken (parts_story)
#   spread         (a share, suffix %: the gap in points, highest less lowest, said wider or narrower by that difference; any other measure: the
#                  multiple, only where plain_times says it is one; never where the multiple and the gap move opposite ways)
#                  the last end's highest member over its lowest, and the same two at the first end (a multiple each, the lowest above 0): the
#                  two multiples' gap over the larger (a level measure of any kind: no sum); fewer than SPREAD_MEMBERS members: none;
#                  none where an opposite finding stands (a field that parted ways has its riser and faller to say)
#   threshold      the members above one round cut at the last end against at the first end: the cut is a tick of the last end's top value's axis
#                  (a ledger entry, never typed), the one that moved the most members across; the gap of the two counts over the N members
#                  (a cut every member or no member is above at the last end, or the same count at both ends: none; fewer than
#                  THRESHOLD_MEMBERS members: none; none where an opposite finding stands); "lead": False for now (see page_findings)
#   catch_up       the member that rose most (not the leader, the member highest at the last end) against the leader: the share of the first end's
#                  gap in the measure's own unit that the last end's gap closed (neither gap 0 or below); none where the leader itself rose most
#                  or an opposite finding stands; the spread is silent where it fires (one gap story a page)
#   few_against    all but k members (1 to FEW_NAMED_MAX, under a fifth of the N members) moved one way between the two ends and the k the
#                  other (no member flat): 1 less 5k/N (none where an opposite finding stands, one thing to say)
# FINDING_MIN: each line measured on the dev questions q1-q6, the probe P1 and the no-data set's archived rows (works
# program-gaps-fix-1201, section "measured lines"), never on the sealed questions.
# Measured (12-02): opposite P1 0.21, q4 0.13 (both fire), q3's member totals 0.05 (a small rise against a large fall: not fired); dominant
# q3 1.68; concentration q3 0.31, q6's two largest of its twenty drawn 0.246 (the judges' "two countries hold near four tenths");
# largest q3 0.215; q1, q5 and q2 have none of the four (q1, q5: every member rose; q2: one member).
# Measured (12-02, test fixtures of q1's, q3's and q5's shapes, the real rows are not read here): category_conc on the q3-shaped fixture
# (test_story_find_neg): 0.30 and below where the members hold a category about evenly, 0.55 and above where one member holds most of it;
# spread on a 27-member rising series whose highest over lowest goes 6.0 to 4.0 is 0.33, a steady one (6.0 to 5.8) 0.03: the line is 0.2
# (a fifth of the larger multiple).
# Measured (12-03, real q5 rows of run-q5-1202-154543 read offline, q1 and q4 likewise): catch_up q5 0.157 (the US over China, 4.1 to 3.5 points), q1 0.087
# (Sweden over the Netherlands, 46.8 to 42.7: not fired), q4 0.443 (fires but the opposite finding stands, so none): the line is 0.15, a seventh of the gap closed.
# threshold's cut is the first end's simple mean (a declared mean fact), not an axis tick: layer 1 prints a tick only as an axis entry, never as a title's {key}.
# Measured (12-03, fixtures of q1's shape: 27 members every one rising, and the P1 shape: 27 members of which 24 fall): threshold on 27 members
# whose last-end counts above the cut are 20 against 11 at the first end 0.33, 7 against 6 0.04 (the line is 0.25, a quarter of the members
# moved across); few_against 24 of 27 falling 3 rising 0.44, 26 of 27 0.81, 1 of 8 0.375 (the line is 0.35: one of eight, the smallest
# field the fifth allows to fire, passes; two of eight is over a fifth and 0): both above the spread's 0.2-0.33 on the shapes they share.
FINDING_MIN = {"opposite": 0.1, "dominant": 0.5, "concentration": 0.24, "largest": 0.2, "category_conc": 0.3, "spread": 0.2,
               "threshold": 0.25, "few_against": 0.35, "catch_up": 0.15}
THRESHOLD_MEMBERS = 6   # fewer members than this have no count above a cut to speak of
FEW_NAMED_MAX = 3       # the members that went against the rest named in a title at most
CATEGORY_K_MAX = 5   # a category's largest members counted together at most this many (and a third of the members)
SPREAD_MEMBERS = 3   # fewer members than this have no spread to speak of
FINDING_OPTIONS = 3
DOMINANT_CAP = 2.0   # a member's share of the pooled change counts at most this (a member that moved 5 times the pool is no stronger than 2)


def opposite_strength(d_up, d_down, ends):
    """The opposite finding's strength: the smaller of the two changes (sizes) over the mean of the two members' end values (sizes); 0
    when the two moved the same way or a mean is 0."""
    if not (d_up > 0 > d_down): return 0.0
    m = sum(abs(v) for v in ends) / len(ends) if ends else 0.0
    return round(min(abs(d_up), abs(d_down)) / m, 4) if m > 0 else 0.0


def dominant_strength(cb, w, n):
    """The dominant finding's strength: one member's change cb over the pooled change w of the n members (the same way: positive), capped
    at DOMINANT_CAP, less 1/n; 0 when the pool did not move, the member moved against it, or there are fewer than two members."""
    if n < 2 or w == 0 or cb * w <= 0: return 0.0
    return round(min(cb / w, DOMINANT_CAP) - 1.0 / n, 4)


def concentration_strength(share, k, n):
    """The concentration finding's strength: the k largest members' share of the pooled total less k/n; 0 with k members or fewer."""
    return round(share - k / n, 4) if n > k and 0 <= share <= 1 else 0.0


def category_conc_strength(share, k, n):
    """The category concentration's strength: the k largest members' share of one category's pooled total less k/n; 0 where k is over
    CATEGORY_K_MAX or a third of the n members (a few members of a few hold most of anything), or the share is out of 0..1."""
    return round(share - k / n, 4) if 1 <= k <= CATEGORY_K_MAX and 3 * k <= n and 0 <= share <= 1 else 0.0


def spread_strength(r0, r1, n):
    """The spread finding's strength: the highest-over-lowest multiple (or, for a share, the gap in points) at the first end r0 and at the last
    end r1, their gap over the larger; 0 with fewer than SPREAD_MEMBERS members or a multiple below 1 (no lowest above 0)."""
    if n < SPREAD_MEMBERS or min(r0, r1) <= 0: return 0.0
    return round(abs(r1 - r0) / max(r0, r1), 4)


def threshold_strength(ab0, ab1, n):
    """The threshold finding's strength: the members above the cut at the last end ab1 against the first end ab0, their gap over the n
    members; 0 with fewer than THRESHOLD_MEMBERS members, no member or every member above at the last end, or no gap."""
    if n < THRESHOLD_MEMBERS or not 0 < ab1 < n: return 0.0
    return round(abs(ab1 - ab0) / n, 4)


def few_against_strength(k, n):
    """The few-against finding's strength: 1 less 5k/n for k members (1 to FEW_NAMED_MAX) of n that went against the rest; 0 where k is
    over FEW_NAMED_MAX, 5k is not under n (a fifth), or there are fewer than THRESHOLD_MEMBERS members."""
    if n < THRESHOLD_MEMBERS or not 1 <= k <= FEW_NAMED_MAX or 5 * k >= n: return 0.0
    return round(1 - 5 * k / n, 4)


def threshold_find(q, ends):
    """(strength, the cut, the members above it at the first end, at the last end) where the cut is the members' simple mean at the first end
    (a declared fact: op mean), or None: a member within float noise of the cut, or the same count at both ends, or none or every member
    above at the last end."""
    y0, y1 = ends
    a0 = {c: s_[y0][0] for c, s_ in q.panel.items()}; a1 = {c: s_[y1][0] for c, s_ in q.panel.items()}
    cut = sum(a0.values()) / len(a0)
    if any(abs(v - cut) <= 1e-9 * max(abs(cut), 1.0) for v in (*a0.values(), *a1.values())): return None
    ab0, ab1 = sum(v > cut for v in a0.values()), sum(v > cut for v in a1.values())
    st = threshold_strength(ab0, ab1, len(a1))
    return (st, cut, ab0, ab1) if st > 0 else None


def catch_up_strength(g0, g1):
    """The catch-up finding's strength: the share of the first end's gap (leader less riser, above 0) the last end's gap (above 0) closed;
    0 where either gap is not above 0 or the gap did not narrow."""
    return round((g0 - g1) / g0, 4) if g0 > 0 and 0 < g1 < g0 else 0.0


def catch_up_find(q, ends):
    """(strength, leader, riser) or None: the leader is the member highest at the last end, the riser the member that rose most between the
    two ends (it must have risen, and be another member than the leader: the leader itself rising most is a pulling away), the gap the
    leader's value less the riser's at each end."""
    y0, y1 = ends
    a0 = {c: s_[y0][0] for c, s_ in q.panel.items()}; a1 = {c: s_[y1][0] for c, s_ in q.panel.items()}
    lead = max(a1, key=lambda c: (a1[c], c))
    riser = max(a1, key=lambda c: (a1[c] - a0[c], c))
    if riser == lead or a1[riser] <= a0[riser]: return None
    st = catch_up_strength(a0[lead] - a0[riser], a1[lead] - a1[riser])
    return (st, lead, riser) if st > 0 else None


def few_against_find(q, ends):
    """(strength, the members that went against, the rest's direction up?) or None: every member moved (printed change not 0), all but
    k of them one way and the k the other."""
    y0, y1 = ends
    d = {c: s_[y1][0] - s_[y0][0] for c, s_ in q.panel.items()}
    if any(printed(q, x, q.change) == 0 for x in d.values()): return None
    up = [c for c, x in d.items() if x > 0]; down = [c for c, x in d.items() if x < 0]
    minority, rest_up = (down, True) if len(down) < len(up) else (up, False)
    st = few_against_strength(len(minority), len(d))
    if st <= 0 or len(minority) >= len(d) - len(minority): return None
    return st, sorted(minority, key=lambda c: (-abs(d[c]), c)), rest_up


def catch_up_end(q, ends, ld, rs, f):
    """The catch-up finding's closing line (closing_options): at the pace of the two ends (each member's per_year), the year the riser reaches the
    leader (reach_year of the riser's last value at the pace the gap closed a year, to the leader's last value; layer 1 works the year out
    again); None where the gap does not close or closes only past 2100 (no candidate)."""
    y0, y1 = ends
    n = int(y1) - int(y0)
    if n <= 0: return None
    v = lambda c, y: q.panel[c][y][0]
    rel = ((v(rs, y1) - v(rs, y0)) - (v(ld, y1) - v(ld, y0))) / n
    gap = v(ld, y1) - v(rs, y1)
    if rel <= 0 or gap <= 0 or int(y1) + math.ceil(gap / rel) > 2100: return None
    add = {"cu_pr": {"op": "per_year", "a": "cu_r1", "b": "cu_r0", "fmt": q.change}, "cu_pl": {"op": "per_year", "a": "cu_l1", "b": "cu_l0", "fmt": q.change}}
    add["cu_rel"] = {"op": "minus", "a": "cu_pr", "b": "cu_pl", "fmt": q.change}
    add["cu_when"] = {"op": "reach_year", "start": "cu_r1", "rate": "cu_rel", "target": "cu_l1", "fmt": q.fmts["year"]}
    return {"words": T("story.end.catch_up", y0="cu_l0", y1="cu_l1", riser=rs, lead=ld, when="cu_when"), "facts": {**f, **add}}


def largest_strength(share, n):
    """The largest category's strength: its share of the whole less 1/n (n categories, three at least); 0 with fewer."""
    return round(share - 1.0 / n, 4) if n >= 3 and 0 <= share <= 1 else 0.0


def rank_findings(found):
    """(the finding the page takes, the options): `found` the candidates [{"kind", "strength", "section", "title", ...}], one of kind "ends"
    (the fallback, never ranked); the options are the kinds at or above their FINDING_MIN line, strongest first (kind order breaks a tie),
    FINDING_OPTIONS at most, else the ends alone; the page takes the first. A candidate marked "lead": False (its page cannot draw its
    subject as the one red yet) is measured and kept in the readings, never an option."""
    ok = sorted((x for x in found if x["kind"] in FINDING_MIN and x["strength"] >= FINDING_MIN[x["kind"]] and x.get("lead", True)),
                key=lambda x: (-x["strength"], list(FINDING_MIN).index(x["kind"])))[:FINDING_OPTIONS]
    options = ok or [x for x in found if x["kind"] == "ends"][:1]
    return (options[0] if options else None), options


def finding_readings(chosen, found):
    """What the run reads of a page's finding (arc.findings): each candidate's kind, strength and section, and which the page took."""
    return {"took": chosen["kind"] if chosen else None,
            "found": [{"kind": x["kind"], "strength": x["strength"], "section": x["section"], **({"lead": False} if x.get("lead") is False else {})} for x in found]}


def page_findings(q, by_id, order):
    """The single-column page's finding candidates (rank_findings): the opposite movers of the members' small multiples (their riser and
    faller, the section's dhi and dlo facts), and the rank's two ends (its old headline). The members' values are a rate or a level the
    page never sums (a share, a per-head amount): the kinds that pool them (dominant, concentration) are the composition's (parts_story)."""
    out = []
    sm = by_id.get("members") if "members" in order else None
    if sm and "dhi" in sm["facts"] and "dlo" in sm["facts"]:
        hi, lo = sm["about"]
        y0, y1 = sm["facts"][f"sm0_{hi.lower()}"]["time"], sm["facts"][f"sm_{hi.lower()}"]["time"]
        dh, dl = (q.panel[c][y1][0] - q.panel[c][y0][0] for c in (hi, lo))
        if dh > 0 > dl and printed(q, dh, q.change) != 0 and printed(q, -dl, q.change) != 0:
            ends = [q.panel[c][y][0] for c in (hi, lo) for y in (y0, y1)]
            out.append({"kind": "opposite", "strength": opposite_strength(dh, dl, ends), "section": "members", "about": [hi, lo],
                        "title": T("story.find.opposite", y0=f"sm0_{hi.lower()}", hi=hi, lo=lo, dhi="dhi", dlo="dlo"),
                        "end": {"words": T("story.end.opposite", y0=f"sm0_{hi.lower()}", hi=hi, lo=lo, dhi="dhi", dlo="dlo"),
                                "facts": fact_closure(sm["facts"], [f"sm0_{hi.lower()}", "dhi", "dlo"])}})
    ends = common_ends(q)
    parted = any(x["kind"] == "opposite" and x["strength"] >= FINDING_MIN["opposite"] for x in out)   # two members parted ways: that is the finding
    cu = catch_up_find(q, ends) if ends and not parted and len(q.panel) >= SPREAD_MEMBERS else None
    if cu:   # the member that rose most closes on the leader (the member highest at the last end): the gap in the measure's own unit at both ends
        st, ld, rs = cu
        f = {"cu_l0": q.value(ld, ends[0]), "cu_r0": q.value(rs, ends[0]), "cu_l1": q.value(ld, ends[1]), "cu_r1": q.value(rs, ends[1])}
        f["cu_g0"] = {"op": "minus", "a": "cu_l0", "b": "cu_r0", "fmt": q.change}
        f["cu_g1"] = {"op": "minus", "a": "cu_l1", "b": "cu_r1", "fmt": q.change}
        g = lambda y: q.panel[ld][y][0] - q.panel[rs][y][0]
        if printed(q, g(ends[0]), q.change) != printed(q, g(ends[1]), q.change):
            end = catch_up_end(q, ends, ld, rs, f)
            out.append({"kind": "catch_up", "strength": st, "section": "rank", "about": [rs, ld], "facts": f, **({"end": end} if end else {}),
                        "head": ("story.column.rank_head_catch", dict(riser=rs, lead=ld, g="cu_g1"), {"rel": "diff", "a": "fact:cu_l1", "b": "fact:cu_r1"}),   # the rank section's own headline (column_heads)
                        "title": T("story.find.catch_up", riser=rs, lead=ld, y0="cu_l0", y1="cu_l1", g0="cu_g0", g1="cu_g1")})
        else: cu = None
    caught = bool(cu) and cu[0] >= FINDING_MIN["catch_up"]
    if ends and not parted and not caught and len(q.panel) >= SPREAD_MEMBERS:   # (one gap story a page: spread is silent where catch_up fires) the last end's highest over its lowest member, and the same two at the first end
        at = sorted(((s_[ends[1]][0], c) for c, s_ in q.panel.items()), key=lambda t: (t[0], t[1]))
        (l1, lo), (h1, hi) = at[0], at[-1]
        h0, l0 = q.panel[hi][ends[0]][0], q.panel[lo][ends[0]][0]
        pts = (q.defs.get(q.fmts["value"], {}).get("suffix") or "").strip() == "%"   # a share: the gap in its own unit (points) is the honest one
        d0, d1 = h0 - l0, h1 - l1
        if pts:
            ok = d0 > 0 and d1 > 0 and printed(q, d0, q.change) != printed(q, d1, q.change) and l0 > 0 and l1 > 0 and (h1 / l1 > h0 / l0) == (d1 > d0)
        else:   # an amount: the multiple, where it is plain, and only if the gap moved the same way
            ok = l0 > 0 and l1 > 0 and plain_times(q, h0, l0) and capped(q, h0, l0) and plain_times(q, h1, l1) and capped(q, h1, l1) \
                and printed(q, h0 / l0, q.fmts["times"]) != printed(q, h1 / l1, q.fmts["times"]) and (h1 / l1 > h0 / l0) == (d1 > d0)
        if ok:
            f = {"sp_h0": q.value(hi, ends[0]), "sp_l0": q.value(lo, ends[0]), "sp_h1": q.value(hi, ends[1]), "sp_l1": q.value(lo, ends[1])}
            if pts:
                f["sp_d0"] = {"op": "minus", "a": "sp_h0", "b": "sp_l0", "fmt": q.change}
                f["sp_d1"] = {"op": "minus", "a": "sp_h1", "b": "sp_l1", "fmt": q.change}
                st, word, k0, k1 = spread_strength(d0, d1, len(q.panel)), "pts_", "sp_d0", "sp_d1"
            else:
                f["sp_k0"] = {"op": "times", "a": "sp_h0", "b": "sp_l0", "fmt": q.fmts["times"]}
                f["sp_k1"] = {"op": "times", "a": "sp_h1", "b": "sp_l1", "fmt": q.fmts["times"]}
                st, word, k0, k1 = spread_strength(h0 / l0, h1 / l1, len(q.panel)), "", "sp_k0", "sp_k1"
            out.append({"kind": "spread", "strength": st, "section": "rank", "about": [hi, lo], "facts": f,
                        "end": {"words": T("story.end.spread_" + word + ("wider" if d1 > d0 else "narrower"), hi=hi, lo=lo, y0="sp_h0", y1="sp_h1", k0=k0, k1=k1), "facts": f},
                        "head": ("story.column.rank_head_spread_" + word + ("wider" if d1 > d0 else "narrower"), dict(hi=hi, lo=lo, k=k1),
                                 {"rel": "diff" if pts else "times", "a": "fact:sp_h1", "b": "fact:sp_l1"}),
                        "title": T("story.find.spread_" + word + ("wider" if d1 > d0 else "narrower"), hi=hi, lo=lo, y0="sp_h0", y1="sp_h1", k0=k0, k1=k1)})
    if ends and not parted and len(q.panel) >= THRESHOLD_MEMBERS:   # the members above a round cut now against at the start; all but a few moving one way
        y0, y1 = ends
        a = {"table": q.table, "filter": dict(q.fixed)}
        count = lambda y, line: {"op": "count", "a": a, "by": q.by, "time": str(y), "below": line, "fmt": "n"}
        topc = max(q.panel, key=lambda c: (q.panel[c][y1][0], c))
        over = lambda y: 2 * max(abs(s_[y][0]) for s_ in q.panel.values()) + 1   # a line over every member: the count is all of them
        th = threshold_find(q, ends)
        if th:
            st, cut, ab0, ab1 = th
            f = {"th_v0": q.value(topc, y0), "th_v1": q.value(topc, y1), "th_cut": q.mean(sorted(q.panel), y0),
                 "th_all0": count(y0, over(y0)), "th_be0": count(y0, cut), "th_all1": count(y1, over(y1)), "th_be1": count(y1, cut)}
            f["th_ab0"] = {"op": "minus", "a": "th_all0", "b": "th_be0", "fmt": "n"}
            f["th_ab1"] = {"op": "minus", "a": "th_all1", "b": "th_be1", "fmt": "n"}
            out.append({"kind": "threshold", "strength": st, "section": "rank", "about": [topc], "facts": f, "lead": False,   # its title names no member: the one-red rule (test_story_single_focus) has no mark to light, so it is measured, never taken, until a picture draws the cut
                        "title": T("story.find.threshold_" + ("more" if ab1 > ab0 else "fewer"), y0="th_v0", y1="th_v1", all="th_all1", ab0="th_ab0",
                                   ab1="th_ab1", cut="th_cut")})
        fa = few_against_find(q, ends)
        if fa:
            st, names, rest_up = fa
            names = names[:FEW_NAMED_MAX]
            f = {"fa_v0": q.value(names[0], y0), "fa_all": count(y1, over(y1))}
            out.append({"kind": "few_against", "strength": st, "section": "rank", "about": names, "facts": f,
                        "title": T("story.find.few_against_" + ("up" if rest_up else "down"), y0="fa_v0", all="fa_all", names=names)})
    rk = by_id["rank"]
    out.append({"kind": "ends", "strength": 0.0, "section": "rank", "about": list(rk["about"]), "title": rk["title"]})
    return out


# ---------------------------------------------------------------- the same-scale picture that runs off the page (rule only, 12-02)
# Where two quantities of one measure stand OFFSCREEN_RATIO times apart or more, the reference pages draw them on one scale and let the
# larger run past the page's edge ("what A does in N days, B does in a year"): the size itself is the finding. This is the rule that says
# when a page has such a pair; no leaf draws it yet (the picture waits on the project lead), so nothing calls it on a page.
OFFSCREEN_RATIO = 4.0    # the larger over the smaller at least (the round-3 sample judges: a ratio of 4 or more)
OFFSCREEN_SMALL_PX = 300  # the smaller one's drawn length at least, so it reads; the larger is then ratio times as long
DAYS_A_YEAR = 365


def offscreen_rule(values, names=None, per_year=False, width=SETPIECE_W):
    """When a same-scale picture with the larger one running off the page applies: `values` {code: value} of one measure at one period
    in one unit (one chart's set; a sum of parts is the caller's), `names` the two codes the comparison is about (the page headline's
    first two, in any order), else the largest and the smallest above 0; `per_year` the measure is an amount a year (a flow), which also
    says it as days ("the larger does in N days what the smaller does in a year", N = 365 x small / large). None where it does not apply
    (fewer than two values above 0, a code not in values, a value not above 0, the ratio under OFFSCREEN_RATIO); else {"big", "small",
    "ratio", "off": whether the larger, at ratio x OFFSCREEN_SMALL_PX, runs past `width`, "days": N or None}. The numbers rank and decide
    only; a page that prints any of them declares it as a fact (a times fact of the two values) as every other number."""
    pos = {c: v for c, v in values.items() if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0}
    if names is not None:
        if len(names) != 2 or any(c not in pos for c in names) or names[0] == names[1]: return None
        a, b = names
    else:
        if len(pos) < 2: return None
        a, b = max(pos, key=lambda c: (pos[c], c)), min(pos, key=lambda c: (pos[c], c))
    big, small = (a, b) if pos[a] >= pos[b] else (b, a)
    ratio = pos[big] / pos[small]
    if ratio < OFFSCREEN_RATIO: return None
    return {"big": big, "small": small, "ratio": round(ratio, 4), "off": ratio * OFFSCREEN_SMALL_PX > width,
            "days": round(DAYS_A_YEAR * pos[small] / pos[big], 1) if per_year else None}


# ---------------------------------------------------------------- the column's two-ends subset, its ranks over the years and its shares (12-04)
# (q6-v2 sample, SPEC 12-04) Three more findings the single column takes by the data's shape, never by a topic:
#   steps   (rank_steps)      every member of the "both ends" subset (ends_subset) ranked among that subset at each year the subset
#                              shares, as stepped lines: stands only where the ranks at the top turned (the first year's leader is not
#                              fell RISER_JUMP ranks or more, or a member rose RISER_JUMP ranks or more into the top RISER_TOP); a
#                              page whose ranks did not move (or only swapped one place at the top) draws no rank chart. Its ranks are position facts over the subset's codes (layer 1 ranks among
#                              them), so a rank never counts a place the page does not name.
#   shares  (nested_circles)  each member's share of the subset's own total (kind share_of_subset_total: the total is a value fact over
#                              the subset's codes, each share a share fact over it, so layer 1 recomputes every share from the total),
#                              at the first and the last year, as two circles of true area: stands only where the measure adds up
#                              (summable: a row of the table outside the members holds at least their sum at both ends, and the value is
#                              no percent) and a member's share rose and another's fell by SHARE_MOVE or more (a new value, not the
#                              dumbbell's two ends again). Where it stands the members' simple mean (the level) is left off the page as a
#                              section (its facts stay: the lead still reads them): of parts of a whole the total and the shares tell, not
#                              an unweighted mean.
#   the subset: the members with a value at the first and at the last year any member has; its n is a fact (op n over its codes) the
#   sections print ("in these n members"), so a member left out for a missing end is said, never hidden.
# Where steps stands the members' small multiples are left off as a section too (one yearly chart a page; their facts stay, the page
# headline may print them), the movers' analysis (which said the largest mover's ranks) becomes the next riser's difference, and the
# lead (dek) says the last year's leader's change and the riser's climb (story.column.dek_head_*).
SUBSET_MIN = 6       # members the both-ends subset holds at least (the dumbbell's rows of the sample)
STEPS_MAX = 20       # members a rank-steps picture draws at most (its rows); more: no steps section
STEPS_YEARS = 4      # years the subset shares at least (as a chain): over two or three the dumbbell's two ends say the order already; the steps say when
RISER_TOP, RISER_JUMP = 3, 2
SHARES_MAX = 10      # members the nested circles draw at most (the leaf takes twelve): the largest shares at either end
STEPS_RUNS_W = 560   # px of the steps' picture (story.COLUMN_LOOK 960) its runs take, the rest the two ends' names and ranks
SHARE_MOVE = 0.05    # a share that moved this much (five points) or more, up and down, before the shares section stands


def ends_subset(q):
    """(y0, y1, codes): the first and the last year any member has a value, and the members with a value at both, sorted; None with
    fewer than SUBSET_MIN of them."""
    ys = sorted({y for s_ in q.panel.values() for y in s_})
    if len(ys) < 2: return None
    y0, y1 = ys[0], ys[-1]
    codes = sorted(c for c, s_ in q.panel.items() if y0 in s_ and y1 in s_)
    return (y0, y1, codes) if len(codes) >= SUBSET_MIN else None


def subset_n(q, sub):
    """The n fact of the subset: how many of its codes have a row at its first year (layer 1 counts them: op n)."""
    y0, _, codes = sub
    return {"op": "n", "table": q.table, "filter": {**q.fixed, q.by: list(codes)}, "by": q.by, "time": y0, "fmt": "n"}


def summable(q, y0, y1, codes):
    """Whether the members are parts of a whole (their values add up): the value format is no percent and a row of the table outside
    the members (its total, its whole) holds at least the members' sum at both ends; a rate or a per-head level never passes (an
    aggregate of rates stands far below the members' sum, a table of members alone has no such row)."""
    sfx = lambda fmt: (q.defs.get(fmt, {}).get("suffix") or "").strip()
    if "%" in sfx(q.fmts["value"]) or sfx(q.change) != sfx(q.fmts["value"]): return False   # a percent (its change is in points, not its own unit)
    totals = [sum(q.panel[c][y][0] for c in codes) for y in (y0, y1)]
    if min(totals) <= 0: return False
    for c in codes_of(q.rows, q.table, q.by, q.fixed):
        if c in q.panel: continue
        s_ = series(q.rows, q.table, q.by, c, q.fixed)
        if all(y in s_ and s_[y][0] >= t * (1 - 1e-9) for y, t in zip((y0, y1), totals)): return True
    return False


def column_steps(q, sub):
    """The steps section's finding (rank_steps over the subset's shared years), or None where the ranks at the top did not turn."""
    y0, y1, codes = sub
    if len(codes) > STEPS_MAX: return None
    years = sorted(set.intersection(*(set(q.panel[c]) for c in codes)))
    if len(years) < STEPS_YEARS or years[0] != y0 or years[-1] != y1: return None
    rank = lambda y: {c: 1 + sum(1 for d in codes if q.panel[d][y][0] > q.panel[c][y][0]) for c in codes}
    r0, r1 = rank(y0), rank(y1)
    lead0, lead1 = (min(codes, key=lambda c: (r[c], c)) for r in (r0, r1))
    jump = {c: r0[c] - r1[c] for c in codes}
    risers = [c for c in codes if c != lead1 and r1[c] <= RISER_TOP and jump[c] >= RISER_JUMP and q.panel[c][y1][0] > q.panel[c][y0][0]]
    riser = max(risers, key=lambda c: (jump[c], -r1[c], c)) if risers else None
    fell = -jump[lead0] >= RISER_JUMP   # the first year's leader fell two ranks or more (one place swapped at the top is the rank's own order)
    if not fell and riser is None: return None
    faller = lead0 if fell else min(codes, key=lambda c: (jump[c], c))
    if jump[faller] >= 0: return None
    rk = lambda c, y: f"st_{c.lower()}_{y}"
    pos = lambda c, y: {"op": "position", "table": q.table, "filter": {**q.fixed, q.by: list(codes)}, "by": q.by, "code": c, "time": y, "fmt": "n"}
    f = {rk(c, y): pos(c, y) for c in codes for y in years}
    f["sub_n"] = subset_n(q, sub)
    f["st_f0"], f["st_f1"] = q.value(faller, y0), q.value(faller, y1)   # the years the words name (the faller's two value facts)
    data = {"title": SW(q.head_name), "unit": q.unit, "name_kind": "place", "periods": [f"period:{q.table}:{y}" for y in years],
            "rows": [{"code": c, "cells": [q.panel[c][y][1] for y in years], "ranks": [f"fact:{rk(c, y)}" for y in years]} for c in codes],
            "accent": [c for c in (riser, faller) if c][:2]}
    title = T("story.steps.head", c=faller, y0="st_f0", y1="st_f1", a=rk(faller, y0), b=rk(faller, y1))
    so = T("story.steps.so" + ("_riser" if riser else ""), n="sub_n", c=faller, y0="st_f0", y1="st_f1", a=rk(faller, y0), b=rk(faller, y1),
           **({"r": riser, "x": rk(riser, y0), "z": rk(riser, y1)} if riser else {}))
    an = T("story.steps.an", c=faller, y0="st_f0", y1="st_f1", a="st_f0", b="st_f1")   # the faller's own values at the two ends (the ranks are the values')
    return {"id": "steps", "layer": "rank_steps", "kicker": T("story.steps.kicker"), "title": title, "so": so, "text": T("story.steps.how"), "analysis": an,
            "facts": f, "data": data, "about": [c for c in (faller, riser) if c], "riser": riser, "lead": lead1, "lead_was_first": lead0 == lead1,
            "rank": rk, "years": (y0, y1)}


def column_shares(q, sub):
    """The shares section's finding (nested_circles: each member's share of the subset's total at the two ends), or None where the
    measure does not add up or no share moved SHARE_MOVE both ways."""
    y0, y1, codes = sub
    if not summable(q, y0, y1, codes): return None
    tot = {y: sum(q.panel[c][y][0] for c in codes) for y in (y0, y1)}
    sh = {c: (q.panel[c][y0][0] / tot[y0], q.panel[c][y1][0] / tot[y1]) for c in codes}
    d = {c: sh[c][1] - sh[c][0] for c in codes}
    fell, rose = min(codes, key=lambda c: (d[c], c)), max(codes, key=lambda c: (d[c], c))
    if d[rose] < SHARE_MOVE or -d[fell] < SHARE_MOVE: return None
    top = max(codes, key=lambda c: (sh[c][1], c))   # the last year's largest share: said beside the two movers where it is a third member
    keep = sorted(codes, key=lambda c: (-max(sh[c]), c))[:SHARES_MAX]
    for c in (fell, rose, top):
        if c not in keep: keep = keep[:-1] + [c]
    fmt = q.fmts.get("share1") or "pct"
    f = {"sub_n": subset_n(q, sub)}
    for i, y in enumerate((y0, y1)):   # the subset's own total at each end: a value over its codes, the base every share is recomputed from
        f[f"sh_t{i}"] = {"table": q.table, "filter": {**q.fixed, q.by: list(codes)}, "time": y, "fmt": q.fmts["value"]}
    s0, s1 = (lambda c: f"sh0_{c.lower()}"), (lambda c: f"sh1_{c.lower()}")
    items = []
    for c in sorted(keep, key=lambda c: (-max(sh[c]), c)):
        f[f"sh_a_{c.lower()}"], f[f"sh_b_{c.lower()}"] = q.value(c, y0), q.value(c, y1)
        f[s0(c)] = {"op": "share", "a": f"sh_a_{c.lower()}", "b": "sh_t0", "fmt": fmt}   # (the kind, share_of_subset_total, is the finding's: layer 1 reads ops only)
        f[s1(c)] = {"op": "share", "a": f"sh_b_{c.lower()}", "b": "sh_t1", "fmt": fmt}
        items.append({"code": c, "a": f"fact:{s0(c)}.n", "b": f"fact:{s1(c)}.n", "a_text": f"fact:{s0(c)}", "b_text": f"fact:{s1(c)}"})
    data = {"title": ST("story.sh.chart"), "name_kind": "place", "items": items,
            "measures": {"a": {"name": [{"src": f"period:{q.table}:{y0}"}]}, "b": {"name": [{"src": f"period:{q.table}:{y1}"}]}},
            "accent": [c for c in dict.fromkeys((fell, rose))]}
    title = T("story.sh.head", fell=fell, rose=rose, s=s1(rose))
    third = top not in (fell, rose)
    so = T("story.sh.so" + ("_top" if third else ""), n="sub_n", fell=fell, a=s0(fell), b=s1(fell), rose=rose, c=s0(rose), e=s1(rose),
           **({"top": top, "g": s0(top), "h": s1(top)} if third else {}))
    an = T("story.sh.an", n="sub_n", y0="sh_t0", y1="sh_t1", a="sh_t0", b="sh_t1")   # the base itself: the subset's total at the two ends
    return {"id": "shares", "layer": "nested_circles", "kicker": T("story.sh.kicker"), "title": title, "so": so, "text": T("story.sh.how"), "analysis": an,
            "facts": f, "data": data, "about": [fell, rose], "kind": "share_of_subset_total"}


def steps_dek(q, st, facts):
    """The lead (dek) of a page that draws the steps: the last year's leader's value against its first year's, how much less or more,
    still first or first now, then the riser's climb to its last rank (story.column.dek_head_*); the facts it needs are added to `facts`."""
    y0, y1 = st["years"]
    h = st["lead"]
    v0, v1 = q.panel[h][y0][0], q.panel[h][y1][0]
    if v0 == v1: return None
    facts["dk_h0"], facts["dk_h1"] = q.value(h, y0), q.value(h, y1)
    facts["dk_hd"] = {"op": "minus", "a": "dk_h0" if v0 > v1 else "dk_h1", "b": "dk_h1" if v0 > v1 else "dk_h0", "fmt": q.change}
    head = T("story.column.dek_head_" + ("down" if v1 < v0 else "up") + ("_still" if st["lead_was_first"] else "_now"), h=h, y0="dk_h0", y1="dk_h1", a="dk_h0", b="dk_h1", d="dk_hd")
    r = st["riser"]
    if not r: return head + T("story.column.dek_end")
    facts["dk_r0"], facts["dk_r1"] = q.value(r, y0), q.value(r, y1)
    return head + T("story.column.dek_riser", r=r, a="dk_r0", b="dk_r1", p=st["rank"](r, y1))


def movers_more(q, mv, sub, said):
    """The movers' analysis where the steps say the ranks: the subset's n, and the next member that rose most (not one the movers' line
    names already: `said`) from its first value to its last, how much more (a minus of its two value facts)."""
    y0, y1, codes = sub
    up = [c for c in codes if c not in said and q.panel[c][y1][0] > q.panel[c][y0][0]]
    if not up: return None, {}
    c = max(up, key=lambda c: (q.panel[c][y1][0] - q.panel[c][y0][0], c))
    f = {"sub_n": subset_n(q, sub), "mx_a": q.value(c, y0), "mx_b": q.value(c, y1)}
    f["mx_d"] = {"op": "minus", "a": "mx_b", "b": "mx_a", "fmt": q.change}
    return T("story.mv.an_next", n="sub_n", c=c, a="mx_a", b="mx_b", d="mx_d"), f


def top_pulled(q, rk, sub):
    """The rank section's line where the top pulled away (the sample's first section): the highest as a multiple of the second and of the
    third, and every member after the third under the third's value; None where either multiple is no plain ratio."""
    _, y1, codes = sub
    at = sorted(codes, key=lambda c: (-q.panel[c][y1][0], c))
    if len(at) < 4: return None, {}
    a, b, c = at[:3]
    va, vb, vc = (q.panel[x][y1][0] for x in (a, b, c))
    if not (plain_times(q, va, vb) and plain_times(q, va, vc)) or vc <= q.panel[at[3]][y1][0]: return None, {}
    f = {"tp_1": q.value(a, y1), "tp_2": q.value(b, y1), "tp_3": q.value(c, y1)}
    f["tp_k12"] = {"op": "times", "a": "tp_1", "b": "tp_2", "fmt": q.fmts["times"]}
    f["tp_k13"] = {"op": "times", "a": "tp_1", "b": "tp_3", "fmt": q.fmts["times"]}
    return T("story.rank.top_pulled", a=a, b=b, c=c, v1="tp_1", v2="tp_2", v3="tp_3", k12="tp_k12", k13="tp_k13"), f


def lead_first(order, lead):
    """The column's sections in the order the page tells them (R14, 12-03): the section that holds the page's lead finding (the finding
    rank_findings took: its "section", the rank for the ends and the gap kinds, the members for the opposite movers) stands first, the
    others after it in `order`, and the level (the members' simple mean, no finding of the page's) last: a page that opens on the average
    opened on the one thing every member shares, where its headline says the members differ."""
    rest = [a for a in order if a != "level"]
    first = lead["section"] if lead["section"] in rest else rest[0]
    return [first] + [a for a in rest if a != first] + [a for a in order if a == "level"]


# The page's h1 (12-03 user: "follow SCMP: question or label headlines", plans/approvals.md; works/critic-1201/page-mock-1203/hero-chart/SPEC.md): a question
# ("which member's measure is highest and lowest?", "... changes most?") or a label ("the measure: each member"), never a number; the lead finding's
# sentence (its old title, a comparison with its numbers) opens the lead (dek) as its first sentence, the answer to the question. Where the lead
# finding states no comparison word or no number, or the measure's words are no plain words, the h1 stays that finding's sentence as before.
# the finding's kind picks the question; a kind with none (threshold) takes the label
H1_KIND = {"ends": "ends", "largest": "ends", "dominant": "ends", "concentration": "ends", "category_conc": "ends", "opposite": "opp", "few_against": "opp",
           "catch_up": "catch", "spread": "gap"}


COLON = chr(0xFF1A)   # the full-width colon a label lead is cut at (no CJK literal in leaf code: the word table holds the words)


def h1_question(q, lead, dek, key=None, subject=None, bind=None):
    """(h1, dek) for a column page: the question or the label as the h1, the lead finding's sentence plus the old lead as the dek (the answer, in its first
    sentence); None to keep both."""
    if not any(k == "f" for k, _ in lead["title"]) or q.head_name.startswith("<"): return None   # a measure with no reviewed short name is no words yet
    first = dek if isinstance(dek, str) else wording(dek)
    answer = wording(lead["title"]) + wording(T("story.column.dek_end"))
    if not WD.compares(answer): return None   # (12-05) the first sentence alone (the Rust question_lead check reads only it, label h1 too); on the template (the names and numbers not yet filled in), compounds that compare nothing read as nothing
    kind = H1_KIND.get(lead.get("kind"))
    # (12-05, early judges' readings: q3 ends-as-question 11 of 12 votes against the conclusion title) the two-ends finding (who is highest, who is lowest) keeps its
    # conclusion as the h1: no question over it; the label (a chase) and the questions of the other findings (a rise and a fall, a gap) stay
    if kind == "ends" and not key: return None
    # a thesis with two named sides is a label "measure: the chaser is after the leader" (the subject first, the one red; the second its own colour, R12's two-subject
    # exception): the names are the finding's own, in its order; a question stays for the findings with no clear two sides (the ends, the gap)
    two = list(dict.fromkeys(c for k, c in lead["title"] if k == "n"))[:2]
    if kind == "catch" and len(two) == 2 and not key:
        key, bind = "story.column.h1_label_catch", {"c": two[0], "l": two[1]}
        # the label names the chaser and the leader: the lead's first sentence does not say them again (12-04 q5: "X is chasing Y" over "X is chasing Y: the gap ..."); it goes on from the colon
        t = list(lead["title"])
        if len(t) > 4 and [k for k, _ in t[:3]] == ["n", "w", "n"] and t[3][0] == "w" and t[3][1].startswith(COLON) and (t[0][1], t[2][1]) == (two[0], two[1]):
            answer = wording([("w", t[3][1][1:].lstrip()), *t[4:]]) + wording(T("story.column.dek_end"))
    try:
        h1 = wording(T(key or ("story.column.h1_q_" + kind if kind else "story.column.h1_label"), m=subject or q.head_name, **(bind or {})))   # `key`: a page's own question (a composition's)
    except Refused:
        return None
    if any(ch.isdigit() for ch in h1): return None
    if not WD.compares(answer): return None   # (12-05) the catch label cut the chaser and leader off the sentence: what is left still compares
    # the old lead says the same thing again where every number it prints (the member count of its scope aside) is one the finding's sentence prints:
    # it goes then (a lead's repeat is a miss of the on-topic measure)
    facts = lambda parts: {m.split(".")[0] for m in re.findall(r"\{([a-z0-9_.]+)\}", parts) if not m.startswith("name")}
    old_facts = facts(first) - {"cp_all"}
    if old_facts and old_facts <= facts(answer): return h1, answer
    return h1, answer + first


def compose_column(q, by_id, order):
    """The single-column page of the findings `order` (column_order): the same facts, leaf data and knobs the arcs' sections use, with the
    column's own words (headline, lead, each section's headline and text) and its knobs (story_layout column; the rank without a share
    column and never folded). The page's headline is its finding (page_findings, rank_findings: the rank's two ends where no other
    finding stands), its lead the level's two means, its closing line the lagging arc's. Each section's headline is its
    own finding in one sentence with one number at most (column_heads)."""
    q.dots_max = COLUMN_DOTS   # every member a row of the dots, unless the charts before them drew those members (zoom_movers: the two
    # ends of the change order and the headline's first member, the rank's highest, the page's subject)
    sp = column_setpiece(q, by_id, order)
    if sp:   # the set-piece (SETPIECE map): the rank's section draws the map (its data, knobs and facts) in place of its bars; no map section
        mp, rk = by_id["map"], by_id["rank"]
        for k, v in mp["facts"].items():
            if k in rk["facts"] and rk["facts"][k] != v: raise Refused(f"findings: the fact {k} is declared two ways by two findings")
        by_id = {**by_id, "rank": {**rk, "layer": mp["layer"], "data": mp["data"], "facts": {**rk["facts"], **mp["facts"]}, "style": mp.get("style") or {}}}
        order = [a for a in order if a != "map"]
    found = page_findings(q, by_id, order)
    lead, _ = rank_findings(found)
    order = lead_first(order, lead)
    by_id = trim_cells(by_id, order, lead["about"][0])   # the grid draws the members the page names, then the ends (SM_DRAW)
    # (12-04) the both-ends subset's ranks over the years and its shares, where the data's shape gives them (column_steps, column_shares);
    # with the steps the small multiples go (one yearly chart a page), their facts kept for the headline
    sub = ends_subset(q)
    st = column_steps(q, sub) if sub else None
    shs = column_shares(q, sub) if sub else None
    facts_only = []
    if st and "members" in order and "movers" not in order: st = None   # the multiples stand in the movers' place (a small field): they stay the page's one yearly chart
    if st and "members" in order:
        order = [a for a in order if a != "members"]; facts_only.append("members")
        if lead["section"] == "members": lead = {**lead, "section": "steps"}   # the steps draw the lead's two members over the same years: they open the page (R14)
    subject = lead["about"][0]   # the member the page headline names first: the page's subject (red, the movers' kept row)
    if "movers" in order:
        before = [chart_members(by_id[a]["data"], set(q.panel)) for a in order[:order.index("movers")]]
        by_id = {**by_id, "movers": column_change_notes(q, zoom_movers(q, before, subject) | {"id": "movers"})}
    # every chart of the column carries a note that compares (the page's annotation rule): the small multiples' two ends said as their change,
    # the rank's highest against its lowest where its bars have no class notes (column_members_notes, column_rank_notes)
    if "members" in order: by_id = {**by_id, "members": column_members_notes(q, by_id["members"])}
    if not sp: by_id = {**by_id, "rank": column_rank_notes(q, by_id["rank"], by_id["rank"]["shows"][0]["when"])}
    chosen = [by_id[p] for p in order]
    facts, leaves, style = {}, {}, {}
    for c in chosen:
        for k, v in c["facts"].items():
            if k in facts and facts[k] != v: raise Refused(f"findings: the fact {k} is declared two ways by two findings")
            facts[k] = v
        leaves[c["layer"]] = {k: v for k, v in c["data"].items() if k != "footnote"} if c["layer"] in COLUMN_NO_FOOT else c["data"]
        for leaf, kv in (c.get("style") or {}).items(): style[leaf] = {**style.get(leaf, {}), **kv}
    for c in [by_id[a] for a in facts_only] + [x for x in (st, shs) if x]:   # a finding off the page as a section keeps its facts (the headline reads them); the new sections' own
        for k, v in c["facts"].items():
            if k in facts and facts[k] != v: raise Refused(f"findings: the fact {k} is declared two ways by two findings")
            facts[k] = v
    for k, v in (lead.get("facts") or {}).items():   # the finding's own facts (spread), declared once with the page's
        if k in facts and facts[k] != v: raise Refused(f"findings: the fact {k} is declared two ways by two findings")
        facts[k] = v
    style["story_layout"] = {"layout": "column"}
    if not sp:
        style["rankbar"] = {**style.get("rankbar", {}), "show_share": "off", "fold_over": 0}
        # the bar's three tones are named where they change: each class at its cut line ("40 and above" on the high side) after a swatch of
        # its tone (the leaf's legend row where the three have no room there)
        if style["rankbar"].get("cut_lines") == "on": style["rankbar"]["cut_labels"] = "classes"
    # the map may stand as tall as the sample's: its map is 648 px high in its 960 px box (a share of 0.675, the knob's next step up 0.7);
    # at the leaf's default 0.6 the height caps the scale and the members' land is drawn about a sixth smaller than the sample's
    if "map" in order or sp: style["member_map"] = {**style.get("member_map", {}), "max_h": COLUMN_MAP_TALL}
    # the dumbbell reads as the sample's: one made-up example row first (how to read a row; no member, no number), the two extreme rows' notes right of the plot, a row whose two dots
    # nearly meet drawn as a ring (explained in the legend; the data's notes are ledger entries, angle_movers), only the largest mover in the accent
    style["change_dots"] = {**style.get("change_dots", {}), "legend_example": "on", "end_notes": "on", "ring_when_close": COLUMN_RING, "highlight_one": "auto", **COLUMN_DOTS_STYLE}
    lv, rk = by_id["level"], by_id["rank"]
    ends = common_ends(q)
    y0, y1 = ends
    facts["cp_all"] = {"op": "count", "a": {"table": q.table, "filter": dict(q.fixed)}, "by": q.by, "time": y1, "fmt": "n",
                       "below": 2 * max(s_[y1][0] for s_ in q.panel.values()) + 1}
    pic, more = column_opening(q, facts, by_id, y1, None if lead["kind"] == "ends" else lead["title"])
    facts.update(more)
    # the column has a place for a picture between two sections, as the sample's band between the map and the rank: the opening's child
    # (subject.band_after, run_hero.py) draws a band of its etching to stand after the section before the rank (the map, else the level)
    # (with the set-piece the rank's section is the map: the band follows it, as the sample's band follows its map)
    if pic: pic["subject"] = {**pic["subject"], "band_after": max(0, order.index("rank") - (0 if sp else 1))}
    hi, lo = rk["about"]
    key = lambda c: f"r_{c.lower()}"
    facts["col_gap"] = {"op": "minus", "a": key(hi), "b": key(lo), "fmt": q.change}
    up = lv["why"]["up"]
    so = column_so(q, by_id, order, facts, {c["id"]: notes_used(c["data"]) for c in chosen}, list(more), sp, lead)   # each section's "so what" line (story.py prints it under the headline, the reading text under the picture)
    if "members" in order:   # the small multiples' line: how far the member that rose most (or fell least) went over the whole span, the
        # last value a multiple of the first (the cells draw the path between them; the headline gives the change), else the two values
        sm = by_id["members"]; c = sm["about"][0]; a, b = f"sm0_{c.lower()}", f"sm_{c.lower()}"
        v0, v1 = (q.panel[c][str(sm["facts"][k]["time"])][0] for k in (a, b))
        if plain_times(q, max(v0, v1), min(v0, v1)):
            facts["so_sm_k"] = {"op": "times", "a": b if v1 >= v0 else a, "b": a if v1 >= v0 else b, "fmt": q.fmts["times"]}
            so["members"] = T("story.column.so.sm_x_" + ("up" if v1 >= v0 else "down"), c=c, y0=a, y1=b, k="so_sm_k")
        else: so["members"] = T("story.column.so.sm_vs", c=c, y0=a, y1=b, a=a, b=b)
    ids = [c["id"] for c in chosen]
    def printed(sid, an_so_far):   # the multiples the page prints before section sid's analysis, in page order: each section's line, then its
        # analysis and its chart notes (the first printed keeps a comparison; a later section takes the next one); the opening caption first
        out = times_said(facts, keys=list(more))
        # (R14, 12-03) the level stands last on the page: its line (the mean's multiple) is fixed before the analyses and keeps the mean's
        # multiple, so a section's analysis before it takes the next comparison, as it did when the level stood first
        out |= times_said(facts, so.get("level"))
        for s_id in ids:
            out |= times_said(facts, so.get(s_id))
            if s_id == sid: break
            out |= times_said(facts, an_so_far.get(s_id))
            out |= times_said(facts, keys=[k for ks in notes_used(by_id[s_id]["data"]) for k in ks])
        return out
    an = column_analysis(q, by_id, order, facts, printed, lead)   # each section's analysis paragraph (two sentences of ledger numbers at most)
    if "members" in order:   # the small multiples' analysis: where the other end (the member that fell most, or rose least) started and ended
        lo_ = by_id["members"]["about"][1]
        an["members"] = T("story.an.members.ends", c=lo_, y0=f"sm0_{lo_.lower()}", y1=f"sm_{lo_.lower()}", a=f"sm0_{lo_.lower()}", b=f"sm_{lo_.lower()}")
    # the opening caption's multiple stands in the level's section: where the level's headline, line, analysis or chart notes print the same
    # comparison, the caption keeps its old words and its fact is not declared
    if pic and OPEN_K in more:
        lv_keys = [k for ks in notes_used(lv["data"]) for k in ks]
        if times_said(facts, keys=[OPEN_K]) & times_said(facts, T("story.column.level_" + ("up" if up else "down"), d="lv_d") + so.get("level", []) + an.get("level", []), lv_keys):
            facts.pop(OPEN_K)
            pic["caption"] = ST("story.opening.tally_one", all="cp_all", c=next(g["name"] for g in pic["caption"] if "name" in g))
    head_meta = {}
    heads, head_cmp = column_heads(q, by_id, order, facts, so, lead, sp, head_meta)
    if st and "movers" in order:   # the steps print the ranks the movers' analysis said: it says the next riser's difference and the subset's n
        said = set(by_id["movers"]["about"][:2]) | {subject}
        more_an, more_f = movers_more(q, by_id["movers"], sub, said)
        if more_an:
            facts.update(more_f); an["movers"] = more_an
    if shs and "rank" in order and not sp and not catch_led(lead):   # parts of a whole: the rank's line is how far the top pulled away (not the unweighted mean)
        tp, tp_f = top_pulled(q, by_id["rank"], sub)
        if tp and not any(k in facts and facts[k] != v for k, v in tp_f.items()):
            facts.update(tp_f); so["rank"] = tp
    sections = []
    for c in chosen:
        title, text = c["title"], c["text"]
        if c["id"] == "level": title = T("story.column.level_" + ("up" if up else "down"), d="lv_d")
        elif c["id"] in heads: title = heads[c["id"]]
        elif c["id"] == "map" and "mc_hi" in c["facts"]: title = T("story.column.map_head", hi="mc_hi")   # one number a headline (12-01)
        # each section's one reading line (under the chart, small and grey): only what neither the legend nor the class labels say, said once
        if c["id"] == "level": text = T("story.column.how.level")
        elif c["id"] == "map" and c["data"].get("classes"): text = T("story.column.how.map", y1=f"mp_{c['about'][0].lower()}")
        elif c["id"] == "rank" and sp:   # the map's reading line (its classes), as the map section printed it
            text = T("story.column.how.map", y1=f"mp_{by_id['map']['about'][0].lower()}") if c["data"].get("classes") else T("story.map.text", y1=f"mp_{by_id['map']['about'][0].lower()}")
        elif c["id"] == "rank":
            cuts = style.get("rankbar", {}).get("cut_lines") == "on"
            text = T("story.column.how.rank_map" if cuts and "map" in order else "story.column.rank_text", y=key(hi)) + (T("story.column.rank_red_tiers") if cuts and rank_key(title, c["data"]) else [])
        # the level's, the map's and the rank's reading line stand in the chart's legend (the leaf's data "how", wbkit.reading_line), not under
        # the picture as a note of their own (a judge read them as notes with no "so what"): the section keeps its "so what" line alone
        if c["id"] in ("level", "map", "rank", "members") and c["layer"] in COLUMN_HOW: leaves[c["layer"]] = {**leaves[c["layer"]], "how": segs(text)}
        if c["id"] == "rank" and not sp and c["layer"] in COLUMN_HOW and rank_key(title, c["data"]): leaves[c["layer"]] = {**leaves[c["layer"]], "key": rank_key(title, c["data"])}
        s_ = {"id": c["id"], "layer": c["layer"], "kicker": wording(c["kicker"]), "title": wording(title), "text": wording(text)}
        if c["id"] in head_cmp: s_["head_cmp"] = head_cmp[c["id"]]   # the headline's quantity relation (story.py marks the h2 data-cmp)
        if c["id"] in so: s_["so"] = wording(so[c["id"]])
        if c["id"] in an: s_["analysis"] = wording(an[c["id"]])
        if c is chosen[0] and pic: s_["picture"] = pic   # the opening picture's words and band stand on the page's first section (story.opening_caption)
        if sp and c["id"] == "rank": s_["setpiece"] = True
        sections.append(s_)
    # (12-04) the steps and the shares stand after the others, before the level; with the shares the level is no section (its facts stay)
    at = next((i for i, s_ in enumerate(sections) if s_["id"] == "level"), len(sections))
    for x in (st, shs):
        if not x: continue
        leaves[x["layer"]] = x["data"]
        new = {"id": x["id"], "layer": x["layer"], "kicker": wording(x["kicker"]), "title": wording(x["title"]), "text": wording(x["text"]),
               "so": wording(x["so"]), "analysis": wording(x["analysis"])}
        if lead["section"] == x["id"]:   # the lead's section opens the page: the opening picture's words move to it, its band one section down
            first = sections[0]
            if first.get("picture"):
                new["picture"] = first.pop("picture")
                if "band_after" in new["picture"].get("subject", {}): new["picture"]["subject"]["band_after"] += 1
            sections.insert(0, new); at += 1
        else:
            sections.insert(at, new); at += 1
    if shs and any(s_["id"] == "level" and not s_.get("picture") for s_ in sections):
        sections = [s_ for s_ in sections if s_["id"] != "level"]
        leaves.pop(lv["layer"], None); style.pop(lv["layer"], None)
    # (12-04) what may be a section (on_topic): the members' simple average stands only where the thesis is about the average, which no finding kind is; its
    # facts stay declared (as with the shares above) and the lead paragraph's two means are the page's own words, not a section
    kept, _ = on_topic(ON_MEMBER_YEAR, [s_["id"] for s_ in sections], lead["section"])
    gone = [s_ for s_ in sections if s_["id"] not in kept]
    if gone:
        sections = [s_ for s_ in sections if s_["id"] in kept]
        for s_ in gone:
            if not any(x["layer"] == s_["layer"] for x in sections): leaves.pop(s_["layer"], None); style.pop(s_["layer"], None)
    sections = column_extra(q, by_id, sections, leaves, style, facts, lead, st or shs)   # (12-07) a page of fewer than COLUMN_MIN_SECTIONS: more findings of the request's own
    for s_ in sections:   # (R15) the candidates of the big-number block under each section (story.py block_cells picks)
        cand = column_block(s_["id"], facts, by_id)
        if cand: s_["block"] = cand
    if shs: style["nested_circles"] = {**style.get("nested_circles", {}), "ink": "grey_grey"}
    if st:   # the runs share what the column's picture width leaves beside the two ends' labels (STEPS_RUNS_W), an even px each, within the knob's range
        style["rank_steps"] = {**style.get("rank_steps", {}), "step_w": max(40, min(90, 2 * (STEPS_RUNS_W // (2 * len(st["data"]["periods"])))))}   # the two periods in grey and ink: red stays the headline's
    # the lead's second sentence (G1, 11-28): what the mean hides, as a number where one stands: the highest member (the headline's first
    # name) as a multiple of the lowest at the rank's year (the rank's own end-note fact where it declares the same), else the words alone
    # (12-04) a page that draws the steps leads with the last year's leader and the riser (steps_dek) instead
    dek = steps_dek(q, st, facts) if st else None
    if dek is None:
        # (12-04) the lead paragraph no longer sets the two means against the spread (the average is no section): it gives the answer the thesis asks for,
        # the first section's finding sentence. A rank section says it as its headline under the scope ("N members, the highest is ... than the lowest"); any
        # other first section as its "so what" line. (The page's headline is the thesis; no section prints the lead's words again.)
        first = sections[0]
        # (12-05) the catch-up's rank headline is the riser's place, not the chase: the lead's answer under the scope is the chase's own sentence (the lead's head)
        said = wording(T(lead["head"][0], **lead["head"][1])) if catch_led(lead) and first["id"] == "rank" and lead.get("head") else first["title"]
        if first["id"] == "rank" or not first.get("so"): dek = wording(T("story.column.dek_scope", all="cp_all")) + said + wording(T("story.column.dek_end"))
        else: dek = first["so"]
    picks = [s_["id"] for s_ in sections]
    h1 = h1_question(q, lead, dek)
    column_beats(q, sections, head_meta, facts, leaves, h1[0] if h1 else wording(lead["title"]), h1[1] if h1 else (dek if isinstance(dek, str) else wording(dek)), lead)
    # the h1 and the lead as the page ends up having them are set in compose, after the opening's scene is picked (scene_pick reads the headline's names
    # and words from the title, which stays the finding's sentence until then): `h1_pending`
    return {"facts": facts, "sections": sections, "leaves": leaves, "style": style, "title": wording(lead["title"]), "dek": dek if isinstance(dek, str) else wording(dek),
            "h1_pending": h1,
            "end": closing("lagging", facts, True), "closing_pending": closing_options(found, lead, picks),
            "arc": {"id": "column", "picks": picks, "why": None, "findings": finding_readings(lead, found)}}


# ---------------------------------------------------------------- the column's beats (12-05, designer review item 2)
# Every section of a column page was one skeleton (head, chart, two grey sentences), and a later section said again what an earlier line had.
# Three beats: the argument (head and chart), the turn (the big-number block, R15) and the aside (one chart, one note line, a lighter and
# smaller head). COLUMN_BEATS (on) turns on: (b) two neighbouring section heads never share a pattern (HEAD_CLASS: a comparison, a change or a
# rank; the sections with two heads in the table pick the other one), a head whose number the h1 or the lead prints takes its other head, and
# where it has none the section is an aside; (c) a grey sentence whose numbers are all ones the h1, the lead, the section's head or its chart's
# own labels print is dropped (a new number or a new comparison keeps it); (d) a change chart that draws again the members an earlier change
# chart drew (REPEAT_LINE, the repeat reading of mark_repeats) is an aside too. Off: the page as before, byte for byte.
COLUMN_BEATS = True
ASIDE_MAX = 2   # asides a page may have (the page keeps its argument sections)
CHANGE_CHARTS = ("change_dots", "small_multiples")
HEAD_CLASS = {"story.column.rank_title": "comparison", "story.column.rank_head_x": "comparison", "story.column.rank_head_above": "comparison",
              "story.column.rank_head_below": "comparison", "story.column.mv_head_x_up": "comparison", "story.column.mv_head_x_down": "comparison",
              "story.sm.head_x_up": "comparison", "story.sm.head_x_down": "comparison", "story.sm.head_split": "comparison",
              "story.column.mv_head_up": "change", "story.column.mv_head_down": "change", "story.sm.head_up": "change", "story.sm.head_down": "change",
              "story.sm.head_self": "change", "story.column.rank_head_catch": "change", "story.column.rank_head_spread_wider": "change",
              "story.column.rank_head_spread_narrower": "change", "story.column.rank_head_spread_pts_wider": "change",
              "story.column.rank_head_spread_pts_narrower": "change", "story.column.rank_head_catch_place": "rank", "story.column.map_head": "rank"}


def pick_heads(order, rkey, opts):
    """{section id: index of its head option} over the sections of `opts` ({sid: [option, ...]}, the preferred first): the first choice (the
    preferred heads first, in page order) with the fewest neighbouring sections of one HEAD_CLASS (the rank's class from its key `rkey`; a
    section with no class stands between). With the knob off, always the first."""
    ids = [x for x in order if x in opts]
    if not COLUMN_BEATS: return {x: 0 for x in ids}
    seq = [x for x in order if x in opts or x == "rank"]
    best = None
    for combo in itertools.product(*[range(len(opts[x])) if x in opts else [0] for x in seq]):
        at = dict(zip(seq, combo))
        cls = [HEAD_CLASS.get(opts[x][at[x]]["key"]) if x in opts else HEAD_CLASS.get(rkey) for x in seq]
        clash = sum(1 for a, b in zip(cls, cls[1:]) if a and a == b)
        if best is None or clash < best[0]: best = (clash, at)
    return {x: best[1][x] for x in ids}


def put_head(heads, cmp, facts, so, sid, o):
    """Section `sid`'s head as option `o` says: its words, its quantity relation, the facts it declares and the section's "so what" line it leaves."""
    heads[sid] = T(o["key"], **o["bind"])
    if o.get("cmp"): cmp[sid] = o["cmp"]
    else: cmp.pop(sid, None)
    facts.update(o.get("facts") or {})
    if "so" in o:
        if o["so"] is None: so.pop(sid, None)
        else: so[sid] = o["so"]


def num_keys(w):
    """The fact keys a wording string prints as numbers (its {key} slots; not a year, a name or the members' count, which the lead scopes)."""
    return [m for m in re.findall(r"\{([a-z0-9_.]+)\}", w or "") if not m.startswith("name.") and not m.endswith(".t") and m != "cp_all"]


def quantity_of(facts, k, seen=()):
    """A fact's quantity as the page prints it: two facts of one declaration (the same rows) or of one pair of operands in either order (a
    difference's sign is no new number) are one."""
    d = facts.get(k)
    if not isinstance(d, dict) or k in seen: return ("key", k)
    if d.get("op") in ("minus", "plus"):
        return (d["op"], tuple(sorted(repr(quantity_of(facts, d.get(x), seen + (k,))) for x in "ab")), d.get("fmt"))
    return ("fact", json.dumps(d, sort_keys=True))


def restates(facts, w, printed):
    """Whether the words print numbers and every one is a quantity of `printed`."""
    ks = num_keys(w)
    return bool(ks) and all(quantity_of(facts, k) in printed for k in ks)


def printed_by(facts, *words, leaf=None):
    """The quantities the given wordings and a chart leaf's labels (its fact references) print."""
    ks = [k for w in words for k in num_keys(w)] + (re.findall(r"fact:([a-z0-9_]+)", json.dumps(leaf, ensure_ascii=False)) if leaf else [])
    return {quantity_of(facts, k) for k in ks}


def so_repeats(facts, so, title, dek, exact=False):
    """Whether the so-what wording `so` only says what the h1 `title` or the lead `dek` says: the same sentence, or numbers that one of them prints exactly
    (exact) / that the two print between them (not exact: the test's reading of why a section has no so line)."""
    if so in (title, dek): return True
    sq = printed_by(facts, so)
    if not sq: return False
    if exact: return sq in (printed_by(facts, dek), printed_by(facts, title))
    return sq <= printed_by(facts, title, dek)


def drop_restating(facts, w, printed):
    """The wording `w` without its sentences that only say numbers `printed` has (None where none is left); sentences with a new number stay."""
    kept = [x for x in re.split(r"(?<=\u3002)", w) if x and not restates(facts, x, printed)]
    return "".join(kept) or None


def column_beats(q, sections, meta, facts, leaves, title, dek, lead):
    """(12-05) The column's beats, in place on `sections` (the page's section dicts, in page order; their leaves' data `leaves`): see COLUMN_BEATS above.
    A section that has its head's other option takes it; a section that cannot is an aside with its analysis and its block candidates gone;
    then each section's restating sentences go. `meta`: what column_heads picked among. The first section and the lead's stay arguments."""
    if not COLUMN_BEATS: return
    top = printed_by(facts, title, dek)
    opts, pick = meta.get("opts") or {}, meta.get("pick") or {}
    ids = [s_["id"] for s_ in sections]
    cls = lambda sid: HEAD_CLASS.get(opts[sid][pick[sid]]["key"]) if sid in opts and sid in pick else HEAD_CLASS.get(meta.get("rkey")) if sid == "rank" else None
    asides = 0
    for n, s_ in enumerate(sections):
        if n == 0 or s_["id"] == lead.get("section"): continue
        sid = s_["id"]
        if not restates(facts, s_["title"], top): continue
        near = {cls(ids[m]) for m in (n - 1, n + 1) if 0 <= m < len(ids)} - {None}
        for i, o in enumerate(opts.get(sid, [])):
            w = wording(T(o["key"], **o["bind"]))
            if i == pick.get(sid) or restates({**facts, **(o.get("facts") or {})}, w, top) or HEAD_CLASS.get(o["key"]) in near: continue
            for k in ((opts[sid][pick[sid]].get("facts") or {}) if sid in pick else {}): facts.pop(k, None)
            heads, hcmp, so = {}, {}, {}
            put_head(heads, hcmp, facts, so, sid, o)
            s_["title"] = wording(heads[sid]); pick[sid] = i
            if sid in hcmp: s_["head_cmp"] = hcmp[sid]
            else: s_.pop("head_cmp", None)
            if "so" in o:
                if so.get(sid): s_["so"] = wording(so[sid])
                else: s_.pop("so", None)
            break
        else:
            if asides < ASIDE_MAX: s_["beat"] = "aside"; asides += 1
    seen = []
    for s_ in sections:
        ch = chart_members(leaves[s_["layer"]], set(q.panel)) if s_["layer"] in CHANGE_CHARTS else set()
        if ch and s_["layer"] in CHANGE_CHARTS and seen and s_.get("beat") != "aside" and asides < ASIDE_MAX and s_ is not sections[0] and s_["id"] != lead.get("section") \
                and max(overlap(ch, e) for e in seen) >= REPEAT_LINE:
            s_["beat"] = "aside"; asides += 1
        if ch: seen.append(ch)
    for s_ in sections:
        if s_.get("beat") == "aside": s_.pop("block", None)   # (12-05) an aside keeps its analysis sentences that say a new number, only the restating ones go
        printed = printed_by(facts, title, dek, s_["title"])   # (12-05) h1, lead and this head only: a number the chart's labels print is not a number the words have said
        so = s_.get("so")   # (12-05, 68) the so-what line goes only where it is the lead's or the h1's own sentence, or prints exactly the numbers one of them prints
        if so and so_repeats(facts, so, title, dek, exact=True): s_.pop("so")
        if s_.get("analysis"):
            kept = drop_restating(facts, s_["analysis"], printed)
            if kept: s_["analysis"] = kept
            else: s_.pop("analysis")


# ---------------------------------------------------------------- the column's more sections (12-07)
# A column page told by what the data holds in a field with no asked place (rank, movers, the small multiples) came out at one or two sections once the
# average (not a finding), the map (set-piece or sparse) and the movers or the multiples (one yearly chart a page) went: 850-2200 px against the
# skeleton pages' 3400-3700. The page keeps its sections and, below COLUMN_MIN_SECTIONS, takes more of the request's own candidates by the data's shape:
# the first of COLUMN_EXTRA, in that order, that the request holds and whose picture is a device the page has not drawn (a layer once; the opening's
# etching of the change or the level stands for the rank slope, the dots, the rank bars, the map), that says no number the page printed (a headline that prints only those) and whose facts do not clash with the page's. Nothing is read off a number: a candidate is
# the angle's own section (its headline, its text, its notes, its facts); the page's rows, facts and checks are as for any section.
COLUMN_MIN_SECTIONS = 4
COLUMN_EXTRA = ("below", "tiles", "map", "spread")   # who is under the line, where the high ones lie (tiles, else the map), the lowest at the start caught up: the pictures the column layout holds (story.COLUMN_LAYERS) whose colours keep one meaning (the two ends, pair_bars, paint the accent for two members and are left out)


def wl_moves(q, c):
    """Whether every row of a spread finding's two columns moves the way its column says at the places the page prints (the leaf refuses a row of the
    falling column that does not fall once its two values are printed, winners_losers): each row's two value facts read off the panel, rounded as the format rounds."""
    def at(key):
        d = c["facts"].get(key[len("fact:"):]) or {}
        code, t = (d.get("filter") or {}).get(q.by), str(d.get("time"))
        fd = q.defs.get(d.get("fmt")) or {}
        v = q.panel.get(code, {}).get(t)
        return None if v is None else round(v[0] * float(fd.get("scale", 1)), int(fd.get("dec", 0)))
    for col, sign in (("up", 1), ("down", -1)):
        for r in (c["data"].get(col) or {}).get("rows") or []:
            a, b = at(r["a"]), at(r["b"])
            if a is None or b is None or (b - a) * sign <= 0: return False
    return True


def column_extra(q, by_id, sections, leaves, style, facts, lead, own):
    """`sections` with up to COLUMN_MIN_SECTIONS - len(sections) more (column_extra's rule above), their leaves, style and facts declared in place; the
    page's own when it already has COLUMN_MIN_SECTIONS or more. `own`: the steps or the shares the page drew (they stand in for the movers and the multiples)."""
    if len(sections) >= COLUMN_MIN_SECTIONS: return sections
    used = {s_["layer"] for s_ in sections}
    printed = set()
    for s_ in sections:
        for w in (s_.get("title"), s_.get("so"), s_.get("analysis")):
            if isinstance(w, str): printed |= printed_by(facts, w)
    out = list(sections)
    at = next((i for i, s_ in enumerate(out) if s_["id"] == "level"), len(out))
    for sid in COLUMN_EXTRA:
        if len(out) >= COLUMN_MIN_SECTIONS: break
        c = by_id.get(sid)
        if not c or c["layer"] in used or any(s_["id"] == sid for s_ in out): continue
        if any(k in facts and facts[k] != v for k, v in c["facts"].items()): continue
        if sid == "spread" and not wl_moves(q, c): continue
        title, text = wording(c["title"]), wording(c["text"])
        if restates(facts, title, printed): continue
        anns = unsaid(c.get("anns"), c["title"], c["text"])
        data = {k: v for k, v in c["data"].items() if k != "footnote"} if c["layer"] in COLUMN_NO_FOOT else dict(c["data"])
        if anns: data = {**data, "notes": anns}
        facts.update(c["facts"])
        leaves[c["layer"]] = data
        for leaf, kv in (c.get("style") or {}).items(): style[leaf] = {**style.get(leaf, {}), **kv}
        if c["layer"] == "unit_grid": style["unit_grid"] = {**style.get("unit_grid", {}), "accent_when": "grey"}   # the lit members are not the page's object: the page's grey (one colour, one meaning), keyed by words
        out.insert(at, {"id": sid, "layer": c["layer"], "kicker": wording(c["kicker"]), "title": title, "text": text})
        at += 1; used.add(c["layer"]); printed |= printed_by(facts, title)
    return out


def column_block(sid, facts, by_id):
    """(12-05, R15) The candidates for the big-number block under the column's section `sid`, in order of preference: [{"fact": key, "label": {"word", fills}}],
    each a fact of this section's finding (declared already, no new fact) with the word table's plain label of that kind (story.big.*, no number in it), the
    label always naming the member the number is of ("subject": the section's finding's subject; a label with no name is never offered):
      rank    the highest as a multiple of the lowest (so_rk_k, else the map's two ends mx), then the highest's value, then the lowest's;
      movers  the largest mover's change (mv_dbig, or so_mv_d when it fell) says "its change, moved most";
      map     the map's two ends as a multiple (mx).
    story.py prints the first whose number the h1, the lead and the section's headline do not print, at most two a page, none after the last section."""
    def times(k): return (facts.get(k) or {}).get("op") == "times"
    def cand(k, word, who, **fill): return {"fact": k, "subject": who, "label": {"word": word, "name": who, **fill}}
    year = lambda k: {"year": {"src": f"fact:{k}.t.y"}}
    out = []
    if sid == "rank" and "rank" in by_id:
        hi, lo = by_id["rank"]["about"][:2]; key = lambda c: f"r_{c.lower()}"
        if times("so_rk_k"): out.append(cand("so_rk_k", "story.big.ratio", hi))
        if times("mx") and by_id.get("map"): out.append(cand("mx", "story.big.ratio", by_id["map"]["about"][0]))
        if key(hi) in facts: out.append(cand(key(hi), "story.big.hi", hi, **year(key(hi))))
        if key(lo) in facts: out.append(cand(key(lo), "story.big.lo", lo, **year(key(lo))))
    elif sid == "movers" and "movers" in by_id:
        big = by_id["movers"]["about"][0]
        for k in ("mv_dbig", "so_mv_d"):
            if k in facts: out.append(cand(k, "story.big.moved", big)); break
    elif sid == "map" and times("mx") and by_id.get("map"):
        out.append(cand("mx", "story.big.ratio", by_id["map"]["about"][0]))
    return out


def column_heads(q, by_id, order, facts, so, lead, sp=None, meta=None):
    """({section id: template parts}, {section id: its quantity relation}) of the column's section headlines that are their own finding in
    one sentence, one number at most (12-01, program-gaps-fix-1201 section 3: a headline read its numbers out, "from a to b"):
      rank     the highest member as a multiple of the lowest (a times fact of the rank's two value facts, marked data-cmp times) where
               it is a plain ratio printing at most TIMES_CAP and neither the rank's notes nor its line prints that multiple; else the
               old gap (col_gap, marked data-cmp diff: the highest less the lowest);
      movers   the largest mover's change as a multiple of the members' mean change where the line under it opens on that multiple
               (so_mv_k; the line keeps its second sentence), else who moved most since the first period and by how much;
      members  where the page took the opposite movers (the h1 prints their two changes): the riser alone and its last value; otherwise
               the riser's change as a multiple of the faller's the same way (times of dhi and dlo), else one change.
    Where the page took the opposite movers the rank's headline sets the h1's two members against each other at the rank's year (their
    gap, marked diff), so the one chart that draws every member holds the subject in red and the other end in ink (story.accent_only).
    Every headline prints one number (story.py's title test).
    The rank's multiple, when printed here, is not said again in the lead (compose_column dek)."""
    heads, cmp, rkey, opts = {}, {}, None, {}
    rk = by_id["rank"]; hi, lo = rk["about"]; ry = rk["shows"][0]["when"]
    key = lambda c: f"r_{c.lower()}"
    vh, vl = q.panel[hi][ry][0], q.panel[lo][ry][0]
    x = {"op": "times", "a": key(hi), "b": key(lo), "fmt": q.fmts["times"]}
    said = times_said(facts, so.get("rank")) | {t for ks in notes_used(rk["data"]) for t in times_said(facts, keys=ks)}
    pa, pb = lead["about"][:2] if lead["kind"] == "opposite" else (None, None)
    top_at = sorted(q.panel, key=lambda c: (-q.panel[c][ry][0], c))
    if catch_led(lead) and len(top_at) > 1 and top_at[0] == lead["about"][1] and q.panel[top_at[0]][ry][0] != q.panel[top_at[1]][ry][0]:
        # (12-05, 68 on q5) the h1 names the chase and the lead says its gap: the rank's headline is another finding, the riser's place among them all with the
        # leader on top (the bars rank them; the analysis says where the two stood at the first period); one number, no relation of two facts
        rs, ld = lead["about"][:2]
        facts["rk_hp"] = {"op": "position", "table": q.table, "filter": {**q.fixed, q.by: sorted(q.panel)}, "by": q.by, "code": rs, "time": str(ry), "fmt": "n"}
        heads["rank"] = T("story.column.rank_head_catch_place", riser=rs, lead=ld, p="rk_hp"); rkey = "story.column.rank_head_catch_place"
    elif lead.get("head") and lead["section"] == "rank":   # the lead is a gap story (catch_up, spread): the rank's headline is its judgement, its verb the gap's way (closes, widens)
        wk, bind, rel = lead["head"]
        heads["rank"] = T(wk, **bind); cmp["rank"] = rel; rkey = wk
    elif pa and key(pa) in facts and key(pb) in facts and q.panel[pa][ry][0] != q.panel[pb][ry][0]:
        # the page headline's two members (its subject first) at the rank's year: the subject red and the other end in ink in the one
        # chart that ranks them all (story.accent_only reads both from this headline), their gap the one number (marked diff)
        top, low = (pa, pb) if q.panel[pa][ry][0] > q.panel[pb][ry][0] else (pb, pa)
        facts["rk_hd"] = {"op": "minus", "a": key(top), "b": key(low), "fmt": q.change}
        rkey = "story.column.rank_head_" + ("above" if top == pa else "below"); heads["rank"] = T(rkey, a=pa, b=pb, d="rk_hd")
        cmp["rank"] = {"rel": "diff", "a": f"fact:{key(top)}", "b": f"fact:{key(low)}"}
    elif sp != "map" and plain_times(q, vh, vl) and capped(q, vh, vl) and ("times", basis({**facts, "rk_hx": x}, ["rk_hx"])) not in said:
        facts["rk_hx"] = x
        heads["rank"] = T("story.column.rank_head_x", hi=hi, lo=lo, k="rk_hx"); rkey = "story.column.rank_head_x"
        cmp["rank"] = {"rel": "times", "a": f"fact:{key(hi)}", "b": f"fact:{key(lo)}"}
    else:
        heads["rank"] = T("story.column.rank_title", hi=hi, lo=lo, gap="col_gap"); rkey = "story.column.rank_title"
        cmp["rank"] = {"rel": "diff", "a": f"fact:{key(hi)}", "b": f"fact:{key(lo)}"}
    if "movers" in order:
        mv = by_id["movers"]; big = mv["about"][0]; k0 = f"mv_a_{big.lower()}"
        y0, y1 = common_ends(q)
        up = q.panel[big][y1][0] > q.panel[big][y0][0]
        size = "mv_dbig" if up else "so_mv_d"
        lead_x = T(f"story.column.so.mv_x_{'up' if up else 'down'}", c=big, d=size, k="so_mv_k")
        full = so.get("movers")
        o = []
        if "so_mv_k" in facts and so.get("movers", [])[:len(lead_x)] == lead_x:
            o.append({"key": "story.column.mv_head_x_" + ("up" if up else "down"), "bind": dict(c=big, k="so_mv_k"),
                      "cmp": {"rel": "times", "a": f"fact:{size}", "b": "fact:lv_d"}, "so": so["movers"][len(lead_x):] or None})
        if k0 in facts and size in facts:
            o.append({"key": "story.column.mv_head_" + ("up" if up else "down"), "bind": dict(y0=k0, c=big, d=size), "cmp": None, "so": full})
        if o: opts["movers"] = o
    sm = by_id.get("members") if "members" in order else None
    if sm and "dhi" in sm["facts"]:
        a, b = sm["about"]
        y0, y1 = sm["facts"][f"sm0_{a.lower()}"]["time"], sm["facts"][f"sm_{a.lower()}"]["time"]
        dh, dl = (q.panel[c][y1][0] - q.panel[c][y0][0] for c in (a, b))
        va, vb = q.panel[a][y1][0], q.panel[b][y1][0]
        top, low = (a, b) if va >= vb else (b, a)
        if lead["kind"] == "opposite":
            # the h1 prints both changes and the rank sets the two against each other: the section names the page's subject alone (red
            # in its cell, no second dark mark), what it did (rose) and where it got to, the one number (its last value; the h1 prints the changes); its line keeps its own comparison
            opts["members"] = [{"key": "story.sm.head_self", "bind": dict(y0=f"sm0_{a.lower()}", c=a, v=f"sm_{a.lower()}"), "cmp": None}]   # a judgement: the riser rose to its last value (a is the opposite pair's riser); the h1 prints its change, so the head does not print it again
        elif dh > 0 > dl: opts["members"] = [{"key": "story.sm.head_split", "bind": dict(hi=a, lo=b, dhi="dhi"), "cmp": None}]
        else:
            up = dl > 0   # both rose (the riser more), else both fell (the faller more)
            big, small = (dh, dl) if up else (-dl, -dh)
            o = []
            if plain_times(q, big, small) and capped(q, big, small):
                o.append({"key": "story.sm.head_x_" + ("up" if up else "down"), "bind": dict(hi=a, lo=b, k="sm_hx"),
                          "facts": {"sm_hx": {"op": "times", "a": "dhi" if up else "dlo", "b": "dlo" if up else "dhi", "fmt": q.fmts["times"]}},
                          "cmp": {"rel": "times", "a": "fact:" + ("dhi" if up else "dlo"), "b": "fact:" + ("dlo" if up else "dhi")}})
            o.append({"key": "story.sm.head_" + ("up" if up else "down"), "bind": dict(hi=a, lo=b, dhi="dhi", dlo="dlo"), "cmp": None})
            opts["members"] = o
    pick = pick_heads(order, rkey, opts)
    for sid in (x for x in ("movers", "members") if x in pick):
        put_head(heads, cmp, facts, so, sid, opts[sid][pick[sid]])
    if meta is not None: meta.update(opts=opts, pick=pick, rkey=rkey)
    return heads, cmp


def as_fill(page):
    """The composed page as the part of a fill it adds: the spec's facts, sections and leaf data, and nothing else (the flow
    refuses any other key: the rows, the formats and the names are layer 1's, next_run story_page). A page with no closing line
    (a composition of one member, parts_story.compose) gives none."""
    hero = {"leaves": page["leaves"], **({"style": page["style"]} if page.get("style") else {})}   # a leaf's knobs the part names (dot_strip periods)
    return {"knobs": {"spec": {"facts": page["facts"], "sections": page["sections"], "hero": hero,
                               "title": page["title"], "dek": page["dek"], **({"end": page["end"]} if page.get("end") else {}), "intent": intent(page)}}}


def intent(page):
    """The page's declared layout (knobs.spec.intent), which layer 1 measures back from the published page (next_run layout_check):
    the layout its root names (column for the single column, arc for any other, story.py story_page), the most sections one row may
    hold (one in the single column; two where two narrow pictures may pair), that it opens with its opening slot's picture (or what
    stands in for it), and its sections' ids in order."""
    column = (page.get("style") or {}).get("story_layout", {}).get("layout") == "column"
    return {"layout": "column" if column else "arc", "columns": 1 if column else 2, "opening": page.get("opening", True), "sections": [s["id"] for s in page["sections"]]}


def answer(r):
    """One request's reply: the candidates, or the composed page; a refusal says why."""
    try:
        if r.get("mode") == "compose":
            return as_fill(compose(r))
        _, cands, dropped = candidates(r)
        out = {"candidates": [{k: c[k] for k in ("id", "angle", "layer", "score", "why", "summary")} for c in cands], "dropped": dropped}
        sk = cands[0].get("skeleton") if cands else None
        if sk:
            out["skeleton"] = sk["letter"]   # the skeleton the page is built as: layer 1 keeps it as its domain's last (a later request's last_skeleton)
            out["fixed_order"] = True        # every candidate, in this order, is the only picks the compose takes (compose: a skeleton page)
        return out
    except Refused as e:
        return {"refused": [str(e)]}


def main():
    """One JSON request a line on stdin, one JSON reply a line on stdout (next_leaf's child protocol)."""
    for line in sys.stdin:
        if not line.strip(): continue
        try:
            r = json.loads(line)
        except ValueError as e:
            out = {"refused": [f"findings: the request is not JSON: {e}"]}
        else:
            out = answer(r) if isinstance(r, dict) else {"refused": ["findings: the request is no object"]}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n"); sys.stdout.flush()


if __name__ == "__main__":
    main()
