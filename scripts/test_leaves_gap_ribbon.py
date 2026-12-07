"""Self-test of the gap_ribbon layer (runtime/leaves_py/line.py RibbonFrame, cl_gap_ribbon): the area between two series' lines over
the years, with one marked year (the crossover, or the widest gap).
Test-only ledger texts and names (layer 1 writes the real ones). Two data shapes: a crossing pair of shares (percent, 11 years, the leader at
the end first behind, then ahead, the other leading in between) and a pair of counts that never cross (thousands with a trimmed axis, the gap
widening to the last year).
Checks: the mark lands on the year the data computes (found here by brute force, not by the leaf's helpers) and the rule, dots and label stand
at it; the ribbon's polygons are the area between the two drawn lines, split at the crossing, tinted by who leads; every digit is inside a
marked ledger run; every text box is inside the picture and none overlaps another at widths 520 and 1140, label sizes 12 and 14 and the plot
height's min, default and max; no line, polygon or the rule touches a text; each refusal; the leaf is registered where the other story leaves are.
Run: python3 -I -B scripts/test_leaves_gap_ribbon.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import line  # noqa: E402
import prod  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
NAMES = {"AAA": "甲国", "BBB": "乙国"}  # test-only names
YEARS = [str(y) for y in range(2012, 2023)]
# shape 1: shares in percent; AAA ends ahead. d = a - b: +2 at the start, behind from index 1 to 5, ahead for good from index 6
S1 = dict(table="T.SHARE@1", a=[12.0, 13.0, 13.5, 14.0, 14.5, 15.0, 16.5, 17.5, 19.0, 20.5, 22.0], b=[10.0, 14.0, 15.5, 15.0, 15.5, 16.0, 15.5, 15.0, 14.5, 14.0, 13.0],
          ticks=["10", "20", "30"], unit="占总数的百分比", fmt=lambda v: f"{v:.1f}%", cross=6)
# shape 2: counts in thousands, never cross, the gap widens to the end; every value stands above half the top tick, so the axis starts at a tick
S2 = dict(table="T.COUNT@1", a=[3100.0, 3300.0, 3500.0, 3800.0, 4100.0, 4300.0, 4500.0, 4600.0, 4700.0, 4800.0, 4900.0],
          b=[3000.0, 3050.0, 3050.0, 3100.0, 3150.0, 3200.0, 3200.0, 3150.0, 3000.0, 2900.0, 2800.0],
          ticks=["1,000", "2,000", "3,000", "4,000", "5,000"], unit="千人", fmt=lambda v: f"{v:,.0f}", cross=None)


def brute_cross(a, b):
    """The year index from which the order stays the same to the end, by walking back from the end (None: no flip)."""
    d = [x - y for x, y in zip(a, b)]
    end = d[-1] > 0
    i = len(d) - 1
    while i > 0 and ((d[i - 1] > 0) == end and d[i - 1] != 0): i -= 1
    return i if i > 0 else None


def brute_widest(a, b):
    gaps = [abs(x - y) for x, y in zip(a, b)]
    return gaps.index(max(gaps))


def build(S, years=YEARS, a=None, b=None, mark=None, **over):
    """rows (series cells and test ledger texts) and the spec as layer 1 would write them."""
    a, b = a or S["a"], b or S["b"]
    t = S["table"]
    rows, series = [], []
    for code, vals in (("AAA", a), ("BBB", b)):
        pts = []
        for y, v in zip(years, vals):
            src = f"series:{t}/{code}:{y}:value"
            rows.append({"src": src, "table": t, "dims": {"country": code}, "time": y, "value": v}); pts.append(src)
        rows.append({"src": f"fact:last.{code}", "text": S["fmt"](vals[-1])})
        series.append({"code": code, "points": pts, "end_text": f"fact:last.{code}"})
    ticks = []
    for i, x in enumerate(S["ticks"], 1):
        rows.append({"src": f"fact:top.tick{i}", "text": x}); ticks.append(f"fact:top.tick{i}")
    rows.append({"src": "fact:top.tick0", "text": "0"})   # (12-06) layer 1's 0 of the axis (next_facts tick0): printed where a value stands under the first tick
    periods = []
    for y in years:
        rows.append({"src": f"period:{t}:{y}", "text": y}); periods.append(f"period:{t}:{y}")
    if mark is None:
        i = S["cross"] if S["cross"] is not None else brute_widest(a, b)
        kind = "cross" if S["cross"] is not None else "widest"
        mark = dict(at=i, kind=kind, label=[{"src": periods[i]}, {"w": " "}, {"word": "ribbon." + kind}], gap_text="fact:gap.mark")
    rows.append({"src": "fact:gap.mark", "text": S["fmt"](abs(a[mark["at"]] - b[mark["at"]])) if isinstance(mark["at"], int) and 0 <= mark["at"] < len(a) else "0"})
    data = dict(title=W("两方之间"), unit=W(S["unit"]), series_kind="place", series=series, axis={"ticks": ticks, "scale": 1}, periods=periods, mark=mark,
                footnote=W("数据来源：测试"))
    data.update(over)
    return rows, data


def hero(data, **style):
    return {"data": data, "style": {"gap_ribbon": style}}


def draw(h, rows, names=NAMES):
    K.setup(rows, names, run.tables)
    return line.draw_gap_ribbon(h)


def frame(h, rows):
    K.setup(rows, NAMES, run.tables)
    return line.RibbonFrame(h)


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def polylines(svg):
    out = []
    for m in re.finditer(r'<polyline points="([^"]+)"[^>]*stroke="([^"]+)" stroke-width="([^"]+)"[^>]*data-code="([^"]+)"', svg):
        out.append((m.group(4), m.group(2), float(m.group(3)), [tuple(float(v) for v in p.split(",")) for p in m.group(1).split()]))
    return out


def polygons(svg):
    """(lead code, fill, opacity, [(x, y)]) of every ribbon polygon, in drawing order."""
    return [(m.group(4), m.group(2), float(m.group(3)), [tuple(float(v) for v in p.split(",")) for p in m.group(1).split()])
            for m in re.finditer(r'<polygon points="([^"]+)" fill="([^"]+)" fill-opacity="([^"]+)" stroke="none" data-part="ribbon" data-lead="([^"]+)" data-role="gap"/>', svg)]


def rule(svg):
    m = re.search(r'<line x1="([^"]+)" y1="([^"]+)" x2="[^"]+" y2="([^"]+)"[^>]*data-part="mark" data-kind="([^"]+)" data-at="([^"]+)" data-role="year"/>', svg)
    return dict(x=float(m.group(1)), y0=float(m.group(2)), y1=float(m.group(3)), kind=m.group(4), at=m.group(5))


def text_boxes(svg):
    out = []
    for m in re.finditer(r'<text x="([^"]+)" y="([^"]+)" font-size="([^"]+)" text-anchor="([^"]+)"[^>]*>(.*?)</text>', svg):
        x, y, sz, anchor = float(m.group(1)), float(m.group(2)), float(m.group(3)), m.group(4)
        text = re.sub(r"<[^>]+>", "", m.group(5)).replace("&amp;", "&")
        w = K.tw(text, sz)
        x0 = x if anchor == "start" else x - w if anchor == "end" else x - w / 2
        out.append((text, (x0, y - sz * 0.8, x0 + w, y + sz * 0.25)))
    return out


def seg_hits(boxes, p, q, pad=1):
    """The texts a straight segment from p to q passes through."""
    (x0, y0), (x1, y1) = p, q
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) / 2))
    hit = set()
    for i in range(n + 1):
        x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        hit |= {t for t, b in boxes if b[0] - pad < x < b[2] + pad and b[1] - pad < y < b[3] + pad}
    return sorted(hit)


SHAPES = (("crossing shares", S1), ("widening counts", S2))


class Picture(unittest.TestCase):
    def each(self, **style):
        for name, S in SHAPES:
            rows, data = build(S)
            svg, w, h = draw(hero(data, **style), rows)
            yield name, S, rows, data, svg, w, h

    def test_every_digit_is_inside_a_marked_ledger_run(self):
        for name, _, _, _, svg, w, h in self.each():
            self.assertEqual(check_svg(svg), [], name)
            if os.environ.get("LEAF_SVG_DIR"):
                os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"gap_ribbon-{name.replace(' ', '_')}.svg"), "w", encoding="utf-8") as f:
                    f.write(svg.replace(">", "><style>svg{--accent:#c93f2b;--t-title:#292928;--t-body:#4d4d4d;--t-sec:#707070;--bg:#fff}</style><rect width='100%' height='100%' fill='#fff'/>", 1))

    def test_the_mark_lands_on_the_year_the_data_computes(self):
        expect = {"crossing shares": ("cross", brute_cross(S1["a"], S1["b"])), "widening counts": ("widest", brute_widest(S2["a"], S2["b"]))}
        self.assertEqual((expect["crossing shares"][1], expect["widening counts"][1]), (6, 10))   # the brute force agrees with the shapes' design
        for name, S, rows, data, svg, w, h in self.each():
            kind, i = expect[name]
            r = rule(svg)
            self.assertEqual((r["kind"], r["at"]), (kind, YEARS[i]), name)
            f = frame(hero(data), rows)
            self.assertAlmostEqual(r["x"], f.x(f.periods[i][0]), places=1, msg=name)
            self.assertGreaterEqual(r["x"], f.x0)
            # the dots on the lines stand on the rule, at each series' value of that year
            dots = re.findall(r'<circle cx="([^"]+)" cy="([^"]+)" r="3" fill="[^"]+" data-code="([^"]+)" data-part="mark"/>', svg)
            self.assertEqual(sorted(c for _, _, c in dots), ["AAA", "BBB"])
            self.assertTrue(all(abs(float(x) - r["x"]) < 0.06 for x, _, _ in dots), dots)
            for _, cy, code in dots:
                line_pts = next(p for c, _, _, p in polylines(svg) if c == code)
                self.assertTrue(any(abs(px - r["x"]) < 0.06 and abs(py - float(cy)) < 0.06 for px, py in line_pts), (name, code))
            # the label names that year and prints the gap there
            label = next(t for t, _ in text_boxes(svg) if "，差距" in t)
            self.assertIn(YEARS[i], label, name)
            self.assertIn(S["fmt"](abs(S["a"][i] - S["b"][i])), label)
            self.assertIn("反超" if kind == "cross" else "差距最大", label)
            # a wrong year is not the mark: the same data with a neighbouring index is refused (see Refusals)

    def test_the_ribbon_is_the_area_between_the_two_lines_tinted_by_who_leads(self):
        for name, S, rows, data, svg, w, h in self.each():
            f = frame(hero(data), rows)
            lines = {c: p for c, _, _, p in polylines(svg)}
            polys = polygons(svg)
            if S["cross"] is None:
                self.assertEqual([p[0] for p in polys], ["AAA"], name)      # one run, led by the series that ends ahead
            else:
                self.assertEqual([p[0] for p in polys], ["AAA", "BBB", "AAA"], name)   # ahead, behind (the flip is no end), ahead for good
            for code, fill, op, pts in polys:
                grey = "var(--t-sec)" in fill
                self.assertEqual(grey, code == "BBB", (name, code, fill))   # the leader at the end in the accent's tint, the other in neutral grey
                self.assertIn("var(--accent)" if not grey else "var(--t-sec)", fill)
                self.assertIn("var(--bg", fill)
                self.assertTrue(0 < op < 1, op)
                half = len(pts) // 2
                upper, lower = pts[:half], pts[half:][::-1]
                self.assertEqual([x for x, _ in upper], [x for x, _ in lower])
                top_y, bot_y = (lines["AAA"], lines["BBB"]) if code == "AAA" else (lines["BBB"], lines["AAA"])
                for (x, ya), (_, yb) in zip(upper, lower):   # every edge vertex is on one of the drawn lines (or the crossing point)
                    on_a = any(abs(px - x) < 0.06 and abs(py - ya) < 0.06 for px, py in lines["AAA"])
                    on_b = any(abs(px - x) < 0.06 and abs(py - ya) < 0.06 for px, py in lines["BBB"])
                    cross = abs(ya - yb) < 0.06
                    self.assertTrue(on_a or on_b or cross, (name, code, x, ya))
            # where the lines cross the ribbon is cut at the crossing point: one polygon ends and the next begins at a vertex where the two lines meet,
            # strictly between two periods, and the polygons leave no gap along the years
            for (_, _, _, p1), (_, _, _, p2) in zip(polys, polys[1:]):
                up1, lo1 = p1[:len(p1) // 2], p1[len(p1) // 2:][::-1]
                up2, lo2 = p2[:len(p2) // 2], p2[len(p2) // 2:][::-1]
                self.assertEqual((up1[-1], lo1[-1]), (up2[0], lo2[0]), name)
                self.assertAlmostEqual(up1[-1][1], lo1[-1][1], places=1)
                self.assertFalse(any(abs(up1[-1][0] - f.x(t)) < 0.06 for t, _ in f.periods), name)
            if S["cross"] is not None: self.assertEqual(len(polys), 3)
            # the polygons together cover from the first to the last period
            xs = [x for _, _, _, pts in polys for x, _ in pts]
            self.assertAlmostEqual(min(xs), f.x(f.t0), places=1); self.assertAlmostEqual(max(xs), f.x(f.t1), places=1)
            # the leader at the end is drawn last, in the accent, wider; the other in grey
            drawn = polylines(svg)
            self.assertEqual([c for c, *_ in drawn], ["BBB", "AAA"])
            self.assertEqual({c: s for c, s, _, _ in drawn}, {"AAA": "var(--accent)", "BBB": "var(--t-sec)"})
            self.assertGreater(dict((c, w) for c, _, w, _ in drawn)["AAA"], dict((c, w) for c, _, w, _ in drawn)["BBB"])

    def test_the_leader_at_the_end_is_the_accent_series_whichever_is_first(self):
        rows, data = build(S2)
        flipped = json.loads(json.dumps(data)); flipped["series"] = data["series"][::-1]
        svg, _, _ = draw(hero(flipped), rows)
        self.assertEqual({c: s for c, s, _, _ in polylines(svg)}, {"AAA": "var(--accent)", "BBB": "var(--t-sec)"})
        self.assertEqual([p[0] for p in polygons(svg)], ["AAA"])
        # a story page that names no accent for it draws the leader in the ink
        svg, _, _ = draw(hero({**data, "accent_only": []}), rows)
        self.assertNotIn("var(--accent)", svg.replace("var(--accent-text,var(--accent))", ""))

    def test_the_second_shape_starts_its_axis_at_a_tick_and_says_so(self):
        rows, data = build(S2)
        f = frame(hero(data), rows)
        self.assertEqual(f.base, 2000.0)
        svg, _, _ = draw(hero(data), rows)
        self.assertEqual([t for t, _ in text_boxes(svg) if t in ("1,000",)], [])   # the tick under the base is not printed
        self.assertIn("2,000", [t for t, _ in text_boxes(svg)])


class Placement(unittest.TestCase):
    def test_texts_stay_inside_and_apart_over_width_size_and_plot_height(self):
        n = 0
        first = build(S2, a=[5000.0] + S2["a"][1:], b=[2200.0] + S2["b"][1:])   # the widest gap is the first period: the label is clamped right of the tick column
        cases = [(name, build(S)) for name, S in SHAPES] + [("mark at the first period", first), ("mark at the last period", build(S2))]
        self.assertEqual([c[1][1]["mark"]["at"] for c in cases], [6, 10, 0, 10])
        for name, (rows, data) in cases:
            for width in (520, 1140):
                for size in (12, 14):
                    for plot_h in (160, 300, 600):
                        svg, w, h = draw(hero(data, width=width, size=size, plot_h=plot_h), rows)
                        boxes = text_boxes(svg)
                        tag = (name, width, size, plot_h)
                        self.assertEqual((w, check_svg(svg)), (width, []), tag)
                        for t, b in boxes:
                            self.assertTrue(-0.5 <= b[0] and b[2] <= w + 0.5 and -0.5 <= b[1] and b[3] <= h + 0.5, (tag, t, b, w, h))
                        for i, (ta, a_) in enumerate(boxes):
                            for tb, b_ in boxes[i + 1:]:
                                self.assertFalse(a_[0] < b_[2] and b_[0] < a_[2] and a_[1] < b_[3] and b_[1] < a_[3], (tag, ta, tb))
                        # no line, no polygon and not the rule runs through a text
                        for code, _, _, pts in polylines(svg):
                            for p, q in zip(pts, pts[1:]): self.assertEqual(seg_hits(boxes, p, q), [], (tag, code))
                        for code, _, _, pts in polygons(svg):
                            for p, q in zip(pts, pts[1:] + pts[:1]): self.assertEqual(seg_hits(boxes, p, q), [], (tag, "ribbon", code))
                        r = rule(svg)
                        self.assertEqual(seg_hits(boxes, (r["x"], r["y0"]), (r["x"], r["y1"])), [], tag)
                        n += 1
        self.assertEqual(n, 4 * 2 * 2 * 3)

    def test_the_label_sits_above_the_plot_and_is_one_line(self):
        rows, data = build(S1)
        svg, _, _ = draw(hero(data, size=14), rows)
        f = frame(hero(data, size=14), rows)
        top = 22 + 14 * 2.2
        label = next(b for t, b in text_boxes(svg) if "，差距" in t)
        self.assertLessEqual(label[3], top)   # the whole label row is above the plot
        self.assertEqual(len(re.findall(r'data-part="mark-label"', svg)), 1)
        self.assertEqual(len(re.findall(r"<text ", re.search(r'<g data-part="mark-label">.*?</g>', svg).group(0))), 1)
        self.assertLessEqual(label[2], 1140 - 8 + 0.5)
        self.assertGreaterEqual(label[0], f.x0 - 0.5)


class Refusals(unittest.TestCase):
    def refused(self, S=S1, **kw):
        style = kw.pop("style", {})
        rows, data = build(S, **{k: v for k, v in kw.items() if k in ("a", "b", "years")})
        data.update({k: v for k, v in kw.items() if k not in ("a", "b", "years")})
        with self.assertRaises(Refused) as e:
            draw(hero(data, **style), kw.get("rows") or rows)
        return str(e.exception)

    def mark(self, S=S1, **m):
        rows, data = build(S)
        return {**data["mark"], **m}

    def test_series_count(self):
        rows, data = build(S1)
        self.assertIn("exactly two", self.refused(series=data["series"][:1]))
        self.assertIn("exactly two", self.refused(series=data["series"] + [dict(data["series"][0], code="CCC")]))
        self.assertIn("exactly two", self.refused(series=[]))
        self.assertIn("no query form", self.refused(q={"table": "T.SHARE@1", "by": "country"}))
        self.assertIn("no periods", self.refused(periods=[]))

    def test_points_and_periods_must_line_up(self):
        rows, data = build(S1)
        short = json.loads(json.dumps(data["series"])); short[0]["points"] = short[0]["points"][:-1]
        self.assertIn("points for", self.refused(series=short))
        self.assertIn("points for", self.refused(periods=data["periods"][:-1]))
        # the two series stand at different years (equal counts)
        rows2, d2 = build(S1)
        a = [p for p in d2["series"][0]["points"] if not p.endswith(":2014:value")]
        b = [p for p in d2["series"][1]["points"] if not p.endswith(":2015:value")]
        per = [p for p in d2["periods"] if not p.endswith(":2014")]
        s2 = json.loads(json.dumps(d2["series"])); s2[0]["points"], s2[1]["points"] = a, b
        self.assertIn("same periods", self.refused(series=s2, periods=per, mark=dict(d2["mark"], at=6)))
        # a missing period between two points of both
        s3 = json.loads(json.dumps(d2["series"]))
        for s in s3: s["points"] = [p for p in s["points"] if not p.endswith(":2014:value")]
        self.assertIn("missing", self.refused(series=s3, periods=per, mark=dict(d2["mark"], at=5)))

    def test_the_mark_object(self):
        self.assertIn("no mark", self.refused(mark=None))
        self.assertIn("no mark", self.refused(mark="cross"))
        for at in (-1, 11, 99, True, "6", None, 6.0):
            self.assertIn("index", self.refused(mark=self.mark(at=at)), at)
        self.assertIn("neither cross nor widest", self.refused(mark=self.mark(kind="peak")))
        self.assertIn("gap_text", self.refused(mark={k: v for k, v in self.mark().items() if k != "gap_text"}))
        self.assertIn("gap_text", self.refused(mark=self.mark(gap_text="")))
        self.assertIn("not in the request's ledger", self.refused(mark=self.mark(gap_text="fact:not.in.ledger")))
        self.assertIn("digit", self.refused(mark=self.mark(label=[{"w": "2018 反超"}])))
        self.assertIn("segments", self.refused(mark=self.mark(label="反超")))
        self.assertIn("segments", self.refused(mark=self.mark(label=[])))

    def test_a_cross_the_data_does_not_hold(self):
        for at in (0, 1, 3, 5, 7, 10):   # the order flips at 6 and stays so; an earlier flip (1) and a later year are no crossover
            self.assertIn("last flip is at 6", self.refused(mark=self.mark(at=at)), at)
        self.assertIn("last flip is at None", self.refused(S2, mark=self.mark(S2, kind="cross", at=5)))   # a pair that never crosses
        # a pair that leads, falls behind and leads again only at the very end: the crossover is the last index
        a2 = [1.0, 3.0, 3.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 3.0]
        b2 = [2.0] * 11
        self.assertEqual(brute_cross(a2, b2), 10)
        rows, data = build(S1, a=a2, b=b2, mark=dict(at=10, kind="cross", label=[{"word": "ribbon.cross"}], gap_text="fact:gap.mark"))
        draw(hero(data), rows)   # drawn: the mark is the true last flip
        self.assertIn("last flip is at 10", self.refused(a=a2, b=b2, mark=self.mark(at=1)))
        self.assertIn("last flip is at 10", self.refused(a=a2, b=b2, mark=self.mark(at=3)))
        # behind from index 3 on after an early lead: the flip is at 3
        a3 = [1.0, 3.0, 3.0] + [1.0] * 8
        self.assertEqual(brute_cross(a3, b2), 3)
        self.assertIn("last flip is at 3", self.refused(a=a3, b=b2, mark=self.mark(at=1)))
        # level at the end: no one stays ahead, so no crossover; two equal lines never cross either
        self.assertIn("last flip is at None", self.refused(a=[1.0] * 10 + [2.0], b=b2, mark=self.mark(at=3)))
        self.assertIn("last flip is at None", self.refused(a=[2.0] * 11, b=b2, mark=self.mark(at=3)))

    def test_a_widest_the_data_does_not_hold(self):
        for at in (0, 5, 9):
            self.assertIn("widest at [10]", self.refused(S2, mark=self.mark(S2, at=at)), at)
        self.assertIn("widest at", self.refused(S1, mark=self.mark(S1, kind="widest", at=6)))   # S1's widest gap is |22 - 13| = 9 at the last year
        # a tie is held by any index that reaches the maximum
        a = [3.0, 5.0, 3.0] + [3.0] * 8
        b = [1.0, 1.0, 1.0] + [3.0] * 8
        rows, data = build(S1, a=a, b=b, mark=dict(at=1, kind="widest", label=[{"word": "ribbon.widest"}], gap_text="fact:gap.mark"))
        draw(hero(data), rows)

    def test_values_stay_within_the_axis(self):
        rows, data = build(S1)
        self.assertIn("above the axis's top tick", self.refused(a=S1["a"][:-1] + [31.0]))
        self.assertIn("below 0", self.refused(b=S1["b"][:-1] + [-1.0]))
        rows, data = build(S1, years=YEARS[:2], a=[1.0, 2.0], b=[2.0, 1.0], mark=dict(at=1, kind="cross", label=[{"word": "ribbon.cross"}], gap_text="fact:gap.mark"))
        draw(hero(data), rows)   # the smallest ribbon, two periods, is drawn

    def test_the_plot_must_be_wide_enough(self):
        rows, data = build(S1)
        with self.assertRaises(Refused) as e:
            draw(hero(data, width=480, size=16), rows, {"AAA": "甲" * 12, "BBB": "乙" * 12})   # long names take the plot's room
        self.assertIn("too narrow", str(e.exception))
        with self.assertRaises(Refused):
            draw(hero(data, width=400), rows)   # a knob off its range


class Registered(unittest.TestCase):
    def test_it_is_registered_like_the_other_story_leaves(self):
        self.assertIn("gap_ribbon", run.STORY_SRC)
        self.assertEqual(run.STORY_SRC["gap_ribbon"], (line.RibbonFrame, line.cl_gap_ribbon))
        reg = json.load(open(os.path.join(LEAVES, "knobs.json"), encoding="utf-8"))
        node = reg["nodes"]["gap_ribbon"]
        self.assertEqual(node["eats"], ["one_freq", "one_unit"])
        self.assertEqual([k["name"] for k in node["knobs"]], list(prod.KNOBS["gap_ribbon"]))
        for k in node["knobs"]:
            self.assertTrue(k["what"] and ("options" in k or {"default", "min", "max", "step"} <= set(k)), k)
        self.assertIn("gap_ribbon", reg["groups"]["page_short3"])
        self.assertIn("gap_ribbon", next(r for r in reg["recipes"] if r["name"] == "page_short3")["layers"])
        self.assertNotIn("gap_ribbon", next(r for r in reg["recipes"] if r["name"] == "page_story")["layers"])
        w = json.load(open(os.path.join(LEAVES, "words.zh.json"), encoding="utf-8"))
        for key in ("ribbon.cross", "ribbon.widest", "ribbon.sep", "ribbon.gap"):
            self.assertIn(key, w)
            self.assertNotRegex(w[key], r"[0-9{}]")


class MeanSeries(unittest.TestCase):
    """(12-06) A series that is a field's simple mean (mean_of), the named place beside it: sm5's shape, an index near 100 over five years."""
    MEM = {"M1": [100.0, 103.0, 106.0, 108.0, 111.0], "M2": [100.0, 102.0, 105.0, 109.0, 112.0], "M3": [100.0, 104.0, 104.0, 107.0, 110.0], "M4": [100.0, 101.0, 107.0, 110.0, 113.0]}
    NAMED = {"AAA": [99.0, 103.0, 106.0, 109.5, 114.0]}   # below the mean at the first year, above from the second, for good

    def make(self, named=None, drop=None, end=None, **over):
        t, ys = "T.IDX@1", YEARS[:5]
        named = named or self.NAMED["AAA"]
        rows, mem = [], {**self.MEM, "AAA": named}
        for code, vals in mem.items():
            for y, v in zip(ys, vals):
                if (code, y) == drop: continue
                rows.append({"src": f"series:{t}/{code}:{y}:value", "table": t, "dims": {"country": code}, "time": y, "value": v})
        avg = [sum(self.MEM[c][i] for c in self.MEM) / len(self.MEM) for i in range(5)]
        rows += [{"src": "fact:last.AAA", "text": f"{named[-1]:.1f}"}, {"src": "fact:last.avg", "text": end or f"{avg[-1]:.1f}"}]
        rows += [{"src": f"fact:top.tick{i}", "text": x} for i, x in enumerate(["50", "100", "150"], 1)] + [{"src": "fact:top.tick0", "text": "0"}]
        rows += [{"src": f"period:{t}:{y}", "text": y} for y in ys] + [{"src": "fact:gap.mark", "text": "1.0"}]
        d = [a - b for a, b in zip(named, avg)]
        at = len(d) - 1
        while at > 0 and (d[at - 1] > 0) == (d[-1] > 0): at -= 1
        series = [{"code": "AAA", "points": [f"series:{t}/AAA:{y}:value" for y in ys], "end_text": "fact:last.AAA"},
                  {"code": "avg", "mean_of": {"q": {"table": t, "by": "country", "from": ys[0], "to": ys[-1]}, "codes": list(self.MEM)}, "label": [{"word": "dot.mean"}], "end_text": "fact:last.avg"}]
        data = dict(title=W("指数"), unit=W("指数"), series_kind="place", series=series, axis={"ticks": ["fact:top.tick1", "fact:top.tick2", "fact:top.tick3"], "scale": 1},
                    periods=[f"period:{t}:{y}" for y in ys], focus="AAA", footnote=W("测试"),
                    mark=dict(at=at, kind="cross", label=[{"src": f"period:{t}:{ys[at]}"}, {"w": " "}, {"word": "ribbon.cross"}], gap_text="fact:gap.mark"))
        data.update(over)
        return rows, data, avg, d, at

    def test_the_mean_line_is_the_members_mean_and_the_place_is_the_focus(self):
        rows, data, avg, d, at = self.make()
        svg, w, h = draw(hero(data), rows)
        self.assertEqual(check_svg(svg), [])
        pl = {c: pts for c, _, _, pts in polylines(svg)}
        self.assertEqual(set(pl), {"AAA", "avg"})
        # the drawn mean line's heights are the mean of the members' (geometry): the larger the value, the smaller the y; two points on one scale
        ys_a = [p[1] for p in pl["avg"]]
        k = (ys_a[0] - ys_a[-1]) / (avg[-1] - avg[0])
        for i in range(5): self.assertAlmostEqual(ys_a[0] - ys_a[i], k * (avg[i] - avg[0]), places=0)
        # the place in the accent although the mean ends under it here (the other shape below: the mean ends above), the mean named by its word
        self.assertEqual({c: s for c, s, _, _ in polylines(svg)}, {"AAA": "var(--accent)", "avg": "var(--t-sec)"})
        self.assertIn("成员国简单平均", svg)
        self.assertEqual((rule(svg)["at"], at), (YEARS[at], 1))

    def test_the_focus_holds_where_the_mean_ends_above(self):
        rows, data, avg, d, at = self.make(named=[101.0, 104.0, 100.0, 103.0, 104.0])   # above the mean at the first two years, below it from the third for good
        self.assertEqual(at, 2)
        svg, _, _ = draw(hero(data), rows)
        self.assertEqual({c: s for c, s, _, _ in polylines(svg)}, {"AAA": "var(--accent)", "avg": "var(--t-sec)"})
        self.assertEqual(sorted({p[0] for p in polygons(svg)}), ["AAA", "avg"])   # the accent tint where the place leads, the grey one where the mean does

    def test_refusals(self):
        rows, data, *_ = self.make(end="999.0")
        with self.assertRaisesRegex(Refused, "not its mean"): draw(hero(data), rows)
        rows, data, *_ = self.make(drop=("M2", "2014"))
        with self.assertRaisesRegex(Refused, "holds exactly one cell"): draw(hero(data), rows)
        rows, data, *_ = self.make()
        data["series"][1]["points"] = data["series"][0]["points"]
        with self.assertRaisesRegex(Refused, "points and a mean_of both"): draw(hero(data), rows)
        rows, data, *_ = self.make()
        data["series"][1]["mean_of"] = {"q": data["series"][1]["mean_of"]["q"], "codes": ["M1"]}
        with self.assertRaisesRegex(Refused, "two or more"): draw(hero(data), rows)
        rows, data, *_ = self.make(focus="ZZZ")
        with self.assertRaisesRegex(Refused, "focus"): draw(hero(data), rows)


if __name__ == "__main__":
    unittest.main()
