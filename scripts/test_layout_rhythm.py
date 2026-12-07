"""Layout rhythm (12-05, user via 68; works/layout-1205/PLAN.md item 2; LAYOUT-SPEC R8): one break out of the words' column a page. Program judgements on the composed page and story.plan, no Chrome.
  - story.BREAKOUT_MAX 1: of the sections that stand the content box wide only the page's lead does, every other chart is COLUMN_WORDS (the text column's own width, so its edges are the text's); 0 gives the 12-04 widths back;
Run: python3 -I -B scripts/test_layout_rhythm.py"""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import story  # noqa: E402
import test_story_findings as TF  # noqa: E402


def composed(mk, picks):
    FN.COLUMN_MEMBERS = TF.COLUMN_MEMBERS_ON
    try:
        req = mk(); req = req[0] if isinstance(req, tuple) else req
        return FN.compose({**req, "picks": picks})
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6


def plan_with_second_open(c):
    """The widths story.plan gives the composed page's sections where its second section's leaf is the nested circles (a COLUMN_OPEN layer)."""
    spec = {"sections": copy.deepcopy(c["sections"]), "hero": {"data": {}, "leaves": copy.deepcopy(c["leaves"]), "style": dict(c.get("style", {}))}, "facts": c["facts"]}
    old = spec["sections"][1]["layer"]; spec["sections"][1]["layer"] = "nested_circles"; spec["hero"]["leaves"]["nested_circles"] = spec["hero"]["leaves"].pop(old)
    return story.plan(spec)[0]


class OneBreakout(unittest.TestCase):
    PAGES = ((TF.column_q4, ["members", "rank", "movers"]), (TF.column_q1, ["rank", "movers"]))

    def test_only_the_lead_stands_the_content_box_wide_and_the_rest_are_the_text_column_wide_or_the_dots_just_wider(self):
        for mk, picks in self.PAGES:
            with self.subTest(page=mk.__name__):
                c = composed(mk, picks)
                w = plan_with_second_open(c)
                self.assertEqual([i for i, v in w.items() if v == story.COLUMN_OPEN], [0], w)
                for i, v in w.items():
                    if not i: continue
                    self.assertTrue(story.COLUMN_WORDS <= v <= story.COLUMN_LOOK, w)   # the grid: never narrower than the text's column (the bars too)
                    if v != story.COLUMN_WORDS and i != 1: self.assertIn(c["sections"][i]["layer"], ("change_dots", "rank_steps"), w)   # wider only where the leaf refuses the column (section 1 is the fixture's faked nested-circles layer over a rank's data: it refuses, and is held at COLUMN_LOOK)

    def relabelled(self, mk, picks, first=None, setpiece_at=None):
        """The composed page's plan with the section `first`'s leaf renamed (its data kept) and the section `setpiece_at` marked as the set-piece sankey."""
        c = composed(mk, picks)
        spec = {"sections": copy.deepcopy(c["sections"]), "hero": {"data": {}, "leaves": copy.deepcopy(c["leaves"]), "style": dict(c.get("style", {}))}, "facts": c["facts"]}
        if first:
            old = spec["sections"][0]["layer"]; spec["sections"][0]["layer"] = first; spec["hero"]["leaves"][first] = spec["hero"]["leaves"].pop(old)
        if setpiece_at is not None:
            old = spec["sections"][setpiece_at]["layer"]; spec["sections"][setpiece_at].update(layer="sankey", setpiece=True); spec["hero"]["leaves"]["sankey"] = spec["hero"]["leaves"].pop(old)
        return story.plan(spec)[0]

    def test_the_lead_is_the_first_titled_section_whatever_its_leaf(self):
        # (12-05, 68) q6's first section is the stepped ranks (no LEAD_LAYERS leaf): it breaks out, the bar chart under it does not
        w = self.relabelled(TF.column_q4, ["members", "rank", "movers"], first="rank_steps")
        self.assertEqual([i for i, v in w.items() if v == story.COLUMN_OPEN], [0], w)
        self.assertTrue(all(v <= story.COLUMN_LOOK for i, v in w.items() if i), w)

    def test_a_set_piece_that_is_not_first_is_the_lead(self):
        # q2's sankey follows the whole: the set-piece is the page's large graphic, so it is the one break out and the section before it is held like any other chart
        w = self.relabelled(TF.column_q4, ["members", "rank", "movers"], setpiece_at=1)
        self.assertEqual([i for i, v in w.items() if v == story.COLUMN_OPEN], [1], w)
        self.assertTrue(story.COLUMN_WORDS <= w[0] <= story.COLUMN_LOOK, w)

    def test_the_lead_alone_stands_on_a_full_bleed_neutral_band(self):
        # (12-05, 68) one tinted band behind the lead chart: full bleed (100vw), a warm grey with no hue (no second accent), none behind the other charts
        import re, test_story_single_focus as TSG
        for mk, picks in TSG.SingleFocus.PAGES:
            with self.subTest(page=mk.__name__):
                composed_, page = TSG.column_page(mk, picks)
                self.assertEqual(len(re.findall(r'<div class="tint"', page)), 1)
                self.assertIn("width:100vw", re.search(r"\.tint\{[^}]*\}", page)[0])
                r, g, b = (int(story.TINT_FILL[i:i + 2], 16) for i in (1, 3, 5))
                self.assertLessEqual(max(r, g, b) - min(r, g, b), 12)   # warm grey, no hue
                self.assertGreaterEqual(min(r, g, b), 0xe0)             # light: the ink and the marks keep their contrast

    def test_every_text_colour_on_the_band_reads_at_4_5_to_1(self):
        """(12-06, q3's real path) the accent's type variant is 4.5:1 on the paper but 4.46:1 (palm) and 4.38:1 (wire) on the band, and the page's
        contrast check refused q3's composition page (its stacked100's highlighted part name in --accent-text over the band). The band's figure now
        sets --accent-text (and --accent2-text) darkened in hue to 4.5:1 on TINT_FILL; checked for the three colour sets, one colour and two, and on
        the composed pages: the colours the band's style sets, resolved, each read at 4.5:1 or more on the band."""
        import re, palette as PAL, test_story_single_focus as TSG
        seen = set()
        for layer in ("stacked100", "rankbar", "line"):   # a composition, a ranking and a focus page: the palm, porcelain and wire sets
            spec = {"sections": [{"id": "s", "layer": layer}]}
            name = PAL.name_of(spec); seen.add(name)
            got = dict(re.findall(r"--([a-z0-9-]+):(#[0-9a-fA-F]{6})", "--t-sec:" + story.TINT_SEC + story.tint_type(spec)))
            self.assertIn("accent-text", got, name)
            for k, v in got.items(): self.assertGreaterEqual(PAL.contrast(v, story.TINT_FILL), 4.5, (name, k, v))
            a2 = PAL.PRESETS[PAL.accent2_set(name)]["HERO_TEXT"]   # the second object's type colour, where a page draws two
            self.assertGreaterEqual(PAL.contrast(PAL.text_on(a2, story.TINT_FILL), story.TINT_FILL), 4.5, (name, a2))
        self.assertEqual(seen, set(PAL.NAMES))
        self.assertEqual(PAL.text_on("#081f5c", story.TINT_FILL), "#081f5c")          # a colour that reads already is kept
        self.assertLess(PAL.contrast("#88670f", story.TINT_FILL), 4.5)                 # the palm set's type colour falls short on the band ...
        self.assertGreaterEqual(PAL.contrast(PAL.text_on("#88670f", story.TINT_FILL), story.TINT_FILL), 4.5)   # ... and its band variant does not
        for mk, picks in TSG.SingleFocus.PAGES:
            with self.subTest(page=mk.__name__):
                _, page = TSG.column_page(mk, picks)
                band = re.search(r'<style>\.story \.fig\[data-module-id="[^"]+"\]\{([^}]*)\}</style>', page)[1]
                vals = dict(re.findall(r"--([a-z0-9-]+):(#[0-9a-fA-F]{6})", band))
                self.assertIn("accent-text", vals)
                for k, v in vals.items(): self.assertGreaterEqual(PAL.contrast(v, story.TINT_FILL), 4.5, (k, v))

    def test_off_gives_the_12_04_widths_back(self):
        for mk, picks in self.PAGES:
            with self.subTest(page=mk.__name__):
                story.BREAKOUT_MAX = 0
                try: w = plan_with_second_open(composed(mk, picks))
                finally: story.BREAKOUT_MAX = 1
                self.assertEqual(sum(1 for v in w.values() if v == story.COLUMN_OPEN), 2, w)

    def test_the_dots_take_the_narrowest_width_their_frame_accepts(self):
        c = composed(TF.column_q1, ["rank", "movers"])
        spec = {"sections": c["sections"], "hero": {"data": {}, "leaves": c["leaves"], "style": dict(c.get("style", {}))}, "facts": c["facts"]}
        w = story.plan(spec)[0]
        self.assertEqual(w[0], story.COLUMN_OPEN)
        self.assertTrue(story.COLUMN_WORDS <= w[1] <= story.COLUMN_LOOK, w)
        if w[1] > story.COLUMN_WORDS:   # the step below was refused by the leaf's own frame
            import change_dots, facts
            st = {**c.get("style", {}), "change_dots": {"width": w[1] - 20}}
            for node, kv in story.FIXED.items(): st[node] = {**st.get(node, {}), **kv}
            st["change_dots"] = {**st.get("change_dots", {}), "width": w[1] - 20}
            try: fr = change_dots.Frame({"data": c["leaves"]["change_dots"], "style": st})
            except facts.Refused: return
            self.assertLess(len(fr.marked), sum(1 for n in fr.notes if n.get("change")))   # taken, but a note's marked head was dropped

    def test_a_picture_between_the_column_and_the_look_width_stands_at_the_text_columns_left_edge(self):
        left = (story.PAGE_W - story.COLUMN_WORDS) / 2
        for fw in (story.COLUMN_WORDS, 760, story.COLUMN_LOOK): self.assertEqual(story.picture_x(fw), left, fw)
        for fw in (story.COLUMN_OPEN, 1000): self.assertEqual(story.picture_x(fw), round((story.PAGE_W - fw) / 2, 1), fw)   # the lead and a set-piece stay centred
        story.BREAKOUT_MAX = 0
        try: self.assertEqual(story.picture_x(840), round((story.PAGE_W - 840) / 2, 1))
        finally: story.BREAKOUT_MAX = 1


if __name__ == "__main__":
    unittest.main()
