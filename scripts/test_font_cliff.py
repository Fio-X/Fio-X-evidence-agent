"""The font-size cliff (12-05 designer review, item 3): (a) a chart's header is one line (the name, the unit and, when it fits there, the
reading line), (b) no chart text under 11 px as the page shows it (the drawn size times the picture's scale on the page), (c) a small-multiples
grid draws at most six cells, and no fact of an undrawn cell is printed. Fixtures only (the leaf tests' shapes and the column page's offline
fixtures), no real data. Run: python3 -I -B scripts/test_font_cliff.py"""
import copy
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
sys.path.insert(0, HERE)
import findings as FN  # noqa: E402
import rankbar  # noqa: E402
import run  # noqa: E402
import small_multiples  # noqa: E402
import stacked100  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402
import test_leaves_rankbar as TR  # noqa: E402
import test_leaves_small_multiples as TS  # noqa: E402
import test_leaves_stacked100 as T100  # noqa: E402
import test_story_findings as TSF  # noqa: E402

FLOOR = 11   # px: the page's floor for a chart's text as the page shows it
HOW = [{"w": "每一格是一个成员的走势"}]   # a reading line with no number in it


def texts(svg):
    """[(font size, baseline y, text)] of every <text> of a drawn svg."""
    return [(float(s), float(y), re.sub(r"<[^>]+>", "", t))
            for y, s, t in re.findall(r'<text [^>]*?y="([\d.]+)"[^>]*?font-size="([\d.]+)"[^>]*>(.*?)</text>', svg, re.S)]


def shown_min(svg, box_w):
    """The smallest text of a drawn svg as the page shows it: its size times the scale the svg is shown at (css max-width 100% of box_w)."""
    w = float(re.search(r'<svg[^>]* width="([\d.]+)"', svg)[1]) if re.search(r'<svg[^>]* width="([\d.]+)"', svg) else None
    vb = re.search(r'viewBox="[\d.\-]+ [\d.\-]+ ([\d.]+)', svg)
    drawn_w = w or float(vb[1])
    return min(s for s, _, _ in texts(svg)) * min(1.0, box_w / drawn_w)


def how_y(svg):
    g = re.findall(r'<g data-part="how_to_read">(.*?)</g>', svg, re.S)
    assert len(g) == 1, g
    return {y for _, y, _ in texts(g[0])}


def head_rows(svg):
    """The distinct baselines of the header: texts above the first chart mark, i.e. down to the how line's, the head's (y 22) first."""
    return sorted({y for _, y, _ in texts(svg) if y <= 22.5})


class HeaderOneLine(unittest.TestCase):
    def sm(self, how=HOW, **style):
        rows, data, names = TS.eu()
        data = {**data, "how": how}
        K.setup(rows, names, run.tables)
        return small_multiples.draw({"data": data, "style": {"small_multiples": {"max_cells": 6, **style}}})[0]

    def s100(self, how=HOW, **style):
        K.setup(T100.ROWS, T100.NAMES, run.tables)
        return stacked100.draw(T100.hero({**T100.DATA, "how": how}, **style))[0]

    def test_small_multiples_reading_line_stands_on_the_heads_line(self):
        svg = self.sm()
        self.assertEqual(how_y(svg), {22.0})
        self.assertIn("每一格是一个成员的走势", svg)

    def test_stacked_bars_reading_line_stands_on_the_heads_line(self):
        self.assertEqual(how_y(self.s100()), {22.0})

    def test_the_old_two_line_header_comes_back_with_the_switch_off(self):
        K.HOW_INLINE = False
        try:
            self.assertNotEqual(how_y(self.sm()), {22.0})
            self.assertNotEqual(how_y(self.s100()), {22.0})
        finally:
            K.HOW_INLINE = True

    def test_a_reading_line_too_long_for_the_head_line_goes_under_it(self):
        long_how = [{"w": "每一格是一个成员的走势，" * 12}]
        y = how_y(self.sm(how=long_how))
        self.assertTrue(all(v > 22.0 for v in y), y)    # under the head, as before, not squeezed on it
        self.assertTrue(all(v > 22.0 for v in how_y(self.s100(how=long_how))))

    def test_no_text_of_the_head_line_overlaps_another(self):
        for svg in (self.sm(), self.s100()):    # the drawing kit refuses a box over another box: reaching here means none does
            xs = sorted(re.findall(r'<text x="([\d.]+)" y="22\.0"', svg), key=float)
            self.assertGreaterEqual(len(xs), 3, xs)   # the name, the unit, the reading line


class TextFloor(unittest.TestCase):
    PAGE_BOX = 1140

    def test_a_24_row_rank_draws_no_text_under_the_floor(self):
        n = len(TR.GEOS)
        self.assertGreaterEqual(n, 24)
        h = TR.hero(TR.NO_OTHER, size=14, row_h=24, width=520, fold_over=0)
        svg = TR.draw(h)[0]
        self.assertEqual(svg.count("<rect"), n)   # every row drawn, none folded away to make room
        self.assertGreaterEqual(shown_min(svg, 520), FLOOR)

    def test_a_folded_rank_with_an_other_row_draws_no_text_under_the_floor(self):
        svg = TR.draw(TR.hero(TR.DATA, size=14, row_h=24, width=520))[0]
        self.assertGreaterEqual(shown_min(svg, 520), FLOOR)

    def test_stacked_bars_on_two_shapes_draw_no_text_under_the_floor(self):
        for geos in (T100.GEOS, T100.GEOS[:3]):
            rows, data = T100.build(geos)
            K.setup(rows, T100.NAMES, run.tables)
            svg = stacked100.draw(T100.hero(data, size=14))[0]
            self.assertGreaterEqual(shown_min(svg, 1140), FLOOR, geos)

    def test_small_multiples_on_two_shapes_draw_no_text_under_the_floor(self):
        for shape in (TS.eu, TS.wb):
            rows, data, names = shape()
            K.setup(rows, names, run.tables)
            svg = small_multiples.draw({"data": data, "style": {"small_multiples": {"size": 14}}})[0]
            self.assertGreaterEqual(shown_min(svg, 1140), FLOOR, shape.__name__)

    def test_a_picture_shown_narrower_than_drawn_is_caught_by_the_measure(self):
        svg = TR.draw(TR.hero(TR.NO_OTHER, size=14, row_h=24, width=1140))[0]
        self.assertLess(shown_min(svg, 520), FLOOR)    # the 11-30 cliff: 14 px drawn at 1140 and shown at 520 is 6.4 px

    def test_a_size_under_the_floor_is_refused(self):
        rows, data, names = TS.eu()
        K.setup(rows, names, run.tables)
        with self.assertRaises(Refused): small_multiples.draw({"data": data, "style": {"small_multiples": {"size": 10}}})
        with self.assertRaises(Refused): TR.draw(TR.hero(TR.NO_OTHER, size=10))
        with self.assertRaises(Refused): T100.draw(T100.hero(T100.DATA, size=10))


class SixCells(unittest.TestCase):
    @staticmethod
    def cells(svg):
        return len(TS.cell_lines(svg))

    def members(self, n):
        start = {f"M{i:02d}": (5.0 + i, 0.2 * i) for i in range(n)}
        rows, data = TS.build("t", TS.EU_YEARS, start, {c: c for c in start}, 1)
        K.setup(rows, {c: c for c in start}, run.tables)
        return data

    def test_fifteen_members_draw_six_cells_by_default(self):
        self.assertEqual(self.cells(small_multiples.draw({"data": self.members(15), "style": {}})[0]), 6)

    def test_the_knob_can_still_ask_for_more_up_to_its_range(self):
        d = self.members(15)
        self.assertEqual(self.cells(small_multiples.draw({"data": d, "style": {"small_multiples": {"max_cells": 8}}})[0]), 8)
        with self.assertRaises(Refused): small_multiples.draw({"data": d, "style": {"small_multiples": {"max_cells": 13}}})

    def test_four_and_five_members_are_unchanged(self):
        for n in (4, 5):
            self.assertEqual(self.cells(small_multiples.draw({"data": self.members(n), "style": {}})[0]), n)

    def test_the_composed_page_names_no_undrawn_cell(self):
        FN.COLUMN_MEMBERS = TSF.COLUMN_MEMBERS_ON
        try:
            req, names = TSF.column_q4()
            c = FN.compose({**req, "picks": ["rank", "movers", "level"]})
        finally:
            FN.COLUMN_MEMBERS = 10 ** 6
        drawn = {x["code"].lower() for x in c["leaves"]["small_multiples"]["cells"]}
        self.assertLessEqual(len(drawn), 6)
        self.assertEqual(len(drawn), 6)
        self.assertTrue({a.lower() for a in c["leaves"]["small_multiples"]["accent"]} <= drawn)   # the two the headline names are drawn
        members = {r["dims"][req["main"]["by"]].lower() for r in req["rows"] if r["table"] == req["main"]["table"]}
        self.assertGreater(len(members), 6)
        cell_fact = re.compile(r"^(?:sm|sm0|ixp|ixd|ixb)_(\w+)$")
        said = {m[1] for k in c["facts"] for m in [cell_fact.match(k)] if m and m[1] in members}
        self.assertTrue(said <= drawn, said - drawn)
        self.assertTrue(said, "no cell fact at all")
        for s in c["sections"]:   # the words name no fact of an undrawn member
            blob = repr(s)
            for k in re.findall(r"fact:((?:sm|sm0|ixp|ixd|ixb)_\w+)", blob):
                m = cell_fact.match(k)
                if m and m[1] in members: self.assertIn(m[1], drawn, (s["id"], k))


codes_last = lambda n: f"C{n - 1:02d}"


class NamedCellsFirst(unittest.TestCase):
    """findings.trim_cells: the members the page names are drawn first, then the ends of the rest (synthetic candidates, no real data)."""

    @staticmethod
    def cand(n, about):
        codes = [f"C{i:02d}" for i in range(n)]   # by the last value, high to low
        cells = [{"code": c, "points": []} for c in sorted(codes, reverse=True)]
        facts = {f"sm_{c.lower()}": {"v": 1} for c in codes}
        facts.update({f"sm0_{c.lower()}": {"v": 1} for c in about})
        facts["sm_w"] = {"v": 1}
        return {"layer": "small_multiples", "about": about, "cell_order": codes, "data": {"cells": cells}, "facts": facts}, codes

    def run_trim(self, n, about, other):
        sm, codes = self.cand(n, about)
        by_id = FN.trim_cells({"members": sm, "rank": {"about": other}, "movers": {"about": []}}, ["rank", "members"], None)
        return by_id["members"], codes

    def test_a_member_ranked_seventh_or_lower_that_is_named_is_drawn(self):
        for n, named in ((8, "C06"), (12, "C08")):    # two shapes: eight and twelve members
            got, codes = self.run_trim(n, ["C00", codes_last(n)], [named, "C01"])
            drawn = [c["code"] for c in got["data"]["cells"]]
            self.assertEqual(len(drawn), 6)
            self.assertIn(named, drawn, (n, drawn))
            self.assertIn("sm_w", got["facts"])   # the whole's fact is no cell's
            for k in got["facts"]:    # no fact of an undrawn member is left
                m = FN.CELL_FACT.match(k)
                if m and k != "sm_w": self.assertIn(m[2].upper(), drawn, k)

    def test_unnamed_members_are_cut_to_the_ends_as_before(self):
        got, codes = self.run_trim(12, ["C00", "C11"], [])
        self.assertEqual(sorted(c["code"] for c in got["data"]["cells"]), sorted(["C00", "C11", "C01", "C02", "C10", "C09"]))
        got, _ = self.run_trim(6, ["C00", "C05"], [])
        self.assertEqual(len(got["data"]["cells"]), 6)    # a grid of six is not touched

    def test_more_than_six_named_keeps_the_first_six_in_order_of_appearance_the_grids_own_two_first(self):
        sm, codes = self.cand(12, ["C00", "C11"])
        names = ["C07", "C03", "C09", "C05", "C08", "C04", "C06"]
        by_id = FN.trim_cells({"members": sm, "rank": {"about": names}}, ["rank", "members"], None)
        drawn = sorted(c["code"] for c in by_id["members"]["data"]["cells"])
        self.assertEqual(drawn, sorted(["C00", "C11"] + names[:4]))    # the grid's own two ends first, then the others in order of appearance; the later named are not drawn


if __name__ == "__main__":
    unittest.main()
