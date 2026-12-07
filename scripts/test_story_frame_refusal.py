#!/usr/bin/env python3
"""Self-test of the story page's frame (runtime/leaves_py/story.py Frame): what its layers read is the hero with the accent its sections'
headlines give and the measure's Chinese name in the heads (accent_only, chinese_heads), and a spec those refuse is refused by the frame
with their reason, never drawn from the hero as handed (no fallback: a refusal is said, not swallowed). On three data shapes:
  - a rank page (the q4 shape: twelve economies, six years, the single-column story);
  - a composition page (the q3 shape: twenty places x four parts, node composition_story);
  - the EU energy story (the event chain, the target path, winners and losers, the pair bars).
Each is checked in process (the frame itself) and through the leaf child (run.py): a spec whose sections refuse is refused on the size line
and on every layer line with the sections' own reason.
Run: python3 -I -B scripts/test_story_frame_refusal.py"""
import copy
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import facts as FX  # noqa: E402
import findings as FN  # noqa: E402
import run  # noqa: E402
import story  # noqa: E402
import test_leaves_story as TLS  # noqa: E402
import test_parts_story as TPS  # noqa: E402
import test_story_findings as TSF  # noqa: E402


def rank_page():
    """(node, spec, request knobs, ledger rows, layers) of the q4 shape's single-column story, as test_story_single_focus composes it."""
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
    try:
        req, names = TSF.column_q4()
        composed = FN.compose({**req, "picks": ["rank", "movers", "level"]})
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6
    rows, _ = TSF.ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": "人均排放", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"],
            "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**TSF.FMT_DEFS, **req.get("fmt_defs", {}), "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in req["rows"] if r["table"] == req["main"]["table"]})
    return "page_story", spec, {"spec": spec, "labels": names, "shapes": TSF.SHAPES, "members": members}, rows, [s["layer"] for s in composed["sections"]]


def parts_page():
    """The same of the q3 composition's story, as test_parts_story composes it."""
    req, names = TPS.q3()
    composed = FN.compose({**req, "picks": [c["id"] for c in FN.candidates(req)[1]][:4]})
    rows, facts = TPS.ledger(req, composed, names)
    rows += [{"src": k, "text": v} for k, v in TPS.lines_held(composed["leaves"], facts)]
    spec = {"title": composed["title"], "kicker": "发电结构", "dek": composed["dek"], "end": composed.get("end"), "source": "s", "refs": [],
            "facts": composed["facts"], "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**TPS.FMT_DEFS, "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed["style"])}}
    knobs = {"spec": spec, **TPS.knob_names(req, names), "shapes": TPS.SHAPES, "members": req["main"]["members"]}
    return "composition_story", spec, knobs, rows, [s["layer"] for s in composed["sections"]]


def energy_page():
    """The same of the EU energy story test_leaves_story draws."""
    lines, _ = TLS.request()
    d = json.loads(lines[0])
    return "page_story", d["knobs"]["spec"], d["knobs"], d["rows"], list(TLS.DRAWN)


PAGES = {"rank": rank_page, "parts": parts_page, "energy": energy_page}


def child(node, knobs, rows, layers):
    """The leaf child's answers to the size line and each layer line."""
    line = lambda **kv: json.dumps({"node": node, "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows, "knobs": knobs, **kv}, ensure_ascii=False)
    text = "\n".join([line(phase="size")] + [line(layer=n) for n in layers]) + "\n"
    out = subprocess.run([sys.executable, "-I", "-B", run.__file__], input=text, capture_output=True, text=True, timeout=180, check=True).stdout
    return [json.loads(x) for x in out.splitlines()]


def two_of_a_layer(spec):
    """spec with its second section drawing the first's layer again (sections refuses: each leaf stands once on a page)."""
    bad = copy.deepcopy(spec)
    bad["sections"][1]["layer"] = bad["sections"][0]["layer"]
    return bad


class Frame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {k: mk() for k, mk in PAGES.items()}

    def test_the_frame_reads_the_hero_with_the_accent_and_the_heads(self):
        for k, (_, spec, *_) in self.pages.items():
            with self.subTest(page=k):
                s = copy.deepcopy(spec)
                f = story.Frame(None, s)
                self.assertEqual(f.h["leaves"], story.chinese_heads(s, story.accent_only(s)))
                self.assertEqual({x: v for x, v in f.h.items() if x != "leaves"}, {x: v for x, v in s["hero"].items() if x != "leaves"})

    def test_a_refused_spec_is_refused_by_the_frame_with_its_reason(self):
        for k, (_, spec, *_) in self.pages.items():
            for why, bad in (("drawn by two sections", two_of_a_layer(spec)), ("lists no sections", {**copy.deepcopy(spec), "sections": []})):
                with self.subTest(page=k, why=why):
                    with self.assertRaises(FX.Refused) as e: story.Frame(None, bad)
                    self.assertIn(why, str(e.exception))

    def test_the_pages_draw(self):
        """The three pages as handed are drawn on every line (the frame refuses none of them)."""
        for k, (node, _, knobs, rows, layers) in self.pages.items():
            with self.subTest(page=k):
                got = child(node, knobs, rows, layers)
                self.assertEqual(len(got), 1 + len(layers))
                self.assertFalse([g for g in got if "refused" in g or "error" in g], (k, got))

    def test_a_refused_spec_is_said_on_every_line(self):
        """The size line and each layer line refuse with the sections' reason; no layer is drawn from the hero as handed."""
        for k, (node, spec, knobs, rows, layers) in self.pages.items():
            with self.subTest(page=k):
                bad = two_of_a_layer(spec)
                got = child(node, {**knobs, "spec": bad}, rows, layers)
                self.assertEqual(len(got), 1 + len(layers))
                for name, g in zip(["size", *layers], got):
                    self.assertEqual(list(g), ["refused"], (k, name, g))
                    self.assertEqual(len(g["refused"]), 1, (k, name, g))
                    self.assertTrue(g["refused"][0].startswith(f"{name}: story: "), (k, name, g))
                    self.assertIn("drawn by two sections", g["refused"][0], (k, name, g))


if __name__ == "__main__":
    unittest.main()
