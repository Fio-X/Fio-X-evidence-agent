"""One category, one colour, the whole story page (story.page_fills, wbkit.page_fills_of; stacked100 / part_whole / rankbar data "fills").
On composition pages as drawn (test_parts_story's page()): every category (data-code) is one fill in every chart that draws it (the 100%
bars, the pooled whole, the ranked categories; a stacked bar's highlighted part counts as the accent's family where it takes the accent's
tint), a use merged into the uses' residual is ranked in the residual's colour, the ranked bar the section leads with stands out by its
bold name and never by a colour of its own, and red marks the page headline's subject alone. Shapes: one place's sources and uses (q2,
the real q2 run's rows with a residual of four uses), many places' fuels (the real q3 run, q3, and five fuels with the subject not the
largest). Then page_fills itself (a later bar's new part never meets its neighbour's grey) and the leaves' guard (red from the map only for
a code accent_only lists). Each page also passes the page-good colour judgement (colour_meaning.judge).
Run: python3 -I -B scripts/test_story_category_colours.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import story  # noqa: E402
import wbkit as K  # noqa: E402
import palette as PAL  # noqa: E402
import test_parts_story as TPS  # noqa: E402
import colour_meaning as CM  # noqa: E402

CHARTS = ("stacked100", "part_whole", "rankbar")
FAMILY = lambda f: "accent" if "--accent" in f else f


def fills_by_chart(html):
    """{code: {chart: {fill, ...}}} of the segments and bars (legend swatches aside), and the rank's names {code: weight}."""
    by, weight = {}, {}
    chunks = re.split(r'(data-layer="[a-z0-9_]+")', html)
    for i in range(1, len(chunks), 2):
        layer, s = chunks[i][12:-1], chunks[i + 1]
        if layer not in CHARTS: continue
        for m in re.finditer(r'<rect\b[^>]*>', s):
            t = m.group(0); c = re.search(r'data-code="([^"]+)"', t); f = re.search(r'fill="([^"]+)"', t)
            if c and f and 'data-part="legend"' not in t: by.setdefault(c[1], {}).setdefault(layer, set()).add(f[1])
        if layer == "rankbar":
            weight = {c: w for w, c in re.findall(r'font-weight="(\d+)"><tspan data-src="name:[^"]*:([^":]+)"', s)}
    return by, weight


# Known page defects the colour judgement finds (12-03), kept in view, not waived. None remain: the 12-03 palette (palm) gives each category its own colour
# over the page and the residual the neutral grey, which fixed q2's one grey for a source and a use. A new defect is listed here by shape.
COLOUR_DEFECTS = {}


class CategoryColours(unittest.TestCase):
    def test_one_category_keeps_one_colour_on_every_chart_and_red_is_the_subject_alone(self):
        for shape in ("q2", "q2_real", "q3", "q3_run", "five"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = TPS.page(self, shape)
                focus = story.page_focus({"title": composed["title"], "dek": composed["dek"]}, composed["leaves"])
                # the page-good colour judgement (12-03, each colour one meaning, the accent the title's object alone) on the page as drawn
                judged = CM.judge(html, composed)
                self.assertEqual(judged["why"], COLOUR_DEFECTS.get(shape, []), shape)
                self.assertEqual({judged["accent_object"]}, set(focus[:1]), shape)
                by, weight = fills_by_chart(html)
                rank = composed["leaves"]["rankbar"]
                rows = [r["code"] for r in rank["rows"]]
                if "sankey" in composed["leaves"]:
                    # q2's real rows: the uses are the set-piece sankey's (test_parts_story SetPiece), no 100% bar colours them, so the rank of
                    # the uses keeps its own look (no category fill, no red); red is still the headline's part alone, on the bar and the sankey
                    self.assertEqual(shape, "q2_real")
                    # since the mark contract (36fe5898) each bar carries its data-code, so the bars are listed; their look is still no
                    # category fill and no red: only the neutral grey, and in no other chart
                    ranked = {c: by[c] for c in by if "rankbar" in by[c]}
                    self.assertEqual({f for ch in ranked.values() for fs in ch.values() for f in fs}, {"var(--t-sec)"}, shape)
                    self.assertTrue(all(set(ch) == {"rankbar"} for ch in ranked.values()), shape)
                    painted = re.findall(r'<[a-z]+\b[^>]*\b(?:fill|stroke)="var\(--accent\)"[^>]*>', html.split('<section class="sec"', 1)[1])
                    self.assertEqual({m for t in painted for m in re.findall(r'data-code="([^"]+)"', t)}, set(focus), shape)
                    self.assertEqual(set(focus), {"fossil"}, shape)
                    continue
                self.assertEqual(set(rows), {c for c in by if "rankbar" in by[c]}, shape)   # every ranked bar carries its category's code
                shared = [c for c in by if len(by[c]) > 1]
                self.assertGreaterEqual(len(shared), 3, (shape, by))   # the rank draws the bars' categories again
                for c, charts in by.items():
                    self.assertEqual(len({FAMILY(f) for fs in charts.values() for f in fs}), 1, (shape, c, charts))
                # red: only the headline's subject, in every chart that draws it
                red = {c for c, charts in by.items() if any("--accent" in f for fs in charts.values() for f in fs)}
                self.assertEqual(red, set(focus) & set(by), (shape, red, focus))
                body = html.split('<section class="sec"', 1)[1]
                painted = re.findall(r'<[a-z]+\b[^>]*\b(?:fill|stroke)="var\(--accent\)"[^>]*>', body)
                self.assertEqual({m for t in painted for m in re.findall(r'data-code="([^"]+)"', t)}, set(focus), shape)
                # the rank's lead row stands out by its bold name; a colour it holds is its category's (never ink of its own where the bars grey it)
                top = composed["style"]["rankbar"]["highlight_row"]
                self.assertEqual(weight[top], "700", shape)
                self.assertTrue(all(w == "400" for c, w in weight.items() if c != top), (shape, weight))
                fill = {c: next(iter(by[c]["rankbar"])) for c in rows}
                for c in rows:
                    bar = [l for l in ("stacked100", "part_whole") if l in by.get(c, {})]
                    if bar: self.assertEqual(FAMILY(fill[c]), FAMILY(next(iter(by[c][bar[0]]))), (shape, c))
                # a ranked use merged into the uses' residual: the residual's colour
                for c, rest in (rank.get("fill_as") or {}).items():
                    self.assertEqual(fill[c], next(iter(by[rest]["stacked100"])), (shape, c))
                if shape in ("q3_run", "five"):   # the subject is not the largest category: its bar red, the largest bar a grey
                    self.assertNotEqual(top, focus[0])
                    self.assertEqual(fill[focus[0]], "var(--accent)")
                    self.assertIn(fill[top], PAL.tokens(PAL.name_of(composed))["parts"])   # a grey of the page's colour set (palm's categories)

    def test_a_later_bar_s_new_part_takes_the_next_grey_that_differs_from_its_neighbours(self):
        def spec(first, second):
            return {"title": "{name.a}", "hero": {"style": {}, "leaves": {"part_whole": {"parts": first}, "stacked100": {"parts": second},
                                                                         "rankbar": {"rows": [{"code": c} for c in ("a", "b", "c", "x")], "fill_as": {"x": "_rest"}}}},
                    "sections": [{"id": "level", "layer": "part_whole", "title": "t"}, {"id": "flow", "layer": "stacked100", "title": "t"},
                                 {"id": "kinds", "layer": "rankbar", "title": "t"}]}
        s = spec(["a", "b", "_rest"], ["u", "v", "w", "_rest"])
        out = story.page_fills(s, s["hero"]["leaves"], ["a"])
        pw, st, rk = out["part_whole"]["fills"], out["stacked100"]["fills"], out["rankbar"]
        P = PAL.tokens("palm")["parts"]   # a composition page's colour set (palm): its category colours in turn
        self.assertEqual(pw, {"a": K.ACCENT, "b": P[0], "_rest": K.PART_GREYS[0]})   # the first bar: as it drew alone; the residual is the neutral grey, a class not a category
        self.assertEqual(st["_rest"], pw["_rest"])   # one code, one colour
        # the second bar's highlighted part ("u", a use the headline does not name) is no second focus in ink (11-29): the next colour not yet used
        self.assertEqual(st["u"], P[1])
        # each part a colour of its own over the page while the set has colours left (12-03: no colour for two categories), none beside its neighbour's
        self.assertEqual(len({st[c] for c in "uvw"} | {pw["_rest"], pw["b"]}), 5)
        self.assertNotEqual(st["w"], st["_rest"])
        self.assertNotIn("fills", rk)   # a rank with a row no bar draws ("c") keeps its own look: no fills
        # the headline's other end among the categories ("a ... most, u ... least": a category beside the category subject) keeps the ink
        su = {**s, "title": "{name.a} {name.u}"}
        st_u = story.page_fills(su, su["hero"]["leaves"], ["a"], story.page_contrast(su, su["hero"]["leaves"], ["a"]))["stacked100"]["fills"]
        self.assertEqual((st_u["u"], st_u["v"], st_u["w"]), (K.PART_INK, P[1], P[2]))
        s2 = spec(["a", "b", "c", "_rest"], ["u", "v", "_rest"])
        rk2 = story.page_fills(s2, s2["hero"]["leaves"], ["a"])["rankbar"]
        self.assertEqual(rk2["fills"], {"a": K.ACCENT, "b": P[0], "c": P[1], "x": K.PART_GREYS[0]})
        self.assertIn("a", rk2["accent_only"])
        # a spec that is no page (no headline) gets no page colours
        self.assertNotIn("fills", story.accent_only({**s, "title": None})["part_whole"])

    def test_no_mark_is_near_black_but_the_headline_s_other_end(self):
        """Near-black is the headline's other end alone (11-29): on the composition pages as drawn (q2: one place, the uses' bar highlights
        industry, a use the headline does not name; q3 and the real q3 run: a member and a category, "Cyprus's fossil share is the highest",
        whose subject is the category, red on every bar, and whose member is no contrast) no bar, segment or dot is filled in the ink; the
        highlighted use takes the middle grey and stands out by its bold name, first in its bar."""
        dark = re.compile(r'<(rect|circle|path|polygon)\b[^>]*\bfill="(?:var\(--t-(?:title|dark)\)|%s)"[^>]*>' % re.escape(K.PART_INK))
        for shape in ("q2", "q3", "q3_run"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = TPS.page(self, shape)
                leaves = composed["leaves"]
                focus = story.page_focus({"title": composed["title"]}, leaves)
                body = html.split('<section class="sec"', 1)[1]
                self.assertEqual([m[0][:90] for m in dark.finditer(body)], [], shape)
                self.assertEqual(story.page_contrast({"title": composed["title"]}, leaves, focus), [], shape)
                if shape == "q2":
                    hl = composed["style"]["stacked100"]["highlight"]
                    self.assertNotIn(hl, focus)
                    seg = re.findall(r'<rect\b[^>]*fill="([^"]+)"[^>]*data-part="[^"]*:%s"' % re.escape(hl), bodies["stacked100"])
                    self.assertTrue(seg and len(set(seg)) == 1 and seg[0] in PAL.tokens("palm")["parts"], (shape, seg))   # a colour of the set, not ink

    def test_red_comes_from_the_map_only_for_a_code_accent_only_lists(self):
        with self.assertRaises(K.Refused): K.page_fills_of("rankbar", {"fills": {"a": K.ACCENT}, "accent_only": []})
        with self.assertRaises(K.Refused): K.page_fills_of("rankbar", {"fills": {"a": "#123456"}})
        self.assertEqual(K.page_fills_of("rankbar", {"fills": {"a": K.ACCENT, "b": K.PART_INK}, "accent_only": ["a"]}), {"a": K.ACCENT, "b": K.PART_INK})
        self.assertEqual(K.page_fills_of("rankbar", {}), {})


if __name__ == "__main__":
    unittest.main()
