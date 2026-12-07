"""The page's finding and its sections' finding headlines (12-01, works program-gaps-fix-1201 sections 1-3), on two data shapes each:
- the strengths and the ranking (findings.rank_findings, FINDING_MIN): the strongest kind over its line, else the two ends;
- the single-column page (findings.compose_column; the q4 shape of twelve economies over six years, and the q1 shape of twenty-seven
  members over two periods): the h1 is the opposite movers where a riser and a faller stand over the line, else the rank's two ends; each
  section headline prints one number at most; the rank's multiple, when its headline prints it, is not said again in the lead; a marked
  headline carries a times or diff relation of two declared facts (story.head_marked);
- the composition page (parts_story.compose; the q3 shape of twenty members, the six_years shape of twelve, the q2 run's real rows of
  one member): the h1 is the strongest category finding over its line (the member findings measured, never the h1: the page's red is a
  category); a member that moved more than the pool heads the movers as a marked multiple; the trend's headline is its change as a share
  of its first end and its analysis no longer prints that share; one member keeps its old headline;
- the editor's words no longer printed: the reading line opens on no tag word (wbkit.reading_line, column.reading, change_dots), the
  page legend has no title (story.legend_html), the caveats' list is not called "how to read this page";
- the same-scale off-page rule (findings.offscreen_rule) on a per-head shape and a yearly-flow shape.
Test-only values and names. Run: python3 -I -B scripts/test_page_findings.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import story  # noqa: E402
import wbkit as K  # noqa: E402
import test_story_findings as TSF  # noqa: E402
import test_parts_story as TPS  # noqa: E402

NUM_SLOT = re.compile(r"\{([a-z0-9_]+)\}")   # a number of a wording ({k}; a year is {k.t}, a name {name.x}, a bare count {k.n})


def numbers(wording):
    return NUM_SLOT.findall(wording)


class Ranking(unittest.TestCase):
    def test_the_strengths(self):
        self.assertEqual(FN.opposite_strength(2.0, -1.0, [10, 12, 9, 8]), round(1.0 / 9.75, 4))
        self.assertEqual(FN.opposite_strength(2.0, 1.0, [10, 12, 9, 8]), 0.0)    # the same way: no opposite
        self.assertEqual(FN.dominant_strength(170.0, 100.0, 24), round(1.7 - 1 / 24, 4))
        self.assertEqual(FN.dominant_strength(500.0, 100.0, 24), round(FN.DOMINANT_CAP - 1 / 24, 4))
        self.assertEqual(FN.dominant_strength(50.0, -100.0, 24), 0.0)              # against the pool: no dominant
        self.assertEqual(FN.concentration_strength(0.39, 2, 24), round(0.39 - 2 / 24, 4))
        self.assertEqual(FN.largest_strength(0.465, 4), 0.215)
        self.assertEqual(FN.largest_strength(0.9, 2), 0.0)                          # two categories: no ranking of kinds

    def test_the_strongest_over_its_line_else_the_ends(self):
        ends = {"kind": "ends", "strength": 0.0, "section": "rank"}
        weak = {"kind": "opposite", "strength": FN.FINDING_MIN["opposite"] / 2, "section": "members"}
        took, opts = FN.rank_findings([ends, weak])
        self.assertIs(took, ends); self.assertEqual(opts, [ends])
        a = {"kind": "largest", "strength": 0.3, "section": "kinds"}
        b = {"kind": "dominant", "strength": 1.2, "section": "movers"}
        c = {"kind": "concentration", "strength": 0.25, "section": "level"}
        d = {"kind": "opposite", "strength": 0.2, "section": "movers"}
        took, opts = FN.rank_findings([ends, a, b, c, d])
        self.assertIs(took, b)
        self.assertEqual([x["kind"] for x in opts], ["dominant", "largest", "concentration"])   # FINDING_OPTIONS at most, strongest first


class ColumnPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def page(self, mk):
        req, _ = mk()
        ids = [c["id"] for c in FN.candidates(req)[1]]
        page = FN.compose({**req, "picks": [p for p in ("rank", "movers", "level") if p in ids]})
        self.assertEqual(page["arc"]["id"], "column")
        return req, page

    def test_the_headline_is_the_strongest_finding_else_the_ends(self):
        for mk in (TSF.column_q4, TSF.column_q1):
            req, page = self.page(mk)
            fd = page["arc"]["findings"]
            opp = [x for x in fd["found"] if x["kind"] == "opposite"]
            if opp and opp[0]["strength"] >= FN.FINDING_MIN["opposite"]:
                self.assertEqual(fd["took"], "opposite", mk.__name__)
                # (12-05) the finding's sentence has no comparison word, so it stays the h1 (the two changes in it), not a question over a lead the gate refuses
                self.assertIn("{dhi}", page["title"]); self.assertIn("{dlo}", page["title"])
                sm = next(s for s in page["sections"] if s["id"] == "members")
                self.assertFalse({"dhi", "dlo"} & set(numbers(sm["title"])), mk.__name__)   # the h1 prints the two changes: not again
            else:
                self.assertEqual(fd["took"], "ends", mk.__name__)
                rk = next(s for s in page["sections"] if s["id"] == "rank")
                self.assertNotEqual(page["title"], rk["title"])
            for k in numbers(page["title"]) + numbers(page["dek"]): self.assertIn(k.split(".")[0], page["facts"], mk.__name__)   # every number a declared fact

    def test_a_shape_with_a_riser_and_a_faller_takes_the_opposite(self):
        req, names = TSF.column_q4()
        codes = sorted({r["dims"]["country"] for r in req["rows"]})
        a, b = codes[0], codes[1]
        for r in req["rows"]:   # one economy rises 40 % over the six years, another falls 40 %: a strong opposite
            k = int(r["time"]) - 2017
            if r["dims"]["country"] in (a, b):
                r["value"] = f"{5.0 * (1 + (0.08 if r['dims']['country'] == a else -0.08) * k):.2f}"
        ids = [c["id"] for c in FN.candidates(req)[1]]
        page = FN.compose({**req, "picks": [p for p in ("rank", "movers", "level") if p in ids]})
        self.assertEqual(page["arc"]["findings"]["took"], "opposite")
        # (12-05) the riser's and the faller's sentence ("rose ... fell") holds no comparison word, and the page gate reads a question's lead in its first sentence:
        # the h1 is the finding itself (it carries the two changes), not a question over a lead the gate would refuse
        self.assertNotIn("？", page["title"], page["title"])
        self.assertIn("{dhi}", page["title"]); self.assertIn("{dlo}", page["title"])

    def test_each_section_headline_prints_one_number(self):
        for mk in (TSF.column_q4, TSF.column_q1):
            _, page = self.page(mk)
            for s in page["sections"]:
                if s.get("title"): self.assertEqual(len(numbers(s["title"])), 1, (mk.__name__, s["id"], s["title"]))

    def test_the_rank_headline_is_a_marked_multiple_or_gap_said_once(self):
        for mk in (TSF.column_q4, TSF.column_q1):
            _, page = self.page(mk)
            rk = next(s for s in page["sections"] if s["id"] == "rank")
            cmp = rk.get("head_cmp")
            self.assertIn(cmp["rel"], story.HEAD_RELATIONS, mk.__name__)
            for k in ("a", "b"): self.assertIn(cmp[k][len("fact:"):], page["facts"])
            if cmp["rel"] == "times":
                self.assertIn("{rk_hx}", rk["title"])
                x = page["facts"]["rk_hx"]
                self.assertEqual((x["op"], "fact:" + x["a"], "fact:" + x["b"]), ("times", cmp["a"], cmp["b"]))
                self.assertNotIn("dek_x", page["facts"], mk.__name__)   # the lead does not say the rank's multiple again
            elif page["arc"]["findings"]["took"] == "opposite":   # the h1's two members set against each other at the rank's year
                self.assertIn("{rk_hd}", rk["title"])
                d = page["facts"]["rk_hd"]
                self.assertEqual(("fact:" + d["a"], "fact:" + d["b"]), (cmp["a"], cmp["b"]))
            else:
                self.assertIn("{col_gap}", rk["title"])

    def test_a_marked_headline_is_one_span_of_its_relation(self):
        out = story.head_marked("A 是 B 的 3 倍", {"rel": "times", "a": "fact:r_a", "b": "fact:r_b"})
        self.assertEqual(out, '<span data-cmp="times" data-a="fact:r_a" data-b="fact:r_b">A 是 B 的 3 倍</span>')
        self.assertEqual(story.head_marked("x", None), "x")
        for bad in ({"rel": "max", "a": "fact:a", "b": "fact:b"}, {"rel": "times", "a": "a", "b": "fact:b"}):
            with self.assertRaises(story.FX.Refused): story.head_marked("x", bad)


class CompositionPage(unittest.TestCase):
    def compose(self, req):
        ids = [c["id"] for c in FN.candidates(req)[1]]
        return FN.compose({**req, "picks": ids[:4]})

    def compose_all(self, req):
        """The page with every section the shape offers (12-04: findings.on_topic leaves the total over the years off a composition page; the headline
        of such a section is still judged here, with that rule off)."""
        keep = FN.on_topic
        FN.on_topic = lambda shape, ids, lead, said=None: (list(ids), [])
        try: return self.compose(req)
        finally: FN.on_topic = keep

    def test_the_headline_is_the_strongest_category_finding_and_member_findings_are_measured(self):
        for mk in (TPS.q3, TPS.six_years):
            req, _ = mk()
            page = self.compose(req)
            fd = page["arc"]["findings"]
            ok = [x for x in fd["found"] if x["kind"] in FN.FINDING_MIN and x["strength"] >= FN.FINDING_MIN[x["kind"]] and x.get("lead", True)]
            best = max(ok, key=lambda x: x["strength"], default=None)
            self.assertEqual(fd["took"], best["kind"] if best else "ends", mk.__name__)
            for x in fd["found"]:   # a member subject is measured, never the headline (the composition's red is a category)
                if x["kind"] in ("dominant", "concentration", "opposite"): self.assertIs(x.get("lead"), False, (mk.__name__, x))
            for k in numbers(page["title"]) + numbers(page["dek"]): self.assertIn(k.split(".")[0], page["facts"], mk.__name__)   # every number a declared fact

    def test_a_member_that_moved_more_than_the_pool_heads_the_movers(self):
        req, _ = TPS.q3()
        page = self.compose_all(req)
        mv = next(s for s in page["sections"] if s["id"] == "movers")
        if mv.get("head_cmp"):
            self.assertEqual(mv["head_cmp"]["rel"], "times")
            x = page["facts"]["mv_hx"]
            self.assertEqual(("fact:" + x["a"], "fact:" + x["b"]), (mv["head_cmp"]["a"], mv["head_cmp"]["b"]))
            self.assertEqual(x["b"], "mv_pd")
        self.assertEqual(len([k for k in numbers(mv["title"])]), 1)

    def test_the_trend_headline_is_its_share_and_its_analysis_says_the_size(self):
        for mk in (TPS.q3, TPS.six_years):
            req, _ = mk()
            page = self.compose_all(req)
            tr = next((s for s in page["sections"] if s["id"] == "trend"), None)
            if tr is None: continue
            self.assertIn("{tr_pc}", tr["title"], mk.__name__)
            self.assertEqual(len(numbers(tr["title"])), 2)   # the count of members (a bare entry of the set) and the share
            self.assertNotIn("{tr_pc}", tr.get("analysis") or "", mk.__name__)
            self.assertNotIn("{tr_0}", tr.get("analysis") or "", mk.__name__)   # the first end is the headline's year

    def test_each_section_headline_prints_one_finding_number_at_most(self):
        for mk in (TPS.q3, TPS.six_years):
            req, _ = mk()
            page = self.compose(req)
            for s in page["sections"]:
                nums = [k for k in numbers(s.get("title") or "") if k != "parts_n"]   # the members' count frames the set, no finding
                self.assertLessEqual(len(nums), 1, (mk.__name__, s["id"], s["title"]))
                self.assertGreaterEqual(len(numbers(s.get("title") or "")), 1, (mk.__name__, s["id"]))   # story.py's title test

    def test_one_member_keeps_its_old_headline(self):
        req, _ = TPS.q2_real()
        page = self.compose(req)
        self.assertEqual(page["arc"]["findings"]["took"], "ends")
        self.assertIn("{sh_", page["dek"].split("。")[0])   # (12-03) the old headline's sentence is the lead's first; the h1 asks where it comes from and goes


class NoEditorsWords(unittest.TestCase):
    TAG = "怎么读"

    def test_the_reading_line_opens_on_no_tag(self):
        B = K.Boxes(600, 10 ** 6)
        svg = K.reading_line(B, [{"w": "两根条都是简单平均"}], 8, 40, 14, 584)
        self.assertNotIn(self.TAG, svg); self.assertIn("两根条都是简单平均", svg)
        self.assertNotIn("HOW_TAG", dir(K))

    def test_the_page_legend_has_no_title_and_keeps_its_lines(self):
        out = story.legend_html(["event_chain"])
        self.assertNotIn(self.TAG, out)
        self.assertIn('data-legend="story"', out)
        self.assertIn(K.WD.WORDS["story.legend.chain"], out)   # the chain's line stays (layer 1's tree.roles reads it)

    def test_the_caveats_list_is_not_called_how_to_read(self):
        self.assertNotIn(self.TAG, K.WD.WORDS["story.notes.title"])


class Offscreen(unittest.TestCase):
    def test_a_per_head_shape(self):
        per_head = {"USA": 13.6, "CHN": 8.6, "IND": 2.1, "NGA": 0.6}
        x = FN.offscreen_rule(per_head)
        self.assertEqual((x["big"], x["small"]), ("USA", "NGA"))
        self.assertTrue(x["ratio"] >= FN.OFFSCREEN_RATIO and x["off"]); self.assertIsNone(x["days"])
        self.assertIsNone(FN.offscreen_rule(per_head, names=["USA", "CHN"]))   # 1.6 times: one scale reads it, nothing runs off
        self.assertIsNone(FN.offscreen_rule({"A": 5.0, "B": 0.0}))             # one value above 0 only
        self.assertIsNone(FN.offscreen_rule(per_head, names=["USA", "XXX"]))

    def test_a_yearly_flow_shape_says_it_in_days(self):
        flow = {"DE": 365.0, "FR": 73.0, "IT": 300.0}   # a year's amounts
        x = FN.offscreen_rule(flow, names=["FR", "DE"], per_year=True)
        self.assertEqual((x["big"], x["small"], x["ratio"], x["days"]), ("DE", "FR", 5.0, 73.0))
        self.assertIsNone(FN.offscreen_rule(flow, names=["DE", "IT"], per_year=True))
        self.assertFalse(FN.offscreen_rule({"a": 4.0, "b": 1.0}, width=2000)["off"])   # 4 x 300 px fits a 2000 px page


if __name__ == "__main__":
    unittest.main()
