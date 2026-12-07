"""A composition page leaves out the members whose parts are missing or do not add to their total, and says so in one line under the bars
(layout plan 12-03 R2b): the members' names from the page's name table (no number), then the reason. The line names every dropped member
and no other; with none dropped there is no such line.
Run: python3 -I -B scripts/test_parts_dropped_line.py"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import parts_story as PS  # noqa: E402
import test_parts_story as TP  # noqa: E402

REASON = "未画：分项数据缺或加不到合计"


def dropped_lines(composed):
    """The names of every line of the bars that says the reason: [set of codes] one per such line."""
    out = []
    for line in composed["leaves"]["stacked100"].get("lines") or []:
        if REASON in "".join(x.get("w", "") for x in line if isinstance(x, dict)):
            out.append({x["name"] for x in line if isinstance(x, dict) and "name" in x})
    return out


class DroppedLine(unittest.TestCase):
    def compose(self, req): return FN.compose({**req, "picks": ["level", "places"]})

    def test_the_reason_is_in_the_word_table(self):
        self.assertIn(REASON, FN.WD.WORDS["story.parts.dropped"])

    def test_one_broken_member_is_named(self):
        req, _ = TP.q3()
        self.assertEqual(PS.Req(req, FN).dropped, ["HR"])
        self.assertEqual(dropped_lines(self.compose(req)), [{"HR"}])

    def test_members_with_no_parts_rows_and_with_parts_short_of_the_total_are_all_named_and_no_other(self):
        req, _ = TP.q3()
        gone = {"AT", "EL"}   # no parts rows at all (the total row stays), as LU and MT have none
        rows = [r for r in req["rows"] if not (r["dims"].get("geo") in gone and r["dims"].get("siec") != "TOTAL")]
        req = {**req, "rows": rows}
        want = set(PS.Req(req, FN).dropped)
        self.assertEqual(want, {"HR", "AT", "EL"})
        got = dropped_lines(self.compose(req))
        self.assertEqual(got, [want])   # one line, every dropped name, none other
        line = next(l for l in self.compose(req)["leaves"]["stacked100"]["lines"] if REASON in json.dumps(l, ensure_ascii=False))
        self.assertFalse([x for x in line if isinstance(x, dict) and "src" in x])   # no number in it

    def test_nothing_dropped_no_line(self):
        for mk in (TP.three, TP.six):
            req, _ = mk()
            self.assertEqual(PS.Req(req, FN).dropped, [])
            self.assertEqual(dropped_lines(self.compose(req)), [], mk.__name__)


if __name__ == "__main__":
    unittest.main()
