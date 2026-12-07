"""The page's h1 may be a question or a label (12-03): where the h1 prints no number from the ledger, the thesis is in the lead paragraph (the dek), which must
then hold a comparison word (story.LEAD_COMPARE) and a number from the ledger (the lead test, story.py story_page); an h1 that states its conclusion (prints a
ledger number) is judged as before. Red and the headline's contrast follow the thesis: the h1's names, else the dek's (story.thesis_wording), and so does
the page-good colour judge's "the accent is the title's object" (scripts/colour_meaning.py rule (b): the h1's names, else the lead paragraph's).
Run: python3 -I -B scripts/test_story_lead_thesis.py"""
import json
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import colour_meaning as CM  # noqa: E402
import story as ST  # noqa: E402
import test_story_opening_caption as T  # noqa: E402
from test_story_findings import FMT_DEFS, SHAPES, ledger  # noqa: E402


def reply(edit):
    """The page child's last reply (not asserted) for the rate request's page (rank, ends) with `edit` applied to the composed page."""
    req, names = T.rate_request(10.5), T.RATE_NAMES
    composed = T.FN.compose({**req, "picks": ["rank", "ends"]}); edit(composed)
    rows, _ = ledger(req, composed, names)
    spec = {"title": composed["title"], "kicker": "失业率", "dek": composed["dek"], "end": composed["end"], "source": "s", "refs": [], "facts": composed["facts"],
            "sections": composed["sections"], "tables": {t: {"id": t} for t in sorted({r["table"] for r in req["rows"]})},
            "fmts": {**FMT_DEFS, **req["fmt_defs"], "n": {"scale": 1, "dec": 0, "suffix": ""}, "time": {}},
            "hero": {"data": {}, "leaves": composed["leaves"], "style": dict(composed.get("style", {}))}}
    members = sorted({r["dims"][req["main"]["by"]] for r in req["rows"] if r["table"] == req["main"]["table"]})
    line = lambda **kv: json.dumps({"node": "page_story", "panel": {"w": 1140, "h": 0, "frame": None}, "rows": rows,
                                    "knobs": {"spec": spec, "labels": names, "shapes": SHAPES, "members": members}, **kv}, ensure_ascii=False)
    layers = [x["layer"] for x in composed["sections"]]
    lines = [line(phase="size")] + [line(layer=n) for n in layers]
    go = lambda ls: [json.loads(x) for x in subprocess.run([sys.executable, "-I", "-B", T.run.__file__], input="\n".join(ls) + "\n",
                                                           capture_output=True, text=True, timeout=120, check=True).stdout.splitlines()]
    got = go(lines)
    bodies = {n: g.get("svg") or g.get("html") for n, g in zip(layers, got[1:])}
    return composed, go(lines + [json.dumps({"phase": "page", "layers": bodies, "sizes": {}}, ensure_ascii=False)])[-1]


def label(title):
    """An edit: the h1 becomes `title` (a label or a question, no number), the dek the finding's conclusion (its old title) and its old text."""
    def ed(c):
        c["dek"] = c["title"] + "。"
        c["title"] = title
    return ed


class LeadTest(unittest.TestCase):
    def test_a_conclusion_h1_is_judged_as_before(self):
        comp, r = reply(lambda c: None); self.assertIn("html", r, r)

    def test_a_label_h1_with_the_thesis_in_the_lead_passes(self):
        for title in ("欧盟各国的失业率", "欧盟哪国失业率最高？"):
            comp, r = reply(label(title)); self.assertIn("html", r, (title, r.get("refused")))
            h = r["html"]; self.assertIn(title.rstrip("？"), re.sub(r"<[^>]+>", "", re.search(r"<h1>.*?</h1>", h, re.S)[0]))
            dek = re.search(r'<p class="dek">(.*?)</p>', h, re.S)[1]; self.assertTrue(ST.number_entries(dek)); self.assertTrue(any(w in re.sub(r"<[^>]+>", "", dek) for w in ST.LEAD_COMPARE))

    def test_a_label_h1_with_a_lead_that_compares_nothing_is_refused(self):
        def ed(c): c["title"] = "欧盟各国的失业率"; c["dek"] = "{r_es.t}，各方的值从高到低排开。"
        comp, r = reply(ed); self.assertIn("refused", r); self.assertTrue([w for w in r["refused"] if "the lead test" in w], r["refused"])

    def test_a_lead_whose_only_比_or_最_is_in_a_compound_that_compares_nothing_is_refused(self):
        # (12-04) "share", "recently" and the like hold the single characters the comparison list has; the lead test reads the template, not the filled-in names
        for said in ("{name.ES}占比是 {r_es}。", "{r_es.t}，最近是 {r_es}。", "{name.ES}最后是 {r_es}。"):
            with self.subTest(said=said):
                def ed(c, said=said): c["title"] = "欧盟各国的失业率"; c["dek"] = said
                comp, r = reply(ed); self.assertTrue([w for w in r.get("refused") or [] if "the lead test" in w], (said, r.get("refused")))
        def ok(c): c["title"] = "欧盟各国的失业率"; c["dek"] = "{name.ES}占比比 {r_cz} 高，是 {r_es}。"
        comp, r = reply(ok); self.assertIn("html", r, r.get("refused"))   # "share" beside a real "than"

    def test_a_label_h1_with_a_lead_that_prints_no_number_is_refused(self):
        def ed(c): c["title"] = "欧盟各国的失业率"; c["dek"] = "{name.ES}最高，{name.CZ}最低。"
        comp, r = reply(ed); self.assertTrue([w for w in r.get("refused") or [] if "the lead test" in w], r)


class ThesisNames(unittest.TestCase):
    def test_focus_reads_the_h1_names_else_the_lead_s(self):
        spec = {"title": "{name.ES}最高", "dek": "{name.CZ}最低"}; self.assertEqual(ST.thesis_wording(spec), "{name.ES}最高")
        spec = {"title": "欧盟各国的失业率", "dek": "{name.ES}最高，{name.CZ}最低"}; self.assertEqual(ST.thesis_wording(spec), spec["dek"])
        self.assertEqual(ST.page_focus(spec, {}), ["ES"]); self.assertEqual(ST.page_contrast(spec, {}, ["ES"]), ["CZ"])

    def test_the_colour_judge_takes_the_lead_s_names_when_the_h1_names_none(self):
        head = '<html><head><style>:root{--accent:#c93f2b;--bg:#ffffff}</style></head><body><header class="hh"><h1>{h1}</h1><p class="dek">{dek}</p></header>'
        body = '<section class="sec" data-id="s"><svg viewBox="0 0 100 50"><rect x="0" y="0" width="10" height="10" fill="var(--accent)" data-code="ES"/>' \
               '<text><tspan data-src="name:t:ES">西班牙</tspan></text></svg></section></body></html>'
        named = '<span data-src="name:t:ES">西班牙</span>最高'
        ok = head.replace("{h1}", "欧盟各国的失业率").replace("{dek}", named) + body
        self.assertEqual([w for w in CM.judge(ok)["why"] if w.startswith("(b)")], [])
        other = head.replace("{h1}", '<span data-src="name:t:CZ">捷克</span>最低').replace("{dek}", named) + body
        self.assertTrue([w for w in CM.judge(other)["why"] if "which the title does not name" in w])      # an h1 that names: judged by the h1, as before


if __name__ == "__main__":
    unittest.main(verbosity=1)
