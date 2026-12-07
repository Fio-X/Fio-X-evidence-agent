"""Section headings are judgement sentences, and the page has no editor's how-to-read lines (layout plan 12-03, R2 and R11).
On the q1 shape (twenty-seven members, a map) and the q4 shape (twelve economies, no map), drawn by the real page child as test_story_single_focus does:
  - every h2 holds at least one fact reference (data-src="fact:...") or a comparison word (COMPARE), and every number it prints stands in a span that
    names a fact the page declares (the composed facts): a number the page does not hold fails;
  - the forbidden strings (FORBIDDEN: the editor's lines "red marks only...", "each bar is...", "how to read", "figure:" and their kin) occur 0 times in
    the page's text, svg texts included; the legend and basis lines that stay are written as a legend ("bar length = ..."), not as a how-to-read sentence.
The closing band (R13, 12-03): the page's last block is a full-width #1f1d1a band (page ends at it: the page's bottom padding is 0, so the
empty tail is nothing by construction; not measured in Chrome), its sentence 38-40px white serif, every number in it a declared fact
(a span naming a fact of the page), no opinion words (BAND_BANNED), no accent in its css or markup; the source line follows it, 15px grey.
Run: python3 -I -B scripts/test_story_heads.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import test_story_findings as TSF  # noqa: E402
import test_story_single_focus as TSG  # noqa: E402

COMPARE = ("高于", "低于", "倍", "升", "降", "涨", "超过", "之差", "居首", "最多", "最少", "最高", "最低", "高", "低", "多", "少")
BAND_BANNED = ("不能", "应该", "更努力", "可见", "说明了", "不能直接")
FORBIDDEN = ("红色只标", "每根条", "每条带", "如何阅读", "怎么读", "图：", "读图", "两根条都是", "线越长", "条越长", "点在圈左边")
H2 = re.compile(r"<h2\b[^>]*>(.*?)</h2>", re.S)
FACT = re.compile(r'<span data-src="fact:([A-Za-z0-9_]+)(?:\.[a-z.]+)?">([^<]*)</span>')
BARE_IS = re.compile(r"为\s*\d")
TF_COLUMN_MEMBERS_ON = TSF.COLUMN_MEMBERS_ON
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def text_of(markup): return re.sub(r"<[^>]+>", "", re.sub(r"<style.*?</style>|<script.*?</script>", "", markup, flags=re.S | re.I))


class StoryHeads(unittest.TestCase):
    PAGES = TSG.SingleFocus.PAGES

    @classmethod
    def setUpClass(cls):
        cls.pages = {mk.__name__: TSG.column_page(mk, picks) for mk, picks in cls.PAGES}
        # (12-04) a composed column page has no closing band (findings.closing never restates the two ends); the band's format is judged on a page given
        # a closing wording of its own: a year and two ends' values, as the old band said them
        import findings as FN
        end = FN.wording(FN.T("story.end.ends", hi="r_usa", a="USA", b="IDN", lo="r_idn"))
        cls.banded = {"column_q4": TSG.column_page(TSF.column_q4, ["rank", "movers", "level"], end=end)}

    def test_every_h2_names_a_fact_or_compares(self):
        for name, (composed, page) in self.pages.items():
            heads = H2.findall(page)
            self.assertEqual(len(heads), len([s_ for s_ in composed["sections"] if s_.get("title")]), name)   # (12-04) the average is no section: one h2 a titled section
            self.assertGreaterEqual(len(heads), 2, name)
            for h in heads:
                plain = text_of(h)
                self.assertTrue(FACT.search(h), f"{name}: h2 without a fact reference: {plain}")
                self.assertTrue(any(w in plain for w in COMPARE), f"{name}: h2 without a comparison or ranking word: {plain}")

    def test_no_h2_is_the_bare_x_is_n_sentence_and_none_runs_past_28_characters(self):
        for name, (composed, page) in self.pages.items():
            for h in H2.findall(page):
                plain = text_of(h).strip()
                self.assertNotRegex(plain, BARE_IS, f"{name}: a bare 'X is N' h2: {plain}")
                self.assertLessEqual(len(plain), 28, f"{name}: h2 over 28 characters: {plain}")

    def test_the_gap_findings_head_their_rank_section_with_the_gap_s_verb_and_the_catch_up_with_the_riser_s_place(self):
        import test_story_find_neg as NEG
        import findings as FN
        FN.COLUMN_MEMBERS = TF_COLUMN_MEMBERS_ON
        keep = (FN.FINDING_MIN["threshold"], FN.FINDING_MIN["catch_up"])
        try:
            neg = NEG.ThresholdAndFew()
            closing = [(10.0, 20.0)] + [(10.0 + 0.5 * i, 10.5 + 0.5 * i) for i in range(1, 7)] + [(20.0, 22.0)]
            # (12-05) the catch-up's h1 and lead say the chase and its gap: its rank section heads with the riser's place instead (test_catch_page), no gap verb
            cases = [(neg.composed(neg.field(closing)[0]), "catch_up", "排第")]
            FN.FINDING_MIN["threshold"] = FN.FINDING_MIN["catch_up"] = 9.0
            sp = NEG.Spread()
            cases += [(sp.composed(sp.series(2.0, 6.0)), "spread", "扩大"), (sp.composed(sp.series(6.0, 2.0)), "spread", "缩小")]
        finally:
            FN.FINDING_MIN["threshold"], FN.FINDING_MIN["catch_up"] = keep
            FN.COLUMN_MEMBERS = 10 ** 6
        for composed, kind, verb in cases:
            self.assertEqual(composed["arc"]["findings"]["took"], kind)
            title = next(s_ for s_ in composed["sections"] if s_["id"] == "rank")["title"]
            self.assertIn(verb, title); self.assertTrue(re.search(r"\{[a-z_0-9]+\}", title), title)   # the fact the gap is told by
            for key in re.findall(r"\{([a-z_0-9]+)\}", title): self.assertIn(key, composed["facts"])
            self.assertNotRegex(re.sub(r"\{[^}]*\}", "", title), r"\d")

    def test_a_comparison_word_in_a_head_comes_from_the_section_s_own_finding_and_the_head_does_not_say_the_h1_again(self):
        # (12-05, 68: R2) the opposite finding's members head says "one up, one down" (story.sm.head_self); no page whose lead is another kind says it;
        # and that head prints no figure the h1 prints (the h1 says its figures once)
        seen = 0
        for name, (composed, page) in self.pages.items():
            took = composed["arc"]["findings"]["took"]
            h1 = re.search(r"<h1\b[^>]*>(.*?)</h1>", page, re.S)
            nofig = lambda t: set(NUM.findall(re.sub(r"\d{4} 年", "", t)))   # a year is no figure
            nums1 = nofig(text_of(h1[1])) if h1 else set()
            for h in H2.findall(page):
                plain = text_of(h)
                if "一升一降" in plain:
                    seen += 1
                    self.assertEqual(took, "opposite", f"{name}: 'one up one down' under a {took} lead: {plain}")
                    self.assertFalse(nums1 & nofig(plain), f"{name}: the head repeats a figure of the h1: {plain}")
        self.assertGreaterEqual(seen, 1)

    def test_no_number_in_an_h2_that_the_page_does_not_hold(self):
        for name, (composed, page) in self.pages.items():
            for h in H2.findall(page):
                rest = h
                for key, shown in FACT.findall(h):
                    self.assertIn(key, composed["facts"], f"{name}: the h2 prints a fact the page does not declare: {key}")
                    rest = rest.replace(f">{shown}</span>", "></span>", 1)
                self.assertEqual(NUM.findall(text_of(rest)), [], f"{name}: a number outside a fact span in: {text_of(h)}")

    def test_the_editor_s_lines_are_not_on_the_page(self):
        for name, (composed, page) in self.pages.items():
            plain = text_of(page)
            for w in FORBIDDEN: self.assertNotIn(w, plain, f"{name}: {w}")

    def band(self, page):
        m = re.search(r'<div class=close>(.*?)</div></div></body>', page, re.S)
        self.assertTrue(m, "the band is the last block of the page")
        return m[1]

    def test_a_composed_column_page_has_no_closing_band_and_keeps_its_source_line(self):
        for name, (composed, page) in self.pages.items():
            self.assertIsNone(composed["end"], name)
            self.assertNotIn("<div class=close>", page, name)
            self.assertIn("<footer", page, name)

    def test_the_closing_band_is_the_last_block_dark_and_full_width(self):
        for name, (composed, page) in self.banded.items():
            self.band(page)
            css = re.search(r"\.close\{([^}]*)\}", page)[1]
            self.assertIn("background:#1f1d1a", css); self.assertIn("width:100vw", css)
            self.assertIn(".pg:has(>.close){padding-bottom:0}", page)                       # the page ends at the band: no empty tail
            self.assertRegex(page, r"\.close \.end\{[^}]*font:700 (38|39|40)px/[^}]*color:#fff")
            self.assertRegex(page, r"\.close footer\{[^}]*font:400 15px/[^}]*color:#9a958b")
            self.assertEqual(re.findall(r"<[^>]*>", page.split("<div class=close>")[1]).count("</footer>"), 1)

    def test_every_number_in_the_band_is_a_declared_fact_and_no_opinion_word(self):
        for name, (composed, page) in self.banded.items():
            b = self.band(page)
            end = re.search(r"<p class=end>(.*?)</p>", b, re.S)[1]
            rest = end
            for key, shown in FACT.findall(end):
                self.assertIn(key, composed["facts"], f"{name}: the band prints a fact the page does not declare: {key}")
                rest = rest.replace(f">{shown}</span>", "></span>", 1)
            self.assertEqual(NUM.findall(text_of(rest)), [], f"{name}: a number outside a fact span in the band")
            self.assertGreaterEqual(len(FACT.findall(end)), 3, name)                       # a year and the two ends' values
            for w in BAND_BANNED: self.assertNotIn(w, text_of(b), f"{name}: {w}")
            self.assertNotIn("var(--accent", b); self.assertNotIn("accent", b)

    def test_the_old_closing_boilerplate_is_gone(self):
        import wbkit as K
        for k in ("story.end.lagging", "story.end.lagging_level"): self.assertNotIn(k, K.WD.WORDS)
        for name, (composed, page) in self.pages.items(): self.assertNotIn("名次只说明", page)


if __name__ == "__main__":
    unittest.main()
