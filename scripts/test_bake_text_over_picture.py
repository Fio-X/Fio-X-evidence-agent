"""The bake's words-over-a-picture check (runtime/leaves_py/bake.py BLOCK_JS, 12-03, q4's section 3): an html heading or paragraph whose
box crosses a chart's svg box is a layout finding ("page: text over a picture"), which no earlier check reads (qa.js and the line checks
read the texts of one svg, the callouts of one layer). Judged in headless Chrome (the real bake; skipped where there is none):
  - a paragraph drawn over a picture's top is refused by that finding;
  - the same paragraph a step above the picture bakes;
  - the column page's words stand as wide as the layout counts their lines (the page's .col rule stops at 640; the single column is
    story.COLUMN_WORDS = 720, so a head the layout counted a line long wrapped to two and ran down over its picture).
Run: python3 -I -B scripts/test_bake_text_over_picture.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
import bake  # noqa: E402
import story  # noqa: E402
sys.path.insert(0, HERE)
import test_story_single_focus as TSG  # noqa: E402

PAGE = ('<!doctype html><html><head><meta charset="utf-8"><style>body{margin:0}.pg{width:1180px;padding:0 20px}'
        '.sec{position:relative;height:400px}p{position:absolute;left:0;margin:0;font:20px/37px sans-serif}'
        'svg{position:absolute;left:0;top:%dpx}</style></head><body><div class="pg"><section class="sec">'
        '<p style="top:%dpx">The US went from 15.5 in 2016 to 13.6 in 2024, a fall of 1.9.</p>'
        '<svg width="600" height="200" viewBox="0 0 600 200"><rect x="0" y="0" width="600" height="200" fill="#eee"/></svg>'
        '</section></div></body></html>')


@unittest.skipUnless(sys.platform == "darwin" and bake.chrome(), "Chrome on macOS")
class Bake(unittest.TestCase):
    def test_a_paragraph_over_a_picture_is_refused_and_one_above_it_bakes(self):
        over = bake.bake({"html": PAGE % (100, 90), "ready": "", "width": 1440})
        self.assertIn("error", over)
        self.assertIn("text over a picture: The US went from", over["error"])
        clear = bake.bake({"html": PAGE % (160, 90), "ready": "", "width": 1440})
        self.assertNotIn("text over a picture", clear.get("error", ""), clear)

    def test_the_column_pages_bake_with_no_words_over_a_picture_and_do_not_without_the_width_rule(self):
        seen = []
        for mk, picks in TSG.SingleFocus.PAGES:
            _, page = TSG.column_page(mk, picks)
            got = bake.bake({"html": page, "ready": "", "width": 1440})
            self.assertNotIn("error", got, (mk.__name__, got.get("error")))
            broken = bake.bake({"html": re.sub(r"\.story\.column \.col\{max-width:\d+px\}", "", page), "ready": "", "width": 1440})
            if "text over a picture" in broken.get("error", ""):
                seen.append(mk.__name__)
        # (12-05) the column beats drop the grey restating sentence that ran over q4's picture, so q4 has no wide line left to wrap;
        # the check must still see what the 640 px column did on at least one page (q1 keeps a head that wraps)
        self.assertIn("column_q1", seen, seen)

    # q5, 12-03: two stand-in pages were refused by text_contrast ("unmeasured, no colour known under it"): the closing band's 100vw made the
    # page overflow sideways, the horizontal scrollbar took 15 px off the visible height, and a text centred in the strip between that
    # height and innerHeight (the check scrolls only past innerHeight) was hit-tested at no element
    # (12-04) the fixture draws its own classic 15 px scrollbars (a ::-webkit-scrollbar rule), so the counter-example does not depend on this machine's
    # scrollbar setting: with overlay scrollbars (no 15 px taken off) the unclipped page measured everything and the example showed nothing
    BAND = ('<!doctype html><html><head><meta charset="utf-8"><style>::-webkit-scrollbar{width:15px;height:15px}body{margin:0;background:#f7f5f0}.pg{width:1180px;padding:0 20px;margin:0 auto}.t{position:relative;height:1600px}'
            'p{position:absolute;left:0;margin:0;font:18px/25px sans-serif;color:#1f1d1a}%s</style></head><body><div class="pg"><div class="t">%s'
            '</div><div class="close"><div class="end">end</div></div></div></body></html>')

    def test_a_text_in_the_strip_under_the_visible_height_is_measured_with_the_closing_band_and_not_without_its_clip(self):
        import scmp
        paras = "".join('<p style="top:%dpx">A line of text at %d.</p>' % (y, y) for y in range(700, 800, 6))
        ok = bake.bake({"html": self.BAND % (scmp.CLOSE_CSS, paras), "ready": "", "width": 1440})
        self.assertNotIn("error", ok, ok)
        self.assertEqual(ok["type"]["unmeasured"], 0, ok["type"])
        self.assertIn("overflow-x:clip", scmp.CLOSE_CSS)
        unclipped = scmp.CLOSE_CSS.replace("html:has(.close){overflow-x:clip}", "")
        bad = bake.bake({"html": self.BAND % (unclipped, paras), "ready": "", "width": 1440})
        self.assertGreater(bad["type"]["unmeasured"], 0, bad["type"])   # the fixture shows the failure the clip prevents

    def test_the_column_pages_have_no_unmeasured_text_and_no_sideways_overflow(self):
        for mk, picks in TSG.SingleFocus.PAGES:
            _, page = TSG.column_page(mk, picks)
            got = bake.bake({"html": page, "ready": "", "width": 1440})
            self.assertNotIn("error", got, (mk.__name__, got.get("error")))
            self.assertEqual(got["type"]["unmeasured"], 0, (mk.__name__, got["type"]))
            self.assertEqual("overflow-x:clip" in page, "<div class=close>" in page or '<div class="close bare">' in page, mk.__name__)   # (12-04) the clip guards the closing band; (12-05) a page with no closing sentence still has the band, bare (the source footer only)


class Css(unittest.TestCase):
    def test_the_columns_words_are_as_wide_as_the_layout_counts_them(self):
        base = int(re.search(r"\.story \.col\{[^}]*max-width:(\d+)px", story.CSS)[1])
        col = re.search(r"\.story\.column \.col\{max-width:(\d+)px\}", story.CSS)
        self.assertIsNotNone(col)
        self.assertEqual(int(col[1]), story.COLUMN_WORDS)
        self.assertLess(base, story.COLUMN_WORDS)   # the base rule alone would clamp the 720 px the column sets inline


if __name__ == "__main__":
    unittest.main()
