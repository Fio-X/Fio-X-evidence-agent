"""The column page's concentration sections (column.conc_sections, 12-02) word only the facts layer 1 declares: on two shapes (one year
with a registered total, five named members; two years with no total, the pool's count and the whole's rise) each section prints its
numbers as {fact} placeholders the ledger fills, names a member only where the hero draws it, prints no member's own value (so a member
at 0 never prints as 0%), and a page with no concentration facts gets no section.
Run: python3 -I -B scripts/test_column_conc.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runtime", "leaves_py"))
import column  # noqa: E402


class Ctx:
    """A stand-in for prod.Ctx: t keeps the placeholders, so the test reads which facts each text prints."""
    def __init__(s, F): s.F = F
    def t(s, text): return text


def facts(codes, total=True, prev=False):
    f = {"conc_top": {"table": "t", "filter": {"geo": codes}, "time": "2025", "fmt": "m"}, "conc_n": {"op": "n"},
         "conc_whole": {"op": "last"}, "conc_share": {"op": "share"}, "conc_rest": {"op": "minus"}}
    if not total: f["conc_pool"] = {"op": "n"}; f["conc_x_rest"] = {"op": "times"}
    if prev: f.update(conc_whole0={"op": "last"}, conc_rise_by={"op": "minus"}, conc_rise={"op": "share"})
    return f


class ConcSections(unittest.TestCase):
    def test_one_year_with_a_total(self):
        top = ["AF", "VE", "SY", "BD", "TR"]
        spec = {"facts": facts(top), "hero": {"data": {"ranked": top + ["CO", "PK"]}}}
        out = column.conc_sections(Ctx({"conc_share": {"v": 0.392}}), spec)
        self.assertIn("<h2>前{conc_n}位合计占总数的{conc_share}</h2>", out)
        self.assertIn("{name.AF}、{name.VE}、{name.SY}、{name.BD}、{name.TR}合计{conc_top}，其余合计{conc_rest}</p>", out)
        self.assertIn('style="width:39.2%"', out)
        self.assertNotIn("whole_rise", out)
        self.assertNotIn("0%", out.replace("39.2%", ""))
        self.assertNotIn("{val.", out)

    def test_two_years_no_total(self):
        spec = {"facts": facts(["A", "B"], total=False, prev=True), "hero": {"data": {"ranked": ["A", "C"]}}}
        out = column.conc_sections(Ctx({}), spec)
        self.assertIn("占所列{conc_pool}个的合计的{conc_share}", out)
        # B is not drawn: its name row is not on the page, so no names line
        self.assertNotIn("{name.", out)
        self.assertNotIn("split", out)  # no value to size the bar by: no bar
        self.assertIn('data-part="whole_rise"', out)
        self.assertIn("所列{conc_pool}个的合计比{conc_whole0.t}增加{conc_rise}", out)
        self.assertIn("从{conc_whole0}增至{conc_whole}", out)

    def test_no_facts_no_section(self):
        self.assertEqual(column.conc_sections(Ctx({}), {"facts": {"hi": {}}, "hero": {}}), "")


if __name__ == "__main__":
    unittest.main()
