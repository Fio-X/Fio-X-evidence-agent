"""Self-test of the dot-strip leaf (runtime/leaves_py/dot_strip.py) on two data shapes, with test-only ledger texts and words
(layer 1 writes the real ones: each row's values, the target, the simple averages and the ticks are its facts):
  - members x years: the 27 members' renewables share (a fetched table's rows, 2005 and 2025 copied as they are), one period
    row and two (the earlier a ghost row joined to the later), with the registered target and the members' simple average as rules;
  - group rows: the same members at 2025 in four sub-regions of the UN M49 standard (one member placed in no sub-region of the
    four is left out), one row per group, each group's simple average a tick, one member named.
  - the crowding rules (a field of 12 or more dots whose max / median is over 20 is drawn on a log axis with the scale said in a word; a strip
    of 40 dots or more that still touch becomes a beeswarm; a strip under both thresholds is drawn exactly as before: its svgs' hashes are pinned
    in fixtures/dot_strip-small-golden.json, taken from the leaf before the rules were added);
  - the bracket (data "bracket": two dots of one row, a rule between them with end ticks, a stem to a ledger fact's words): on both of
    the shapes above and on a third one of other magnitudes and unit (eight economies' tonnes per head at 2024, a ratio as the fact),
    at widths 520 and 1140 and label sizes 12 and 14, on one period row, on two and on a group's row.
Checks: one dot a member at its value's place; the lead dots in the accent and every other dot grey; the leaders' labels beside
their leaders and no two texts over each other; the target dashed and the average solid, each with its words; the average's
fixed word; the ghost row hollow and joined; every digit inside a marked ledger run; the refusals keep the leaf's rules; the
file holds no topic word. With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_dot_strip.py"""
import hashlib
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import dot_strip  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402
from words import WORDS  # noqa: E402

W = lambda t: [{"w": t}]
# nrg_ind_ren, nrg_bal REN, unit PC: the members' rows at 2005 and 2025 (2025 provisional), as fetched
REN = {"AT": (24.353, 44.2), "BE": (2.325, 14.9), "BG": (9.173, 22.7), "CY": (3.131, 21.5), "CZ": (7.113, 19.1), "DE": (7.167, 23.9),
       "DK": (15.955, 48.2), "EE": (17.478, 42.3), "EL": (7.277, 26.9), "ES": (8.444, 26.0), "FI": (28.814, 53.0), "FR": (9.272, 23.9),
       "HR": (23.691, 28.5), "HU": (6.931, 19.6), "IE": (2.822, 17.2), "IT": (7.549, 20.5), "LT": (16.768, 38.5), "LU": (1.402, 20.2),
       "LV": (32.264, 46.3), "MT": (0.123, 18.8), "NL": (2.478, 22.7), "PL": (6.867, 18.7), "PT": (19.523, 36.7), "RO": (17.571, 25.6),
       "SE": (39.982, 65.4), "SI": (19.809, 25.4), "SK": (6.36, 16.3)}
NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "CY": "Cyprus", "CZ": "Czechia", "DE": "Germany", "DK": "Denmark", "EE": "Estonia",
         "EL": "Greece", "ES": "Spain", "FI": "Finland", "FR": "France", "HR": "Croatia", "HU": "Hungary", "IE": "Ireland", "IT": "Italy",
         "LT": "Lithuania", "LU": "Luxembourg", "LV": "Latvia", "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal",
         "RO": "Romania", "SE": "Sweden", "SI": "Slovenia", "SK": "Slovakia"}
# UN M49 sub-regions of the members (the knowledge group's table; Cyprus is in Western Asia and left out here)
M49 = {"west": ["AT", "BE", "DE", "FR", "LU", "NL"], "east": ["BG", "CZ", "HU", "PL", "RO", "SK"],
       "north": ["DK", "EE", "FI", "IE", "LT", "LV", "SE"], "south": ["ES", "EL", "HR", "IT", "MT", "PT", "SI"]}
GROUP_WORDS = {"west": "Western Europe", "east": "Eastern Europe", "north": "Northern Europe", "south": "Southern Europe"}
T = "nrg_ind_ren"


def cell(c, y, v): return {"src": f"series:{T}/{c}:{y}:OBS_VALUE", "table": T, "dims": {"geo": c}, "time": y, "value": v}


def strip(periods=2, refs=True, lead=None, codes=None):
    """The members x years shape: rows, data, names."""
    codes = codes or list(REN)
    rows, out = [], []
    for c in codes:
        b, a = REN[c]
        rows += [cell(c, "2005", b), cell(c, "2025", a), {"src": f"fact:v25_{c.lower()}", "text": f"{a:.1f}"}, {"src": f"fact:v05_{c.lower()}", "text": f"{b:.1f}"}]
        r = {"code": c, "a": f"series:{T}/{c}:2025:OBS_VALUE", "a_text": f"fact:v25_{c.lower()}"}
        if periods == 2: r.update(b=f"series:{T}/{c}:2005:OBS_VALUE", b_text=f"fact:v05_{c.lower()}")
        out.append(r)
    mean = sum(REN[c][1] for c in codes) / len(codes)
    rows += [{"src": f"period:{T}:2005", "text": "2005"}, {"src": f"period:{T}:2025", "text": "2025"},
             {"src": "fact:target", "text": "42.5"}, {"src": "fact:mean25", "text": f"{mean:.1f}"}]
    rows += [{"src": f"fact:tick{v}", "text": str(v)} for v in (0, 20, 40, 60)]
    rows += [{"src": K.name_row(c, "place"), "text": NAMES[c]} for c in codes]
    data = {"title": W("Renewables share"), "unit": W("percent"), "rows": out,
            "periods": [f"period:{T}:2005", f"period:{T}:2025"] if periods == 2 else [f"period:{T}:2025"],
            "ticks": [f"fact:tick{v}" for v in (0, 20, 40, 60)], "footnote": W("The average is the simple average of the members, not weighted by consumption")}
    if refs: data["refs"] = [{"kind": "target", "text": "fact:target", "label": W("Target")}, {"kind": "mean", "text": "fact:mean25"}]
    if lead is not None: data["lead"] = lead
    return rows, data, {c: NAMES[c] for c in codes}


def grouped():
    """The group-rows shape: the members at 2025, one row per M49 sub-region, each group's simple average."""
    rows, out, groups = [], [], []
    for g, codes in M49.items():
        for c in codes:
            a = REN[c][1]
            rows += [cell(c, "2025", a), {"src": f"fact:v25_{c.lower()}", "text": f"{a:.1f}"}]
            out.append({"code": c, "a": f"series:{T}/{c}:2025:OBS_VALUE", "a_text": f"fact:v25_{c.lower()}", "group": g})
        rows.append({"src": f"fact:mean_{g}", "text": f"{sum(REN[c][1] for c in codes) / len(codes):.1f}"})
        groups.append({"id": g, "label": W(GROUP_WORDS[g]), "mean": f"fact:mean_{g}"})
    rows += [{"src": f"period:{T}:2025", "text": "2025"}, {"src": "fact:target", "text": "42.5"}]
    codes = [c for cs in M49.values() for c in cs]
    rows += [{"src": K.name_row(c, "place"), "text": NAMES[c]} for c in codes]
    data = {"title": W("Renewables share"), "unit": W("percent"), "rows": out, "periods": [f"period:{T}:2025"], "groups": groups,
            "refs": [{"kind": "target", "text": "fact:target", "label": W("Target")}], "lead": ["IE", "SE"],
            "footnote": W("A group average is the simple average of its members")}
    return rows, data, {c: NAMES[c] for c in codes}


def draw(shape, **style):
    rows, data, names = shape
    K.setup(rows, names, run.tables)
    return dot_strip.draw({"data": data, "style": {"dot_strip": style}})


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


def dots(svg, period=None):
    """{code: (cx, attrs)} of the later dots (or the earlier ones)."""
    out = {}
    for m in re.finditer(r'<circle cx="([0-9.]+)" cy="([0-9.]+)"([^>]*)data-code="([A-Z]+)"( data-period="earlier")?/>', svg):
        if bool(m.group(5)) == (period == "earlier"): out[m.group(4)] = (float(m.group(1)), float(m.group(2)), m.group(3))
    return out


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = {"one": draw(strip(periods=1)), "two": draw(strip(periods=2), periods=2), "two_narrow": draw(strip(periods=2), periods=2, width=560),
                   "groups": draw(grouped(), lead_set="given")}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"dot_strip-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_one_dot_a_member_at_its_value(self):
        for n in ("one", "two", "two_narrow"):
            got = dots(self.out[n][0])
            self.assertEqual(set(got), set(REN), n)
            order = sorted(REN, key=lambda c: (REN[c][1], c))
            xs = [got[c][0] for c in order]
            self.assertEqual(xs, sorted(xs), n)   # position = value
            self.assertEqual(len({got[c][1] for c in REN}), 1, n)   # one row

    def test_the_lead_dots_are_the_accent_and_every_other_dot_grey(self):
        lead = {"SE", "FI", "DK", "BE", "SK", "IE"}   # the three highest and the three lowest at 2025
        for n in ("one", "two"):
            got = dots(self.out[n][0])
            self.assertEqual({c for c, (_, _, a) in got.items() if "var(--accent)" in a}, lead, n)
            for c in set(REN) - lead: self.assertIn('fill="var(--t-sec)"', got[c][2])
            self.assertEqual(len(re.findall(r'data-leader="lead ', self.out[n][0])), 6, n)

    def test_the_target_is_dashed_and_the_average_solid_each_with_its_words(self):
        for n in ("one", "two", "two_narrow"):
            svg = self.out[n][0]
            self.assertRegex(svg, r'stroke-dasharray="5 4" data-rule="target"')
            # data-ref is the page check's mark for a table id: the browser writes a self-closed <line data-ref> back as an open
            # element, which the check then reads as a table id with no text and refuses the page ('"" is not a table the page names')
            self.assertNotIn("data-ref", svg, n)
            mean = re.findall(r'<line [^>]*data-rule="mean"[^>]*/>', svg)
            self.assertEqual(len(mean), 1 if n == "one" else 2, n)   # with two period rows the average's rule breaks over the earlier row
            self.assertTrue(all("dasharray" not in m for m in mean), n)
            self.assertIn(WORDS["dot.mean"], svg)
            self.assertIn('data-src="fact:mean25"', svg); self.assertIn('data-src="fact:target"', svg)
            self.assertNotIn("\u6b27\u76df", svg)   # the whole's name: the average is never called the whole
            # the target rule stands at 42.5 on the dots' scale: between Estonia (42.3) and Austria (44.2)
            x = float(re.search(r'<line x1="([0-9.]+)"[^>]*data-rule="target"', svg).group(1))
            got = dots(svg)
            self.assertLess(got["EE"][0], x); self.assertLess(x, got["AT"][0])

    def test_the_ghost_row_is_hollow_above_and_joined(self):
        svg = self.out["two"][0]
        early, late = dots(svg, "earlier"), dots(svg)
        self.assertEqual(set(early), set(REN))
        for c in REN:
            self.assertIn('fill="none"', early[c][2]); self.assertLess(early[c][1], late[c][1])
        self.assertEqual(len(re.findall(r"data-join=", svg)), 27)
        off = draw(strip(periods=2), periods=2, ghost_period="off")[0]
        self.assertEqual(re.findall(r"data-join=", off), [])
        self.assertTrue(all('fill="none"' not in a for _, _, a in dots(off, "earlier").values()))
        # a lead label prints the earlier value, then the later one
        self.assertRegex(svg, r'data-src="fact:v05_se">40\.0</tspan></tspan><tspan[^>]*> → </tspan><tspan[^>]*><tspan data-src="fact:v25_se">65\.4')

    def test_group_rows_each_with_its_average_tick(self):
        svg = self.out["groups"][0]
        got = dots(svg)
        self.assertEqual(set(got), {c for cs in M49.values() for c in cs})
        rows_y = [got[cs[0]][1] for cs in M49.values()]
        self.assertEqual(rows_y, sorted(rows_y)); self.assertEqual(len(set(rows_y)), 4)
        for g, cs in M49.items():
            self.assertEqual({got[c][1] for c in cs}, {got[cs[0]][1]}, g)
            self.assertIn(f'data-mean="{g}"', svg); self.assertIn(f'data-src="fact:mean_{g}"', svg)
        self.assertIn(WORDS["dot.group_mean"], svg)
        self.assertEqual({c for c, (_, _, a) in got.items() if "var(--accent)" in a}, {"IE", "SE"})

    def test_a_narrower_board_still_holds_every_label(self):
        svg, w, h = self.out["two_narrow"]
        self.assertEqual(w, 560); self.assertTrue(svg.startswith(f'<svg class="dot_strip" viewBox="0 0 560 {h}"'))

    def test_the_lead_set_knob(self):
        svg = draw(strip(periods=1), lead_set="top", lead_k=2)[0]
        self.assertEqual({c for c, (_, _, a) in dots(svg).items() if "var(--accent)" in a}, {"SE", "FI"})
        svg = draw(strip(periods=1, lead=["MT", "LU"]), lead_set="given")[0]
        self.assertEqual({c for c, (_, _, a) in dots(svg).items() if "var(--accent)" in a}, {"MT", "LU"})
        svg = draw(strip(periods=1), refs="target")[0]
        self.assertIn('data-rule="target"', svg); self.assertNotIn('data-rule="mean"', svg)

# ---------------------------------------------------------------- the bracket
# the World Bank shape: eight economies' tonnes of CO2 per head at 2024 (EN.GHG.CO2.PC.CE.AR5 as fetched, three places)
WB = {"BGD": 0.716, "BRA": 2.318, "CHN": 9.315, "IND": 2.174, "IDN": 2.865, "NGA": 0.567, "PAK": 0.812, "USA": 13.624}
WB_NAMES = {"BGD": "Bangladesh", "BRA": "Brazil", "CHN": "China", "IND": "India", "IDN": "Indonesia", "NGA": "Nigeria", "PAK": "Pakistan", "USA": "United States"}
T2 = "co2_pc"


def tonnes(lead=None):
    """The tonnes-per-head shape: one period, no rule, a ratio of the highest to the lowest as a ledger fact (13.624 / 0.567 = 24.03)."""
    rows, out = [], []
    for c, v in WB.items():
        rows += [{"src": f"series:{T2}/{c}:2024:OBS_VALUE", "table": T2, "dims": {"geo": c}, "time": "2024", "value": v},
                 {"src": f"fact:t_{c.lower()}", "text": f"{v:.1f}"}, {"src": K.name_row(c, "place"), "text": WB_NAMES[c]}]
        out.append({"code": c, "a": f"series:{T2}/{c}:2024:OBS_VALUE", "a_text": f"fact:t_{c.lower()}"})
    rows += [{"src": f"period:{T2}:2024", "text": "2024"}, {"src": "fact:times", "text": f"{WB['USA'] / WB['NGA']:.0f}"}]
    data = {"title": W("Emissions per head"), "unit": W("tonnes"), "rows": out, "periods": [f"period:{T2}:2024"], "lead": lead or ["USA", "NGA", "CHN"]}
    return rows, data, dict(WB_NAMES)


GAP = {"from": "MT", "to": "SE", "text": [{"w": "gap "}, {"src": "fact:gap"}, {"w": " points"}]}
TIMES = {"from": "NGA", "to": "USA", "text": [{"src": "fact:times"}, {"w": " times"}]}


def bracketed(shape, br, extra=()):
    rows, data, names = shape
    rows = rows + [{"src": "fact:gap", "text": f"{REN['SE'][1] - REN['MT'][1]:.1f}"}] + list(extra)
    return rows, {**data, "bracket": br, "footnote": W("Simple average")}, names


def text_boxes(svg):
    """[(x0, y0, x1, y1, text)] of every <text> as the first layer measures it (wbkit.text_box), the width its text's own."""
    out = []
    for m in re.finditer(r'<text x="([0-9.]+)" y="([0-9.]+)" font-size="([0-9.]+)" text-anchor="(\w+)"[^>]*>(.*?)</text>', svg):
        x, y, sz = float(m.group(1)), float(m.group(2)), float(m.group(3))
        t = re.sub(r"<[^>]+>", "", m.group(5))
        out.append(K.text_box(x, y, sz, K.tw(t, sz), m.group(4)) + (t,))
    return out


def leaders(svg):
    """[(tag, x, y0, y1)] of the leader lines (vertical)."""
    return [(m.group(5), float(m.group(1)), min(float(m.group(2)), float(m.group(4))), max(float(m.group(2)), float(m.group(4))))
            for m in re.finditer(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)" stroke="var\(--t-sec\)" stroke-width="0.8" data-leader="([^"]*)"', svg)]


class Bracket(unittest.TestCase):
    SHAPES = (("members", lambda: bracketed(strip(periods=1), GAP), dict(lead_k=2), ("MT", "SE")),
              ("tonnes", lambda: tonnes_with(TIMES), dict(lead_set="given"), ("NGA", "USA")))
    WIDTHS, SIZES = (520, 1140), (12, 14)

    def drawn_all(self):
        for name, mk, style, (lo, hi) in self.SHAPES:
            for w in self.WIDTHS:
                for sz in self.SIZES:
                    yield name, w, sz, lo, hi, draw(mk(), width=w, size=sz, **style)

    def test_the_rule_stands_between_its_two_dots_on_their_row(self):
        for name, w, sz, lo, hi, (svg, _, _) in self.drawn_all():
            got = dots(svg); r = 4.5
            m = re.search(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)"[^>]*data-bracket="([A-Z]+)-([A-Z]+)"', svg)
            self.assertIsNotNone(m, (name, w, sz))
            x1, y1, x2, y2 = (float(m.group(i)) for i in range(1, 5))
            self.assertEqual((m.group(5), m.group(6)), (lo, hi))
            self.assertAlmostEqual(x1, got[lo][0] + r + 1, delta=0.11); self.assertAlmostEqual(x2, got[hi][0] - r - 1, delta=0.11)
            self.assertAlmostEqual(y1, got[lo][1], delta=0.11); self.assertAlmostEqual(y2, got[hi][1], delta=0.11)
            self.assertEqual(got[lo][1], got[hi][1])   # one row
            self.assertEqual(len(re.findall(r"data-bracket-end=", svg)), 2)

    def test_its_words_carry_a_ledger_fact_and_every_digit_is_a_ledger_run(self):
        for name, w, sz, lo, hi, (svg, _, _) in self.drawn_all():
            self.assertEqual(check_svg(svg), [], (name, w, sz))
            fact = "fact:gap" if name == "members" else "fact:times"
            self.assertRegex(svg, rf'data-src="{fact}">[0-9.]+</tspan>', (name, w, sz))
            self.assertEqual(len(re.findall(r'data-leader="bracket"', svg)), 1)

    def test_the_bracket_s_stem_ends_short_of_its_words_and_meets_no_text_or_line(self):
        """(12-07, the real path stopped on it: the bake reads a stem that runs into a text's box as a text on a line, `2.8 <times> x line`.) The label is
        centred on its stem, so the stem stops at the label's near edge: no text box (inset 2 px, as the bake's check insets it) meets the stem, and the
        stem crosses no other line (rule, leader, bracket rule) but the row it starts from."""
        for name, w, sz, lo, hi, (svg, _, _) in self.drawn_all():
            stem = next(l for l in leaders(svg) if l[0] == "bracket")
            _, x, y0, y1 = stem
            for b in text_boxes(svg):
                self.assertFalse(b[0] + 2 < x + 0.4 and x - 0.4 < b[2] - 2 and y0 < b[3] - 2 and b[1] + 2 < y1, (name, w, sz, b[4]))
            for tag, x2, a, c in leaders(svg):
                if tag != "bracket": self.assertGreater(abs(x2 - x), 1.5, (name, w, sz, tag))

    def test_every_text_is_inside_and_none_overlaps_another_or_a_leader(self):
        for name, w, sz, lo, hi, (svg, W_, H) in self.drawn_all():
            boxes = text_boxes(svg)
            self.assertTrue(boxes)
            for i, a in enumerate(boxes):
                self.assertGreaterEqual(a[0], -0.5, (name, w, sz, a[4])); self.assertLessEqual(a[2], W_ + 0.5, (name, w, sz, a[4]))
                self.assertGreaterEqual(a[1], -0.5, (name, w, sz, a[4])); self.assertLessEqual(a[3], H + 0.5, (name, w, sz, a[4]))
                for b in boxes[i + 1:]:
                    self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (name, w, sz, a[4], b[4]))
            # a leader meets no text but the label it ends at, and no two leaders overlap
            lds = leaders(svg)
            for tag, x, y0, y1 in lds:
                hit = [b for b in boxes if b[0] - 1 < x < b[2] + 1 and y0 < b[3] and b[1] < y1]
                self.assertLessEqual(len(hit), 1, (name, w, sz, tag, [b[4] for b in hit]))
                for t2, x2, a0, a1 in lds:
                    if t2 != tag and abs(x - x2) < 3: self.assertFalse(max(y0, a0) < min(y1, a1), (name, w, sz, tag, t2))

    def test_the_stem_keeps_clear_of_the_rules(self):
        svg = draw(bracketed(strip(periods=1), GAP), lead_k=2)[0]
        stem = next(x for t, x, _, _ in leaders(svg) if t == "bracket")
        for m in re.finditer(r'<line x1="([0-9.]+)"[^>]*data-rule="', svg): self.assertGreaterEqual(abs(float(m.group(1)) - stem), 3)

    def test_a_stem_whose_middle_falls_on_a_rule_moves_along_the_span(self):
        # Hungary (19.6) to Sweden (65.4): the span's middle is 42.5, where the target's rule stands
        for w in (520, 1140):
            svg = draw(bracketed(strip(periods=1), {**GAP, "from": "HU"}), lead_k=2, width=w)[0]
            stem = next(x for t, x, _, _ in leaders(svg) if t == "bracket")
            rule = float(re.search(r'<line x1="([0-9.]+)"[^>]*data-rule="target"', svg).group(1))
            got = dots(svg)
            self.assertGreaterEqual(abs(stem - rule), 3, w)
            self.assertTrue(got["HU"][0] < stem < got["SE"][0], w)   # still between its two dots
            self.assertEqual(check_svg(svg), [], w)

    def test_two_period_rows_bracket_the_later_row_and_groups_the_groups_own(self):
        svg = draw(bracketed(strip(periods=2), GAP), periods=2, lead_k=2, width=1140)[0]
        late = dots(svg)
        m = re.search(r'<line x1="[0-9.]+" y1="([0-9.]+)"[^>]*data-bracket="MT-SE"', svg)
        self.assertAlmostEqual(float(m.group(1)), late["MT"][1], delta=0.11)
        self.assertEqual(check_svg(svg), [])
        rows, data, names = grouped()
        rows = rows + [{"src": "fact:gap", "text": "x"}]
        rows[-1]["text"] = f"{REN['SE'][1] - REN['IE'][1]:.1f}"
        data = {**data, "bracket": {"from": "IE", "to": "SE", "text": [{"w": "gap "}, {"src": "fact:gap"}]}}
        svg = draw((rows, data, names), lead_set="given")[0]
        got = dots(svg)
        m = re.search(r'<line x1="[0-9.]+" y1="([0-9.]+)"[^>]*data-bracket="IE-SE"', svg)
        self.assertAlmostEqual(float(m.group(1)), got["IE"][1], delta=0.11)
        self.assertEqual(check_svg(svg), [])

    def test_a_strip_without_a_bracket_draws_none_of_it(self):
        svg = draw(strip(periods=1))[0]
        self.assertNotIn("data-bracket", svg)


def tonnes_with(br):
    rows, data, names = tonnes()
    return rows, {**data, "bracket": br, "footnote": W("Per head")}, names


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, shape=None, **style):
        rows, data, names = shape or strip(periods=1)
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            dot_strip.draw({"data": data, "style": {"dot_strip": style}})

    def test_its_refusals(self):
        self.refuse("fewer than 4 rows", lambda d, r: d.__setitem__("rows", d["rows"][:3]))
        self.refuse("come twice", lambda d, r: d["rows"].append(dict(d["rows"][0])))
        self.refuse("are not codes", lambda d, r: d["rows"][0].__setitem__("code", "no good"))
        self.refuse("is not a series of the request", lambda d, r: d["rows"][0].__setitem__("a", f"series:{T}/ZZ:2025:OBS_VALUE"))
        self.refuse("lacks its value's ledger entry", lambda d, r: d["rows"][0].pop("a_text"))
        self.refuse("lacks its earlier cell", lambda d, r: d["rows"][0].pop("b"), shape=strip(periods=2), periods=2)
        self.refuse("is not its row's period", lambda d, r: d.__setitem__("periods", [f"period:{T}:2005"]))
        # a lead code that is no row
        self.refuse("lead names \\['ZZ'\\], no row", lambda d, r: d.__setitem__("lead", ["SE", "ZZ"]), lead_set="given")
        self.refuse("lead_set is 'both', not given", lambda d, r: d.__setitem__("lead", ["SE"]))
        # a ref with no ledger text, a target with no words, a mean the leaf would have to name otherwise, a mean that is no average
        self.refuse("names no text", lambda d, r: d["refs"][0].pop("text"))
        self.refuse("names no text", lambda d, r: d["refs"][1].__setitem__("text", ""))
        self.refuse("is not in the request's ledger", lambda d, r: d["refs"][0].__setitem__("text", "fact:nowhere"))
        self.refuse("label is not a list of segments", lambda d, r: d["refs"][0].pop("label"))
        self.refuse("the mean ref takes no label", lambda d, r: d["refs"][1].__setitem__("label", W("Average")))
        self.refuse("not the simple average", lambda d, r: d["refs"][1].__setitem__("text", "fact:target"))
        self.refuse("is of no kind", lambda d, r: d["refs"][0].__setitem__("kind", "median"))
        self.refuse("the whole ref names no cell", lambda d, r: d["refs"].append({"kind": "whole", "text": "fact:target", "label": W("Whole")}))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("27 members")))
        self.refuse("no knob", dots=1)
        self.refuse("off its range", width=300)
        # groups
        self.refuse("takes no groups", shape=grouped(), lead_set="given", periods=2)
        self.refuse("in no group", lambda d, r: d["rows"][0].__setitem__("group", "nowhere"), shape=grouped(), lead_set="given")
        self.refuse("group south's mean prints", lambda d, r: d["groups"][3].__setitem__("mean", "fact:mean_north"), shape=grouped(), lead_set="given")

    def test_the_bracket_refusals(self):
        br = lambda **kw: (lambda d, r: d.__setitem__("bracket", {**GAP, **kw}))
        base = bracketed(strip(periods=1), GAP)
        for want, edit in (("bracket names \\['ZZ'\\], no row", br(to="ZZ")),
                           ("spans one row twice", br(to="MT")),
                           ("bracket is {from, to, text, linear_only\\?}", lambda d, r: d.__setitem__("bracket", {"from": "MT", "to": "SE"})),
                           ("holds no ledger entry", br(text=W("wide gap"))),
                           ("hold a digit", br(text=W("gap 51"))),
                           ("given as a ledger source", br(text="fact:gap")),
                           ("is not in the request's ledger", br(text=[{"src": "fact:nowhere"}])),
                           ("under 2 dot radii", br(**{"from": "BG", "to": "NL"}))):   # Bulgaria and the Netherlands both print 22.7
            rows, data, names = bracketed(strip(periods=1), GAP)
            edit(data, rows); K.setup(rows, names, run.tables)
            with self.assertRaisesRegex(Refused, want):
                dot_strip.draw({"data": data, "style": {"dot_strip": {"lead_k": 2}}})
        # two groups' rows
        rows, data, names = grouped()
        rows = rows + [{"src": "fact:gap", "text": "1"}]
        data = {**data, "bracket": {"from": "IE", "to": "DE", "text": [{"src": "fact:gap"}]}}
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, "stand in two groups"):
            dot_strip.draw({"data": data, "style": {"dot_strip": {"lead_set": "given"}}})
        # words wider than the board find no place
        rows, data, names = bracketed(strip(periods=1), {**GAP, "text": [{"w": "a gap that runs on and on and on and on and on and on and on and on and on and on "}, {"src": "fact:gap"}]})
        K.setup(rows, names, run.tables)
        # (12-07) the bracket is left out then, whole (rule, ticks, stem and words), and the picture is drawn; it is no refusal
        svg = dot_strip.draw({"data": data, "style": {"dot_strip": {"width": 480, "lead_k": 2}}})[0]
        self.assertNotIn("data-bracket", svg); self.assertNotIn('data-leader="bracket"', svg); self.assertNotIn("a gap that runs", svg)

    def test_overlapping_labels_are_refused(self):
        # every member named, one tier a side: the labels of the crowded middle cannot all find a free place
        self.refuse("finds no free tier", lambda d, r: d.__setitem__("lead", list(REN)[:12]), lead_set="given", levels=1)

    def test_too_narrow_is_refused(self):
        # the width's floor is 480 px: the plot falls under 240 px when the row labels are long
        rows, data, names = grouped()
        data["groups"][0]["label"] = W("A group whose name runs on and on and on and on and on and on and on")
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, "too narrow"):
            dot_strip.draw({"data": data, "style": {"dot_strip": {"width": 480, "lead_set": "given"}}})

    def test_the_average_is_named_in_the_tables_scope_word(self):
        """(12-06) the mean ref's word follows the table's scope (findings.scoped_word): Eurostat's members are member states, the World Bank's
        are economies, an unknown place dimension names neither; a word that is no dot.mean variant is refused."""
        import findings as FN
        for dim, want, no in (("geo", "\u6210\u5458\u56fd\u7b80\u5355\u5e73\u5747", None), ("country", "\u7ecf\u6d4e\u4f53\u7b80\u5355\u5e73\u5747", "\u6210\u5458"),
                              ("other", "\u6210\u5458\u7b80\u5355\u5e73\u5747", "\u6210\u5458\u56fd"), (None, "\u6210\u5458\u7b80\u5355\u5e73\u5747", "\u6210\u5458\u56fd")):
            FN.set_noun(dim)
            shape = strip(periods=1)
            shape[1]["refs"][1]["word"] = FN.scoped_word("dot.mean")
            svg = draw(shape)[0]
            self.assertEqual(WORDS[FN.scoped_word("dot.mean")], want, dim)
            self.assertIn(want, svg, dim)
            if no: self.assertNotIn(no, svg, dim)
            self.assertNotIn("\u6210\u5458\u56fd", WORDS[FN.scoped_word("dot.legend_plain")]) if dim not in ("geo",) else None
            for k in FN.SCOPED_WORDS:
                self.assertIn(FN.scoped_word(k), WORDS)
                if dim != "geo": self.assertNotIn("\u6210\u5458\u56fd", WORDS[FN.scoped_word(k)], (dim, k))
        FN.set_noun("geo")
        shape = strip(periods=1); shape[1]["refs"][1]["word"] = "dot.group_mean"
        with self.assertRaisesRegex(Refused, "no variant of dot.mean"): draw(shape)

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "dot_strip.py"), encoding="utf-8") as fh: src = fh.read().lower()
        for w in ("renewable", "solar", "wind", "energy", "eurostat", "\u6b27\u76df", "\u80fd\u6e90", "\u53ef\u518d\u751f"):
            self.assertNotIn(w, src, w)
        self.assertEqual(WORDS["dot.mean"], "\u6210\u5458\u56fd\u7b80\u5355\u5e73\u5747")   # the members' simple average, as decided


# ---------------------------------------------------------------- the crowding rules
T4 = "crowd"
R_PX = 4.5   # the dot radius (the knob's default)


def code(i):
    """A code of three capital letters (the dots' data-code is letters only): AAA, AAB, ..."""
    return chr(65 + i // 676 % 26) + chr(65 + i // 26 % 26) + chr(65 + i % 26)


def crowd(vals, ticks=(), lead=2):
    """A made-up field of dots (no topic: codes C00..., values as given; a one-period strip with ticks as facts), for the rules that read the field's shape."""
    rows, out = [], []
    for i, v in enumerate(vals):
        c = code(i)
        rows += [{"src": f"series:{T4}/{c}:2024:OBS_VALUE", "table": T4, "dims": {"geo": c}, "time": "2024", "value": v},
                 {"src": f"fact:c_{c.lower()}", "text": f"{v:.1f}"}, {"src": K.name_row(c, "place"), "text": f"Member {i}"}]
        out.append({"code": c, "a": f"series:{T4}/{c}:2024:OBS_VALUE", "a_text": f"fact:c_{c.lower()}"})
    rows += [{"src": f"period:{T4}:2024", "text": "2024"}] + [{"src": f"fact:ct{t}", "text": str(t)} for t in ticks]
    data = {"title": W("A field"), "unit": W("units"), "rows": out, "periods": [f"period:{T4}:2024"], "ticks": [f"fact:ct{t}" for t in ticks]}
    return rows, data, {code(i): f"Member {i}" for i in range(len(vals))}


def lcg(n, seed=7):
    """n fixed pseudo-random numbers in [0, 1) (a linear congruential generator: the same on every machine)."""
    x, out = seed, []
    for _ in range(n):
        x = (1103515245 * x + 12345) % 2 ** 31
        out.append(x / 2 ** 31)
    return out


def spread(svg):
    """[(cx, cy)] of every dot of the svg."""
    return [(float(m.group(1)), float(m.group(2))) for m in re.finditer(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="4.5"[^>]*data-code=', svg)]


def closest(pts):
    return min(((xa - xb) ** 2 + (ya - yb) ** 2) ** 0.5 for i, (xa, ya) in enumerate(pts) for xb, yb in pts[i + 1:])


# small strips of today's shapes, drawn by the leaf as it stood before the crowding rules; fixtures/dot_strip-small-golden.json holds their svgs' sha256
SMALL = {"one": lambda: draw(strip(periods=1)), "two": lambda: draw(strip(periods=2), periods=2), "two_narrow": lambda: draw(strip(periods=2), periods=2, width=560),
         "groups": lambda: draw(grouped(), lead_set="given"), "members_bracket": lambda: draw(bracketed(strip(periods=1), GAP), lead_k=2),
         "tonnes_bracket": lambda: draw(tonnes_with(TIMES), lead_set="given", width=520, size=14), "tonnes": lambda: draw(tonnes(), lead_set="given")}


def small_hashes():
    return {n: hashlib.sha256(mk()[0].encode("utf-8")).hexdigest() for n, mk in SMALL.items()}


class Crowding(unittest.TestCase):
    def test_a_strip_of_many_touching_dots_is_a_beeswarm_no_dot_touches_another_and_it_stays_within_the_cap(self):
        vals = [round(100 * u, 1) for u in lcg(120)]
        self.assertLess(dot_strip.skew_of(vals), dot_strip.SKEW_LOG)   # no skew: the swarm alone
        rows, data, names = crowd(vals, ticks=(0, 50, 100))
        self.assertGreater(len(vals), dot_strip.SWARM_MIN)
        svg, w, h = draw((rows, data, names), lead_k=2)
        pts = spread(svg)
        self.assertEqual(len(pts), 120)
        # before: on one line the dots touch (the share of touching axis neighbours is over the line's threshold)
        line = [(x, 0.0) for x, _ in pts]
        self.assertGreater(dot_strip.overlap_share(line, R_PX), dot_strip.OVERLAP_MAX)
        # after: they leave the line only as far as they must; none touches another, the strip is as tall as the cap lets
        self.assertLess(dot_strip.overlap_share(pts, R_PX), dot_strip.OVERLAP_MAX)
        self.assertGreaterEqual(closest(pts), 2 * R_PX)
        ys = [y for _, y in pts]
        self.assertLessEqual(max(ys) - min(ys), 2 * dot_strip.SWARM_CAP)
        self.assertGreater(max(ys) - min(ys), 4 * R_PX)   # it did spread
        self.assertEqual(check_svg(svg), [])
        self.assertNotIn(WORDS["dot.log_axis"], svg)   # no skew: a linear axis, no word about a scale
        # every dot is still at its value's place: x in value order
        got = dots(svg); order = sorted(range(120), key=lambda i: (vals[i], i))
        xs = [got[code(i)][0] for i in order]
        self.assertEqual(xs, sorted(xs))

    def test_a_heavy_skew_runs_on_a_log_axis_and_says_so_in_a_word(self):
        vals = [round(1.5 * 1.18 ** i, 2) for i in range(29)] + [round(1.5 * 1.18 ** 14 * 60, 2)]   # 30 dots, the largest 60 times the median
        self.assertGreater(dot_strip.skew_of(vals), dot_strip.SKEW_LOG)
        rows, data, names = crowd(vals, ticks=(1, 10, 100, 1000))
        svg, w, h = draw((rows, data, names), lead_k=2)
        self.assertIn(WORDS["dot.log_axis"], svg)
        self.assertEqual(check_svg(svg), [])
        got = dots(svg)
        xs = [got[code(i)][0] for i in sorted(range(30), key=lambda i: (vals[i], i))]
        self.assertEqual(xs, sorted(xs))
        # equal ratios stand equally far apart (a log axis): the dots 4 steps apart are as far as any other 4 steps, to a pixel
        gaps = [xs[i + 4] - xs[i] for i in range(20)]
        self.assertLess(max(gaps) - min(gaps), 1.0)
        # the bulk of the field (all but the largest) fills most of the line, as a straight axis would not let it
        self.assertGreater(xs[-2] - xs[0], 0.6 * (xs[-1] - xs[0]))
        # the log axis is no swarm for a strip of 30: its dots keep one line
        self.assertEqual(len({y for _, y in spread(svg)}), 1)
        # a field with a zero or a negative value cannot stand on a log axis: straight, no word
        for bad in (0.0, -3.0):
            rows, data, names = crowd([bad] + vals[1:], ticks=(0, 400, 800))
            svg2 = draw((rows, data, names), lead_k=2)[0]
            self.assertNotIn(WORDS["dot.log_axis"], svg2, bad)
        # a mild skew (as a field of unemployment rates has) stays straight
        mild = [round(2 + 0.3 * i, 1) for i in range(30)]
        self.assertLess(dot_strip.skew_of(mild), dot_strip.SKEW_LOG)
        self.assertNotIn(WORDS["dot.log_axis"], draw(crowd(mild, ticks=(0, 5, 10)), lead_k=2)[0])
        # a short field (under the log floor) with a heavy skew is read dot by dot: straight, no word
        few = [1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 200.0]
        self.assertGreater(dot_strip.skew_of(few), dot_strip.SKEW_LOG); self.assertLess(len(few), dot_strip.LOG_MIN)
        self.assertNotIn(WORDS["dot.log_axis"], draw(crowd(few, ticks=(0, 100, 200)), lead_k=2)[0])

    def test_a_share_of_the_span_bracket_is_left_out_on_a_log_axis_and_stands_on_a_linear_one(self):
        """bracket.linear_only: its words are a share of the axis's span, which only a linear axis draws true; two fields of different size and skew."""
        gap = lambda hi, lo: {"from": code(lo), "to": code(hi), "text": [{"w": "share "}, {"src": "fact:gap"}], "linear_only": True}
        for n, base, ticks in ((30, 1.18, (1, 10, 100, 1000)), (14, 1.5, (1, 10, 100, 1000))):
            log_vals = [round(1.5 * base ** i, 2) for i in range(n - 1)] + [round(1.5 * base ** (n // 2) * 60, 2)]
            lin_vals = [round(10 + 3 * i, 1) for i in range(n)]
            for vals, is_log, tk in ((log_vals, True, ticks), (lin_vals, False, (10, 30, 50))):
                rows, data, names = crowd(vals, ticks=tk)
                rows = rows + [{"src": "fact:gap", "text": "21%"}]
                data = {**data, "bracket": gap(n - 1, 0), "lead": [code(0), code(n - 1)]}
                svg = draw((rows, data, names), lead_set="given")[0]
                self.assertEqual((WORDS["dot.log_axis"] in svg), is_log, (n, is_log))
                self.assertEqual("data-bracket" in svg, not is_log, (n, is_log))
                self.assertEqual("fact:gap" in svg, not is_log, (n, is_log))
                self.assertEqual(check_svg(svg), [])
        with self.assertRaises(Refused): draw(bracketed(strip(periods=1), {**GAP, "linear_only": "yes"}), lead_k=2)

    def test_a_skewed_and_crowded_field_takes_both_rules(self):
        vals = sorted(round(1.5 * 1.1 ** (i * 0.5) * (1 + u), 2) for i, u in enumerate(lcg(150, 3)))
        vals[-1] = round(vals[75] * 70, 2)
        self.assertGreater(dot_strip.skew_of(vals), dot_strip.SKEW_LOG)
        svg = draw(crowd(vals, ticks=(1, 10, 100, 1000)), lead_k=2)[0]
        pts = spread(svg)
        self.assertEqual(len(pts), 150)
        self.assertIn(WORDS["dot.log_axis"], svg)
        self.assertLess(dot_strip.overlap_share(pts, R_PX), dot_strip.OVERLAP_MAX)
        self.assertGreaterEqual(closest(pts), 2 * R_PX)
        ys = [y for _, y in pts]
        self.assertLessEqual(max(ys) - min(ys), 2 * dot_strip.SWARM_CAP)
        self.assertEqual(check_svg(svg), [])

    def test_a_small_strip_is_drawn_byte_for_byte_as_before_the_rules(self):
        with open(os.path.join(HERE, "fixtures", "dot_strip-small-golden.json"), encoding="utf-8") as fh: want = json.load(fh)
        self.assertEqual(small_hashes(), want)

    def test_the_measures(self):
        self.assertEqual(dot_strip.skew_of([1, 2, 3, 4, 100]), 100 / 3)
        self.assertEqual(dot_strip.skew_of([2, 4, 6, 8]), 8 / 5)
        self.assertIsNone(dot_strip.skew_of([-1, 0, 0, 5])); self.assertIsNone(dot_strip.skew_of([]))
        self.assertEqual(dot_strip.overlap_share([(0, 0), (3, 0), (50, 0)], 4.5), 0.5)
        self.assertEqual(dot_strip.overlap_share([(0, 0)], 4.5), 0.0)
        # the swarm: dots on one spot stand in a column no two touching, the pinned ones on the line
        dy = dot_strip.swarm([10.0] * 6, 4.5, pinned=[2])
        self.assertEqual(dy[2], 0.0)
        pts = [(10.0, d) for d in dy]
        self.assertGreaterEqual(closest(pts), 9.0)


if __name__ == "__main__":
    unittest.main()
