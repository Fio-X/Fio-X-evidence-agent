"""Self-test of the unit-grid leaf (runtime/leaves_py/unit_grid.py) on two data shapes, the values the published rows hold, the
ledger texts and words test-only (layer 1 writes the real ones: the count, the threshold, each member's flag its facts):
  - an EU shape: the 27 members' share at 2025 (Eurostat nrg_ind_ren REN PC as fetched), lit when at or above a level of 42.5,
    in flag mode (cells and turbines) and in fill mode (each cell filled to value / 42.5);
  - a World Bank shape: eight economies' tonnes per head at 2024 (EN.GHG.CO2.PC.CE.AR5 as fetched), the five lowest lit.
  - the PAIR (data "pair": two grids in one row of one layer, each its own count line "N of n above X", the cells above the named member
    lit): on the EU shape (Germany and Poland among the 27 members) and on the World Bank shape (China and India among the eight
    economies), at widths 520 and 1140 and label sizes 12 and 14.
Checks: one glyph a member; the lit glyphs are the ones the rule gives and their number is the printed count (the lit turbine
groups in the svg equal the count entry); the fill shares are value / reference, capped at full; the orders; names under every
glyph when they fit, else only under the lit ones; every digit inside a marked ledger run; the refusals keep the leaf's rules
(a printed count that differs, a flag that is not the rule over its cell, a member twice, too few members, names that overflow);
the file holds no topic word. With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_unit_grid.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import unit_grid  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
# the fetched rows at 2025 (one decimal as published)
EU = {"AT": 44.2, "BE": 14.9, "BG": 22.7, "CY": 21.5, "CZ": 19.1, "DE": 23.9, "DK": 48.2, "EE": 42.3, "EL": 26.9, "ES": 26.0,
      "FI": 53.0, "FR": 23.9, "HR": 28.5, "HU": 19.6, "IE": 17.2, "IT": 20.5, "LT": 38.5, "LU": 20.2, "LV": 46.3, "MT": 18.8,
      "NL": 22.7, "PL": 18.7, "PT": 36.7, "RO": 25.6, "SE": 65.4, "SI": 25.4, "SK": 16.3}
LEVEL = 42.5
EU_LIT = {c for c, v in EU.items() if v >= LEVEL}          # AT DK FI LV SE
# the fetched rows at 2024 (rounded here to three places; the leaf reads the cells only for the rule)
WB = {"BGD": 0.716, "BRA": 2.318, "CHN": 9.315, "IND": 2.174, "IDN": 2.865, "NGA": 0.567, "PAK": 0.812, "USA": 13.624}
WB_NAMES = {"BGD": "Bangladesh", "BRA": "Brazil", "CHN": "China", "IND": "India", "IDN": "Indonesia", "NGA": "Nigeria", "PAK": "Pakistan", "USA": "United States"}
WB_LOW5 = set(sorted(WB, key=WB.get)[:5])


def build(table, vals, names, year, rule, count, mode="flag", flags=True, total=None, ref_text=None):
    rows, mem = [], []
    for c, v in vals.items():
        src = f"series:{table}/{c}:{year}:OBS_VALUE"
        rows.append({"src": src, "table": table, "dims": {"geo": c}, "time": year, "value": v})
        mem.append({"code": c, "value": src})
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    rows += [{"src": "fact:n_lit", "text": str(count)}, {"src": "fact:n_all", "text": str(len(vals))}, {"src": "period:t:" + year, "text": year}]
    if ref_text: rows.append({"src": "fact:level", "text": ref_text})
    data = {"title": W("Members at the level"), "unit": W("share"), "lead": W("One cell a member, lit when the rule holds"),
            "name_kind": "place", "mode": mode, "members": mem, "rule": rule,
            "count": {"src": "fact:n_lit", "words": [{"w": "of "}, {"src": "fact:n_all"}, {"w": " members, at "}, {"src": "period:t:" + year}]},
            "key": {"lit": W("the rule holds"), "unlit": W("the others")}, "footnote": W("As published")}
    if total: data["total"] = "fact:n_all"
    if mode == "fill": data["key"]["fill"] = [{"w": "full at "}, {"src": "fact:level"}]
    return rows, data, names, flags


def with_flags(shape, lit):
    rows, data, names, flags = shape
    if flags:
        for m in data["members"]: m["flag"] = m["code"] in lit
    return rows, data, names


def eu(mode="flag", count=len(EU_LIT)):
    return with_flags(build("nrg", EU, {c: c for c in EU}, "2025", {"op": "ge", "ref": "fact:level"}, count, mode, total=True, ref_text="42.5%"), EU_LIT)


def wb(count=5):
    return with_flags(build("co2", WB, WB_NAMES, "2024", {"op": "bottom", "k": 5}, count), WB_LOW5)


def draw(shape, **style):
    rows, data, names = shape
    K.setup(rows, names, run.tables)
    return unit_grid.draw({"data": data, "style": {"unit_grid": style}})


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


def glyphs(svg, kind):
    """[(code, lit)] of the grid's glyphs (not the key's), in drawn order."""
    return [(c, l == "1") for c, l in re.findall(rf'class="glyph {kind}[^"]*" (?:[^>]*?)data-code="([A-Z0-9_]+)" data-lit="([01])"', svg)]


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = {"eu_cell": draw(eu()), "eu_turbine": draw(eu(), glyph="turbine"), "eu_fill": draw(eu("fill")), "wb": draw(wb())}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"unit_grid-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_one_glyph_a_member_and_the_lit_ones_are_the_rules(self):
        for n, vals, lit, kind in (("eu_cell", EU, EU_LIT, "cell"), ("eu_turbine", EU, EU_LIT, "turbine"), ("eu_fill", EU, EU_LIT, "cell"), ("wb", WB, WB_LOW5, "cell")):
            got = glyphs(self.out[n][0], kind)
            self.assertEqual(sorted(c for c, _ in got), sorted(vals), n)
            self.assertEqual({c for c, l in got if l}, lit, n)

    def test_a_rule_without_a_count_draws_the_cells_and_prints_no_count(self):
        """A page that prints no number layer 1 cannot recompute leaves the count out: the cells are lit by the rule and every flag is
        still checked against its cell; no count entry is printed (two shapes)."""
        for shape in (eu(), wb()):
            rows, data, names = shape
            data = {k: v for k, v in data.items() if k not in ("count", "total")}
            svg = draw((rows, data, names))
            svg = svg[0] if isinstance(svg, tuple) else svg
            self.assertNotIn("fact:n_lit", svg); self.assertNotIn('tag="count"', svg)
            self.assertTrue(re.search(r'data-lit="1"', svg))
        rows, data, names = eu()
        data = {k: v for k, v in data.items() if k != "count"}
        data["members"][0] = {**data["members"][0], "flag": not data["members"][0]["flag"]}
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, "is not the rule over its cell"):
            unit_grid.draw({"data": data, "style": {"unit_grid": {}}})

    def test_the_lit_turbines_are_as_many_as_the_printed_count(self):
        svg = self.out["eu_turbine"][0]
        count = re.search(r'<tspan data-src="fact:n_lit">([0-9]+)</tspan>', svg)
        self.assertIsNotNone(count)
        lit = re.findall(r'<g class="glyph turbine" data-code="[A-Z0-9_]+" data-lit="1" fill="var\(--accent\)">', svg)
        self.assertEqual(len(lit), int(count.group(1)))
        self.assertEqual(len(re.findall(r'<g class="glyph turbine" data-code="[A-Z0-9_]+" data-lit="0" fill="var\(--bar\)">', svg)), len(EU) - len(EU_LIT))
        # a turbine is a tower, three blades and a hub
        one = re.search(r'<g class="glyph turbine" data-code="SE"[^>]*>(.*?)</g>', svg).group(1)
        self.assertEqual(one.count("<path"), 4); self.assertEqual(one.count("<circle"), 1)

    def test_the_fill_is_value_over_the_reference_capped_at_full(self):
        shares = dict(re.findall(r'class="glyph cell fill" data-code="([A-Z0-9_]+)" data-lit="[01]" data-share="([0-9.]+)"', self.out["eu_fill"][0]))
        self.assertEqual(set(shares), set(EU))
        for c, v in EU.items(): self.assertAlmostEqual(float(shares[c]), min(v / LEVEL, 1.0), places=3, msg=c)

    def test_the_orders(self):
        self.assertEqual([c for c, _ in glyphs(self.out["eu_cell"][0], "cell")], list(EU))
        svg = draw(eu(), sort="value")[0]
        self.assertEqual([c for c, _ in glyphs(svg, "cell")], sorted(EU, key=lambda c: (-EU[c], c)))
        svg = draw(wb(), sort="flag_first")[0]
        got = [c for c, _ in glyphs(svg, "cell")]
        self.assertEqual(set(got[:5]), WB_LOW5)

    def test_names_under_every_glyph_when_they_fit_else_only_the_lit(self):
        eu_names = re.findall(r'data-src="name:[^"]*:([A-Z0-9_]+)"', self.out["eu_cell"][0])
        self.assertEqual(sorted(eu_names), sorted(EU))
        # long names: the gap grows to the widest name, so every glyph is named (a question that asks which ones is answered by the grey names too)
        wb_names = re.findall(r'data-src="name:[^"]*:([A-Z0-9_]+)"', self.out["wb"][0])
        self.assertEqual(sorted(wb_names), sorted(WB))
        # a board too narrow for the widened grid at any row length: only the lit ones are named, as before
        rows, data, names = wb(); data.pop("lead", None)
        narrow = re.findall(r'data-src="name:[^"]*:([A-Z0-9_]+)"', draw((rows, data, names), width=300, cell=40, cols=5)[0])
        self.assertEqual(set(narrow), WB_LOW5)
        # show_names "lit" is still the lit ones, and "all" still refuses a name wider than its column
        self.assertEqual(set(re.findall(r'data-src="name:[^"]*:([A-Z0-9_]+)"', draw(wb(), show_names="lit")[0])), WB_LOW5)
        # show_names "none" prints no name at all (the count and the key say what the grid holds), and every glyph is still drawn
        for shape in (wb(), eu()):
            svg = draw(shape, show_names="none")[0]
            self.assertEqual(re.findall(r'data-src="name:[^"]*:([A-Z0-9_]+)"', svg), [])
            self.assertGreaterEqual(svg.count('data-code="'), len(shape[1]["members"]))
        # (12-06) with no name shown a member the request labels no name for is still a glyph (a field of two hundred holds places no reviewed table names); where names show it refuses as before
        rows, data, names = wb(); gone = {c: n for c, n in names.items() if c != "NGA"}
        rows = [r for r in rows if r.get("src") != K.name_row("NGA", "place")]
        svg = draw((rows, data, gone), show_names="none")[0]
        self.assertIn('data-code="NGA"', svg)
        with self.assertRaises(Exception): draw((rows, data, gone))
        lit_only = re.findall(r'data-src="name:[^"]*:([A-Z0-9_]+)"', draw(eu(), show_names="lit")[0])
        self.assertEqual(set(lit_only), EU_LIT)

    def test_long_names_in_the_first_two_columns_never_meet(self):
        """The first column's name is kept inside the board (shifted right), so two long names side by side there could meet: the grid then
        names only the lit ones (no refusal), and with every name short or the board wide enough, all of them."""
        long = dict(zip(WB, ["甲乙丙丁戊己庚", "辛壬癸子丑寅卯", "辰巳午未申酉戌", "亥天地玄黄宇宙", "洪荒日月盈昃辰", "宿列张寒来暑往", "秋收冬藏闰余成", "岁律吕调阳云腾"]))   # seven characters each
        rows, data, names = wb()
        data.pop("lead", None)
        K.setup(rows, long, run.tables)
        for width in (420, 640, 1140):
            svg = unit_grid.draw({"data": data, "style": {"unit_grid": {"width": width, "cell": 40, "cols": 4}}})[0]
            named = set(re.findall(r'data-src="name:[^"]*:([A-Z0-9_]+)"', svg))
            self.assertIn(named, (set(WB), WB_LOW5), width)         # every glyph, or the lit ones: never a refusal, never a part


    def test_one_accent_and_none(self):
        svg = self.out["eu_cell"][0]
        self.assertEqual(len(re.findall(r'fill="var\(--accent\)" data-code="[A-Z]', svg)), len(EU_LIT))
        svg = draw(eu(), accent_when="none")[0]
        self.assertNotIn("var(--accent)", svg)


class Rules(unittest.TestCase):
    def refuse(self, want, shape=None, edit=None, **style):
        rows, data, names = shape or eu()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            unit_grid.draw({"data": data, "style": {"unit_grid": style}})

    def test_a_printed_count_that_is_not_the_lit_cells_is_refused(self):
        self.refuse(r"printed count 6 \(fact:n_lit\) is not the number of lit cells the values give \(5\)", eu(count=6))
        self.refuse(r"printed count 4 .* \(5\)", wb(count=4))
        self.refuse("is no whole number", edit=lambda d, r: r.append({"src": "fact:n_txt", "text": "five"}) or d["count"].__setitem__("src", "fact:n_txt"))

    def test_a_flag_that_is_not_the_rule_over_its_cell_is_refused(self):
        self.refuse("member EE's flag True is not the rule over its cell", edit=lambda d, r: d["members"][7].__setitem__("flag", True))
        self.refuse("carries no flag", edit=lambda d, r: d["members"][0].pop("flag"))
        self.refuse("is no number", edit=lambda d, r: r.append({"src": "fact:lvl_txt", "text": "high"}) or d["rule"].__setitem__("ref", "fact:lvl_txt"))
        self.refuse("none of", edit=lambda d, r: d.__setitem__("rule", {"op": "about"}))
        self.refuse(r"k 8 is off 1\.\.7", wb(), edit=lambda d, r: d["rule"].__setitem__("k", 8))

    def test_a_cut_inside_a_tie_is_refused(self):
        vals = dict(WB); vals["IDN"] = vals["BRA"]   # the fifth and the sixth lowest hold one value
        shape = with_flags(build("co2", vals, WB_NAMES, "2024", {"op": "bottom", "k": 5}, 5), WB_LOW5)
        self.refuse("cut inside a tie", shape)

    def test_its_other_refusals(self):
        self.refuse("fewer than 8 members", edit=lambda d, r: d.__setitem__("members", d["members"][:7]))
        self.refuse("come twice", edit=lambda d, r: d["members"].append(dict(d["members"][0])))
        self.refuse("are not codes", edit=lambda d, r: d["members"][0].__setitem__("code", "no good"))
        self.refuse("is not a series of the request", edit=lambda d, r: d["members"][0].__setitem__("value", "series:nrg/ZZ:2025:OBS_VALUE"))
        self.refuse("printed total", edit=lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:n_all"), {"src": "fact:n_all", "text": "28"}))
        self.refuse("mode", edit=lambda d, r: d.__setitem__("mode", "dots"))
        self.refuse("flag mode only", eu("fill"), glyph="turbine")
        self.refuse("a digit", edit=lambda d, r: d.__setitem__("footnote", W("as of 2025")))
        self.refuse("wider than the board", width=300, cols=12)
        self.refuse("off its range", cols=40)
        self.refuse("no knob", dots=1)

    def test_names_that_overflow_are_refused(self):
        self.refuse("a name is wider than its column", wb(), show_names="all")
        long = {c: "A very long member name" for c in EU}
        self.refuse("overlap", build("nrg", EU, long, "2025", {"op": "ge", "ref": "fact:level"}, 5, ref_text="42.5%", flags=False)[:3],
                    edit=lambda d, r: [m.__setitem__("flag", m["code"] in EU_LIT) for m in d["members"]], show_names="lit", sort="flag_first")

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "unit_grid.py"), encoding="utf-8") as fh: src = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "renewable", "\u4e16\u754c\u94f6\u884c", "\u6b27\u76df", "\u80fd\u6e90"):
            self.assertNotIn(w, src, w)


# ---------------------------------------------------------------- the pair: two grids in one row
def one_grid(table, year, vals, tag, who, ref):
    """One grid of a pair: every member a cell, lit when above the named member (its value, the threshold's entry), its own count line."""
    lit = {c for c, v in vals.items() if v > ref}
    mem = [{"code": c, "value": f"series:{table}/{c}:{year}:OBS_VALUE", "flag": c in lit} for c in vals]
    data = {"title": W(f"Above {who}"), "unit": W("share"), "name_kind": "place", "mode": "flag", "members": mem,
            "rule": {"op": "gt", "ref": f"fact:ref_{tag}"}, "total": "fact:all",
            "count": {"src": f"fact:n_{tag}", "words": [{"w": " of "}, {"src": "fact:all"}, {"w": f" above {who}"}]},
            "key": {"lit": W(f"above {who}"), "unlit": W("the others")}}
    return [{"src": f"fact:n_{tag}", "text": str(len(lit))}, {"src": f"fact:ref_{tag}", "text": f"{ref}"}], data, lit


def pair(table, year, vals, names, a, b):
    """(rows, data, names, (lit_a, lit_b)): the grids above member a and above member b over the same members."""
    rows = [{"src": f"series:{table}/{c}:{year}:OBS_VALUE", "table": table, "dims": {"geo": c}, "time": year, "value": v} for c, v in vals.items()]
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()] + [{"src": "fact:all", "text": str(len(vals))}]
    ra, da, la = one_grid(table, year, vals, "a", names[a], vals[a]); rb, db, lb = one_grid(table, year, vals, "b", names[b], vals[b])
    return rows + ra + rb, {"pair": [da, db], "footnote": W("As published")}, dict(names), (la, lb)


def eu_pair(): return pair("nrg", "2025", EU, {c: c for c in EU}, "DE", "PL")
def wb_pair(): return pair("co2", "2024", WB, WB_NAMES, "CHN", "IND")


def draw_pair(shape, **style):
    rows, data, names, _ = shape
    K.setup(rows, names, run.tables)
    return unit_grid.draw({"data": data, "style": {"unit_grid": style}})


def cells_at(svg):
    """[(code, lit, x, y)] of the grid's cells (not the key's), in drawn order."""
    return [(c, l == "1", float(x), float(y)) for x, y, c, l in re.findall(r'<rect class="glyph cell" x="([0-9.]+)" y="([0-9.]+)" width="[0-9.]+" height="[0-9.]+" rx="[0-9.]+" fill="[^"]+" data-code="([A-Z0-9_]+)" data-lit="([01])"', svg)]


def boxes_of(svg):
    out = []
    for m in re.finditer(r'<text x="([0-9.]+)" y="([0-9.]+)" font-size="([0-9.]+)" text-anchor="(\w+)"[^>]*>(.*?)</text>', svg):
        sz = float(m.group(3)); t = re.sub(r"<[^>]+>", "", m.group(5))
        out.append(K.text_box(float(m.group(1)), float(m.group(2)), sz, K.tw(t, sz), m.group(4)) + (t,))
    return out


class Pair(unittest.TestCase):
    CASES = (("eu", eu_pair, EU), ("wb", wb_pair, WB))
    STYLES = (dict(cell=20, gap=6), dict(cell=24, gap=8))

    def all(self):
        for name, mk, vals in self.CASES:
            for w in (520, 1140):
                for sz in (12, 14):
                    for st in self.STYLES: yield name, mk, vals, w, sz, st, draw_pair(mk(), width=w, size=sz, **st)

    def test_two_grids_in_one_row_each_with_the_cells_above_its_member_lit(self):
        for name, mk, vals, w, sz, st, (svg, W_, H) in self.all():
            la, lb = mk()[3]
            cells = cells_at(svg)
            self.assertEqual(len(cells), 2 * len(vals), (name, w, sz))
            a, b = cells[:len(vals)], cells[len(vals):]                       # the left grid is drawn first
            self.assertEqual(sorted(c for c, *_ in a), sorted(vals)); self.assertEqual(sorted(c for c, *_ in b), sorted(vals))
            self.assertEqual({c for c, l, *_ in a if l}, la, (name, w, sz)); self.assertEqual({c for c, l, *_ in b if l}, lb, (name, w, sz))
            self.assertEqual(min(y for *_, y in a), min(y for *_, y in b))    # one row: both start at one height
            self.assertLess(max(x for _, _, x, _ in a) + st["cell"], min(x for _, _, x, _ in b))   # the left grid wholly left of the right
            self.assertLessEqual(max(x for _, _, x, _ in b) + st["cell"], W_)

    def test_each_grid_prints_its_own_count_line_as_ledger_entries(self):
        for name, mk, vals, w, sz, st, (svg, _, _) in self.all():
            la, lb = mk()[3]
            self.assertEqual(check_svg(svg), [], (name, w, sz))
            for tag, lit in (("a", la), ("b", lb)):
                self.assertRegex(svg, rf'<tspan data-src="fact:n_{tag}">{len(lit)}</tspan>')
            self.assertEqual(len(re.findall(r'data-src="fact:all"', svg)), 2)   # "of n" in each count line
            self.assertEqual(len(re.findall(r'class="key glyph cell', svg)), 4)  # each grid's key: a lit and a grey cell

    def test_every_text_is_inside_and_none_overlaps_another(self):
        for name, mk, vals, w, sz, st, (svg, W_, H) in self.all():
            boxes = boxes_of(svg)
            for i, a in enumerate(boxes):
                self.assertTrue(a[0] >= -0.5 and a[1] >= -0.5 and a[2] <= W_ + 0.5 and a[3] <= H + 0.5, (name, w, sz, a[4]))
                for b in boxes[i + 1:]:
                    self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (name, w, sz, a[4], b[4]))
            # each grid's texts stand in its own half: none crosses the picture's middle
            half = W_ / 2
            for a in boxes:
                if a[4] not in ("As published",): self.assertTrue(a[2] <= half + 0.5 or a[0] >= half - 0.5, (name, w, sz, a[4]))

    def test_the_gap_knob_moves_the_right_grid_and_a_single_grid_is_as_before(self):
        near = cells_at(draw_pair(eu_pair(), width=1140, cell=20, gap=6, pair_gap=0)[0])
        far = cells_at(draw_pair(eu_pair(), width=1140, cell=20, gap=6, pair_gap=96)[0])
        n = len(EU)
        self.assertLess(min(x for _, _, x, _ in far[n:]), min(x for _, _, x, _ in near[n:]) + 48.1)
        self.assertEqual(min(x for _, _, x, _ in far[n:]), 1140 - (1140 - 96) / 2 + 8)   # the right grid's board ends at the picture's edge
        self.assertEqual(len(cells_at(draw(eu())[0])), len(EU))   # the single grid still draws on its own

    def test_a_half_board_holds_as_many_glyphs_in_a_row_as_it_takes(self):
        cells = cells_at(draw_pair(eu_pair(), width=520, cell=24, gap=8)[0])[:len(EU)]
        per_row = len({x for _, _, x, _ in cells})
        self.assertEqual(per_row, int((((520 - 16) / 2) - 16 + 8) // 32))
        self.assertLess(per_row, 9)   # the knob's default of nine would not fit


class PairRules(unittest.TestCase):
    def refuse(self, want, edit=None, mk=eu_pair, **style):
        rows, data, names, _ = mk()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            unit_grid.draw({"data": data, "style": {"unit_grid": {"cell": 20, "gap": 6, **style}}})

    def test_the_pair_itself(self):
        self.refuse("pair is a list of two grids", lambda d, r: d.__setitem__("pair", d["pair"][:1]))
        self.refuse("pair is a list of two grids", lambda d, r: d.__setitem__("pair", d["pair"] + [d["pair"][0]]))
        self.refuse("belong in a grid", lambda d, r: d.__setitem__("key", {"lit": W("x")}))
        self.refuse("a pair; one level only", lambda d, r: d["pair"][1].__setitem__("pair", [d["pair"][0], d["pair"][0]]))
        self.refuse("holds an omit or a footnote", lambda d, r: d["pair"][0].__setitem__("footnote", W("x")))
        self.refuse("has no count", lambda d, r: d["pair"][1].pop("count"))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("as of 2025")))
        self.refuse("off its range", pair_gap=200)

    def test_each_grid_refuses_by_the_single_grids_own_rules(self):
        self.refuse(r"printed count 14 \(fact:n_a\) is not the number of lit cells the values give \(13\)",
                    lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:n_a"), {"src": "fact:n_a", "text": "14"}))
        self.refuse(r"member AT's flag False is not the rule over its cell", lambda d, r: d["pair"][1]["members"][0].__setitem__("flag", False))
        self.refuse("fewer than 8 members", lambda d, r: d["pair"][0].__setitem__("members", d["pair"][0]["members"][:7]))
        self.refuse("printed total", lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:all"), {"src": "fact:all", "text": "28"}))
        self.refuse("none of", lambda d, r: d["pair"][0].__setitem__("rule", {"op": "about"}))
        self.refuse("mode", lambda d, r: d["pair"][1].__setitem__("mode", "dots"))

    def test_the_two_do_not_fit_the_width(self):
        rows, data, names, _ = eu_pair(); K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, r"a half board of 142 px holds 2 glyphs of 40 px in a row; a pair needs 3 at least"):
            unit_grid.draw({"data": data, "style": {"unit_grid": {"width": 300, "cell": 40, "gap": 16}}})
        # a key longer than its half board leaves it
        self.refuse(r"key lit leaves its grid's half board \(252 px\)",
                    lambda d, r: d["pair"][0]["key"].__setitem__("lit", W("above a member whose name runs on")), width=520)
        self.refuse("title takes 3 lines at this size", lambda d, r: d["pair"][0].__setitem__("title", W("A heading that runs on and on and on and on and on and on")), width=520)


if __name__ == "__main__":
    unittest.main()
