#!/usr/bin/env python3
"""(12-01, B1) The notes that state a quotient or a difference of two facts are marked for layer 1's quantity check (next_ledger
quantity_holds: data-cmp times | diff, data-a, data-b): a note of one <text> in g[data-notes] with the marks on its <text>, a wrapped
one in a <g> carrying them. On the composition pages (q3's shape, q2's run, five parts, six years of six parts): the places line against the whole, the rest line, the
kinds end note; on the single-column pages (q1's and q4's shapes): the dots' end notes against the mean, the rank's end notes, the level
line. Each mark names two facts the page defines and prints an entry of a third fact defined as that quotient (op times) or difference
(op minus) of the two, as layer 1 recomputes it; the mean's rebound line stays unmarked (no relation of two facts)."""
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "runtime", "leaves_py"), os.path.join(ROOT, "scripts")]
import wbkit as K  # noqa: E402

MARK = re.compile(r'<(text|g)\b[^>]*?data-cmp="(times|diff)" data-a="fact:([^"]+)" data-b="fact:([^"]+)"[^>]*>(.*?)</\1>', re.S)
OP = {"times": "times", "diff": "minus"}


def base(src):
    return src.split(".")[0]


AT = re.compile(r'<(text|g)\b([^>]*?data-cmp="(?:times|diff)" data-a="fact:([^"]+)" data-b="fact:([^"]+)"[^>]*)>(.*?)</\1>', re.S)


def operand_codes(facts, a, b):
    """The two operands' member codes as layer 1 reads them (next_ledger operand_codes): a share's code, here its numerator's;
    else, both reading a filter, each one's value on the one dimension the two filters differ on, where it is one code (a mean's
    list names none). Raises ValueError where the filters differ on no dimension or on more than one (layer 1 refuses the note)."""
    def filt(k):
        f = facts.get(k) or {}
        if f.get("op") == "share": f = facts.get(f.get("a")) or {}
        return f.get("filter") if isinstance(f.get("filter"), dict) else None
    fa, fb = filt(a), filt(b)
    if fa is None or fb is None: return []
    dims = sorted(d for d in set(fa) | set(fb) if fa.get(d) != fb.get(d))
    if len(dims) != 1: raise ValueError(f"the filters of {a} and {b} differ on {dims}, not on one")
    return [f[dims[0]] for f in (fa, fb) if isinstance(f.get(dims[0]), str)]


def naming_refusals(page, facts):
    """Layer 1's naming reading of every quantity mark (quantity_holds): its codes (operand_codes), the names it prints, a third
    code of those name rows, and data-at where one of two codes is unnamed; [] where every mark passes."""
    out = []
    for _, attrs, a, b, body in AT.findall(page):
        a, b = base(a), base(b)
        try: codes = operand_codes(facts, a, b)
        except ValueError as e: out.append(str(e)); continue
        named = re.findall(r'data-src="name:([^"]+):([^":]+)"', body)
        rows = {r for r, c in named if c in codes}
        if codes and not rows: out.append(f"{a}/{b} names neither of {codes}")
        third = [c for r, c in named if r in rows and c not in codes]
        if third: out.append(f"{a}/{b} names {third[0]}, a code of neither")
        unnamed = [c for c in codes if not any(r in rows and n == c for r, n in named)]
        at = re.findall(r'data-at="([^"]+)"', attrs)
        if len(codes) == 2 and len(unnamed) == 1 and (at[0] if at else None) != unnamed[0]: out.append(f"{a}/{b} leaves {unnamed[0]} unnamed at {at}")
    return out


def one_named_at(page, facts):
    """(unnamed code, data-at) of each mark naming one of its two operands' codes (operand_codes, as layer 1 reads them), the case
    layer 1 reads as standing at the unnamed one's bar (68 12-01 04:1x)"""
    out = []
    for _, attrs, a, b, body in AT.findall(page):
        codes = operand_codes(facts, base(a), base(b))
        named = {c for _, c in re.findall(r'data-src="name:([^"]+):([^":]+)"', body)}
        if len(codes) == 2 and len(set(codes) - named) == 1:
            at = re.findall(r'data-at="([^"]+)"', attrs)
            out.append(((set(codes) - named).pop(), at[0] if at else None))
    return out


class Checks:
    def marks(self, page, facts):
        """(rel, a, b, the third fact it prints) of every quantity mark on the page, each checked against the facts' definitions."""
        out = []
        for _, rel, a, b, body in MARK.findall(page):
            a, b = base(a), base(b)
            self.assertIn(a, facts); self.assertIn(b, facts)
            printed = {base(s[5:]) for s in re.findall(r'data-src="(fact:[^"]+)"', body)} - {a, b}
            k = [x for x in printed if (facts.get(x) or {}).get("op") == OP[rel] and {facts[x].get("a"), facts[x].get("b")} == {a, b}]
            self.assertTrue(k, (rel, a, b, sorted(printed)))
            self.assertTrue(any(facts[x]["a"] == a and facts[x]["b"] == b for x in k), (rel, a, b, k))   # a over b (a less b), in that order
            out.append((rel, a, b, k[0]))
        # every text of a g[data-notes] group carries data-cmp (layer 1's notes rule)
        for g in re.findall(r'<g data-notes="[^"]*">(.*?)</g>', page, re.S):
            for t in re.findall(r"<text\b[^>]*>", g): self.assertIn("data-cmp=", t, g[:200])
        return out


class Helper(unittest.TestCase):
    def test_one_text_goes_in_a_notes_group_and_several_in_one_marked_group(self):
        cmp = {"rel": "times", "a": "fact:x", "b": "fact:y"}
        one = '<text x="1" y="2">a</text>'
        self.assertEqual(K.cmp_mark(one, cmp), '<g data-notes="cmp"><text data-cmp="times" data-a="fact:x" data-b="fact:y" x="1" y="2">a</text></g>')
        two = one + '<text x="1" y="9">b</text>'
        self.assertEqual(K.cmp_mark(two, cmp), f'<g data-cmp="times" data-a="fact:x" data-b="fact:y">{two}</g>')
        self.assertEqual(K.cmp_mark(one, None), one); self.assertEqual(K.cmp_mark("", cmp), "")
        self.assertEqual(K.cmp_mark(one, cmp, at="AUS"), '<g data-notes="cmp"><text data-at="AUS" data-cmp="times" data-a="fact:x" data-b="fact:y" x="1" y="2">a</text></g>')
        self.assertTrue(K.cmp_mark(two, cmp, at="AUS").startswith('<g data-at="AUS" data-cmp="times"'))
        for bad in ({"rel": "max", "a": "fact:x", "b": "fact:y"}, {"rel": "times", "a": "x", "b": "fact:y"}, {"rel": "times", "a": "fact:x"}):
            with self.assertRaises(K.Refused): K.cmp_of(bad, "t")


class CompositionPages(unittest.TestCase, Checks):
    def page(self, shape):
        import test_parts_story as T
        x = unittest.TestCase()
        out = T.page(x, shape)
        html = max((v for v in (out if isinstance(out, tuple) else (out,)) if isinstance(v, str)), key=len)
        req, _ = {**T.SHAPE_OF, **T.REAL_OF}[shape]()
        ids = [c["id"] for c in T.FN.candidates(req)[1]][:4]
        return html, T.compose_all(req, ids)["facts"]   # the page T.page draws: every section (findings.on_topic's rule is tested in test_ontopic)

    def test_the_composition_notes_are_marked(self):
        seen = {}
        for shape in ("q3", "q2_real", "five", "six_years"):
            html, facts = self.page(shape)
            got = self.marks(html, facts)
            self.assertEqual(naming_refusals(html, facts), [], shape)   # layer 1's naming reading passes every mark
            seen[shape] = {k for *_, k in got}
            self.assertTrue(got, shape)
        everywhere = set().union(*seen.values())
        self.assertIn("kd_end_x", seen["q3"])          # the kinds end note: the largest against the second
        self.assertIn("so_places_px", seen["five"])    # the places line: the highest share against the whole's
        self.assertTrue({"so_places_px", "mv_ox", "kd_end_x"} <= seen["six_years"], seen)   # and the rest line: the largest mover against the rest


class ColumnPages(unittest.TestCase, Checks):
    @classmethod
    def setUpClass(cls):
        import test_story_findings as T
        cls.T = T; T.FN.COLUMN_MEMBERS = T.COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): cls.T.FN.COLUMN_MEMBERS = 10 ** 6

    def test_the_column_notes_are_marked(self):
        found = set()
        for mk in (self.T.column_q1, self.T.column_q4, lambda: self.T.column_q1_late(30.0)):
            req, names = mk()
            picks = ["rank", "movers", "level", "map"] if "points" in req else ["rank", "movers", "level"]
            composed, _, _, page = self.T.Findings._page(self, req, names, picks)
            found |= {k for *_, k in self.marks(page, composed["facts"])}
            self.assertEqual(naming_refusals(page, composed["facts"]), [], mk)   # (review 12-01) no "[A, A]": the member's dimension
            for unnamed, at in one_named_at(page, composed["facts"]):
                self.assertEqual(at, unnamed, "a note naming one operand stands at the other's row (data-at)")
                found.add("one_named_at")
        self.assertTrue({k for k in found if k.startswith("mv_ek_")}, found)   # the dots' end note against the mean's change
        self.assertNotIn("lv_gk", found)                                      # (12-04) the level (the mean) is no section: no line of the gap over the mean's change
        self.assertIn("one_named_at", found)                                  # q4's rank end note names USA and stands at AUS's bar

    def test_a_page_with_fixed_dimensions_reads_its_members_on_the_dimension_they_differ_on(self):
        # (review 12-01) a Eurostat page's value facts read {freq, unit, geo: code} (filt): a filter's first value by key order is
        # freq "A", which the old reading took as both members' code and refused the rank's end note; the members are on geo
        req, names = self.T.column_q4()
        t = req["main"]["table"]
        for r in req["rows"]:
            if r.get("table") == t:
                d = dict(r["dims"]); d["geo"] = d.pop("country"); r["dims"] = {"freq": "A", "unit": "PC", **d}
        req["main"] = {**req["main"], "by": "geo", "filter": {**(req["main"].get("filter") or {}), "freq": "A", "unit": "PC"}}
        composed, _, _, page = self.T.Findings._page(self, req, names, ["rank", "movers", "level"])
        facts = composed["facts"]
        self.assertTrue([1 for _, _, a, _, _ in AT.findall(page) if sorted((facts.get(base(a)) or {}).get("filter") or {}) == ["freq", "geo", "unit"]])
        self.assertEqual(naming_refusals(page, facts), [])
        first = lambda f, a, b: [v for k in (a, b) for q in [(f.get(k) or {}).get("filter")] if isinstance(q, dict) for v in [sorted(q.items())[0][1]] if isinstance(v, str)]
        global operand_codes
        keep, operand_codes = operand_codes, first   # the old reading, a filter's first value: both "A", refused
        try: self.assertTrue(any("['A', 'A']" in o for o in naming_refusals(page, facts)))
        finally: operand_codes = keep
        self.assertEqual(one_named_at(page, facts), [("AUS", "AUS")])   # the rank's end note names USA and stands at AUS's bar


if __name__ == "__main__":
    unittest.main()
