"""The lead scene's route in the opening illustration child (runtime/illus_hero/run_hero.py: a subject carrying look = scene is drawn by lead_scene.py, renderer name
lead_scene): same out-contract as the other renderers; a malformed subject is refused; a template with no picture is unavailable (not_drawn); identity_row draws no
scene object. Run: python3 -I -B scripts/test_illus_hero_lead_scene.py"""
import io
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
HERO = os.path.join(HERE, "..", "runtime", "illus_hero"); sys.path.insert(0, HERO)
import run_hero as R  # noqa: E402
import scene_pixel_checks as C  # noqa: E402

SCENE_PARTS = ("thermal_plant", "tower_crane", "tanker_ship", "distillation", "oil_tank", "wind_turbine", "solar_array", "chimney_ring")


def ask(inp):
    old = sys.stdin, sys.stdout
    sys.stdin, sys.stdout = io.StringIO(json.dumps(inp) + "\n"), io.StringIO()
    try: R.serve(); return json.loads(sys.stdout.getvalue())
    finally: sys.stdin, sys.stdout = old


def req(subject, **kw): return {"width": 1440, "subject": {"look": "scene", "lit": ["FR"], "others": ["DE"], "family": None, "direction": None, "seed": 0, "identity": "landmarks", **subject}, **kw}


class LeadSceneRoute(unittest.TestCase):
    def test_renderer_of_names_the_lead_scene_and_not_the_node_scene(self):
        self.assertEqual(R.renderer_of(req({"template": "cooling_towers"})), "lead_scene")
        self.assertEqual(R.renderer_of({"subject": {"look": "etch", "kind": "tally", "members": []}}), "etch")      # the etching's route is untouched
    def test_every_template_answers_the_out_contract(self):
        for t, extra in (("event_up_down", {"lit": ["CN"], "others": ["US"], "direction": "up"}), ("island_plant", {}), ("refinery", {}), ("aerial_intake", {"others": ["AF", "VE"]}),
                         ("cooling_towers", {"others": ["EU", "DE"]}), ("identity_row", {"others": ["DE"]})):
            r = ask(req({"template": t, **extra}, accent="#D4A017"))
            self.assertNotIn("refused", r, (t, r)); self.assertNotIn("unavailable", r, (t, r))
            self.assertTrue(r["svg"].startswith('<g transform="scale(1.00000)">') and r["svg"].endswith("</g>"), t); self.assertNotIn("<svg", r["svg"]); self.assertNotIn("<text", r["svg"])
            self.assertEqual(C.hero_faults(r["svg"]), [], t); self.assertEqual(r["w"], 1440.0); self.assertEqual(r["dropped"], []); self.assertTrue(r["scene"].startswith(t))
            self.assertIn("total", r["seconds"]); self.assertEqual(r["composition"]["renderer"], "lead_scene"); self.assertEqual(r["composition"]["template"], t)
    def test_width_scales_the_picture(self):
        r = ask(dict(req({"template": "island_plant"}, accent="#D4A017"), width=720)); self.assertTrue(r["svg"].startswith('<g transform="scale(0.50000)">')); self.assertEqual((r["w"], r["h"]), (720.0, 280.0))
    def test_malformed_subject_is_refused(self):
        for bad in ({"template": "harbour"}, {"template": "island_plant", "value": 59}, {"template": "island_plant", "lit": "FR"}, {"template": "island_plant", "seed": -2},
                    {"template": "island_plant", "identity": "flag_bg"}, {"template": "island_plant", "direction": "left"}, {"template": "island_plant", "lit": ["f r"]}):
            r = ask(req(bad)); self.assertIn("refused", r, bad); self.assertNotIn("svg", r)
        self.assertIn("refused", ask(dict(req({"template": "island_plant"}), width=100))); self.assertIn("refused", ask(dict(req({"template": "island_plant"}), width="1440")))
        self.assertIn("refused", ask(dict(req({"template": "island_plant"}), accent="red")))
        self.assertIn("refused", ask({"width": 1440, "subject": ["scene"]}))
    def test_the_lead_chart_and_a_long_name_row_are_unavailable_not_drawn_never_a_row_of_members(self):
        """(12-04) the lead chart opens the page (no picture, no name row standing in); a name row of more than the headline's two places is not drawn."""
        for s in ({"template": "lead_chart", "others": []}, {"template": "lead_chart", "lit": [], "others": []}, {"template": "identity_row", "others": ["DE", "IT"]}):
            r = ask(req(s)); self.assertEqual(r.get("code"), "not_drawn", (s, r)); self.assertNotIn("svg", r)
    def test_no_page_red_code_is_unavailable_not_drawn(self):
        for s in ({"template": "island_plant", "lit": []}, {"template": "event_up_down", "lit": [], "others": ["US"], "direction": "up"}, {"template": "identity_row", "lit": []}):
            r = ask(req(s)); self.assertEqual(r.get("code"), "not_drawn", (s, r)); self.assertIn("unavailable", r); self.assertNotIn("svg", r)
    def test_a_scene_with_no_picture_falls_back_to_the_name_row_of_its_codes(self):
        """The fallback chain (12-03, q6: the scene needed a direction, the strip had no piece set, the page had no opening): a template that cannot draw the
        subject gives way to the name row of the places its headline names (the red one, the two-subject page's second: 12-04), its composition saying which
        template fell and why; nothing else changes."""
        import lead_scene as L
        for s in ({"template": "event_up_down", "lit": ["CN"], "others": ["US"], "direction": "down"}, {"template": "event_up_down", "lit": ["CN"], "others": ["US"], "direction": None},
                  {"template": "event_up_down", "lit": ["CN"], "others": [], "direction": "up"}, {"template": "island_plant", "lit": ["FR", "DE"], "others": []},
                  {"template": "aerial_intake", "others": []}, {"template": "event_up_down", "lit": ["fossil"], "others": [], "direction": None, "identity": "none"}):
            r = ask(req(s, accent="#081F5C")); self.assertNotIn("unavailable", r, (s, r)); self.assertNotIn("refused", r, (s, r))
            self.assertTrue(r["scene"].startswith("identity_row"), r["scene"]); self.assertEqual(r["composition"]["template"], "identity_row")
            self.assertEqual(r["composition"]["fell_from"], s["template"]); self.assertTrue(r["composition"]["fell_why"])
            self.assertEqual(C.hero_faults(r["svg"]), [], s); self.assertNotIn("<text", r["svg"])
            full = req(s, accent="#081F5C")["subject"]
            self.assertEqual(r["svg"], L.draw(L.fell_back(full), 1440, "#081F5C", None)["svg"])
    def test_q6_two_directions_the_riser_scene_else_the_name_row(self):
        """q6 (asylum applications by citizenship, 12-03 run): the headline names Venezuela up and Syria down; asked with the riser's direction the scene is drawn;
        asked as the run asked it (no direction) or for the faller (down), the name row of the same codes is the opening."""
        q6 = {"template": "event_up_down", "lit": ["VE"], "others": ["SY", "AF", "BD", "CD", "CO", "EG", "ER", "GE", "GN", "HT", "IQ", "MA", "ML", "PE", "PK", "SD", "SO", "TR", "UA"], "family": None}
        up = ask(req(dict(q6, direction="up"), accent="#081F5C")); self.assertTrue(up["scene"].startswith("event_up_down/plant"), up.get("scene")); self.assertNotIn("fell_from", up["composition"])
        for way in (None, "down"):
            r = ask(req(dict(q6, direction=way, identity="none"), accent="#081F5C")); self.assertTrue(r["scene"].startswith("identity_row"), r); self.assertEqual(r["composition"]["fell_from"], "event_up_down")
    def test_identity_row_has_no_scene_objects(self):
        import lead_scene as L
        r = L.build({"look": "scene", "template": "identity_row", "lit": ["IN"], "others": ["BR"], "seed": 0}, "#D4A017")
        self.assertEqual({p["name"] for p in r["scene"].pieces} & {"thermal_plant", "tower_crane", "tanker_ship", "distillation", "oil_tank", "wind_turbine", "solar_array", "chimney_ring", "cooling_tower_side", "box_top", "reactor_dome"}, set())
        reply = ask(req({"template": "identity_row", "lit": ["IN"], "others": ["BR"]}, accent="#D4A017")); self.assertLess(len(reply["svg"]), 60000)      # landmarks and dots only: small
    def test_the_page_accent_is_the_default(self):
        r = ask(req({"template": "island_plant"})); self.assertIn("svg", r)
        r2 = ask(req({"template": "island_plant", "accent": "#D4A017"})); self.assertIn("#d4a017", r2["svg"])
    def test_same_request_same_bytes_and_no_value_read(self):
        a = ask(req({"template": "cooling_towers"}, accent="#081F5C")); b = ask(req({"template": "cooling_towers"}, accent="#081F5C")); self.assertEqual(a["svg"], b["svg"])
    def test_the_default_set_draws_the_lead_scene_and_names_it_default(self):
        for t, extra in (("event_up_down", {"lit": ["CN"], "others": ["US"], "direction": "up"}), ("identity_row", {"others": ["DE"]})):
            r = ask(dict(req({"template": t, **extra}, accent="#081F5C"), set="default"))
            self.assertNotIn("unavailable", r, (t, r)); self.assertNotIn("refused", r, (t, r)); self.assertTrue(r["scene"].endswith(".default") and r["scene"].startswith(t), r["scene"])
            self.assertEqual(C.hero_faults(r["svg"]), [], t); self.assertNotIn("var(", r["svg"]); self.assertNotIn("<text", r["svg"])
            self.assertEqual(r["svg"], ask(req({"template": t, **extra}, accent="#081F5C"))["svg"])      # the same picture as without the set
            self.assertFalse(ask(req({"template": t, **extra}, accent="#081F5C"))["scene"].endswith(".default"))
    def test_the_default_set_still_refuses_every_other_renderer_but_the_etch(self):
        for inp in ({"width": 1440, "tags": ["wind", "solar"], "hero": "wind", "set": "default"},
                    {"width": 1440, "set": "default", "family": "energy", "subject": {"members": [{"code": "DE", "value": 1.0}, {"code": "FR", "value": 2.0}, {"code": "IT", "value": 3.0}], "rule": {"op": "top", "k": 1}, "declared": {"count": 1, "total": 3}}}):
            r = ask(inp); self.assertEqual(r.get("code"), "not_drawn", r)
    def test_a_drawn_reply_says_what_it_counts_for_layer_1(self):
        """(12-04) every drawn reply carries `counted` (Rust keeps it as knobs.drawn.illus_hero.counted; next_facts scene_recheck counts it again from the
        rows): the up-and-down scene drawn with its columns gives the columns and the two codes they stand for; drawn without columns, a scene of another
        template, and a name row standing in for a scene that fell give {} (they count nothing); a tally lit under a rule gives its members, rule and the
        count this child lit, whatever the subject declared; a refused or unavailable reply has none."""
        cols = {"max": 7, "sides": [{"code": "US", "end": "fact:us1", "change": "fact:us_ch", "levels": 7, "moved": 1},
                                    {"code": "CN", "end": "fact:cn1", "change": "fact:cn_ch", "levels": 5, "moved": 2}]}
        up = {"template": "event_up_down", "lit": ["CN"], "others": ["US"], "direction": "up"}
        r = ask(req(dict(up, columns=cols), accent="#081F5C")); self.assertNotIn("refused", r, r)
        self.assertTrue(r["scene"].startswith("event_up_down/plant"), r["scene"])
        self.assertEqual(r["counted"], {"columns": cols, "lit": ["CN"], "others": ["US"]})
        self.assertEqual(ask(req(up, accent="#081F5C"))["counted"], {})
        self.assertEqual(ask(req({"template": "island_plant"}, accent="#081F5C"))["counted"], {})
        fell = ask(req({"template": "event_up_down", "lit": ["CN"], "others": ["US"], "direction": None}, accent="#081F5C"))
        self.assertEqual(fell["composition"]["fell_from"], "event_up_down"); self.assertEqual(fell["counted"], {})
        self.assertNotIn("counted", ask(req({"template": "lead_chart", "others": []})))
        ms = [{"code": c, "value": v} for c, v in (("A", 1.0), ("B", 2.0), ("C", 3.0), ("D", 4.0), ("E", 5.0))]
        tally = {"width": 1440, "subject": {"look": "etch", "kind": "tally", "members": ms, "rule": {"op": "ge", "ref": 3.0}, "declared": {"count": 3, "total": 5}}}
        self.assertEqual(R.counted_of(tally, "etch", {}), {"members": ms, "rule": {"op": "ge", "ref": 3.0}, "declared": {"count": 3, "total": 5}})
        series = {"width": 1440, "subject": {"series": [{"t": t, "value": 1.0} for t in range(2015, 2021)], "split": 2018, "declared": {"count": 3, "total": 6}}}
        self.assertEqual(R.counted_of(series, "3d", {})["declared"], {"count": 3, "total": 6})
        self.assertEqual(R.counted_of({"width": 1440, "subject": {"members": ms}}, "3d", {}), {})      # a rank's members, no rule: nothing declared to count
    def test_the_other_routes_still_refuse_an_unknown_look(self):
        r = ask({"width": 1440, "subject": {"look": "fresco", "members": []}, "family": "energy"}); self.assertIn("refused", r)


if __name__ == "__main__":
    unittest.main(verbosity=1)
