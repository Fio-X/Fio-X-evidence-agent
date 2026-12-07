"""On-topic rules of a story page (12-04): the meter (scripts/ontopic_meter.py) finds each stray on a hand-made bad page, and the layer-2 code
(findings.on_topic, used by parts_story.compose and findings.compose_column; story.band_tied; findings.closing) leaves it out of the pages it composes,
on two data shapes a rule: a composition page (parts of a whole, and one place's sources to its uses) and a member x year page.
  axis      a composition or flow page has no total-over-the-years section; a member x year page has no simple-average section
  repeat    one subject x measure once a page (the largest use said by the flow section and again by the kinds section)
  thesis    a later section shares the thesis's measure or plays a role after it, else it is dropped, never rewritten
  band      a band picture that is no piece of its section is not placed
  closing   no closing line that only names the highest and the lowest
Run: python3 -I -B scripts/test_ontopic.py"""
import json
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import story  # noqa: E402
import ontopic_meter as M  # noqa: E402
import test_parts_story as TPS  # noqa: E402
import test_story_findings as TSF  # noqa: E402

STRIP = '<div class="illus-strip" aria-hidden="true"><svg><g data-layer="illus_strip"></g></svg></div>'
EXTREMES_END = "{r_se.t}，{name.SE}最高，为 {r_se}；{name.BE}最低，为 {r_be}。"


def fake(title, sections, end=None, html="", members=()):
    """The meter's count of a hand-made page: a request.json holding knobs.spec and an index.html, in a folder of its own."""
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "request.json"), "w", encoding="utf-8") as f:
            json.dump({"knobs": {"members": list(members), "spec": {"title": title, "sections": [{"id": i, "layer": l, "title": t} for i, l, t in sections], "end": end}}}, f, ensure_ascii=False)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f: f.write(f"<html><body>{html}</body></html>")
        return M.count(*M.read(d))


def counts(c): return {k: len(v) for k, v in c.items() if k != "basis"}


def basis_page(siec, labelled):
    """A flow page's request.json facts and html (hand-made): `siec` the fuel codes of one subject printed twice, as the supply (a paragraph of the level
    section) and as the sum of the final uses (a node of the flow chart); `labelled`: both carry their basis word beside the number."""
    key = lambda item: [f"series:nrg_bal_c/A.{item}.{c}.KTOE.DE:2024:OBS_VALUE" for c in siec]
    facts = [{"key": "ps_x", "reads": key("NRGSUP")}, {"key": "fs_x", "reads": key("FC_IND_E") + key("FC_OTH_HH_E")}]
    named = {"name:zh_names:nrg_bal:NRGSUP": "能源供应总量", "name:zh_names:nrg_bal:FC_E": "能源消费"}
    w1, w2 = ("按能源供应总量计，", "能源消费，") if labelled else ("", "")
    html = (f'<section class="sec" data-id="level"><h2>能源供应总量为 1</h2><p class="an">{w1}化石能源为 <b><span data-src="fact:ps_x">186,188</span></b></p></section>'
            f'<section class="sec" data-id="flow"><div class="fig"><svg><text data-src="fact:fs_x">110,484</text></svg><div class="ov"><span style="font-style:italic;">{w2}千吨油当量</span></div></div></section>')
    return facts, named, html


def basis_count(facts, named, html):
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "request.json"), "w", encoding="utf-8") as f:
            json.dump({"facts": facts, "knobs": {"named": named, "spec": {"title": "t", "sections": []}}}, f, ensure_ascii=False)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f: f.write(html)
        return len(M.count(*M.read(d))["basis"])


COMPOSITION_BAD = ("{name.DE}的{name.NRGSUP}中，{name.fossil}最多，占 {sh}", [
    ("level", "part_whole", "{name.DE}的{name.NRGSUP}为 {tot}"),
    ("flow", "sankey", "{name.DE}的各去向中，{name.FC_OTH_HH_E}最多，占 {tsh}"),
    ("trend", "line", "{name.DE}的合计自 {y}以来降了 {pc}"),
    ("kinds", "rankbar", "按数量排，{name.FC_OTH_HH_E}居首，为 {tp}")])
MEMBER_YEAR_BAD = ("{name.SE}最高，为 {a}；{name.BE}最低，只有 {b}", [
    ("rank", "member_map", "最高的{name.SE}比最低的{name.BE}高 {d}"),
    ("movers", "change_dots", "{y}年以来，{name.NL}升得最多，升了 {c}"),
    ("level", "pair_bars", "简单平均升了 {d}")])


class Meter(unittest.TestCase):
    def test_the_meter_finds_each_stray_on_a_composition_page(self):
        c = counts(fake(*COMPOSITION_BAD, members=["DE"]))
        self.assertEqual(c, {"off_axis": 1, "repeated": 1, "untied_pic": 0, "closing": 0}, c)

    def test_a_sentence_of_the_text_about_the_simple_average_is_off_axis(self):
        with tempfile.TemporaryDirectory() as d:
            spec = {"title": "{name.SE}最高", "sections": [{"id": "rank", "layer": "member_map", "title": "最高的{name.SE}"},
                                                        {"id": "ends", "layer": "rankbar", "title": "两端", "text": "最高的{name.US}是全部经济体简单平均的 2 倍"}]}
            with open(os.path.join(d, "request.json"), "w", encoding="utf-8") as f: json.dump({"knobs": {"members": [], "spec": spec}}, f, ensure_ascii=False)
            with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f: f.write("<html></html>")
            c = M.count(*M.read(d))
        self.assertEqual(len(c["off_axis"]), 1, c)

    def test_the_meter_finds_each_stray_on_a_member_year_page(self):
        c = counts(fake(*MEMBER_YEAR_BAD, end=EXTREMES_END, html=STRIP))
        self.assertEqual(c, {"off_axis": 1, "repeated": 0, "untied_pic": 1, "closing": 1}, c)

    def test_the_meter_finds_an_untied_band_and_an_opening_the_thesis_does_not_name(self):
        html = ('<div class="opening" data-drawn="x.event_up_down"></div><div class="band" data-band="illus_band_1" data-drawn="a.b.repeat.band"></div>'
                '<div class="band" data-band="illus_band_2" data-drawn="a.b.by_SE.band" data-for="movers"></div>')
        with tempfile.TemporaryDirectory() as d:
            spec = {"title": "{name.SE}最高", "sections": [{"id": "rank", "layer": "rankbar", "title": "{name.SE}最高", "picture": {"subject": {"lit": ["NL"]}}}]}
            with open(os.path.join(d, "request.json"), "w") as f: json.dump({"knobs": {"spec": spec}}, f)
            with open(os.path.join(d, "index.html"), "w") as f: f.write(html)
            c = M.count(*M.read(d))
        self.assertEqual(len(c["untied_pic"]), 2, c)    # the opening that lights NL, the repeat band; the band of its own section is tied

    def test_a_page_with_the_thesis_in_the_total_trend_or_the_average_is_clean(self):
        # the thesis is the first section's finding: a page whose thesis IS the total over the years may say it; an average headline may have the average section
        c = fake("{name.DE}的合计自 {y}以来降了 {pc}", [("trend", "line", "{name.DE}的合计自 {y}以来降了 {pc}"), ("level", "part_whole", "{name.DE}的构成"),
                                                   ("movers", "winners_losers", "{name.DE}的降幅是合计降幅的 {k} 倍")])
        self.assertEqual(c["off_axis"], [], c)
        c = fake("成员国的简单平均升了 {d}", [("rank", "rankbar", "{name.SE}最高"), ("level", "pair_bars", "简单平均升了 {d}")])
        self.assertEqual(c["off_axis"], [], c)

    def test_the_meter_counts_the_good_pages_as_zero(self):
        good_c = ("{name.DE}的{name.NRGSUP}中，{name.fossil}最多，占 {sh}", [("level", "part_whole", "{name.DE}的{name.NRGSUP}为 {tot}"),
                                                                       ("flow", "sankey", "{name.DE}的各去向中，{name.FC_OTH_HH_E}最多，占 {tsh}")])
        good_m = ("{name.SE}最高，为 {a}", [("rank", "member_map", "最高的{name.SE}比最低的{name.BE}高 {d}"), ("movers", "change_dots", "{name.NL}升得最多，升了 {c}")])
        for page in (good_c, good_m):
            self.assertEqual(counts(fake(*page, members=["DE"])), {"off_axis": 0, "repeated": 0, "untied_pic": 0, "closing": 0}, page[0])


def fake_with(title, sections, members=()):
    """Like fake, the sections holding their own words: [(id, layer, title, {"text": .., "so": .., "analysis": ..})]."""
    with tempfile.TemporaryDirectory() as d:
        secs = [{"id": i, "layer": l, "title": t, **w} for i, l, t, w in sections]
        with open(os.path.join(d, "request.json"), "w", encoding="utf-8") as f:
            json.dump({"knobs": {"members": list(members), "spec": {"title": title, "sections": secs}}}, f, ensure_ascii=False)
        with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f: f.write("<html><body></body></html>")
        return M.count(*M.read(d))


class SimpleMeanInTheParagraphs(unittest.TestCase):
    """12-05 (68 on q5): the meter reads a section's analysis paragraphs too, and the first section's own sentences, not only the later sections' text and so line."""
    MEAN = "最高的日本为 30.0%，比简单平均 19.3% 高 10.7 个百分点。"

    def test_a_simple_mean_sentence_in_the_analysis_is_found_in_the_first_and_in_a_later_section(self):
        for pos in (0, 1):
            secs = [("rank", "rankbar", "最高的日本比最低的印度高 22.6 个百分点", {"analysis": "最高的日本是最低的印度的 4.1 倍。"}),
                    ("movers", "rank_slope", "中国的涨幅是印度的 2.5 倍", {"analysis": "2016 年时，日本排第 1。"})]
            secs[pos] = (*secs[pos][:3], {"analysis": self.MEAN})
            with self.subTest(pos=pos):
                self.assertEqual(len(fake_with("日本最高，达 30.0%；印度最低，只有 7.4%", secs)["off_axis"]), 1)

    def test_no_simple_mean_sentence_or_a_thesis_about_the_average_is_not_found(self):
        plain = [("rank", "rankbar", "最高的日本比最低的印度高 22.6 个百分点", {"analysis": "最高的日本为 30.0%，最低的印度为 7.4%。"})]
        self.assertEqual(len(fake_with("日本最高，达 30.0%；印度最低，只有 7.4%", plain)["off_axis"]), 0)
        self.assertEqual(len(fake_with("日本最高，达 30.0%；印度最低，只有 7.4%", [("rank", "rankbar", "t", {"so": "全部成员的值是 3 倍"})])["off_axis"]), 0)
        mean = [("rank", "rankbar", "最高的日本比简单平均高 10.7 个百分点", {"analysis": self.MEAN})]
        self.assertEqual(len(fake_with("成员的简单平均升了 3 个百分点", mean)["off_axis"]), 0)
        self.assertEqual(len(fake_with("各国平均升了 3 个百分点", mean)["off_axis"]), 0)

    def test_the_composed_rank_paragraph_prints_the_two_ends_and_no_simple_mean(self):
        import test_story_single_focus as TSG
        for make, picks, ends in ((TSF.column_q1, ["rank", "movers", "map"], "最高的瑞典为 65.4，最低的荷兰为 14.8。"), (TSF.column_q4, ["rank", "movers", "level"], "最高的澳大利亚为 14.5，最低的印度为 2.1。")):
            with self.subTest(page=make.__name__):
                composed, html = TSG.column_page(make, picks)
                said = re.sub(r"<[^>]+>", "", html)
                h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1.*?</h1>", html, re.S).group(0))
                nums = re.findall(r"\d+\.\d+", ends)
                # (12-05) the two ends stand in the rank paragraph, or once in the h1 where it prints both (the beats drop a sentence that restates the h1)
                self.assertTrue(ends in said or all(n in h1 for n in nums), (ends, h1))
                self.assertNotIn("比简单平均", said)
                self.assertEqual(len(M.count({**{"title": composed.get("title"), "sections": []}}, "")["off_axis"]), 0)


class Basis(unittest.TestCase):
    """One subject on two bases (the supply and the final uses of the energy balance) carries its basis word beside each number, or the page prints one
    basis. Two subjects (fuel sets) on the energy balance's two bases; other pairs of bases (two units, two year windows) have no page that prints them,
    so the meter does not measure them and no honest second kind of shape is built."""

    def test_the_meter_finds_the_unmarked_bases_of_two_subjects(self):
        for siec in (["C0000X0350-0370", "G3000", "P1000"], ["RA000", "W6100_6220"]):
            self.assertEqual(basis_count(*basis_page(siec, False)), 2, siec)
            self.assertEqual(basis_count(*basis_page(siec, True)), 0, siec)

    def test_the_basis_word_in_the_charts_svg_text_counts(self):
        # 12-05 (68): the sankey's unit line is an svg italic text and its title an svg text; the word there stands beside the chart's numbers like the overlay's
        for siec in (["C0000X0350-0370", "G3000", "P1000"], ["RA000", "W6100_6220"]):
            facts, named, html = basis_page(siec, True)
            html = html.replace("能源消费，千吨油当量", "千吨油当量")   # the paragraph keeps its word; the chart's overlay unit line has none
            for svg_text in ('<text font-style="italic"><tspan>能源消费，千吨油当量</tspan></text>', '<text><tspan data-src="name:zh_names:nrg_bal:FC_E">能源消费</tspan>：从来源到去向</text>'):
                with self.subTest(siec=siec, svg_text=svg_text[:30]):
                    self.assertEqual(basis_count(facts, named, html.replace("<svg>", "<svg>" + svg_text, 1)), 0)

    def test_a_basis_word_in_no_text_of_the_chart_is_still_reported(self):
        for siec in (["C0000X0350-0370", "G3000", "P1000"], ["RA000", "W6100_6220"]):
            facts, named, html = basis_page(siec, True)
            html = html.replace("能源消费，千吨油当量", "千吨油当量")
            for svg_text in ('<text font-style="italic"><tspan>千吨油当量（各节点数值为各条流向之和）</tspan></text>', '<text>从来源到去向</text>'):
                with self.subTest(siec=siec, svg_text=svg_text[:30]):
                    self.assertEqual(basis_count(facts, named, html.replace("<svg>", "<svg>" + svg_text, 1)), 1)

    def test_one_basis_alone_needs_no_word(self):
        facts, named, html = basis_page(["G3000"], False)
        self.assertEqual(basis_count(facts[:1], named, html), 0)

    def test_the_composed_flow_page_names_each_basis_beside_its_numbers(self):
        # q2's real shape: the level's amount sentence says the supply, the sankey's unit line the final uses, both by the catalogue's name of the item
        req, composed, facts, bodies, html, h = TPS.page(self, "q2_real_named", on_topic=True)
        an = next(s for s in composed["sections"] if s["id"] == "level")["analysis"]
        self.assertIn("{name.NRGSUP}", an)
        self.assertRegex(re.sub(r"<[^>]+>", "", html), r"按能源供应总量计，合计")
        self.assertIn("能源消费，千吨油当量", re.sub(r"<[^>]+>", "", html))
        # a page with no flow reads one basis: its amount sentence has no basis prefix
        req, composed, *_ = TPS.page(self, "q3", on_topic=True)
        self.assertNotIn("{name.NRGSUP}", next((s for s in composed["sections"] if s["id"] == "level"), {}).get("analysis") or "")


class OnTopic(unittest.TestCase):
    """findings.on_topic on the ids of a bad page of each shape, and the pages the real compose gives from test fixtures of each shape."""

    def test_on_topic_drops_the_total_trend_and_the_repeat_of_a_composition_page(self):
        ids = ["level", "flow", "trend", "movers", "kinds"]
        said = {"level": ("largest", "fossil"), "flow": ("largest", "FC_OTH_HH_E"), "kinds": ("largest", "FC_OTH_HH_E")}
        kept, dropped = FN.on_topic(FN.ON_COMPOSITION, ids, "level", said)
        self.assertEqual(kept, ["level", "flow"], dropped)
        self.assertEqual([d[0] for d in dropped], ["trend", "movers", "kinds"])
        self.assertIn("again", dict(dropped)["kinds"])
        # a thesis that IS the total over the years keeps it; one subject x measure only once is kept as said first
        self.assertEqual(FN.on_topic(FN.ON_COMPOSITION, ["trend", "movers", "level"], "trend")[0], ["trend", "movers", "level"])
        self.assertEqual(FN.on_topic(FN.ON_COMPOSITION, ["places", "level"], "places", {"places": ("largest", "a"), "level": ("largest", "b")})[0], ["places", "level"])

    def test_on_topic_drops_the_average_of_a_member_year_page_and_keeps_the_rest(self):
        kept, dropped = FN.on_topic(FN.ON_MEMBER_YEAR, ["rank", "movers", "members", "level"], "rank")
        self.assertEqual(kept, ["rank", "movers", "members"], dropped)
        self.assertEqual([d[0] for d in dropped], ["level"])
        self.assertEqual(FN.on_topic(FN.ON_MEMBER_YEAR, ["members", "rank", "steps", "level"], "members")[0], ["members", "rank", "steps"])

    def test_a_repeat_keeps_the_section_closer_to_the_thesis_in_both_orders(self):
        said = {"level": ("largest", "renewable"), "kinds": ("largest", "renewable")}
        # the thesis is the first section: the later of two sections saying the same goes, whichever of them holds the headline's finding
        for ids in (["places", "level", "kinds"], ["places", "kinds", "level"]):
            for lead in ("level", "kinds"):
                kept, dropped = FN.on_topic(FN.ON_COMPOSITION, ids, lead, said)
                self.assertEqual(kept, ids[:2], (ids, lead))
                self.assertEqual([d[0] for d in dropped], [ids[2]], (ids, lead))
        # the first section is never the one dropped, even where it repeats a later one's subject
        kept, _ = FN.on_topic(FN.ON_COMPOSITION, ["kinds", "level"], "level", said)
        self.assertEqual(kept, ["kinds"])
        # q3's real shape: the headline's finding is the kinds' (the largest part), the level bar stands in page order before it and stays
        req, _ = TPS.q3()
        c = FN.compose({**req, "picks": [x["id"] for x in FN.candidates(req)[1]][:4]})
        self.assertEqual(c["arc"]["findings"]["took"], "largest")
        self.assertEqual([x["id"] for x in c["sections"]], ["places", "level"])

    def test_the_member_year_lead_paragraph_gives_the_first_sections_finding_not_the_two_means(self):
        for mk in (TSF.column_q1, TSF.column_q4, TSF.column_wb8, TSF.column_q1_east):
            c = self.column(mk)
            first = c["sections"][0]
            self.assertNotIn("简单平均", c["dek"], mk.__name__)
            self.assertFalse({"lv0", "lv1", "lv_y0", "lv_y1"} & set(__import__("re").findall(r"\{([a-z_0-9]+)(?:\.t)?\}", c["dek"])), (mk.__name__, c["dek"]))
            import re as _re
            ones = [x for x in c["dek"].split("。") if x]
            if not c["title"].endswith("？"):   # an h1 that states its finding: the lead is the first section's finding alone, as before
                if first["id"] == "rank": self.assertTrue(c["dek"].endswith(first["title"] + "。"), (mk.__name__, c["dek"]))   # the scope, then the rank's headline
                else: self.assertEqual(c["dek"], first.get("so", c["dek"]), mk.__name__)   # (12-05, 68) the first section's so line, or none where it is the lead's own sentence
            else:   # (12-03) a question h1: the first sentence answers it (a number from the ledger), a second says something else, never the same thing
                self.assertIn("{", ones[0], (mk.__name__, c["dek"]))
                self.assertLessEqual(len(ones), 2, (mk.__name__, c["dek"]))
                nums = lambda t: set(_re.findall(r"\{([a-z_0-9]+)(?:\.[a-z])*\}", t)) - {"cp_all"}
                if len(ones) == 2: self.assertTrue(nums(ones[1]) - nums(ones[0]) and ones[1] != ones[0], (mk.__name__, c["dek"]))
            self.assertNotEqual(c["dek"], first["title"], mk.__name__)   # one headline, once (story.py refuses a lead that is a section's headline)

    def test_on_topic_never_drops_the_thesis_section_and_drops_rather_than_rewrites(self):
        ids = ["level", "trend"]
        kept, _ = FN.on_topic(FN.ON_MEMBER_YEAR, ids, "level")   # a thesis that is the average (no finding kind is today) keeps its own section
        self.assertEqual(kept, ["level"] + [i for i in ids if i != "level" and FN.SECTION_FAMILY[FN.ON_MEMBER_YEAR].get(i) is None])
        self.assertEqual(FN.on_topic(FN.ON_COMPOSITION, ["places", "trend"], "places")[0], ["places"])

    @staticmethod
    def column(mk, picks=("rank", "movers", "members", "level", "map")):
        FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
        try:
            req, _ = mk()
            ids = {c["id"] for c in FN.candidates(req)[1]}
            return FN.compose({**req, "picks": [p for p in picks if p in ids]}, scene=False)
        finally:
            FN.COLUMN_MEMBERS = 10 ** 6

    def test_the_composed_member_year_pages_have_no_average_and_no_closing_of_the_ends(self):
        for mk in (TSF.column_q1, TSF.column_q4, TSF.column_wb8):
            c = self.column(mk)
            ids = [s["id"] for s in c["sections"]]
            self.assertNotIn("level", ids, (mk.__name__, ids))
            self.assertIsNone(c["end"], mk.__name__)
            # (12-04) the meter reads the sections' sentences too: the rank's line sets the highest against the lowest, never against a simple mean (it was "N times the simple average": off axis)
            self.assertEqual({k: len(v) for k, v in M.count({**c, "_members": []}, "").items()}, {"off_axis": 0, "repeated": 0, "untied_pic": 0, "closing": 0, "basis": 0}, (mk.__name__, ids))

    def test_the_composed_composition_pages_have_no_total_trend_and_no_repeat(self):
        for mk in (TPS.q3, TPS.three_years, TPS.q2_real):
            req, _ = mk()
            ids = [c["id"] for c in FN.candidates(req)[1]]
            self.assertTrue(set(ids) & {"trend", "movers"} or mk is TPS.q2_real, (mk.__name__, ids))   # the shape offered the stray before the rule
            c = FN.compose({**req, "picks": ids[:4]})
            got = [s["id"] for s in c["sections"]]
            self.assertFalse(set(got) & {"trend", "movers"}, (mk.__name__, got))
            self.assertEqual({k: len(v) for k, v in M.count({**c, "_members": req["main"].get("members") or []}, "").items()},
                             {"off_axis": 0, "repeated": 0, "untied_pic": 0, "closing": 0, "basis": 0}, (mk.__name__, got))


class DrawnPages(unittest.TestCase):
    """The pages the on-topic rule leaves are drawn by the real page child without a refusal, and carry no section it took out."""

    def test_the_drawn_composition_pages_have_no_total_trend_section(self):
        for shape in ("q3", "q2_real"):
            with self.subTest(shape=shape):
                req, composed, facts, bodies, html, h = TPS.page(self, shape, on_topic=True)
                ids = [s["id"] for s in composed["sections"]]
                self.assertFalse(set(ids) & {"trend", "movers"}, ids)
                for sid in ids: self.assertIn(f'data-id="{sid}"', html)
                for sid in ("trend", "movers"): self.assertNotIn(f'data-id="{sid}"', html)

    def test_the_drawn_member_year_page_has_no_average_section_and_no_closing_band(self):
        import test_story_single_focus as TSG
        composed, html = TSG.column_page(TSF.column_q1, ["rank", "movers", "map"])
        self.assertNotIn('data-id="level"', html)
        self.assertNotIn("pair_bars", html)
        self.assertNotIn("<div class=close>", html)
        self.assertIsNone(composed["end"])


class BandAndClosing(unittest.TestCase):
    def test_no_closing_line_the_dark_band_carries_the_source_alone(self):
        # 12-05 (early judges): a page with no closing sentence ends in the dark band with its source line, no sentence made up for it and no method note
        import test_story_single_focus as TSG
        for end in (None, ""):
            composed, html = TSG.column_page(TSF.column_q1, ["rank", "movers", "map"], end=end)
            self.assertIn('<div class="close bare">', html, end)
            self.assertNotIn("class=end", html, end)
            band = html[html.index('<div class="close bare">'):]
            self.assertIn("<footer", band.split("</div>")[0])       # the source line stands in the band
            self.assertNotIn("合计占比由各部分之和算出", html)

    def test_a_closing_line_still_has_the_band_with_its_sentence(self):
        import test_story_single_focus as TSG
        composed, html = TSG.column_page(TSF.column_q1, ["rank", "movers", "map"], end="结尾句。")
        self.assertIn("<div class=close>", html); self.assertIn("class=end", html); self.assertNotIn("close bare", html)

    def test_a_band_is_placed_only_where_it_draws_its_sections_own_piece(self):
        self.assertTrue(story.band_tied("energy.turbine.by_fossil.band"))     # the section's own piece
        self.assertTrue(story.band_tied("energy.turbine.band"))               # asked without band_names
        self.assertFalse(story.band_tied("energy.turbine.repeat.band"))       # the topic's next shape: no piece of the section
        self.assertFalse(story.band_tied("energy.turbine.no_piece.band"))

    def test_the_closing_line_never_restates_the_two_ends(self):
        facts = {"r_se": {}, "r_be": {}}
        self.assertIsNone(FN.closing("lagging", facts, True, ("SE", "BE", "r_se", "r_be")))
        self.assertIsNone(FN.closing("lagging", facts, False, ("SE", "BE", "r_se", "r_be")))
        self.assertIsNotNone(FN.closing("happened", {"p_past": 1, "goal": 1, "first": 1, "now": 1}))   # a path's closing line, which says what the path means, stays


if __name__ == "__main__":
    unittest.main()
