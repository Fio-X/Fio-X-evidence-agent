"""Self-test of the rankbar leaf (runtime/leaves_py/rankbar.py) and of the column page's leaf layers (run.py LEAF_LAYERS):
a real ranking shape (scripts/fixtures/data_prepare/nrg_rank.csv, gross inland consumption by country, top 10 and the other
row; test-only ledger texts, the first layer writes the real ones; names from the project's reviewed zh names). Each svg
reads back with no `bad`, every digit sits inside a marked ledger run, and the refusals keep the leaf's rules. With
LEAF_SVG_DIR set the themed svgs are kept there; else they go to a temporary folder that is removed.
Run: python3 -I -B scripts/test_leaves_rankbar.py"""
import csv
import json
import math
import os
import re
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "runtime", "leaves_py"))
import findings  # noqa: E402
import prod  # noqa: E402
import rankbar  # noqa: E402
import run  # noqa: E402
import wbkit as K  # noqa: E402
from wbkit import Refused  # noqa: E402

ASSETS = os.path.join(HERE, "..", "runtime", "pi", "assets")
ZH2 = {e["iso2"]: e["zh"] for e in json.load(open(os.path.join(ASSETS, "economy-names.json"), encoding="utf-8"))["economies"]}
ZH2["EL"] = ZH2["GR"]
W = lambda t: [{"w": t}]
fmt = lambda v: f"{v:,.0f}"


def series(key, v):
    return {"src": f"series:T/{key}:2023:OBS_VALUE", "table": "T", "dims": {"k": key}, "time": "2023", "value": v}


def check_svg(svg):
    """What is wrong with a drawn svg: texts the read-back cannot place, none at all, a digit outside a marked ledger run."""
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
    css = ("<style>svg{--accent:#c93f2b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#d4d4d4;"
           "--empty:#e5e5e5;--bg:#fff;" + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


rows_in = [x for x in csv.DictReader(open(os.path.join(HERE, "fixtures", "data_prepare", "nrg_rank.csv"), encoding="utf-8"))
           if x["geo"] in ZH2 and x["OBS_VALUE"]]
TOT = {x["geo"]: float(x["OBS_VALUE"]) for x in rows_in}
GEOS = sorted(TOT, key=lambda g: -TOT[g])
GRAND = sum(TOT.values())
ROWS, ITEMS = [], []
for g in GEOS:
    ROWS += [series(g, TOT[g]), {"src": f"fact:v.{g}", "text": fmt(TOT[g])}, {"src": f"fact:s.{g}", "text": f"{TOT[g] / GRAND * 100:.1f}%"}]
    ITEMS.append(dict(code=g, value=f"series:T/{g}:2023:OBS_VALUE", value_text=f"fact:v.{g}", share_text=f"fact:s.{g}"))
REST = sum(TOT[g] for g in GEOS[10:])
ROWS += [series("rest", REST), {"src": "fact:v.rest", "text": fmt(REST)}, {"src": "fact:s.rest", "text": f"{REST / GRAND * 100:.1f}%"}]
DATA = dict(title=W("各国一次能源消费"), unit=W("太焦"), share_head=W("占比"), rows=ITEMS,
            other_row=dict(name=W("其他国家"), value="series:T/rest:2023:OBS_VALUE", value_text="fact:v.rest", share_text="fact:s.rest"))
LABELS = {g: ZH2[g] for g in GEOS}
NO_OTHER = {k: v for k, v in DATA.items() if k != "other_row"}


def hero(data, **style):
    return {"data": data, "style": {"rankbar": style}}


def draw(h, rows=ROWS, labels=LABELS):
    K.setup(rows, labels, run.tables)
    return rankbar.draw(h)


def mod_rows(fn):
    return [fn(r) if r["src"].startswith("series:") else r for r in ROWS]


class Rankbar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = None if os.environ.get("LEAF_SVG_DIR") else tempfile.TemporaryDirectory(prefix="leaf-svg-")
        cls.out = os.environ.get("LEAF_SVG_DIR") or cls.tmp.name

    @classmethod
    def tearDownClass(cls):
        if cls.tmp: cls.tmp.cleanup()

    def good(self, stem, h):
        # the name is joined, not an f-string: the write scan reads the `f` of f"..." as the loop name `f` elsewhere in this file
        svg, w, ht = draw(h)
        with open(os.path.join(self.out, stem + ".svg"), "w", encoding="utf-8") as f:
            f.write(themed(svg, w, ht))
        self.assertEqual(check_svg(svg), [], stem)
        return svg

    def test_the_top_ten_and_the_other_row_draw(self):
        svg = self.good("rankbar-top10", hero(DATA, max_rows=10, highlight_row=GEOS[0]))
        self.assertEqual(svg.count("<rect"), 11)
        self.assertEqual(svg.count('fill="var(--accent)"'), 1)

    def test_every_row_draws_without_the_share_column(self):
        self.assertEqual(self.good("rankbar-all", hero(NO_OTHER, show_share="off")).count("<rect"), len(GEOS))

    def test_a_long_rank_folds_to_its_ends_and_the_highlighted_row(self):
        """More than fold_over rows with omit words: the highest fold_to - 6, the highlighted row, the lowest 5, a line of the omit
        words wherever kept rows are not next to each other; every kept row is still the ledger's row, in the rank's order."""
        omit = W("中间的成员未画出")
        n = len(GEOS)
        self.assertGreater(n, 20)
        mid = GEOS[12]
        svg = self.good("rankbar-fold", hero({**NO_OTHER, "omit": omit}, highlight_row=mid))
        self.assertEqual(svg.count("<rect"), 16)  # 10 + the highlighted + 5
        self.assertEqual(svg.count("中间的成员未画出"), 2)  # before and after the highlighted row
        shown = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r'<text [^>]*text-anchor="end"[^>]*font-weight="700"[^>]*>(.*?)</text>', svg)]
        self.assertEqual(shown, [ZH2[g] for g in GEOS[:10] + [mid] + GEOS[-5:]])
        # (12-06, the mark contract) every kept row's bar names its code, the omit lines are no member's (data-role, no data-code)
        self.assertEqual(re.findall(r'<rect [^>]*data-code="([^"]+)"/>', svg), GEOS[:10] + [mid] + GEOS[-5:])
        self.assertEqual(len(re.findall(r'<line [^>]*data-role="omit"/>', svg)), 2)
        self.assertNotIn("data-code", "".join(re.findall(r'<line [^>]*data-role="omit"/>', svg)))
        svg = self.good("rankbar-fold-next", hero({**NO_OTHER, "omit": omit}, highlight_row=GEOS[10]))
        self.assertEqual((svg.count("<rect"), svg.count("中间的成员未画出")), (16, 1))  # next to the ten: one line only
        svg = self.good("rankbar-fold-top", hero({**NO_OTHER, "omit": omit}, highlight_row=GEOS[0]))
        self.assertEqual((svg.count("<rect"), svg.count("中间的成员未画出")), (15, 1))  # the highlighted row is one of the ten
        h = lambda **kv: hero({**NO_OTHER, "omit": omit}, highlight_row=mid, **kv)
        self.assertEqual(self.good("rankbar-fold-to", h(fold_to=12)).count("<rect"), 12)
        self.assertEqual(self.good("rankbar-no-fold", h(fold_over=n)).count("<rect"), n)  # a rank of at most fold_over rows keeps every row
        self.assertEqual(self.good("rankbar-never", h(fold_over=0)).count("<rect"), n)
        self.assertEqual(self.good("rankbar-no-omit", hero(NO_OTHER, highlight_row=mid)).count("<rect"), n)  # no omit words: no fold
        folded, plain = draw(h())[2], draw(hero(NO_OTHER, highlight_row=mid))[2]
        self.assertLess(folded, plain * 0.6)

    def test_a_bar_of_a_list_of_cells_is_their_sum(self):
        """A category that is the sum of several codes' rows (a composition's part, parts_story kinds) lists its cells: the bar is their
        sum, so a row of two cells that add up to another row's one cell draws a bar as long; an empty list refuses."""
        a, b = GEOS[0], GEOS[1]
        half = [series(f"{a}h{i}", TOT[a] / 2) for i in (1, 2)]
        items = [dict(ITEMS[0], value=[x["src"] for x in half])] + ITEMS[1:]
        rows = ROWS + half
        bar = lambda svg: sorted(float(w) for w in re.findall(r'<rect [^>]*width="([\d.]+)"', svg))[-1]
        K.setup(rows, LABELS, run.tables)
        listed, _, _ = rankbar.draw(hero(dict(NO_OTHER, rows=items), show_share="off"))
        plain, _, _ = draw(hero(NO_OTHER, show_share="off"))
        self.assertEqual(check_svg(listed), [])
        self.assertAlmostEqual(bar(listed), bar(plain), places=3)
        with self.assertRaises(Refused) as e:
            draw(hero(dict(NO_OTHER, rows=[dict(ITEMS[0], value=[])] + ITEMS[1:])), rows)
        self.assertIn("lists no series", str(e.exception))

    def test_a_rank_with_the_words_of_the_omit_line_holding_a_digit_refuses(self):
        with self.assertRaises(Refused) as e:
            draw(hero({**NO_OTHER, "omit": W("其余 12 个")}, highlight_row=GEOS[12]))
        self.assertIn("hold a digit", str(e.exception))

    def test_a_row_without_a_reviewed_name_keeps_its_bar_and_prints_no_name(self):
        full = draw(hero(DATA), ROWS, LABELS)
        svg = draw(hero(DATA), ROWS, {k: v for k, v in LABELS.items() if k != GEOS[0]})
        full, svg = (x[0] if isinstance(x, tuple) else x for x in (full, svg))
        self.assertEqual(svg.count("<rect"), full.count("<rect"))          # every bar is drawn, the unnamed one too
        self.assertEqual(svg.count("<tspan data-src=\"name:zh_names"), full.count("<tspan data-src=\"name:zh_names") - 1)
        self.assertNotIn(f"name:zh_names:iso2:{GEOS[0]}", svg)             # no name row of it is printed
        self.assertNotIn(f"name:zh_names:iso3:{GEOS[0]}", svg)
        self.assertIn(LABELS[GEOS[1]], svg)                                # the others keep theirs

    def test_ranked_rows_print_their_rank_and_a_jump_in_the_ranks_is_a_gap_line(self):
        """(12-06) rows with a rank entry: every bar has its rank in the column left of the names; a jump in the ranks draws the omit line (and the picture is as many
        lines taller), ranks next to each other draw none; some rows ranked and some not, or a jump without omit words, refuses."""
        rk = lambda g: GEOS.index(g) + 1
        rank_rows = ROWS + [{"src": f"fact:r.{g}", "text": str(rk(g))} for g in GEOS]
        omit = W("中间的成员未画出")
        pick = lambda idx: [dict(ITEMS[i], rank=f"fact:r.{GEOS[i]}") for i in idx]
        for idx, gaps in (([0, 1, 2, 7, 8, 20], 2), ([3, 4, 5, 6], 0), ([0, 30], 1)):
            svg = draw(hero({**NO_OTHER, "rows": pick(idx), "omit": omit}), rank_rows)[0]
            self.assertEqual(svg.count("<rect"), len(idx), idx)
            self.assertEqual(re.findall(r'data-src="fact:r\.[A-Z]+">(\d+)<', svg), [str(i + 1) for i in idx], idx)
            self.assertEqual(svg.count("中间的成员未画出"), gaps, idx)
        tall = lambda idx: draw(hero({**NO_OTHER, "rows": pick(idx), "omit": omit}), rank_rows)[2]
        self.assertGreater(tall([0, 1, 2, 9]), tall([0, 1, 2, 3]))   # (the gap line is a row of its own)
        tied = lambda rs: [dict(ITEMS[i], rank=f"fact:rt.{i}") for i in range(len(rs))]
        for rs, gaps in (([1, 1, 1, 4, 5], 0), ([1, 1, 1, 46, 130], 2), ([1, 1, 3], 0), ([1, 1, 4], 1), ([2, 2, 3], 1)):   # (ties: the next rank is the rank plus the rows that share it)
            rows_t = ROWS + [{"src": f"fact:rt.{i}", "text": str(r)} for i, r in enumerate(rs)]
            svg = draw(hero({**NO_OTHER, "rows": tied(rs), "omit": omit}), rows_t)[0]
            self.assertEqual(svg.count("中间的成员未画出"), gaps, rs)
        half = [dict(ITEMS[0], rank="fact:r." + GEOS[0])] + ITEMS[1:3]
        for tag, d, why in (("partial", {**NO_OTHER, "rows": half, "omit": omit}, "not all"), ("jump-no-omit", {**NO_OTHER, "rows": pick([0, 5])}, "no omit words"),
                            ("no-rank-number", {**NO_OTHER, "rows": [dict(ITEMS[0], rank=f"fact:v.{GEOS[0]}x")], "omit": omit}, "not in the request's ledger")):
            with self.subTest(tag), self.assertRaises(Refused) as e:
                draw(hero(d), rank_rows)
            self.assertIn(why, str(e.exception), tag)

    def test_the_refusals(self):
        for tag, h, rows, labels, why in [
            ("knob-not-codes", hero(DATA, highlight_row='x"/><script>'), ROWS, LABELS, "comma list of codes"),
            ("unknown-highlight", hero(DATA, highlight_row="ZZ"), ROWS, LABELS, "codes the request does not hold"),
            ("no-other-row", hero(NO_OTHER, max_rows=10), ROWS, LABELS, "other_row"),
            ("other-sum-differs", hero(DATA, max_rows=10), mod_rows(lambda x: dict(x, value=x["value"] * 2) if "/rest:" in x["src"] else x),
             LABELS, "not the merged rows' sum"),
            ("no-share", hero(dict(DATA, rows=[dict(ITEMS[0], share_text=None)] + ITEMS[1:])), ROWS, LABELS, "no share_text"),
            ("negative", hero(DATA), mod_rows(lambda x: dict(x, value=-1.0) if f"/{GEOS[0]}:" in x["src"] else x), LABELS, "negative"),
            ("too-narrow", hero(DATA, width=240), ROWS, LABELS, "too narrow"),
            ("colour-knob-gone", hero(DATA, bar_fill="#123456"), ROWS, LABELS, "no knob"),
            ("title-as-string", hero(dict(DATA, title="fact:v.rest")), ROWS, LABELS, "given as a ledger source"),
            ("digit-in-literal", hero(dict(DATA, title=W("2023 年"))), ROWS, LABELS, "hold a digit"),
            ("no-rows", hero(dict(DATA, rows=[])), ROWS, LABELS, "no rows"),
        ]:
            with self.subTest(tag), self.assertRaises(Refused) as e:
                draw(h, rows, labels)
            self.assertIn(why, str(e.exception), tag)


# ---- the class look: three classes by two cuts that are ticks of an axis fact, cut lines, the two end notes ----------------
class StubQ:
    """The two things findings.class_cuts reads off the request's query: the value format (a percent, no decimals on a tick) and its slot."""
    defs = {"p": {"suffix": "%", "dec": 0}}
    fmts = {"value": "p"}


# test-only member values (percent shares): a q1-like spread (top 65.4, cuts fall on its ticks) and a q5-like one (14 to 25)
Q1 = dict(SE=65.4, FI=53.0, DK=48.2, LV=46.3, AT=44.2, EE=42.3, LT=38.5, PT=36.7, HR=28.5, EL=26.9, ES=26.0, RO=25.6, SI=25.4, DE=23.9, FR=23.9,
          BG=22.7, NL=22.7, CY=21.5, IT=20.5, LU=20.2, HU=19.6, CZ=19.1, MT=18.8, PL=18.7, IE=17.2, SK=16.3, BE=14.9)
Q5 = {c: round(14.2 + 0.4077 * i, 1) for i, c in enumerate(Q1)}
# a q4-like rank (tonnes per head, one place): eight economies, the highest far above the rest, cuts 2.0 and 4.0 on its ticks
Q4 = dict(US=13.6, CN=9.3, ID=2.9, BR=2.3, IN=2.2, PK=0.8, BD=0.7, NG=0.6)
AXIS = "rank_axis"


def class_fixture(values, dec=0):
    """(ledger rows, data, labels, cc) of a rank of `values`: the series rows, each value's text, the axis fact's ticks as layer 1 prints them
    (their texts here come from findings.ticks and the format's places), the cuts findings.class_cuts picks, and the two end notes (the highest as a
    multiple of the lowest, the lowest's gap from the highest; test-only numbers in the ledger)."""
    f = {"top": {"op": "value"}}
    q = type("StubQd", (StubQ,), {"defs": {"p": {"suffix": "%" if not dec else "", "dec": dec}}}) if dec else StubQ
    cc = findings.class_cuts(q, f, values, "top", AXIS)
    top = max(values.values())
    rows = []
    for c, v in values.items(): rows += [series(c, v), {"src": f"fact:vt.{c}", "text": f"{v:.1f}" + ("%" if not dec else "")}, {"src": prod.name_src(c), "text": ZH2[c]}]
    for i, t in enumerate(findings.ticks(top, q.defs["p"])): rows.append({"src": f"fact:{AXIS}.tick{i + 1}", "text": findings.fixed_text(t, dec)})
    hi, lo = max(values, key=values.get), min(values, key=values.get)
    rows += [{"src": "fact:n_hi", "text": f"{values[hi] / values[lo]:.1f}"}, {"src": "fact:n_lo", "text": f"{values[hi] - values[lo]:.1f}"}]
    data = dict(title=W("成员占比"), unit=W("%"), name_kind="place",
                rows=[dict(code=c, value=f"series:T/{c}:2023:OBS_VALUE", value_text=f"fact:vt.{c}", share_none=True) for c in values],
                classes={"cuts": cc["refs"]} if cc else None,
                end_notes=[dict(code=hi, text=W("最高：是") + [{"name": lo}] + W("的") + [{"src": "fact:n_hi"}] + W("倍")),
                           dict(code=lo, text=W("最低：比") + [{"name": hi}] + W("低") + [{"src": "fact:n_lo"}] + W("个百分点"))])
    return rows, data, {c: ZH2[c] for c in values}, cc


CLASS_ON = dict(class_cuts="on", show_share="off")


def rankbar_cut(rows, src):
    """The value of a cut's tick as the fixture's ledger prints it (a class's lower edge)."""
    return float(next(r["text"] for r in rows if r["src"] == src).replace(",", "").rstrip("%"))
CUT_PX = rankbar.small(13)   # the class names' and the cut ticks' size at the leaf's label size 13 (rankbar.small: the floor, never over the labels)
CUT_14 = rankbar.small(14)   # and at the page's label size 14 (12 until 12-01: rules-1130 r4)
CUT_TICK = rf'<text [^>]*font-size="{CUT_PX:g}"[^>]*><tspan data-src="fact:rank_axis\.tick\d"[^>]*>([^<]*)</tspan></text>'   # a cut's plain tick text


def drawn_boxes(h, rows, labels):
    """(svg, [(box, tag)] of every text the leaf placed): the leaf's own box check, recorded."""
    seen, real = [], K.Boxes

    class Rec(real):
        def __init__(s, w, h_):
            super().__init__(w, h_); seen.append(s)
    K.Boxes = Rec
    try: svg = draw(h, rows, labels)[0]
    finally: K.Boxes = real
    return svg, seen[0].b


def vlines(svg):
    """The cut gridlines of a drawn svg: [(x, y1, y2)]."""
    return [(float(m[1]), float(m[2]), float(m[3])) for m in re.finditer(r'<line x1="([\d.]+)" x2="\1" y1="([\d.]+)" y2="([\d.]+)" stroke="var\(--t-sec\)" stroke-opacity="0.55"', svg)]


def bars(svg):
    """[(x, width, fill)] of the bars, in row order (the class swatches, data-part legend, are no bars)."""
    return [(float(m[1]), float(m[2]), m[3]) for m in re.finditer(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="[\d.]+" fill="([^"]+)"(?! data-part="legend)', svg)]


class ReadingLine(unittest.TestCase):
    """data "how": the rank's reading line under its head, over the highest's note, the class names and the rows (wbkit.reading_line), on the
    q1-like and the q4-like rank, at the column's width and a narrower one; every text clear of every other (the leaf's box check)."""
    def test_the_line_stands_under_the_head_and_over_everything_above_the_rows(self):
        for values, dec in ((Q1, 0), (Q4, 1)):
            for width in (520, 460):
                rows, data, labels, cc = class_fixture(values, dec)
                hi = max(values, key=values.get)
                how = [{"src": f"fact:vt.{hi}"}] + W("，各成员的值从高到低排开；红色是") + [{"name": hi}] + W("，其余按分档着色，颜色越深档越高。")
                K.setup(rows, labels, run.tables); K.OVERLAY = []
                try:
                    svg, boxes = drawn_boxes(hero(dict(data, how=how), cut_lines="on", cut_labels="classes", end_notes="on", bar_scale="fixed_axis", width=width, size=14, row_h=24, **CLASS_ON), rows, labels)
                    ov = K.OVERLAY
                finally: K.OVERLAY = None
                self.assertEqual(check_svg(svg), [], (dec, width))
                groups, lines = reading_drawn(svg, ov)
                self.assertEqual(groups, 1)
                low = max(b[3] for b, t in boxes if t.startswith("reading"))
                above = [b for b, t in boxes if t.startswith(("end note (highest)", "cut class", "name "))]
                self.assertTrue(all(b[1] >= low + 4 for b in above), (dec, width))   # the note, the class names and the rows under it
                self.assertGreater(min(y for _, y in lines), 26, (dec, width))

class ClassLook(unittest.TestCase):
    def draw(self, values, check=True, **style):
        rows, data, labels, cc = class_fixture(values)
        svg, boxes = drawn_boxes(hero(data, **style), rows, labels)
        if check: self.assertEqual(check_svg(svg), [], style)
        return svg, boxes, cc, (rows, data, labels)

    def test_the_default_look_has_no_class_parts(self):
        svg, boxes, cc, (rows, data, labels) = self.draw(Q1, show_share="off")
        self.assertNotIn("color-mix", svg)
        self.assertEqual(vlines(svg), [])
        self.assertEqual({f for _, _, f in bars(svg)}, {"var(--accent)"})
        self.assertEqual(draw(hero(data, show_share="off"), rows, labels)[2], 54 + 28 * 27 + 14)   # no room taken for labels or notes
        for off in (dict(class_cuts="off"), dict(end_notes="off", cut_lines="off", bar_scale="auto")):   # a knob at its default changes nothing
            self.assertEqual(draw(hero(data, show_share="off", **off), rows, labels)[0], svg)

    def test_class_coloured_bars_carry_data_tier_and_the_highlighted_subject_does_not(self):
        # 12-05: the page-good check counts accent-hue shades; a bar coloured by its value class says so (data-tier), the named subject's bar does not
        tier = lambda svg: [(m[1], m[2]) for m in re.finditer(r'<rect [^>]*data-class="(\w+)"( data-tier="1")? data-(?:code|role)="[^"]+"/>', svg) if 'data-part="legend"' not in m[0]]
        for values in (Q1, Q4):
            top = max(values, key=values.get)
            svg = self.draw(values, **CLASS_ON)[0]
            marks = tier(svg)
            self.assertEqual(len(marks), len(values)); self.assertTrue(all(t for _, t in marks), values)
            svg = self.draw(values, highlight_row=top, **CLASS_ON)[0]
            marks = tier(svg)
            self.assertEqual(len(marks), len(values), values)   # every bar keeps its data-class; only the highlighted one lacks data-tier
            self.assertEqual([t for _, t in marks].count(None), 1, values); self.assertEqual(svg.count('data-tier="1"'), len(values) - 1)

    def test_three_fill_classes_by_the_cuts(self):
        svg, boxes, cc, _ = self.draw(Q1, **CLASS_ON)
        self.assertEqual(cc["cuts"], [1, 2])   # q1-like: the ticks of 65.4 are 20, 40, 60; the even pair is the first two
        fills = [f for _, _, f in bars(svg)]
        self.assertEqual(len(fills), len(Q1))
        low, mid, high = rankbar.CLASS_FILLS
        want = [high if v >= cc["values"][1] else mid if v >= cc["values"][0] else low for v in sorted(Q1.values(), reverse=True)]
        self.assertEqual(fills, want)
        self.assertEqual([fills.count(x) for x in rankbar.CLASS_FILLS], cc["sizes"])   # the classes are the sizes findings counted
        self.assertEqual(sorted(set(fills)), sorted(rankbar.CLASS_FILLS))
        self.assertNotIn("var(--t-sec)\" width", svg)

    def test_the_accent_is_the_highlighted_rows_alone(self):
        """Strength runs low < mid < high < named: no member of the highest class takes the accent, only the rows the section names."""
        svg, _, cc, _ = self.draw(Q1, **CLASS_ON)
        self.assertNotIn("var(--accent)\"", "".join(f'"{f}"' for _, _, f in bars(svg)))   # none named: no accent at all
        svg, _, cc, _ = self.draw(Q1, highlight_row="SE,BE", **CLASS_ON)
        fills = [f for _, _, f in bars(svg)]
        order = sorted(Q1, key=Q1.get, reverse=True)
        self.assertEqual([c for c, f in zip(order, fills) if f == "var(--accent)"], ["SE", "BE"])
        tint = rankbar.CLASS_FILLS[2]
        self.assertEqual(fills.count(tint), cc["sizes"][2] - 1)   # the other members of the highest class
        self.assertEqual(fills.count(rankbar.CLASS_FILLS[0]), cc["sizes"][0] - 1)
        self.assertEqual(fills.count(rankbar.CLASS_FILLS[1]), cc["sizes"][1])

    def test_cut_lines_stand_on_the_ticks_values_and_are_labelled(self):
        svg, boxes, cc, _ = self.draw(Q1, cut_lines="on", **CLASS_ON)
        lines = vlines(svg)
        self.assertEqual(len({x for x, _, _ in lines}), 2)
        bs = bars(svg)
        bx = bs[0][0]
        per = bs[0][1] / max(Q1.values())   # px per unit of the value, read off the longest bar
        for x, cut in zip(sorted({x for x, _, _ in lines}), cc["values"]):
            self.assertAlmostEqual(x - bx, cut * per, delta=0.15)
        labels = re.findall(CUT_TICK, svg)
        self.assertEqual(labels, [findings.fixed_text(v, 0) for v in cc["values"]])   # the tick's printed text, no unit
        off, ob, _, _ = self.draw(Q1, cut_lines="on", cut_labels="off", **CLASS_ON)
        self.assertFalse([t for _, t in ob if t.startswith(("cut label", "cut class"))])   # no text over the lines; the classes named in the legend row
        self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)"', off), ["lo", "mid", "hi"])

    def test_cut_labels_classes_names_the_three_tones_at_the_cut_lines(self):
        """cut_labels=classes: the three classes are named where the bar's tone changes, each after a swatch of its tone (q4 1129: grey steps
        with no name read as unlabelled): the lowest left of the first line ("under 20"), the middle right of it ("20 to under 40"), the
        highest right of the second line ("40 and above"); the numbers are the cuts' own tick entries, each name and its swatch stay on its
        own side of its line and clear of the other line, and no text meets another. Where the three have no room at the lines, all three
        stand in the legend row (never two of them, the middle left unnamed)."""
        svg, boxes, cc, _ = self.draw(Q1, cut_lines="on", cut_labels="classes", end_notes="on", bar_scale="fixed_axis", **CLASS_ON)
        xs = sorted({x for x, _, _ in vlines(svg)})
        self.assertEqual(len(xs), 2)
        cut_texts = [(float(m[1]), m[2], re.sub(r"<[^>]+>", "", m[3])) for m in re.finditer(rf'<text x="([\d.]+)" y="[\d.]+" font-size="{CUT_PX:g}" text-anchor="(\w+)"[^>]*>(.*?)</text>', svg) if "rank_axis.tick" in m[3]]
        lo_t, hi_t = (findings.fixed_text(v, 0) for v in cc["values"])
        self.assertEqual([t[1:] for t in cut_texts], [("end", f"不足 {lo_t}"), ("start", f"{lo_t} 至不足 {hi_t}"), ("start", f"{hi_t} 及以上")])
        named = {t: b for b, t in boxes if t.startswith("cut class")}
        self.assertEqual(sorted(named), ["cut class hi", "cut class lo", "cut class mid"])
        self.assertLess(named["cut class lo"][2], xs[0]); self.assertGreater(named["cut class mid"][0], xs[0])
        self.assertLess(named["cut class mid"][2], xs[1]); self.assertGreater(named["cut class hi"][0], xs[1])
        self.assertLess(max(b[3] for b in named.values()), min(y1 for _, y1, _ in vlines(svg)))   # over the lines' tops
        sw = re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="[\d.]+" fill="([^"]+)" data-part="legend" data-class="(\w+)" data-role="legend"/><text', svg)
        self.assertEqual([(c[2], c[3]) for c in sw], list(zip(rankbar.CLASS_FILLS, ("lo", "mid", "hi"))))   # each name after its tone's swatch
        for (x, w, _, key), xs_ in zip(sw, ((None, xs[0]), (xs[0], xs[1]), (xs[1], None))):
            b = named[f"cut class {key}"]
            self.assertTrue(float(x) + float(w) <= b[0] + 1e-6 or b[2] <= float(x), key)    # the swatch beside its name, not over it
            if xs_[0] is not None: self.assertGreater(float(x), xs_[0], key)
            if xs_[1] is not None: self.assertLess(float(x) + float(w), xs_[1], key)
        self.assertEqual(self.tiers_marker(svg), ["row"])
        self.assertFalse(re.search(rf'font-size="{CUT_PX:g}" text-anchor="middle"[^>]*><tspan data-src="fact:rank_axis', svg))   # the plain tick texts are replaced, not doubled
        # with no room for the middle class's name between the two lines, the three stand in the legend row (none left unnamed)
        narrow, nb, _, _ = self.draw(Q1, cut_lines="on", cut_labels="classes", width=340, **CLASS_ON)
        self.assertFalse([t for _, t in nb if t.startswith("cut class")])
        self.assertEqual(self.tiers_marker(narrow), ["tier_fallback"])
        got = [re.sub(r"<[^>]+>", "", m) for m in re.findall(r'data-part="legend" data-class="\w+" data-role="legend"/><text [^>]*>(.*?)</text>', narrow)]
        self.assertEqual(got, [f"不足 {lo_t}", f"{lo_t} 至不足 {hi_t}", f"{hi_t} 及以上"])
        plain_h = self.draw(Q1, cut_lines="on", width=340, **CLASS_ON)[0]
        self.assertEqual(re.findall(CUT_TICK, plain_h), [lo_t, hi_t])   # cut_labels on: the tick texts

    def test_notes_and_cut_lines_never_meet(self):
        svg, boxes, cc, _ = self.draw(Q1, cut_lines="on", end_notes="on", bar_scale="fixed_axis", **CLASS_ON)
        notes = {t: b for b, t in boxes if t.startswith("end note")}
        self.assertEqual(sorted(notes), ["end note (highest)", "end note (lowest)"])
        lines = vlines(svg)
        self.assertTrue(lines)
        for x, y1, y2 in lines:
            for t, (x0, y0, x1, y1b) in notes.items():
                self.assertFalse(x0 - 0.5 < x < x1 + 0.5 and y1 < y1b and y0 < y2, f"a gridline at x={x} meets {t}")
        hi, lo = notes["end note (highest)"], notes["end note (lowest)"]
        bs = bars(svg)
        self.assertAlmostEqual(hi[2], bs[0][0] + bs[0][1], delta=0.1)   # right-aligned to the first bar's tail
        self.assertLess(hi[3], bs[0][0] and min(y for _, y, _ in lines))   # on its own line above the first row and above the lines
        self.assertGreater(lo[0], bs[-1][0] + bs[-1][1])   # to the right of the last bar (and its value label)
        self.assertEqual(svg.count('stroke="var(--t-title)" stroke-width="1"/>'), 1)   # the 1 px tick
        self.assertIn("最高：是", svg)
        self.assertIn("最低：比", svg)
        self.assertIn('<tspan font-weight="700"><tspan data-src="fact:n_hi">', svg)   # the number bold

    def test_a_long_highest_note_wraps_at_its_clause_mark_within_the_picture(self):
        """A highest note wider than the room left of the first bar's tail (a narrow board): it wraps after its clause mark, each line its own
        text right-aligned to the tail and inside the picture, the number with its unit on one line; the rows start under its last line,
        the picture as much taller, and the tick runs from under that line. A note that fits stays one line, as before."""
        rows, data, labels, cc = class_fixture(Q1)
        short = drawn_boxes(hero(data, end_notes="on", width=400, **CLASS_ON), rows, labels)
        data["end_notes"][0]["text"] = W("最高，比其余各成员都高出许多，在全部成员中遥遥领先，是") + [{"name": min(Q1, key=Q1.get)}] + W("的") + [{"src": "fact:n_hi"}] + W(" 倍")
        svg, boxes = drawn_boxes(hero(data, end_notes="on", width=400, **CLASS_ON), rows, labels)
        self.assertEqual(check_svg(svg), [])
        lines = [(b, t) for b, t in boxes if t.startswith("end note (highest)")]
        self.assertEqual([t for _, t in lines], ["end note (highest)"] + [f"end note (highest) line {i}" for i in range(2, len(lines) + 1)])
        self.assertGreaterEqual(len(lines), 2)
        bs = bars(svg)
        tail = bs[0][0] + bs[0][1]
        for b, _ in lines: self.assertAlmostEqual(b[2], tail, delta=0.1); self.assertGreaterEqual(b[0], 0)
        texts = [re.sub(r"<[^>]+>", "", t) for t in re.findall(r'<text x="[\d.]+" y="[\d.]+" font-size="\d+" text-anchor="end" fill="var\(--t-title\)">(.*?)</text>', svg)]
        self.assertEqual(len(texts), len(lines))
        self.assertTrue(all(t.endswith("，") for t in texts[:-1]), texts)   # each wrapped line ends at a clause mark
        self.assertRegex(texts[-1], r"领先，是.+的[\d.]+ 倍$")   # the number keeps its unit, on the last line
        self.assertIn("最高，", texts[0])
        first_row = min(b[1] for b, t in boxes if t.startswith("name "))
        self.assertLess(lines[-1][0][3], first_row)
        _, short_boxes = short
        short_row = min(b[1] for b, t in short_boxes if t.startswith("name "))
        self.assertAlmostEqual(first_row - short_row, lines[1][0][1] - lines[0][0][1], delta=1)   # pushed down by one line
        self.assertEqual([t for _, t in short_boxes if t.startswith("end note (highest)")], ["end note (highest)"])
        tick = re.findall(r'<line x1="[\d.]+" x2="[\d.]+" y1="([\d.]+)" y2="[\d.]+" stroke="var\(--t-title\)" stroke-width="1"/>', svg)
        self.assertEqual(len(tick), 1); self.assertGreater(float(tick[0]), lines[-1][0][3] - 1)

    def test_a_gridline_stops_short_of_the_lowest_note_where_it_would_cross_it(self):
        """A note long enough to reach a cut: the line is cut around its box, the rest of the line stays."""
        rows, data, labels, cc = class_fixture(Q1)
        lo = min(Q1, key=Q1.get)
        data["end_notes"][1]["text"] = W("最低：" + "和" * 30 + "比") + [{"src": "fact:n_lo"}]
        svg, boxes = drawn_boxes(hero(data, cut_lines="on", end_notes="on", bar_scale="fixed_axis", **CLASS_ON), rows, labels)
        self.assertEqual(check_svg(svg), [])
        box = next(b for b, t in boxes if t == "end note (lowest)")
        ends = [(x, y1, y2) for x, y1, y2 in vlines(svg)]
        crossed = [x for x, _, _ in ends if box[0] - 4 < x < box[2] + 4]
        self.assertTrue(crossed, "the fixture's note should reach a cut")
        for x, y1, y2 in ends:
            self.assertFalse(box[0] - 0.5 < x < box[2] + 0.5 and y1 < box[3] and box[1] < y2, x)
        self.assertGreaterEqual(len([1 for _, y1, y2 in ends if y2 > y1 + 100]), 2)   # the upper part of each line is still drawn
        for x, y1, y2 in ends:   # and no line meets any text of the picture (names, values, notes), not only the note
            for b, tag in boxes:
                if not tag.startswith("cut label"): self.assertFalse(b[0] - 0.5 < x < b[2] + 0.5 and y1 < b[3] and b[1] < y2, (x, tag))

    def test_accent_only_leaves_one_red_bar_and_the_other_marked_rows_in_ink(self):
        """A story page gives the rank data.accent_only, [the row its headline names first]: of the highlighted rows only that one is red; the
        other named end is drawn in ink (dark grey) with its bold name; the classes keep their tones (the highest class its pale tint)."""
        rows, data, labels, cc = class_fixture(Q1)
        order = sorted(Q1, key=Q1.get, reverse=True)
        for lead, ink in (("SE", "BE"), ("BE", "SE")):
            svg, _ = drawn_boxes(hero(dict(data, accent_only=[lead]), highlight_row="SE,BE", **CLASS_ON), rows, labels)
            self.assertEqual(check_svg(svg), [])
            fills = dict(zip(order, (f for _, _, f in bars(svg))))
            self.assertEqual([c for c, f in fills.items() if f == "var(--accent)"], [lead])
            self.assertEqual([c for c, f in fills.items() if f == rankbar.INK], [ink])
            self.assertEqual(sum(f == rankbar.CLASS_FILLS[2] for f in fills.values()), cc["sizes"][2] - (lead == "SE" or ink == "SE"))
            names = re.findall(r'<text [^>]*font-weight="(\d+)"><tspan data-src="name:[^"]*">([^<]*)</tspan>', svg)
            self.assertEqual(sorted(n for w, n in names if w == "700"), sorted([ZH2["SE"], ZH2["BE"]]))   # both marked names stay bold
        svg, _ = drawn_boxes(hero(dict(data, accent_only=[]), highlight_row="SE,BE", **CLASS_ON), rows, labels)   # a headline naming none of them
        self.assertNotIn('fill="var(--accent)"', svg)
        plain, _ = drawn_boxes(hero(dict(data, accent_only=["SE"]), highlight_row="SE,BE", show_share="off"), rows, labels)   # the plain look too
        self.assertEqual([f for _, _, f in bars(plain)].count("var(--accent)"), 1)
        self.assertEqual([f for _, _, f in bars(plain)].count(rankbar.INK), 1)

    def test_class_names_stand_at_least_class_gap_apart(self):
        """The class names at the cut lines, as the first layer boxes them (wbkit.text_box: 0.9 em up, 0.25 em down), stand on one line and
        never closer than CLASS_GAP px, on a q1-like rank (cuts 20 and 40, a percent with no places) and on a q4-like one (eight economies, cuts
        2.0 and 4.0, one place), at the page width the column draws the bar and at narrower ones, where the three go to the legend row; and on a
        crowded rank (one bar far above the rest, so the two cuts stand close together near the names), where the plain tick texts too stand
        CLASS_GAP apart."""
        def gap(a, b):
            return max(b[0] - a[2], a[0] - b[2], b[1] - a[3], a[1] - b[3])
        crowded = dict(US=55.0, CN=54.0, ID=15.0, BR=14.0, IN=12.0, PK=3.0, BD=2.0, NG=1.0)   # cuts 10 and 20 on a 0-60 axis: the two lines close together, near the names
        for values, dec, look in ((Q1, 0, "classes"), (Q4, 1, "classes"), (crowded, 1, "classes"), (crowded, 1, "on")):
            for width in (520, 460, 1140):
                rows, data, labels, cc = class_fixture(values, dec)
                try:
                    svg, boxes = drawn_boxes(hero(data, cut_lines="on", cut_labels=look, end_notes="on", bar_scale="fixed_axis", width=width, size=14, row_h=24, **CLASS_ON), rows, labels)
                except Refused as e:
                    self.fail((dec, width, look, str(e)))
                self.assertEqual(check_svg(svg), [], (dec, width))
                named = [b for b, t in boxes if t.startswith("cut class") or t == "cut label"]
                self.assertEqual(len(named), 3 if look == "classes" and "tier_fallback" not in svg else 2 if look == "on" else 0, (dec, width, look))
                if not named:   # no room for the three at the lines: the legend row names them all
                    self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)"', svg), ["lo", "mid", "hi"], (dec, width))
                    continue
                self.assertEqual(len({b[3] for b in named}), 1, (dec, width))   # one line
                for i in range(len(named)):
                    for j in range(i + 1, len(named)): self.assertGreaterEqual(gap(named[i], named[j]), rankbar.CLASS_GAP - 1e-9, (dec, width, i, j))
                    for b, t in boxes:   # and clear of every other text of the picture (the highest's note above them)
                        if b is not named[i] and not (t.startswith("cut class") or t == "cut label"): self.assertGreaterEqual(gap(named[i], b), rankbar.CLASS_GAP - 1e-9, (dec, width, t))
                texts = [(float(m[1]), float(m[2]), m[3], re.sub(r"<[^>]+>", "", m[4])) for m in re.finditer(rf'<text x="([\d.]+)" y="([\d.]+)" font-size="{CUT_14:g}" text-anchor="(\w+)"[^>]*>(.*?)</text>', svg) if "rank_axis.tick" in m[4]]
                texts = [t for t in texts if abs(t[1] - (named[0][3] - CUT_14 * 0.25)) < 0.11]   # the row at the lines (the legend row, over it, apart)
                self.assertEqual(len(texts), len(named), (dec, width))
                drawn = [K.text_box(x, y, CUT_14, K.tw(t, CUT_14), a) for x, y, a, t in texts]   # read back from the svg's rounded positions
                for i in range(len(drawn)):
                    for j in range(i + 1, len(drawn)): self.assertGreaterEqual(gap(drawn[i], drawn[j]), rankbar.CLASS_GAP - 0.11, (dec, width, texts))
                if dec and width == 1140 and values is Q4: self.assertIn("2.0 至不足 4.0", [t for *_, t in texts])

    def tiers_marker(self, svg):
        return re.findall(r'<g data-part="tiers" data-key="(\w+)"></g>', svg)

    def test_a_class_no_bar_is_drawn_in_gets_no_swatch(self):
        """(12-06, legend census 2c) q4 and q6: the highest class's rows are all highlighted, so their bars take the accent and the ink, and no
        bar is drawn in the class's grey; the key named that class anyway ("4 and above", var(--cls-3) with no mark of it). Now every legend
        swatch's fill is the fill of a bar of the same svg (compared by colour, not by data-class, which the highlighted bars still carry), in
        the legend row and in the names at the lines alike; with no row highlighted all three classes keep their swatches."""
        swatch = r'<rect [^>]*fill="([^"]+)" data-part="legend" data-class="(\w+)" data-role="legend"/>'
        bar = r'<rect x="[\d.]+" y="[\d.]+" width="[\d.]+" height="[\d.]+" fill="([^"]+)" data-class="\w+"'
        for values, dec in ((Q4, 1), (Q1, 0)):
            rows, data, labels, cc = class_fixture(values, dec)
            top = sorted(values, key=lambda c: -values[c])
            hi_rows = [c for c in top if values[c] >= rankbar_cut(rows, cc["refs"][1])]
            for look in ("classes", "on", "off"):
                for width in (520, 1140):
                    for hl, only in ((",".join(hi_rows), hi_rows[:1]), ("", None)):
                        d = dict(data, accent_only=only) if only is not None else data
                        style = dict(cut_lines="on" if look != "off" else "off", cut_labels=look if look != "off" else "off", width=width, size=14, row_h=24, **CLASS_ON)
                        if hl: style["highlight_row"] = hl
                        svg = draw(hero(d, **style), rows, labels)[0]
                        fills = {m for m in re.findall(bar, svg)}
                        sw = re.findall(swatch, svg)
                        self.assertTrue(sw, (dec, look, width, hl))
                        self.assertTrue({f for f, _ in sw} <= fills, (dec, look, width, hl, sw, fills))
                        keys = [k for _, k in sw]
                        self.assertEqual("hi" in keys, not hl, (dec, look, width, hl, keys))   # highlighted: the highest class is all accent / ink

    def test_cuts_too_close_for_any_label_draw_a_legend_row_not_a_refusal(self):
        """Two cuts a hair apart near the longest bar: no class name fits beside the lines and no tick text fits apart; the leaf draws the page
        anyway (a refusal would leave unseen data with no page): no name row, the two lines, the three classes in one legend row over the bars
        (a swatch of the class's fill and its range), the bars marked with their class, and the marker tier_fallback. The page rules' legend
        reading holds: one row, above the marks, each entry a name and a range, the chart classed. Two shapes (a percent rank, tonnes per head)."""
        for values, dec, near in ((Q1, 0, ("64.0", "64.5")), (Q4, 1, ("13.3", "13.4"))):
            for look in ("classes", "on"):
                rows, data, labels, cc = class_fixture(values, dec)
                cut = data["classes"]["cuts"]
                rows = [dict(r, text=near[cut.index(r["src"])]) if r.get("src") in cut else r for r in rows]
                svg, boxes = drawn_boxes(hero(data, cut_lines="on", cut_labels=look, end_notes="on", width=520, size=14, row_h=24, **CLASS_ON), rows, labels)
                self.assertEqual(check_svg(svg), [], (dec, look))
                self.assertEqual(self.tiers_marker(svg), ["tier_fallback"], (dec, look))
                self.assertFalse([t for _, t in boxes if t.startswith(("cut class", "cut label"))], (dec, look))   # no name row
                self.assertEqual(len({x for x, _, _ in vlines(svg)}), 2, (dec, look))                              # the lines stay
                sw = re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="[\d.]+" height="[\d.]+" fill="([^"]+)" data-part="legend" data-class="(\w+)" data-role="legend"/>(<text.*?</text>)', svg)
                marks = re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="[\d.]+" fill="([^"]+)" data-class="(\w+)"(?: data-tier="1")? data-(?:code|role)="[^"]+"/>', svg)
                # (12-06, legend census 2c) the row names the classes a bar is drawn in, lowest first: two cuts a hair apart leave the middle
                # class empty, so it gets no swatch (a key lists only colours the chart draws)
                tiered = {m[2] for m in re.findall(r'<rect x="[\d.]+" y="([\d.]+)" width="[\d.]+" height="[\d.]+" fill="([^"]+)" data-class="(\w+)" data-tier="1" data-(?:code|role)="[^"]+"/>', svg)}
                self.assertEqual([c[3] for c in sw], [k for k in ("lo", "mid", "hi") if k in tiered], (dec, look))
                self.assertNotIn("mid", tiered, (dec, look))                                                         # the fixture's empty class
                self.assertEqual(len({c[1] for c in sw}), 1, (dec, look))                                            # one row
                names = [re.sub(r"<[^>]+>", "", c[4]) for c in sw]
                want = {"lo": f"不足 {near[0]}", "mid": f"{near[0]} 至不足 {near[1]}", "hi": f"{near[1]} 及以上"}
                self.assertEqual(names, [want[c[3]] for c in sw], (dec, look))
                self.assertGreaterEqual(len({m[2] for m in marks}), 2, (dec, look))                                 # a classed chart
                self.assertLessEqual(float(sw[0][1]), min(float(m[0]) for m in marks), (dec, look))                # the row above the marks
                self.assertTrue({c[2] for c in sw} <= {m[1] for m in marks}, (dec, look))                         # every swatch's fill is a bar's

    def test_the_name_row_carries_the_row_marker(self):
        for values, dec in ((Q1, 0), (Q4, 1)):
            rows, data, labels, cc = class_fixture(values, dec)
            # the names at the lines carry the row marker; the plain tick texts (on) or none (off) leave the classes to the legend row
            for look, key in (("classes", "row"), ("on", "tier_fallback"), ("off", "tier_fallback")):
                svg = drawn_boxes(hero(data, cut_lines="on", cut_labels=look, end_notes="on", bar_scale="fixed_axis", width=1140, size=14, row_h=24, **CLASS_ON), rows, labels)[0]
                self.assertEqual(self.tiers_marker(svg), [key], (dec, look))
                self.assertEqual(re.findall(r'data-part="legend" data-class="(\w+)"', svg), ["lo", "mid", "hi"], (dec, look))

    def test_crowded_cuts_keep_their_labels_apart(self):
        """Two cut lines a few px apart: no class names at the lines (the legend row names the three), the plain tick texts stand
        each against its own line away from the other, and a pair with no room even so is refused rather than drawn over each other."""
        cuts = ["fact:ax.tick1", "fact:ax.tick2"]
        K.setup([{"src": c, "text": t} for c, t in zip(cuts, ("10.0", "20.0"))], {}, run.tables)
        for xs in ((120.0, 140.0), (120.0, 126.0), (200.0, 400.0)):
            plan = rankbar.class_names(cuts, xs, 12, 8, 500)
            if xs[1] - xs[0] < 100:   # no room for the middle name: no plan (the leaf's legend row names the three)
                self.assertIsNone(plan, xs); continue
            boxes = [K.text_box(x, 0, 12, K.tw(K.plain(sg, "c"), 12), a) for sg, x, a, _, _ in plan] + [(sx, -12 * 0.9, sx + 12, 12 * 0.25) for *_, sx in plan]
            self.assertEqual([p[3] for p in plan], ["lo", "mid", "hi"], xs)
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)): self.assertGreaterEqual(max(boxes[j][0] - boxes[i][2], boxes[i][0] - boxes[j][2]), rankbar.CLASS_GAP, xs)
        w = K.tw("10.0", 12)
        self.assertEqual(rankbar.tick_places((100.0, 160.0), (w, w), 8, 500), [(100.0, "middle"), (160.0, "middle")])
        near = rankbar.tick_places((100.0, 110.0), (w, w), 8, 500)
        self.assertEqual(near, [(100.0, "end"), (110.0, "start")])
        a, b = (K.text_box(x, 0, 12, w, an) for x, an in near)
        self.assertGreaterEqual(b[0] - a[2], rankbar.CLASS_GAP)
        self.assertIsNone(rankbar.tick_places((100.0, 102.0), (w, w), 8, 500))

    def test_the_bars_start_at_zero(self):
        """Every bar's left edge is the common baseline of the value 0 (fixed_axis runs 0 to the first tick step at or above the top), so a bar's
        length is its value: the q4-like rank's lowest bar (0.6) is a tenth of the 6.0 one's length scale, not cut at an axis start of 1.0."""
        rows, data, labels, cc = class_fixture(Q4, 1)
        svg, _ = drawn_boxes(hero(data, cut_lines="on", bar_scale="fixed_axis", **CLASS_ON), rows, labels)
        bs = bars(svg)
        self.assertEqual(len({x for x, _, _ in bs}), 1)
        vals = sorted(Q4.values(), reverse=True)
        for (_, w, _), v in zip(bs, vals): self.assertAlmostEqual(w / bs[0][1], v / vals[0], delta=0.01)

    def test_no_text_under_the_page_floor_at_the_page_size(self):
        """(12-01, rules-1130 r4: q4's class names at 12 px) at the page's label size 14 every text of the class look, the names at the
        lines, the legend row and the plain tick texts, is 14 px or more, on a q1-like and a q4-like rank."""
        for values, dec in ((Q1, 0), (Q4, 1)):
            for look, width in (("classes", 1140), ("classes", 460), ("on", 1140)):
                rows, data, labels, cc = class_fixture(values, dec)
                svg, _ = drawn_boxes(hero(data, cut_lines="on", cut_labels=look, end_notes="on", bar_scale="fixed_axis", width=width, size=14, row_h=24, **CLASS_ON), rows, labels)
                sizes = {float(x) for x in re.findall(r'<text [^>]*font-size="([\d.]+)"', svg)}
                self.assertTrue(sizes and min(sizes) >= 14, (dec, look, width, sorted(sizes)))

    def test_a_q5_like_range_gets_its_own_cuts_and_no_q1_constants(self):
        svg, boxes, cc, _ = self.draw(Q5, cut_lines="on", end_notes="on", bar_scale="fixed_axis", **CLASS_ON)
        self.assertEqual(cc["values"], [15.0, 20.0])
        labels = re.findall(CUT_TICK, svg)
        self.assertEqual(labels, ["15", "20"])
        self.assertNotIn(">40<", svg)   # q1's upper cut
        q1_labels = re.findall(CUT_TICK, self.draw(Q1, cut_lines="on", **CLASS_ON)[0])
        self.assertEqual(q1_labels, ["20", "40"])
        self.assertNotEqual(q1_labels, labels)
        fills = [f for _, _, f in bars(svg)]
        self.assertEqual([fills.count(x) for x in rankbar.CLASS_FILLS], cc["sizes"])

    def test_fixed_axis_runs_to_the_first_tick_step_at_or_above_the_top(self):
        rows, data, labels, cc = class_fixture(Q1)
        step = cc["values"][0] / cc["cuts"][0]
        axis = math.ceil(max(Q1.values()) / step) * step
        K.setup(rows, labels, run.tables)
        fr = rankbar.Frame(hero(data, bar_scale="fixed_axis", **CLASS_ON))
        svg = draw(hero(data, bar_scale="fixed_axis", **CLASS_ON), rows, labels)[0]
        w0 = bars(svg)[0][1]
        self.assertAlmostEqual(w0, max(Q1.values()) / axis * fr.bar_w, delta=0.06)
        auto = bars(draw(hero(data, **CLASS_ON), rows, labels)[0])[0][1]
        self.assertAlmostEqual(auto, fr.bar_w, delta=0.06)   # auto: the highest bar fills the track
        self.assertLess(w0, auto)

    def test_a_folded_rank_keeps_the_class_look_and_lines_skip_the_omit_line(self):
        rows, data, labels, cc = class_fixture(Q1)
        data["omit"] = W("中间的成员未画出")
        svg, boxes = drawn_boxes(hero(data, cut_lines="on", end_notes="on", highlight_row="RO", **CLASS_ON), rows, labels)
        self.assertEqual(check_svg(svg), [])
        self.assertEqual(len(bars(svg)), 16)
        self.assertEqual(svg.count("中间的成员未画出"), 2)
        omit = [b for b, t in boxes if t.startswith("omit")]
        self.assertTrue(omit)
        for x, y1, y2 in vlines(svg):
            for x0, y0, x1, y1b in omit:
                self.assertFalse(x0 - 0.5 < x < x1 + 0.5 and y1 < y1b and y0 < y2, f"a gridline at x={x} crosses the omit line")
        names = re.findall(r'text-anchor="end" fill="[^"]*" font-weight="(\d+)"', svg)
        self.assertEqual(names.count("700"), 1)   # only the highlighted row's name is bold
        self.assertEqual(len(bars(draw(hero(data, fold_over=0, end_notes="on", **CLASS_ON), rows, labels)[0])), len(Q1))

    def test_the_refusals(self):
        rows, data, labels, cc = class_fixture(Q1)
        t = lambda *a: [f"fact:{AXIS}.tick{i}" for i in a]
        for tag, d, style, why in [
            ("no-classes", {**data, "classes": None}, CLASS_ON, "no two cuts"),
            ("descending", {**data, "classes": {"cuts": t(2, 1)}}, CLASS_ON, "not two ascending ticks"),
            ("equal", {**data, "classes": {"cuts": t(2, 2)}}, CLASS_ON, "not two ascending ticks"),
            ("not-ticks", {**data, "classes": {"cuts": ["fact:vt.SE", "fact:vt.FI"]}}, CLASS_ON, "no tick of an axis fact"),
            ("two-axes", {**data, "classes": {"cuts": [t(1)[0], "fact:other.tick2"]}}, CLASS_ON, "two axes"),
            ("above-the-bars", {**data, "classes": {"cuts": t(2, 3)}}, dict(CLASS_ON), None),
            ("lines-need-classes", data, dict(cut_lines="on", show_share="off"), "need class_cuts on"),
            ("axis-needs-classes", data, dict(bar_scale="fixed_axis", show_share="off"), "need class_cuts on"),
            ("no-end-notes", {**data, "end_notes": None}, dict(end_notes="on", show_share="off"), "no one or two notes"),
            ("note-on-a-middle-row", {**data, "end_notes": [dict(data["end_notes"][0], code="DE")]}, dict(end_notes="on", show_share="off"), "not on the highest or the lowest"),
            ("note-of-a-row-not-drawn", {**data, "end_notes": [dict(data["end_notes"][0], code="ES")], "omit": W("中间的成员未画出")}, dict(end_notes="on", show_share="off", highlight_row="SE"), "not drawn"),
            ("digit-in-note", {**data, "end_notes": [dict(data["end_notes"][0], text=W("最高 1 位"))]}, dict(end_notes="on", show_share="off"), "hold a digit"),
            ("merged-rows", {**data, "other_row": dict(name=W("其他"), value="series:T/rest:2023:OBS_VALUE", value_text="fact:vt.SE")}, dict(CLASS_ON, max_rows=10), "other row"),
        ]:
            rs = rows + [series("rest", sum(sorted(Q1.values())[:17])), {"src": "fact:other.tick2", "text": "40"}]
            if tag == "above-the-bars": rs = rs + [{"src": f"fact:{AXIS}.tick3", "text": "60"}]
            with self.subTest(tag):
                if why is None:
                    drawn = draw(hero(d, **style), rs, labels)   # tick 3 is 60, below the top 65.4: it draws; a cut above the longest bar needs another rank
                    self.assertTrue(drawn[0])
                    continue
                with self.assertRaises(Refused) as e: draw(hero(d, **style), rs, labels)
                self.assertIn(why, str(e.exception), tag)
        # a cut above the longest bar: the first layer would not make it (class_cuts keeps the cuts to ticks under the top), a leaf still refuses it
        low = {c: v for c, v in Q1.items() if v < 30}
        rs2, d2, l2, _ = class_fixture({**low, "SE": 65.4})
        rs2 += [{"src": f"fact:{AXIS}.tick4", "text": "80"}]
        with self.assertRaises(Refused) as e: draw(hero({**d2, "classes": {"cuts": t(1, 4)}}, **CLASS_ON, bar_scale="auto"), rs2, l2)
        self.assertIn("above the longest bar", str(e.exception))


class ColumnLeafLayers(unittest.TestCase):
    """run.py draws a chart leaf as a column page's layer: its data is the hero's leaves.<name>, its knobs the hero's style."""
    class Frame:
        def __init__(f, h):
            f.h = h

    def test_a_leaf_layer_draws_from_the_heros_leaves_entry(self):
        K.setup(ROWS, LABELS, run.tables)
        layers, svgs = run.KINDS["column"]
        self.assertEqual(list(layers), ["bignums", "bars", "section_head", "rankbar", "bubbles", "bubble_key", "leader_notes", "sankey", "stacked100", "line", "rank_lines", "dumbbell", "waterfall", "waffle", "stacked_area", "gap_axis", "winners_losers", "event_chain", "target_path", "pair_bars", "thesis_claims", "risk_notes", "small_multiples", "member_map", "change_dots", "rank_slope", "tile_map", "unit_grid", "glyph_row", "dot_strip", "nested_circles", "rank_steps", "scatter_diag", "change_diverge", "slope_open", "dumbbell_open", "tier_map_open", "ladder_open", "total_columns"])
        self.assertTrue({"bars", "section_head", "rankbar", "bubbles", "bubble_key", "leader_notes"} <= set(svgs))
        draw_, reserve = layers["rankbar"]
        self.assertIsNone(reserve)
        inner = draw_(self.Frame({"leaves": {"rankbar": DATA}, "style": {"rankbar": {"max_rows": 10}}}), prod.Occ())
        self.assertEqual(inner.count("<rect"), 11)
        self.assertEqual(check_svg(K.svg(inner, 1140, 400, "rankbar")), [])

    def test_a_hero_without_the_entry_or_a_ledger_refuses(self):
        K.setup(ROWS, LABELS, run.tables)
        draw_ = run.KINDS["column"][0]["rankbar"][0]
        with self.assertRaises(Refused) as e:
            draw_(self.Frame({"leaves": {"section_head": {}}}), prod.Occ())
        self.assertIn("names no leaves.rankbar", str(e.exception))
        saved, K.FX.LEDGER = K.FX.LEDGER, None
        try:
            with self.assertRaises(Refused) as e:
                draw_(self.Frame({"leaves": {"rankbar": DATA}}), prod.Occ())
            self.assertIn("from a ledger only", str(e.exception))
        finally:
            K.FX.LEDGER = saved


if __name__ == "__main__":
    unittest.main()
