"""(12-05) The line leaf's value axis: from 0 where the change is a real share of the top, else from the tick clear under the lowest value, with a break
mark on the axis (Datawrapper Academy and FlowingData: a line chart need not start at 0, bars must). Only where layer 1's ticks COVER the data (the top tick is
not under the highest value) and at least three ticks stand from the base up (the leaf prints no number layer 1 did not give). Shapes: an index at 2020 = 100
that moves 100 -> 121 (ticks every 20; the sm5 shape), a rate that moves 7.5 -> 9.5 (ticks every 2); a population 264M -> 286M whose ticks stop at 250M and
step 50M (the sm2 shape) keeps the axis at 0 (no number above the data to print), with the axis line reaching the data's top. Every data point's y lies between
the axis' two end pixels. Counter-examples: a line that falls to half the top keeps 0, a zero-based request keeps 0, TRIM_AXIS off keeps 0.
Run: python3 -I -B scripts/test_line_axis_base.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
import line  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402

TABLE = "T@1"
W = lambda t: [{"w": t}]


def spec(code, values, ticks, years=None, scale=1, from_zero=None, zero=True):
    years = years or [str(2016 + i) for i in range(len(values))]
    rows, pts = [], []
    for y, v in zip(years, values):
        s = f"series:{TABLE}/{code}:{y}:value"
        rows.append({"src": s, "table": TABLE, "dims": {"country": code}, "time": y, "value": v}); pts.append(s)
    rows.append({"src": f"fact:last.{code}", "text": f"{values[-1]:g}"})
    tk = []
    for i, t in enumerate(ticks, 1):
        rows.append({"src": f"fact:top.tick{i}", "text": f"{t:g}"}); tk.append(f"fact:top.tick{i}")
    if zero: rows.append({"src": "fact:top.tick0", "text": "0"})   # (12-06) layer 1's 0 of the axis (next_facts tick0); the leaf prints it where the axis starts at 0
    per = []
    for y in years:
        rows.append({"src": f"period:{TABLE}:{y}", "text": y}); per.append(f"period:{TABLE}:{y}")
    axis = {"ticks": tk, "scale": scale}
    if from_zero: axis["from_zero"] = True
    return rows, dict(title=W("t"), unit=W("u"), series_kind="place", series=[{"code": code, "points": pts, "end_text": f"fact:last.{code}"}], axis=axis, periods=per)


def draw(rows, data):
    K.setup(rows, {"IDN": "印尼", "POL": "波兰", "BRA": "巴西"}, run.tables)
    h = {"data": data, "style": {"line": {}}}
    return line.Frame(h), line.draw(h)[0]


def tick_texts(svg): return re.findall(r'tick ([0-9.]+)', svg)


IDX = ([100, 105.2, 110.9, 115.0, 121.0], [20, 40, 60, 80, 100, 120, 140])                      # index, 2020 = 100 (sm5)
RATE = ([7.5, 7.9, 8.4, 9.0, 9.5], [2, 4, 6, 8, 10])                                              # a rate in %
IDN = ([264.6e6, 267.0e6, 269.0e6, 271.0e6, 273.0e6, 276.0e6, 278.0e6, 281.0e6, 283.0e6, 285.7e6], [50e6, 100e6, 150e6, 200e6, 250e6, 300e6])   # sm2: layer 1's ticks, the last at or past the data (300M)


def points_y(svg): return [float(y) for _, y in re.findall(r'(\d+\.\d+),(\d+\.\d+)', svg)]


def axis_ends(svg, f):
    m = re.search(r'<line x1="%.1f" y1="([0-9.]+)" x2="%.1f" y2="([0-9.]+)"' % (f.x0, f.x0), svg)
    return float(m[1]), float(m[2])


def with_separators(rows, sep=","):
    for r in rows:
        if r["src"].startswith(("fact:top.tick", "fact:last")): r["text"] = f"{float(r['text']):{sep}.0f}"
    return rows


class AxisBase(unittest.TestCase):
    def test_a_small_change_next_to_zero_starts_the_axis_at_a_tick_under_the_lowest(self):
        for code, (vals, ticks), base, n_ticks in (("POL", IDX, 80, 4), ("BRA", RATE, 6, 3)):
            rows, data = spec(code, vals, ticks)
            f, svg = draw(rows, data)
            self.assertEqual(f.base, base, code)
            self.assertEqual(f.ticks[0][0], base, code)
            self.assertGreaterEqual(len(f.ticks), 3, code)
            self.assertEqual(len(f.ticks), n_ticks, code)
            self.assertGreaterEqual(f.ticks[-1][0], max(vals), code)
            top_y, bottom_y = axis_ends(svg, f)
            ys = points_y(svg)
            self.assertTrue(ys and all(top_y - 0.6 <= y <= bottom_y + 0.6 for y in ys), (code, top_y, bottom_y, min(ys), max(ys)))   # every point between the axis' end pixels
            spread = max(ys) - min(ys)
            line.TRIM_AXIS = False
            try: flat = draw(rows, data)[1]
            finally: line.TRIM_AXIS = True
            ys0 = points_y(flat)
            self.assertGreater(spread, 1.5 * (max(ys0) - min(ys0)), (code, spread, max(ys0) - min(ys0)))

    def test_every_point_stands_between_the_axis_end_pixels_where_the_axis_is_not_trimmed_too(self):
        # sm2 as layer 1 gave its ticks before 12-05 (they stopped at 250M under the data, 264M..286M): refused, never a line hung above its top tick
        rows, data = spec("IDN", IDN[0], IDN[1][:-1])
        with self.assertRaises(line.Refused) as e: draw(rows, data)
        self.assertIn("above the axis's top tick", str(e.exception))
        # with layer 1's ticks to 300M: no trim (250M would leave two ticks), and every point between the axis' end pixels
        rows, data = spec("IDN", *IDN)
        f, svg = draw(rows, data)
        self.assertEqual(f.base, 0)
        top_y, bottom_y = axis_ends(svg, f)
        ys = points_y(svg)
        self.assertTrue(all(top_y - 0.6 <= y <= bottom_y + 0.6 for y in ys), (top_y, bottom_y, min(ys), max(ys)))
        # a population with finer ticks that cover it is trimmed, and again every point is inside
        rows, data = spec("IDN", IDN[0], [260e6, 265e6, 270e6, 275e6, 280e6, 285e6, 290e6])
        f, svg = draw(rows, data)
        self.assertEqual(f.base, 260e6)
        top_y, bottom_y = axis_ends(svg, f)
        ys = points_y(svg)
        self.assertTrue(all(top_y - 0.6 <= y <= bottom_y + 0.6 for y in ys))

    def test_the_break_is_marked_on_the_axis_only_where_it_does_not_start_at_zero(self):
        def breaks(svg, f): return len(re.findall(r'<line x1="%.1f" y1="[0-9.]+" x2="%.1f"' % (f.x0 - 4, f.x0 + 4), svg))
        f, svg = draw(*spec("POL", *IDX))
        self.assertEqual(breaks(svg, f), 2)
        f0, svg0 = draw(*spec("IDN", [270, 200, 120, 90, 60], [50, 100, 150, 200, 250, 300]))
        self.assertEqual(breaks(svg0, f0), 0)

    def test_a_line_that_falls_far_toward_zero_keeps_the_axis_at_zero(self):
        for code, vals, ticks in (("IDN", [270, 200, 120, 90, 60], [50, 100, 150, 200, 250, 300]), ("POL", [100, 70, 55, 40, 30], [20, 40, 60, 80, 100, 120])):
            rows, data = spec(code, vals, ticks)
            f, _ = draw(rows, data)
            self.assertEqual(f.base, 0, code)

    def test_a_zero_based_request_and_a_zero_in_the_data_keep_the_axis_at_zero(self):
        rows, data = spec("POL", *IDX, from_zero=True)
        self.assertEqual(draw(rows, data)[0].base, 0)
        rows, data = spec("POL", [0, 105, 110, 115, 121], IDX[1])
        self.assertEqual(draw(rows, data)[0].base, 0)

    def test_fewer_than_three_ticks_from_the_base_or_ticks_under_the_data_keep_zero(self):
        rows, data = spec("POL", [49, 52, 55, 58, 60], [50, 60, 70])   # lowest 49 sits under the first tick
        self.assertEqual(draw(rows, data)[0].base, 0)
        rows, data = spec("BRA", RATE[0], [2, 4, 6, 8, 9.6])           # base 6 would leave 6, 8, 9.6: three ticks, trimmed
        self.assertEqual(draw(rows, data)[0].base, 6)
        rows, data = spec("BRA", RATE[0], [2, 4, 6, 10])                # base 6 would leave 6, 10: two ticks only
        self.assertEqual(draw(rows, data)[0].base, 0)

    def test_the_first_tick_number_stays_clear_of_the_period_labels_at_every_size_and_height(self):
        """(real-path regression) at size 12 and plot height 200 the base tick's number overlapped the first period label and the leaf refused; the period
        labels stand a line lower where the axis starts at a tick. Two trimmed shapes, with the thousands separators the ledger prints."""
        shapes = (([100_000.0, 102_500.0, 105_200.0, 110_900.0, 118_000.0], [20_000.0, 40_000.0, 60_000.0, 80_000.0, 100_000.0, 120_000.0, 140_000.0], ","),
                  ([100, 102.5, 105.2, 110.9, 115.0, 121.0], [20, 40, 60, 80, 100, 120, 140], ""))
        n = 0
        for vals, ticks, sep in shapes:
            rows, data = spec("POL", vals, ticks); rows = with_separators(rows, sep)
            for size in (11, 12, 14, 16):
                for ph in (160, 200, 240, 300):
                    K.setup(rows, {"POL": "波兰"}, run.tables)
                    h = {"data": data, "style": {"line": {"size": size, "plot_h": ph}}}
                    self.assertGreater(line.Frame(h).base, 0)
                    line.draw(h); n += 1   # a Refused here is the overlap
        self.assertEqual(n, 32)

    def test_the_switch_off_draws_from_zero_again(self):
        rows, data = spec("POL", *IDX)
        line.TRIM_AXIS = False
        try: f, _ = draw(rows, data)
        finally: line.TRIM_AXIS = True
        self.assertEqual(f.base, 0)
        self.assertEqual(f.ticks[0][0], 20)


class ZeroAtTheBase(unittest.TestCase):
    """(12-06, the scoreboard's sm10 and sm4 pages) an axis from 0 whose ticks start above the lowest value: sm10's internet use 16.5 -> 92 under ticks
    20..100, sm4's unemployment 2.9 -> 19.6 under ticks 5..20. The axis cannot be trimmed (no tick stands clear under the lowest), so it starts at 0;
    before, no number stood at its base and the line read as running under the scale. Now the base prints layer 1's 0 (fact:<key>.tick0) and every
    point stands between the axis' end pixels; with no tick0 in the ledger the leaf refuses (a value under the lowest printed tick)."""
    SHAPES = (("IDN", [16.5, 18.2, 24.0, 30.1, 41.0, 46.3, 55.9, 62.0, 70.4, 92.0], [20, 40, 60, 80, 100], 2),   # sm10
              ("BRA", [19.6, 17.1, 14.2, 11.5, 9.4, 7.9, 6.3, 4.1, 3.4, 2.9], [5, 10, 15, 20], 4))              # sm4 (one falls toward 0)

    def test_the_base_prints_its_zero_and_every_point_is_inside(self):
        for code, vals, ticks, _ in self.SHAPES:
            rows, data = spec(code, vals, ticks)
            f, svg = draw(rows, data)
            self.assertEqual(f.base, 0, code)
            self.assertEqual([t[0] for t in f.ticks], [0] + ticks, code)
            self.assertIn('data-src="fact:top.tick0"', svg, code)
            top_y, bottom_y = axis_ends(svg, f)
            ys = points_y(svg)
            self.assertTrue(ys and all(top_y - 0.6 <= y <= bottom_y + 0.6 for y in ys), (code, top_y, bottom_y, max(ys)))
            # the 0's number stands at the axis' foot, the lowest point above it and under the first printed tick above 0
            zero_y = float(re.search(r'<text x="[0-9.]+" y="([0-9.]+)"[^>]*><tspan data-src="fact:top.tick0"', svg)[1])
            first_y = float(re.search(r'<text x="[0-9.]+" y="([0-9.]+)"[^>]*><tspan data-src="fact:top.tick1"', svg)[1])
            self.assertLess(first_y, max(ys) + 0.6, code)    # the lowest point lies under the first printed tick above 0 ...
            self.assertLess(max(ys), zero_y + 0.6, code)     # ... and over the printed 0

    def test_with_no_zero_in_the_ledger_a_line_under_the_lowest_tick_is_refused(self):
        for code, vals, ticks, _ in self.SHAPES:
            rows, data = spec(code, vals, ticks, zero=False)
            with self.assertRaises(line.Refused) as e: draw(rows, data)
            self.assertIn("under the axis's lowest printed tick", str(e.exception), code)

    def test_a_trimmed_axis_needs_no_zero(self):
        rows, data = spec("POL", *IDX, zero=False)   # base 80, a tick under the lowest: no 0 needed, none printed
        f, svg = draw(rows, data)
        self.assertEqual(f.base, 80)
        self.assertNotIn("tick0", svg)
        rows, data = spec("POL", *IDX)               # an axis from 0 whose every value stands over the first tick: no 0 printed (none needed)
        line.TRIM_AXIS = False
        try: f, svg = draw(rows, data)
        finally: line.TRIM_AXIS = True
        self.assertEqual((f.base, f.ticks[0][0]), (0, 20))
        self.assertNotIn("tick0", svg)

    def test_a_base_tick_that_prints_no_zero_is_refused(self):
        rows, data = spec("IDN", *self.SHAPES[0][1:3])
        rows = [dict(r, text="5") if r["src"] == "fact:top.tick0" else r for r in rows]
        with self.assertRaises(line.Refused) as e: draw(rows, data)
        self.assertIn("not 0", str(e.exception))

    def test_the_period_labels_stand_clear_of_the_printed_zero_at_every_size_and_height(self):
        n = 0
        for code, vals, ticks, _ in self.SHAPES:
            rows, data = spec(code, vals, ticks)
            for size in (11, 12, 14, 16):
                for ph in (160, 200, 240, 300, 600):
                    K.setup(rows, {"IDN": "印尼", "BRA": "巴西"}, run.tables)
                    line.draw({"data": data, "style": {"line": {"size": size, "plot_h": ph}}}); n += 1   # a Refused here is an overlap
        self.assertEqual(n, 40)


class TicksCover(unittest.TestCase):
    """findings.ticks, the second layer's copy of next_facts::ticks (the count a leaf names), on the 12-05 tick scan's shapes: the last tick
    is the first step at or past the fact (the axis covers the data), a fact below 0 gets the same steps below 0, ascending."""
    def test_the_last_tick_covers_the_fact_on_three_shapes_and_below_zero(self):
        import findings
        self.assertEqual(findings.ticks(285.7e6, {"scale": 1e-6, "dec": 1}), [50e6, 100e6, 150e6, 200e6, 250e6, 300e6])   # sm2's line
        self.assertEqual(findings.ticks(29.1, {"dec": 1})[-1], 30)                                                         # q1's pair
        self.assertEqual(findings.ticks(25.0, {"dec": 1})[-1], 25)                                                         # on a step: ends there
        self.assertEqual(findings.ticks(-37.5, {"dec": 0}), [-40, -30, -20, -10])                                          # below 0
        for v in (3.0, 9.9, 120.9, 312_500.0, 9_200.0):
            self.assertGreaterEqual(findings.ticks(v, {"dec": 0})[-1], v)
        for bad in (0.0, 0.4):
            with self.assertRaises(findings.Refused): findings.ticks(bad, {"dec": 0})


if __name__ == "__main__":
    unittest.main()
