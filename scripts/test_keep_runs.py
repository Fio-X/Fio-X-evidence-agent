"""Line-break runs (12-07, R1 of works/critic-1201/level7-round3-1207.md): a number with its unit, a rank with its word and the words for percentage
points and simple average stand in one nowrap span in a page's heads and paragraphs (story.keep_runs); text unchanged. The Chrome check of the lines
is scripts/check_wrap_pages.py. Run: python3 -I -B scripts/test_keep_runs.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import story  # noqa: E402

PLAIN = lambda h: re.sub(r"<[^>]+>", "", h)


class KeepRuns(unittest.TestCase):
    def test_runs(self):
        h = '第 <b class="n"><span data-src="fact:a.n">43</span></b> 名是日本，高 <b class="n"><span data-src="fact:b.n">72,532</span> 美元</b>，涨了 <b class="n"><span data-src="fact:c.n">51.4</span></b> 个百分点，是 <b class="n"><span data-src="fact:d.n">2.8</span></b> 倍。'
        k = story.keep_runs(h)
        self.assertEqual(PLAIN(k), PLAIN(h))   # no character changes
        runs = [PLAIN(m) for m in re.findall(r'<span class="nw">(.*?</b>[^<]*)</span>', k)]
        self.assertEqual(runs, ["第 43 名", "72,532 美元", "51.4 个百分点", "2.8 倍"])

    def test_words(self):
        k = story.keep_runs("竖线是这些经济体的简单平均，降了 <b class=\"n\">1</b> 个百分点，差了几个百分点。")
        self.assertEqual(k.count('<span class="nw">简单平均</span>'), 1)
        self.assertEqual(k.count("百分点</span>"), 2)
        self.assertEqual(k.count('<span class="nw"><span class="nw">'), 0)   # no nesting

    def test_date(self):
        k = story.keep_runs('<span data-src="fact:y.t.y">2024</span> 年，大。')
        self.assertIn('<span class="nw"><span data-src="fact:y.t.y">2024</span> 年</span>', k)

    def test_css(self):
        with open(os.path.join(HERE, "..", "runtime", "leaves_py", "story.py"), encoding="utf-8") as fh: css = fh.read()
        self.assertIn(".hh h1,.story h2{text-wrap:balance}", css)


if __name__ == "__main__":
    unittest.main()
