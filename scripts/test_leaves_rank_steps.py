"""Self-test of the rank-steps leaf (runtime/leaves_py/rank_steps.py) on two data shapes with test-only values, ledger texts and
words (layer 1 writes the real ones: each member's ranks the position facts):
  - two periods, six members (a share at 2005 and 2024; two members swap, two tie at the end);
  - five periods, ten members and the whole (a share each year 2020 to 2024; the order changes in most years), then a dense chart of
    eighteen members at three periods.
Checks: one stepped line a member, a horizontal run through each period and a vertical jump at the border to the next; the highest value
on the top row at each period; a member that rose runs up, one that fell runs down; ties share a rank number and keep a row each;
each end prints "<rank> <name>" with the rank a ledger entry the cells give (a rank that is not the cells' refuses); every member a
faint grey line, the named ones heavier in the accent over the plain ones, the whole's bold; a dense chart names only the marked
and the column ends; no label is crossed by a line; one value changed moves its line's row (the printed rank must be given again,
or the leaf refuses); the same data draws the same picture; the refusals keep the leaf's rules; the file holds no topic word. With
LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_rank_steps.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import rank_steps  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
TWO = {"SE": (40.5, 66.0), "FI": (28.9, 52.0), "AT": (24.0, 40.0), "DE": (7.0, 22.0), "FR": (9.5, 24.0), "PL": (7.0, 17.0)}
TWO_NAMES = {"SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰"}
TWO_YEARS = ["2005", "2024"]
TIE = {"SE": (40.5, 66.0), "FI": (28.9, 52.0), "AT": (24.0, 40.0), "DE": (7.0, 22.0), "FR": (9.5, 22.0), "PL": (7.0, 17.0)}   # DE and FR tie at the end
FIVE_YEARS = ["2020", "2021", "2022", "2023", "2024"]
FIVE_NAMES = {c: n for c, n in zip(["AT", "BE", "BG", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "EU27_2020"],
                                   ["奥地利", "比利时", "保加利亚", "捷克", "德国", "丹麦", "爱沙尼亚", "西班牙", "芬兰", "法国", "欧盟"])}
# ten members and the whole: test-only values, a different order in most years
FIVE = {"AT": (30.0, 31.0, 33.0, 35.0, 38.0), "BE": (12.0, 13.5, 14.0, 20.0, 19.0), "BG": (17.0, 17.5, 18.0, 17.0, 16.5),
        "CZ": (14.0, 15.0, 15.5, 16.5, 21.0), "DE": (19.0, 20.0, 22.0, 21.0, 24.0), "DK": (31.0, 33.0, 32.0, 31.5, 30.0),
        "EE": (9.0, 12.0, 16.0, 23.0, 28.0), "ES": (21.0, 20.5, 20.0, 19.5, 19.2), "FI": (43.0, 41.0, 40.0, 41.5, 42.0),
        "FR": (20.0, 22.5, 21.0, 22.0, 22.5), "EU27_2020": (22.0, 22.4, 23.0, 23.6, 24.5)}


def ranks(vals, i):
    return {c: 1 + sum(1 for w in vals.values() if w[i] > v[i]) for c, v in vals.items()}


def build(table, values, names, years, accent, ref=None, wrong=None):
    """rows, data, names; wrong = {(code, period index): printed rank} to print a rank the cells do not give."""
    P = len(years)
    rk = [ranks(values, p) for p in range(P)]
    rows, out = [], []
    for c, vs in values.items():
        for y, v in zip(years, vs):
            rows.append({"src": f"series:{table}/{c}:{y}:OBS_VALUE", "table": table, "dims": {"geo": c}, "time": y, "value": v})
        for p in range(P):
            rows.append({"src": f"fact:os_{p}_{c.lower()}", "text": str((wrong or {}).get((c, p), rk[p][c]))})
        out.append({"code": c, "cells": [f"series:{table}/{c}:{y}:OBS_VALUE" for y in years], "ranks": [f"fact:os_{p}_{c.lower()}" for p in range(P)]})
    rows += [{"src": f"period:{table}:{y}", "text": y} for y in years]
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"title": W("占比"), "unit": W("百分比"), "name_kind": "place", "rows": out, "periods": [f"period:{table}:{y}" for y in years],
            "accent": accent, "footnote": W("名次按各年的值从高到低排")}
    if ref: data["ref"] = ref
    return rows, data, names


def two(**kw): return build("t", TWO, TWO_NAMES, TWO_YEARS, ["DE", "PL"], **kw)
def tie(): return build("t", TIE, TWO_NAMES, TWO_YEARS, ["DE"])
def five(**kw): return build("t", FIVE, FIVE_NAMES, FIVE_YEARS, ["EE", "FI"], "EU27_2020", **kw)


def draw(shape, **style):
    rows, data, names = shape
    K.setup(rows, names, run.tables)
    return rank_steps.draw({"data": data, "style": {"rank_steps": style}})


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--accent2:#2b6cb0;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;--rule:#ececec;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


def paths(svg):
    """{code: ([(x, y)], rows, stroke, width, opacity)} of every member's stepped line."""
    out = {}
    for m in re.finditer(r'<path d="M([^"]+)" fill="none" stroke="([^"]+)" stroke-width="([0-9.]+)" stroke-opacity="([0-9.]+)"[^>]*data-code="([A-Za-z0-9_]+)" data-rows="([0-9,]+)"', svg):
        pts = [tuple(float(v) for v in p.split(",")) for p in m[1].split(" L")]
        out[m[5]] = (pts, [int(v) for v in m[6].split(",")], m[2], float(m[3]), float(m[4]))
    return out


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vals = {"two": (TWO, 2), "five": (FIVE, 5)}
        cls.out = {"two": draw(two()), "five": draw(five())}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"rank_steps-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_each_line_is_a_run_a_jump_and_a_run_and_the_highest_value_is_on_top(self):
        for n, (vals, P) in self.vals.items():
            pa = paths(self.out[n][0])
            self.assertEqual(sorted(pa), sorted(vals), n)
            for c in vals:
                pts, rows, *_ = pa[c]
                self.assertEqual(len(rows), P, (n, c))
                # the points: the start, then per period the run's end, and (but the last) the jump to the next row at the same x
                self.assertEqual(len(pts), 1 + P + (P - 1), (n, c))
                runs = [(pts[0], pts[1])] + [(pts[2 * p], pts[2 * p + 1]) for p in range(1, P)]
                for p, (a, b) in enumerate(runs):
                    self.assertEqual(a[1], b[1], (n, c, p))               # a run is horizontal
                    self.assertGreater(b[0], a[0], (n, c, p))
                for p in range(P - 1):                                    # a jump is vertical, at the border of the two periods
                    j0, j1 = pts[2 * p + 1], pts[2 * p + 2]
                    self.assertEqual(j0[0], j1[0], (n, c, p))
                    self.assertNotEqual(j0[1], j1[1]) if rows[p] != rows[p + 1] else self.assertEqual(j0[1], j1[1])
            for p in range(P):
                top = min(pa, key=lambda c: pa[c][1][p])
                self.assertEqual(ranks(vals, p)[top], 1, (n, p))
                self.assertEqual(sorted(r[p] for _, r, *_ in pa.values()), list(range(len(vals))), (n, p))   # one row of its own each
            # the periods stand in order left to right: the runs of one member are as wide as step_w each
            pts = pa[next(iter(vals))][0]
            self.assertAlmostEqual(pts[-1][0] - pts[0][0], P * rank_steps.prod.KNOBS["rank_steps"]["step_w"][0], places=0)

    def test_a_member_that_rose_runs_up_and_one_that_fell_runs_down(self):
        for n, (vals, P) in self.vals.items():
            pa = paths(self.out[n][0])
            for p in range(P - 1):
                r0, r1 = ranks(vals, p), ranks(vals, p + 1)
                for c in vals:
                    a, b = pa[c][1][p], pa[c][1][p + 1]
                    if r1[c] < r0[c] and not any(r0[c] == r0[d] or r1[c] == r1[d] for d in vals if d != c): self.assertLess(b, a, (n, p, c))
                    if r1[c] > r0[c] and not any(r0[c] == r0[d] or r1[c] == r1[d] for d in vals if d != c): self.assertGreater(b, a, (n, p, c))

    def test_members_that_tie_share_a_rank_number_and_keep_a_row_each(self):
        svg = draw(tie())[0]
        r = ranks(TIE, 1)
        self.assertEqual(r["DE"], r["FR"])
        pa = paths(svg)
        self.assertNotEqual(pa["DE"][1][1], pa["FR"][1][1])
        self.assertEqual(len({v[1][1] for v in pa.values()}), len(TIE))
        self.assertEqual(len(re.findall(r'data-src="fact:os_1_(?:de|fr)"', svg)), 2)

    def test_each_end_prints_the_rank_and_the_name_and_no_line_crosses_a_label(self):
        for n, (vals, P) in self.vals.items():
            svg = self.out[n][0]
            for c in vals:
                for p in (0, P - 1): self.assertIn(f'data-src="fact:os_{p}_{c.lower()}"', svg)
                for p in range(1, P - 1): self.assertNotIn(f'data-src="fact:os_{p}_{c.lower()}"', svg)   # only the two ends
            pa = paths(svg)
            x0 = min(p[0][0][0] for p in pa.values()); x1 = max(p[0][-1][0] for p in pa.values())
            ys = [y for p in pa.values() for _, y in p[0]]
            top, bottom = min(ys) - 8, max(ys) + 8
            for m in re.finditer(r'<text x="([0-9.]+)" y="([0-9.]+)"[^>]*text-anchor="(start|end)"', svg):
                x, y, anchor = float(m.group(1)), float(m.group(2)), m.group(3)
                if not top <= y <= bottom: continue
                if anchor == "end": self.assertLess(x, x0 + 1, n)
                else: self.assertGreater(x, x1 - 1, (n, x))
            # each period's entry stands over its run, in order
            keys = [float(m.group(1)) for m in re.finditer(r'<text x="([0-9.]+)" y="[0-9.]+"[^>]*text-anchor="middle"', svg)]
            self.assertEqual(len(keys), P, n); self.assertEqual(keys, sorted(keys), n)

    def test_every_member_a_faint_grey_line_the_named_in_the_accent_over_them_and_the_whole_bold(self):
        pa = paths(self.out["five"][0])
        for c in FIVE:
            _, _, ink, w, op = pa[c]
            if c in ("EE", "FI"): self.assertEqual((ink, w, op), ({"EE": "var(--accent)", "FI": "var(--accent2)"}[c], 2.6, 1.0), c)
            elif c == "EU27_2020": self.assertEqual((ink, w, op), ("var(--t-title)", 2.6, 1.0), c)
            else: self.assertEqual((ink, w, op), ("var(--t-sec)", 1.2, 0.45), c)
        svg = self.out["five"][0]
        self.assertLess(svg.rindex('stroke="var(--t-sec)"'), svg.index('stroke="var(--accent)"'))   # the plain lines drawn first

    def test_one_value_changed_moves_the_line_and_the_old_rank_refuses(self):
        before = paths(self.out["two"][0])
        flipped = dict(TWO); flipped["PL"] = (7.0, 30.0)         # PL passes FR and DE at the end (from 6th to 4th)
        new_rank = ranks(flipped, 1)["PL"]
        self.assertEqual((ranks(TWO, 1)["PL"], new_rank), (6, 4))
        # the old printed ranks no longer fit its cell: the leaf refuses
        rows, data, names = build("t", flipped, TWO_NAMES, TWO_YEARS, ["DE", "PL"], wrong={(c, 1): ranks(TWO, 1)[c] for c in TWO})
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, r"row (PL|DE|FR)'s printed rank \d at 2024 is not the rank its cell gives"):
            rank_steps.draw({"data": data, "style": {}})
        # the ranks given again: the line's last row index changes from 5 to 3, the first period's row stays
        after = paths(draw(build("t", flipped, TWO_NAMES, TWO_YEARS, ["DE", "PL"]))[0])
        self.assertEqual((before["PL"][1], after["PL"][1]), ([5, 5], [5, 3]))
        for c in ("FR", "DE"): self.assertEqual(after[c][1][1], before[c][1][1] + 1, c)   # the two it passed step one row down
        for c in ("SE", "FI", "AT"): self.assertEqual(after[c][1], before[c][1], c)       # the three above it stand
        for c in TWO: self.assertEqual(after[c][1][0], before[c][1][0], c)               # the first period's rows are not touched

    def test_the_same_data_draws_the_same_picture(self):
        self.assertEqual(draw(two()), self.out["two"])
        self.assertEqual(draw(five()), self.out["five"])

    def test_the_picture_is_one_svg_of_its_width(self):
        for n in self.out:
            svg, w, h = self.out[n]
            self.assertEqual(w, 1140); self.assertTrue(svg.startswith(f'<svg class="rank_steps" viewBox="0 0 {w} {h}"')); self.assertGreater(h, 100)


def dense(n, years, accent, ref=None):
    """n members with distinct values at each period whose order differs (test-only values): more rows than the dense line."""
    vals = {f"P{i:02d}": tuple(100.0 - ((i * (3 + p) + p * 5) % n) * 3.1 - i * 0.01 for p in range(len(years))) for i in range(n)}
    return build("t", vals, {c: f"地{c[1:]}" for c in vals}, years, accent, ref), vals


class DenseChart(unittest.TestCase):
    def test_the_middle_lines_fade_and_only_the_marked_and_the_column_ends_are_named(self):
        shape, vals = dense(18, ["2010", "2016", "2022"], ["P03"], "P09")
        svg = draw(shape)[0]
        self.assertEqual(check_svg(svg), [])
        n, P = len(vals), 3
        r = [ranks(vals, p) for p in range(P)]
        want = {"P03", "P09"} | {c for c in vals if r[0][c] in (1, n) or r[P - 1][c] in (1, n)}
        named = {m.group(1) for m in re.finditer(r'data-src="fact:os_[02]_(p\d\d)"', svg)}
        self.assertEqual({c.lower() for c in want}, named)
        self.assertLess(len(named), n)
        for c, (_, _, _, _, op) in paths(svg).items():
            if c in want: self.assertGreaterEqual(op, 0.45, c)
            else: self.assertLessEqual(op, 0.2, c)


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, spec=two, **style):
        rows, data, names = spec()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            rank_steps.draw({"data": data, "style": {"rank_steps": style}})

    def test_its_refusals(self):
        self.refuse("fewer than 2 periods", lambda d, r: d.__setitem__("periods", d["periods"][:1]))
        self.refuse("fewer than 4 rows", lambda d, r: d.__setitem__("rows", d["rows"][:3]))
        self.refuse("come twice", lambda d, r: d["rows"].append(dict(d["rows"][0])))
        self.refuse("are not codes", lambda d, r: d["rows"][0].__setitem__("code", "no good"))
        self.refuse("lacks a cell", lambda d, r: d["rows"][0].__setitem__("cells", d["rows"][0]["cells"][:1]))
        self.refuse("lacks a cell", lambda d, r: d["rows"][0].pop("cells"))
        self.refuse("lacks a rank's ledger entry", lambda d, r: d["rows"][0].__setitem__("ranks", d["rows"][0]["ranks"][:1]))
        self.refuse("is not a series of the request", lambda d, r: d["rows"][0]["cells"].__setitem__(1, "series:t/ZZ:2024:OBS_VALUE"))
        self.refuse("is not at the period 2024", lambda d, r: d["rows"][0]["cells"].__setitem__(1, d["rows"][0]["cells"][0]))
        self.refuse("do not rise", lambda d, r: d.__setitem__("periods", d["periods"][::-1]))
        self.refuse("no period", lambda d, r: d.__setitem__("periods", ["2005", "2024"]))
        self.refuse("is no whole number", lambda d, r: r.append({"src": "fact:os_1_se", "text": "1.5"}) or r.__setitem__(slice(None), [x for x in r if not (x["src"] == "fact:os_1_se" and x["text"] != "1.5")]))
        self.refuse("printed rank 2 at 2024 is not the rank its cell gives \\(1\\)", spec=lambda: two(wrong={("SE", 1): 2, ("FI", 1): 1}))
        self.refuse("printed rank", spec=lambda: two(wrong={("PL", 0): 1}))
        self.refuse("accent names \\['ZZ'\\], no row", lambda d, r: d.__setitem__("accent", ["ZZ"]))
        self.refuse("at most two", lambda d, r: d.__setitem__("accent", ["SE", "FI", "AT"]))
        self.refuse("ref 'ZZ' is no row", lambda d, r: d.__setitem__("ref", "ZZ"))
        same = {c: (v[0], v[0] - 1.0 + 0.0) for c, v in TWO.items()}   # every member's order is kept: the same rank at both periods
        self.refuse("the same rank at every period", spec=lambda: build("t", {c: (v[0], v[0] + 1.0) for c, v in TWO.items()}, TWO_NAMES, TWO_YEARS, ["DE"]))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("共 6 个")))
        self.refuse("too narrow", width=480, step_w=240)
        self.refuse("off its range", step_w=500)
        self.refuse("no knob", dots=1)

    def test_a_text_that_overlaps_refuses(self):
        self.refuse("two texts overlap", row=16, size=16)   # the labels of neighbouring rows touch
        self.refuse("two texts overlap|the text leaves", lambda d, r: d.__setitem__("title", W("很长的标题" * 60)), width=480)   # a title wider than its board

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "rank_steps.py"), encoding="utf-8") as fh: src_ = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "renewab", "世界银行", "欧盟", "能源"):
            self.assertNotIn(w, src_, w)


if __name__ == "__main__":
    unittest.main()
