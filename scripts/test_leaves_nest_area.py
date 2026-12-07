"""Self-test of the nest_area layer (runtime/leaves_py/glyph_row.py NestFrame / cl_nest_area): two or three members as nested squares or
circles, each shape's area its value, the ratio of the largest to the smallest under the stack. Two data shapes of other magnitudes and
units, the values as published (ledger texts and words test-only; layer 1 writes the real ones):
  - World Bank EN.GHG.CO2.PC.CE.AR5 at 2024, tonnes per head: the USA, China and Nigeria (three members, a ratio of 24), and the USA with
    India (two members, a ratio of 6);
  - Eurostat nrg_ind_ren REN, PC, at 2025, per cent: Sweden, Germany and Slovakia (a ratio of 4), and Sweden with Malta (two members).
Checks: every shape's area over the largest's is its value over the largest value, squares share a corner and circles a base line, the
smaller inside the larger; the accent on one shape only; every digit inside a marked ledger run (the ratio and the values are ledger
entries); at widths 520 and 1140 and label sizes 12 and 14, both shapes: every text inside the picture, no two texts overlapping, no
leader through a text but the label it ends at; the refusals keep the layer's rules; the file holds no topic word.
Run: python3 -I -B scripts/test_leaves_nest_area.py"""
import json
import math
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEAVES = os.path.join(ROOT, "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import glyph_row  # noqa: E402
import run  # noqa: E402
import story  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
WB = {"IND": 2.174, "NGA": 0.567, "CHN": 9.315, "USA": 13.624}
WB_NAMES = {"IND": "India", "NGA": "Nigeria", "CHN": "China", "USA": "United States"}
EU = {"SE": 65.4, "DE": 23.9, "SK": 16.3, "MT": 18.8}
EU_NAMES = {"SE": "Sweden", "DE": "Germany", "SK": "Slovakia", "MT": "Malta"}


def build(table, year, vals, names, places, unit, ratio_places=1, accent=None):
    """The shape for the members `vals` (code -> value): their cells, printed values, names, and the ratio of the largest to the smallest."""
    rows, items = [], []
    for c, v in vals.items():
        src = f"series:{table}/{c}:{year}:OBS_VALUE"
        rows += [{"src": src, "table": table, "dims": {"geo": c}, "time": year, "value": v},
                 {"src": f"fact:v_{c.lower()}", "text": f"{v:.{places}f}"}, {"src": K.name_row(c, "place"), "text": names[c]}]
        items.append({"code": c, "value": src, "text": f"fact:v_{c.lower()}"})
    rows.append({"src": "fact:ratio", "text": f"{max(vals.values()) / min(vals.values()) if min(vals.values()) else 1:.{ratio_places}f}"})
    data = {"title": W("The measure"), "unit": W(unit), "items": items, "ratio": {"src": "fact:ratio", "words": W(" times the smallest")},
            "accent": accent or max(vals, key=vals.get), "footnote": W("As published")}
    return rows, data, dict(names)


def wb3(): return build("co2", "2024", {c: WB[c] for c in ("USA", "CHN", "NGA")}, WB_NAMES, 1, "tonnes per head")
def wb2(): return build("co2", "2024", {c: WB[c] for c in ("USA", "IND")}, WB_NAMES, 1, "tonnes per head")
def eu3(): return build("nrg", "2025", {c: EU[c] for c in ("SE", "DE", "SK")}, EU_NAMES, 1, "percent", accent="SK")
def eu2(): return build("nrg", "2025", {c: EU[c] for c in ("SE", "MT")}, EU_NAMES, 1, "percent")
SHAPES = {"wb3": (wb3, WB), "wb2": (wb2, WB), "eu3": (eu3, EU), "eu2": (eu2, EU)}


def draw(spec, **style):
    rows, data, names = spec
    K.setup(rows, names, run.tables)
    return glyph_row.draw_nest({"data": data, "style": {"nest_area": style}})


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


def shapes(svg):
    """{code: dict(kind, fill, area-ish size, left, right, top, bottom, cx)} of every shape drawn."""
    out = {}
    for m in re.finditer(r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)" fill="([^"]+)"[^>]*data-code="([A-Z]+)" data-nest="square"', svg):
        x, y, w, h = (float(m.group(i)) for i in range(1, 5))
        out[m.group(6)] = dict(kind="square", fill=m.group(5), area=w * h, left=x, right=x + w, top=y, bottom=y + h, cx=x + w / 2)
    for m in re.finditer(r'<circle cx="([0-9.]+)" cy="([0-9.]+)" r="([0-9.]+)" fill="([^"]+)"[^>]*data-code="([A-Z]+)" data-nest="circle"', svg):
        cx, cy, r = (float(m.group(i)) for i in range(1, 4))
        out[m.group(5)] = dict(kind="circle", fill=m.group(4), area=math.pi * r * r, left=cx - r, right=cx + r, top=cy - r, bottom=cy + r, cx=cx)
    return out


def text_boxes(svg):
    out = []
    for m in re.finditer(r'<text x="([0-9.]+)" y="([0-9.]+)" font-size="([0-9.]+)" text-anchor="(\w+)"[^>]*>(.*?)</text>', svg):
        x, y, sz = float(m.group(1)), float(m.group(2)), float(m.group(3))
        t = re.sub(r"<[^>]+>", "", m.group(5))
        out.append(K.text_box(x, y, sz, K.tw(t, sz), m.group(4)) + (t,))
    return out


def leaders(svg):
    return [(m.group(5), tuple(float(m.group(i)) for i in range(1, 5)))
            for m in re.finditer(r'<line x1="([0-9.]+)" y1="([0-9.]+)" x2="([0-9.]+)" y2="([0-9.]+)" stroke="var\(--t-sec\)" stroke-width="0.8" data-leader="([^"]*)"', svg)]


def cut(seg, box):
    """Whether the segment (x1, y1, x2, y2) meets the box (sampled finely: a leader is short and straight)."""
    (x1, y1, x2, y2), n = seg, 200
    return any(box[0] < x1 + (x2 - x1) * t / n < box[2] and box[1] < y1 + (y2 - y1) * t / n < box[3] for t in range(n + 1))


class Picture(unittest.TestCase):
    def all(self):
        for name, (mk, vals) in SHAPES.items():
            for shape in ("square", "circle"):
                for w in (520, 1140):
                    for sz in (12, 14):
                        yield name, vals, shape, w, sz, draw(mk(), shape=shape, width=w, size=sz)

    def test_every_shape_has_the_area_of_its_value(self):
        for name, vals, shape, w, sz, (svg, _, _) in self.all():
            got = shapes(svg); codes = list(SHAPES[name][0]()[1]["items"])
            codes = [i["code"] for i in codes]
            self.assertEqual(set(got), set(codes), (name, shape))
            big = max(codes, key=lambda c: vals[c])
            for c in codes:
                self.assertAlmostEqual(got[c]["area"] / got[big]["area"], vals[c] / vals[big], places=3, msg=(name, shape, w, sz, c))
                self.assertEqual(got[c]["kind"], shape)

    def test_the_smaller_shape_stands_inside_the_larger(self):
        for name, vals, shape, w, sz, (svg, _, _) in self.all():
            got = shapes(svg)
            order = sorted(got, key=lambda c: -vals[c])
            for outer, inner in zip(order, order[1:]):
                o, i = got[outer], got[inner]
                self.assertAlmostEqual(o["bottom"], i["bottom"], delta=0.02)            # one base line
                if shape == "square": self.assertAlmostEqual(o["left"], i["left"], delta=0.02)   # one corner
                else: self.assertAlmostEqual(o["cx"], i["cx"], delta=0.02)                 # one axis
                self.assertGreaterEqual(i["left"], o["left"] - 0.02); self.assertLessEqual(i["right"], o["right"] + 0.02)
                self.assertGreaterEqual(i["top"], o["top"] - 0.02)

    def test_one_accent_and_every_other_shape_grey(self):
        for name, (mk, vals) in SHAPES.items():
            rows, data, names = mk()
            svg = draw((rows, data, names))[0]
            hot = [c for c, s in shapes(svg).items() if s["fill"] == "var(--accent)"]
            self.assertEqual(hot, [data["accent"]], name)
        none = draw(wb3(), accent_one="none")[0]
        self.assertTrue(all(s["fill"] != "var(--accent)" for s in shapes(none).values()))
        low = draw(wb3(), accent_one="NGA")[0]
        self.assertEqual([c for c, s in shapes(low).items() if s["fill"] == "var(--accent)"], ["NGA"])
        self.assertEqual([c for c, s in shapes(draw(wb3(), accent_one="min")[0]).items() if s["fill"] == "var(--accent)"], ["NGA"])

    def test_every_digit_is_a_marked_ledger_run_and_the_ratio_is_the_entry(self):
        for name, vals, shape, w, sz, (svg, _, _) in self.all():
            self.assertEqual(check_svg(svg), [], (name, shape, w, sz))
            self.assertRegex(svg, r'<tspan data-src="fact:ratio">[0-9.]+</tspan>')
            for c in shapes(svg): self.assertIn(f'data-src="fact:v_{c.lower()}"', svg)
            self.assertIn("times the smallest", re.sub(r"<[^>]+>", "", svg))

    def test_the_ratio_lead_words_stand_before_the_number(self):
        for mk, vals in ((wb3, WB), (eu3, EU)):
            rows, data, names = mk()
            data["ratio"]["lead"] = W("The largest is above the smallest by")
            svg = draw((rows, data, names))[0]
            self.assertEqual(check_svg(svg), [])
            plain = re.sub(r"<[^>]+>", "", svg)
            self.assertLess(plain.index("The largest is above the smallest by"), plain.index("times the smallest"))
            self.assertRegex(svg, r"smallest by</tspan></text><text[^>]*><tspan data-src=\"fact:ratio\">[0-9.]+</tspan>")
            d2 = dict(data, ratio=dict(data["ratio"], lead=W("Twice 2")))
            with self.assertRaises(K.Refused): draw((rows, d2, names))

    def test_every_text_is_inside_and_none_overlaps_another_or_a_leader(self):
        for name, vals, shape, w, sz, (svg, W_, H) in self.all():
            boxes = text_boxes(svg)
            self.assertGreaterEqual(len(boxes), 5)
            for i, a in enumerate(boxes):
                self.assertTrue(a[0] >= -0.5 and a[1] >= -0.5 and a[2] <= W_ + 0.5 and a[3] <= H + 0.5, (name, shape, w, sz, a[4]))
                for b in boxes[i + 1:]:
                    self.assertFalse(a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3], (name, shape, w, sz, a[4], b[4]))
            for code, seg in leaders(svg):
                hit = [b[4] for b in boxes if cut(seg, b)]
                self.assertEqual(hit, [], (name, shape, w, sz, code, hit))   # a leader ends clear of its label's box and meets no other text
            # and no shape lies under a text
            for s in shapes(svg).values():
                for b in boxes: self.assertFalse(s["left"] < b[2] and b[0] < s["right"] and s["top"] < b[3] and b[1] < s["bottom"] and b[4] != "", (name, shape, w, sz, b[4]))

    def test_the_stack_shrinks_to_fit_its_labels_on_a_narrow_board(self):
        long = build("co2", "2024", {c: WB[c] for c in ("USA", "CHN", "NGA")}, {**WB_NAMES, "USA": "United States of America"}, 1, "t")
        wide = shapes(draw(long, width=1140, size=16)[0])["USA"]
        narrow = shapes(draw(long, width=360, size=16)[0])["USA"]
        self.assertAlmostEqual(math.sqrt(wide["area"]), 140, delta=0.5)
        self.assertLess(math.sqrt(narrow["area"]), 140); self.assertGreaterEqual(math.sqrt(narrow["area"]), 40)

    def test_a_set_of_themed_svgs_can_be_kept(self):
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            for n, (mk, _) in SHAPES.items():
                for shape in ("square", "circle"):
                    svg, w, h = draw(mk(), shape=shape, width=600)
                    with open(os.path.join(os.environ["LEAF_SVG_DIR"], f"nest_area-{n}-{shape}.svg"), "w", encoding="utf-8") as fh: fh.write(themed(svg, w, h))


class Registered(unittest.TestCase):
    def test_the_story_pages_and_the_registry_hold_it(self):
        self.assertEqual(run.STORY_SRC["nest_area"], (glyph_row.NestFrame, glyph_row.cl_nest_area))
        self.assertIn("nest_area", story.STORY_LAYERS); self.assertIn("nest_area", story.SHORT_LAYERS)
        self.assertEqual((story.PLACE["nest_area"], story.NEEDS["nest_area"]), ("side", 420))
        with open(os.path.join(LEAVES, "knobs.json"), encoding="utf-8") as fh: reg = json.load(fh)
        node = reg["nodes"]["nest_area"]
        self.assertEqual(node["eats"], ["one_unit"])
        self.assertEqual([k["name"] for k in node["knobs"]], list(glyph_row.prod.KNOBS["nest_area"]))
        self.assertTrue(all(k.get("what") and ("options" in k or "codes" in k or {"default", "min", "max", "step"} <= set(k)) for k in node["knobs"]))
        self.assertIn("nest_area", reg["groups"]["page_short3"])
        self.assertIn("nest_area", next(r for r in reg["recipes"] if r["name"] == "page_short3")["layers"])
        self.assertIn("nest_area", run.KINDS["page_short3"][1])   # one of the page's svg layers


class Rules(unittest.TestCase):
    def refuse(self, want, edit=None, mk=None, **style):
        rows, data, names = (mk or wb3)()
        if edit: edit(data, rows)
        K.setup(rows, names, run.tables)
        with self.assertRaisesRegex(Refused, want):
            glyph_row.draw_nest({"data": data, "style": {"nest_area": style}})

    def test_the_member_count(self):
        self.refuse("holds 1 items; it nests 2 or 3", lambda d, r: d.__setitem__("items", d["items"][:1]))
        self.refuse("holds 4 items", lambda d, r: d["items"].append(dict(d["items"][0], code="ZZ")))
        self.refuse("come twice", lambda d, r: d["items"].append(dict(d["items"][0])) or d["items"].pop(1))
        self.refuse("are not codes", lambda d, r: d["items"][0].__setitem__("code", "no good"))

    def test_the_values(self):
        self.refuse("lacks a value or its printed text", lambda d, r: d["items"][0].pop("text"))
        self.refuse("neither a series of the request nor a fact", lambda d, r: d["items"][0].__setitem__("value", "nowhere"))
        self.refuse("is not a series of the request", lambda d, r: d["items"][0].__setitem__("value", "series:co2/ZZ:2024:OBS_VALUE"))
        self.refuse(r"item USA prints '9\.9' .* its value is 13\.624", lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:v_usa"), {"src": "fact:v_usa", "text": "9.9"}))
        self.refuse("is no number", lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:v_usa"), {"src": "fact:v_usa", "text": "high"}))
        zero = build("co2", "2024", {"USA": 13.624, "CHN": 9.315, "NGA": 0.0}, WB_NAMES, 1, "t", ratio_places=1)
        self.refuse("at or under zero", mk=lambda: zero)
        neg = build("co2", "2024", {"USA": 13.624, "CHN": -9.315}, WB_NAMES, 1, "t")
        self.refuse("at or under zero", mk=lambda: neg)
        tie = build("co2", "2024", {"USA": 13.624, "CHN": 13.624, "NGA": 0.567}, WB_NAMES, 1, "t")
        self.refuse("hold one value", mk=lambda: tie)
        skew = build("co2", "2024", {"USA": 1000.0, "NGA": 1.0}, WB_NAMES, 0, "t", ratio_places=0)
        self.refuse("too skewed for an area", mk=lambda: skew)

    def test_the_ratio(self):
        self.refuse("ratio is {src, words}", lambda d, r: d.pop("ratio"))
        self.refuse("ratio is {src, words}", lambda d, r: d["ratio"].pop("words"))
        self.refuse("is not in the request's ledger", lambda d, r: d["ratio"].__setitem__("src", "fact:nowhere"))
        self.refuse(r"the ratio prints '25\.0' \(fact:ratio\), the largest over the smallest value is 24\.03", lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:ratio"), {"src": "fact:ratio", "text": "25.0"}))
        self.refuse("no plain number", lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:ratio"), {"src": "fact:ratio", "text": "2403%"}))
        self.refuse("no plain number", lambda d, r: r.__setitem__(next(i for i, x in enumerate(r) if x["src"] == "fact:ratio"), {"src": "fact:ratio", "text": "many"}))
        self.refuse("hold a digit", lambda d, r: d["ratio"].__setitem__("words", W("times 2")))

    def test_the_accent_the_knobs_and_the_picture(self):
        self.refuse("accent names 'ZZ', no item", lambda d, r: d.__setitem__("accent", "ZZ"))
        self.refuse("accent names more than one", lambda d, r: d.__setitem__("accent", ["USA", "CHN"]))
        self.refuse("accent_one names 'ZZ'", accent_one="ZZ")
        self.refuse("a digit", lambda d, r: d.__setitem__("footnote", W("as of 2024")))
        self.refuse("no knob", dots=1)
        self.refuse("off its range", max_d=400)
        self.refuse("is not one of", shape="triangle")
        long = build("co2", "2024", {"USA": 13.624, "CHN": 9.315}, {"USA": "A member whose name runs on and on and on and on and on", "CHN": "China"}, 1, "t")
        self.refuse("labels .* do not fit beside a stack", mk=lambda: long, width=360)

    def test_the_file_holds_no_topic_word(self):
        with open(os.path.join(LEAVES, "glyph_row.py"), encoding="utf-8") as fh: src = fh.read().lower()
        for w in ("renewable", "solar", "wind", "energy", "eurostat", "emission", "欧盟", "能源", "可再生"):
            self.assertNotIn(w, src, w)


if __name__ == "__main__":
    unittest.main()
