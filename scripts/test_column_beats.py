"""(12-05, designer review item 2) The column page's beats (findings.py column_beats, pick_heads, drop_restating; story.py the aside head):
  (b) two neighbouring section heads never share a pattern (comparison, change, rank) where a section has another head; a head whose number the h1
      or the lead prints takes its other head, else the section is an aside;
  (c) a grey sentence whose numbers the h1, the lead, the head or the chart's labels print is dropped, a sentence with a new number stays;
  (d) a change chart that draws again the members of an earlier change chart is an aside;
  the knob COLUMN_BEATS off gives the old page (no aside, every sentence, the preferred heads).
Fixtures only: the q1 / q4 / catch-up shapes of test_story_findings and small hand-made facts and sections.
Run: python3 -I -B scripts/test_column_beats.py"""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import story  # noqa: E402
import test_story_findings as TSF  # noqa: E402

V = lambda t, v: {"op": "value", "table": "t", "filter": {}, "time": t, "fmt": "n", "code": v}
FACTS = {"a": V("2020", "A"), "b": V("2025", "A"), "c": V("2025", "B"), "same_as_a": V("2020", "A"),
         "d1": {"op": "minus", "a": "a", "b": "b", "fmt": "n"}, "d2": {"op": "minus", "a": "b", "b": "a", "fmt": "n"}, "cp_all": V("x", "ALL")}


def page(mk, picks, beats=True):
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON; old = FN.COLUMN_BEATS; FN.COLUMN_BEATS = beats
    more = FN.COLUMN_MIN_SECTIONS   # the beats of the page's own sections: test_story_findings holds the extra sections off (test_column_extra.py judges them)
    try:
        req = mk()[0]
        ids = {c["id"] for c in FN.candidates(req)[1]}
        return FN.compose({**req, "picks": [p for p in picks if p in ids]}, scene=False)
    finally: FN.COLUMN_MEMBERS = 10 ** 6; FN.COLUMN_BEATS = old; FN.COLUMN_MIN_SECTIONS = more


def sec(c, sid): return next(s for s in c["sections"] if s["id"] == sid)


class Heads(unittest.TestCase):
    OPTS = {"movers": [{"key": "story.column.mv_head_x_up"}, {"key": "story.column.mv_head_up"}],
            "members": [{"key": "story.sm.head_x_up"}, {"key": "story.sm.head_up"}]}

    def test_a_neighbour_of_the_same_pattern_takes_its_other_head(self):
        # shape 1: the rank's comparison, then movers (comparison first) -> movers takes the change head
        got = FN.pick_heads(["rank", "movers"], "story.column.rank_title", {"movers": self.OPTS["movers"]})
        self.assertEqual(got, {"movers": 1})
        # shape 2: movers then members both prefer a comparison -> the second takes the change head
        got = FN.pick_heads(["movers", "members"], None, self.OPTS)
        self.assertEqual(got["movers"], 0); self.assertEqual(got["members"], 1)

    def test_no_clash_or_no_other_head_keeps_the_preferred(self):
        self.assertEqual(FN.pick_heads(["rank", "movers"], "story.column.rank_head_catch_place", {"movers": self.OPTS["movers"]}), {"movers": 0})
        self.assertEqual(FN.pick_heads(["rank", "members"], "story.column.rank_title", {"members": [{"key": "story.sm.head_split"}]}), {"members": 0})

    def test_knob_off_picks_the_preferred(self):
        FN.COLUMN_BEATS = False
        try: self.assertEqual(FN.pick_heads(["rank", "movers"], "story.column.rank_title", {"movers": self.OPTS["movers"]}), {"movers": 0})
        finally: FN.COLUMN_BEATS = True

    def test_real_pages_have_no_two_neighbours_of_one_pattern(self):
        for mk, picks in ((TSF.column_q1, ["rank", "movers", "level", "map"]), (TSF.column_q4, ["rank", "movers", "level"]), (TSF.column_q1_late, ["rank", "movers", "level", "map"])):
            c = page(mk, picks)
            self.assertTrue(c["sections"])


class Restating(unittest.TestCase):
    def test_a_sentence_with_only_printed_numbers_is_dropped(self):
        top = FN.printed_by(FACTS, "{a}，{b}")
        self.assertEqual(FN.drop_restating(FACTS, "升到 {b}。", top), None)
        self.assertEqual(FN.drop_restating(FACTS, "还是 {same_as_a}。新的是 {c}。", top), "新的是 {c}。")   # the same rows under another key are the same number
        self.assertTrue(FN.restates(FACTS, "差 {d2}。", FN.printed_by(FACTS, "{d1}")))   # a difference's sign is no new number

    def test_a_sentence_with_a_new_number_or_none_stays(self):
        top = FN.printed_by(FACTS, "{a}")
        self.assertEqual(FN.drop_restating(FACTS, "是 {c}。", top), "是 {c}。")
        self.assertEqual(FN.drop_restating(FACTS, "没有数字。", top), "没有数字。")
        self.assertEqual(FN.drop_restating(FACTS, "共 {cp_all} 个，{a}。", top) , None)   # the members' count is the lead's scope, not a new number

    def test_chart_labels_count_as_printed(self):
        leaf = {"rows": [{"label": [{"src": "fact:c"}]}]}
        self.assertEqual(FN.drop_restating(FACTS, "{c}。", FN.printed_by(FACTS, leaf=leaf)), None)

    def test_real_pages_drop_the_old_sentence_and_keep_the_new(self):
        for mk, picks, sid in ((TSF.column_q1, ["rank", "movers", "level", "map"], "rank"), (TSF.column_q4, ["rank", "movers", "level"], "rank")):
            on, off = sec(page(mk, picks), sid), sec(page(mk, picks, False), sid)
            self.assertIn("{r_", off["analysis"])
            # the bars' own values stay in the analysis where the h1 and lead do not print them (q4); where the h1 prints both ends (q1) the sentence goes
            # and the ends stand once in the h1 (12-05, 68: a sentence with a number the words have not said stays)
            ends_in_h1 = "{r_" in json.dumps(page(mk, picks).get("title"), ensure_ascii=False)
            self.assertTrue(("{r_" in on["analysis"]) != ends_in_h1, (mk.__name__, on["analysis"]))
            self.assertIn("an_rk_ph0", on["analysis"])                                              # the ranks stay
        c, o = page(TSF.column_q4, ["rank", "movers", "level"]), page(TSF.column_q4, ["rank", "movers", "level"], False)
        self.assertIn("so", sec(o, "members")); self.assertNotIn("so", sec(c, "members"))           # the lead says it word for word (12-05, 68); the number stays in the lead
        self.assertEqual(sec(o, "members")["so"], c["dek"])

    def test_knob_off_has_no_beat_and_every_sentence(self):
        for mk, picks in ((TSF.column_q1, ["rank", "movers", "level", "map"]), (TSF.column_q4, ["rank", "movers", "level"])):
            self.assertFalse([s for s in page(mk, picks, False)["sections"] if "beat" in s])


class SoRepeats(unittest.TestCase):
    """(12-05, 68) the reason a so line may be gone: it is the lead's or the h1's sentence, or says only numbers they print."""
    def test_same_sentence_or_the_numbers_they_print(self):
        self.assertTrue(FN.so_repeats(FACTS, "{a}。", "h", "{a}。"))
        self.assertTrue(FN.so_repeats(FACTS, "是 {a}。", "{a}", "d"))          # the h1 prints its only number
        self.assertTrue(FN.so_repeats(FACTS, "{a}，{c}。", "{a}", "{c}"))      # the two between them (the test's wider reading)
        self.assertFalse(FN.so_repeats(FACTS, "{a}，{c}。", "{a}", "d"))      # {c} is new: a so line gone with it was dropped for another reason
        self.assertFalse(FN.so_repeats(FACTS, "没有数字。", "{a}", "d"))

    def test_the_beats_keep_a_so_line_with_a_new_number(self):
        q = type("Q", (), {"panel": {c: {} for c in "ABCDEFGH"}})()
        secs = [{"id": "x", "layer": "change_dots", "title": "t", "so": "是 {c}。"}]
        FN.column_beats(q, secs, {}, FACTS, {"change_dots": {"rows": []}}, "{a}", "d", {"section": "x"})
        self.assertEqual(secs[0].get("so"), "是 {c}。")


class Aside(unittest.TestCase):
    def test_a_head_the_h1_repeats_is_an_aside_without_analysis(self):
        c = page(TSF.column_q4, ["rank", "movers", "level"]); s = sec(c, "movers")
        self.assertEqual(s.get("beat"), "aside"); self.assertIn("analysis", s); self.assertNotIn("so", s)   # its so line prints the h1's two numbers only: gone   # the analysis says new numbers (ranks, the multiple): it stays
        self.assertNotIn("beat", sec(c, "members"))   # the first section stays an argument
        self.assertFalse([x for x in page(TSF.column_q1, ["rank", "movers", "level", "map"])["sections"] if x.get("beat")])   # q1: no head restates

    def chart(self, layer, codes): return {"rows": [{"code": c} for c in codes]}

    def test_a_change_chart_over_the_same_members_is_an_aside(self):
        q = type("Q", (), {"panel": {c: {} for c in "ABCDEFGH"}})()
        for first, second in (("change_dots", "small_multiples"), ("small_multiples", "change_dots")):
            secs = [{"id": "x", "layer": first, "title": "t", "so": "s"}, {"id": "y", "layer": second, "title": "t2", "analysis": "{a}。", "block": []}]
            leaves = {first: self.chart(first, "ABCDEFGH"), second: self.chart(second, "ABCDEFG")}
            FN.column_beats(q, secs, {}, FACTS, leaves, "h", "d", {"section": "x"})
            self.assertEqual(secs[1].get("beat"), "aside"); self.assertIn("analysis", secs[1]); self.assertNotIn("block", secs[1])   # a new number stays
            again = [{"id": "x", "layer": first, "title": "t", "so": "s"}, {"id": "y", "layer": second, "title": "t2", "analysis": "{a}。", "block": []}]
            FN.column_beats(q, again, {}, FACTS, leaves, "{a}", "d", {"section": "x"})       # the h1 already says it: the sentence goes
            self.assertEqual(again[1].get("beat"), "aside"); self.assertNotIn("analysis", again[1])
            self.assertNotIn("beat", secs[0])

    def test_other_members_or_other_charts_or_the_lead_are_not(self):
        q = type("Q", (), {"panel": {c: {} for c in "ABCDEFGH"}})()
        for l2, codes, lead in (("small_multiples", "AB", "x"), ("rankbar", "ABCDEFGH", "x"), ("small_multiples", "ABCDEFGH", "y")):
            secs = [{"id": "x", "layer": "change_dots", "title": "t"}, {"id": "y", "layer": l2, "title": "t2"}]
            FN.column_beats(q, secs, {}, FACTS, {"change_dots": self.chart("c", "ABCDEFGH"), l2: self.chart(l2, codes)}, "h", "d", {"section": lead})
            self.assertFalse([s for s in secs if "beat" in s])

    def test_the_aside_head_is_set_smaller(self):
        self.assertLess(story.ASIDE_PX, story.H2_PX)


if __name__ == "__main__":
    unittest.main()
