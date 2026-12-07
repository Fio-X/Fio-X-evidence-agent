"""The page's colour sets (12-03; runtime/leaves_py/palette.py): the three sets of the canonical file skills/lieflat-charts/color-presets.js,
picked by the program from the page's data relation.
  - the checked-in JSON equals what the canonical file gives (gen_color_presets.py --check; skipped only where that file is not in the tree);
  - the selection table: relation kind (and finding kind) -> set; a page's layers -> relation -> set;
  - every colour a fixture page paints is of its set (its accent, its tokens, its category colours) or is ink / grey structure;
  - text contrast against the page ground, no exemption: every text colour of every page (small text, the headline's display numbers, the big
    numbers) is 4.5:1 or more; a preset colour used as type is its text variant (HERO_TEXT: same hue, lightness lowered), fills keep the preset's own.
Run: python3 -I -B scripts/test_palette.py"""
import os
import re
import subprocess
import sys
import json
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import colour_meaning as CM  # noqa: E402
import gen_color_presets as GEN  # noqa: E402
import palette as PAL  # noqa: E402
import test_parts_story as TPS  # noqa: E402
import test_story_single_focus as SF  # noqa: E402


def lum(c):
    f = lambda v: (v / 255 / 12.92) if v / 255 <= 0.03928 else ((v / 255 + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


class Presets(unittest.TestCase):
    def test_the_json_is_the_canonical_file_s(self):
        try: src = GEN.source()
        except SystemExit: self.skipTest("color-presets.js is not in this tree")
        self.assertEqual(GEN.presets(src), PAL.PRESETS)
        self.assertEqual(GEN.main(["--check", src]), 0)

    def test_every_token_is_a_value_of_its_set(self):
        for n in PAL.NAMES:
            vals = set()
            def walk(v):
                if isinstance(v, str): vals.add(v)
                elif isinstance(v, list): [walk(x) for x in v]
                elif isinstance(v, dict): [walk(x) for x in v.values()]
            walk(PAL.PRESETS[n])
            t = PAL.tokens(n)
            used = [t["accent"], *(t["cls"] or []), *([t["empty"], t["bar"]] if t["cls"] else []), *t["parts"]]
            self.assertTrue(set(used) <= vals, (n, set(used) - vals))
            self.assertEqual(t["accent"], PAL.PRESETS[n]["HERO"])

    def test_the_shading_words_name_no_grey_where_the_porcelain_classes_are_blue(self):
        # 12-05 (68 on q5): the line under the rank said "grey the darker the higher" over blue classes; every word that tells the shading says "colour"
        import findings as FN
        shade = ("story.column.rank_red_tiers", "story.column.map_text", "story.map.text", "story.map.text_cuts", "story.legend.map", "story.tl.text")
        for k in shade:
            with self.subTest(word=k):
                self.assertIn("颜色越深", FN.WD.WORDS[k])
                self.assertNotIn("灰色", FN.WD.WORDS[k])
        for c in PAL.tokens("porcelain")["cls"]:   # the classes are tinted (a hue, not a grey), so "grey" would be false
            with self.subTest(cls=c):
                self.assertGreater(max(PAL._rgb(c)) - min(PAL._rgb(c)), 12)

    ACCENT_WORDS = ("story.map.text", "story.map.text_cuts", "story.tl.text", "story.legend.map", "map.legend.named", "story.legend.rank", "story.legend.accent",
                    "story.opening.proportion", "story.opening.tally_a")

    def test_the_accent_words_hold_the_colour_name_slot_and_no_fixed_colour_or_design_word(self):
        # 12-05 (68): "paint red" and "red is" stood over porcelain's navy and "in the accent colour" is a designer's word the reader does not know: the words name the colour, by a slot
        import words as WD
        for k in self.ACCENT_WORDS:
            with self.subTest(word=k):
                raw = WD.WORDS.raw(k)
                self.assertIn(WD.ACCENT_TOKEN, raw)
                self.assertNotIn("红", raw)
                self.assertNotIn("强调色", raw)
        for n in PAL.NAMES:   # each set has a name of at most three characters
            self.assertTrue(0 < len(WD.accent_name(n)) <= WD.ACCENT_NAME_MAX, n)
        with self.assertRaises(WD.Refused): WD.accent_name("nothing")

    def test_each_set_prints_its_own_colour_name_in_the_words(self):
        import words as WD
        want = {"porcelain": "深蓝", "palm": "琥珀", "wire": "橙红"}
        try:
            for n in PAL.NAMES:
                with self.subTest(set=n):
                    WD.set_accent_set(n)
                    # the map legend's colour clause is a lead-in, "<colour> is", followed by the members the section's headline names (066863a0)
                    self.assertEqual(WD.word("map.legend.named"), want[n] + "色是")
                    self.assertEqual(WD.WORDS["story.legend.rank"], want[n] + "色的一行是要看的那一方")
                    self.assertEqual(WD.resolve_accent({"a": ["x {accent_name}色"]}, n), {"a": ["x " + want[n] + "色"]})
        finally: WD.set_accent_set("porcelain")

    def test_a_composition_page_holds_no_colour_name_token_and_names_no_fixed_colour(self):
        import re
        import test_parts_story as TPS
        import words as WD
        for shape in ("q3_run", "q2_real"):
            with self.subTest(shape=shape):
                req, c, facts, bodies, h, _ = TPS.page(self, shape)
                self.assertEqual(PAL.name_of(c), "palm")
                self.assertNotIn(WD.ACCENT_TOKEN, json.dumps(c, ensure_ascii=False) + h)
                self.assertNotRegex(re.sub(r"<[^>]+>", "", h), "涂红|红色是|红色的|红＝|强调色")

    def test_selection_table(self):
        table = {"rank": "porcelain", "composition": "palm", "focus": "wire",
                 "ends": "porcelain", "largest": "porcelain", "spread": "porcelain", "catch_up": "porcelain",
                 "part_whole": "palm", "stacked": "palm", "sankey": "palm",
                 "opposite": "wire", "few_against": "wire", "threshold": "wire"}
        for k, v in table.items(): self.assertEqual(PAL.preset_for(k), v, k)
        with self.assertRaises(ValueError): PAL.preset_for("nonsense")
        layers = {("rankbar", "member_map"): "porcelain", ("rankbar", "stacked100"): "palm", ("part_whole",): "palm", ("sankey", "rankbar"): "palm",
                  ("line", "change_dots"): "wire", ("small_multiples",): "wire", ("dot_strip", "line"): "porcelain"}
        for ls, v in layers.items(): self.assertEqual(PAL.preset_for(PAL.relation_of(ls)), v, ls)
        self.assertEqual(PAL.name_of({"sections": [{"layer": "line"}]}), "wire")


class Ramp(unittest.TestCase):
    def test_only_the_declared_classes_leave_the_accent_family(self):
        css = "<style>" + PAL.root_css("porcelain") + ":root{--bg:#f7f2eb}</style>"
        pg = CM.ColourPage(f"<html><head>{css}</head><body></body></html>")
        t = PAL.tokens("porcelain")
        for c in (*t["cls"], t["empty"], t["bar"]): self.assertEqual(pg.colour(c, 1.0)[0], "grey", c)   # a declared class: a class of marks
        self.assertEqual(pg.colour(t["accent"], 1.0)[0], "accent")
        self.assertEqual(pg.colour("#2a45a0", 1.0)[0], "accent")   # a blue of the accent's hue that no class declares is still the accent family


class Pages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {}
        for mk, picks in SF.SingleFocus.PAGES:
            composed, h = SF.column_page(mk, picks); cls.pages[mk.__name__] = (composed, h, "porcelain")
        tc = unittest.TestCase()
        for sh in ("q3", "q3_run", "q2_real"):
            r = TPS.page(tc, sh); cls.pages[sh] = (r[1], r[4], "palm")

    def test_each_page_is_drawn_in_its_relation_s_set(self):
        for n, (composed, h, want) in self.pages.items():
            self.assertEqual(PAL.name_of(composed), want, n)
            self.assertIn(f"--accent:{PAL.tokens(want)['accent']}", h, n)

    def test_the_opening_picture_is_asked_in_the_pages_accent_and_the_child_draws_in_it(self):
        import findings as FD
        sys.path.insert(0, os.path.join(HERE, "..", "runtime", "illus_hero"))
        import run_hero as RH
        composed = {"sections": [{"layer": "stacked100", "picture": {"subject": {"look": "etch"}}}], "leaves": {}}
        out = FD.band_names(composed)
        acc = out["sections"][0]["picture"]["subject"]["accent"]
        self.assertEqual(acc, PAL.tokens(PAL.name_of(composed))["accent"])
        self.assertEqual(RH.accent_of({"subject": {"accent": acc}}), acc.lower())
        with self.assertRaises(Exception):
            RH.accent_of({"subject": {"accent": "red"}})   # a name is no colour: refused

    def test_a_label_on_every_mark_colour_of_every_set_reaches_4_5(self):
        import wbkit as WK
        paper, dark = "#f8f6f3", "#1f1e1d"
        for n in PAL.NAMES:
            t = PAL.tokens(n)
            for fill in list(t["parts"]) + [t["accent"]]:
                ink = WK.ink_on(fill) if fill != t["accent"] else PAL.on_accent(fill)
                col = {"var(--bg)": paper, "var(--t-dark)": dark, "#000000": "#000000"}[ink.replace("var(--on-accent,var(--bg))", "var(--bg)")]
                rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
                self.assertGreaterEqual(contrast(rgb(col), rgb(fill)), 4.5, (n, fill, ink))

    def test_every_painted_colour_is_of_the_set_or_structure(self):
        for n, (composed, h, name) in self.pages.items():
            pg = CM.ColourPage(h)
            t = PAL.tokens(name)
            own = {c.lower() for c in [t["accent"], *(t["cls"] or []), *([t["empty"], t["bar"]] if t["cls"] else []), *t["parts"]]}
            if "--accent2" in pg.props and pg.acc2_hue is not None: own.add(PAL.accent2(name).lower())   # (12-04) a two-subject page's second colour: another set's highlight
            for m in pg.marks:
                if m.picture or m.kind in ("ink", "grey"): continue   # the pictures' own look is the page judge's (colour_meaning (d)); ink and grey are structure
                self.assertTrue(m.kind == "accent" or m.hex.lower() in own, (n, m.hex, m.kind))
                if m.kind == "accent2": self.assertEqual(m.hex.lower(), PAL.accent2(name).lower(), n)
                if m.kind == "accent" and m.hex.lower() != t["accent"].lower():   # a tint of the accent (the other bars' highlighted part): same hue
                    self.assertLessEqual(CM.hue_gap(CM.hue_chroma(CM.resolve(m.hex, {}))[0], pg.acc_hue), CM.HUE_TOL, (n, m.hex))

    def test_the_second_colour_is_another_sets_highlight_far_from_the_accent(self):
        # (12-04) accent2: the highlight of the set whose hue stands farthest from this set's (never a second red), with its type variant
        for n in PAL.NAMES:
            a2 = PAL.accent2(n)
            self.assertIn(a2, [PAL.PRESETS[m]["HERO"] for m in PAL.NAMES if m != n])
            gap = CM.hue_gap(CM.hue_chroma(CM.resolve(a2, {}))[0], CM.hue_chroma(CM.resolve(PAL.PRESETS[n]["HERO"], {}))[0])
            self.assertGreater(gap, CM.RIVAL_TOL, n)
            self.assertNotIn("--accent2", PAL.root_css(n))                     # one named object: no second colour declared
            self.assertIn(f"--accent2:{a2}", PAL.root_css(n, two=True))

    def test_text_contrast(self):
        for n, (composed, h, name) in self.pages.items():
            pg = CM.ColourPage(h)
            self.assertTrue(pg.texts, n)
            for node, kind, hx, place in pg.texts:
                c = contrast(tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5)), pg.paper)
                self.assertGreaterEqual(c, 4.5, (n, hx, node.tag, place, round(c, 2)))   # no exemption: small text and display numbers alike

    def test_the_accent_as_type_is_the_text_variant(self):
        for n, (composed, h, name) in self.pages.items():
            self.assertIn(f"--accent-text:{PAL.tokens(name)['accent_text']}", h, n)
            pg = CM.ColourPage(h)
            heads = [hx for node, kind, hx, place in pg.texts if place == "head" and kind == "accent"]
            self.assertTrue(heads, n)   # the headline's number is in the accent family, as its text variant
            self.assertEqual({hx.lower() for hx in heads}, {PAL.tokens(name)["accent_text"].lower()}, n)


    def test_a_text_variant_is_the_accent_and_another_hue_as_text_is_still_refused(self):
        composed, h, name = self.pages["q3"]
        at = PAL.tokens(name)["accent_text"]
        self.assertIn(f"--accent-text:{at}", h)
        self.assertEqual(CM.judge(h, composed)["why"], [])   # the darker amber is the one accent: no second colour, no second meaning
        other = h.replace(f"--accent-text:{at}", "--accent-text:#1f5f2a")   # a green: a different hue as type, no mark uses it, no key explains it
        why = CM.judge(other, composed)["why"]
        self.assertTrue(any(w.startswith("(c) text in #1f5f2a") for w in why), why)


class TextVariants(unittest.TestCase):
    def test_every_preset_s_highlight_as_type_reaches_4_5_on_the_paper_and_its_own_ground(self):
        paper = tuple(int(GEN.PAPER[i:i + 2], 16) for i in (1, 3, 5))
        for n in PAL.NAMES:
            p = PAL.PRESETS[n]
            rgb = lambda x: tuple(int(x[i:i + 2], 16) for i in (1, 3, 5))
            self.assertGreaterEqual(contrast(rgb(p["HERO_TEXT"]), paper), 4.5, n)
            self.assertGreaterEqual(contrast(rgb(p["HERO_TEXT"]), rgb(p["BG"])), 4.5, n)
            h0, h1 = (CM.hue_chroma(rgb(p[k]))[0] for k in ("HERO", "HERO_TEXT"))
            self.assertLessEqual(CM.hue_gap(h0, h1), 3.0, n)   # the same hue: one colour family, not a second colour
            self.assertGreaterEqual(CM.hue_chroma(rgb(p["HERO_TEXT"]))[1], CM.CHROMA_MIN, n)   # still the accent (chroma), not a grey


if __name__ == "__main__":
    unittest.main()
