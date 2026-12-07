"""Self-test of the 100% stacked bar leaf (runtime/leaves_py/stacked100.py) on the archived Eurostat nrg_bal_peh, gross electricity
production 2024, GWH (scripts/fixtures/data_prepare/nrg_bal_peh_GEP_2024.tsv: DE and EU27_2020 by fuel), its leaves in the four
groups estat-parts.tsv registers. Test-only ledger texts and names (layer 1 writes the real ones: each part's share is its
fact, each name a reviewed name row).
Checks: each bar's leaf cells laid end to end reach its TOTAL row; the leaf draws every digit inside a marked ledger run; the
highlighted part goes first in the accent and the others never share a neighbour's grey, every grey neutral (one hue on the
picture); the bars keep layer 1's order (by total, as its lines say); one row of colour keys over the bars names every drawn
part (a swatch of its fill and its name, as tools' page rules read a composition key), and a part whose name fits over its
segment of the first bar is named there too (on a 3-part and a 5-part table of made-up rows as well, short names and long);
where every drawn part is named on the bars the key row goes (data-key="direct"), and one part named nowhere keeps it whole;
a part whose cells are all 0 draws no
segment and goes back to layer 1 as dropped, and so does a part named empty; the last segment ends exactly at the 100% end; the
places left out are named under the picture in the order given; the in-bar shares print only where they fit; the refusals keep
the leaf's rules. With LEAF_SVG_DIR set, the themed svg is kept there. Run: python3 -I -B scripts/test_leaves_stacked100.py"""
import copy
import csv
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LEAVES = os.path.join(HERE, "..", "runtime", "leaves_py")
sys.path.insert(0, LEAVES)
import prod  # noqa: E402
import run  # noqa: E402
import stacked100  # noqa: E402
import wbkit as K  # noqa: E402
import words as WD  # noqa: E402
from wbkit import Refused  # noqa: E402

W = lambda t: [{"w": t}]
GEOS = ["DE", "EU27_2020"]
NAMES = {"DE": "德国", "EU27_2020": "欧盟", "FR": "法国", "PL": "波兰", "ES": "西班牙",  # test-only names (layer 1 sends the reviewed ones)
         "fossil": "化石燃料", "renewable": "可再生能源", "other": "其他", "nuclear": "核能"}
NAME_OF = dict(NAMES)  # a part's test name, the made-up tables' too


def load():
    tab = {}
    path = os.path.join(HERE, "fixtures", "data_prepare", "nrg_bal_peh_GEP_2024.tsv")
    for r in csv.DictReader((l for l in open(path, encoding="utf-8") if not l.startswith("#")), delimiter="\t"):
        tab[(r["geo"], r["siec"])] = float(r["value"])
    return tab


def groups():
    """The registered groups of nrg_bal_peh's siec leaves, in the order the file first names each (next_params composition_groups)."""
    out = {}
    path = os.path.join(HERE, "..", "runtime", "pi", "assets", "estat-parts.tsv")
    for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t"):
        if r["tables"] == "nrg_bal_peh" and r["dim"] == "siec" and r["level"] == "leaf":
            out.setdefault(r["group_en"], []).append(r["code"])
    return out


TAB, GROUPS = load(), groups()
PARTS = list(GROUPS)


def src(geo, code):
    return f"series:T/{geo}.{code}:2024:OBS_VALUE"


def build(geos=GEOS):
    """rows (series cells and test ledger texts) and the spec as layer 1 would write them: each bar's held leaf cells by part, its
    TOTAL row, each drawn part's share a ledger text (here formatted by the test; layer 1's fact on a page)."""
    rows, bars = [], []
    for g in geos:
        cells, share = {}, {}
        rows.append({"src": src(g, "TOTAL"), "table": "T", "dims": {"geo": g, "siec": "TOTAL"}, "time": "2024", "value": TAB[(g, "TOTAL")]})
        for p, leaves in GROUPS.items():
            held = [c for c in leaves if (g, c) in TAB]
            for c in held:
                rows.append({"src": src(g, c), "table": "T", "dims": {"geo": g, "siec": c}, "time": "2024", "value": TAB[(g, c)]})
            cells[p] = [src(g, c) for c in held]
            v = sum(TAB[(g, c)] for c in held)
            if v > 0:
                rows.append({"src": f"fact:share.{g}.{p}", "text": f"{100 * v / TAB[(g, 'TOTAL')]:.1f}%"}); share[p] = f"fact:share.{g}.{p}"
        bars.append({"code": g, "total": src(g, "TOTAL"), "cells": cells, "share_text": share})
    data = dict(title=W("各国发电结构"), unit=W("占发电量的比例"), bar_kind="place", part_kind="siec_group", parts=PARTS, bars=bars,
                others={"head": W("另有："), "codes": ["FR", "PL"]})
    return rows, data


ROWS, DATA = build()


def hero(data, **style):
    return {"data": data, "style": {"stacked100": style}}


def draw(h, rows=ROWS):
    K.setup(rows, NAMES, run.tables)
    return stacked100.draw(h)


def frame(h, rows=ROWS):
    K.setup(rows, NAMES, run.tables)
    return stacked100.Frame(h)


def check_svg(svg):
    got, bad = run.drawn(svg)
    errs = [f"bad={bad}"] * bool(bad) + ["no texts"] * (not got)
    errs += [f"text {g['text']!r} holds a digit and names no src" for g in got if not g["src"] and re.search(r"[0-9０-９]", g["text"])]
    words = re.sub(r"<[^>]+>", "", re.sub(r'<tspan data-src="[^"]*">[^<]*</tspan>', "", svg))
    errs += [f"a digit outside a marked ledger run: {words[:80]!r}"] * bool(re.search(r"[0-9０-９]", words))
    return errs


def themed(svg, w, h):
    css = ("<style>svg{--accent:#c93f2b;--t-title:#292928;--t-dark:#1f1e1d;--t-body:#4d4d4d;--t-sec:#707070;--bar:#c9c9c9;--empty:#e5e5e5;--bg:#fff;"
           + K.page_vars("#c93f2b") + "}</style>")
    return svg.replace(">", f">{css}<rect width='{w}' height='{h}' fill='#fff'/>", 1)


class TableConservation(unittest.TestCase):
    """The archived table's own identity, independent of the leaf: the four groups' leaves sum to TOTAL (DE exactly, EU27_2020
    within 1e-5 of its total: its aggregate rows are rounded)."""
    def test_the_groups_add_up_to_the_total(self):
        self.assertEqual([(p, len(c)) for p, c in GROUPS.items()], [("fossil", 40), ("renewable", 18), ("other", 7), ("nuclear", 1)])
        for g in GEOS:
            total = TAB[(g, "TOTAL")]
            parts = [sum(TAB.get((g, c), 0.0) for c in GROUPS[p]) for p in PARTS]
            self.assertLessEqual(abs(sum(parts) - total), 1e-5 * total, (g, parts, total))


class Picture(unittest.TestCase):
    def setUp(self):
        self.svg, self.w, self.h = draw(hero(DATA))

    def test_a_line_opening_on_line_note_is_the_charts_note_first_and_in_ink(self):
        # A1 (11-28): the so-what line is the chart's note, not a footnote (G7 counts no grey line under the picture): a line that opens
        # on the word line.note is drawn before the other lines, in ink, inside <g data-part="note">; the others stay grey, in order.
        # Two shapes: the note given last of two lines, and a note alone
        foot = [{"w": "各项之和与合计的差来自四舍五入。"}]
        note = [{"word": "line.note"}, {"w": "最大的一项占多数。"}]
        for lines in ([foot, note], [note]):
            svg, _, _ = draw(hero({**DATA, "lines": lines}))
            texts = re.findall(r'(<g data-part="note">)?<text [^>]*fill="([^"]+)"[^>]*>(?:<tspan[^>]*>)?([^<]*)', svg)
            got = [(bool(g), fill, t) for g, fill, t in texts if t in ("最大的一项占多数。", "各项之和与合计的差来自四舍五入。")]
            want = [(True, "var(--t-title)", "最大的一项占多数。")] + [(False, "var(--t-sec)", "各项之和与合计的差来自四舍五入。")] * (len(lines) - 1)
            self.assertEqual(got, want, lines)

    def test_draws_and_every_digit_is_a_marked_ledger_run(self):
        self.assertEqual(check_svg(self.svg), [])
        if os.environ.get("LEAF_SVG_DIR"):
            os.makedirs(os.environ["LEAF_SVG_DIR"], exist_ok=True)
            with open(os.path.join(os.environ["LEAF_SVG_DIR"], "stacked100-nrg_bal_peh-2024.svg"), "w", encoding="utf-8") as f:
                f.write(themed(self.svg, self.w, self.h))

    def test_the_highlight_goes_first_in_the_accent_and_no_two_neighbours_share_a_grey(self):
        f = frame(hero(DATA, highlight="renewable"))
        self.assertEqual(f.order, ["renewable", "fossil", "other", "nuclear"])
        self.assertEqual(f.fill["renewable"], "var(--accent)")
        fills = [f.fill[p] for p in f.order]
        self.assertTrue(all(a != b for a, b in zip(fills, fills[1:])), fills)
        self.assertEqual(frame(hero(DATA)).order, PARTS)  # none named: the first part
        segs = re.findall(r'fill="([^"]+)" stroke="var\(--bg\)" stroke-width="1" data-part="DE:([a-z]+)"', draw(hero(DATA, highlight="renewable"))[0])
        self.assertEqual([p for _, p in segs], ["renewable", "fossil", "other"])
        self.assertEqual(segs[0][0], "var(--accent)")

    def test_each_segment_names_its_part_and_the_greys_are_neutral_and_step_apart_in_lightness(self):
        svg = draw(hero(DATA, highlight="fossil"))[0]
        marks = re.findall(r'fill="([^"]+)" stroke="var\(--bg\)" stroke-width="1" data-part="[A-Z0-9_]+:([a-z]+)" data-code="([a-z]+)"', svg)
        self.assertTrue(marks and all(p == c for _, p, c in marks), marks[:3])
        self.assertEqual({c for fill, _, c in marks if fill == "var(--accent)"}, {"fossil"})  # the accent's entity, for the page checks
        css = open(os.path.join(LEAVES, "tokens.css"), encoding="utf-8").read()

        def lstar(var):
            h = var[1:] if var.startswith("#") else re.search(rf"{var[4:-1]}:#([0-9a-f]{{6}})", css).group(1)
            lin = [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]
            return 116 * (0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]) ** (1 / 3) - 16
        # neutral: R = G = B, so the accent is the picture's one hue (the editorial rule the page-rules tool counts)
        self.assertTrue(all(g.startswith("#") and g[1:3] == g[3:5] == g[5:7] for g in stacked100.GREYS), stacked100.GREYS)
        greys = [lstar(g) for g in stacked100.GREYS]
        # any two greys may meet (a fourth grey part puts the first next to the third), so every pair is 26 or more apart (a
        # thin band needs a wider lightness step than a wide one: SCMP's 19-20 steps read as one grey on q3's thin bars)
        self.assertGreaterEqual(min(abs(a - b) for i, a in enumerate(greys) for b in greys[i + 1:]), 26, greys)

        def lab(h):
            lin = [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]
            xyz = [sum(m * c for m, c in zip(row, lin)) / n for row, n in zip(((0.4124, 0.3576, 0.1805), (0.2126, 0.7152, 0.0722),
                                                                             (0.0193, 0.1192, 0.9505)), (0.95047, 1.0, 1.08883))]
            fx, fy, fz = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in xyz]
            return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)
        accent = lab("#" + re.search(r"--accent:#([0-9a-f]{6})", css).group(1))
        # beside the accent each grey stands apart (CIE76 delta E), and no grey is as dark as the accent's own lightness band
        self.assertGreaterEqual(min(sum((a - b) ** 2 for a, b in zip(lab(g), accent)) ** 0.5 for g in stacked100.GREYS), 60)
        # a text on each grey keeps WCAG AA in the ink INK gives it
        def lum(h):
            lin = [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]
            return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
        ink = {"var(--bg)": "#ffffff", "var(--t-dark)": "#" + re.search(r"--t-dark:#([0-9a-f]{6})", css).group(1)}
        for g in stacked100.GREYS:
            a, b = sorted((lum(g), lum(ink[stacked100.INK.get(g, "var(--t-dark)")])))
            self.assertGreaterEqual((b + 0.05) / (a + 0.05), 4.5, g)
        # the greys as drawn: q3's parts (renewable first, then fossil, other, nuclear) and a five-part bar that wraps the turn
        for order in (["renewable", "fossil", "other", "nuclear"], ["a", "b", "c", "d", "e"]):
            drawn = [lstar(stacked100.GREYS[i % len(stacked100.GREYS)]) for i in range(len(order) - 1)]
            self.assertGreaterEqual(min(abs(a - b) for a, b in zip(drawn, drawn[1:])), 26, (order, drawn))
        self.assertNotIn("var(--empty)", stacked100.GREYS)  # the empty track's grey reads as no data
        self.assertGreaterEqual(min(abs(v - lstar("var(--empty)")) for v in greys), 6, greys)
        self.assertIn("var(--accent)", stacked100.TINT)  # the other bars' highlighted part: the accent's own hue, lighter

    def test_each_bar_prints_its_total_from_the_ledger_in_a_column_or_none_does(self):
        rows = ROWS + [{"src": f"fact:total.{g}.n", "text": f"{TAB[(g, 'TOTAL')]:,.0f}"} for g in GEOS]
        data = dict(DATA, total_head=W("合计"), bars=[dict(b, total_text=f"fact:total.{b['code']}.n") for b in DATA["bars"]])
        svg = draw(hero(data), rows)[0]
        self.assertEqual(check_svg(svg), [])
        for g in GEOS:
            self.assertIn(f'data-src="fact:total.{g}.n"', svg)
        plain = frame(hero(DATA))
        self.assertEqual(frame(hero(data), rows).x0 > plain.x0, True)  # the column sits between the names and the bars
        some = dict(data, bars=[data["bars"][0]] + [{k: v for k, v in b.items() if k != "total_text"} for b in data["bars"][1:]])
        for bad, why in [(some, "some bars only"), ({k: v for k, v in data.items() if k != "total_head"}, "total_head is missing")]:
            with self.assertRaises(K.Refused) as e:
                frame(hero(bad), rows)
            self.assertIn(why, str(e.exception))

    def test_on_a_page_every_text_the_picture_draws_names_its_src_the_totals_head_included(self):
        # layer 1 refuses a panel text with no src (src/next_leaf.rs faults): the title, unit and the totals' head come as
        # name rows, the others head around a count fact, as stacked100_fill sends them
        names = [("name:frames:composition", "整体的构成"), ("name:unit_short_zh:GWH", "吉瓦时"),
                 ("name:zh_names:siec:TOTAL", "合计"), ("fact:comp_others.n", "2")]
        rows = ROWS + [{"src": f"fact:total.{g}.n", "text": f"{TAB[(g, 'TOTAL')]:,.0f}"} for g in GEOS] + [{"src": k, "text": t} for k, t in names]
        page = dict(DATA, title=[{"src": names[0][0]}], unit=[{"src": names[1][0]}], total_head=[{"src": names[2][0]}],
                    others={"head": [{"w": "其余 "}, {"src": names[3][0]}, {"w": " 个国家："}], "codes": ["FR", "PL"]},
                    bars=[dict(b, total_text=f"fact:total.{b['code']}.n") for b in DATA["bars"]])
        no_src = lambda svg: [g["text"] for g in run.drawn(svg)[0] if not g["src"]]
        self.assertEqual(no_src(draw(hero(page), rows)[0]), [])
        # a head of a literal word alone is a text with no src: the page refuses it
        self.assertEqual(no_src(draw(hero(dict(page, total_head=W("合计"))), rows)[0]), ["合计"])

    def test_a_part_layer_1_declares_zero_draws_no_segment_and_is_no_drop_but_only_when_its_cells_are_0(self):
        # DE's nuclear row is 0: layer 1 leaves it out of the cells and declares it zero with its row
        bars = [dict(b, cells={p: c for p, c in b["cells"].items() if not (b["code"] == "DE" and p == "nuclear")}) for b in DATA["bars"]]
        de = next(b for b in DATA["bars"] if b["code"] == "DE")
        data = dict(DATA, bars=bars, zero=[{"bar": "DE", "part": "nuclear", "cells": de["cells"]["nuclear"]}])
        f = frame(hero(data))
        self.assertEqual(f.dropped, [])
        svg = draw(hero(data))[0]
        self.assertNotIn('data-part="DE:nuclear"', svg)
        self.assertEqual(check_svg(svg), [])
        # a declared zero whose cell is not 0, a zero also named empty, or one that keeps its cells: refused
        fossil = de["cells"]["fossil"]
        for bad, why in [(dict(data, zero=[{"bar": "DE", "part": "nuclear", "cells": fossil}]), "not 0"),
                         (dict(data, empty=[{"bar": "DE", "part": "nuclear"}]), "both empty and zero"),
                         (dict(data, bars=DATA["bars"]), "which has cells")]:
            with self.assertRaises(Refused) as e:
                frame(hero(bad))
            self.assertIn(why, str(e.exception))
        # with no declaration the 0 part is a drop, as before
        self.assertEqual(frame(hero(dict(DATA))).dropped, [("DE:nuclear", "zero")])

    def test_a_zero_part_draws_no_segment_and_goes_back_to_layer_1_as_dropped(self):
        # nuclear heat has a row of 0 for DE in 2024: its part draws no segment and is said, never left out unsaid
        self.assertEqual(TAB[("DE", "N900H")], 0.0)
        self.assertEqual(frame(hero(DATA)).dropped, [("DE:nuclear", "zero")])
        self.assertNotIn('data-part="DE:nuclear"', self.svg)
        self.assertIn('data-part="EU27_2020:nuclear"', self.svg)

    def test_the_last_segment_ends_exactly_at_the_100_percent_end_and_each_bar_reaches_its_total(self):
        f = frame(hero(DATA))
        for r in f.rows:
            self.assertLessEqual(abs(r["segs"][-1][2] - 1.0), 1e-5, r["code"])
        for g in GEOS:
            ends = [float(x) + float(w) for x, w in re.findall(rf'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="18" fill="[^"]+" stroke="var\(--bg\)" stroke-width="1" data-part="{g}:', self.svg)]
            self.assertAlmostEqual(max(ends), f.x1, places=1)

    def test_the_highlighted_share_is_printed_in_a_column_and_the_left_out_places_under_the_picture(self):
        got, _ = run.drawn(self.svg)
        srcs = [g["src"] for g in got if g["src"]]
        self.assertEqual([s for s in srcs if s.startswith("fact:share")], ["fact:share.DE.fossil", "fact:share.EU27_2020.fossil"])
        texts = [g["text"] for g in got]
        self.assertTrue(any(t.startswith("另有：法国") and "波兰" in t for t in texts), texts)
        self.assertLess(texts.index(next(t for t in texts if "法国" in t)), len(texts))

    def test_in_bar_shares_print_only_where_they_fit(self):
        svg, _, _ = draw(hero(DATA, values="in_bar"))
        self.assertEqual(check_svg(svg), [])
        got = [g["src"] for g in run.drawn(svg)[0] if g["src"] and g["src"].startswith("fact:share")]
        self.assertIn("fact:share.DE.renewable", got)
        self.assertIn("fact:share.DE.other", got)  # under 3% of the bar: no room inside its segment, right of the bar (12-01: was left out)
        f = frame(hero(DATA, values="in_bar"))  # a share on the accent or the dark grey is printed in --bg, on another grey in --t-dark
        inks = {}
        for p in f.order[1:]:
            m = re.search(rf'text-anchor="middle" fill="([^"]+)"[^>]*><tspan data-src="fact:share\.DE\.{p}"', svg)   # inside its segment
            if m: inks[p] = m.group(1); self.assertEqual(m.group(1), "var(--bg)" if f.fill[p] == "#474747" else "var(--t-dark)", p)
        self.assertIn("var(--t-dark)", inks.values(), inks)
        svg = draw(hero(DATA, values="in_bar", highlight="nuclear"))[0]  # renewable takes the dark grey: its share in --bg
        self.assertEqual(frame(hero(DATA, values="in_bar", highlight="nuclear")).fill["renewable"], "#474747")
        self.assertRegex(svg, r'fill="var\(--bg\)"[^>]*><tspan data-src="fact:share\.DE\.renewable"')

    def test_a_part_named_empty_draws_nothing_and_is_dropped(self):
        data = copy.deepcopy(DATA)
        del data["bars"][0]["cells"]["nuclear"]
        data["empty"] = [{"bar": "DE", "part": "nuclear"}]
        self.assertEqual(frame(hero(data)).dropped, [("DE:nuclear", "no row")])
        self.assertEqual(draw(hero(data))[0], self.svg)


def key_entries(svg):
    """The key as the page rules read a composition key: each data-part="legend" swatch, the <text> right after it (its name), its
    fill and box: [(x, y, w, fill, name, text x, text width, type size)] (the text's width from the leaf's own measure)."""
    out = []
    for x, y, w, fill, tx, fs, inner in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="[\d.]+" fill="([^"]+)" data-part="legend" data-role="legend"/>'
                                                  r'<text x="([\d.]+)" y="[\d.]+" font-size="([\d.]+)"[^>]*>(.*?)</text>', svg):
        name = re.sub(r"<[^>]+>", "", inner)
        out.append((float(x), float(y), float(w), fill, name, float(tx), K.tw(name, float(fs)), float(fs)))
    return out


def legend_rule(svg, w, h):
    """tools' page-rules legend reading of the svg on a bare page (PAGE_RULES = that script's path; None when it is not set)."""
    rules = os.environ.get("PAGE_RULES")
    if not rules: return None
    import subprocess, tempfile, json
    with tempfile.TemporaryDirectory() as d:
        page = os.path.join(d, "page.html")
        with open(page, "w", encoding="utf-8") as f:
            f.write("<!doctype html><meta charset=utf-8><h1>t</h1>" + themed(svg, w, h).replace('class="stacked100"', 'class="stacked100 pub-chart"', 1))
        out = subprocess.run([sys.executable, "-I", rules, page], capture_output=True, text=True).stdout
    return json.loads(out)["legend"]


def made_up(parts, names, bars):
    """rows and a hero of a composition table that is not the archive's: `parts` codes, `names` their test names, `bars`
    {place: [value per part]} (one cell per part, the total their sum), each share a test ledger text."""
    rows, out = [], []
    for g, vals in bars.items():
        tot = sum(vals); cells, share = {}, {}
        rows.append({"src": f"series:S/{g}.TOT:2024:OBS_VALUE", "table": "S", "dims": {"geo": g, "c": "TOT"}, "time": "2024", "value": tot})
        for p, v in zip(parts, vals):
            rows.append({"src": f"series:S/{g}.{p}:2024:OBS_VALUE", "table": "S", "dims": {"geo": g, "c": p}, "time": "2024", "value": v})
            cells[p] = [f"series:S/{g}.{p}:2024:OBS_VALUE"]
            if v > 0: rows.append({"src": f"fact:sh.{g}.{p}", "text": f"{100 * v / tot:.0f}%"}); share[p] = f"fact:sh.{g}.{p}"
        out.append({"code": g, "total": f"series:S/{g}.TOT:2024:OBS_VALUE", "cells": cells, "share_text": share})
    data = dict(title=W("构成"), unit=W("占比"), bar_kind="place", part_kind="grp", parts=parts, bars=out)
    return rows, {**NAMES, **names}, hero(data)


SHAPES = {  # made-up tables: 3 parts with short names, 5 parts with long names (one too thin to be named over the first bar)
    "3 short": made_up(["a", "b", "c"], {"a": "煤", "b": "风", "c": "水"}, {"DE": [50, 30, 20], "FR": [10, 60, 30], "PL": [70, 20, 10]}),
    "5 long": made_up(["p1", "p2", "p3", "p4", "p5"], {"p1": "化石燃料与泥炭", "p2": "可再生能源与生物燃料", "p3": "核能发电",
                                                      "p4": "不可再生废弃物", "p5": "其他燃料"},
                      {"DE": [40, 35, 15, 1, 9], "FR": [8, 25, 64, 1, 2], "PL": [60, 30, 0.5, 2, 7.5]}),
    # 5 parts of long names, each the most of one bar (so each name fits inside a segment somewhere) and thin in the others
    "5 apart": made_up(["q1", "q2", "q3", "q4", "q5"], {"q1": "化石燃料与泥炭及油页岩", "q2": "可再生能源与生物燃料", "q3": "核能发电与核供热",
                                                       "q4": "不可再生的工业废弃物", "q5": "其他燃料与未列明的"},
                       {g: [80 if i == j else 5 for i in range(5)] for j, g in enumerate(["DE", "FR", "PL", "EU27_2020", "ES"])}),
}

for _rows, _names, _h in SHAPES.values(): NAME_OF.update(_names)

class Key(unittest.TestCase):
    """One row of colour keys above the bars (the page rules' composition key: data-part="legend" entries in one row above the
    marks, a name in every entry), each drawn part once, its swatch the part's fill; a part whose name fits over its segment of
    the first bar is named there too; the others by the key alone. The bars keep layer 1's order, whatever the highlight."""
    NAME = 'data-src="name:zh_names:{kind}:{code}"'

    def rects(self, svg):
        return [dict(zip(("x", "y", "w", "h", "fill", "bar", "part"), (float(a), float(b), float(c), float(d), e, g, h)))
                for a, b, c, d, e, g, h in re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="(\d+)" fill="([^"]+)" '
                                                     r'stroke="var\(--bg\)" stroke-width="1" data-part="([A-Z0-9_]+):([a-z0-9]+)"', svg)]

    def names_at(self, svg, p, kind="siec_group", width=1140):
        """(x, y) of each text naming part p outside the key and the share column's head (at the picture's right edge)."""
        m = re.findall(rf'<text x="([\d.]+)" y="([\d.]+)"[^>]*>(?:(?!</text>).)*{self.NAME.format(kind=kind, code=p)}', svg)
        key_x = {round(e[5], 1) for e in key_entries(svg)}
        return [(float(x), float(y)) for x, y in m if float(x) < width - 8 and round(float(x), 1) not in key_x]

    def check_key(self, svg, f, why):
        segs = self.rects(svg)
        es = key_entries(svg)
        drawn = [p for p in f.order if any(r["part"] == p for r in segs)]
        self.assertEqual([e[4].split("（")[0] for e in es], [NAME_OF[p] for p in drawn], why)   # every drawn part, in the bars' order
        self.assertEqual(len(re.findall(r'data-part="legend"', svg)), len(drawn), why)
        self.assertEqual(len({e[1] for e in es}), 1, why)                                         # one row
        self.assertLessEqual(max(e[1] for e in es), min(r["y"] for r in segs), why)              # above the marks
        for (x, _, w, _, _, tx, tw_, _), nxt in zip(es, es[1:] + [None]):                            # no entry over the next, none past the edge
            self.assertLess(x + w, tx, why)
            self.assertLessEqual(tx + tw_, nxt[0] - 8 if nxt else f.W - 8, why)
        for e, p in zip(es, drawn):                                                               # the swatch is the part's fill
            self.assertIn(e[3], {r["fill"] for r in segs if r["part"] == p} | {f.fill[p]}, (why, p))
        self.assertEqual(check_svg(svg), [], why)

    def test_one_key_row_names_every_drawn_part_above_the_bars(self):
        # where a part is named nowhere on the bars (the archive's other, under 3% of each bar; 5 long's p4): the whole row
        for hl in PARTS:
            h = hero(DATA, highlight=hl)
            self.check_key(draw(h)[0], frame(h), hl)
        rows, names, h = SHAPES["5 long"]
        K.setup(rows, names, run.tables)
        for width in (1140, 760):
            hw = dict(h, style={"stacked100": {"width": width}})
            self.check_key(stacked100.draw(hw)[0], stacked100.Frame(hw), width)

    def test_a_name_that_fits_over_the_first_bar_stands_there_and_the_others_in_the_key_alone(self):
        svg = draw(hero(DATA, highlight="fossil"))[0]
        top = min(r["y"] for r in self.rects(svg))
        ky = key_entries(svg)[0][1]
        at = self.names_at(svg, "renewable")  # it fits over DE's own segment: above the first bar, under the key
        self.assertEqual(len(at), 1, at)
        seg = next(r for r in self.rects(svg) if r["part"] == "renewable" and r["bar"] == "DE")
        self.assertTrue(seg["x"] < at[0][0] < seg["x"] + seg["w"] and ky < at[0][1] < top, (at, seg))
        # DE draws no nuclear: named once, inside its widest segment of any bar (EU's), in the middle of that segment
        at = self.names_at(svg, "nuclear")
        seg = next(r for r in self.rects(svg) if r["part"] == "nuclear" and r["bar"] == "EU27_2020")
        self.assertEqual(len(at), 1, at)
        self.assertTrue(seg["x"] < at[0][0] < seg["x"] + seg["w"] and seg["y"] < at[0][1] < seg["y"] + seg["h"], (at, seg))
        self.assertEqual(self.names_at(svg, "other"), [])  # under 3% of every bar: too thin for its name anywhere, the key alone
        self.assertNotIn('data-part="leader"', svg)
        rows, names, h = SHAPES["5 long"]
        K.setup(rows, names, run.tables)
        svg = stacked100.draw(h)[0]
        self.assertEqual(self.names_at(svg, "p4", "grp"), [])     # 1-2% of every bar: the key alone
        self.assertEqual(len(self.names_at(svg, "p2", "grp")), 1)  # 35% of DE: over its segment, once
        self.assertEqual(len(self.names_at(svg, "p3", "grp")), 1)  # 15% of DE, too thin there for its long name: once, inside FR's 64%
        self.assertEqual(check_svg(svg), [])

    def test_each_part_is_named_once_where_its_band_is_widest_and_clear_of_the_reference_tick(self):
        # 3 short names on 3 bars, every part wide somewhere: each named exactly once, never on every bar
        for name in ("3 short", "5 apart"):
            rows, names, h = SHAPES[name]
            K.setup(rows, names, run.tables)
            svg, f = stacked100.draw(h)[0], stacked100.Frame(h)
            self.assertEqual(check_svg(svg), [], name)
            for p in f.order:
                self.assertEqual(len(self.names_at(svg, p, "grp")), 1, (name, p))
        # with a reference tick, a name is never set across it: the tick's x lies outside every in-bar name's box
        rows, names, h = SHAPES["5 apart"]
        K.setup(rows, names, run.tables)
        hr = dict(h, data=dict(h["data"], ref={"label": W("合计")}))
        svg = stacked100.draw(hr)[0]
        f = stacked100.Frame(hr)
        xr = f.ref[0]
        for p, at in stacked100._labels(f, f.size, f.k("label_pad")).items():
            if at[0] == "bar":
                w = stacked100.tw(f.part_names[p][1], f.size)
                self.assertFalse((at[2] + at[3]) / 2 - w / 2 <= xr <= (at[2] + at[3]) / 2 + w / 2, (p, at, xr))

    def test_a_row_too_wide_shrinks_its_gaps_then_its_type_down_to_the_size_knobs_floor(self):
        rows, names, h = SHAPES["5 long"]
        K.setup(rows, names, run.tables)
        full = stacked100.Frame(h)
        self.assertEqual((full.key_size, full.key_gap), (12, stacked100.KEY_GAP))  # room enough: as wide as it comes
        hw = dict(h, style={"stacked100": {"width": 500}})
        svg, w, ht = stacked100.draw(hw)
        f = stacked100.Frame(hw)
        self.assertEqual((f.key_gap, f.key_size), (stacked100.KEY_GAP_MIN, 11.5))  # the gaps first, then half a px of type
        self.assertGreaterEqual(f.key_size, stacked100.prod.KNOBS["stacked100"]["size"][1][0])
        self.assertEqual({e[7] for e in key_entries(svg)}, {11.5})
        self.check_key(svg, f, "500")
        self.assertIn('<g data-part="key" data-key="row">', svg)
        self.assertEqual(self.names_at(svg, "p4", "grp", 500), [])  # the key stays: p4 is named by it alone
        self.assertNotIn("key_fallback", svg)
        lg = legend_rule(svg, w, ht)
        if lg is not None:
            self.assertEqual((lg["result"], lg["entries"], lg["rows"], lg["kind"]), ("pass", 5, 1, "composition"), lg)

    def test_a_row_too_wide_at_the_floor_is_no_key_and_every_part_is_named_directly(self):
        rows, names, h = SHAPES["5 apart"]
        K.setup(rows, names, run.tables)
        f = stacked100.Frame(h)  # 1140 px: a key would fit (every part is named on the bars, so it is drawn with none: direct)
        self.assertIsNotNone(stacked100._key(f)[0])
        self.assertEqual((f.key, f.key_mode), (None, "direct"))
        hw = dict(h, style={"stacked100": {"width": 480}})
        svg, w, ht = stacked100.draw(hw)
        self.assertEqual(check_svg(svg), [])
        self.assertIsNone(stacked100.Frame(hw).key)
        self.assertNotIn('data-part="legend"', svg)
        self.assertIn('<g data-part="key" data-key="key_fallback"></g>', svg)  # said on the picture, where page-used reads it
        for p in ("q1", "q2", "q3", "q4", "q5"):  # every part named once on the picture, over the first bar or inside a segment
            self.assertEqual(len(self.names_at(svg, p, "grp", 480)), 1, p)
        lg = legend_rule(svg, w, ht)
        if lg is not None:
            self.assertEqual((lg["result"], lg["entries"]), ("pass", 0), lg)

    def test_a_key_that_only_repeats_the_names_on_the_bars_is_dropped(self):
        # every drawn part named over its segment of the first bar or inside a segment (3 short at any width; 5 apart, each part the
        # most of one bar): no key row, the picture says why (data-key="direct"), each part named once as placed
        for name, widths in (("3 short", (1140, 760, 480)), ("5 apart", (1140, 760))):
            rows, names, h = SHAPES[name]
            K.setup(rows, names, run.tables)
            for width in widths:
                hw = dict(h, style={"stacked100": {"width": width}})
                svg, w, ht = stacked100.draw(hw)
                f = stacked100.Frame(hw)
                self.assertEqual((f.key, f.key_mode), (None, "direct"), (name, width))
                self.assertNotIn('data-part="legend"', svg, (name, width))
                self.assertIn('<g data-part="key" data-key="direct"></g>', svg, (name, width))
                self.assertEqual(check_svg(svg), [], (name, width))
                for p in f.order:
                    self.assertEqual(len(self.names_at(svg, p, "grp", width)), 1, (name, width, p))
                lg = legend_rule(svg, w, ht)
                if lg is not None:
                    self.assertEqual((lg["result"], lg["entries"]), ("pass", 0), lg)
        # in_bar values: the archive's table with other dropped from it still names every part (its share after the name)
        data = copy.deepcopy(DATA)
        data["parts"] = [p for p in PARTS if p != "other"]
        for b in data["bars"]:
            b["cells"].pop("other", None); b["share_text"].pop("other", None)
            b["total"] = [b["total"]]
        rows = copy.deepcopy(ROWS)
        for b in data["bars"]:  # the bar's 100%: its total less its other cells (a test row of that sum)
            g = b["code"]; t = f"series:T/{g}.NOTHER:2024:OBS_VALUE"
            v = TAB[(g, "TOTAL")] - sum(TAB[(g, c)] for c in GROUPS["other"] if (g, c) in TAB)
            rows.append({"src": t, "table": "T", "dims": {"geo": g, "siec": "NOTHER"}, "time": "2024", "value": v}); b["total"] = t
        f = frame(hero(data, values="in_bar"), rows)
        self.assertEqual(f.key_mode, "direct")
        svg = draw(hero(data, values="in_bar"), rows)[0]
        self.assertEqual(check_svg(svg), [])
        self.assertNotIn('data-part="legend"', svg)

    def test_the_page_rules_fail_a_key_drawn_beside_every_parts_direct_name(self):
        # the leaf as it drew before (a key row kept although every part is named on the bars): tools' page rules (PAGE_RULES) fail
        # that composition key as repeating the names; the leaf as it draws now passes with no entry
        for name in ("3 short", "5 apart"):
            rows, names, h = SHAPES[name]
            K.setup(rows, names, run.tables)
            f = stacked100.Frame(h)
            self.assertEqual(f.key_mode, "direct", name)
            f.key, f.key_size, f.key_gap = stacked100._key(f)
            f.key_mode = "row"
            svg = K.svg(stacked100.cl_stacked100(f, prod.Occ()), f.W, f.H, "stacked100")
            self.assertEqual(len(key_entries(svg)), len(f.order), name)
            lg = legend_rule(svg, f.W, f.H)
            if lg is not None:
                self.assertEqual((lg["result"], lg["per_chart"][0]["named_on_bars"], lg["per_chart"][0]["redundant"]),
                                 ("fail", len(f.order), True), (name, lg))
            svg, w, ht = stacked100.draw(h)
            lg = legend_rule(svg, w, ht)
            if lg is not None:
                self.assertEqual((lg["result"], lg["entries"]), ("pass", 0), (name, lg))

    def test_one_part_named_nowhere_on_the_bars_keeps_the_whole_key_row(self):
        # 3 short with a fourth part too thin everywhere for its name: the row keeps all four, the three named parts too
        rows, names, h = made_up(["a", "b", "c", "d"], {"a": "煤", "b": "风", "c": "水", "d": "其他燃料"},
                                 {"DE": [50, 30, 19, 1], "FR": [10, 60, 29, 1], "PL": [70, 20, 9, 1]})
        NAME_OF.update(names)
        K.setup(rows, names, run.tables)
        svg, w, ht = stacked100.draw(h)
        f = stacked100.Frame(h)
        self.assertEqual(f.key_mode, "row")
        self.check_key(svg, f, "4 with a thin part")
        self.assertEqual(self.names_at(svg, "d", "grp"), [])
        for p in "abc":
            self.assertEqual(len(self.names_at(svg, p, "grp")), 1, p)
        lg = legend_rule(svg, w, ht)
        if lg is not None:
            self.assertEqual((lg["result"], lg["entries"], lg["rows"], lg["per_chart"][0]["named_on_bars"]), ("pass", 4, 1, 3), lg)

    def test_with_no_key_the_highlighted_name_says_which_bar_is_red(self):
        # the subject (the core's first) takes the accent: with no key row, the highlighted part's direct name carries the paren
        rows, names, h = SHAPES["3 short"]
        K.setup(rows, names, run.tables)
        K.COMPARISONS = {f"sh.{g}.a": {"first": "FR", "second": "DE", "scoped": False} for g in ("DE", "FR", "PL")}
        try:
            f = stacked100.Frame(h)
            svg = stacked100.draw(h)[0]
        finally:
            K.COMPARISONS = None
        self.assertEqual((f.subject, f.key_mode), ("FR", "direct"))
        said = names["a"] + WD.word("paren", v=WD.word("accent.subject", name=NAMES["FR"]))
        self.assertEqual(f.part_names["a"][1], said)
        self.assertIn(said, re.sub(r"<[^>]+>", "", svg))
        self.assertNotIn('data-part="legend"', svg)
        self.assertEqual(check_svg(svg), [])

    def test_the_bars_keep_layer_1s_order_by_total_whatever_the_highlight(self):
        # layer 1 orders the bars by total and its line says so: the leaf sorts nothing, the highlighted share does not reorder
        rows, h = three("fossil", ShareNote.SHARES)
        self.assertEqual([r["code"] for r in frame(h, rows).rows], ["DE", "EU27_2020", "FR"])
        for hl in PARTS:
            self.assertEqual([r["code"] for r in frame(hero(DATA, highlight=hl)).rows], GEOS, hl)
        rev = dict(DATA, bars=DATA["bars"][::-1])  # the given order, whichever it is
        self.assertEqual([r["code"] for r in frame(hero(rev, highlight="nuclear")).rows], GEOS[::-1])
        svg = draw(hero(DATA, highlight="nuclear"))[0]
        self.assertLess(svg.index('data-part="DE:'), svg.index('data-part="EU27_2020:'))

    def test_the_subject_alone_takes_the_full_accent_wherever_its_bar_sits(self):
        rows, h = three("fossil", ShareNote.SHARES)
        K.COMPARISONS = {f"share.{g}.fossil": {"first": "EU27_2020", "second": "DE", "scoped": False} for g in ("DE", "EU27_2020", "FR")}
        try:
            svg = draw(h, rows)[0]
        finally:
            K.COMPARISONS = None
        self.assertEqual(check_svg(svg), [])
        fills = {g: c for c, g in re.findall(r'fill="([^"]+)" stroke="var\(--bg\)" stroke-width="1" data-part="([A-Z0-9_]+):fossil"', svg)}
        self.assertEqual(fills, {"DE": stacked100.TINT, "EU27_2020": "var(--accent)", "FR": stacked100.TINT})  # the second bar, not the first
        self.assertEqual(svg.count('fill="var(--accent)"'), 1)

    def test_in_bar_values_print_the_shares_alone_inside_the_segments(self):
        svg = draw(hero(DATA, highlight="fossil", values="in_bar"))[0]
        self.assertEqual(check_svg(svg), [])
        self.assertIn('<tspan data-src="fact:share.EU27_2020.nuclear">', svg)
        # nuclear, too thin over DE's bar for its name, is named once inside EU's segment, its share after it in one text
        self.assertEqual(len(self.names_at(svg, "nuclear")), 1)
        self.assertEqual(svg.count('data-src="fact:share.EU27_2020.nuclear"'), 1)


LINE_SHAPES = {  # a share alone in a segment whose middle stands on a quarter line, at the story page's 14 px labels
    "q3 whole (renewable 28-75%, the 50% line)": made_up(["f", "r", "n", "o"], {"f": "化石能源", "r": "可再生能源", "n": "核能", "o": "其他"},
                                                        {"EU27_2020": [28, 47, 23, 2]}),
    "middle part on the 25% line": made_up(["a", "b", "c"], {"a": "煤", "b": "风", "c": "水"}, {"DE": [15, 20, 65], "FR": [10, 30, 60]}),
    "second part on the 75% line": made_up(["a", "b", "c"], {"a": "煤", "b": "风", "c": "水"}, {"PL": [50, 49, 1], "ES": [55, 40, 5]}),
}


class OutShares(unittest.TestCase):
    """(12-01) A share too thin for its own segment at the page's 14 px (q2's 3% residual: left unprinted after the 14 px floor, a number
    gone from the page) stands right of its bar's end, after a swatch of its segment's fill, at the label size: on a bar whose thin part
    is last, one whose thin part is first, and two bars with one of each. Every share prints once; the bars give up the room."""
    SHAPES = {
        "thin last (q2: 77/21/2)": made_up(["f", "r", "o"], {"f": "化石能源", "r": "可再生能源", "o": "其他"}, {"DE": [77, 21, 2]}),
        "thin first (2/60/38)": made_up(["a", "b", "c"], {"a": "煤", "b": "风", "c": "水"}, {"DE": [2, 60, 38]}),
        "two bars, last and first": made_up(["a", "b", "c"], {"a": "煤", "b": "风", "c": "水"}, {"PL": [50, 49, 1], "ES": [2, 58, 40]}),
    }

    def test_a_thin_share_stands_right_of_its_bar(self):
        for name, (rows, names, h) in self.SHAPES.items():
            f, svg, w, ht = LineClear.lay(self, rows, names, h)
            self.assertEqual(check_svg(svg), [], name)
            want = {r["src"] for r in rows if re.fullmatch(r"fact:sh\.[A-Z]+\.[a-z]+", r["src"])}
            self.assertEqual({s_: svg.count(f'data-src="{s_}"') for s_ in want}, {s_: 1 for s_ in want}, name)   # every share, once
            self.assertTrue(f.outs, name); self.assertGreater(f.out_w, 0, name)
            for i, ps in f.outs.items():
                r = f.rows[i]
                for p in ps:
                    sw = re.search(rf'<rect x="([\d.]+)" y="[\d.]+" width="[\d.]+" height="[\d.]+" fill="([^"]+)" data-part="out" data-code="{p}"/><text x="([\d.]+)" y="[\d.]+" font-size="([\d.]+)" text-anchor="start"[^>]*><tspan data-src="fact:sh\.{r["code"]}\.{p}">', svg)
                    self.assertTrue(sw, (name, r["code"], p))
                    self.assertGreaterEqual(float(sw[1]), f.x1 + stacked100.OUT_GAP - 0.05, (name, p))      # past the bar's end
                    self.assertEqual(sw[2], f.fill[p], (name, p)); self.assertEqual(float(sw[4]), 14, (name, p))
                    self.assertLessEqual(float(sw[3]) + K.tw(K.ent(r["share"][p])[1], 14), w - 8 + 0.05, (name, p))   # inside the picture
        first = self.SHAPES["thin first (2/60/38)"]
        self.assertEqual(LineClear.lay(self, *first)[0].outs, {0: ["a"]})
        two = LineClear.lay(self, *self.SHAPES["two bars, last and first"])[0]
        self.assertEqual({two.rows[i]["code"]: ps for i, ps in two.outs.items()}, {"PL": ["c"], "ES": ["a"]})

    def test_shares_that_fit_move_nothing(self):
        f = LineClear.lay(self, *LINE_SHAPES["middle part on the 25% line"])[0]
        self.assertEqual((f.outs, f.out_w), ({}, 0))


class LineClear(unittest.TestCase):
    """A text inside a segment keeps clear of the quarter lines and the reference tick (11-29: at the page's 14 px a share centred in its
    segment stood on the 50% line and the bake stopped the q3 page): it moves along its segment, or takes SMALL_SIZE (14 px, the page's text floor: 12 until 12-01, rules-1130 r4), before it is left out."""
    def lay(self, rows, names, h):
        h = dict(h, style={"stacked100": dict(values="in_bar", size=14, width=960)})
        K.setup(rows, names, run.tables)
        f = stacked100.Frame(h); svg, w, ht = stacked100.draw(h)
        return f, svg, w, ht

    def test_fit_x(self):
        self.assertEqual(stacked100._fit_x(100, 300, 30, 4, []), 200)
        x = stacked100._fit_x(100, 300, 30, 4, [200])
        self.assertGreaterEqual(abs(x - 200), 15 + stacked100.LINE_GAP - 1e-9)
        self.assertIsNone(stacked100._fit_x(100, 140, 30, 4, [120]))   # no place in a narrow segment that the line does not cross

    def test_shares_clear_every_line_on_three_shapes(self):
        for name, (rows, names, h) in LINE_SHAPES.items():
            f, svg, w, ht = self.lay(rows, names, h)
            self.assertEqual(check_svg(svg), [], name)
            lines = stacked100._lines(f)
            shares = re.findall(r'<text x="([\d.]+)" y="[\d.]+" font-size="([\d.]+)" text-anchor="middle"[^>]*><tspan data-src="(fact:sh\.[^"]+)">([^<]*)</tspan></text>', svg)   # inside a segment
            self.assertTrue(shares, name)
            for x, size, src_, text in shares:
                self.assertGreaterEqual(float(size), 14, (name, src_, text))   # never under the page's text floor
                half = K.tw(text, float(size)) / 2
                for lx in lines:
                    self.assertGreaterEqual(abs(float(x) - lx), half + stacked100.LINE_GAP - 0.05 - 1e-6, (name, src_, text, lx))   # x as printed (0.1 px)
            drawn = {r["src"] for r in rows if r["src"].startswith("fact:sh.") and float(r["text"].rstrip("%")) >= 5}   # a thinner one is left out as before
            self.assertEqual(drawn - {s_ for _, _, s_, _ in shares} - set(re.findall(r'data-src="(fact:sh\.[^"]+)"', svg)), set(), name)

    def test_the_bake_finds_no_text_on_a_line_on_three_shapes(self):
        import bake
        if not bake.chrome(): self.skipTest("no Chrome or Chromium to lay the picture out in")
        for name, (rows, names, h) in LINE_SHAPES.items():
            f, svg, w, ht = self.lay(rows, names, h)
            page = ('<!doctype html><meta charset="utf-8"><body style="margin:0"><div class="pg" style="width:1200px">'
                    f'<div data-layer="part_whole">{themed(svg, w, ht)}</div></div></body>')
            got = bake.bake({"html": page, "ready": "", "width": 1200})
            self.assertNotIn("error", got, (name, got.get("error")))


class Refusals(unittest.TestCase):
    def one(self, mutate, regex, **style):
        data, rows = copy.deepcopy(DATA), copy.deepcopy(ROWS); mutate(data, rows)
        with self.assertRaisesRegex(Refused, regex): draw(hero(data, **style), rows)

    def test_cells_that_do_not_reach_the_total(self):
        self.one(lambda d, rows: d["bars"][0]["cells"]["fossil"].pop(), "cells end at")
        self.one(lambda d, rows: d["bars"][1]["cells"]["fossil"].append(d["bars"][1]["cells"]["fossil"][0]), "cells end at")

    def test_a_negative_cell_or_a_total_of_zero(self):
        def neg(d, rows):
            for r in rows:
                if r.get("src") == d["bars"][0]["cells"]["fossil"][0]: r["value"] = -1.0
        self.one(neg, "negative")
        def zero(d, rows):
            for r in rows:
                if r.get("src") == d["bars"][0]["total"]: r["value"] = 0.0
        self.one(zero, "total above zero")

    def test_a_drawn_part_with_no_share_text(self):
        self.one(lambda d, rows: d["bars"][0]["share_text"].pop("fossil"), "no share_text")

    def test_a_part_with_no_cells_that_is_not_named_empty(self):
        self.one(lambda d, rows: d["bars"][0]["cells"].pop("other"), "no cells of part other")
        self.one(lambda d, rows: d.update(empty=[{"bar": "DE", "part": "fossil"}]), "which has cells")

    def test_parts_and_bars_that_are_not_lists_of_distinct_codes(self):
        self.one(lambda d, rows: d.update(parts=["fossil"]), "two parts or more")
        self.one(lambda d, rows: d.update(parts=PARTS + ["fossil"]), "twice")
        self.one(lambda d, rows: d["bars"].append(copy.deepcopy(d["bars"][0])), "twice")
        self.one(lambda d, rows: d["bars"][0]["cells"].update(coal=[]), "no parts")
        self.one(lambda d, rows: d.update(bars=[]), "no bars")

    def test_a_highlight_that_is_no_part(self):
        self.one(lambda d, rows: None, "codes the request does not hold", highlight="coal")
        self.one(lambda d, rows: None, "one part", highlight="fossil,other")

    def test_a_cell_whose_series_the_request_lacks(self):
        self.one(lambda d, rows: d["bars"][0]["cells"]["fossil"].append("series:T/none:2024:OBS_VALUE"), "not a series of the request")

    def test_a_literal_with_a_digit_a_name_the_request_lacks_and_knobs_off_range(self):
        self.one(lambda d, rows: d.update(title=W("各国 2024 年")), "digit")
        self.one(lambda d, rows: d["others"].update(codes=["IT"]), "labels no name for IT")
        self.one(lambda d, rows: None, "off its range", size=10)
        self.one(lambda d, rows: None, "no knob", colour="red")

    def test_too_narrow_a_picture_refuses(self):
        self.assertEqual(check_svg(draw(hero(DATA, width=480))[0]), [])
        K.setup(ROWS, {**NAMES, "DE": "德" * 24}, run.tables)
        with self.assertRaisesRegex(Refused, "too narrow"): stacked100.draw(hero(DATA, width=480))


def three(hl, shares):
    """Three bars (DE, EU27_2020 and FR, FR drawn from DE's cells) whose `hl` shares print and hold {place: (text, bare)} as
    test-only ledger entries (layer 1 writes a share fact's text and its bare .n entry); the rows and the hero."""
    rows = copy.deepcopy(ROWS) + [dict(r, src=r["src"].replace("/DE.", "/FR."), dims=dict(r["dims"], geo="FR"))
                                  for r in ROWS if r["src"].startswith("series:T/DE.")]
    rows += [{"src": r["src"].replace(".DE.", ".FR."), "text": r["text"]} for r in ROWS if r["src"].startswith("fact:share.DE.")]
    for g, (text, bare) in shares.items():
        rows += [{"src": f"fact:share.{g}.{hl}", "text": text}, {"src": f"fact:share.{g}.{hl}.n", "text": bare}]
    data = copy.deepcopy(DATA)
    fr = copy.deepcopy(data["bars"][0])
    fr.update(code="FR", total=src("FR", "TOTAL"), cells={p: [c.replace("/DE.", "/FR.") for c in cs] for p, cs in fr["cells"].items()},
              share_text={p: s.replace(".DE.", ".FR.") for p, s in fr["share_text"].items()})
    data["bars"].append(fr); data["others"]["codes"] = ["PL"]
    return rows, hero(data, highlight=hl)


class ShareNote(unittest.TestCase):
    """One note under the bars (P4b-5): the first place on the highlighted part's share above the second, ordered by the shares'
    ledger values, marked for the page check, and only where the core's comparison (wbkit.COMPARISONS, knobs.comparisons)
    names the same two; its scope phrase leading where the core's set is scoped. No note where the two tie, print alike, a bar
    does not draw the part, the core names other places or none, and the page is drawn all the same."""
    SHARES = {"DE": ("40%", "40"), "EU27_2020": ("55%", "55"), "FR": ("30%", "30")}

    def tearDown(self):
        K.COMPARISONS = None

    def core(self, first, second, scoped=False, hl="fossil"):
        K.COMPARISONS = {f"share.{g}.{hl}": {"first": first, "second": second, "scoped": scoped} for g in ("DE", "EU27_2020", "FR")}

    def note(self, svg):
        m = re.search(r'<g data-notes="share"><text [^>]*data-cmp="next" data-a="([^"]+)" data-b="([^"]+)">(.*?)</text></g>', svg)
        return m and (m.group(1), m.group(2), re.sub(r"<[^>]+>", "", m.group(3)))

    def test_the_first_above_the_second_by_their_ledger_values_as_the_core_finds_them(self):
        rows, h = three("fossil", self.SHARES)
        self.core("EU27_2020", "DE")
        svg, _, _ = draw(h, rows)
        self.assertEqual(check_svg(svg), [])
        said = "欧盟 55%" + WD.WORDS["column.note.vs_next"] + WD.word("paren", v="德国 40%")
        self.assertEqual(self.note(svg), ("fact:share.EU27_2020.fossil", "fact:share.DE.fossil", said))
        self.assertRegex(svg, r'<g data-notes="share"><text [^>]*font-size="11" [^>]*fill="var\(--t-sec\)"')  # small grey type
        self.core("EU27_2020", "DE", scoped=True)
        svg, _, _ = draw(h, rows)
        if "scope.within" in WD.WORDS:  # the scope phrase leads, in one piece, as the page check reads it
            self.assertEqual(self.note(svg)[2], WD.WORDS["scope.within"] + WD.WORDS["column.note.vs_next"][:1] + said)
            self.assertIn(WD.WORDS["scope.within"], svg)
        else:
            self.assertNotIn("data-notes", svg)

    def test_the_cores_first_alone_takes_the_accent_its_name_bold_and_the_key_says_so(self):
        rows, h = three("fossil", self.SHARES)
        self.core("EU27_2020", "DE")
        svg, _, _ = draw(h, rows)
        self.assertEqual(check_svg(svg), [])
        segs = re.findall(r'fill="([^"]+)" stroke="var\(--bg\)" stroke-width="1" data-part="([A-Z0-9_]+):fossil"', svg)
        self.assertEqual({g: c for c, g in segs}, {"DE": stacked100.TINT, "EU27_2020": "var(--accent)", "FR": stacked100.TINT})
        self.assertEqual(svg.count('fill="var(--accent)"'), 1)  # no accent text or key swatch beside the one segment
        weights = {t: w for w, t in re.findall(r'font-weight="(\d+)"><tspan data-src="name:[^"]*">([^<]*)</tspan></text>', svg)}
        self.assertEqual((weights["欧盟"], weights["德国"], weights["法国"]), ("700", "400", "400"), weights)
        key = NAMES["fossil"] + WD.word("paren", v=WD.word("accent.subject_tint", name=NAMES["EU27_2020"]))
        first = key_entries(svg)[0]
        self.assertEqual((first[3], first[4]), (stacked100.TINT, key))  # the key: the tint's swatch, the words name the red one
        self.assertIn('<tspan data-src="name:zh_names:siec_group:fossil">', svg)
        self.assertRegex(re.search(r'data-part="legend" data-role="legend"/>(<text .*?</text>)', svg).group(1), r'<tspan data-src="name:zh_names:[a-z0-9_]+:EU27_2020">')
        self.core("PT", "EU27_2020")  # the core's first is no bar: every bar's highlighted part in the accent, its key too
        svg, _, _ = draw(h, rows)
        self.assertEqual(len(re.findall(r'fill="var\(--accent\)" stroke', svg)), 3)
        self.assertEqual(key_entries(svg)[0][3:5], ("var(--accent)", NAMES["fossil"]))
        self.assertNotIn(WD.word("accent.subject_tint", name=NAMES["EU27_2020"]), re.sub(r"<[^>]+>", "", svg))

    def test_no_note_where_the_shares_tie_print_alike_a_bar_lacks_the_part_or_the_core_disagrees(self):
        cases = {"a tie at the top": ("fossil", {"DE": ("40%", "40"), "EU27_2020": ("40%", "40"), "FR": ("30%", "30")}, ("EU27_2020", "DE")),
                 "the second printed as the third": ("fossil", {"DE": ("40%", "40.2"), "EU27_2020": ("55%", "55"), "FR": ("40%", "39.9")}, ("EU27_2020", "DE")),
                 "a bar whose part is zero": ("nuclear", {"EU27_2020": ("23%", "23"), "FR": ("10%", "10")}, ("EU27_2020", "FR")),
                 "the core's first is a place the bars do not draw": ("fossil", self.SHARES, ("PT", "EU27_2020")),
                 "the core's second is another": ("fossil", self.SHARES, ("EU27_2020", "FR"))}
        for name, (hl, shares, (first, second)) in cases.items():
            rows, h = three(hl, shares)
            self.core(first, second, hl=hl)
            svg, _, _ = draw(h, rows)
            self.assertEqual(check_svg(svg), [], name)
            self.assertNotIn("data-notes", svg, name)
        K.COMPARISONS = {}
        rows, h = three("fossil", self.SHARES)
        self.assertNotIn("data-notes", draw(h, rows)[0])  # no comparison from the core: no note

    def test_a_two_sided_finding_keeps_to_the_cores_comparisons_where_it_sent_any(self):
        K.setup(copy.deepcopy(ROWS) + [{"src": f"fact:n.{c}.n", "text": t} for c, t in (("A", "50"), ("B", "30"), ("C", "20"))], NAMES, run.tables)
        sides = [("siec", [("A", 50.0, "fact:n.A.n"), ("B", 30.0, "fact:n.B.n"), ("C", 20.0, "fact:n.C.n")], 100.0)]
        for comparisons, found in [(None, True), ({}, False), ({"n.A": {"first": "A", "second": "C", "scoped": False}}, False), ({"n.Z": {"first": "Z", "second": "Y", "scoped": False}}, False),
                                   ({"n.A": {"first": "A", "second": "B", "scoped": False}}, True),
                                   ({"n.A": {"first": "A", "second": "B", "scoped": True}}, False)]:
            K.COMPARISONS = comparisons
            self.assertEqual(K.two_sided(sides, []) is not None, found, comparisons)
        self.assertNotIn("data-notes", draw(hero(DATA))[0])  # two bars, and no bare entries: no note


class ColumnLeafLayer(unittest.TestCase):
    """run.py draws the leaf as a column page's layer, from the hero's leaves.stacked100, its drops sent back with the layer."""
    class Frame:
        def __init__(f, h):
            f.h = h

    def test_the_layer_draws_from_the_heros_leaves_entry_and_sends_its_drops(self):
        K.setup(ROWS, NAMES, run.tables)
        draw_, reserve = run.KINDS["column"][0]["stacked100"]
        self.assertIsNone(reserve)
        run.DROPPED.clear()
        inner = draw_(self.Frame({"leaves": {"stacked100": DATA}}), prod.Occ())
        self.assertEqual(check_svg(K.svg(inner, 1140, 400, "stacked100")), [])
        self.assertEqual(run.DROPPED, [{"id": "DE:nuclear", "why": "zero"}])
        self.assertIn("stacked100", run.KINDS["column"][1])


if __name__ == "__main__":
    unittest.main()
