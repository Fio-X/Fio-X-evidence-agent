#!/usr/bin/env python3
"""The single column's blank between blocks (12-01, rules-1130 rule 3): its serif words are counted at the font's advances, a head's
margin and an analysis paragraph's collapse as in the browser, and the steps between blocks are few."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "runtime", "leaves_py"))
import story  # noqa: E402
import wbkit as K  # noqa: E402

# rendered at 425 px, 16 px serif (works/rules-1130 pages of 11-30, Chrome at 1440 px): the lines each took
TWO = "最大的化石能源占 77%，其次是可再生能源，占 21%。合计 242,424 千吨油当量中，化石能源为 186,188 千吨油当量。"   # q2 composition: 2
ONE = "美国在 8 个经济体中，2016 年和 2024 年都排第 1 位。"   # q4 rank: 1
FOUR = ("其余各类合计 1,482,267 吉瓦时，是可再生能源一项的 1.1 倍。排第二的化石能源为 777,642 吉瓦时，占 28%。24 个成员中，德国的可再生能源最多，"
        "为 289,417 吉瓦时，占可再生能源合计的 22%。")   # q3 composition: 4
THREE = "最高的美国比简单平均 4.0 高 9.6 吨二氧化碳当量/人，最低的尼日利亚比简单平均低 3.5 吨二氧化碳当量/人。2016 年时，美国在 8 个经济体中排第 1，尼日利亚排第 7。"   # q4 rank: 3


def pc(an, so=""):
    return {"title_u": "简单平均升了", "title_unit": 0.0, "so": so, "so_u": so, "so_unit": 0.0, "an_html": an, "an_u": an}


class SerifCount(unittest.TestCase):
    def test_advances_are_the_fonts(self):
        self.assertAlmostEqual(story.serif_tw("0", 16), 0.469 * 16)
        self.assertAlmostEqual(story.serif_tw(" ", 16), 0.25 * 16)
        self.assertAlmostEqual(story.serif_tw("中", 16), 16)
        self.assertEqual(len(story.SERIF_ADV), 0x7f - 0x20)

    def test_rendered_lines_of_three_shapes(self):
        for text, lines in ((TWO, 2), (ONE, 1), (THREE, 3), (FOUR, 4)):
            self.assertEqual(story.count_lines(text, 16, 425, serif=True), lines, text[:12])

    def test_the_rough_count_is_unchanged(self):
        self.assertEqual(story.count_lines(TWO, 16, 425), 3)
        self.assertEqual(story.count_lines(ONE, 16, 425), 2)

    def test_lay_without_a_measure_is_the_old_lay(self):
        sg = [(TWO, None)]
        self.assertEqual(K.lay(sg, 16, 400), K.lay(sg, 16, 400, measure=None))
        self.assertEqual(K.lay(sg, 16, 400, measure=K.tw), K.lay(sg, 16, 400))


class Margins(unittest.TestCase):
    def test_analysis_right_under_the_head_collapses(self):
        lines = story.count_lines(ONE, story.BODY_PX, 425, serif=True)
        self.assertEqual(story.analysis_height(pc(ONE), 425, serif=True, after_head=True), max(0, story.AN_GAP - story.H2_MB) + lines * story.P_LH)
        self.assertEqual(story.analysis_height(pc(ONE), 425), story.AN_GAP + story.count_lines(ONE, story.BODY_PX, 425) * story.P_LH)

    def test_column_words_count_one_gap_over_the_analysis(self):
        head = story.count_lines("简单平均升了", story.H2_PX, 425, serif=True) * story.H2_LH + story.H2_MB
        self.assertEqual(story.column_words_height(pc(ONE), 425), head + max(0, story.AN_GAP - story.H2_MB) + story.count_lines(ONE, story.BODY_PX, 425, serif=True) * story.P_LH)
        bare = {"title_u": "简单平均升了", "title_unit": 0.0, "so": ""}
        self.assertAlmostEqual(story.column_words_height(bare, 425) - (head - story.H2_MB) + story.COLUMN_GAP, story.COLUMN_GAP)   # a head alone: one step
        so = "简单平均升了 0.1 吨。"
        n_so, n_an = (story.count_lines(t, story.BODY_PX, 425, serif=True) for t in (so, TWO))   # the lines at the body size (the rendered counts above are the 16 px page's)
        self.assertEqual(story.column_words_height(pc(TWO, so), 425), head + n_so * story.P_LH + story.AN_GAP + n_an * story.P_LH)


class Steps(unittest.TestCase):
    def test_near_step_is_one(self):
        self.assertEqual({story.H2_MB, story.AN_GAP, story.COLUMN_GAP}, {24})

    def test_band_caption_to_the_next_head_is_the_note_step(self):
        self.assertEqual(story.BAND_BELOW - story.BAND_CAP_GAP - 21, story.COLUMN_NOTE_GAP)
        self.assertIn("font:400 14px/21px", story.CSS.split(".story .band-cap{", 1)[1].split("}", 1)[0])


if __name__ == "__main__":
    unittest.main()
