#!/usr/bin/env python3
"""Self-test of the story page's type scale and paragraph spacing (runtime/leaves_py/story.py): what the page draws (its CSS) and what
its layout counts (the heights the size line reports) read the same constants, so a size changed in one place cannot leave the other
behind; and the label tier is one size, 14 px, for every picture the page sets a label size for.
Measured against saved SCMP pages (11-29): heads 18.7-21 px over a 16 px body, labels and notes 14-16 px, 20-30 px between a head and its
words and between two paragraphs, a 26.6-41 em line. The q1 target page (11-30) sets 19 px heads, 20 px under a head, 24 px between two
paragraphs, a 425 px words column and no text under 14 px.
Run: python3 -I -B scripts/test_story_type_scale.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
import findings as FN  # noqa: E402
import story  # noqa: E402

LABEL_LAYERS = ("winners_losers", "pair_bars", "stacked100", "part_whole", "small_multiples", "line", "rankbar", "member_map")


def rule(selector):
    """The declarations of the first CSS rule whose selector list is exactly `selector`."""
    m = re.search(r"(?:^|})" + re.escape(selector) + r"\{([^}]*)\}", story.CSS)
    if not m:
        raise AssertionError(f"no CSS rule {selector}")
    return m.group(1)


class TypeScale(unittest.TestCase):
    def test_head_size_and_margin_are_the_counted_ones(self):
        self.assertEqual(story.H2_PX, 40)
        self.assertAlmostEqual(story.H2_LH, 40 * 1.3)
        d = rule(".story h2")
        self.assertIn(f"margin:0 0 {story.H2_MB}px", d)
        self.assertIn(f"700 {story.H2_PX}px/1.3", d)
        self.assertIn(f"700 {story.H2_PX}px/1.3", rule(".story.column h2"))
        self.assertAlmostEqual(story.H2_UNIT_PX, max(14, story.H2_PX * 0.6))
        self.assertIn("font-size:max(14px,.6em)", story.CSS)

    def test_head_gap_and_paragraph_gap_one_step_24(self):
        # 12-01: the head stands one near step over its words, the same as a paragraph under the first and the words over their picture
        # (rules-1130 rule 3, few blank sizes a page); it was 20 from 11-29
        self.assertEqual(story.H2_MB, 24)
        self.assertEqual(story.AN_GAP, 24)
        self.assertEqual(story.COLUMN_GAP, 24)
        self.assertIn(f"margin-top:{story.AN_GAP}px", rule(".story .col p.an"))

    def test_reading_line_and_legend_are_14_and_counted_so(self):
        self.assertEqual(story.AID_SIZE, 14)
        self.assertAlmostEqual(story.AID_LH, 14 * 1.6)
        self.assertIn(f"400 {story.AID_SIZE}px/1.6", rule(".story .how"))
        self.assertEqual(story.LEGEND_PX, 14)
        self.assertIn(f"400 {story.LEGEND_PX}px/1.6", story.CSS.split(".story .legend{", 1)[1].split("}", 1)[0])
        self.assertIn("400 14px/21px", rule(".opening-cap"))

    def test_one_label_tier(self):
        for layer in LABEL_LAYERS:
            with self.subTest(layer=layer):
                self.assertEqual(story.FIXED[layer]["size"], 14)

    def test_findings_measures_pair_bars_lines_at_the_drawn_size(self):
        self.assertEqual(FN.LINE_SIZE, story.FIXED["pair_bars"]["size"])

    def test_words_column_is_720_and_drawn_so(self):
        self.assertEqual(story.COLUMN_WORDS, 720)
        self.assertIn(f".dek{{max-width:{story.COLUMN_WORDS}px", story.CSS)
        self.assertIn(f".story.column ~ .unanswered{{max-width:{story.COLUMN_WORDS}px", story.CSS)

    def test_source_line_is_14(self):
        import scmp
        self.assertEqual(scmp.SOURCE_PX, 14)
        self.assertIn("font:400 14px/20px", scmp.SOURCE_CSS)

    def test_a_two_line_head_is_counted_at_the_head_size(self):
        pc = {"kicker": None, "title_u": "最高的瑞典比最低的比利时高 50.5 个百分点，差距十年里拉大了三成", "title_unit": 0.0,
              "text_u": "", "so": "", "so_u": "", "so_unit": 0.0}
        w = 520
        lines = story.count_lines(pc["title_u"], story.H2_PX, w)
        self.assertGreaterEqual(lines, 1)
        self.assertAlmostEqual(story.col_height(pc, w, {}, False), lines * story.H2_LH + story.H2_MB)


if __name__ == "__main__":
    unittest.main(verbosity=1)
