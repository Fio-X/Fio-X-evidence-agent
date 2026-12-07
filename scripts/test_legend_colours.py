"""Every fill a chart draws is named by a line of the page or comes from the page's one colour table (12-01, stand-ins S+O on q2, q4, q6).
Three shapes, one rule:
- the ranked bars of a story page (findings.rank_key): the legend key has a swatch of the accent and of the ink (wbkit.INK_MARK), each with the name of its row,
  only the rows the leaf draws in ink (data.ink_only); q4 called the near-black row "dark grey", which read as the darkest class's grey,
  and named a row the leaf drew in the middle grey;
- the bars of a single-column page (column.reading): a bar of a place the notes name is the dark grey NOTED, and the key line says so
  (q6's lowest bar was dark grey, the line said only "red is the subject, grey the rest");
- a composition page with the set-piece sankey (story.page_fills, sankey.source_tones): a source the page's bars draw keeps the bars'
  colour in the sankey (q2's renewables and other swapped greys between the bar and the sankey).
Run: python3 -I -B scripts/test_legend_colours.py"""
import json
import os
import re
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import column  # noqa: E402
import findings as FN  # noqa: E402
import sankey  # noqa: E402
import wbkit as K  # noqa: E402
from words import word  # noqa: E402
import test_parts_story as TPS  # noqa: E402
import colour_meaning as CM  # noqa: E402


def text(parts):
    return json.dumps(parts, ensure_ascii=False)


class RankLine(unittest.TestCase):
    TITLE = [("n", "USA"), ("w", "最高，"), ("n", "NGA"), ("w", "最低；"), ("n", "CHN"), ("w", "居中")]
    ROWS = [{"code": c} for c in ("USA", "CHN", "IND", "NGA")]

    def test_the_key_has_the_accent_row_and_only_the_rows_the_leaf_draws_in_ink(self):
        out = FN.rank_key(self.TITLE, {"rows": self.ROWS, "ink_only": ["NGA"]})
        self.assertEqual(out, [{"tone": "accent", "codes": ["USA"]}, {"tone": "ink", "codes": ["NGA"]}])   # CHN is drawn in the middle grey: no entry

    def test_without_ink_only_every_other_named_row_is_ink(self):
        out = FN.rank_key(self.TITLE, {"rows": self.ROWS})
        self.assertEqual(out, [{"tone": "accent", "codes": ["USA"]}, {"tone": "ink", "codes": ["CHN", "NGA"]}])
        self.assertEqual(K.mark_ink("rankbar", {}, "CHN"), K.INK_MARK)

    def test_the_ink_swatch_is_the_ink_the_bars_use_and_no_sentence_names_a_colour(self):
        self.assertEqual(K.INK_MARK, "var(--t-title)")
        import rankbar
        self.assertEqual(rankbar.KEY_FILLS, {"accent": "var(--accent)", "ink": K.INK_MARK})
        self.assertNotIn("story.column.rank_red", FN.WD.WORDS)   # the sentence "red is X, black is Y" is gone
        self.assertEqual(FN.rank_key(self.TITLE, {"rows": [{"code": "IND"}]}), [])   # a headline naming no row: the leaf's own look, no key


class ColumnKey(unittest.TestCase):
    F = types.SimpleNamespace(change=False)

    def key(self, svg):
        m = re.search(r'data-word="([^"]+)"', column.reading(self.F, svg, "bars"))
        return m and m[1]

    def test_a_noted_dark_bar_is_named(self):
        svg = '<rect fill="var(--accent)"/><rect fill="var(--bar)"/><rect fill="var(--t-body)"/>'
        self.assertEqual(self.key(svg), "story.legend.accent_noted")
        self.assertIn("深灰", word("story.legend.accent_noted"))

    def test_the_key_names_every_colour_the_marks_use_the_accent_too(self):
        """(12-05, stand-in review: legend_matches_marks 'no' on 4 bar pages) the key that names the dark grey and the light grey names the accent mark too,
        in the page's own accent colour name; two colour sets, two mark shapes."""
        import words
        names, before = set(), words.SET[0]
        for set_name in ("porcelain", "palm", "wire"):
            try: words.set_accent_set(set_name)
            except Exception: continue
            nm = words.accent_name(set_name)
            for svg in ('<rect fill="var(--accent)"/><rect fill="var(--bar)"/><rect fill="var(--t-body)"/>', '<circle r="4" fill="var(--accent)"/><circle r="4" fill="var(--t-body)"/><circle r="4" fill="var(--bar)"/>'):
                line = column.reading(self.F, svg, "bars")
                got = re.search(r'data-word="story.legend.accent_noted">([^<]*)<', line)[1]
                self.assertIn(nm + "色", got, (set_name, got)); self.assertIn("深灰", got); self.assertIn("浅灰", got)
            names.add(nm)
        words.set_accent_set(before)
        self.assertGreaterEqual(len(names), 2, names)   # the check ran on at least two colour sets

    def test_the_key_names_no_accent_where_no_mark_is_in_it(self):
        svg = '<rect fill="var(--bar)"/><rect fill="var(--t-body)"/>'
        self.assertIsNone(self.key(svg))   # no accent mark and no keyline: nothing to name

    def test_dark_text_alone_is_no_dark_bar(self):
        svg = '<rect fill="var(--accent)"/><rect fill="var(--bar)"/><text fill="var(--t-body)">x</text>'
        self.assertIsNone(self.key(svg))   # (12-02) no "red is the headline's" line; the red marks are held to the headline by the page tests (test_parts_story, test_story_findings)

    def test_a_noted_dot_is_named_too(self):
        svg = '<circle r="4" fill="var(--accent)"/><circle r="4" fill="var(--t-body)"/><circle r="4" fill="var(--bar)"/>'
        self.assertEqual(self.key(svg), "story.legend.accent_noted")

    def test_the_light_grey_is_named_only_where_a_mark_is_in_it(self):
        """(12-06) the key lists the colours the marks use: no light grey drawn, no light grey in the sentence (sm10 had two dark marks and a line that said light grey)."""
        for svg in ('<rect fill="var(--accent)"/><rect fill="var(--t-body)"/>', '<circle r="4" fill="var(--accent)"/><circle r="4" fill="var(--t-body)"/><line stroke="var(--bar)"/>'):
            self.assertEqual(self.key(svg), "story.legend.accent_noted_plain")
            line = column.reading(self.F, svg, "bars")
            self.assertIn("深灰", line); self.assertNotIn("浅灰", line)
            self.assertNotIn("对照", line)
        self.assertIn("浅灰", column.reading(self.F, '<rect fill="var(--accent)"/><rect fill="var(--t-body)"/><rect fill="var(--bar)"/>', "bars"))

    def test_the_reading_and_key_lines_stand_under_the_chart(self):
        F = types.SimpleNamespace(change=False, year="2020", table="t", d={}, h={}, mv=None, bw=10, bh=10, x0=0, map_h=0)
        svg = '<rect fill="var(--accent)"/><rect fill="var(--t-body)"/>'
        line = column.reading(F, svg, "bars")
        self.assertIn("legend_key", line)
        # the picture stays first in the page's order for the chart's hooks; the css puts the two lines under it (flex order)
        self.assertIn(".hero.column{display:flex;flex-direction:column}.hero.column .crd,.hero.column .keyline{order:2}", column.CSS)
        self.assertIn(".hero.column .keyline{font:400 14px/1.6 var(--sans);color:var(--t-body);margin-top:4px}", column.CSS)


class SankeyKeepsPageColours(unittest.TestCase):
    def test_source_tones_follow_the_page_fills(self):
        f = types.SimpleNamespace(src_nodes=[("fossil", 5), ("renewable", 3), ("other", 2), ("nuclear", 1)], hl={"fossil"},
                                  fills={"fossil": K.ACCENT, "renewable": K.PART_GREYS[0], "other": K.PART_GREYS[1]})
        t = sankey.source_tones(f)
        self.assertEqual((t["renewable"], t["other"]), (K.PART_GREYS[0], K.PART_GREYS[1]))
        self.assertEqual(t["fossil"], sankey.ACCENT_BAND)
        self.assertIn(t["nuclear"], sankey.SOURCE_GREYS)   # a source the bars do not draw keeps the sankey's own turn
        self.assertIn(K.PART_GREYS[1], sankey.LABEL_INK)   # a share label on the dark grey stays readable

    def test_q2_real_page_one_colour_per_source_on_bar_and_sankey(self):
        req, composed, facts, bodies, html, h = TPS.page(self, "q2_real")
        self.assertEqual(CM.judge(html, composed)["why"], [])   # the page-good colour judgement: each colour one meaning, every colour keyed
        by = {}
        for chunk in re.split(r'(?=<div class="fig)|(?=<figure)', html):
            lay = re.search(r'data-layer="(part_whole|sankey)"', chunk)
            if not lay: continue
            for t in re.findall(r'<rect\b[^>]*>', chunk):
                c, f = re.search(r'data-code="([^"]+)"', t), re.search(r'fill="([^"]+)"', t)
                if c and f and 'data-part="legend"' not in t and c[1] != "_other":
                    by.setdefault(c[1], {}).setdefault(lay[1], set()).add(f[1])
        both = {c: v for c, v in by.items() if len(v) == 2}
        self.assertTrue(both, f"no source drawn by both the bar and the sankey: {by}")
        fam = lambda s: {"accent" if "--accent" in x else x for x in s}
        for c, v in both.items():
            self.assertEqual(fam(v["part_whole"]), fam(v["sankey"]), f"{c}: bar {v['part_whole']} vs sankey {v['sankey']}")


if __name__ == "__main__":
    unittest.main()
