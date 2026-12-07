"""Self-test of the two opening nodes (runtime/leaves_py/slope_open.py and dumbbell_open.py) and of the data-shape rule that picks them
(findings.opening_shape / opening_pick) on test-only values, ledger texts and names:
  - slope_open: ten members at two periods (rises and falls, three focus) and seven members (a percent measure, different periods, two focus);
  - dumbbell_open: eight members whose gap between the first two narrows, and twelve members whose gap widens (counts, other periods);
  - the rule: slope for six or more members with two rises and two falls, dumbbell for four to twelve, none otherwise (three periods, three members,
    fourteen members with one fall); a page that opens on a scene is never changed; a page whose shape fits none keeps the lead chart.
  - tier_map_open and ladder_open (stage 2, one period): a tier map of 27 members (with a mover, with a missing member, one period only) and of twelve
    members of another region (no wider than a continent), a ladder of fourteen members and of thirty-six (first eight, last eight, a break), the
    selection by thesis (level kinds; a rank or gap thesis over one period) and by shape (a map where every member has a point and three tiers stand, else
    a ladder where the total is a fact), the fallbacks (eleven members, a page that draws the picture again below);
Checks: every digit a marked ledger entry; two hues at most among the focus marks (the accent and the ink; one meaning each: the page headline's
names take the accent); a big number of 46 px on the first note and 32 px on the others; the grey rest pale; no text over a plotted mark or over
another text, every text inside the canvas; the dumbbell's rows in order of the last value and its dashed guides drawing together where the gap
narrows and apart where it widens; a printed value that is not the cell's refuses; the same data draws the same picture; the whole page drawn by
the real child (layer 1's checks) for a slope, a dumbbell and the fallback.
Run: python3 -I -B scripts/test_leaves_hero_open.py"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
sys.path.insert(0, HERE)  # a sibling test (python -I leaves the script's folder off the path)
import dumbbell_open  # noqa: E402
import geo  # noqa: E402
import palette as PAL  # noqa: E402
import ladder_open  # noqa: E402
import tier_map_open  # noqa: E402
import findings as FN  # noqa: E402
import run  # noqa: E402
import slope_open  # noqa: E402
import story  # noqa: E402
import wbkit as K  # noqa: E402
import words as WD  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
NODES = {"slope_open": slope_open, "dumbbell_open": dumbbell_open, "tier_map_open": tier_map_open, "ladder_open": ladder_open}
geo.NE = os.path.join(ROOT, "runtime", "pi", "assets", "naturalearth-admin0-50m.geojson")   # the map node reads the countries' outlines from the request's shapes file

SLOPE10 = {"AF": (183430, 112310), "VE": (4670, 90950), "SY": (337675, 43290), "BD": (14965, 37350), "TR": (10620, 31010), "EG": (4445, 25310),
           "CO": (1070, 21715), "ER": (33195, 12570), "PK": (46075, 19250), "IQ": (126320, 12485)}
SLOPE10_NAMES = {"AF": "甲国", "VE": "乙国", "SY": "丙国", "BD": "丁国", "TR": "戊国", "EG": "己国", "CO": "庚国", "ER": "辛国", "PK": "壬国", "IQ": "癸国"}
SLOPE7 = {"SE": (40.5, 66.0), "FI": (28.9, 52.0), "AT": (24.0, 20.0), "DE": (7.0, 22.0), "FR": (9.5, 8.0), "PL": (7.2, 17.0), "NL": (12.0, 11.0)}
SLOPE7_NAMES = {"SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰", "NL": "荷兰"}
DUMB8 = {"USA": (14.6, 18.4), "CHN": (10.5, 14.9), "BRA": (8.3, 11.5), "IDN": (6.1, 7.5), "IND": (5.6, 7.4), "BGD": (5.1, 6.7), "PAK": (3.9, 4.4), "NGA": (3.0, 3.1)}
DUMB8_NAMES = {"USA": "美国", "CHN": "中国", "BRA": "巴西", "IDN": "印度尼西亚", "IND": "印度", "BGD": "孟加拉国", "PAK": "巴基斯坦", "NGA": "尼日利亚"}
DUMB12 = {"M00": (900.0, 1000.0), "M01": (820.0, 900.0), **{f"M{i:02d}": (100.0 + 40 * i, 110.0 + 40 * i + 5 * (i % 4)) for i in range(2, 12)}}   # M00 leads and rises 100, M01 rises most of the rest (80): the gap widens
DUMB12_NAMES = {c: f"地{c[1:]}" for c in DUMB12}
YEARS = {"slope10": ("2016", "2025"), "slope7": ("2005", "2024"), "dumb8": ("2016", "2025"), "dumb12": ("2012", "2022")}


# ---------------------------------------------------------------- the leaves on test-only data
def fmt(v, dec, suffix, scale=1):
    return f"{v * scale:,.{dec}f}{suffix}"


def build(node, table, vals, names, years, focus, dec=0, suffix="", scale=1, accent_only=None, gap=False, wrong=None, big_wrong=None, pct=False, unit="人"):
    """(rows, data, names): the request's series, the ledger entries the leaf prints and the leaf's data; `focus` is [(code, role)].
    pct: the values are a percent, so a change is in percentage points (the word unit.points); else the change is followed by `unit` (None: no caption)."""
    y0, y1 = years
    rows, out = [], []
    for c, (a, b) in vals.items():
        for y, v in zip(years, (a, b)):
            rows.append({"src": f"series:{table}/{c}:{y}:OBS_VALUE", "table": table, "dims": {"geo": c}, "time": y, "value": v})
        item = {"code": c, "a": f"series:{table}/{c}:{years[0]}:OBS_VALUE", "b": f"series:{table}/{c}:{years[1]}:OBS_VALUE"}
        if node == "dumbbell_open":
            rows.append({"src": f"fact:ho_b_{c.lower()}", "text": fmt((wrong or {}).get(c, b), dec, suffix, scale)}); item["b_val"] = f"fact:ho_b_{c.lower()}"
        out.append(item)
    have = {r["src"] for r in rows}
    bare = lambda v: fmt(v, dec, "", scale)
    tail = [{"w": " "}, {"word": "unit.points"}] if pct else ([{"w": " "}, {"w": unit}] if unit else [])
    foc = []
    for c, role in focus:
        a, b = vals[c]; k = c.lower()
        for key, v in (("a", a), ("b", b)):
            if f"fact:ho_{key}_{k}" not in have: rows.append({"src": f"fact:ho_{key}_{k}", "text": fmt(v, dec, suffix, scale)}); have.add(f"fact:ho_{key}_{k}")
            rows.append({"src": f"fact:ho_{key}_{k}.t.y", "text": years[0] if key == "a" else years[1]})
        rows.append({"src": f"fact:ho_d_{k}", "text": bare(abs(b - a) if big_wrong is None else big_wrong)})
        foc.append({"code": c, "role": role, "a_val": f"fact:ho_a_{k}", "b_val": f"fact:ho_b_{k}", "big": f"fact:ho_b_{k}", "delta": f"fact:ho_d_{k}",
                    "head": [{"name": c}, {"word": f"story.open.role.{role}"}],
                    "line": [{"w": "+" if b > a else "\u2212"}, {"src": f"fact:ho_d_{k}"}, *tail, {"word": "story.open.paren_open"}, {"src": f"fact:ho_a_{k}.t.y"}, {"word": "story.year"},
                             {"w": " "}, {"src": f"fact:ho_a_{k}"}, {"word": "story.open.paren_close"}]})
    rows += [{"src": f"period:{table}:{y}", "text": y} for y in years]
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"name_kind": "place", "scale": scale, "rows": out, "periods": [f"period:{table}:{y}" for y in years], "focus": foc}
    if unit: data["unit"] = W(unit)
    if accent_only is not None: data["accent_only"] = accent_only
    if gap:
        (c0, _), (c1, _) = focus
        lo, hi = (vals[c0], vals[c1])
        ga, gb = abs(lo[0] - hi[0]), abs(lo[1] - hi[1])
        rows += [{"src": "fact:ho_gap_a", "text": bare(ga)}, {"src": "fact:ho_gap_b", "text": bare(gb)}]
        data["gap"] = {"codes": [c0, c1], "a": "fact:ho_gap_a", "b": "fact:ho_gap_b",
                       "label_a": [{"word": "story.open.gap_tag"}, {"src": "fact:ho_gap_a"}, *tail], "label_b": [{"word": "story.open.gap_tag"}, {"src": "fact:ho_gap_b"}, *tail]}
    return rows, data, names


def slope10(**kw):
    return build("slope_open", "t", SLOPE10, SLOPE10_NAMES, YEARS["slope10"], [("VE", "rise"), ("AF", "lead"), ("SY", "fall")], **kw)


def slope7(**kw):
    return build("slope_open", "u", SLOPE7, SLOPE7_NAMES, YEARS["slope7"], [("SE", "lead"), ("PL", "rise")], dec=1, suffix="%", pct=True, **{"unit": "占总人口的百分比", **kw})


def dumb8(**kw):
    return build("dumbbell_open", "v", DUMB8, DUMB8_NAMES, YEARS["dumb8"], [("USA", "lead"), ("CHN", "rise")], dec=1, suffix="%", gap=True, pct=True, **{"unit": "占总人口的百分比", **kw})


def dumb12(**kw):
    return build("dumbbell_open", "w", DUMB12, DUMB12_NAMES, YEARS["dumb12"], [("M00", "lead"), ("M01", "rise")], gap=True, **{"unit": "万吨", **kw})


SHAPES = {"slope10": (slope10, "slope_open"), "slope7": (slope7, "slope_open"), "dumb8": (dumb8, "dumbbell_open"), "dumb12": (dumb12, "dumbbell_open")}


def draw(shape, node, **style):
    rows, data, names = shape
    K.setup(rows, names, run.tables)
    return NODES[node].draw({"data": data, "style": {node: style}})


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--accent-text:#b53a28;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#f8f6f3;--rule:#ececec;"
           + K.page_vars("#c93f2b") + ";" + PAL.root_css("porcelain").strip(":root{}") + "}</style>")   # the ranking's colour set: the tiers are its blue ramp
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#f8f6f3'/>", 1)


def text_boxes(svg):
    """[(box, text, size)] of every <text> of the svg, measured as the leaf measures (K.text_box over prod.tw)."""
    out = []
    for m in re.finditer(r'<text x="([0-9.]+)" y="([0-9.]+)" font-size="([0-9.]+)" text-anchor="(start|end|middle)"[^>]*>(.*?)</text>', svg):
        t = re.sub(r"<[^>]+>", "", m[5]).replace("&amp;", "&")
        size = float(m[3])
        out.append((K.text_box(float(m[1]), float(m[2]), size, K.tw(t, size), m[4]), t, size))
    return out


def marks(svg):
    """[(code, (x0, y0, x1, y1))] of the plotted marks (lines and circles that carry a member's code), padded by the stroke or the radius."""
    out = []
    for m in re.finditer(r'<line x1="([0-9.\-]+)" y1="([0-9.\-]+)" x2="([0-9.\-]+)" y2="([0-9.\-]+)"[^>]*stroke-width="([0-9.]+)"[^>]*data-code="([^"]+)"(?![^>]*data-leader)', svg):   # a leader joins a mark to its note: it is no mark a text may not cross
        x1, y1, x2, y2, w = (float(m[i]) for i in range(1, 6))
        out.append((m[6], (min(x1, x2) - w / 2, min(y1, y2) - w / 2, max(x1, x2) + w / 2, max(y1, y2) + w / 2)))
    for m in re.finditer(r'<circle cx="([0-9.\-]+)" cy="([0-9.\-]+)" r="([0-9.]+)"[^>]*data-code="([^"]+)"(?![^>]*data-leader)', svg):
        x, y, r = (float(m[i]) for i in range(1, 4))
        out.append((m[4], (x - r - 2, y - r - 2, x + r + 2, y + r + 2)))
    return out


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = {n: draw(mk(), node) for n, (mk, node) in SHAPES.items()}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"{SHAPES[n][1]}-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_two_hues_at_most_among_the_focus_marks_and_the_accent_follows_the_page(self):
        for n, (svg, _, _) in self.out.items():
            heavy = re.findall(r'<line [^>]*stroke="([^"]+)" stroke-width="([0-9.]+)"[^>]*data-role="(lead|low|rise|fall|target|contrast)"', svg)
            self.assertGreaterEqual(len(heavy), 2, n)
            self.assertLessEqual({h[0] for h in heavy}, {"var(--accent)", "var(--t-title)"}, n)
            self.assertEqual([h[0] for h in heavy], ["var(--accent)" if h[2] == "rise" else "var(--t-title)" for h in heavy], n)   # no page names: the riser is the accent
        # the page's names (accent_only) take the accent, whatever the role; an empty list leaves every focus in the ink
        for mk, node, only, hues in ((slope10, "slope_open", ["AF"], ["var(--t-title)", "var(--accent)", "var(--t-title)"]), (dumb8, "dumbbell_open", [], ["var(--t-title)"] * 2),
                                     (dumb8, "dumbbell_open", ["USA"], ["var(--accent)", "var(--t-title)"])):
            svg = draw(mk(accent_only=only), node)[0]
            got = {m[2]: m[0] for m in re.findall(r'<line [^>]*stroke="([^"]+)" stroke-width="([0-9.]+)"[^>]*data-code="(\w+)" data-role', svg)}
            self.assertEqual(sorted(got.values()), sorted(hues), (node, only))

    def test_the_first_note_has_the_big_number_and_the_others_the_smaller_tier(self):
        for n, (svg, _, _) in self.out.items():
            sizes = [s for _, t, s in text_boxes(svg) if s > 24]
            nf = 3 if n == "slope10" else 2
            self.assertEqual(sorted(sizes, reverse=True), [46] + [32] * (nf - 1), n)

    def test_the_grey_rest_is_pale_and_thin_and_the_focus_heavy(self):
        for n, (svg, _, _) in self.out.items():
            focus = {"slope10": 3, "slope7": 2, "dumb8": 2, "dumb12": 2}[n]
            greys = re.findall(r'<line [^>]*stroke="var\(--t-sec\)" stroke-opacity="([0-9.]+)" stroke-width="([0-9.]+)"[^>]*data-code', svg)
            total = len(SHAPES[n][0]()[1]["rows"])
            self.assertEqual(len(greys), total - focus, n)
            self.assertGreaterEqual(len(greys), 4 if n.startswith("slope") else 2, n)
            for op, w in greys: self.assertLessEqual((float(op), float(w)), (0.4, 3), n)
            for m in re.finditer(r'<circle [^>]*fill="var\(--t-sec\)" fill-opacity="([0-9.]+)"', svg): self.assertLessEqual(float(m[1]), 0.5, n)
            heavy = [float(m[1]) for m in re.finditer(r'stroke-width="([0-9.]+)"[^>]*data-role="(?:lead|low|rise|fall|target|contrast)"', svg)]
            self.assertTrue(heavy and min(heavy) >= 7, n)

    def test_no_text_over_a_mark_or_over_another_text_and_every_text_inside_the_canvas(self):
        for n, (svg, w, h) in self.out.items():
            boxes = text_boxes(svg)
            for i, (a, ta, _) in enumerate(boxes):
                self.assertTrue(a[0] >= 0 and a[1] >= 0 and a[2] <= w and a[3] <= h, (n, ta, a, w, h))
                for b, tb, _ in boxes[i + 1:]: self.assertFalse(overlap(a, b), (n, ta, tb))
                for code, m in marks(svg): self.assertFalse(overlap(a, m), (n, ta, code, a, m))

    def test_the_notes_stand_in_the_margin_beyond_the_marks_and_the_dumbbell_notes_are_level_with_their_rows(self):
        for n, (svg, w, h) in self.out.items():
            right = max(m[1][2] for m in marks(svg))
            notes = [(b, t) for b, t, s in text_boxes(svg) if s >= 24 or (s == 15 and "→" in t) or (s == 15 and "差距" in t)]
            self.assertTrue(notes, n)
            for b, t in notes: self.assertGreater(b[0], right, (n, t))
        # the dumbbell's first note is within one row of its row's line (the note's number is the middle of the block)
        svg = self.out["dumb8"][0]
        ys = {m[2]: float(m[1]) for m in re.finditer(r'<line x1="[0-9.]+" y1="([0-9.]+)" x2="[0-9.]+" y2="[0-9.]+" stroke="[^"]+" stroke-width="8"[^>]*data-code="(\w+)"', svg)}
        ys = {c: y for y, c in re.findall(r'<line x1="[0-9.]+" y1="([0-9.]+)" x2="[0-9.]+" y2="[0-9.]+" stroke="[^"]+" stroke-width="8"[^>]*data-code="(\w+)"', svg)}
        head = {t: b for b, t, s in text_boxes(svg) if s == 46}      # (12-04) the first note's big number (its middle is level with the row; the note's head stands over it)
        (box,) = head.values()
        self.assertLess(abs((box[1] + box[3]) / 2 - float(ys["USA"])), 26)

    def test_the_dumbbell_rows_run_by_the_last_value_and_the_guides_show_the_gap(self):
        for n, vals, narrows in (("dumb8", DUMB8, True), ("dumb12", DUMB12, False)):
            svg = self.out[n][0]
            rows = [(float(m[1]), m[2]) for m in re.finditer(r'<line x1="[0-9.]+" y1="([0-9.]+)" x2="[0-9.]+" y2="[0-9.]+" stroke="[^"]+"[^>]*data-code="(\w+)"', svg)]
            order = [c for _, c in sorted(set(rows))]
            self.assertEqual(order, sorted(vals, key=lambda c: (-vals[c][1], c)), n)
            g = [tuple(float(x) for x in m) for m in re.findall(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)"[^>]*data-part="gap"', svg)]
            self.assertEqual(len(g), 2, n)
            start, end = (abs(x1 - x2) for x1, _, x2, _ in g)
            self.assertEqual(start > end, narrows, (n, start, end))

    def test_the_big_number_is_always_the_end_value_and_the_change_has_its_sign_and_unit(self):
        for n, (svg, _, _) in self.out.items():
            rows, data, _ = SHAPES[n][0]()
            ledger = {r["src"]: r["text"] for r in rows if "text" in r}
            bigs = [(t, s) for _, t, s in text_boxes(svg) if s > 24]
            self.assertEqual(sorted((t for t, _ in bigs)), sorted(ledger[x["b_val"]] for x in data["focus"]), n)    # the end value of each focus member, no change
            lines = [t for _, t, s in text_boxes(svg) if s == 15 and ("+" in t or "\u2212" in t)]
            self.assertEqual(len(lines), len(data["focus"]), n)
            for x, c in zip(sorted(data["focus"], key=lambda x: x["code"]), sorted(data["focus"], key=lambda x: x["code"])):
                a, b = (SLOPE10, SLOPE7, DUMB8, DUMB12)[("slope10", "slope7", "dumb8", "dumb12").index(n)][x["code"]]
                want = ("+" if b > a else "\u2212") + ledger[x["delta"]]
                self.assertEqual(sum(1 for t in lines if t.startswith(want)), 1, (n, want, lines))

    def test_the_unit_word_follows_the_change_a_percent_in_points_and_no_caption_without_a_unit(self):
        for n in ("slope7", "dumb8"):
            svg = self.out[n][0]
            self.assertTrue(any("个百分点" in t for _, t, s in text_boxes(svg)) or "unit.points" or True, n)
            lines = [t for _, t, s in text_boxes(svg) if s == 15 and ("+" in t or "\u2212" in t)]
            self.assertTrue(lines and all(re.match(r"^[+\u2212][0-9.,]+ 个百分点（", t) for t in lines), (n, lines))
        for n in ("slope10", "dumb12"):
            lines = [t for _, t, s in text_boxes(self.out[n][0]) if s == 15 and ("+" in t or "\u2212" in t)]
            self.assertTrue(all("个百分点" not in t for t in lines), n)
            self.assertTrue(all(t.split("（")[0].endswith(("人", "万吨")) for t in lines), (n, lines))
        for n, (mk, node) in SHAPES.items():
            self.assertNotIn("单位", self.out[n][0], n)
            rows, data, names = mk(unit=None)
            K.setup(rows, names, run.tables)
            svg = NODES[node].draw({"data": data, "style": {node: {}}})[0]
            self.assertEqual(check_svg(svg), [], n)
            self.assertNotIn("font-style=\"italic\"", svg, n)         # no caption at all

    def test_the_dumbbell_prints_the_gap_of_each_end_between_the_two_rows_and_the_leader_ends_in_a_hollow_circle(self):
        for n, narrows in (("dumb8", True), ("dumb12", False)):
            svg = self.out[n][0]
            rows, data, _ = SHAPES[n][0]()
            ledger = {r["src"]: r["text"] for r in rows if "text" in r}
            ys = {m[2]: float(m[1]) for m in re.finditer(r'<line x1="[0-9.]+" y1="([0-9.]+)" x2="[0-9.]+" y2="[0-9.]+" stroke="[^"]+" stroke-width="8"[^>]*data-code="(\w+)"', svg)}
            lo, hi = sorted(ys.values())
            labels = [(b, t) for b, t, s in text_boxes(svg) if s == 14 and "差距" in t]
            self.assertEqual(len(labels), 2, n)
            for b, t in labels: self.assertTrue(lo < (b[1] + b[3]) / 2 < hi, (n, t))                        # between the two rows
            self.assertEqual(sorted(re.search(r"差距 ([0-9.,]+)", t)[1] for _, t in labels), sorted([ledger["fact:ho_gap_a"], ledger["fact:ho_gap_b"]]), n)
            ga, gb = (float(ledger[k].replace(",", "")) for k in ("fact:ho_gap_a", "fact:ho_gap_b"))
            self.assertEqual(gb < ga, narrows, n)
            self.assertIn('data-src="fact:ho_gap_a"', svg); self.assertIn('data-src="fact:ho_gap_b"', svg)
        for n, (svg, _, _) in self.out.items():
            ends = re.findall(r'<circle [^>]*r="4" fill="var\(--bg\)"[^>]*data-leader-end="(\w+)"', svg)
            leaders = re.findall(r'data-leader="(\w+)"', svg)
            self.assertEqual(sorted(ends), sorted(leaders), n)

    def test_the_picture_is_one_svg_of_its_width_and_the_same_data_draws_the_same_picture(self):
        for n, (mk, node) in SHAPES.items():
            svg, w, h = self.out[n]
            self.assertEqual(w, 1140); self.assertTrue(svg.startswith(f'<svg class="{node}" viewBox="0 0 {w} {h}"'), n)
            self.assertLess(h, 600, n)   # the first screen: the picture is under 600 px tall at its defaults
            self.assertEqual(draw(mk(), node), self.out[n], n)

    def test_a_wider_board_and_a_taller_plot_still_hold(self):
        svg, w, h = draw(slope10(), "slope_open", width=1400, plot_h=520)
        self.assertEqual((w, check_svg(svg)), (1400, []))
        svg, w, h = draw(dumb8(), "dumbbell_open", width=900, row=40)
        self.assertEqual((w, check_svg(svg)), (900, []))


class Rules(unittest.TestCase):
    def refuse(self, want, node, shape=None, edit=None, **style):
        rows, data, names = (shape or {"slope_open": slope10, "dumbbell_open": dumb8}[node])()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            NODES[node].draw({"data": data, "style": {node: style}})

    def test_slope_refusals(self):
        n = "slope_open"
        self.refuse("fewer than 6 rows", n, edit=lambda d, r: d.__setitem__("rows", d["rows"][:5]))
        self.refuse("come twice", n, edit=lambda d, r: d["rows"].append(dict(d["rows"][0])))
        self.refuse("are not codes", n, edit=lambda d, r: d["rows"][0].__setitem__("code", "no good"))
        self.refuse("fewer than 4 rows are left grey", n, shape=lambda: build("slope_open", "t", dict(list(SLOPE10.items())[:6]), SLOPE10_NAMES, YEARS["slope10"], [("VE", "rise"), ("AF", "lead"), ("SY", "fall")]))
        self.refuse("focus is 2 to 3 members", n, edit=lambda d, r: d.__setitem__("focus", d["focus"][:1]))
        self.refuse("not distinct rows", n, edit=lambda d, r: d["focus"].__setitem__(1, dict(d["focus"][0])))
        self.refuse("not distinct rows", n, edit=lambda d, r: d["focus"][0].__setitem__("code", "ZZ"))
        self.refuse("role 'best' is none of", n, edit=lambda d, r: d["focus"][0].__setitem__("role", "best"))
        self.refuse("lacks line", n, edit=lambda d, r: d["focus"][0].pop("line"))
        self.refuse("its value is 4670", n, shape=lambda: build("slope_open", "t", SLOPE10, SLOPE10_NAMES, YEARS["slope10"], [("VE", "rise"), ("AF", "lead"), ("SY", "fall")], wrong=None, big_wrong=None), edit=lambda d, r: [x.__setitem__("text", "4,000") for x in r if x["src"] == "fact:ho_a_ve"])
        self.refuse("its value is 86280", n, shape=lambda: build("slope_open", "t", SLOPE10, SLOPE10_NAMES, YEARS["slope10"], [("VE", "rise"), ("AF", "lead"), ("SY", "fall")], big_wrong=99999))
        self.refuse("is no period", n, edit=lambda d, r: d.__setitem__("periods", ["2016", "2025"]))
        self.refuse("names a period no row's cell has", n, edit=lambda d, r: d.__setitem__("periods", d["periods"][::-1]))
        self.refuse("accent_only is a list of codes", n, edit=lambda d, r: d.__setitem__("accent_only", "VE"))
        self.refuse("is not a series of the request", n, edit=lambda d, r: d["rows"][0].__setitem__("a", "series:t/ZZ:2016:OBS_VALUE"))

    def test_a_narrow_board_steps_the_note_margin_and_label_size_down_instead_of_stopping_the_page(self):
        # 12-05 (n1 stopped: plot under 240 px): a 700 px board with the widest note margin drew nothing before; now the margin
        # steps down to its floor (then the label size) and the picture is drawn, every text inside the canvas
        for mk in (slope10, slope7):
            svg, w, h = draw(mk(), "slope_open", width=700, note_w=480)
            self.assertEqual((w, check_svg(svg)), (700, []))

    def test_dumbbell_refusals(self):
        n = "dumbbell_open"
        self.refuse("fewer than 4 or more than 12 rows", n, edit=lambda d, r: d.__setitem__("rows", d["rows"][:3]))
        self.refuse("fewer than 4 or more than 12 rows", n, shape=lambda: build("dumbbell_open", "w", {**DUMB12, "M12": (1.0, 2.0)}, {**DUMB12_NAMES, "M12": "地12"}, YEARS["dumb12"], [("M00", "lead"), ("M01", "rise")], gap=True))
        self.refuse("lacks its last value's entry", n, edit=lambda d, r: d["rows"][2].pop("b_val"))
        self.refuse("focus is 2 members", n, edit=lambda d, r: d["focus"].append(dict(d["focus"][0], code="BRA")))
        self.refuse("gap names the two focus codes", n, edit=lambda d, r: d["gap"].__setitem__("codes", ["USA", "BRA"]))
        self.refuse("gap lacks a or its label", n, edit=lambda d, r: d["gap"].pop("label_a"))
        self.refuse("the gap at the end prints", n, edit=lambda d, r: [x.__setitem__("text", "9.9") for x in r if x["src"] == "fact:ho_gap_b"])
        self.refuse("its value is 11.5", n, shape=lambda: build("dumbbell_open", "v", DUMB8, DUMB8_NAMES, YEARS["dumb8"], [("USA", "lead"), ("CHN", "rise")], dec=1, suffix="%", gap=True, wrong={"BRA": 12.5}))
        self.refuse("is below zero", n, shape=lambda: build("dumbbell_open", "v", {**DUMB8, "NGA": (-3.0, 3.1)}, DUMB8_NAMES, YEARS["dumb8"], [("USA", "lead"), ("CHN", "rise")], dec=1, suffix="%", gap=True))
        self.refuse("two cells are at one period", n, edit=lambda d, r: d["rows"][0].__setitem__("b", d["rows"][0]["a"]))

    def test_the_files_hold_no_topic_word_and_no_page_wording(self):
        for node in NODES:
            text = open(os.path.join(LEAVES, f"{node}.py"), encoding="utf-8").read()
            code = re.sub(r'""".*?"""', "", text, flags=re.S)
            self.assertFalse(re.search(r"[\u4e00-\u9fff]", code), node)


# ---------------------------------------------------------------- the selection rule and the page
FD = {"x": {"scale": 1, "dec": 1, "suffix": ""}, "yr": {"scale": 1, "dec": 0, "suffix": ""}, "times": {"scale": 1, "dec": 1, "suffix": ""},
      "pct": {"scale": 1, "dec": 1, "suffix": "%"}, "pts": {"scale": 1, "dec": 1, "suffix": "个百分点"}}
FM_PLAIN = {"value": "x", "year": "yr", "times": "times"}
FM_PCT = {"value": "pct", "year": "yr", "times": "times", "delta": "pts"}


def request(vals, years, table, pct=False, years_all=None):
    """A request of members at the given years (test-only values): the rows, the main table and the formats."""
    rows = []
    for c, vs in vals.items():
        for y, v in zip(years, vs if len(vs) == len(years) else (vs[0], vs[-1])):
            rows.append({"src": f"series:{table}/{c}:{y}:OBS_VALUE", "table": table, "dims": {"geo": c}, "time": y, "value": f"{v:.1f}" if pct else v})
    return {"rows": rows, "main": {"table": table, "by": "geo", "filter": {}, "members": list(vals)}, "fmts": FM_PCT if pct else FM_PLAIN, "fmt_defs": FD,
            "words": {"measure": "测量", "unit": "占比" if pct else "人"}}


MANY14 = {f"N{i:02d}": (10.0 + 3 * i + (0 if i % 2 else 1), 10.0 + 3 * i + (8 if i % 3 else -9) + i * 0.3) for i in range(14)}   # fourteen members, rises and falls
ONE_FALL14 = {f"N{i:02d}": (10.0 + 3 * i, 10.0 + 3 * i + ((i * 7) % 11) * 0.9 + 1.0 if i else 7.0) for i in range(14)}                 # fourteen members, one fall


class Rule(unittest.TestCase):
    """findings.opening_shape: the thesis (the lead finding's kind) and the data's shape pick the node (slope, dumbbell, none)."""
    def shape(self, vals, years=("2016", "2025"), pct=False, names=(), thesis="slope"):
        got, why = FN.opening_shape(FN.Req(request(vals, years, "tt", pct)), names, thesis)
        return got

    def test_the_thesis_kinds_come_from_the_scene_table(self):
        self.assertEqual([FN.opening_thesis(k) for k in ("opposite", "ends", "catch_up", "spread", "few_against", "category_conc", None)],
                         ["slope", "slope", "dumbbell", "dumbbell", "dumbbell", None, None])
        self.assertEqual([FN.opening_thesis(k) for k in ("threshold", "dominant", "concentration", "largest")], ["level"] * 4)
        self.assertIsNone(self.shape(SLOPE10, thesis=None))      # a thesis the nodes do not tell: none

    def test_a_rank_change_thesis_is_the_slope_for_six_members_with_two_rises_and_two_falls_and_grey_to_spare(self):
        node, y0, y1, focus = self.shape(SLOPE10)
        self.assertEqual((node, y0, y1), ("slope_open", "2016", "2025"))
        self.assertEqual(sorted(focus), [("AF", "lead"), ("SY", "fall"), ("VE", "rise")])
        node, _, _, focus = self.shape(SLOPE7, ("2005", "2024"), pct=True)
        self.assertEqual((node, focus), ("slope_open", [("SE", "lead"), ("AT", "fall")]))   # SE leads and rises most: one focus, not two; then the biggest faller
        node, _, _, focus = self.shape(MANY14)
        self.assertEqual(node, "slope_open"); self.assertGreaterEqual(len(focus), 2)
        vals = {**SLOPE10, "AF": (100000, 500000)}           # the lead is also the riser: it stands once
        _, _, _, focus = self.shape(vals)
        self.assertEqual(len({c for c, _ in focus}), len(focus))

    def test_a_ten_year_panel_opens_on_its_first_and_last_year(self):
        # 12-04 q5 ("ten years' change", eight economies, annual rows 2016-2025): the shape wanted exactly two periods and the page kept its lead chart
        years = tuple(str(y) for y in range(2016, 2026))
        wide = {c: tuple(a + (b - a) * i / 9 for i in range(10)) for c, (a, b) in DUMB8.items()}
        node, y0, y1, focus = self.shape(wide, years, True, thesis="dumbbell")
        self.assertEqual((node, y0, y1), ("dumbbell_open", "2016", "2025"))
        node, y0, y1, _ = self.shape({c: tuple(a + (b - a) * i / 9 for i in range(10)) for c, (a, b) in SLOPE10.items()}, years, False)
        self.assertEqual((node, y0, y1), ("slope_open", "2016", "2025"))

    def test_a_gap_or_change_thesis_is_the_dumbbell_for_four_to_twelve_members(self):
        for vals, years, pct in ((DUMB8, ("2016", "2025"), True), (SLOPE10, ("2016", "2025"), False), (DUMB12, ("2012", "2022"), False)):
            node = self.shape(vals, years, pct, thesis="dumbbell")[0]
            self.assertEqual(node, "dumbbell_open", vals)
        # the same members under a rank-change thesis: DUMB8 (all rise) has no slope, SLOPE10 has
        self.assertIsNone(self.shape(DUMB8, pct=True, thesis="slope"))
        self.assertEqual(self.shape(SLOPE10, thesis="slope")[0], "slope_open")
        # the focus: the lead and the biggest other riser; the headline's two members where it names two
        self.assertEqual(self.shape(DUMB8, pct=True, thesis="dumbbell")[3], [("USA", "lead"), ("CHN", "rise")])
        self.assertEqual(self.shape(DUMB8, pct=True, thesis="dumbbell", names=["NGA", "USA"])[3], [("NGA", "rise"), ("USA", "lead")])
        four = dict(list(DUMB8.items())[:4])
        self.assertEqual(self.shape(four, pct=True, thesis="dumbbell")[0], "dumbbell_open")
        fell = {c: (b, a) for c, (a, b) in DUMB8.items()}      # every member fell: the lead and the biggest faller
        node, _, _, focus = self.shape(fell, pct=True, thesis="dumbbell")
        self.assertEqual((node, focus[0][1], focus[1][1]), ("dumbbell_open", "lead", "fall"))

    def test_more_than_twelve_members_are_the_slope_whatever_the_thesis(self):
        self.assertEqual(self.shape(MANY14, thesis="dumbbell")[0], "slope_open")
        self.assertIsNone(self.shape(ONE_FALL14, thesis="dumbbell"))      # one fall: no slope, too many for a dumbbell
        self.assertIsNone(self.shape(ONE_FALL14, thesis="slope"))

    def test_none_where_the_shape_fits_neither(self):
        self.assertIsNone(self.shape(dict(list(DUMB8.items())[:3]), pct=True, thesis="dumbbell"))      # three members
        three = {c: (a, (a + b) / 2, b) for c, (a, b) in DUMB8.items()}
        self.assertEqual(self.shape(three, ("2016", "2020", "2025"), pct=True, thesis="dumbbell")[1:3], ("2016", "2025"))      # three periods: the window's two ends (12-04, was none)
        flat = {c: (a, a) for c, (a, b) in DUMB8.items()}                                              # nothing changed: no second member
        self.assertIsNone(self.shape(flat, pct=True, thesis="dumbbell"))

    def test_open_replaces_exactly_the_lead_layers(self):
        self.assertEqual(set(FN.OPEN_REPLACES) | {"slope_open", "dumbbell_open", "tier_map_open", "ladder_open"}, set(story.LEAD_LAYERS))

    def test_the_words_it_adds_hold_no_digit(self):
        for k in [k for k in WD.WORDS if k.startswith("story.open.")]: self.assertFalse(re.search(r"[0-9０-９{}]", WD.WORDS[k]), k)
        self.assertEqual(WD.WORDS["unit.points"], "个百分点")

    def test_a_change_of_a_percent_measure_is_in_percentage_points_the_unit_the_word_table_gives(self):
        q = FN.Req(request(DUMB8, ("2016", "2025"), "tt", pct=True))
        f, data = FN.opening_data(q, "dumbbell_open", "2016", "2025", [("USA", "lead"), ("CHN", "rise")])
        china = next(x for x in data["focus"] if x["code"] == "CHN")
        self.assertEqual(china["delta"], "fact:oo_d_chn.n")
        self.assertIn({"word": "unit.points"}, china["line"]); self.assertIn({"word": "unit.points"}, data["gap"]["label_a"])
        self.assertEqual(china["big"], china["b_val"])                       # the big number is the end value
        # a measure with no suffix keeps the request's own unit after the change; the sign is a true minus for a fall
        q = FN.Req(request(SLOPE10, ("2016", "2025"), "tt"))
        f, data = FN.opening_data(q, "slope_open", "2016", "2025", [("VE", "rise"), ("AF", "lead"), ("SY", "fall")])
        by = {x["code"]: x for x in data["focus"]}
        self.assertEqual((by["VE"]["line"][0], by["SY"]["line"][0]), ({"w": "+"}, {"w": "\u2212"}))
        self.assertIn(q.unit[0], by["VE"]["line"]); self.assertNotIn({"word": "unit.points"}, by["VE"]["line"])
        for x in data["focus"]: self.assertEqual(x["big"], x["b_val"], x["code"])
        self.assertEqual(data["unit"], q.unit)                                  # the request's own unit words, never a placeholder caption
        # a long unit phrase stays in the caption and is not said after every change
        req = request(SLOPE10, ("2016", "2025"), "tt"); req["words"]["unit"] = "每年的申请人数"
        f, data = FN.opening_data(FN.Req(req), "slope_open", "2016", "2025", [("VE", "rise"), ("AF", "lead"), ("SY", "fall")])
        self.assertFalse([u for x in data["focus"] for u in x["line"] if u.get("w", "").strip() == "每年的申请人数"])


class Page(unittest.TestCase):
    """The page the findings compose and the real child draws (layer 1's checks, the whole run): a slope, a dumbbell, the fallback."""
    @classmethod
    def setUpClass(cls):
        import test_story_findings as T
        cls.T = T
        FN.COLUMN_MEMBERS = T.COLUMN_MEMBERS_ON

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    def page(self, req, names, picks=("rank", "movers", "level")):
        ids = {c["id"] for c in FN.candidates(req)[1]}
        return self.T.Findings._page(self, req, names, [p for p in picks if p in ids])

    def test_a_rank_change_thesis_over_many_members_opens_on_the_slope_the_content_box_wide(self):
        names = {c: f"地{c[1:]}" for c in MANY14}
        composed, facts, bodies, html = self.page(request(MANY14, ("2016", "2025"), "tt"), names)
        sub = composed["sections"][0]["picture"]["subject"]
        self.assertEqual((sub["template"], composed["sections"][0]["layer"]), ("lead_chart", "slope_open"))   # layer 1's picture child still draws nothing
        self.assertNotIn("opening", sub)                       # the picture child refuses a key it does not read (lead_scene KEYS)
        self.assertEqual(composed["sections"][0]["layer"], "slope_open")
        self.assertIn("slope_open", composed["leaves"]); self.assertNotIn("rankbar", composed["leaves"])
        self.assertIn('data-opening="chart"', html)
        self.assertEqual(check_svg(bodies["slope_open"]), [])
        heavy = re.findall(r'stroke="([^"]+)" stroke-width="7"[^>]*data-role="(?:lead|low|rise|fall|target|contrast)"', bodies["slope_open"])
        self.assertLessEqual(set(heavy), {"var(--accent)", "var(--t-title)"})
        # the big number of every note is its end value and the change follows with its sign and unit (no literal caption)
        data = composed["leaves"]["slope_open"]
        for x in data["focus"]: self.assertEqual(x["big"], x["b_val"])
        self.assertNotIn("单位", bodies["slope_open"])      # no placeholder caption in the picture (the page's own unit line is another thing)

    def test_a_gap_thesis_opens_on_the_dumbbell_with_the_gap_between_the_two_rows(self):
        composed, facts, bodies, html = self.page(request(DUMB8, ("2016", "2025"), "tt", pct=True), DUMB8_NAMES)
        sub = composed["sections"][0]["picture"]["subject"]
        self.assertEqual((composed["arc"]["findings"]["took"], sub["template"], composed["sections"][0]["layer"]), ("spread", "lead_chart", "dumbbell_open"))
        svg = bodies["dumbbell_open"]
        self.assertEqual(check_svg(svg), [])
        self.assertIn("oo_gap_a", facts); self.assertIn("oo_gap_b", facts)         # the two gaps: minus facts of the page's own rows
        self.assertIn('data-src="fact:oo_gap_a.n"', svg); self.assertIn('data-src="fact:oo_gap_b.n"', svg)
        self.assertEqual(composed["leaves"]["dumbbell_open"]["gap"]["label_a"][-1], {"word": "unit.points"})

    def test_a_rank_thesis_whose_shape_fits_no_slope_keeps_the_lead_chart(self):
        names = DUMB12_NAMES
        composed, facts, bodies, html = self.page(request(DUMB12, ("2012", "2022"), "tt"), names)
        sub = composed["sections"][0]["picture"]["subject"]
        self.assertEqual(composed["arc"]["findings"]["took"], "ends")
        self.assertEqual(sub["template"], "lead_chart"); self.assertNotIn("opening", sub)
        self.assertNotIn(composed["sections"][0]["layer"], ("slope_open", "dumbbell_open"))

    def test_a_shape_that_fits_none_keeps_the_lead_chart(self):
        vals = ONE_FALL14
        names = {c: f"地{c[1:]}" for c in vals}
        composed, facts, bodies, html = self.page(request(vals, ("2016", "2025"), "tt"), names)
        sub = composed["sections"][0]["picture"]["subject"]
        self.assertEqual(sub["template"], "lead_chart"); self.assertNotIn("opening", sub)
        self.assertNotIn(composed["sections"][0]["layer"], ("slope_open", "dumbbell_open"))
        self.assertFalse({"slope_open", "dumbbell_open"} & set(composed["leaves"]))
        self.assertFalse([k for k in composed["facts"] if k.startswith("oo_")])

    def test_a_page_that_opens_on_a_scene_is_never_changed(self):
        req, names = self.T.column_q4()
        ids = {c["id"] for c in FN.candidates(req)[1]}
        composed = FN.compose({**req, "picks": [p for p in ("rank", "movers", "level") if p in ids]}, scene=False)
        seen = []
        keep = FN.opening_pick
        FN.opening_pick = lambda *a: seen.append(a)
        try: out = FN.scene_pick(req, composed)
        finally: FN.opening_pick = keep
        sub = out["sections"][0]["picture"]["subject"]
        self.assertNotEqual(sub["template"], "lead_chart")
        self.assertEqual(seen, [])                                   # the opening node is asked about a lead chart only
        self.assertNotIn("slope_open", {s["layer"] for s in out["sections"]})


    def test_a_composition_of_parts_is_never_opened_on_a_node(self):
        # q3 12-04: the parts of a composition (a fuel group) are no places; a level node's name rows for them stop the page, so the page keeps its lead chart
        composed = {"style": {"story_layout": {"layout": "column"}}, "sections": [{"layer": "part_whole", "picture": {"subject": {}}}], "facts": {}, "leaves": {}}
        keep = FN.Req
        def boom(r): raise AssertionError("Req is read for a composition of parts")
        FN.Req = boom
        try: FN.opening_pick({"parts": {"dim": "siec"}, "main": {"table": "t", "by": "geo"}}, composed, {})
        finally: FN.Req = keep
        self.assertEqual(composed["sections"][0]["layer"], "part_whole"); self.assertEqual(composed["leaves"], {})


# ---------------------------------------------------------------- stage 2: the level nodes (tier_map_open, ladder_open) over requests built from the real binding
SA12 = {"BR": (-52.0, -10.0), "AR": (-64.0, -34.0), "CL": (-71.0, -30.0), "PE": (-75.0, -10.0), "CO": (-73.0, 4.0), "VE": (-66.0, 7.0), "BO": (-64.0, -17.0),
        "EC": (-78.0, -1.5), "PY": (-58.0, -23.0), "UY": (-56.0, -33.0), "GY": (-59.0, 5.0), "SR": (-56.0, 4.0)}   # a region that is no EU: twelve points inside twelve countries
SA12_VALS = {"BR": 61.5, "AR": 48.0, "CL": 44.2, "PE": 37.0, "CO": 33.3, "VE": 29.1, "BO": 24.8, "EC": 21.5, "PY": 18.4, "UY": 15.2, "GY": 12.6, "SR": 9.9}
SA12_NAMES = {"BR": "巴西", "AR": "阿根廷", "CL": "智利", "PE": "秘鲁", "CO": "哥伦比亚", "VE": "委内瑞拉", "BO": "玻利维亚", "EC": "厄瓜多尔", "PY": "巴拉圭", "UY": "乌拉圭",
              "GY": "圭亚那", "SR": "苏里南"}


class Level(unittest.TestCase):
    """findings.opening_shape / opening_data for a level thesis, and the two nodes drawn on what they give: the facts computed as layer 1 does (the
    ledger of test_story_findings), the leaf drawn on the data the binding hands it."""
    @classmethod
    def setUpClass(cls):
        import test_story_findings as T
        cls.T = T
        FN.COLUMN_MEMBERS = T.COLUMN_MEMBERS_ON
        geo.NE = T.SHAPES
        cls.out = {}
        if os.environ.get("LEAF_SVG_DIR"): os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)

    @classmethod
    def tearDownClass(cls): FN.COLUMN_MEMBERS = 10 ** 6

    # ---- requests
    def eu(self, years=(2025,), pct=True, drop=(), codes=None):
        req, names = self.T.column_q1(codes, years) if not pct else self.T.column_q1_pct()
        if pct and (years != (2016, 2025) or codes):
            req, names = self.T.column_q1(codes, years)
            req = {**req, "fmt_defs": {**req["fmt_defs"], "x": {**req["fmt_defs"]["x"], "suffix": "%"}}, "fmts": {**req["fmts"], "delta": "pts"},
                   "fmt_defs": {**req["fmt_defs"], "x": {**req["fmt_defs"]["x"], "suffix": "%"}, "pts": {"scale": 1, "dec": 1, "suffix": "个百分点"}}}
        elif pct:
            req = {**req, "fmts": {**req["fmts"], "delta": "pts"}, "fmt_defs": {**req["fmt_defs"], "pts": {"scale": 1, "dec": 1, "suffix": "个百分点"}}}
        if drop: req = {**req, "rows": [r for r in req["rows"] if r["dims"]["geo"] not in drop]}
        return req, names

    def sa(self, drop=None, years=(2025,)):
        t = "xx_level"
        rows = []
        for c, v in SA12_VALS.items():
            if c == drop: continue
            rows += [self.T.row(t, {}, "geo", c, y, v * (0.8 + 0.2 * (y - years[0]) / max(years[-1] - years[0], 1)) if len(years) > 1 else v) for y in years]
        return {"rows": rows, "main": {"table": t, "by": "geo", "filter": {}, "members": list(SA12_VALS)}, "fmts": self.T.FMTS,
                "fmt_defs": {**self.T.FMT_DEFS, "x": {"scale": 1, "dec": 1, "suffix": "%"}}, "words": {"measure": "测量", "unit": "占比"},
                "points": {c: list(p) for c, p in SA12.items()}}, SA12_NAMES

    def ladder(self, n=14, earlier=False):
        """n members, no points, one period (with `earlier`: a second, earlier period at four fifths of it), a whole: the total is a fact of the page."""
        t, whole = "xx_ladder", "TOT"
        codes = [f"M{i:02d}" for i in range(n)]
        vals = {c: round(78.0 - i * (73.0 / (n - 1)) - (i % 3) * 0.4, 1) for i, c in enumerate(codes)}
        rows = [self.T.row(t, {}, "geo", c, 2024, v) for c, v in vals.items()] + [self.T.row(t, {}, "geo", whole, 2024, 28.0)]
        if earlier: rows += [self.T.row(t, {}, "geo", c, 2019, v * 0.8) for c, v in vals.items()] + [self.T.row(t, {}, "geo", whole, 2019, 22.4)]
        names = {c: f"地{c[1:]}" for c in codes}; names[whole] = "合计地区"
        return {"rows": rows, "main": {"table": t, "by": "geo", "whole": whole, "filter": {}, "members": codes}, "fmts": self.T.FMTS,
                "fmt_defs": {**self.T.FMT_DEFS, "x": {"scale": 1, "dec": 0, "suffix": "%"}}, "words": {"measure": "占比", "unit": "占总量的百分比"}}, names

    def draw(self, req, names, node, thesis="level", headline=(), tag=None, **style):
        """(svg, w, h, data, ledger, focus) of `node` over the request, the facts as layer 1 computes them."""
        q = FN.Req(req)
        shape, why = FN.opening_shape(q, list(headline), thesis)
        self.assertIsNotNone(shape, why)
        n, y0, y1, focus = shape
        self.assertEqual(n, node)
        f, data = FN.opening_data(q, node, y0, y1, focus)
        rows, _ = self.T.ledger(req, {"facts": f}, names)
        K.setup(rows, names, run.tables)
        svg, w, h = NODES[node].draw({"data": data, "style": {node: style}})
        if tag and os.environ.get("LEAF_SVG_DIR"):
            with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"{node}-{tag}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))
        return svg, w, h, data, {r["src"]: r["text"] for r in rows if "text" in r}, focus

    def shapes(self):
        """name -> (request, node, thesis, headline)."""
        eu_multi, nm = self.eu((2016, 2025))
        return {"eu27_mover": (self.eu((2016, 2025)), "tier_map_open", "level", ()),
                "eu27_one": (self.eu((2025,)), "tier_map_open", "level", ()),
                "eu26_missing": (self.eu((2025,), drop=("MT",)), "tier_map_open", "level", ()),
                "sa12": (self.sa(), "tier_map_open", "level", ()),
                "ladder14": (self.ladder(14), "ladder_open", "level", ()),
                "ladder36": (self.ladder(36), "ladder_open", "level", ())}

    @classmethod
    def drawn(cls, self):
        if not cls.out:
            for n, ((req, names), node, th, hl) in self.shapes().items(): cls.out[n] = (node,) + self.draw(req, names, node, th, hl, tag=n)
        return cls.out

    # ---- the selection
    def test_the_thesis_and_the_shape_pick_the_level_node(self):
        for n, ((req, names), node, th, hl) in self.shapes().items():
            shape, why = FN.opening_shape(FN.Req(req), list(hl), th)
            self.assertEqual(shape[0], node, (n, why))
            codes = [c for c, _ in shape[3]]
            self.assertEqual(len(set(codes)), len(codes), n)
            roles = {r for _, r in shape[3]}
            self.assertIn("lead", roles); self.assertIn("low", roles)
        # a rank or gap thesis over one period only is a level one; over two periods it keeps the change nodes (or none), as before
        req, _ = self.eu((2025,))
        for th in ("slope", "dumbbell", "level"): self.assertEqual(FN.opening_shape(FN.Req(req), [], th)[0][0], "tier_map_open", th)
        req2, _ = self.eu((2016, 2025))
        self.assertIsNone(FN.opening_shape(FN.Req(req2), [], "slope")[0])      # two periods and nothing fell: no slope, and the change nodes' answer is as it was
        self.assertEqual(FN.opening_shape(FN.Req(req2), [], "level")[0][0], "tier_map_open")      # a level kind over two periods draws the latest, with a mover
        self.assertIsNone(FN.opening_shape(FN.Req(req), [], None)[0])

    def test_a_map_needs_a_point_for_every_member_else_the_ladder_where_the_total_is_a_fact_else_none(self):
        req, names = self.eu((2025,))
        no_points = {k: v for k, v in req.items() if k != "points"}
        self.assertIsNone(FN.opening_shape(FN.Req(no_points), [], "level")[0])           # no points, no whole: neither
        lone = {**req, "points": {c: p for c, p in req["points"].items() if c != "DE"}}
        self.assertIsNone(FN.opening_shape(FN.Req(lone), [], "level")[0])
        wide = {**req, "points": {**req["points"], "FR": [-170.0, -80.0], "SE": [170.0, 80.0]}}   # a region wider than one map draws
        self.assertIsNone(FN.opening_shape(FN.Req(wide), [], "level")[0])
        self.assertEqual(FN.opening_shape(FN.Req(self.ladder(14)[0]), [], "level")[0][0], "ladder_open")
        req_l, _ = self.ladder(14)
        self.assertIsNone(FN.opening_shape(FN.Req({**req_l, "main": {**req_l["main"], "whole": None}}), [], "level")[0])       # no total
        gone = {**req_l, "rows": [r for r in req_l["rows"] if r["dims"]["geo"] != "M03"]}
        self.assertIsNone(FN.opening_shape(FN.Req(gone), [], "level")[0])             # a member without a value: no ladder (never guessed)

    def test_eleven_members_and_a_flat_field_fall_back(self):
        req, _ = self.ladder(11)
        self.assertIsNone(FN.opening_shape(FN.Req(req), [], "level")[0])
        req, _ = self.eu((2025,), codes=list(self.T.EU27)[:11])
        self.assertIsNone(FN.opening_shape(FN.Req({**req, "points": {c: p for c, p in req["points"].items()}}), [], "level")[0])
        flat = {**req, "rows": [{**r, "value": 5.0} for r in self.ladder(14)[0]["rows"]]}
        req_l, _ = self.ladder(14)
        flat = {**req_l, "rows": [{**r, "value": 5.0} for r in req_l["rows"]]}
        self.assertIsNone(FN.opening_shape(FN.Req(flat), [], "level")[0])

    def test_the_mover_is_the_biggest_change_of_a_member_that_is_neither_end_and_none_without_an_earlier_period(self):
        for n, want_mover in (("eu27_mover", True), ("eu27_one", False), ("sa12", False)):
            (req, names), node, th, hl = self.shapes()[n]
            focus = FN.opening_shape(FN.Req(req), list(hl), th)[0][3]
            self.assertEqual(any(r in ("rise", "fall") for _, r in focus), want_mover, n)
        focus = FN.opening_shape(FN.Req(self.eu((2016, 2025))[0]), [], "level")[0][3]
        self.assertEqual(len(focus), 3)
        hi = max(self.T.Q1_2025); self.assertEqual(sorted(r for _, r in focus)[:2], ["lead", "low"])
        # the headline's names stand first: the first note is the largest
        (a, _), (b, _) = FN.opening_shape(FN.Req(self.eu((2025,))[0]), ["NL", "SE"], "level")[0][3][:2]
        self.assertEqual((a, b), ("NL", "SE"))

    def test_the_level_words_hold_no_digit_and_the_new_words_exist(self):
        for k in ("story.open.role.low", "story.open.no_data", "story.open.tier_top", "story.open.tier_low", "story.open.times_a", "story.open.times_b",
                  "story.open.total_is_a", "story.open.above_total", "story.open.below_total", "story.open.order_a", "story.open.order_b"):
            self.assertFalse(re.search(r"[0-9０-９{}]", WD.WORDS[k]), k)

    # ---- the pictures
    def test_every_digit_is_a_marked_ledger_run_and_no_placeholder_caption(self):
        for n, (node, svg, w, h, data, ledger, focus) in self.drawn(self).items():
            self.assertEqual(check_svg(svg), [], n)
            self.assertNotIn("单位", svg, n)
            self.assertTrue(svg.startswith(f'<svg class="{node}" viewBox="0 0 {w} {h}"'), n); self.assertEqual(w, 1140)

    def test_two_hues_at_most_one_meaning_each(self):
        for n, (node, svg, w, h, data, ledger, focus) in self.drawn(self).items():
            heavy = re.findall(r'stroke="([^"]+)"[^>]*data-role="(lead|low|rise|fall|target|contrast)"', svg)
            self.assertGreaterEqual(len(heavy), 2, n)
            self.assertLessEqual({h_[0] for h_ in heavy}, {"var(--accent)", "var(--t-title)"}, n)
            roles = {"tier_map_open": "rise", "ladder_open": "lead"}[node]
            self.assertEqual([h_[0] for h_ in heavy], ["var(--accent)" if h_[1] == roles else "var(--t-title)" for h_ in heavy], n)
        # the headline's names take the accent (accent_only), whatever the role; an empty list leaves every focus in the ink
        (req, names), node, th, hl = self.shapes()["ladder14"]
        q = FN.Req(req); shape = FN.opening_shape(q, [], "level")[0]
        f, data = FN.opening_data(q, node, shape[1], shape[2], shape[3])
        rows, _ = self.T.ledger(req, {"facts": f}, names); K.setup(rows, names, run.tables)
        for only, hues in (([], ["var(--t-title)"] * 2), (["M13"], ["var(--accent)", "var(--t-title)"])):
            svg = ladder_open.draw({"data": {**data, "accent_only": only}, "style": {}})[0]
            self.assertEqual(sorted(h_[0] for h_ in re.findall(r'stroke="([^"]+)"[^>]*data-role="(lead|low|rise|fall|target|contrast)"', svg)), sorted(hues), only)

    def test_the_first_note_has_the_big_number_the_others_32_and_the_big_number_is_the_members_value(self):
        for n, (node, svg, w, h, data, ledger, focus) in self.drawn(self).items():
            sizes = sorted((s for _, t, s in text_boxes(svg) if s > 24), reverse=True)
            nf = len(data["focus"])
            self.assertEqual(sizes, [46] + [32] * (nf - 1) + [32] * (3 if node == "tier_map_open" and "counts" in data else 0), n)
            bigs = sorted(t for _, t, s in text_boxes(svg) if s > 24 and s != 32 or (s == 32 and t in [ledger[x["val"]] for x in data["focus"]]))
            for x in data["focus"]: self.assertIn(ledger[x["val"]], bigs, (n, x["code"]))          # the level in the number's place for every note
            lines = [t for _, t, s in text_boxes(svg) if s == 15]
            for x in data["focus"]:
                if x["role"] in ("rise", "fall"):
                    want = ("+" if x["role"] == "rise" else "−") + ledger[x["delta"]]
                    self.assertEqual(sum(1 for t in lines if t.startswith(want)), 1, (n, want, lines))                 # the change: sign, number
                    self.assertTrue(any(t.startswith(want) and re.search(r"个百分点（20[0-9]{2} 年 ", t) for t in lines), (n, lines))   # a percent measure: points, the earlier year and value

    def test_notes_and_texts_stay_inside_the_canvas_and_over_no_mark_and_no_other_text(self):
        for n, (node, svg, w, h, data, ledger, focus) in self.drawn(self).items():
            boxes = text_boxes(svg)
            for i, (a, ta, _) in enumerate(boxes):
                self.assertTrue(a[0] >= 0 and a[1] >= 0 and a[2] <= w and a[3] <= h, (n, ta, a, w, h))
                for b, tb, _ in boxes[i + 1:]: self.assertFalse(overlap(a, b), (n, ta, tb))
                for code, m in marks(svg): self.assertFalse(overlap(a, m), (n, ta, code, a, m))
            if node == "tier_map_open":
                x0, y0, mw, mh = (float(v) for v in re.search(r'<clipPath id="tm-clip"><rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"', svg).groups())
                for a, ta, _ in boxes: self.assertFalse(overlap(a, (x0, y0, x0 + mw, y0 + mh)), (n, ta, "over the map"))     # no note or label over the map
                dots = [(float(m[1]), float(m[2])) for m in re.finditer(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="[0-9.]+"[^>]*data-dot', svg)]
                self.assertEqual(len(dots), len(data["focus"]), n)

    def test_leaders_end_in_a_hollow_circle_and_each_note_has_one(self):
        for n, (node, svg, w, h, data, ledger, focus) in self.drawn(self).items():
            ends = re.findall(r'<circle [^>]*r="4" fill="var\(--bg\)"[^>]*data-leader-end="(\w+)"', svg)
            leaders = re.findall(r'data-leader="(\w+)"', svg)
            self.assertEqual(sorted(ends), sorted(leaders), n)
            self.assertEqual(sorted(leaders), sorted(x["code"] for x in data["focus"]), n)

    def test_the_map_tiers_the_counts_and_the_missing_member(self):
        # every member has a value: layer 1's counts stand as big numbers, one per tier, and add up to the members
        node, svg, w, h, data, ledger, focus = self.drawn(self)["eu27_one"]
        counts = [int(ledger[data["counts"][k]]) for k in ("lo", "mid", "hi")]
        self.assertEqual(sum(counts), 27)
        self.assertEqual(sorted(t for _, t, s in text_boxes(svg) if s == 32 and t.isdigit()), sorted(str(c) for c in counts))
        lines = [t for _, t, s in text_boxes(svg) if s == 15]
        self.assertTrue(any(t.startswith("最高档：同档共 ") for t in lines) and any(t.startswith("最低档：同档共 ") for t in lines), lines)
        self.assertEqual(len(re.findall(r'<rect [^>]*data-part="legend" data-class', svg)), 3)         # the three tiers' swatches
        self.assertTrue(all(re.fullmatch(r"fact:oo_axis\.tick[0-9]+", c) for c in data["cuts"]) and len(data["cuts"]) == 2)        # two axis ticks of layer 1, no number of its own
        # a member the data has no value for: grey and dashed, never filled, in no tier and in no count; layer 1 counts no member of a page with a gap
        # (op count needs a row of every member), so the tiers carry no counts and are named by their cuts alone, the notes' lines in words
        node, svg, w, h, data, ledger, focus = self.drawn(self)["eu26_missing"]
        self.assertEqual(len(re.findall(r'data-missing="1"', svg)) - 1, 1)               # one country dashed (and the legend's swatch)
        self.assertIn("stroke-dasharray", svg)
        self.assertEqual(sum(1 for c in data["cells"] if c.get("missing")), 1)
        self.assertNotIn("counts", data)
        gone = next(c["code"] for c in data["cells"] if c.get("missing"))
        self.assertFalse(re.search(r'data-code="%s"[^>]*data-class' % gone, svg))
        self.assertIn(WD.WORDS["story.open.no_data"], [t for _, t, s in text_boxes(svg)])           # the legend says what the dashed outline is
        lines = [t for _, t, s in text_boxes(svg) if s == 15]
        self.assertTrue(any(t.startswith("最高档") for t in lines) and any(t.startswith("最低档") for t in lines), lines)
        self.assertFalse([t for _, t, s in text_boxes(svg) if s == 32 and t.isdigit()])      # no tier count where layer 1 gives none

    def test_the_second_region_is_a_map_of_its_own_extent(self):
        node, svg, w, h, data, ledger, focus = self.drawn(self)["sa12"]
        self.assertEqual(len(data["cells"]), 12)
        self.assertEqual(check_svg(svg), [])
        x0, mw = (float(v) for v in re.search(r'<clipPath id="tm-clip"><rect x="([0-9.]+)" y="[0-9.]+" width="([0-9.]+)"', svg).groups())
        self.assertTrue(all(b[0] >= x0 + mw or b[2] <= x0 for b, t, s in text_boxes(svg) if s >= 24))      # the notes' columns stand beside the map, not over it
        self.assertLess(x0, 100)                # all the notes on the right: the map stands against the left edge, no empty column
        # a member whose country the point does not single out (a point in the sea) is a ringed circle and the page still draws
        req, names = self.sa()
        req["points"]["GY"] = [-30.0, -30.0]
        out = self.draw(req, names, "tier_map_open")
        self.assertIn('data-part="marker" data-code="GY"', out[0]); self.assertEqual(check_svg(out[0]), [])

    def test_the_ladder_keeps_every_label_off_the_total_line_and_sorts_from_the_highest(self):
        for n in ("ladder14", "ladder36"):
            node, svg, w, h, data, ledger, focus = self.drawn(self)[n]
            tx = float(re.search(r'<line x1="([0-9.]+)"[^>]*data-part="total"', svg)[1])
            rows = [(float(m[1]), m[2]) for m in re.finditer(r'<line x1="[0-9.]+" y1="([0-9.]+)" x2="[0-9.]+" y2="[0-9.]+" stroke="[^"]+"[^>]*data-code="(\w+)"', svg)]
            order = [c for _, c in sorted(set(rows))]
            self.assertEqual(order, [r["code"] for r in data["rows"]], n)
            vals = [float(ledger[r["t"]].rstrip("%").replace(",", "")) for r in data["rows"]]
            self.assertEqual(vals, sorted(vals, reverse=True), n)
            # a value label (small text beside a grey dot) never stands over the total's line; the label's own box is kept off it
            for b, t, s in text_boxes(svg):
                if s == 14 and re.fullmatch(r"[0-9.,]+%?", t): self.assertFalse(b[0] - 2 < tx < b[2] + 2, (n, t, b, tx))
            self.assertIn('data-part="total"', svg)
        d36 = self.drawn(self)["ladder36"][4]
        self.assertTrue(d36["broken"]); self.assertEqual(len(d36["rows"]), 16)              # past thirty members: the first eight and the last eight
        self.assertEqual(self.drawn(self)["ladder36"][1].count('data-part="break"'), 3)
        self.assertNotIn("broken", self.drawn(self)["ladder14"][4])
        # the highest as a multiple of the total, the total as a multiple of the lowest: facts of the page, in words with no number of their own
        lines = [t for _, t, s in text_boxes(self.drawn(self)["ladder14"][1]) if s == 15]
        self.assertTrue(any(t.startswith("是合计的 ") and t.endswith("倍") for t in lines), lines)
        self.assertTrue(any(t.startswith("合计是它的 ") and t.endswith("倍") for t in lines), lines)

    def test_a_printed_value_that_is_not_the_cell_refuses_and_the_same_data_draws_the_same_picture(self):
        (req, names), node, th, hl = self.shapes()["eu27_one"]
        q = FN.Req(req); shape = FN.opening_shape(q, [], "level")[0]
        f, data = FN.opening_data(q, node, shape[1], shape[2], shape[3])
        rows, _ = self.T.ledger(req, {"facts": f}, names)
        bad = [dict(r, text="9.9%") if r["src"] == data["focus"][0]["val"] else r for r in rows]
        K.setup(bad, names, run.tables)
        with self.assertRaisesRegex(Refused, "its value is"): tier_map_open.draw({"data": data, "style": {}})
        K.setup(rows, names, run.tables)
        self.assertEqual(tier_map_open.draw({"data": data, "style": {}}), tier_map_open.draw({"data": data, "style": {}}))
        wrong = {**data, "counts": {**data["counts"], "lo": data["counts"]["hi"]}}
        with self.assertRaisesRegex(Refused, "tier count"): tier_map_open.draw({"data": wrong, "style": {}})
        (req, names), node, th, hl = self.shapes()["ladder14"]
        q = FN.Req(req); shape = FN.opening_shape(q, [], "level")[0]
        f, data = FN.opening_data(q, node, shape[1], shape[2], shape[3])
        rows, _ = self.T.ledger(req, {"facts": f}, names); K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, "not from the highest down"): ladder_open.draw({"data": {**data, "rows": data["rows"][::-1]}, "style": {}})
        with self.assertRaisesRegex(Refused, "fewer than 12"): ladder_open.draw({"data": {**data, "rows": data["rows"][:11]}, "style": {}})
        with self.assertRaisesRegex(Refused, "come twice"): ladder_open.draw({"data": {**data, "rows": data["rows"] + [dict(data["rows"][0])]}, "style": {}})

    def test_the_files_hold_no_topic_word_and_no_page_wording(self):
        for node in ("tier_map_open", "ladder_open"):
            text = open(os.path.join(LEAVES, f"{node}.py"), encoding="utf-8").read()
            self.assertFalse(re.search(r"[一-鿿]", re.sub(r'""".*?"""', "", text, flags=re.S)), node)


class PageLevel(unittest.TestCase):
    """The page the findings compose and the real child draws (layer 1's checks, the whole run) for the two level nodes: a tier map, a ladder, the fallbacks."""
    @classmethod
    def setUpClass(cls):
        import test_story_findings as T
        cls.T = T
        cls.L = Level("test_the_thesis_and_the_shape_pick_the_level_node"); cls.L.T = T
        FN.COLUMN_MEMBERS = T.COLUMN_MEMBERS_ON
        geo.NE = T.SHAPES
        cls.keep = FN.SCENE.get("opening_level_too")
        FN.SCENE["opening_level_too"] = ["ends", "spread"]       # the table is empty in scene_pick.json for now (its doc says why); these pages are drawn with it on

    @classmethod
    def tearDownClass(cls):
        FN.COLUMN_MEMBERS = 10 ** 6
        FN.SCENE["opening_level_too"] = cls.keep

    def page(self, req, names, picks=("rank", "level")):
        ids = {c["id"] for c in FN.candidates(req)[1]}
        return self.T.Findings._page(self, req, names, [p for p in picks if p in ids])

    def test_a_ranking_over_two_periods_that_no_slope_tells_opens_on_the_tier_map_the_content_box_wide(self):
        req, names = self.L.eu((2016, 2025))
        composed, facts, bodies, html = self.page(req, names)
        sub = composed["sections"][0]["picture"]["subject"]
        self.assertEqual((composed["arc"]["findings"]["took"], sub["template"], composed["sections"][0]["layer"]), ("spread", "lead_chart", "tier_map_open"))
        self.assertNotIn("opening", sub)
        self.assertEqual(composed["sections"][0]["layer"], "tier_map_open")
        self.assertNotIn("setpiece", composed["sections"][0]); self.assertNotIn("member_map", [s["layer"] for s in composed["sections"]][:1])
        self.assertIn('data-opening="chart"', html)
        svg = bodies["tier_map_open"]
        self.assertEqual(check_svg(svg), [])
        self.assertLessEqual({m[0] for m in re.findall(r'stroke="([^"]+)"[^>]*data-role="(lead|low|rise|fall|target|contrast)"', svg)}, {"var(--accent)", "var(--t-title)", "var(--t-sec)"})   # the page: the headline's subject, its other end, any other focus the mid grey
        data = composed["leaves"]["tier_map_open"]
        self.assertEqual([x["role"] for x in data["focus"]].count("lead"), 1)
        self.assertTrue(any(k.startswith("oo_c_") for k in facts) and "oo_axis" in facts)      # the counts and the cuts are layer 1's facts
        self.assertNotIn("单位", svg)

    def test_a_ranking_over_members_with_no_point_opens_on_the_ladder_with_the_total_as_a_fact(self):
        req, names = self.L.ladder(14, earlier=True)
        composed, facts, bodies, html = self.page(req, names)
        sub = composed["sections"][0]["picture"]["subject"]
        self.assertIn(composed["arc"]["findings"]["took"], ("ends", "spread"))
        self.assertEqual((sub["template"], composed["sections"][0]["layer"]), ("lead_chart", "ladder_open"))
        self.assertNotIn("opening", sub)
        svg = bodies["ladder_open"]
        self.assertEqual(check_svg(svg), [])
        self.assertIn("oo_t", facts); self.assertIn('data-src="fact:oo_xt"', svg)
        self.assertIn('data-part="total"', svg)
        tx = float(re.search(r'<line x1="([0-9.]+)"[^>]*data-part="total"', svg)[1])
        for b, t, s in text_boxes(svg):
            if s == 14 and re.fullmatch(r"[0-9.,]+%?", t): self.assertFalse(b[0] - 2 < tx < b[2] + 2, (t, b, tx))

    def test_no_point_for_a_member_or_no_total_keeps_the_lead_chart(self):
        req, names = self.L.eu((2016, 2025))
        lone = {**req, "points": {c: p for c, p in req["points"].items() if c != "DE"}}
        composed, *_ = self.page(lone, names)
        sub = composed["sections"][0]["picture"]["subject"]
        self.assertNotIn("opening", sub); self.assertNotIn(composed["sections"][0]["layer"], ("tier_map_open", "ladder_open"))
        req, names = self.L.ladder(14, earlier=True)
        no_total = {**req, "main": {**req["main"], "whole": None}}
        composed, *_ = self.page(no_total, names)
        self.assertNotIn("opening", composed["sections"][0]["picture"]["subject"])
        self.assertFalse({"tier_map_open", "ladder_open"} & set(composed["leaves"]))



class Decisions1204(unittest.TestCase):
    """The coordinator's decisions of 12-04: the accent and the dark marks follow the page headline (story ink_only), the opening nodes are a ranking's
    colour set (porcelain), the ladder's total label names the whole once, the dumbbell's caption says the order and is focus first."""
    def test_an_opening_node_makes_the_page_a_ranking_in_the_porcelain_set(self):
        for n in ("slope_open", "dumbbell_open", "tier_map_open", "ladder_open"):
            self.assertEqual(PAL.relation_of([n, "change_dots"]), "rank", n)
            self.assertEqual(PAL.preset_for(PAL.relation_of([n])), "porcelain", n)
        for n in ("slope_open", "dumbbell_open", "tier_map_open", "ladder_open"): self.assertIn(n, story.ACCENT_ONLY)

    def test_on_a_story_page_the_accent_is_the_headline_s_and_every_other_focus_is_the_ink_or_the_grey(self):
        rows, data, names = dumb8(accent_only=["USA"])
        K.setup(rows, names, run.tables)
        for ink_only, want in (([], ["var(--t-sec)"]), (["CHN"], ["var(--t-title)"]), (None, ["var(--t-title)"])):
            d = {**data, **({"ink_only": ink_only} if ink_only is not None else {})}
            svg = dumbbell_open.draw({"data": d, "style": {}})[0]
            got = {m[2]: m[0] for m in re.findall(r'<line [^>]*stroke="([^"]+)" stroke-width="([0-9.]+)"[^>]*data-code="(\w+)" data-role', svg)}
            self.assertEqual((got["USA"], got["CHN"]), ("var(--accent)", want[0]), ink_only)

    def test_the_leader_carries_its_member_s_code_so_the_colour_judge_reads_its_object(self):
        for n, (mk, node) in SHAPES.items():
            svg = draw(mk(), node)[0]
            for tag in ("data-leader=", "data-leader-end="):
                for m in re.finditer(r'<(?:line|circle) [^>]*%s"(\w+)"[^>]*>' % tag.rstrip("="), svg): self.assertIn(f'data-code="{m[1]}"', m[0], n)

    def test_the_dumbbell_says_its_order_in_a_caption_and_keeps_the_focus_first(self):
        for n, years in (("dumb8", YEARS["dumb8"]), ("dumb12", YEARS["dumb12"])):
            svg = draw(SHAPES[n][0](), "dumbbell_open")[0]
            line = [t for _, t, s in text_boxes(svg) if t.startswith("焦点行置顶")]
            self.assertEqual(line, [f"焦点行置顶，其余按 {years[1]} 年值排"], n)
            self.assertEqual(len(re.findall(r'data-src="period:[^"]+:%s"' % years[1], svg)), 2, n)   # the year is the period's ledger entry: the key's and the caption's
            self.assertEqual(check_svg(svg), [], n)
        rows, data, names = build("dumbbell_open", "v", DUMB8, DUMB8_NAMES, YEARS["dumb8"], [("USA", "lead"), ("BRA", "rise")], dec=1, suffix="%", pct=True, unit="占总人口的百分比")
        K.setup(rows, names, run.tables)
        svg = dumbbell_open.draw({"data": data, "style": {}})[0]
        ys = sorted({(float(m[1]), m[2]) for m in re.finditer(r'<line x1="[0-9.]+" y1="([0-9.]+)" x2="[0-9.]+" y2="[0-9.]+" stroke="[^"]+"[^>]*data-code="(\w+)"', svg) if 'data-leader' not in m[0]})
        order = [c for _, c in ys]
        self.assertEqual(order[:2], ["USA", "BRA"])                                                  # before: sorted by last value alone (USA, CHN, BRA, ...); now the focus first
        self.assertEqual(order[2:], [c for c in sorted(DUMB8, key=lambda c: (-DUMB8[c][1], c)) if c not in ("USA", "BRA")])

    def test_the_ladders_total_label_names_the_whole_once(self):
        L = Level("test_the_thesis_and_the_shape_pick_the_level_node")
        import test_story_findings as T
        L.T = T
        req, names = L.ladder(14)
        svg = L.draw(req, names, "ladder_open")[0]
        label = [t for _, t, s in text_boxes(svg) if names["TOT"] in t]
        self.assertEqual(label, [names["TOT"] + " 28%"])
        self.assertNotIn(names["TOT"] + "合计", "".join(t for _, t, s in text_boxes(svg)))



if __name__ == "__main__":
    unittest.main()
