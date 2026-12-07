"""Self-test of the opening picture's scene choice (runtime/leaves_py/findings.py scene_pick, scene_pick.json): the subject the conclusion
names picks the template and the main element; a scene template is drawn only on a page of a domain it declares (12-04: every template is built
of energy and industry pieces; q6 on asylum applications was given a chimney scene); a quantity conclusion, and an event no template fits, open on
the lead chart (no picture); the choice is a pure function of the question, the table and the names; no number but the seed is in the subject,
but for the up-and-down scene's column levels, counted from the facts they name (scene_columns).
The six development questions' shapes: only q1 (the 27 members' renewable share) and q4 (twelve economies' CO2 per head) have a request
fixture in test_story_findings; the other four stand here by their measure family's table id and an event kind (scene_subject), which is
all the choice reads.
Run: python3 -I -B scripts/test_scene_pick.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "illus_hero"))
import test_story_findings as TSF  # noqa: E402

FN = TSF.FN
TEMPLATES = {"event_up_down", "island_plant", "refinery", "aerial_intake", "cooling_towers", "identity_row", "lead_chart"}
SCENES = TEMPLATES - {"identity_row", "lead_chart"}
KEYS = {"look", "template", "lit", "others", "contrast", "family", "direction", "seed", "identity"}
# the six development shapes: (kind the page's headline is, main table, the member the headline names)
DEV = {"q1": ("catch_up", "nrg_ind_ren", "SE"), "q2": ("opposite", "nrg_bal_c", "DE"), "q3": ("few_against", "nrg_bal_peh", "CY"),
       "q4": ("opposite", "EN.GHG.CO2.PC.CE.AR5", "CHN"), "q5": ("catch_up", "nrg_ti_gas", "NL"), "q6": ("opposite", "nrg_inf_epc", "ES")}


def page(mk, picks):
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
    try:
        req, _ = mk()
        return req, FN.compose({**req, "picks": picks})
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6


def pic_of(composed):
    return next((s["picture"] for s in composed["sections"] if "picture" in s), None)


def scalars(x):
    if isinstance(x, dict):
        for k, v in x.items(): yield from scalars(k); yield from scalars(v)
    elif isinstance(x, (list, tuple)):
        for v in x: yield from scalars(v)
    else: yield x


class Table(unittest.TestCase):
    def test_every_template_and_kind_is_known(self):
        for d in FN.SCENE["domains"]: self.assertLessEqual(set(d["templates"]), SCENES, d["id"])
        self.assertNotIn("default", FN.SCENE)      # (12-04) no domain-free default list: a page off every domain opens on its lead chart
        self.assertLessEqual(set(FN.SCENE["kinds"].values()), {"event", "quantity"})
        self.assertEqual(FN.SCENE["quantity_template"], "lead_chart")
        import name_row as NR
        self.assertEqual(FN.SCENE["name_row_max"], NR.MAX_TILES)      # the name row's two places (12-04): the data's word and the geometry's limit agree

    def test_every_template_declares_its_domains_and_each_domain_s_templates_fit_it(self):
        ids = {d["id"] for d in FN.SCENE["domains"]}
        self.assertEqual(set(FN.SCENE["template_domains"]), SCENES)
        for t, ds in FN.SCENE["template_domains"].items(): self.assertTrue(ds and set(ds) <= ids, t)
        for d in FN.SCENE["domains"]:
            for t in d["templates"]: self.assertIn(d["id"], FN.SCENE["template_domains"][t], (d["id"], t))
        self.assertTrue(FN.template_fits("event_up_down", FN.scene_family("EN.GHG.CO2.PC.CE.AR5")))
        for t in SCENES: self.assertFalse(FN.template_fits(t, None), t); self.assertFalse(FN.template_fits(t, FN.scene_family("migr_asyappctza")), t)

    def test_domains_hold_the_families_file_s_tables(self):
        with open(os.path.join(HERE, "..", "runtime", "pi", "assets", "measure-families.json"), encoding="utf-8") as fh: fams = {f["id"]: f["tables"] for f in json.load(fh)["families"]}
        for d in FN.SCENE["domains"]: self.assertEqual(d["tables"], fams[d["id"]], d["id"])

    def test_every_lead_kind_is_mapped(self):
        for k in ("opposite", "dominant", "concentration", "largest", "category_conc", "spread", "catch_up", "threshold", "few_against", "ends"):
            self.assertIn(k, FN.SCENE["kinds"])


class Choice(unittest.TestCase):
    def sub(self, name, seed="q"):
        kind, table, lit = DEV[name]
        return FN.scene_subject(kind, table, [lit], ["XX"], None, seed)

    def test_six_dev_shapes_differ_pairwise_in_template_and_main_element(self):      # the event shapes on energy tables: each its domain's scene
        keys = {n: (self.sub(n)["template"], self.sub(n)["family"], self.sub(n)["lit"][0]) for n in DEV}
        for a in DEV:
            for b in DEV:
                if a < b: self.assertNotEqual(keys[a], keys[b], (a, b))
        self.assertNotEqual(self.sub("q1")["family"], self.sub("q3")["family"])
        self.assertNotEqual(self.sub("q1")["lit"], self.sub("q3")["lit"])

    def test_the_subject_picks_the_template_from_its_domain_list(self):
        for n in DEV:
            s = self.sub(n); dom = FN.scene_family(DEV[n][1])
            self.assertIn(s["template"], dom["templates"], n)
            self.assertEqual(s["family"], dom["id"])

    def test_a_table_no_domain_holds_gets_no_scene_but_the_lead_chart(self):
        """(12-04) q6 asylum applications, q5 ageing: no industrial scene off the energy, industry and CO2 domains, with a direction or without."""
        for table in ("une_rt_a", "migr_asyappctza", "demo_pjanind", "SP.POP.65UP.TO.ZS"):
            for way in ("up", None):
                s = FN.scene_subject("opposite", table, ["DE"], ["FR"], way, "q", "FR")
                self.assertEqual((s["template"], s["family"], s["others"], s["direction"], s["identity"]), ("lead_chart", None, [], None, "none"), (table, way))

    def test_quantity_conclusions_get_the_lead_chart_never_a_scene_nor_a_name_row(self):
        for kind, v in FN.SCENE["kinds"].items():
            if v != "quantity": continue
            for n in DEV:
                s = FN.scene_subject(kind, DEV[n][1], [DEV[n][2]], ["DE", "FR"], "up", "q")
                self.assertEqual((s["template"], s["others"], s["direction"], s["identity"]), ("lead_chart", [], None, "none"), (kind, n))
        self.assertEqual(FN.scene_subject("no_such_kind", "nrg_ind_ren", ["SE"], [], None, "")["template"], "lead_chart")
        for kind, v in FN.SCENE["kinds"].items():
            if v == "event": self.assertIn(FN.scene_subject(kind, "nrg_ind_ren", ["SE"], [], None, "")["template"], SCENES)

    def test_deterministic_and_the_seed_only_moves_the_variant_within_the_list(self):
        a = FN.scene_subject("opposite", "nrg_ind_ren", ["SE"], ["FI"], None, "question one")
        self.assertEqual(a, FN.scene_subject("opposite", "nrg_ind_ren", ["SE"], ["FI"], None, "question one"))
        dom = FN.scene_family("nrg_ind_ren"); seen = set()
        for i in range(60):
            s = FN.scene_subject("opposite", "nrg_ind_ren", ["SE"], ["FI"], None, f"question {i}")
            seen.add(s["template"]); self.assertEqual({k: v for k, v in s.items() if k not in ("seed", "template")}, {k: v for k, v in a.items() if k not in ("seed", "template")})
        self.assertEqual(seen, set(dom["templates"]))

    def test_no_digit_and_no_fact_value_in_the_subject(self):
        for kind in FN.SCENE["kinds"]:
            for n in DEV:
                s = FN.scene_subject(kind, DEV[n][1], [DEV[n][2]], ["DE", "FR"], "up", "a question about 25 percent")
                self.assertEqual(set(s), KEYS)
                for x in scalars({k: v for k, v in s.items() if k not in ("seed", "family")}):   # (a family id is a name: "co2")
                    self.assertFalse(isinstance(x, (int, float)) and not isinstance(x, bool), x)
                    self.assertFalse(isinstance(x, str) and re.search(r"\d", x), x)
                self.assertIsInstance(s["seed"], int)

    def test_no_lit_member_no_scene(self):
        self.assertIsNone(FN.scene_subject("opposite", "nrg_ind_ren", [], ["SE"], None, ""))


class OnPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.q1 = page(TSF.column_q1, ["rank", "movers", "level", "map"])
        cls.q4 = page(TSF.column_q4, ["rank", "movers", "level"])

    def test_q1_ends_is_a_quantity_the_lead_chart_with_no_name_list(self):
        pic = pic_of(self.q1[1]); s = pic["subject"]
        self.assertEqual(self.q1[1]["arc"]["findings"]["took"], "ends")
        self.assertEqual((s["look"], s["template"], s["lit"], s["others"]), ("scene", "lead_chart", ["SE"], []))
        self.assertNotIn("caption", pic); self.assertNotIn("members", s); self.assertNotIn("rule", s)

    def test_q4_opposite_is_an_event_scene_without_the_etching_caption(self):
        pic = pic_of(self.q4[1]); s = pic["subject"]
        self.assertEqual(self.q4[1]["arc"]["findings"]["took"], "opposite")
        self.assertEqual((s["look"], s["lit"], s["family"]), ("scene", ["CHN"], "co2"))
        self.assertEqual(s["template"], "event_up_down"); self.assertNotIn("caption", pic)

    def test_q1_and_q4_differ(self):
        a, b = pic_of(self.q1[1])["subject"], pic_of(self.q4[1])["subject"]
        self.assertNotEqual((a["template"], a["family"], a["lit"]), (b["template"], b["family"], b["lit"]))

    def test_the_same_request_composes_the_same_scene(self):
        again = page(TSF.column_q4, ["rank", "movers", "level"])
        self.assertEqual(pic_of(self.q4[1]), pic_of(again[1]))

    def test_no_etching_no_scene_and_a_page_with_no_arc_is_left_alone(self):
        comp = {"title": "{name.SE}", "sections": [{"id": "a", "picture": {"subject": {"look": "etch", "members": []}}}], "arc": {}}
        self.assertIs(FN.scene_pick({"main": {"table": "t"}}, comp), comp)
        self.assertEqual(comp["sections"][0]["picture"]["subject"]["look"], "etch")
        comp = {"title": "{name.SE}", "sections": [{"id": "a", "picture": {"subject": {"kind": "series"}}}], "arc": {"findings": {"took": "opposite"}}}
        self.assertEqual(FN.scene_pick({"main": {"table": "t"}}, comp)["sections"][0]["picture"], {"subject": {"kind": "series"}})


class LitIsTheChartsAccent(unittest.TestCase):
    def test_a_quantity_page_opens_on_its_lead_chart_with_the_charts_red_and_no_etching(self):
        """(12-04) q3_run names Cyprus and fossil (the charts' red is the part): the lead chart, its red the part (the subject's lit), no row of the members in code
        order (12-04: the q3 top's eight names said nothing); q2_real names Germany and fossil: the same; q3 names only the renewable part, no place: the lead chart
        too, no etching."""
        import test_parts_story as TPS
        for shape, lit, place in (("q3_run", ["fossil"], "CY"), ("q2_real", ["fossil"], "DE"), ("q3", None, None)):
            req, _ = {**TPS.SHAPE_OF, **TPS.REAL_OF}[shape]()
            picks = [c["id"] for c in FN.candidates(req)[1]][:4]
            composed, plain = FN.compose({**req, "picks": picks}), FN.compose({**req, "picks": picks}, scene=False)
            sub = pic_of(composed)["subject"]
            self.assertEqual(pic_of(plain)["subject"]["look"], "etch", shape)
            self.assertEqual((sub["look"], sub["template"], sub["others"], sub["identity"], sub["contrast"]), ("scene", "lead_chart", [], "none", []), shape)
            if lit: self.assertEqual(sub["lit"], lit, shape)

    def test_an_event_scene_lights_the_charts_highlight_and_draws_no_part_as_an_other(self):
        composed = {"title": "{name.CHN}涨了，{name.fossil}", "style": {"stacked100": {"highlight": "fossil"}}, "arc": {"findings": {"took": "opposite"}},
                    "sections": [{"id": "a", "picture": {"subject": {"look": "etch", "members": [{"code": "CHN", "value": 1.0}, {"code": "USA", "value": 2.0}]}, "caption": []}}]}
        req = {"main": {"table": "nrg_bal_peh", "by": "geo", "members": ["CHN", "USA"]}, "rows": []}
        sub = FN.scene_pick(req, composed)["sections"][0]["picture"]["subject"]
        self.assertEqual((sub["look"], sub["lit"]), ("scene", ["fossil"]))
        self.assertNotIn("fossil", sub["others"]); self.assertEqual(sub["others"], ["CHN", "USA"])


class TwoDirections(unittest.TestCase):
    """12-03 q6 (asylum applications by citizenship): the headline named Venezuela up and Syria down. The red object takes the direction of its own name
    (way_by_name); an event with a direction is the up-and-down scene with the named objects' identity where its domain allows it (q4, CO2), and whatever the
    scene cannot draw is the name row of the headline's two places. 12-04: on q6's table (no domain) the page opens on its lead chart, no chimney; a headline
    that names no place opens on the lead chart too."""
    REQ = {"main": {"table": "migr_asyappctza", "by": "citizen", "members": ["VE", "SY", "AF", "IQ", "TR"]}, "rows": [], "question": "q6"}

    def page(self, title, hl=None, members=("AF", "SY", "VE", "IQ")):
        return {"title": title, "style": {"smallmult": {"highlight": hl}} if hl else {}, "arc": {"findings": {"took": "opposite"}},
                "sections": [{"id": "a", "picture": {"subject": {"look": "etch", "members": [{"code": c, "value": 1.0} for c in members]}, "caption": []}}]}

    ENERGY = {"main": {"table": "nrg_bal_peh", "by": "geo", "members": ["DE", "FR", "IT", "ES", "PL"]}, "rows": [], "question": "q"}

    def test_q6_off_every_domain_opens_on_its_lead_chart_and_the_child_draws_nothing(self):
        sub = FN.scene_pick(self.REQ, self.page("{sm0_ve.t}以来，{name.VE}涨了 {dhi}，{name.SY}却降了 {dlo}"))["sections"][0]["picture"]["subject"]
        self.assertEqual((sub["template"], sub["lit"], sub["others"], sub["family"]), ("lead_chart", ["VE"], [], None))
        import test_illus_hero_lead_scene as TH
        r = TH.ask({"width": 1440, "accent": "#081F5C", "subject": sub}); self.assertEqual(r.get("code"), "not_drawn", r); self.assertNotIn("svg", r)

    def test_the_same_headline_on_an_energy_table_is_the_up_scene_with_identity(self):
        sub = FN.scene_pick(self.ENERGY, self.page("{sm0_de.t}以来，{name.DE}涨了 {dhi}，{name.FR}却降了 {dlo}"))["sections"][0]["picture"]["subject"]
        self.assertEqual((sub["template"], sub["lit"], sub["others"][0], sub["direction"], sub["identity"], sub["contrast"]), ("event_up_down", ["DE"], "FR", "up", "landmarks", ["FR"]))
        import lead_scene as L
        self.assertEqual(L.build(sub, "#081F5C")["template"], "event_up_down/plant")

    def test_a_red_faller_on_an_energy_table_takes_down_and_the_child_draws_the_two_named_places_only(self):
        """the <=2-country event page: the scene cannot draw a red faller, the child draws the name row of the two places the headline names, not the members."""
        sub = FN.scene_pick(self.ENERGY, self.page("{sm0_de.t}以来，{name.DE}涨了 {dhi}，{name.FR}却降了 {dlo}", hl="FR", members=("IT", "ES", "PL")))["sections"][0]["picture"]["subject"]
        self.assertEqual((sub["lit"], sub["direction"], sub["template"]), (["FR"], "down", "event_up_down"))
        self.assertGreater(len(sub["others"]), 2)
        import test_illus_hero_lead_scene as TH
        r = TH.ask({"width": 1440, "accent": "#081F5C", "subject": sub}); self.assertTrue(r["scene"].startswith("identity_row"), r); self.assertEqual(r["composition"]["fell_from"], "event_up_down")
        self.assertEqual((r["composition"]["lit"], r["composition"]["others"]), (["FR"], ["DE"]))

    def test_q4_one_up_one_down_is_the_up_scene_not_the_domain_template(self):
        req, comp = page(TSF.column_q4, ["rank", "movers", "level"]); sub = pic_of(comp)["subject"]
        self.assertEqual((sub["template"], sub["lit"], sub["others"][0], sub["direction"], sub["identity"], sub["family"]), ("event_up_down", ["CHN"], "USA", "up", "landmarks", "co2"))
        import lead_scene as L
        self.assertEqual(sub["contrast"], ["USA"])      # the two-subject page: the US its own colour (the ink)
        b = L.build(sub, "#081F5C"); s = b["svgs"]["scene"]; self.assertIn("skyline:pudong", s); self.assertIn("skyline:manhattan", s); self.assertNotIn("flag", s)      # one side building, one taken down
        self.assertTrue([p for p in b["scene"].pieces if p["role"] == "contrast"])

    def test_a_single_direction_event_without_a_way_keeps_its_domain_template(self):
        s = FN.scene_subject("opposite", "nrg_ind_ren", ["SE"], ["FI"], None, "q"); self.assertIn(s["template"], FN.scene_family("nrg_ind_ren")["templates"]); self.assertEqual(s["identity"], "none")
        s = FN.scene_subject("catch_up", "nrg_ind_ren", ["SE"], ["FI"], "up", "q"); self.assertEqual((s["template"], s["direction"], s["identity"]), ("event_up_down", "up", "landmarks"))
        s = FN.scene_subject("few_against", "nrg_ind_ren", ["SE"], ["FI"], "down", "q"); self.assertEqual((s["template"], s["direction"]), ("event_up_down", "down"))

    def test_two_directions_with_no_place_named_open_on_the_lead_chart(self):
        comp = self.page("{sm0_x.t}以来，{name.fossil}涨了 {dhi}，{name.coal}却降了 {dlo}")
        sub = FN.scene_pick({**self.REQ, "main": {"table": "nrg_bal_peh", "by": "siec", "members": ["DE", "FR"]}}, comp)["sections"][0]["picture"]["subject"]
        self.assertEqual((sub["look"], sub["template"]), ("scene", "lead_chart"))


Q4_STORED = os.environ.get("PJ004_Q4_STORED", "")   # a saved q4 story run's request.json; none set: the test that reads it is skipped


class Columns(unittest.TestCase):
    """(12-04, the q4 judges: the US 13.6 drawn four levels, China 9.3 nine) the up-and-down scene's two columns: each side's levels its last value over the larger
    last value times max (7), its moved levels its change in the same step, counted from the facts named beside them (the headline's change of each side, a minus
    of two value facts of that place); where that cannot be drawn in proportion, no columns (the building and the taking down alone)."""
    FACTS = {"dhi": {"op": "minus", "a": "e_cn", "b": "s_cn"}, "dlo": {"op": "minus", "a": "s_us", "b": "e_us"},
             "e_cn": {"table": "t", "filter": {"c": "CN"}, "time": "2024"}, "s_cn": {"table": "t", "filter": {"c": "CN"}, "time": "2016"},
             "e_us": {"table": "t", "filter": {"c": "US"}, "time": "2024"}, "s_us": {"table": "t", "filter": {"c": "US"}, "time": "2016"}}
    SUB = {"template": "event_up_down", "direction": "up", "lit": ["CN"], "others": ["US", "DE"]}

    def cols(self, v, facts=None):
        return FN.scene_columns({"title": "{name.CN}涨了 {dhi}，{name.US}却降了 {dlo}", "facts": facts or self.FACTS}, self.SUB, v.get)

    def test_q4_s_values_give_seven_and_five_levels_one_moved_each(self):
        c = self.cols({"e_cn": 9.3, "s_cn": 7.7, "e_us": 13.6, "s_us": 15.5})
        self.assertEqual(c, {"max": 7, "sides": [{"code": "US", "end": "fact:e_us", "change": "fact:dlo", "levels": 7, "moved": 1},
                                                 {"code": "CN", "end": "fact:e_cn", "change": "fact:dhi", "levels": 5, "moved": 1}]})

    def test_the_stored_q4_run_counts_again_from_its_facts(self):
        if not os.path.exists(Q4_STORED): self.skipTest("no stored q4 run")
        r = json.load(open(Q4_STORED, encoding="utf-8")); spec = r["knobs"]["spec"]; v = {x["key"]: x["v"] for x in r["facts"]}
        sub = {"template": "event_up_down", "direction": "up", "lit": ["CHN"], "others": ["USA"]}
        c = FN.scene_columns(spec, sub, v.get)
        self.assertEqual([(x["code"], x["levels"], x["moved"]) for x in c["sides"]], [("USA", 7, 1), ("CHN", 5, 1)])
        big = max(v[x["end"][5:]] for x in c["sides"])
        for x in c["sides"]:      # layer 1's count again: every level from the named facts alone
            d = spec["facts"][x["change"][5:]]
            self.assertEqual(x["levels"], int(v[x["end"][5:]] / (big / c["max"]) + 0.5)); self.assertEqual(x["moved"], int(abs(v[d["a"]] - v[d["b"]]) / (big / c["max"]) + 0.5))

    def test_a_second_shape_more_levels_moved(self):
        c = self.cols({"e_cn": 40.0, "s_cn": 20.0, "e_us": 30.0, "s_us": 42.0})
        self.assertEqual([(x["levels"], x["moved"]) for x in c["sides"]], [(5, 2), (7, 4)])

    def test_no_columns_where_they_cannot_be_drawn_in_proportion(self):
        base = {"e_cn": 9.3, "s_cn": 7.7, "e_us": 13.6, "s_us": 15.5}
        for why, v in (("a value missing", dict(base, e_us=None)), ("a last value 0", dict(base, e_cn=0.0, s_cn=-1.0)), ("a ratio past max/min", dict(base, e_cn=1.0, s_cn=0.2)),
                       ("a change under half a level", dict(base, s_cn=9.0)), ("the riser fell", dict(base, s_cn=10.0)), ("the riser built more than it holds", dict(base, e_cn=4.0, s_cn=-6.0))):
            self.assertIsNone(self.cols(v), why)
        self.assertIsNone(self.cols(base, {k: x for k, x in self.FACTS.items() if k != "dlo"}))      # no change fact of the US
        self.assertIsNone(FN.scene_columns({"title": "", "facts": self.FACTS}, dict(self.SUB, template="refinery"), base.get))
        self.assertIsNone(FN.scene_columns({"title": "", "facts": self.FACTS}, dict(self.SUB, direction="down"), base.get))

    def test_the_q4_fixture_page_carries_its_columns_and_the_child_draws_them(self):
        req, comp = page(TSF.column_q4, ["rank", "movers", "level"]); sub = pic_of(comp)["subject"]
        c = sub["columns"]; facts = comp["facts"]
        self.assertEqual([x["code"] for x in c["sides"]], [sub["others"][0], sub["lit"][0]])
        val = lambda k: FN.row_value(req["rows"], facts[k])
        big = max(val(x["end"][5:]) for x in c["sides"])
        for x in c["sides"]: self.assertEqual(x["levels"], int(val(x["end"][5:]) / (big / c["max"]) + 0.5), x)
        import lead_scene as L
        self.assertIn("svg", L.draw(sub, 1440, "#081F5C", None))


def valid_picture(test, composed, label):
    pic = pic_of(composed)
    test.assertIsNotNone(pic, f"{label}: no opening picture")
    sub = pic.get("subject")
    test.assertIsInstance(sub, dict, label)
    if sub.get("look") == "scene":
        test.assertLessEqual(set(sub), KEYS | {"accent", "columns"}, label); test.assertIn(sub["template"], TEMPLATES, label); test.assertTrue(sub["lit"] or sub["template"] == "lead_chart", label)
    else:
        test.assertEqual(sub.get("look"), "etch", label); test.assertTrue(sub.get("members"), label)
    return sub


class NeverNoPicture(unittest.TestCase):
    """12-03 run-q3-184739: the composition page on nrg_bal_peh (no piece set: the child draws the etching only) was given a scene and had no
    picture at all. With the real table-to-piece-set rule a page keeps its etching where the child would draw no scene."""

    def test_every_page_gets_a_valid_scene_or_the_lead_chart_never_none(self):
        import test_parts_story as TPS
        self.assertFalse(FN.SCENE["needs_piece_set"])
        for shape in ("q3", "q3_run", "q2_real"):
            req, _ = {**TPS.SHAPE_OF, **TPS.REAL_OF}[shape]()
            picks = [c["id"] for c in FN.candidates(req)[1]][:4]
            valid_picture(self, FN.compose({**req, "picks": picks}), shape)
        for mk, picks in ((TSF.column_q1, ["rank", "movers", "level", "map"]), (TSF.column_q4, ["rank", "movers", "level"])):
            valid_picture(self, page(mk, picks)[1], mk.__name__)

    def test_the_two_columns_differ(self):
        q1 = pic_of(page(TSF.column_q1, ["rank", "movers", "level", "map"])[1])["subject"]
        q4 = pic_of(page(TSF.column_q4, ["rank", "movers", "level"])[1])["subject"]
        self.assertEqual((q1["look"], q4["look"], q1["template"], q4["template"]), ("scene", "scene", "lead_chart", "event_up_down"))
        self.assertNotEqual((q1["template"], q1["family"], q1["lit"]), (q4["template"], q4["family"], q4["lit"]))

    def test_with_the_flag_on_a_table_no_piece_set_names_keeps_its_etching(self):
        FN.SCENE["needs_piece_set"] = True
        try:
            self.assertEqual(valid_picture(self, page(TSF.column_q4, ["rank", "movers", "level"])[1], "q4")["look"], "etch")
            self.assertEqual(valid_picture(self, page(TSF.column_q1, ["rank", "movers", "level", "map"])[1], "q1")["template"], "lead_chart")
        finally: FN.SCENE["needs_piece_set"] = False


if __name__ == "__main__":
    unittest.main()
