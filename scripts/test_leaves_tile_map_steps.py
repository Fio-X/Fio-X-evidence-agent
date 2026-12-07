"""Self-test of the tile map leaf's two additions (runtime/leaves_py/tile_map.py): the knob steps (three or five steps of the accent) and
the data field "missing" (members with no value, drawn as dashed empty tiles), on the shapes of test_leaves_tile_map.py (an EU shape of
twenty-seven members, a World Bank shape of twelve economies; test-only values and words).
Checks: with steps 5 (the default) and no "missing" the svg is byte for byte what the leaf drew before the change (scripts/fixtures/
tile_map_golden_1203.json holds six svgs the committed code drew: two shapes at the default style, at width 720 and at gap 5, tile_h 50);
steps 3 fills in three steps that never fall as the value rises (the lowest in the first, the highest in the last), the legend holds
three swatches and the other of the five steps' colours are not used; a steps knob of 4 refuses; a missing member is a dashed empty tile
with its name, no value, no fill step, outside the legend's ends, and takes its place in the grid with the cells (the grid differs from
the grid without it, every tile a place of its own); one value changed moves its tile's step; the same data draws the same picture; the
refusals (a missing code that is a cell, twice, no code, a point off the globe, a point of a cell or of another missing member, a
missing that is no list). With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_tile_map_steps.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
sys.path.insert(0, HERE)
import run  # noqa: E402
import test_leaves_tile_map as T  # noqa: E402
import tile_map  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = T.W


def shape(which, drop=(), missing=(), edit=None):
    """rows, data, names of the EU or the WB shape without the members in `drop`; `missing` (codes) are drawn as missing tiles at their points."""
    vals, names, pts = ((T.EU_VALUES, T.EU_NAMES, {c: list(T.geo.PT[c]) for c in T.EU_VALUES}) if which == "eu"
                        else (T.WB_VALUES, T.WB_NAMES, T.attribute_points(T.WB_VALUES)))
    vals = {c: v for c, v in vals.items() if c not in drop and c not in missing}
    if edit: edit(vals)
    rows, data, nm = T.build("t", vals, names, pts)
    if missing: data["missing"] = [{"code": c, "at": pts[c]} for c in missing]
    if missing: data["footnote"] = W("虚线格没有数据")
    return rows, data, nm


def draw(spec, **style):
    rows, data, names = spec
    K.setup(rows, names, run.tables)
    return tile_map.draw({"data": data, "style": {"tile_map": style}})


def tiles(svg):
    """{code: (x, y, fill, step or None)} of the tiles."""
    out = {}
    for m in re.finditer(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="[0-9.]+" height="[0-9.]+" rx="2" fill="([^"]+)"[^>]*data-code="([A-Za-z0-9_]+)"(?: data-step="([0-9])"| data-missing="1")', svg):
        out[m[4]] = (float(m[1]), float(m[2]), m[3], None if m[5] is None else int(m[5]))
    return out


def legend_swatches(svg): return re.findall(r'<rect [^>]*fill="([^"]+)"[^>]*data-part="legend" data-role="legend"/>', svg)


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--accent2:#2f5d9b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;--rule:#ececec;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


class Unchanged(unittest.TestCase):
    def test_the_default_svg_is_what_the_leaf_drew_before(self):
        with open(os.path.join(HERE, "fixtures", "tile_map_golden_1203.json"), encoding="utf-8") as fh: golden = json.load(fh)
        styles = {"default": {}, "w720": {"width": 720}, "gap5": {"gap": 5, "tile_h": 50}}
        self.assertEqual(sorted(golden), sorted(f"{n}-{s}" for n in ("eu", "wb") for s in styles))
        for n, fn in (("eu", T.eu), ("wb", T.wb)):
            for s, st in styles.items():
                svg, w, h = draw(fn(), **st)
                self.assertEqual([svg, w, h], golden[f"{n}-{s}"], f"{n}-{s}")
                # steps 5 named outright is the same picture
                self.assertEqual(draw(fn(), **st, steps=5)[0], svg, f"{n}-{s}")


class Steps(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = {"eu": draw(shape("eu"), steps=3), "wb": draw(shape("wb"), steps=3, width=900)}
        cls.five = {"eu": draw(shape("eu")), "wb": draw(shape("wb"), width=900)}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"tile_map-steps3-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_three_steps_three_swatches_in_the_fives_first_middle_and_last_colours(self):
        for n in self.out:
            sw3, sw5 = legend_swatches(self.out[n][0]), legend_swatches(self.five[n][0])
            self.assertEqual((len(sw3), len(sw5)), (3, 5), n)
            self.assertEqual(sw3, [sw5[0], sw5[2], sw5[4]], n)
            used = {t[2] for t in tiles(self.out[n][0]).values()}
            self.assertLessEqual(used, set(sw3), n)

    def test_the_fill_never_falls_as_the_value_rises_and_the_ends_take_the_first_and_last(self):
        for n, vals in (("eu", T.EU_VALUES), ("wb", T.WB_VALUES)):
            tl = tiles(self.out[n][0])
            order = sorted(vals, key=lambda c: (vals[c], c))
            steps = [tl[c][3] for c in order]
            self.assertEqual(steps, sorted(steps), n)
            self.assertEqual((steps[0], steps[-1]), (0, 2), n)
            self.assertEqual(set(steps), {0, 1, 2}, n)
            # a step is a third of the span
            lo, hi = min(vals.values()), max(vals.values())
            for c in vals: self.assertEqual(tl[c][3], max(0, min(2, int((vals[c] - lo) / (hi - lo) * 3))), (n, c))

    def test_the_text_on_the_darkest_step_is_white_and_on_the_others_ink(self):
        svg = self.out["eu"][0]
        tl = tiles(svg)
        for c, (_, _, fill, s) in tl.items():
            m = re.search(rf'<text x="[0-9.]+" y="[0-9.]+"[^>]*fill="([^"]+)"[^>]*><tspan data-src="[^"]*{c}"', svg)
            self.assertEqual(m[1], "var(--bg)" if s == 2 else "var(--t-dark)", c)

    def test_the_grid_and_the_printed_numbers_do_not_depend_on_the_steps(self):
        for n in self.out:
            a, b = tiles(self.out[n][0]), tiles(self.five[n][0])
            self.assertEqual({c: v[:2] for c, v in a.items()}, {c: v[:2] for c, v in b.items()}, n)

    def test_a_steps_knob_that_is_not_three_or_five_refuses(self):
        for v in (4, 2):
            with self.assertRaises(Refused): draw(shape("wb"), steps=v)
        with self.assertRaisesRegex(Refused, "off its range"): draw(shape("wb"), steps=7)

    def test_one_value_changed_moves_the_tiles_step(self):
        before = tiles(self.out["wb"][0])
        # JPN's value 7.8 -> 2.2: from the middle step to the lowest (the span stays 2.1 .. 14.5)
        after = tiles(draw(shape("wb", edit=lambda v: v.__setitem__("JPN", 2.2)), steps=3, width=900)[0])
        self.assertEqual((before["JPN"][3], after["JPN"][3]), (1, 0))
        self.assertEqual({c: v[3] for c, v in before.items() if c != "JPN"}, {c: v[3] for c, v in after.items() if c != "JPN"})

    def test_the_same_data_draws_the_same_picture(self):
        self.assertEqual(draw(shape("eu"), steps=3), self.out["eu"])


class Missing(unittest.TestCase):
    CASES = {"eu": ("eu", ("DE", "FR", "ES", "PT", "EL", "HU", "LT", "CY")), "wb": ("wb", ("IND", "AUS"))}

    @classmethod
    def setUpClass(cls):
        cls.out = {n: draw(shape(w, missing=m), **({"width": 900} if n == "wb" else {})) for n, (w, m) in cls.CASES.items()}
        cls.out["wb3"] = draw(shape("wb", missing=("IND", "AUS")), steps=3, width=900)
        cls.without = {n: draw(shape(w, drop=m), **({"width": 900} if n == "wb" else {})) for n, (w, m) in cls.CASES.items()}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"tile_map-missing-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_a_missing_member_is_a_dashed_empty_tile_with_its_name_and_no_value(self):
        for n, (w, miss) in self.CASES.items():
            svg = self.out[n][0]
            tl = tiles(svg)
            vals = T.EU_VALUES if w == "eu" else T.WB_VALUES
            self.assertEqual(sorted(tl), sorted(vals), n)
            for c in miss:
                x, y, fill, step = tl[c]
                self.assertEqual((fill, step), ("none", None), (n, c))
                self.assertRegex(svg, rf'<rect [^>]*stroke-dasharray="4 3" data-code="{c}" data-missing="1"')
                self.assertIn(f'data-src="{K.name_row(c, "place")}"', svg)
                self.assertNotIn(f'data-src="fact:tl_{c.lower()}"', svg)   # no value printed for it
            for c in set(vals) - set(miss): self.assertIsNotNone(tl[c][3], (n, c))
            self.assertEqual(svg.count("data-missing"), len(miss), n)

    def test_the_legend_and_its_ends_come_from_the_cells_alone(self):
        for n, (w, miss) in self.CASES.items():
            svg = self.out[n][0]
            vals = {c: v for c, v in (T.EU_VALUES if w == "eu" else T.WB_VALUES).items() if c not in miss}
            lo, hi = min(vals, key=lambda c: (vals[c], c)), max(vals, key=lambda c: (-vals[c], c))
            self.assertIn(f'data-src="fact:tl_{lo.lower()}"', svg); self.assertIn(f'data-src="fact:tl_{hi.lower()}"', svg)
            self.assertEqual(len(legend_swatches(svg)), 5, n)
        self.assertEqual(len(legend_swatches(self.out["wb3"][0])), 3)
        self.assertEqual({t[3] for t in tiles(self.out["wb3"][0]).values()}, {None, 0, 1, 2})

    def test_a_missing_member_takes_part_in_the_grid_and_every_tile_has_a_place_of_its_own(self):
        for n in self.CASES:
            tl = tiles(self.out[n][0])
            self.assertEqual(len({(v[0], v[1]) for v in tl.values()}), len(tl), n)
        # the grid is made over all the points: it is not the grid of the cells alone
        a, b = tiles(self.out["eu"][0]), tiles(self.without["eu"][0])
        self.assertEqual(len(a) - len(b), 8)
        self.assertNotEqual({c: v[:2] for c, v in a.items() if c in b}, {c: v[:2] for c, v in b.items()})
        # and the same inputs always give the same grid
        self.assertEqual(draw(shape("eu", missing=self.CASES["eu"][1])), self.out["eu"])

    def test_every_digit_stays_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items():
            got, bad = run.drawn(svg)
            self.assertFalse(bad, n)
            words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
            self.assertIsNone(re.search(r"[0-9０-９]", words), n)

    def test_the_footnote_words_are_the_datas(self):
        self.assertIn("虚线格没有数据", re.sub(r"<[^>]+>", "", self.out["eu"][0]))


class MissingRules(unittest.TestCase):
    def refuse(self, want, edit, which="wb", missing=("IND", "AUS")):
        rows, data, names = shape(which, missing=missing)
        edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            tile_map.draw({"data": data, "style": {}})

    def test_its_refusals(self):
        self.refuse("are missing and also cells", lambda d, r: d["missing"].append({"code": "USA", "at": [-100.0, 40.0]}))
        self.refuse("come twice", lambda d, r: d["missing"].append(dict(d["missing"][0], at=[70.0, 20.0])))
        self.refuse("are not codes", lambda d, r: d["missing"][0].__setitem__("code", "no good"))
        self.refuse("no \\[lon, lat\\] on the globe", lambda d, r: d["missing"][0].__setitem__("at", [200.0, 10.0]))
        self.refuse("no \\[lon, lat\\] on the globe", lambda d, r: d["missing"][0].__setitem__("at", [10.0]))
        self.refuse("lies at the point of another tile", lambda d, r: d["missing"][0].__setitem__("at", d["cells"][0]["at"]))
        self.refuse("lies at the point of another tile", lambda d, r: d["missing"][1].__setitem__("at", d["missing"][0]["at"]))
        self.refuse("missing is a list", lambda d, r: d.__setitem__("missing", {"IND": [1, 2]}))
        self.refuse("fewer than 4 cells", lambda d, r: d.__setitem__("cells", d["cells"][:3]))

    def test_the_file_still_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "tile_map.py"), encoding="utf-8") as fh: src = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "renewab", "世界银行", "欧盟", "能源"):
            self.assertNotIn(w, src, w)


if __name__ == "__main__":
    unittest.main()
