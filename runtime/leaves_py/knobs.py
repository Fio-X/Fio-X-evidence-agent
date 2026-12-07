"""Writes knobs.json, the leaf registry layer 1 reads (src/next_leaf.rs, include_str!): every leaf node with its knobs as
prod.KNOBS (scmp's included) states them, whether it reserves room before the others draw, each group's layers in order,
and where each legacy node reads its older keys. A word knob also takes the words the prototype's own pages set
(page_knobs.json, each with its page and key); a page number off its range or step stops the writer instead of widening it.
KNOBS and the pages stay the sources: scripts/test_leaves_knobs.py fails when the file is stale, and a knob whose kind is
not plain (three numbers, a word among words, or a comma list of codes with no options and an empty default) stops the
writer instead of being guessed.
Run: python3 -I -B runtime/leaves_py/knobs.py [--pages <the prototype's page folder>]"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bubbles
import leader_notes
import prod
import rankbar
import run
import sankey
import scmp
import section_head
import stacked100
import line
import rank_lines
import dumbbell
import waterfall
import waffle
import stacked_area
import gap_axis
import winners_losers
import event_chain
import target_path
import pair_bars
import thesis_claims
import risk_notes
import small_multiples
import member_map
import change_dots
import rank_slope
import tile_map
import unit_grid
import glyph_row
import dot_strip
import nested_circles
import rank_steps
import scatter_diag
import change_diverge
import slope_open
import dumbbell_open
import tier_map_open
import ladder_open
import story
import findings

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "knobs.json")
PAGE_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "page_knobs.json")
# The prototype's pages with a hero, whose knob values the registry takes.
PAGES = ("page-gas-ring.json", "page-gas-scmp.json", "page-gas-scmp2.json")
# Where in the hero each legacy node reads its older keys (prod.knob's cfg): frame gets the hero (scmp.py, run.py),
# base the map's cfg, which is {**hero.data, style} (scmp.py MapFrame, prod.ml_base and the inset's sea).
READS = {"frame": [], "base": ["data"]}
# The page recipes, each a page's outermost composite node, in the order layer 1 tries them (src/next_run.rs leaf_page):
# the layers its page draws (its group's, bottom first; a ring page has no event records yet), the shape conditions its
# tables must meet, in the order they are checked (src/next_run.rs SHAPE_CONDITIONS), the charts the charts step must have
# drawn its main as (none: the shape alone decides), the program's picks over the shape and the claims (src/next_run.rs
# PICK_RULES), the few knobs it exposes, its page's time window (the two picks it runs between; none: each layer its own),
# the pairs of its layers that print the same measure by design (same_measure; none: no two may, src/next_run.rs
# page_checks), whether its page has a slot for the illustration strip (strip; none: no slot, layer 1 asks for no
# strip and holds the page to none; run.STRIP_SLOT names the pages that place one), and, on a column frame page, its main
# layer (main: the picture the page is built around, run.MAIN; none: the page is no column frame page), and the rows it
# wants beyond its main's when its shape is short of its without minimums (wants, WANTS below; none: the main's rows alone),
# and the most findings its findings step may tell (picks_max; none: layer 1's own most, next_run STORY_TOLD, four).
# A page of two or three asked places may be a short skeleton page (findings.py skeleton_page), which tells every section of
# its skeleton in order, up to SKELETON_SECTIONS of them: the recipes whose pages may be one take that many.
SKELETON_SECTIONS = len(findings.SKEL_SECTIONS)
PICKS_MAX = (3, 5)   # the range a picks_max lies in: the claims step's own bounds (src/next_flow.rs CLAIMS_MIN, CLAIMS_MAX)
RECIPES = [
    # one total, the block of a whole-to-parts plan whose sentence asserts the total (whole to parts): columns of it over the periods
    # the rows hold it at, or one big number for one period (total_columns.py). It answers no relation: layer 1 draws with it
    # only a block that reads another block's fetch (src/next_run.rs shared_drawn), picked by the rows' shape (one_total: the
    # table's own total row, or the sum of the fetched parts), and no other page tries it (next_run for_block)
    dict(name="total_columns", layers=["total_columns"], eats=["one_unit", "one_total"], charts=[], picks=[], exposes=[],
         main="total_columns", blocks_only=True),
    dict(name="scmp", layers=["map", "strip", "bignums", "notes"],
         eats=["annual", "years_2", "hub_origin", "one_unit", "others_single", "monthly_companion"], charts=[],
         picks=["change_focus"], exposes=[], window=["t0", "t1"], relation="Flow"),
    dict(name="ring", layers=["map", "ring", "callouts", "legend", "inset"],
         eats=["annual", "years_2", "hub_origin", "one_unit", "others_single", "monthly_companion"], charts=[],
         picks=["change_focus"], exposes=["frame.gap_dir", "frame.title_in", "ring.months", "ring.color", "names.font"],
         relation="Flow"),
    # a composition across places: one 100% bar per place of the main's sum-input fetch (its groups' input codes, the top
    # places by total, layer 1's cut), each bar's total printed beside it; before change and column, which would read the
    # main's totals alone, and only for a main the program fetched sum inputs for (composition_groups)
    # one place's whole and its parts (a block of a table its blocks share, next_run.rs composition_groups' one bar), as
    # steps that walk the whole: the sketch compare's pick over the one 100% bar (sketch.json: position 4 + the lead marked
    # 2 against length 3 + 2 - 1, the reader comparing segments), so it is tried first; the same rows and declaration as
    # composition's (node-bindings.json waterfall declares_as stacked100). Two places or more are not one whole: composition
    # only a block of a many-block page draws it (blocks_only, owner 11-16 08:4x item 10): a short page of one place's parts
    # keeps its 100% bar (composition)
    # a composition told as a story (owner 11-27: the q1 page's skeleton, an opening picture, a band, one section a picture): the whole as
    # one 100% bar (pooled over the places, or one place's own), the places' bars ranked by one part, or one place's sources over its uses;
    # findings.py parts_story writes the sections from the rows. Tried before the short composition pages; with no target row it goes
    # without has_target over one member and three findings (the whole; the places or the uses; the whole over the years; the parts ranked), else the short pages stand.
    # Its sections mix the composition's angles with a series angle over the members' totals (who moved most between the two ends:
    # findings.py angle_movers, the change dots), both on the rows the story input already holds
    # one_freq: the trend section's line leaf (an annual main holds one frequency, so it passes wherever annual does)
    # story_parts: the main holds a composition (src/next_run.rs story_parts), and the story input carries its parts, their rows and the
    # groups' reviewed names (story_parts_input), for one place also where its whole goes (story_uses_input)
    dict(name="composition_story", layers=list(story.COMPOSITION_LAYERS), eats=["annual", "one_freq", "one_unit", "composition_groups", "story_parts", "has_target"],
         without=dict(condition="has_target", members=1, findings=3, relations=[],
                      why="a composition has no target to run to: its story is the whole, how the places or the uses split it, the whole over the years and its parts ranked; three findings make the page"),
         charts=[], picks=[], exposes=[], strip=True, opening=True, relation="Composition"),
    dict(name="composition_steps", layers=["waterfall"], eats=["annual", "one_unit", "composition_groups", "one_whole"], charts=[],
         picks=[], exposes=[], main="waterfall", blocks_only=True, relation="Composition"),
    dict(name="composition", layers=["stacked100"], eats=["annual", "one_unit", "composition_groups"], charts=[], picks=[],
         exposes=[], main="stacked100", relation="Composition"),
    # a long page of sections (the sample page's shape: an opening picture, the thesis, the one-axis answer, sections each with its
    # kicker, conclusion title, text and one picture, the notes under it): the leaves are story.STORY_LAYERS and the sections, their
    # titles and texts are the request's (spec.sections), so the page is tried first for a request that carries a target (has_target:
    # a row the page runs to), before the one-line page of the same table. Layers print from the sections the flow writes.
    # With no target row (pj004-23, 11-23) the page is still tried first, without has_target, behind the minimums of "without": the
    # arcs that need no target ("happened", "lagging", findings.py ARCS) tell three findings of different kinds (a lead, the
    # finding its arc needs, one more), and the comparisons that say who lags (rank, members, map, findings.py MAP_MIN) need a
    # field of eight members at least; a smaller field or fewer findings goes on to the ordinary page
    dict(name="page_story", layers=list(story.SERIES_LAYERS), eats=["annual", "years_2", "one_place", "one_unit", "last_year", "two_ends", "has_target"],
         without=dict(condition="has_target", members=8, findings=3, relations=["Ranking"],
                      why="with no target: three findings of different kinds make an arc, eight members at least say who lags; a table step that kept a ranking (who lags, how far apart) holds the same years, so the arcs read it too"),
         charts=[], picks=[], exposes=[], strip=True, opening=True, relation="Change"),
    # (12-05) the short field: two or three members and no target (a question of two or three places over ten years). page_story needs
    # eight members for its comparisons; this page tells three findings of its own over the rows already fetched (findings.py short
    # angles: who is highest, the lines over the years, how the gap between the two ends changed). It sits after page_story, so a field
    # of eight or a target still goes there, and before the plain pages.
    # (12-06) It wants every place of the main's table (all_places) beside its main, never as it: the main stays the two or three
    # places the question names (members_max caps it), and the fetched rows go only to the sections that need the whole (a rank
    # among all, an average, a strip of every member) as the request's field (src/next_run.rs wants_beside, field_input). A failed
    # fetch leaves the page as it was.
    dict(name="page_short3", layers=list(story.SHORT3_LAYERS), eats=["annual", "years_2", "one_place", "one_unit", "one_freq", "last_year", "two_ends", "has_target"],
         without=dict(condition="has_target", members=2, members_max=3, findings=3, relations=["Ranking"],
                      why="a field of two or three members with no target: the rank of the last year, the members' lines over the years and the gap between the two ends first and last make three findings"),
         wants=["all_places"], picks_max=SKELETON_SECTIONS, charts=[], picks=[], exposes=[], strip=False, opening=False, relation="Change"),
    # (12-06) the named field: a question about one place (a single series: sm2 Indonesia's population, sm5 Poland's GDP). The table's other
    # places are fetched beside it (wants all_places, src/next_flow.rs wanted_rows) and the page tells the named place set in the whole field
    # (findings.py named_field: where it stands among all and against their average, its own line, its gap to the average: two bars, or where it
    # crosses the average the two lines with the gap between them, the gap ribbon). It sits after
    # page_short3 (two or three named places keep their own rows) and before the plain pages; fewer than eight members after the fetch
    # (the table has no others) or fewer than three findings go on to one_line as before.
    dict(name="page_named", layers=list(story.SHORT3_LAYERS), eats=["annual", "years_2", "one_place", "one_unit", "one_freq", "last_year", "two_ends", "has_target"],
         without=dict(condition="has_target", members=8, findings=3, relations=["Ranking"],
                      why="one named place with the table's other places fetched beside it: its rank among all and its comparison with their average, its own line over the years and its gap to the average first and last make three findings"),
         wants=["all_places"], picks_max=SKELETON_SECTIONS, charts=[], picks=[], exposes=[], strip=False, opening=False, relation="Change"),
    # one country over the years (a table whose one place holds every row, the shape's two ends: one_country, two_ends): its line
    # from the earlier end to the later, its highest point the axis; the dek its own rise or fall between the two ends (owner
    # 11-14 16:0x item 2's line leaf; round 16: v3, r2v14, r2v17, r2v18 asked one place's change and had no page)
    dict(name="one_line", layers=["line"], eats=["annual", "one_freq", "years_2", "one_country", "one_unit", "last_year", "two_ends"],
         charts=["line"], picks=["changed"], exposes=[], main="line", relation="Change"),
    # two ends of a ten-year table: each place's change from t0 to t1 as signed bars (bars.measure change, set by layer 1),
    # and their notes, no map (11-22: readers took a map of the level at t1 for the change); a table of one year has no two
    # ends and goes on to column. It answers the Change relation (relation): a table step that kept another relation for the
    # main table (a ranking of the last year) goes on to column
    dict(name="change", layers=["bars", "leader_notes"],
         eats=["annual", "years_2", "one_place", "one_unit", "last_year", "two_ends"],
         charts=["choropleth", "horizontal_bar", "dumbbell", "line"], picks=["changed", "claim_marks"], exposes=[],
         main="bars", relation="Change"),
    # the same two ends as signed bars alone, no notes (owner 11-19 23:1x, for a place with no map point: an aggregate,
    # World Bank's regions and the world, the EU). Since change's notes stand at its bars (11-22), change takes those
    # places too and comes first, so no page reaches this recipe; it stays registered, a fallback
    dict(name="change_bars", layers=["bars"], eats=["annual", "years_2", "one_place", "one_unit", "last_year", "two_ends"],
         charts=["horizontal_bar", "dumbbell", "line"], picks=["changed", "claim_marks"], exposes=[], main="bars",
         relation="Change"),
    # one period across places: a year, or the half year or month most places have a value at (one_freq, last_year)
    # (11-13, v5 item 2: no map: it drew the bars' own values at their year; the notes point at the bars, run.bar_notes)
    dict(name="column", layers=["bars", "leader_notes"], eats=["one_freq", "one_place", "one_unit", "last_year"],
         charts=["choropleth", "horizontal_bar"], picks=["ranked", "claim_marks"], exposes=[], main="bars",
         relation="Ranking"),
    # the same period across places as the bars alone, no notes (for a place with no map point: an aggregate the question
    # names beside countries, the EU). Since column's notes stand at its bars (11-22), column takes those places too and
    # comes first, so no page reaches this recipe; it stays registered, a fallback
    dict(name="ranked_bars", layers=["bars"], eats=["one_freq", "one_place", "one_unit", "last_year"],
         charts=["horizontal_bar"], picks=["ranked", "claim_marks"], exposes=[], main="bars", relation="Ranking"),
    # a flow between two dimensions of one table (the registry's official pair, one unit) as a sankey across the column
    # page, under the page's header and over its source line; no notes yet (the column page's notes point at a map)
    dict(name="flow", layers=["sankey"], eats=["official_flow", "one_unit"], charts=[], picks=[], exposes=[], main="sankey",
         relation="Flow"),
    # the places' standing on every quantity of a many-block page whose blocks all rank places (名次对照; owner 11-14 16:0x
    # items 1 and 5): one column of ranks per block's table, a line per place the first block ranked. It eats blocks, so
    # layer 1 tries it only for the page over the blocks (src/next_run.rs leaf_request of_blocks) and no other page tries it
    dict(name="block_ranks", layers=["rank_lines"], eats=["one_freq", "one_place", "one_unit", "last_year", "blocks"], charts=[],
         picks=["ranked"], exposes=[], main="rank_lines", relation="Ranking"),
]
# The data relations a recipe declares it answers (recipes[].relation), by the names of src/shape_registry.rs RELATIONS: a
# recipe is passed over when the table step kept another for the main table, so a page never answers a relation the table
# step did not keep (a change asked is never drawn as a ranking); every recipe declares one (recipes), and a kept relation
# no recipe of the data's shape answers stops the page (src/next_run.rs leaf_request) rather than drawing another.
RELATIONS = ("Flow", "Composition", "Map", "Change", "Ranking", "Distribution")
# The rows a recipe may want beyond its main's (recipes[].wants), a closed list: "all_places" (every place of the main's table,
# the countries among them), "parent_aggregates" (the aggregates over them too), {"history_years": n} (the years before the
# main's, n in all, HISTORY_YEARS), {"companion": <one of RELATIONS>}. Layer 1 (src/next_flow.rs wanted_rows) fetches them once,
# only for a recipe whose shape is short of its without member minimum (src/next_run.rs wanted_by), or for a recipe with a
# member most (without.members_max) whose shape stands without its condition: that one reads them beside its main as the field,
# its main staying the places the question names (src/next_run.rs wants_beside); only a recipe that
# declares the same wants reads them (src/next_run.rs recipe_request). It fetches by all_places, so every list holds it; a
# companion want is refused until layer 1 fetches one, so nothing declared is silently left undone.
WANTS = ("all_places", "parent_aggregates", "history_years", "companion")
HISTORY_YEARS = (2, 30)
# The shape condition that lets a blocks-only recipe answer no relation (src/next_run.rs ONE_TOTAL): a total block's page is picked
# by its rows' shape alone.
SHAPE_ONLY = "one_total"
# The shape conditions each node of a recipe needs its tables to meet; a recipe's conditions hold every one its layers'
# nodes need. rankbar ranks rows of one year (places, or a composition's categories: parts_story kinds), so it needs no one
# place dimension or latest year of its own; a recipe that ranks places states those conditions itself.
EATS = dict(map=["hub_origin", "one_unit"], ring=["monthly_companion"], callouts=[], legend=[], inset=[],
            bars=["one_place", "one_unit", "last_year"], bignums=["one_unit"], notes=["hub_origin", "one_unit"],
            strip=["monthly_companion"], section_head=[], rankbar=["annual", "one_unit"],
            bubbles=["one_place", "one_unit", "last_year"], bubble_key=["one_place", "one_unit", "last_year"],
            leader_notes=["one_unit"], sankey=["official_flow", "one_unit"], stacked100=["annual", "one_unit", "composition_groups"], part_whole=["annual", "one_unit", "composition_groups"],
            line=["one_freq", "one_unit"], rank_lines=["one_freq", "one_place"],
            dumbbell=["annual", "years_2", "one_place", "one_unit", "two_ends"],
            waterfall=["annual", "one_unit", "composition_groups"],
            waffle=["annual", "one_unit", "composition_groups"], stacked_area=["one_freq", "one_unit", "composition_groups"],
            gap_axis=["annual", "one_unit"], winners_losers=["one_unit"], event_chain=[], target_path=["annual", "one_unit"], pair_bars=["one_unit"], thesis_claims=[], risk_notes=[], small_multiples=["annual", "one_unit"], member_map=["annual", "one_unit"], change_dots=["annual", "one_unit"], rank_slope=["annual", "one_unit"], tile_map=["annual", "one_unit"], unit_grid=["annual", "one_unit"], glyph_row=["one_unit"], nest_area=["one_unit"], dot_strip=["annual", "one_unit"], gap_ribbon=["one_freq", "one_unit"], nested_circles=["one_unit"], rank_steps=["annual", "one_unit"], scatter_diag=["years_2", "one_unit"], change_diverge=["years_2", "one_unit"], slope_open=["years_2", "one_unit"], dumbbell_open=["years_2", "one_unit"], tier_map_open=["annual", "one_unit"], ladder_open=["annual", "one_unit"],
            total_columns=["one_unit", "one_total"])
# A node whose data a recipe builds from another shape than its own (EATS) states what it eats there (recipe -> node -> conditions):
# the composition's story draws its set-piece sankey (findings.py SETPIECE, parts_story flow_sankey) from the story parts' sources over
# their uses (story_parts brings them, each band a row of the uses' table), not from the official flow the flow recipe draws it from.
# Every other recipe that draws the node is held to EATS as before.
# The opening nodes findings.py opening_pick may put over a composition page's lead chart (OPEN_REPLACES holds part_whole, stacked100 and
# sankey): the two-period ones (slope_open, dumbbell_open) read two periods every member shares from the rows themselves (opening_shape
# refuses a shape that is not one), so the composition recipe, which eats no years_2, states only the unit there.
EATS_IN = dict(composition_story=dict(sankey=["story_parts", "one_unit"], slope_open=["one_unit"], dumbbell_open=["one_unit"]))
# The nodes whose dropped items are short notes (a note with no free place, beside the picture, not a mark of it): a page
# goes on without some of them, each kept in its ledger, when no more than a third of the layer's notes are dropped and none
# is the note of a place its headline names (user 11-05 10:2x (b)); a dropped item of any other node (a label on the main
# picture) still stops the page. Written into knobs.json as each recipe's "short_notes" (the layer and where in the page spec its
# notes are listed, a JSON pointer: its leaf data's key), so the flow reads the recipe, never a node name. Data, not a switch.
SHORT_NOTES = dict(leader_notes="notes")
# The nodes a node brings with it: every recipe that draws the node draws these right after it, in this order (a key to its
# marks), so no recipe can draw the marks without them; a recipe that names one itself refuses.
WITH = dict(bubbles=["bubble_key"])
# Which layers each page recipe binds external (P4a): the page tree core's bindings (runtime/page_tree/node-bindings.json
# "recipes") name them, each a layer of the recipe whose node the core binds external, and they are written into knobs.json
# as the recipe's "external"; the flow then declares them through the visual group's page tree generator and the leaf draws
# them from the geometry the core checked (run.py placed_layer). Every other layer of a recipe prints only from what the
# others put (PRINTS_ONLY); the flow fills none itself (P6), so a layer that is neither refuses here. Data, not a switch.
# The layers that put nothing into a page's request: each prints from what the recipe's other layers put.
PRINTS_ONLY = ["callouts", "legend", "inset", "bubble_key", *story.STORY_LAYERS]   # story: its sections are the request's (spec.sections)
BINDINGS_OF_CORE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "page_tree", "node-bindings.json")
# What a shape condition reads that an earlier one writes (src/next_run.rs): each list is one need, met by any condition in
# it standing before. A recipe that names the condition names one of each need first, or the condition can only refuse.
NEEDS = dict(monthly_companion=[["hub_origin"], ["one_unit"]], others_single=[["hub_origin", "one_place"]],
             last_year=[["one_place", "one_country"]], two_ends=[["last_year"]], story_parts=[["composition_groups"]])


def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def knob(node, name, t):
    default, choices, what = t
    if choices is None:  # a comma list of codes: the leaf checks each against what it draws (wbkit.knob, check_codes)
        if default == "":
            return dict(name=name, default=default, codes=True, what=what)
        raise SystemExit(f"{node}.{name}: {t!r} is a list of codes whose default is not empty")
    if num(default) and len(choices) == 3 and all(map(num, choices)):
        lo, hi, step = choices
        if not (lo <= default <= hi and step > 0):
            raise SystemExit(f"{node}.{name}: {t!r} is no range (it needs min <= default <= max and a step above 0)")
        return dict(name=name, default=default, min=lo, max=hi, step=step, what=what)
    if isinstance(default, str) and choices and all(isinstance(c, str) for c in choices) and default in choices:
        return dict(name=name, default=default, options=list(choices), what=what)
    raise SystemExit(f"{node}.{name}: {t!r} is neither a range (three numbers), a word among words nor a list of codes")


def page_values(folder):
    """Every knob value the prototype's pages set: hero.style, and each legacy node's keys where that node reads them."""
    out = []
    for f in PAGES:
        h = json.load(open(os.path.join(folder, f), encoding="utf-8"))["hero"]
        for node, kv in sorted(h.get("style", {}).items()):
            out += [dict(node=node, knob=k, value=v, at=f"{f} hero.style.{node}.{k}") for k, v in sorted(kv.items())]
        for node, path in sorted(READS.items()):
            cfg = h
            for p in path: cfg = cfg.get(p, {})
            out += [dict(node=node, knob=k, value=cfg[k], at=f"{f} hero.{'.'.join(path + [k])}") for k in prod.KNOBS[node] if k in cfg]
    return out


def take(nodes, pages):
    """The pages' values into the registry: a word joins its knob's options with where it was set; a number must be on
    its knob's range and step already."""
    for v in pages:
        k = next((k for k in nodes.get(v["node"], {}).get("knobs", []) if k["name"] == v["knob"]), None)
        if k is None:
            raise SystemExit(f"{v['at']}: no knob {v['node']}.{v['knob']} in KNOBS")
        if "options" in k and isinstance(v["value"], str):
            if v["value"] not in k["options"] or v["value"] in k.get("pages", {}):
                k.setdefault("pages", {}).setdefault(v["value"], []).append(v["at"])
                k["options"] += [v["value"]] * (v["value"] not in k["options"])
            continue
        n = (v["value"] - k["min"]) / k["step"] if "step" in k and num(v["value"]) else None
        if n is None or not (k["min"] <= v["value"] <= k["max"] and abs(n - round(n)) < 1e-6):
            raise SystemExit(f"{v['at']}: {v['value']!r} is off {v['node']}.{v['knob']} {({x: k[x] for x in k if x not in ('name', 'what')})}")


def table():
    columns = run.KINDS["column"][0]  # the column page's own layers and the chart leaves over its frame (run.LEAF_LAYERS)
    groups = dict(map=list(prod.MAP_ORDER), ring=list(scmp.RING_LAYERS), charts=list(prod.CHARTS), column=list(columns),
                  change=list(run.KINDS["change"][0]), flow=list(run.KINDS["flow"][0]), composition=list(run.KINDS["composition"][0]),
                  ranked_bars=list(run.KINDS["ranked_bars"][0]), change_bars=list(run.KINDS["change_bars"][0]), block_ranks=list(run.KINDS["block_ranks"][0]),
                  composition_steps=list(run.KINDS["composition_steps"][0]), total_columns=list(run.KINDS["total_columns"][0]), one_line=list(run.KINDS["one_line"][0]), page_story=list(run.KINDS["page_story"][0]), page_short3=list(run.KINDS["page_short3"][0]), page_named=list(run.KINDS["page_named"][0]), composition_story=list(run.KINDS["composition_story"][0]),
                  scmp=list(scmp.SCMP_LAYERS))
    reserve = {}
    for reg in (prod.MAP_LAYERS, scmp.RING_LAYERS, columns, scmp.SCMP_LAYERS):
        for n, (_, r) in reg.items():
            if reserve.setdefault(n, r is not None) != (r is not None):
                raise SystemExit(f"{n}: reserves in one group and not in another")
    names = sorted(set(prod.KNOBS) | {n for g in groups.values() for n in g})
    nodes = {n: dict(reserve=reserve.get(n, False), knobs=[knob(n, k, t) for k, t in prod.KNOBS.get(n, {}).items()]) for n in names}
    if set(READS) != set(prod.LEGACY):
        raise SystemExit(f"READS names {sorted(READS)}, prod.LEGACY {sorted(prod.LEGACY)}")
    take(nodes, json.load(open(PAGE_OUT, encoding="utf-8")))
    for n, eats in EATS.items():
        nodes[n]["eats"] = list(eats)
    core = json.load(open(BINDINGS_OF_CORE, encoding="utf-8"))
    core_external = {n for n, e in core["nodes"].items() if e.get("binding") == "external"}
    if not core_external <= set(nodes):
        raise SystemExit(f"the page tree core binds {sorted(core_external - set(nodes))} external, no registered node")
    out = recipes(nodes, groups)
    for name, layers in core.get("recipes", {}).items():
        r = next((r for r in out if r["name"] == name), None)
        if r is None or not layers or not set(layers) <= set(r["layers"]) or not set(layers) <= core_external:
            raise SystemExit(f"recipes.{name} {layers!r}: a recipe binds external some of its own layers whose node the core binds external")
        r["external"] = list(layers)
        # the external layers the core lays out in a view frame: the flow gives their declaration the map points and extent
        view = [l for l in layers if core["frames"].get(core["nodes"][l].get("frame"), {}).get("kind") == "view"]
        if view: r["points"] = view
    for r in out:
        none_left(r)
        notes = [dict(layer=l, at=f"/hero/leaves/{l}/{SHORT_NOTES[l]}") for l in r["layers"] if l in SHORT_NOTES]
        if notes: r["short_notes"] = notes
    return dict(nodes=nodes, groups=groups, legacy=READS, recipes=out)


def none_left(r):
    """Every layer of a recipe is either asked of the visual group (external) or prints only: none is left to a fill."""
    left = [l for l in r["layers"] if l not in r.get("external", []) and l not in PRINTS_ONLY]
    if left:
        raise SystemExit(f"recipes.{r['name']}: layers {left} are neither bound external (node-bindings.json recipes) nor PRINTS_ONLY")


def wants_checked(r):
    """A recipe's wants (WANTS): a list of known words or one-key objects, none twice, all_places among them, on a recipe of one
    relation that goes without a condition behind a member minimum (wanted_by widens for that minimum, or, with a member most,
    fetches the field beside the main); all_places and
    parent_aggregates need one_place, history_years n in HISTORY_YEARS and annual or one_freq; companion is not fetched yet."""
    if "wants" not in r:
        return
    w = r["wants"]
    def bad(why):
        raise SystemExit(f"{r['name']}: wants {w!r}; {why}")
    if not isinstance(w, list) or not w:
        bad(f"a list of {', '.join(WANTS)}")
    kinds = []
    for x in w:
        if isinstance(x, str) and x in ("all_places", "parent_aggregates"):
            kinds.append(x)
        elif isinstance(x, dict) and len(x) == 1 and "history_years" in x:
            n = x["history_years"]
            if not (isinstance(n, int) and not isinstance(n, bool) and HISTORY_YEARS[0] <= n <= HISTORY_YEARS[1]):
                bad(f"history_years is a whole number from {HISTORY_YEARS[0]} to {HISTORY_YEARS[1]}")
            if not {"annual", "one_freq"} & set(r["eats"]):
                bad("history_years needs annual or one_freq among its eats")
            kinds.append("history_years")
        elif isinstance(x, dict) and len(x) == 1 and "companion" in x:
            if x["companion"] not in RELATIONS:
                bad(f"a companion want names one of {RELATIONS}")
            bad("a companion want is not fetched by layer 1 yet")
        else:
            bad(f"{x!r} is none of {', '.join(WANTS)}")
    if len(set(kinds)) != len(kinds):
        bad("a want is named twice")
    if "all_places" not in kinds:
        bad("layer 1 fetches by all_places, so the list holds it")
    if "one_place" not in r["eats"]:
        bad("all_places and parent_aggregates need one_place among its eats")
    if r.get("blocks_only") or "relation" not in r or r.get("without") is None:
        bad("only a recipe of one relation that goes without a condition behind a member minimum wants rows (no blocks-only recipe)")


def recipes(nodes, groups):
    """RECIPES as checked, each with the nodes its layers bring (WITH) after them: each layer one its group holds and its node
    states what it eats, every condition a layer's node needs among the recipe's own, each condition after what it reads (NEEDS),
    each exposed knob one its node has, and each same_measure pair two of its own layers, a strip slot declared exactly where
    its page places one (run.STRIP_SLOT), and a main layer declared exactly as its page's (run.MAIN), one of its own layers."""
    out = []
    for r in RECIPES:
        brought = [n for l in r["layers"] for n in WITH.get(l, [])]
        if set(brought) & set(r["layers"]):
            raise SystemExit(f"{r['name']}: names {sorted(set(brought) & set(r['layers']))}, which its layers bring (WITH)")
        r = dict(r, layers=[n for l in r["layers"] for n in [l, *WITH.get(l, [])]])
        for i, e in enumerate(r["eats"]):
            for need in NEEDS.get(e, []):
                if not set(need) & set(r["eats"][:i]):
                    raise SystemExit(f"{r['name']}: {e} reads what {' or '.join(need)} writes; name it before {e}")
        for n in r["layers"]:
            if n not in groups.get(r["name"], []):
                raise SystemExit(f"{r['name']}: the group holds no layer {n}")
            if n not in EATS:
                raise SystemExit(f"{r['name']}: node {n} states no shape it eats (EATS)")
            eats = EATS_IN.get(r["name"], {}).get(n, EATS[n])
            if set(eats) - set(r["eats"]):
                raise SystemExit(f"{r['name']}: node {n} eats {sorted(set(eats) - set(r['eats']))}, the recipe does not")
        w = r.get("without")
        if w is not None and (set(w) - {"members_max"} != {"condition", "members", "findings", "relations", "why"} or w["condition"] not in r["eats"]
                              or not isinstance(w["relations"], list) or not set(w["relations"]) <= set(RELATIONS) - {r.get("relation")}
                              or not all(isinstance(w[k], int) and not isinstance(w[k], bool) and w[k] >= 1 for k in ("members", "findings"))
                              or not isinstance(w["why"], str) or not w["why"].strip()):
            raise SystemExit(f"{r['name']}: without {w!r}; one of its eats as condition, members and findings whole numbers of 1 or more, and why")
        # the most members the main may then hold (members_max; absent: no most): a whole number no smaller than members
        if w is not None and "members_max" in w and not (isinstance(w["members_max"], int) and not isinstance(w["members_max"], bool)
                                                          and w["members_max"] >= w["members"]):
            raise SystemExit(f"{r['name']}: without members_max {w['members_max']!r}; a whole number no smaller than members ({w['members']})")
        # the most findings its findings step may tell (picks_max; absent: layer 1's own most): a whole number in PICKS_MAX, on a recipe
        # that has a findings step (one that goes without a condition behind a findings minimum), no smaller than that minimum
        if "picks_max" in r and not (isinstance(r["picks_max"], int) and not isinstance(r["picks_max"], bool) and PICKS_MAX[0] <= r["picks_max"] <= PICKS_MAX[1]
                                     and w is not None and r["picks_max"] >= w["findings"]):
            raise SystemExit(f"{r['name']}: picks_max {r['picks_max']!r}; a whole number from {PICKS_MAX[0]} to {PICKS_MAX[1]}, on a recipe with a findings minimum no larger")
        # a recipe answers one of RELATIONS; only a blocks-only recipe picked by the rows' shape alone (one total, SHAPE_ONLY) answers
        # none, and then it states none
        shape_only = r.get("blocks_only") is True and SHAPE_ONLY in r["eats"]
        if not (r.get("relation") in RELATIONS or (shape_only and "relation" not in r)):
            raise SystemExit(f"{r['name']}: relation {r.get('relation')!r}; one of {RELATIONS}, the one its page answers"
                             f" (none only for a blocks-only recipe that eats {SHAPE_ONLY})")
        if r.get("blocks_only", False) not in (True, False) or (r.get("blocks_only") and "blocks" in r["eats"]):
            raise SystemExit(f"{r['name']}: blocks_only {r.get('blocks_only')!r}; true or false, and a page over the blocks is no block")
        wants_checked(r)
        if r.get("window", []) not in ([], ["t0", "t1"]):
            raise SystemExit(f"{r['name']}: window {r['window']!r}; the one window is ['t0', 't1']")
        if r.get("window") and "change_focus" not in r["picks"]:
            raise SystemExit(f"{r['name']}: its window runs between t0 and t1, which only change_focus picks")
        for e in r["exposes"]:
            node, _, k = e.partition(".")
            if not any(x["name"] == k for x in nodes.get(node, {}).get("knobs", [])):
                raise SystemExit(f"{r['name']}: exposes {e}, no such knob")
        for pair in r.get("same_measure", []):
            if len(pair) != 2 or pair[0] == pair[1] or not set(pair) <= set(r["layers"]):
                raise SystemExit(f"{r['name']}: same_measure {pair!r}; a pair is two of its own layers")
        if r.get("strip", False) not in (True, False) or r.get("strip", False) != (r["name"] in run.STRIP_SLOT):
            raise SystemExit(f"{r['name']}: strip {r.get('strip')!r}; its page {'places' if r['name'] in run.STRIP_SLOT else 'has no slot for'} the strip (run.STRIP_SLOT)")
        if r.get("opening", False) not in (True, False) or r.get("opening", False) != (r["name"] in run.OPENING_SLOT):
            raise SystemExit(f"{r['name']}: opening {r.get('opening')!r}; its page {'places' if r['name'] in run.OPENING_SLOT else 'has no slot for'} an opening picture (run.OPENING_SLOT)")
        if r.get("main") != run.MAIN.get(r["name"]) or ("main" in r and r["main"] not in r["layers"]):
            raise SystemExit(f"{r['name']}: main {r.get('main')!r}; its page's main layer is {run.MAIN.get(r['name'])!r} (run.MAIN), one of its layers")
        out.append(r)
    return out


def text():
    return json.dumps(table(), ensure_ascii=False, indent=1) + "\n"


if __name__ == "__main__":
    if sys.argv[1:2] == ["--pages"]:
        open(PAGE_OUT, "w", encoding="utf-8").write(json.dumps(page_values(sys.argv[2]), ensure_ascii=False, indent=1) + "\n")
    open(OUT, "w", encoding="utf-8").write(text())
