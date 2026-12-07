"""Negative and edge cases of the page findings' new kinds (runtime/leaves_py/findings.py, parts_story.py):
  - category_conc (one category's largest members' share of that category's pool): an unregistered subtotal, a code of the parts'
    dimension that no registered group holds (a sum of other codes), is no category, in no pool and in no fact the finding declares;
    below its FINDING_MIN line it does not head the page; with fewer than three members it does not fire;
  - threshold (members above a round cut now against at the start) and few_against (all but k members moved one way): below their
    lines they do not head the page, under THRESHOLD_MEMBERS members they do not fire, a cut every member or no member crosses (or the same
    count at both ends) is none, and two members that parted ways leave the opposite finding;
  - spread (the highest over the lowest member at the first and the last end): below its line it does not head the page, with fewer than
    three members it does not fire, and where two members parted ways (an opposite finding) it does not fire.
Run: python3 -I -B scripts/test_story_find_neg.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import parts_story as PS  # noqa: E402
import test_parts_story as TP  # noqa: E402
import test_story_findings as TF  # noqa: E402

SUB = "SUBTOTAL_NOT_REGISTERED"


def kinds_of(composed): return {x["kind"]: x for x in composed["arc"]["findings"]["found"]}



def head(c):
    """The page's headline sentence: a question or a label h1 (12-03) leaves the finding's sentence to the lead's first sentence, so the text is the h1 and the lead."""
    return c["title"] + c["dek"]

class CategoryConc(unittest.TestCase):
    def test_an_unregistered_subtotal_is_no_category_and_in_no_pool(self):
        req, _ = TP.q3()
        # a subtotal of the fossil codes and nuclear, in the parts' dimension and in no registered group, one row per member: huge, so a
        # program that counted it would put it in a share
        extra = [TP.row(TP.TABLE, {**TP.FIXED, "geo": c, "siec": SUB}, c, 2024, 10 ** 9) for c in req["main"]["members"]]
        with_sub = {**req, "rows": req["rows"] + extra}
        q = PS.Req(with_sub, FN)
        self.assertNotIn(SUB, q.parts.codes); self.assertNotIn(SUB, q.drawn)
        self.assertEqual(sorted(q.drawn), sorted(PS.Req(req, FN).drawn))
        ids = [c["id"] for c in FN.candidates(with_sub)[1]][:4]
        composed = FN.compose({**with_sub, "picks": ids})
        base = FN.compose({**req, "picks": ids})
        self.assertEqual(composed["arc"]["findings"], base["arc"]["findings"])   # the same findings with the same strengths
        codes = lambda v: set((v.get("filter") or {}).get("siec") if isinstance((v.get("filter") or {}).get("siec"), list) else [(v.get("filter") or {}).get("siec")])
        self.assertFalse([k for k, v in composed["facts"].items() if isinstance(v, dict) and SUB in codes(v)])
        self.assertIn("category_conc", kinds_of(composed))

    def test_the_finding_fires_on_a_category_one_member_holds_and_not_below_its_line(self):
        req, _ = TP.q3()
        composed = FN.compose({**req, "picks": [c["id"] for c in FN.candidates(req)[1]][:4]})
        x = kinds_of(composed)["category_conc"]
        self.assertGreaterEqual(x["strength"], FN.FINDING_MIN["category_conc"])
        self.assertEqual(FN.category_conc_strength(5 / 20, 5, 20), 0.0)   # k members of N hold their even share: nothing
        self.assertLess(FN.category_conc_strength(0.3, 2, 20), FN.FINDING_MIN["category_conc"])
        for strength, lead in ((0.29, True), (0.31, True), (0.9, False)):
            found = [{"kind": "ends", "strength": 0.0, "section": "x", "title": "e"},
                     {"kind": "category_conc", "strength": strength, "section": "kinds", "title": "c", "lead": lead}]
            took = FN.rank_findings(found)[0]["kind"]
            self.assertEqual(took, "category_conc" if strength >= FN.FINDING_MIN["category_conc"] and lead else "ends", (strength, lead))

    def test_a_small_field_has_none(self):
        self.assertEqual(FN.category_conc_strength(0.99, 1, 2), 0.0)   # two members: a third of them is under one
        self.assertEqual(FN.category_conc_strength(0.99, 1, 3), round(0.99 - 1 / 3, 4))   # three: the largest member alone may count
        self.assertEqual(FN.category_conc_strength(0.99, 2, 3), 0.0)    # but not two of three
        self.assertEqual(FN.category_conc_strength(0.99, 6, 30), 0.0)   # never over CATEGORY_K_MAX members
        req, _ = TP.q3()
        keep = req["main"]["members"][:2]
        small = {**req, "rows": [r for r in req["rows"] if r["dims"].get("geo") in keep], "main": {**req["main"], "members": keep}}
        composed = FN.compose({**small, "picks": [c["id"] for c in FN.candidates(small)[1]][:3]})
        self.assertNotIn("category_conc", kinds_of(composed))


class Spread(unittest.TestCase):
    """The spread alone: the threshold kind is held off (its line out of reach), since the fixtures' rising levels move members across a cut too."""
    @classmethod
    def setUpClass(cls):
        FN.COLUMN_MEMBERS = TF.COLUMN_MEMBERS_ON
        cls.th_min = (FN.FINDING_MIN["threshold"], FN.FINDING_MIN["catch_up"]); FN.FINDING_MIN["threshold"] = FN.FINDING_MIN["catch_up"] = 9.0
    @classmethod
    def tearDownClass(cls):
        FN.COLUMN_MEMBERS = 10 ** 6; FN.FINDING_MIN["threshold"], FN.FINDING_MIN["catch_up"] = cls.th_min

    def series(self, first, last, n=8):
        """n members at two periods, all rising: the first period's highest over lowest `first`, the last period's `last` (test-only values)."""
        t, fixed, codes = "nrg_ind_ren", {"nrg_bal": "REN"}, list(TF.EU27)[:n]
        req, names = TF.column_q1(codes)
        rows = []
        for i, c in enumerate(codes):
            f = 10.0 * (1 + (first - 1) * i / (n - 1))
            l = 20.0 * (1 + (last - 1) * i / (n - 1))
            rows += [TF.row(t, fixed, "geo", c, y, v) for y, v in ((2016, f), (2025, l))]
        return {**req, "rows": rows}

    def composed(self, req): return FN.compose({**req, "picks": ["rank", "movers", "level"]})

    def test_a_widened_and_a_narrowed_spread_fire_with_both_multiples_declared(self):
        for first, last, word in ((2.0, 6.0, "扩大"), (6.0, 2.0, "缩小")):
            c = self.composed(self.series(first, last))
            x = kinds_of(c)["spread"]
            self.assertGreaterEqual(x["strength"], FN.FINDING_MIN["spread"], (first, last))
            self.assertEqual(c["arc"]["findings"]["took"], "spread")
            self.assertIn(word, head(c))
            for k in ("sp_k0", "sp_k1", "sp_h0", "sp_l0", "sp_h1", "sp_l1"): self.assertIn(k, c["facts"])
            self.assertIn("{sp_k0}", head(c)); self.assertIn("{sp_k1}", head(c))

    def ends_field(self, lo0, hi0, lo1, hi1, suffix, n=8):
        """n members rising or falling linearly between the first end's lowest and highest and the last end's (test-only values)."""
        t, fixed, codes = "nrg_ind_ren", {"nrg_bal": "REN"}, list(TF.EU27)[:n]
        req, _ = TF.column_q1(codes)
        rows = []
        for i, c in enumerate(codes):
            rows += [TF.row(t, fixed, "geo", c, y, a + (b - a) * i / (n - 1)) for y, (a, b) in ((2016, (lo0, hi0)), (2025, (lo1, hi1)))]
        defs = {**req["fmt_defs"], req["fmts"]["value"]: {**req["fmt_defs"][req["fmts"]["value"]], "suffix": suffix}}
        return {**req, "rows": rows, "fmt_defs": defs}

    def test_a_share_says_the_gap_in_points_and_an_amount_the_multiple(self):
        pts = self.composed(self.ends_field(10.3, 30.7, 12.3, 60.7, "%"))   # gap 20.4 to 48.4 points, multiple 3.0 to 4.9
        self.assertEqual(pts["arc"]["findings"]["took"], "spread"); self.assertIn("扩大", head(pts))
        self.assertIn("{sp_d0}", head(pts)); self.assertNotIn("sp_k0", head(pts)); self.assertEqual(pts["facts"]["sp_d1"]["op"], "minus")
        amt = self.composed(self.ends_field(10.3, 30.7, 20.3, 50.7, ""))   # multiple 3.0 to 2.5, gap 20.4 to 30.4: moves opposite: none
        self.assertNotIn("spread", kinds_of(amt))
        amt = self.composed(self.ends_field(2.3, 30.7, 5.3, 50.7, ""))   # multiple 13.3 to 9.6 narrows, gap widens: none
        self.assertNotIn("spread", kinds_of(amt))
        amt = self.composed(self.ends_field(2.3, 30.7, 5.3, 20.7, ""))   # multiple 13.3 to 3.9, gap 28.4 to 15.4: both narrow
        self.assertEqual(kinds_of(amt)["spread"]["strength"] >= FN.FINDING_MIN["spread"], True); self.assertIn("缩小", head(amt)); self.assertIn("{sp_k0}", head(amt))

    def test_a_share_whose_multiple_narrows_while_its_point_gap_widens_has_none(self):
        for suffix in ("%", ""):
            c = self.composed(self.ends_field(8.7, 52.6, 14.9, 65.4, suffix))   # q1's own shape: 6.0 times to 4.4 times, 43.9 to 50.5 points
            self.assertNotIn("spread", kinds_of(c), suffix)   # one-sided either way: none
            self.assertNotIn("sp_k0", c["facts"]); self.assertNotIn("sp_d0", c["facts"])

    def test_below_its_line_it_does_not_head_the_page(self):
        c = self.composed(self.series(6.0, 5.8))
        self.assertLess(kinds_of(c).get("spread", {"strength": 0.0})["strength"], FN.FINDING_MIN["spread"])
        self.assertNotEqual(c["arc"]["findings"]["took"], "spread")

    def test_fewer_than_three_members_has_none(self):
        self.assertEqual(FN.spread_strength(2.0, 6.0, 2), 0.0)
        self.assertEqual(FN.spread_strength(0.0, 6.0, 8), 0.0)   # no lowest above 0
        self.assertGreater(FN.spread_strength(2.0, 6.0, 3), FN.FINDING_MIN["spread"])

    def test_two_members_that_parted_ways_leave_the_opposite_finding(self):
        req, _ = TF.column_q4()
        c = self.composed(req)
        k = kinds_of(c)
        self.assertNotIn("spread", k); self.assertEqual(c["arc"]["findings"]["took"], "opposite")


class ThresholdAndFew(unittest.TestCase):
    @classmethod
    def setUpClass(cls): FN.COLUMN_MEMBERS = TF.COLUMN_MEMBERS_ON
    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def field(self, pairs):
        """One member per (first, last) pair: test-only values at 2016 and 2025."""
        t, fixed, codes = "nrg_ind_ren", {"nrg_bal": "REN"}, list(TF.EU27)[:len(pairs)]
        req, _ = TF.column_q1(codes)
        rows = []
        for c, (a, b) in zip(codes, pairs): rows += [TF.row(t, fixed, "geo", c, y, v) for y, v in ((2016, a), (2025, b))]
        return {**req, "rows": rows}, codes

    def composed(self, req):
        ids = {c["id"] for c in FN.candidates(req)[1]}
        return FN.compose({**req, "picks": [p for p in ("rank", "movers", "level") if p in ids]})
    def found(self, c): return {x["kind"]: x for x in c["arc"]["findings"]["found"]}

    def test_strength_lines_and_small_fields(self):
        self.assertEqual(FN.threshold_strength(6, 20, 5), 0.0)       # under THRESHOLD_MEMBERS members
        self.assertEqual(FN.threshold_strength(3, 3, 10), 0.0)       # the same count at both ends
        self.assertEqual(FN.threshold_strength(0, 10, 10), 0.0)      # every member above at the last end
        self.assertEqual(FN.threshold_strength(2, 0, 10), 0.0)       # no member above at the last end
        self.assertEqual(FN.threshold_strength(11, 20, 27), round(9 / 27, 4))
        self.assertLess(FN.threshold_strength(6, 7, 27), FN.FINDING_MIN["threshold"])
        self.assertEqual(FN.few_against_strength(1, 5), 0.0)         # under THRESHOLD_MEMBERS members
        self.assertEqual(FN.few_against_strength(0, 27), 0.0)
        self.assertEqual(FN.few_against_strength(4, 27), 0.0)        # over FEW_NAMED_MAX
        self.assertEqual(FN.few_against_strength(2, 10), 0.0)        # a fifth, not under it
        self.assertEqual(FN.few_against_strength(1, 8), 0.375)
        self.assertEqual(FN.few_against_strength(3, 27), round(1 - 15 / 27, 4))

    def test_a_cut_that_moves_members_fires_with_its_counts_declared(self):
        n = 12   # the cut is the first end's mean (21.3): 6 members above it at the first end, 10 at the last
        req, _ = self.field([(10.3 + 2 * i, 15.1 + 4 * i) for i in range(n)])
        c = self.composed(req); x = self.found(c)["threshold"]
        self.assertGreaterEqual(x["strength"], FN.FINDING_MIN["threshold"])
        self.assertIs(x.get("lead"), False)   # measured, never the headline until a picture draws the cut (its title names no member)
        self.assertNotEqual(c["arc"]["findings"]["took"], "threshold")
        self.assertIn("threshold", FN.FINDING_MIN)

    def test_a_cut_no_member_crosses_and_a_steady_field_do_not_fire(self):
        req, _ = self.field([(10.3 + i, 10.5 + i) for i in range(12)])   # the same members above every tick at both ends
        c = self.composed(req)
        self.assertNotEqual(c["arc"]["findings"]["took"], "threshold")
        self.assertLess(self.found(c).get("threshold", {"strength": 0.0})["strength"], FN.FINDING_MIN["threshold"])
        req, _ = self.field([(5.0, 40.0)] + [(1.0 + i / 10, 3.0 + i / 10) for i in range(11)])   # one member crosses: 1 of 12, under the line
        self.assertNotEqual(self.composed(req)["arc"]["findings"]["took"], "threshold")

    def test_a_field_under_six_members_has_none(self):
        req, _ = self.field([(10.0, 40.0), (12.0, 42.0), (14.0, 44.0), (16.0, 46.0), (18.0, 48.0), (20.0, 50.0)][:5])
        q = FN.Req(req)
        self.assertEqual(FN.few_against_strength(1, len(q.panel)), 0.0)
        self.assertEqual(FN.threshold_strength(1, 4, len(q.panel)), 0.0)

    def test_all_but_a_few_names_them_and_declares_the_count(self):
        pairs = [(20.0 + i, 15.0 + i) for i in range(18)] + [(10.0, 14.0), (11.0, 12.0)]   # eighteen fall, two rise
        req, codes = self.field(pairs)
        c = self.composed(req); x = self.found(c)["few_against"]
        self.assertLess(head(c).index("{name.%s}" % codes[18]), head(c).index("{name.%s}" % codes[19]))   # the larger rise first
        self.assertGreaterEqual(x["strength"], FN.FINDING_MIN["few_against"])
        self.assertEqual(c["arc"]["findings"]["took"], "few_against")
        self.assertIn("下降", head(c)); self.assertIn("{fa_all}", head(c)); self.assertIn("fa_all", c["facts"])
        self.assertNotRegex(re.sub(r"\{[^}]*\}", "", head(c)), r"[0-9]")

    def test_too_many_going_against_or_a_flat_member_is_none(self):
        none = lambda pairs: FN.few_against_find(FN.Req(self.field(pairs)[0]), ("2016", "2025"))
        self.assertIsNone(none([(20.0 + i, 15.0 + i) for i in range(14)] + [(10.0, 14.0)] * 6))   # 6 of 20 against: over FEW_NAMED_MAX and a fifth
        self.assertIsNone(none([(20.0 + i, 15.0 + i) for i in range(16)] + [(10.0, 14.0)] * 4))   # 4 of 20: over FEW_NAMED_MAX
        self.assertIsNone(none([(20.0 + i, 15.0 + i) for i in range(19)] + [(10.0, 10.0)]))      # one member flat: not all moved
        self.assertIsNone(none([(20.0 + i, 15.0 + i) for i in range(20)]))                       # nobody against
        self.assertIsNotNone(none([(20.0 + i, 15.0 + i) for i in range(19)] + [(10.0, 14.0)]))   # one of twenty against: fires
        self.assertEqual(none([(20.0 + i, 15.0 + i) for i in range(19)] + [(10.0, 14.0)])[2], False)   # the rest fell

    def test_catch_up_fires_on_a_narrowed_gap_and_not_otherwise(self):
        def req(pairs): return self.field(pairs)[0]
        base = [(10.0 + 0.5 * i, 10.5 + 0.5 * i) for i in range(8)]   # all rise a little, the last member is the leader
        fire = base[:-1] + [(18.0, 24.0)]
        q = FN.Req(req(fire)); ends = ("2016", "2025")
        # the riser is the member with the largest rise that is not the leader: here the leader (24.0) rose most, so none
        self.assertIsNone(FN.catch_up_find(q, ends))
        closing = [(10.0, 20.0)] + [(10.0 + 0.5 * i, 10.5 + 0.5 * i) for i in range(1, 7)] + [(20.0, 22.0)]   # member 0 rose 10, the leader 2
        st, lead, riser = FN.catch_up_find(FN.Req(req(closing)), ends)
        self.assertEqual((lead, riser), (list(TF.EU27)[7], list(TF.EU27)[0])); self.assertEqual(st, 0.8)
        self.assertGreaterEqual(st, FN.FINDING_MIN["catch_up"])
        widened = [(10.0, 12.0)] + [(10.0 + 0.5 * i, 10.5 + 0.5 * i) for i in range(1, 7)] + [(20.0, 30.0)]   # the leader pulls away and rose most
        self.assertIsNone(FN.catch_up_find(FN.Req(req(widened)), ends))
        self.assertEqual(FN.catch_up_strength(5.0, 6.0), 0.0)   # a gap that widened
        self.assertEqual(FN.catch_up_strength(5.0, -1.0), 0.0)  # overtaken: no gap left to close
        self.assertEqual(FN.catch_up_strength(0.0, 0.0), 0.0)
        c = self.composed(req(closing))
        self.assertEqual(c["arc"]["findings"]["took"], "catch_up"); self.assertIn("{cu_g0}", head(c)); self.assertIn("{cu_g1}", head(c))
        self.assertNotIn("spread", kinds_of(c))   # one gap story a page

    def test_catch_up_needs_three_members(self):
        self.assertEqual(len([1 for _ in range(2)]) < FN.SPREAD_MEMBERS, True)
        # the page's guard: fewer than SPREAD_MEMBERS members never reaches the finding (a column needs eight, so it is the guard's own line)
        import inspect
        self.assertIn("len(q.panel) >= SPREAD_MEMBERS", inspect.getsource(FN.page_findings).split("cu = catch_up_find")[1].split("\n")[0])

    def test_every_number_a_new_kinds_title_prints_is_a_declared_fact(self):
        seen = []
        orig = FN.page_findings
        def spy(q, by_id, order):
            out = orig(q, by_id, order); seen.extend(out); return out
        FN.page_findings = spy
        try:
            fields = [self.field([(10.3 + i, 20.7 + 2 * i) for i in range(12)])[0],                          # threshold, catch_up or spread
                      self.field([(20.0 + i, 15.0 + i) for i in range(18)] + [(10.0, 14.0), (11.0, 12.0)])[0],   # few_against
                      self.field([(10.0, 20.0)] + [(10.0 + 0.5 * i, 10.5 + 0.5 * i) for i in range(1, 7)] + [(20.0, 22.0)])[0]]
            for r in fields: self.composed(r)
        finally: FN.page_findings = orig
        got = {x["kind"] for x in seen}
        for kind in ("threshold", "few_against", "catch_up"): self.assertIn(kind, got)
        for x in seen:
            if x["kind"] not in ("threshold", "few_against", "catch_up", "spread"): continue
            for kind_, v in x["title"]:
                if kind_ == "f": self.assertIn(v, x["facts"], (x["kind"], v)); self.assertNotRegex(v, r"tick")
                if kind_ == "y": self.assertIn(v, x["facts"], (x["kind"], v))
                if kind_ == "w": self.assertNotRegex(v, r"[0-9]", (x["kind"], v))
            for k, v in x["facts"].items():   # a fact reads rows or declared facts: no typed number
                if isinstance(v, dict) and v.get("op") in ("minus", "times"): self.assertIn(v["a"], x["facts"]); self.assertIn(v["b"], x["facts"])

    def test_two_members_that_parted_ways_keep_the_opposite_finding(self):
        req, _ = TF.column_q4()
        c = self.composed(req); k = self.found(c)
        self.assertNotIn("catch_up", k)
        self.assertNotIn("threshold", k); self.assertNotIn("few_against", k)
        self.assertEqual(c["arc"]["findings"]["took"], "opposite")


if __name__ == "__main__":
    unittest.main()
