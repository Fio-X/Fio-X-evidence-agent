"""Self-test of the leaf registry (runtime/leaves_py/knobs.json): it is what runtime/leaves_py/knobs.py writes from the
prototype's KNOBS and pages today, and the writer stops on a knob whose kind it would have to guess or a page number
off its range.
Run: python3 -I -B scripts/test_leaves_knobs.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime", "leaves_py"))
import knobs  # noqa: E402


class Registry(unittest.TestCase):
    def test_the_file_is_what_the_writer_writes(self):
        with open(knobs.OUT, encoding="utf-8") as f:
            self.assertEqual(f.read(), knobs.text(), "knobs.json is stale: run python3 -I -B runtime/leaves_py/knobs.py")

    def test_a_knob_of_no_plain_kind_stops_the_writer(self):
        for t in [(2, ("a", "b"), "x"), ("a", (1, 2, 3), "x"), ("c", ("a", "b"), "x"), (True, (0, 1, 1), "x"),
                  (5, (0, 3, 1), "x"), (1, (0, 3, 0), "x"), (1, (3, 0, 1), "x"), ("DE", None, "x"), (0, None, "x")]:
            with self.assertRaises(SystemExit):
                knobs.knob("n", "k", t)
        self.assertEqual(knobs.knob("n", "k", ("", None, "x")), dict(name="k", default="", codes=True, what="x"))

    def test_each_legacy_node_says_where_it_reads(self):
        self.assertEqual(set(knobs.READS), set(knobs.prod.LEGACY))

    def test_a_page_word_joins_its_knob_with_its_source_and_a_page_number_must_fit(self):
        nodes = knobs.table()["nodes"]
        knobs.take(nodes, [dict(node="base", knob="sea", value="#010101", at="p.json hero.data.sea")])
        sea = next(k for k in nodes["base"]["knobs"] if k["name"] == "sea")
        self.assertEqual((sea["options"][-1], sea["pages"]["#010101"]), ("#010101", ["p.json hero.data.sea"]))
        for knob, value in [("bw", 2.5), ("bw", 0.55), ("bw", "#fff"), ("sea", 3), ("glow", 1)]:
            with self.assertRaises(SystemExit):
                knobs.take(nodes, [dict(node="base", knob=knob, value=value, at="p.json")])


    def test_a_recipe_holds_what_its_nodes_eat_and_exposes_only_real_knobs(self):
        t = knobs.table()
        self.assertEqual([r["name"] for r in t["recipes"]], ["total_columns", "scmp", "ring", "composition_story", "composition_steps", "composition", "page_story", "page_short3", "page_named", "one_line", "change", "change_bars", "column", "ranked_bars", "flow", "block_ranks"])
        ring = next(r for r in knobs.RECIPES if r["name"] == "ring")
        for bad in [dict(ring, eats=["annual"]), dict(ring, layers=["map", "pie"]), dict(ring, exposes=["ring.glow"]),
                    dict(ring, same_measure=[["map", "pie"]]), dict(ring, same_measure=[["map", "map"]])]:
            with self.assertRaises(SystemExit):
                self._with(bad, t)

    def test_a_column_frame_recipe_declares_its_pages_main_layer(self):
        t = knobs.table()
        self.assertEqual({r["name"]: r.get("main") for r in t["recipes"]},
                         dict(total_columns="total_columns", scmp=None, ring=None, composition_story=None, composition_steps="waterfall", composition="stacked100", page_story=None, page_short3=None, page_named=None, one_line="line", change="bars", change_bars="bars", column="bars", ranked_bars="bars", flow="sankey", block_ranks="rank_lines"))
        self.assertEqual(knobs.run.MAIN, dict(total_columns="total_columns", column="bars", change="bars", flow="sankey", composition_steps="waterfall", composition="stacked100", one_line="line", ranked_bars="bars",
                                              change_bars="bars", block_ranks="rank_lines"))
        flow = next(r for r in knobs.RECIPES if r["name"] == "flow")
        ring = next(r for r in knobs.RECIPES if r["name"] == "ring")
        for bad in [dict(flow, main="bars"), {k: v for k, v in flow.items() if k != "main"}, dict(flow, layers=[]), dict(ring, main="map")]:
            with self.assertRaises(SystemExit) as e:
                self._with(bad, t)
            self.assertIn("main", str(e.exception))

    def test_a_shape_condition_comes_after_the_ones_it_reads(self):
        t = knobs.table()
        column = next(r for r in knobs.RECIPES if r["name"] == "column")
        self.assertEqual((column["layers"], t["groups"]["column"]),
                         (["bars", "leader_notes"], ["bignums", "bars", "section_head", "rankbar", "bubbles", "bubble_key", "leader_notes", "sankey", "stacked100", "line", "rank_lines", "dumbbell", "waterfall", "waffle", "stacked_area", "gap_axis", "winners_losers", "event_chain", "target_path", "pair_bars", "thesis_claims", "risk_notes", "small_multiples", "member_map", "change_dots", "rank_slope", "tile_map", "unit_grid", "glyph_row", "dot_strip", "nested_circles", "rank_steps", "scatter_diag", "change_diverge", "slope_open", "dumbbell_open", "tier_map_open", "ladder_open", "total_columns"]))
        for eats in (["annual", "last_year", "one_place", "one_unit"], ["annual", "one_unit", "monthly_companion", "hub_origin"]):
            with self.assertRaises(SystemExit) as e:
                self._with(dict(column, layers=[], eats=eats), t)
            self.assertIn("name it before", str(e.exception))
        # two_ends reads the last year, which reads the place: named before it, or it can only refuse
        change = next(r for r in knobs.RECIPES if r["name"] == "change")
        self.assertEqual(change["eats"][-2:], ["last_year", "two_ends"])
        with self.assertRaises(SystemExit) as e:
            self._with(dict(change, layers=[], eats=["annual", "one_place", "two_ends", "last_year"]), t)
        self.assertIn("name it before", str(e.exception))

    def test_a_recipe_that_draws_the_bubbles_draws_their_key_right_after_them(self):
        # knobs.WITH: the key to the circles comes with the bubbles in every recipe that draws them (column and change), right
        # after them, and in none that does not (scmp, ring); it eats what the bubbles eat; a recipe naming it itself refuses
        t = knobs.table()
        layers = {r["name"]: r["layers"] for r in t["recipes"]}
        for name, ls in layers.items():
            if "bubbles" in ls: self.assertEqual(ls[ls.index("bubbles") + 1], "bubble_key", name)
            else: self.assertNotIn("bubble_key", ls, name)
        # the column page has no map since v5 item 2 (11-13), the change page none since 11-22: no circles, no key
        self.assertEqual((layers["column"], layers["change"]), (["bars", "leader_notes"], ["bars", "leader_notes"]))
        self.assertEqual((layers["scmp"], layers["ring"]), (["map", "strip", "bignums", "notes"], ["map", "ring", "callouts", "legend", "inset"]))
        self.assertEqual(t["nodes"]["bubble_key"]["eats"], t["nodes"]["bubbles"]["eats"])
        self.assertEqual([k["name"] for k in t["nodes"]["bubble_key"]["knobs"]], ["size", "count", "width"])
        column = next(r for r in knobs.RECIPES if r["name"] == "column")
        with self.assertRaises(SystemExit) as e:
            self._with(dict(column, layers=["bars", "bubbles", "bubble_key", "leader_notes"]), t)
        self.assertIn("which its layers bring (WITH)", str(e.exception))

    def test_every_layer_of_every_recipe_is_asked_or_prints_only(self):
        t = knobs.table()
        for r in t["recipes"]:
            knobs.none_left(r)
            print("recipe", r["name"], "external", r.get("external", []), "prints only", [l for l in r["layers"] if l not in r.get("external", [])])
        scmp = next(r for r in t["recipes"] if r["name"] == "scmp")
        with self.assertRaises(SystemExit) as e:
            knobs.none_left(dict(scmp, external=["strip", "bignums", "notes"]))
        self.assertIn("layers ['map'] are neither bound external", str(e.exception))

    def test_every_recipe_answers_one_relation_and_no_recipe_stands_on_map_points(self):
        t = knobs.table()
        self.assertEqual({r["name"]: r.get("relation") for r in t["recipes"]},
                         dict(total_columns=None, scmp="Flow", ring="Flow", composition_story="Composition", composition_steps="Composition", composition="Composition", page_story="Change", page_short3="Change", page_named="Change", one_line="Change",
                              change="Change", change_bars="Change", column="Ranking", ranked_bars="Ranking", flow="Flow",
                              block_ranks="Ranking"))
        # only a blocks-only recipe that eats one_total answers no relation (a total block, picked by its rows' shape)
        tc = next(r for r in knobs.RECIPES if r["name"] == "total_columns")
        flow = next(r for r in knobs.RECIPES if r["name"] == "flow")
        for bad in [dict(tc, blocks_only=False), dict(tc, relation=None), {k: v for k, v in flow.items() if k != "relation"},
                    dict({k: v for k, v in flow.items() if k != "relation"}, blocks_only=True)]:
            with self.assertRaises(SystemExit) as e:
                self._with(bad, t)
            self.assertIn("relation", str(e.exception))
        # the column and change notes stand at the bars (11-22), so no recipe asks for map points and an aggregate with none
        # stays on those pages; change_bars and ranked_bars, tried after them, eat and pick the same and are reached by none
        by = {r["name"]: r for r in t["recipes"]}
        self.assertEqual([r["name"] for r in t["recipes"] if "points" in r], [])
        for name in ("column", "change"):
            self.assertIn("leader_notes", by[name]["external"])
        self.assertEqual((by["ranked_bars"]["eats"], by["ranked_bars"]["picks"]), (by["column"]["eats"], by["column"]["picks"]))
        self.assertEqual((by["change_bars"]["eats"], by["change_bars"]["picks"]), (by["change"]["eats"], by["change"]["picks"]))
        names = [r["name"] for r in t["recipes"]]
        self.assertEqual(names.index("change_bars"), names.index("change") + 1)
        column = next(r for r in knobs.RECIPES if r["name"] == "column")
        for bad in [{k: v for k, v in column.items() if k != "relation"}, dict(column, relation="Level")]:
            with self.assertRaises(SystemExit) as e:
                self._with(bad, t)
            self.assertIn("relation", str(e.exception))

    def test_a_recipe_wants_only_words_of_the_closed_list_on_a_short_page_it_can_widen(self):
        t = knobs.table()
        # two recipes want rows (12-06): the named field page_named (its main widened) and page_short3 (the field beside its main of
        # two or three named places, members_max keeping the main theirs), all_places each; the field is written only where declared
        self.assertEqual([r["name"] for r in t["recipes"] if "wants" in r], ["page_short3", "page_named"])
        for name in ("page_short3", "page_named"):
            self.assertEqual(next(r for r in t["recipes"] if r["name"] == name)["wants"], ["all_places"], name)
        self.assertEqual(next(r for r in t["recipes"] if r["name"] == "page_short3")["without"]["members_max"], 3)
        story = next(r for r in knobs.RECIPES if r["name"] == "page_story")
        for good in (["all_places"], ["all_places", "parent_aggregates"], ["all_places", {"history_years": 10}],
                     [{"history_years": 30}, "all_places"]):
            self._with(dict(story, wants=good), t)
        flow = next(r for r in knobs.RECIPES if r["name"] == "flow")
        tc = next(r for r in knobs.RECIPES if r["name"] == "total_columns")
        for bad, why in [
            (dict(story, wants="all_places"), "a list of"),
            (dict(story, wants=[]), "a list of"),
            (dict(story, wants=["every_place"]), "is none of"),
            (dict(story, wants=[{"history_years": 10, "x": 1}]), "is none of"),
            (dict(story, wants=["all_places", "all_places"]), "named twice"),
            (dict(story, wants=["parent_aggregates"]), "holds it"),
            (dict(story, wants=[{"history_years": 10}]), "holds it"),
            (dict(story, wants=["all_places", {"history_years": 1}]), "from 2 to 30"),
            (dict(story, wants=["all_places", {"history_years": 31}]), "from 2 to 30"),
            (dict(story, wants=["all_places", {"history_years": True}]), "from 2 to 30"),
            (dict(story, wants=["all_places", {"companion": "Change"}]), "not fetched by layer 1 yet"),
            (dict(story, wants=["all_places", {"companion": "Level"}]), "names one of"),
            (dict(flow, wants=["all_places"]), "one_place"),
            (dict({k: v for k, v in story.items() if k != "without"}, wants=["all_places"]), "member minimum"),
            (dict(tc, wants=["all_places"]), "wants"),
        ]:
            with self.assertRaises(SystemExit) as e:
                self._with(bad, t)
            self.assertIn(why, str(e.exception), bad["wants"])

    def test_a_without_may_name_the_most_members_no_smaller_than_its_least(self):
        t = knobs.table()
        self.assertEqual({r["name"]: r["without"].get("members_max") for r in t["recipes"] if "without" in r},
                         dict(composition_story=None, page_story=None, page_short3=3, page_named=None))
        story = next(r for r in knobs.RECIPES if r["name"] == "page_story")
        w = story["without"]
        for good in (8, 9, 40):
            self._with(dict(story, without=dict(w, members_max=good)), t)
        for bad in (7, 0, 8.0, True, "8", None):
            with self.assertRaises(SystemExit) as e:
                self._with(dict(story, without=dict(w, members_max=bad)), t)
            self.assertIn("members_max", str(e.exception), bad)
        with self.assertRaises(SystemExit):
            self._with(dict(story, without=dict(w, members_most=9)), t)

    def _with(self, recipe, t):
        saved = knobs.RECIPES[:]
        knobs.RECIPES[:] = [recipe]
        try:
            knobs.recipes(t["nodes"], t["groups"])
        finally:
            knobs.RECIPES[:] = saved


if __name__ == "__main__":
    unittest.main()
