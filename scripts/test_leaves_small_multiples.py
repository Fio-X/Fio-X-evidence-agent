"""Self-test of the small-multiples leaf (runtime/leaves_py/small_multiples.py) on two data shapes with test-only values, ledger
texts and words (layer 1 writes the real ones: each member's last value its fact, each period an entry):
  - an EU shape: nine members 2005-2024 in percent, the whole as a pale line and a target above most of them as a dashed level,
    the best and the worst member in the accent;
  - a World Bank shape: six economies' tonnes per head 2010-2022, no whole and no target, one value below 0 so the shared
    scale runs over the cells' range, not from 0.
Checks: one cell per member, in the knob's order (by last value, by change, as given), the first max_cells kept; one shared
value scale (equal values sit at the same height in every cell, the target's level the same in every cell); the whole's line
behind each cell; the accent cells' marks; every digit inside a marked ledger run; the refusals keep the leaf's rules; the
file holds no topic word. The index (IndexWhenFlat): a 250x spread and a few-movers shape draw every cell as its index (first
year = 100, its change a share of a minus fact), a shape under the trigger is left byte for byte, and a first value at or near 0,
a value below 0 or a target keep the shared axis. With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_small_multiples.py"""
import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import run  # noqa: E402
import small_multiples  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
EU_YEARS = [str(y) for y in range(2005, 2025)]
EU_START = {"SE": (40.0, 0.9), "FI": (28.0, 0.8), "AT": (24.0, 0.5), "DE": (7.0, 0.8), "FR": (9.5, 0.6), "PL": (7.0, 0.5),
            "NL": (2.5, 0.85), "MT": (6.0, -0.1), "LU": (5.0, -0.05)}
EU_NAMES = {"SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰", "NL": "荷兰", "MT": "马耳他", "LU": "卢森堡",
            "EU27_2020": "欧盟"}
WB_START = {"USA": (17.0, -0.3), "DEU": (9.5, -0.2), "CHN": (6.5, 0.15), "IND": (1.4, 0.06), "BRA": (2.2, 0.01), "ZAF": (8.8, -0.15)}
WB_NAMES = {"USA": "美国", "DEU": "德国", "CHN": "中国", "IND": "印度", "BRA": "巴西", "ZAF": "南非"}


def build(table, years, start, names, dec, whole=None, target=None, shift=0.0):
    """(rows, data): a cell a code, its last value a fact entry, the periods an entry each."""
    rows, cells = [], []
    for c, (a, p) in start.items():
        vals = [round(a + p * i + shift + 0.3 * math.sin(i), 3) for i in range(len(years))]
        pts = []
        for y, v in zip(years, vals):
            s = f"series:{table}/{c}:{y}:OBS_VALUE"
            rows.append({"src": s, "table": table, "dims": {"geo": c}, "time": y, "value": v}); pts.append(s)
        rows.append({"src": f"fact:sm_{c.lower()}", "text": f"{vals[-1]:.{dec}f}"})
        cells.append({"code": c, "points": pts, "last_text": f"fact:sm_{c.lower()}"})
    rows += [{"src": f"period:{table}:{years[0]}", "text": years[0]}, {"src": f"period:{table}:{years[-1]}", "text": years[-1]}]
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"title": W("占比"), "unit": W("百分比"), "name_kind": "place", "cells": cells,
            "periods": [f"period:{table}:{years[0]}", f"period:{table}:{years[-1]}"], "footnote": W("各格共用同一条纵轴")}
    if whole:
        pts = []
        for i, y in enumerate(years):
            s = f"series:{table}/{whole}:{y}:OBS_VALUE"
            rows.append({"src": s, "table": table, "dims": {"geo": whole}, "time": y, "value": 10 + i * 0.7}); pts.append(s)
        data["ref"] = {"code": whole, "points": pts, "label": [{"name": whole}, {"w": "（淡线）"}]}
    if target:
        rows.append({"src": "fact:goal", "text": f"{target:.1f}"})
        data["target"] = {"text": "fact:goal", "scale": 1, "label": [{"w": "目标 "}, {"src": "fact:goal"}]}
    return rows, data


def eu():
    rows, data = build("nrg_ind_ren", EU_YEARS, EU_START, EU_NAMES, 1, whole="EU27_2020", target=42.5)
    data["accent"] = ["SE", "MT"]
    return rows, data, EU_NAMES


def wb():
    rows, data = build("EN.GHG.CO2.PC", [str(y) for y in range(2010, 2023)], WB_START, WB_NAMES, 2, shift=-1.5)
    return rows, data, WB_NAMES


# (12-05) the default is six cells; the older checks below are about the whole grid, so they draw the wider one (the knob at its range's top)
WIDE = {"small_multiples": {"max_cells": 12}}


def draw(shape, **style):
    rows, data, names = shape
    K.setup(rows, names, run.tables)
    return small_multiples.draw({"data": data, "style": {"small_multiples": {**WIDE["small_multiples"], **style}}})


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;--rule:#ececec;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


def cell_lines(svg):
    """{code: [(x, y)]} of each cell's own polyline."""
    out = {}
    for m in re.finditer(r'<polyline points="([^"]+)"[^>]*data-code="([^"]+)"', svg):
        out[m.group(2)] = [tuple(float(v) for v in p.split(",")) for p in m.group(1).split()]
    return out


def order(svg):
    return list(cell_lines(svg))


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shapes = {"eu": eu(), "wb": wb()}
        cls.out = {n: draw(s) for n, s in cls.shapes.items()}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"small_multiples-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_one_cell_a_member_and_twelve_at_most(self):
        self.assertEqual(len(cell_lines(self.out["eu"][0])), 9)
        self.assertEqual(len(cell_lines(self.out["wb"][0])), 6)
        rows, data, names = eu()
        start = {f"M{i:02d}": (5.0 + i, 0.2 * i) for i in range(15)}
        r2, d2 = build("t", EU_YEARS, start, {c: c for c in start}, 1)
        K.setup(r2, {c: c for c in start}, run.tables)
        svg = small_multiples.draw({"data": d2, "style": WIDE})[0]
        self.assertEqual(len(cell_lines(svg)), 12)  # the knob at its top
        svg = small_multiples.draw({"data": d2, "style": {}})[0]
        self.assertEqual(len(cell_lines(svg)), 6)  # max_cells' default (12-05)
        svg = small_multiples.draw({"data": d2, "style": {"small_multiples": {"max_cells": 6}}})[0]
        self.assertEqual(order(svg), [f"M{i:02d}" for i in (14, 13, 12, 11, 10, 9)])  # the highest last values first

    def test_the_order_is_a_knob(self):
        last = lambda c: next(r["value"] for r in self.shapes["eu"][0] if r["src"] == f"series:nrg_ind_ren/{c}:2024:OBS_VALUE")
        first = lambda c: next(r["value"] for r in self.shapes["eu"][0] if r["src"] == f"series:nrg_ind_ren/{c}:2005:OBS_VALUE")
        self.assertEqual(order(self.out["eu"][0]), sorted(EU_START, key=lambda c: (-last(c), c)))
        svg = draw(self.shapes["eu"], sort="change")[0]
        self.assertEqual(order(svg), sorted(EU_START, key=lambda c: (-(last(c) - first(c)), c)))
        svg = draw(self.shapes["eu"], sort="given")[0]
        self.assertEqual(sorted(order(svg)), sorted(EU_START))

    def test_one_value_scale_for_every_cell(self):
        """Equal values sit at one height above each cell's baseline; the target's level is the same in every cell."""
        svg = self.out["eu"][0]
        lines = cell_lines(svg)
        rows = self.shapes["eu"][0]
        # a cell's pixels per unit: its highest and lowest point's heights over their values (the same in every cell on one scale)
        per_unit = []
        for c, l in lines.items():
            vals = [next(r["value"] for r in rows if r["src"] == f"series:nrg_ind_ren/{c}:{yr}:OBS_VALUE") for yr in EU_YEARS]
            hi_i, lo_i = vals.index(max(vals)), vals.index(min(vals))
            per_unit.append((l[lo_i][1] - l[hi_i][1]) / (max(vals) - min(vals)))
        self.assertLess(max(per_unit) - min(per_unit), 0.03 * max(per_unit), per_unit)  # one scale (the y values are printed to 0.1 px)
        targets = re.findall(r'<line x1="[\d.]+" y1="([\d.]+)" x2="[\d.]+" y2="[\d.]+" stroke="var\(--t-sec\)" stroke-width="1.2" stroke-dasharray="4 3" '
                             r'stroke-opacity="0.7" data-part="target"', svg)
        self.assertEqual(len(targets), 9)
        self.assertEqual(len(re.findall(r'data-part="ref"', svg)), 9)  # the whole's line behind each cell

    def test_zero_base_only_when_no_value_is_below_zero(self):
        """The EU shape (nothing below 0, the lowest under half the highest) starts its scale at 0; the WB shape holds a value below
        0 and runs over the cells' own range, a little below its lowest."""
        for name, zero in (("eu", True), ("wb", False)):
            rows, data, names = self.shapes[name]
            K.setup(rows, names, run.tables)
            fr = small_multiples.Frame({"data": data, "style": WIDE})
            if zero: self.assertEqual(fr.base, 0.0)
            else:
                self.assertLess(fr.lo_v, 0)
                self.assertLess(fr.base, fr.lo_v)

    def test_the_accent_cells_alone_in_the_accent(self):
        svg = self.out["eu"][0]
        acc = re.findall(r'<polyline [^>]*stroke="var\(--accent\)"[^>]*data-code="([A-Z]+)"', svg)
        self.assertEqual(sorted(acc), ["MT", "SE"])
        self.assertNotIn("var(--accent)", self.out["wb"][0])  # no accent named, none drawn

    def test_names_and_last_values_are_ledger_runs(self):
        svg = self.out["eu"][0]
        for c in EU_START:
            self.assertIn(f'data-src="{K.name_row(c, "place")}"', svg)
            self.assertIn(f'data-src="fact:sm_{c.lower()}"', svg)
        self.assertIn('data-src="fact:goal"', svg)


# ---- the index where a cell would draw flat (11-29): the producer's helper (findings.sm_index) over test-only series, the leaf drawing it
YEARS10 = [str(y) for y in range(2015, 2025)]


def gen_shape():
    """A generation-like shape: twelve members, the largest about 250 times the smallest, each moving a few percent over ten years."""
    sizes = [1000000, 700000, 600000, 550000, 330000, 210000, 180000, 160000, 140000, 60000, 20000, 4000]
    return {f"G{i:02d}": [round(v * (1 + (0.01 if i % 3 else -0.012) * k), 3) for k in range(10)] for i, v in enumerate(sizes)}


def years_shape():
    """A three- or six-years-like shape: eight members 90,000 down to 41,000 by 7,000, the three largest moving 3% a year, the rest hardly."""
    return {f"Y{i}": [round((90000 - 7000 * i) * (1 + (0.03 if i < 3 else 0.002) * (k - 8) * (1 if i % 2 else -1)), 3) for k in range(9)]
            for i in range(8)}


def steady_shape():
    """Six members of like size, each climbing or falling a third over the span: every cell's own range well over a tenth of the scale."""
    return {f"S{i}": [round((100 + 2 * i) * (1 + (0.04 if i % 2 else -0.04) * k), 3) for k in range(10)] for i in range(6)}


def series_data(series, years, table="t_ix"):
    """(rows, data): a cell a code, its last value fact sm_<c>, the periods an entry each (geometry rows as build makes them)."""
    rows, cells = [], []
    for c, vals in series.items():
        pts = []
        for y, v in zip(years, vals):
            src = f"series:{table}/{c}:{y}:OBS_VALUE"
            rows.append({"src": src, "table": table, "dims": {"geo": c}, "time": y, "value": v}); pts.append(src)
        rows.append({"src": f"fact:sm_{c.lower()}", "text": f"{vals[-1]:,.0f}"})
        cells.append({"code": c, "points": pts, "last_text": f"fact:sm_{c.lower()}"})
    rows += [{"src": f"period:{table}:{years[0]}", "text": years[0]}, {"src": f"period:{table}:{years[-1]}", "text": years[-1]}]
    rows += [{"src": K.name_row(c, "place"), "text": c} for c in series]
    data = {"title": W("合计"), "unit": W("吉瓦时"), "name_kind": "place", "cells": cells,
            "periods": [f"period:{table}:{years[0]}", f"period:{table}:{years[-1]}"], "footnote": W("各格共用同一条纵轴")}
    return rows, data


def indexed(series, years, table="t_ix", target=None):
    """(got, facts, rows, data): findings.sm_index over the shape (its facts and the leaf data), with the ledger texts of every fact
    it declares (worked out here as next_facts would: minus and share of the series' first and last values)."""
    import findings as FN
    rows, data = series_data(series, years, table)
    if target is not None: data["target"] = target
    f = {}
    got = FN.sm_index(f, data, series, lambda c: f"sm_{c.lower()}", lambda c: f"sm0_{c.lower()}",
                      lambda c: {"table": table, "filter": {"geo": c}, "time": years[0], "fmt": "m"}, "m")
    val = {}
    for c, vals in series.items(): val[f"sm_{c.lower()}"], val[f"sm0_{c.lower()}"] = vals[-1], vals[0]
    for k, q in f.items():
        if q.get("op") == "minus": val[k] = val[q["a"]] - val[q["b"]]
    for k, q in f.items():
        if q.get("op") == "share":
            val[k] = val[q["a"]] / val[q["b"]]
            rows += [{"src": f"fact:{k}", "text": f"{val[k] * 100:.0f}%"}, {"src": f"fact:{k}.n", "text": f"{val[k] * 100:.0f}"}]
    return got, f, val, rows, data


def cell_tops(svg):
    """The y of each cell's base rule (data-part index_base), in drawing order."""
    return [float(y) for y in re.findall(r'<line x1="[\d.]+" y1="([\d.]+)" x2="[\d.]+" y2="[\d.]+" [^>]*data-part="index_base"', svg)]


class IndexWhenFlat(unittest.TestCase):
    def test_a_flat_cell_turns_every_cell_into_an_index_of_the_first_year(self):
        """Two shapes (a 250x size spread, a few large movers and many still ones): one cell would draw flat on the shared scale, so every
        series is drawn as its index on one shared scale: each cell's first point sits on its base rule (100), equal index rises are equal
        heights in every cell, the head says first period = 100 with a ledger entry, each cell's change since the first year is a share
        fact of a minus fact (its sign the words'), and no index value is printed."""
        for name, series, years in (("gen", gen_shape(), YEARS10), ("years", years_shape(), YEARS10[:9])):
            with self.subTest(shape=name):
                cells = list(series.values())
                base, top = small_multiples.domain([v for c in cells for v in c])
                self.assertTrue(any(max(c) - min(c) < small_multiples.FLAT_SHARE * (top - base) for c in cells))
                got, f, val, rows, data = indexed(series, years)
                self.assertTrue(got)
                self.assertNotIn("sm_ixb", f)
                self.assertEqual(data["index"]["label"], [{"w": "纵轴为指数，以首年为基准"}])          # words alone: no number to print
                for c in data["cells"]:
                    k, vals = c["code"].lower(), series[c["code"]]
                    self.assertEqual(f[f"ixp_{k}"], {"op": "share", "a": f"ixd_{k}", "b": f"sm0_{k}", "fmt": "pct"})
                    self.assertEqual(f[f"ixd_{k}"]["op"], "minus")
                    self.assertAlmostEqual(val[f"ixp_{k}"], abs(vals[-1] - vals[0]) / vals[0], places=12)
                    self.assertGreater(val[f"ixd_{k}"], 0)                                  # the size; the words carry the sign
                    w = "".join(x.get("w", "") for x in c["change"])
                    self.assertIn("+" if vals[-1] > vals[0] else "−", w)
                    self.assertIn({"src": f"fact:ixp_{k}"}, c["change"])
                K.setup(rows, {c: c for c in series}, run.tables)
                svg, w, h = small_multiples.draw({"data": data, "style": WIDE})
                self.assertEqual(check_svg(svg), [])
                self.assertIn("以首年为基准", svg); self.assertNotIn("100", re.sub(r"<[^>]+>", " ", svg).split("以首年为基准")[0][-40:])
                lines, rules = cell_lines(svg), cell_tops(svg)
                self.assertEqual(len(rules), len(series))
                order_ = list(lines)
                for (c, pts), ry in zip(lines.items(), rules):
                    self.assertAlmostEqual(pts[0][1], ry, delta=0.11, msg=c)            # the first year: 100, on the rule
                per = []   # pixels per index point, every cell alike (one shared scale)
                for c in order_:
                    vals, pts = series[c], lines[c]
                    ix = [100 * v / vals[0] for v in vals]
                    if max(ix) - min(ix) > 5: per.append((pts[ix.index(min(ix))][1] - pts[ix.index(max(ix))][1]) / (max(ix) - min(ix)))
                self.assertLess(max(per) - min(per), 0.03 * max(per), per)
                srcs = set(re.findall(r'data-src="([^"]+)"', svg))
                self.assertTrue(all(s.startswith(("name:", "fact:sm_", "fact:ixp_", "period:")) for s in srcs), srcs)
                self.assertGreater(min(max(p[1] for p in pts) - min(p[1] for p in pts) for pts in lines.values()), 0)

    def test_a_shape_under_the_trigger_is_left_as_it_was(self):
        import copy
        series = steady_shape()
        cells = list(series.values())
        base, top = small_multiples.domain([v for c in cells for v in c])
        self.assertTrue(all(max(c) - min(c) >= small_multiples.FLAT_SHARE * (top - base) for c in cells))
        rows0, data0 = series_data(series, YEARS10)
        got, f, val, rows, data = indexed(series, YEARS10)
        self.assertFalse(got)
        self.assertEqual((f, data, rows), ({}, data0, rows0))                                   # no fact, no word, the same data
        K.setup(rows, {c: c for c in series}, run.tables)
        a = small_multiples.draw({"data": data, "style": WIDE})
        K.setup(rows0, {c: c for c in series}, run.tables)
        self.assertEqual(a, small_multiples.draw({"data": copy.deepcopy(data0), "style": WIDE}))
        self.assertNotIn("index_base", a[0])

    def test_no_index_from_a_first_value_at_or_near_zero_below_zero_or_with_a_target(self):
        def edit(c, fn):
            s = gen_shape(); s[c] = fn(s[c]); return s
        cases = {"first 0": edit("G11", lambda v: [0.0] + v[1:]),
                 "first near 0": edit("G11", lambda v: [v[-1] * 0.005] + v[1:]),
                 "a value below 0": edit("G10", lambda v: v[:4] + [-50.0] + v[5:]),
                 "first below 0": edit("G11", lambda v: [-10.0] + v[1:])}
        for why, series in cases.items():
            with self.subTest(why=why):
                got, f, _, rows, data = indexed(series, YEARS10)
                self.assertFalse(got); self.assertEqual(f, {}); self.assertNotIn("index", data)
                K.setup(rows, {c: c for c in series}, run.tables)
                svg = small_multiples.draw({"data": data, "style": WIDE})[0]   # the shared axis as before
                self.assertNotIn("index_base", svg); self.assertNotIn("首年", svg)
        got, f, _, rows, data = indexed(gen_shape(), YEARS10, target={"text": "fact:goal", "scale": 1, "label": W("目标")})
        self.assertFalse(got); self.assertEqual(f, {})
        self.assertTrue(small_multiples.indexable([1.0, 2.0])); self.assertFalse(small_multiples.indexable([0.0, 2.0]))

    def test_the_leaf_refuses_an_index_it_cannot_draw(self):
        got, f, val, rows, data = indexed(gen_shape(), YEARS10)
        self.assertTrue(got)
        def refuse(want, fn):
            import copy
            d, r = copy.deepcopy(data), copy.deepcopy(rows)
            fn(d, r)
            K.setup(r, {c: c for c in gen_shape()}, run.tables)
            with self.assertRaisesRegex(Refused, want): small_multiples.draw({"data": d, "style": WIDE})
        refuse("no target", lambda d, r: (r.append({"src": "fact:goal", "text": "1"}),
                                         d.__setitem__("target", {"text": "fact:goal", "scale": 1, "label": W("目标")})))
        refuse("change", lambda d, r: d["cells"][3].pop("change"))
        def zero_first(d, r):
            s0 = d["cells"][0]["points"][0]
            next(x for x in r if x["src"] == s0)["value"] = 0.0
        refuse("near 0; no index", zero_first)
        refuse("a digit", lambda d, r: d["index"].__setitem__("label", W("首年=100")))


class Columns(unittest.TestCase):
    def test_auto_columns_leave_the_last_row_full_or_nearly(self):
        got = {n: small_multiples.auto_cols(n, 1140, 22, 150) for n in (4, 5, 6, 7, 8, 9, 10, 11, 12)}
        self.assertEqual(got, {4: 4, 5: 5, 6: 3, 7: 4, 8: 4, 9: 3, 10: 5, 11: 4, 12: 4})
        # a narrow board takes the counts it can: 4 cells of 150 px or more need 700 px
        self.assertEqual(small_multiples.auto_cols(9, 600, 22, 150), 3)
        self.assertEqual(small_multiples.auto_cols(12, 600, 22, 150), 3)

    def test_the_default_is_auto_and_a_given_count_is_kept(self):
        rows, data, names = eu()
        K.setup(rows, names, run.tables)
        self.assertEqual(small_multiples.Frame({"data": data, "style": WIDE}).cols, 3)  # nine cells: three rows of three
        self.assertEqual(small_multiples.Frame({"data": data, "style": {"small_multiples": {"cols": 4}}}).cols, 4)


class GroupRule(unittest.TestCase):
    """(12-01, P2) The group of small charts on one rule, as the SCMP rebuild's (screens 07-08): short grey ticks at each plot's left
    (no axis line) by default, the end value bold with a dot (the accent cells' larger, in the accent), the old axis line or no marks
    by knob; every cell one width, wide enough for its name and its last value (a long unit after the number takes fewer cells a row)."""

    def test_short_ticks_and_no_axis_line_by_default(self):
        for shape in (eu(), wb()):
            svg, _, _ = draw(shape)
            n = len(shape[1]["cells"])
            self.assertEqual(len(re.findall(r'data-part="tick"', svg)), 3 * n)
            for x1, x2 in re.findall(r'<line x1="([\d.]+)" y1="[\d.]+" x2="([\d.]+)" y2="[\d.]+" stroke="var\(--t-sec\)" stroke-width="0.8" stroke-opacity="0.45" data-part="tick"/>', svg):
                self.assertAlmostEqual(float(x2) - float(x1), small_multiples.TICK_W, places=1)
            self.assertNotIn('stroke="var(--t-title)" stroke-width="0.8"', svg)   # no ink axis line
            line, _, _ = draw(shape, ticks="line")
            self.assertNotIn('data-part="tick"', line)
            self.assertEqual(line.count('stroke="var(--t-title)" stroke-width="0.8"'), n)   # the old foot line, one a cell
            none, _, _ = draw(shape, ticks="none")
            self.assertNotIn('data-part="tick"', none); self.assertNotIn('stroke="var(--t-title)" stroke-width="0.8"', none)

    def test_the_end_value_is_bold_with_a_dot_the_accent_cells_larger_in_the_accent(self):
        svg, _, _ = draw(eu())
        ends = re.findall(r'<circle cx="[\d.]+" cy="[\d.]+" r="([\d.]+)" fill="([^"]+)"[^>]*data-code="(\w+)" data-part="end"/>', svg)
        self.assertEqual(len(ends), len(EU_START))
        for r, fill, code in ends:
            hot = code in ("SE", "MT")
            self.assertEqual((float(r), fill), (4.5, "var(--accent)") if hot else (3.0, "var(--t-body)"), code)
        off, _, _ = draw(eu(), end_mark="off")
        self.assertNotIn('data-part="end"', off)
        self.assertGreater(svg.count('font-weight="700"'), off.count('font-weight="700"'))   # the last values plain

    def test_a_long_unit_after_the_number_takes_fewer_cells_a_row_and_every_cell_one_width(self):
        names = {**WB_NAMES, "JPN": "日本", "IDN": "印度尼西亚"}   # eight cells: four a row where the heads are short
        plain, data = build("EN.GHG.CO2.PC", [str(y) for y in range(2010, 2023)], {**WB_START, "JPN": (9.0, -0.1), "IDN": (8.0, -0.3)}, names, 2, shift=-1.5)
        rows = [dict(r, text=r["text"] + " 吨二氧化碳当量/人") if str(r.get("src", "")).startswith("fact:sm_") else r for r in plain]
        K.setup(rows, names, run.tables)
        f = small_multiples.Frame({"data": data, "style": {"small_multiples": {"size": 14, "width": 960, "max_cells": 12}}})
        K.setup(plain, names, run.tables)
        g = small_multiples.Frame({"data": data, "style": {"small_multiples": {"size": 14, "width": 960, "max_cells": 12}}})
        self.assertEqual(g.cols, 4)
        self.assertLess(f.cols, g.cols)
        self.assertGreaterEqual(f.cw, max(K.tw(c["_n"][1], 14) + 14 + K.tw(K.FX.text(c["last_text"]), 14) for c in f.cells))
        K.setup(rows, names, run.tables)
        svg, _, _ = small_multiples.draw({"data": data, "style": {"small_multiples": {"size": 14, "width": 960, "max_cells": 12}}})   # draws, no overlap refusal
        self.assertIn("吨二氧化碳当量/人", svg)


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, **style):
        rows, data, names = eu()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            small_multiples.draw({"data": data, "style": {"small_multiples": {**WIDE["small_multiples"], **style}}})

    def test_its_refusals(self):
        self.refuse("fewer than 4 cells", lambda d, r: d.__setitem__("cells", d["cells"][:3]))
        self.refuse("come twice", lambda d, r: d["cells"].append(dict(d["cells"][0])))
        self.refuse("are not codes", lambda d, r: d["cells"][0].__setitem__("code", "no good"))
        self.refuse("fewer than two points", lambda d, r: d["cells"][0].__setitem__("points", d["cells"][0]["points"][:1]))
        self.refuse("other periods", lambda d, r: d["cells"][0].__setitem__("points", d["cells"][0]["points"][1:]))
        self.refuse("not in period order", lambda d, r: d["cells"][0]["points"].reverse())
        self.refuse("no last_text", lambda d, r: d["cells"][0].pop("last_text"))
        self.refuse("period entry", lambda d, r: d.__setitem__("periods", ["period:nrg_ind_ren:2006", "period:nrg_ind_ren:2024"]))
        self.refuse("is no code or is a cell", lambda d, r: d["ref"].__setitem__("code", "SE"))
        self.refuse("accent names", lambda d, r: d.__setitem__("accent", ["XX"]))
        self.refuse("at most two", lambda d, r: d.__setitem__("accent", ["SE", "MT", "FI"]))
        self.refuse("is no number", lambda d, r: [x.__setitem__("text", "不是数") for x in r if x["src"] == "fact:goal"])
        self.refuse("scale", lambda d, r: d["target"].__setitem__("scale", 0))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("共 9 格")))
        self.refuse("too narrow", width=480, cols=6)
        self.refuse("is not one of", sort="rank")
        self.refuse("off its range", max_cells=13)

    def test_a_long_name_that_does_not_fit_its_head_refuses(self):
        def long_name(d, r):
            for x in r:
                if x["src"] == K.name_row("SE", "place"): x["text"] = "一个非常非常长的成员名字用来撑满格子的页头"
        rows, data, names = eu()
        long_name(data, rows)
        K.setup(rows, {**names, "SE": "一个非常非常长的成员名字用来撑满格子的页头"}, run.tables)
        with self.assertRaisesRegex(Refused, "overlap|leaves"):
            small_multiples.draw({"data": data, "style": {"small_multiples": {"cols": 5, "width": 900, "min_cell": 110}}})

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "small_multiples.py"), encoding="utf-8") as fh: src = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "世界银行", "欧盟", "能源"):
            self.assertNotIn(w, src, w)


if __name__ == "__main__":
    unittest.main()
