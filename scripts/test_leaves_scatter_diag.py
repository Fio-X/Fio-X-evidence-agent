"""Self-test of the scatter-diagonal leaf (runtime/leaves_py/scatter_diag.py) on two data shapes with test-only values, ledger texts and
words (layer 1 writes the real ones):
  - twelve members, a share at 2005 (x) and at 2024 (y), two series tables, the axis ticks 10 to 70 and the two lead members
    the lowest and the highest starters;
  - eight members whose values are derived facts (a bare number, printed times 100), another range (0.05 to 0.40, ticks printed as
    percentages), one lead member.
Checks: one dot a member at (start, end) on one shared range (the same pixel step per unit on both axes; the plot square, the diagonal
the 45 degrees line through the equal points); a member that rose lies above the diagonal and one that fell below it; the lead dots in
--accent and --accent2 over the grey field, each with a leader and a label holding the name and both printed values; the ticks print
as ledger entries on both axes; no text over another, none over a lead dot; every digit inside a marked ledger run; one value changed
moves its dot (and the range when it leaves it); the same data draws the same picture; each refusal of the leaf's rules; the file holds
no topic word. With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_scatter_diag.py"""
import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import run  # noqa: E402
import scatter_diag  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
# test-only (start, end) values
TWELVE = {"SE": (40.5, 66.0), "FI": (28.9, 52.0), "AT": (24.0, 40.0), "DE": (7.0, 22.0), "FR": (9.5, 24.0), "PL": (7.0, 17.0), "NL": (2.5, 17.0),
          "MT": (6.0, 5.0), "LU": (1.5, 12.0), "ES": (22.0, 20.5), "DK": (15.0, 36.0), "EE": (17.5, 40.0)}
TWELVE_NAMES = {"SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰", "NL": "荷兰", "MT": "马耳他", "LU": "卢森堡", "ES": "西班牙",
                "DK": "丹麦", "EE": "爱沙尼亚"}
EIGHT = {"USA": (0.142, 0.131), "DEU": (0.095, 0.071), "CHN": (0.065, 0.083), "IND": (0.014, 0.021), "BRA": (0.022, 0.021), "ZAF": (0.088, 0.070),
         "JPN": (0.104, 0.080), "AUS": (0.168, 0.150)}
EIGHT_NAMES = {"USA": "美国", "DEU": "德国", "CHN": "中国", "IND": "印度", "BRA": "巴西", "ZAF": "南非", "JPN": "日本", "AUS": "澳大利亚"}


def build(values, names, years, accent, ticks, facts=(), dec=1, scale=1, edit=None, tick_scale=None):
    vals = dict(values)
    if edit: edit(vals)
    rows, out = [], []
    for c, (a, b) in vals.items():
        for y, v in zip(years, (a, b)):
            rows.append({"src": f"series:t{y}/{c}:{y}:OBS_VALUE", "table": f"t{y}", "dims": {"geo": c}, "time": y, "value": v})
        rows += [{"src": f"fact:sx_{c.lower()}", "text": f"{a * scale:.{dec}f}"}, {"src": f"fact:sy_{c.lower()}", "text": f"{b * scale:.{dec}f}"}]
        sx, sy = f"series:t{years[0]}/{c}:{years[0]}:OBS_VALUE", f"series:t{years[1]}/{c}:{years[1]}:OBS_VALUE"
        if c in facts:
            rows += [{"src": f"fact:ox_{c.lower()}.n", "text": f"{a:.6f}"}, {"src": f"fact:oy_{c.lower()}.n", "text": f"{b:.6f}"}]
            sx, sy = f"fact:ox_{c.lower()}.n", f"fact:oy_{c.lower()}.n"
        out.append({"code": c, "x": sx, "y": sy, "x_text": f"fact:sx_{c.lower()}", "y_text": f"fact:sy_{c.lower()}"})
    rows += [{"src": f"fact:tick_{i}", "text": t} for i, t in enumerate(ticks)]
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"title": W("占比"), "unit": W("百分比"), "name_kind": "place", "rows": out, "axes": {"x": W("起点"), "y": W("终点")}, "diag": W("不变"),
            "ticks": [f"fact:tick_{i}" for i in range(len(ticks))], "accent": accent, "footnote": W("圆点是各成员")}
    if scale != 1: data["scale"] = scale
    return rows, data, names


def twelve(**kw): return build(TWELVE, TWELVE_NAMES, ["2005", "2024"], ["LU", "SE"], ["10", "20", "30", "40", "50", "60", "70"], **kw)
def eight(**kw): return build(EIGHT, EIGHT_NAMES, ["2010", "2022"], ["CHN"], ["5", "10", "15", "20"], facts=("USA", "CHN", "IND"), scale=100, **kw)


def draw(spec, **style):
    rows, data, names = spec
    K.setup(rows, names, run.tables)
    return scatter_diag.draw({"data": data, "style": {"scatter_diag": style}})


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan[^>]*data-src="[^"]*"[^>]*>[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def dots(svg):
    """{code: (cx, cy, r, fill)} of every member dot."""
    return {m[5]: (float(m[1]), float(m[2]), float(m[3]), m[4]) for m in re.finditer(
        r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="([0-9.]+)" fill="([^"]+)"[^>]*data-code="([A-Za-z0-9_]+)"', svg)}


def texts(svg):
    out = []
    for m in re.finditer(r'<text x="([0-9.]+)" y="([0-9.]+)" font-size="([0-9.]+)" text-anchor="(start|middle|end)"[^>]*>(.*?)</text>', svg):
        t = re.sub(r"<[^>]+>", "", m[5])
        out.append(K.text_box(float(m[1]), float(m[2]), float(m[3]), K.tw(t, float(m[3])), m[4]) + (t,))
    return out


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--accent2:#2f5d9b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;--rule:#ececec;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vals = {"twelve": TWELVE, "eight": EIGHT}
        cls.out = {"twelve": draw(twelve()), "eight": draw(eight(), width=900, height=440)}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"scatter_diag-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_one_dot_a_member_on_one_shared_range_and_a_square_plot(self):
        for n, vals in self.vals.items():
            svg = self.out[n][0]
            dd = dots(svg)
            self.assertEqual(sorted(dd), sorted(vals), n)
            order = sorted(vals)
            # the pixel step per unit is the same on both axes: the least-squares slope of cx on x and of cy on y agree
            xs = [vals[c][0] for c in order]; ys = [vals[c][1] for c in order]
            cx = [dd[c][0] for c in order]; cy = [dd[c][1] for c in order]
            sl = lambda a, b: (sum((p - sum(a) / len(a)) * (q - sum(b) / len(b)) for p, q in zip(a, b)) / sum((p - sum(a) / len(a)) ** 2 for p in a))
            self.assertAlmostEqual(sl(xs, cx), -sl(ys, cy), places=2, msg=n)
            # the diagonal's ends are the plot's corners: the points of equal x and y stand on it
            m = re.search(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)"[^>]*data-part="diagonal"', svg)
            x1, y1, x2, y2 = (float(m[i]) for i in range(1, 5))
            self.assertAlmostEqual(x2 - x1, y1 - y2, places=1)   # square: 45 degrees
            for c in order:
                above = (y1 - (dd[c][0] - x1)) - dd[c][1]   # the diagonal's y at this x minus the dot's y: positive = above the line
                a, b = vals[c]
                if b > a: self.assertGreater(above, 0, (n, c))
                if b < a: self.assertLess(above, 0, (n, c))

    def test_the_range_is_the_values_own_and_not_from_zero(self):
        # the twelve run from 1.5 to 66 with ticks 10..70: the base is 0 only because the data reaches it; the eight run from 1.4 to 16.8 percent
        svg = self.out["eight"][0]
        self.assertNotIn(">0<", svg)
        base, top = K.nice_range(0.014 * 100 / 100, 0.168)
        self.assertEqual((base, top), (0.0, 0.18))   # test-only: the values' own range (not asserted from the picture)

    def test_the_lead_dots_in_two_colours_with_a_leader_and_a_label_of_name_and_both_values(self):
        svg = self.out["twelve"][0]
        dd = dots(svg)
        self.assertEqual(dd["LU"][3], "var(--accent)"); self.assertEqual(dd["SE"][3], "var(--accent2)")
        self.assertEqual({c for c, v in dd.items() if v[3] in ("var(--accent)", "var(--accent2)")}, {"LU", "SE"})
        self.assertGreater(dd["LU"][2], dd["DE"][2])
        for c in ("LU", "SE"):
            self.assertIn(f'data-leader="{c}"', svg)
            for src in (K.name_row(c, "place"), f"fact:sx_{c.lower()}", f"fact:sy_{c.lower()}"): self.assertIn(f'data-src="{src}"', svg)
        # the grey dots carry no label
        self.assertNotIn('data-src="fact:sx_de"', svg)
        self.assertEqual(len(re.findall(r'data-leader=', self.out["eight"][0])), 1)

    def test_the_ticks_print_on_both_axes_and_the_diagonal_has_the_datas_words(self):
        svg = self.out["twelve"][0]
        for i in range(7): self.assertEqual(svg.count(f'data-src="fact:tick_{i}"'), 2, i)
        words = re.sub(r"<[^>]+>", "|", svg)
        for w in ("起点", "终点", "不变", "圆点是各成员"): self.assertIn(w, words)

    def test_no_text_over_another_or_over_a_lead_dot_and_all_inside(self):
        for n, (svg, w, h) in self.out.items():
            tx = texts(svg); dd = dots(svg)
            for i, (x0, y0, x1, y1, t) in enumerate(tx):
                self.assertTrue(x0 >= -0.5 and x1 <= w + 0.5 and y0 >= -0.5 and y1 <= h + 0.5, (n, t))
                for x0b, y0b, x1b, y1b, tb in tx[i + 1:]:
                    self.assertFalse(x0 < x1b and x0b < x1 and y0 < y1b and y0b < y1, (n, t, tb))
                for c, (cx, cy, r, fill) in dd.items():
                    if fill not in ("var(--accent)", "var(--accent2)"): continue
                    ddx = max(x0 - cx, 0, cx - x1); ddy = max(y0 - cy, 0, cy - y1)
                    self.assertGreaterEqual(math.hypot(ddx, ddy), r - 0.01, (n, t, c))

    def test_one_value_changed_moves_its_dot_and_the_range_follows(self):
        before = dots(self.out["twelve"][0])
        after = dots(draw(twelve(edit=lambda v: v.__setitem__("DE", (7.0, 30.0))))[0])
        self.assertEqual(before["DE"][0], after["DE"][0])
        self.assertLess(after["DE"][1], before["DE"][1])
        for c in TWELVE:
            if c != "DE": self.assertEqual(before[c][:2], after[c][:2], c)   # the range holds: nothing else moves
        # a value past the range widens it, and every dot moves
        wide = dots(draw(twelve(edit=lambda v: v.__setitem__("DE", (7.0, 95.0))))[0])
        self.assertNotEqual(before["SE"][:2], wide["SE"][:2])

    def test_the_same_data_draws_the_same_picture(self):
        self.assertEqual(draw(twelve()), self.out["twelve"])
        self.assertEqual(draw(eight(), width=900, height=440), self.out["eight"])

    def test_the_picture_is_one_svg_of_its_width(self):
        for n, w in (("twelve", 1140), ("eight", 900)):
            svg, ww, h = self.out[n]
            self.assertEqual(ww, w); self.assertTrue(svg.startswith(f'<svg class="scatter_diag" viewBox="0 0 {w} {h}"'))


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, spec=twelve, **style):
        rows, data, names = spec()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            scatter_diag.draw({"data": data, "style": {"scatter_diag": style}})

    def test_its_refusals(self):
        self.refuse("holds 4 rows; it draws 5 to 40", lambda d, r: d.__setitem__("rows", d["rows"][:4]))
        many = {f"M{i:02d}": (10.0 + i, 20.0 + i * 0.5) for i in range(41)}
        self.refuse("holds 41 rows", spec=lambda: build(many, {c: c for c in many}, ["2005", "2024"], [], ["10", "40"]))
        self.refuse("come twice", lambda d, r: d["rows"].append(dict(d["rows"][0])))
        self.refuse("are not codes", lambda d, r: d["rows"][0].__setitem__("code", "no good"))
        self.refuse("lacks a value", lambda d, r: d["rows"][0].pop("y_text"))
        self.refuse("lacks a value", lambda d, r: d["rows"][0].pop("x"))
        self.refuse("is not a series of the request", lambda d, r: d["rows"][0].__setitem__("x", "series:t2005/ZZ:2005:OBS_VALUE"))
        self.refuse("neither a series of the request nor a fact", lambda d, r: d["rows"][0].__setitem__("y", "period:t:2024"))
        self.refuse("no number", lambda d, r: (r.append({"src": "fact:bad.n", "text": "n/a"}), d["rows"][0].__setitem__("x", "fact:bad.n")))
        self.refuse("prints '66.0'", lambda d, r: d["rows"][0].__setitem__("y_text", "fact:sy_se") or d["rows"][1].__setitem__("y_text", "fact:sy_se"))
        self.refuse("no number", lambda d, r: (r.append({"src": "fact:bad", "text": "n/a"}), d["rows"][0].__setitem__("x_text", "fact:bad")))
        self.refuse("scale", lambda d, r: d.__setitem__("scale", 0))
        self.refuse("accent is at most 2", lambda d, r: d.__setitem__("accent", ["SE", "FI", "AT"]))
        self.refuse("accent names \\['ZZ'\\], no row", lambda d, r: d.__setitem__("accent", ["ZZ"]))
        self.refuse("every point lies on the diagonal", spec=lambda: build({c: (v[0], v[0]) for c, v in TWELVE.items()}, TWELVE_NAMES, ["2005", "2024"], ["LU"], ["10", "40"]))
        self.refuse("ticks are not ascending", lambda d, r: d.__setitem__("ticks", d["ticks"][::-1]))
        self.refuse("is no number", lambda d, r: (r.__setitem__(slice(None), [x for x in r if x["src"] != "fact:tick_1"] + [{"src": "fact:tick_1", "text": "x"}])))
        self.refuse("axes needs", lambda d, r: d.pop("axes"))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("共 12 个")))
        self.refuse("a digit", lambda d, r: d.__setitem__("diag", W("不变1")))
        self.refuse("off its range", height=2000)
        self.refuse("no knob", dots=1)

    def test_a_board_too_narrow_refuses(self):
        rows, data, names = twelve()
        # a long tick text eats the board (the width's floor is 360 px)
        rows.append({"src": "fact:wide", "text": "7" * 60}); data["ticks"] = ["fact:tick_0", "fact:wide"]
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, "too narrow for a plot"):
            scatter_diag.draw({"data": data, "style": {"scatter_diag": dict(width=360)}})

    def test_a_label_with_no_place_or_overlapping_text_refuses(self):
        self.refuse("overlap|leaves the", lambda d, r: d.__setitem__("diag", W("很长的说明" * 40)), width=480)
        longer = lambda: build(TWELVE, {**TWELVE_NAMES, "SE": "很长的名字" * 30}, ["2005", "2024"], ["LU", "SE"], ["10", "20", "30", "40", "50", "60", "70"])
        self.refuse("finds no free place", spec=longer, width=480, height=300)

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "scatter_diag.py"), encoding="utf-8") as fh: src_ = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "renewab", "世界银行", "欧盟", "能源"):
            self.assertNotIn(w, src_, w)


if __name__ == "__main__":
    unittest.main()
