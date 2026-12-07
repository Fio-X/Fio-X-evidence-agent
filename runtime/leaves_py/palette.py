"""The page's colour set (12-03, the three sets the user decided 11-16: porcelain, palm, wire), picked by the PROGRAM from the page's
data relation, never by a model. The values are the canonical file's (skills/lieflat-charts/color-presets.js), loaded from
color_presets.json, which scripts/gen_color_presets.py writes by evaluating that file (scripts/test_palette.py holds the two equal).

Selection (relation_of, preset_for; a pure function of the page's layers, the page child sees no finding kind: layer 1 passes only the spec):
  composition (a part_whole, stacked100 or sankey layer: a whole in parts)      -> palm      (green-yellow categories, amber the highlight)
  rank or size (a ranking, map, slope, dots or grid of members by one measure)  -> porcelain (one blue ramp: lightness is the value)
  single focus (no composition and no ranked members: one named object over the rest as context) -> wire (greys, the orange-red one)
FINDING_RELATION says the same for the finding kinds of findings.py (what a model-free caller that knows the kind uses).
What a set gives a story page (tokens): --accent (the set's highlight: the title's object alone), --cls-1..3 and --cls-empty (the classes of a
member map or rank by value, light to dark, and the land of no member), --bar (a plain bar), and `parts` (the categories of the page's
100% bars and sankey, one colour per category over the whole page, in turn, the accent aside). Text and the page ground stay as the page's own
(neutral ink on the paper, WCAG AA; the accent used as type is its text variant --accent-text, HERO_TEXT of the set: same hue, lightness lowered to 4.5:1; scripts/test_palette.py computes the contrast of every text colour of each fixture)."""
import colorsys
import json
import os

D = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(D, "color_presets.json"), encoding="utf-8") as _f:
    PRESETS = json.load(_f)
NAMES = ("porcelain", "palm", "wire")

COMPOSITION_LAYERS = ("part_whole", "stacked100", "sankey")
RANK_LAYERS = ("rankbar", "member_map", "tile_map", "rank_slope", "dot_strip", "unit_grid", "pair_bars", "gap_axis", "dumbbell", "bubbles",
               "slope_open", "dumbbell_open", "tier_map_open", "ladder_open")
RELATIONS = ("composition", "rank", "focus")
PRESET_OF = {"composition": "palm", "rank": "porcelain", "focus": "wire"}
FINDING_RELATION = {"ends": "rank", "largest": "rank", "spread": "rank", "catch_up": "rank",
                    "part_whole": "composition", "stacked": "composition", "sankey": "composition", "composition": "composition",
                    "opposite": "focus", "few_against": "focus", "threshold": "focus", "lead": "focus"}


def relation_of(layers):
    """The data relation of a page by the layers it draws: a composition wins (its colours are categories), then a ranking, else one focus."""
    ls = set(layers)
    if ls & set(COMPOSITION_LAYERS): return "composition"
    if ls & set(RANK_LAYERS): return "rank"
    return "focus"


def preset_for(relation):
    """The set's name for a relation ("composition", "rank", "focus") or a finding kind (FINDING_RELATION)."""
    r = FINDING_RELATION.get(relation, relation)
    if r not in PRESET_OF: raise ValueError(f"no relation {relation!r}; one of {list(PRESET_OF)} or a finding kind {list(FINDING_RELATION)}")
    return PRESET_OF[r]


def name_of(spec):
    """The set a story page's spec draws in: its sections' layers give the relation."""
    secs = spec.get("sections") if isinstance(spec, dict) else None
    return preset_for(relation_of([s.get("layer") for s in secs or [] if isinstance(s, dict)]))


def preset(name):
    return PRESETS[name]


# each set's tokens, every value read from the set (a key or an index of its lists)
def tokens(name):
    p = PRESETS[name]
    if name == "porcelain":   # blue ramp: classes lightest to darkest of the three the ramp holds below the highlight
        cls, empty, parts = [p["RAMP"][1], p["RAMP"][2], p["RAMP"][3]], p["RAMP"][0], [p["RAMP"][3], p["RAMP"][1], p["RAMP"][2]]
        bar = p["RAMP"][0]   # the plain bar is the palest step, as the land of no member is (neither is a class); FAINTDATA is the first class
    elif name == "palm":      # green categories, the amber the highlight (the pale wheat is kept out: it is the amber's own family)
        cls, empty, bar = None, None, None   # every green is a category here: the page's value classes and plain bars stay the neutral greys
        parts = [p["RAMP6"][0], p["RAMP6"][4], p["RAMP6"][2], p["RAMP6"][1], p["RAMP6"][3], p["DATA2"]]
    else:                     # wire: greys, the orange-red the one
        cls, empty = [p["FAINTDATA"], p["DATA2"], p["CAT3L"][2]], p["RAMP"][0]
        parts = [p["FAINTDATA"], p["CAT3L"][2], p["DATA2"]]
        bar = p["FAINTDATA"]
    return {"accent": p["HERO"], "accent_text": p["HERO_TEXT"], "cls": cls, "empty": empty, "bar": bar, "parts": parts}


def _lin(v):
    v /= 255
    return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4


def _lum(h):
    r, g, b = (_lin(c) for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def on_accent(hexcol):
    """The text on a mark of the accent: the paper (--bg #f8f6f3) or the ink (--t-dark #1f1e1d), whichever reads better on it (a pale amber takes the ink)."""
    y = _lum(hexcol)
    return "var(--t-dark)" if (y + 0.05) / (_lum("#1f1e1d") + 0.05) >= (_lum("#f8f6f3") + 0.05) / (y + 0.05) else "var(--bg)"


def contrast(a, b):
    """WCAG contrast ratio of two #rrggbb colours."""
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def text_on(hexcol, ground, target=4.5):
    """`hexcol` as type on `ground`: itself where it reads at `target`:1 or more, else the same hue darkened (every channel scaled down by one
    factor) just enough to reach it (12-06: the accent's type variant is 4.5:1 on the paper, 4.46:1 on the lead's tinted band)."""
    if contrast(hexcol, ground) >= target: return hexcol
    c = _rgb(hexcol)
    for i in range(1, 101):
        out = _hex(tuple(x * (1 - i / 100) for x in c))
        if contrast(out, ground) >= target: return out
    return "#000000"


def accent2(name):
    """The second named object's colour of a page in the set `name` (12-04, q6-v2: a page whose title names two objects gives each its own
    colour): the highlight (HERO) of another of the three sets, the one whose hue stands farthest from this set's own highlight (porcelain's
    navy takes palm's amber, wire's orange-red and palm's amber take porcelain's navy), so it never reads as a second accent."""
    return PRESETS[accent2_set(name)]["HERO"]


def accent2_set(name):
    """The set whose highlight is `name`'s second colour (accent2): of the other two, the one whose highlight's hue is farthest."""
    own = _hue(_rgb(PRESETS[name]["HERO"]))
    gap = lambda n: (lambda d: min(d, 360 - d))(abs(_hue(_rgb(PRESETS[n]["HERO"])) - own))
    return max((n for n in NAMES if n != name), key=lambda n: (gap(n), n))


def root_css(name, two=False):
    """The page's custom properties of the set `name`; `two` (a picture of the page draws the title's second named object in its own
    colour, var(--accent2)) adds --accent2 (accent2), which a page of one named object leaves undeclared."""
    t = tokens(name)
    at = "--accent:%s;--accent-text:%s;--on-accent:%s" % (t["accent"], t["accent_text"], on_accent(t["accent"]))   # the accent as type: same hue, darker, 4.5:1 on the ground (text uses it; marks keep --accent)
    if two: at += ";--accent2:%s;--accent2-text:%s" % (accent2(name), PRESETS[accent2_set(name)]["HERO_TEXT"])   # its type variant, as the accent's: same hue, 4.5:1 on the ground
    if t["cls"] is None: return ":root{%s}" % at
    return ":root{%s;--bar:%s;--cls-1:%s;--cls-2:%s;--cls-3:%s;--cls-empty:%s}" % (at, t["bar"], *t["cls"], t["empty"])


def part_colours():
    """Every colour a set hands a page's categories (the fills the page's charts may be given besides the accent and ink)."""
    return tuple(dict.fromkeys(c for n in NAMES for c in tokens(n)["parts"]))


# The pictures another child draws (the opening, the bands, the strip) are drawn in the page file's accent (tokens.css, a coral red, and its tints
# over the paper); the page child lays the page's colour set over them: each colour of that red's family becomes the same share of the set's
# accent over the same paper (a tint stays a tint), so the picture's lit marks are the title object's colour on the page, not a second red.
import re

BASE_ACCENT = "#c93f2b"   # tokens.css --accent: what the pictures are drawn in
HEX = re.compile(r"#[0-9a-fA-F]{6}\b")
FAMILY_HUE = 15.0


def _rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def _hex(c): return "#" + "".join(f"{max(0, min(255, round(x))):02x}" for x in c)
def _hue(c):
    r, g, b = (x / 255 for x in c)
    return colorsys.rgb_to_hsv(r, g, b)[0] * 360
