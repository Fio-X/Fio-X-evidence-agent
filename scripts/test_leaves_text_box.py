"""The leaves' own text box (runtime/leaves_py/wbkit.py text_box, Boxes, txt, words) is the first layer's: the same rough width (a char
above U+2E7F one em, any other 0.58 em), 0.9 em over an alphabetic baseline and 0.25 em under it, 0.575 em each way of a middle or
central one, an anchor of start, middle or end; two boxes that share any area overlap and a box past the picture's edge is outside, with
no slack. So a leaf that passes its own check is not refused by the first layer for an overlap or an edge its own rule let through.
The first layer's rule is restated here as numbers (it is not imported): the test pins the leaves' rule to it.
Run: python3 -I -B scripts/test_leaves_text_box.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402


def first_layer_box(x, y, size, anchor, baseline, text):
    """The first layer's box of a one-line text, restated: width by the rough rule, then the anchor, then the baseline's reach."""
    w = sum(size if ord(c) > 0x2E7F else 0.58 * size for c in text)
    x0 = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
    up, down = (0.575, 0.575) if baseline in ("middle", "central") else (0.9, 0.25)
    return (x0, y - size * up, x0 + w, y + size * down)


class TextBox(unittest.TestCase):
    def test_the_box_is_the_first_layers(self):
        for text in ("瑞典", "40.0 及以上", "AB 12", "不足 2.0"):
            for anchor in ("start", "middle", "end"):
                for baseline in ("", "middle", "central", "alphabetic"):
                    want = first_layer_box(100.0, 50.0, 13, anchor, baseline, text)
                    got = K.text_box(100.0, 50.0, 13, K.tw(text, 13), anchor, baseline)
                    for a, b in zip(got, want): self.assertAlmostEqual(a, b, places=9, msg=(text, anchor, baseline))

    def test_txt_and_words_record_that_box(self):
        B = K.Boxes(400, 200)
        K.txt(B, 20, 40, 14, "var(--t-title)", "瑞典", K.tw("瑞典", 14), tag="a")
        K.txt(B, 200, 100, 14, "var(--t-title)", "x", K.tw("x", 14), anchor="middle", tag="b", baseline="middle")
        K.words(B, [{"w": "不足"}], "c", 380, 160, 12, "var(--t-body)", anchor="end")
        got = [b for b, _ in B.b]
        want = [first_layer_box(20, 40, 14, "start", "", "瑞典"), first_layer_box(200, 100, 14, "middle", "middle", "x"),
                first_layer_box(380, 160, 12, "end", "", "不足")]
        for g, w in zip(got, want):
            for a, b in zip(g, w): self.assertAlmostEqual(a, b, places=9)

    def test_a_middle_baseline_is_written_on_the_text(self):
        B = K.Boxes(400, 200)
        self.assertIn('dominant-baseline="middle"', K.txt(B, 200, 100, 14, "var(--t-title)", "x", K.tw("x", 14), baseline="middle"))
        self.assertNotIn("dominant-baseline", K.txt(B, 200, 150, 14, "var(--t-title)", "x", K.tw("x", 14)))

    def test_two_lines_the_old_ascent_let_pass_now_refuse(self):
        """Two 14 px lines whose baselines are 15.2 px apart: under the old 0.8 em ascent their boxes met by none (14 * 1.05 = 14.7); the
        first layer's 0.9 em ascent makes them share 0.9 px, so the leaf refuses as the first layer would."""
        B = K.Boxes(400, 200)
        K.txt(B, 20, 40, 14, "var(--t-title)", "上", 14, tag="upper")
        with self.assertRaises(Refused) as e:
            K.txt(B, 20, 40 + 15.2, 14, "var(--t-title)", "下", 14, tag="lower")
        self.assertIn("overlap", str(e.exception))
        B = K.Boxes(400, 200)
        K.txt(B, 20, 40, 14, "var(--t-title)", "上", 14, tag="upper")
        K.txt(B, 20, 40 + 14 * 1.15 + 0.01, 14, "var(--t-title)", "下", 14, tag="lower")   # a hair apart: no shared area, no overlap

    def test_no_slack_at_an_overlap_or_an_edge(self):
        B = K.Boxes(100, 100)
        B.add(10, 10, 40, 20, "a")
        with self.assertRaises(Refused): B.add(39.7, 10, 60, 20, "b")          # 0.3 px shared: the first layer sees an overlap
        B.add(40, 10, 60, 20, "c")                                              # touching is no overlap
        with self.assertRaises(Refused): B.add(-0.3, 50, 20, 60, "d")          # 0.3 px past the left edge
        with self.assertRaises(Refused): B.add(80, 50, 100.3, 60, "e")         # 0.3 px past the right edge
        B.add(0, 90, 20, 100, "f")                                              # on the edges: inside


if __name__ == "__main__":
    unittest.main()
