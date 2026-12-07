"""Self-test of the member map leaf (runtime/leaves_py/member_map.py) on two data shapes with test-only values, ledger texts and
words (layer 1 writes the real ones: each called-out member's value its fact, the points from the attributes table):
  - an EU shape: nine members (the interior points geo.PT holds), a call-out for the highest and the lowest three;
  - a World Bank shape: eight economies (their iso3 label points from the attributes table), the same call-outs.
classes=cuts (data.classes: two tick entries, optional counts): three classes, the legend's cuts and counts are ledger entries, a q5-like range
holds none of the first shape's cut numbers, small_marker, callout_ends, legend_first (one legend row tight above the map, each cell a class's
swatch, range and count; each class's example called out with its name and value only). Checks: every member's country is filled in one of five steps and a higher value never has a lower step; the legend ends are the
lowest and the highest members' value texts; the call-outs are the cells with a value text, a leader and a dot each, on the side
their point lies; every digit sits inside a marked ledger run; the refusals keep the leaf's rules; the file holds no topic word.
With LEAF_SVG_DIR set, the themed svgs are kept there.
Run: python3 -I -B scripts/test_leaves_member_map.py"""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
ASSETS = os.path.join(ROOT, "runtime", "pi", "assets")
sys.path.insert(0, LEAVES)
import geo  # noqa: E402
import member_map  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

SHAPES = os.path.join(ASSETS, "naturalearth-admin0-50m.geojson")
W = lambda t: [{"w": t}]
EU_VALUES = {"SE": 57.3, "FI": 43.4, "AT": 33.5, "DE": 22.4, "FR": 21.1, "PL": 16.7, "NL": 18.9, "MT": 4.3, "LU": 4.2}
EU_NAMES = {"SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰", "NL": "荷兰", "MT": "马耳他", "LU": "卢森堡"}
WB_VALUES = {"USA": 13.4, "DEU": 7.1, "CHN": 8.3, "IND": 2.1, "BRA": 2.3, "ZAF": 7.0, "JPN": 8.5, "AUS": 14.9}
WB_NAMES = {"USA": "美国", "DEU": "德国", "CHN": "中国", "IND": "印度", "BRA": "巴西", "ZAF": "南非", "JPN": "日本", "AUS": "澳大利亚"}


def attribute_points(codes):
    with open(os.path.join(ASSETS, "naturalearth-admin0-50m-attributes.json"), encoding="utf-8") as fh: feats = json.load(fh)["features"]
    by = {x["iso3"]: x for x in feats if x["iso3"] == x["adm0_a3"]}  # the mainland's entry, not an island territory's under the same iso3
    return {c: list(by[c]["label"]) for c in codes}


def build(table, values, names, points, called=3, year="2024"):
    rows, cells = [], []
    order = sorted(values, key=lambda c: (-values[c], c))
    shown = set(order[:called] + order[-called:])
    for c, v in values.items():
        src = f"series:{table}/{c}:{year}:OBS_VALUE"
        rows.append({"src": src, "table": table, "dims": {"geo": c}, "time": year, "value": v})
        cell = {"code": c, "at": points[c], "value": src}
        if c in shown:
            rows.append({"src": f"fact:mp_{c.lower()}", "text": f"{v:.1f}"}); cell["text"] = f"fact:mp_{c.lower()}"
        cells.append(cell)
    rows += [{"src": K.name_row(c, "place"), "text": n} for c, n in names.items()]
    data = {"title": W("占比"), "unit": W("百分比"), "name_kind": "place", "cells": cells,
            "ends": {"lo": f"fact:mp_{order[-1].lower()}", "hi": f"fact:mp_{order[0].lower()}"}, "footnote": W("颜色分五档")}
    return rows, data, names


def eu():
    return build("t", EU_VALUES, EU_NAMES, {c: list(geo.PT[c]) for c in EU_VALUES})


def wb():
    return build("t", WB_VALUES, WB_NAMES, attribute_points(WB_VALUES))


def draw(shape, **style):
    rows, data, names = shape
    geo.NE = SHAPES
    K.setup(rows, names, run.tables)
    return member_map.draw({"data": data, "style": {"member_map": style}})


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


class Picture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shapes = {"eu": eu(), "wb": wb()}
        cls.out = {n: draw(s) for n, s in cls.shapes.items()}
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (svg, w, h) in cls.out.items():
                with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"member_map-{n}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))

    def test_every_digit_is_a_marked_ledger_run(self):
        for n, (svg, _, _) in self.out.items(): self.assertEqual(check_svg(svg), [], n)

    def test_each_member_is_filled_in_a_step_that_never_falls_as_its_value_rises(self):
        for n, vals in (("eu", EU_VALUES), ("wb", WB_VALUES)):
            svg = self.out[n][0]
            steps = {m.group(1): int(m.group(2)) for m in re.finditer(r'<path [^>]*data-code="([A-Z]+)" data-step="(\d)"', svg)}
            self.assertEqual(sorted(steps), sorted(vals), n)
            order = sorted(vals, key=lambda c: vals[c])
            self.assertEqual([steps[c] for c in order], sorted(steps[c] for c in order), n)
            self.assertEqual((steps[order[0]], steps[order[-1]]), (0, 4), n)

    def test_call_outs_are_the_cells_with_a_text_and_the_legend_ends_are_the_extremes(self):
        for n, vals in (("eu", EU_VALUES), ("wb", WB_VALUES)):
            svg = self.out[n][0]
            order = sorted(vals, key=lambda c: (-vals[c], c))
            shown = order[:3] + order[-3:]
            for c in vals:
                self.assertEqual(f'data-src="fact:mp_{c.lower()}"' in svg, c in shown, (n, c))
            self.assertEqual(len(re.findall(r'data-part="leader"', svg)), 6)
            self.assertEqual(len(re.findall(r'data-part="legend"', svg)), 5)
            # the legend's two ends print the lowest and the highest values
            self.assertIn(f'data-src="fact:mp_{order[0].lower()}"', svg); self.assertIn(f'data-src="fact:mp_{order[-1].lower()}"', svg)

    def test_the_picture_is_one_map_in_one_svg_of_its_width(self):
        for n, (svg, w, h) in self.out.items():
            self.assertEqual(w, 1140); self.assertGreater(h, 300); self.assertTrue(svg.startswith(f'<svg class="member_map" viewBox="0 0 1140 {h}"'))


def with_cuts(shape, cuts, scale=1.0, counts=True, texts=None, tick_texts=None, example=None):
    """The shape plus a classes block: two tick entries (test-only texts), the counts as ledger rows, and an example cell with a text in each class."""
    rows, data, names = shape
    rows = list(rows); data = json.loads(json.dumps(data))
    tick_texts = tick_texts or [f"{c:g}" for c in cuts]
    srcs = [f"fact:mc_axis.tick{i + 1}" for i in range(2)]
    for src, t in zip(srcs, tick_texts): rows.append({"src": src, "text": t})
    vals = {c["code"]: next(r["value"] for r in rows if r.get("src") == c["value"]) for c in data["cells"]}
    cls = {c: (v >= cuts[0] / scale) + (v >= cuts[1] / scale) for c, v in vals.items()}
    block = {"cuts": srcs, "scale": scale}
    if counts:
        block["counts"] = {}
        for i, key in enumerate(("lo", "mid", "hi")):
            rows.append({"src": f"fact:mc_{key}", "text": str(sum(1 for v in cls.values() if v == i))}); block["counts"][key] = f"fact:mc_{key}"
    for c in example or []:   # a cell that carries a text without being a call-out (the middle class's example)
        for cell in data["cells"]:
            if cell["code"] == c and "text" not in cell:
                rows.append({"src": f"fact:mp_{c.lower()}", "text": f"{vals[c]:.1f}"}); cell["text"] = f"fact:mp_{c.lower()}"
    data["classes"] = block
    return rows, data, names


TOKENS = {"--t-title": "#292928", "--accent": "#c93f2b", "--bg": "#f8f6f3", "--empty": "#e5e5e5"}   # tokens.css (--bg: the story page's)


def lab_of(c, tok=TOKENS):
    """CIELAB (L*, a*, b*) of a fill (a hex, a token, or a color-mix in srgb of two of them, as the page resolves it), D65."""
    def rgb(c):
        c = c.strip()
        if c.startswith("var("):
            name, _, fb = c[4:-1].partition(",")   # var(--name, fallback): a page with no colour set draws the fallback
            return rgb(tok[name.strip()]) if name.strip() in tok else rgb(fb)
        if c.startswith("#"): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        m = re.fullmatch(r"color-mix\(in srgb, (.+?) (\d+)%, (.+)\)", c)
        a, p, b = rgb(m[1]), int(m[2]) / 100, rgb(m[3])
        return [round(p * x + (1 - p) * y) for x, y in zip(a, b)]
    lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v / 255) for v in rgb(c))
    f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    X, Y, Z = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
    return 116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))


def contrast(a, b):
    """WCAG 2.x contrast ratio of two fills (lab_of's forms)."""
    y = lambda c: ((lab_of(c)[0] + 16) / 116) ** 3 if lab_of(c)[0] > 8 else lab_of(c)[0] / 903.3
    hi, lo = sorted((y(a), y(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def printed(svg):
    """Each <text>'s words as a reader sees them (a ledger run and a plain word joined), one string per text, joined with |."""
    return "|".join(re.sub(r"<[^>]+>", "", t) for t in re.findall(r"<text[^>]*>(.*?)</text>", svg))


CUTS_STYLE = dict(classes="cuts", legend_first="on", small_marker="on", callout_ends="on")
Q5_VALUES = {"SE": 25.1, "FI": 24.3, "AT": 21.8, "DE": 22.4, "FR": 21.1, "PL": 19.7, "NL": 18.9, "MT": 17.6, "LU": 14.2, "ES": 20.2, "IT": 23.8, "PT": 24.0}
Q5_NAMES = {"SE": "瑞典", "FI": "芬兰", "AT": "奥地利", "DE": "德国", "FR": "法国", "PL": "波兰", "NL": "荷兰", "MT": "马耳他", "LU": "卢森堡", "ES": "西班牙", "IT": "意大利", "PT": "葡萄牙"}


class Classes(unittest.TestCase):
    """classes=cuts: three classes at two ledger ticks; the ramp stays when the knob stays at its default."""

    def draw_cuts(self, shape, **style): return draw(shape, **{**CUTS_STYLE, **style})

    def test_the_default_is_the_ramp_whatever_data_the_page_gives(self):
        plain = draw(eu())[0]
        shape = with_cuts(eu(), (20, 40))
        self.assertEqual(draw(shape)[0], plain)           # data.classes is ignored without the knob
        self.assertIn('data-step="0"', plain); self.assertNotIn("data-class", plain)

    def test_class_coloured_paths_carry_data_tier_and_the_accent_member_does_not(self):
        # 12-05: the page-good check reads an accent-hue shade on an unnamed member as an extra accent unless its mark says it is coloured by class
        seen_markers = False
        for shape, cuts, named in ((eu(), (20, 40), "DE"), (wb(), (20, 40), next(iter(WB_VALUES)))):
            rows, data, names = shape
            rows, data, names = with_cuts(shape, cuts)
            for only in ([], [named]):
                svg = draw((rows, {**data, "accent_only": only}, names), **CUTS_STYLE)[0]
                paths = re.findall(r'<path [^>]*data-code="([A-Z]+)" data-class="\w+"( data-tier="1")?/>', svg)
                self.assertTrue(paths)
                for code, tier in paths: self.assertEqual(bool(tier), code not in only, (code, only))
                marks = re.findall(r'<circle [^>]*data-part="marker" data-code="([A-Z]+)"( data-tier="1")?/>', svg)   # a small member's ring in its class colour
                for code, tier in marks: self.assertEqual(bool(tier), code not in only, ("marker", code, only))
                self.assertEqual(svg.count('data-tier="1"'), len(paths) + len(marks) - len([p for p in paths + marks if p[0] in only]))
                seen_markers = seen_markers or bool(marks)
        self.assertTrue(seen_markers, "no fixture drew a small member's marker: the case is not covered")

    def test_story_mode_the_accent_is_only_the_named_members_and_the_legend_row_says_so(self):
        """With accent_only (a story page): the named members in the accent, the rest of the highest class in the accent's lighter step,
        the middle class a darker neutral grey, the lowest a pale neutral grey; the one legend row holds the three class swatches and,
        only when a member in the accent is not called out with its name and value (SE, the highest, is: no line), the accent's swatch and
        words at its end."""
        shape = with_cuts(eu(), (20, 40))
        rows, data, names = shape
        for only in (["SE"], ["DE"], []):
            svg = draw((rows, {**data, "accent_only": only}, names), **CUTS_STYLE)[0]
            fills = {m[1]: m[0] for m in re.findall(r'<path [^>]*?fill="([^"]+)"[^>]*data-code="([A-Z]+)"', svg)}
            lo_f, mid_f, hi_f = member_map.STORY_FILLS
            want = {c: "var(--accent)" if c in only else hi_f if v >= 40 else mid_f if v >= 20 else lo_f for c, v in EU_VALUES.items()}
            self.assertEqual(fills, want, only)
            self.assertEqual(len({lo_f, mid_f, hi_f, "var(--accent)"}), 4)
            self.assertEqual(re.findall(r'<rect [^>]*fill="([^"]+)" data-part="legend" data-class', svg), [hi_f, mid_f, lo_f], only)
            self.assertEqual(len(re.findall(r'data-part="legend named"', svg)), int(only == ["DE"]), only)
            self.assertEqual(K.plain(K.named_key_segs(set(only)), "k") in printed(svg), only == ["DE"], only)   # the line names what is coloured
            # the named cell closes the class row: one baseline for all the swatches
            self.assertEqual(len(set(re.findall(r'<rect x="[0-9.]+" y="([0-9.]+)"[^>]*data-part="legend', svg))), 1, only)
            self.assertEqual(check_svg(svg), [], only)
            self.assertEqual(len(re.findall(r'fill="var\(--accent\)"', svg)), (2 if only else 0), only)   # SE's fill and dot; DE's fill and the named swatch
        # without accent_only the highest class is the accent's own colour (no named members to give it to)
        plain = draw(shape, **CUTS_STYLE)[0]
        self.assertRegex(plain, r'<path [^>]*fill="var\(--accent\)"[^>]*data-code="SE"')
        self.assertNotIn('data-part="legend named"', plain)

    def test_story_class_fills_stay_light_apart_and_over_the_land(self):
        """The story page's three classes (wbkit.STORY_CLASS_FILLS, member_map and rankbar alike) resolved over the page's tokens: each
        far from the accent (delta E 40 at least) and of no red hue (a* under 4: the named members' red has one meaning in the chart), the
        lowest and the middle neutral and lighter than the accent by far (20 L*), the highest a warm grey darker than the middle, the three
        apart from each other (CIE76 delta E 5 at least) and each two neighbours wbkit.GREY_STEP_L L* apart or more (q1 1129: three greys
        11 and 12 L* apart read as hard to tell apart), and the land of no member (STORY_EMPTY) paler than the lowest and still apart
        from it and from the ground (delta E 4); the map draws that land on a story page with classes."""
        tok = {"--t-title": "#292928", "--accent": "#c93f2b", "--bg": "#f8f6f3"}
        def rgb(c):
            c = c.strip()
            if c.startswith("var("):
                name, _, fb = c[4:-1].partition(",")   # var(--name, fallback): a page with no colour set draws the fallback
                return rgb(tok[name.strip()]) if name.strip() in tok else rgb(fb)
            if c.startswith("#"): return [int(c[i:i + 2], 16) for i in (1, 3, 5)]
            m = re.fullmatch(r"color-mix\(in srgb, (.+?) (\d+)%, (.+)\)", c)
            a, p, b = rgb(m[1]), int(m[2]) / 100, rgb(m[3])
            return [round(p * x + (1 - p) * y) for x, y in zip(a, b)]
        def lab(c):
            lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
            r, g, b = (lin(v / 255) for v in rgb(c))
            f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
            X, Y, Z = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, 0.2126 * r + 0.7152 * g + 0.0722 * b, (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883
            return 116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))
        de = lambda a, b: sum((x - y) ** 2 for x, y in zip(lab(a), lab(b))) ** 0.5
        lo, mid, hi = K.STORY_CLASS_FILLS
        self.assertEqual(member_map.STORY_FILLS, K.STORY_CLASS_FILLS)
        L = lambda c: lab(c)[0]
        for c in (lo, mid): self.assertGreater(L(c) - L("var(--accent)"), 20, c)
        for a, b in ((lo, mid), (mid, hi)): self.assertGreaterEqual(L(a) - L(b), K.GREY_STEP_L, (a, b))
        for c in (lo, mid, hi):
            self.assertGreaterEqual(de(c, "var(--accent)"), 40, c); self.assertLess(abs(lab(c)[1]), 4, f"{c}: a class of no red hue")
        a_, b_ = lab(mid)[1:], lab(lo)[1:]; self.assertLess(max(abs(a_[0]), abs(a_[1])), 4, "the middle class is a neutral grey, not a second hue")
        self.assertTrue(0 < lab(hi)[2] < 10, "the highest class is a warm grey (a little yellow, low chroma), not a tint of the accent")
        self.assertGreater(L(lo), L(mid)); self.assertGreater(L(mid), L(hi)); self.assertGreater(L(K.STORY_EMPTY), L(lo))
        for a, b in ((lo, mid), (mid, hi), (lo, hi), (lo, K.STORY_EMPTY)): self.assertGreaterEqual(de(a, b), 5, (a, b))
        self.assertGreaterEqual(de(K.STORY_EMPTY, "var(--bg)"), 4)   # the land on the ground: as far apart as on the hand-made sample page (4.2)
        svg = draw((lambda r, d, n: (r, {**d, "accent_only": []}, n))(*with_cuts(eu(), (20, 40))), **CUTS_STYLE)[0]
        self.assertIn(f'fill="{K.STORY_EMPTY}" stroke="var(--bg)" stroke-width="0.5" data-part="land"', svg)
        self.assertIn('fill="var(--empty)" stroke="var(--bg)" stroke-width="0.5" data-part="land"', self.draw_cuts(with_cuts(eu(), (20, 40)))[0])   # no story: as before

    def test_three_classes_each_member_in_its_class_and_the_cuts_are_the_tick_entries(self):
        shape = with_cuts(eu(), (20, 40), example=["DE"])
        svg = self.draw_cuts(shape)[0]
        cls = {m.group(1): m.group(2) for m in re.finditer(r'<path [^>]*data-code="([A-Z]+)" data-class="(lo|mid|hi)"', svg)}
        want = {c: "hi" if v >= 40 else "mid" if v >= 20 else "lo" for c, v in EU_VALUES.items()}
        self.assertEqual(cls, want)
        fills = {m[1]: m[0] for m in re.findall(r'<path [^>]*?fill="([^"]+)"[^>]*data-code="([A-Z]+)"', svg)}
        self.assertEqual({c: f for c, f in fills.items()}, {c: member_map.CLASS_FILLS[("lo", "mid", "hi").index(k)] for c, k in want.items()})
        self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)"', svg), ["hi", "mid", "lo"])
        # the printed cuts are the ticks' entries, nothing else carries the cut numbers
        self.assertIn('data-src="fact:mc_axis.tick1"', svg); self.assertIn('data-src="fact:mc_axis.tick2"', svg)
        self.assertEqual(check_svg(svg), [])
        texts = printed(svg)
        self.assertIn("40 及以上", texts); self.assertIn("20 至不足 40", texts); self.assertIn("|不足 20", texts)

    def test_legend_first_is_one_row_tight_above_the_map_each_cell_a_class_its_range_and_its_count(self):
        """legend_first=on: exactly one legend row, right above the map: three cells (the highest class first), each a swatch, the class
        named by its range (the cuts' tick entries) and its member count (a ledger entry); the call-outs of the classes' examples (highest,
        nearest the middle of the cuts, lowest) say the member and its value only, so no class's range or count is said twice."""
        shape = with_cuts(eu(), (20, 40))
        svg = self.draw_cuts(shape)[0]
        sw = re.findall(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)"[^>]*data-part="legend" data-class="(\w+)"', svg)
        self.assertEqual([c[4] for c in sw], ["hi", "mid", "lo"])
        self.assertEqual(len({c[1] for c in sw}), 1)                                    # one row
        self.assertEqual(sorted(float(c[0]) for c in sw), [float(c[0]) for c in sw])      # left to right
        for i, key in enumerate(("lo", "mid", "hi")): self.assertIn(f'data-src="fact:mc_{key}"', svg)
        texts = printed(svg).split("|")
        cells = [t for t in texts if "个成员" in t]
        self.assertEqual(cells, ["40 及以上 · 2 个成员", "20 至不足 40 · 3 个成员", "不足 20 · 4 个成员"])   # each cell one run: its range, then its count
        for rng in ("40 及以上", "20 至不足 40", "不足 20"): self.assertEqual(sum(rng in t for t in texts), 1, rng)   # said once
        self.assertEqual(len(re.findall(r'<tspan font-weight="700"><tspan data-src="fact:mc_axis', svg)) + len(re.findall(r'<tspan font-weight="700">不足 <tspan data-src="fact:mc_axis', svg)), 3)   # the range bold
        self.assertEqual(len(re.findall(r'<tspan fill="var\(--t-sec\)"> · <tspan data-src="fact:mc_(?:lo|mid|hi)"', svg)), 3)                  # the count grey
        # the row stands tight above the map: under the head, its text box ending within a label's height of the map's top
        map_top = min(float(m) for m in re.findall(r'<clipPath id="mm-clip"><rect x="[0-9.]+" y="([0-9.]+)"', svg))
        row_y = float(sw[0][1]) + float(sw[0][3])
        self.assertLess(map_top - row_y, member_map.K.knob({}, member_map.NODE, "size") * 1.2); self.assertGreater(map_top, row_y)
        # the call-outs: the classes' examples, each its name and its value only
        self.assertEqual(sorted(re.findall(r'<circle [^>]*fill="var\(--t-title\)" data-code="([A-Z]+)"', svg)), ["AT", "LU", "SE"])
        joined = "|".join(texts)
        for block in ("瑞典|57.3", "奥地利|33.5", "卢森堡|4.2"): self.assertIn(block, joined)
        self.assertNotIn("如", joined); self.assertNotIn("这一档", joined)
        self.assertEqual(check_svg(svg), [])
        compact = self.draw_cuts(shape, legend_first="off")[0]
        self.assertNotIn("fact:mc_lo", compact); self.assertNotIn("个成员", printed(compact))
        self.assertEqual(len(re.findall(r'data-part="legend" data-class', compact)), 3)
        self.assertEqual(check_svg(compact), [])

    def test_a_class_row_wider_than_the_picture_falls_back_to_the_compact_legend(self):
        narrow = self.draw_cuts(with_cuts(eu(), (20, 40)), width=480)[0]
        self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)"', narrow), ["hi", "mid", "lo"])
        self.assertNotIn("个成员", printed(narrow)); self.assertEqual(check_svg(narrow), [])
        self.assertIn("个成员", printed(self.draw_cuts(with_cuts(eu(), (20, 40)), width=560)[0]))

    def test_a_class_with_no_member_holding_a_text_still_has_its_legend_cell(self):
        shape = with_cuts(eu(), (20, 30))     # the middle class is DE and FR, neither of which carries a text
        svg = self.draw_cuts(shape)[0]
        self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)"', svg), ["hi", "mid", "lo"])
        self.assertIn("20 至不足 30 · 2 个成员", printed(svg).split("|"))
        self.assertEqual(sorted(re.findall(r'<circle [^>]*fill="var\(--t-title\)" data-code="([A-Z]+)"', svg)), ["LU", "SE"])
        self.assertEqual(check_svg(svg), [])

    def test_callout_ends_keeps_only_the_highest_and_the_lowest(self):
        svg = self.draw_cuts(with_cuts(eu(), (20, 40), example=["DE"]), legend_first="off")[0]
        self.assertEqual(len(re.findall(r'data-part="leader"', svg)), 2)
        self.assertEqual(sorted(re.findall(r'<circle [^>]*fill="var\(--t-title\)" data-code="([A-Z]+)"', svg)), ["LU", "SE"])
        # with legend_first=on the middle class's example is called out too (AT: nearer the middle of the cuts than DE)
        svg = self.draw_cuts(with_cuts(eu(), (20, 40), example=["DE"]))[0]
        self.assertEqual(sorted(re.findall(r'<circle [^>]*fill="var\(--t-title\)" data-code="([A-Z]+)"', svg)), ["AT", "LU", "SE"])
        every = self.draw_cuts(with_cuts(eu(), (20, 40)), callout_ends="off")[0]
        self.assertEqual(len(re.findall(r'data-part="leader"', every)), 6)

    def test_small_marker_rings_only_the_countries_too_small_to_see(self):
        shape = with_cuts(eu(), (20, 40))
        on = self.draw_cuts(shape)[0]
        marked = re.findall(r'data-part="marker" data-code="([A-Z]+)"', on)
        self.assertIn("MT", marked); self.assertNotIn("DE", marked); self.assertNotIn("SE", marked)
        off = self.draw_cuts(shape, small_marker="off")[0]
        self.assertNotIn('data-part="marker"', off)

    def test_q5_like_range_has_its_own_cuts_and_no_constant_of_the_other_shape(self):
        shape = with_cuts((lambda r, d, n: (r, d, n))(*build("t", Q5_VALUES, Q5_NAMES, {c: list(geo.PT[c]) for c in Q5_VALUES})), (15, 20), tick_texts=["15", "20"], example=["ES"])
        svg = self.draw_cuts(shape)[0]
        texts = printed(svg)
        self.assertIn("20 及以上", texts); self.assertIn("15 至不足 20", texts); self.assertIn("|不足 15", texts)
        for const in ("40", "至不足 40", "|不足 20", "40 及以上"): self.assertNotIn(const, texts, const)
        cls = {m.group(1): m.group(2) for m in re.finditer(r'<path [^>]*data-code="([A-Z]+)" data-class="(lo|mid|hi)"', svg)}
        self.assertEqual(cls, {c: "hi" if v >= 20 else "mid" if v >= 15 else "lo" for c, v in Q5_VALUES.items()})
        self.assertEqual(check_svg(svg), [])

    def test_the_scale_turns_a_printed_cut_into_the_rows_unit(self):
        rows, data, names = eu()
        rows = [dict(r, value=r["value"] / 100) if "value" in r else r for r in rows]
        shape = with_cuts((rows, data, names), (20, 40), scale=100.0)
        svg = self.draw_cuts(shape)[0]
        self.assertEqual(len(re.findall(r'data-class="hi"', svg)), 2 + 1)    # SE and FI as paths and the legend's swatch

    def test_its_refusals_for_classes(self):
        def refuse(want, shape, **style):
            rows, data, names = shape
            geo.NE = SHAPES; K.setup(rows, names, run.tables)
            with self.assertRaisesRegex(Refused, want): member_map.draw({"data": data, "style": {"member_map": {**CUTS_STYLE, **style}}})
        refuse("needs data.classes", eu())
        refuse("not ascending", with_cuts(eu(), (40, 20)))
        refuse("not ascending", with_cuts(eu(), (20, 20)))
        rows, data, names = with_cuts(eu(), (20, 40))
        refuse("two axis tick entries", (rows, {**data, "classes": {**data["classes"], "cuts": ["fact:mp_se", "fact:mp_fi"]}}, names))   # a typed or non-tick entry
        refuse("two axis tick entries", (rows, {**data, "classes": {**data["classes"], "cuts": [data["classes"]["cuts"][0]]}}, names))
        refuse("no number above 0", (rows, {**data, "classes": {**data["classes"], "scale": 0}}, names))
        refuse("is not the number of cells", (rows, {**data, "classes": {**data["classes"], "counts": {**data["classes"]["counts"], "lo": "fact:mc_hi"}}}, names))
        refuse("is no number", with_cuts(eu(), (20, 40), tick_texts=["twenty", "40"]))
        rows2 = [r for r in rows if r.get("src") != "fact:mc_axis.tick2"]
        refuse("no ledger entry|not a ledger|tick2", (rows2, data, names))


class PageSize(unittest.TestCase):
    """On a story page the map draws at the page's note size (story.FIXED): its call-outs as large as the other charts' labels or larger, on
    the EU shape and the World Bank shape, at the column's width and at a side picture's, every text clear of every other (the leaf's own
    box check) and inside the picture."""
    def test_the_call_outs_are_at_least_the_page_s_label_size(self):
        import story
        size = story.FIXED["member_map"]["size"]
        floor = min(v["size"] for k, v in story.FIXED.items() if k not in story.TEXT_BLOCKS and k != "bignums" and "size" in v)
        self.assertGreaterEqual(size, floor)
        for name, shape, cuts in (("eu", eu, (20, 40)), ("wb", wb, (5, 10))):
            for width in (960, 716):
                for style in (dict(CUTS_STYLE, callout_ends="off"), {}):
                    sh = with_cuts(shape(), cuts) if style else shape()
                    svg = draw(sh, size=size, width=width, **style)[0]
                    self.assertEqual(check_svg(svg), [], (name, width))
                    calls = re.findall(r'<text [^>]*font-size="([0-9.]+)"[^>]*><tspan data-src="(?:name:[^"]*|fact:mp_[a-z]+)"', svg)
                    self.assertTrue(calls, name)
                    self.assertGreaterEqual(min(float(c) for c in calls), size, (name, width))


class ReadingLine(unittest.TestCase):
    """data "how": the map's reading line under its head, over its legend and the map (wbkit.reading_line), on the EU and the World Bank
    shapes, with the class row and with the compact legend; every text clear of every other (the leaf's box check)."""
    def test_the_line_stands_under_the_head_over_the_legend_and_the_map(self):
        for name, shape, cuts in (("eu", eu, (20, 40)), ("wb", wb, (5, 10))):
            for style in (CUTS_STYLE, {}):
                rows, data, names = with_cuts(shape(), cuts) if style else shape()
                how = W("颜色按") + [{"src": data["ends"]["hi"]}] + W("这一年的值分档；两侧点名的成员每档一个，含最高和最低。")
                geo.NE = SHAPES; K.setup(rows, names, run.tables); K.OVERLAY = []
                try: svg = member_map.draw({"data": dict(data, how=how), "style": {"member_map": dict(style, size=14, width=960)}})[0]; ov = K.OVERLAY
                finally: K.OVERLAY = None
                self.assertEqual(check_svg(svg), [], name)
                groups, lines = reading_drawn(svg, ov)
                self.assertEqual(groups, 1, name)
                ys = [y for _, y in lines]
                legend = [float(y) + 14 * 0.8 for y in re.findall(r'<rect x="[\d.]+" y="([\d.]+)"[^>]*data-part="legend"', svg)]
                map_top = float(re.search(r'<clipPath id="mm-clip"><rect x="[0-9.]+" y="([0-9.]+)"', svg)[1])
                self.assertGreater(min(ys), 22 + 4, name)
                self.assertLess(max(ys) + 14 * 0.25, min(legend + [map_top]) - 14 * 0.9, (name, ys, legend))   # over the legend's text and the map

def story_page_legend(mod, shape, style, only, shapes=None):
    """(svg, overlay lines, tools' page-rules legend reading or None) of the map drawn as a story page draws it (wbkit.OVERLAY a list:
    the words with no ledger entry go over the picture as html, story.overlay) with accent_only `only`, on a bare themed page: the svg
    (class pub-chart) and its overlay div after it. The reading is None when PAGE_RULES (that script's path, outside the repo) is not set."""
    import subprocess, tempfile
    import story
    rows, data, names = shape
    if shapes: geo.NE = shapes
    K.setup(rows, names, run.tables); K.OVERLAY = []
    try: svg, w, h = mod.draw({"data": {**data, "accent_only": only}, "style": {mod.__name__: dict(style)}}); ov = K.OVERLAY
    finally: K.OVERLAY = None
    rules = os.environ.get("PAGE_RULES")
    if not rules: return svg, ov, None
    css = ("<style>svg{--accent:#c93f2b;--t-title:#292928;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;" + K.page_vars("#c93f2b") + "}</style>")
    page = ("<!doctype html><meta charset=utf-8><h1>t</h1><div class=\"fig\">" + svg.replace(">", ">" + css, 1).replace(f'class="{mod.__name__}"', f'class="{mod.__name__} pub-chart"', 1)
            + story.overlay(ov, (w, h)) + "</div>")
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "page.html")
        with open(p, "w", encoding="utf-8") as f: f.write(page)
        out = subprocess.run([sys.executable, "-I", rules, p], capture_output=True, text=True, check=True).stdout
    return svg, ov, json.loads(out)["legend"]


class DirectLabels(unittest.TestCase):
    """(11-29) On a story page the accent's line (its swatch and the words map.legend.named) stands only where some member in the accent is
    not called out with its name and value on the map (wbkit.named_row): q1's Sweden 65.4% at its country says it better than a key. A
    member in the accent that is called out: no line, no swatch, anywhere (svg or the words over the picture), and the class row passes
    tools' page rules' legend reading (PAGE_RULES) as it does with no accent; one that is not called out: the line as before (the svg
    swatch, the words over the picture)."""
    named = staticmethod(lambda hot=(): K.plain(K.named_key_segs(set(hot)), "k"))   # the accent's line: the colour's word and the names of the members in the accent

    def test_the_accents_line_stands_only_for_a_member_not_called_out(self):
        for name, shape, style in (("class row", lambda: with_cuts(eu(), (20, 40)), CUTS_STYLE), ("compact classes", lambda: with_cuts(wb(), (5, 10)), dict(classes="cuts")),
                                   ("ramp eu", eu, {}), ("ramp wb", wb, {})):
            svg0, _, _ = story_page_legend(member_map, shape(), style, [], SHAPES)
            called = set(re.findall(r'<circle [^>]*data-code="([A-Z0-9]+)"', svg0))   # the call-out dots: each with its name and value
            codes = sorted(c["code"] for c in shape()[1]["cells"])
            on, off = sorted(called)[0], next(c for c in codes if c not in called)
            for only, row in (([on], False), ([off], True)):
                svg, ov, got = story_page_legend(member_map, shape(), style, only, SHAPES)
                self.assertEqual(check_svg(svg), [], (name, only))
                self.assertEqual(len(re.findall(r'<rect [^>]*fill="var\(--accent\)" data-part="legend named"/>', svg)), int(row), (name, only))
                self.assertEqual([o["text"] for o in ov].count(self.named(only)) + int(self.named(only) in printed(svg)), int(row), (name, only))   # (names make the line a ledger run: in the svg)
                self.assertRegex(svg, r'<path [^>]*fill="var\(--accent\)"[^>]*data-code="%s"' % (on if not row else off))
                if got is not None and not row and style:   # PAGE_RULES set: the class rows' legend passes, read as with no accent
                    self.assertEqual(got["result"], "pass", (name, got))
                    self.assertEqual(got, story_page_legend(member_map, shape(), style, [], SHAPES)[2], name)

class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, shapes=SHAPES, **style):
        rows, data, names = eu()
        if edit: edit(data, rows)
        geo.NE = shapes
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            member_map.draw({"data": data, "style": {"member_map": style}})

    def test_with_accent_only_the_steps_are_one_grey_and_only_the_listed_members_red(self):
        """A story page gives accent_only (the members the section's headline names): the members fill by GREY_RAMP's steps, the listed
        ones in the accent, the legend's steps grey with one accent swatch where a listed member is not called out (AT, AUS are; DE, CHN are
        not); none listed, no red at all; the texts are the same."""
        for n, (rows, data, names) in {"eu": eu(), "wb": wb()}.items():
            first = sorted(c["code"] for c in data["cells"])[0]
            for only in ([first], [{"eu": "DE", "wb": "CHN"}[n]], []):
                svg = draw((rows, {**data, "accent_only": only}, names))[0]
                fills = {m[1]: m[0] for m in re.findall(r'<(?:path|rect) [^>]*?fill="([^"]+)"[^>]*data-code="([A-Z0-9]+)"', svg)}
                self.assertEqual({c for c, f in fills.items() if "--accent" in f}, set(only), (n, only))
                self.assertLessEqual({f for c, f in fills.items() if c not in only}, set(K.GREY_RAMP), (n, only))
                self.assertEqual(re.findall(r'<rect [^>]*fill="([^"]+)" data-part="legend" data-role="legend"/>', svg), K.GREY_RAMP, (n, only))
                self.assertEqual(len(re.findall(r'fill="var\(--accent\)" data-part="legend named"', svg)), int(only[:1] in (["DE"], ["CHN"])), (n, only))
                self.assertEqual(check_svg(svg), [], (n, only))
                plain = draw((rows, data, names))[0]
                from collections import Counter
                extra = Counter(re.findall(r"<tspan[^>]*>([^<]*)</tspan>", svg)) - Counter(re.findall(r"<tspan[^>]*>([^<]*)</tspan>", plain))
                # the legend line carries the names of the members in the accent (its words stand in the line's own run)
                self.assertEqual(extra, Counter([names[c] for c in only]) if only[:1] in (["DE"], ["CHN"]) else Counter(), (n, only))
                self.assertFalse(Counter(re.findall(r"<tspan[^>]*>([^<]*)</tspan>", plain)) - Counter(re.findall(r"<tspan[^>]*>([^<]*)</tspan>", svg)), (n, only))

    def test_neighbouring_grey_steps_stand_grey_step_l_apart(self):
        """q1 1129 (an image review: "the three map greys are very close and hard to tell apart"): every two neighbouring grey steps a
        story map draws stand wbkit.GREY_STEP_L (15, ColorBrewer's Greys of 3 to 5 classes) CIELAB L* apart or more, on the page's tokens:
        the five steps of GREY_RAMP (the map of steps), the three classes (classes=cuts) and the lightest step over the land of no member.
        Read off the drawn maps of two shapes (a Eurostat percent map, a World Bank map with units), the grey fills of the members."""
        L = lambda c: lab_of(c)[0]
        for n, (rows, data, names) in {"eu": eu(), "wb": wb()}.items():
            svg = draw((rows, {**data, "accent_only": []}, names))[0]
            greys = sorted({m for m in re.findall(r'<(?:path|rect) [^>]*?fill="([^"]+)"[^>]*data-code="[A-Z0-9]+"', svg)}, key=L, reverse=True)
            self.assertGreaterEqual(len(greys), 3, n)
            ramp = [L(c) for c in K.GREY_RAMP]
            for a_, b_ in zip(ramp, ramp[1:]): self.assertGreaterEqual(a_ - b_, K.GREY_STEP_L, (n, ramp))
            for a_, b_ in zip(greys, greys[1:]): self.assertGreaterEqual(L(a_) - L(b_), K.GREY_STEP_L, (n, a_, b_))
            self.assertGreater(L("var(--empty)"), L(K.GREY_RAMP[0]), n)   # the land of no member paler than the lightest step
            # a text on a step (the tile map's names and values) keeps WCAG AA's 4.5:1, dark below GREY_LIGHT_INK and white from it
            for i, c in enumerate(K.GREY_RAMP):
                self.assertGreaterEqual(contrast(c, "#1f1e1d" if i < K.GREY_LIGHT_INK else "#ffffff"), 4.5, (i, c))
            cut = with_cuts((rows, data, names), (20, 40) if n == "eu" else (5, 10))
            svg = draw((cut[0], {**cut[1], "accent_only": []}, cut[2]), **CUTS_STYLE)[0]
            greys = sorted({m for m in re.findall(r'<path [^>]*?fill="([^"]+)"[^>]*data-code="[A-Z0-9]+"', svg)}, key=L, reverse=True)
            self.assertEqual(len(greys), 3, (n, greys))
            for a_, b_ in zip(greys, greys[1:]): self.assertGreaterEqual(L(a_) - L(b_), K.GREY_STEP_L, (n, a_, b_))

    def test_its_refusals(self):
        self.refuse("fewer than 4 cells", lambda d, r: d.__setitem__("cells", d["cells"][:3]))
        self.refuse("come twice", lambda d, r: d["cells"].append(dict(d["cells"][0])))
        self.refuse("are not codes", lambda d, r: d["cells"][0].__setitem__("code", "no good"))
        self.refuse("no \\[lon, lat\\]", lambda d, r: d["cells"][0].__setitem__("at", [200, 10]))
        self.refuse("lies inside no country", lambda d, r: d["cells"][0].__setitem__("at", [-30.0, 40.0]))
        self.refuse("lie in one country", lambda d, r: d["cells"][1].__setitem__("at", d["cells"][0]["at"]))
        self.refuse("no Natural Earth file", shapes=None)
        self.refuse("is not a series of the request", lambda d, r: d["cells"][0].__setitem__("value", "series:t/ZZ:2024:OBS_VALUE"))
        self.refuse("ends needs", lambda d, r: d.pop("ends"))
        self.refuse("is not the text of the member", lambda d, r: d["ends"].__setitem__("hi", d["ends"]["lo"]))
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("共 5 档")))
        self.refuse("off its range", width=400)

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "member_map.py"), encoding="utf-8") as fh: src = fh.read().lower()
        for w in ("gas", "coal", "solar", "wind", "russia", "energy", "oil", "nuclear", "eurostat", "世界银行", "欧盟", "能源"):
            self.assertNotIn(w, src, w)


if __name__ == "__main__":
    unittest.main()
