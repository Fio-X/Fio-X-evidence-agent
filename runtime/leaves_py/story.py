"""story page: a long page of sections, the page recipe `page_story` (run.py KINDS, knobs.py RECIPES). The opening picture, the header,
then the sections in the order the request lists them, then the end line, the unanswered lines and the sources (scmp.shell).
Nothing here belongs to a topic: the sections, the leaf each one draws, their kickers, titles and texts all come from the request
(knobs.spec.sections); this file lays them out and checks them.

spec.sections: [{"id": code, "layer": a story leaf (STORY_LAYERS), "kicker"?: words, "title"?: wording, "text"?: wording}, ...] in page
order. A section with a title is a titled section: a kicker (a pill), the title (h2), the text (p), then its picture. In the single column
a section may also give "so" (a wording, filled as its title: the line under the headline that sets its number against another); there
the text, which says how to read the picture, stands under the picture, small and grey (not printed where the leaf prints its own
reading line at its legend, OWN_READING: one reading line a section). A titled section may give "analysis" (a wording, filled as its
title): a paragraph of at most ANALYSIS_MAX sentences after its words (the column: after the "so what" line; else after the text),
each sentence a consequence the data give, worked out by the node from word-table templates (never a model's words). A section with no
title is a bare block (the thesis, the one-axis answer, the notes under the page): its picture alone. In the single column one titled
section may give "setpiece": true (the page's set-piece, findings.py SETPIECE: its picture as wide as the page and at least
SETPIECE_H tall, set by the composer within the leaf's own knob ranges): its leaf is one of SETPIECE_LAYERS, it stands COLUMN_OPEN wide,
and its section says data-setpiece="<layer>" for the run's readings (module_readings). Each leaf stands at most once
(its data is hero.leaves.<layer>, its knobs hero.style.<layer>). A title or text is a wording filled like the dek:
FX.worded(spec, F, "sections.<i>.title" | "sections.<i>.text", wording), so a number in it is a ledger entry marked with its src.
The kicker holds no digit or placeholder (it labels the chart for a screen reader).
Pictures given by another child: illus_hero (the opening picture, over the header) or, when none could be made, illus_strip (the
page-bottom strip), each with its size [w, h] in `sizes`. The opening's child may give further pictures (illus_band_<i>, 1-based, each
with its size and its place in `anchors`: {"illus_band_1": {"after": n}}, n a section index from 0): only the single-column layout places
them (a band of the page's width after section n, the sections below moved down by it); any other layout refuses them as before, as
no layer it places (place_bands). A band belongs to the section right after it (data-for, its id): a band that draws that section's own motif has
one line under it (band_caption: what it shows and the section's name); a motif that is no piece of the section's (no caption: the line would
tie the picture to a section it does not show), or a band left out, is said in data-omitted (band_motif:*).

Page checks made here (each refuses the page naming the section):
 * the title test: every titled section's title prints at least one number from the ledger (a fact, series or record entry; a year
   or a name alone is no number), so no section is headed by words alone;
 * the analysis test: an analysis paragraph holds at most ANALYSIS_MAX sentences, and every sentence prints at least one number from the
   ledger (as the title test counts them), so no sentence of it is words alone;
 * one fact, one writing: a ledger entry printed more than once on the page prints the same text every time;
 * one headline, once: the page's title and dek (the lead finding's conclusion and text) are no section's title or text again;
 * the lead test: the h1 may be a question or a label (12-03); one that prints no number from the ledger leaves the thesis to the lead (the dek),
   which then holds a comparison word (LEAD_COMPARE) and a number from the ledger; red and the contrast follow the thesis (thesis_wording);
 * every section's layer is drawn, none twice, none that is no story leaf; every picture drawn is placed.
A section that draws the header's big numbers (layer bignums, html) is a bare block placed as it is. A picture that is a chart (every leaf but the text blocks) is its own module of the browser check (pub-visual, data-module-id the
section's id, its svg the pub-chart named by the section's kicker and described by its title read aloud)."""
import html
import json
import re
import unicodedata

import facts as FX
import name_row as NR
import prod
import scmp
import palette as PAL
import wbkit as K
from words import WORDS, short_measure, word, compares

NODE = "page_story"
# the leaves a story section may draw (run.py builds the recipe's layers from these), and those that are text blocks, not charts
STORY_LAYERS = ["bignums", "thesis_claims", "gap_axis", "event_chain", "target_path", "winners_losers", "pair_bars", "rankbar", "small_multiples", "member_map", "change_dots", "rank_slope", "tile_map", "unit_grid", "glyph_row", "nest_area", "dot_strip", "nested_circles", "rank_steps", "scatter_diag", "change_diverge", "slope_open", "dumbbell_open", "tier_map_open", "ladder_open", "risk_notes",
                "part_whole", "stacked100", "line", "sankey", "gap_ribbon"]
TEXT_BLOCKS = {"thesis_claims": "story.claims.label", "risk_notes": "story.notes.title"}  # a block of words drawn as svg, and the word that names it for a screen reader
# the layer that is html, not svg: the header's big numbers (column.cl_bignums), a row over the thesis
HTML_BLOCKS = ("bignums",)
# the leaves of a composition's story (run.STORY_KINDS composition_story, findings.py parts_story: the whole, the places or the uses, the
# whole over the years, the categories ranked, and a series section over the members' totals, who moved most: diverging bars of the
# change, winners_losers with its rows' cells, or the change dots where every member moved one way) and those
# of a series' story (page_story: every story leaf but the 100% bars and the line)
# (and the set-piece of one place's sources over its uses: the sankey, parts_story flow_sankey)
COMPOSITION_LAYERS = ["part_whole", "stacked100", "rankbar", "small_multiples", "line", "winners_losers", "change_dots", "slope_open", "dumbbell_open", "tier_map_open", "ladder_open", "sankey"]
SERIES_LAYERS = [n for n in STORY_LAYERS if n not in ("part_whole", "stacked100", "line", "sankey", "gap_ribbon")]
# the short field's story (page_short3: two to four members, no target): the series leaves and the line of the members over the years
SHORT_LAYERS = SERIES_LAYERS + ["line"]
# page_short3 alone also holds the gap ribbon (the two members' lines with the gap between them filled, one year marked)
SHORT3_LAYERS = SHORT_LAYERS + ["gap_ribbon"]
SVG_LAYERS = [n for n in STORY_LAYERS if n not in HTML_BLOCKS]
CODE = re.compile(r"[a-z][a-z0-9_]{0,31}")
PAGE_W = 1140   # the content width: the panel layer 1 hands the page (next_visual FILL_W); a page wider than it is refused ("size: the panel is no size within the width"), so 1140 until that number moves (the spec's 1200)
BODY_PX, BODY_LH = 20, 1.85   # the body words' size and line height (R3: 19-21 px, 20 / 1.85)
# the two text blocks run the page's whole width (their own default is a column; the page puts them under the header and
# above the sources, where a column leaves the right of the page empty): the leaf's width knob, set here over the request's
# The page's type scale (14, 16 and 21 px, the numbers 58, the page title's): its leaves' label, head and value sizes, so no leaf adds a tier of its own.
# Labels, notes and captions are 14 px: saved SCMP pages set them at 14-16 px over a 16 px body (0.88-1.0), ours were 12 (0.75; rendered
# measure 11-29); a judge read q1's 12 px as too small (11-28). In the single column's 520 px, pair_bars sets a long difference under
# its later bar to keep a plot of 160 px at 14 px (pair_bars.PLOT_MIN).
FIXED = {**{n: {"width": PAGE_W} for n in TEXT_BLOCKS}, "bignums": {"cols": 3, "width": PAGE_W, "size": 58},
         "thesis_claims": {"width": PAGE_W, "size": 14, "num_size": 24}, "risk_notes": {"width": PAGE_W, "size": 14, "title_size": 16},
         "winners_losers": {"size": 14, "value_size": 16}, "rankbar": {"size": 14, "row_h": 24}, "pair_bars": {"size": 14, "head_size": 14, "width": PAGE_W},
         "stacked100": {"size": 14}, "part_whole": {"size": 14}, "small_multiples": {"size": 14}, "line": {"size": 14}, "gap_ribbon": {"size": 14},
         # the map's call-outs (a name, its value a px larger) and its legend at the page's note size: at the leaf's 12 px they read smaller than
         # the charts around them (a judge, q1 11-27); the call-out columns keep their width (a name of five characters is 70 px)
         "member_map": {"size": 14},
         # the set-piece's flows (parts_story flow_sankey): its node labels at the page's note size, as the map's call-outs
         "sankey": {"size": 14}}


def cl_bignums(f, occ):
    """The header's big numbers: column.cl_bignums over the story's leaves.bignums ({"bignums": [{fact, label}]}), three to a row in
    a box 720 px wide (FIXED over the request's style)."""
    import column
    d = (f.h.get("leaves") or {}).get("bignums")
    if d is None: raise FX.Refused("the hero names no leaves.bignums")
    st = dict(f.h.get("style") or {})
    st["bignums"] = {**st.get("bignums", {}), **FIXED["bignums"]}
    return column.cl_bignums(type("BigFrame", (), {"d": d, "c": f.c, "h": {**f.h, "style": st}, "unit_to_label": True})(), occ)


def rank_style(h):
    """The rank bar's knob the data names: leaves.rankbar.highlight is the code of the row drawn in the accent (the whole's, or
    the highest member's when the page has no whole); the leaf's own data shape has no such key and ignores it."""
    code = ((h.get("leaves") or {}).get("rankbar") or {}).get("highlight")
    return {"rankbar": {"highlight_row": code}} if isinstance(code, str) and code else {}


# How the titled sections sit on the page (the node story_layout's knobs, read from hero.style.story_layout): "side" puts a section's words in
# a column beside its picture (text_share of the page's width, the picture the rest less the gutter), "stack" puts the words over a picture
# as wide as the page; with pair on, two titled sections that follow each other and whose leaves PLACE calls "pair" share one row, each
# the words over its picture, half the page less half the gutter wide.
LAYOUT = "story_layout"
prod.KNOBS[LAYOUT] = dict(
    layout=("side", ("side", "stack", "column"), "titled sections: words beside the picture, over it, or (column) a single column: words COLUMN_WORDS px wide, the picture under them"),
    text_share=(0.34, (0.25, 0.5, 0.01), "share of the page's width the words' column takes beside a picture"),
    gutter=(36, (16, 64, 2), "space between the words and the picture, or between two paired pictures, in px"),
    pair=("on", ("on", "off"), "two narrow pictures in a row"),
    notes=(2, (0, 3, 1), "short notes beside a chart's words: a bold number and what it is, a leader towards the picture"),
    note_size=(14, (12, 16, 2), "a note's words in px (its number 2 px larger)"),
    lead=(28, (12, 80, 4), "a note's leader towards the picture, in px"),
    legend=("on", ("on", "off"), "the 'how to read this page' block under the thesis"),
    num_block=("off", ("on", "off"), "(12-05, R15) the single column: a big number and its label between two charts, taken from the finding of the section above (at most BLOCK_MAX a page)"))
# What each leaf's picture takes when it sits on a titled section: beside its words ("side"), paired with a neighbour that is also
# "pair" ("pair"), or across the page ("stack": the picture needs the page's width, e.g. panels linked left to right).
PLACE = {"target_path": "side", "small_multiples": "side", "member_map": "side", "change_dots": "side", "rank_slope": "side", "tile_map": "side", "unit_grid": "side", "glyph_row": "side", "nest_area": "side", "nested_circles": "side", "rank_steps": "side", "scatter_diag": "stack", "change_diverge": "stack", "slope_open": "stack", "dumbbell_open": "stack", "tier_map_open": "stack", "ladder_open": "stack", "dot_strip": "stack", "gap_axis": "stack", "event_chain": "stack",
         "winners_losers": "side", "pair_bars": "pair", "rankbar": "pair", "part_whole": "stack", "stacked100": "stack", "line": "side", "gap_ribbon": "side", "sankey": "stack"}


# The chart name's size (px) of the leaves a section draws with a head (their title_size knob's default; FIXED sets none).
HEAD_TITLE_PX = 16
# The narrowest picture (px) each leaf draws without refusing; a place that would be narrower falls back (pair to side, side to stack).
NEEDS = {"winners_losers": 680, "target_path": 560, "small_multiples": 520, "member_map": 480, "change_dots": 560, "rank_slope": 520, "tile_map": 420, "unit_grid": 500, "glyph_row": 420, "nest_area": 420, "gap_ribbon": 560, "nested_circles": 420, "rank_steps": 560, "scatter_diag": 560, "change_diverge": 560, "slope_open": 760, "dumbbell_open": 760, "tier_map_open": 760, "ladder_open": 760, "dot_strip": 560, "pair_bars": 500, "rankbar": 480, "part_whole": 480, "stacked100": 480, "line": 560, "sankey": 480}


# The single-column story ("column", spec.hero.style.story_layout.layout, set by findings.compose for a page of few periods: the level, the
# map, the rank and the movers): every section a headline, a short lead and one picture, one under the other, each centred. The words
# stand in a COLUMN_READ px column; a picture is as wide as its leaf reads best: the two bar charts in the column, the map and the
# dots wider (COLUMN_LOOK). A leaf not listed here is no part of this layout (the page refuses it). The opening picture and a band between
# two sections (place_bands) stand COLUMN_OPEN wide, one width for both: the page's width, as wide as the first layer lets a picture be. The
# sample's band runs the whole 1440 px page, wider than its 1000 px opening; the etching draws the sample's 1000 x 440 opening inside its
# 1440 x 560 frame, so at the page's width its core shows at the sample's own size (1008 x 443) and the frame's terrain runs on to the edges.
COLUMN_READ, COLUMN_LOOK, COLUMN_OPEN = 520, 960, PAGE_W
# (12-05, 68, the designer's review: one background across the whole page has no rhythm) the lead chart, the page's one break out, stands on a full-bleed band
# of a neutral warm grey (no hue: the page's one accent stays the only colour; it is darker than --bg #f8f6f3 by 8 per channel) TINT_PAD px above and below it;
# 0 takes the band away. Only the lead (the first titled section's chart) has one.
TINT_LEAD, TINT_PAD, TINT_FILL, TINT_SEC = 1, 16, "#f0ece5", "#666666"


def tint_type(spec):
    """The accents' type colours on the tinted band (12-06, q3: the accent's type variant, 4.5:1 on the paper, read 4.46:1 on the band and the page's
    contrast check refused it): ";--accent-text:..;--accent2-text:.." darkened in hue to 4.5:1 against TINT_FILL where they fall short (PAL.text_on)."""
    name = PAL.name_of(spec); t = PAL.tokens(name)
    out = f";--accent-text:{PAL.text_on(t['accent_text'], TINT_FILL)}"
    if two_colours(spec): out += f";--accent2-text:{PAL.text_on(PAL.PRESETS[PAL.accent2_set(name)]['HERO_TEXT'], TINT_FILL)}"
    return out
BREAKOUT_MAX = 1   # (12-05, R8) charts that break out of the words' column a column page: the lead only (0: every set-piece and opening chart as wide as the box, as before)
# The words themselves (the lead, each section's head, its "so what" and analysis lines, the end line and the sources) stand in a narrower
# column than the two bar charts: 425 px, 26.6 em of the 16 px body, about 26 Chinese characters a line, as SCMP reference page B
# (works g9 scmp-type-space-1129: 26.6-41 em over pages A-C) and the q1 target page (11-30) set them; at 520 px a line ran 32.
COLUMN_WORDS = 720   # the words' column (R3: 720-800 px; 36 characters of the 20 px body a line, it was 425 at 16 px); the content box (PAGE_W) is wider than the line
# the composition's whole and its places by a part (findings.py compose_parts): 100% bars as wide as the map, so the thin parts' segments show
COLUMN_LAYERS = {"pair_bars": COLUMN_READ, "rankbar": COLUMN_READ, "member_map": COLUMN_LOOK, "change_dots": COLUMN_LOOK, "part_whole": COLUMN_LOOK, "stacked100": COLUMN_LOOK,
                 # the composition's whole over the years (parts_story trend): its lines, or one small chart a member, as wide as the map
                 "line": COLUMN_LOOK, "gap_ribbon": COLUMN_LOOK, "small_multiples": COLUMN_LOOK,
                 # its change section's diverging bars (parts_story movers): two columns, each over 300 px
                 "winners_losers": COLUMN_LOOK,
                 # the set-piece of one place's sources over its uses (parts_story flow_sankey): as wide as the page
                 "sankey": COLUMN_OPEN,
                 # (12-04, q6-v2) the both-ends subset's ranks over the years as stepped lines, as wide as the dots; its shares of the
                 # subset's total as nested circles across the content box (the sample's widest block, 1.8 times the words)
                 "rank_steps": COLUMN_LOOK, "nested_circles": COLUMN_OPEN,
                 # (12-04) the opening node of a two-period page (findings.opening_pick): the content box wide, the page's lead chart
                 "slope_open": COLUMN_OPEN, "dumbbell_open": COLUMN_OPEN, "tier_map_open": COLUMN_OPEN, "ladder_open": COLUMN_OPEN,
                 # (12-07) the findings a short column takes besides its own (findings.column_extra): who is under the line, where the high ones lie
                 "unit_grid": COLUMN_LOOK, "tile_map": COLUMN_LOOK}
# The set-piece (findings.py SETPIECE, 11-29): one titled section of the single column whose picture is the page's large graphic, as the
# reference pages give one or two bespoke graphics a screen tall where ours drew small standard charts (q1's largest chart 779 px, the
# SCMP pages' 820-1390). It stands COLUMN_OPEN wide (the page's width, as the opening and the bands) whatever its leaf's column width;
# its leaf is one that reaches SETPIECE_H at that width inside its own knob ranges (the map's max_h, the sankey's height).
SETPIECE_LAYERS = ("member_map", "sankey")
# The run's readings of a page's modules (module_readings): a module is large at SETPIECE_H px tall or SETPIECE_WIDE of the widest picture
# a leaf draws (1400, every leaf's width knob) wide; a list of one row a member (LIST_FORMS) is tall by its rows and is never counted large.
SETPIECE_H, SETPIECE_WIDE, WIDEST = 700, 0.9, 1400
LIST_FORMS = ("rankbar", "rank_lines", "bars", "pair_bars", "change_dots", "winners_losers")
# The page's lead chart breaks out of the words' column: the first titled section whose leaf is one of LEAD_LAYERS stands the whole content box
# wide (COLUMN_OPEN, the content box: at least 1.4 times the words' column), the other charts at their COLUMN_LAYERS width. Every page type's lead chart
# breaks out, the bar charts (pair_bars, rankbar) and the small multiples too (their width knobs top out at the box, 1140, no wider). The leaves here
# have a width knob that reaches the box, so the leaf draws at that width (width_of) and counts it (layout).
LEAD_LAYERS = ("member_map", "change_dots", "part_whole", "stacked100", "line", "winners_losers", "sankey", "small_multiples", "rankbar", "pair_bars", "slope_open", "dumbbell_open", "tier_map_open", "ladder_open")
COLUMN_GAP, COLUMN_SEC_GAP = 24, 56   # px: between a section's words and its picture; between two sections
# A section that ends in its reading line (the small grey note under its picture, aid_height) stands the next section COLUMN_NOTE_GAP under
# it, not COLUMN_SEC_GAP: the blank the reader sees from a note to the next block is held to SECTION_GAP_MAX note_next (89), and a note's
# lines are counted on the generous side (count_lines), so one line counted may not be drawn (AID_LH, 22.4 px at 14 px) and the line boxes add about
# 9 px of ground of their own (the note's descent, the h2's half leading; measured 105 px over a 96 px gap): 56 + 22.4 + 9 < 89, and
# without the spare line about 65, within SCMP's p90 either way (composition pages 11-28: 104-127 px with 96, three gaps a page).
COLUMN_NOTE_GAP = COLUMN_SEC_GAP   # one step between sections (R4: 72-78 px, the same under a reading line or not)
# The blank between two blocks of a story page, as the reader sees it (rows of the page's ground between the ink above and the ink below,
# at the 16 px body text): at most what six saved SCMP pages leave in nine gaps of ten of the same kind (p90 of the rendered pages' ink
# gaps at 1440 px, measured by program: child abuse, coronavirus, protest, four trails, MMA, the five steps; max in brackets): a note or
# source line to the next block 89 (145), a picture to a section head 140 (215), a section head to its first block 45 (51). A page that
# leaves more is checked by scripts/check_section_gaps.py (the rendered page) and refused there.
SECTION_GAP_MAX = {"note_next": 89, "pic_head": 140, "head_next": 45}
# A band between two sections (place_bands) stands BAND_ABOVE under its section's last line and BAND_BELOW over the next section's head (a
# drawing leaves some ground of its own at its edges, ~6-30 px: the etched bands): the note to the band under 89, the band to the head
# about SCMP's lower quartile (92) rather than a whole section's gap on each side. Two bands one after the other stand BAND_ABOVE apart.
BAND_ABOVE, BAND_BELOW = 56, COLUMN_SEC_GAP + 24
# A band that draws the motif of the section after it (its anchor's next section: the opening's child drew that section's own piece,
# run_hero.py band_pick, its scene by_<code>) has one line under it saying what it shows and naming that code (band_caption), BAND_CAP_GAP
# under the drawing, BAND_CAP_W wide; a band of the topic's next shape (repeat; no_piece until 12-01, when such a band is left out) has none, as its picture is not the section's;
# the line stands inside the BAND_BELOW over the next section's head (a 21 px line, 56 px of ground left over it: under note_next's 89, and
# the same step as COLUMN_NOTE_GAP, a reading line to the next head; it was 8 px under the drawing and 51 over the head until 12-01), so the
# page grows by nothing. Its words are the word table's and the section's own name (a {name.<code>} its title prints), no number.
BAND_CAP_GAP, BAND_CAP_W = 3, 960
# A leaf that prints its chart's reading line itself, at its legend, when its knob says so (change_dots legend_example: the line names its
# marks right over the example of them), or when its data gives one ("how", wbkit.reading_line: pair_bars, rankbar, member_map): in the
# single column its section's text is then not printed again under the picture
OWN_READING = {"change_dots": ("legend_example", "on")}


# The opening chart (12-04): a page whose lead picture's subject is the lead chart (findings.scene_pick, scene_pick.json quantity_template: no scene fits
# the page's domain, or its finding is a quantity) opens on its lead chart: in the single column the lead section (plan's lead, the content box wide) stands
# its picture first, right under the header, and its words OPEN_GAP under the picture's reading line; the chart is drawn once, where it always was in the
# section order (R14), and the picture child draws nothing over the header (no name row of members, no etching).
OPENING_CHART = "lead_chart"
OPEN_GAP = COLUMN_SEC_GAP


def opening_chart(spec):
    """The index of the section whose chart opens the page (OPENING_CHART), else None: only the single column, only where a section's picture asks it."""
    if layout_knobs(spec["hero"])["layout"] != "column": return None
    if not any(isinstance(s, dict) and isinstance(s.get("picture"), dict) and ((s["picture"].get("subject") or {}).get("template") == OPENING_CHART)
               for s in spec.get("sections") or []): return None
    return next((s_[0] for s_ in sections(spec) if s_[2] in LEAD_LAYERS and s_[4] is not None), None)


def layout_knobs(h):
    k = lambda n: K.knob(h, LAYOUT, n)
    return dict(layout=k("layout"), share=k("text_share"), gutter=k("gutter"), pair=k("pair") == "on", notes=k("notes"), note_size=k("note_size"),
                lead=k("lead"), legend=k("legend") == "on", num_block=k("num_block") == "on")


def lead_index(spec, secs):
    """The section whose chart is the page's lead (the one break out of the words' column, on the tinted band): the page's set-piece where it has one
    (its picture is the page's large graphic: as wide as the page), else the first titled section, whatever its leaf (12-05, 68)."""
    return next((s_[0] for s_ in secs if spec["sections"][s_[0]].get("setpiece")), secs[0][0] if secs else None)


def grid_width(spec, layer, old):
    """The width of a chart that is not the lead: the words' column wide (its edges are the text's), or, where its leaf refuses its board at that width
    (a long unit or many runs leave the dots or the stepped lines too little room, or the dots lose a note's marked change head), the narrowest width
    from there to `old` (at most COLUMN_LOOK) that the leaf's own Frame takes whole; the page then stands such a picture at the text column's left
    edge (story.picture_x). A leaf with no Frame to ask (an html block) stays the column wide."""
    import run   # the leaves' Frames (run.STORY_SRC, rankbar); imported here, run imports this module
    src = {**run.STORY_SRC, "rankbar": (run.rankbar.Frame, None)}.get(layer)
    h = spec.get("hero") or {}
    d = (h.get("leaves") or {}).get(layer)
    if src is None or d is None: return COLUMN_WORDS
    top = min(max(old, COLUMN_WORDS), COLUMN_LOOK)   # never past the look width: R8 keeps the content box for the lead
    for w in range(COLUMN_WORDS, top + 1, 20):
        st = dict(h.get("style", {}))
        for node, kv in FIXED.items(): st[node] = {**st.get(node, {}), **kv}
        st[layer] = {**st.get(layer, {}), "width": w}
        try: fr = src[0]({"data": d, "style": st})
        except FX.Refused: continue
        if layer == "change_dots" and len(fr.marked) < sum(1 for n in fr.notes if n.get("change")): continue   # a width that drops a note's marked change head is no fit
        return w
    return top


def picture_x(fw):
    """Where a picture of width fw stands in the content box of a column page: a lead or set-piece (wider than COLUMN_LOOK) and a picture of the
    words' column's width are centred (their left edge is the text's, or the box's); a picture between the two stands at the text column's left edge."""
    return round((PAGE_W - COLUMN_WORDS) / 2, 1) if BREAKOUT_MAX and COLUMN_WORDS < fw <= COLUMN_LOOK else round((PAGE_W - fw) / 2, 1)


def plan(spec):
    """The rows of the page: [("bare", [index]), ("side"|"stack", [index]), ("pair", [index, index])] in order, and each titled
    section's picture width in px: ({index: width}, rows). A bare block (no title) is its own row at the page's width."""
    secs = sections(spec); kn = layout_knobs(spec["hero"])
    if kn["layout"] == "column":
        bad = [s_[1] for s_ in secs if s_[2] not in COLUMN_LAYERS or s_[4] is None]
        if bad: raise FX.Refused(f"story: the column layout holds titled sections of {'|'.join(COLUMN_LAYERS)} only; section {bad[0]} is none")
        wide = {s_[0]: COLUMN_OPEN if spec["sections"][s_[0]].get("setpiece") else COLUMN_LAYERS[s_[2]] for s_ in secs}
        # the page's lead chart: the content box wide. (12-05, 68) The first titled section's chart, whatever its leaf (q6's stepped ranks, not the bar
        # chart under them); but the page's set-piece (findings.SETPIECE: the sankey, the map), where it has one, is the lead: it is the page's large graphic
        lead = lead_index(spec, secs)
        if lead is not None: wide[lead] = COLUMN_OPEN
        # (12-05, R8 and the grid: one break out of the words' column a page) every other chart stands exactly as wide as the words' column, so its
        # left and right edges are the text's (the designer's review: three left edges on a page, a 400 px bar chart lost in the middle); the set-piece
        # (map, sankey) too unless it is the lead. BREAKOUT_MAX 0 gives the 12-04 widths back
        if BREAKOUT_MAX and lead is not None: wide = {k: (grid_width(spec, s_[2], w) if k != lead else w) for k, w in wide.items() for s_ in secs if s_[0] == k}
        return (wide, [("col", [s_[0]]) for s_ in secs], dict(kn, text_w=COLUMN_WORDS))
    text_w = round(PAGE_W * kn["share"]); side_w = PAGE_W - text_w - kn["gutter"]; half_w = (PAGE_W - kn["gutter"]) // 2
    rows, width, i = [], {}, 0
    leaves = spec["hero"].get("leaves") or {}
    def need(layer):
        """The leaf's narrowest picture (NEEDS), or wider when its head (the chart name in bold, the unit beside it, as wbkit.head
        lays them from x 8) needs more: a measure's whole reviewed name may run past half the page (q4 11-23)."""
        d = leaves.get(layer) or {}
        if not (isinstance(d, dict) and d.get("title") and d.get("unit")): return NEEDS.get(layer, 0)
        size = FIXED.get(layer, {}).get("size", 13)
        head = 8 + K.tw(K.plain(d["title"], "title"), HEAD_TITLE_PX) + 8 + K.tw(K.plain(d["unit"], "unit"), size) + 8
        return max(NEEDS.get(layer, 0), head)
    def mode(s):
        if spec["sections"][s[0]].get("lead") is True: return "stack"   # (12-06, R8) a short page's lead: its title over the picture, the picture the content box wide
        m = "stack" if kn["layout"] == "stack" else PLACE.get(s[2], "stack")
        if m == "pair" and half_w < need(s[2]): m = "side"
        if m == "side" and side_w < need(s[2]): m = "stack"
        return m
    while i < len(secs):
        s = secs[i]
        if s[4] is None: rows.append(("bare", [s[0]])); width[s[0]] = PAGE_W; i += 1; continue
        m = mode(s)
        nxt = secs[i + 1] if i + 1 < len(secs) else None
        if m == "pair" and kn["pair"] and nxt is not None and nxt[4] is not None and mode(nxt) == "pair":
            rows.append(("pair", [s[0], nxt[0]])); width[s[0]] = width[nxt[0]] = half_w; i += 2; continue
        if m == "pair": m = "side" if side_w >= need(s[2]) else "stack"
        rows.append((m, [s[0]])); width[s[0]] = side_w if m == "side" else PAGE_W; i += 1
    return width, rows, dict(kn, text_w=text_w)


def width_of(f):
    """The picture width each titled section's leaf draws at, as a style over the leaf's width knob ({layer: {"width": px}}); run.leaf's by_page."""
    width, _, _ = plan(f.spec)
    return {s[2]: {"width": width[s[0]]} for s in sections(f.spec) if s[4] is not None}


def seg_html(sg, what):
    """A note's segments as html: words escaped, a number a ledger entry marked with its src, a name marked with its name row, a word of the table."""
    out = []
    for x in sg:
        if not isinstance(x, dict) or sum(k in x for k in ("w", "src", "word", "name")) != 1: raise FX.Refused(f"page: {what} holds a segment that is not one of w, src, word, name")
        if "w" in x:
            if FX.digit(x["w"]): raise FX.Refused(f"page: {what}: the words {x['w']!r} hold a digit; a number must come as a ledger entry")
            out.append(html.escape(x["w"], quote=False))
        elif "src" in x: out.append(FX.entry(x["src"], "span", None))
        elif "name" in x: out.append(f'<span data-src="{html.escape(K.name_row(x["name"], x.get("kind", "place")))}">{html.escape(prod.NAME_OF(x["name"], x.get("kind", "place")))}</span>')
        else: out.append(html.escape(word(x["word"]), quote=False))
    return "".join(out)


# A number with its unit in a headline, the lead or a section title (facts.fill: the ledger entry fact:<k>.n in a <b class="n">, the unit
# written after it): a unit of words set small and grey (title_unit), so the accent and the size stay the number's
SHORT_UNIT = 4   # a unit of up to this many characters with no slash (a percent sign, the four characters of percentage points) stays as it is
TITLE_NUM = re.compile(r'(<b class="n"><span data-src="fact:[a-z0-9_]+\.[nw]">[^<]*</span>)([^<]+)(</b>)')   # .w: a display group's width part


def small_unit(u):
    """Whether a number's unit is set smaller than its number: a unit of words that holds a slash or runs past SHORT_UNIT characters
    (tonnes of CO2 equivalent per person), not nothing, the percent sign or a short word (percentage points, a currency's word)."""
    u = u.strip()
    return FX.long_unit(u) and ("/" in u or "\uff0f" in u or len(u) > SHORT_UNIT)   # a slash, plain or full width: a unit per another


def title_units(h):
    """The html of a headline, a lead or a section title with each long unit after a number (small_unit) wrapped in <span class="u">: the
    text stays the same character for character (the ledger entry and the unit's words as facts.fill wrote them), only its look changes
    (the css: about 60% of the title's size, the lead's grey, on the number's baseline)."""
    def sub(m):
        u = m[2]
        if not small_unit(u): return m[0]
        return f'{m[1]}<span class="u">{u.rstrip()}</span>{u[len(u.rstrip()):]}{m[3]}'   # the space before the unit is the unit's: no break there
    return TITLE_NUM.sub(sub, h)


# One focal point a page (single focus): the accent stands for the page headline's conclusion alone. The headline keeps its first number in
# the accent (focus_head) and the one picture that draws the member the headline names first marks that member in it (story.accent_only);
# every other section's h2 numbers and marks are ink or grey, and so are the lead's numbers. A page whose headline holds no number gives the
# accent to its first section that takes one (its picture's named members, else its h2's first number). A number in <b class="n"> takes the
# accent from the page's css; ink_numbers gives the ones that must not carry it data-tone="ink" (FOCUS_CSS: the title's ink), the text and
# its ledger marks unchanged.
B_NUM = re.compile(r'<b class="n">')
ACCENT_PAINT = re.compile(r'\b(?:fill|stroke)="var\(--accent\)"')   # the accent itself on a shape or a text, not a tint of it (color-mix)


def ink_numbers(h, keep):
    """`h` (html) with each <b class="n"> after its first `keep` marked data-tone="ink"."""
    n = iter(range(10 ** 6))
    return B_NUM.sub(lambda m: m[0] if next(n) < keep else '<b class="n" data-tone="ink">', h)


BARE_NUM = re.compile(r'<b class="n" data-src=')   # a bare entry ({key.n}: a number with no unit, the count of a set the words name)


SCOPE_NUM = re.compile(r'<b class="n">(<span data-src="[^"]*">[^<]*</span>)</b>')   # a bare number: no unit or words inside its <b>


def scope_first(h1):
    """`h1` with its first number in ink when that number is bare (a count of the set the words scope the claim to: "3 members") and a number with its unit
    (the claim's) follows it: the accent then falls on the claim's number, not on the scope's."""
    first = B_NUM.search(h1)
    if not first or not SCOPE_NUM.match(h1, first.start()): return h1
    if not any(not SCOPE_NUM.match(h1, m.start()) for m in B_NUM.finditer(h1, first.end())): return h1
    m = SCOPE_NUM.match(h1, first.start())
    return h1[:first.start()] + '<b class="n" data-tone="ink">' + m.group(1) + "</b>" + h1[m.end():]


def focus_head(head):
    """The page head (scmp.page_head): the h1's numbers after the first and every number of the lead (dek) in ink; a bare entry in the h1
    (the count of the set its words scope it to) is ink too, so the accent stays on the conclusion's number."""
    # (12-04) a question or a label h1 holds no number: the lead's first number (the answer's) takes the accent then, so the page keeps its one focal point
    h1 = re.search(r"<h1>.*?</h1>", head, re.S)
    keep_dek = 0 if h1 and '<b class="n"' in h1[0] else 1
    head = re.sub(r"<h1>.*?</h1>", lambda m: BARE_NUM.sub('<b class="n" data-tone="ink" data-src=', ink_numbers(scope_first(m[0]), 1)), head, count=1, flags=re.S)
    return re.sub(r'<p class="dek">.*?</p>', lambda m: ink_numbers(m[0], keep_dek), head, count=1, flags=re.S)


def focus_title(head, svg, taken=False):
    """A section's words (its h2 and lead): every number of its h2 is ink when the page's focus is taken already (`taken`: the page headline's
    number, or an earlier section's) or its picture paints the accent; otherwise the h2 keeps its first number in the accent and the rest are ink."""
    keep = 0 if taken or ACCENT_PAINT.search(svg or "") else 1
    return re.sub(r"<h2\b[^>]*>.*?</h2>", lambda m: ink_numbers(m[0], keep), head, count=1, flags=re.S)


def head_has_focus(head):
    """Whether the page head (after focus_head) holds the page's focal number: a number of its h1 left in the accent."""
    h1 = re.search(r"<h1>.*?</h1>", head, re.S)
    dek = re.search(r'<p class="dek">.*?</p>', head, re.S)
    return bool(h1 and '<b class="n">' in h1[0]) or bool(dek and '<b class="n">' in dek[0])   # the h1's number, or (a question or label h1) the lead's first


FOCUS_CSS = ".pg b.n[data-tone=ink]{color:var(--t-title)}"


def notes_items(spec, layer, kn):
    """The short notes of a section (hero.leaves.<layer>.notes: [{"num": ledger src, "text": segs}], the first knob `notes` of them), checked:
    [(num src, segs, unit)]. The number is a ledger entry holding a digit; unit is what the number cell prints under it (note_unit)."""
    got = ((spec["hero"].get("leaves") or {}).get(layer) or {}).get("notes") or []
    if not isinstance(got, list): raise FX.Refused(f"page: {layer}'s notes are no list")
    items = []
    for j, n in enumerate(got[:int(kn["notes"])]):
        if not isinstance(n, dict) or not isinstance(n.get("num"), str) or not isinstance(n.get("text"), list): raise FX.Refused(f"page: {layer}'s note {j + 1} is no {{num, text}}")
        if not FX.digit(FX.text(n["num"])): raise FX.Refused(f"page: {layer}'s note {j + 1} number {n['num']} prints no digit")
        num, sg, u = note_unit(spec, n["num"], n["text"])
        # a note is words: its number and the entries in its words at the width of its words' display group (findings with_groups)
        items.append((FX.said(num), [{**x, "src": FX.said(x["src"])} if isinstance(x, dict) and isinstance(x.get("src"), str) else x for x in sg], u))
    return items


def note_unit(spec, num, sg):
    """A note's (number, words, unit) with the number's unit moved: a fact whose unit is words prints its number alone, and its unit stands
    once in the note: in its words when a ledger entry there already prints it (unit ""), else under the bold number in the number cell, so
    the unit follows the number it belongs to and no note's words open with it in brackets (11-26). A percent sign, a ratio and any other
    ledger entry are left as they are (unit "")."""
    m = re.fullmatch(r"fact:([a-z0-9_]+)", num)
    q = (spec.get("facts") or {}).get(m[1]) if m else None
    if not isinstance(q, dict) or "fmt" not in q: return num, sg, ""
    u = FX.unit(spec, q).strip()
    if not FX.long_unit(u) or FX.digit(u) or f"{num}.n" not in FX.LEDGER: return num, sg, ""
    said = any(isinstance(x, dict) and "src" in x and FX.text(x["src"]).rstrip().endswith(u) for x in sg)
    return f"{num}.n", sg, ("" if said else u)


UNIT_EM = 10   # a note's unit under its number stands on one line up to this many of its own font size (the css's max-width), so the
# number cell grows to fit a unit of up to about ten characters (the Chinese unit for tonnes of CO2 equivalent per person is nine) and the words keep the rest of the card


def unit_px(ns):
    """The font size of a note's unit under its number: 2 px under the note's words, never under the page's 12 px floor."""
    return max(12, ns - 2)


def unit_lines(u, us):
    """The lines a note's unit at us px takes under its number (as the css lays it): one line up to UNIT_EM of its size; a longer unit
    breaks after a slash (the html's break point there), and only a part that alone runs past the cap breaks inside it."""
    cap, lines = UNIT_EM * us, [""]
    for part in re.split(r"(?<=/)", u):
        if lines[-1] and K.tw(lines[-1] + part, us) > cap: lines.append("")
        for ch in part:
            if lines[-1] and K.tw(lines[-1] + ch, us) > cap: lines.append("")
            lines[-1] += ch
    return lines


def unit_html(u):
    """A note's unit under its number: the words escaped, a break point after each slash (the css keeps the rest of the words whole)."""
    return f'<span class="u">{html.escape(u, quote=False).replace("/", "/<wbr>")}</span>' if u else ""


def note_cell(num, u, ns):
    """A note's number cell, (width px, height px): the bold number one line at ns + 2 (line height 1.2) and, when it carries one, its unit
    under it at unit_px in its unit_lines (line height 1.3), the cell as wide as the wider of the number and the unit's longest line."""
    w, h = K.tw(num, ns + 2), (ns + 2) * 1.2
    if not u: return w, h
    us = unit_px(ns)
    lines = unit_lines(u, us)
    return max(w, max(K.tw(x, us) for x in lines)), h + 2 + len(lines) * us * 1.3


def notes_html(spec, layer, kn):
    """The notes of a section as a list: a bold number and the words that say what it is."""
    items = [f'<li class="note"><b class="n">{FX.entry(num, "span", None)}{unit_html(u)}</b><span class="nt">{seg_html(sg, f"{layer}'s note {j + 1}")}</span></li>'
             for j, (num, sg, u) in enumerate(notes_items(spec, layer, kn))]
    return f'<ul class="notes" style="--lead:{kn["lead"]}px;--ns:{kn["note_size"]}px">{"".join(items)}</ul>' if items else ""


# What the page's picture kinds need explained: (swatch, word) a layer adds to the legend block under the thesis; the accent line is always there.
LEGEND = {"target_path": ("dash", "story.legend.path"), "event_chain": ("band", "story.legend.chain"), "small_multiples": ("pale", "story.legend.members"),
          "member_map": ("ramp", "story.legend.map"), "tile_map": ("ramp", "story.legend.map"), "rank_slope": ("ink", "story.legend.slope"),
          "unit_grid": ("accent", "grid.legend"), "glyph_row": ("area", "glyph.legend"), "dot_strip": ("dash", "dot.legend"), "rank_steps": ("pale", "story.legend.steps")}


# The small multiples' line on a page with no target (the findings name it in leaves.small_multiples.legend): the whole as a pale
# line when it is drawn, never a target's dashed level; a page with a target keeps LEGEND's line.
LEGEND_NO_TARGET = ("story.legend.members_ref", "story.legend.members_plain")
# The dot strip's line on a page whose strip draws no target (the findings name it in leaves.dot_strip.legend): the average's rule only.
DOT_NO_TARGET = ("dot.legend_plain",)


def legend_rows(layers, leaves=None):
    """The accent line, then each picture kind's line once (the map and the tile map share one); the small multiples' word is the
    one its leaf data names when it is one of LEGEND_NO_TARGET; the grid's swatch is ink when a lit glyph its headline does not
    name is drawn in ink (`leaves` with accent_only, as accent_only gives them)."""
    out = []   # (12-02) no "red is what the page headline names" line: an editor's note; the marks themselves are held to the headline (test_story_findings, accent_only)
    named = ((leaves or {}).get("small_multiples") or {}).get("legend")
    for n in layers:
        row = LEGEND.get(n)
        if n == "small_multiples" and named in LEGEND_NO_TARGET: row = (row[0], named)
        dot = ((leaves or {}).get("dot_strip") or {}).get("legend")
        if n == "dot_strip" and dot and dot.split(".")[:2] == ["dot", "legend_plain"]: row = ("pale", dot)
        if n == "rank_slope" and not ((leaves or {}).get("rank_slope") or {}).get("ref"): row = None   # no whole drawn, no black line to explain
        grid = (leaves or {}).get("unit_grid") or {}
        if isinstance(grid.get("pair"), list) and grid["pair"] and isinstance(grid["pair"][0], dict): grid = grid["pair"][0]   # a pair: the legend reads its first grid
        if n == "unit_grid" and grid.get("accent_only") is not None:
            mem = [m for m in grid.get("members") or [] if isinstance(m, dict)]
            lit = {m.get("code") for m in mem if m.get("flag")} if any("flag" in m for m in mem) else {m.get("code") for m in mem}
            if lit - set(grid["accent_only"]): row = ("ink", row[1])
        if row and row not in out: out.append(row)
    return out


# Red has one meaning a page (11-28): the page headline's subject (page_focus), in the pictures as in the numbers (focus_head). The
# leaves whose accent falls on members (rows, cells, lead dots, lit glyphs, each printed with its name row): on a titled section
# the accent keeps only the members its headline names ({name.<code>} in its title wording) that are the page's subject, so the
# legend's accent line ("red is what the page headline names") holds for every section; a section whose own focus is another thing
# (another member, a group, a use) draws it in ink. PART_LAYERS (a composition's 100% bars) and the line leaf take the accent only
# for the subject among the parts or lines they draw; winners_losers' accent falls on a column (a group, never the subject), so on a
# story page none of its columns takes it. The others
# marked keep their labels, numbers and places in the leaf's plain look. ACCENT_DATA: the data's "accent" list is no more than the
# accent colour (change_dots: a row's colours and its name's weight; small_multiples: a cell's colours), so it is narrowed here.
# ACCENT_ONLY: the marked list does more (rank_slope's accent keeps a row's label in a dense chart and draws it over the others,
# dot_strip's lead names the rows on leaders, unit_grid's lit glyphs are the rule's, recomputed and counted), so it stays and the
# leaf is given "accent_only" (wbkit.accent_only), the colour alone. The map leaves (member_map, tile_map) fill every member by its
# value: given "accent_only" they fill by steps of one grey and only the named members in the accent (wbkit.map_fills).
ACCENT_DATA = ("change_dots", "small_multiples")
ACCENT_ONLY = ("rank_slope", "rank_steps", "dot_strip", "unit_grid", "member_map", "tile_map", "slope_open", "dumbbell_open", "tier_map_open", "ladder_open")
MAP_LAYERS = ("member_map", "tile_map")
PART_LAYERS = ("part_whole", "stacked100")
NAMED = re.compile(r"\{name\.([A-Za-z0-9_]+)\}")


def headline_names(title):
    """The member codes a section's title wording names ({name.<code>}), sorted."""
    return sorted(set(NAMED.findall(title or "")))


def headline_order(title):
    """The member codes a section's title wording names ({name.<code>}), in the order the headline names them (each once)."""
    return list(dict.fromkeys(NAMED.findall(title or "")))


def drawn_parts(leaves):
    """The codes a composition's 100% bars draw as parts (the leaves' "parts" lists): the page's categories."""
    return {c for d in leaves.values() if isinstance(d, dict) and isinstance(d.get("parts"), list) for c in d["parts"] if isinstance(c, str)}


# The h1 may be a question or a label (12-03): where it names no code, the thesis is the lead paragraph's (the dek), and so are red and the contrast.
LEAD_COMPARE = tuple(w for w in re.split(r"\W+", word("story.lead.compare")) if w)   # the lead test's comparison words (the word table's list, split at its punctuation)


def thesis_wording(spec):
    """The wording that holds the page's thesis: the h1's (spec title) where it names a code, else the lead paragraph's (spec dek), as text."""
    as_text = lambda w: w if isinstance(w, str) else json.dumps(w, ensure_ascii=False) if w is not None else ""
    return as_text(spec.get("title")) if headline_order(as_text(spec.get("title"))) else as_text(spec.get("dek"))


def page_focus(spec, leaves):
    """The page headline's subject, the one code red may stand for on the page ([] when the headline names none): of the codes the
    headline names, the first a composition's 100% bar draws as a part (its "parts": "in Germany's power, fossil leads" is about
    fossil, the place only frames it), else the first it names. The headline is the thesis (thesis_wording): the h1, else the lead."""
    names = headline_order(thesis_wording(spec))
    parts = drawn_parts(leaves)
    return [next((c for c in names if c in parts), names[0])] if names else []


def page_contrast(spec, leaves, focus):
    """The page headline's contrast, the codes a dark ink mark may stand for on the page (11-29, one focus: near-black is the headline's
    other end alone): the codes the headline names besides its subject that are of the subject's own kind, a member beside a member
    ("Sweden highest, Belgium lowest": Belgium), a category beside a category. A member that only frames a category subject ("Cyprus's
    fossil share is the highest": Cyprus) is no contrast: the subject is the category, red on every bar, and no member is marked."""
    if not focus: return []
    parts = drawn_parts(leaves)
    return [c for c in headline_order(thesis_wording(spec)) if c not in focus and (c in parts) == (focus[0] in parts)]


DOT_LEAD_MAX = 12   # the dot strip's own limit on its leaders (dot_strip.LEAD_MAX; a test keeps the two equal): a longer list stays as the findings gave it


def unbracketed(text):
    """`text` without what stands in brackets (any open and close punctuation, nested too, by the Unicode category: Ps opens, Pe closes),
    the brackets themselves gone; an unclosed bracket takes the rest of the text with it."""
    depth, out = 0, []
    for ch in text:
        cat = unicodedata.category(ch)
        if cat == "Ps": depth += 1
        elif cat == "Pe": depth = max(0, depth - 1)
        elif not depth: out.append(ch)
    return "".join(out)


def measure_name(spec):
    """The measure's Chinese name the page's kicker prints over the headline, without the layout note in brackets (the kicker may read
    "<measure> (latest rank)"): None when what is left is empty, holds a digit, or holds no Chinese character (an English table title:
    no reviewed Chinese name). A Chinese name with an acronym in it (GDP per head) is a name."""
    kick = unbracketed(str(spec.get("kicker") or "")).strip()
    han = any(unicodedata.name(ch, "").startswith("CJK UNIFIED IDEOGRAPH") for ch in kick)
    return kick if kick and han and not FX.digit(kick) else None


# A measure's slot in the request's words (findings.py parts_story): "<measure|words>" stands for the measure's name the page's kicker prints
# (measure_name), else the words after the bar; filled once over the spec's wordings and its leaves' segments, so a head names the measure
# the page names, not a table family's.
MEASURE_TOKEN = re.compile(r"<measure\|([^<>|]*)>")


def reviewed_kicker(spec):
    """spec with its kicker the reviewed short name of the measure its tables are filed under (words.short_measure: the name the
    sections' heads print, findings.py and parts_story.py head_name), in place of the text step's wording, which is the model's and
    may read a composition as a ranking (q3: a ranking of the members' generation); the text step's kicker stays when the tables give no reviewed name, or
    two different ones (no one measure to name), as a head keeps the request's words then."""
    tables = spec.get("tables") if isinstance(spec.get("tables"), dict) else {}
    names = {short_measure(t.get("id") if isinstance(t, dict) and isinstance(t.get("id"), str) else k) for k, t in tables.items()} - {None}
    if len(names) == 1: spec["kicker"] = names.pop()
    return spec


def fill_measure(spec):
    """spec with every measure slot filled in place (MEASURE_TOKEN): its title, dek, closing line, the sections' wordings and the leaves' data."""
    name = measure_name(spec)
    def fill(x):
        if isinstance(x, str): return MEASURE_TOKEN.sub(lambda m: name or m[1], x)
        if isinstance(x, list): return [fill(v) for v in x]
        if isinstance(x, dict): return {k: fill(v) for k, v in x.items()}
        return x
    for k in ("title", "dek", "end", "sections"):
        if k in spec: spec[k] = fill(spec[k])
    if isinstance(spec.get("hero"), dict) and "leaves" in spec["hero"]: spec["hero"]["leaves"] = fill(spec["hero"]["leaves"])
    return spec


def chinese_heads(spec, leaves):
    """The leaves' data with the measure named in Chinese: where the findings child had only the English table title (the table has no
    reviewed Chinese name) a leaf's head, and a row that is labelled by the measure (the two ends' row), carry that title as one literal word
    with Latin letters; the page's own Chinese name of the measure (measure_name) stands there instead. Any other wording is left alone,
    as is a page with no such name; the source line keeps the table's own title."""
    name = measure_name(spec)
    out = dict(leaves)
    if not name: return out

    def swap(x, english):
        if isinstance(x, list) and len(x) == 1 and x[0] == {"w": english}: return [{"w": name}]
        if isinstance(x, list): return [swap(v, english) for v in x]
        if isinstance(x, dict): return {k: swap(v, english) for k, v in x.items()}
        return x
    for layer, d in leaves.items():
        t = d.get("title") if isinstance(d, dict) else None
        if isinstance(t, list) and len(t) == 1 and isinstance(t[0], dict) and set(t[0]) == {"w"} and re.search(r"[A-Za-z]", str(t[0]["w"])):
            out[layer] = swap(d, t[0]["w"])
    return out


def accent_only(spec):
    """hero.leaves with each titled section's leaf narrowed to the codes its headline names: in ACCENT_DATA its "accent" list, in
    ACCENT_ONLY given "accent_only" (a copy; the spec is not changed). One focal point a page, one meaning of red: only the page headline's
    subject (page_focus) may take the accent, and it takes it in every section whose picture draws it, whether that section's own headline
    names it or not, so red means the one subject all down the page (11-30, the q1 target page: the focus red in every chart that draws
    it; before, only the first such section kept it and later ones drew it in ink); a section whose picture does not draw the subject has
    no red, and no section has any when the headline names no member. A composition's 100% bars (PART_LAYERS) take it
    for the subject wherever they draw it as a part, and so does a rank of the same categories (page_fills: one category one colour on
    the page, 11-28); a line for the subject among its lines where its section's headline names it;
    winners_losers never (its accent is a column, a group). Sections handed with no page headline (a leaf's own check) are each
    narrowed to their own headline alone."""
    leaves = dict(spec["hero"].get("leaves") or {})
    paged = isinstance(spec.get("title"), str)    # a page: its headline holds the one focal point
    focus = page_focus(spec, leaves) if paged else []
    contrast = page_contrast(spec, leaves, focus) if paged else []
    paint = contrast_paint(leaves, focus, contrast) if paged else None   # (12-04) the second named object's one paint, every leaf alike
    for _, _, layer, _, title, _ in sections(spec):
        d, named = leaves.get(layer), headline_names(title)
        if title is None or not isinstance(d, dict): continue
        rows = {r.get("code") for r in d.get("rows") or [] if isinstance(r, dict)}
        series = {r.get("code") for r in d.get("series") or [] if isinstance(r, dict)} if layer == "line" else set()
        cells = {r.get("code") for r in d.get("cells") or [] if isinstance(r, dict)}   # a map's members (member_map, tile_map): drawn as its rows are
        drawn = rows | series | cells | {c for k in ("accent", "lead") for c in ([d[k]] if isinstance(d.get(k), str) else d.get(k) or []) if isinstance(c, str)}
        hl = named                                     # the members its headline names: still marked (in ink) where the leaf marks them
        named = [c for c in focus if c in drawn] if paged else named   # the page's subject wherever this picture draws it
        here = paged and bool(named)                   # this section's picture holds the page's focus
        nm = set(named)
        if paged:   # dark ink only for the headline's contrast, and only beside the focus it is the other end of; every other dark mark a mid grey
            d = leaves[layer] = {**d, "ink_only": [c for c in contrast if c in hl] if here else [], "contrast_paint": paint}
        if layer in ACCENT_DATA and (isinstance(d.get("accent"), list) or layer == "change_dots"):
            # change_dots' highlight_one auto picks its own row (the largest change): accent_only keeps it to the page's focus too
            # on a page the subject joins the leaf's own accent list wherever the picture draws it (the leaf picked its list by its own rule)
            acc = [c for c in d.get("accent") or [] if c in named] + ([c for c in named if c not in (d.get("accent") or [])] if paged else [])
            leaves[layer] = {**d, "accent": acc, **({"accent_only": list(named)} if layer == "change_dots" else {})}
        elif layer in ("glyph_row", "nest_area") and isinstance(d.get("accent"), (list, str)):
            # its one glyph's accent (a code, or a list of one) is no more than the colour and its name's weight; a group's or a period's
            # glyph is named by its own words, no name row a headline can name, so it is drawn without the accent
            leaves[layer] = {**d, "accent": [c for c in ([d["accent"]] if isinstance(d["accent"], str) else d["accent"]) if c in named]}
        elif layer == "rankbar" and isinstance(d.get("highlight"), str):
            # the rows its headline names are marked (both ends of a "highest ... lowest" title), the whole's row as it was; the headline leads:
            # the row it names first alone takes the accent (one red bar), the other marked rows are drawn in ink (rankbar: accent_only)
            lead = next((c for c in [*headline_order(title), *named] if c in rows and c in nm), None)
            leaves[layer] = {**d, "highlight": ",".join(dict.fromkeys([d["highlight"], *sorted(set(hl) & rows)])), "accent_only": [lead] if lead else []} if rows else d
        elif layer == "rank_slope" and isinstance(d.get("accent"), list):
            acc = list(dict.fromkeys([*sorted(set(hl) & rows), *d["accent"]]))[:3]   # the named rows first, at most the leaf's three
            leaves[layer] = {**d, "accent": acc, "accent_only": named}
        elif layer == "rank_steps" and paged:
            # (12-04) its marked rows are the page's subject (the accent) and, on a page whose headline names two (page_contrast), the
            # other one in the second colour (accent2): one row by default, two on a two-subject page, never a row the headline does not name
            acc = [c for c in focus if c in rows][:1] + ([c for c in contrast if c in rows][:1] if any(c in rows for c in focus) else [])
            leaves[layer] = {**d, "accent": acc, "accent_only": acc}
        elif layer == "dot_strip" and isinstance(d.get("lead"), list):
            lead = list(dict.fromkeys([*d["lead"], *sorted(set(hl) & rows)]))   # a named row of the strip is named on a leader, in the accent where it is the focus
            leaves[layer] = {**d, "lead": lead if len(lead) <= DOT_LEAD_MAX else d["lead"], "accent_only": named}
        elif layer in MAP_LAYERS and paged:   # a map also hears which members its own section's headline names (the red's key: wbkit.key_labelled)
            leaves[layer] = {**d, "accent_only": named, "headline_names": sorted(set(hl) & drawn)}
        elif layer in ACCENT_ONLY: leaves[layer] = {**d, "accent_only": named}
        elif layer in PART_LAYERS and paged:   # the subject wherever the bars draw it as a part; another part they highlight (a use) in ink
            leaves[layer] = {**d, "accent_only": [c for c in focus if c in (d.get("parts") or [])]}
        elif layer == "line": leaves[layer] = {**d, "accent_only": [c for c in named if c in series]}
        elif layer == "winners_losers": leaves[layer] = {**d, "accent_only": []}
    grid = leaves.get("unit_grid")
    if isinstance(grid, dict) and isinstance(grid.get("pair"), list):   # a pair of grids holds the colour keys in each grid (its own top level holds the lines under both)
        top = ("accent_only", "ink_only", "contrast_paint")
        leaves["unit_grid"] = {**{k: v for k, v in grid.items() if k not in top}, "pair": [{**g, **{k: grid[k] for k in top if k in grid}} for g in grid["pair"]]}
    return page_fills(spec, leaves, focus, contrast) if paged else leaves


# (12-04) The leaves that draw the page headline's second named object in a colour of its own (var(--accent2), palette.accent2) beside the
# subject's accent, on a two-subject page (accent_only gives them both codes): the page then declares --accent2 (palette.root_css two).
TWO_COLOUR_LAYERS = ("rank_steps",)


def two_colours(spec):
    """Whether a picture of the page draws a second named object in its own colour (a TWO_COLOUR_LAYERS leaf given two accent codes)."""
    if not isinstance(spec.get("title"), str): return False
    leaves = accent_only(spec)
    return any(len((leaves.get(l) or {}).get("accent") or []) == 2 for l in TWO_COLOUR_LAYERS)


def contrast_paint(leaves, focus, contrast):
    """The one paint of the page headline's second named object in every chart of the page (the only source; wbkit.contrast_paint reads it):
    its own colour (var(--accent2)) where a TWO_COLOUR_LAYERS leaf draws both named objects (the page then declares --accent2), else the
    ink (wbkit.INK_MARK), as before. So the object never stands in the ink in one chart and in the second colour in another."""
    if not focus or not contrast: return K.INK_MARK
    rows = lambda d: {r.get("code") for r in (d or {}).get("rows") or [] if isinstance(r, dict)}
    two = any(focus[0] in rows(leaves.get(l)) and contrast[0] in rows(leaves.get(l)) for l in TWO_COLOUR_LAYERS)
    return "var(--accent2)" if two else K.INK_MARK


# One category, one colour, the whole page (11-28): a part drawn by a composition's 100% bars (PART_LAYERS) and by the ranked categories
# (rankbar) keeps one fill in each. The map is made once, in section order, from the 100% bars: the page headline's subject in the accent,
# a bar's highlighted part that is the headline's contrast (page_contrast) in ink, another highlighted part the middle grey (11-29: it was
# in ink, a second focus beside the red; it stands out by its bold name, first in its bar), every other part a grey of the bar's turn
# (wbkit.PART_GREYS, lightest, darkest, middle: the first bar's colours are the ones it drew alone), a part a bar met first keeping its
# colour in every later bar (a new one in a later bar takes the turn's next grey that differs from its neighbours').
# A rank whose every row is such a part, or a part merged into a
# bar's residual (its data "fill_as": {row: the residual's code}), takes the same colours; its highlighted row stands out by its bold name,
# not by a colour, and the subject's row is red as it is in the bars (accent_only). A rank of any other rows keeps its own look.
def page_fills(spec, leaves, focus, contrast=()):
    """hero.leaves with "fills" ({code: fill}, wbkit.page_fills_of) given to each 100% bar, to the page's sankey and to a rank of the same
    categories (a copy)."""
    style = (spec.get("hero") or {}).get("style") or {}
    # (12-03) the page's colour set (palette.name_of): its category colours in turn, each category one colour over the whole page (a colour
    # is given a second category only when the set's are all in use)
    pool = tuple(PAL.tokens(PAL.name_of(spec))["parts"])
    fills, rank = {}, None
    for _, _, layer, _, _, _ in sections(spec):
        d = leaves.get(layer)
        if not isinstance(d, dict): continue
        if layer == "rankbar": rank = layer
        parts = d.get("parts")
        if layer not in PART_LAYERS or not isinstance(parts, list) or not parts or not all(isinstance(p, str) for p in parts): continue
        hl = (style.get(layer) or {}).get("highlight") or parts[0]
        order = [hl] + [p for p in parts if p != hl] if hl in parts else list(parts)
        def take(*avoid):
            used = [v for v in fills.values() if v in pool]
            return min((c for c in pool if c not in avoid), key=lambda c: (used.count(c), pool.index(c)), default=pool[0])
        if order[0] not in fills: fills[order[0]] = K.ACCENT if order[0] in focus else K.PART_INK if order[0] in contrast else take()
        prev = fills[order[0]]
        for i, p in enumerate(order[1:], 1):
            if p not in fills:
                nxt = fills.get(order[i + 1]) if i + 1 < len(order) else None
                # the residual ("the rest": a class, not a category) is the neutral grey, not a hue of the set, so the ranked uses merged into it
                # (fill_as) are one grey keyed "the rest", not a second meaning of a category colour
                fills[p] = K.PART_GREYS[0] if p == (d.get("rest") or {}).get("code", "_rest") else take(prev, nxt)
            prev = fills[p]
    if not fills: return leaves
    out = dict(leaves)
    for layer in PART_LAYERS:
        d = out.get(layer)
        if isinstance(d, dict) and isinstance(d.get("parts"), list):
            out[layer] = {**d, "fills": {p: fills[p] for p in d["parts"] if p in fills}}
    d = out.get("sankey")   # a sankey of the page: its sources the bars draw keep the bars' colours (sankey.source_tones)
    if isinstance(d, dict) and fills:
        out["sankey"] = {**d, "fills": dict(fills), "accent_only": list(dict.fromkeys([*(d.get("accent_only") or []), *(c for c, v in fills.items() if v == K.ACCENT)]))}
    d = out.get(rank) if rank else None
    if isinstance(d, dict) and isinstance(d.get("rows"), list) and d["rows"]:
        alias = d.get("fill_as") if isinstance(d.get("fill_as"), dict) else {}
        codes = [r.get("code") if isinstance(r, dict) else None for r in d["rows"]]
        mine = {c: fills.get(alias.get(c, c)) for c in codes}
        if all(mine.values()):   # every row a category of the page's bars (or merged into one's residual)
            red = [c for c in codes if mine[c] == K.ACCENT]
            out[rank] = {**d, "fills": mine, "accent_only": list(dict.fromkeys([*(d.get("accent_only") or []), *red]))}
    return out


# The single column's key line (11-30): a line over a section's picture with what its marks mean that the chart does not say itself.
# The page's first picture carries the accent line (red is what the page headline names, grey the rest), said once a page; a section
# adds its own kind's LEGEND line unless its leaf keys its marks in its own legend (KEY_SELF: the map's classes and red, the cells' pale
# line). The column pages had no such line: the legend block stood only under a thesis, which no column page draws (0/7 pages said
# what red means; a reference page keys every graphic over its marks, title and one line, 10-40 px over them). The line is words alone,
# no swatch: the page's legend rule (11-27) lets only a classed chart hold a colour key, and a swatch over a bar chart is one.
KEY_SELF = ("member_map", "tile_map", "small_multiples")
KEY_GAP = 10   # px: between the key line and the picture under it


def key_rows(layer, first, leaves=None):
    """The (swatch, word) items of a section's key line: the accent line on the page's first picture, then its kind's line (legend_rows)."""
    return [] if layer in KEY_SELF else list(legend_rows([layer], leaves))


def key_height(rows, w):
    """The key line's height at width w: its items' words in a row, 26 px apart, wrapping onto more lines (an item wider than w wraps too)."""
    lines, cur = 0, 0.0
    for _, wd in rows:
        iw = K.tw(word(wd), LEGEND_PX)
        if iw > w * 0.97: lines, cur = lines + count_lines(word(wd), LEGEND_PX, w), 0.0   # an item of its own lines; the next starts under it
        elif cur and cur + LEGEND_GAP + iw <= w: cur += LEGEND_GAP + iw
        else: lines, cur = lines + 1, iw
    return lines * LEGEND_LH


def key_html(rows, x, y, w):
    items = "".join(f'<span class="ki" data-word="{wd}">{html.escape(word(wd), quote=False)}</span>' for _, wd in rows)
    return f'<div class="keyline" data-part="legend_key" style="left:{x:g}px;top:{y:g}px;width:{w:g}px">{items}</div>'


def legend_html(layers, box=None, leaves=None):
    """The 'how to read this page' block: the accent line, then a line for each picture kind on the page that needs one (no number in it);
    `box` is the layout's (x, y, w, h) of it."""
    items = "".join(f'<li><span class="sw {sw}"></span><span data-word="{w}">{html.escape(word(w), quote=False)}</span></li>' for sw, w in legend_rows(layers, leaves))
    # (12-01) no "how to read this page" title over the lines: an editor's word; the lines and their data-legend box stay (layer 1's tree.roles
    # reads the chain's line there)
    return f'<section class="sec" data-id="legend" data-layout="bare"{place(box)} data-aside="legend"><div class="legend" data-legend="story"><ul>{items}</ul></div></section>'


def place(box):
    """The absolute place of a box (x, y, w, h) as a style attribute; every block of a story page stands where the layout put it."""
    return f' style="left:{box[0]:g}px;top:{box[1]:g}px;width:{box[2]:g}px;height:{box[3]:g}px"' if box else ""


# ---------------------------------------------------------------------------------------------------------------------------------
# The page's layout, made once at the size phase (run.py) and kept for the page phase: every section's box on the page (x, y, w, h), where
# its words and its picture stand inside the box, and the page's whole height. The panel layer 1 is told is the page itself, so each story
# layer reports its texts at the place its picture has on the page, and layer 1's rules (out of the panel, over another text, on a line)
# run over the real page. The words are html, whose height the browser settles: each block's height is counted here by the same text
# widths as the pictures' words (wbkit.tw), kept a little on the generous side (a line is counted when it is 3 % short of full), and the
# page puts the pictures at the counted places, so the pictures stand where the layout says whatever the words come to.
TOP_GAP, SEC_GAP, KICK_H, KICK_GAP = 20, 54, 38, 22     # px: the first row's top, between two rows, a kicker pill with its margin, the words over a picture
# A section head is 19 px (1.19 x the body; SCMP's pages set 18.7-21 px over 16, ours was 21 and before that 24), and stands 24 px over
# its words; a second paragraph (AN_GAP) stands 24 px under the first: SCMP sets 20-30 px there (0.8-1.2 line), ours were 8 (rendered
# measure 11-29), then 20; the q1 target page (11-30) sets 19, 20 and 24. The head's margin was 20 until 12-01: one near step (24) for the
# head to its words, a paragraph to the next and the words to their picture (COLUMN_GAP), so a page's blank between blocks takes few sizes
# (rules-1130 rule 3: 7-9 rendered sizes a story page, 5 at most): 12 (AID_GAP, a key line to its picture), 24, 56 (COLUMN_NOTE_GAP, a
# band's caption to the next head), 96 (COLUMN_SEC_GAP), and a band's own height.
H2_PX = 40   # R2: a section head is a 40 px serif sentence
H2_LH, P_LH, H2_MB, NOTES_MT, NOTE_PAD, NOTE_GAP = H2_PX * 1.3, BODY_PX * BODY_LH, 24, 20, 20, 12   # h2 H2_PX/1.4, p 16px/1.8, its margin, the notes' top margin, a card's padding, between two cards
LEGEND_PAD, LEGEND_GAP = 28, 26
H1_PX, H1_LH = 60, 72   # the column page's headline (R1: 56-66 px, at most two lines, one accent number)
DEK_PX, DEK_LH = 21, 36   # its lead (R1: 21 px / 1.7)
LEGEND_PX = 14; LEGEND_LH = LEGEND_PX * 1.6   # the legend's item words (css .story .legend), 14px/1.6
AID_GAP, AID_SIZE = 12, 14   # px: the single column's reading line under its picture (css .story .how): the gap above it, 14px/1.6, grey
AID_LH = AID_SIZE * 1.6
# A section's analysis paragraph (spec.sections[i].analysis): at most this many sentences (a paragraph of the page's prose holds three at
# most), each ending at one of these marks, set 16px/1.8 (P_LH) AN_GAP px under the words above it
ANALYSIS_MAX, AN_GAP = 3, 24
SENTENCE_END = re.compile(r"(?<=[\u3002\uff01\uff1f!?])")   # the Chinese full stop, exclamation and question marks, and the Latin two


# The single column's words (its heads, "so what" lines and analysis paragraphs) are set in the page's serif (tokens.css --serif: Songti SC,
# the CJK punctuation in PingFang SC, both full width). Their Latin, digits and spaces are counted at that font's own advances (hmtx /
# unitsPerEm of Songti SC Regular and Bold, 0x20-0x7e; the wider of the two, as a bold number stands in regular words) and a CJK character
# at one em, with 1 % to spare: on the 14 rendered pages of 11-30 (works/rules-1130) this counts every one of the 45 analysis and "so what"
# paragraphs at its rendered lines, where wbkit.tw (0.58 em for every Latin character, a space and a digit too) with 3 % to spare counted 16
# of 74 heads and paragraphs a line long, and the column left that line blank under them (rule 3's 45-80 px gaps over a picture).
SERIF_ADV = {chr(0x20 + i): max(a, b) / 1000 for i, (a, b) in enumerate(zip(
    map(int, "250 219 406 667 448 823 729 177 292 292 427 667 219 313 219 500 469 469 469 469 469 469 469 469 469 469 219 219 667 667 667 365 917 "
             "679 618 635 771 658 566 771 766 354 333 741 576 847 773 780 566 770 636 477 617 710 680 888 700 659 653 271 500 271 500 501 333 "
             "504 521 412 514 431 327 469 532 270 224 474 272 785 532 508 525 523 362 364 323 518 470 667 457 422 424 479 500 479 667".split()),
    map(int, "250 219 406 667 448 823 729 177 292 292 427 667 219 313 219 500 469 469 469 469 469 469 469 469 469 469 219 219 667 667 667 365 917 "
             "687 629 636 773 664 576 770 791 354 334 745 588 904 781 774 579 765 678 469 625 717 690 901 707 672 643 271 500 271 500 507 333 "
             "498 519 408 517 427 343 445 531 270 237 497 271 781 531 495 522 521 370 361 333 524 472 667 454 442 410 479 500 479 667".split())))}
SERIF_SPARE = 0.99


def serif_tw(s, size):
    """The width of words in the column's serif (SERIF_ADV); a character it does not list counts as wbkit.tw counts it."""
    return sum(SERIF_ADV[ch] * size if ch in SERIF_ADV else K.tw(ch, size) for ch in s)


def count_lines(text, size, w, serif=False):
    """How many lines the words take in a column w px wide at this size (at least one for words). `text`: plain words, or segments
    [(text, src)] (line_units) whose entries are each one unit, as the page keeps a name whole (prod.CSS nowrap). A heading's run
    (heading_units, src KEEP) wider than the column breaks anywhere, as the page's overflow-wrap does. serif: the column's serif words,
    counted at the font's advances (serif_tw, SERIF_SPARE); otherwise at wbkit.tw with 3 % to spare."""
    tw_, spare = (serif_tw, SERIF_SPARE) if serif else (K.tw, 0.97)
    sg = [(text, None)] if isinstance(text, str) else [x for x in text if x[0]]
    sg = [(t, None) if s_ == KEEP and tw_(t, size) > w * spare else (t, s_) for t, s_ in sg]
    return max(1, len(K.lay(sg, size, w * spare, measure=tw_ if serif else None))) if sg and any(t for t, _ in sg) else 0


NAME_SPAN = re.compile(r'<span\b[^>]*\bdata-src="(name:[^"]*)"[^>]*>([^<]*)</span>')


def line_units(markup):
    """A piece of markup's words as wbkit.lay segments: each name the name table gives (a span data-src="name:...", which the page
    never breaks inside: prod.CSS) one unit marked with its row, every other word plain, broken as any."""
    out, at = [], 0
    for m in NAME_SPAN.finditer(markup):
        out += [(plain(markup[at:m.start()]), None), (html.unescape(m[2]), html.unescape(m[1]))]
        at = m.end()
    return [(t, s) for t, s in out + [(plain(markup[at:]), None)] if t]


# A heading (the page's h1, a section's h2) never breaks inside a word (GB/T 15835-2011 5.1.7.2: a number stays on one line; a Chinese word
# split over two lines, a two-character word cut in the middle, reads as two): the page sets them word-break:keep-all (CSS), so a line breaks only after a space or a
# mark (the comma, the full stop, a closing bracket ...), and a run wider than the column breaks anywhere (overflow-wrap:anywhere); a
# number keeps its unit (b.n nowrap). The layout counts a heading's lines by the same runs (heading_units), each one unit (src KEEP).
KEEP = "keep"
KEEP_BREAK = re.compile(r"(?<=[ \u3001\u3002\uff0c\uff1b\uff1a\uff01\uff1f\uff09\u300d\u300f\u3011!?)])")   # not the latin comma: it groups a number's thousands


def heading_units(markup):
    """A heading's markup as wbkit.lay segments: its words cut where keep-all lets a line break (KEEP_BREAK), each run one unit."""
    text = DATE_SPACE.sub("\\1\u00a0", "".join(t for t, _ in line_units(markup)))   # (the count only: the page keeps its plain space, held by .nw)
    return [(r, KEEP) for r in KEEP_BREAK.split(text) if r]


def repeats(layer, notes, printed):
    """A note adds to its section's title and text: refuse a note whose numbers (its own and the ledger entries in its words) are all
    ledger entries the title or the text already prints (the same fact, whatever its part: .n, .r, .w, .wu, .p and .pu are one), so no card only
    says again."""
    base = lambda src: re.sub(r"\.(n|r|w|wu|p|pu)$", "", src)
    have = {base(m) for m in re.findall(r'data-src="((?:fact|series|record):[^"]*)"', printed)}
    for j, (num, sg, _) in enumerate(notes):
        nums = {base(num)} | {base(x["src"]) for x in sg if isinstance(x, dict) and "src" in x}
        if nums <= have:
            raise FX.Refused(f"page: {layer}'s note {j + 1} ({num}) prints only numbers its section's title or text already prints; a note adds a number and what it is set against")


HEAD_RELATIONS = ("times", "diff")   # the quantity relations a section headline may be marked with (layer 1 quantity_holds)


DATE_UNIT = re.compile(r"(<span\b[^>]*>\d[\d,.]*</span>) ([\u5e74\u6708\u65e5\u5b63])")   # a number's ledger span, a space, then the year, month, day or quarter word
DATE_SPACE = re.compile(r"(\d) (?=[\u5e74\u6708\u65e5\u5b63])")   # the same in a heading's plain words (the layout's line count)


def keep_date_unit(h):
    """A heading's date number and its word (2023 + year) stay on one line: both in one nowrap span, the space between them still the plain
    space the ledger and the bake check read (12-06: a three-line head broke "2023 / year"; a no-break space there was read back as a plain one
    and refused). heading_units counts the pair as one run."""
    return DATE_UNIT.sub(r'<span class="nw">\1 \2</span>', h)


# (12-07, R1 of works/critic-1201/level7-round3-1207.md) A number and its unit, a rank and its word ("di 43 ming"), and the two words that carry a
# ratio (percentage points, simple average) never stand split over two lines, in a head, the lead and a paragraph alike (GB/T 15835-2011 5.1.7.2): each
# one nowrap span (css .nw), the text inside unchanged. scripts/check_wrap_pages.py asks Chrome for the lines of the same runs.
RUN_WORD = "(?:\u4e2a\u767e\u5206\u70b9|\u767e\u5206\u70b9|\u500d|\u540d|\u4f4d|\u4e2a)"   # percentage points (with its measure word), times, rank, rank, count
NUM_RUN = re.compile('(?:\u7b2c )?<b class="n"[^>]*>(?:(?!</b>).)*</b>(?: ?' + RUN_WORD + ")?")   # (a rank's first word, a number in <b class="n">, its unit word)
BARE_RUN = re.compile('<span data-src="(?:fact|series):[^"]*">[\\d,.]+</span> ?' + RUN_WORD)   # a number's ledger span with no <b> and a unit word
RUN_MAX = 12   # the longest run (number and unit, in characters) kept whole: "51.4" with the three-character percentage-point unit is 9
WORD_RUN = re.compile("\u4e2a?\u767e\u5206\u70b9|\u7b80\u5355\u5e73\u5747")   # percentage points, simple average


def keep_runs(h):
    """`h` (a head's, the lead's or a paragraph's html) with each number and its unit word (NUM_RUN, BARE_RUN), the date number and its word
    (keep_date_unit) and the words WORD_RUN in one nowrap span: only the wrapping changes, every character and mark stays as it was."""
    wrap = lambda m: f'<span class="nw">{m[0]}</span>'
    # (a bare ledger span with its unit word only outside the <b class="n"> runs, whose own unit is inside them; a run longer than RUN_MAX characters, a number
    # with a long unit of words, is left as it was: it would not fit a narrow column, 14.5 + tonnes of CO2 equivalent per person)
    h = "".join((x if len(re.sub(r"<[^>]*>", "", x)) > RUN_MAX else f'<span class="nw">{x}</span>') if i % 2 else BARE_RUN.sub(wrap, x) for i, x in enumerate(re.split("(" + NUM_RUN.pattern + ")", keep_date_unit(h))))
    out, stack = [], []   # the open spans (True: a nowrap one); words in text outside any nowrap span get theirs
    for x in re.split(r"(<[^>]*>)", h):
        if x.startswith("<"):
            if x.startswith("<span"): stack.append(x.startswith('<span class="nw"'))
            elif x == "</span>" and stack: stack.pop()
            out.append(x)
        else: out.append(x if any(stack) else WORD_RUN.sub(wrap, x))
    return "".join(out)


def head_marked(t_html, cmp):
    """A section headline's words marked with its quantity relation (the section's "head_cmp": {"rel", "a", "b"}, the findings' own: a
    multiple or a difference of two facts the page declares), so layer 1's comparison check reads the headline's number against the rows:
    one span over the whole headline carrying data-cmp, data-a and data-b. A headline with none is as it was; any other relation refuses."""
    if not cmp: return t_html
    rel, a, b = cmp.get("rel"), cmp.get("a"), cmp.get("b")
    if rel not in HEAD_RELATIONS or not all(isinstance(x, str) and re.fullmatch(r"fact:[a-z0-9_]+", x) for x in (a, b)):
        raise FX.Refused(f"page: a section headline's relation {cmp!r} is no {'|'.join(HEAD_RELATIONS)} of two facts")
    return f'<span data-cmp="{rel}" data-a="{a}" data-b="{b}">{t_html}</span>'


def pieces(spec, c, secs, kn):
    """What each titled section prints around its picture, {index: dict(kicker, t_html, x_html, head, notes: [(num src, segs)], note_list,
    title, text, items)}: the markup, and its plain words for the layout to count."""
    out, column = {}, kn["layout"] == "column"
    for i, sid, layer, kicker, title, text in secs:
        if title is None: continue
        t_html = keep_runs(title_units(FX.worded(spec, c.F, f"sections.{i}.title", title)))
        x_html = keep_runs(FX.worded(spec, c.F, f"sections.{i}.text", text, prose=True)) if text is not None else ""
        own = OWN_READING.get(layer)
        mine = ((spec["hero"].get("leaves") or {}).get(layer) or {}).get("how")   # the leaf's data gives its reading line (wbkit.reading_line)
        if column and (mine or (own and K.knob(spec["hero"], layer, own[0]) == own[1])): x_html = ""   # one reading line a section: the leaf's own, at its legend
        if column: kicker = None   # the column has no pill: the kicker only names the chart for a screen reader (story_page)
        so = spec["sections"][i].get("so") if column else None
        so_html = keep_runs(title_units(FX.worded(spec, c.F, f"sections.{i}.so", so, prose=True))) if so else ""
        an = spec["sections"][i].get("analysis")
        an_html = keep_runs(FX.worded(spec, c.F, f"sections.{i}.analysis", an, prose=True)) if an else ""
        an_p = f'<p class="an" data-part="analysis">{an_html}</p>' if an_html else ""
        h2_html = head_marked(t_html, spec["sections"][i].get("head_cmp"))
        aside = column and spec["sections"][i].get("beat") == "aside"
        h2_px = ASIDE_PX if aside else H2_PX
        if aside: t_units = sum((serif_tw)(plain(u), max(14, h2_px * 0.6)) for u in UNIT_SPAN.findall(t_html))
        if column:   # the "so what" line under the headline; the text, which says how to read the picture, goes under the picture, small and grey
            so_p = f'<p class="so" data-part="so_what">{so_html}</p>' if so_html else ""
            head = f'<h2 data-section="{sid}"{" class=aside" if aside else ""}>{h2_html}</h2>{so_p}{an_p}'
        else:
            head = (f'{f"<div class=kick>{prod.esc(kicker)}</div>" if kicker else ""}<h2 data-section="{sid}">{h2_html}</h2>'
                    f'{f"<p>{x_html}</p>" if x_html else ""}{an_p}')
        notes = [] if column else notes_items(spec, layer, kn)
        repeats(layer, notes, t_html + x_html)
        items = [(FX.text(num), line_units(seg_html(sg, "a note")), u) for num, sg, u in notes]
        # the plain words (one headline, once) and the same as line units, a name one (the layout counts their lines by these)
        out[i] = dict(kicker=kicker, t_html=t_html, x_html=x_html, head=head, note_list=notes_html(spec, layer, kn), title=plain(t_html), text=plain(x_html), items=items,
                      # the title's long unit (title_units) stands at 60% of its H2_PX (css .story h2 b.n .u) and never breaks: counted as
                      # the line short by its width at that size, not as H2_PX words (which put a one-line title on two)
                      title_u=heading_units(UNIT_SPAN.sub("", t_html)), title_unit=t_units if aside else sum((serif_tw if column else K.tw)(plain(u), H2_UNIT_PX) for u in UNIT_SPAN.findall(t_html)), h2_px=h2_px,
                      text_u=line_units(x_html), so_u=line_units(so_html), an_html=an_html, an_u=line_units(an_html), analysis=plain(an_html),
                      so_html=so_html, so=plain(so_html), so_unit=max((serif_tw(plain(u), BODY_PX) for u in re.findall(r'<span class="u">(.*?)</span>', so_html)), default=0.0))
    return out


# A difference the page prints is worked out from the unrounded data (layer 1's minus, as statistical offices do: the rounding is the
# last step), so it can differ in its last digit from the two rounded ends the same section prints (q4 11-30: 7.8 -> 9.3, a change of
# 1.6; q3: 2,850,640 -> 2,772,717, a fall of 77,924). rounding_off finds such a section; the page is to say so in words (ROUNDING_WORD,
# no number: a number there would be one the ledger does not hold), as such offices footnote it: one line at the page's sources when any
# section is off (story_page; not a p.how under the picture, which the column no longer prints, ColumnSoWhat).
ROUNDING_WORD = "story.column.rounding"
LEAD_NUM = re.compile(r"[-\u2212]?\d[\d,]*(?:\.\d+)?")


def printed_number(s):
    """The first number of a ledger entry's text as a float and its decimals ((None, 0) without one): '2,850,640' -> (2850640.0, 0)."""
    m = LEAD_NUM.search(s or "")
    if not m: return None, 0
    t = m[0].replace(",", "").replace("\u2212", "-")
    return float(t), len(t.split(".")[1]) if "." in t else 0


def rounding_off(spec, parts, leaf):
    """Whether a section prints a difference (a fact of op minus) that its own two printed ends do not give: the entries the section's
    words (parts: their html, entries as printed) and its leaf's data name (at its picture's width, FX.wide; a period's entry left out), each minus among
    them whose two operands are both printed in the section (one of an operand's ledger entries prints a number the section prints: a leaf
    may print the same value under a key of its own), and the ends' difference, at the printed difference's decimals, is not the printed
    difference. Every number is the ledger's text, as the page prints it; none without a ledger."""
    led = FX.LEDGER or {}
    if not led: return False
    src_re = r"fact:[a-z0-9_]+(?:\.[a-z]+)*"
    srcs = {x for x in re.findall(src_re, "".join(parts)) + [FX.wide(y) for y in re.findall(src_re, json.dumps(leaf or {}, ensure_ascii=False))]
            if x in led and not PERIOD_PART.search(x)}   # the words' html prints its entries as they stand; a leaf at its picture's width
    val = lambda src: printed_number(led.get(src))
    shown = {val(x)[0] for x in srcs} - {None}
    facts = spec.get("facts") or {}
    for x in sorted(srcs):
        k = x[5:].split(".")[0]; d = facts.get(k) or {}
        if d.get("op") != "minus": continue
        v, dec = val(x); ends = []
        for o in (d.get("a"), d.get("b")):
            got = [val(e)[0] for e in (f"fact:{o}", f"fact:{o}.n", f"fact:{o}.w", f"fact:{o}.p", f"fact:{o}.r") if e in led and val(e)[0] in shown]
            if got: ends.append(got[0])
        if v is None or len(ends) < 2: continue
        if round(abs(ends[0] - ends[1]), dec) != round(abs(v), dec): return True
    return False


UNIT_SPAN = re.compile(r'<span class="u">(.*?)</span>')   # a long unit after a number (title_units)
ASIDE_PX = 28   # (12-05) an aside beat's head (a section's "beat": "aside", findings.column_beats): a smaller sans line, the note's weight, not the argument's 40 px serif
H2_UNIT_PX = max(14, H2_PX * 0.6)   # its size in a section title (css .story h2 b.n .u: max(14px, .6em) of the H2_PX h2; 14 px is the page's text floor)


def col_height(pc, w, kn, with_notes):
    """The words' column of a titled section w px wide: the kicker, the title, the text, and (with_notes) the notes under them."""
    h = (KICK_H if pc["kicker"] else 0) + count_lines(pc["title_u"], H2_PX, w - pc.get("title_unit", 0.0)) * H2_LH + H2_MB + count_lines(pc["text_u"], BODY_PX, w) * P_LH
    h += analysis_height(pc, w)
    return h + (NOTES_MT + notes_height(pc, w, kn) if with_notes and pc["items"] else 0)


def column_words_height(pc, w):
    """The words over a picture of the single column w px wide: the title and the "so what" line (the text stands under the picture), all in the
    column's serif (count_lines serif). A head with no words under it stands one near step over its picture, as the words do (COLUMN_GAP):
    its own margin is not counted on top of that gap (12-01: one step, 24 px, where H2_MB + COLUMN_GAP would leave 48, over SCMP's
    head_next 45)."""
    # a long unit does not break (css nowrap): the line is counted as if short by the unit's width, so a unit carried over whole is counted
    under = pc["so"] or pc.get("an_html")
    px = pc.get("h2_px", H2_PX)
    return (count_lines(pc["title_u"], px, w - pc.get("title_unit", 0.0), serif=True) * px * 1.3 + (H2_MB if under else max(0, H2_MB - COLUMN_GAP))
            + (count_lines(pc["so_u"], BODY_PX, w - pc["so_unit"], serif=True) * P_LH if pc["so"] else 0) + analysis_height(pc, w, serif=True, after_head=not pc["so"]))


def analysis_height(pc, w, serif=False, after_head=False):
    """The analysis paragraph of a section's words w px wide (its gap above it included); 0 with none. serif: counted in the column's serif
    (count_lines). after_head: it stands right under the head, whose bottom margin (H2_MB, already counted) and its own top margin (AN_GAP)
    collapse to the larger of the two in the browser, so only what AN_GAP has over H2_MB is added (12-01: the column counted both, 44 px for
    a 24 px gap, and left the 20 over the picture)."""
    gap = max(0, AN_GAP - H2_MB) if after_head else AN_GAP
    return gap + count_lines(pc["an_u"], BODY_PX, w, serif=serif) * P_LH if pc.get("an_html") else 0


def analysis_test(markup):
    """Why an analysis paragraph (its markup) is refused, or None: more than ANALYSIS_MAX sentences, or a sentence that prints no number
    from the ledger (number_entries, less a fact's period: a year, a month or a half, fact:<k>.t...; a year or a name alone is no number). A
    sentence ends at a full stop, an exclamation or a question mark, Chinese or Latin."""
    said = [x for x in SENTENCE_END.split(markup) if plain(x).strip()]
    if len(said) > ANALYSIS_MAX: return f"it holds {len(said)} sentences, more than {ANALYSIS_MAX}"
    for j, x in enumerate(said):
        if not [s_ for s_, _ in number_entries(x) if not PERIOD_PART.search(s_)]:
            return f"its sentence {j + 1} prints no number from the ledger: {plain(x).strip()!r}"
    return None


PERIOD_PART = re.compile(r"\.t(\.[a-z]+)?$")   # a fact's period entry (fact:<k>.t, .t.y, .t.m, .t.h): a date, not a number of the data


def aid_height(pc, w):
    """The reading line under a picture of the single column w px wide (its gap above it included); 0 with no text."""
    return AID_GAP + count_lines(pc["text_u"], AID_SIZE, w) * AID_LH if pc["text"] else 0


def notes_height(pc, w, kn):
    """The notes list of a section w px wide: a card each, its number cell (note_cell) then its words, as tall as the taller of the two (a card
    has 14 px padding each side, a 3 px rule, a 12 px gap)."""
    ns, tot = kn["note_size"], 0.0
    for num, txt, u in pc["items"]:
        cw, ch = note_cell(num, u, ns)
        tot += NOTE_PAD + 4 + max(count_lines(txt, ns, w - 28 - 3 - 12 - cw) * ns * 1.5, ch)
    return tot + NOTE_GAP * max(0, len(pc["items"]) - 1)


def legend_height(layers, leaves=None):
    """The legend block (padding 14 px a side): its first line, LEGEND_LH, and its items' lines. The items fill one line when they fit; otherwise
    they take the lines under it, each (a row of items that wraps) two lines high but the last, one, a 26 px gap between two. (12-01) The block
    has no title word: the first line is the items' own."""
    title = 0.0
    items = [26 + 8 + K.tw(word(w), LEGEND_PX) for _, w in legend_rows(layers, leaves)]
    if title + 28 + sum(items) + LEGEND_GAP * (len(items) - 1) <= PAGE_W - 36: return LEGEND_PAD + LEGEND_LH
    rows, cur = 1, 0.0
    for w in items:
        if cur and cur + LEGEND_GAP + w > PAGE_W - 36: rows += 1; cur = 0.0
        cur += w + (LEGEND_GAP if cur else 0)
    return LEGEND_PAD + LEGEND_LH + 28 + (rows - 1) * (2 * LEGEND_LH + LEGEND_GAP) + LEGEND_LH


def bignums_height(markup):
    """The header's big numbers (column.cl_bignums' html): a row of cells, each its number's line at the size it was fitted to and its label's lines."""
    w = int(re.search(r"width:(\d+)px", markup)[1]); cols = int(re.search(r"repeat\((\d+),1fr\)", markup)[1]); cell = (w - 22 - (cols - 1) * 24) / cols
    heights = []
    for m in re.finditer(r'<div class="bn"(?: data-hot)?><div class="bv" style="font-size:(\d+)px[^"]*">.*?</div><div class="bl">(.*?)</div></div>', markup):
        heights.append(int(m[1]) * 1.2 + count_lines(line_units(m[2]), 12, cell) * 17)
    rows = [heights[i:i + cols] for i in range(0, len(heights), cols)]
    return sum(max(r) for r in rows) + 18 * (len(rows) - 1)


# (12-05, R15) The big-number block of the single column: between two charts, its own element (not inside a section's box), one number of the finding
# of the section above it with a plain label from the word table (story.big.*), at the page's hero-number style (the .bn/.bv/.bl of the header's big
# numbers, centred, in ink: the accent stays the page's one red subject's). A section's spec gives its candidates in order (sections.<i>.block: a
# list of {"fact", "label": {"word", fills}}, findings.column_block); the first whose printed number the h1, the lead and the section's own headline
# do not print wins. At most BLOCK_MAX a page, none after the last section (a block sits between two charts), none where the section has no
# candidate. The column.cl_bignums prints it, so its number is a ledger entry (data-src="fact:...") and its size fits or the block is left out.
BLOCK_MAX, BLOCK_SIZE, BLOCK_W = 2, 46, COLUMN_WORDS
# (R15 gap) the block stands inside its section's box, after its reading line: BLOCK_PAD under it, the section's box grows by the pad and the block, so the
# blank between two sections stays the page's one step (R4: every gap one step, none above 120) and the page grows by under 0.1 screen.
BLOCK_PAD = 16


def num_text(c, k):
    """The printed text of fact k's ledger entry (None where the ledger has none)."""
    try: return FX.text(f"fact:{k}")
    except (FX.Refused, KeyError, TypeError): return None


def block_markup(spec, c, item):
    """The block's html (column.cl_bignums of one item, one cell BLOCK_W wide, centred, ink), or None when its label or size is refused."""
    import column
    h = spec["hero"]
    st = dict(h.get("style") or {})
    st["bignums"] = {**st.get("bignums", {}), "cols": 1, "width": BLOCK_W, "size": BLOCK_SIZE, "align": "left", "accent_n": 0}
    try:
        return column.cl_bignums(type("BlockFrame", (), {"d": {"bignums": [item]}, "c": c, "h": {**h, "style": st}, "unit_to_label": False})(), None)
    except FX.Refused:
        return None


NAMED_CODE = re.compile(r"\{name\.([A-Za-z0-9_]+)\}")
FIRST_SENTENCE = re.compile(r"(?<=[\u3002\uff01\uff1f!?])")


def quantity(t):
    """A printed number as its quantity: (the absolute value, the text around the number with the number and its sign out), so a number that
    differs only by its sign ("dropped 294,385" and "-294,385") or its thousands marks is the same quantity; None without a number."""
    v, _ = printed_number(t)
    if v is None: return None
    m = LEAD_NUM.search(t)
    return (abs(v), (t[:m.start()] + t[m.end():]).replace("\u2212", "-").strip().lstrip("-").strip())


def block_cells(spec, c, secs):
    """{section index: html} of the big-number blocks the page carries (the single column with the knob num_block on only). A candidate stands only
    where (12-05, the page review of real pages): its section draws a chart; its label names a member (a candidate with no name has no subject, so
    none) that the h1, the lead or the section's own headline names (the page's thesis or the section's finding); and its quantity (absolute value and
    unit, never the fact key) is no number the h1, the lead, any section's headline or the first sentence of any section's words prints."""
    kn = layout_knobs(spec["hero"])
    if kn["layout"] != "column" or not kn["num_block"] or FX.LEDGER is None: return {}
    as_text = lambda w: w if isinstance(w, str) else json.dumps(w, ensure_ascii=False) if w is not None else ""
    printed_q = set(); marks = [FX.placed(c.t(spec["title"])), FX.placed(FX.worded(spec, c.F, "dek", spec["dek"]))]
    for i, sid, layer, kicker, title, text in secs:
        if title is None: continue
        sp = spec["sections"][i]
        marks.append(title_units(FX.worded(spec, c.F, f"sections.{i}.title", title)))
        for part in ("text", "so", "analysis"):
            if sp.get(part if part != "text" else "text"):
                w = FX.worded(spec, c.F, f"sections.{i}.{part}", sp[part], prose=True)
                marks.append(FIRST_SENTENCE.split(w)[0])
    for mk in marks:
        for _, t in number_entries(mk):
            q = quantity(t)
            if q: printed_q.add(q)
    thesis_names = set(NAMED_CODE.findall(as_text(spec.get("title")) + as_text(spec.get("dek"))))
    out = {}
    for n, (i, sid, layer, kicker, title, text) in enumerate(secs[:-1]):
        if len(out) >= BLOCK_MAX: break
        cands = spec["sections"][i].get("block")
        if title is None or layer in HTML_BLOCKS or layer in TEXT_BLOCKS or not cands: continue
        mine = thesis_names | set(NAMED_CODE.findall(title))
        for it in (cands if isinstance(cands, list) else [cands]):
            k = it.get("fact") if isinstance(it, dict) else None
            who = (it.get("label") or {}).get("name") if isinstance(it, dict) else None
            if not isinstance(k, str) or k not in c.F or not isinstance(who, str) or (who not in mine and who != it.get("subject")): continue
            t = num_text(c, k)
            q = quantity(t) if t is not None and FX.digit(t) else None
            if q is None or q in printed_q: continue
            m = block_markup(spec, c, it)
            if m: out[i] = m; break
    return out


def block_height(markup):
    return bignums_height(markup) + 8   # the label stands at 14/21 px here (css .numblk .bl), the count is at 12/17


def layout(spec, c, drew, html_h):
    """The page's layout: {"boxes": {section index: dict(x, y, w, h, fx, fy, how, ...)}, "legend": (x, y, w, h) or None, "H": the page's height}.
    `drew` is {layer: (w, h)} as drawn, `html_h` {layer: height} of a layer that is html (bignums). fx, fy: where its picture stands in its box."""
    secs = sections(spec); width, rows, kn = plan(spec)
    pcs = pieces(spec, c, secs, kn)
    layer_of = {s[0]: s[2] for s in secs}
    boxes, legend, y, after = {}, None, TOP_GAP, COLUMN_SEC_GAP
    blocks = block_cells(spec, c, secs)   # (R15) {section index: html}: stands under that section, its own element
    blay = {}
    first = True   # the page's first picture in the column carries the accent line (key_rows)
    opens = opening_chart(spec)
    for r, (how, ids) in enumerate(rows):
        if r: y += after if how == "col" else SEC_GAP
        row_h = 0.0
        for n, i in enumerate(ids):
            layer = layer_of[i]; pc = pcs.get(i)
            fw, fh = (PAGE_W, html_h[layer]) if layer in HTML_BLOCKS else drew[layer]
            if pc is None: b = dict(x=0, w=PAGE_W, h=fh, fx=0, fy=0, how="bare")
            elif how == "col":   # the words, the picture, then the reading line under the picture at its left edge, at most a column wide
                col = column_words_height(pc, COLUMN_WORDS); fx = picture_x(fw); aw = min(fw, COLUMN_READ)
                kr = key_rows(layer, first, spec["hero"].get("leaves")) if kn["legend"] and layer not in HTML_BLOCKS else []
                first = first and not (kn["legend"] and layer not in HTML_BLOCKS)
                kh = key_height(kr, fw - 16) + KEY_GAP if kr else 0   # the key line over the picture, the picture under it
                if i == opens:   # the opening chart: the key line, the picture and its reading line first, the words under them
                    wy = kh + fh + aid_height(pc, aw) + OPEN_GAP
                    b = dict(x=0, w=PAGE_W, h=wy + col, fx=fx, fy=kh, how="col", cw=COLUMN_WORDS, col=col, wy=wy, opening=True,
                             ax=fx, ay=kh + fh + AID_GAP, aw=aw, **({"key": kr, "ky": 0, "kw": fw} if kr else {}))
                else: b = dict(x=0, w=PAGE_W, h=col + COLUMN_GAP + kh + fh + aid_height(pc, aw), fx=fx, fy=col + COLUMN_GAP + kh, how="col", cw=COLUMN_WORDS, col=col,
                         ax=fx, ay=col + COLUMN_GAP + kh + fh + AID_GAP, aw=aw, **({"key": kr, "ky": col + COLUMN_GAP, "kw": fw} if kr else {}))
            elif how == "side":
                col = col_height(pc, kn["text_w"], kn, True)
                b = dict(x=0, w=PAGE_W, h=max(col, fh), fx=kn["text_w"] + kn["gutter"], fy=0, how="side", cw=kn["text_w"], col=col)
            elif how == "stack":
                cw = COLUMN_WORDS if spec["sections"][i].get("lead") is True else 640   # (R8) the lead's words stand in the words' column
                top = max(col_height(pc, cw, kn, False), notes_height(pc, PAGE_W - cw - kn["gutter"], kn) if pc["items"] else 0)
                b = dict(x=0, w=PAGE_W, h=top + KICK_GAP + fh, fx=0, fy=top + KICK_GAP, how="stack", top=top, cw=cw, col=col_height(pc, cw, kn, False))
            else:
                hw = width[i]; col = col_height(pc, hw, kn, True)
                b = dict(x=n * (hw + kn["gutter"]), w=hw, h=col + KICK_GAP + fh, fx=0, fy=col + KICK_GAP, how="pair", cw=hw, col=col)
            b["y"] = y; boxes[i] = b; row_h = max(row_h, b["h"])
            # the gap the layout leaves under this section: less under a reading line (COLUMN_NOTE_GAP)
            b["after"] = after = COLUMN_NOTE_GAP if how == "col" and pc is not None and pc["text"] else COLUMN_SEC_GAP
        y += row_h
        for i in ids:
            if i in blocks:   # the big-number block inside this section's box, under its last line
                bh = block_height(blocks[i]); b = boxes[i]
                blay[i] = dict(top=b["h"] + BLOCK_PAD, h=bh, html=blocks[i]); b["h"] += BLOCK_PAD + bh; y += BLOCK_PAD + bh
        if kn["legend"] and any(layer_of[i] == "thesis_claims" for i in ids) and legend_rows(list(layer_of.values()), spec["hero"].get("leaves")):
            y += SEC_GAP; lh = legend_height(list(layer_of.values()), spec["hero"].get("leaves")); legend = (0, y, PAGE_W, lh); y += lh
    return dict(boxes=boxes, legend=legend, H=y, blocks=blay, pieces=pcs, drew={k: tuple(v) for k, v in drew.items()})


# The page's layout the size phase made (None when it made none: a leaf refused the size line, run.story_size, or no size line came).
PAGE_LAYOUT = None


# The height of the frame each section's leaf is drawn in to measure it (Frame.H); the panel a story page tells layer 1 at the size
# phase is the page's width and the layout's height, never this one (a leaf that refuses refuses the size line: run.story_size).
SECTION_MAX_H = 3 * PAGE_W


class Frame:
    """What a story page's layers read: the hero (leaves and styles), each leaf's data with the accent_only its section's headline
    gives (accent_only) and the measure's Chinese name in its heads (chinese_heads); the page itself has no picture of its own. A spec that is
    no story (its sections refuse) is refused here with their reason, never drawn from the hero as handed: the panel's every line says it (run.Panel)."""
    def __init__(f, c, spec):
        reviewed_kicker(spec)   # before the measure's slots, which the kicker fills (measure_name)
        fill_measure(spec)
        h = {**spec["hero"], "leaves": chinese_heads(spec, accent_only(spec))}
        f.c, f.spec, f.h, f.W, f.H = c, spec, h, PAGE_W, SECTION_MAX_H


def sections(spec):
    """spec.sections as a checked list of (index, id, layer, kicker, title, text); refuses a list that is no story."""
    secs = spec.get("sections")
    if not isinstance(secs, list) or not secs: raise FX.Refused("story: the spec lists no sections")
    out, ids, layers = [], set(), set()
    for i, s in enumerate(secs):
        if not isinstance(s, dict): raise FX.Refused(f"story: section {i + 1} is no object")
        sid, layer = s.get("id"), s.get("layer")
        if not (isinstance(sid, str) and CODE.fullmatch(sid)): raise FX.Refused(f"story: section {i + 1}'s id {sid!r} is no code (a-z, 0-9, _)")
        if sid in ids: raise FX.Refused(f"story: the section id {sid} comes twice")
        if layer not in STORY_LAYERS: raise FX.Refused(f"story: section {sid} names the layer {layer!r}; one of {'|'.join(STORY_LAYERS)}")
        if layer in layers: raise FX.Refused(f"story: the layer {layer} is drawn by two sections (each leaf stands once on a page)")
        ids.add(sid); layers.add(layer)
        for k in ("kicker", "title", "text", "so", "analysis"):
            if s.get(k) is not None and not (isinstance(s[k], str) and s[k].strip()): raise FX.Refused(f"story: section {sid}'s {k} is no text")
        if s.get("title") is None and (s.get("kicker") is not None or s.get("text") is not None or s.get("analysis") is not None):
            raise FX.Refused(f"story: section {sid} has a kicker or text but no title (a bare block holds its picture alone)")
        if "setpiece" in s and not (s["setpiece"] is True and layer in SETPIECE_LAYERS and s.get("title") is not None):
            raise FX.Refused(f"story: section {sid}'s setpiece is {s['setpiece']!r}; true on a titled section of {'|'.join(SETPIECE_LAYERS)} only")
        out.append((i, sid, layer, s.get("kicker"), s.get("title"), s.get("text")))
    if sum(1 for s in secs if s.get("setpiece")) > 1: raise FX.Refused("story: two sections are the set-piece; a page has one")
    if any(s.get("setpiece") for s in secs) and layout_knobs(spec["hero"])["layout"] != "column":
        raise FX.Refused("story: a set-piece stands in the single column only")
    return out


def plain(markup):
    return html.unescape(re.sub(r"<[^>]*>", "", markup))


def printed(markup):
    """The ledger entries a piece of markup prints: [(src, text)] of its data-src marks."""
    return [(html.unescape(a), html.unescape(b)) for a, b in re.findall(r'<(?:span|b|tspan)\b[^>]*data-src="([^"]*)"[^>]*>([^<]*)</', markup)]


def text_desc(svg):
    """A block of svg words as one line of markup for its described-by text: each drawn <text> in order, a marked tspan kept as a
    span with its mark, every other tag dropped."""
    lines = []
    for t in re.findall(r"<text\b[^>]*>(.*?)</text>", svg, re.S):
        t = re.sub(r'<tspan\b[^>]*?data-src="([^"]*)"[^>]*>([^<]*)</tspan>', r'<span data-src="\1">\2</span>', t)
        lines.append(re.sub(r"<(?!/?span\b)[^>]*>", "", t).strip())
    return " ".join(l for l in lines if l)


def number_entries(markup):
    """The entries that are numbers the data give: a fact, series or record entry whose text holds a digit (a year, a name or a
    unit alone is not one)."""
    return [(s, t) for s, t in printed(markup) if s.split(":", 1)[0] in ("fact", "series", "record") and FX.digit(t)]


def root(body, layer, size, extra="", origin=(0.0, 0.0)):
    """A leaf's drawn svg, byte for byte as it was drawn, in its own svg root (class the layer, its drawn size from the panel's record `size`, (w, h)).
    The drawn svg stands at the page's coordinates (the layout's translate), so the root's viewBox starts at that place: the picture shows from there."""
    w, h = size if isinstance(size, (tuple, list)) and len(size) == 2 else (None, None)
    if not (isinstance(w, (int, float)) and isinstance(h, (int, float)) and w > 0 and h > 0): raise FX.Refused(f"story: the layer {layer} has no drawn size")
    return f'<svg class="{layer}" viewBox="{origin[0]:g} {origin[1]:g} {w:g} {h:.0f}" width="{w:g}" height="{h:.0f}" role="img"{extra}>{body}</svg>'


def overlay(items, size):
    """The words a leaf drew with no ledger entry (wbkit.OVERLAY), as html over its picture: each line absolutely placed at its baseline, in the
    picture's own pixels (the picture is shown at its drawn size). Empty when the leaf drew none."""
    if not items: return ""
    w, h = size
    out = []
    for t in items:
        tf = {"start": "", "middle": "transform:translateX(-50%);", "end": "transform:translateX(-100%);"}[t["anchor"]]
        font = f'font-family:{K.SERIF};' if t["serif"] else ""
        dp = f' data-part="{html.escape(t["part"])}"' if t.get("part") else ""   # a chart's reading line keeps its mark over the picture
        out.append(f'<span{dp} style="left:{t["x"]:.1f}px;top:{t["y"] - t["size"] * 0.88:.1f}px;font-size:{t["size"]}px;color:{t["fill"]};font-weight:{t["weight"]};'
                   f'{"font-style:italic;" if t["italic"] else ""}{font}{tf}">{html.escape(t["text"], quote=False)}</span>')
    return f'<div class="ov" style="width:{w:g}px;height:{h:.0f}px">{"".join(out)}</div>'


def chart(body, layer, size, sid, label, desc, over="", pos="", origin=(0.0, 0.0)):
    """A section's picture as its own module of the browser check: the svg named by `label`, described by the hidden `desc` (markup)."""
    svg = root(body, layer, size, f' aria-label="{html.escape(label)}" aria-describedby="desc-{sid}" tabindex="0"', origin).replace(f'class="{layer}"', f'class="{layer} pub-chart"', 1)
    return (f'<div class="fig pub-visual" data-module-id="{sid}" data-layer="{layer}"{pos}>{svg}'
            f'{over}<p id="desc-{sid}" hidden>{desc}</p></div>')


def opening_caption(spec, drawn_as):
    """The line under the opening picture when it is drawn as a share of figures (drawn_as.illus_hero, the picture child's scene name, ends in
    ".proportion", or in ".tally" when the section's picture gives a caption: only the column layout does, for the members it lights): the lead section's picture.caption (findings.py: the member, the claim's own fact, the measure's slot) as html; "" otherwise.
    The page does not know the topic's renderer: only the child's reply says whether the share was drawn (layer 1 passes its scene name on)."""
    if not str((drawn_as or {}).get("illus_hero") or "").endswith((".proportion", ".tally")): return ""
    lead = next((s for s in spec.get("sections") or [] if isinstance(s, dict) and s.get("title") is not None), None)
    cap = ((lead or {}).get("picture") or {}).get("caption")
    if not cap: return ""
    if not isinstance(cap, list): raise FX.Refused("page: the opening picture's caption is no list of segments")
    # the measure's slot: the page's kicker, the measure's Chinese name the header prints over the headline; a kicker that holds a digit or a
    # Latin letter (no reviewed Chinese name) gives the plain word for a share instead
    kick = measure_name(spec)
    fill = {"w": kick} if kick else {"word": "story.opening.share"}
    cap = [fill if g == {"slot": "measure"} else g for g in cap]
    return f'<p class="opening-cap" data-cap="proportion">{seg_html(cap, "the opening picture caption")}</p>'


def opening_names(spec, F, drawn_as):
    """The names over the opening picture when the child drew it as the name row (drawn_as.illus_hero, its scene name, starts with identity_row: the
    quantity page's row, or the row a scene that could not be drawn fell back to, run_hero build_lead_scene): one name a tile, where the row's
    geometry (name_row.row_layout, a pure function of the lead picture's subject, the module the child draws from) puts it,
    beside its landmark or its dot, in the page's own name of the code ({name.<code>}, marked with its name row; the page-red one bold, the
    headline's second named one, the two-subject page's contrast, semibold); "" for any other picture. A code the page has no name row of gets no
    name (its tile keeps its landmark or dot). No number."""
    if not str((drawn_as or {}).get("illus_hero") or "").startswith("identity_row"): return ""
    sub = next((s["picture"]["subject"] for s in spec.get("sections") or [] if isinstance(s, dict) and isinstance(s.get("picture"), dict)
                and isinstance(s["picture"].get("subject"), dict) and s["picture"]["subject"].get("look") == "scene"), None)
    if not sub or not isinstance(sub.get("lit"), list) or not isinstance(sub.get("others"), list): return ""
    if sub.get("template") != "identity_row": sub = NR.fell_back(sub)      # the child drew the name row its scene fell back to: the same subject, so the same tiles
    lay = NR.row_layout(sub); W, H = lay["W"], lay["H"]; out = []
    for t in lay["tiles"]:
        try: name = FX.fill(spec, F, "{name.%s}" % t["code"])
        except FX.Refused: continue
        x, y = t["text"]
        out.append(f'<span class="nm{" lit" if t["role"] == "target" else " two" if t["role"] == "contrast" else ""}" data-code="{html.escape(t["code"])}" style="left:{x / W * 100:.3f}%;top:{y / H * 100:.3f}%;max-width:{(t["box"][2] - x) / W * 100:.3f}%">{name}</span>')
    return f'<div class="names" data-names="identity_row">{"".join(out)}</div>' if out else ""


BAND = re.compile(r"illus_band_[1-9][0-9]*")   # a further picture of the opening's reply, named by its place in it (next_visual.rs)


def place_bands(got, sizes, anchors, secs, column):
    """({section index: [band names, in their order]}, what is wrong) of the further pictures given (illus_band_<i>): placed only in the single
    column (`column`), each after the section its anchor names ({"after": n}, n a section index from 0 of this page), no wider than the page and
    drawing something (a path or an image, no text: a blank band is refused, not placed as an empty block). Another layout places none (story_page
    refuses them as no layer it places); an anchor that names no picture given is refused."""
    bands = sorted((n for n in got if BAND.fullmatch(n)), key=lambda n: int(n.rsplit("_", 1)[1])) if column else []
    off = [f"page: the anchor of {n} names no picture the page was given" for n in (anchors or {}) if n not in got]
    after = {}
    for n in bands:
        at = (anchors or {}).get(n); i = at.get("after") if isinstance(at, dict) else None
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(secs): off.append(f"page: {n} has no anchor {{\"after\": <section index>}} of this page's {len(secs)} sections: {at!r}"); continue
        svg = got[n]
        if not isinstance(svg, str) or not re.search(r"<(path|image)\b", svg): off.append(f"page: {n} draws nothing (no path or image): a blank band is no picture"); continue
        if re.search(r"<text\b", svg): off.append(f"page: {n} holds a text: a band is a picture only"); continue
        wh = sizes.get(n)
        if isinstance(wh, list) and len(wh) == 2 and isinstance(wh[0], (int, float)) and wh[0] > PAGE_W: off.append(f"page: {n} is {wh[0]:g} px wide, wider than the page's {PAGE_W}"); continue
        after.setdefault(i, []).append(n)
    return after, bands, off


def band_motif(drawn):
    """(unit, mark, code) of a band's scene name as the opening's child says it (run_hero.py band_pick): topic.unit.by_<code>.band (the
    section's own piece, the name it came from), topic.unit.repeat.band (the topic's next shape; topic.unit.no_piece.band until 12-01), topic.unit.band
    (asked without band_names); ("", "", "") for any other name."""
    p = str(drawn or "").split(".")
    if not (len(p) in (3, 4) and p[-1] == "band"): return ("", "", "")
    m = p[2] if len(p) == 4 else ""
    return (p[1], "", m[3:]) if m.startswith("by_") else (p[1], m, "")


def band_tied(drawn):
    """Whether a band picture draws its own section's piece (12-04, on-topic rule): the child's scene name says by_<code> (band_motif's mark is empty),
    or says nothing (asked without a name). The topic's next shape (repeat, no_piece) is tied to no section and is not placed."""
    return not band_motif(drawn)[1]


def band_html(name, svg, size, top, drawn="", for_id=None):
    """A band standing at `top` in the story's box, centred, at its drawn size; hidden from a screen reader (a picture with no words). A band
    that belongs to a section says which (data-for, its id), and a motif that is no piece of that section's says why (data-omitted
    band_motif:repeat, as the child's scene name says it; band_motif:no_piece until 12-01, when the child gives no such band)."""
    w, h = size
    mark = band_motif(drawn)[1]
    tie = (f' data-for="{for_id}"' if for_id else "") + (f' data-omitted="band_motif:{mark}"' if for_id and mark else "")
    return (f'<div class="band" data-band="{name}" data-drawn="{html.escape(str(drawn or ""))}"{tie} aria-hidden="true" style="left:{(PAGE_W - w) / 2:g}px;top:{top:g}px;width:{w:g}px;height:{h:g}px">'
            f'<svg viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}"><g data-layer="{name}">{svg}</g></svg></div>')


def band_caption(spec, F, sec, name, drawn, top):
    """The line under a band that draws section `sec`'s own motif (its spec entry; a band asked with band_names whose scene the child
    says by_<code>: band_pick took the shape from that name of the section's): what the band shows (the word table's words for its unit) and,
    in brackets, that code's name (a name its title prints or a category its chart draws, band_codes: filled as {name.<code>}, marked with
    its name row), as "figure: <motif> (<code's name>)" in the word table's words. "" for any other band: one of the topic's next shape (no_piece, repeat: no picture of the section's), one
    asked without band_names (the opening's own unit), a unit with no words, a code the section does not give. No number."""
    unit, mark, code = band_motif(drawn)
    if mark or not code or code not in band_codes(spec, sec) or f"story.band.motif.{unit}" not in WORDS: return ""
    out = (html.escape(word("story.band.cap", m=word(f"story.band.motif.{unit}")), quote=False) + FX.fill(spec, F, "{name.%s}" % code)
           + html.escape(word("story.band.cap_end"), quote=False))
    return (f'<p class="band-cap" data-for="{sec["id"]}" data-band-cap="{name}" style="left:{(PAGE_W - BAND_CAP_W) / 2:g}px;top:{top:g}px;width:{BAND_CAP_W}px">{out}</p>')


def band_codes(spec, sec):
    """The codes section `sec` gives its band (as run_hero.py band_names reads them): the names its title prints, then the categories its
    chart draws (the band's subject's band_data for that section); [] where no band was asked with band_names."""
    sub = band_subject(spec)
    if sub is None: return []
    i = next((j for j, x in enumerate(spec.get("sections") or []) if x is sec), None)
    data = sub.get("band_data") if isinstance(sub.get("band_data"), list) else []
    return re.findall(r"\{name\.([A-Za-z0-9_]+)\}", sec.get("title") or "") + (data[i] if i is not None and i < len(data) and isinstance(data[i], list) else [])


def band_subject(spec):
    """The lead picture's subject that asks a band with band_names, else None."""
    for s in spec.get("sections") or []:
        sub = ((s.get("picture") or {}).get("subject") if isinstance(s, dict) and isinstance(s.get("picture"), dict) else None) or {}
        if isinstance(sub, dict) and isinstance(sub.get("band_after"), int) and "band_names" in sub: return sub
    return None


def band_asked(spec):
    """The section index a band was asked after (the lead picture's subject.band_after, where it also gives band_names: a band that draws the
    section's motif), else None."""
    sub = band_subject(spec)
    return sub["band_after"] if sub else None


def story_page(panel, got, sizes, placeholders, drew, over=None, left_out=None, drawn_as=None, anchors=None):
    """The page around the layers the panel drew (`got`, layer -> svg), as the module docstring says; {"html"} or {"refused": [...]}."""
    c, spec, f = panel.c, panel.spec, panel.f
    secs = sections(spec)
    untied = {n for n in got if BAND.fullmatch(n) and (drawn_as or {}).get(n) and not band_tied((drawn_as or {}).get(n))}   # (12-04) a band that is no piece of its section is not placed
    got, anchors = {n: v for n, v in got.items() if n not in untied}, ({n: a for n, a in anchors.items() if n not in untied} if isinstance(anchors, dict) else anchors)
    off = [f"page: no layer {l}" for _, _, l, *_ in secs if not isinstance(got.get(l), str)]
    given = [n for n in ("illus_hero", "illus_strip") if n in got]
    band_after, bands, band_off = place_bands(got, sizes, anchors, secs, layout_knobs(spec["hero"])["layout"] == "column")
    off += [f"page: {n} is no layer the page places" for n in got if n not in STORY_LAYERS and n not in given and n not in bands]
    off += [f"page: {n} is no layer the story lists" for n in got if n in STORY_LAYERS and n not in {s[2] for s in secs}]
    if len(given) > 1: off.append("page: the opening picture and the strip come together; one stands in for the other")
    for n in given + bands:
        wh = sizes.get(n)
        if not (isinstance(wh, list) and len(wh) == 2 and all(isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 for v in wh)):
            off.append(f"page: {n} comes with no size [w, h]")
    off += band_off
    if off: return {"refused": off}
    # defensive: a size line that makes no layout has refused already (run.story_size), so only a page line with no size line before it lands here
    if PAGE_LAYOUT is None: return {"refused": ["page: the size phase made no layout (a leaf refused before it, or no size line came)"]}
    page_kick = str(spec.get("kicker") or "").strip()
    body, marks, parts = [], [], {}
    taken = head_has_focus(focus_head(title_units(scmp.page_head(c, spec, wide=True))))   # one focal point a page: the headline's number holds it
    _, rows, kn = plan(spec)
    boxes = PAGE_LAYOUT["boxes"]
    for i, sid, layer, kicker, title, text in secs:
        svg, box, origin = got[layer], boxes[i], (0.0, 0.0)
        if layer not in HTML_BLOCKS:  # the layer's svg stands in its box as the size phase's layout put it (run.py wraps it in that translate)
            m = re.fullmatch(r'<g transform="translate\(([-\d.]+),([-\d.]+)\)">(.*)</g>', svg, re.S)
            at = (box["x"] + box["fx"], box["y"] + box["fy"])
            if not m or (float(m[1]), float(m[2])) != (round(at[0], 1), round(at[1], 1)): return {"refused": [f"page: the layer {layer} stands at {m and m.group(1, 2)}, not where the layout puts it {at}"]}
            if tuple(drew.get(layer) or ()) != tuple(PAGE_LAYOUT["drew"][layer]): return {"refused": [f"page: the layer {layer} drew {drew.get(layer)}, not the size the layout counted {PAGE_LAYOUT['drew'][layer]}"]}
            origin = (float(m[1]), float(m[2]))   # the layer's svg goes on the page as it is drawn, translate and all (the page holds each layer byte for byte)
        pos = f' style="left:{box["fx"]:g}px;top:{box["fy"]:g}px"'
        if layer in HTML_BLOCKS:  # html, not a picture: placed as it is (a bare block; its numbers are ledger entries)
            if title is not None: return {"refused": [f"page: section {i + 1} ({sid}) draws html and cannot carry a title"]}
            marks += printed(svg)
            parts[i] = (sid, "", svg)
            continue
        words_over = overlay((over or {}).get(layer), drew.get(layer)) if (over or {}).get(layer) else ""
        if layer in TEXT_BLOCKS:  # a block of words drawn as a picture: named by its registered word and described by its own texts, marks kept
            alt = f' aria-label="{html.escape(word(TEXT_BLOCKS[layer]))}" aria-describedby="desc-{sid}"'
            fig = (f'<div class="blk" data-layer="{layer}"{pos}>{root(svg, layer, drew.get(layer), alt, origin)}{words_over}'
                   f'<p id="desc-{sid}" hidden>{html.escape(word(TEXT_BLOCKS[layer]), quote=False)}{html.escape(word("story.lead.join"), quote=False)}{text_desc(svg)}</p></div>')  # opens with its name: a reader hears what the block is before its numbers
        else: fig = None
        head, note_list = "", ""
        if title is not None:
            pc = PAGE_LAYOUT["pieces"][i]; t_html, x_html = pc["t_html"], pc["x_html"]
            if not number_entries(t_html):
                return {"refused": [f"page: the title test: section {i + 1} ({sid}) has a title that prints no number from the ledger: {plain(t_html)!r}"]}
            if kicker is not None and (re.search(r"[{}]", kicker) or FX.digit(kicker)):
                return {"refused": [f"page: section {i + 1} ({sid}) has a kicker with a digit or a placeholder: {kicker!r}"]}
            why = analysis_test(pc["an_html"]) if pc["an_html"] else None
            if why: return {"refused": [f"page: the analysis test: section {i + 1} ({sid})'s analysis paragraph: {why}"]}
            marks += printed(t_html) + printed(x_html) + printed(pc["so_html"]) + printed(pc["an_html"])
            head, note_list = focus_title(pc["head"], svg, taken), pc["note_list"]
            taken = taken or ACCENT_PAINT.search(svg or "") is not None or '<b class="n">' in (re.search(r"<h2\b[^>]*>.*?</h2>", head, re.S) or [""])[0]
            marks += printed(note_list)
        if fig is None:
            label = (kicker or "").strip() or page_kick
            if not label: return {"refused": [f"page: section {i + 1} ({sid}) has no kicker and the page none to name its chart"]}
            desc = re.sub(r'<span data-src="name:[^"]*">([^<0-9]*)</span>', r"\1", t_html) if title is not None else ""  # markup: its numbers keep their marks, and so does a name with a digit in it (a code)
            desc = html.escape(label, quote=False) + (html.escape(word("story.lead.join"), quote=False) + desc if desc else "")  # it opens with the chart's name, words before any mark
            fig = chart(svg, layer, drew.get(layer), sid, label, desc, words_over, pos, origin)
        marks += printed(svg)
        parts[i] = (sid, head, fig, note_list)
    # an optional note a section's leaf data left out (data "omitted": [{what, why}], findings.angle_level's line too long for its rows):
    # said on the section as data-omitted="what:why ...", so the run's readings see it (a note left out is never silent)
    left = {s_[0]: " ".join(f"{o.get('what')}:{o.get('why')}" for o in (((spec["hero"].get("leaves") or {}).get(s_[2]) or {}).get("omitted") or []) if isinstance(o, dict)) for s_ in secs}
    # a chart that draws again the members an earlier chart drew (leaf data "repeat": findings.mark_repeats, its why in words) is said on
    # its section as data-repeat="why", so the run's readings count the repeats
    again = {s_[0]: w for s_ in secs for w in [(((spec["hero"].get("leaves") or {}).get(s_[2]) or {}).get("repeat"))] if isinstance(w, str) and re.fullmatch(r"[a-z]+", w)}
    # a band asked for a section's motif that the opening's child left out (every shape that fits is drawn on the page already: one motif, once
    # a page) is said on the section after its asked place (data-omitted band_motif:left_out), never silent
    asked = band_asked(spec)
    if asked is not None and "illus_hero" in got and not bands and asked + 1 < len(secs):
        left[asked + 1] = ((left.get(asked + 1) or "") + " band_motif:left_out").strip()
    def sec(i, how, dy=0.0):
        sid, head, fig, *rest = parts[i]; note_list = rest[0] if rest else ""; b = dict(boxes[i], y=boxes[i]["y"] + dy)
        pc = PAGE_LAYOUT["pieces"].get(i)
        if how == "col" and head and pc and pc["x_html"]:   # the reading line under the picture (layout: ax, ay, aw)
            fig += f'<p class="how" data-part="how_to_read" style="left:{b["ax"]:g}px;top:{b["ay"]:g}px;width:{b["aw"]:g}px">{pc["x_html"]}</p>'
        if how == "col" and b.get("key"): fig = key_html(b["key"], b["fx"] + 8, b["ky"], b["kw"] - 16) + fig   # the key line over the picture (layout: ky), at the chart name's left edge
        if how == "bare" or not head: top = ""
        elif how == "col":   # the words in the column, centred (under the picture of the opening chart)
            wy = "top:%gpx;" % b["wy"] if b.get("wy") else ""
            top = f'<div class="col" style="left:{(PAGE_W - b["cw"]) / 2:g}px;{wy}width:{b["cw"]:g}px">{head}</div>'
        elif how == "stack":   # the words and the notes over a picture as wide as the page (the lead's words COLUMN_WORDS wide, the others' 640)
            wide, own = ("", "") if b["cw"] == 640 else (f';grid-template-columns:{b["cw"]:g}px 1fr', f' style="max-width:{b["cw"]:g}px"')
            top = f'<div class="top" style="height:{b["top"]:g}px{wide}"><div class="col"{own}>{head}</div>{note_list}</div>'
        else: top = f'<div class="col" style="width:{b["cw"]:g}px">{head}{note_list}</div>'
        om = f' data-omitted="{html.escape(left[i], quote=True)}"' if left.get(i) else ""
        om += f' data-repeat="{again[i]}"' if again.get(i) else ""
        om += f' data-setpiece="{layer_of[i]}"' if spec["sections"][i].get("setpiece") else ""   # the page's set-piece (SETPIECE_LAYERS), for the run's readings
        om += ' data-opening="chart"' if b.get("opening") else ""   # the opening chart (opening_chart), for the run's readings
        body_ = fig + top if b.get("opening") else top + fig      # the opening chart: the picture first in the reading order too
        nb = (PAGE_LAYOUT.get("blocks") or {}).get(i)   # (R15) the big-number block, inside its section's box after its last line, in the words' column
        if nb: body_ += f'<div class="numblk" style="left:{(PAGE_W - BLOCK_W) / 2:g}px;top:{nb["top"]:g}px;width:{BLOCK_W}px">{nb["html"]}</div>'
        return f'<section class="sec" data-id="{sid}" data-layout="{how}"{om}{place((b["x"], b["y"], b["w"], b["h"]))}>{body_}</section>'
    layer_of = {s[0]: s[2] for s in secs}
    sid_of = {s[0]: s[1] for s in secs}
    dy = 0.0     # how far a band placed above has moved the sections below it (the layout's boxes stand as the size phase counted them)
    for how, ids in rows:
        for i in ids:
            if TINT_LEAD and BREAKOUT_MAX and i == lead_index(spec, secs) and how == "col" and layer_of[i] not in HTML_BLOCKS and layout_knobs(spec["hero"])["layout"] == "column":
                fw_, fh_ = drew[layer_of[i]]
                top_ = max(0.0, boxes[i]["y"] + boxes[i]["fy"] - TINT_PAD)
                body.append(f'<div class="tint" aria-hidden="true" style="top:{top_:g}px;height:{boxes[i]["y"] + boxes[i]["fy"] + fh_ + TINT_PAD - top_:g}px"></div>'
                            f'<style>.story .fig[data-module-id="{sid_of[i]}"]{{--t-sec:{TINT_SEC}{tint_type(spec)}}}</style>')   # the grey text on the band: 4.5:1 against it (the page's grey is 4.2:1 there); the accents' type too (tint_type)
            body.append(sec(i, "pair" if how == "pair" else how, dy))
            if (PAGE_LAYOUT.get("blocks") or {}).get(i): marks += printed(PAGE_LAYOUT["blocks"][i]["html"])
            if band_after.get(i):   # the bands after this section: BAND_ABOVE under it, BAND_ABOVE apart, the next section BAND_BELOW under the last
                end = y = boxes[i]["y"] + boxes[i]["h"] + dy
                nxt = spec["sections"][i + 1] if i + 1 < len(secs) else None    # the section the band belongs to: the one right after it
                for n in band_after[i]:
                    w, h = sizes[n]; y += BAND_ABOVE; drawn = (drawn_as or {}).get(n)
                    body.append(band_html(n, got[n], (w, h), y, drawn, nxt and nxt["id"]))
                    cap = band_caption(spec, c.F, nxt, n, drawn, y + h + BAND_CAP_GAP) if nxt else ""
                    marks += printed(cap); body.append(cap); y += h
                # the layout put the next section its gap (the box's "after") under this one; after the last the page ends at the band's foot
                dy += y - end if i == rows[-1][1][-1] else y + BAND_BELOW - (end + boxes[i].get("after", COLUMN_SEC_GAP))
        if kn["legend"] and any(layer_of[i] == "thesis_claims" for i in ids) and legend_rows(list(layer_of.values()), accent_only(spec)):   # (12-06) no band with no line in it
            body.append(legend_html([layer_of[i] for i in layer_of], PAGE_LAYOUT["legend"], accent_only(spec)))
    note = opening_caption(spec, drawn_as) if "illus_hero" in got else ""
    marks += printed(note)
    by = {}
    for s, t in marks: by.setdefault(s, set()).add(t)
    twice = sorted(s for s, ts in by.items() if len(ts) > 1)
    if twice: return {"refused": [f"page: one fact, one writing: {twice[0]} prints {sorted(by[twice[0]])} on this page"]}
    # one headline, once: the page's title and dek print no sentence a titled section prints again as its title or text
    heads = {"title": plain(FX.placed(c.t(spec["title"]))), "dek": plain(FX.placed(FX.worded(spec, c.F, "dek", spec["dek"])))}
    # the lead test (12-03): an h1 that prints no number from the ledger (a label or a question) leaves the thesis to the lead paragraph, which must then
    # compare (a LEAD_COMPARE word) and print a number from the ledger; an h1 that states its conclusion is judged as before
    if not number_entries(FX.placed(c.t(spec["title"]))):
        lead = FX.placed(FX.worded(spec, c.F, "dek", spec["dek"]))
        dek_template = spec["dek"] if isinstance(spec["dek"], str) else json.dumps(spec["dek"], ensure_ascii=False)   # the words before a name is filled in (the Chinese name of Belgium holds the character for "than")
        if not number_entries(lead): return {"refused": [f"page: the lead test: the h1 states no finding and the lead prints no number from the ledger: {heads['dek']!r}"]}
        if not compares(dek_template): return {"refused": [f"page: the lead test: the h1 states no finding and the lead compares nothing (no word of {'/'.join(LEAD_COMPARE)}): {heads['dek']!r}"]}
    for i, sid, *_ in secs:
        pc = (PAGE_LAYOUT["pieces"] or {}).get(i)
        for part, words in heads.items():
            again = [k for k in ("title", "text", "analysis") if pc and words.strip() and pc[k].strip() == words.strip()]
            if again: return {"refused": [f"page: one headline, once: the page's {part} is printed again as the {again[0]} of section {i + 1} ({sid}): {words!r}"]}
    opening = ""
    if "illus_hero" in got:
        w, h = sizes["illus_hero"]
        # a picture that leaves members out (a ranking draws its head and tail) says so in words, with no number
        cap = f'<p class="opening-cap">{word("story.hero.left_out")}</p>' if (left_out or {}).get("illus_hero") else ""
        svg = f'<svg viewBox="0 0 {w:g} {h:g}" width="{w:g}" height="{h:g}"><g data-layer="illus_hero">{got["illus_hero"]}</g></svg>'
        # the picture is hidden from a screen reader; a line under it with a number is read (the picture alone, as before, hides the block)
        hidden = svg.replace("<svg ", '<svg aria-hidden="true" ', 1)
        drew = html.escape(str((drawn_as or {}).get("illus_hero") or ""))      # the picture child's scene name (etched: topic.unit.tally): what the page's reader of runs finds on the opening
        names = opening_names(spec, c.F, drawn_as)      # the name row's names, over the picture (the picture holds no text)
        if names: opening = f'<div class="opening" data-drawn="{drew}"><div class="nrow">{hidden}{names}</div>{cap}{note}</div>'
        else: opening = f'<div class="opening" data-drawn="{drew}">{hidden}{cap}{note}</div>' if note else f'<div class="opening" data-drawn="{drew}" aria-hidden="true">{svg}{cap}</div>'
    strip = ""
    if "illus_strip" in got:
        import column
        strip = column.strip_shell(got["illus_strip"], *sizes["illus_strip"])
    head = keep_runs(focus_head(title_units(scmp.page_head(c, spec, wide=True))))
    column = kn["layout"] == "column"
    if column:   # the picture stands under the headline and before the lead paragraph, COLUMN_OPEN px wide (as wide as a band), centred
        # the single column's header (centred headline, the lead in the words' column) with or without an opening picture (12-04: the opening chart has none)
        head = head.replace('<header class="hh wide"', '<header class="hh wide col1"', 1)
        opening = opening.replace('<div class="opening"', '<div class="opening" data-layout="column"', 1)
        head, opening = (head.replace('<p class="dek">', opening + '<p class="dek">', 1) if opening else head), ""
    # a difference that its section's own two printed ends do not give (rounding_off): one line at the page's sources, once a page
    # (12-01: not a p.how under the picture, which the column no longer prints)
    leaves = spec["hero"].get("leaves") or {}
    off = any(rounding_off(spec, tuple(pc[k] for k in ("t_html", "x_html", "so_html", "an_html", "note_list")), leaves.get(layer))
              for i, _, layer, _, title, _ in secs if title is not None and layer not in HTML_BLOCKS
              for pc in [(PAGE_LAYOUT["pieces"] or {}).get(i)] if pc)
    if off: spec = dict(spec, note=(spec.get("note") or "") + word(ROUNDING_WORD))
    page = scmp.shell(c, spec, opening + head + f'<div class="story{" column" if column else ""}" data-layout="{"column" if column else "arc"}" style="--tw:{kn["text_w"]}px;--gut:{kn["gutter"]}px;height:{PAGE_LAYOUT["H"] + dy:g}px">' + "".join(body) + "</div>" + strip, CSS + PAL.root_css(PAL.name_of(spec), two=two_colours(spec)))
    left = placeholders(page)
    return {"refused": [f"page: the page still holds the placeholder {k}" for k in left]} if left else {"html": page}


FIG = re.compile(r'<section class="sec" data-id="(\w+)"([^>]*)>(?:(?!</section>).)*?<div class="fig pub-visual" data-module-id="\w+" data-layer="(\w+)"[^>]*>'
                 r'<svg class="[^"]*" viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"', re.S)


def module_readings(page_html):
    """The run's readings of a story page's chart modules (11-29, the set-piece rule): {"modules": [{id, layer, w, h, setpiece}] in page order,
    "large": how many are large (SETPIECE_H tall or SETPIECE_WIDE of WIDEST wide, their form no list: LIST_FORMS), "forms": how many
    different leaves draw them, "setpiece": the set-piece section's id or None}. Read off the page's own markup (each chart's svg root
    holds its drawn size), so the readings are the page's, not the request's."""
    mods = [{"id": m[1], "layer": m[3], "w": float(m[4]), "h": float(m[5]), "setpiece": "data-setpiece=" in m[2]} for m in FIG.finditer(page_html)]
    large = [x for x in mods if x["layer"] not in LIST_FORMS and (x["h"] >= SETPIECE_H or x["w"] >= SETPIECE_WIDE * WIDEST)]
    return {"modules": mods, "large": len(large), "forms": len({x["layer"] for x in mods}),
            "setpiece": next((x["id"] for x in mods if x["setpiece"]), None)}


# The story's layout over the page's tokens: the opening picture and the sections 1140 wide; a titled section's words in a column
# 640 wide over its picture.
CSS = (
       FOCUS_CSS +
       # the page box holds the content width and its 20 px sides (prod.CSS .pg is 1180 wide, a 1140 content box)
       f".pg{{width:{PAGE_W + 40}px}}"
       # the single column: the headline centred, the picture under it as wide as a band (COLUMN_OPEN), the lead and the sections' words in a COLUMN_WORDS px column, the end line and the sources too
       # the etched opening ends in the ground colour it was drawn on (white); multiplied over the page ground it fades into the page
       ".opening[data-layout=column] svg{mix-blend-mode:multiply}"
       # a band between two sections (place_bands): a picture of the page's width, multiplied over the ground as the opening is
       ".story .numblk{position:absolute;margin:0}.story .numblk .bns{border-left:0;padding-left:0}.story .numblk .bl{font-size:14px;line-height:21px}"
       f"html:has(.tint){{overflow-x:clip}}.story .tint{{position:absolute;left:calc(50% - 50vw);width:100vw;background:{TINT_FILL};margin:0}}"
       ".story .band{position:absolute;margin:0}.story .band svg{display:block;mix-blend-mode:multiply}"
       ".story .band-cap{position:absolute;margin:0;font:400 14px/21px var(--sans);color:var(--t-sec);text-align:center}"
       f".hh.wide.col1{{display:block;text-align:center}}.hh.wide.col1 h1{{font:900 {H1_PX}px/{H1_LH}px var(--serif);text-wrap:balance}}"
       f".opening[data-layout=column]{{width:{COLUMN_OPEN}px;margin:12px auto 24px}}.opening[data-layout=column] svg{{width:{COLUMN_OPEN}px;height:auto}}"
       # the caption keeps its 1000 px line under the picture, centred
       ".opening[data-layout=column] .opening-cap{max-width:1000px;margin:6px auto 0;color:var(--t-body);text-align:left}"
       f".hh.wide.col1 .dek{{max-width:{COLUMN_WORDS}px;margin:0 auto;text-align:left;font:400 {DEK_PX}px/{DEK_LH}px var(--serif)}}"
       f".story.column ~ .end,.story.column ~ footer,.story.column ~ .unanswered{{max-width:{COLUMN_WORDS}px;margin-left:auto;margin-right:auto}}"
       f".story.column h2{{font:700 {H2_PX}px/1.3 var(--serif);text-wrap:balance}}"
       f".story.column h2.aside{{font:600 {ASIDE_PX}px/1.3 var(--sans);color:var(--t-body)}}"
       f".story.column .col{{max-width:{COLUMN_WORDS}px}}"   # the base .col stops at 640 (stack's column); the single column's words are COLUMN_WORDS wide, as the layout counts their lines
       f".story.column .col p{{font:400 {BODY_PX}px/{BODY_LH} var(--sans)}}"
       # the column's "so what" line under a headline (its numbers in ink, not the accent: one focal point), and the reading line under a picture, small and grey
       f".story.column .col p.so{{font:400 {BODY_PX}px/{BODY_LH} var(--serif);color:var(--t-body)}}.story.column .col p.so b.n{{color:var(--t-title)}}"
       ".story.column .col p.so b.n .u{font-weight:400;color:var(--t-dek);white-space:nowrap}"
       # the analysis paragraph after a section's words: body text, its numbers in ink (one focal point)
       f".story .col p.an{{margin-top:{AN_GAP}px;font:400 {BODY_PX}px/{BODY_LH} var(--serif);color:var(--t-body)}}.story .col p.an b.n{{color:var(--t-title)}}"
       f".story .how{{position:absolute;margin:0;font:400 {AID_SIZE}px/1.6 var(--sans);color:var(--t-sec)}}"
       ".story .how b.n{font-weight:400;color:var(--t-sec)}"
       # a picture's hidden description (chart: the h2's words for a screen reader): its numbers in ink as the h2's are, so the page's
       # computed colours hold the accent on the headline's number and its subject's marks alone (11-29 single focus)
       ".story p[hidden] b.n{color:var(--t-title)}"
       # a long unit after a number in the headline, the lead or a section title (title_units): the number keeps its size and accent, the unit
       # stands on its baseline at 60% of a title's size (never under the page's 12 px floor) or at the lead's own size, in the lead's grey
       # (4.5:1 on the ground, as text of any size)
       # the unit is one piece with its number (no break inside it nor at the space before it, which it holds): no number alone at a line's end
       ".hh h1 b.n .u,.story h2 b.n .u{font-size:max(14px,.6em);font-weight:400;color:var(--t-dek);vertical-align:baseline;white-space:nowrap}"
       ".hh .dek b.n .u{font-weight:400;color:var(--t-dek)}"
       f".opening{{width:{PAGE_W}px;margin:0 0 18px}}.opening svg{{display:block}}.opening-cap{{margin:4px 0 0;font:400 14px/21px var(--sans);color:var(--t-sec);text-align:center}}"
       # the name row's names (opening_names): each beside its flag or dot, over the picture, the picture's own box (nrow) their frame
       ".opening .nrow{position:relative;width:fit-content;margin:0 auto}.opening .nrow .nm{position:absolute;transform:translateY(-50%);font:400 16px/20px var(--sans);color:var(--t-title);text-align:left}"
       ".opening .nrow .nm.lit{font-weight:700}.opening .nrow .nm.two{font-weight:600}"
       # every block stands where the layout put it (story.layout): the story is a positioned box as high as the layout, each section a box in it, its words and its picture placed in that
       f".story{{width:{PAGE_W}px;position:relative}}.story .sec{{position:absolute;margin:0}}.story .col{{position:absolute;left:0;top:0;max-width:640px;margin:0}}"
       ".story .kick{display:inline-block;min-width:30px;padding:0 10px;box-sizing:border-box;height:28px;line-height:28px;border-radius:14px;"
       "background:var(--t-title);color:#fff;font:700 12px/28px var(--sans);letter-spacing:.1em;margin-bottom:10px}"
       # a heading breaks between words only (heading_units): after a space or a mark, a number with its unit kept whole
       ".hh h1,.story h2{word-break:keep-all;overflow-wrap:anywhere}.hh h1 b.n,.story h2 b.n{white-space:nowrap}"
       ".story h2 .nw,.hh .nw,.story .col p .nw{white-space:nowrap}"
       ".hh h1,.story h2{text-wrap:balance}"   # (12-07) a head's lines are as even as can be: no short last line, a number and its unit stay together
       f".story h2{{margin:0 0 {H2_MB}px;font:700 {H2_PX}px/1.3 var(--serif);color:var(--t-title)}}"
       f".story .col p{{margin:0;font:400 {BODY_PX}px/{BODY_LH} var(--sans);color:var(--t-body)}}"
       # a paragraph that wraps never leaves one or two characters alone on its last line (text-wrap: pretty, CSS Text 4, as the
       # title already does, scmp.title_block): the dek, the column's words, the reading line under a picture and the closing line
       ".hh .dek,.story .col p,.story .how,.end{text-wrap:pretty}"
       ".story .fig svg,.story .blk svg{display:block;max-width:100%;height:auto}"
       # the words a leaf draws with no ledger entry stand over its picture as html, each at its baseline in the picture's pixels
       ".story .fig,.story .blk{position:absolute}.story .ov{position:absolute;left:0;top:0;pointer-events:none}"
       ".story .ov span{position:absolute;white-space:nowrap;line-height:1;font-family:var(--sans)}"
       # a section with its words beside its picture, and two sections in a row
       ".story .sec[data-layout=side] .col,.story .sec[data-layout=pair] .col{max-width:none}"
       # the short notes: a card with a bold number and its words; beside a picture a leader runs from the card towards it
       ".story .notes{list-style:none;margin:20px 0 0;padding:0;display:grid;gap:12px}"
       ".story .note{position:relative;display:flex;align-items:baseline;gap:12px;padding:10px 14px;background:color-mix(in srgb,var(--t-title) 6%,transparent);"
       "border-left:3px solid var(--t-sec);font:400 var(--ns)/1.5 var(--sans);color:var(--t-body)}"
       ".story .note .n{font:700 calc(var(--ns) + 2px)/1.2 var(--serif);color:var(--t-title);flex:none}"  # ink, not the accent: the accent is for the one mark the page is about, and the page has one focal point (11-24)
       # a note's unit under its number (note_cell): lighter and smaller, on one line up to UNIT_EM of its size, past that broken after a
       # slash (unit_html's break point), inside a word only when one alone runs past the cap
       f".story .note .n .u{{display:block;max-width:{UNIT_EM}em;width:max-content;margin-top:2px;word-break:keep-all;overflow-wrap:anywhere;"
       "font:400 max(12px,calc(var(--ns) - 2px))/1.3 var(--sans);color:var(--t-dek)}"  # lighter than the number, yet 4.5:1 on the note's tint (--t-sec falls short)
       ".story .sec[data-layout=side] .note::after{content:\"\";position:absolute;left:100%;top:50%;width:var(--lead);height:1px;background:var(--t-title)}"
       ".story .sec[data-layout=side] .note::before{content:\"\";position:absolute;left:calc(100% + var(--lead));top:calc(50% - 2px);width:5px;height:5px;border-radius:50%;background:var(--t-title)}"
       ".story .top{position:absolute;left:0;top:0;width:100%;display:grid;grid-template-columns:640px 1fr;column-gap:var(--gut);align-items:start}.story .top .col{position:static}.story .top .notes{margin:0}"
       # the legend block under the thesis
       ".story .legend{display:flex;align-items:baseline;gap:28px;flex-wrap:wrap;padding:14px 18px;background:color-mix(in srgb,var(--t-title) 5%,transparent);"
       f"font:400 {LEGEND_PX}px/1.6 var(--sans);color:var(--t-body)}}.story .legend b{{font:700 14px var(--sans);color:var(--t-title)}}"
       ".story .legend ul{list-style:none;margin:0;padding:0;display:flex;gap:26px;flex-wrap:wrap}.story .legend li{display:flex;align-items:center;gap:8px}"
       f".story .keyline{{position:absolute;margin:0;display:flex;flex-wrap:wrap;column-gap:{LEGEND_GAP}px;font:400 {LEGEND_PX}px/1.6 var(--sans);color:var(--t-body)}}"
       ".story .sw{display:inline-block;width:26px;height:10px;flex:none}.story .sw.accent{background:var(--accent)}"
       ".story .sw.dash{height:0;border-top:2px dashed var(--t-sec)}.story .sw.pale{height:3px;background:var(--t-sec);opacity:.55}"
       ".story .sw.band{background:var(--empty);border:1px solid var(--t-sec)}.story .sw.ink{background:var(--t-title)}"
       ".story .sw.ramp{background:linear-gradient(90deg,color-mix(in srgb,var(--t-title) 16%,#eeeeec),color-mix(in srgb,var(--t-title) 72%,#eeeeec))}"
       ".story .sw.area{width:14px;height:14px;border-radius:50%;background:var(--bar)}")
