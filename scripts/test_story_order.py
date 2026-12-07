"""R14, the column page's section order (12-03): the section that holds the page's lead finding stands first and the section headed by the
members' simple mean (the level, a bare average) stands last, never before a section of a finding. Judged on the composed page of the
column shapes of test_story_findings (q1: every member rose, the ends; q4 and the eight-member shape: two members went opposite ways; the
flat-gap and east shapes), the sections as composed (nothing drawn): the first section's id is the section the took finding names
(arc.findings.found), the level is no section (12-04, findings.on_topic: no finding's thesis is the average), the opening picture stands on the first section, and the order is a permutation of the one the
data's shape gave.
Run: python3 -I -B scripts/test_story_order.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import test_story_findings as TSF  # noqa: E402


class Order(unittest.TestCase):
    SHAPES = (TSF.column_q1, TSF.column_q4, TSF.column_wb8, TSF.column_q1_east, TSF.column_q1_flat_gap)

    def compose(self, mk):
        FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
        try:
            req, _ = mk()
            ids = {c["id"] for c in FN.candidates(req)[1]}
            return FN.compose({**req, "picks": [p for p in ("rank", "movers", "level", "map") if p in ids]})
        finally:
            FN.COLUMN_MEMBERS = 10 ** 6

    def test_the_lead_findings_section_is_first_and_the_average_is_last(self):
        for mk in self.SHAPES:
            c = self.compose(mk)
            ids = [s["id"] for s in c["sections"]]
            read = c["arc"]["findings"]
            took = next(x for x in read["found"] if x["kind"] == read["took"])
            self.assertEqual(ids[0], took["section"], (mk.__name__, ids, took))
            self.assertNotIn("level", ids, (mk.__name__, ids))   # (12-04) the simple average is no section: no thesis is about the average (findings.on_topic)
            self.assertLessEqual({s["id"] for s in c["sections"] if s.get("picture")}, {ids[0]}, mk.__name__)   # the opening picture's words stand on the first section

    def test_the_shapes_cover_both_findings_sections(self):
        firsts = {self.compose(mk)["sections"][0]["id"] for mk in self.SHAPES}
        self.assertEqual(firsts, {"rank", "members"})

    def test_lead_first_keeps_every_section_once(self):
        order = ["level", "map", "rank", "movers", "members"]
        for sec in ("rank", "members", "movers", "level", "nowhere"):
            got = FN.lead_first(order, {"section": sec})
            self.assertEqual(sorted(got), sorted(order))
            self.assertEqual(got[-1], "level")
            self.assertEqual(got[0], sec if sec in order and sec != "level" else "map")


if __name__ == "__main__":
    unittest.main()
