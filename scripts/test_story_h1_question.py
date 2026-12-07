"""The column page's h1 is a question or a label with no number (12-03 user: "follow SCMP: question or label headlines"; works/critic-1201/page-mock-1203/hero-chart/SPEC.md): the lead
finding's sentence (comparison words and numbers from the ledger) opens the lead as its first sentence, the answer to the question. Where the finding
has no number, or neither it nor the old lead holds a comparison word, the h1 stays the finding's sentence. Two data shapes (the EU's members, the World
Bank's economies) for each writing.
Run: python3 -I -B scripts/test_story_h1_question.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import test_story_findings as TF  # noqa: E402
import words as WD  # noqa: E402

COMPARE = [w for w in re.split(r"\W+", WD.WORDS["story.lead.compare"]) if w]


def column(shape):
    """(the composed column page, its Req) for the request of `shape` without a target (a target's request is another page)."""
    req = shape()
    req = req[0] if isinstance(req, tuple) else req
    req = {k: v for k, v in req.items() if k != "target"}
    q, cands, _ = FN.candidates(req)
    by = {c["id"]: c for c in cands}
    assert FN.column_order(q, by), "the shape is no column page"
    return FN.compose({**req, "picks": ["rank", "level"]}), q


class H1Question(unittest.TestCase):
    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = TF.COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def test_a_question_h1_and_the_answer_in_the_lead(self):
        for shape in (TF.wb12_request, TF.eu_request, TF.column_q1_one_fell):
            with self.subTest(shape=shape.__name__):
                page, _ = column(shape)
                first = page["dek"].split("。")[0]
                if page["title"].endswith("？"):
                    self.assertNotRegex(page["title"], r"\d|\{", "a question holds no number and no fact slot")
                    self.assertIn("{", first, "the first sentence of the lead prints a number from the ledger")
                    # (12-05) the program's page gate reads the first sentence alone: a question stands only over a first sentence that compares
                    self.assertTrue(any(w in first for w in COMPARE), page["dek"])
                else:   # (12-05) a first sentence with no comparison word (a riser and a faller: "rose ... fell") keeps its conclusion as the h1 (the lead is then the old lead)
                    self.assertIn("{", page["title"], "the conclusion carries a fact of the ledger")
        asked = [s.__name__ for s in (TF.wb12_request, TF.eu_request, TF.column_q1_one_fell) if column(s)[0]["title"].endswith("？")]
        self.assertIn("eu_request", asked, "a shape whose first sentence compares still asks")

    def test_a_catch_up_thesis_is_a_label_naming_the_chaser_and_the_leader(self):
        # 68 12-04: a thesis with two named sides is "measure: chaser is after leader", no number; the numbers and the gap are in the lead
        for shape in (TF.eu27_request, TF.column_q1_late):
            with self.subTest(shape=shape.__name__):
                page, q = column(shape)
                self.assertRegex(page["title"], r"^[^\d{：]+：\{name\.[A-Za-z0-9_]+\}在追\{name\.[A-Za-z0-9_]+\}$")
                self.assertTrue(page["title"].startswith(q.head_name + "：{name."), page["title"])
                chaser, leader = re.findall(r"\{name\.([A-Za-z0-9_]+)\}", page["title"])
                self.assertNotEqual(chaser, leader)
                self.assertNotIn("在追", page["dek"].split("。")[0], "the lead goes on from the label's colon (12-04: the chaser and the leader are said once, in the h1)")
                self.assertTrue(page["dek"].startswith("差距由 "), page["dek"])
                self.assertIn("{", page["dek"].split("。")[0], "the numbers and the gap are in the lead")

    def test_a_label_h1_for_a_kind_with_no_question(self):
        for shape in (TF.eu27_request, TF.wb12_request):
            with self.subTest(shape=shape.__name__):
                _, q = column(shape)
                lead = {"kind": "threshold", "title": [("w", "有 "), ("f", "k"), ("w", " 个成员高于目标，比去年多")]}
                h1, dek = FN.h1_question(q, lead, "旧导语。")
                self.assertRegex(h1, r"^[^\d{：]+：[^\d{]+$")
                self.assertIn({"eu27_request": "欧盟各国", "wb12_request": "各经济体"}[shape.__name__], h1, "the range is the table's scope words")
                self.assertTrue(dek.startswith("有 {k} 个成员高于目标，比去年多。"), dek)
                self.assertTrue(dek.endswith("旧导语。"))

    def test_the_h1_stays_the_sentence_where_no_number_or_no_comparison(self):
        _, q = column(TF.eu27_request)
        self.assertIsNone(FN.h1_question(q, {"kind": "ends", "title": [("w", "最高的是丹麦")]}, "旧导语。"), "no number")
        self.assertIsNone(FN.h1_question(q, {"kind": "ends", "title": [("w", "丹麦是 "), ("f", "k")]}, "旧导语。"), "no comparison word")

    def test_a_question_names_the_range_and_the_measure(self):
        for shape, scope in ((TF.eu_request, "欧盟各国"), (TF.wb12_request, "各经济体")):
            with self.subTest(shape=shape.__name__):
                page, q = column(shape)
                if not page["title"].endswith("？"): continue   # (12-05) a conclusion h1 (first sentence with no comparison word) names no range
                self.assertTrue(page["title"].startswith(scope + "的" + q.head_name), (page["title"], q.head_name))

    def test_the_old_lead_goes_where_it_says_the_same_again(self):
        _, q = column(TF.eu27_request)
        lead = {"kind": "catch_up", "title": [("w", "追上了 "), ("f", "a"), ("w", " 倍，比领头的多")]}
        self.assertEqual(FN.h1_question(q, lead, "{cp_all} 个成员中，{a} 倍。")[1], "追上了 {a} 倍，比领头的多。")
        self.assertEqual(FN.h1_question(q, lead, "多了 {b}。")[1], "追上了 {a} 倍，比领头的多。多了 {b}。", "a lead with a number of its own stays")

    def test_a_composition_page_asks_its_own_question_where_it_has_no_conclusion_to_state(self):
        # 12-05 (early judges: 11 of 12 votes for the conclusion title on q3): the two-ends composition (who is highest, who is lowest) keeps its conclusion as the h1,
        # a flow page still asks where the measure comes from and goes
        import test_parts_story as TPS
        for shape in ("q3", "three", "q3_run"):
            with self.subTest(shape=shape):
                _, composed, *_ = TPS.page(self, shape)
                self.assertNotRegex(composed["title"], r"[？?]|谁|哪", composed["title"])
                self.assertIn("{", composed["title"], "the conclusion carries a fact of the ledger")
        _, composed, *_ = TPS.page(self, "q2_flow")
        self.assertTrue(composed["title"].endswith("从哪来、到哪去？"), composed["title"])
        self.assertNotRegex(composed["title"], r"\d|\{", "a question holds no number and no name (a name in the h1 is the page's red subject)")
        self.assertIn("{", composed["dek"].split("。")[0], "the answer, with a number from the ledger, opens the lead")

    def test_the_two_ends_finding_is_no_question_and_the_other_findings_still_are(self):
        _, q = column(TF.eu27_request)
        for kind in ("ends", "largest", "dominant", "concentration", "category_conc"):
            with self.subTest(kind=kind):
                self.assertIsNone(FN.h1_question(q, {"kind": kind, "title": [("w", "高于 "), ("f", "a")]}, "旧导语 {b}。"), "no question over the two ends")
        for kind in ("opposite", "spread"):
            with self.subTest(kind=kind):
                got = FN.h1_question(q, {"kind": kind, "title": [("w", "高于 "), ("f", "a")]}, "旧导语 {b}。")
                self.assertIsNotNone(got); self.assertTrue(got[0].endswith("？"), got[0])

    def test_a_measure_that_names_its_flow_asks_about_its_subject(self):
        import test_parts_story as TPS
        _, composed, *_ = TPS.page(self, "q2_real")   # the measure's reviewed short name is "energy sources and uses": its flow words come off
        self.assertEqual(composed["title"], "能源从哪来、到哪去？")

    def test_no_opening_node_over_a_composition_with_points(self):
        # 12-04 q3: a composition request that holds the places' points opened on tier_map_open (a member's total) under a reading line that names the part
        # ("by {name.fossil} share"): the node looked the part up as a place and the page stopped. A composition's lead is a part's share: no opener there.
        import random
        import test_parts_story as TPS
        for shape in ("q3_run", "three_years"):
            with self.subTest(shape=shape):
                req, _ = ({**TPS.SHAPE_OF, **TPS.REAL_OF})[shape]()
                random.seed(1)
                req["points"] = {c: [10 + random.random() * 20, 40 + random.random() * 10] for c in FN.Req(req).members}
                ids = [c["id"] for c in FN.candidates(req)[1]][:4]
                composed = FN.compose({**req, "picks": ids})
                self.assertFalse({"tier_map_open", "ladder_open", "slope_open", "dumbbell_open"} & {s_["layer"] for s_ in composed["sections"]})

    def test_a_word_that_compares_nothing_is_no_comparison(self):
        # the lead holds the "than" or "most" character only in "share", "recently" or a name (Belgium): the h1 stays the finding, no question over a lead that compares nothing
        _, q = column(TF.eu27_request)
        for said in ("占比是 {a}", "最近是 {a}", "最后是 {a}", "最早是 {a}", "比如 {a}", "{name.BE}是 {a}", "占比、最近和{name.BE}是 {a}"):
            with self.subTest(said=said):
                self.assertIsNone(FN.h1_question(q, {"kind": "ends", "title": [("w", said.replace("{a}", "")), ("f", "a")]}, "旧导语 {b}。"), said)
        self.assertIsNotNone(FN.h1_question(q, {"kind": "opposite", "title": [("w", "高于 "), ("f", "a")]}, "旧导语 {b}。"), "a real comparison still asks")
        self.assertIsNotNone(FN.h1_question(q, {"kind": "opposite", "title": [("w", "占比比去年高 "), ("f", "a")]}, "旧导语 {b}。"), "占比 beside a real 比")
        self.assertFalse(WD.compares("占比 {name.BE}")); self.assertTrue(WD.compares("{name.BE}比 {x}"))

    def test_the_comparison_is_in_the_leads_first_sentence_not_the_old_lead(self):
        # (12-05) was: the old lead could hold the comparison. The page gate (check_question_lead) reads the first sentence alone, so a question over a
        # first sentence with no comparison word ("rose k") and the comparison only in the old lead that follows is refused at draw: the h1 stays the finding
        _, q = column(TF.wb12_request)
        self.assertIsNone(FN.h1_question(q, {"kind": "opposite", "title": [("w", "涨了 "), ("f", "k")]}, "中国的值是去年的 {m} 倍。"))
        got = FN.h1_question(q, {"kind": "opposite", "title": [("w", "涨得比去年多 "), ("f", "k")]}, "中国的值是去年的 {m} 倍。")
        self.assertIsNotNone(got)
        self.assertTrue(got[0].endswith("？"))


if __name__ == "__main__":
    unittest.main()
