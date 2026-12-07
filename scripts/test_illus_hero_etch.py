"""Self-test of the opening illustration's etching and its bands (runtime/illus_hero/etch/draw.py through run_hero.py): every topic is
drawn with its unit, a band draws its section's motif once a page, each band piece (solar table, cooling tower, house) is a band piece,
every band is at most half a megabyte, and the etching and its band keep to the quiet gate measured on SCMP's in-page ink illustrations
(no grey darker than its L*, and, drawn by Chrome when one is installed, its 5th-percentile L* and dark share). Split from
scripts/test_illus_hero.py (11-29: the one file ran past the full comparison's 240 s limit).
Run: python3 -I -B scripts/test_illus_hero_etch.py"""
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import unittest
from xml.dom import minidom

HERE = os.path.dirname(os.path.abspath(__file__))
HERO = os.path.join(HERE, "..", "runtime", "illus_hero")
sys.path.insert(0, HERO)
import run_hero as R  # noqa: E402
sys.path.append(os.path.join(HERE, "..", "runtime", "leaves_py"))
import bake  # noqa: E402  (the page bake's Chrome finder and command line: the etching's raster check draws in it)


class Etch(unittest.TestCase):
    """The etch renderer (subject.look = etch; runtime/illus_hero/etch/draw.py): no Blender, standard library only. A member is one group whose fill
    is the member's colour (the unit's or the hero's grey unlit, the accent lit), the hero one of them, so the picture's counts are read off the markup
    (the hero gate allows no id or data attribute; a group's fill it allows); the markup keeps to the hero gate's elements and attributes (next_leaf.rs hero_faults)."""
    def ask(self, inp):
        """The child's serve loop in this process, as scripts/test_illus_hero.py Protocol.ask: one request in, its reply out."""
        old = sys.stdin, sys.stdout
        sys.stdin, sys.stdout = io.StringIO(json.dumps(inp) + "\n"), io.StringIO()
        try: R.serve(); return json.loads(sys.stdout.getvalue())
        finally: sys.stdin, sys.stdout = old
    # (11-29: a member's group carries its fill, which next_leaf.rs hero_faults allows on a g)
    GATE = {"g": {"transform", "fill"}, "defs": set(), "linearGradient": {"id", "x1", "y1", "x2", "y2"}, "stop": {"offset", "stop-color", "stop-opacity"},
            "path": {"d", "fill", "stroke", "stroke-width", "stroke-linejoin", "opacity", "transform", "mask"}}

    @staticmethod
    def req(n=27, k=6, **extra):
        ms = [{"code": f"M{i:02d}", "value": 50.0 + i if i < k else 10.0 + (i % 25)} for i in range(n)]
        sub = {"look": "etch", "kind": "tally", "members": ms, "rule": {"op": "ge", "ref": 40}, "declared": {"count": k, "total": n}, **extra.pop("sub", {})}
        return {"family": "renewable_share", "lead": "members", "width": 1140, "ground": "warm", "subject": sub, **extra}

    def paths(self, svg): return re.findall(r'<path d="[^"]*"((?: [a-z-]+="[^"]*")*)/>', svg)

    @staticmethod
    def members(svg):
        """[(fill, inner markup)] of every member group (draw.py MEMBER: a <g> with a fill, holding the member's own paths), in drawing order."""
        return re.findall(r'<g fill="(#[0-9a-f]{6})">((?:(?!<g[ >]).)*?)</g>', svg)

    def counts(self, svg, lit=None):
        """(unlit, lit, all) members, read off the member groups (11-29: the hero is one of them; before, the small units' path fills, the hero
        not a member); lit is the accent's colour (the page's accent unless given); no other group carries a fill."""
        ms = self.members(svg); lit = lit or R.page_accent()
        self.assertEqual(len(ms), len(re.findall(r"<g fill=", svg)))
        on = sum(1 for f, _ in ms if f == lit)
        return len(ms) - on, on, len(ms)

    def accent_only_on_lit_members(self, svg, k, acc=None):
        """The accent (or its tint) is painted only inside the k lit member groups."""
        acc = acc or R.page_accent(); ms = self.members(svg)
        self.assertEqual(sum(1 for f, _ in ms if f == acc), k)
        outside = re.sub(r'<g fill="(#[0-9a-f]{6})">((?:(?!<g[ >]).)*?)</g>', "", svg)
        self.assertNotIn(acc, outside); self.assertFalse(any(acc in inner for f, inner in ms if f != acc))

    def gate(self, svg):
        self.assertTrue(svg.startswith('<g transform="scale(') and svg.endswith("</g>")); self.assertNotIn("<text", svg)
        doc = minidom.parseString(f'<svg xmlns="http://www.w3.org/2000/svg">{svg}</svg>')
        for e in doc.getElementsByTagName("*"):
            if e.tagName == "svg": continue
            self.assertIn(e.tagName, self.GATE); self.assertLessEqual(set(e.attributes.keys()), self.GATE[e.tagName], e.tagName)
        for d in re.findall(r'<path d="([^"]*)"', svg): self.assertRegex(d, r"^[0-9 ,.\-eEMCLQTZHVmclqtzhv]*$")
        for c in re.findall(r'(?:fill|stroke|stop-color)="([^"]*)"', svg): self.assertRegex(c, r"^(none|#[0-9a-f]{6}|url\(#[A-Za-z0-9_-]+\))$")

    def test_the_q1_like_tally_draws_27_units_6_lit(self):
        r = self.ask(self.req()); self.assertIn("svg", r, r); self.gate(r["svg"])
        self.assertEqual(self.counts(r["svg"]), (21, 6, 27)); self.assertEqual((r["composition"]["objects"], r["composition"]["lit"], r["omitted"]), (27, 6, 0))
        self.assertEqual((r["composition"]["renderer"], r["scene"], r["w"], r["h"]), ("etch", "energy.turbine.tally", 1140.0, 443.33))
        self.assertLess(len(r["svg"]), 600 * 1024); self.accent_only_on_lit_members(r["svg"], 6)   # one accent colour: only the lit members hold it

    # q4's real subject (eight economies, two at or over 4 t; the chimneys) and a q1-like one (27 members, the turbines)
    Q4 = {"look": "etch", "kind": "tally", "lit_tone": "tint", "rule": {"op": "ge", "ref": 4.0},
          "members": [{"code": c, "value": v} for c, v in (("BGD", 0.72), ("BRA", 2.32), ("CHN", 9.32), ("IDN", 2.87), ("IND", 2.17), ("NGA", 0.57), ("PAK", 0.81), ("USA", 13.62))]}

    def tallies(self):
        """[(label, n, k, lit colour, reply)]: the q4-like chimneys (8 members: 2, 1 and 0 lit) and the q1-like turbines (27: 6, 3, 1 and 0 lit),
        the pylons and pillars once each."""
        out = []; tint = R.lit_tone({"lit_tone": "tint"}, R.page_accent())
        for ref, k in ((4.0, 2), (10.0, 1), (20.0, 0)):
            sub = {**self.Q4, "rule": {"op": "ge", "ref": ref}, "declared": {"count": k, "total": 8}}
            out.append((f"stack 8/{k}", 8, k, tint, self.ask({"family": "co2", "set": "default", "width": 1140, "lead": "level", "subject": sub})))
        for n, k, fam in ((27, 6, "renewable_share"), (27, 3, "renewable_share"), (27, 1, "renewable_share"), (27, 0, "renewable_share"), (12, 2, "energy_balance"), (12, 0, "gdp")):
            out.append((f"{fam} {n}/{k}", n, k, R.page_accent(), self.ask({**self.req(n, k), "family": fam})))
        return out

    def test_the_tally_draws_n_members_and_the_hero_is_one_of_them(self):
        """11-29 (reviews of the q4 page: "claims one chimney per economy but show far more than 8"): the opening counts its members and nothing
        else. Every member is one group with a fill (the only groups that carry one), n in all, the hero among them: the rows draw n - 1 small
        units (a group of one path, two with the lit outline) and the hero is the one member drawn in many paths. With any member lit the hero is a
        lit one (its group in the lit colour, as the small lit units' are), the others lit stay small, k lit in all; with none lit the hero is an
        unlit member in the hero's grey. Either way its body is in the etched greys (11-29 review: a body in the accent competed with the headline's
        red): its largest filled path is a grey, and a lit hero carries the accent on one small part only (under a seventh of that path's box)."""
        ED = etch_module(); cols = R.page_colours(["--bg", "--t-title"]); ink = ED.etch_ink(cols["--bg"], cols["--t-title"])
        unit, hero_grey = ED.mix(cols["--bg"], ink, ED.T["unit"]), ED.mix(cols["--bg"], ink, ED.T["hero"])
        for label, n, k, lit, r in self.tallies():
            self.assertIn("svg", r, (label, r)); self.gate(r["svg"])
            self.assertEqual(self.counts(r["svg"], lit), (n - k, k, n), label)
            ms = self.members(r["svg"]); npaths = [inner.count("<path") for _, inner in ms]
            heroes = [i for i, c in enumerate(npaths) if c > 2]
            self.assertEqual(len(heroes), 1, (label, npaths)); self.assertTrue(all(1 <= c <= 2 for i, c in enumerate(npaths) if i != heroes[0]), label)
            fill, inner = ms[heroes[0]]
            self.assertEqual(fill, lit if k else hero_grey, label)
            def box(d):
                xy = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", d)]; xs, ys = xy[0::2], xy[1::2]
                return (max(xs) - min(xs)) * (max(ys) - min(ys))
            filled = [(box(d), f) for d, f in re.findall(r'<path d="(M[^"lmcz]*)" fill="(#[0-9a-f]{6})"', inner)]      # absolute paths (polygons, circles)
            body = max(filled)
            self.assertLessEqual(max(int(body[1][i:i + 2], 16) for i in (1, 3, 5)) - min(int(body[1][i:i + 2], 16) for i in (1, 3, 5)), 4, (label, body))
            marks = [a for a, f in filled if f == lit]
            self.assertEqual(len(marks), 1 if k else 0, label)
            if k: self.assertLess(marks[0], body[0] / 7, (label, marks[0], body[0]))
            self.assertEqual(sorted({f for i, (f, _) in enumerate(ms) if i != heroes[0]}), sorted({unit} | ({lit} if k > 1 else set())), label)
            self.assertEqual(sum(1 for i, (f, _) in enumerate(ms) if i != heroes[0] and f == lit), max(k - 1, 0), label)
            self.accent_only_on_lit_members(r["svg"], k, lit)

    def test_nothing_outside_the_members_has_a_member_s_shape(self):
        """The far ridge is plain hatch: the drawing calls no unit's far shape (tiny_*_d) for the opening (the band still does: its far hills
        are scenery, no tally), and the pylon hero runs its wires off the picture with no far tower: the lattice is built once a member (n - 1
        small towers and the hero). No path outside the member groups is in the unit's colour."""
        ED = etch_module(); kn = dict(sun="grey", rows=3, lit_scale=2.0, outline="on", hatch=1.0); calls = {"tiny": 0, "lattice": 0}
        def tally(fn, key):
            def f(*a, **kw): calls[key] += 1; return fn(*a, **kw)
            return f
        for u in ("turbine", "stack", "post", "pylon"): ED.UNITS[u]["tiny"] = tally(ED.UNITS[u]["tiny"], "tiny")
        ED.pylon_members = tally(ED.pylon_members, "lattice")
        unit = ED.mix("#f8f6f3", ED.etch_ink("#f8f6f3", "#222222"), ED.T["unit"])
        for u in ("turbine", "stack", "post", "pylon"):
            for n, k in ((8, 2), (27, 6), (12, 0)):
                calls.update(tiny=0, lattice=0)
                d = ED.draw(n, k, "#c0392b", "#f8f6f3", "#222222", kn, unit=u); self.assertNotIn("unavailable", d, (u, n, k))
                self.assertEqual(calls["tiny"], 0, (u, n, k)); self.assertEqual(calls["lattice"], n if u == "pylon" else 0, (u, n, k))
                self.assertEqual(len(self.members(d["inner"])), n, (u, n, k))
                outside = re.sub(r'<g fill="(#[0-9a-f]{6})">((?:(?!<g[ >]).)*?)</g>', "", d["inner"])
                self.assertNotIn(f'fill="{unit}"', outside, (u, n, k)); self.assertNotIn("#c0392b", outside, (u, n, k))
        calls.update(tiny=0); ED.band("#f8f6f3", "#222222", unit="turbine"); self.assertGreater(calls["tiny"], 0)      # the band keeps its far units

    def test_lit_tone_tint_draws_the_lit_units_in_the_accent_s_light_tint_and_changes_nothing_else(self):
        """subject.lit_tone "tint" (the single-column page's opening): the same markup with each lit unit's accent swapped for the accent at
        TINT_SHARE over white, the page's highest-class tint; no path in the accent itself. Without the field the bytes are the old ones."""
        plain, tint = self.ask(self.req()), self.ask(self.req(sub={"lit_tone": "tint"}))
        self.assertIn("svg", tint, tint); self.gate(tint["svg"])
        acc = R.page_accent(); want = "#" + "".join(f"{round(int(acc[i:i + 2], 16) * 0.32 + 255 * 0.68):02x}" for i in (1, 3, 5))
        self.assertEqual(R.lit_tone({"lit_tone": "tint"}, acc), want)
        self.assertEqual(tint["svg"], plain["svg"].replace(f'fill="{acc}"', f'fill="{want}"'))
        self.assertNotIn(f'fill="{acc}"', tint["svg"]); self.assertEqual(self.counts(tint["svg"], want), (21, 6, 27)); self.accent_only_on_lit_members(tint["svg"], 6, want)
        self.assertEqual(R.lit_tone({}, acc), acc)
        self.assertIn("lit_tone", " ".join(self.ask(self.req(sub={"lit_tone": "pale"})).get("refused", [])))

    def test_lit_tone_ink_draws_no_unit_lit_and_still_checks_the_count(self):
        """subject.lit_tone "ink" (11-28: the rule's members are a group, no subject of the page): every unit in the ink, none in the accent or
        its tint, the same number of units; the rule's recount still refuses a declared count that is not the rows'."""
        ink = self.ask(self.req(sub={"lit_tone": "ink"}))
        self.assertIn("svg", ink, ink); self.gate(ink["svg"])
        acc = R.page_accent(); tint = R.lit_tone({"lit_tone": "tint"}, acc)
        self.assertNotIn(acc, ink["svg"]); self.assertNotIn(tint, ink["svg"])
        self.assertEqual(self.counts(ink["svg"])[1:], (0, 27))
        bad = self.req(sub={"lit_tone": "ink"}); bad["subject"]["declared"] = {"count": 5, "total": 27}
        self.assertIn("declared", " ".join(self.ask(bad).get("refused", [])))

    def test_a_rank_led_subject_with_the_look_is_the_same_tally(self):
        """The rank finding's opening picture (its lead angle's layout is the rank's) counts the top class's members: the etching draws them as a tally."""
        sub = {"look": "etch", **{k: v for k, v in self.req()["subject"].items() if k not in ("look", "kind")}}
        r = self.ask({**self.req(), "lead": "rank", "subject": sub}); self.assertIn("svg", r, r); self.gate(r["svg"])
        self.assertEqual(self.counts(r["svg"]), (21, 6, 27)); self.assertEqual((r["composition"]["renderer"], r["scene"]), ("etch", "energy.turbine.tally"))

    def test_the_default_set_draws_the_etching_only_and_names_itself(self):
        """Layer 1 sends set = default when no piece set names the page's tables: the etching is drawn (its scene name says default), any other
        drawing is unavailable (a default block has no parts for them); a request with no set keeps its old scene name."""
        r = self.ask({**self.req(), "family": "co2", "set": "default"}); self.assertIn("svg", r, r)
        self.assertEqual(r["scene"], "emissions.stack.default.tally")
        r = self.ask({**self.req(), "family": "co2"}); self.assertEqual(r["scene"], "emissions.stack.tally")
        r = self.ask({**self.req(sub={"kind": "rank"}), "set": "default"}); self.assertIn("unavailable", r, r); self.assertIn("default set", r["unavailable"]); self.assertEqual(r["code"], "not_drawn")

    def test_other_counts_and_knobs_keep_the_counts(self):
        for n, k in ((3, 1), (10, 4), (40, 14), (60, 9), (12, 0)):
            r = self.ask(self.req(n, k)); self.assertIn("svg", r, (n, k, r)); self.gate(r["svg"]); self.assertEqual(self.counts(r["svg"]), (n - k, k, n), (n, k))
        base = self.ask(self.req())["svg"]
        for kn in ({"sun": "none"}, {"rows": 1}, {"rows": 2}, {"lit_scale": 1.0}, {"outline": "off"}, {"hatch": 0}, {"hatch": 0.4}):
            r = self.ask(self.req(composition=kn)); self.assertIn("svg", r, (kn, r)); self.gate(r["svg"])
            self.assertEqual(self.counts(r["svg"]), (21, 6, 27), kn); self.assertNotEqual(r["svg"], base, kn)
        self.assertLess(len(self.ask(self.req(composition={"hatch": 0}))["svg"]), len(base) / 2)

    def test_same_input_same_picture(self):
        self.assertEqual(self.ask(self.req())["svg"], self.ask(self.req())["svg"])
        self.assertNotEqual(self.ask(self.req(composition={"seed": 5}))["svg"], self.ask(self.req())["svg"])
        a = self.req(); b = self.req(); b["subject"]["members"] = b["subject"]["members"][::-1]
        self.assertEqual(self.counts(self.ask(b)["svg"]), (21, 6, 27))

    def test_the_other_renderers_are_unchanged(self):
        plain = self.req(); del plain["subject"]["look"]
        self.assertEqual(R.renderer_of(plain), "line"); self.assertEqual(R.renderer_of(self.req()), "etch")
        r = self.ask(plain); self.assertNotIn("etch", json.dumps(r.get("composition", {})))      # the line drawing (or its answer), not the etching
        co2 = {**plain, "family": "co2"}; self.assertEqual(R.renderer_of(co2), "3d"); self.assertEqual(R.renderer_of({**self.req(), "family": "co2"}), "etch")   # the look is what asks for the etching
        r = self.ask({**plain, "composition": {"sun": "none"}}); self.assertIn("refused", r); self.assertIn("only the etch renderer has it", r["refused"][0])   # its knobs belong to it
        r = self.ask({**plain, "composition": {"hatch": 0.5}}); self.assertIn("refused", r)

    def test_what_it_cannot_draw_is_refused_or_unavailable(self):
        def refused(inp, word):
            r = self.ask(inp); self.assertEqual(list(r), ["refused"], r); self.assertIn(word, r["refused"][0])
        def unavailable(inp, word):
            r = self.ask(inp); self.assertEqual(sorted(r), ["code", "unavailable"], r); self.assertEqual(r["code"], "not_drawn", r); self.assertIn(word, r["unavailable"])
        bad = self.req(); bad["subject"]["declared"] = {"count": 7, "total": 27}; refused(bad, "declared.count 7")      # the lit units are the printed count
        bad = self.req(); del bad["subject"]["declared"]; refused(bad, "declared count and total")
        refused(self.req(2, 1), "3 to 60"); refused(self.req(sub={"look": "pencil"}), "subject.look")
        refused(self.req(composition={"rows": 4}), "rows"); refused(self.req(composition={"sun": "red"}), "sun"); refused(self.req(composition={"hatch": 1.5}), "hatch")
        refused(self.req(composition={"rows": 2.5}), "rows")
        # the look is a wish: a request the etching cannot draw (another layout) is drawn as it would be without the look, never by etch; another
        # topic is drawn, with its own unit (Etch.test_every_topic_is_drawn_with_its_unit)
        for other in (self.req(sub={"kind": "rank"}), {**self.req(sub={"kind": "rank"}), "family": "co2"}):
            r = self.ask(other); self.assertNotEqual((r.get("composition") or {}).get("renderer"), "etch", other)
        r = self.ask(self.req(sub={"measure": "solar"})); self.assertIn("svg", r, r)      # energy, but not wind: the turbine needs wind, so the default shape is drawn
        self.assertEqual((r["composition"]["renderer"], r["composition"]["unit"]), ("etch", "post"))
        unavailable(self.req(31, 15), "lit units")
        unavailable({**self.req(31, 15), "family": "co2"}, "lit units"); unavailable({**self.req(31, 15), "family": "gdp"}, "lit units")

    UNIT_OF = (("renewable_share", "energy", "turbine"), ("co2", "emissions", "stack"), ("gdp", "trade", "post"), ("pop65", "people", "post"),
               ("unemployment", "labour", "post"), (None, "neutral", "post"), ("no_such_family", "neutral", "post"),
               ("energy_balance", "energy", "pylon"), ("electricity_mix", "energy", "turbine"), ("electricity_price", "energy", "pylon"))

    def test_the_energy_topic_draws_the_shape_of_its_familys_registered_object(self):
        """Within the energy topic the etching follows the family's registered object (scenes.energy.objects.family, by etch_renderer.by_unit): an
        energy balance (and the price) is the grid, drawn as lattice towers, never wind turbines; the generation mix keeps its mix, so the turbine;
        the renewable share stays the turbine; a measure with no etched shape (solar) is the plain pillar; another topic keeps its own row."""
        for fam, unit in (("energy_balance", "pylon"), ("electricity_price", "pylon"), ("electricity_mix", "turbine"), ("renewable_share", "turbine"),
                          ("installed_capacity", "turbine"), ("co2", "stack"), ("gdp", "post")):
            r = self.ask({**self.req(), "family": fam}); self.assertIn("svg", r, (fam, r))
            self.assertEqual(r["composition"]["unit"], unit, fam); self.assertEqual(r["scene"].split(".")[1], unit, fam)
        r = self.ask({**self.req(sub={"measure": "grid"}), "family": "renewable_share"}); self.assertEqual(r["composition"]["unit"], "pylon")   # the finding's own measure first
        self.assertEqual(r["composition"]["units"], ["pylon_unit"])
        r = self.ask({**self.req(sub={"measure": "solar"}), "family": "energy_balance"}); self.assertEqual(r["composition"]["unit"], "post")
        # q2's real subject (nrg_bal_c: three fuel groups, the largest lit) through the default set: a pylon tally of 3, 1 lit
        q2 = {"look": "etch", "kind": "tally", "lit_tone": "tint", "band_after": 0, "declared": {"count": 1, "total": 3}, "rule": {"k": 1, "op": "top"},
              "members": [{"code": "fossil", "value": 0.768025164}, {"code": "other", "value": 0.025699161}, {"code": "renewable", "value": 0.206275674}]}
        r = self.ask({"tags": [], "hero": "wind", "ground": "warm", "accent": "var(--accent)", "set": "default", "width": 1140, "lead": "level", "subject": q2, "family": "energy_balance"})
        self.assertEqual((r["scene"], r["bands"][0]["scene"]), ("energy.pylon.default.tally", "energy.pylon.band")); self.gate(r["svg"]); self.band_gate(r["bands"][0])

    def test_every_topic_is_drawn_with_its_unit(self):
        """The unit is the topic's row of etch_renderer.units (energy turbines, emissions chimneys, the default row's plain pillars for every other
        topic): each draws n units, k of them lit, read off the markup, inside the gate and the size limit, and the scene is the topic's tally."""
        for fam, topic, unit in self.UNIT_OF:
            for n, k in ((27, 6), (8, 2), (60, 9), (12, 0), (40, 14)):
                inp = {**self.req(n, k), "family": fam} if fam else {k_: v for k_, v in self.req(n, k).items() if k_ != "family"}
                r = self.ask(inp); self.assertIn("svg", r, (fam, n, k, r)); self.gate(r["svg"])
                self.assertEqual(self.counts(r["svg"]), (n - k, k, n), (fam, n, k)); self.assertLess(len(r["svg"]), 1024 * 1024, (fam, n, k))
                self.accent_only_on_lit_members(r["svg"], k)
                c = r["composition"]
                self.assertEqual((c["renderer"], c["unit"], r["scene"], c["objects"], c["lit"]), ("etch", unit, f"{topic}.{unit}.tally", n, k), (fam, n, k))
        self.assertEqual(R.etch_unit("emissions"), "stack"); self.assertEqual(R.etch_unit("no topic of the registry"), R.ER["units"]["default"])

    def test_the_unit_table_is_data(self):
        """Every row of etch_renderer.units (and its default row) names a shape the etching draws, every topic resolves to one, and a shape's need
        is a registered unit."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("etch_draw", os.path.join(HERO, "etch", "draw.py")); ED = importlib.util.module_from_spec(spec); spec.loader.exec_module(ED)
        self.assertIn("default", R.ER["units"]); self.assertLessEqual(set(R.ER["units"].values()), set(ED.UNITS))
        for t in R.TOPICS["scenes"]: self.assertIn(R.etch_unit(t), ED.UNITS, t)
        for shape, nd in R.ER["needs"].items(): self.assertIn(shape, ED.UNITS); self.assertIn(nd["unit"], R.TOPICS["units"])
        for u, shape in R.ER["by_unit"].items(): self.assertIn(u, R.TOPICS["units"]); self.assertIn(shape, ED.UNITS); self.assertEqual(R.ER["needs"][shape]["unit"], u)
        self.assertEqual(ED.B_UNIT_H.keys(), ED.UNITS.keys())      # every shape stands in the band too
        self.assertIn("unavailable", ED.draw(8, 2, "#c0392b", "#f8f6f3", "#222222", dict(sun="grey", rows=3, lit_scale=2.0, outline="on", hatch=1.0), unit="cone"))

    def test_the_units_differ_and_keep_to_their_seed(self):
        svgs = {}
        for fam, _, unit in self.UNIT_OF[:3]:
            a = self.ask({**self.req(), "family": fam})["svg"]; self.assertEqual(a, self.ask({**self.req(), "family": fam})["svg"], unit)
            self.assertNotEqual(a, self.ask({**self.req(composition={"seed": 5}), "family": fam})["svg"], unit); svgs[unit] = a
        self.assertEqual(len(set(svgs.values())), 3)
        lit = lambda svg: re.findall(r'<path d="([^"]*)" fill="' + R.page_accent() + '"', svg)
        self.assertEqual(len({tuple(lit(v)) for v in svgs.values()}), 3)      # the lit units themselves are other shapes, not only the scenery


    def band_gate(self, b, width=1140.0):
        """A band as layer 1 takes it (hero_faults' elements and attributes, as wide as asked) and as the page may show it: no text, no
        accent, only greys between the page's ground and ink, its units one path (no count can be read off the markup), under the size limit."""
        self.assertEqual(set(b), {"svg", "w", "h", "anchor", "scene"}); self.gate(b["svg"])
        self.assertEqual(b["w"], width); self.assertAlmostEqual(b["h"], round(400 * width / 1440, 2)); self.assertLess(len(b["svg"]), R.ER["max_svg_bytes"])
        self.assertNotIn("<text", b["svg"]); self.assertNotIn("<image", b["svg"]); self.assertNotIn(R.page_accent(), b["svg"].lower())
        self.assertNotIn("<g fill=", b["svg"])      # no member groups: a band is scenery, no tally
        for c in set(re.findall(r'(?:fill|stroke|stop-color)="(#[0-9a-f]{6})"', b["svg"])):
            rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]; self.assertLessEqual(max(rgb) - min(rgb), 4, c)      # grey: no colour of its own
        self.assertNotRegex(re.sub(r"<[^>]+>", "", b["svg"]), r"\S")
        cols = R.page_colours(["--bg", "--t-title"]); import importlib.util
        spec = importlib.util.spec_from_file_location("etch_draw", os.path.join(HERO, "etch", "draw.py")); ED = importlib.util.module_from_spec(spec); spec.loader.exec_module(ED)
        self.assertLessEqual(len(re.findall(r'<path d="[^"]*" fill="' + ED.mix(cols["--bg"], ED.etch_ink(cols["--bg"], cols["--t-title"]), ED.BT["unit"]) + '"', b["svg"])), 1)

    def test_a_subject_with_band_after_gets_one_band_anchored_after_that_section(self):
        """The column page's finding builder sets subject.band_after (the section before the rank): the reply then gives one band of the same
        unit, anchored {"after": n}, as wide as the picture, in the ground and ink only; the opening picture is the same bytes as without it."""
        plain = self.ask(self.req()); self.assertNotIn("bands", plain)
        for fam, scene in (("renewable_share", "energy.turbine.band"), ("co2", "emissions.stack.band"), ("gdp", "trade.post.band"), ("energy_balance", "energy.pylon.band")):
            for after in (0, 1, 3):
                r = self.ask({**self.req(sub={"band_after": after}), "family": fam}); self.assertIn("svg", r, r)
                self.assertEqual(len(r["bands"]), 1); b = r["bands"][0]; self.band_gate(b)
                self.assertEqual((b["anchor"], b["scene"]), ({"after": after}, scene)); self.assertNotIn("bands", r["composition"])
                self.assertEqual(r["svg"], self.ask({**self.req(), "family": fam})["svg"], fam)      # the band leaves the opening as it was
        r = self.ask(self.req(sub={"band_after": 1.0})); self.assertEqual(r["bands"][0]["anchor"], {"after": 1})
        r = self.ask({**self.req(sub={"band_after": 1}), "width": 1000}); self.band_gate(r["bands"][0], 1000.0)

    def test_the_band_is_the_seeds_and_the_units_own(self):
        a = self.ask(self.req(sub={"band_after": 1}))["bands"][0]["svg"]
        self.assertEqual(a, self.ask(self.req(sub={"band_after": 1}))["bands"][0]["svg"])
        self.assertEqual(a, self.ask(self.req(32, 3, sub={"band_after": 1}))["bands"][0]["svg"])      # not the finding's counts: scenery
        self.assertNotEqual(a, self.ask(self.req(sub={"band_after": 1}, composition={"seed": 5}))["bands"][0]["svg"])
        self.assertNotEqual(a, self.ask({**self.req(sub={"band_after": 1}), "family": "co2"})["bands"][0]["svg"])
        self.assertLess(len(self.ask(self.req(sub={"band_after": 1}, composition={"hatch": 0}))["bands"][0]["svg"]), len(a) / 2)

    def test_band_after_that_is_no_section_index_is_refused_and_other_renderers_draw_no_band(self):
        for bad in (-1, True, 1.5, "1", [1]):
            r = self.ask(self.req(sub={"band_after": bad})); self.assertEqual(list(r), ["refused"], (bad, r)); self.assertIn("band_after", r["refused"][0])
        plain = self.req(sub={"band_after": 1}); del plain["subject"]["look"]
        self.assertNotIn("bands", self.ask(plain))      # the band is the etching's: another drawing gives none

    def test_a_band_with_band_names_draws_its_sections_motif_once_a_page(self):
        """With band_names (each section's name codes) the band belongs to the section after it and draws the shape etch_renderer.band_motifs
        gives that section's names, never the opening's unit or another drawn one: a section that names a listed part draws its piece (its scene
        by_<code>); one whose piece the opening draws already takes the next of band_next, its scene marked repeat; one that names nothing listed
        (a place: until 12-01 the topic's next shape, marked no_piece) gets no band (rules-1130 r24); no shape left, no band. A default place whose section names nothing listed gives way
        to the first later section that does (the anchor says where)."""
        band = lambda fam, names, after=0: (lambda r: (r["scene"], [(b["scene"], b["anchor"]) for b in r.get("bands") or []]))(
            self.ask({**self.req(sub={"band_after": after, "band_names": names}), "family": fam}))
        # the opening draws turbines (the renewable share): coal's section the chimneys, wind's (a turbine again) the grid's towers, marked repeat
        self.assertEqual(band("renewable_share", [[], ["coal"]]), ("energy.turbine.tally", [("energy.stack.by_coal.band", {"after": 0})]))
        self.assertEqual(band("renewable_share", [[], ["wind"]]), ("energy.turbine.tally", [("energy.pylon.repeat.band", {"after": 0})]))
        # a place has no piece: no band (q1's and q4's sections over the band name places only; the towers and the pillars drawn there until
        # 12-01 were a picture of nothing the section names)
        self.assertEqual(band("renewable_share", [[], ["SE", "NL"], ["SE"]], 1), ("energy.turbine.tally", []))
        self.assertEqual(band("co2", [[], ["AUS", "IND"]]), ("emissions.stack.tally", []))
        # the opening draws the pillars and the section names no piece: no shape is left, the band is left out (one motif, once a page)
        self.assertEqual(band("gdp", [[], ["USA"]]), ("trade.post.tally", []))
        # the default place's section names no piece, a later one does: the band moves to stand over it
        self.assertEqual(band("renewable_share", [["DE"], [], ["DE"], ["coal"]]), ("energy.turbine.tally", [("energy.stack.by_coal.band", {"after": 2})]))
        for fam in ("renewable_share", "co2", "gdp", "energy_balance"):
            for names in ([[], ["coal"]], [[], ["wind", "coal"]], [[], ["SE"]], [["x"], ["gas"], ["RA300"]]):
                opening, bands = band(fam, names)
                units = [opening.split(".")[1]] + [s.split(".")[1] for s, _ in bands]
                self.assertEqual(len(units), len(set(units)), (fam, names, units))
                for s, at in bands:      # a shape of the section's own names, else of band_next
                    fits = [u for c in names[at["after"] + 1] for u in R.ER["band_motifs"].get(c, [])] + R.ER["band_next"].get(R.topic_of(fam), []) + R.ER["band_next"]["default"]
                    self.assertIn(s.split(".")[1], fits, (fam, names, s))
        r = self.ask({**self.req(sub={"band_after": 0, "band_names": [[], ["coal"]]}), "family": "renewable_share"}); self.band_gate(r["bands"][0])

    def test_a_section_whose_title_names_no_piece_gives_the_band_the_categories_its_chart_draws(self):
        """band_data (each section's categories as its chart draws them, the chart's order): read after the title's names, so a section whose
        title names only a place takes the first of its categories with a shape the page does not draw yet (the opening's turbines drawn:
        fossil's chimneys over the renewables; the uses' houses), its scene the code it came from; a later section can be the one that
        gives it; a band_data that is no list of codes, or of another length than band_names, is refused."""
        band = lambda names, data, after=0, fam="renewable_share": [(b["scene"], b["anchor"]) for b in self.ask(
            {**self.req(sub={"band_after": after, "band_names": names, "band_data": data}), "family": fam}).get("bands") or []]
        self.assertEqual(band([[], []], [[], ["renewable", "fossil", "nuclear"]]), [("energy.stack.by_fossil.band", {"after": 0})])
        self.assertEqual(band([[], ["DE"], ["DE"]], [[], ["DE"], ["ind", "tra", "hh"]]), [("energy.house.by_hh.band", {"after": 1})])
        self.assertEqual(band([[], ["coal"]], [[], ["hh"]]), [("energy.stack.by_coal.band", {"after": 0})])      # the title's name first
        self.assertEqual(band([[], ["SE"]], [[], ["SE", "NL"]]), [])  # places only: no piece, no band
        for bad in ("x", [[], "hh"], [[]], [[], [1]]):
            r = self.ask(self.req(sub={"band_after": 0, "band_names": [[], []], "band_data": bad}))
            self.assertEqual(list(r), ["refused"], (bad, r)); self.assertIn("band_data", r["refused"][0])

    def test_every_band_is_half_a_megabyte_at_most(self):
        """Every unit's band (the turbine's, the chimneys', the towers', the pillars' and the band pieces') as the reply carries it, for two
        seeds and with full hatching, stays within 500 000 bytes: its hatch strokes simplified to within half a frame px (BAND_SIMP)."""
        ED = etch_module()
        for unit in ED.UNITS:
            for seed in (21, 5):
                b = ED.band("#ffffff", "#292928", seed=seed, unit=unit, hatch=1.0)
                svg = f'<g transform="scale({1140 / ED.BW:.5f})">{b["inner"]}</g>'
                self.assertLessEqual(len(svg.encode()), 500_000, (unit, seed, len(svg)))
        self.assertGreater(ED.BAND_SIMP, 0); self.assertLessEqual(ED.BAND_SIMP, 0.5)
        pts = [(x, 100 + 0.3 * ((x * 7) % 3)) for x in range(0, 200, 2)]
        self.assertLess(len(ED.simplify(pts, 0.5)), len(pts)); self.assertEqual(ED.simplify(pts, 0), pts)
        self.assertEqual(ED.simplify([(0, 0), (5, 3), (10, 0)], 0.5), [(0, 0), (5, 3), (10, 0)])      # a real bend is kept

    def band_piece(self, piece, codes):
        """One band piece (the etching's band-only units: solar, cooling, house): registered as the other units are (UNITS with a small and a far
        unit, a crest height in B_UNIT_H), mapped by each of `codes` in band_motifs, drawn as a band over a section naming one of them (no
        mark: the section's own piece) through the hero gate and the band gate (no text, no accent, greys only), from program-drawn paths
        alone (no image, no link, no file the drawing reads), and no opening hero (draw() says unavailable)."""
        ED = etch_module()
        self.assertIn(piece, ED.UNITS); self.assertIn(piece, ED.B_UNIT_H)
        U = ED.UNITS[piece]; self.assertTrue(callable(U["unit"]) and callable(U["tiny"])); self.assertIsNone(U["hero"])
        for h in (80, 30, 12):
            for d in (U["unit"](100.0, 200.0, h, 0.7), U["tiny"](100.0, 200.0, h, 0.7)):
                self.assertRegex(d, r"^M[-\d.,LCZMl ]+Z$"); self.assertLess(max(abs(float(v)) for v in re.findall(r"-?[\d.]+", d)), 400)
        for code in codes:
            self.assertEqual(R.ER["band_motifs"][code], [piece], code)
            r = self.ask({**self.req(sub={"band_after": 0, "band_names": [[], ["XX", code]]}), "family": "renewable_share"}); self.assertIn("svg", r, r)
            b = r["bands"][0]; self.assertEqual((b["scene"], b["anchor"]), (f"energy.{piece}.by_{code}.band", {"after": 0})); self.band_gate(b)
            self.assertNotRegex(b["svg"], r"<image|href|url\((?!#)")
        self.assertIn("unavailable", ED.draw(8, 2, "#c0392b", "#f8f6f3", "#222222", dict(sun="grey", rows=3, lit_scale=2.0, outline="on", hatch=1.0), unit=piece))
        # its band's own pieces, drawn as the band's slopes are (etched hatch strokes and ink lines over the paper, no body of a tone of its
        # own: every path is a stroke or the ground under one), placed mirrored on both slopes (a MEDIUM one each side, at least 40% of the
        # band's height, then smaller ones nearer the valley, each a step smaller), inside the frame and clear of the river at its foot; and
        # part of the band (a band without them is another drawing)
        places = ED.big_places(); sides = {}
        for x, yb, H, sd in places:
            self.assertIn((2 * ED.BIG_MID - x, yb, H, -sd), places); sides.setdefault(sd, []).append(H)
            P = ED.Pic("#ffffff", "#555555", "#ffffff", 21, 1.0); U["big"](P, "#ffffff", "#555555", 21, x, yb, H, sd); out = "".join(P.out)
            pts = [(float(a_), float(b_)) for a_, b_ in re.findall(r'[ML](-?[\d.]+),(-?[\d.]+)', out)]
            ys = [q[1] for q in pts]; xs = [q[0] for q in pts]
            self.assertGreaterEqual(max(ys) - min(ys), 0.85 * H, (piece, x)); self.assertGreaterEqual(min(ys), 0); self.assertLessEqual(max(ys), ED.BH)
            self.assertGreater(min(xs), 0); self.assertLess(max(xs), ED.BW)
            fills = set(re.findall(r'<path d="[^"]*" fill="([^"]+)"', out)) - {"none", "#ffffff"}
            self.assertEqual(fills, set(), (piece, x))                                   # no filled body: tone is hatching
            self.assertGreaterEqual(len(re.findall(r'fill="none" stroke=', out)), 8, (piece, x))
            r0, r1 = ED.river_mid(yb) - ED.river_half(yb), ED.river_mid(yb) + ED.river_half(yb)
            self.assertTrue(max(q[0] for q in pts if q[1] > yb - 0.45 * H) < r0 or min(q[0] for q in pts if q[1] > yb - 0.45 * H) > r1, (piece, x, yb))
        for sd in (-1, 1):
            hs = sorted(sides[sd], reverse=True); self.assertGreaterEqual(hs[0], 0.4 * ED.BH); self.assertLessEqual(hs[0], 0.5 * ED.BH)
            self.assertTrue(all(0.5 <= b_ / a_ <= 0.7 for a_, b_ in zip(hs, hs[1:])), hs)  # each a step smaller: no jump to the crest rows
        # one technique throughout: the crest and far rows are etched as the pieces are (paper under hatch strokes, ink outlines), no row
        # drawn as a filled silhouette in the units' tones
        ink = ED.etch_ink("#ffffff", "#555555"); whole = ED.band("#ffffff", "#555555", unit=piece)["inner"]
        flat = {ED.mix("#ffffff", ink, ED.BT["unit"]), ED.mix("#ffffff", ink, ED.BT["far_unit"])}
        self.assertEqual(set(re.findall(r'<path d="[^"]*" fill="([^"]+)"', whole)) & flat, set(), piece)
        self.assertEqual(len(re.findall(r'fill="none" stroke="' + ink + r'" stroke-width="0.6" opacity="0.8"', whole)), 1, piece)   # the crest rows' outlines
        if piece == "solar":       # the panel tilts up toward the sky in perspective: the back edge higher and narrower, the rows foreshortened
            for H in (184.0, 108.0, 40.0):
                c, vs = ED.solar_panel(600.0, 380.0, H)
                self.assertLess(c[2][1], c[1][1]); self.assertLess(c[2][0] - c[3][0], c[1][0] - c[0][0])
                self.assertLess(c[0][1] - c[3][1], 0.6 * (c[1][0] - c[0][0]))      # seen from above: shallower than wide
                steps = [b - a for a, b in zip(vs, vs[1:])]; self.assertTrue(all(b < a for a, b in zip(steps, steps[1:])), steps)
        big = U.pop("big")
        try: self.assertLess(len(ED.band("#ffffff", "#555555", unit=piece)["inner"]), len(whole))
        finally: U["big"] = big
        if piece == "cooling":     # its steam rises into open sky: over no unit of the crest rows (they leave a gap there), inside the frame
            for x, yb, H, sd in places:
                if H < 0.4 * ED.BH: continue
                for lx, ly, r in ED.cooling_steam(x, yb, H, 21):
                    self.assertGreaterEqual(ly - r, 0)
                    for ux, uyb, uh, _ in ED.band_rows(21, "cooling"):
                        self.assertFalse(ux - uh * 0.4 - r < lx < ux + uh * 0.4 + r and uyb - uh - r < ly < uyb + r, (lx, ly, ux, uyb))
        src = open(os.path.join(HERO, "etch", "draw.py"), encoding="utf-8").read()
        self.assertNotRegex(src, r"\bopen\(|urllib|base64|<image")      # the etching reads no file and holds no picture: every piece is drawn by code
        self.assertIn(f"story.band.motif.{piece}", json.load(open(os.path.join(HERE, "..", "runtime", "leaves_py", "words.zh.json"), encoding="utf-8")))

    def test_the_solar_panel_is_a_band_piece(self): self.band_piece("solar", ("solar", "RA400", "RA410", "RA420"))

    def test_the_cooling_tower_is_a_band_piece(self): self.band_piece("cooling", ("nuclear", "N900H"))

    def test_the_house_is_a_band_piece(self): self.band_piece("house", ("hh", "households", "FC_OTH_HH_E"))

    def test_band_names_that_are_no_list_of_codes_are_refused_and_the_motif_table_is_data(self):
        for bad in ("SE", [["SE"], "NL"], [[1]], [[""]], [[]]):      # the last lists one section, none at the band's place 1
            r = self.ask(self.req(sub={"band_after": 1, "band_names": bad}))
            self.assertEqual(list(r), ["refused"], (bad, r)); self.assertIn("band_names", r["refused"][0])
        import importlib.util
        spec = importlib.util.spec_from_file_location("etch_draw", os.path.join(HERO, "etch", "draw.py")); ED = importlib.util.module_from_spec(spec); spec.loader.exec_module(ED)
        for code, units in R.ER["band_motifs"].items(): self.assertTrue(units and set(units) <= set(ED.UNITS), code)
        for topic, units in R.ER["band_next"].items(): self.assertTrue(set(units) <= set(ED.UNITS), topic)
        self.assertIn("default", R.ER["band_next"])

def etch_module():
    spec = importlib.util.spec_from_file_location("etch_draw", os.path.join(HERO, "etch", "draw.py")); ED = importlib.util.module_from_spec(spec); spec.loader.exec_module(ED)
    return ED


def lstar(hex_colour):
    """CIE L* of a #rrggbb colour (sRGB, D65)."""
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    y = sum(w * f(int(hex_colour[i:i + 2], 16) / 255) for w, i in ((0.2126, 1), (0.7152, 3), (0.0722, 5)))
    return 116 * y ** (1 / 3) - 16 if y > 216 / 24389 else 24389 / 27 * y


# In the page's browser: each picture drawn on a canvas, its box of non-paper pixels (L* under 96, the 0.5% outliers trimmed on each side, as the
# reference was measured), and in that box the 5th-percentile L* and the share of pixels darker than dark_l, the whole box's and each of its
# ninths' (a 3x3 grid, row by row from the top left).
RASTER_JS = r"""
function lstar(r,g,b){const f=c=>{c/=255;return c<=0.04045?c/12.92:Math.pow((c+0.055)/1.055,2.4)};const Y=0.2126*f(r)+0.7152*f(g)+0.0722*f(b);
 return Y>216/24389?116*Math.cbrt(Y)-16:24389/27*Y;}
function stats(img,darkL){const c=document.createElement('canvas');c.width=img.naturalWidth;c.height=img.naturalHeight;const x=c.getContext('2d');
 x.drawImage(img,0,0);const W=c.width,H=c.height,d=x.getImageData(0,0,W,H).data,L=new Float32Array(W*H),cx=new Float64Array(W),cy=new Float64Array(H);let nd=0;
 for(let i=0;i<W*H;i++){const l=lstar(d[4*i],d[4*i+1],d[4*i+2]);L[i]=l;if(l<96){cx[i%W]++;cy[(i/W)|0]++;nd++;}}
 const cut=h=>{let lo=0,hi=h.length-1,s=0;for(let i=0;i<h.length;i++){s+=h[i];if(s>0.005*nd){lo=i;break;}}s=0;for(let i=h.length-1;i>=0;i--){s+=h[i];if(s>0.005*nd){hi=i;break;}}return [lo,hi];};
 const [x0,x1]=cut(cx),[y0,y1]=cut(cy);const v=[];let dk=0;const bw=x1-x0+1,bh=y1-y0+1,rn=new Float64Array(9),rd=new Float64Array(9);
 for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){const l=L[y*W+x];v.push(l);const r=3*Math.min(2,Math.floor(3*(y-y0)/bh))+Math.min(2,Math.floor(3*(x-x0)/bw));
  rn[r]++;if(l<darkL){dk++;rd[r]++;}}
 v.sort((a,b)=>a-b);return {p5:v[Math.floor(0.05*(v.length-1))],dark:dk/v.length,ninths:Array.from(rd,(d,i)=>d/rn[i])};}
"""


class EtchQuiet(unittest.TestCase):
    """The etching and its band stay quieter than the page's one focal point: drawn between the page's ground and etch_ink (INK_SHARE of the
    way to the page's ink), they hold draw.py ETCH_GATE, measured on SCMP's in-page ink illustrations (the median of nine: the 5th-percentile
    L* 37.8, the share darker than L* 50 0.076). Every unit and both drawings, the q2 and q4 subjects among them."""
    SUBJECTS = [("turbine", "renewable_share", Etch.req(27, 6, sub={"band_after": 0, "lit_tone": "tint"})),
                ("pylon", "energy_balance", Etch.req(27, 6, sub={"band_after": 0, "lit_tone": "tint"})),
                ("stack", "co2", Etch.req(27, 6, sub={"band_after": 0, "lit_tone": "tint"})),
                ("post", "gdp", Etch.req(27, 6, sub={"band_after": 0, "lit_tone": "tint"})),
                ("pylon", "energy_balance", {"set": "default", "width": 1140, "lead": "level", "subject": {
                    "look": "etch", "kind": "tally", "lit_tone": "tint", "band_after": 0, "declared": {"count": 1, "total": 3}, "rule": {"k": 1, "op": "top"},
                    "members": [{"code": "fossil", "value": 0.768025164}, {"code": "other", "value": 0.025699161}, {"code": "renewable", "value": 0.206275674}]}}),
                ("stack", "co2", {"set": "default", "width": 1140, "lead": "level", "subject": {
                    "look": "etch", "kind": "tally", "lit_tone": "tint", "band_after": 0, "declared": {"count": 2, "total": 8}, "rule": {"op": "ge", "ref": 4.0},
                    "members": [{"code": c, "value": v} for c, v in (("BGD", 0.72), ("BRA", 2.32), ("CHN", 9.32), ("IDN", 2.87), ("IND", 2.17), ("NGA", 0.57),
                                                                     ("PAK", 0.81), ("USA", 13.62))]}})]

    def pictures(self):
        """[(name, svg document, w, h)] of every subject's opening and band, on the page's ground."""
        bg = R.page_colours(["--bg"])["--bg"]; out = []
        for unit, fam, inp in self.SUBJECTS:
            r = Etch.ask(None, {**inp, "family": fam}); self.assertIn("svg", r, (fam, r)); self.assertEqual(r["composition"]["unit"], unit, fam)
            b = r["bands"][0]
            for part, svg, w, h in (("opening", r["svg"], r["w"], r["h"]), ("band", b["svg"], b["w"], b["h"])):
                out.append((f"{fam}/{len(inp['subject']['members'])} {part}", f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
                            f'viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="{bg}"/>{svg}</svg>', w, h))
        return out

    def test_the_ink_is_a_share_of_the_page_s_ink_and_no_grey_is_darker_than_the_gate(self):
        """Every grey in the markup (fill, stroke, stop) is between the ground and etch_ink, so no pixel, however the strokes overlap, is darker
        than the gate's L*; the lit units' tint is the only colour that is no grey."""
        ED = etch_module(); cols = R.page_colours(["--bg", "--t-title"])
        self.assertTrue(0 < ED.INK_SHARE < 1); self.assertEqual(ED.etch_ink(cols["--bg"], cols["--t-title"]), ED.mix(cols["--bg"], cols["--t-title"], ED.INK_SHARE))
        self.assertGreaterEqual(lstar(ED.etch_ink(cols["--bg"], cols["--t-title"])), ED.ETCH_GATE["p5_min"])
        for name, svg, _, _ in self.pictures():
            greys = [c for c in set(re.findall(r'(?:fill|stroke|stop-color)="(#[0-9a-f]{6})"', svg)) if max(int(c[i:i + 2], 16) for i in (1, 3, 5)) - min(int(c[i:i + 2], 16) for i in (1, 3, 5)) <= 4]
            self.assertGreater(len(greys), 5, name)
            self.assertGreaterEqual(min(lstar(c) for c in greys), ED.ETCH_GATE["p5_min"], name)

    drawn_cache = None

    def drawn(self):
        """[(name, stats)] of every picture as Chrome draws it (drawn once for the class's tests)."""
        if EtchQuiet.drawn_cache is None: EtchQuiet.drawn_cache = self.draw_in_chrome()
        return EtchQuiet.drawn_cache

    @unittest.skipUnless(bake.chrome(), "no Chrome to draw in")
    def test_as_drawn_the_pictures_hold_the_gate(self):
        """Drawn by Chrome: each picture's 5th-percentile L* is no darker than ETCH_GATE p5_min and its share of pixels darker than dark_l is no
        more than dark_max."""
        g = etch_module().ETCH_GATE
        for name, st in self.drawn():
            self.assertGreaterEqual(st["p5"], g["p5_min"], name); self.assertLessEqual(st["dark"], g["dark_max"], name)

    @unittest.skipUnless(bake.chrome(), "no Chrome to draw in")
    def test_as_drawn_no_ninth_of_a_picture_is_darker_than_the_gate(self):
        """A whole-picture share hides a dark side (the q2 pylon and q4 chimney openings' side hills, 11-28: their bottom-left ninths 0.26 and
        0.24 darker than L* 50 while the whole held 0.08 and 0.06): in each ninth of every picture the share darker than dark_l is no more than
        ETCH_GATE region_max, the median of the nine SCMP pictures' darkest ninths (0.098). The masses darken by crossing strokes, not a slab:
        one hatch stroke over its fill stays lighter than dark_l."""
        ED = etch_module(); g = ED.ETCH_GATE
        self.assertEqual(g["region_max"], 0.098)
        cols = R.page_colours(["--bg", "--t-title"]); ink = ED.etch_ink(cols["--bg"], cols["--t-title"])
        for share in (ED.T["fg"], ED.T["mid_fill"], ED.BT["ridge"], ED.BT["fg"]):
            fill = ED.mix(cols["--bg"], ink, share * ED.MASS_K); a = ED.stroke_cap(fill, ink)
            one = ED.lum(fill) * (1 - a) + ED.lum(ink) * a; self.assertGreater(116 * one ** (1 / 3) - 16, g["dark_l"], share)
        for name, st in self.drawn():
            self.assertEqual(len(st["ninths"]), 9, name)
            self.assertLessEqual(max(st["ninths"]), g["region_max"], (name, [round(v, 3) for v in st["ninths"]]))

    def draw_in_chrome(self):
        import base64, tempfile
        ED = etch_module(); g = ED.ETCH_GATE; pics = self.pictures()
        imgs = "".join(f'<img id="i{i}" src="data:image/svg+xml;base64,{base64.b64encode(svg.encode()).decode()}">' for i, (_, svg, _, _) in enumerate(pics))
        html = (f'<!doctype html><meta charset="utf-8"><body>{imgs}<script>{RASTER_JS}window.onload=function(){{const r=[];'
                f'for(let i=0;i<{len(pics)};i++)r.push(stats(document.getElementById("i"+i),{g["dark_l"]}));const p=document.createElement("pre");'
                f'p.id="r";p.textContent=JSON.stringify(r);document.body.appendChild(p);}};</script></body>')
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, "page.html"); open(page, "w", encoding="utf-8").write(html)
            out = subprocess.run(bake.command(bake.chrome(), tmp, page, 1440), capture_output=True, text=True, timeout=180).stdout
        m = re.search(r'<pre id="r">(.*?)</pre>', out); self.assertIsNotNone(m, out[-400:]); got = json.loads(m.group(1))
        self.assertEqual(len(got), len(pics))
        return [(name, st) for (name, _, _, _), st in zip(pics, got)]


class EtchChild(unittest.TestCase):
    def test_the_etching_that_cannot_draw_replies_not_drawn_through_the_real_child(self):
        """15 lit of 31 (the nearest ridge holds etch_renderer.max_lit = 14): the real child process answers one line, not_drawn, never a crash;
        the default set on another drawing is not_drawn too."""
        for inp, word in ((Etch.req(31, 15), "lit units"), ({**Etch.req(sub={"kind": "rank"}), "set": "default"}, "default set")):
            p = subprocess.run([sys.executable, "-I", "-B", os.path.join(HERO, "run_hero.py")], input=json.dumps(inp) + "\n", capture_output=True, text=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr[-500:]); lines = [l for l in p.stdout.splitlines() if l.strip()]
            self.assertEqual(len(lines), 1, p.stdout); r = json.loads(lines[0])
            self.assertEqual(sorted(r), ["code", "unavailable"], r); self.assertEqual(r["code"], "not_drawn", r); self.assertIn(word, r["unavailable"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
