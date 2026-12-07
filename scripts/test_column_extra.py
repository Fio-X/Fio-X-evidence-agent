"""(12-07) A column page of fewer than COLUMN_MIN_SECTIONS takes more of the request's own findings (findings.column_extra) by the data's shape.
Fixtures only: the q1 shape (27 members with points) and the q4 shape (twelve economies, no points) of test_story_findings.
Run: python3 -I -B scripts/test_column_extra.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import story  # noqa: E402
import test_story_findings as TSF  # noqa: E402


def page(mk, extra=True, picks=("rank", "movers", "level")):
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON; old = FN.COLUMN_MIN_SECTIONS
    FN.COLUMN_MIN_SECTIONS = TSF.COLUMN_MIN_SECTIONS_ON if extra else 0
    try:
        req = mk()[0]
        ids = {c["id"] for c in FN.candidates(req)[1]}
        return FN.compose({**req, "picks": [p for p in picks if p in ids]}, scene=False)
    finally: FN.COLUMN_MEMBERS = 10 ** 6; FN.COLUMN_MIN_SECTIONS = old


class ColumnExtra(unittest.TestCase):
    def test_a_short_column_reaches_four_sections_on_two_shapes(self):
        for mk in (TSF.column_q1, TSF.column_q4):
            plain, more = page(mk, extra=False), page(mk)
            self.assertLess(len(plain["sections"]), TSF.COLUMN_MIN_SECTIONS_ON, mk.__name__)
            self.assertGreaterEqual(len(more["sections"]), TSF.COLUMN_MIN_SECTIONS_ON, mk.__name__)
            ids = [s_["id"] for s_ in more["sections"]]
            self.assertEqual(ids[:len(plain["sections"])], [s_["id"] for s_ in plain["sections"]], "the page's own sections stay first, in order")
            self.assertEqual(len(set(ids)), len(ids))
            layers = [s_["layer"] for s_ in more["sections"]]
            self.assertEqual(len(set(layers)), len(layers), "a picture once")
            self.assertTrue(all(l in story.COLUMN_LAYERS for l in layers), layers)
            self.assertEqual(more["arc"]["picks"], ids)

    def test_extras_are_the_requests_own_candidates(self):
        for mk in (TSF.column_q1, TSF.column_q4):
            req = mk()[0]
            cands = {c["id"]: c for c in FN.candidates(req)[1]}
            more = page(mk)
            for s_ in more["sections"]:
                if s_["id"] in FN.COLUMN_EXTRA:
                    self.assertIn(s_["id"], cands)
                    self.assertIn(s_["layer"], more["leaves"])
                    for k, v in cands[s_["id"]]["facts"].items(): self.assertEqual(TSF.ungrouped(more["facts"][k]), TSF.ungrouped(v), k)

    def test_a_page_with_enough_sections_is_unchanged(self):
        old = TSF.COLUMN_MIN_SECTIONS_ON
        try:
            TSF.COLUMN_MIN_SECTIONS_ON = 2
            self.assertEqual([s_["id"] for s_ in page(TSF.column_q1, extra=False)["sections"]], [s_["id"] for s_ in page(TSF.column_q1)["sections"]])
        finally: TSF.COLUMN_MIN_SECTIONS_ON = old

    def test_the_extras_keep_one_colour_one_meaning(self):
        """The page-good colour judgement (colour_meaning) finds nothing of the extras' charts: the lit members of the grid are the page's grey."""
        import colour_meaning as CM
        import test_story_single_focus as TSS
        FN.COLUMN_MIN_SECTIONS = TSF.COLUMN_MIN_SECTIONS_ON
        try:
            for mk, picks in TSS.SingleFocus.PAGES:
                composed, html = TSS.column_page(mk, picks)
                self.assertTrue(any(s_["id"] in FN.COLUMN_EXTRA for s_ in composed["sections"]), mk.__name__)
                why = [w for w in CM.judge(html, composed)["why"] if "tier_map_open" not in w and not w.startswith("(b) 2 accent")]   # tier_map_open: the q1 opening's own (no basemap offline)
                self.assertEqual(why, [], mk.__name__)
        finally: FN.COLUMN_MIN_SECTIONS = 0


if __name__ == "__main__":
    unittest.main()
