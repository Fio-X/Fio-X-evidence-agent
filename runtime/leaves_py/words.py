"""The page's own words (dates, chrome, legend wording), one table per language: a leaf looks a word up by key and never
writes it. Topic words (names, units, the page's text) come in with the request, not from here."""
import json, os, re

ACCENT_TOKEN = "{accent_name}"   # a word that names the page's accent colour holds this; the colour's name is the page's colour set's (palette.name_of), at most 3 characters
ACCENT_NAME_MAX = 3
SET = ["porcelain"]   # the colour set a lookup of such a word reads: the panel's (run.main), the composed page's (findings.compose resolves the token itself)


class Table(dict):
    """The word table: a lookup of a word holding {accent_name} gives the colour name of the current set (set_accent_set); raw gives the template."""
    def __getitem__(self, key):
        v = dict.__getitem__(self, key)
        return v.replace(ACCENT_TOKEN, accent_name()) if isinstance(v, str) and ACCENT_TOKEN in v else v

    def raw(self, key): return dict.__getitem__(self, key)


WORDS = Table(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "words.zh.json"), encoding="utf-8")))


def accent_name(set_name=None):
    """The Chinese name of a colour set's accent (the table's palette.accent_name: three sets, each at most ACCENT_NAME_MAX characters), for `set_name` else the current set."""
    names = dict.__getitem__(WORDS, "palette.accent_name")
    n = names.get(set_name or SET[0])
    if not isinstance(n, str) or not 0 < len(n) <= ACCENT_NAME_MAX: raise Refused(f"the colour set {set_name or SET[0]!r} has no accent name of at most {ACCENT_NAME_MAX} characters")
    return n


def set_accent_set(name):
    """The colour set the lookups of accent words read from now on (the page's own, palette.name_of of its spec)."""
    accent_name(name); SET[0] = name


def resolve_accent(x, set_name):
    """`x` (a string, or lists and dicts of them) with {accent_name} written as the colour name of `set_name`'s accent."""
    if isinstance(x, str): return x.replace(ACCENT_TOKEN, accent_name(set_name)) if ACCENT_TOKEN in x else x
    if isinstance(x, list): return [resolve_accent(v, set_name) for v in x]
    if isinstance(x, dict): return {k: resolve_accent(v, set_name) for k, v in x.items()}
    return x

class Refused(Exception):
    """A layer that cannot print what it was asked to; run.py replies with the reason instead of a drawing (facts.Refused)."""

# A Chinese character and a number stand one space apart, on either side (GB/T 15835-2011 sets its examples so: "2008 [year] 8 [month] 8 [day]",
# "13 [ten-thousand] yuan"; layer 1 prints a period "2024 [year]" and a unit " [gigawatt-hours]" so): a template's number slot ({f:k}, a year {y:k}, as findings.T
# reads them) after a Chinese character has the space before it; the year word and a unit bring the space after. The one rule a
# template is held to (scripts/test_story_findings.py checks the whole table). A slot of words ({n:c} a name, {l:v} a list of them,
# {g:v} the request's words, {m:one} the members' word) ends on a Chinese character as printed, so a number slot right after it is
# held to the same space (a name and its year, "{n:c} {y:y1}").
CJK_NUMBER = re.compile(r"(?:[\u4e00-\u9fff]|\{[nlgm]:\w+\})\{[fy]:\w+\}")


def spacing_faults(table=None):
    """The keys of the word table (or `table`) whose template sets a number slot right after a Chinese character (CJK_NUMBER)."""
    return sorted(k for k, v in (WORDS if table is None else table).items() if isinstance(v, str) and CJK_NUMBER.search(v))


def compares(template):
    """Whether a wording holds a word that compares (story.lead.compare). It is a template, read before any name or number is filled in (a place's name can
    hold a comparison character of its own); the compounds that compare nothing (a share's name, "most recent", "the last": story.lead.compare_free, the Rust
    side's COMPARE_FREE_ZH) are struck out first."""
    free = [w for w in re.split(r"\W+", WORDS["story.lead.compare_free"]) if w]
    text = template
    for w in sorted(free, key=len, reverse=True): text = text.replace(w, " ")
    return any(w in text for w in re.split(r"\W+", WORDS["story.lead.compare"]) if w)


def word(key, **kv):
    """The word table's entry for key, its {placeholders} filled from kv; a placeholder kv leaves open refuses, so a layer
    never prints the bare template."""
    open_ = sorted(set(re.findall(r"\{(\w+)\}", WORDS[key])) - set(kv))
    if open_: raise Refused(f"the word {key} is given no {', '.join(open_)}")
    return WORDS[key].format(**kv) if kv else WORDS[key]


def short_measure(table):
    """The short name a chart's head prints for the main table's measure: the zh of the first entry of the word table's
    "measure.short" (a copy of the knowledge group's runtime/pi/assets/measure-families.json, each family's reviewed zh and
    its table ids or id prefixes ending in "_" or ".", in the same order; scripts/test_short_measure_shipped.py holds the two
    equal) that holds the table most closely (as next_visual measure_family matches it: the id itself before a prefix ending in
    "_" or ".", a longer prefix before a shorter, else the first; the id's "@<version>" left off), or None when no entry holds it, the table has no such key or the name holds a digit (the
    request's measure words stay then). The word table ships with this folder, the families file does not. The table's long
    reviewed name stays on the page's source line, which layer 1 writes."""
    fams = WORDS.get("measure.short")
    if not isinstance(fams, list): return None
    tid = str(table or "").split("@")[0]
    best = None   # (closeness, entry): the entry that lists the id itself before one that holds it by a prefix, a longer prefix first
    for fam in fams:
        if not isinstance(fam, dict): continue
        held = [h for h in fam.get("tables") or [] if isinstance(h, str) and h]
        near = [(len(h) if h.endswith(("_", ".")) else float("inf")) for h in held if (tid.startswith(h) if h.endswith(("_", ".")) else tid == h)]
        if near and (best is None or max(near) > best[0]): best = (max(near), fam)
    if best is None: return None
    zh = best[1].get("zh")
    return zh if isinstance(zh, str) and zh and not any(ch.isdigit() for ch in zh) else None
