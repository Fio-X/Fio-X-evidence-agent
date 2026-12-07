"""Self-drawn charts carry no gridlines (create-new 8, the page rule "no grid on a self-drawn chart"; 12-01: q2's line chart
drew a hairline across the plot at every value tick, q3's 100% stacked bars a full-height line at 25, 50 and 75%, and the page
judge counted 4 grid-like lines on each). A gridline is counted as the page judge counts it: a thin line (at most 1.5 px across)
spanning at least 60% of the picture's marks' width or height; three or more parallel ones are a grid. Checked on two data
shapes of each leaf: the line leaf on five series and on two over fewer years, the stacked100 leaf on the archive's table, on
a made-up table and on one with a reference tick. A needed reference stays: the line chart's ink baseline at 0 and its value
axis, the stacked bars' reference tick (data-part="reference"); the scale stays readable as short ticks (the line's value ticks,
4 px, each beside its printed number; the stacked bars' quarters under the last bar).
Run: python3 -I -B scripts/test_leaves_nogrid.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_leaves_line as TL  # noqa: E402
import test_leaves_stacked100 as TS  # noqa: E402

K, run, stacked100, line = TS.K, TS.run, TS.stacked100, TL.line
GRID_MIN = 3   # parallel thin lines that read as a grid (the page judge's count)
THIN = 1.5     # px across, at most
SPAN = 0.6     # of the marks' width or height, at least


def nums(s):
    return [float(v) for v in s]


def marks(svg):
    """(kind, x0, y0, x1, y1, attrs) of every line, rect and polyline drawn."""
    out = []
    for m in re.finditer(r'<line x1="([-\d.]+)" y1="([-\d.]+)" x2="([-\d.]+)" y2="([-\d.]+)"([^>]*)/?>', svg):
        x1, y1, x2, y2 = nums(m.groups()[:4])
        out.append(("line", min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2), m.group(5)))
    for m in re.finditer(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"([^>]*)/?>', svg):
        x, y, w, h = nums(m.groups()[:4])
        out.append(("rect", x, y, x + w, y + h, m.group(5)))
    for m in re.finditer(r'<polyline points="([^"]+)"([^>]*)/?>', svg):
        pts = [tuple(float(v) for v in p.split(",")) for p in m.group(1).split()]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out.append(("polyline", min(xs), min(ys), max(xs), max(ys), m.group(2)))
    return out


def grid_lines(svg):
    """(horizontal, vertical) thin lines spanning SPAN of the marks' extent, as the page judge counts them."""
    mk = marks(svg)
    x0, x1 = min(m[1] for m in mk), max(m[3] for m in mk)
    y0, y1 = min(m[2] for m in mk), max(m[4] for m in mk)
    w, h = max(1.0, x1 - x0), max(1.0, y1 - y0)
    hl = [m for m in mk if m[0] != "polyline" and m[4] - m[2] <= THIN and m[3] - m[1] >= SPAN * w]
    vl = [m for m in mk if m[0] != "polyline" and m[3] - m[1] <= THIN and m[4] - m[2] >= SPAN * h]
    return hl, vl


class LineNoGrid(unittest.TestCase):
    SHAPES = {
        "five series, 2015-2025": lambda: TL.build(),
        "two series, 2018-2023": lambda: TL.build(codes=["KOR", "DEU"], years=[y for y in TL.YEARS if "2018" <= y <= "2023"]),
    }

    def test_no_gridline_across_the_plot_on_two_shapes(self):
        for name, mk in self.SHAPES.items():
            rows, data = mk()
            h = TL.hero(data)
            svg = TL.draw(h, rows=rows)[0]
            self.assertEqual(TL.check_svg(svg), [], name)
            hl, vl = grid_lines(svg)
            self.assertLess(len(hl), GRID_MIN, (name, hl))
            self.assertLess(len(vl), GRID_MIN, (name, vl))
            f = TL.frame(h, rows=rows)
            # the value ticks: one short tick per printed number, out of the axis at the plot's left, none into the plot
            ticks = [(float(a), float(b), float(c)) for a, b, c in
                     re.findall(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="\2"', svg)]
            short = [t for t in ticks if t[2] - t[0] <= line.TICK_LEN + 0.05]
            self.assertEqual(len(short), len(f.ticks), (name, ticks))
            self.assertTrue(all(abs(c - f.x0) < 0.05 for _, _, c in short), (name, short))
            # what spans the plot is the ink baseline at 0 alone
            self.assertEqual([m for m in hl if 'stroke="var(--t-title)"' not in m[5]], [], name)
            # no text box crossed by a value tick
            for x0, y, x1 in short:
                for text, b in TL.text_boxes(svg, f.size):
                    self.assertFalse(b[0] < x1 and x0 < b[2] and b[1] < y < b[3], (name, text, (x0, y, x1)))


class Stacked100NoGrid(unittest.TestCase):
    def shapes(self):
        rows3, names3, h3 = TS.SHAPES["3 short"]
        rows5, names5, h5 = TS.SHAPES["5 apart"]
        return {
            "archive table": (TS.ROWS, TS.NAMES, TS.hero(TS.DATA)),
            "made-up 3 parts, 3 bars": (rows3, names3, h3),
            "5 parts with a reference tick": (rows5, names5, dict(h5, data=dict(h5["data"], ref={"label": TL.W("合计")}))),
        }

    def test_no_gridline_across_the_bars_on_three_shapes(self):
        for name, (rows, names, h) in self.shapes().items():
            K.setup(rows, names, run.tables)
            svg = stacked100.draw(h)[0]
            f = stacked100.Frame(h)
            self.assertEqual(TS.check_svg(svg), [], name)
            hl, vl = grid_lines(svg)
            self.assertLess(len(hl), GRID_MIN, (name, hl))
            self.assertLess(len(vl), GRID_MIN, (name, vl))
            # the one line across the bars that stays is the labelled reference tick: no other line stands over a bar
            bars = [m for m in marks(svg) if m[0] == "rect" and re.search(r'data-part="[^"]+:[^"]+"', m[5])]
            self.assertTrue(bars, name)
            over = [m for m in marks(svg) if m[0] == "line" and 'data-part="reference"' not in m[5] and 'data-part="reference_halo"' not in m[5]
                    and any(b[1] < m[3] + 0.05 and m[1] - 0.05 < b[3] and b[2] < m[4] and m[2] < b[4] for b in bars)]
            self.assertEqual(over, [], name)
            self.assertEqual(len([m for m in vl if "reference_halo" not in m[5]]), 1 if f.ref else 0, (name, vl))   # the tick's paper halo is no second line
            # the quarters: three short ticks under the bars, at 25, 50 and 75%
            quarters = sorted(float(x) for x, y1, y2 in
                              re.findall(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="\1" y2="([\d.]+)" stroke="var\(--t-sec\)"', svg)
                              if abs(float(y2) - float(y1) - getattr(stacked100, "QUARTER_TICK", 4)) < 0.05)
            want = [stacked100._px(f, q) for q in (0.25, 0.5, 0.75)]
            self.assertEqual(len(quarters), 3, (name, quarters))
            for a, b in zip(quarters, want):
                self.assertAlmostEqual(a, b, delta=0.06, msg=name)


if __name__ == "__main__":
    unittest.main()
