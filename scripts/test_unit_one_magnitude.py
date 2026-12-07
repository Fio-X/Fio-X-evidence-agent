"""One unit, one magnitude a page (12-06, legend census 2d): findings.with_groups lets a group of the words take a large-number unit ("big":
ten-thousand or hundred-million words, which layer 1's next_facts width_parts then applies) only as the one group of the page printing its unit. Before, a sentence's
group took the ten-thousand word while a picture (or another sentence) printed the same unit plain: q3 "4,397 GWh" beside "total 277 ten-thousand GWh", q6 "294,385 people"
beside "58.7 ten-thousand people" (17 of the 97 census pages). The unit is a format's suffix with its spaces dropped (the request's fmt_defs).
  * with_groups alone: a words group beside a picture's group in its unit is not big; beside one in another unit it stays big; two words
    groups in one unit are neither big; a lone words group stays big (the rule takes nothing else away);
  * the composed pages of three shapes (a ranking with a whole, twelve economies, a composition like q3), their values scaled to ten-thousand sizes:
    no big words group shares its unit with another group of the page.
Run: python3 -I -B scripts/test_unit_one_magnitude.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402

PEOPLE = {"ppl": {"scale": 1, "dec": 0, "suffix": " 人"}, "ppl2": {"scale": 1, "dec": 1, "suffix": "人"}, "gwh": {"scale": 1, "dec": 0, "suffix": " 吉瓦时"}}


def value(code, year, fmt):
    return {"table": "T", "filter": {"geo": code}, "time": year, "fmt": fmt}


def groups(facts, defs):
    """{(side, id): (big, {units})} of a page's declared facts."""
    out = {}
    for k, q in facts.items():
        if not isinstance(q, dict): continue
        sx = (defs.get(q.get("fmt")) or {}).get("suffix")
        u = re.sub(r"\s+", "", sx) if isinstance(sx, str) and sx.strip() else None
        for side in ("group", "leaf_group"):
            g = q.get(side)
            if isinstance(g, dict):
                e = out.setdefault((side, g["id"]), [g["big"], set()])
                e[1] |= {u} - {None}
    return out


def clashes(facts, defs):
    """The big words groups that share a unit with another group of the page (on either side)."""
    gs = groups(facts, defs)
    return [gid for gid, (big, us) in gs.items() if gid[0] == "group" and big and any(us & o for oid, (_, o) in gs.items() if oid != gid)]


class WithGroups(unittest.TestCase):
    def page(self, said_fmt, drawn_fmt, said2_fmt=None):
        """A headline printing two values ({a} to {b}, one sentence: one words group), a picture printing a third (c, another row),
        and (said2_fmt) an end line printing a fourth (d, its own words group)."""
        facts = {"a": value("AF", "2016", said_fmt), "b": value("AF", "2025", said_fmt), "c": value("SY", "2025", drawn_fmt)}
        if said2_fmt: facts["d"] = value("IQ", "2025", said2_fmt)
        page = {"title": "{a} 到 {b}", "dek": "", "end": "{d}" if said2_fmt else "", "facts": facts,
                "sections": [{"id": "s1", "layer": "rankbar"}], "leaves": {"rankbar": {"rows": [{"code": "SY", "value_text": "fact:c.n"}]}}}
        return FN.with_groups(page, PEOPLE)["facts"]

    def test_a_words_group_beside_a_picture_in_its_unit_is_not_big(self):
        for drawn in ("ppl", "ppl2"):   # " [person]" and "[person]": one unit, the spaces aside
            f = self.page("ppl", drawn)
            self.assertEqual((f["a"]["group"]["big"], f["b"]["group"]["big"]), (False, False), (drawn, f))
            self.assertEqual(clashes(f, PEOPLE), [])

    def test_beside_another_unit_it_stays_big(self):
        f = self.page("ppl", "gwh")
        self.assertEqual((f["a"]["group"]["big"], f["b"]["group"]["big"]), (True, True), f)

    def test_two_words_groups_in_one_unit_are_neither_big(self):
        f = self.page("ppl", "gwh", said2_fmt="ppl")
        self.assertNotEqual(f["a"]["group"]["id"], f["d"]["group"]["id"])
        self.assertEqual((f["a"]["group"]["big"], f["d"]["group"]["big"]), (False, False), f)

    def test_a_lone_words_group_stays_big(self):
        facts = {"a": value("AF", "2016", "ppl"), "b": value("AF", "2025", "ppl")}
        f = FN.with_groups({"title": "{a} 到 {b}", "dek": "", "end": "", "facts": facts, "sections": [], "leaves": {}}, PEOPLE)["facts"]
        self.assertEqual((f["a"]["group"]["big"], f["b"]["group"]["big"]), (True, True), f)

    def test_without_formats_the_old_rule_stands(self):
        # no fmt_defs (a caller that gives none): no unit is known, so only the data-row rule decides, as before
        facts = {"a": value("AF", "2016", "ppl"), "b": value("AF", "2025", "ppl"), "c": value("SY", "2025", "ppl")}
        page = {"title": "{a} 到 {b}", "dek": "", "end": "", "facts": facts, "sections": [{"id": "s1", "layer": "rankbar"}],
                "leaves": {"rankbar": {"rows": [{"code": "SY", "value_text": "fact:c.n"}]}}}
        self.assertTrue(FN.with_groups(page)["facts"]["a"]["group"]["big"])


class ComposedPages(unittest.TestCase):
    """The rule on whole composed pages: every candidate section the shape offers (the first four, as layer 1 hands them)."""

    def check(self, req, picks, compose=FN.compose):
        c = compose({**req, "picks": picks}) if compose is FN.compose else compose(req, picks)
        defs = {**(req.get("fmt_defs") or {}), **(req.get("chain_fmts") or {})}
        gs = groups(c["facts"], defs)
        self.assertTrue(any(us for _, us in gs.values()), "the page prints numbers in a unit")
        self.assertEqual(clashes(c["facts"], defs), [], picks)

    @staticmethod
    def scaled(req, unit):
        """req with its value format a unit's (scale 1, whole) and every main-table value times 1e5, so a big group would take ten-thousands."""
        req = dict(req)
        t = req["main"]["table"]
        req["rows"] = [{**r, "value": float(r["value"]) * 1e5} if r.get("table") == t else r for r in req["rows"]]
        req["fmt_defs"] = {**req["fmt_defs"], "v": {"scale": 1, "dec": 0, "suffix": f" {unit}"}}
        req["fmts"] = {**req["fmts"], "value": "v"}
        return req

    def test_ranking_shapes(self):
        import test_story_findings as TSF
        for mk, unit in ((TSF.eu27_request, "人"), (TSF.wb12_request, "吨")):
            req = self.scaled(mk()[0], unit)
            ids = [c["id"] for c in FN.candidates(req)[1]][:4]
            with self.subTest(shape=mk.__name__, picks=ids):
                self.check(req, ids)

    def test_composition_like_q3(self):
        import test_parts_story as TP
        req = TP.q3()[0] if isinstance(TP.q3(), tuple) else TP.q3()
        ids = [c["id"] for c in FN.candidates(req)[1]][:4]
        self.check(req, ids, compose=TP.compose_all)


if __name__ == "__main__":
    unittest.main()
