"""Self-test of the opening illustration's child (runtime/illus_hero/run_hero.py): the request is validated against the registry
(node.json) and resolved into a scene without Blender; two topics (a renewables story with a wind hero, a gas story with a valve
hero) resolve to different part lists, cameras and focus points; a wrong request is refused in words (unknown tag or knob, a hero
without its tag, a value outside its range, a bad width); a missing Blender answers `unavailable`, never an error;
every `unavailable` carries its reason code (env_missing, child_failed, not_drawn, no_parts) and the reply carries it too; with Blender
installed (skipped otherwise) one picture is drawn end to end and holds only the shapes a hero may hold, inside the deadline. The etching,
its bands and their quiet gate are in scripts/test_illus_hero_etch.py (one file over the full comparison's time limit split in two).
Run: python3 -I -B scripts/test_illus_hero.py"""
import ast
import importlib.util
import io
import subprocess
import json
import os
import re
import sys
import unittest
from xml.dom import minidom

HERE = os.path.dirname(os.path.abspath(__file__))
HERO = os.path.join(HERE, "..", "runtime", "illus_hero")
sys.path.insert(0, HERO)
import run_hero as R  # noqa: E402
sys.path.append(os.path.join(HERE, "..", "runtime", "leaves_py"))

RENEW = {"tags": ["wind", "solar", "hydro", "coal", "grid"], "hero": "wind", "width": 1140, "ground": "warm", "accent": "#1a9a6c"}
GAS = {"tags": ["gas", "grid", "coal"], "hero": "gas", "width": 1140, "ground": "cool", "accent": "#d9822b", "composition": {"relief": 0.5}}


def parts(scene): return [i["part"] for i in scene["items"]]


class Resolve(unittest.TestCase):
    def test_two_topics_two_scenes(self):
        a, pal_a, acc_a, _ = R.resolve(RENEW); b, pal_b, acc_b, _ = R.resolve(GAS)
        self.assertEqual(parts(a)[-1], "hero_turbine"); self.assertEqual(parts(b)[-1], "gas_valve_hero")
        self.assertIn("arch_dam", parts(a)); self.assertNotIn("arch_dam", parts(b)); self.assertNotIn("solar_array", parts(b)); self.assertNotIn("wind_turbine", parts(b))
        self.assertIn("coal_plant", parts(b)); self.assertIn("pylon", parts(b))
        self.assertNotEqual(pal_a, pal_b); self.assertEqual((acc_a, acc_b), ("#1a9a6c", "#d9822b"))
        self.assertEqual(b["relief"], 0.5); self.assertEqual(a["w"], 2880)
        self.assertEqual(len(a["hero"]["focus_local"]), 3)

    def test_focus_scale_scales_the_hero_only(self):
        big, *_ = R.resolve({**RENEW, "composition": {"focus_scale": 1.3}}); one, *_ = R.resolve(RENEW)
        hb, ho = big["items"][-1]["args"], one["items"][-1]["args"]
        self.assertAlmostEqual(hb["height"], ho["height"] * 1.3); self.assertEqual(big["items"][0], one["items"][0])

    def test_mirror_flips_x_and_yaw(self):
        m, *_ = R.resolve({**RENEW, "composition": {"reading_order": "right_to_left"}}); o, *_ = R.resolve(RENEW)
        self.assertTrue(m["mirror"]); self.assertEqual(m["camera"]["loc"][0], -o["camera"]["loc"][0])
        mp = next(i for i in m["items"] if i["part"] == "pylon"); op = next(i for i in o["items"] if i["part"] == "pylon")
        self.assertEqual(mp["at"][0], -op["at"][0]); self.assertEqual(mp["args"]["yaw"], -op["args"]["yaw"])
        mr = next(i for i in m["items"] if i["part"] == "reservoir")["args"]; orr = next(i for i in o["items"] if i["part"] == "reservoir")["args"]
        self.assertEqual((mr["x0"], mr["x1"]), (-orr["x1"], -orr["x0"]))

    def test_part_knob_override_is_taken_and_clamped(self):
        s, *_ = R.resolve({**RENEW, "parts": {"solar_array": {"rows": 2}}})
        self.assertEqual(next(i for i in s["items"] if i["part"] == "solar_array")["args"]["rows"], 2)
        with self.assertRaises(R.Refused): R.resolve({**RENEW, "parts": {"solar_array": {"rows": 40}}})

    def test_no_lead_keeps_the_panorama(self):
        a, *_ = R.resolve(RENEW); self.assertEqual(a["scene"], "panorama")

    def test_each_lead_has_its_own_scene(self):
        """The same table under different lead findings: a different hero place, camera or part list each time, and the same
        input gives the same scene twice (nothing random)."""
        seen = {}
        for lead, scene in R.REG["stories"]["angles"].items():
            s, *_ = R.resolve({**RENEW, "lead": lead}); again, *_ = R.resolve({**RENEW, "lead": lead})
            self.assertEqual(s, again); self.assertEqual(s["scene"], scene)
            key = json.dumps([s["camera"], s["hero"], parts(s)], sort_keys=True)
            seen.setdefault(scene, key); self.assertEqual(seen[scene], key)
        self.assertEqual(len(set(seen.values())), len(seen))
        self.assertGreaterEqual(len(seen), 5)

    def test_scene_heroes_and_parts(self):
        road, *_ = R.resolve({**RENEW, "lead": "path"}); rank, *_ = R.resolve({**RENEW, "lead": "rank"}); chain, *_ = R.resolve({**RENEW, "lead": "chain"})
        self.assertEqual(parts(road)[-1], "target_flag"); self.assertIn("track", parts(road)); self.assertIn("pylon", parts(road))
        self.assertEqual(road["items"][-1]["args"]["split"], "hero")
        self.assertEqual(parts(rank)[-1], "hero_turbine"); self.assertEqual(set(parts(rank)), {"wind_turbine", "hero_turbine", "track"})   # the row stands on one baseline
        self.assertEqual(set(parts(chain)), {"coal_plant", "pylon", "solar_array", "hero_turbine", "track"})   # the stations along one track
        need, *_ = R.resolve({**RENEW, "lead": "need"}); self.assertIn("target_flag", parts(need)[:-1])

    def test_a_scene_the_tags_cannot_hold_keeps_the_panorama(self):
        g, *_ = R.resolve({**GAS, "lead": "rank"}); self.assertEqual(g["scene"], "panorama"); self.assertEqual(parts(g)[-1], "gas_valve_hero")
        road, *_ = R.resolve({**GAS, "lead": "path"}); self.assertEqual(road["scene"], "road")   # the gas tables have a grid: the marker is no topic's
        name, _, why = R.pick_scene({**GAS, "lead": "rank"}, GAS["tags"]); self.assertEqual(name, "panorama"); self.assertIn("wind", why)

    def test_the_relief_a_request_gives_beats_the_scene(self):
        s, *_ = R.resolve({**RENEW, "lead": "rank"}); self.assertEqual(s["relief"], R.REG["scenes"]["lineup"]["relief"])
        s, *_ = R.resolve({**RENEW, "lead": "rank", "composition": {"relief": 1.2}}); self.assertEqual(s["relief"], 1.2)

    def test_mirror_flips_a_track(self):
        m, *_ = R.resolve({**RENEW, "lead": "path", "composition": {"reading_order": "right_to_left"}}); o, *_ = R.resolve({**RENEW, "lead": "path"})
        mt = next(i for i in m["items"] if i["part"] == "track")["args"]["points"]; ot = next(i for i in o["items"] if i["part"] == "track")["args"]["points"]
        self.assertEqual(mt, [[-x, y] for x, y in ot])

    def test_the_three_newer_angles_open_on_their_own_scenes_in_the_lagging_arc(self):
        """movers (who changed most) climbs the steps, overtake (who passed whom) lines the members up, tiles (one tile per member) lays out
        the atlas; each gives the same scene twice, keeps its leader dots, and all three are drawn on the lagging arc's ground."""
        want = {"movers": "steps", "overtake": "lineup", "tiles": "atlas"}
        with open(os.path.join(HERE, "..", "runtime", "leaves_py", "findings.py")) as f: src = f.read()
        arc_of = eval(re.search(r"^ARC_OF = (\{.*?\})\n", src, re.M | re.S).group(1))
        for lead, scene in want.items():
            s, *_ = R.resolve({**RENEW, "lead": lead}); again, *_ = R.resolve({**RENEW, "lead": lead})
            self.assertEqual(s, again); self.assertEqual(s["scene"], scene, lead)
            self.assertGreaterEqual(len([i for i in s["items"] if i.get("mark")]), 2, lead)
            self.assertEqual(arc_of[lead], "lagging")
        A = R.REG["stories"]["arc_grounds"]; pal = lambda lead: R.resolve({**RENEW, "lead": lead})[1]
        for lead in want: self.assertEqual(pal(lead), A["lagging"]["warm"], lead)   # the steps scene is the on-time story's too, but the movers' ground is the lagging one
        self.assertEqual(pal("need"), A["in_time"]["warm"])
        # every angle's ground arc (its own, else its scene's) is the arc the findings give the angle
        for lead, scene in R.REG["stories"]["angles"].items():
            self.assertEqual(R.REG["stories"].get("angle_arcs", {}).get(lead, R.REG["scenes"][scene]["arc"]), arc_of[lead], lead)

    def test_every_story_angle_has_a_scene(self):
        """The angles the findings child names (findings.py ANGLES) are the angles the registry maps, so no lead the flow sends is refused."""
        with open(os.path.join(HERE, "..", "runtime", "leaves_py", "findings.py")) as f: src = f.read()
        names = re.search(r"^ANGLES = \[(.*)\]$", src, re.M).group(1)
        angles = {n.strip()[len("angle_"):] for n in names.split(",")}
        # an angle reaches the hero child as the lead only where it sets q.illus[<angle>] (the lead's subject is handed on from there);
        # the short-field angles `lines` and `gap` draw no opening picture, so they set none and need no scene. Any other angle has one.
        drawn = set(re.findall(r'q\.illus\["(\w+)"\]\s*=', src))
        NO_SCENE = {"lines", "gap"}
        self.assertEqual(angles - NO_SCENE, set(R.REG["stories"]["angles"]))
        self.assertLessEqual(drawn, set(R.REG["stories"]["angles"]))
        self.assertFalse(NO_SCENE & drawn, "an angle that now draws an opening picture needs a scene in the registry")
        for scene in R.REG["stories"]["angles"].values(): self.assertIn(scene, R.REG["scenes"])

    def test_each_story_arc_has_its_own_ground(self):
        """The arc of the lead's scene picks the ground's tone inside the named family: scenes of one arc share it, the three arcs differ,
        the panorama keeps the plain palette, cool stays cool, and colours a request gives stand as given under any scene."""
        A = R.REG["stories"]["arc_grounds"]; pal = lambda inp: R.resolve(inp)[1]
        happened, in_time, lagging = pal({**RENEW, "lead": "chain"}), pal({**RENEW, "lead": "path"}), pal({**RENEW, "lead": "rank"})
        self.assertEqual(len({json.dumps(x, sort_keys=True) for x in (happened, in_time, lagging)}), 3)
        self.assertEqual((happened, in_time, lagging), (A["happened"]["warm"], A["in_time"]["warm"], A["lagging"]["warm"]))
        self.assertEqual(pal({**RENEW, "lead": "need"}), in_time)
        for lead in ("spread", "ends", "members", "map", "movers", "overtake", "tiles"): self.assertEqual(pal({**RENEW, "lead": lead}), lagging)
        self.assertEqual(pal(RENEW), R.REG["palettes"]["warm"]); self.assertEqual(pal({k: v for k, v in RENEW.items() if k != "ground"}), R.REG["palettes"]["warm"])
        self.assertEqual(pal({**RENEW, "lead": "chain", "ground": "cool"}), A["happened"]["cool"])
        g = {"dark": [20, 30, 40], "mid": [60, 80, 90], "light": [120, 140, 150], "line": [5, 10, 15]}
        self.assertEqual(pal({**RENEW, "lead": "chain", "ground": g}), g)

    def test_arc_grounds_are_complete_and_readable(self):
        """Every scene names an arc with a warm and a cool ground; on each, the ink line reads on the ground (contrast 3:1 or more over
        the mid tone, WCAG relative luminance), the tones run dark < mid < light, and no arc is the old deep brown."""
        A = R.REG["stories"]["arc_grounds"]
        lum = lambda c: sum(k * ((v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4) for k, v in zip((0.2126, 0.7152, 0.0722), c))
        for name, sc in R.REG["scenes"].items(): self.assertIn(sc.get("arc"), A, name)
        for arc, fams in A.items():
            self.assertEqual(set(fams), {"warm", "cool"})
            for fam, p in fams.items():
                self.assertEqual(set(p), {"dark", "mid", "light", "line"})
                self.assertLess(lum(p["dark"]), lum(p["mid"])); self.assertLess(lum(p["mid"]), lum(p["light"]))
                self.assertGreaterEqual((lum(p["mid"]) + 0.05) / (lum(p["line"]) + 0.05), 3.0, (arc, fam))
                self.assertNotEqual(p["mid"], R.REG["palettes"]["warm"]["mid"])

    def test_marks_sit_on_their_parts(self):
        """A leader mark stands over its part (its foot is the part's place), its height follows the part's knobs, it mirrors with the
        reading order, and the panorama draws none; every scene marks its hero or at least two parts, so the reading order has dots."""
        for lead in R.REG["stories"]["angles"]:
            s, *_ = R.resolve({**RENEW, "lead": lead}); ms = [i for i in s["items"] if i.get("mark")]
            self.assertGreaterEqual(len(ms), 2, lead)
            for i in ms:
                self.assertEqual(set(i["mark"]), {"at", "z", "rise"}); self.assertGreater(i["mark"]["z"], 0); self.assertTrue(10 <= i["mark"]["rise"] <= 80)
                if "at" in i: self.assertEqual(i["mark"]["at"], i["at"])
        pano, *_ = R.resolve(RENEW); self.assertFalse([i for i in pano["items"] if i.get("mark")])
        one, *_ = R.resolve({**RENEW, "lead": "chain"}); big, *_ = R.resolve({**RENEW, "lead": "chain", "composition": {"focus_scale": 1.3}})
        self.assertGreater(big["items"][-1]["mark"]["z"], one["items"][-1]["mark"]["z"])
        m, *_ = R.resolve({**RENEW, "lead": "map", "composition": {"reading_order": "right_to_left"}}); o, *_ = R.resolve({**RENEW, "lead": "map"})
        self.assertEqual([i["mark"]["at"] for i in m["items"] if i.get("mark")], [[-i["mark"]["at"][0], i["mark"]["at"][1]] for i in o["items"] if i.get("mark")])

    def test_steps_scene_is_a_stair(self):
        """The steps scene stands its turbines on stone steps that rise left to right, the marker's step the tallest; a step's knob outside
        its range is refused."""
        s, *_ = R.resolve({**RENEW, "lead": "need"}); steps = [i for i in s["items"] if i["part"] == "plinth"]
        self.assertGreaterEqual(len(steps), 5)
        xs = [i["at"][0] for i in steps]; hs = [i["args"]["height"] for i in steps]
        self.assertEqual(xs, sorted(xs)); self.assertEqual(hs, sorted(hs)); self.assertEqual(s["shadow"], R.REG["contact_shadow"])
        with self.assertRaises(R.Refused): R.resolve({**RENEW, "lead": "need", "parts": {"plinth": {"height": 90}}})

    def test_ground_can_be_given_as_colours(self):
        g = {"dark": [20, 30, 40], "mid": [60, 80, 90], "light": [120, 140, 150], "line": [5, 10, 15]}
        _, pal, *_ = R.resolve({**RENEW, "ground": g}); self.assertEqual(pal, g)


class Refusals(unittest.TestCase):
    def refused(self, inp, *words):
        with self.assertRaises(R.Refused) as c: R.resolve(inp)
        for w in words: self.assertIn(w, str(c.exception))

    def test_unknown_tag(self): self.refused({**RENEW, "tags": ["wind", "nuclear"]}, "nuclear")
    def test_no_tags(self): self.refused({**RENEW, "tags": []}, "tags")
    def test_hero_needs_its_tag(self): self.refused({**RENEW, "tags": ["coal"]}, "needs tag wind")
    def test_unknown_composition_knob(self): self.refused({**RENEW, "composition": {"wobble": 1}}, "wobble")
    def test_unknown_part_and_knob(self):
        self.refused({**RENEW, "parts": {"moon": {}}}, "moon"); self.refused({**RENEW, "parts": {"pylon": {"colour": 1}}}, "colour")
    def test_out_of_range(self): self.refused({**RENEW, "composition": {"focus_scale": 2.5}}, "focus_scale")
    def test_unknown_lead(self): self.refused({**RENEW, "lead": "weather"}, "weather", "no story angle")
    def test_bad_ground_and_accent(self):
        self.refused({**RENEW, "ground": "green"}, "ground"); self.refused({**RENEW, "accent": "green"}, "accent")
    def test_width(self):
        for w in (None, 100, 5000, 1140.5, True, 1140.5e3):
            with self.assertRaises(R.Refused): R.build({**RENEW, "width": w}, "/nonexistent")


class Protocol(unittest.TestCase):
    def ask(self, inp):
        old = sys.stdin, sys.stdout
        sys.stdin, sys.stdout = io.StringIO(json.dumps(inp) + "\n"), io.StringIO()
        try: R.serve(); return json.loads(sys.stdout.getvalue())
        finally: sys.stdin, sys.stdout = old

    def test_refused_reply(self):
        r = self.ask({**RENEW, "tags": ["nuclear"]}); self.assertEqual(list(r), ["refused"]); self.assertIn("nuclear", r["refused"][0])

    def test_not_json_is_refused(self):
        old = sys.stdin, sys.stdout; sys.stdin, sys.stdout = io.StringIO("not json\n"), io.StringIO()
        try: R.serve(); r = json.loads(sys.stdout.getvalue())
        finally: sys.stdin, sys.stdout = old
        self.assertIn("refused", r)

    def test_no_blender_is_unavailable_not_an_error(self):
        was = R.blender_path
        def none(): raise R.Unavailable("env_missing", "Blender is not installed")
        R.blender_path = none
        try: r = self.ask(RENEW)
        finally: R.blender_path = was
        self.assertEqual(r, {"unavailable": "Blender is not installed", "code": "env_missing"})

    def test_a_slow_blender_is_unavailable(self):
        was, was_path, was_pk = R.run, R.blender_path, R.check_packages
        def slow(cmd, deadline): raise R.Unavailable("child_failed", f"{os.path.basename(cmd[0])} took longer than {deadline:.0f} s")
        R.run = slow
        R.blender_path = lambda: "/nonexistent/Blender"      # a machine with no Blender (CI) still reaches the slow run
        R.check_packages = lambda: None      # and one without the painting's python packages (CI has no shapely): the run is what is slow here
        try: r = self.ask(RENEW)
        finally: R.run, R.blender_path, R.check_packages = was, was_path, was_pk
        self.assertIn("took longer", r.get("unavailable", "")); self.assertEqual(r.get("code"), "child_failed")


def child(inp):
    """The real child as the visual group runs it: one JSON line in, one line out (a separate process, so the renderers' own modules stay apart)."""
    p = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERO, "run_hero.py")], input=json.dumps(inp) + "\n", capture_output=True, text=True, timeout=60)
    assert p.returncode == 0, p.stderr[-500:]
    return json.loads(p.stdout)


class UnavailableCodes(unittest.TestCase):
    """Each `raise Unavailable` in the child names its reason from the first layer's vocabulary, and the reply carries it: the faults
    (env_missing, child_failed) stop the page's check, the legitimate openings without a picture (not_drawn, no_parts) pass with a warning."""
    VOCAB = {"env_missing", "child_failed", "not_drawn", "no_parts"}
    # every site, by the function that raises and in source order: a new site, a moved one or a changed code fails here
    SITES = {
        "blender_path": ["env_missing"], "check_packages": ["env_missing"], "node_path": ["env_missing"],
        "run": ["child_failed", "child_failed"], "build": ["child_failed"], "ask_child": ["child_failed"] * 4,
        "without_ignored_proportion": ["no_parts"],
        "build_line": ["not_drawn", "not_drawn"], "build_people": ["not_drawn"], "build_scene": ["not_drawn"], "build_lead_scene": ["not_drawn"],
        "build_collage": ["not_drawn", "not_drawn", "not_drawn", "child_failed", "child_failed"],
        # the etching's own unavailable: a shape it does not hold is a fault, a data shape it does not draw is not_drawn ("a|b": chosen in the code)
        "build_etch": ["not_drawn", "child_failed|not_drawn", "child_failed", "child_failed|not_drawn", "child_failed"],
        "serve": ["not_drawn"],
    }
    TOTAL = 27

    def code_of(self, fn, *a):
        with self.assertRaises(R.Unavailable) as c: fn(*a)
        self.assertIn(c.exception.code, self.VOCAB); self.assertTrue(str(c.exception))
        return c.exception.code

    def test_the_vocabulary_is_the_first_layers(self):
        self.assertEqual(set(R.UNAVAILABLE_CODES), self.VOCAB)
        with self.assertRaises(ValueError): R.Unavailable("crashed", "a code the first layer gives itself, never the child")
        with self.assertRaises(TypeError) as c: R.Unavailable("a reason with no code")      # the old one-argument form is refused, never a reply without a code
        self.assertIn("why", str(c.exception))
        with self.assertRaises(ValueError): R.Unavailable("a reason in the code's place", "child_failed")

    def code_expr(self, e, where):
        """The code a site names: a constant of the vocabulary, or a choice between two of them ("a|b")."""
        if isinstance(e, ast.IfExp):
            return "|".join(sorted({self.code_expr(e.body, where), self.code_expr(e.orelse, where)}))
        self.assertIsInstance(e, ast.Constant, where); self.assertIn(e.value, self.VOCAB, where)
        return e.value

    def test_every_site_names_its_code(self):
        """Every construction of an Unavailable anywhere under runtime/ (a raise or not) passes a code and a reason; the child's sites are SITES."""
        runtime = os.path.join(HERE, "..", "runtime"); got, elsewhere = {}, []
        for root, _, files in os.walk(runtime):
            for f in sorted(files):
                if not f.endswith(".py"): continue
                path = os.path.join(root, f); src = open(path, encoding="utf-8", errors="replace").read()
                if "Unavailable(" not in src: continue
                tree = ast.parse(src)
                for fn in ast.walk(tree):
                    if not isinstance(fn, ast.FunctionDef): continue
                    for node in ast.walk(fn):
                        if not isinstance(node, ast.Call): continue
                        name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
                        if name != "Unavailable": continue
                        where = (os.path.relpath(path, runtime), fn.name, node.lineno)
                        self.assertEqual(len(node.args), 2, where); self.assertFalse(node.keywords, where)
                        code = self.code_expr(node.args[0], where)
                        if os.path.relpath(path, runtime) == os.path.join("illus_hero", "run_hero.py"): got.setdefault(fn.name, []).append((node.lineno, code))
                        else: elsewhere.append(where)
        got = {k: [c for _, c in sorted(v)] for k, v in got.items()}
        self.assertEqual(got, self.SITES); self.assertEqual(elsewhere, [])
        self.assertEqual(sum(map(len, got.values())), self.TOTAL)

    def test_the_reply_carries_the_code(self):
        def boom(): raise R.Unavailable("child_failed", "a child went wrong")
        was = R.renderer_of; R.renderer_of = lambda inp: boom()
        try: r = Protocol().ask(RENEW)
        finally: R.renderer_of = was
        self.assertEqual(r, {"unavailable": "a child went wrong", "code": "child_failed"})

    def test_a_missing_package_or_node_is_env_missing(self):
        was = sys.modules.get("contourpy", False); sys.modules["contourpy"] = None      # an import that fails, whichever packages this python has
        try: self.assertEqual(self.code_of(R.check_packages), "env_missing")
        finally:
            if was is False: sys.modules.pop("contourpy", None)
            else: sys.modules["contourpy"] = was
        path = os.environ.get("PATH", ""); os.environ["PATH"] = "/nonexistent"
        try: self.assertEqual(self.code_of(R.node_path), "env_missing")
        finally: os.environ["PATH"] = path

    def test_a_child_that_fails_is_slow_or_says_nothing_is_child_failed(self):
        py = sys.executable
        for cmd, deadline in (([py, "-I", "-c", "import sys; sys.exit(3)"], 20), ([py, "-I", "-c", "import time; time.sleep(5)"], 0.3)):
            self.assertEqual(self.code_of(R.run, cmd, deadline), "child_failed", cmd)
        for code, deadline in (("import sys; sys.exit(1)", 20), ("pass", 20), ("print('not json')", 20), ("print('[1]')", 20), ("import time; time.sleep(5)", 0.3)):
            self.assertEqual(self.code_of(R.ask_child, [py, "-I", "-c", code], {}, deadline), "child_failed", code)
        self.assertEqual(self.code_of(R.ask_child, ["/nonexistent/child"], {}, 5), "child_failed")

    def test_the_child_replies_not_drawn_or_no_parts_for_a_shape_it_does_not_draw(self):
        ms = lambda n: [{"code": f"M{i:02d}", "value": float(i + 1)} for i in range(n)]
        pair = {"family": "renewable_share", "lead": "ends", "width": 1140, "subject": {"members": ms(8)}}        # the line drawing has no pair layout
        many = {"family": "unemployment", "lead": "members", "width": 1140, "subject": {"members": ms(31), "rule": {"op": "top", "k": 5}, "declared": {"count": 5, "total": 31}}}
        alone = {"family": "renewable_share", "width": 1140, "subject": {"proportion": {"share": 0.3, "figures": 30, "declared": {"count": 9, "total": 30}}}}
        for inp, code, word in ((pair, "not_drawn", "pair"), (many, "not_drawn", "31 members"), (alone, "no_parts", "hero parts")):
            r = child(inp)
            self.assertEqual(sorted(r), ["code", "unavailable"], r); self.assertEqual(r["code"], code, r); self.assertIn(word, r["unavailable"])

@unittest.skipUnless(importlib.util.find_spec("shapely"), "shapely is not installed (the painting needs it; a machine without it, such as CI, skips the slow run)")
@unittest.skipUnless(R.blender_path.__call__ and any(os.path.isfile(p) for p in ("/Applications/Blender.app/Contents/MacOS/Blender", os.environ.get("BLENDER") or "")), "Blender is not installed")
class EndToEnd(unittest.TestCase):
    ALLOWED = {"g", "path", "image", "defs", "linearGradient", "stop", "mask"}

    def draw(self, inp):
        import time
        t = time.time(); r = Protocol().ask(inp); self.assertIn("svg", r, r); self.assertLess(time.time() - t, 60)
        return r

    def check(self, r, width):
        self.assertEqual(r["w"], float(width)); self.assertLess(len(r["svg"]), 4 * 1024 * 1024)
        self.assertNotIn("<text", r["svg"]); self.assertNotIn("<script", r["svg"]); self.assertNotRegex(r["svg"], r"https?:|on[a-z]+=\"")
        doc = minidom.parseString(f'<svg xmlns="http://www.w3.org/2000/svg">{r["svg"]}</svg>')
        names = {e.tagName for e in doc.getElementsByTagName("*")} - {"svg"}
        self.assertLessEqual(names, self.ALLOWED); self.assertTrue(r["svg"].startswith('<g transform="scale('))
        # the program's hero gate (src/next_leaf.rs) takes a path's d only of digits, space, comma, point, minus, e and the commands
        # M C L Q T Z H V (either case): an arc command (a leader dot drawn with one) stops the page, as st1 did on 11-23
        for d in re.findall(r'<path d="([^"]*)"', r["svg"]): self.assertRegex(d, r"^[0-9 ,.\-eEMCLQTZHVmclqtzhv]*$")

    def test_renewables_picture(self): self.check(self.draw(RENEW), 1140)
    def test_gas_picture(self): self.check(self.draw(GAS), 1140)

    def test_three_more_leads_three_more_pictures(self):
        """The stair, the pair and the atlas are drawn end to end too: shapes only (no text element), each its own picture, a leader
        line's dot (four curves, no arc command) in each, inside the deadline."""
        seen = set()
        for lead, scene in (("need", "steps"), ("ends", "pair"), ("map", "atlas")):
            r = self.draw({**RENEW, "lead": lead}); self.check(r, 1140); self.assertEqual(r["scene"], scene)
            self.assertRegex(r["svg"], r'd="M[0-9.,]+C[0-9.,]+C'); self.assertLess(r["seconds"]["total"], R.TOTAL_DEADLINE); seen.add(r["svg"])
        self.assertEqual(len(seen), 3)

    def test_a_picture_bound_to_the_finding_is_drawn_and_a_wrong_count_is_not(self):
        """A subject (rows, rule, declared count) is drawn end to end in its topic's scene and keeps the gate's shapes; the same rows with a
        declared count that is not the recomputed one are refused before Blender starts. (scripts/test_illus_vary.py holds the rest.)"""
        ms = [{"code": c, "value": v} for c, v in zip("ABCDEFGHIJ", (9, 8, 7, 6, 5, 4, 3, 2, 1.5, 1))]
        sub = {"members": ms, "rule": {"op": "ge", "ref": 5}, "declared": {"count": 5, "total": 10}}
        r = self.draw({"family": "co2", "lead": "members", "width": 1140, "ground": "warm", "subject": sub}); self.check(r, 1140)
        self.assertEqual(r["scene"], "emissions.tally"); self.assertEqual(r["composition"]["lit"], 5); self.assertEqual(r["composition"]["objects"], 10)
        bad = Protocol().ask({"family": "co2", "lead": "members", "width": 1140, "subject": {**sub, "declared": {"count": 6, "total": 10}}})
        self.assertIn("refused", bad); self.assertIn("declared.count 6", bad["refused"][0])

    def test_two_leads_two_pictures(self):
        a, b = self.draw({**RENEW, "lead": "path"}), self.draw({**RENEW, "lead": "chain"})
        self.check(a, 1140); self.check(b, 1140); self.assertEqual((a["scene"], b["scene"]), ("road", "sequence")); self.assertNotEqual(a["svg"], b["svg"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
