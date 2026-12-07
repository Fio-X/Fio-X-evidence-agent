"""Self-test of three shared pieces of the leaf pages (runtime/leaves_py), each on two data shapes:
- scmp.focus_numbers: one focal point in the page head. A count of the members drawn (a fact of op "n") is ink, the headline's
  first other number keeps the accent, the lead's first only when the headline has none, every other number is ink; a page with
  no ledger keeps its head. Shapes: the q5 change page (the headline holds the count alone, the lead the change) and the q6 column
  page (the count and a multiple in the headline, two values in the lead).
- column.points_bars / column_shell: change bars whose values print in percentage points say so on the unit line, not the
  measure's percent; a change in a unit of its own, a level page or a page with a map panel keeps the unit line layer 1 wrote.
  Only the line's unit is swapped (column.points_unit): what layer 1 wrote after it (a member basis with its marked count and
  the places with no data) stays, and a unit that is the unit table's marked name row (% year-on-year) stays with the points said
  after it. Shapes: a plain percent with a group's basis after it, and a marked rate of change.
- scmp.named_refs / footer: a table id the source line prints bare gets the word table's reviewed short name after it; an id
  with a title after it, or with no short name, is left as it is. Shapes: a World Bank indicator and a Eurostat table.
Run: python3 -I -B scripts/test_leaves_head_focus.py"""
import os
import re
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
import column  # noqa: E402
import facts as FX  # noqa: E402
import findings  # noqa: E402
import scmp  # noqa: E402
from words import word  # noqa: E402


def num(key, text):
    """A number as facts.fill prints it with a ledger: the bare entry in <b class="n">, its unit after it."""
    return f'<b class="n"><span data-src="fact:{key}.n">{text}</span></b>'


def head(h1, dek):
    return f'<header class="hh wide"><div><div class="kicker">k</div><h1>{h1}</h1><p class="dek">{dek}</p></div></header>'


def tones(html, part):
    """[(fact key, ink?)] of the numbers of the h1 or the dek, in order."""
    inner = re.search(r"<h1>(.*?)</h1>" if part == "h1" else r'<p class="dek">(.*?)</p>', html, re.S).group(1)
    return [(k, bool(t)) for t, k in re.findall(r'<b class="n"( data-tone="ink")?><span data-src="fact:([a-z0-9_]+)\.n">', inner)]


class FocusNumbers(unittest.TestCase):
    def setUp(self):
        FX.LEDGER = {}

    def tearDown(self):
        FX.LEDGER = None

    def test_q5_shape_the_count_is_ink_and_the_lead_s_change_keeps_the_accent(self):
        spec = {"facts": {"drawn": {"op": "n", "by": "geo", "fmt": "n"}, "lead": {"op": "minus", "a": "x", "b": "y", "fmt": "pp"}}}
        h = head(f"A among the {num('drawn', '8')} economies rose most", f"A among the {num('drawn', '8')} economies rose by {num('lead', '4.4')} points")
        out = scmp.focus_numbers(spec, h)
        self.assertEqual(tones(out, "h1"), [("drawn", True)])
        self.assertEqual(tones(out, "dek"), [("drawn", True), ("lead", False)])

    def test_q6_shape_the_headline_s_multiple_keeps_the_accent_and_the_lead_is_ink(self):
        spec = {"facts": {"mean_n": {"op": "n", "fmt": "n"}, "times": {"op": "times", "a": "hi", "b": "lo", "fmt": "times"},
                          "hi": {"table": "t", "fmt": "persons"}, "lo": {"table": "t", "fmt": "persons"}}}
        h = head(f"A leads the {num('mean_n', '20')} origins, {num('times', '1.2')} times the second",
                 f"A {num('hi', '112,310')}, B {num('lo', '21,360')}")
        out = scmp.focus_numbers(spec, h)
        self.assertEqual(tones(out, "h1"), [("mean_n", True), ("times", False)])
        self.assertEqual(tones(out, "dek"), [("hi", True), ("lo", True)])
        # the text and its marks are unchanged: only the tone attribute is added
        self.assertEqual(out.replace(' data-tone="ink"', ""), h)

    def test_no_ledger_keeps_the_head_and_the_shell_carries_the_ink_rule_only_when_used(self):
        FX.LEDGER = None
        h = head(num("drawn", "8"), num("lead", "4.4"))
        self.assertEqual(scmp.focus_numbers({"facts": {"drawn": {"op": "n"}}}, h), h)
        self.assertNotIn(scmp.FOCUS_CSS, scmp.shell(types.SimpleNamespace(t=lambda s: s), {"source": "s"}, h))
        FX.LEDGER = {}
        inked = scmp.focus_numbers({"facts": {"drawn": {"op": "n"}}}, h)
        self.assertIn(scmp.FOCUS_CSS, scmp.shell(types.SimpleNamespace(t=lambda s: s), {"source": "s"}, inked))


class PointsUnitLine(unittest.TestCase):
    def frame(self, texts, change=True):
        FX.LEDGER = {"period:T:2016": "2016", "period:T:2025": "2025", **{f"fact:chg.{k}": v for k, v in texts.items()},
                     **{f"fact:chg.{k}.n": v.split(" ")[0] for k, v in texts.items()}}
        return types.SimpleNamespace(change=change, d={"family": "chg", "t0": "2016"}, vals=[(k, 1.0) for k in texts], table="T",
                                     year="2025", h={}, mv=None, x0=0, bw=100, bh=50)

    def tearDown(self):
        FX.LEDGER = None

    def test_a_change_in_points_says_points_on_the_unit_line(self):
        pts = word("unit.points")
        f = self.frame({"CHN": f"4.4 {pts}", "NGA": f"0.3 {pts}"})
        self.assertTrue(column.points_bars(f))
        line = re.search(r'<div class="cu">(.*?)</div>', column.column_shell(f, "", word("unit.line", v="%"))).group(1)
        self.assertTrue(line.startswith(word("unit.line", v=pts)), line)
        self.assertNotIn("%", line)

    def line(self, f, segs):
        FX.SEGS = {"unit": segs}
        FX.LEDGER.update({"fact:drawn.n": "9", "name:zh_names:iso2:ET": "埃塞俄比亚", "name:unit_short_zh:PCH_SM": "%（同比）"})
        try:
            unit = FX.worded({}, {}, "unit", "".join(s["w"] if "w" in s else FX.LEDGER[s["src"]] for s in segs))
            return re.search(r'<div class="cu">(.*?)</div>', column.column_shell(f, "", unit)).group(1)
        finally:
            FX.SEGS = None

    def test_only_the_unit_is_swapped_and_what_layer_1_wrote_after_it_stays(self):
        pts = word("unit.points")
        f = self.frame({"CHN": f"4.4 {pts}", "NGA": f"0.3 {pts}"})
        # a plain percent with a group's member basis after it: the percent becomes the points, the basis and its marks stay
        tail = [{"w": "，按成员计，画出 "}, {"src": "fact:drawn.n"}, {"w": " 国，名"}, {"src": "name:zh_names:iso2:ET"}, {"w": "无数据"}]
        line = self.line(f, [{"w": word("unit.line", v="%")}] + tail)
        self.assertTrue(line.startswith(word("unit.line", v=pts) + "，按成员计，画出 "), line)
        self.assertNotIn("%", line)
        for src in ("fact:drawn.n", "name:zh_names:iso2:ET"): self.assertIn(f'data-src="{src}"', line)
        # a rate of change whose unit is the unit table's marked name row: the row and its mark stay, the points come after it
        line = self.line(f, [{"w": word("unit.line", v="")}, {"src": "name:unit_short_zh:PCH_SM"}] + tail)
        named = word("unit.line", v="") + '<span data-src="name:unit_short_zh:PCH_SM">%（同比）</span>'
        self.assertTrue(line.startswith(named + word("unit.points_after", p=pts) + "，按成员计"), line)
        self.assertIn('data-src="fact:drawn.n"', line)

    def test_a_change_in_its_own_unit_or_a_level_keeps_the_layer_1_unit(self):
        f = self.frame({"AF": "3,100 x", "IQ": "200 x"})
        self.assertFalse(column.points_bars(f))
        self.assertIn(word("unit.line", v="x"), column.column_shell(f, "", word("unit.line", v="x")))
        self.assertFalse(column.points_bars(self.frame({"CHN": f"4.4 {word('unit.points')}"}, change=False)))
        # with a map panel the line's unit is the map's levels' (each bar prints its own points)
        f = self.frame({"CHN": f"4.4 {word('unit.points')}"}); f.mv = object()
        self.assertFalse(column.points_bars(f))


class NamedRefs(unittest.TestCase):
    def setUp(self):
        FX.LEDGER = {}

    def tearDown(self):
        FX.LEDGER = None

    def test_a_bare_id_gets_its_short_name_on_two_publishers_tables(self):
        for src, ref in (("WB SP.POP.65UP.TO.ZS", "SP.POP.65UP.TO.ZS"), ("ES demo_pjanind", "demo_pjanind")):
            short = findings.short_measure(ref)
            self.assertTrue(short, ref)
            out = scmp.footer({"source": src, "refs": [ref]})
            self.assertIn(f'<span data-ref="">{ref}</span>{word("footer.table_name", v=short)}', out)
            self.assertFalse(FX.digit(re.sub(r'<span data-ref="">[^<]*</span>', "", out)))

    def test_a_titled_id_or_one_with_no_short_name_is_left_as_it_is(self):
        titled = "ES migr_asyappctza" + word("footer.table_name", v="Asylum applicants")
        out = scmp.footer({"source": titled, "refs": ["migr_asyappctza"]})
        self.assertEqual(out.count(word("footer.table_name", v="")[:1]), 1)
        self.assertIsNone(findings.short_measure("zz_no_such_table"))
        self.assertIn('<span data-ref="">zz_no_such_table</span>。', scmp.footer({"source": "ES zz_no_such_table", "refs": ["zz_no_such_table"]}))


if __name__ == "__main__":
    unittest.main()
