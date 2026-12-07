"""The catch-up page's rank section (12-05, 68 on q5 run-q5-1205-044624): the h1 names the chase ("measure: X is after Y") and the lead says its gap, so
the rank's section neither says them again nor talks of the two ends: its headline is the riser's place with the leader on top (one number, a position
fact), it has no "so what" line (no ends multiple, no classes' multiple), and its analysis is the leader's and the riser's places at the first period
alone (story.an.rank.was), never the ends sentence (story.an.rank.ends). Pages of the other lead kinds (ends, opposite, spread) keep their rank section.
The ontopic meter (scripts/ontopic_meter.py) counts a section whose title, so line or analysis sentence says the headline or the lead again as
'repeated' (says_the_lead).
Run: python3 -I -B scripts/test_catch_page.py"""
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import ontopic_meter as M  # noqa: E402
import test_closing as TC  # noqa: E402
import test_story_findings as TSF  # noqa: E402

W = FN.WD.WORDS


def plain(key):
    """A word's text with its slots taken out (what every sentence made from it holds)."""
    return [x for x in re.split(r"\{[^}]*\}", W.raw(key)) if x.strip()]


def holds(text, key):
    return all(x in (text or "") for x in plain(key))


def column(req, picks):
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
    try:
        ids = {c["id"] for c in FN.candidates(req)[1]}
        return FN.compose({**req, "picks": [p for p in picks if p in ids]}, scene=False)
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6


def lead_of(req, composed):
    """(riser, leader) of a page that took the catch-up: the rank's analysis names the leader first."""
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
    try:
        q, cands, _ = FN.candidates(req)
        by_id = {c["id"]: c for c in cands}
        found = FN.page_findings(q, by_id, FN.column_order(q, by_id))
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6
    cu = next(x for x in found if x["kind"] == "catch_up")
    return cu["about"][0], cu["about"][1]


CATCH = (("q1_late", lambda: TSF.column_q1_late()[0], ["rank", "movers", "level", "map"]),   # the set-piece map stands for the rank
         ("eight", TC.catch_up_request, ["rank", "movers"]))                                   # the bars, no map


def meter(title, dek, sections):
    """The meter's 'repeated' of a hand-made page: [(id, layer, {title, so, analysis})]."""
    with tempfile.TemporaryDirectory() as d:
        spec = {"title": title, "dek": dek, "sections": [{"id": i, "layer": l, **w} for i, l, w in sections]}
        with open(os.path.join(d, "request.json"), "w", encoding="utf-8") as f: json.dump({"knobs": {"members": [], "spec": spec}}, f, ensure_ascii=False)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f: f.write("<html></html>")
        return M.count(*M.read(d))["repeated"]


# the q5 page's words (run-q5-1205-044624, the rank section as it was printed)
Q5_H1 = "老年人口：{name.CHN}在追{name.USA}"
Q5_DEK = "差距由 {cu_l0.t}的 {cu_g0} 缩小到 {cu_l1.t}的 {cu_g1}。"
Q5_RANK = {"title": "{name.CHN}在追{name.USA}，差距缩小到 {cu_g1}", "so": "最高的{name.USA}是最低的{name.NGA}的 {so_rk_k} 倍。"}
Q5_MEMBERS = {"title": "{name.CHN}涨得最多，涨了 {dhi}", "so": "{sm_chn.t}，{name.CHN}的值是 {sm0_chn.t}的 {so_sm_k} 倍。"}


class CatchPage(unittest.TestCase):
    def test_the_catch_up_rank_section_gives_the_riser_s_place_and_the_two_places_at_the_first_period(self):
        # positives: two catch-up shapes (the q1 field with the lowest member rising late, under the map; eight members on bars)
        for name, mk, picks in CATCH:
            with self.subTest(shape=name):
                req = mk()
                c = column(req, picks)
                self.assertEqual(c["arc"]["findings"]["took"], "catch_up")
                rs, ld = lead_of(req, c)
                rank = c["sections"][0]
                self.assertEqual(rank["id"], "rank")
                self.assertEqual(rank["title"], FN.wording(FN.T("story.column.rank_head_catch_place", riser=rs, lead=ld, p="rk_hp")))
                self.assertNotIn("cu_g1", rank["title"])                     # not the lead's gap again
                self.assertFalse(holds(rank["title"], "story.column.rank_head_catch"))
                f = c["facts"]["rk_hp"]
                self.assertEqual((f["op"], f["code"], f["fmt"]), ("position", rs, "n"))
                self.assertNotIn("so", rank)                                  # no ends multiple, no classes' multiple
                self.assertEqual(rank["analysis"], FN.wording(FN.T("story.an.rank.was", y0="lv_y0", hi=ld, lo=rs, all="cp_all", ph="an_rk_ph0", pl="an_rk_pl0")))
                self.assertFalse(holds(rank["analysis"], "story.an.rank.ends"))
                self.assertEqual((c["facts"]["an_rk_ph0"]["code"], c["facts"]["an_rk_pl0"]["code"]), (ld, rs))
                self.assertEqual(M.count({**c, "_members": []}, "")["repeated"], [], name)
                # the lead still says the chase's gap (the h1 a label) or the chase under the scope (no reviewed measure name: the h1 is the finding's sentence)
                self.assertTrue("{cu_g0}" in c["dek"] or holds(c["dek"], "story.column.rank_head_catch"), c["dek"])
                self.assertNotIn("rk_hp", c["dek"])

    def test_the_catch_up_page_is_drawn_without_a_refusal(self):
        class Page(TSF.Findings):
            def runTest(self): pass
        req, names = TSF.column_q1_late()
        FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
        try:
            composed, _, _, html = Page()._page(req, names, ["rank", "movers", "level", "map"])
        finally:
            FN.COLUMN_MEMBERS = 10 ** 6
        sec = re.search(r'<section class="sec" data-id="rank".*?</section>', html, re.S)[0]
        self.assertIn('data-src="fact:rk_hp', re.search(r"<h2.*?</h2>", sec, re.S)[0])
        self.assertNotIn('class="so"', sec)

    def test_the_other_lead_kinds_keep_their_rank_section(self):
        # negatives: an ends-led page and an opposite-led page keep the rank's headline, line and analysis (the ends sentence first)
        for name, mk, kind, head in (("q1", TSF.column_q1, "ends", "story.column.rank_title"), ("q4", TSF.column_q4, "opposite", "story.column.rank_head_below")):
            with self.subTest(shape=name):
                c = column(mk()[0], ["rank", "movers", "members", "level"])
                self.assertEqual(c["arc"]["findings"]["took"], kind)
                rank = next(s for s in c["sections"] if s["id"] == "rank")
                self.assertTrue(holds(rank["title"], head), rank["title"])
                self.assertIn("so", rank)
                # (12-05) the two ends stand in the rank's analysis, or once in the h1 where the h1 prints them (the beats drop a sentence that restates the h1)
                self.assertTrue(holds(rank["analysis"], "story.an.rank.ends") or "{r_" in json.dumps(c["title"], ensure_ascii=False), rank["analysis"])
                self.assertTrue(holds(rank["analysis"], "story.an.rank.was"), rank["analysis"])
                self.assertNotIn("rk_hp", c["facts"])


class Meter(unittest.TestCase):
    def test_a_rank_headline_that_restates_the_h1_and_the_lead_is_repeated(self):
        # positive 1: the q5 page as printed
        got = meter(Q5_H1, Q5_DEK, [("rank", "rankbar", Q5_RANK), ("members", "small_multiples", Q5_MEMBERS)])
        self.assertEqual(got, ["rank: title restates the headline/lead"], got)

    def test_a_later_section_s_line_that_copies_the_lead_is_repeated(self):
        # positive 2: a later section's so line is the lead's sentence again
        got = meter(Q5_H1, Q5_DEK, [("members", "small_multiples", Q5_MEMBERS), ("rank", "rankbar", {"title": "{name.CHN}排第 {rk_hp}，{name.USA}居首", "so": Q5_DEK})])
        self.assertEqual(got, ["rank: so line restates the headline/lead"], got)

    def test_a_headline_with_a_fact_of_its_own_or_only_the_names_is_not_repeated(self):
        # negative 1: the same words with a fact the h1 and the lead do not print (the riser's place)
        self.assertEqual(meter(Q5_H1, Q5_DEK, [("rank", "rankbar", {"title": "{name.CHN}在追{name.USA}，差距缩小到 {rk_x}"}), ("members", "small_multiples", Q5_MEMBERS)]), [])
        # negative 2: a title sharing only the member names with the h1 (its fact the lead's, its words its own)
        self.assertEqual(meter(Q5_H1, Q5_DEK, [("rank", "rankbar", {"title": "{name.CHN}排第 {cu_g1}，{name.USA}居首"}), ("members", "small_multiples", Q5_MEMBERS)]), [])
        # the new rank section of the q5 page
        self.assertEqual(meter(Q5_H1, Q5_DEK, [("rank", "rankbar", {"title": "{name.CHN}排第 {rk_hp}，{name.USA}居首",
                                                                    "analysis": "{lv_y0.t}时，{name.USA}在 {cp_all} 个经济体中排第 {an_rk_ph0}，{name.CHN}排第 {an_rk_pl0}。"}),
                                               ("members", "small_multiples", Q5_MEMBERS)]), [])

    def test_the_first_section_s_line_the_lead_quotes_is_not_repeated(self):
        # the lead built from its first section (compose_column: the scope and the rank's headline, or the first section's so line) quotes it: not counted
        dek = "{cp_all} 个成员中，最高的{name.SE}比最低的{name.NL}高 {col_gap}。"
        self.assertEqual(meter("{name.SE}最高，达 {r_se}；{name.NL}最低，只有 {r_nl}", dek, [("rank", "rankbar", {"title": "最高的{name.SE}比最低的{name.NL}高 {col_gap}"})]), [])


if __name__ == "__main__":
    unittest.main()
