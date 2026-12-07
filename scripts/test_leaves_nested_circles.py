"""Self-test of the nested-circles leaf (runtime/leaves_py/nested_circles.py) on two data shapes with test-only values, ledger texts and
words (layer 1 writes the real ones):
  - doses against population: six regions, the people (millions) and the doses given (millions), some regions with more doses than
    people (the doses' circle outside) and some with fewer (the people's circle outside), the shot shown on one picture;
  - applicants against population: five members of other sizes and another unit (thousands), every applicant count far under its
    population, the applicants' values given as derived facts (a fact's bare number) in two of the five.
Checks: every circle's area over the largest's is its value over the largest value (the radius scales with the square root, one scale for
the whole picture); the larger value of a member is the outer circle, the smaller the inner, member by member (a mixed picture); one
colour one measure, and the key names each colour once; no two members' circles meet and no text stands on another member's circle or
text; every digit inside a marked ledger run; one value changed changes its circle by the square root of the change (and the largest
value's change rescales every circle); the same data draws the same picture twice; each of the leaf's refusals; the file holds no
topic word. With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_nested_circles.py"""
import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import nested_circles  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
YEAR = "2023"
# test-only values: (people in millions, doses in millions); doses > people for BRA, IND, USA's neighbours; fewer elsewhere
DOSES = {"IND": (1400.0, 2200.0), "CHN": (1410.0, 3400.0), "USA": (330.0, 270.0), "BRA": (215.0, 330.0), "NGA": (220.0, 130.0), "JPN": (125.0, 280.0)}
DOSES_NAMES = {"IND": "印度", "CHN": "中国", "USA": "美国", "BRA": "巴西", "NGA": "尼日利亚", "JPN": "日本"}
# population (thousands, measure a) against applicants (thousands, measure b); every applicant count far under the population
APPL = {"ISL": (380.0, 24.0), "LUX": (650.0, 14.0), "MLT": (520.0, 12.0), "EST": (1330.0, 31.0), "CYP": (900.0, 12.8)}
APPL_NAMES = {"ISL": "冰岛", "LUX": "卢森堡", "MLT": "马耳他", "EST": "爱沙尼亚", "CYP": "塞浦路斯"}


def series(table, c, v):
    return {"src": f"series:{table}/{c}:{YEAR}:OBS_VALUE", "table": table, "dims": {"geo": c}, "time": YEAR, "value": v}


def src(table, c): return f"series:{table}/{c}:{YEAR}:OBS_VALUE"


def build(values, names, ta, tb, nm_a, nm_b, facts=(), dec=0, scale=1, edit=None, title="接种与人口", unit="百万", note="（累计）", foot="圆的面积与数值成正比"):
    """rows, data, names: a measure a at table ta (first of a pair), b at table tb; a member in `facts` has both values as derived facts."""
    vals = dict(values)
    if edit: edit(vals)
    rows, items = [], []
    for c, (a, b) in vals.items():
        rows += [series(ta, c, a), series(tb, c, b)]
        rows += [{"src": f"fact:na_{c.lower()}", "text": f"{a * scale:.{dec}f}"}, {"src": f"fact:nb_{c.lower()}", "text": f"{b * scale:.{dec}f}"}]
        if c in facts:
            rows += [{"src": f"fact:da_{c.lower()}.n", "text": f"{a:.4f}"}, {"src": f"fact:db_{c.lower()}.n", "text": f"{b:.4f}"}]
            ia, ib = f"fact:da_{c.lower()}.n", f"fact:db_{c.lower()}.n"
        else: ia, ib = src(ta, c), src(tb, c)
        items.append({"code": c, "a": ia, "b": ib, "a_text": f"fact:na_{c.lower()}", "b_text": f"fact:nb_{c.lower()}"})
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"title": W(title), "unit": W(unit), "name_kind": "place", "items": items,
            "measures": {"a": {"name": W(nm_a)}, "b": {"name": W(nm_b), "text": W(note)}}, "footnote": W(foot)}
    if scale != 1: data["scale"] = scale
    return rows, data, names


def doses(**kw): return build(DOSES, DOSES_NAMES, "pop", "dose", "人口", "接种剂次", **kw)
def appl(**kw):
    kw = {"title": "申请人数与人口", "unit": "千人", "note": "（年度）", "foot": "圆的面积与人数成正比", **kw}
    return build(APPL, APPL_NAMES, "pop", "app", "人口", "申请人数", facts=("ISL", "EST"), **kw)


def draw(spec, **style):
    rows, data, names = spec
    K.setup(rows, names, run.tables)
    return nested_circles.draw({"data": data, "style": {"nested_circles": style}})


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def circles(svg):
    """{code: {role: (measure, r, cx, cy, fill)}} of every member circle drawn."""
    out = {}
    for m in re.finditer(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="([0-9.]+)" fill="([^"]+)"[^>]*data-code="([^"]+)" data-measure="([ab])" data-role="(outer|inner)"', svg):
        cx, cy, r, fill, c, meas, role = m.groups()
        out.setdefault(c, {})[role] = (meas, float(r), float(cx), float(cy), fill)
    return out


def texts(svg):
    """[(x0, y0, x1, y1, text)] of every <text>, by the leaf's own box rule."""
    out = []
    for m in re.finditer(r'<text x="([0-9.]+)" y="([0-9.]+)" font-size="([0-9.]+)" text-anchor="(start|middle|end)"[^>]*>(.*?)</text>', svg):
        x, y, size, anchor, inner = float(m[1]), float(m[2]), float(m[3]), m[4], m[5]
        t = re.sub(r"<[^>]+>", "", inner)
        out.append(K.text_box(x, y, size, K.tw(t, size), anchor) + (t,))
    return out


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;--rule:#ececec;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vals = {"doses": DOSES, "appl": APPL}
        cls.out = {"doses": draw(doses()), "appl": draw(appl(), width=760, max_r=60)}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"nested_circles-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_the_area_is_the_value_on_one_scale(self):
        for n, vals in self.vals.items():
            ci = circles(self.out[n][0])
            self.assertEqual(sorted(ci), sorted(vals), n)
            v_max = max(max(p) for p in vals.values())
            r_max = max(r for d in ci.values() for _, r, *_ in d.values())
            self.assertAlmostEqual(r_max, nested_circles.prod.KNOBS["nested_circles"]["max_r"][0] if n == "doses" else 60, places=2)
            for c, (a, b) in vals.items():
                for role, (meas, r, *_rest) in ci[c].items():
                    v = a if meas == "a" else b
                    self.assertAlmostEqual((r / r_max) ** 2, v / v_max, places=4, msg=(n, c, role))

    def test_the_larger_value_is_the_outer_circle_member_by_member(self):
        ci = circles(self.out["doses"][0])
        outer = {c: ci[c]["outer"][0] for c in ci}
        for c, (a, b) in DOSES.items():
            self.assertEqual(outer[c], "a" if a > b else "b", c)
            self.assertEqual(ci[c]["inner"][0], "b" if a > b else "a", c)
            self.assertGreaterEqual(ci[c]["outer"][1], ci[c]["inner"][1], c)
            self.assertEqual(ci[c]["outer"][2:4], ci[c]["inner"][2:4], c)   # concentric
        self.assertEqual({"a", "b"}, set(outer.values()))   # one picture, both orders
        # the other shape: the applicants are always the inner circle, the population the outer
        self.assertEqual({d["outer"][0] for d in circles(self.out["appl"][0]).values()}, {"a"})

    def test_one_colour_one_measure_and_the_key_names_each_once(self):
        for n, (svg, _, _) in self.out.items():
            ci = circles(svg)
            fills = {}
            for d in ci.values():
                for meas, _, _, _, fill in d.values(): fills.setdefault(meas, set()).add(fill)
            self.assertEqual({m: len(s) for m, s in fills.items()}, {"a": 1, "b": 1}, n)
            self.assertNotEqual(fills["a"], fills["b"], n)
            self.assertEqual(len(re.findall(r'data-legend="a"', svg)), 1, n)
            self.assertEqual(len(re.findall(r'data-legend="b"', svg)), 1, n)
            # the key's swatches carry the colours of the circles
            self.assertIn(f'fill="{next(iter(fills["a"]))}" data-legend="a"', svg)
            self.assertIn(f'fill="{next(iter(fills["b"]))}" data-legend="b"', svg)
            for name in ("人口", "接种剂次" if n == "doses" else "申请人数"):
                self.assertEqual(svg.count(f">{name}<"), 1, (n, name))

    def test_no_two_members_meet_and_no_text_stands_on_another_member_or_text(self):
        for n, (svg, w, h) in self.out.items():
            ci = circles(svg)
            codes = sorted(ci)
            for i, c in enumerate(codes):
                _, r, cx, cy, _ = ci[c]["outer"]
                self.assertGreaterEqual(cx - r, 0, (n, c)); self.assertLessEqual(cx + r, w, (n, c)); self.assertGreaterEqual(cy - r, 0, (n, c))
                for d in codes[i + 1:]:
                    _, r2, cx2, cy2, _ = ci[d]["outer"]
                    self.assertGreaterEqual(math.hypot(cx - cx2, cy - cy2), r + r2, (n, c, d))
            tx = texts(svg)
            for i, (x0, y0, x1, y1, t) in enumerate(tx):
                self.assertTrue(x0 >= -0.5 and x1 <= w + 0.5 and y0 >= -0.5 and y1 <= h + 0.5, (n, t))
                for x0b, y0b, x1b, y1b, tb in tx[i + 1:]:
                    self.assertFalse(x0 < x1b and x0b < x1 and y0 < y1b and y0b < y1, (n, t, tb))
                for c in codes:
                    _, r, cx, cy, _ = ci[c]["outer"]
                    dx = max(x0 - cx, 0, cx - x1); dy = max(y0 - cy, 0, cy - y1)
                    self.assertGreaterEqual(math.hypot(dx, dy), r - 0.01, (n, t, c))

    def test_each_label_prints_the_name_and_both_numbers(self):
        for n, vals in self.vals.items():
            svg = self.out[n][0]
            for c in vals:
                for side in ("a", "b"): self.assertIn(f'data-src="fact:n{side}_{c.lower()}"', svg)
                self.assertIn(f'data-src="name:place:{c}"' if len(c) != 3 else f'data-src="{K.name_row(c, "place")}"', svg)

    def test_the_title_unit_and_notes_are_the_data_s_words_and_follow_them(self):
        # the node writes no page wording: the same members under other segments carry exactly the other words
        def words(svg): return re.sub(r"<[^>]+>", " ", svg)
        one = words(draw(doses(title="标题甲", unit="单位乙", note="（注丙）", foot="脚注丁"))[0])
        two = words(draw(doses(title="标题戊", unit="单位己", note="（注庚）", foot="脚注辛"))[0])
        for w in ("标题甲", "单位乙", "注丙", "脚注丁"): self.assertIn(w, one); self.assertNotIn(w, two)
        for w in ("标题戊", "单位己", "注庚", "脚注辛"): self.assertIn(w, two); self.assertNotIn(w, one)
        for w in ("接种与人口", "百万", "累计", "圆的面积与数值成正比"): self.assertNotIn(w, one + two)
        # and each picture of the suite shows its own data's title, not the other's
        self.assertIn("申请人数与人口", words(self.out["appl"][0])); self.assertNotIn("接种与人口", words(self.out["appl"][0]))
        self.assertIn("接种与人口", words(self.out["doses"][0]))

    def test_one_value_changed_changes_its_circle_by_the_square_root(self):
        before = circles(self.out["doses"][0])
        # JPN's doses 280 -> 70 (a quarter): its circle for b halves; the largest value stays, so every other radius stands
        after = circles(draw(doses(edit=lambda v: v.__setitem__("JPN", (125.0, 70.0))))[0])
        by_meas = lambda ci, c, m: next(r for role, (mm, r, *_) in ci[c].items() if mm == m)
        self.assertAlmostEqual(by_meas(after, "JPN", "b") / by_meas(before, "JPN", "b"), 0.5, places=3)
        self.assertAlmostEqual(by_meas(after, "JPN", "a"), by_meas(before, "JPN", "a"), places=3)
        for c in DOSES:
            if c != "JPN":
                for m in "ab": self.assertAlmostEqual(by_meas(after, c, m), by_meas(before, c, m), places=3, msg=(c, m))
        # JPN's people (125) are now outside: the doses fell under them (the order is the data's)
        self.assertEqual((before["JPN"]["outer"][0], after["JPN"]["outer"][0]), ("b", "a"))
        # the largest value (CHN's doses 3400 -> 850) falls: IND's doses 2200 are the largest now, one scale for all, so every other radius grows
        big = circles(draw(doses(edit=lambda v: v.__setitem__("CHN", (1410.0, 850.0))))[0])
        rmax = max(r for d in big.values() for _, r, *_ in d.values())
        self.assertAlmostEqual(rmax, 80.0, places=2)
        self.assertAlmostEqual(by_meas(big, "USA", "a") / by_meas(before, "USA", "a"), math.sqrt(3400.0 / 2200.0), places=3)

    def test_the_same_data_draws_the_same_picture(self):
        self.assertEqual(draw(doses()), self.out["doses"])
        self.assertEqual(draw(appl(), width=760, max_r=60), self.out["appl"])

    def test_the_picture_is_one_svg_of_its_width(self):
        for n, w in (("doses", 1140), ("appl", 760)):
            svg, ww, h = self.out[n]
            self.assertEqual(ww, w); self.assertTrue(svg.startswith(f'<svg class="nested_circles" viewBox="0 0 {w} {h}"')); self.assertGreater(h, 100)

    def test_a_tie_and_a_zero(self):
        svg = draw(doses(edit=lambda v: v.__setitem__("JPN", (125.0, 125.0))))[0]
        self.assertRegex(svg, r'data-code="JPN" data-measure="a" data-role="outer" data-tie="1"')
        self.assertEqual(check_svg(svg), [])
        svg = draw(doses(edit=lambda v: v.__setitem__("JPN", (125.0, 0.0))))[0]
        self.assertRegex(svg, r'data-code="JPN" data-measure="b" data-role="inner" data-point="1"')
        self.assertEqual(check_svg(svg), [])

    def test_the_accent_sets_a_label_bold_and_adds_no_colour(self):
        rows, data, names = doses(); data["accent"] = ["USA"]
        svg = draw((rows, data, names))[0]
        self.assertRegex(svg, r'font-weight="700"[^>]*><tspan data-src="name:place:USA"|font-weight="700"[^>]*><tspan data-src="[^"]*USA"')
        self.assertEqual({f for d in circles(svg).values() for *_, f in d.values()}, {"var(--bar)", "var(--accent)"})
        self.assertEqual({f for d in circles(draw(doses(), ink="grey_ink")[0]).values() for *_, f in d.values()}, {"var(--bar)", "var(--t-title)"})


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, spec=doses, **style):
        rows, data, names = spec()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            nested_circles.draw({"data": data, "style": {"nested_circles": style}})

    def test_its_refusals(self):
        self.refuse("holds 1 items", lambda d, r: d.__setitem__("items", d["items"][:1]))
        many = {f"M{i:02d}": (10.0 + i, 20.0 + i) for i in range(13)}
        self.refuse("holds 13 items; it draws 2 to 12", spec=lambda: build(many, {c: c for c in many}, "pop", "dose", "人口", "接种剂次"))
        self.refuse("come twice", lambda d, r: d["items"].append(dict(d["items"][0])))
        self.refuse("are not codes", lambda d, r: d["items"][0].__setitem__("code", "no good"))
        self.refuse("lacks a value", lambda d, r: d["items"][0].pop("b_text"))
        self.refuse("lacks a value", lambda d, r: d["items"][0].pop("a"))
        self.refuse("measures needs a name", lambda d, r: d["measures"].pop("b"))
        self.refuse("is not a series of the request", lambda d, r: d["items"][0].__setitem__("a", src("pop", "ZZ")))
        self.refuse("neither a series of the request nor a fact", lambda d, r: d["items"][0].__setitem__("b", "period:t:2023"))
        self.refuse("is negative", spec=lambda: doses(edit=lambda v: v.__setitem__("USA", (330.0, -1.0))))
        self.refuse("prints '330'", lambda d, r: d["items"][2].__setitem__("b_text", "fact:na_usa"))
        self.refuse("no number", lambda d, r: r.append({"src": "fact:bad", "text": "n/a"}) or d["items"][0].__setitem__("a_text", "fact:bad"))
        self.refuse("no number", lambda d, r: (r.append({"src": "fact:bad.n", "text": "n/a"}), d["items"][0].__setitem__("a", "fact:bad.n")))
        self.refuse("every value is zero", spec=lambda: doses(edit=lambda v: [v.__setitem__(c, (0.0, 0.0)) for c in v]))
        self.refuse("too skewed for an area", spec=lambda: doses(edit=lambda v: v.__setitem__("JPN", (1.0, 280.0))))
        self.refuse("accent names \\['ZZ'\\], no item", lambda d, r: d.__setitem__("accent", ["ZZ"]))
        self.refuse("accent is at most three", lambda d, r: d.__setitem__("accent", ["IND", "CHN", "USA", "BRA"]))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("共 6 个")))
        self.refuse("a digit", lambda d, r: d["measures"]["a"].__setitem__("name", W("人口2")))
        self.refuse("scale", lambda d, r: d.__setitem__("scale", 0))
        self.refuse("is too narrow for member", lambda d, r: d["items"][0].__setitem__("name", W("很长很长的名字" * 8)), width=360)
        self.refuse("off its range", max_r=500)
        self.refuse("no knob", dots=1)
        self.refuse("not one of", ink="rainbow")

    def test_a_text_that_does_not_fit_the_picture_or_overlaps_refuses(self):
        # a title that is wider than the board
        self.refuse("the text leaves the", lambda d, r: d.__setitem__("title", W("很长的标题" * 40)), width=360, max_r=30)
        # a key whose two measures' words run past the board's edge
        self.refuse("the text leaves the|two texts overlap", lambda d, r: d["measures"]["a"].__setitem__("text", W("很长的补充说明" * 12)), width=480, max_r=30)

    def test_the_spiral_that_cannot_separate_refuses(self):
        old = nested_circles.SPIRAL_STEPS
        nested_circles.SPIRAL_STEPS = 3
        try: self.refuse("the spiral cannot separate them")
        finally: nested_circles.SPIRAL_STEPS = old

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "nested_circles.py"), encoding="utf-8") as fh: src_ = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "vaccin", "dose", "population", "世界银行", "欧盟", "能源", "人口", "接种"):
            self.assertNotIn(w, src_, w)


if __name__ == "__main__":
    unittest.main()
