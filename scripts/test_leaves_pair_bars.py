"""Self-test of the pair bars leaf (runtime/leaves_py/pair_bars.py) on two data shapes, test-only values, ledger texts and
names (layer 1 writes the real ones: each value its fact, each ratio its fact, each name a reviewed name row):
  - a Eurostat share shape: the renewable share of three uses (one table, a use dimension) in the first and the last
    member, percent, one year, full tracks at 100;
  - a World Bank per-capita shape: two indicators (one table each) for two economies, tonnes per person, another year,
    no full given (the largest value fills its track).
Checks: the leaf draws every digit inside a marked ledger run; each filled bar is its value's share of the track; one
accent only (the filled bars); a value prints after its bar inside the track, or inside the bar where the track has no room;
the refusals keep the leaf's rules. With LEAF_SVG_DIR set, the themed svg of each shape is kept there.
Run: python3 -I -B scripts/test_leaves_pair_bars.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import pair_bars  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]

# the Eurostat shape: nrg_ind_ren, the first and the last member at one year
EU_TABLE, EU_YEAR = "nrg_ind_ren", "2024"
EU_PLACES = ["SE", "MT"]
EU_ROWS = {"REN_ELC": (88.3, 10.4, "电力"), "REN_HEAT_CL": (69.2, 40.1, "供暖和制冷"), "REN_TRA": (33.8, 9.6, "交通")}
EU_NAMES = {"SE": "瑞典", "MT": "马耳他"}  # test-only names


def eu_build(rows=EU_ROWS, year_b=EU_YEAR, swap=None):
    out, items = [], []
    for code, (a, b, label) in rows.items():
        for geo, v, y in ((EU_PLACES[0], a, EU_YEAR), (EU_PLACES[1], b, year_b)):
            g = swap.get((code, geo), geo) if swap else geo
            out.append({"src": f"series:{EU_TABLE}/{code}.{geo}:{y}:OBS_VALUE", "table": EU_TABLE,
                        "dims": {"nrg_bal": code, "geo": g, "unit": "PC"}, "time": y, "value": v})
            out.append({"src": f"fact:{code.lower()}_{geo.lower()}.n", "text": f"{v:.1f}%"})
        out.append({"src": f"fact:ratio_{code.lower()}_se_mt.n", "text": f"{a / b:.1f}"})
        items.append({"code": code, "label": W(label), "a": f"series:{EU_TABLE}/{code}.{EU_PLACES[0]}:{EU_YEAR}:OBS_VALUE",
                      "b": f"series:{EU_TABLE}/{code}.{EU_PLACES[1]}:{year_b}:OBS_VALUE",
                      "a_text": f"fact:{code.lower()}_se.n", "b_text": f"fact:{code.lower()}_mt.n", "ratio": f"fact:ratio_{code.lower()}_se_mt.n"})
    data = dict(title=W("第一名和最后一名，差在哪一块"), unit=W("占比"), places=EU_PLACES, place_kind="place", full=100,
                rows=items, ratio_unit=W(" 倍"), footnote=W("数据来源：欧盟统计局"))
    return out, data


# the World Bank shape: two indicators, two economies, one year, per-capita tonnes
WB_YEAR = "2023"
WB_PLACES = ["USA", "CHN"]
WB_ROWS = {"EN.GHG.CO2.PC.CE.AR5": (14.3, 8.9, "二氧化碳"), "EN.GHG.ALL.PC.CE.AR5": (17.6, 11.1, "全部温室气体")}
WB_NAMES = {"USA": "美国", "CHN": "中国"}  # test-only names


def wb_build():
    out, items = [], []
    for i, (ind, (a, b, label)) in enumerate(WB_ROWS.items()):
        for eco, v in zip(WB_PLACES, (a, b)):
            out.append({"src": f"series:{ind}@2/{eco}:{WB_YEAR}:OBS_VALUE", "table": f"{ind}@2", "dims": {"economy": eco},
                        "time": WB_YEAR, "value": v})
            out.append({"src": f"fact:pc{i}_{eco.lower()}.n", "text": f"{v:.1f}"})
        out.append({"src": f"fact:ratio_pc{i}_usa_chn.n", "text": f"{a / b:.1f}"})
        items.append({"code": f"pc{i}", "label": W(label), "a": f"series:{ind}@2/USA:{WB_YEAR}:OBS_VALUE",
                      "b": f"series:{ind}@2/CHN:{WB_YEAR}:OBS_VALUE", "a_text": f"fact:pc{i}_usa.n", "b_text": f"fact:pc{i}_chn.n",
                      "ratio": f"fact:ratio_pc{i}_usa_chn.n"})
    data = dict(places=WB_PLACES, rows=items, ratio_unit=W(" 倍"), lines=[W("人均排放，吨二氧化碳当量")])
    return out, data


# pair_by=period: one aggregate (the unweighted mean) at two periods, test-only values: 20.4 -> 29.1, a rise of 8.7 points
PER_TABLE = "nrg_ind_ren"
PER_TICKS = (5, 10, 15, 20, 25, 30)   # the ticks of the larger mean (29.1) as layer 1 gives them (fact:lv_ax.tick<i>), the last at or past it


def period_build(m0=20.4, m1=29.1, rows=1, diff=None, ticks=PER_TICKS, zero=True):
    out = [{"src": f"period:{PER_TABLE}:{y}", "text": y} for y in ("2016", "2025")]
    items = []
    for i in range(rows):
        a, b = m0 + i, m1 + 2 * i
        out += [{"src": f"fact:m0_{i}", "text": f"{a:.1f}%"}, {"src": f"fact:m1_{i}", "text": f"{b:.1f}%"},
                {"src": f"fact:dd_{i}", "text": diff if diff is not None else f"{abs(b - a):.1f}"}]
        items.append({"code": f"r{i}", "a_text": f"fact:m0_{i}", "b_text": f"fact:m1_{i}",
                      "diff": [{"w": "+" if b >= a else "-"}, {"src": f"fact:dd_{i}"}, {"w": " 个百分点"}],
                      **({"label": W(f"第{'一二三'[i]}项")} if rows > 1 else {})})
    out += [{"src": f"fact:lv_ax.tick{i}", "text": f"{t}%"} for i, t in enumerate(ticks, 1)]
    if zero: out.append({"src": "fact:lv_ax.tick0", "text": "0"})   # (12-06) layer 1's 0 of the axis (next_facts tick0), printed at the bars' base
    data = dict(title=W("可再生能源占比的平均值"), unit=W("占比"), periods=[f"period:{PER_TABLE}:2016", f"period:{PER_TABLE}:2025"], rows=items,
                axis={"ticks": [f"fact:lv_ax.tick{i}" for i in range(1, len(ticks) + 1)]}, footnote=W("成员国简单平均，不按规模加权"))
    return out, data


PER_REQ, PER_DATA = period_build()
EU_REQ, EU_DATA = eu_build()
WB_REQ, WB_DATA = wb_build()


def hero(data, **style):
    return {"data": data, "style": {"pair_bars": style}}


def draw(h, rows=EU_REQ, names=EU_NAMES):
    K.setup(rows, names, run.tables)
    return pair_bars.draw(h)


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs

def reading_drawn(svg, overlay):
    """The reading line a chart drew (wbkit.reading_line): its svg texts inside the how_to_read group and its overlay lines marked with that
    part, as (text, baseline y) pairs."""
    g = re.findall(r'<g data-part="how_to_read">(.*?)</g>', svg, re.S)
    out = [(re.sub(r"<[^>]+>", "", t), float(y)) for part in g for y, t in re.findall(r'<text x="[\d.]+" y="([\d.]+)"[^>]*>(.*?)</text>', part, re.S)]
    return len(g), out + [(o["text"], o["y"]) for o in overlay if o.get("part") == "how_to_read"]


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;--rule:#ececec;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


def keep(name, svg, w, h):
    if os.environ.get("LEAF_SVG_DIR"):
        with open(os.path.join(os.environ["LEAF_SVG_DIR"], name), "w", encoding="utf-8") as fh:
            fh.write(themed(svg, w, h))


def rects(svg):
    """[(code, fill, x, w)] of every rect the leaf draws."""
    return [(m.group(5), m.group(4), float(m.group(1)), float(m.group(2)))
            for m in re.finditer(r'<rect x="([^"]+)" y="[^"]+" width="([^"]+)" height="([^"]+)" fill="([^"]+)" (?:data-code="[^"]+"|data-role="measure") data-row="([^"]+)"/>', svg)]


class ShortBracket(unittest.TestCase):
    """bracket_min: two period bars whose ends stand closer than the knob's px get no bracket (two judges in a row read a bracket of a few px
    as a stray "H"); the difference, the same ledger entry, stands right of the later bar's value on its row, clear of every text. Ends far
    apart keep the bracket. Two shapes: a mean of tonnes per head (3.9 to 4.0, ticks 1 to 4) and an index (120.0 to 121.5, ticks 25 to 125);
    the q1-like mean (20.4 to 29.1) keeps its bracket."""
    def parts(self, svg):
        brackets = re.findall(r'<line x1="[\d.]+" x2="[\d.]+" y1="[\d.]+" y2="[\d.]+" stroke="var\(--t-title\)" stroke-width="1.5" data-role="bracket"/>', svg)
        guides = re.findall(r'stroke-dasharray="2 2"', svg)
        return len(brackets), len(guides)

    def test_close_ends_print_the_difference_beside_the_later_bar(self):
        shapes = {"tonnes": period_build(3.9, 4.0, ticks=(1, 2, 3, 4)), "index": period_build(120.0, 121.5, ticks=(25, 50, 75, 100, 125))}
        for name, (rows, data) in shapes.items():
            for width in (520, 880):
                svg, w, h = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top", width=width), rows, {})
                self.assertEqual(check_svg(svg), [], name)
                self.assertEqual(self.parts(svg), (0, 0), (name, width))                    # no bracket, no guides
                bars = rects(svg)
                val = re.search(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*><tspan data-src="fact:m1_0">([^<]*)</tspan>', svg)
                diff = re.search(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*font-weight="700"><tspan[^>]*>[+-]<tspan data-src="fact:dd_0">', svg)
                self.assertIsNotNone(diff, name)
                self.assertEqual(diff[2], val[2], name)                                        # on the later bar's row
                self.assertGreaterEqual(float(diff[1]), float(val[1]) + K.tw(val[3], pair_bars.prod.KNOBS["pair_bars"]["size"][0]) + pair_bars.DIFF_GAP - 0.1, name)
                self.assertLessEqual(abs(bars[1][3] - bars[0][3]), pair_bars.prod.KNOBS["pair_bars"]["bracket_min"][0], name)
            # 0: always the bracket
            svg = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top", bracket_min=0), rows, {})[0]
            self.assertEqual(self.parts(svg), (3, 2), name)

    def test_a_long_difference_in_a_column_stands_under_the_later_bar(self):
        """In the 520 px column at the page's 14 px labels, a difference whose unit is long (a per-head tonnes unit with its qualifier, 170-280
        px, or a share's points with their qualifier) beside the bars would leave them under 160 px of plot: it stands on its own line under the later bar, from the plot's left, and the
        plot keeps room for the values alone. Two shapes: close ends (8.6 to 8.0 t, no bracket) and far ends (20.4 to 29.1 %, the bracket
        kept); at 880 px the same differences stay beside the bars as before."""
        unit = " 吨二氧化碳当量/人（按常住人口计）"
        def long_unit(rows, data, value_unit, unit):
            rows = [dict(r, text=r["text"] + value_unit) if r["src"].startswith("fact:m") else r for r in rows]
            data = dict(data, rows=[dict(r, diff=[r["diff"][0], r["diff"][1], {"w": unit}]) for r in data["rows"]])
            return rows, data
        shapes = {"close": long_unit(*period_build(8.6, 8.0, ticks=(2, 4, 6, 8, 10)), " 吨", unit),
                  "far": long_unit(*period_build(), "", " 个百分点（成员国简单平均，不按人口加权）")}
        for name, (rows, data) in shapes.items():
            svg, w, h = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top", width=520, size=14), rows, {})
            self.assertEqual(check_svg(svg), [], name)
            bars = rects(svg)
            diff = re.search(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*font-weight="700"><tspan[^>]*>[+\-−]<tspan data-src="fact:dd_0">', svg)
            val = re.search(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*><tspan data-src="fact:m1_0">', svg)
            self.assertIsNotNone(diff, name)
            self.assertGreater(float(diff[2]), float(val[2]) + 14, name)                 # a line of its own under the later bar's row
            self.assertAlmostEqual(float(diff[1]), bars[0][2], delta=0.2, msg=name)      # from the plot's left
            self.assertEqual(self.parts(svg)[0], 0 if name == "close" else 3, name)     # the bracket where the ends stand apart
            wide = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top", width=880, size=14), rows, {})[0]
            d880 = re.search(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*font-weight="700"><tspan[^>]*>[+\-−]<tspan data-src="fact:dd_0">', wide)
            v880 = re.search(r'<text x="([\d.]+)" y="([\d.]+)"[^>]*><tspan data-src="fact:m1_0">', wide)
            self.assertLessEqual(float(d880[2]), float(v880[2]) + 0.1, name)            # beside the bars where they have room

    def test_far_ends_keep_the_bracket(self):
        for rows, data in (period_build(), period_build(1.0, 3.6, ticks=(1, 2, 3, 4))):
            svg = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top"), rows, {})[0]
            self.assertEqual(check_svg(svg), [])
            self.assertEqual(self.parts(svg), (3, 2))
            bars = rects(svg)
            self.assertGreater(abs(bars[1][3] - bars[0][3]), pair_bars.prod.KNOBS["pair_bars"]["bracket_min"][0])


class ZeroAtTheBase(unittest.TestCase):
    """(12-06, the scoreboard's sm10 and sm4 pages) bars from 0 under ticks that start above the shorter bar: the gap section of sm10 (a gap of
    16.5 under ticks 20..80) and of sm4 (2.9 under ticks 5..20). The base prints layer 1's 0 (tick0); with no 0 in the ledger a bar shorter than the
    lowest printed tick is refused; the top end keeps its own check."""
    SHAPES = ((16.5, 75.5, (20, 40, 60, 80)), (2.9, 19.6, (5, 10, 15, 20)))

    def test_the_base_prints_its_zero(self):
        for m0, m1, ticks in self.SHAPES:
            for width in (520, 1140):
                rows, data = period_build(m0, m1, ticks=ticks)
                svg = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top", width=width), rows, {})[0]
                self.assertEqual(check_svg(svg), [], (m0, width))
                self.assertIn('data-src="fact:lv_ax.tick0"', svg, (m0, width))
                x0 = float(re.search(r'<text x="([0-9.]+)"[^>]*><tspan data-src="fact:lv_ax.tick0"', svg)[1])
                x1 = float(re.search(r'<text x="([0-9.]+)"[^>]*><tspan data-src="fact:lv_ax.tick1"', svg)[1])
                self.assertLess(x0, x1, (m0, width))   # the 0 stands left of the first tick, at the bars' base

    def test_with_no_zero_a_bar_under_the_lowest_tick_is_refused(self):
        for m0, m1, ticks in self.SHAPES:
            rows, data = period_build(m0, m1, ticks=ticks, zero=False)
            with self.assertRaises(Refused) as e: draw(hero(data, pair_by="period", end_bracket="on", axis_max="top"), rows, {})
            self.assertIn("under the axis's lowest printed tick", str(e.exception))

    def test_bars_all_over_the_first_tick_need_no_zero(self):
        rows, data = period_build(20.4, 29.1, zero=False)   # both bars past the first tick (5): drawn as before, no 0 asked for
        svg = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top"), rows, {})[0]
        self.assertNotIn("tick0", svg)


class PeriodLines(unittest.TestCase):
    """data "lines" on period bars (findings.angle_level, 11-28: what the mean's change hides): each line under the bars and over the footnote,
    in ink, its numbers ledger entries, a line too wide for one row wraps to a second (each row its own <text>), the picture grows by it;
    a line of three rows refuses. Two shapes: the q1-like share mean (20.4 to 29.1) and a mean of tonnes per head (3.9 to 4.0)."""
    def test_a_line_stands_under_the_bars_on_two_shapes(self):
        for name, (rows, data) in {"share": period_build(), "tonnes": period_build(3.9, 4.0, ticks=(1, 2, 3, 4))}.items():
            rows = rows + [{"src": "fact:gap", "text": "50.5 个百分点"}]
            line = W("平均只升了 ") + [{"src": "fact:dd_0"}] + W("，同一年最高与最低的成员之间却相差 ") + [{"src": "fact:gap"}]
            plain = draw(hero(data, pair_by="period", end_bracket="on", axis_max="top"), rows, {})
            for width, ln, n in ((880, line, 1), (480, line + W("，这个差距比平均的变化大得多，一根平均的条看不出来"), 2)):
                svg, w, h = draw(hero(dict(data, lines=[ln]), pair_by="period", end_bracket="on", axis_max="top", width=width), rows, {})
                self.assertEqual(check_svg(svg), [], name)
                got = re.findall(r'<text x="8.0" y="([\d.]+)"[^>]*fill="var\(--t-title\)" font-weight="400">(.*?)</text>', svg)
                got = [(float(y), t) for y, t in got if "fact:gap" in t or "相差" in t or "平均只升了" in t or "一根平均" in t]
                self.assertEqual(len(got), n, (name, width))
                self.assertIn('data-src="fact:gap"', "".join(t for _, t in got), name)
                bottom = max(float(y) + float(hh) for y, hh in re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="([\d.]+)"', svg))
                foot = float(re.search(r'<text x="8.0" y="([\d.]+)"[^>]*font-style="italic"', svg)[1])
                self.assertTrue(all(bottom < y < foot for y, _ in got), (name, width))       # under the bars, over the footnote
                if width == 880: self.assertGreater(h, plain[2], name)                         # the picture grows by it
            with self.assertRaises(Refused):
                draw(hero(dict(data, lines=[W("一" * 120)]), pair_by="period", end_bracket="on", axis_max="top", width=480), rows, {})


class ReadingLine(unittest.TestCase):
    """data "how": the chart's one reading line in its legend, under the head and over the bars (wbkit.reading_line), its words in the
    overlay on a story page and its entries in svg texts, every text clear of every other; a line too long for three lines refuses."""
    def drawn(self, data, rows, names, **style):
        K.setup(rows, names, run.tables); K.OVERLAY = []
        try: svg, w, h = pair_bars.draw(hero(data, **style)); ov = K.OVERLAY
        finally: K.OVERLAY = None
        return svg, ov

    def test_the_line_stands_under_the_head_and_over_the_bars_on_two_shapes(self):
        for name, (rows, data, names, style) in {"period": (PER_REQ, PER_DATA, {}, dict(pair_by="period", end_bracket="on")),
                                                 "places": (EU_REQ, EU_DATA, EU_NAMES, {})}.items():
            how = W("两根条都是简单平均，") + [{"src": "fact:m0_0" if name == "period" else "fact:ratio_ren_elc_se_mt.n"}] + W(" 是一个例子。")
            plain, _ = self.drawn(data, rows, names, **style)
            svg, ov = self.drawn(dict(data, how=how), rows, names, **style)
            self.assertEqual(check_svg(svg), [], name)
            groups, lines = reading_drawn(svg, ov)
            self.assertEqual(groups, 1, name)
            self.assertFalse([t for t, _ in lines if K.WD.WORDS["chart.how.tag"] in t], name)              # (12-01) no tag word before the line
            self.assertTrue(any(t.startswith("两根条都是简单平均") for t, _ in lines), name)                    # the line itself opens it
            ys = [y for _, y in lines]
            self.assertGreater(min(ys), 22 + 4, name)                                                  # under the head
            top = min(r[0] for r in [(float(m),) for m in re.findall(r'<rect x="[\d.]+" y="([\d.]+)"', svg)])
            self.assertLess(max(ys), top, name)                                                        # over the bars
            self.assertGreater(float(re.search(r'height="(\d+)"', svg)[1]), float(re.search(r'height="(\d+)"', plain)[1]), name)   # the picture grows by it
            self.assertNotIn("how_to_read", plain, name)
        rows, data = PER_REQ, PER_DATA
        with self.assertRaises(Refused): self.drawn(dict(data, how=W("一" * 400)), rows, {}, pair_by="period")

class Picture(unittest.TestCase):
    def test_eu_share_shape(self):
        svg, w, h = draw(hero(EU_DATA, highlight="REN_ELC"))
        keep("pair_bars_eu.svg", svg, w, h)
        self.assertEqual(check_svg(svg), [])
        rs = rects(svg)
        tracks = [r for r in rs if r[1] == "var(--empty)"]
        bars = [r for r in rs if r[1] == "var(--accent)"]
        self.assertEqual(len(tracks), 6); self.assertEqual(len(bars), 6)
        want = [v for a, b, _ in EU_ROWS.values() for v in (a, b)]
        for t, b, v in zip(tracks, bars, want):
            self.assertAlmostEqual(b[3] / t[3], v / 100, places=2)
        # one accent only: the filled bars; the highlighted row's ratio is bold in ink, not the accent
        self.assertEqual(svg.count("var(--accent)"), 6)
        self.assertIn('font-weight="700"><tspan data-src="fact:ratio_ren_elc_se_mt.n"', svg)

    def test_a_value_with_no_room_after_its_bar_prints_inside_it(self):
        rows, data = eu_build({**EU_ROWS, "REN_ELC": (97.5, 10.4, "电力")})
        svg, w, h = draw(hero(data), rows)
        self.assertEqual(check_svg(svg), [])
        self.assertRegex(svg, r'text-anchor="end" fill="var\(--bg\)" font-weight="700"><tspan data-src="fact:ren_elc_se.n"')

    def test_wb_per_capita_shape(self):
        svg, w, h = draw(hero(WB_DATA), WB_REQ, WB_NAMES)
        keep("pair_bars_wb.svg", svg, w, h)
        self.assertEqual(check_svg(svg), [])
        rs = rects(svg)
        bars = [r for r in rs if r[1] == "var(--accent)"]
        track = rs[0][3]
        self.assertAlmostEqual(max(b[3] for b in bars), track, places=1)  # no full: the largest value fills its track
        self.assertNotIn("var(--accent)", re.sub(r'<rect[^>]*fill="var\(--accent\)"[^>]*/>', "", svg))

    def test_long_row_names_on_a_narrow_board_stand_over_their_tracks(self):
        """q4 11-23: a row named by a measure's whole name (a World Bank indicator's reviewed name) on a half-width board left the
        tracks under 120 px beside it; the names then stand each on its own line over its tracks, on both data shapes, the
        tracks starting at the board's left and every text inside the picture, off the others."""
        long = "不含土地利用、土地利用变化和林业的人均二氧化碳排放量（吨二氧化碳当量／人）"
        for data, rows, names in ((EU_DATA, EU_REQ, EU_NAMES), (WB_DATA, WB_REQ, WB_NAMES)):
            d = json.loads(json.dumps(data))
            d["rows"] = [dict(r, label=W(long)) for r in d["rows"]]
            svg, w, h = draw(hero(d, width=550, size=12), rows, names)
            self.assertEqual(check_svg(svg), [])
            tracks = [r for r in rects(svg) if r[1] == "var(--empty)"]
            self.assertEqual(tracks[0][2], 8.0)
            self.assertGreaterEqual(tracks[0][3], 120)
            self.assertEqual(svg.count(long[:6]), len(d["rows"]))
            # the same board with short names keeps them in a column left of the tracks
            short, _, _ = draw(hero(data, width=550, size=12), rows, names)
            self.assertGreater([r for r in rects(short) if r[1] == "var(--empty)"][0][2], 8.0)

    def test_the_default_pairs_places_and_the_period_knobs_are_off(self):
        """pair_by=place is today's picture: naming it changes nothing, and the period knobs refuse with it."""
        plain, _, _ = draw(hero(EU_DATA))
        named, _, _ = draw(hero(EU_DATA, pair_by="place"))
        self.assertEqual(plain, named)
        for kw in ({"end_bracket": "on"}, {"axis_max": "top"}):
            with self.assertRaises(Refused) as e:
                draw(hero(EU_DATA, **kw))
            self.assertIn("pair_by=period", str(e.exception))

    def test_period_pairing_draws_two_bars_with_ledger_numbers_in_grey_and_ink(self):
        svg, w, h = draw(hero(PER_DATA, pair_by="period", end_bracket="on", axis_max="top"), PER_REQ, {})
        keep("pair_bars_period.svg", svg, w, h)
        self.assertEqual(check_svg(svg), [])
        bars = rects(svg)
        self.assertEqual([b[1] for b in bars], ["var(--bar)", "var(--t-title)"])   # first period grey, last period ink
        self.assertNotIn("var(--accent)", svg)
        # each bar is its printed value over the scale: 20.4 and 29.1 on a scale to 35 (the top tick 30 and one step)
        self.assertAlmostEqual(bars[0][3] / bars[1][3], 20.4 / 29.1, places=3)
        # the scale: six short ticks on a baseline under the rows, no gridline over the bars (create-new 8 "no gridlines in hand-drawn charts", 11-30)
        ticks = [(float(a), float(b), float(c)) for a, b, c in re.findall(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="[\d.]+" y2="([\d.]+)" stroke="var\(--t-sec\)"', svg)]
        self.assertEqual(len(ticks), 6)
        self.assertTrue(all(abs((y2 - y1) - 4) < 0.05 for _, y1, y2 in ticks), ticks)   # 4 px ticks, not lines over the rows
        self.assertEqual(len(re.findall(r'<line x1="([\d.]+)" y1="([\d.]+)" x2="\1" y2="[\d.]+" stroke="var\(--rule\)"', svg)), 0)
        grid = sorted(x for x, _, _ in ticks)
        self.assertAlmostEqual((grid[-1] - bars[0][2]) / (grid[0] - bars[0][2]), 6.0, places=2)   # evenly spaced from the origin
        self.assertAlmostEqual(bars[1][3] / (grid[-1] - bars[0][2]), 29.1 / 30, places=2)   # the bars and the lines share one scale
        # the periods, both values, the six ticks, the difference: every one a ledger entry
        for src in ("period:nrg_ind_ren:2016", "period:nrg_ind_ren:2025", "fact:m0_0", "fact:m1_0", "fact:dd_0",
                    *[f"fact:lv_ax.tick{i}" for i in range(1, 7)]):
            self.assertIn(f'data-src="{src}"', svg)
        # the bracket's text is the difference entry between its words: "+", the entry's printed text, the unit word
        mo = re.search(r'<text[^>]*font-weight="700"[^>]*><tspan[^>]*>\+<tspan data-src="fact:dd_0">([^<]*)</tspan> 个百分点</tspan></text>', svg)
        self.assertIsNotNone(mo)
        self.assertEqual(mo.group(1), "8.7")
        # with the bracket off no difference prints; axis_max=auto stretches the longest bar over the whole plot
        off, _, _ = draw(hero(PER_DATA, pair_by="period", axis_max="auto"), PER_REQ, {})
        self.assertNotIn("dd_0", off)
        auto = rects(off)
        self.assertGreater(auto[1][3], bars[1][3])
        # two rows: each row's name over its two bars, the second row below the first
        rq, dt = period_build(rows=2, ticks=(5, 10, 15, 20, 25, 30, 35))   # the larger bar 31.1: layer 1's ticks run to 35
        two, _, _ = draw(hero(dt, pair_by="period", end_bracket="on"), rq, {})
        self.assertEqual(check_svg(two), [])
        self.assertEqual(len(rects(two)), 4)
        self.assertIn("第一项", two); self.assertIn("第二项", two)

    def test_ticks_with_long_numbers_are_thinned_at_equal_steps_not_overlapping(self):
        """A population-sized axis (ticks 50,000,000 ... 250,000,000 on a narrow track) printed every tick and two labels touched
        (the real path refused sm2): the labels left out are every n-th from the first tick, so those left stand at equal steps."""
        for ticks, wid, fs in (((50, 100, 150, 200), 480, 16), ((50, 100, 150, 200, 250), 500, 12), ((50, 100, 150, 200, 250, 300, 350), 500, 12)):
            rq, dt = period_build(40, ticks[-1] - 20, ticks=ticks)
            big = {"fact:m0_0": 40, "fact:m1_0": ticks[-1] - 20, **{f"fact:lv_ax.tick{i}": t for i, t in enumerate(ticks, 1)}}
            for e in rq:
                if e.get("src") in big:
                    e["text"] = f"{big[e['src']] * 1000000:,}"
            svg, _, _ = draw(hero(dt, pair_by="period", width=wid, size=fs), rq, {})
            self.assertEqual(check_svg(svg), [])
            shown = [t for t in ticks if re.search(r">" + re.escape(f"{t * 1000000:,}") + "<", svg)]
            self.assertLess(len(shown), len(ticks), (ticks, wid, fs))
            self.assertGreaterEqual(len(shown), 2)
            steps = {b - a for a, b in zip(shown, shown[1:])}
            self.assertEqual(len(steps), 1, (ticks, shown))   # equal steps
            self.assertEqual(shown[0], steps.pop(), (ticks, shown))   # anchored at the axis' 0 (the base prints it: tick0), so the first label left stands one step from it

    def test_period_pairing_refuses_what_it_cannot_tell_straight(self):
        def refused(rq, dt, **style):
            with self.assertRaises(Refused) as e:
                draw(hero(dt, pair_by="period", **style), rq, {})
            return str(e.exception)
        self.assertIn("difference", refused(*period_build(diff="9.9"), end_bracket="on"))
        self.assertIn("no diff", refused(PER_REQ, {**PER_DATA, "rows": [{k: v for k, v in PER_DATA["rows"][0].items() if k != "diff"}]}, end_bracket="on"))
        self.assertIn("not ascending", refused(PER_REQ, {**PER_DATA, "axis": {"ticks": ["fact:lv_ax.tick2", "fact:lv_ax.tick1"]}}))
        # an axis whose top tick (25) stands under the larger bar (29.1), as layer 1 gave it before 12-05: refused, not drawn past its scale
        self.assertIn("past the axis's top tick", refused(PER_REQ, {**PER_DATA, "axis": {"ticks": [f"fact:lv_ax.tick{i}" for i in range(1, 6)]}}))
        self.assertIn("no tick", refused(PER_REQ, {k: v for k, v in PER_DATA.items() if k != "axis"}, axis_max="top"))
        self.assertIn("two period", refused(PER_REQ, {**PER_DATA, "periods": ["period:nrg_ind_ren:2016"]}))
        self.assertIn("below 0", refused(PER_REQ + [{"src": "fact:neg", "text": "-1.0"}], {**PER_DATA, "rows": [dict(PER_DATA["rows"][0], a_text="fact:neg")]}))
        self.assertIn("not in the request's ledger", refused(PER_REQ, {**PER_DATA, "rows": [dict(PER_DATA["rows"][0], b_text="fact:none")]}))

    def test_its_rules(self):
        d = json.loads(json.dumps(EU_DATA))

        def refused(data, rows=EU_REQ, names=EU_NAMES, **style):
            with self.assertRaises(Refused) as e:
                draw(hero(data, **style), rows, names)
            return str(e.exception)
        self.assertIn("two distinct", refused({**d, "places": ["SE"]}))
        self.assertIn("two distinct", refused({**d, "places": ["SE", "SE"]}))
        self.assertIn("no rows", refused({**d, "rows": []}))
        self.assertIn("twice", refused({**d, "rows": d["rows"] + d["rows"][:1]}))
        other, od = eu_build(year_b="2023")
        self.assertIn("one period", refused(od, rows=other))
        swapped, sd = eu_build(swap={("REN_TRA", "MT"): "SE"})
        self.assertIn("not MT's", refused(sd, rows=swapped))
        self.assertIn("above full", refused({**d, "full": 50}))
        self.assertIn("above 0", refused({**d, "full": 0}))
        self.assertIn("ratio_unit", refused({k: v for k, v in d.items() if k != "ratio_unit"}))
        self.assertIn("not in the request's ledger", refused({**d, "rows": [dict(d["rows"][0], a_text="fact:none.n")]}))
        self.assertIn("not a series", refused({**d, "rows": [dict(d["rows"][0], a="series:none")]}))
        self.assertIn("digit", refused({**d, "rows": [dict(d["rows"][0], label=W("第2块"))]}))
        self.assertIn("highlight", refused(d, highlight="XX") + "highlight")
        # names over the tracks leave room on this board; a ratio's words that leave none still refuse
        self.assertIn("too narrow", refused({**d, "ratio_unit": W("倍，第一个地方是第二个地方的这么多倍")}, width=480, gap=80, size=16))
        neg, nd = eu_build({**EU_ROWS, "REN_TRA": (-1.0, 9.6, "交通")})
        self.assertIn("below 0", refused(nd, rows=neg))
        self.assertIn("overlap", refused(d, names={"SE": "很长很长很长很长很长很长很长的国名", "MT": "马耳他"}, width=480))
        self.assertIn("is not MT's", refused({**d, "places": ["MT", "SE"]}))


if __name__ == "__main__":
    unittest.main()
