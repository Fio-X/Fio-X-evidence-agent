"""The page's closing line (12-05, works closing-1205): a finding the page measured and did not print, of another kind than the headline's, at or
over CLOSING_LINE_FACTOR times its FINDING_MIN line, its section not on the page, never the two ends; its words the kind's own (story.end.<kind>),
its numbers the finding's declared facts; refused where it names the highest and the lowest, speaks of the simple average or says a printed line
again; none: no closing line (the band holds the source alone).
Run: python3 -I scripts/test_closing.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import parts_story as PS  # noqa: E402
import test_story_findings as TSF  # noqa: E402
import test_parts_story as TPS  # noqa: E402

W = FN.WD.WORDS


def plain(key):
    """A word's text with its slots taken out (what every sentence made from it holds)."""
    return [x for x in re.split(r"\{[^}]*\}", W.raw(key)) if x.strip()]


def holds(text, key):
    return all(x in text for x in plain(key))


def catch_up_request(lead=(50, 52), riser=(20, 38)):
    """Eight members, 2015-2024 (test-only values, not data): the leader L1 from 50 to 52, the riser R1 from 20 to 38 (the gap 30 to 14, closing
    16/9 a year: it reaches L1's value of the last end eight years on, 2032); six others flat at 5-10."""
    t, fixed = "tbl", {"unit": "PC"}
    codes = {"L1": lead, "R1": riser, "C1": (10, 10.2), "C2": (9, 9.1), "C3": (8, 8.3), "C4": (7, 7.1), "C5": (6, 6.2), "C6": (5, 5.1)}
    rows = [TSF.row(t, fixed, "geo", c, y, a + (b - a) * (y - 2015) / 9) for c, (a, b) in codes.items() for y in range(2015, 2025)]
    return {"rows": rows, "main": {"table": t, "by": "geo", "filter": fixed, "members": list(codes)}, "fmts": TSF.FMTS, "fmt_defs": TSF.FMT_DEFS,
            "words": {"measure": "k", "unit": "u"}}


class ColumnBase(unittest.TestCase):
    def setUp(self):
        self.keep = FN.COLUMN_MEMBERS
        FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON   # the shipped value (the findings tests set it high on import)

    def tearDown(self):
        FN.COLUMN_MEMBERS = self.keep

    def found(self, req):
        q, cands, _ = FN.candidates(req)
        by_id = {c["id"]: c for c in cands}
        order = FN.column_order(q, by_id)
        self.assertTrue(order)
        return q, FN.page_findings(q, by_id, order)


class Column(ColumnBase):
    def test_a_column_catch_up_ends_on_the_year_the_riser_reaches_the_leader(self):
        # positive (column): the catch-up finding's sentence, its year a reach_year of the two ends' paces that layer 1 works out again
        q, found = self.found(catch_up_request())
        cu = next(x for x in found if x["kind"] == "catch_up")
        lead = {"kind": "ends", "section": "rank"}
        opts = FN.closing_options(found, lead, ["members", "movers"])   # a page whose rank section does not print the catch-up
        self.assertEqual(opts[0]["kind"], "catch_up")
        text, add = FN.closing_pick({"facts": {}, "sections": [], "title": "t", "dek": "d"}, opts)
        self.assertTrue(holds(text, "story.end.catch_up"), text)
        self.assertEqual(add["cu_when"]["op"], "reach_year")
        got = TSF.compute(FN.fact_closure(add, ["cu_when"]), q.rows, list(q.panel))
        self.assertEqual(got["cu_when"]["v"], 2032)
        self.assertEqual({"cu_l0", "cu_l1", "cu_when"}, FN.printed_keys(text))
        # every column finding but the opposite movers belongs to the rank section, which every column page holds: on the page itself it is no
        # closing (rule 3, the section is written), so the composed page has none
        c = FN.compose({**catch_up_request(), "picks": ["rank", "movers"]}, scene=False)
        self.assertIn("rank", [s_["id"] for s_ in c["sections"]])
        self.assertIsNone(c["end"])

    def test_a_riser_that_never_reaches_the_leader_before_2100_is_no_closing(self):
        req = catch_up_request(lead=(50, 50.1), riser=(20, 20.5))   # the gap closes by 0.4 in nine years: 2100 is passed first
        _, found = self.found(req)
        self.assertFalse([x for x in found if x["kind"] == "catch_up" and x.get("end")])

    def test_only_the_ends_or_the_headline_kind_give_no_closing(self):
        # negative 1: a page whose other candidates are the two ends or the headline's own kind (q4's shape: the opposite movers lead) ends on nothing
        req, _ = TSF.column_q4()
        q, found = self.found(req)
        c = FN.compose({**req, "picks": ["rank", "members"]}, scene=False)
        took = c["arc"]["findings"]["took"]
        rest = [x for x in found if x["kind"] not in ("ends", took)]
        self.assertFalse([x for x in rest if x["strength"] >= FN.FINDING_MIN.get(x["kind"], 9) and x.get("end")], rest)
        self.assertIsNone(c["end"])
        ends = [{"kind": "ends", "strength": 0.0, "section": "rank", "end": {"words": FN.T("story.end.ends", hi="b_hi", a="SE", b="BE", lo="b_lo")}},
                {"kind": "opposite", "strength": 0.5, "section": "members", "end": {"words": FN.T("story.end.opposite", y0="a", hi="SE", lo="BE", dhi="b", dlo="c")}}]
        self.assertEqual(FN.closing_options(ends, {"kind": "opposite"}, []), [])


class Composition(unittest.TestCase):
    def test_the_many_member_page_ends_on_the_pooled_share_line_only(self):
        # (round 2) a composition page's closing is the pooled-share line alone: q3's real rows of 2024, as the on-topic rule leaves the page
        req, composed, facts, bodies, html, h = TPS.page(self, "q3_run", on_topic=True)
        self.assertTrue(holds(composed["end"], "story.parts.end"), composed["end"])
        self.assertIn("<p class=end>", html)

    def test_a_finding_over_the_years_never_closes_a_composition_page(self):
        # negative: the three_years shape's dominant mover (its change about the pooled change's size, over its line, its movers section off the page)
        # does not enter the closing: no "N times the pooled change" sentence, the pooled-share line stands
        req, _ = TPS.three_years()
        c = FN.compose({**req, "picks": [x["id"] for x in FN.candidates(req)[1]][:4]})
        dom = [x for x in c["arc"]["findings"]["found"] if x["kind"] == "dominant"]
        self.assertTrue(dom and dom[0]["strength"] >= FN.FINDING_MIN["dominant"], dom)
        self.assertNotIn("movers", [s_["id"] for s_ in c["sections"]])
        self.assertTrue(holds(c["end"], "story.parts.end"), c["end"])
        self.assertNotIn("pf_dom", FN.printed_keys(c["end"]))
        self.assertFalse([k for k in W if re.match(r"story\.end\.(dominant|concentration|category_conc)", k)])

    def test_a_section_on_the_page_is_not_said_again_as_the_closing(self):
        # negative 2: with every section kept, an option of a section on the page is no closing (closing_options), and a page with no option ends on nothing
        req, composed, facts, bodies, html, h = TPS.page(self, "q3_run")
        self.assertIn("kinds", [s_["id"] for s_ in composed["sections"]])
        self.assertTrue(holds(composed["end"], "story.parts.end"))
        cc = {"kind": "largest", "strength": 0.6, "section": "kinds", "end": {"words": FN.T("story.end.opposite", y0="a", hi="FR", lo="DE", dhi="b", dlo="c"), "facts": {}}}
        self.assertEqual(FN.closing_options([cc], {"kind": "ends"}, [s_["id"] for s_ in composed["sections"]]), [])
        self.assertEqual(FN.closing_options([cc], {"kind": "ends"}, ["places", "level"]), [cc])
        self.assertIsNone(FN.closing_pick(composed, []))

    def test_the_pooled_line_stands_where_no_finding_does(self):
        # positive (the third page type that ends): a composition of members with a total whose findings are all on the page or under their line
        # (the six shape) ends on the pooled-share line, the gates passing it
        req, composed, facts, bodies, html, h = TPS.page(self, "six")
        self.assertTrue(holds(composed["end"], "story.parts.end"), composed.get("end"))
        self.assertIn("<p class=end>", html)

    def test_a_page_with_no_candidate_ends_on_nothing(self):
        # negative 3: one member (q2's real flow rows): no finding but its old headline, no pooled share: no sentence, the source-only band
        req, composed, facts, bodies, html, h = TPS.page(self, "q2_real", on_topic=True)
        self.assertEqual([x["kind"] for x in composed["arc"]["findings"]["found"]], ["ends"])
        self.assertNotIn("end", composed)
        self.assertNotIn("<p class=end>", html)
        self.assertIn('class="close bare"', html)


class Gates(unittest.TestCase):
    PAGE = {"title": "{name.SE}的份额最高", "dek": "{parts_n} 个成员中，{name.SE}居首", "facts": {},
            "sections": [{"id": "rank", "title": "{name.SE}是{name.BE}的 {rk_hx} 倍", "text": "", "so": "{name.SE}领先 {col_gap}"}]}

    def test_a_sentence_naming_both_ends_is_refused(self):
        text = FN.wording(FN.T("story.end.ends", hi="b_hi", a="SE", b="BE", lo="b_lo"))
        self.assertEqual(FN.closing_refused(text, self.PAGE), "it names the highest and the lowest")
        opt = {"kind": "spread", "strength": 1.0, "section": "x", "end": {"words": FN.T("story.end.ends", hi="b_hi", a="SE", b="BE", lo="b_lo"), "facts": {}}}
        self.assertIsNone(FN.closing_pick(self.PAGE, [opt]))

    def test_a_simple_average_sentence_is_refused(self):
        text = "{name.SE}" + W["story.end.gate_mean"] + " {new_k}"
        self.assertEqual(FN.closing_refused(text, self.PAGE), "it speaks of the simple average")

    def test_a_sentence_of_printed_numbers_or_words_is_refused(self):
        self.assertEqual(FN.closing_refused("{name.SE}与{name.BE}：{rk_hx}，{col_gap}", self.PAGE), "every number it prints is one a section or the headline prints")
        self.assertEqual(FN.closing_refused("{name.SE}是{name.BE}的 {new_k} 倍", self.PAGE), "it says a title, the lead or a line again")
        self.assertIsNone(FN.closing_refused("{name.DE}一个的降幅，就是 {parts_n.n} 个成员合计降幅的 {pf_dom} 倍。", self.PAGE))

    def test_a_fact_declared_another_way_drops_the_option(self):
        opt = {"kind": "spread", "strength": 1.0, "section": "x", "end": {"words": FN.T("story.end.opposite", y0="a", hi="SE", lo="BE", dhi="dhi", dlo="dlo"),
                                                                      "facts": {"dhi": {"op": "minus", "a": "x", "b": "y", "fmt": "d"}}}}
        self.assertIsNone(FN.closing_pick({**self.PAGE, "facts": {"dhi": {"op": "minus", "a": "y", "b": "x", "fmt": "d"}}}, [opt]))
        self.assertTrue(FN.closing_pick(self.PAGE, [opt]))

    def test_the_line_factor_lowers_every_kind_s_line(self):
        x = {"kind": "catch_up", "strength": 0.1, "section": "rank", "end": {"words": [], "facts": {}}}
        self.assertEqual(FN.closing_options([x], {"kind": "ends"}, []), [])
        self.assertEqual(FN.closing_options([x], {"kind": "ends"}, [], factor=0.5), [x])
        self.assertEqual(FN.CLOSING_LINE_FACTOR, 1.0)

    def test_the_meter_counts_a_restating_or_averaging_closing(self):
        import ontopic_meter as M
        spec = {**self.PAGE, "end": "{name.SE}是{name.BE}的 {new_k} 倍"}
        self.assertEqual(M.count(spec, "")["closing"], ["end line says a title, the lead or a section's line again"])
        spec = {**self.PAGE, "end": "{name.DE}" + W["story.end.gate_mean"] + "是 {new_k}"}
        self.assertIn("end line speaks of the simple average", M.count(spec, "")["closing"])
        spec = {**self.PAGE, "end": "{name.DE}一个的降幅，就是 {parts_n.n} 个成员合计降幅的 {pf_dom} 倍。"}
        self.assertEqual(M.count(spec, "")["closing"], [])


if __name__ == "__main__":
    unittest.main()
