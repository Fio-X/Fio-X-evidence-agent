"""One focal point on the single-column story page (story.py focus_head / focus_title, findings.py column_opening, illus_hero lit_tone): the accent
itself stands in one place a section. Counted off the page's own markup with the colour logic of the page's accent rule (a colour of the accent's hue,
tints and shades included, is of the accent family; var() and color-mix(in srgb) resolved from the page's custom properties; css rules matched by a
small cascade for a text's colour): a painted element is a strong accent when its chroma times its opacity is STRONG or more, a pale tint below.
  - the page head: at most one strong accent, a number of the h1; the lead (dek) has none;
  - the opening picture (drawn by the real picture child from the composed subject): no strong accent, its lit units in the pale tint;
  - each section: its strong accent in one place, its h2's one number or its picture's marks, never both; the picture's strong marks are members its
    h2 names; the h2 has at most one number in the accent;
  - the page: one focal point, the headline's number and the picture of every section that draws the member the page headline names first,
    marking that member alone (11-30, the q1 target page: red means the one subject in every chart that draws it; before 11-30 only the first
    such section); a section whose picture does not draw it (the level's average bars) has no red.
On the q1 shape (twenty-seven members, a map) and the q4 shape (twelve economies, no map).
The page-good colour judgement (12-03, it replaces "single accent colour": each colour means one thing only, the one accent goes only to
the object the title names; colour_meaning.judge): its counter-examples (one colour for two objects, the accent on an object the title
does not name, a colour with no legend entry, a picture red of another object, a flag's colours in a picture: no flag exception since user 12-03 22:40) are refused and the real
pages (q1, q4, q3's shape and run rows, q2's run rows) pass.
Run: python3 -I -B scripts/test_story_single_focus.py"""
import colorsys
import copy
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import run  # noqa: E402
import colour_meaning as CM  # noqa: E402
import palette as PAL  # noqa: E402
import test_story_findings as TSF  # noqa: E402

def colour_meaning_hex(c): return CM.hexof(c)


HERO = os.path.join(HERE, "..", "runtime", "illus_hero", "run_hero.py")
CHROMA_MIN, HUE_TOL, STRONG = 0.08, 15.0, 0.30
SHAPES = {"rect", "path", "circle", "ellipse", "polygon", "polyline", "line", "text", "tspan"}
SKIP_TAGS = {"defs", "clippath", "mask", "pattern", "symbol", "marker", "style", "script", "head", "title"}


from colour_meaning import Node, Tree, decls, matches, resolve, specificity, split_args  # noqa: E402,F401  (the page's colour reading, shared with the judge)



def thesis(composed):
    """The wording that holds the page's thesis, as story.thesis_wording reads it: the h1 where it names a code, else the lead (a question or a label h1 names none)."""
    return composed["title"] if re.search(r"\{name\.", composed["title"]) else composed["dek"]

class Page:
    """The painted colours of a page's elements and where each stands (head, opening, a section's title or picture)."""

    def __init__(self, page_html):
        t = Tree(); t.feed(page_html)
        css = re.sub(r"/\*.*?\*/", "", "\n".join(t.css), flags=re.S)
        self.rules = [(s.strip(), b) for s, b in re.findall(r"([^{}@]+)\{([^{}]*)\}", css)]
        self.props = {}
        for s, b in self.rules:
            if ":root" in s: self.props.update({k: v for k, v in decls(b) if k.startswith("--")})
        acc = resolve(self.props.get("--accent", "#c93f2b"), self.props)
        self.acc_hue = self.hue(acc)[0]
        self.acc = acc
        # the value classes the page's colour set declares (palette.root_css) are classes of marks, not the accent family (as colour_meaning reads them)
        self.ramp = {tuple(r) for k in ("--cls-1", "--cls-2", "--cls-3", "--cls-empty", "--bar") if isinstance(r := resolve(self.props.get(k, "none"), self.props), tuple) and tuple(r) != tuple(acc)}
        self.colour_rules = [(sel, i, v) for i, (s, b) in enumerate(self.rules) for k, v in decls(b) if k == "color" for sel in s.split(",")]
        self.root = t.root

    @staticmethod
    def hue(c):
        r, g, b = (x / 255 for x in c)
        return colorsys.rgb_to_hsv(r, g, b)[0] * 360, max(r, g, b) - min(r, g, b)

    def text_colour(self, n):
        """The css `color` of an html element: the most specific matching rule (the later of equals), else its parent's."""
        best = None
        for sel, i, v in self.colour_rules:
            if matches(sel.strip(), n):
                key = (specificity(sel), i)
                if best is None or key > best[0]: best = (key, v)
        if best: return best[1]
        return self.text_colour(n.parent) if n.parent is not None and n.parent.tag != "#root" else None

    def kind(self, expr, alpha):
        """"strong", "pale" or None (not of the accent family) of a colour expression painted at `alpha`."""
        c = resolve(expr, self.props)
        if not isinstance(c, tuple): return None
        h, ch = self.hue(c)
        if tuple(c) in self.ramp and alpha >= 0.99: return None
        if ch < CHROMA_MIN or alpha <= 0.01 or min(abs(h - self.acc_hue) % 360, 360 - abs(h - self.acc_hue) % 360) > HUE_TOL: return None
        return "strong" if ch * alpha >= STRONG else "pale"

    def marks(self):
        """[(place, part, kind, element)] of every painted element of the accent family: place "head", "opening" or a section id; part "title"
        (its words) or "picture"; a text that only inherits its parent's colour (a span in a number, a tspan) is its parent's mark."""
        out = []

        def rec(n, place, part, alpha, parent_paint):
            if n.tag in SKIP_TAGS or "hidden" in n.attrs: return
            a = n.attrs
            if n.tag == "section" and "sec" in n.cls(): place, part = a.get("data-id"), "title"
            elif "opening" in n.cls(): place, part = "opening", "picture"
            elif n.tag == "header" and "hh" in n.cls(): place, part = "head", "title"
            elif n.tag == "svg" and place not in ("head", "opening", None): part = "picture"
            style = dict(decls(a.get("style", "")))
            alpha *= float(a.get("opacity", style.get("opacity", 1)))
            paint = {}
            if n.tag in SHAPES:
                for k in ("fill", "stroke"):
                    v = style.get(k, a.get(k))
                    if v is None: continue
                    op = float(a.get(f"{k}-opacity", style.get(f"{k}-opacity", 1)))
                    paint[k] = v
                    if n.tag == "tspan" and parent_paint.get(k) == v: continue
                    kd = self.kind(v, alpha * op)
                    if kd: out.append((place, part, kd, n))
            elif n.text.strip() and place is not None:
                v = self.text_colour(n)
                if v is not None and not (n.parent is not None and n.parent.text.strip() and self.text_colour(n.parent) == v):
                    kd = self.kind(v, alpha)
                    if kd: out.append((place, part, kd, n))
            for k in n.kids: rec(k, place, part, alpha, {**parent_paint, **paint})
        rec(self.root, None, None, 1.0, {})
        return out


def column_page(mk, picks, end=None):
    """(composed, the column page's html) drawn by the real page child, with the opening the real picture child draws from the composed subject.
    `end`: a closing wording to draw (12-04: a composed column page has none, findings.closing), to judge the band's format."""
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
    try:
        req, names = mk()
        composed = FN.compose({**req, "picks": picks})
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6
    rows, _ = TSF.ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": "可再生能源占比", "dek": composed["dek"], "end": end if end is not None else composed["end"], "source": "s", "refs": [], "facts": composed["facts"],
            "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**TSF.FMT_DEFS, **req.get("fmt_defs", {}), "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in req["rows"] if r["table"] == req["main"]["table"]})
    line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": TSF.SHAPES, "members": members}, **kv}, ensure_ascii=False)
    go = lambda prog, text: subprocess.run([sys.executable, "-I", "-B", prog], input=text, capture_output=True, text=True, timeout=180, check=True).stdout
    layers = [x["layer"] for x in composed["sections"]]
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    got = [json.loads(x) for x in go(run.__file__, "\n".join(lines) + "\n").splitlines()]
    assert not [g for g in got if "refused" in g or "error" in g], got
    column_page.sizes[mk.__name__] = got[0]   # the size reply (w, h) of the page, for test_story_geometry
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    lead = next(s for s in composed["sections"] if s.get("picture"))
    sub = {k: v for k, v in lead["picture"]["subject"].items() if k != "band_after"}
    hero = json.loads(go(HERO, json.dumps({"tags": [], "width": 1140, "lead": lead["id"], "subject": sub, "family": "renewable_share"}) + "\n"))
    if sub.get("template") == FN.SCENE["quantity_template"]:      # (12-04) the lead chart opens the page: the child draws nothing, layer 1 places no opening picture
        assert hero.get("code") == "not_drawn", hero
        ask = {"phase": "page", "layers": dict(bodies), "sizes": {}, "drawn_as": {}}
    else:
        assert "svg" in hero, hero
        ask = {"phase": "page", "layers": {**bodies, "illus_hero": hero["svg"]}, "sizes": {"illus_hero": [hero["w"], hero["h"]]}, "drawn_as": {"illus_hero": hero["scene"]}}
    last = json.loads(go(run.__file__, "\n".join(lines + [json.dumps(ask, ensure_ascii=False)]) + "\n").splitlines()[-1])
    assert not last.get("refused"), last
    return composed, last["html"]


column_page.sizes = {}


def number_of(n):
    """The <b class="n"> a text mark belongs to (itself, or the number's span inside it when the number has no unit), else None."""
    for x in (n, n.parent):
        if x is not None and x.tag == "b" and "n" in x.cls(): return x
    return None


class SingleFocus(unittest.TestCase):
    PAGES = ((TSF.column_q1, ["rank", "movers", "level", "map"]), (TSF.column_q4, ["rank", "movers", "level"]))

    @classmethod
    def setUpClass(cls):
        cls.pages = {mk.__name__: column_page(mk, picks) for mk, picks in cls.PAGES}

    def strong(self, page_html):
        by = {}
        for place, part, kind, n in Page(page_html).marks():
            if kind == "strong": by.setdefault(place, []).append((part, n))
        return by

    def test_the_head_has_one_accent_a_number_of_the_headline(self):
        for name, (composed, page_html) in self.pages.items():
            head = self.strong(page_html).get("head", [])
            self.assertLessEqual(len(head), 1, (name, [(n.tag, n.text) for _, n in head]))
            for _, n in head:
                self.assertIsNotNone(number_of(n), name)
                p = number_of(n).parent
                while p.tag not in ("h1", "p", "#root"): p = p.parent
                # (12-04) a question or a label h1 holds no number: the lead's first number is the head's accent then
                self.assertEqual(p.tag, "h1" if re.search(r"\{", composed["title"]) else "p", name)
            dek = re.search(r'<p class="dek">(.*?)</p>', page_html, re.S)[1]
            self.assertEqual(dek.count('<b class="n">'), 0 if re.search(r"\{", composed["title"]) else 1, name)   # every number of the lead is ink, but the first where the h1 has none
            self.assertGreater(dek.count('<b class="n" data-tone="ink">'), 0, name)   # (12-05) a conclusion h1 carries the accent; the lead after it keeps at least one ink number (the old lead of a riser-and-faller page prints one)

    def scene_opening(self, name, composed, page_html, sub):
        """The tally rule and the tint rule in the form a lead scene (look "scene") is judged by: it has no countable repeated figure (no tally unit
        list, no declared count or total, no digit and no text in the picture, no counting caption); its lit codes are declared in the subject
        (one, the headline's object) and equal the charts' accent object; its accent is strong on the lit object, and no pale tint of the accent
        stands beside it (no flag zone is exempt: no flag is drawn since user 12-03 22:40)."""
        for k in ("members", "declared", "rule", "lit_tone"): self.assertNotIn(k, sub, (name, k))      # a tally's fields: a scene has no units to count
        self.assertEqual(len(sub["lit"]), 1, name)
        lead = list(dict.fromkeys(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))))
        self.assertIn(sub["lit"][0], lead, name)
        j = CM.judge(page_html, composed)
        self.assertEqual(j["accent_object"], sub["lit"][0], (name, j["accent_object"]))             # the lit code is the charts' accent object
        self.assertEqual([w for w in j["why"] if w.startswith("(d)")], [], name)
        op = re.search(r'<div class="opening"[^>]*>(.*?)</svg>', page_html, re.S)[1]
        self.assertEqual((re.findall(r"<text\b|<tspan\b", op), re.sub(r"<[^>]*>", "", op).strip()), ([], ""), name)      # no figure: no text element, no digit
        pic = next(s_ for s_ in composed["sections"] if s_.get("picture"))["picture"]
        if sub["template"] == FN.SCENE["quantity_template"]: self.assertFalse(any(re.search(r"[0-9]|红", g.get("w", "")) for g in pic.get("caption") or []), name)      # identity pieces are the members: their caption counts by fact, names no colour, types no digit
        else: self.assertNotIn("caption", pic, name)                                                # an event scene has no units to count: no counting caption
        marks = [(k, n) for place, _, k, n in Page(page_html).marks() if place == "opening"]
        self.assertGreaterEqual(len([1 for k, n in marks if k == "strong"]), 1, name)                # the lit object is in the accent
        self.assertEqual([n.attrs.get("d") for k, n in marks if k == "pale"], [], name)      # no tint of the accent

    def lead_chart_opening(self, name, composed, page_html):
        """(12-04) a page opening on its lead chart: no opening picture over the header, the first section is the opening chart (data-opening), its chart
        drawn once and the content box wide, standing before its section's words."""
        self.assertNotIn('<div class="opening"', page_html, name)
        secs = re.findall(r'<section class="sec" data-id="(\w+)"([^>]*)>', page_html)
        self.assertEqual([i for i, a in secs if 'data-opening="chart"' in a], [composed["sections"][0]["id"]], name)
        first = re.search(r'<section class="sec" data-id="%s".*?</section>' % composed["sections"][0]["id"], page_html, re.S)[0]
        self.assertLess(first.index('<div class="fig'), first.index('<div class="col"'), name)      # the picture first, the words under it
        self.assertEqual(len(re.findall(r'<div class="fig[^"]*"[^>]*data-layer="%s"' % composed["sections"][0]["layer"], page_html)), 1, name)      # the chart once

    def test_the_opening_lights_only_the_headline_s_subject_in_the_pale_tint_or_nothing(self):
        """Red means one thing a page (11-28): the opening's tally has no strong accent and lights only the page headline's subject, the member
        it names first, when that member is the highest or the lowest (one unit in the pale tint, rule top/bottom k 1); else no unit (lit_tone
        ink). Its caption names no colour."""
        for name, (composed, page_html) in self.pages.items():
            marks = [(k, n) for place, _, k, n in Page(page_html).marks() if place == "opening"]
            sub = next(s for s in composed["sections"] if s.get("picture"))["picture"]["subject"]
            if sub.get("template") == FN.SCENE["quantity_template"]:
                self.lead_chart_opening(name, composed, page_html)
                continue
            if sub.get("look") == "scene":      # (12-03) a scene counts no figure: its tally rule is "no unit, no digit, no counting caption"; its tint rule: no pale accent beside the accent but a declared flag's
                self.scene_opening(name, composed, page_html, sub)
                continue
            self.assertEqual([n.tag for k, n in marks if k == "strong"], [], name)
            pale = len([n for k, n in marks if k == "pale" and n.tag == "path"])
            if sub["lit_tone"] == "tint":
                self.assertIn(sub["rule"], ({"op": "top", "k": 1}, {"op": "bottom", "k": 1}), name)
                self.assertEqual((sub["declared"]["count"], pale), (1, 1), name)
                lead = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[0]
                ends = sorted(sub["members"], key=lambda m: m["value"])
                self.assertEqual((ends[-1] if sub["rule"]["op"] == "top" else ends[0])["code"], lead, name)
            else:
                self.assertEqual((sub["lit_tone"], pale), ("ink", 0), name)
            cap = re.search(r'<p class="opening-cap"[^>]*>(.*?)</p>', page_html, re.S)
            self.assertIsNotNone(cap, name)
            self.assertNotIn("红", re.sub(r"<[^>]+>", "", cap[1]), name)                       # the caption says what the picture shows, with no colour

    def test_each_section_keeps_its_accent_in_one_place(self):
        n_sec = 0
        for name, (composed, page_html) in self.pages.items():
            by = self.strong(page_html)
            secs = dict(re.findall(r'<section class="sec" data-id="([a-z0-9_]+)"[^>]*>(.*?)</section>', page_html, re.S))
            for s_ in composed["sections"]:
                sid, marks = s_["id"], by.get(s_["id"], [])
                parts = {p for p, _ in marks}
                self.assertLessEqual(len(parts), 1, (name, sid, [(p, n.tag, n.text) for p, n in marks]))     # the h2's number or the picture, not both
                title = [n for p, n in marks if p == "title"]
                self.assertLessEqual(len(title), 1, (name, sid))                                               # one number of the h2 at most
                h2 = re.search(r"<h2\b[^>]*>(.*?)</h2>", secs[sid], re.S)[1]
                named = set(re.findall(r'data-src="name:[^"]*:([^":]+)"', h2))
                coded = {n.attrs["data-code"] for p, n in marks if p == "picture" and "data-code" in n.attrs and not n.attrs["data-code"].startswith("key-")}
                lead = set(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[:1])
                self.assertLessEqual(coded, named | lead, (name, sid))                                         # the picture's accent: members the h2 or the page headline names
                n_sec += 1
        self.assertGreaterEqual(n_sec, 5)   # (12-04: the average is no section, findings.on_topic) q1's two (its rank's section the set-piece map, no map section of its own) and q4's three

    def test_the_page_has_one_focal_point_the_member_its_headline_names_first(self):
        # one focal point a page: the headline's number, and outside the head the strong accent in the picture of every section that draws the
        # member the page headline names first (the rank, the movers' dots and the members' small multiples, which draw every member), on that member alone; the level's
        # average bars draw no member and have none; every h2's numbers in ink
        for name, (composed, page_html) in self.pages.items():
            by = self.strong(page_html)
            self.assertEqual(len(by.get("head", [])), 1, name)
            secs = [sid for sid in (s_["id"] for s_ in composed["sections"]) if by.get(sid)]
            # (12-01) the members' small multiples after the movers (q4's six shared years) draw every member too: the same one accent
            # (12-03, R14) in page order: the lead finding's section first, the level (no member drawn) last
            want = [s_["id"] for s_ in composed["sections"] if s_["id"] in ("rank", "movers", "members", "steps")]   # (12-04) the steps draw the subject too
            self.assertEqual(secs, want, (name, {k: [(p, n.tag, n.text) for p, n in v] for k, v in by.items()}))
            lead = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))[:1]
            for sid in secs:
                self.assertEqual({p for p, _ in by[sid]}, {"picture"}, (name, sid))
                coded = {n.attrs["data-code"] for _, n in by[sid] if "data-code" in n.attrs and not n.attrs["data-code"].startswith("key-")} or None
                if lead and coded: self.assertEqual(coded, set(lead), (name, sid))
            for sid in ("level", "movers"):
                h2 = re.search(r'<section class="sec" data-id="%s"[^>]*>.*?<h2\b[^>]*>(.*?)</h2>' % sid, page_html, re.S)
                if h2: self.assertEqual(h2[1].count('<b class="n">'), 0, (name, sid))                     # its numbers in ink

    def test_the_rank_has_one_full_red_mark_the_row_its_headline_names_first(self):
        """The rank section's headline names both ends ("the highest X is N above the lowest Y"): one strong accent mark in the whole section, the
        bar of the row named first; the other end's bar is dark ink; no bar is in the accent's tint (the highest class is a warm grey: red
        has one meaning in the chart); the reading text says once what red means."""
        for name, (composed, page_html) in self.pages.items():
            marks = [(part, k, n) for place, part, k, n in Page(page_html).marks() if place == "rank"]
            strong = [(part, n) for part, k, n in marks if k == "strong" and not n.attrs.get("data-part", "").startswith("legend")]   # a legend swatch is the key, no mark of a row
            sec = next(s_ for s_ in composed["sections"] if s_["id"] == "rank")
            if sec["layer"] == "member_map":
                # q1: the rank's section is the set-piece map (test_story_findings SetPieceColumn): its strong marks are the member its headline
                # names first (its country and its call-out dot), no other member; that member is called out with its name and value, so the
                # map draws no key of the accent (wbkit.named_row: no swatch, no words)
                order = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", sec["title"])
                self.assertEqual({n.attrs.get("data-code") or n.attrs.get("data-part") for _, n in strong}, {order[0]}, name)
                rank = re.search(r'<section class="sec" data-id="rank".*?</section>', page_html, re.S)[0]
                self.assertNotIn("legend named", rank, name); self.assertNotIn(FN.WD.WORDS["map.legend.named"], rank, name)
                self.assertEqual({p for p, _ in strong}, {"picture"}, name)
                continue
            if sec["layer"] == "tier_map_open":
                # (12-04) q1 opens on the tier map (findings.opening_pick): the section's strong marks are the member its headline names first
                # alone (its outline, dot, leader and note: one object, the accent), the picture only; no other member is in the accent
                order = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", sec["title"])
                self.assertEqual({p for p, _ in strong}, {"picture"}, name)
                self.assertEqual({n.attrs["data-code"] for _, n in strong if "data-code" in n.attrs}, {order[0]}, name)
                self.assertEqual(sorted({n.tag for _, n in strong}), ["circle", "line", "path", "text"], name)
                continue
            self.assertEqual([(part, n.tag) for part, n in strong], [("picture", "rect")], name)
            self.assertEqual(len([n for _, k, n in marks if k == "pale" and n.tag == "rect"]), 0, name)           # no tint: the highest class is grey
            sec = next(s_ for s_ in composed["sections"] if s_["id"] == "rank")
            order = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", sec["title"])
            self.assertGreaterEqual(len(order), 2, name)
            svg = re.search(r'<svg class="rankbar.*?</svg>', page_html, re.S)[0]
            bars = re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="[\d.]+" fill="([^"]+)"', re.sub(r'<rect [^>]*data-part="legend[^>]*/>', "", svg))   # the key's swatches are no bars
            names = re.findall(r'<text x="[\d.]+" y="([\d.]+)"[^>]*><tspan data-src="name:[^"]*:([^":]+)"', svg)
            row_of = lambda y: min(names, key=lambda nm: abs(float(nm[0]) - float(y)))[1]
            self.assertEqual([row_of(y) for y, f in bars if f == "var(--accent)"], [order[0]], name)
            self.assertEqual([row_of(y) for y, f in bars if f == "var(--t-title)"], [order[1]], name)
            secs = dict(re.findall(r'<section class="sec" data-id="([a-z0-9_]+)"[^>]*>(.*?)</section>', page_html, re.S))
            # (12-03, R11) the colours' meaning is a legend key, not a sentence: a swatch of each colour a bar names a row in (the accent, the ink),
            # each with the name of that row; no "red is / black is" words
            self.assert_colour_key(svg, secs["rank"], order, name)

    @staticmethod
    def key_cells(svg):
        """The colour key a rankbar svg draws: [(tone, the key's name)] left to right, a name the first text after its swatch on the same line.
        A swatch carries data-role="legend" since the mark contract (36fe5898); the class swatches (data-class) are no tone's and are not read."""
        out = []
        for m in re.finditer(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="[\d.]+" fill="[^"]+" data-part="legend" data-tone="(\w+)"(?: data-role="legend")?/>(.*?)(?=<rect|$)', svg, re.S):
            label = re.sub(r"<[^>]+>", "", m[5]).strip()
            out.append((m[4], label))
        return out

    def assert_colour_key(self, svg, section, order, name):
        cells = dict(self.key_cells(svg))
        self.assertEqual(set(cells), {"accent", "ink"}, name)             # a swatch for every colour a bar names a row in, no more
        self.assertTrue(cells["accent"] and cells["ink"], name)           # and each has the name of its row
        self.assertNotIn("红色", re.sub(r"<[^>]+>", "", section), name)    # no sentence naming the colours
        self.assertNotIn("黑色", re.sub(r"<[^>]+>", "", section), name)
        fills = set(re.findall(r'fill="([^"]+)"[^>]*data-part="legend" data-tone', svg))
        self.assertEqual(fills, {"var(--accent)", "var(--t-title)"}, name)   # the swatch is the colour the bar is drawn in

    def test_a_colour_a_bar_names_a_row_in_has_a_legend_entry(self):
        """The negative case: a rank's key with one colour's entry left out is refused by the check that reads the page (the accent drawn,
        the ink row drawn, only one swatch in the legend)."""
        for name, (composed, page_html) in self.pages.items():
            sec = next(s_ for s_ in composed["sections"] if s_["id"] == "rank")
            if sec["layer"] in ("member_map", "tier_map_open"): continue   # (12-04) q1: a map opener, no rank bars and no key to cut
            order = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", sec["title"])
            secs = dict(re.findall(r'<section class="sec" data-id="([a-z0-9_]+)"[^>]*>(.*?)</section>', page_html, re.S))
            svg = re.search(r'<svg class="rankbar.*?</svg>', page_html, re.S)[0]
            self.assert_colour_key(svg, secs["rank"], order, name)   # the page as drawn passes
            for tone in ("accent", "ink"):
                cut = re.sub(r'<rect [^>]*data-tone="%s"(?: data-role="legend")?/>' % tone, "", svg)
                with self.assertRaises(AssertionError, msg=f"{name}: no {tone} entry"): self.assert_colour_key(cut, secs["rank"], order, name)
            sentence = secs["rank"].replace("</section>", "") + "红色是甲，黑色是乙。"
            with self.assertRaises(AssertionError, msg=f"{name}: a sentence"): self.assert_colour_key(svg, sentence, order, name)

    def test_dark_marks_are_the_headline_s_other_end_alone(self):
        """Near-black has one meaning a page too (11-29): a mark filled in the ink (a bar, a dot, a segment; text aside) stands only for the
        page headline's other end ("..., the lowest Y"), in the one section that holds the focus beside it; the level's later bar, the map's
        other call-out dots and any other highlighted row are the mid grey. The hidden description of a picture prints its numbers in ink,
        as its h2 does, so no hidden number keeps the accent."""
        dark = re.compile(r'<(rect|circle|path|polygon)\b[^>]*\bfill="var\(--t-(?:title|dark)\)"[^>]*>')
        for name, (composed, page_html) in self.pages.items():
            other = list(dict.fromkeys(re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))))[1:]
            self.assertEqual(len(other), 1, name)   # both shapes: "X highest ..., Y lowest ..."
            secs = dict(re.findall(r'<section class="sec" data-id="([a-z0-9_]+)"[^>]*>(.*?)</section>', page_html, re.S))
            marks = {sid: [m[0] for m in dark.finditer(body) if 'data-part="legend' not in m[0]] for sid, body in secs.items()}
            held = [sid for sid, ms in marks.items() if ms]
            self.assertEqual(len(held), 1, (name, marks))
            self.assertEqual(len(marks[held[0]]), 1, (name, marks))
            self.assertIn("var(--accent)", secs[held[0]], name)   # beside the focus it is the other end of
            code = re.search(r'data-code="([^"]+)"', marks[held[0]][0])
            if code: self.assertEqual(code[1], other[0], name)
            pg = Page(page_html)
            hidden = [b for n in pg.root.walk() if n.tag == "p" and "hidden" in n.attrs and n.attrs.get("id", "").startswith("desc-")
                      for b in n.walk() if b.tag == "b" and "n" in b.cls()]
            self.assertGreater(len(hidden), 0, name)
            self.assertEqual([b.text for b in hidden if pg.kind(pg.text_colour(b), 1.0)], [], name)

    def test_the_rank_class_names_stand_four_px_apart(self):
        """The class names over the rank's cut lines (under 20 / 40 and above on q1, the middle one left out where it has no room between the
        lines; 2.0, 4.0 on q4), boxed as the first layer boxes a text (0.9 em up, 0.25 em down, a CJK char one em, any other 0.58 em), stand on
        one line, at least 4 px apart on the drawn page (a middle name stacked a line higher read as a crowded stair)."""
        def box(x, y, size, anchor, text):
            w = sum(size if ord(c) > 0x2E7F else 0.58 * size for c in text)
            x0 = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
            return (x0, y - 0.9 * size, x0 + w, y + 0.25 * size)
        for name, (_, page_html) in self.pages.items():
            if '<svg class="rankbar' not in page_html: continue   # q1: the rank's section draws the set-piece map, no bars
            svg = re.search(r'<svg class="rankbar.*?</svg>', page_html, re.S)[0]
            got = [(float(m[1]), float(m[2]), float(m[3]), m[4], re.sub(r"<[^>]+>", "", m[5])) for m in
                   re.finditer(r'<text x="([\d.]+)" y="([\d.]+)" font-size="([\d.]+)" text-anchor="(\w+)"[^>]*>(.*?)</text>', svg)]
            cls = [g for g in got if re.search("不足|及以上", g[4])]
            self.assertIn(len(cls), (2, 3), (name, cls))
            self.assertEqual(len({y for _, y, *_ in cls}), 1, (name, cls))
            bs = [box(x, y, sz, a, t) for x, y, sz, a, t in cls]
            for i in range(len(bs)):
                for j in range(i + 1, len(bs)):
                    a, b = bs[i], bs[j]
                    self.assertGreaterEqual(max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3]), 4 - 0.11, (name, cls[i][4], cls[j][4]))

    def test_the_counter_sees_the_old_page_s_spread(self):
        """The same counter on the page as it was (every number in the accent, the lit units in the accent): it finds the spread this file forbids."""
        composed1, page_html = self.pages["column_q1"]
        scene = any((x.get("picture") or {}).get("subject", {}).get("look") == "scene" for x in composed1["sections"])
        acc = Page(page_html).acc
        want = [round(a * 0.32 + 255 * 0.68) for a in acc]   # illus_hero lit_tone's tint of the page accent (the page's colour set's, over white)
        tints = [h for h in set(re.findall(r'fill="(#[0-9a-f]{6})"', page_html)) if all(abs(int(h[i:i + 2], 16) - w) <= 2 for i, w in zip((1, 3, 5), want))]
        if scene:      # (12-03) a lead scene has no tinted tally unit to turn strong: its counter-example is a tint of the accent painted beside the accent, which its tint rule refuses
            self.assertEqual(len(tints), 0, tints)      # (no flag is drawn: no pale path of a flag either)
            tint = "#%02x%02x%02x" % tuple(want)
            old = page_html.replace(' data-tone="ink"', "")
            for name, (composed, ph) in self.pages.items():
                sub = next(s_ for s_ in composed["sections"] if s_.get("picture"))["picture"]["subject"]
                if sub["template"] == FN.SCENE["quantity_template"]: continue      # (12-04) no opening picture: nothing to tint
                self.scene_opening(name, composed, ph, sub)       # the page as built passes
                op = re.search(r'<div class="opening"[^>]*>.*?</svg>', ph, re.S)
                hi = colour_meaning_hex(acc)
                at = op[0].index(f'fill="{hi}"')
                bad = ph[:op.start() + at] + f'fill="{tint}"' + ph[op.start() + at + len(f'fill="{hi}"'):]
                with self.assertRaises(AssertionError, msg=name): self.scene_opening(name, composed, bad, sub)      # a pale accent beside the accent
        else:
            self.assertEqual(len(tints), 1, tints)
            tint = tints[0]
            old = page_html.replace(' data-tone="ink"', "").replace(f'fill="{tint}"', f'fill="{colour_meaning_hex(acc)}"')
        by = self.strong(old)
        self.assertGreater(len(by.get("head", [])), 1)
        if not scene: self.assertGreaterEqual(len(by.get("opening", [])), 1)   # the one lit unit (the headline's subject, 11-28) turned strong: an accent the page forbids there
        self.assertTrue(any(len({p for p, _ in v}) > 1 for k, v in by.items() if k not in ("head", "opening")))


# ---- the page-good colour judgement (12-03: each colour means one thing; the one accent goes only to the object the title names) ----
# colour_meaning.judge is the program judge; the rules it holds are its module doc. Its counter-examples first, on small pages built here
# (each a change of one thing from a page that passes), then the real pages and the real pages changed.

def mini(title=("A", "B"), sections=(), opening=""):
    """A small story page: an h1 naming `title`, an opening svg of 1000 x 400 holding `opening`, one section a body of `sections`."""
    css = "<style>:root{--accent:#c93f2b;--t-title:#292928;--t-sec:#707070;--bg:#fff}</style>"
    h1 = "<h1>" + ", ".join(f'<span data-src="name:t:iso3:{c}">{c}</span>' for c in title) + " highest</h1>"
    op = f'<div class="opening"><svg viewBox="0 0 1000 400" width="1000" height="400">{opening}</svg></div>' if opening else ""
    secs = "".join(f'<section class="sec" data-id="s{i}"><h2>h</h2><svg width="600" height="300">{b}</svg></section>' for i, b in enumerate(sections, 1))
    return f'<html><head>{css}</head><body><header class="hh">{h1}{op}</header>{secs}</body></html>'


def key(fill, code):
    return f'<rect x="0" y="0" width="12" height="12" fill="{fill}" data-part="legend"/><text x="16" y="10"><tspan data-src="name:t:iso3:{code}">{code}</tspan></text>'


BAR = '<rect x="0" y="{y}" width="200" height="14" fill="{f}" data-code="{c}"/>'
GOOD = (key("var(--accent)", "A") + key("var(--t-title)", "B") + BAR.format(y=40, f="var(--accent)", c="A") + BAR.format(y=60, f="var(--t-title)", c="B")
        + BAR.format(y=80, f="#bbbbbb", c="C") + BAR.format(y=100, f="#bbbbbb", c="D"),
        '<circle cx="50" cy="50" r="5" fill="var(--accent)" data-code="A"/><text x="60" y="54"><tspan data-src="name:t:iso3:A">A</tspan></text>')


class OneColourOneMeaningRules(unittest.TestCase):
    def why(self, page, plan=None):
        return CM.judge(page, plan)["why"]

    def assertRefused(self, page, part, plan=None):
        why = self.why(page, plan)
        self.assertTrue([w for w in why if w.startswith(part)], (part, why))

    def test_the_small_page_passes(self):
        r = CM.judge(mini(sections=GOOD))
        self.assertEqual(r["why"], []); self.assertEqual(r["accent_object"], "A")
        self.assertEqual(r["colours"]["#bbbbbb"]["objects"], ["C", "D"])   # an unkeyed grey is the rest: any number of objects

    def test_one_colour_for_two_objects_is_refused(self):
        blue = "#3366cc"
        china = key(blue, "CHN") + BAR.format(y=120, f=blue, c="CHN")
        coal = key(blue, "coal") + BAR.format(y=20, f=blue, c="coal")
        self.assertEqual(self.why(mini(sections=(GOOD[0] + china, GOOD[1]))), [])           # one hue, one object, keyed: more than one hue is fine
        self.assertRefused(mini(sections=(GOOD[0] + china, GOOD[1] + coal)), "(a)")          # China in one chart, coal in another
        self.assertRefused(mini(sections=(GOOD[0] + BAR.format(y=120, f=blue, c="CHN") + BAR.format(y=140, f=blue, c="coal")
                                          + '<text><tspan data-src="name:t:iso3:CHN">c</tspan><tspan data-src="name:t:iso3:coal">k</tspan></text>', GOOD[1])), "(a)")   # unkeyed, two objects
        self.assertRefused(mini(sections=(GOOD[0] + BAR.format(y=120, f="var(--t-title)", c="E")
                                          + '<text><tspan data-src="name:t:iso3:E">E</tspan></text>', GOOD[1])), "(a)")   # the ink is keyed to B: drawn for E too
        self.assertRefused(mini(sections=(GOOD[0], GOOD[1] + key("#bbbbbb", "C"))), "(a)")    # a keyed grey drawn for C and D

    def test_the_accent_on_an_object_the_title_does_not_name_is_refused(self):
        self.assertRefused(mini(sections=(GOOD[0].replace('fill="#bbbbbb" data-code="C"', 'fill="var(--accent)" data-code="C"'), GOOD[1])), "(b)")
        self.assertRefused(mini(sections=(GOOD[0], GOOD[1].replace('data-code="A"', 'data-code="C"'))), "(b)")       # red on C in the second chart
        self.assertRefused(mini(sections=(GOOD[0].replace('<tspan data-src="name:t:iso3:A">A</tspan>', '<tspan data-src="name:t:iso3:C">C</tspan>', 1), GOOD[1])), "(b)")   # the key calls red C
        self.assertRefused(mini(title=("B",), sections=GOOD), "(b)")                             # red on A, the title names B alone
        self.assertRefused(mini(sections=(GOOD[0] + '<rect x="0" y="200" width="9" height="9" fill="var(--accent)"/>', GOOD[1])), "(b)")   # a red mark of no object
        self.assertRefused(mini(sections=(GOOD[0].replace("var(--accent)", "#bbbbbb"), GOOD[1].replace("var(--accent)", "#bbbbbb"))), "(b)")   # no focus
        self.assertRefused(mini(sections=(GOOD[0] + key("#e05a00", "C") + BAR.format(y=120, f="#e05a00", c="C"), GOOD[1])), "(b) a second strong red")

    def test_a_colour_with_no_legend_entry_is_refused(self):
        self.assertRefused(mini(sections=(GOOD[0] + BAR.format(y=120, f="#3366cc", c="E"), GOOD[1])), "(c)")            # a hue, no swatch, no name
        self.assertEqual(self.why(mini(sections=(GOOD[0] + BAR.format(y=120, f="#3366cc", c="E") + '<text><tspan data-src="name:t:iso3:E">E</tspan></text>', GOOD[1]))), [])   # named directly
        self.assertRefused(mini(sections=(GOOD[0], GOOD[1].replace('<text x="60" y="54"><tspan data-src="name:t:iso3:A">A</tspan></text>', ""))), "(c)")   # R12: a red mark, no key
        no_ink_key = GOOD[0].replace(key("var(--t-title)", "B"), "")
        self.assertRefused(mini(sections=(no_ink_key, GOOD[1])), "(c)")                                                  # the ink row unkeyed and unnamed
        self.assertRefused(mini(sections=(GOOD[0] + '<text x="0" y="250" fill="#3366cc">43%</text>', GOOD[1])), "(c) text")   # a blue number no mark explains

    def test_the_picture_red_names_the_title_object(self):
        # R12: the opening's red is read from its data-code, else the plan's lit units; it is the charts' red object
        lit = '<path d="M10,10L60,10L60,60Z" fill="#eec2bb"/>'
        plan = lambda op, k=1: {"title": "", "sections": [{"picture": {"subject": {"lit_tone": "tint", "rule": {"op": op, "k": k},
                                "members": [{"code": "A", "value": 9}, {"code": "B", "value": 1}, {"code": "C", "value": 5}]}}}]}
        page = mini(sections=GOOD, opening=lit)
        self.assertEqual(self.why(page, plan("top")), [])
        self.assertRefused(page, "(d)", plan("bottom"))                                         # it lights B, the charts' red is A
        self.assertRefused(page, "(d)")                                                         # no plan, no code: its red names nothing
        self.assertEqual(self.why(mini(sections=GOOD, opening=lit.replace("/>", ' data-code="A"/>'))), [])
        self.assertRefused(mini(sections=GOOD, opening=lit.replace("/>", ' data-code="C"/>')), "(d)")
        self.assertRefused(mini(sections=GOOD, opening='<path d="M0,0L9,9Z" fill="#3366cc"/>'), "(d)")   # any other hue in a picture

    FLAG = '<g role="flag"><rect x="0" y="0" width="{w}" height="{h}" fill="#de2910"/><polygon points="5,5 9,5 7,9" fill="#ffde00"/></g>'

    def test_a_flag_is_counted_like_any_paint_whatever_its_share(self):
        # (user 12-03 22:40: no flag is drawn any more) the 1.5% flag exception is gone: a flag's red and yellow in a picture are refused, marked or not
        for opening in (self.FLAG.format(w=60, h=40), self.FLAG.format(w=60, h=40).replace(' role="flag"', ""), '<g transform="scale(0.5)">' + self.FLAG.format(w=200, h=100) + "</g>",
                        self.FLAG.format(w=6, h=4), self.FLAG.format(w=100, h=70)):
            self.assertRefused(mini(sections=GOOD, opening=opening), "(d)")
        self.assertFalse(hasattr(CM, "FLAG_SHARE_MAX"))


class OneColourOneMeaningPages(unittest.TestCase):
    """The judgement on the pages as drawn: the column pages (q1, q4) and the composition pages (q3 shape, q3's run rows, q2's run rows)."""

    @classmethod
    def setUpClass(cls):
        import test_parts_story as TPS
        cls.pages = {mk.__name__: column_page(mk, picks) for mk, picks in SingleFocus.PAGES}
        tc = unittest.TestCase()
        for shape in ("q3", "q3_run", "q2_real"):
            r = TPS.page(tc, shape); cls.pages[f"parts_{shape}"] = (r[1], r[4])

    def test_every_page_passes_and_its_reds_name_one_object(self):
        for name, (composed, page_html) in self.pages.items():
            with self.subTest(page=name):
                r = CM.judge(page_html, composed)
                self.assertEqual(r["why"], [], name)
                named = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", thesis(composed))
                self.assertIn(r["accent_object"], named, name)
                if name.startswith("column"): self.assertEqual(r["accent_object"], named[0], name)   # the column pages: the first name
                sub = next(s for s in composed["sections"] if s.get("picture"))["picture"]["subject"]
                if sub.get("lit_tone") == "tint": self.assertEqual(CM.lit_codes(sub), {r["accent_object"]}, name)   # the picture's red too

    def test_the_real_pages_changed_are_refused(self):
        composed, q4 = self.pages["column_q4"]
        grey = re.search(r'<circle [^>]*fill="var\(--t-sec\)"[^>]*data-code="([A-Z]+)"[^>]*/>', q4)
        self.assertIsNotNone(grey)
        self.assertTrue([w for w in CM.judge(q4.replace(grey[0], grey[0].replace("var(--t-sec)", "var(--accent)"), 1), composed)["why"] if w.startswith("(b)")])
        acc_key = re.compile(r'(data-tone="accent"(?: data-role="legend")?/><text\b[^>]*>(?:<tspan[^>]*>)*<tspan data-src="name:[^"]*:)CHN"')
        self.assertTrue(acc_key.search(q4))
        self.assertTrue([w for w in CM.judge(acc_key.sub(r'\1IND"', q4), composed)["why"] if w.startswith("(b) a legend")])
        c3, q3 = self.pages["parts_q3"]
        two = [h for h in dict.fromkeys(re.findall(r'<rect [^>]*fill="(#[0-9a-fA-F]{6})"[^>]*data-code=', q3)) if h in PAL.part_colours()][:2]
        self.assertEqual(len(two), 2)   # two categories' colours of the page's colour set: one drawn in the other's is one colour for two objects
        self.assertTrue([w for w in CM.judge(q3.replace(f'fill="{two[1]}"', f'fill="{two[0]}"'), c3)["why"] if w.startswith("(a)")])
        c1, q1 = self.pages["column_q1"]
        if next(s for s in c1["sections"] if s.get("picture"))["picture"]["subject"]["template"] == FN.SCENE["quantity_template"]:
            c1, q1 = self.pages["column_q4"]      # (12-04) q1 opens on its lead chart, no picture: the opening's counter-example is q4's scene
        p1 = copy.deepcopy(c1)
        sub = next(s for s in p1["sections"] if s.get("picture"))["picture"]["subject"]
        if sub.get("look") == "scene":      # (12-03) the opening is the lead scene: it lights the codes its subject says, not a tally's rule
            self.assertEqual(len(sub["lit"]), 1); sub["lit"] = [c for c in ("DE", "FR", "IT", "ES", "PL") if c not in sub["lit"]][:1]
        else: self.assertEqual(sub["rule"]["op"], "top"); sub["rule"]["op"] = "bottom"
        self.assertTrue([w for w in CM.judge(q1, p1)["why"] if w.startswith("(d)")])            # the picture lights the lowest: not the charts' red
        self.assertTrue([w for w in CM.judge(q1)["why"] if w.startswith("(d)")])                # without the plan its tint names nothing

    def test_a_flag_on_the_real_opening(self):
        composed, q4 = self.pages["column_q4"]
        at = q4.index(">", q4.index("<svg", q4.index('<div class="opening"'))) + 1
        flag = lambda w: q4[:at] + f'<g role="flag"><rect x="0" y="0" width="{w}" height="40" fill="#de2910"/><rect x="0" y="0" width="9" height="9" fill="#ffde00"/></g>' + q4[at:]
        self.assertEqual(CM.judge(q4, composed)["why"], [])                                       # the page as drawn: no flag
        for w in (60, 300): self.assertTrue([x for x in CM.judge(flag(w), composed)["why"] if "chromatic paint" in x], w)      # a flag, small or not, is refused (no exception since 12-03 22:40)


if __name__ == "__main__":
    unittest.main()
