#!/usr/bin/env python3
"""Self-test of a story section's analysis paragraph (spec.sections[i].analysis): the node writes it from word-table templates
(findings.column_analysis for the single-column series story, parts_story whole/places/flow for the composition story), and the page
refuses an analysis paragraph a sentence of which prints no ledger number, or that holds more than story.ANALYSIS_MAX sentences
(story.analysis_test, the analysis test).
  - series (page_story, single column): the q1 shape (twenty-seven members, a map), the q4 shape (twelve economies, no map) and the q1
    shape with one member that fell (the largest mover went the other way);
  - composition (composition_story): the q3 shape (twenty places, four parts), six parts over twelve places (one year, and over the
    years: its change section's largest mover went against the pooled total), and q2's one place with its uses (the flow).
Checked on each: every section that draws a chart with its own title has an analysis paragraph of at most three sentences, each sentence
holding two fact slots or more ({key}, a year or a name not counted), each fact one the composed page declares and the test ledger
computes; the page drawn by the real page child prints the paragraph (p.an) with every sentence holding a ledger number; a paragraph
edited to a sentence of words alone, or to four sentences, refuses the page naming the analysis test.
Run: python3 -I -B scripts/test_story_analysis.py"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import run  # noqa: E402
import story  # noqa: E402
import test_parts_story as TPS  # noqa: E402
import test_story_findings as TSF  # noqa: E402

STOP = "。"   # the Chinese full stop a template's sentence ends on
SLOT = re.compile(r"\{([a-z0-9_]+)(\.[a-z.]+)?\}")


def fact_slots(sentence):
    """The fact keys a wording's sentence prints as numbers: {key} or {key.n}; a year ({key.t}) or a name ({name.X}) is no number."""
    return [k for k, part in SLOT.findall(sentence) if k != "name" and part in ("", ".n")]


def sentences(wording):
    return [s for s in wording.split(STOP) if s.strip()]


def column_page(mk, picks, edit=None):
    """(composed, the page child's last reply) of the single-column story, its sections edited by `edit` before the page is drawn."""
    FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
    try:
        req, names = mk()
        composed = FN.compose({**req, "picks": picks})
    finally:
        FN.COLUMN_MEMBERS = 10 ** 6
    if edit: edit(composed["sections"])
    rows, _ = TSF.ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": "k", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"],
            "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**TSF.FMT_DEFS, **req.get("fmt_defs", {}), "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = req["main"].get("members") or sorted({r["dims"][req["main"]["by"]] for r in req["rows"] if r["table"] == req["main"]["table"]})
    line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": TSF.SHAPES, "members": members}, **kv}, ensure_ascii=False)
    layers = [x["layer"] for x in composed["sections"]]
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    go = lambda text: subprocess.run([sys.executable, "-I", "-B", run.__file__], input=text, capture_output=True, text=True, timeout=180, check=True).stdout
    got = [json.loads(x) for x in go("\n".join(lines) + "\n").splitlines()]
    if [g for g in got if "refused" in g or "error" in g]: return composed, {"refused": got}
    ask = {"phase": "page", "layers": {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}, "sizes": {}}
    return composed, json.loads(go("\n".join(lines + [json.dumps(ask, ensure_ascii=False)]) + "\n").splitlines()[-1])


SERIES = {"q1": (TSF.column_q1, ["rank", "movers", "level", "map"]), "q4": (TSF.column_q4, ["rank", "movers", "level"]),
          "q1_one_fell": (TSF.column_q1_one_fell, ["rank", "movers", "level", "map"])}
PARTS = ("q3", "six", "q2_flow", "six_years", "three_years")   # six_years, three_years: change sections whose largest mover went against, or past, the pooled total


class Analysis(unittest.TestCase):
    def paragraphs(self, what, composed, facts):
        """Each titled section's analysis wording, checked: three sentences at most, each of two fact slots or more, every slot a declared
        and computed fact; returns how many sections hold one."""
        held = 0
        for s in composed["sections"]:
            if s.get("title") is None: continue
            an = s.get("analysis")
            self.assertTrue(an, (what, s["id"], "no analysis paragraph"))
            held += 1
            said = sentences(an)
            self.assertTrue(1 <= len(said) <= story.ANALYSIS_MAX, (what, s["id"], said))
            for x in said:
                ks = fact_slots(x)
                self.assertGreaterEqual(len(ks), 2, (what, s["id"], x))
                for k in ks:
                    self.assertIn(k, composed["facts"], (what, s["id"], k))
                    self.assertIn(k, facts, (what, s["id"], k))
        return held

    def test_series_sections_hold_an_analysis_of_ledger_numbers(self):
        for shape, (mk, picks) in SERIES.items():
            with self.subTest(shape=shape):
                composed, last = column_page(mk, picks)
                self.assertIn("html", last, (shape, last))
                req, names = mk()
                _, facts = TSF.ledger(req, composed, names)
                n = self.paragraphs(shape, composed, facts)
                ps = re.findall(r'<p class="an" data-part="analysis">(.*?)</p>', last["html"], re.S)
                self.assertEqual(len(ps), n, shape)
                for p in ps: self.assertIsNone(story.analysis_test(p), (shape, story.plain(p)))

    def test_composition_sections_hold_an_analysis_of_ledger_numbers(self):
        for shape in PARTS:
            with self.subTest(shape=shape):
                req, composed, facts, _, html, _ = TPS.page(self, shape)
                self.paragraphs(shape, composed, facts)
                ps = re.findall(r'<p class="an" data-part="analysis">(.*?)</p>', html, re.S)
                self.assertEqual(len(ps), len(composed["sections"]), shape)
                for p in ps: self.assertIsNone(story.analysis_test(p), (shape, story.plain(p)))

    def test_shares_the_composition_analysis_prints_are_of_one_whole(self):
        """A share an analysis sentence prints is a share fact over one whole (its b a total value fact), never a sum or a difference of
        shares of two wholes."""
        for shape in PARTS:
            with self.subTest(shape=shape):
                req, names = TPS.SHAPE_OF[shape]()
                composed = FN.compose({**req, "picks": [c["id"] for c in FN.candidates(req)[1]][:4]})
                for s in composed["sections"]:
                    for k in fact_slots(s.get("analysis") or ""):
                        f = composed["facts"][k]
                        if f.get("fmt") == "pct":
                            self.assertEqual(f.get("op"), "share", (shape, k))
                            self.assertEqual(composed["facts"][f["b"]].get("op", "value"), "value", (shape, k))

    def test_a_sentence_of_words_alone_refuses_the_page(self):
        mk, picks = SERIES["q4"]
        def words_alone(secs):
            s = next(x for x in secs if x.get("analysis"))
            s["analysis"] = s["analysis"] + "words alone" + STOP
        _, last = column_page(mk, picks, words_alone)
        self.assertIn("refused", last)
        self.assertIn("the analysis test", json.dumps(last), last)
        self.assertIn("prints no number from the ledger", json.dumps(last), last)

    def test_four_sentences_refuse_the_page(self):
        mk, picks = SERIES["q1"]
        def four(secs):
            s = next(x for x in secs if x.get("analysis") and len(sentences(x["analysis"])) == 2)
            s["analysis"] = s["analysis"] * 2
        _, last = column_page(mk, picks, four)
        self.assertIn("refused", last)
        self.assertIn("the analysis test", json.dumps(last), last)
        self.assertIn("more than 3", json.dumps(last), last)

    def test_the_analysis_test_reads_sentences(self):
        num = '<span data-src="fact:a">1.5</span>'
        year = '<span data-src="fact:a.t.y">2020</span>'
        self.assertIsNone(story.analysis_test(f"x {num}{STOP}y {num}{STOP}"))
        self.assertIn("sentence 2", story.analysis_test(f"x {num}{STOP}y {year}{STOP}"))   # a year alone is no number
        self.assertIn("more than 3", story.analysis_test((f"x {num}{STOP}") * 4))


if __name__ == "__main__":
    unittest.main()
