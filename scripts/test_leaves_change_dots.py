"""Self-test of the change-dots leaf (runtime/leaves_py/change_dots.py) on two data shapes with test-only values, ledger texts and
words (layer 1 writes the real ones: each row's two values their facts):
  - an EU shape: nine members and the whole, a share at 2005 and 2024 (everyone rises, one falls back);
  - a World Bank shape: six economies, tonnes per head at 2010 and 2022 (most fall).
Checks: one row a place, ordered by change from the largest rise down (the whole where its change puts it); the start dot hollow and
the end dot filled; the accent rows in the accent and the whole's row bold; the start value left of the left dot and the end value
right of the right dot whichever way a row went; every digit inside a marked ledger run; the refusals keep the leaf's rules; the
file holds no topic word; the new knobs (legend_example, ring_when_close, end_notes, highlight_one, note_w) leave today's picture alone
while off, the legend's key row is each mark followed by its period's ledger entry (the ring the first period, the dot the last; no member's name twice, no value), a ring appears only under the px rule and is then explained, and a second data shape (values
14-25, changes -1..+8) draws with every knob on and prints nothing that is not a ledger entry. With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_change_dots.py"""
import hashlib
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import change_dots  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
EU = {"SE": (40.5, 66.0), "FI": (28.9, 52.0), "AT": (24.0, 40.0), "DE": (7.0, 22.0), "FR": (9.5, 24.0), "PL": (7.0, 17.0),
      "NL": (2.5, 17.0), "MT": (6.0, 5.0), "LU": (1.5, 12.0), "EU27_2020": (10.2, 24.6)}
EU_NAMES = {"SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰", "NL": "荷兰", "MT": "马耳他", "LU": "卢森堡", "EU27_2020": "欧盟"}
WB = {"USA": (17.0, 13.4), "DEU": (9.5, 7.1), "CHN": (6.5, 8.3), "IND": (1.4, 2.1), "BRA": (2.2, 2.3), "ZAF": (8.8, 7.0)}
WB_NAMES = {"USA": "美国", "DEU": "德国", "CHN": "中国", "IND": "印度", "BRA": "巴西", "ZAF": "南非"}


def build(table, values, names, y0, y1, accent, ref=None):
    rows, out = [], []
    for c, (a, b) in values.items():
        for y, v in ((y0, a), (y1, b)):
            rows.append({"src": f"series:{table}/{c}:{y}:OBS_VALUE", "table": table, "dims": {"geo": c}, "time": y, "value": v})
        rows += [{"src": f"fact:mv_a_{c.lower()}", "text": f"{a:.1f}"}, {"src": f"fact:mv_b_{c.lower()}", "text": f"{b:.1f}"}]
        out.append({"code": c, "a": f"series:{table}/{c}:{y0}:OBS_VALUE", "b": f"series:{table}/{c}:{y1}:OBS_VALUE",
                    "a_text": f"fact:mv_a_{c.lower()}", "b_text": f"fact:mv_b_{c.lower()}"})
    rows += [{"src": f"period:{table}:{y0}", "text": y0}, {"src": f"period:{table}:{y1}", "text": y1}]
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"title": W("占比"), "unit": W("百分比"), "name_kind": "place", "rows": out, "periods": [f"period:{table}:{y0}", f"period:{table}:{y1}"],
            "accent": accent, "footnote": W("按变化从大到小排开")}
    if ref: data["ref"] = ref
    return rows, data, names


def extras(shape, vals, notes=True, dtext=True):
    """The shape with the change's ledger entry on the largest mover's row (d_text) and two end notes (the extremes), test-only texts."""
    rows, data, names = shape
    mem = [c for c in vals if c != data.get("ref")]
    big = min(mem, key=lambda c: (-abs(vals[c][1] - vals[c][0]), c)); other = min(mem, key=lambda c: (vals[c][1] - vals[c][0], c))
    for c in {big, other}:
        d = vals[c][1] - vals[c][0]
        rows.append({"src": f"fact:mv_d_{c.lower()}", "text": f"{d:+.1f}"})
    if dtext: next(r for r in data["rows"] if r["code"] == big)["d_text"] = f"fact:mv_d_{big.lower()}"
    if notes:
        data["end_notes"] = [{"code": c, "head": [{"name": c}, {"w": " "}, {"src": f"fact:mv_d_{c.lower()}"}],
                              "text": [{"w": "从 "}, {"src": f"fact:mv_a_{c.lower()}"}, {"w": " 到 "}, {"src": f"fact:mv_b_{c.lower()}"}]} for c in (big, other)]
    return rows, data, names, big, other


def eu(): return build("t", EU, EU_NAMES, "2005", "2024", ["SE", "MT"], "EU27_2020")
def wb(): return build("t", WB, WB_NAMES, "2010", "2022", ["USA", "CHN"])


def draw(shape, **style):
    rows, data, names = shape
    K.setup(rows, names, run.tables)
    return change_dots.draw({"data": data, "style": {"change_dots": style}})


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


class OneScale(unittest.TestCase):
    def test_the_drawing_kit_s_scale_is_the_planner_s(self):
        """change_dots draws on wbkit.nice_range (a drawing leaf imports no planner module: node-file-reads-pinned); parts_story cuts
        the rows it keeps on findings.nice_range. The two must give the same scale, or a kept row could still fall into a ring."""
        import findings  # noqa: E402  (the test may import the planner; the leaf may not)
        cases = [(0, 1), (0.3, 0.31), (5, 5), (-12.5, 40), (352941, 1231111), (10.3, 65.4), (-3, -1), (1e-4, 3e-4), (0, 0)]
        cases += [(lo / 7.0, lo / 7.0 + d) for lo in range(-50, 51, 13) for d in (0.01, 1, 37, 1234)]
        for lo, hi in cases:
            self.assertEqual(K.nice_range(lo, hi), findings.nice_range(lo, hi), (lo, hi))
        self.assertIs(change_dots.nice_range, K.nice_range)


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vals = {"eu": EU, "wb": WB}
        cls.out = {"eu": draw(eu()), "wb": draw(wb())}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"change_dots-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_one_row_a_place_ordered_by_change_from_the_largest_rise(self):
        for n, vals in self.vals.items():
            svg = self.out[n][0]
            order = re.findall(r'<line [^>]*data-code="([A-Z0-9_]+)"', svg)
            want = sorted(vals, key=lambda c: (-(vals[c][1] - vals[c][0]), c))
            self.assertEqual(order, want, n)

    def test_the_start_dot_is_hollow_the_end_dot_filled_and_the_values_stand_outside_the_dots(self):
        for n, vals in self.vals.items():
            svg = self.out[n][0]
            for c, (a, b) in vals.items():
                dots = re.findall(rf'<circle cx="([0-9.]+)" cy="[0-9.]+" r="[0-9.]+" fill="([^"]+)"[^>]*data-code="{c}"', svg)
                self.assertEqual(len(dots), 2, (n, c))
                (xa, fa), (xb, fb) = dots
                self.assertEqual(fa, "var(--bg)"); self.assertNotEqual(fb, "var(--bg)")
                self.assertEqual(float(xa) < float(xb), a < b, (n, c))
                # the printed start value stands left of the left dot, the end value right of the right dot
                left = re.search(rf'<text x="([0-9.]+)"[^>]*text-anchor="end"[^>]*><tspan data-src="fact:mv_{"a" if a < b else "b"}_{c.lower()}"', svg)
                self.assertIsNotNone(left, (n, c)); self.assertLess(float(left.group(1)), min(float(xa), float(xb)), (n, c))
                right = re.search(rf'<text x="([0-9.]+)"[^>]*text-anchor="start"[^>]*><tspan data-src="fact:mv_{"b" if a < b else "a"}_{c.lower()}"', svg)
                self.assertIsNotNone(right, (n, c)); self.assertGreater(float(right.group(1)), max(float(xa), float(xb)), (n, c))

    def test_the_accent_rows_and_the_whole_are_marked(self):
        svg = self.out["eu"][0]
        for c in ("SE", "MT"): self.assertRegex(svg, rf'<line [^>]*stroke="var\(--accent\)"[^>]*data-code="{c}"')
        self.assertRegex(svg, r'<line [^>]*stroke="var\(--t-body\)"[^>]*data-code="EU27_2020"')
        self.assertNotRegex(self.out["wb"][0], r'stroke="var\(--t-body\)"[^>]*data-code=')

    def test_the_picture_is_one_svg_of_its_width(self):
        for n, (svg, w, h) in self.out.items():
            self.assertEqual(w, 1140); self.assertTrue(svg.startswith(f'<svg class="change_dots" viewBox="0 0 1140 {h}"'))
            self.assertGreater(h, 150)


EUC = {**EU, "CY": (10.0, 10.3)}   # one row whose two dots lie close under any width (a change of 0.3)
EUC_NAMES = {**EU_NAMES, "CY": "塞浦路斯"}
# a second shape: values 14-25, changes -1..+8, no ref, ten members (nothing of the first shape's scale: no 20 or 40 anywhere)
Q5 = {"A1": (14.0, 22.0), "A2": (16.5, 24.5), "A3": (18.0, 25.0), "A4": (21.0, 23.5), "A5": (19.5, 21.5), "A6": (20.0, 19.0),
      "A7": (15.0, 15.2), "A8": (17.0, 20.0), "A9": (22.0, 22.4), "A10": (23.0, 24.0)}
Q5_NAMES = {c: f"成员{chr(65 + i)}" for i, c in enumerate(Q5)}


def eu_x(**kw): return extras(build("t", EUC, EUC_NAMES, "2005", "2024", ["SE", "MT"], "EU27_2020"), EUC, **kw)
def q5_x(**kw): return extras(build("t", Q5, Q5_NAMES, "2014", "2024", []), Q5, **kw)


def draw_x(x, **style):
    rows, data, names = x[:3]
    K.setup(rows, names, run.tables)
    return change_dots.draw({"data": data, "style": {"change_dots": style}})


def circles(svg, code):
    return [(float(a), float(b), float(r), fill) for a, b, r, fill in re.findall(rf'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="([0-9.]+)" fill="([^"]+)"[^>]*data-code="{code}"', svg)]


def FX_text(svg, c):
    """The end value a row prints (its b entry's text)."""
    return re.search(rf'<tspan data-src="fact:mv_b_{c.lower()}">([^<]*)</tspan>', svg)[1]


def key_marks(svg):
    """The key's entries in order: (the fill of a mark that is no row's, the period entry printed right after it)."""
    return re.findall(r'<circle cx="[0-9.]+" cy="[0-9.]+" r="[0-9.]+" fill="([^"]+)"(?![^>]*data-code=)[^>]*/><text [^>]*><tspan data-src="(period:[^"]+)">[^<]*</tspan></text>', svg)


def printed_srcs(svg):
    return re.findall(r'<tspan data-src="([^"]*)">([^<]*)</tspan>', svg)


class Knobs(unittest.TestCase):
    def test_row_pitch_follows_the_rows(self):
        # (12-07) with no `row` in the style the distance between two rows is wbkit.row_pitch's: the band's floor over the rows, between the knob's
        # default (22) and K.ROW_PITCH_MAX; a style's own row wins; nothing else in the svg differs (the same svg as row=pitch)
        for shape, n in ((eu(), 10), (wb(), 6)):
            self.assertEqual(len(shape[1]["rows"]), n)
            svg, _, H = draw(shape)
            want = K.row_pitch({}, "change_dots", n, draw(shape, row=22)[2] - 22 * n, 1140)
            self.assertGreater(want, 22); self.assertLessEqual(want, K.ROW_PITCH_MAX)
            self.assertEqual(svg, draw(shape, row=int(want))[0])
            self.assertLess(H, draw(shape, row=48)[2])

    def test_off_the_picture_is_today_s(self):
        # sha256 of the svg the leaf draws with every knob off, on the two shapes above (changed on purpose: a row that fell stresses its
        # end value, now on its left, instead of the start value on its right; 11-28, the scale over the values' own range out to whole
        # steps, findings.nice_range, never from 0: eu's scale ran from 0, wb's from 5% under its lowest)
        # (12-03) type in the accent is the colour set's text variant (--accent-text, falling back to --accent): eu's hash changed by exactly
        # that spelling, and its old hash is what the svg hashes to with the spelling put back
        for name, shape, want, old in (("eu", eu, "66baf3cc8558390f", "f17d52551e7cd078"), ("wb", wb, "5454233b297a79eb", "76709bd6f50064b3")):
            svg = draw(shape(), row=22)[0]   # (12-07) the row distance now follows the number of rows when the style holds none (wbkit.row_pitch); the hashes are of the old fixed 22
            self.assertEqual(hashlib.sha256(svg.encode()).hexdigest()[:16], want, name)
            self.assertEqual(hashlib.sha256(svg.replace("var(--accent-text,var(--accent))", "var(--accent)").encode()).hexdigest()[:16], old, name)
        # (12-06) every svg gained data-role="legend" on the key's two glyphs (the mark contract, scripts/test_mark_contract.py): both hashes follow; the old svgs equal the new
        # with the data-code and data-role attributes taken out
        # the new data keys alone (d_text, end_notes) change nothing while the knobs are off
        base = draw(eu())[0]
        x = extras(eu(), EU)
        self.assertEqual(draw_x(x)[0], base)
        self.assertEqual(draw_x(x, legend_example="off", ring_when_close=0, end_notes="off", highlight_one="data")[0], base)

    def test_the_legend_example_names_no_member_and_prints_no_number(self):
        x = extras(eu(), EU)
        svg0 = draw_x(x)[0]; svg, w, h = draw_x(x, legend_example="on")
        self.assertEqual(check_svg(svg), [])
        # a made-up row named by a word: every member's name once, no ledger value or change more than the chart without the example
        srcs, srcs0 = printed_srcs(svg), printed_srcs(svg0)
        for c in EU: self.assertEqual(sum(1 for s_, _ in srcs if s_ == K.name_row(c, "place")), 1, c)
        self.assertEqual(sorted(s_ for s_, _ in srcs if s_.startswith("fact:")), sorted(s_ for s_, _ in srcs0 if s_.startswith("fact:")))
        # the key row names no member: its two marks carry no code, the chart's rows keep theirs, and no row name stands left of it
        self.assertEqual(len(re.findall(r'<circle[^>]*data-code=', svg)), len(re.findall(r'<circle[^>]*data-code=', svg0)))
        self.assertEqual(len(re.findall(r'<circle (?![^>]*data-code=)[^>]*/>', svg)), 2)
        # "○ 2005  ● 2024": the ring followed by the first period's ledger entry, the dot by the last's (a period entry, not a literal word)
        self.assertEqual(key_marks(svg), [("var(--bg)", "period:t:2005"), ("var(--t-title)", "period:t:2024")])
        ex = re.findall(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="[0-9.]+" fill="[^"]+"(?![^>]*data-code=)[^>]*/><text x="([0-9.]+)" y="([0-9.]+)"', svg)
        (c1, y1, t1, b1), (c2, y2, t2, b2) = [tuple(map(float, e)) for e in ex]
        self.assertEqual(y1, y2); self.assertLess(c1, t1); self.assertLess(t1, c2); self.assertLess(c2, t2)   # each mark, then its year, on one row
        # each period said once, in the key; the one reading line (marked how_to_read: the page prints no second one) names no period
        self.assertEqual(sum(1 for s_, _ in srcs if s_ == "period:t:2005"), 1)
        self.assertEqual(sum(1 for s_, _ in srcs if s_ == "period:t:2024"), 1)
        read = re.findall(r'<g data-part="how_to_read">(.*?)</g>', svg)
        self.assertEqual(len(read), 1)
        self.assertNotIn("period:", read[0])
        line = re.sub(r"<[^>]+>", "", read[0])
        self.assertTrue(line.startswith(K.WD.WORDS["dots.legend.line"]), line)
        self.assertNotIn(K.WD.WORDS[change_dots.DOT["same"][1]], line, "no ring-and-dot row drawn: no words for one")
        # the words for a falling row (MT fell)
        self.assertEqual(svg.count(K.WD.WORDS["dots.legend.fell_ring"]), 1)
        rise = {c: v for c, v in EU.items() if c != "MT"}
        up = draw_x(extras(build("t", rise, EU_NAMES, "2005", "2024", ["SE"], "EU27_2020"), rise), legend_example="on")[0]
        self.assertNotIn(K.WD.WORDS["dots.legend.fell_ring"], up, "no row fell: no words for one")
        # no accent in the example: the accent stays on the chart's rows
        self.assertEqual(re.findall(r'<(?:line|circle) (?![^>]*data-code=)[^>]*var\(--accent\)', svg), [])

    def test_row_guides_tie_each_name_to_its_row(self):
        x = extras(wb(), WB)
        self.assertNotIn("stroke-dasharray=\"1,3\"", draw_x(x)[0])
        svg = draw_x(x, row_guides="on")[0]
        self.assertEqual(check_svg(svg), [])
        guides = re.findall(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="[0-9.]+" [^>]*stroke-dasharray="1,3"', svg)
        self.assertTrue(guides)
        names = {float(y): float(xx) for xx, y in re.findall(r'<text x="([0-9.]+)" y="([0-9.]+)"[^>]*text-anchor="end"[^>]*><tspan data-src="name:', svg)}
        for x1, y, x2 in guides:
            self.assertGreater(float(x1), max(names.values()))   # right of the names' column
            self.assertGreater(float(x2) - float(x1), 11.9)
        # each guide ends left of its row's dots
        for c in WB:
            (xa, yy, ra, _), (xb, _, _, _) = circles(svg, c)
            for x1, y, x2 in guides:
                if abs(float(y) - yy) < 0.01: self.assertLess(float(x2), min(xa, xb) - ra)

    def test_the_example_needs_no_change_entry(self):
        x = extras(eu(), EU, dtext=False)
        svg = draw_x(x, legend_example="on")[0]
        self.assertEqual(check_svg(svg), [])

    def test_a_drawn_ring_is_labelled_where_it_stands(self):
        """A reader missed the key's "ring and dot in one place is hardly changed": each ring now carries its own grey label right of its
        value (the word, or the row's change entry when the data gives one), a row with an end note is labelled by its note, and the key
        names the glyph too whenever a ring is drawn (q1 q4 1129: image reviews read the labelled rings as double rings with no legend)."""
        ring, same = K.WD.WORDS[change_dots.DOT["same"][1]], K.WD.WORDS[change_dots.SAME_LABEL]
        q4 = extras(build("t", Q4, Q4_NAMES, "2016", "2024", []), Q4, notes=False)   # a second shape: tonnes per head, four rows that hardly moved
        ch = {c: b - a for c, (a, b) in Q4.items()}
        rise = max(ch, key=lambda c: (ch[c], c))   # the far end the other way (the largest mover fell), as the column notes it
        q4[0].append({"src": f"fact:mv_d_{rise.lower()}", "text": f"{ch[rise]:+.1f}"})
        q4[1]["end_notes"] = [{"code": c, "head": [{"name": c}, {"w": " "}, {"src": f"fact:mv_d_{c.lower()}"}], "text": [{"w": "从 "}, {"src": f"fact:mv_a_{c.lower()}"}]}
                              for c in (q4[3], rise)]
        for x, codes, st in ((eu_x(), EUC, dict(ring_when_close=10)), (q4, Q4, dict(COLUMN, legend_example="off", end_notes="off"))):
            for ex in ("off", "on"):
                for notes in ("off", "on"):
                    svg = draw_x(x, **dict(st, legend_example=ex, end_notes=notes))[0]
                    self.assertEqual(check_svg(svg), [], ex)
                    rings = [c for c in codes if len({(a, b) for a, b, _, _ in circles(svg, c)}) == 1]
                    noted = {n["code"] for n in x[1].get("end_notes", [])} if notes == "on" else set()
                    self.assertTrue(rings, "the test data holds a close row")
                    self.assertEqual(svg.count(ring) if ex == "off" else key_word(svg), 1, ex)   # the key names the glyph once, labels or not
                    hollow = re.findall(r'<circle cx="[0-9.]+" cy="[0-9.]+" r="([0-9.]+)" fill="var\(--bg\)"(?![^>]*data-code=)', svg)
                    self.assertEqual(sorted(map(float, hollow))[1:], [max(map(float, hollow))], ex)   # the key draws the glyph once (beside the start's ring)
                    self.assertEqual(len(hollow), 2, ex)
                    fs = st.get("size", 12)
                    labels = re.findall(r'<text x="([0-9.]+)" y="([0-9.]+)" font-size="%s" text-anchor' % fs + r'="(start|end)" fill="var\(--t-sec\)" font-weight="400"><tspan x="[0-9.]+" y="[0-9.]+">' + same + '</tspan></text>', svg)
                    self.assertEqual(len(labels), len([c for c in rings if c not in noted]), (ex, notes))
                    for c in rings:
                        if c in noted: continue
                        (cx, cy, _, _), _ = circles(svg, c)
                        val = re.search(rf'<text x="([0-9.]+)" y="([0-9.]+)"[^>]*><tspan data-src="fact:mv_b_{c.lower()}"', svg)
                        lab = [l for l in labels if abs(float(l[1]) - float(val[2])) < 0.05]
                        self.assertEqual(len(lab), 1, c)                              # on the ring's row
                        lx = float(lab[0][0])
                        if lab[0][2] == "start": self.assertGreaterEqual(lx, float(val[1]) + K.tw(FX_text(svg, c), fs) + change_dots.LABEL_GAP - 0.1, c)
                        else: self.assertLessEqual(lx, cx - 2 * st.get("dot_r", 4.5), c)
            self.assertNotIn(same, draw_x(x, ring_when_close=0)[0])                   # no ring, no label and no key words
        self.assertNotIn(same, draw_x(extras(wb(), WB), ring_when_close=1, legend_example="on")[0], "a px rule no row falls under")

    def test_a_ring_s_label_prints_its_change_entry_when_the_data_gives_one(self):
        x = eu_x()
        plain = draw_x(x)[0]
        close = [c for c in EUC if abs(circles(plain, c)[1][0] - circles(plain, c)[0][0]) < 9]
        c = close[0]
        x[0].append({"src": f"fact:mv_d_{c.lower()}", "text": "+0.4"})
        next(r for r in x[1]["rows"] if r["code"] == c)["d_text"] = f"fact:mv_d_{c.lower()}"
        svg = draw_x(x, ring_when_close=10)[0]
        self.assertEqual(check_svg(svg), [])
        self.assertRegex(svg, rf'text-anchor="start" fill="var\(--t-sec\)" font-weight="400"><tspan data-src="fact:mv_d_{c.lower()}">\+0\.4</tspan>')
        self.assertEqual(svg.count(K.WD.WORDS[change_dots.SAME_LABEL]) - svg.count(K.WD.WORDS[change_dots.DOT["same"][1]]), len(close) - 1)

    def test_a_ring_with_no_room_for_its_label_is_named_by_the_key(self):
        long = "几乎没变" * 40
        saved = K.WD.WORDS[change_dots.SAME_LABEL]
        K.WD.WORDS[change_dots.SAME_LABEL] = long
        try:
            for ex in ("off", "on"):
                svg = draw_x(eu_x(), ring_when_close=10, legend_example=ex)[0]
                self.assertEqual(check_svg(svg), [], ex)
                self.assertNotIn(long, svg, ex)
                self.assertEqual(svg.count(K.WD.WORDS[change_dots.DOT["same"][1]]) if ex == "off" else key_word(svg), 1, ex)
                rings = re.findall(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="9.0" fill="var\(--bg\)"(?![^>]*data-code=)', svg)
                self.assertEqual(len(rings), 1, ex)                                    # the key's glyph is the chart's
                self.assertRegex(svg, r'<circle cx="%s" cy="%s" r="4.5" fill="(?!var\(--bg\))' % rings[0], ex)
        finally:
            K.WD.WORDS[change_dots.SAME_LABEL] = saved

    def test_the_ring_appears_only_under_the_px_rule(self):
        x = eu_x(); r0 = 4.5
        plain = draw_x(x)[0]
        for c in EUC: self.assertEqual({r for _, _, r, _ in circles(plain, c)}, {r0}, c)
        gap = {c: abs(b[0] - a[0]) for c, (a, b) in ((c, circles(plain, c)) for c in EUC)}
        for px in (10, 4, 24):
            svg = draw_x(x, ring_when_close=px)[0]; self.assertEqual(check_svg(svg), [])
            rule = min(px, 2 * r0)   # the rule never exceeds the ring's radius: the start value lies inside the ring
            for c in EUC:
                (xa, _, ra, fa), (xb, _, rb, fb) = circles(svg, c)
                close = gap[c] < rule
                self.assertEqual(ra, 2 * r0 if close else r0, (px, c, gap[c]))
                self.assertEqual(rb, r0); self.assertEqual(fa, "var(--bg)")
                has_line = re.search(rf'<line [^>]*data-code="{c}"', svg) is not None
                self.assertEqual(has_line, not close, (px, c))
                if close:  # one glyph: the ring centred on the end's dot, the end value printed once right of the ring, the start value not at all
                    self.assertEqual(xa, xb, (px, c))
                    self.assertNotIn(f'data-src="fact:mv_a_{c.lower()}"', svg)
                    rx = float(re.search(rf'<text x="([0-9.]+)"[^>]*text-anchor="start"[^>]*><tspan data-src="fact:mv_b_{c.lower()}"', svg).group(1))
                    self.assertGreaterEqual(rx, xb + ra + 4)
        self.assertTrue(any(abs(b[0] - a[0]) < 10 for a, b in (circles(plain, c) for c in EUC)), "the test data holds a close row")
        self.assertTrue(any(abs(b[0] - a[0]) >= 10 for a, b in (circles(plain, c) for c in EUC)), "and a wide one")

    def test_highlight_one_auto_the_largest_change_alone_in_the_accent(self):
        x = extras(eu(), EU)
        svg = draw_x(x, highlight_one="auto")[0]
        acc = re.findall(r'<line [^>]*stroke="var\(--accent\)"[^>]*data-code="([A-Z0-9_]+)"', svg)
        self.assertEqual(acc, [x[3]])
        self.assertEqual(sum(1 for _ in re.finditer(r'<line [^>]*stroke="var\(--bar\)"', svg)), len(EU) - 2, "all but the mover and the whole")
        self.assertEqual(x[3], "SE")  # the largest change of the shape (the whole's row is not a member)

    def test_end_notes_stand_on_the_extremes_only(self):
        x = extras(eu(), EU); big, other = x[3], x[4]
        svg, w, h = draw_x(x, end_notes="on")
        self.assertEqual(check_svg(svg), [])
        heads = [s_ for s_, _ in printed_srcs(svg) if s_.startswith("fact:mv_d_")]
        self.assertEqual(sorted(heads), sorted(f"fact:mv_d_{c.lower()}" for c in (big, other)))
        self.assertEqual(svg.count("stroke-dasharray"), 2)
        # the notes' column lies right of every row's last value
        self.assertTrue(all(len(circles(svg, c)) == 2 for c in EU))
        col = [float(v) for v in re.findall(r'<text x="([0-9.]+)"[^>]*font-weight="700"[^>]*><tspan x="[0-9.]+" y="[0-9.]+"><tspan data-src="name:', svg)]
        self.assertTrue(col)
        for c in EU: self.assertLess(max(float(a[0]) for a in circles(svg, c)), min(col))
        # the note words print their ledger values
        for c in (big, other):
            for k in ("a", "b"): self.assertIn(f'data-src="fact:mv_{k}_{c.lower()}"', svg)

    def test_end_notes_on_without_data_is_refused(self):
        x = extras(eu(), EU, notes=False)
        K.setup(x[0], x[2], run.tables)
        with self.assertRaisesRegex(Refused, "end_notes is on and the data holds none"):
            change_dots.draw({"data": x[1], "style": {"change_dots": {"end_notes": "on"}}})

    def test_a_second_shape_draws_with_every_knob_on_and_prints_only_ledger_entries(self):
        x = q5_x()
        rows = x[0]
        ledger = {r["src"]: r["text"] for r in rows if "text" in r}
        for style in ({}, dict(legend_example="on", ring_when_close=10, end_notes="on", highlight_one="auto"),
                      dict(legend_example="on", ring_when_close=24, end_notes="on", note_w=300, highlight_one="data")):
            svg, w, h = draw_x(x, **style)
            self.assertEqual(check_svg(svg), [], style)
            for src, text in printed_srcs(svg):
                self.assertIn(src, ledger, (style, src))
                self.assertEqual(text, ledger[src].replace("&", "&amp;"), (style, src))
        # the largest change is A1 (+8.0), the lowest one A6 (-1.0); the first note is about A1
        self.assertEqual((x[3], x[4]), ("A1", "A6"))
        self.assertEqual(sum(1 for s_, _ in printed_srcs(svg) if s_ == "fact:mv_d_a1"), 1, "the first note's head (the example prints no change)")


# Two real-shaped tables as the column page draws them (the column's knobs, findings.compose_column): q4, eight economies' emissions per head
# 2016 and 2024 where the USA fell and the rest rose or stayed; q1, the 27 EU members' renewable share 2016 and 2025, every one rose
Q4 = {"USA": (15.5, 13.6), "CHN": (7.8, 9.3), "IDN": (1.9, 2.9), "IND": (1.7, 2.2), "BGD": (0.6, 0.7), "BRA": (2.3, 2.4), "NGA": (0.6, 0.6), "PAK": (0.8, 0.9)}
Q4_NAMES = {"USA": "美国", "CHN": "中国", "IDN": "印度尼西亚", "IND": "印度", "BGD": "孟加拉国", "BRA": "巴西", "NGA": "尼日利亚", "PAK": "巴基斯坦"}
Q1 = {"NL": (5.8, 22.7), "DK": (31.7, 48.2), "LU": (5.4, 20.2), "FI": (38.9, 53.0), "EE": (29.2, 42.3), "LT": (25.6, 38.5), "SE": (52.6, 65.4),
      "MT": (6.2, 18.8), "CY": (9.8, 21.5), "EL": (15.4, 26.9), "AT": (33.4, 44.2), "LV": (37.1, 46.3), "DE": (14.9, 23.9), "ES": (17.0, 26.0),
      "FR": (15.5, 23.9), "IE": (9.2, 17.2), "PL": (11.4, 18.7), "BE": (8.7, 14.9), "PT": (30.9, 36.7), "HU": (14.4, 19.6), "SK": (12.0, 16.3),
      "CZ": (14.9, 19.1), "BG": (18.8, 22.7), "SI": (22.0, 25.4), "IT": (17.4, 20.5), "RO": (25.0, 25.6), "HR": (28.3, 28.5)}
Q1_NAMES = {c: f"成员{c}" for c in Q1}
SPREAD = {"A1": (10.0, 20.0), "A2": (12.0, 30.0), "A3": (30.0, 15.0), "A4": (5.0, 25.0)}   # every row's two dots far apart, one fall
SPREAD_NAMES = {c: f"成员{c}" for c in SPREAD}

def key_word(svg):
    """How many times the key row prints the glyph's own word (legend_example on: SAME_KEY in body ink, unlike the rows' grey labels)."""
    return len(re.findall(r'fill="var\(--t-body\)" font-weight="400"><tspan x="[0-9.]+" y="[0-9.]+">%s</tspan>' % re.escape(K.WD.WORDS[change_dots.SAME_KEY]), svg))

COLUMN = dict(legend_example="on", end_notes="on", ring_when_close=12, highlight_one="auto", size=14, row=30, dot_r=6, row_guides="on", width=960)


class RealShapes(unittest.TestCase):
    def check_shape(self, vals, names, y0, y1, fell):
        rows, data, nm, big, _ = extras(build("t", vals, names, y0, y1, []), vals, notes=False)
        # the two extremes as the column notes them: the largest mover and the end the other way (the largest rise when it fell)
        ch = {c: b - a for c, (a, b) in vals.items()}
        other = max(ch, key=lambda c: (ch[c], c)) if ch[big] < 0 else min(ch, key=lambda c: (ch[c], c))
        rows.append({"src": f"fact:mv_d_{other.lower()}", "text": f"{ch[other]:+.1f}"})
        data["end_notes"] = [{"code": c, "head": [{"name": c}, {"w": " "}, {"src": f"fact:mv_d_{c.lower()}"}],
                              "text": [{"w": "从 "}, {"src": f"fact:mv_a_{c.lower()}"}, {"w": " 到 "}, {"src": f"fact:mv_b_{c.lower()}"}]} for c in (big, other)]
        svg = draw_x((rows, data, nm), **COLUMN)[0]
        self.assertEqual(check_svg(svg), [])
        srcs = [s_ for s_, _ in printed_srcs(svg)]
        # no member twice: each name row printed once in the rows (the end notes' heads name their two rows again, in the notes' column)
        rows_names = re.findall(r'<text x="[0-9.]+" y="[0-9.]+" font-size="14" text-anchor="end"[^>]*><tspan data-src="(name:[^"]+)"', svg)
        self.assertEqual(sorted(rows_names), sorted(K.name_row(c, "place") for c in vals))
        # the marks: whichever way a row went, the hollow dot stands at the start value and the filled one at the end value (DOT)
        for c, (a, b) in vals.items():
            (xa, _, _, fa), (xb, _, _, fb) = circles(svg, c)
            self.assertEqual((fa == "var(--bg)", fb == "var(--bg)"), (change_dots.DOT["start"][0] == "hollow", change_dots.DOT["end"][0] == "hollow"))
            if xa != xb: self.assertEqual(xa < xb, a < b, c)   # one centre: the ring-and-dot glyph of a row that hardly changed
        # the key: the ring (the mark of every row's start value above) followed by the start period's entry, the filled dot (every row's end
        # value) by the end period's, the dot in the column's grey (highlight_one auto); the reading line names no period
        self.assertEqual(key_marks(svg), [("var(--bg)", f"period:t:{y0}"), ("var(--t-sec)", f"period:t:{y1}")])
        self.assertEqual((change_dots.DOT["start"][1], change_dots.DOT["end"][1]), (0, 1))
        self.assertNotIn("period:", re.search(r'<g data-part="how_to_read">(.*?)</g>', svg).group(1))
        self.assertEqual(K.WD.WORDS["dots.legend.fell_ring"] in svg, fell)
        # labels at the page's note size, rows 30 px apart
        self.assertEqual(min(float(v) for v in re.findall(r'font-size="([0-9.]+)"', svg)), 14.0)   # the title larger
        ys = sorted({round(float(cy), 1) for c in vals for _, cy, _, _ in circles(svg, c)})
        self.assertEqual({round(b - a, 1) for a, b in zip(ys, ys[1:])}, {30.0})
        return svg

    def test_q4_shaped_the_usa_fell(self):
        svg = self.check_shape(Q4, Q4_NAMES, "2016", "2024", True)
        (xa, _, _, fa), (xb, _, _, fb) = circles(svg, "USA")
        self.assertGreater(xa, xb); self.assertEqual(fa, "var(--bg)")   # the hollow 2016 dot right of the filled 2024 dot: a fall
        # the stressed value is the end one (2024, left of the dots), the start value (right, by the hollow dot) grey
        end = re.search(r'<text [^>]*fill="([^"]+)" font-weight="([0-9]+)"><tspan data-src="fact:mv_b_usa"', svg).groups()
        start = re.search(r'<text [^>]*fill="([^"]+)" font-weight="([0-9]+)"><tspan data-src="fact:mv_a_usa"', svg).groups()
        self.assertEqual((end, start), (("var(--accent-text,var(--accent))", "700"), ("var(--t-sec)", "400")))

    def test_the_key_names_the_first_and_the_last_period_of_a_table_of_many_years(self):
        """q4's table holds every year 2017-2022 and the dumbbell draws the first and the last: the key prints those two period entries
        (the ring 2017, the dot 2022), never a year between, and only the entries the data's periods name; q1's two-year table (2016,
        2025) the same way. A reviewer could not tell which year the ring and the dot were from a made-up row named only by a word."""
        years = ["2017", "2018", "2019", "2020", "2021", "2022"]
        for vals, names, y0, y1, mid in ((Q4, Q4_NAMES, "2017", "2022", years[1:-1]), (Q1, Q1_NAMES, "2016", "2025", [])):
            rows, data, nm, _, _ = extras(build("t", vals, names, y0, y1, []), vals, notes=False)
            for y in mid:   # the years between: cells and period entries the ledger holds and the dumbbell does not draw
                rows.append({"src": f"period:t:{y}", "text": y})
                rows += [{"src": f"series:t/{c}:{y}:OBS_VALUE", "table": "t", "dims": {"geo": c}, "time": y, "value": a} for c, (a, _) in vals.items()]
            svg = draw_x((rows, data, nm), **dict(COLUMN, end_notes="off"))[0]
            self.assertEqual(check_svg(svg), [], y1)
            self.assertEqual(key_marks(svg), [("var(--bg)", f"period:t:{y0}"), ("var(--t-sec)", f"period:t:{y1}")], y1)
            srcs = [s_ for s_, _ in printed_srcs(svg)]
            self.assertEqual([s_ for s_ in srcs if s_.startswith("period:")], [f"period:t:{y0}", f"period:t:{y1}"], y1)   # each once, no year between
            # the key's year texts are the ledger's texts for those entries
            for y in (y0, y1): self.assertIn(f'<tspan data-src="period:t:{y}">{y}</tspan>', svg)
            self.assertNotIn(">例<", svg)
            # the key's ring is the mark of the first period: every row's ring stands at its start value, its dot at its end value
            for c, (a, b) in vals.items():
                (xa, _, _, fa), (xb, _, _, fb) = circles(svg, c)
                self.assertEqual((fa, fb == "var(--bg)"), ("var(--bg)", False), c)
                if xa != xb: self.assertEqual(xa < xb, a < b, c)
        # a period entry the rows do not hold at their start or end is refused, as before (the key prints only the drawn periods)
        rows, data, nm, _, _ = extras(build("t", Q4, Q4_NAMES, "2017", "2022", []), Q4, notes=False)
        rows.append({"src": "period:t:2019", "text": "2019"}); data["periods"] = ["period:t:2019", "period:t:2022"]
        with self.assertRaises(Refused): draw_x((rows, data, nm), **COLUMN)

    def test_a_key_glyph_left_unlabelled_follows_the_two_years(self):
        """A ring with no room for its own label is named by the reading line's words; its glyph stands right of the key's two years, on
        the key's row, clear of the second year."""
        long = "几乎没变" * 40
        saved = K.WD.WORDS[change_dots.SAME_LABEL]
        K.WD.WORDS[change_dots.SAME_LABEL] = long
        try:
            svg = draw_x(eu_x(), ring_when_close=10, legend_example="on")[0]
        finally:
            K.WD.WORDS[change_dots.SAME_LABEL] = saved
        self.assertEqual(check_svg(svg), [])
        self.assertEqual(key_marks(svg), [("var(--bg)", "period:t:2005"), ("var(--t-title)", "period:t:2024")])
        end = re.search(r'<text x="([0-9.]+)" y="([0-9.]+)"[^>]*><tspan data-src="period:t:2024">2024</tspan>', svg)
        ring = re.search(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="9.0" fill="var\(--bg\)"(?![^>]*data-code=)', svg)
        self.assertGreater(float(ring[1]) - 9.0, float(end[1]) + K.tw("2024", 12))
        self.assertAlmostEqual(float(ring[2]), float(end[2]) - 12 * 0.35, places=1)
        line = re.sub(r"<[^>]+>", "", re.search(r'<g data-part="how_to_read">(.*?)</g>', svg).group(1))
        self.assertTrue(line.startswith(K.WD.WORDS["dots.legend.line"]), line)          # the line names no glyph: the key row does
        self.assertEqual(key_word(svg), 1)

    def test_q1_shaped_every_member_rose(self):
        self.check_shape(Q1, Q1_NAMES, "2016", "2025", False)

    def test_a_row_that_hardly_changed_is_one_dot_inside_a_ring_never_two_overlapping_dots(self):
        """A reviewer could not decode the half-filled look of a hollow ring and a filled dot drawn a few px apart: a row whose two dots lie
        under the rule is now the end's dot inside a ring of two dot radii, one centre; any other row's two dots stand clear of each other."""
        r0 = COLUMN["dot_r"]
        for vals, names, y0, y1, fell, want in ((Q1, Q1_NAMES, "2016", "2025", False, {"RO", "HR"}), (Q4, Q4_NAMES, "2016", "2024", True, {"BGD", "BRA", "NGA", "PAK"})):
            svg = self.check_shape(vals, names, y0, y1, fell)
            rings = set()
            for c in vals:
                (xa, ya, ra, fa), (xb, yb, rb, fb) = circles(svg, c)
                if (xa, ya) == (xb, yb):   # one glyph: a hollow ring around a filled dot, the ring two dot radii
                    self.assertEqual((ra, fa == "var(--bg)", rb, fb == "var(--bg)"), (2 * r0, True, r0, False), c)
                    rings.add(c)
                else:                      # two dots, clear of each other (no partial overlap: no half-filled glyph)
                    self.assertGreaterEqual(abs(xb - xa), ra + rb, c)
            self.assertEqual(rings, want)

    def test_the_legend_names_every_kind_of_mark_the_chart_draws(self):
        """Count the kinds of mark drawn (the start's ring, the end's dot, the line between them, the ring-and-dot glyph) and the kinds the
        reading line names (its words from DOT and the line's word): the same on the q1 and the q4 shapes, and on a shape with no close row."""
        for vals, names, y0, y1, fell in ((Q1, Q1_NAMES, "2016", "2025", False), (Q4, Q4_NAMES, "2016", "2024", True), (SPREAD, SPREAD_NAMES, "2016", "2024", True)):
            svg = self.check_shape(vals, names, y0, y1, fell)
            drawn = set()
            for c in vals:
                (xa, ya, _, fa), (xb, yb, _, fb) = circles(svg, c)
                if (xa, ya) == (xb, yb): drawn.add("same")
                else: drawn |= {"start", "end"}
            if re.search(r'<line [^>]*data-code=', svg): drawn.add("line")
            line = re.sub(r"<[^>]+>", "", re.search(r'<g data-part="how_to_read">(.*?)</g>', svg).group(1))
            words = {"same": K.WD.WORDS[change_dots.DOT["same"][1]], "line": K.WD.WORDS["dots.legend.line"]}
            named = {k for k, w in words.items() if w in line} | ({"same"} if key_word(svg) == 1 else set())
            # the key names the start's ring and the end's dot, each by its period entry
            named |= {k for k, (fill, src) in zip(("start", "end"), key_marks(svg)) if src == f"period:t:{(y0, y1)[change_dots.DOT[k][1]]}"
                      and (fill == "var(--bg)") == (change_dots.DOT[k][0] == "hollow")}
            # each ring is labelled where it stands (its grey word, or its end note's head) and the key row names that glyph too: every kind
            self.assertEqual(named, drawn, (y1, line))
            rings = [c for c in vals if len({(a, b) for a, b, _, _ in circles(svg, c)}) == 1]
            heads = set(re.findall(r'<tspan data-src="name:[^"]*?([A-Z0-9_]+)">[^<]*</tspan> <tspan data-src="fact:mv_d_', svg))
            self.assertEqual(svg.count(K.WD.WORDS[change_dots.SAME_LABEL]) - svg.count(K.WD.WORDS[change_dots.DOT["same"][1]]) - key_word(svg),
                             len([c for c in rings if c not in heads]), (y1, heads))
            self.assertEqual("same" in drawn, vals is not SPREAD, y1)   # the q1 and q4 shapes hold close rows, the spread shape none
            self.assertEqual(len(re.findall(r'<g data-part="how_to_read">', svg)), 1)

    def test_the_values_stay_readable_and_a_close_row_prints_its_value_once(self):
        for vals, names, y0, y1, fell in ((Q1, Q1_NAMES, "2016", "2025", False), (Q4, Q4_NAMES, "2016", "2024", True)):
            svg = self.check_shape(vals, names, y0, y1, fell)
            for c in vals:
                (xa, ya, _, _), (xb, yb, _, _) = circles(svg, c)
                vs = re.findall(rf'<text x="[0-9.]+" y="[0-9.]+" font-size="([0-9.]+)"[^>]*><tspan data-src="fact:mv_[ab]_{c.lower()}"', svg)
                self.assertEqual(len(vs), 1 if (xa, ya) == (xb, yb) else 2, c)
                self.assertTrue(all(float(v) >= 12 for v in vs), c)


def first_layer_boxes(svg, overlay):
    """Every text of the reply as the first layer measures it (next_leaf text_box): each <text> one line at its own x, y and size,
    ascent 0.9 em and descent 0.25 em, its whole text by tw; the overlay's words the same way."""
    got, bad = run.drawn(svg)
    assert not bad, bad
    out = []
    for t in list(got) + [dict(o, src="") for o in overlay]:
        w = K.tw(t["text"], t["size"]); a = t.get("anchor", "start")
        x0 = t["x"] - w / 2 if a == "middle" else t["x"] - w if a == "end" else t["x"]
        up, dn = (0.575, 0.575) if t.get("baseline") in ("middle", "central") else (0.9, 0.25)
        out.append((t["text"], (x0, t["y"] - t["size"] * up, x0 + w, t["y"] + t["size"] * dn)))
    return out


def first_layer_overlaps(boxes):
    return [(a, b) for i, (a, A) in enumerate(boxes) for b, B in boxes[i + 1:] if A[0] < B[2] and A[2] > B[0] and A[1] < B[3] and A[3] > B[1]]


class FirstLayerBoxes(unittest.TestCase):
    """The column's end notes carry the value with its unit ("15.5 tonnes CO2 equivalent per person"), so a note wraps; on the story page a wrapped line of
    words alone goes to the overlay and the lines with an entry stay <text>s. The first layer measures each <text> as one line at its own
    y (the real q4 page stopped when a note's second line was written at its first line's y): every box stays clear of every other."""
    def draw_noted(self, vals, names, y0, y1, unit):
        rows, data, nm, big, _ = extras(build("t", vals, names, y0, y1, []), vals, notes=False)
        # the rows print the bare value; the notes print the value with its unit (as the real page's notes do), entries of their own
        rows += [{"src": f"fact:mv_n{k}_{c.lower()}", "text": f"{v:.1f} {unit}"} for c, ab in vals.items() for k, v in zip("ab", ab)]
        ch = {c: b - a for c, (a, b) in vals.items()}
        other = max(ch, key=lambda c: (ch[c], c)) if ch[big] < 0 else min(ch, key=lambda c: (ch[c], c))
        rows.append({"src": f"fact:mv_d_{other.lower()}", "text": f"{ch[other]:+.1f} {unit}"})
        for r in rows:
            if r.get("src") == f"fact:mv_d_{big.lower()}": r["text"] = f"{r['text']} {unit}"
        word = lambda c: ("降幅最大，从 ", " 降到 ") if ch[c] < 0 else ("升幅最大，从 ", " 升到 ")   # the column's note words (story.mv.en.*)
        data["end_notes"] = [{"code": c, "head": [{"name": c}, {"w": " "}, {"src": f"fact:mv_d_{c.lower()}"}],
                              "text": [{"w": word(c)[0]}, {"src": f"fact:mv_na_{c.lower()}"}, {"w": word(c)[1]}, {"src": f"fact:mv_nb_{c.lower()}"}]} for c in (big, other)]
        K.setup(rows, nm, run.tables)
        K.OVERLAY = []
        try:
            svg = change_dots.draw({"data": data, "style": {"change_dots": COLUMN}})[0]
            overlay = K.OVERLAY
        finally:
            K.OVERLAY = None
        return svg, overlay

    def assert_clear(self, svg, overlay):
        boxes = first_layer_boxes(svg, overlay)
        self.assertEqual(first_layer_overlaps(boxes), [])
        # each per-line <text> stands at its own line's y (its tspan's)
        for ty, sy in re.findall(r'<text x="[0-9.]+" y="([0-9.]+)"[^>]*><tspan x="[0-9.]+" y="([0-9.]+)">', svg): self.assertEqual(ty, sy)
        return boxes

    def test_q4_shaped_notes_with_the_long_unit(self):
        svg, overlay = self.draw_noted(Q4, Q4_NAMES, "2016", "2024", "吨二氧化碳当量/人")
        self.assertTrue(any(o["text"].startswith("降幅最大") for o in overlay), "the fall note's words wrap to a line of their own")
        self.assert_clear(svg, overlay)

    def test_q1_shaped_notes(self):
        self.assert_clear(*self.draw_noted(Q1, Q1_NAMES, "2016", "2025", "%"))

    def test_an_even_longer_unit(self):
        self.assert_clear(*self.draw_noted(Q4, Q4_NAMES, "2016", "2024", "千克石油当量每千美元国内生产总值"))

    def test_words_per_line_keeps_each_line_at_its_own_y(self):
        rows, data, names = wb()
        rows.append({"src": "fact:x_long", "text": "15.5 吨二氧化碳当量/人"})
        K.setup(rows, names, run.tables)
        B = K.Boxes(300, 10 ** 6); K.OVERLAY = []
        try:
            svg, _, n = K.words(B, [{"w": "降幅最大，从 "}, {"src": "fact:x_long"}, {"w": " 降到 "}, {"src": "fact:x_long"}], "t", 10, 50, 14, "#000",
                                max_w=180, line_h=20, max_lines=4, per_line=True)
            overlay = K.OVERLAY
        finally:
            K.OVERLAY = None
        ys = [50 + 20 * i for i in range(n)]
        got = [float(y) for y in re.findall(r'<text x="[0-9.]+" y="([0-9.]+)"', svg)] + [o["y"] for o in overlay]
        self.assertEqual(sorted(got), ys)
        self.assertEqual(first_layer_overlaps(first_layer_boxes(svg, overlay)), [])


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, **style):
        rows, data, names = eu()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            change_dots.draw({"data": data, "style": {"change_dots": style}})

    def test_its_refusals(self):
        self.refuse("fewer than 4 rows", lambda d, r: d.__setitem__("rows", d["rows"][:3]))
        self.refuse("come twice", lambda d, r: d["rows"].append(dict(d["rows"][0])))
        self.refuse("are not codes", lambda d, r: d["rows"][0].__setitem__("code", "no good"))
        self.refuse("is not a series of the request", lambda d, r: d["rows"][0].__setitem__("a", "series:t/ZZ:2005:OBS_VALUE"))
        self.refuse("at one period", lambda d, r: d["rows"][0].__setitem__("b", d["rows"][0]["a"]))
        self.refuse("lacks a value's ledger entry", lambda d, r: d["rows"][0].pop("b_text"))
        self.refuse("other periods than the first row's", lambda d, r: d["rows"][1].__setitem__("a", d["rows"][1]["a"].replace("2005", "2006")) or r.append({"src": "series:t/FI:2006:OBS_VALUE", "table": "t", "dims": {"geo": "FI"}, "time": "2006", "value": 3.0}))
        self.refuse("needs the start and the end period entries", lambda d, r: d.__setitem__("periods", d["periods"][:1]))
        self.refuse("names a period no row's cell has", lambda d, r: d.__setitem__("periods", ["period:t:2005", "period:t:2005"]))
        self.refuse("accent is a list of at most two", lambda d, r: d.__setitem__("accent", ["SE", "FI", "AT"]))
        self.refuse("no row", lambda d, r: d.__setitem__("accent", ["ZZ"]))
        self.refuse("is no row", lambda d, r: d.__setitem__("ref", "ZZ"))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("共 9 行")))
        self.refuse("off its range", width=300)
        self.refuse("no knob", dots=1)

    def test_nothing_moved_is_refused(self):
        rows, data, names = build("t", {c: (v[0], v[0]) for c, v in EU.items()}, EU_NAMES, "2005", "2024", [])
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, "no row moved"):
            change_dots.draw({"data": data, "style": {}})

    def test_the_given_order_is_a_knob(self):
        svg = draw(eu(), sort="given")[0]
        self.assertEqual(re.findall(r'<line [^>]*data-code="([A-Z0-9_]+)"', svg), list(EU))

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "change_dots.py"), encoding="utf-8") as fh: src = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "世界银行", "欧盟", "能源"):
            self.assertNotIn(w, src, w)



def with_change(x, vals, unit=""):
    """The shape's two end notes each with its head said as the change (a column page, findings.column_change_notes): the name, the
    direction's words around the start period's entry and the change's size (fact:mv_ch_<code>, above 0, test-only text)."""
    rows, data, names, big, other = x
    for n in data["end_notes"]:
        c = n["code"]; a, b = vals[c]
        rows.append({"src": f"fact:mv_ch_{c.lower()}", "text": f"{abs(b - a):.1f}{unit}"})
        t = K.WD.WORDS["line.note.up" if b > a else "line.note.down"]
        head, at = [{"name": c}], 0
        for mo in re.finditer(r"\{(\w+)\}", t):
            if mo.start() > at: head.append({"w": t[at:mo.start()]})
            head += [{"w": " "}, {"src": data["periods"][0]} if mo[1] == "base" else {"src": f"fact:mv_ch_{c.lower()}"}]; at = mo.end()
        if at < len(t): head.append({"w": t[at:]})
        n["change"] = {"head": head, "a": f"fact:mv_ch_{c.lower()}"}
    return x


JUDGE_CMP = ["比", "高于", "低于", "倍", "超过", "多于", "少于", "相比", "是它", "为其", "平均", "第二", "上年", "去年", "前一年"]


class ChangeHeads(unittest.TestCase):
    """B2 (11-30): an end note with a "change" (a column page) prints that head on one line, marked for layer 1's comparison check: the
    leader and the head in a g[data-notes="change"], the head's one <text> data-cmp="change" with data-a its fact as printed, the name and
    the start period printed in it, the direction's words; the sentence under it outside the group. Where the head does not fit (the
    widened column would leave the plot under 200 px) the note is as before, unmarked. A note with no change draws as ever."""

    def marked(self, svg):
        return re.findall(r'<g data-notes="change">(.*?)</g>', svg, re.S)

    def test_two_shapes_print_the_change_heads_marked(self):
        for x, vals in ((with_change(extras(eu(), EU), EU), EU), (with_change(q5_x(), Q5), Q5)):
            rows, data = x[0], x[1]
            svg = draw_x(x, **COLUMN)[0]
            self.assertEqual(check_svg(svg), [])
            groups = self.marked(svg)
            self.assertEqual(len(groups), 2)
            for g, n in zip(groups, data["end_notes"]):
                self.assertIn("stroke-dasharray", g)   # the leader first: the judge reads the texts after it as one note
                texts = re.findall(r"<text\b([^>]*)>(.*?)</text>", g, re.S)
                self.assertEqual(len(texts), 1)
                attrs, body = texts[0]
                c = n["code"]
                self.assertIn(f'data-cmp="change" data-a="fact:mv_ch_{c.lower()}"', attrs)
                for src in (f"fact:mv_ch_{c.lower()}", data["periods"][0], K.name_row(c, "place")): self.assertIn(f'data-src="{src}"', body)
                up = vals[c][1] > vals[c][0]
                said = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", body))
                self.assertIn("比", said); self.assertIn("年增长" if up else "年下降", said); self.assertNotIn("年下降" if up else "年增长", said)
                shown = re.sub(r"<[^>]+>", "", body)
                self.assertRegex(shown, r"\d"); self.assertTrue(any(w in shown for w in JUDGE_CMP))
                # the head as the data had it is not printed; the sentence under it is, outside the group
                self.assertNotIn(f'data-src="fact:mv_d_{c.lower()}"', svg)
                outside = re.sub(r'<g data-notes="change">.*?</g>', "", svg, flags=re.S)
                self.assertIn(f'data-src="fact:mv_a_{c.lower()}"', outside)

    def test_a_head_that_does_not_fit_stays_as_before(self):
        x = with_change(extras(eu(), EU), EU, unit=" 吨二氧化碳当量每人每年的长单位")
        plain = extras(eu(), EU)
        for w in range(700, 480, -10):
            try: svg = draw_x(x, **dict(COLUMN, width=w))[0]
            except Refused: continue
            if not self.marked(svg): break
        else: self.fail("no width leaves the change heads unmarked")
        self.assertNotIn("data-cmp", svg); self.assertNotIn("data-notes", svg)
        self.assertEqual(svg, draw_x(plain, **dict(COLUMN, width=w))[0])   # the note as before, byte for byte

    def test_a_note_with_no_change_draws_as_ever(self):
        x = extras(eu(), EU)
        svg = draw_x(x, **COLUMN)[0]
        self.assertNotIn("data-notes", svg); self.assertNotIn("data-cmp", svg)
        self.assertIn('data-src="fact:mv_d_', svg)

    def test_a_change_that_does_not_print_its_fact_is_refused(self):
        x = with_change(extras(eu(), EU), EU)
        x[1]["end_notes"][0]["change"]["a"] = "fact:mv_d_se"
        K.setup(x[0], x[2], run.tables)
        with self.assertRaisesRegex(Refused, "does not print its fact"):
            change_dots.draw({"data": x[1], "style": {"change_dots": COLUMN}})

if __name__ == "__main__":
    unittest.main()
