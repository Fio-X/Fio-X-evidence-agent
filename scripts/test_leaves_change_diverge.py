"""Self-test of the change-diverge leaf (runtime/leaves_py/change_diverge.py) on two data shapes with test-only values, ledger texts and
words (layer 1 writes the real ones):
  - nine members whose relative change (a percent, derived facts with a bare number) falls and rises, two named, ticks every ten points;
  - twenty-six members whose changes are series cells (shares, printed times 100) packed in a narrow band, one named: the dots must be
    separated, the counts leaning to one side.
Checks: one dot a member, a faller left of the solid zero rule and a riser right of it, the pixel step per unit one scale; the two
counts printed beside the rule's top as the data gives them (the leaf counts the dots itself); no two dots overlap, however close
their values; the named dots in --accent and --accent2 over the grey field, each on a leader to a label of name and printed value; the
ticks print as ledger entries; no text over another; every digit inside a marked ledger run; one value changed moves its dot, and a
changed side makes the old count refuse until the count is given again; the same data draws the same picture; each refusal of the
leaf's rules; the file holds no topic word. With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_change_diverge.py"""
import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import change_diverge  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
NINE = {"CHN": 21.0, "USA": -14.3, "DEU": -22.0, "FRA": -9.8, "IND": 31.0, "BRA": -2.1, "ZAF": -4.4, "JPN": -18.2, "AUS": 7.5}
NINE_NAMES = {"CHN": "中国", "USA": "美国", "DEU": "德国", "FRA": "法国", "IND": "印度", "BRA": "巴西", "ZAF": "南非", "JPN": "日本", "AUS": "澳大利亚"}
# twenty-six members, changes of a share (printed times 100): eighteen within +-0.00027 of zero, eight far out either way
BAND = {f"M{i:02d}": (round(((i * 7) % 18 - 9) * 0.00003, 6) if i < 18 else (0.01 if i % 2 else -0.01) - 0.0004 * i) for i in range(26)}
BAND_NAMES = {c: f"成员{c[1:]}" for c in BAND}


def counts(vals): return sum(1 for v in vals.values() if v > 0), sum(1 for v in vals.values() if v < 0)


def build(values, names, accent, ticks, series_table=None, dec=1, scale=1, edit=None, n_up=None, n_down=None):
    vals = dict(values)
    if edit: edit(vals)
    up, down = counts(vals)
    rows, out = [], []
    for c, v in vals.items():
        rows.append({"src": f"fact:ct_{c.lower()}", "text": f"{v * scale:.{dec}f}"})
        if series_table:
            rows.append({"src": f"series:{series_table}/{c}:2024:OBS_VALUE", "table": series_table, "dims": {"geo": c}, "time": "2024", "value": v})
            src = f"series:{series_table}/{c}:2024:OBS_VALUE"
        else:
            rows.append({"src": f"fact:cv_{c.lower()}.n", "text": f"{v:.6f}"}); src = f"fact:cv_{c.lower()}.n"
        out.append({"code": c, "value": src, "text": f"fact:ct_{c.lower()}"})
    rows += [{"src": "fact:n_up", "text": str(up if n_up is None else n_up)}, {"src": "fact:n_down", "text": str(down if n_down is None else n_down)}]
    rows += [{"src": f"fact:tick_{i}", "text": t} for i, t in enumerate(ticks)]
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"title": W("相对变化"), "unit": W("百分点"), "name_kind": "place", "rows": out, "n_up": "fact:n_up", "n_down": "fact:n_down",
            "up_label": W("个上升"), "down_label": W("个下降"), "ticks": [f"fact:tick_{i}" for i in range(len(ticks))], "accent": accent, "footnote": W("每个圆点是一个成员")}
    if scale != 1: data["scale"] = scale
    return rows, data, names


def nine(**kw): return build(NINE, NINE_NAMES, ["CHN", "USA"], ["-20", "-10", "0", "10", "20", "30"], **kw)
def band(**kw): return build(BAND, BAND_NAMES, ["M20"], ["-1", "0", "1"], series_table="t", scale=100, dec=3, **kw)


def draw(spec, **style):
    rows, data, names = spec
    K.setup(rows, names, run.tables)
    return change_diverge.draw({"data": data, "style": {"change_diverge": style}})


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan[^>]*data-src="[^"]*"[^>]*>[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def dots(svg):
    return {m[5]: (float(m[1]), float(m[2]), float(m[3]), m[4]) for m in re.finditer(
        r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="([0-9.]+)" fill="([^"]+)"[^>]*data-code="([A-Za-z0-9_]+)"', svg)}


def zero_x(svg): return float(re.search(r'<line x1="([0-9.]+)"[^>]*data-part="zero"', svg)[1])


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
        cls.vals = {"nine": NINE, "band": BAND}
        cls.out = {"nine": draw(nine()), "band": draw(band(), width=900)}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"change_diverge-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_fallers_left_of_the_zero_rule_risers_right_and_one_scale(self):
        for n, vals in self.vals.items():
            svg = self.out[n][0]
            dd = dots(svg); zx = zero_x(svg)
            self.assertEqual(sorted(dd), sorted(vals), n)
            for c, v in vals.items():
                if v > 0: self.assertGreater(dd[c][0], zx, (n, c))
                if v < 0: self.assertLess(dd[c][0], zx, (n, c))
                if v == 0: self.assertAlmostEqual(dd[c][0], zx, places=1)
            order = sorted(vals, key=lambda c: (vals[c], c))
            xs = [dd[c][0] for c in order]
            self.assertEqual(xs, sorted(xs), n)                       # the order of the values is the order across
            lo, hi = order[0], order[-1]
            step = (dd[hi][0] - dd[lo][0]) / (vals[hi] - vals[lo])
            for c in order: self.assertAlmostEqual(dd[c][0], dd[lo][0] + step * (vals[c] - vals[lo]), delta=0.1, msg=(n, c))   # one pixel step per unit

    def test_the_counts_stand_beside_the_zero_rule_as_the_data_gives_them(self):
        for n, vals in self.vals.items():
            svg = self.out[n][0]; zx = zero_x(svg)
            up, down = counts(vals)
            tx = {t: (x0, y0, x1) for x0, y0, x1, _, t in texts(svg)}
            self.assertEqual(str(down), next(t for t in tx if t == str(down) and tx[t][2] <= zx))
            self.assertIn('data-src="fact:n_up"', svg); self.assertIn('data-src="fact:n_down"', svg)
            self.assertTrue(any(t == str(up) and tx[t][0] >= zx for t in tx), n)
            words = re.sub(r"<[^>]+>", "|", svg)
            for w in ("个上升", "个下降", "每个圆点是一个成员"): self.assertIn(w, words)

    def test_no_two_dots_overlap_however_close_their_values(self):
        for n, (svg, w, h) in self.out.items():
            dd = list(dots(svg).items())
            for i, (c, (cx, cy, r, _)) in enumerate(dd):
                for d, (cx2, cy2, r2, _) in dd[i + 1:]:
                    self.assertGreaterEqual(math.hypot(cx - cx2, cy - cy2), r + r2 - 1e-6, (n, c, d))
        # the packed shape really stacks: its dots stand at more than one height
        self.assertGreater(len({round(v[1], 1) for v in dots(self.out["band"][0]).values()}), 3)

    def test_the_named_dots_in_two_colours_on_leaders_with_name_and_value(self):
        svg = self.out["nine"][0]
        dd = dots(svg)
        self.assertEqual((dd["CHN"][3], dd["USA"][3]), ("var(--accent)", "var(--accent2)"))
        self.assertEqual({c for c, v in dd.items() if v[3] != "var(--t-sec)"}, {"CHN", "USA"})
        for c in ("CHN", "USA"):
            self.assertIn(f'data-leader="{c}"', svg)
            self.assertIn(f'data-src="{K.name_row(c, "place")}"', svg); self.assertIn(f'data-src="fact:ct_{c.lower()}"', svg)
        self.assertNotIn('data-src="fact:ct_deu"', svg)
        self.assertEqual(len(re.findall("data-leader=", self.out["band"][0])), 1)

    def test_the_ticks_print_as_ledger_entries(self):
        svg = self.out["nine"][0]
        for i in range(6): self.assertEqual(svg.count(f'data-src="fact:tick_{i}"'), 1, i)

    def test_no_text_over_another_and_all_inside(self):
        for n, (svg, w, h) in self.out.items():
            tx = texts(svg)
            for i, (x0, y0, x1, y1, t) in enumerate(tx):
                self.assertTrue(x0 >= -0.5 and x1 <= w + 0.5 and y0 >= -0.5 and y1 <= h + 0.5, (n, t))
                for x0b, y0b, x1b, y1b, tb in tx[i + 1:]:
                    self.assertFalse(x0 < x1b and x0b < x1 and y0 < y1b and y0b < y1, (n, t, tb))

    def test_one_value_changed_moves_its_dot_and_a_changed_side_needs_its_count_again(self):
        before = dots(self.out["nine"][0])
        # IND 31 -> 12: still a riser, moves left on the same scale
        after = dots(draw(nine(edit=lambda v: v.__setitem__("IND", 12.0)))[0])
        self.assertLess(after["IND"][0], before["IND"][0])
        # AUS 7.5 -> -7.5: now a faller; the old counts refuse, the given counts draw it left of the rule
        rows, data, names = nine(edit=lambda v: v.__setitem__("AUS", -7.5), n_up=counts(NINE)[0], n_down=counts(NINE)[1])
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, "the up count prints 3.*the dots above/below zero number 2"):
            change_diverge.draw({"data": data, "style": {}})
        svg = draw(nine(edit=lambda v: v.__setitem__("AUS", -7.5)))[0]
        self.assertLess(dots(svg)["AUS"][0], zero_x(svg))
        self.assertGreater(dots(self.out["nine"][0])["AUS"][0], zero_x(self.out["nine"][0]))

    def test_the_same_data_draws_the_same_picture(self):
        self.assertEqual(draw(nine()), self.out["nine"])
        self.assertEqual(draw(band(), width=900), self.out["band"])

    def test_labels_off_draws_no_leader(self):
        svg = draw(nine(), labels="off")[0]
        self.assertNotIn("data-leader", svg)
        self.assertEqual(dots(svg)["CHN"][3], "var(--accent)")


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, spec=nine, **style):
        rows, data, names = spec()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            change_diverge.draw({"data": data, "style": {"change_diverge": style}})

    def test_its_refusals(self):
        self.refuse("fewer than 4 rows", lambda d, r: d.__setitem__("rows", d["rows"][:3]))
        self.refuse("come twice", lambda d, r: d["rows"].append(dict(d["rows"][0])))
        self.refuse("are not codes", lambda d, r: d["rows"][0].__setitem__("code", "no good"))
        self.refuse("lacks a value", lambda d, r: d["rows"][0].pop("text"))
        self.refuse("lacks a value", lambda d, r: d["rows"][0].pop("value"))
        self.refuse("is not a series of the request", lambda d, r: d["rows"][0].__setitem__("value", "series:t/ZZ:2024:OBS_VALUE"))
        self.refuse("neither a series of the request nor a fact", lambda d, r: d["rows"][0].__setitem__("value", "period:t:2024"))
        self.refuse("no number", lambda d, r: (r.append({"src": "fact:bad.n", "text": "n/a"}), d["rows"][0].__setitem__("value", "fact:bad.n")))
        self.refuse("prints '-14.3'", lambda d, r: d["rows"][0].__setitem__("text", "fact:ct_usa"))
        self.refuse("no number", lambda d, r: (r.append({"src": "fact:bad", "text": "n/a"}), d["rows"][0].__setitem__("text", "fact:bad")))
        self.refuse("scale", lambda d, r: d.__setitem__("scale", -1))
        self.refuse("the up count prints 4.*the dots above/below zero number 3", spec=lambda: nine(n_up=4))
        self.refuse("the down count prints 5.*the dots above/below zero number 6", spec=lambda: nine(n_down=5))
        self.refuse("n_up .* is missing", lambda d, r: d.pop("n_up"))
        self.refuse("is no whole number", lambda d, r: r.append({"src": "fact:n_up", "text": "2.5"}) or r.__setitem__(slice(None), [x for x in r if not (x["src"] == "fact:n_up" and x["text"] != "2.5")]))
        # all members on one side with a count entry that says otherwise
        allup = {c: abs(v) + 1 for c, v in NINE.items()}
        self.refuse("the down count prints 7", spec=lambda: build(allup, NINE_NAMES, ["CHN"], ["0", "10"], n_up=9, n_down=7))
        self.refuse("accent is at most 2", lambda d, r: d.__setitem__("accent", ["CHN", "USA", "DEU"]))
        self.refuse("accent names \\['ZZ'\\], no row", lambda d, r: d.__setitem__("accent", ["ZZ"]))
        self.refuse("ticks are not ascending", lambda d, r: d.__setitem__("ticks", d["ticks"][::-1]))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("共 9 个")))
        self.refuse("a digit", lambda d, r: d.__setitem__("up_label", W("上升3")))
        self.refuse("off its range", row=2)
        self.refuse("no knob", dots=1)
        self.refuse("not one of", labels="maybe")

    def test_a_text_that_leaves_the_picture_or_overlaps_refuses(self):
        self.refuse("overlap|leaves the", lambda d, r: d.__setitem__("up_label", W("很长的说明" * 40)), width=480)
        # two labels over one column that cannot take another row
        same = dict(NINE); same["USA"] = same["CHN"]
        rows, data, names = build(same, NINE_NAMES, ["CHN", "USA"], ["0", "10"], edit=None)
        K.setup(rows, names, run.tables)
        svg = change_diverge.draw({"data": data, "style": {"change_diverge": {}}})[0]   # both fit: one above, one under, or two tiers
        self.assertEqual(len(re.findall("data-leader=", svg)), 2)

    def test_a_board_too_narrow_refuses(self):
        self.refuse("too narrow for the axis", width=320)

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "change_diverge.py"), encoding="utf-8") as fh: src_ = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "renewab", "世界银行", "欧盟", "能源"):
            self.assertNotIn(w, src_, w)


if __name__ == "__main__":
    unittest.main()
